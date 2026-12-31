"""Failure injection against a private installed worker, using synthetic data only."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

from driver import Audience, Blocked, CLEAN, DEFINITION, DENIED, ORGANIZATION, WORKSPACE, encode, proof
from install import digest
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


class Controls(unittest.TestCase):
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
            t = a.ticket(VISITS)
            self.assertEqual(a.worker(VISITS, dict(t, **change)), DENIAL)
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
                    self.assertRaises(Blocked, a.worker, VISITS, t, review=auth, fault=phase)
                    self.assertIn("Finish", a.records()[-1])
                    self.assertTrue(a.live(t))
                    self.assertEqual(a.worker(VISITS, t, review=a.approval(t, stage)), DENIAL)
                    self.assertEqual(scans(a), int(stage == "deliver"))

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
                        actual = dict(t, request=a.ticket(raw)["request"])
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

    def test_uncertain_suspension_survives_restoration(self):
        a = self.study()
        old = a.file.read_bytes()
        a.file.write_bytes(old + b" ")
        self.assertRaises(Blocked, a.ask, VISITS, fault="lost_suspension")
        self.assertTrue(a.suspended.exists())
        self.assertTrue((a.root / "state/suspended").exists())
        a.file.write_bytes(old)
        self.assertRaises(Blocked, a.ask, VISITS)
        # Independently restoring just the supervisor cannot bypass the worker.
        a.suspended.rename(a.base / "suspended-backup")
        self.assertRaises(Blocked, a.ask, VISITS)
        self.assertEqual(scans(a), 0)

    def test_uncertain_approval_survives_without_resend_or_reexecution(self):
        for stage in ("compute", "deliver"):
            a, t = self.hold(stage)
            decision = a.approval(t, stage)
            self.assertRaises(Blocked, a.worker, VISITS, t, review=decision, fault="compute")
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
