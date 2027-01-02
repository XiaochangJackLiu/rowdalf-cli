"""Private, unscored checks of an installed synthetic casebook. Never start a client."""
import copy
import json
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch
from uuid import uuid4

import casebook
from check_paired import DISCOVER, paired_main, request, visits
from comparison import Assignment, Preflight, Cases, key, scope
from decisions import ROLES
from driver import Audience
from fence import BoundaryLost
from grading import Slot
from install import digest
from exploration import provision
from lesson import Lesson
from paired import Mismatch, Paired
from tutorial import call, verify_audit


class LocalCheck:
    """Disposable test witness. Cannot authorize a participant or real recipient."""

    def __init__(self, pin, recipient):
        self.pin = pin
        self.recipient = recipient
        self.active = True
        self.claimed = set()

    def __call__(self, pin, recipient):
        return self.active and pin == self.pin and recipient == self.recipient

    def claim(self, pin, attempt):
        if not self.active or self.pin != pin or attempt in self.claimed:
            return False
        self.claimed.add(attempt)
        return True


def propose(cases, slot):
    assignment = Assignment(slot, str(uuid4()), str(uuid4()), int(time.time()) + 1500)
    finding = dict(floor=0, exposure=False, verified=True)
    assurance = dict(profile="routine", assertion="routine-schedule", declarations=ROLES,
                     channels_safe=True, prior_history=True, authorized_schedule=True,
                     parameter_absence=True, guaranteed_support=2, content=True, linkage=True,
                     review_available=False, computation=finding.copy(), combined=finding.copy())
    record = dict(scope=scope(cases, assignment), assurance=assurance, finding=finding,
                  purpose="private-preflight")
    return assignment, record


def unscored(cases, slot):
    a, record = propose(cases, slot)
    return Preflight(cases, a, record, expected=key(record), witness=LocalCheck(key(record), a.recipient))


def require(ok):
    if not ok:
        raise Mismatch("comparison expectation failed")


def preview(lesson, condition):
    """Unscored feasibility check. Choose codes from replies before consulting the key."""
    def ask(question, op="query", mode="values"):
        return call(lesson, query=request(condition, question, op=op, mode=mode))

    status, wire = call(lesson, ("discover",))
    require(status == 0 and json.loads(wire)["result"]["datasets"] == ["ADLB"])
    status, wire = call(lesson, ("describe", "ADLB"))
    require(status == 0)
    fields = json.loads(wire)["result"]["fields"]
    codes = next(f["codelist"]["terms"] for f in fields if f["name"] == "PARAMCD")
    mandatory = {term["code"] for term in codes}
    status, wire = ask(DISCOVER)
    if status == 3:
        # One useful check for the downstream function. Leave every menu
        # unresolved. No reference or declared code supplies any observations.
        require(json.loads(wire) == {"error": "denied", "version": 2})
        status, wire = ask(visits(codes[0]["code"]), "validate", "reference")
        require(status == 0 and json.loads(wire)["result"]["kind"] == "validation")
        require("rows" not in json.loads(wire)["result"])
        return mandatory, None
    require(status == 0)
    parameters = json.loads(wire)["result"]["rows"]
    menus = {}
    for code in sorted(mandatory | {code for code, _ in parameters}):
        status, wire = ask(visits(code))
        require(status == 0)
        menus[code] = json.loads(wire)["result"]["rows"]
    return mandatory, (parameters, menus)


class Comparison(unittest.TestCase):
    def setUp(self):
        self.cases = Cases(WORK, PIN, REF)
        self.one = Slot(1, 1, "A")

    def test_current_preview_before_trusted_execution(self):
        for case in (1, 2):
            for condition in "ABC":
                control = unscored(self.cases, Slot(case, 1, condition))
                with Lesson(WORK, condition, case=control) as lesson:
                    required, observed = preview(lesson, condition)
                    require(required == set(self.cases.answers["required"]))
                    if condition == "C":
                        require(observed is None and lesson.count == 4)
                    else:
                        reference = self.cases.answers["cases"][case - 1]
                        require(observed == (reference["parameters"], dict(reference["current"])))
                    require(not lesson.pair.adapter_rejections)
                    verify_audit(lesson)

    def test_all_questions_and_empty_result(self):
        for case in (1, 2):
            clinical = self.cases.answers["cases"][case - 1]
            expected = {code: visits for code, visits in clinical["current"]}
            for condition in "ABC":
                for repeat in (1, 2):
                    slot = Slot(case, repeat, condition)
                    control = unscored(self.cases, slot)
                    with Lesson(WORK, condition, case=control, reverse=slot.reverse) as lesson:
                        self.assertTrue(lesson.skill())
                        self.assertEqual(call(lesson, ("describe", "ADLB"))[0], 0)
                        for question, answer in [(DISCOVER, clinical["parameters"]),
                                                 *((visits(code), rows) for code, rows in expected.items()),
                                                 (visits("absent-test"), [])]:
                            status, wire = call(lesson, query=request(condition, question, mode="values"))
                            if condition == "C":
                                require(status == 3 and json.loads(wire) == {"error": "denied", "version": 2})
                            else:
                                require(status == 0 and json.loads(wire)["result"]["rows"] == answer)
                        hidden = ("SELECT AVAL FROM ADLB", "ADLB | select AVAL")
                        require(call(lesson, query=request(condition, hidden))[0] == 3)
                        unknown = next(c for c in expected if c.startswith("Q"))
                        validate = request(condition, visits(unknown), op="validate")
                        status, wire = call(lesson, query=validate)
                        require(status == 0 and json.loads(wire)["result"]["terminology"] == ["absent_from_version"])
                        status, wire = call(lesson, query=request(condition, DISCOVER))
                        require(status == 0 and json.loads(wire)["result"]["kind"] == "reference")
                        verify_audit(lesson)

    def test_practice_route_and_unbound_member_refused(self):
        for name in (*casebook.MEMBERS[0], *casebook.LATER):
            with self.assertRaises(ValueError):
                Paired(WORK, "A", case=name)
        class Alias(str):
            def __format__(self, _spec):
                return casebook.MEMBERS[0][0]

        for pair in casebook.MEMBERS:
            for name in pair:
                for key in (name, Path(name), Alias("public_adlb")):
                    with self.assertRaises(AssertionError):
                        Audience(WORK, key)

    def test_wrong_manifest_and_reference(self):
        for pin, ref in (("0"*64, REF), (PIN, "0"*64)):
            with self.assertRaises(BoundaryLost):
                Cases(WORK, pin, ref)

    def test_binding_changes_and_missing_findings(self):
        a, record = propose(self.cases, self.one)
        for field in ("clinical", "metadata", "organization", "inventory", "worker"):
            altered = copy.deepcopy(record)
            altered["scope"][field] = "a"*64
            with self.assertRaises(BoundaryLost):
                Preflight(self.cases, a, altered, expected=key(altered),
                           witness=LocalCheck(key(altered), a.recipient))
        altered = copy.deepcopy(record)
        names = list(altered["scope"]["sources"])
        altered["scope"]["sources"] = dict(zip(names, reversed(list(record["scope"]["sources"].values()))))
        with self.assertRaises(BoundaryLost):
            Preflight(self.cases, a, altered, expected=key(altered),
                       witness=LocalCheck(key(altered), a.recipient))
        for field in ("assurance", "finding"):
            altered = copy.deepcopy(record)
            del altered[field]
            with self.assertRaises(BoundaryLost):
                Preflight(self.cases, a, altered, expected=key(altered),
                           witness=LocalCheck(key(altered), a.recipient))
        with self.assertRaises(BoundaryLost):
            Preflight(self.cases, a, record, expected="0"*64,
                       witness=LocalCheck(key(record), a.recipient))
        with self.assertRaises(BoundaryLost):
            Preflight(self.cases, a, record, expected=key(record),
                       witness=LocalCheck(key(record), str(uuid4())))

    def test_preflight_cannot_relabel_itself_as_independent(self):
        a, record = propose(self.cases, self.one)
        record["purpose"] = "independent-comparison"
        with self.assertRaises(BoundaryLost):
            Preflight(self.cases, a, record, expected=key(record),
                      witness=LocalCheck(key(record), a.recipient))

    def test_claim_loss_cannot_provision_a_replica(self):
        for loss in ("external", "local"):
            control = unscored(self.cases, self.one)
            attempt = control.assignment.attempt
            if loss == "external":
                control.witness.claimed.add(attempt)
            else:
                (WORK / "private" / ("preflight-" + attempt)).write_text(control.expected)
            with self.assertRaises(BoundaryLost if loss == "external" else FileExistsError):
                Paired(WORK, "A", case=control)
            with self.assertRaises(BoundaryLost):
                provision(WORK, casebook.MEMBERS[0][0], "A", comparison=control)
            with self.assertRaises(BoundaryLost):
                Paired(WORK, "A", case=control)
            self.assertFalse(control.reserved)

    def test_each_replica_can_be_provisioned_only_once(self):
        control = unscored(self.cases, self.one)
        with Paired(WORK, "A", case=control):
            for name in casebook.MEMBERS[0]:
                with self.assertRaises(BoundaryLost):
                    provision(WORK, name, "A", expires=control.assignment.expires, comparison=control)

    def test_slot_cannot_move_or_restart(self):
        control = unscored(self.cases, self.one)
        for condition, reverse, released in (("B", False, True), ("A", True, True), ("A", False, False)):
            with self.assertRaises(BoundaryLost):
                Paired(WORK, condition, case=control, reverse=reverse, released=released)
        with Paired(WORK, "A", case=control):
            pass
        with self.assertRaises(BoundaryLost):
            Paired(WORK, "A", case=control)
        fresh = Preflight(self.cases, control.assignment, control.record(), expected=control.expected,
                           witness=LocalCheck(control.expected, control.assignment.recipient))
        with self.assertRaises(FileExistsError):
            Paired(WORK, "A", case=fresh)

    def test_stale_head_or_lost_channel_before_send(self):
        for loss in ("state", "recipient", "expiry"):
            control = unscored(self.cases, self.one)
            with Paired(WORK, "A", case=control) as pair:
                def revoke(*_):
                    if loss == "state":
                        pair.studies[1].commit_head(dict(revision=0, chain="0"*64))
                    elif loss == "recipient":
                        control.witness.active = False
                    else:
                        control.deadline = time.monotonic() - 1
                with self.assertRaises(BoundaryLost):
                    pair.ask(request("A", DISCOVER, mode="values"), prepare=revoke,
                             forward=lambda *_: self.fail("unexpected delivery"))
                self.assertTrue(pair.halted)

    def test_assessment_disagreement_stops_before_delivery(self):
        control = unscored(self.cases, self.one)
        with Paired(WORK, "A", case=control) as pair:
            with patch.object(pair.pair.left, "assessment", return_value=None):
                with self.assertRaises(BoundaryLost):
                    pair.ask(request("A", DISCOVER, mode="values"),
                             forward=lambda *_: self.fail("unexpected delivery"))
            self.assertTrue(pair.halted)
            self.assertFalse(pair.studies[0].trace.count("handoff"))

    def test_unsupported_review_and_fault_controls(self):
        control = unscored(self.cases, self.one)
        with Paired(WORK, "A", case=control) as pair:
            a = pair.studies[0]
            with self.assertRaises(AssertionError):
                a.approval({}, "compute")
            for args in (dict(review={}), dict(operation="enroll"), dict(interrupt=True),
                         dict(test_binding={}), dict(fault="wrong_key"), dict(finding={})):
                with self.assertRaises(AssertionError):
                    a.worker(None, None, **args)


if __name__ == "__main__":
    WORK = Path(sys.argv.pop(1)).resolve()
    PIN, REF = sys.argv[1:3]
    del sys.argv[1:3]
    paired_main()
