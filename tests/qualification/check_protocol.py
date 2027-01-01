"""Offline negative controls. No signatures, authorization or participants."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, replace
import json
import os
from pathlib import Path
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from comparison import Assignment, canonical, key
from evidence import REFERENCES, report
from fence import BoundaryLost
from grading import rubric, schedule
from install import sha
from protocol import CONTROLS, STAGES, inspect_events, preflight, proposal, propose, restore, validate_assignments
from slots import Slots, genesis, save


class Record(unittest.TestCase):
    def setUp(self):
        self.start = dict(event="started", mode="full", clean=True, hosted_preview=False)
        self.build, self.ref = dict(revision="a"*64), "b"*64
        rows = [self.start]
        for name, fmt in STAGES:
            fields = dict(suite=name, representation=fmt)
            rows.append(dict(event="begin", **fields))
            end = dict(event="passed", elapsed_ns=10, **fields)
            if name == "install":
                end["candidate"] = self.build
            if name == "check_comparison":
                end["reference_revision"] = self.ref
            if name == "compatibility":
                end["v1_test_sha256"] = "c"*64
            if name in ("compare", "sequences"):
                end["samples_ms"] = [name, fmt]
            rows.append(end)
        rows.append(dict(event="completed"))
        self.rows = [dict(row, utc="2027-01-01T00:00:00+00:00") for row in rows]

    def check(self, events):
        inspect_events(events, self.start, self.build, self.ref, lambda name, fmt: [name, fmt])

    def test_all_stages_and_only_full_record(self):
        self.check(self.rows)
        for i in range(len(self.rows)):
            with self.assertRaises(BoundaryLost):
                self.check(self.rows[:i] + self.rows[i+1:])
        for change in (dict(mode="json"), dict(clean=1), dict(hosted_preview=True)):
            with self.assertRaises(BoundaryLost):
                self.check([dict(self.rows[0], **change)] + self.rows[1:])

    def test_missing_forged_and_reordered_steps_never_pass(self):
        for name, field in (("install", dict(candidate={})), ("check_comparison", dict(reference_revision="a"*64)),
                            ("roles", dict(representation="unknown")), ("sequences", dict(samples_ms=[])),
                            ("limits", dict(event="failed")), ("legacy", dict(event="passed")),
                            ("verify_installation", dict(elapsed_ns=True)),
                            ("compatibility", dict(v1_test_sha256="0"*64)),
                            ("controls", dict(utc="2026-12-01T00:00:00+00:00"))):
            rows = deepcopy(self.rows)
            if name == "legacy":
                rows[2].update(suite=name)
            else:
                next(e for e in rows if e.get("suite") == name and e["event"] == "passed").update(field)
            with self.assertRaises(BoundaryLost):
                self.check(rows)
        self.assertRaises(BoundaryLost, self.check, self.rows[:1]+self.rows[3:5]+self.rows[1:3]+self.rows[5:])


class Preflight(unittest.TestCase):
    """Use the real evidence writer and reader with invented stage results."""
    def setUp(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.path = folder / "checks.jsonl"
        files = {"tests/query_oracle/" + name: (key(name), 0, i, 1) for i, name in enumerate(REFERENCES)}
        revision = "a"*64
        self.state = (revision, True, files)
        inputs = {f"trial{i}{suffix}/adlb.json": key([i, suffix])
                  for i in (1, 2) for suffix in ("", "_twin")}
        self.cases = SimpleNamespace(work=folder, check=lambda: None, pins=("b"*64, "c"*64),
                                     manifest=dict(binary="d"*64, revision=revision, inputs=inputs,
                                                   comparison=dict(native=True)))
        candidate = dict(revision=revision, clean=True, manifest_sha256=self.cases.pins[0],
                         files={"rowdalf": self.cases.manifest["binary"]})
        self.controls = {name: key(name) for name in CONTROLS}
        self.enterContext(patch("protocol.source_pin", return_value=self.state))
        self.enterContext(patch("protocol.installation", return_value=candidate))
        self.enterContext(patch("protocol.timing", return_value=[0.25]))
        with patch("evidence.source_pin", return_value=self.state), report(self.path) as out:
            out.start("full", False, comparison=True)
            for suite, fmt in STAGES:
                with out.step(suite, fmt) as data:
                    if suite == "install":
                        data["candidate"] = candidate
                    elif suite == "check_comparison":
                        data["reference_revision"] = self.cases.pins[1]
                    elif suite == "compatibility":
                        data["v1_test_sha256"] = "e"*64
                    elif suite in ("compare", "sequences"):
                        data["samples_ms"] = [0.25]
        self.digest = sha(self.path.read_bytes())

    def test_new_proposal_and_restore_require_the_same_complete_preflight(self):
        args = (self.cases, self.path, self.digest, self.controls)
        raw = propose(*args, int(time.time()) + 3600)
        assignments, book = restore(raw, sha(raw), *args)
        self.assertEqual(book.protocol, sha(raw))
        self.assertEqual(len(assignments), 12)
        self.assertEqual(json.loads(raw)["installation"]["evidence"], self.digest)
        self.assertRaises(BoundaryLost, propose, *args, int(time.time()) - 1)
        self.assertRaises(BoundaryLost, preflight, self.cases, self.path, "f"*64)
        self.cases.manifest["comparison"]["native"] = False
        self.assertRaises(BoundaryLost, restore, raw, sha(raw), *args)

    def test_identity_change_during_preflight_rejects_even_identical_bytes(self):
        revision, clean, files = self.state
        replacement = {k: (v[0], v[1], v[2]+1, v[3]) for k, v in files.items()}
        with patch("protocol.source_pin", side_effect=[self.state, (revision, clean, replacement)]):
            self.assertRaises(BoundaryLost, preflight, self.cases, self.path, self.digest)

        def swap_record():
            copy = self.path.with_suffix(".copy")
            copy.write_bytes(self.path.read_bytes())
            copy.chmod(0o600)
            copy.replace(self.path)
            return self.state

        with patch("protocol.source_pin", side_effect=swap_record):
            self.assertRaises(BoundaryLost, preflight, self.cases, self.path, self.digest)
        self.assertEqual(sha(self.path.read_bytes()), self.digest)


class FakeWitness:
    """A test double with a single externally selected schedule per installation."""

    def __init__(self, manifest, pin):
        self.subject = manifest, pin
        self.head = genesis(manifest, pin)
        self.lock = threading.Lock()
        self.approved = set()

    def issue(self, a, index=0, *, outcome="completed", evidence=None, **amend):
        decision = dict(protocol=self.subject[1], position=index, prior=self.head,
                        attempt=a.attempt, recipient=a.recipient, outcome=outcome,
                        evidence=evidence or key(a.attempt))
        decision.update(amend)
        item = dict(decision=decision, receipt=key(str(uuid4())))
        self.approved.add(canonical(item))
        return item

    def confirm(self, manifest, pin, raw):
        return self.subject == (manifest, pin) and raw in self.approved

    def current(self, manifest, pin):
        return self.head if (manifest, pin) == self.subject else None

    def advance(self, manifest, pin, head, data):
        with self.lock:
            if self.current(manifest, pin) != head:
                return False
            self.head = sha(data)
            return True


class Attempts(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.folder = base / "slots"
        expires = int(time.time()) + 3600
        self.items = [Assignment(s, str(uuid4()), str(uuid4()), expires) for s in schedule()]
        self.manifest = "1"*64
        inputs = {f"trial{i}{suffix}/adlb.json": key([i, suffix])
                  for i in (1, 2) for suffix in ("", "_twin")}
        cases = SimpleNamespace(check=lambda: None, pins=(self.manifest, "2"*64),
                                manifest=dict(binary="3"*64, revision="4"*64, inputs=inputs))
        record = base / "synthetic-record"
        record.write_bytes(b"example")
        checked = dict(evidence=sha(record.read_bytes()), revision="4"*64, source="5"*64,
                       manifest=self.manifest, reference="2"*64, worker="3"*64)
        controls = {k: key(k) for k in CONTROLS}
        self.options = dict(cases=cases, record=record, evidence_digest=checked["evidence"], controls=controls)
        self.enterContext(patch("protocol.preflight", return_value=checked))
        self.raw = proposal(cases, checked, controls, self.items)
        self.pin = sha(self.raw)
        self.witness = FakeWitness(self.manifest, self.pin)
        save(self.folder, self.raw, self.pin)
        self.log = self.open()
        self.one = self.log.assignments[0]

    def open(self):
        return Slots(self.folder, self.pin, self.witness, **self.options)

    def test_prospective_rubric_is_pinned_and_cannot_reinterpret_an_older_schedule(self):
        packet = json.loads(self.raw)
        self.assertEqual(packet["version"], 2)
        self.assertEqual(packet["rubric"], asdict(rubric()))
        _, ledger = restore(self.raw, self.pin, **self.options)
        self.assertEqual(ledger.protocol, self.pin)
        for s in ledger.slots:
            ledger.missing(s)
        seal = ledger.seal()
        self.assertEqual(seal.rubric, rubric())
        self.assertEqual(seal.protocol, self.pin)
        historical = dict(packet, version=1)
        del historical["rubric"]
        for alternate in (historical, dict(packet, rubric=dict(packet["rubric"], version=1)),
                          dict(packet, rubric=dict(packet["rubric"], sha256="e"*64))):
            raw = canonical(alternate)
            self.assertRaises(BoundaryLost, restore, raw, sha(raw), **self.options)

    def test_all_claims_survive_restart_and_match_scoring(self):
        ledger = validate_assignments(self.items)
        for i, item in enumerate(self.items):
            log = self.open()
            a = log.assignments[i]
            self.assertEqual(a.attempt, ledger.attempt(item.slot))
            log.claim(a)
            log.active(a)
            replay = self.open()
            self.assertRaises(BoundaryLost, replay.claim, replay.assignments[i])
            log.close(a, self.witness.issue(a, i))
            self.assertRaises(BoundaryLost, log.active, a)
        self.assertRaises(BoundaryLost, self.open().claim, self.one)
        self.assertRaises(FileExistsError, save, self.folder, self.raw, self.pin)

    def test_ambiguous_start_spent_without_reconstruction(self):
        self.log.claim(self.one)
        restarted = self.open()
        self.assertRaises(BoundaryLost, restarted.active, restarted.assignments[0])
        restarted = self.open()
        a = restarted.assignments[0]
        self.assertRaises(BoundaryLost, restarted.close, a, self.witness.issue(a))
        for i in (0, 1):
            restarted = self.open()
            self.assertRaises(BoundaryLost, restarted.claim, restarted.assignments[i])

    def test_receipt_changed_during_head_check(self):
        self.log.claim(self.one)
        def alter(*args):
            path = self.folder / "00"
            path.write_bytes(path.read_bytes() + b" ")
            return self.witness.head
        with patch.object(self.witness, "current", alter):
            self.assertRaises(BoundaryLost, self.log.active, self.one)
        self.assertTrue(self.log.halted)

    def test_prior_entry_replaced_during_append(self):
        self.log.claim(self.one)
        original = self.witness.advance
        def substitute(*args):
            path = self.folder / "00"
            copy = self.folder.parent / "other"
            copy.write_bytes(path.read_bytes())
            copy.replace(path)
            return original(*args)
        with patch.object(self.witness, "advance", substitute):
            self.assertRaises(BoundaryLost, self.log.close, self.one, self.witness.issue(self.one))
        self.assertTrue(self.log.halted)

    def test_same_bytes_replaced_immediately_before_close(self):
        self.log.claim(self.one)
        self.log.active(self.one)
        path = self.folder / "00"
        copy = self.folder.parent / "replacement"
        copy.write_bytes(path.read_bytes())
        copy.replace(path)
        self.assertRaises(BoundaryLost, self.log.close, self.one, self.witness.issue(self.one))
        self.assertTrue(self.log.halted)
        self.assertFalse((self.folder / "01").exists())

    def test_forked_copy_is_not_the_controller(self):
        self.log.claim(self.one)
        with patch("slots.os.getpid", return_value=self.log.owner+1):
            self.assertRaises(BoundaryLost, self.log.active, self.one)
        self.assertTrue(self.log.halted)

    def test_one_exercise_per_live_claim(self):
        self.log.claim(self.one)
        exercise = object()
        self.log.attach(self.one, exercise)
        self.assertRaises(BoundaryLost, self.log.attach, self.one, object())
        self.assertIs(self.log.bound, exercise)
        self.log.close(self.one, self.witness.issue(self.one))
        self.assertIsNone(self.log.bound)
        self.assertRaises(BoundaryLost, self.log.attach, self.one, object())

    def test_concurrent_claim_has_one_winner(self):
        logs = [self.log, self.open()]
        def attempt(log):
            try:
                log.claim(log.assignments[0])
                return True
            except BoundaryLost:
                return False
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(pool.map(attempt, logs)), 1)

    def test_claim_loss_or_unacknowledged_durable_write(self):
        with patch.object(self.witness, "advance", return_value=False):
            self.assertRaises(BoundaryLost, self.log.claim, self.one)
        self.assertRaises(BoundaryLost, self.open)
        self.assertRaises(BoundaryLost, self.log.active, self.one)

    def test_lost_reply_after_witness_commit(self):
        original = self.witness.advance
        def drop(*args):
            self.assertTrue(original(*args))
            raise TimeoutError
        with patch.object(self.witness, "advance", drop):
            self.assertRaises(TimeoutError, self.log.claim, self.one)
        self.assertRaises(BoundaryLost, self.open().claim, self.one)
        self.assertRaises(BoundaryLost, self.log.active, self.one)

    def test_rollback_on_either_side(self):
        prior = self.witness.head
        self.log.claim(self.one)
        tip = self.witness.head
        self.witness.head = prior
        self.assertRaises(BoundaryLost, self.open)
        self.witness.head = tip
        (self.folder / "00").unlink()
        self.assertRaises(BoundaryLost, self.open)
        self.assertRaises(BoundaryLost, self.log.active, self.one)

    def test_missing_witness_or_expiry_stops_active_session(self):
        self.log.claim(self.one)
        with patch.object(self.witness, "current", return_value=None):
            self.assertRaises(BoundaryLost, self.log.active, self.one)
        self.assertRaises(BoundaryLost, self.log.active, self.one)
        self.assertRaises(BoundaryLost, self.log.close, self.one, self.witness.issue(self.one))

    def test_expires_while_awaiting_witness(self):
        self.log.claim(self.one)
        def block(*args):
            self.log.deadline = time.monotonic()
            return self.witness.head
        with patch.object(self.witness, "current", block):
            self.assertRaises(BoundaryLost, self.log.active, self.one)
        self.assertTrue(self.log.halted)

    def test_restoring_the_log_cannot_unstop_an_invocation(self):
        self.log.claim(self.one)
        path = self.folder / "00"
        initial = path.read_bytes()
        path.write_bytes(initial + b" ")
        self.assertRaises(BoundaryLost, self.log.active, self.one)
        path.write_bytes(initial)
        self.assertRaises(BoundaryLost, self.log.active, self.one)
        self.assertRaises(BoundaryLost, self.open().claim, self.one)

    def test_order_identity_and_frozen_mapping(self):
        changed = replace(self.one, attempt=str(uuid4()))
        self.assertRaises(BoundaryLost, self.log.claim, changed)
        fresh = self.open()
        self.assertRaises(BoundaryLost, fresh.claim, fresh.assignments[1])
        self.assertRaises(BoundaryLost, validate_assignments,
                          [replace(self.one, recipient=self.items[1].attempt), *self.items[1:]])
        for i, field in enumerate(("purpose", "reduced", "binding", "boolean", "budget", "recipient")):
            alternate = json.loads(self.raw)
            if field == "purpose":
                alternate["purpose"] = "private-preflight"
            elif field == "reduced":
                del alternate["controls"]
            elif field == "binding":
                alternate["assignments"][0]["binding"] = key("other")
            elif field == "boolean":
                alternate["version"] = True
            elif field == "budget":
                alternate["limits"]["requests"] += 1
            else:
                alternate["assignments"][0]["recipient"] = str(uuid4())
            path = self.folder.parent / f"reassigned-{i}"
            wire = canonical(alternate)
            save(path, wire, sha(wire))
            witness = FakeWitness(self.manifest, sha(wire))
            self.assertRaises(BoundaryLost, Slots, path, sha(wire), witness, **self.options)

    def test_substitution_and_ambiguous_end(self):
        self.log.claim(self.one)
        os.link(self.folder / "00", self.folder.parent / "copy")
        self.assertRaises(BoundaryLost, self.log.active, self.one)

    def test_stop_is_durable_and_blocks_successor(self):
        self.log.claim(self.one)
        self.log.close(self.one, self.witness.issue(self.one, outcome="stopped"))
        self.assertEqual(json.loads((self.folder / "01").read_bytes())["state"], "stopped")
        self.assertRaises(BoundaryLost, self.open)
        self.assertRaises(BoundaryLost, self.log.claim, self.log.assignments[1])

    def test_no_unreviewed_closure_or_reused_evidence(self):
        self.log.claim(self.one)
        self.log.close(self.one, self.witness.issue(self.one))
        second = self.log.assignments[1]
        self.log.claim(second)
        wrong = self.witness.issue(second, 1, evidence=key(self.one.attempt))
        self.assertRaises(BoundaryLost, self.log.close, second, wrong)
        self.assertRaises(BoundaryLost, self.open().claim, self.one)

    def test_receipt_requires_independent_confirmation(self):
        self.log.claim(self.one)
        receipt = self.witness.issue(self.one)
        self.witness.approved.clear()
        self.assertRaises(BoundaryLost, self.log.close, self.one, receipt)
        self.assertFalse((self.folder / "01").exists())

    def test_receipt_cannot_rebind_a_decision(self):
        self.log.claim(self.one)
        receipt = self.witness.issue(self.one, recipient=self.items[1].recipient)
        self.assertRaises(BoundaryLost, self.log.close, self.one, receipt)

    def test_lost_close_acknowledgement_requires_both_matching_records(self):
        self.log.claim(self.one)
        receipt = self.witness.issue(self.one)
        advance = self.witness.advance
        def drop(*args):
            self.assertTrue(advance(*args))
            raise TimeoutError
        with patch.object(self.witness, "advance", drop):
            self.assertRaises(TimeoutError, self.log.close, self.one, receipt)
        self.assertRaises(BoundaryLost, self.log.claim, self.log.assignments[1])
        with patch.object(self.witness, "confirm", return_value=False):
            self.assertRaises(BoundaryLost, self.open)
        restarted = self.open()
        restarted.claim(restarted.assignments[1])
        self.assertEqual(len(list(self.folder.iterdir())), 4)


if __name__ == "__main__":
    os.umask(0o077)
    unittest.main()
