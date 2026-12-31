"""Independent, local checks for the synthetic supervisor's final handoff."""
from contextlib import ExitStack, closing, contextmanager
import fcntl
import hashlib
import json
import os
import select
import sqlite3
import stat
import time

from driver import encode
from install import sha


class BoundaryLost(RuntimeError):
    """Discard both replies. A broken authority check is never a clinical denial."""


def verify(ok):
    if not ok:
        raise BoundaryLost("exercise authority or history changed")


def protected(path, *, directory=False, private=True):
    info = path.lstat()
    verify((stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode))
    verify(path.resolve(strict=True) == path and info.st_uid == os.geteuid())
    verify(info.st_mode & (0o077 if private else 0o022) == 0)
    return info.st_dev, info.st_ino


def fingerprint(path, *, private=True):
    protected(path, private=private)
    with path.open("rb") as reader:
        return hashlib.file_digest(reader, "sha256").hexdigest()


def history(study):
    path = study.root / "state/audience.sqlite3"
    protected(path)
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
        self.files = {p: fingerprint(p, private=p != study.binary) for p in files}
        for name in ("config", "organization", "clinical"):
            verify(self.files[study.root / (name + ".toml")] == study.deployment[name])
        verify(self.files[study.file] == study.deployment["content"])
        verify(self.files[study.binary] == study.binary_hash)
        self.audit = study.root / "audit/events.jsonl"
        directories = [study.work, study.work / "installed", study.base, study.root, study.external,
                       study.root / "state", self.audit.parent, study.workspace.parent, study.workspace,
                       study.workspace / "state", study.workspace / "collections", study.file.parent]
        self.dirs = {p: protected(p, directory=True) for p in directories}
        self.locks = {p: protected(p) for p in (study.fence, study.root / "state/audience.lock")}
        protected(self.audit)
        self.journal = self.audit.read_bytes()
        self.recipient = study.recipient
        self.deadline = time.monotonic() + max(0, study.deployment["expires"] - time.time())

    def current(self):
        s = self.study
        return sha(encode([s.deployment, s.authority, s.enrollment, s.snapshot, s.binding]).encode())

    def append(self, ticket, status, wire):
        protected(self.audit)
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
        verify(all(protected(p, directory=True) == ident for p, ident in self.dirs.items()))
        verify(all(protected(p) == ident for p, ident in self.locks.items()))
        for path in (s.interlock, s.checkpoint, self.audit):
            protected(path)
        verify(json.loads(s.interlock.read_bytes()) == dict(ready=head))
        verify(s.head == head == history(s))
        verify(self.audit.read_bytes() == self.journal)
        verify(all(fingerprint(p, private=p != s.binary) == h for p, h in self.files.items()))
        if ticket is not None:
            path = s.external / ticket["submission"]
            protected(path)
            verify(path.read_bytes() == encode(ticket).encode())

    def live(self, ticket):
        s = self.study
        verify(s.recipient == self.recipient)
        verify(time.time() < s.deployment["expires"] and time.monotonic() < self.deadline)
        verify(not os.path.lexists(s.suspended) and not os.path.lexists(s.root / "state/suspended"))
        if ticket is not None:
            verify(s.live(ticket))


@contextmanager
def handoff(bindings, heads, tickets):
    """Retain both writers through the actual send. Never release on an unchecked side."""
    def recheck():
        for b, head, ticket in zip(bindings, heads, tickets, strict=True):
            b.check(head, ticket)
        # Only after the expensive history and file checks, poll both
        # recipients together. A subsequent failed send is still terminal.
        for b, ticket in zip(bindings, tickets, strict=True):
            b.live(ticket)
        verify(not select.select([b.study.endpoint for b in bindings], [], [], 0)[0])

    with ExitStack() as stack:
        for b in sorted(bindings, key=lambda v: v.study.fence):
            verify(protected(b.study.fence) == b.locks[b.study.fence])
            lock = stack.enter_context(b.study.fence.open("r+"))
            fcntl.flock(lock, fcntl.LOCK_EX)
        recheck()
        yield recheck
