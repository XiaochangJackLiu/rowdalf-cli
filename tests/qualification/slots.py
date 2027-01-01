"""Durable one-use claims for a frozen synthetic comparison, without release authority.

Independent custody must supply the expected head and atomically advance it.
A local receipt is insufficient. Lose the witness or the current invocation
and an unfinished slot stays spent. This module has no reset operation.
"""
from contextlib import contextmanager
import fcntl
import json
import os
import threading
import time

from comparison import canonical, key
from driver import write_secure
from fence import fingerprint, protected, verify
from install import sha
from pipeline import strict
from protocol import restore, valid_digest


def genesis(manifest, protocol):
    return key(dict(version=1, subject="synthetic-attempts", manifest=valid_digest(manifest),
                    protocol=valid_digest(protocol)))


def save(directory, raw, pin):
    """Create the first local copy once, before the independent enrollment."""
    verify(type(raw) is bytes and sha(raw) == valid_digest(pin))
    protected(directory.parent, directory=True)
    directory.mkdir(mode=0o700)
    write_secure(directory / "proposal", raw, exclusive=True)
    fd = os.open(directory.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class Slots:
    def __init__(self, directory, protocol, witness, *, cases, record, evidence_digest, controls):
        self.directory, self.pin, self.witness = directory, valid_digest(protocol), witness
        self.owner = os.getpid()
        self.identity = protected(directory, directory=True)
        self.proposal = directory / "proposal"
        self.lock = protected(self.proposal)
        raw = self.proposal.read_bytes()
        verify(sha(raw) == protocol)
        packet = json.loads(raw, object_pairs_hook=strict)
        self.assignments, _ = restore(raw, protocol, cases, record, evidence_digest, controls)
        self.cases, self.record, self.evidence_digest = cases, record, evidence_digest
        self.manifest = packet["installation"]["manifest"]
        self.start = genesis(self.manifest, protocol)
        self.ids = [key(item) for item in packet["assignments"]]
        self.deadline = time.monotonic() + self.assignments[0].expires - time.time()
        self.pending = None
        self.bound = None
        self.binding_lock = threading.Lock()
        self.inventory = None
        self.halted = False
        with self._current():
            pass

    def _check(self):
        verify(self.owner == os.getpid() and not self.halted)
        verify(protected(self.directory, directory=True) == self.identity)
        verify(protected(self.proposal) == self.lock and fingerprint(self.proposal) == self.pin)
        verify(fingerprint(self.record) == self.evidence_digest)
        self.cases.check()
        verify(time.monotonic() < self.deadline and time.time() < self.assignments[0].expires)

    @contextmanager
    def _current(self):
        try:
            with self._locked() as position:
                yield position
        except BaseException:
            # Reconnecting the witness or restoring earlier bytes cannot
            # revive an invocation that has already observed uncertainty.
            self.halted = True
            self.pending = None
            raise

    def _review(self, receipt, index, head, seen):
        a = self.assignments[index]
        verify(type(receipt) is dict and receipt.keys() == {"decision", "receipt"})
        decision = receipt["decision"]
        verify(type(decision) is dict and {"outcome", "evidence"} <= decision.keys())
        outcome = decision["outcome"]
        verify(outcome in ("completed", "stopped"))
        evidence = valid_digest(decision["evidence"])
        verify(evidence not in seen)
        seen.add(evidence)
        expected = dict(protocol=self.pin, position=index, prior=head, attempt=a.attempt,
                        recipient=a.recipient, outcome=outcome, evidence=evidence)
        raw = canonical(dict(decision=expected, receipt=valid_digest(receipt["receipt"])))
        verify(canonical(receipt) == raw)
        # The witness verifies this exact binding and the separately held
        # safety decision. A digest supplied by the operator is insufficient.
        verify(self.witness.confirm(self.manifest, self.pin, raw) is True)
        self._check()
        return outcome

    @contextmanager
    def _locked(self):
        self._check()
        with self.proposal.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self._check()
            verify(os.path.samestat(os.fstat(lock.fileno()), self.proposal.lstat()))
            records = self._inventory()
            verify(len(records) <= 24)
            head = self.start
            seen = set()
            for n, (path, identity) in enumerate(records.items()):
                verify(path.name == f"{n:02d}")
                wire = path.read_bytes()
                verify(sha(wire) == identity[-1])
                entry = json.loads(wire, object_pairs_hook=strict)
                expected = dict(previous=head, number=n, slot=self.ids[n//2], state="claimed")
                if n % 2:
                    review = entry["review"]
                    state = self._review(review, n//2, head, seen)
                    verify(state == "completed")
                    verify(self._inventory() == records)
                    expected.update(state=state, review=review)
                verify(wire == canonical(expected))
                head = sha(wire)
            verify(self.witness.current(self.manifest, self.pin) == head)
            verify(self._inventory() == records)
            self._check()
            yield records, head, seen

    def _inventory(self):
        result = {}
        for path in sorted(self.directory.iterdir()):
            if path == self.proposal:
                continue
            verify(path.name == f"{len(result):02d}" and len(result) < 24)
            result[path] = self._identity(path)
        return result

    @staticmethod
    def _identity(path):
        identity = protected(path)
        before = path.stat()
        verify(before.st_size <= 4096)
        digest = fingerprint(path)
        verify(protected(path) == identity and before.st_ctime_ns == path.stat().st_ctime_ns)
        return *identity, before.st_ctime_ns, digest

    def _append(self, records, head, **payload):
        n = len(records)
        entry = canonical(dict(previous=head, number=n, slot=self.ids[n//2], **payload))
        path = self.directory / f"{n:02d}"
        self._check()
        verify(self._inventory() == records)
        write_secure(path, entry, exclusive=True)
        tip = sha(entry)
        records[path] = self._identity(path)
        verify(records[path][-1] == tip)
        verify(self.witness.advance(self.manifest, self.pin, head, entry) is True)
        verify(self._inventory() == records)
        self._check()
        verify(self.witness.current(self.manifest, self.pin) == tip)
        verify(self._inventory() == records)
        self._check()
        return tip

    def claim(self, assignment):
        with self._current() as (records, head, _):
            n = len(records)
            verify(n < 24 and n % 2 == 0 and self.pending is None)
            verify(assignment is self.assignments[n//2])
            tip = self._append(records, head, state="claimed")
            self.inventory = records
            self.pending = (n + 1, tip, assignment)

    def attach(self, assignment, exercise):
        with self.binding_lock:
            self.active(assignment)
            verify(self.bound is None)
            self.bound = exercise

    def active(self, assignment):
        # The locked claim already validated all earlier decisions. Check the
        # pinned chain and the witness again without replaying each decision
        # between every pair of worker messages.
        try:
            self._check()
            verify(self.pending is not None and self.pending[2] is assignment)
            verify(self._inventory() == self.inventory)
            verify(self.witness.current(self.manifest, self.pin) == self.pending[1])
            verify(self._inventory() == self.inventory)
            self._check()
        except BaseException:
            self.halted = True
            self.pending = None
            raise

    def close(self, assignment, receipt):
        with self._current() as (records, head, seen):
            n = len(records)
            verify(n % 2 == 1 and assignment is self.assignments[n//2])
            verify(self.pending == (n, head, assignment))
            verify(records == self.inventory)
            review = json.loads(canonical(receipt), object_pairs_hook=strict)
            state = self._review(review, n//2, head, seen)
            self.pending = None
            self.bound = None
            self._append(records, head, state=state, review=review)
            self.halted = state == "stopped"
