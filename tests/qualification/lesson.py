"""One offline tutorial session on public synthetic examples. Never a live server."""
import json
from pathlib import Path
import re
import threading
import time

from driver import encode, write_secure
from exploration import catalog
from fence import fingerprint, handoff, protected, verify
from install import sha
from paired import Paired, canonical, sent

REQUESTS = 32
SECONDS = 900
MATERIALS = Path(__file__).resolve().with_name("materials")


class Stopped(RuntimeError):
    """The rehearsal stopped. No worker output should reach the caller."""


def material(work, condition):
    """Pin the staged copies to the reviewed exercise text, even at first access."""
    syntax = "pipeline" if condition == "B" else "sql"
    help_text = (MATERIALS / (syntax + ".md")).read_bytes()
    skill = (MATERIALS / "SKILL.md").read_bytes() + b"\n" + help_text
    installed = work / "installed" / syntax
    manifest = work / "manifest.json"
    record = json.loads(manifest.read_bytes())
    expected = {"SKILL.md": sha(skill), "help.md": sha(help_text)}
    verify(record["lessons"][syntax] == expected)
    pins = {installed / filename: value for filename, value in expected.items()}
    pins[manifest] = fingerprint(manifest)
    verify(all(fingerprint(p) == expected for p, expected in pins.items()))
    return pins, skill, help_text


class Lesson:
    """Supervised commands only. No code execution, login, shell or network.

    Prepare one assignment through the trusted caller. The participant cannot
    select the condition, the exercise, the installation or the authorization.
    """

    def __init__(self, work, condition, *, case="lesson", reverse=False, released=True):
        self.lock = threading.Lock()
        self.count = 0
        self.closed = True
        self.pins, self._skill, self._help = material(work, condition)
        self.metadata = catalog(released)
        self.pair = Paired(work, condition, case=case, reverse=reverse, released=released)
        try:
            self.audit = self.pair.studies[0].external / "lesson"
            self.audit.mkdir(mode=0o700)
            self.deadline = time.monotonic() + SECONDS
            self.context = self._binding()
            self.chain = self.context
            self.entries = {}
            with self._handoff():
                self._check()
                self._log("start", dict(context=self.context, skill=sha(self._skill)))
            self.closed = False
        except BaseException:
            self.pair.__exit__()
            raise

    def _binding(self):
        return sha(canonical([self.pair.condition, self.pair.conversation, self.pair.expires,
                              [b.scope for b in self.pair.bindings], sha(self._skill), sha(self._help),
                              [(str(p), v) for p, v in sorted(self.pins.items())]]).encode())

    def _handoff(self):
        return handoff(self.pair.bindings, self.pair.heads, (None, None))

    def _check(self):
        if self.pair.comparison is not None:
            self.pair.comparison.check()
        if time.monotonic() >= self.deadline:
            raise Stopped("elapsed budget reached")
        verify(self.context == self._binding())
        verify(all(fingerprint(p) == value for p, value in self.pins.items()))
        digest = sha(canonical(self.metadata).encode())
        verify(all(s.deployment["catalog_digest"] == digest for s in self.pair.studies))
        protected(self.audit, directory=True)
        for p in self.pins:
            protected(p.parent, directory=True)
        verify(all(fingerprint(p) == value for p, value in self.entries.items()))

    def _log(self, stage, data):
        # Entirely private. A prepared entry with a missing confirmation
        # represents an uncertain write. Never retry or score a partial run.
        obj = dict(previous=self.chain, number=self.count, stage=stage, payload=data,
                   heads=self.pair.heads, timestamp=time.monotonic_ns())
        body = encode(obj).encode()
        path = self.audit / f"{self.count:02}-{stage}.json"
        write_secure(path, body, exclusive=True)
        self.chain = sha(body)
        self.entries[path] = self.chain

    def __enter__(self):
        return self

    def __exit__(self, *args):
        with self.lock:
            self.closed = True
            self.pair.__exit__(*args)

    def skill(self):
        with self.lock:
            if self.closed or self.pair.halted:
                raise Stopped("exercise closed")
            self.closed = True
            with self._handoff():
                self._check()
                self.closed = False
                return self._skill

    def _static(self, args):
        if args == ("--help",):
            return 0, self._help
        if args == ("discover",):
            result = self.metadata["discover"]
        elif (len(args) == 2 and args[0] == "describe"
              and re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,31}", args[1])):
            if args[1] not in self.metadata["discover"]["datasets"]:
                return 3, b'{"error":"denied","version":1}\n'
            result = self.metadata["describe"]
        else:
            raise Stopped("unrecognized transport")
        return 0, (canonical(dict(version=1, result=result)) + "\n").encode()

    def request(self, args, raw, forward):
        """Accept either an argv tuple or one literal line of UTF-8 (without LF).

        Forward status and bytes exactly once while both history locks are held.
        The synchronous transport must bound its own writes and return the
        number of acknowledged wire bytes. Raise on timeout or uncertainty.
        Keep evaluator gaps, harness failures and product responses distinct.
        """
        with self.lock:
            if self.closed or self.pair.halted or self.count >= REQUESTS:
                self.closed = True
                raise Stopped("exercise closed")
            self.closed = True
            self.count += 1
            self._check()
            if (not isinstance(args, tuple) or not isinstance(raw, bytes) or not callable(forward)
                    or len(args) > 2 or len(raw) > 65536 or bool(args) == bool(raw)
                    or any(x in raw for x in (b"\r", b"\n", b"\x00"))):
                raise Stopped("invalid transport")
            text = raw.decode("utf-8", "strict")
            static = self._static(args) if args else None
            self._log("request", dict(args=args, text=text))
            before = len(self.pair.adapter_rejections)

            def prepare(status, wire):
                self._check()
                kind = ("material" if args else "adapter" if len(self.pair.adapter_rejections) > before
                        else "worker")
                self._log("prepared", dict(kind=kind, status=status, wire=wire.decode("utf-8"),
                                           digest=sha(wire)))
                self._check()

            def deliver(status, wire):
                if time.monotonic() >= self.deadline:
                    raise Stopped("elapsed budget reached")
                count = sent(forward, status, wire)
                if time.monotonic() >= self.deadline:
                    raise Stopped("uncertain completion")
                self._log("sent", dict(digest=sha(wire)))
                return count

            if static:
                with self._handoff() as recheck:
                    prepare(*static)
                    recheck()
                    deliver(*static)
            else:
                self.pair.ask(text, prepare=prepare, forward=deliver)
            self.closed = False
