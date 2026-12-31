"""Independent, local checks for the synthetic supervisor's final handoff."""
from contextlib import ExitStack, closing, contextmanager
import fcntl
import hashlib
import json
import os
import select
import sqlite3
import time

from driver import encode
from install import sha


class BoundaryLost(RuntimeError):
    """Discard both replies. A broken authority check is never a clinical denial."""


def verify(ok):
    if not ok:
        raise BoundaryLost("exercise authority or history changed")


def fingerprint(path):
    verify(path.is_file() and path.resolve(strict=True) == path and path.stat().st_uid == os.geteuid())
    with path.open("rb") as reader:
        return hashlib.file_digest(reader, "sha256").hexdigest()


def history(study):
    path = study.root / "state/audience.sqlite3"
    verify(path.is_file() and path.resolve(strict=True) == path)
    head = dict(revision=0, chain=sha(("rowdalf-ledger-v1/" + study.enrollment).encode()))
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        for revision, raw in db.execute("SELECT revision, record FROM history ORDER BY revision"):
            verify(revision == head["revision"] + 1)
            head = dict(revision=revision, chain=sha(encode([head["chain"], revision, sha(raw)]).encode()))
    return head


class Binding:
    def __init__(self, study):
        self.study = study
        self.scope = self.current()
        files = [study.root / name for name in ("config.toml", "organization.toml", "clinical.toml",
                                                  "state/control.sqlite3")]
        files.extend((study.file, study.workspace / "state/registry.sqlite3", study.binary))
        self.files = {p: fingerprint(p) for p in files}
        for name in ("config", "organization", "clinical"):
            verify(self.files[study.root / (name + ".toml")] == study.deployment[name])
        verify(self.files[study.file] == study.deployment["content"])
        verify(self.files[study.binary] == study.binary_hash)
        self.audit = study.root / "audit/events.jsonl"
        self.journal = self.audit.read_bytes()
        self.recipient = study.recipient
        self.deadline = time.monotonic() + max(0, study.deployment["expires"] - time.time())

    def current(self):
        s = self.study
        return sha(encode([s.deployment, s.authority, s.enrollment, s.snapshot, s.binding]).encode())

    def append(self, ticket, status, wire):
        current = self.audit.read_bytes()
        verify(current.startswith(self.journal))
        extra = current[len(self.journal):]
        verify(extra.endswith(b"\n") and extra.count(b"\n") == 1)
        event = json.loads(extra)
        check = dict(op="protected_query", phase="prepared", uid=os.geteuid(),
                     workspace=self.study.binding["workspace"], scope="protected_v2",
                     request_hash=sha(ticket["submission"].encode()),
                     session_hash=sha(ticket["conversation"].encode()),
                     dependency_hash=sha(ticket["authority"].encode()), payload_sha256=sha(wire),
                     decision="deny" if status else "allow",
                     response_category="refused" if status else "authorized")
        verify(all(event[k] == v for k, v in check.items()))
        self.journal = current

    def check(self, head, ticket):
        s = self.study
        verify(self.scope == self.current() and s.recipient == self.recipient)
        verify(time.time() < s.deployment["expires"] and time.monotonic() < self.deadline)
        verify(not s.suspended.exists() and not (s.root / "state/suspended").exists())
        verify(json.loads(s.interlock.read_bytes()) == dict(ready=head))
        verify(s.head == head == history(s))
        verify(self.audit.resolve(strict=True) == self.audit and self.audit.read_bytes() == self.journal)
        verify(all(fingerprint(p) == h for p, h in self.files.items()))
        verify(not select.select([s.endpoint], [], [], 0)[0])
        if ticket is not None:
            verify(s.live(ticket))
            verify((s.external / ticket["submission"]).read_bytes() == encode(ticket).encode())


@contextmanager
def handoff(bindings, heads, tickets):
    """Retain both writers through the actual send. Never release on an unchecked side."""
    with ExitStack() as stack:
        for b in sorted(bindings, key=lambda v: v.study.fence):
            lock = stack.enter_context(b.study.fence.open("a"))
            fcntl.flock(lock, fcntl.LOCK_EX)
        for b, head, ticket in zip(bindings, heads, tickets, strict=True):
            b.check(head, ticket)
        yield
