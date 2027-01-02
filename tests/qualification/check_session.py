"""Private channel checks using a test witness. Never issue a participant grant."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from uuid import uuid4

from check_comparison import propose
from check_paired import DISCOVER, paired_main, request
from check_protocol import FakeWitness
from comparison import Assignment, Cases, Supervised, key, scope
from driver import Blocked
from exploration import provision
from fence import BoundaryLost
from grading import schedule
from install import digest, sha
from lesson import Lesson
from protocol import CONTROLS, proposal
from slots import Slots, save
from tutorial import call, verify_audit
from worker import sandbox


class TestDouble(FakeWitness):
    confirmed = None

    def authorized(self, manifest, pin, expected):
        return (manifest, pin) == self.subject and expected == self.confirmed


class Session(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory(dir=WORK))).resolve()
        folder = base / "attempts"
        self.cases = Cases(WORK, PIN, REF)
        record = base / "example"
        record.write_bytes(b"unscored")
        controls = {k: key(k) for k in CONTROLS}
        checked = dict(evidence=digest(record), revision=self.cases.manifest["revision"],
                       source=key("synthetic"), manifest=PIN, reference=REF, worker=self.cases.manifest["binary"])
        expires = int(time.time()) + 1500
        items = [Assignment(s, str(uuid4()), str(uuid4()), expires) for s in schedule()]
        raw = proposal(self.cases, checked, controls, items)
        pin = sha(raw)
        save(folder, raw, pin)
        self.witness = TestDouble(PIN, pin)
        # The actual full receipt cannot complete until this test exits.
        # Stub only the prerequisite and the external reviewer, never delivery.
        with patch("protocol.preflight", return_value=checked):
            self.log = Slots(folder, pin, self.witness, cases=self.cases, record=record,
                             evidence_digest=digest(record), controls=controls)
        self.connected = True

    def bind(self, index):
        a = self.log.assignments[index]
        self.log.claim(a)
        _, grant = propose(self.cases, a.slot)
        grant.update(purpose="synthetic-assessment", scope=scope(self.cases, a))
        self.witness.confirmed = key(dict(protocol=self.log.pin, claim=self.log.pending[1], grant=key(grant)))
        return Supervised(self.log, a, grant, recipient=lambda r: self.connected and r == a.recipient)

    def test_both_interfaces_and_withheld_outcome(self):
        for i in range(3):
            control = self.bind(i)
            a = control.assignment
            condition = a.slot.condition
            with Lesson(WORK, condition, case=control, reverse=a.slot.reverse) as lesson:
                self.assertTrue(lesson.skill())
                status, _ = call(lesson, query=request(condition, DISCOVER, mode="values"))
                self.assertEqual(status, 3 if condition == "C" else 0)
                self.assertTrue(all(s.supervisor.name == "assessment.pem" for s in lesson.pair.studies))
                verify_audit(lesson)
            self.log.close(a, self.witness.issue(a, i))

    def test_preflight_credentials_never_open_supervised_channel(self):
        control = self.bind(0)
        a = control.assignment
        names = control.claim(WORK, a.slot.condition, a.slot.reverse, True)
        for name, key_file in zip(names, ("supervisor.pem", "reviewer.pem"), strict=True):
            with provision(WORK, name, a.slot.condition, expires=a.expires, comparison=control) as s:
                # Inject the wrong signature after the controller has selected
                # the operational channel. The worker must independently refuse.
                from driver import proof
                def wrong_key(_actual, prefix, data):
                    return proof(WORK / "private" / key_file, prefix, data)
                with patch("driver.proof", wrong_key):
                    self.assertRaises(Blocked, s.enroll)
                self.assertEqual(s.trace, ["open"])
                self.assertEqual(s.head["revision"], 0)

    def test_ordinary_audience_cannot_select_assessment(self):
        with provision(WORK, "lesson", "A") as s:
            s.supervisor = WORK / "private/assessment.pem"
            s.deployment["assessment"] = dict(protocol=self.log.pin, confirmation=key("test"),
                                              attempt=str(uuid4()), recipient=s.recipient)
            self.assertRaises(AssertionError, s.enroll)
            self.assertEqual(s.trace, [])
            self.assertEqual(s.head["revision"], 0)

    def test_wrong_source_rejected_even_with_operational_signature(self):
        control = self.bind(0)
        a = control.assignment
        name = control.claim(WORK, a.slot.condition, a.slot.reverse, True)[0]
        with provision(WORK, name, a.slot.condition, expires=a.expires, comparison=control) as s:
            other = WORK / self.cases.manifest["fixture_root"] / "lesson/adlb.json"
            s.file.write_bytes(other.read_bytes())
            s.deployment["content"] = digest(other)
            # Exercise the independent Rust allowlist even if a trusted
            # controller mistakenly signs a correctly hashed practice file.
            with patch.object(control, "verify_study", return_value=None):
                self.assertRaises(Blocked, s.enroll)
            self.assertEqual(s.trace, ["open"])
            self.assertEqual(s.head["revision"], 0)

    def test_replacing_binding_cannot_downgrade_a_supervised_worker(self):
        control = self.bind(0)
        a = control.assignment
        name = control.claim(WORK, a.slot.condition, a.slot.reverse, True)[0]
        with provision(WORK, name, a.slot.condition, expires=a.expires, comparison=control) as s:
            s.comparison = None
            s.deployment.pop("assessment")
            self.assertRaises(AssertionError, s.enroll)
            self.assertEqual(s.trace, [])
            self.assertTrue(self.log.halted)

    def test_restored_marker_never_restores_authority(self):
        control = self.bind(0)
        a = control.assignment
        control.claim(WORK, a.slot.condition, a.slot.reverse, True)
        body = control.claimed.read_bytes()
        control.claimed.unlink()
        self.assertRaises(FileNotFoundError, control.check)
        control.claimed.write_bytes(body)
        self.assertRaises(BoundaryLost, control.check)
        self.assertTrue(self.log.halted)

    def test_marker_failure_stops_the_claim(self):
        control = self.bind(0)
        a = control.assignment
        with patch("comparison.write_secure", side_effect=OSError):
            self.assertRaises(OSError, control.claim, WORK, a.slot.condition, a.slot.reverse, True)
        self.assertTrue(self.log.halted)

    def test_one_exercise_for_pending_attempt(self):
        control = self.bind(0)
        self.assertRaises(BoundaryLost, Supervised, self.log, control.assignment, control.record(),
                          recipient=lambda _: True)
        self.assertTrue(self.log.halted)
        self.assertRaises(BoundaryLost, control.check)

    def test_recipient_loss_is_terminal_even_after_reconnect(self):
        control = self.bind(0)
        self.connected = False
        self.assertRaises(BoundaryLost, control.check)
        self.connected = True
        self.assertRaises(BoundaryLost, control.check)

    def test_reviewer_loss_is_terminal(self):
        control = self.bind(0)
        prior = self.witness.confirmed
        self.witness.confirmed = "0"*64
        self.assertRaises(BoundaryLost, control.check)
        self.witness.confirmed = prior
        self.assertRaises(BoundaryLost, control.check)

    def test_attempt_relabeling_and_preflight_marker_do_not_work(self):
        a = self.log.assignments[0]
        self.log.claim(a)
        _, grant = propose(self.cases, a.slot)
        grant.update(scope=scope(self.cases, a))
        self.witness.confirmed = key(dict(protocol=self.log.pin, claim=self.log.pending[1], grant=key(grant)))
        self.assertRaises(BoundaryLost, Supervised, self.log, a, grant, recipient=lambda _: True)
        grant.update(purpose="synthetic-assessment")
        self.assertRaises(BoundaryLost, Supervised, self.log, a, grant, recipient=lambda _: True)

    @unittest.skipUnless(sys.platform == "darwin", "macOS worker profile")
    def test_worker_cannot_read_signers_or_change_private_state(self):
        with provision(WORK, "lesson", "A") as s:
            s.enroll()
            # Use the same profile with a probe in place of the executable.
            # Only open descriptors. Do not read, write or report file contents.
            bash = Path("/bin/bash")
            prefix = sandbox(bash, s.root, s.workspace, self.cases.manifest["comparison"]["profile"])
            targets = [s.checkpoint, s.interlock, s.supervisor, s.reviewer, WORK / "private/assessment.pem",
                       WORK / "private/clinical-key.json", self.log.proposal, self.log.record,
                       WORK / "manifest.json", WORK / "private/later1/adlb.json"]
            assert all(p.is_file() for p in targets)
            script = """
              : < "$1" || exit 11
              : >> "$1" && exit 12
              : >> "$2" || exit 13
              shift 2
              for name do
                : < "$name" && exit 14
                : >> "$name" && exit 15
              done
              exit 0
            """
            result = subprocess.run([*prefix, bash, "--norc", "--noprofile", "-c", script, "probe",
                                     s.file, s.root / "audit/events.jsonl", *targets],
                                    capture_output=True, env={"LANG": "C"}, timeout=5,
                                    stdin=subprocess.DEVNULL, cwd=WORK / "installed")
            self.assertEqual(result.returncode, 0)
            self.assertFalse(result.stdout)


if __name__ == "__main__":
    os.umask(0o077)
    WORK = Path(sys.argv.pop(1)).resolve(strict=True)
    PIN, REF = sys.argv[1:3]
    del sys.argv[1:3]
    paired_main()
