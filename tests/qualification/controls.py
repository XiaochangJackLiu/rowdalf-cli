"""Failure injection against a private installed worker, using synthetic data only."""
from concurrent.futures import ThreadPoolExecutor
import contextlib
import fcntl
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
import unittest
from unittest.mock import patch
import uuid

from driver import Audience, Blocked, CLEAN, DEFINITION, DENIED, ORGANIZATION, WORKSPACE, encode, proof
from driver import write_secure
from install import digest, sha
from fixtures import FORMATS, oracle
from compare import expected_bytes

BOOK = oracle("requests")["cases"]
VISITS = encode(BOOK["pilot.routine.ALT"]["request"])
SUCCESS = expected_bytes(oracle("expected", "--suite", "pilot")["pilot.routine.ALT"])
REVIEW = (DEFINITION.replace("compute_floor = 1", "compute_floor = 3")
          .replace("_review = false", "_review = true")
          .replace("adlb-synthetic-1", "adlb-review-control"))
DENIAL = (3, DENIED)


def scans(study):
    return sum(r["Finish"]["receipt"]["scan_started"]
               for r in study.records() if "Finish" in r)


def reconcile_injected_stop(study, fault):
    """Test supervisor only. Unknown interruptions always require independent investigation."""
    with study.fence.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        assert fault in ("compute", "assess", "commit", "handoff", "during_write", "confirm_hold",
                         "reject:handoff", "reject:confirm_hold")
        assert study.injected_stop == fault
        assert not study.suspended.exists() and not (study.root / "state/suspended").exists()
        assert digest(study.file) == study.deployment["content"]
        for name in ("config", "organization", "clinical"):
            assert digest(study.root / (name + ".toml")) == study.deployment[name]
        pending = json.loads(study.interlock.read_bytes())
        assert set(pending) == {"previous", "call"}
        ledger = study.root / "state/audience.sqlite3"
        head = dict(revision=0, chain=sha(("rowdalf-ledger-v1/" + study.enrollment).encode()))
        matched = False
        with contextlib.closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True)) as db:
            for revision, raw in db.execute("SELECT revision, record FROM history ORDER BY revision"):
                assert revision == head["revision"] + 1
                head = dict(revision=revision, chain=sha(encode([head["chain"], revision, sha(raw)]).encode()))
                matched |= head == pending["previous"]
        assert matched and head == study.head
        study.injected_stop = None
        write_secure(study.interlock, encode(dict(ready=head)).encode())


class Controls(unittest.TestCase):
    def test_enrollment_failure_is_diagnostic_only_and_terminal(self):
        with Audience(WORK) as study:
            competing = study.file.with_name("AdLb.XpT")
            competing.touch()
            self.assertRaises(Blocked, study.enroll)
            self.assertEqual(study.trace, ["open", "resolve"])
            self.assertEqual(study.head["revision"], 0)
            self.assertIsNone(study.authority)
            self.assertFalse(study.summaries)
            audit = (study.root / "audit/events.jsonl").read_bytes().splitlines()
            self.assertEqual([json.loads(line)["response_category"] for line in audit], ["denied"] * 2)
            self.assertFalse(any(b"resolve" in line for line in audit))
            competing.unlink()
            self.assertRaises(Blocked, study.enroll)
            self.assertEqual(study.head["revision"], 0)

    def test_binding_mismatch_after_registration_blocks_enrollment_and_restore(self):
        # These are fresh controls, never restorations of historical incidents.
        inputs = json.loads((WORK / "manifest.json").read_bytes())["inputs"]
        for suffix in ("json", "sas7bdat"):
            # Short installations include only the checked-in native examples.
            variant = "missing_aval" if f"missing_aval/adlb.{suffix}" in inputs else "public_adlb"
            for fault in (None, "lost_suspension", "lost_suspension_request"):
                with self.subTest(format=suffix, fault=fault), Audience(WORK, variant, suffix) as a:
                    backup = a.base / "prior"
                    shutil.copytree(a.root, backup)
                    before = a.head
                    ready = a.interlock.read_bytes()
                    # A stale signed cut passes file checks and managed
                    # initialization. Snapshot binding must then suspend.
                    a.deployment["binding"] = dict(a.binding, cut="stale-cut")
                    self.assertRaises(Blocked, a.worker, None, None, fault=fault)
                    self.assertEqual(a.trace, ["open", "suspend"])
                    self.assertTrue((a.root / "state/suspended").is_file())
                    self.assertEqual(a.suspended.is_file(), fault != "lost_suspension_request")
                    self.assertEqual(json.loads(a.interlock.read_bytes())["previous"], before)
                    self.assertEqual(a.head, before)
                    self.assertEqual(before["revision"], 0)
                    self.assertEqual(a.records(), [])
                    self.assertFalse(a.summaries)
                    registry = a.workspace / "state/registry.sqlite3"
                    with contextlib.closing(sqlite3.connect(registry.as_uri() + "?mode=ro", uri=True)) as db:
                        self.assertEqual(db.execute("SELECT revision FROM activations").fetchall(), [(1,)])
                        self.assertEqual(db.execute("SELECT dataset, revision FROM history").fetchall(),
                                         [("ADLB", 1)])
                        for table in ("handles", "sessions", "lineage", "tasks"):
                            self.assertIsNone(db.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone())

                    # Correcting the binding and reconnecting cannot clear a
                    # pending dispatch. Restore one side at a time, never both.
                    a.deployment["binding"] = a.binding
                    a.connect()
                    self.assertRaisesRegex(Blocked, "dispatch unresolved", a.enroll)
                    if fault == "lost_suspension_request":
                        a.root.rename(a.base / "failed-account")
                        backup.rename(a.root)
                        self.assertRaisesRegex(Blocked, "dispatch unresolved", a.enroll)
                    else:
                        a.suspended.rename(a.base / "saved-suspension")
                        write_secure(a.interlock, ready)
                        self.assertRaises(Blocked, a.enroll)
                        self.assertEqual(a.trace, ["open"])
                        self.assertEqual(a.records(), [])
                    self.assertIsNone(a.authority)
                    self.assertEqual(a.head, before)

    def study(self, *, review=False, policy=None):
        a = self.enterContext(Audience(WORK, policy=policy or (REVIEW if review else DEFINITION)))
        a.assurance["review_available"] = review
        a.enroll()
        return a

    def hold(self, stage):
        a = self.study(review=True)
        t = a.ticket(VISITS)
        self.assertEqual(a.worker(VISITS, t), DENIAL)
        self.assertEqual(scans(a), 0)
        if stage == "deliver":
            self.assertEqual(a.worker(VISITS, t, review=a.approval(t, "compute")), DENIAL)
            self.assertEqual(scans(a), 1)
        self.assertEqual(a.records()[-1], "Connected")
        return a, t

    def test_authenticated_channel_is_mandatory_for_every_verb(self):
        a = self.study()
        for args in [[], ["--workspace", WORKSPACE], ["--workspace", WORKSPACE, "worker", "x"],
                     ["admin"], ["--help"], ["--version"]]:
            proc = subprocess.run([a.binary, *args], input=VISITS.encode(), capture_output=True,
                                  cwd=a.binary.parent, env={"LANG": "C"}, timeout=4)
            self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (1, b"", b""))
        self.assertRaises(Blocked, a.ask, VISITS, fault="wrong_key")
        self.assertEqual(a.head["revision"], 1)

    def test_checked_in_representations_match_the_independent_answer(self):
        for suffix in FORMATS:
            with self.subTest(suffix=suffix), Audience(WORK, suffix=suffix) as a:
                a.enroll()
                self.assertEqual(a.ask(VISITS), SUCCESS)
                self.assertEqual(scans(a), 1)

    def test_terminology_and_observations_are_independent(self):
        expected = oracle("expected", "--suite", "pilot")
        central = ORGANIZATION + 'release=["ADLB.PARAMCD"]\n'
        for suffix in FORMATS:
            with self.subTest(suffix=suffix), Audience(WORK, suffix=suffix, organization=central) as a:
                clinical = a.root / "clinical.toml"
                clinical.write_text('''epoch=1
[defaults."ADLB.PARAMCD".domain]
id="laboratory"
source="Published synthetic specification"
version="2"
terms=[{code="ALT",meaning="Alanine"},{code="AST",meaning="Aspartate"}]
''')
                a.deployment["clinical"] = digest(clinical)
                a.enroll()
                self.assertEqual(a.ask(BOOK["pilot.routine.discover"]["request"]),
                                 expected_bytes(expected["pilot.routine.discover"]))
                for code, claim in (("ALT", "declared"), ("AST", "declared"),
                                    ("ZX", "absent_from_version")):
                    request = BOOK["pilot.routine." + code]["request"]
                    validate = dict(request, command=dict(request["command"], op="validate"))
                    status, reply = a.ask(validate)
                    self.assertEqual(status, 0)
                    self.assertEqual(json.loads(reply)["result"]["terminology"], [claim])
                    receipt = a.records()[-1]["Finish"]["receipt"]
                    self.assertFalse(receipt["scan_started"])
                    self.assertEqual(receipt["assessments"][-1]["grade"], "NoNewRisk")
                    self.assertEqual(receipt["assessments"][-1]["component"], "definition")
                    self.assertEqual(a.ask(request), expected_bytes(expected["pilot.routine." + code]))

    def test_first_invalid_ticket_cannot_pin_caller_or_cut(self):
        a = self.study()
        for change in (dict(cut="future"), dict(authority="another"), dict(snapshot="other"),
                       dict(caller="different"), dict(audience="alien"), dict(family="other")):
            t = a.ticket(VISITS, test_claims=change)
            self.assertEqual(a.worker(VISITS, t), DENIAL)
            self.assertEqual(a.worker(VISITS, t), DENIAL)
        self.assertEqual(scans(a), 0)
        self.assertEqual(a.ask(VISITS), SUCCESS)
        self.assertEqual(scans(a), 1)
        self.assertEqual(a.head["revision"], 15)

    def test_review_one_scan_one_delivery_two_authorizations(self):
        a, t = self.hold("deliver")
        decision = a.approval(t, "deliver")
        self.assertEqual(a.worker(VISITS, t, review=decision), SUCCESS)
        records = a.records()
        self.assertEqual(records[-2]["Reserve"]["delivery_request"], json.loads(decision["payload"]))
        self.assertEqual(records[-1]["Finish"]["spent"], json.loads(decision["payload"]))
        self.assertIsNone(records[-2]["Reserve"]["spent"])
        self.assertEqual(records[4]["Reserve"]["spent"]["stage"], "compute")
        self.assertEqual(records[5]["Finish"]["receipt"]["summary"],
                         dict(empty=False, support_met=True))
        self.assertEqual(a.worker(VISITS, t, review=decision), DENIAL)
        self.assertEqual(a.worker(VISITS, t), DENIAL)
        self.assertEqual(scans(a), 1)

    def test_approved_visit_cannot_outlive_a_successful_parameter_release(self):
        # Raise only the visit role. The separate parameter question must
        # succeed directly, without an intervening denial or a new approval.
        policy = (DEFINITION.replace("_review = false", "_review = true")
                  .replace("adlb-synthetic-1", "adlb-visit-review")
                  + '\n[query.role_floors]\nvisit-label = 3\n')
        name = "pilot.routine.discover"
        discovery = BOOK[name]["request"]
        expected = expected_bytes(oracle("expected", "--suite", "pilot")[name])
        self.assertEqual(expected[0], 0)
        for stage in ("compute", "deliver"):
            with self.subTest(stage=stage):
                a = self.study(review=True, policy=policy)
                t = a.ticket(VISITS)
                self.assertEqual(a.worker(VISITS, t), DENIAL)
                if stage == "deliver":
                    self.assertEqual(a.worker(VISITS, t, review=a.approval(t, "compute")), DENIAL)
                self.assertEqual(a.records()[-1], "Connected")
                auth = a.approval(t, stage)
                claim = json.loads(auth["payload"])
                self.assertEqual(claim["head"], a.head)
                previous = a.records()
                self.assertEqual(a.ask(discovery), expected)
                before = a.records()
                self.assertEqual(before[:-2], previous)
                self.assertIsNone(before[-2]["Reserve"]["spent"])
                release = before[-1]["Finish"]
                self.assertIsNone(release["spent"])
                self.assertEqual(release["outcome"]["Delivered"]["wire"].encode(), expected[1])
                self.assertTrue(a.live(t))
                self.assertEqual(a.worker(VISITS, t, review=auth), DENIAL)
                self.assertNotIn("compute", a.trace)
                self.assertEqual(a.records()[:-1], before)
                refusal = a.records()[-1]["Denial"]
                self.assertEqual(refusal["ticket"], t)
                self.assertEqual(refusal["approval"], claim)
                self.assertEqual(refusal["reason"], "review_closed")
                self.assertEqual(scans(a), 1 + int(stage == "deliver"))
                self.assertFalse(refusal["receipt"]["scan_started"])
                self.assertFalse(any(claim == r[k]["spent"] for r in a.records()
                                     for k in ("Reserve", "Finish") if k in r))

    def test_expiry_at_compute_hold_handoff_is_not_a_confirmed_denial(self):
        # Change only the simulated supervisor clock or its local deadline.
        # Do not extend or rewrite any ticket, or change the worker clock.
        for phase, fault, reason in (("handoff", "wall", "ticket expired"),
                                     ("handoff", "elapsed", "deadline elapsed"),
                                     ("confirm_hold", "wall", "ticket expired"),
                                     ("confirm_hold", "elapsed", "deadline elapsed")):
            with self.subTest(phase=phase, fault=fault):
                a = self.study(review=True)
                ticket = a.ticket(VISITS)
                key = ticket["submission"]
                saved = (a.external / key).read_bytes()

                def expire(at):
                    if at == phase:
                        self.assertTrue(a.live(ticket))
                        if fault == "wall":
                            clock.time.return_value = ticket["until"]
                            self.assertLess(time.monotonic(), a.deadlines[key])
                        else:
                            a.deadlines[key] = time.monotonic()
                            self.assertLess(time.time(), ticket["until"])

                with patch("driver.time", wraps=time) as clock:
                    with self.assertRaises(Blocked) as stop:
                        a.worker(VISITS, ticket, fault=expire)
                self.assertEqual(a.trace[-1], phase)
                self.assertEqual((a.external / key).read_bytes(), saved)
                records = a.records()
                self.assertEqual(records[-1]["Finish"]["outcome"], "HoldCompute")
                self.assertEqual(a.head["revision"], len(records))
                self.assertNotIn("Connected", records)
                self.assertEqual(scans(a), 0)
                self.assertRaisesRegex(Blocked, "dispatch unresolved", a.worker, VISITS, ticket)
                self.assertEqual(a.records(), records)
                self.assertEqual(str(stop.exception), f"supervisor rejected {phase} ({reason})")
        self.hold("compute")  # Fresh live ticket returns DENIAL and records Connected.

    def test_failed_hold_handoff_cannot_be_resumed(self):
        for stage in ("compute", "deliver"):
            for phase in ("reject:handoff", "during_write", "reject:confirm_hold", "confirm_hold"):
                with self.subTest(stage=stage, phase=phase):
                    if stage == "compute":
                        a = self.study(review=True)
                        t = a.ticket(VISITS)
                        auth = None
                    else:
                        a, t = self.hold("compute")
                        auth = a.approval(t, "compute")
                    # An injected transport stop with an otherwise live ticket
                    # must not be explained as an expiry.
                    with self.assertRaises(Blocked) as stop:
                        a.worker(VISITS, t, review=auth, fault=phase)
                    self.assertNotIn("supervisor rejected", str(stop.exception))
                    self.assertIn("Finish", a.records()[-1])
                    reconcile_injected_stop(a, phase)
                    self.assertTrue(a.live(t))
                    self.assertEqual(a.worker(VISITS, t, review=a.approval(t, stage)), DENIAL)
                    self.assertEqual(scans(a), int(stage == "deliver"))

    def test_spent_authorization_survives_restart_with_live_new_recipient(self):
        for stage in ("compute", "deliver"):
            with self.subTest(stage=stage):
                a, t = self.hold(stage)
                original = a.approval(t, stage)
                key = json.loads(original["payload"])["authorization"]
                self.assertEqual(a.worker(VISITS, t, review=original),
                                 SUCCESS if stage == "deliver" else DENIAL)
                if stage == "compute":
                    self.assertEqual(a.worker(VISITS, t, review=a.approval(t, "deliver")), SUCCESS)
                # Every dispatch reopens the worker and its ledger. Drop all
                # transient recipient state as well. There is no old ticket in
                # this new review. Only the authorization ID is reused.
                a.connect()
                a.deadlines.clear()

                def next_hold():
                    new = a.ticket(VISITS)
                    self.assertNotEqual(t["recipient"], new["recipient"])
                    self.assertNotEqual(t["submission"], new["submission"])
                    self.assertEqual(a.worker(VISITS, new), DENIAL)
                    if stage == "deliver":
                        self.assertEqual(a.worker(VISITS, new, review=a.approval(new, "compute")), DENIAL)
                    self.assertEqual(a.records()[-1], "Connected")
                    self.assertTrue(a.live(new))
                    return new

                fresh = next_hold()
                duplicate = a.approval(fresh, stage, authorization=key)
                before = scans(a)
                self.assertEqual(a.worker(VISITS, fresh, review=duplicate), DENIAL)
                refusal = a.records()[-1]["Denial"]
                self.assertEqual(refusal["reason"], "review_closed")
                self.assertEqual(refusal["approval"], json.loads(duplicate["payload"]))
                # An invalid continuation cannot establish a new cohort.
                # The preceding hold already bound this ticket and recipient.
                self.assertEqual(refusal["ticket"], fresh)
                self.assertIn("bind", a.trace)
                self.assertTrue(a.live(fresh))
                self.assertEqual(scans(a), before)
                self.assertEqual(sum(record[k]["spent"]["authorization"] == key
                                     for record in a.records() for k in ("Reserve", "Finish")
                                     if k in record and record[k]["spent"]), 1)
                # The restarted installation still accepts a fresh approval.
                fresh = next_hold()
                approved = a.worker(VISITS, fresh, review=a.approval(fresh, stage))
                if stage == "compute":
                    self.assertEqual(approved, DENIAL)
                    approved = a.worker(VISITS, fresh, review=a.approval(fresh, "deliver"))
                self.assertEqual(approved, SUCCESS)

    def test_disconnect_deadline_rejection_and_history_are_terminal(self):
        for stage in ("compute", "deliver"):
            for mode in ("lost", "new_socket", "timeout", "declined", "self", "expired",
                         "wrong_key", "wrong_stage", "prior_denial", "changed_request"):
                with self.subTest(stage=stage, mode=mode):
                    a, t = self.hold(stage)
                    valid = a.approval(t, stage)
                    approval, raw, actual = valid, VISITS, t
                    if mode == "lost":
                        a.receiver.close()
                    elif mode == "new_socket":
                        a.connect()
                    elif mode == "timeout":
                        a.deadlines[t["submission"]] = 0
                    elif mode == "declined":
                        approval = a.approval(t, stage, approve=False, reason="Declined control")
                    elif mode == "self":
                        approval = a.approval(t, stage, reviewer=t["caller"])
                    elif mode == "expired":
                        approval = a.approval(t, stage, expires=1)
                    elif mode == "wrong_key":
                        approval = proof(a.supervisor, b"rowdalf.review.v1\n", json.loads(valid["payload"]))
                    elif mode == "wrong_stage":
                        approval = a.approval(t, "deliver" if stage == "compute" else "compute")
                    elif mode == "prior_denial":
                        self.assertEqual(a.ask(BOOK["pilot.subject"]["request"]), DENIAL)
                    elif mode == "changed_request":
                        raw = VISITS.replace("ALT", "AST")
                        actual = a.ticket(raw)
                    self.assertEqual(a.worker(raw, actual, review=approval), DENIAL)
                    last = a.records()[-1]["Denial"]
                    if mode == "declined":
                        self.assertEqual(last["approval"], json.loads(approval["payload"]))
                    self.assertEqual(a.worker(VISITS, t, review=valid), DENIAL)
                    self.assertEqual(scans(a), int(stage == "deliver"))

    def test_review_cannot_override_current_exposure_or_missing_evidence(self):
        for finding, action, grade in ((dict(CLEAN, exposure=True), "Block", "Prohibited"),
                                       (dict(CLEAN, verified=False), "NeedEvidence", None)):
            a, t = self.hold("deliver")
            signed = a.approval(t, "deliver")
            self.assertEqual(a.worker(VISITS, t, review=signed, finding=finding), DENIAL)
            terminal = a.records()[-1]["Finish"]
            self.assertEqual(terminal["receipt"]["finding"], finding)
            assessment = terminal["receipt"]["assessments"][-1]
            self.assertEqual((assessment["stage"], assessment["action"], assessment["grade"]),
                             ("deliver", action, grade))
            self.assertIsNone(terminal["spent"])
            self.assertEqual(scans(a), 1)

    def test_diagnostic_revocation_hides_type_and_stale_policy(self):
        a = self.study()
        diagnostic = VISITS.replace("'ALT'", "3")
        self.assertEqual(a.ask(diagnostic), (2, b'{"error":"expected_text","version":2}\n'))
        self.assertEqual(a.records()[-1]["Denial"]["receipt"]["assessments"], [])
        for phase in ("commit", "handoff"):
            self.assertEqual(a.ask(diagnostic, fault="reject:" + phase), DENIAL)
        self.assertEqual(scans(a), 0)
        self.assertEqual(a.records()[-1]["Denial"]["reason"], "stale")

    def test_observed_revocation_cannot_be_rolled_back(self):
        for phase in ("before", "bind", "compute", "assess", "commit", "handoff"):
            with self.subTest(phase=phase):
                a = self.study()
                path = a.root / "organization.toml"
                original = path.read_bytes()

                def change(at):
                    if phase == at:
                        path.write_bytes(original.replace(b"epoch = 1", b"epoch = 2"))

                change("before")
                try:
                    self.assertEqual(a.ask(VISITS, fault=change), DENIAL)
                except Blocked:
                    self.assertNotIn(phase, ("before", "bind"))
                self.assertTrue(a.suspended.is_file())
                path.write_bytes(original)
                self.assertRaises(Blocked, a.ask, VISITS)
                if phase == "before":
                    self.assertIn("Denial", a.records()[-1])
                    self.assertIn("protected_query", (a.root / "audit/events.jsonl").read_text())

    def test_replaced_member_and_controls_stop_identically(self):
        for target in ("config.toml", "clinical.toml", "member"):
            with self.subTest(target=target):
                a = self.study()
                path = a.file if target == "member" else a.root / target
                path.write_bytes(path.read_bytes() + b" ")
                self.assertEqual(a.ask(VISITS), DENIAL)
                self.assertEqual(scans(a), 0)
                self.assertTrue(a.suspended.exists())

    def test_oversized_replacement_during_binding_suspends(self):
        a = self.study()
        original = a.file.read_bytes()

        def grow(at):
            if at == "bind":
                a.file.write_bytes(original + b" " * (1 << 20))

        self.assertEqual(a.ask(VISITS, fault=grow), DENIAL)
        self.assertTrue(a.suspended.is_file())
        self.assertTrue((a.root / "state/suspended").is_file())
        a.file.write_bytes(original)
        self.assertRaises(Blocked, a.ask, VISITS)
        self.assertEqual(scans(a), 0)

    def test_subject_prohibition_precedes_unknown_history_and_channel_denial(self):
        for flag in ("channels_safe", "prior_history"):
            with self.subTest(flag=flag), Audience(WORK) as a:
                a.assurance[flag] = False
                a.enroll()
                for op in ("query", "validate"):
                    req = BOOK["pilot.subject"]["request"]
                    data = dict(req, command=dict(req["command"], op=op))
                    self.assertEqual(a.ask(data), DENIAL)
                    record = a.records()[-1]["Denial"]
                    self.assertIn("Q04", record["receipt"]["catalog"])
                    self.assertEqual(record["receipt"]["assessments"][-1]["grade"], "Prohibited")
                    self.assertEqual(record["reason"], "prohibited")
                self.assertEqual(scans(a), 0)

    def test_uncertain_suspension_survives_restoration(self):
        a = self.study()
        before = a.interlock.read_bytes()
        old = a.file.read_bytes()
        a.file.write_bytes(old + b" ")
        self.assertRaises(Blocked, a.ask, VISITS, fault="lost_suspension")
        self.assertTrue(a.suspended.exists())
        self.assertTrue((a.root / "state/suspended").exists())
        a.file.write_bytes(old)
        self.assertRaises(Blocked, a.ask, VISITS)
        # Independently restoring just the supervisor cannot bypass the worker.
        a.suspended.rename(a.base / "suspended-backup")
        write_secure(a.interlock, before)
        self.assertRaises(Blocked, a.ask, VISITS)
        self.assertEqual(a.trace, ["open"])
        self.assertEqual(scans(a), 0)

    def test_lost_suspension_request_then_local_restore(self):
        a = self.study()
        backup = a.base / "prior"
        shutil.copytree(a.root, backup)
        head = a.head
        a.file.write_bytes(a.file.read_bytes() + b" ")
        self.assertRaises(Blocked, a.ask, VISITS, fault="lost_suspension_request")
        self.assertEqual(a.head, head)
        self.assertTrue((a.root / "state/suspended").exists())
        self.assertFalse(a.suspended.exists())
        a.root.rename(a.base / "failed-account")
        backup.rename(a.root)
        a.connect()
        a.deadlines.clear()
        self.assertRaises(Blocked, a.ask, VISITS)
        self.assertEqual(a.head, head)
        self.assertEqual(scans(a), 0)

    def test_ticket_cannot_be_rebound_before_dispatch(self):
        a = self.study()
        requests = [VISITS, VISITS.replace("ALT", "AST")]
        collision = str(uuid.uuid4())
        barrier = threading.Barrier(2)

        def issue(data):
            barrier.wait(timeout=5)
            try:
                return a.ticket(data, submission=collision)
            except Blocked:
                return None

        with ThreadPoolExecutor(2) as pool:
            tickets = list(pool.map(issue, requests))
        self.assertEqual(tickets.count(None), 1)
        loser = tickets.index(None)
        ticket = tickets[1 - loser]
        winner = requests[1 - loser]
        self.assertEqual(a.ticket(winner, submission=collision), ticket)
        self.assertRaises(Blocked, a.ticket, requests[loser], submission=collision)
        self.assertRaises(Blocked, a.worker, requests[loser], ticket)
        self.assertRaises(Blocked, a.worker, winner, dict(ticket, conversation="other"))
        self.assertEqual(a.head["revision"], 1)
        self.assertEqual(a.worker(winner, ticket)[0], 0)
        self.assertEqual(a.worker(winner, ticket), DENIAL)
        self.assertEqual(scans(a), 1)

    def test_uncertain_approval_survives_without_resend_or_reexecution(self):
        for stage in ("compute", "deliver"):
            a, t = self.hold(stage)
            decision = a.approval(t, stage)
            self.assertRaises(Blocked, a.worker, VISITS, t, review=decision, fault="compute")
            reconcile_injected_stop(a, "compute")
            reservation = a.records()[-1]["Reserve"]
            self.assertEqual(reservation["spent" if stage == "compute" else "delivery_request"],
                             json.loads(decision["payload"]))
            self.assertEqual(a.worker(VISITS, t, review=decision), DENIAL)
            self.assertEqual(a.records()[-2], "Interrupted")
            self.assertEqual(scans(a), int(stage == "deliver"))

    def test_abort_recovery_and_exactly_once_after_commit(self):
        for phase in ("compute", "assess", "commit", "handoff", "during_write"):
            with self.subTest(phase=phase):
                a = self.study()
                t = a.ticket(VISITS)
                self.assertRaises(Blocked, a.worker, VISITS, t, fault=phase)
                reconcile_injected_stop(a, phase)
                after = phase in ("handoff", "during_write")
                self.assertIn("Finish" if after else "Reserve", a.records()[-1])
                self.assertEqual(a.worker(VISITS, t), DENIAL)
                records = a.records()
                if after:
                    self.assertIn("Delivered", records[-2]["Finish"]["outcome"])
                else:
                    self.assertEqual(records[-2], "Interrupted")
                self.assertEqual(records[-1]["Denial"]["reason"], "duplicate")
                self.assertEqual(a.ask(VISITS), SUCCESS)

    def test_checkpoint_mismatch_journal_and_independent_restore(self):
        for fault in ("lost_checkpoint", "old_history", "old_head", "bad_journal"):
            with self.subTest(fault=fault):
                a = self.study()
                ledger = a.root / "state/audience.sqlite3"
                backup = a.base / "prior.sqlite3"
                head = a.head
                shutil.copyfile(ledger, backup)
                if fault == "lost_checkpoint":
                    self.assertRaises(Blocked, a.ask, VISITS, fault=fault)
                elif fault == "bad_journal":
                    with (a.root / "audit/events.jsonl").open("ab") as fp:
                        fp.write(b"incomplete")
                else:
                    self.assertEqual(a.ask(VISITS), SUCCESS)
                    if fault == "old_history":
                        shutil.copyfile(backup, ledger)
                    else:
                        a.commit_head(head)
                self.assertRaises(Blocked, a.ask, VISITS)

    def test_competing_transport_and_review_retries(self):
        for review in (False, True):
            if review:
                a, t = self.hold("deliver")
                auth = a.approval(t, "deliver")
            else:
                a = self.study()
                t, auth = a.ticket(VISITS), None
            with ThreadPoolExecutor(2) as pool:
                jobs = [pool.submit(a.worker, VISITS, t, review=auth) for _ in range(2)]
                self.assertCountEqual([job.result() for job in jobs], [SUCCESS, DENIAL])
            self.assertEqual(scans(a), 1)
            self.assertEqual(sum("Delivered" in r["Finish"]["outcome"]
                                 for r in a.records() if "Finish" in r), 1)

    def test_competing_computation_approvals(self):
        a, t = self.hold("compute")
        auth = a.approval(t, "compute")
        with ThreadPoolExecutor(2) as pool:
            jobs = [pool.submit(a.worker, VISITS, t, review=auth) for _ in range(2)]
            self.assertEqual([job.result() for job in jobs], [DENIAL, DENIAL])
        spent = [r["Reserve"]["spent"] for r in a.records() if "Reserve" in r and r["Reserve"]["spent"]]
        self.assertEqual(spent, [json.loads(auth["payload"])])
        self.assertEqual(a.worker(VISITS, t, review=a.approval(t, "deliver")), DENIAL)
        self.assertEqual(scans(a), 1)

    def test_denials_and_approvals_do_not_enter_ordinary_logs(self):
        a, t = self.hold("deliver")
        decision = a.approval(t, "deliver", approve=False, reason="review-comment-unique-marker")
        self.assertEqual(a.worker(VISITS, t, review=decision), DENIAL)
        self.assertEqual(a.ask(VISITS.replace("ALT", "private-literal-unique-marker")), DENIAL)
        path = a.root / "audit/events.jsonl"
        lines = path.read_text()
        for marker in ("unique-marker", "Week 2", "PARAMCD", "USUBJID", t["submission"],
                       t["recipient"], "reviewer", "support_met", "assessments", "denied_query"):
            self.assertNotIn(marker, lines)
        self.assertEqual(sum(json.loads(r)["op"] == "protected_query" for r in lines.splitlines()), 4)


if __name__ == "__main__":
    WORK = Path(sys.argv.pop(1)).resolve()
    unittest.main()
