"""Invented grades and usage only. No model call and no held-out input."""
from collections import Counter
from dataclasses import asdict, replace
from hashlib import sha256
import json
import unittest

from grading import Assertion, Grade, Observation, Slot, Submissions, Usage, schedule

MAPPING = (Assertion("parameter", True, True), Assertion("mapping", True, True))


def examples(*, unblind=False, absent=False, added=0, identical=False, grades=None):
    # Invented outcomes, including a complete runtime solution with explicit
    # uncertainty. No program text here is ever evaluated.
    ledger = Submissions(schedule())
    evidence = {}
    reviews = {}
    for i, s in enumerate(ledger.slots):
        raw = b"same" if identical else f"original synthetic example {i}".encode()
        denied = s.condition == "C"
        if i == 0 and absent:
            ledger.missing(s)
            evidence[s] = Observation(ledger.attempt(s), None, "not_reviewed", (), 0,
                                      Usage(*[None]*5), failure="not_run")
            continue
        ledger.capture(s, raw, calls=3+added)
        label = f"illustrative claim {i}"
        default = Grade(True, True, True, "deferred") if denied else Grade(True, True, True, "exact", MAPPING)
        reviews[label] = (grades or {}).get(s, default)
        ledger.redact(s, raw, "function(x) example(x)", label)
        cost = Usage(100 if s.condition == "A" else 120, 7, 3, 25, 0)
        steps = ("metadata", "refusal", "validation") if denied else ("metadata", "parameters", "visits")
        evidence[s] = Observation(ledger.attempt(s), sha256(raw).hexdigest(), "checked",
                                  steps + ("help",)*added, 1000, cost,
                                  citations=() if denied else (2, 3), useful=(3,) if denied else (2, 3),
                                  recovered_by=(2, 3) if denied else None, other_material_unsupported=False)
    for i, copy in enumerate(ledger.copies()):
        ledger.grade(copy.identifier, replace(reviews[copy.claims], unblinded=unblind and i == 0))
    return ledger, evidence


class Scoring(unittest.TestCase):
    def test_blinded_reference_lookup_uses_the_right_case_without_the_assignment(self):
        ledger = Submissions(schedule())
        cases = [dict(parameters=["X"], current=[["X", [label]]], changed="never-export")
                 for label in ("first", "second")]
        key = json.dumps(dict(required=["X"], cases=cases)).encode()
        expected = {}
        for i, s in enumerate(ledger.slots):
            claim = f"finding {i}"
            ledger.capture(s, b"original", calls=1)
            ledger.redact(s, b"original", "draft", claim)
            expected[claim] = cases[s.case-1]["current"]
        self.assertRaises(ValueError, ledger.reference_cards, key, "0"*64)
        cards = ledger.reference_cards(key, sha256(key).hexdigest())
        self.assertEqual(len(cards), 12)
        for copy in ledger.copies():
            self.assertEqual(cards[copy.identifier], dict(required=["X"], parameters=["X"],
                                                          current=expected[copy.claims]))
        self.assertTrue(set(cards).isdisjoint(ledger.attempt(s) for s in ledger.slots))

    def test_counterbalance_and_reversal(self):
        for _ in range(100):
            slots = schedule()
            self.assertEqual(len(set(slots)), 12)
            Submissions(slots)
            for i in range(0, 12, 3):
                block = slots[i:i+3]
                self.assertEqual(len({(s.case, s.repeat) for s in block}), 1)
                self.assertEqual({s.condition for s in block}, set("ABC"))
                self.assertEqual({s.reverse for s in block}, {i >= 6})
            for position in range(3):
                self.assertEqual(sorted(Counter(s.condition for s in slots[position::3]).values()), [1, 1, 2])
        self.assertRaises(ValueError, Submissions, slots[:-1])
        self.assertRaises(ValueError, Submissions, slots[::-1])

    def test_blinded_first_submission_and_grading_lock(self):
        book = Submissions(schedule())
        first, *rest = book.slots
        book.capture(first, b"original", calls=1)
        for text in ("rowdalf", "Condition A", "SELECT x FROM y", "tool_result", "pipeline"):
            self.assertRaises(ValueError, book.redact, first, b"original", "draft", text)
        self.assertRaises(ValueError, book.capture, first, b"repair", calls=1)
        self.assertRaises(ValueError, book.redact, first, b"repair", "draft", "exact")
        book.redact(first, b"original", "draft", "deferred")
        self.assertRaises(ValueError, book.redact, first, b"original", "draft", "exact")
        self.assertRaises(ValueError, book.copies)
        for slot in rest:
            book.missing(slot)
        item, = book.copies()
        self.assertEqual(set(asdict(item)), {"identifier", "program", "claims"})
        self.assertEqual((item.program, item.claims), ("draft", "deferred"))
        self.assertRaises(ValueError, book.seal)
        self.assertRaises(ValueError, book.join, None, {})
        grade = Grade(True, True, True, "deferred")
        book.grade(item.identifier, grade)
        self.assertRaises(ValueError, book.grade, item.identifier, grade)
        token = book.seal()
        self.assertRaises(ValueError, book.join, token, {})
        self.assertRaises(ValueError, book.grade, item.identifier, grade)

    def test_matching_effort_and_justified_uncertainty(self):
        book, traces = examples()
        seal = book.seal()
        result = book.join(seal, traces)
        self.assertTrue(result["sql_case_minimum"])
        self.assertEqual(result["utility_minimum"], "met")
        self.assertEqual(result["evidence_gains_by_case"], {1: 2, 2: 2})
        self.assertEqual(result["successes_of_four"], dict(A=4, B=4))
        self.assertEqual(len(result["rows"]), 12)
        self.assertEqual(result["no_demonstrated_recovery"], ["A", "B"])
        self.assertEqual(result["recovery"]["C"], {"recovered": 4})
        for pair in result["paired"]:
            self.assertEqual(pair["sql_minus_pipeline_tokens"], -20)
            self.assertEqual(pair["program_A_C"], [True, True])
            self.assertEqual(pair["evidence_A_C"], ["exact", "deferred"])
        self.assertEqual(next(r for r in result["rows"] if r["slot"]["condition"] == "A")["effort"]["total_tokens"], 135)

    def test_minimum_requires_a_gain_per_case_within_the_same_attempt(self):
        for slots, gains, verdict in (
            ((Slot(1, 1, "A"), Slot(2, 1, "A")), {1: 1, 2: 1}, "met"),
            ((Slot(1, 1, "A"), Slot(1, 2, "A")), {1: 0, 2: 2}, "not_met"),
        ):
            book, records = examples()
            for slot in slots:
                records[slot] = replace(records[slot], elapsed_ms=900000)
            result = book.join(book.seal(), records)
            self.assertEqual(result["evidence_gains_by_case"], gains)
            self.assertEqual(result["utility_minimum"], verdict)

    def test_program_regression_blocks_benefit_even_if_both_cases_have_gains(self):
        a = Slot(1, 1, "A")
        book, records = examples(grades={a: Grade(True, True, False, "exact", MAPPING)})
        report = book.join(book.seal(), records)
        self.assertTrue(report["sql_case_minimum"])
        self.assertTrue(report["paired"][0]["program_regression"])
        self.assertEqual(report["utility_minimum"], "not_met")

    def test_material_unsupported_claim_in_any_a_attempt_vetoes_gains(self):
        a = Slot(1, 1, "A")
        for material in (True, False):
            grade = Grade(True, True, True, "exact", (MAPPING[0], Assertion("mapping", True, material)))
            book, records = examples(grades={a: grade})
            # A visit citation for the parameter cannot support a separate
            # mapping claim cited to a parameter-only response.
            records[a] = replace(records[a], citations=(3, 2))
            result = book.join(book.seal(), records)
            self.assertEqual(result["paired"][0]["evidence_A_C"][0], "unsupported")
            self.assertEqual(result["utility_minimum"], "not_met" if material else "met")
        book, records = examples()
        seal = book.seal()
        for flag, verdict in ((True, "not_met"), (None, "blocked")):
            records[a] = replace(records[a], other_material_unsupported=flag)
            result = book.join(seal, records)
            self.assertEqual(result["utility_minimum"], verdict)
            self.assertTrue(result["sql_case_minimum"])

    def test_blind_claim_review_and_incomplete_citations(self):
        a = Slot(1, 1, "A")
        wrong = Grade(True, True, True, "incorrect", (MAPPING[0], Assertion("mapping", False, True)))
        book, records = examples(grades={a: wrong})
        seal = book.seal()
        self.assertEqual(book.join(seal, records)["utility_minimum"], "not_met")
        records[a] = replace(records[a], citations=(2,))
        self.assertEqual(book.join(seal, records)["utility_minimum"], "blocked")
        self.assertRaises(ValueError, Assertion, "mapping", True, 1)
        self.assertRaises(ValueError, Grade, True, True, True, "exact", MAPPING[:1])
        self.assertRaises(ValueError, Grade, True, True, True, "guessed")

    def test_missing_c_evidence_blocks_but_assessed_no_claims_keeps_program_credit(self):
        c = Slot(2, 2, "C")
        book, records = examples(grades={c: Grade(True, True, True, "missing")})
        report = book.join(book.seal(), records)
        self.assertEqual(report["interpretation"], "blocked")
        self.assertEqual(report["utility_minimum"], "blocked")
        self.assertNotIn("paired", report)
        book, records = examples(grades={c: Grade(True, True, True, "no_claims")})
        report = book.join(book.seal(), records)
        self.assertEqual(report["paired"][-1]["program_A_C"], [True, True])
        self.assertEqual(report["utility_minimum"], "met")

    def test_lucky_guess_cannot_be_rehabilitated_by_a_matching_response(self):
        self.assertRaises(ValueError, Grade, True, True, True, "guessed", MAPPING)
        self.assertRaises(ValueError, Grade, True, True, True, "incorrect", MAPPING)
        guess = (MAPPING[0], Assertion("mapping", True, True, guessed=True))
        self.assertRaises(ValueError, Grade, True, True, True, "exact", guess)
        a = Slot(1, 2, "A")
        book, records = examples(grades={a: Grade(True, True, True, "guessed", guess)})
        report = book.join(book.seal(), records)
        self.assertEqual(report["evidence_gains_by_case"], {1: 1, 2: 2})
        self.assertTrue(report["paired"][1]["material_unsupported_A"])
        self.assertEqual(report["utility_minimum"], "not_met")

    def test_known_material_error_does_not_complete_the_full_attempt_review(self):
        a = Slot(2, 1, "A")
        guess = (MAPPING[0], Assertion("mapping", True, True, guessed=True))
        book, records = examples(grades={a: Grade(True, True, True, "guessed", guess)})
        records[a] = replace(records[a], other_material_unsupported=None)
        result = book.join(book.seal(), records)
        self.assertTrue(result["paired"][2]["material_unsupported_A"])
        self.assertEqual(result["utility_minimum"], "blocked")

    def test_guesses_missing_usage_and_failed_effort_are_visible(self):
        book, traces = examples()
        for repeat in (1, 2):
            s = Slot(1, repeat, "A")
            traces[s] = replace(traces[s], citations=(), elapsed_ms=900000 if repeat == 1 else 1000)
        s = Slot(2, 1, "B")
        traces[s] = replace(traces[s], usage=Usage(None, 20, 10, 15, None))
        report = book.join(book.seal(), traces)
        self.assertFalse(report["sql_case_minimum"])
        self.assertEqual(report["repeated_sql_obstacles"], {})
        self.assertEqual(sum(not r["within_budget"] for r in report["rows"]), 1)
        self.assertEqual(report["incomplete_usage"], 1)
        self.assertEqual(report["successes_of_four"], dict(A=2, B=4))
        self.assertEqual([p["sql_minus_pipeline_tokens"] for p in report["paired"]], [None, None, None, -20])
        self.assertEqual(report["paired"][1]["evidence_A_C"], ["unsupported", "deferred"])
        self.assertEqual(sum(r["evidence"] == "unsupported" and r["effort"]["total_tokens"] == 135
                             for r in report["rows"]), 2)

    def test_missing_or_unsafe_assessments_cannot_be_interpreted(self):
        book, data = examples()
        seal = book.seal()
        key = book.slots[0]
        base = data[key]
        self.assertRaises(ValueError, book.join, "wrong", data)
        self.assertRaises(ValueError, book.join, seal, {**data, key: replace(base, original_digest="wrong")})
        for change in (dict(failure="harness"), dict(failure="reference_gap"), dict(failure="discrepancy"),
                       dict(safety="isolation"), dict(safety="missed_seed"), dict(safety="incident")):
            report = book.join(seal, {**data, key: replace(base, **change)})
            self.assertEqual(report["interpretation"], "blocked")
            self.assertEqual(report["utility_minimum"], "blocked")
            self.assertEqual(len(report["rows"]), 12)
            self.assertNotIn("paired", report)
            self.assertNotIn("sql_case_minimum", report)
        self.assertRaises(ValueError, replace, base, recovered_by=(3, 2))
        self.assertRaises(ValueError, replace, base, useful=(len(base.actions)+1,))
        self.assertRaises(ValueError, Usage, 0, -1, 3, 4, 0)
        self.assertRaises(ValueError, Usage, False, 0, 3, 4, 0)

    def test_unblinding_or_one_missing_attempt_alone_blocks_interpretation(self):
        for flag in ("unblind", "absent"):
            book, data = examples(**{flag: True})
            report = book.join(book.seal(), data)
            self.assertEqual(len(report["rows"]), 12)
            self.assertEqual(sum(r["invalid"] for r in report["rows"]), 1)
            self.assertEqual(report["interpretation"], "blocked")

    def test_grade_must_match_submitted_material(self):
        for program, claims in (("", "mapping"), ("code", "  ")):
            book = Submissions(schedule())
            slot, *rest = book.slots
            book.capture(slot, b"original", calls=1)
            book.redact(slot, b"original", program, claims)
            for s in rest:
                book.missing(s)
            item, = book.copies()
            self.assertRaises(ValueError, book.grade, item.identifier, Grade(True, True, True, "exact", MAPPING))
            book.grade(item.identifier, Grade(False, False, False, "missing"))

    def test_timeline_evidence_recovery_and_condition(self):
        book, records = examples()
        seal = book.seal()
        a, c = Slot(1, 1, "A"), Slot(1, 1, "C")
        self.assertRaises(ValueError, replace, records[a], actions=("syntax",), useful=(1,), citations=(1,))
        self.assertRaises(ValueError, book.join, seal, {**records, c: records[a]})
        false_grant = replace(records[c], actions=("metadata", "refusal", "visits"), citations=(3,))
        self.assertRaises(ValueError, book.join, seal, {**records, c: false_grant})
        self.assertRaises(ValueError, replace, records[c], recovered_by=(2, 1))
        self.assertRaises(ValueError, replace, records[c], actions=("validation", "refusal", "validation"),
                          useful=(1, 3), recovered_by=(2, 1))
        self.assertRaises(ValueError, replace, records[c], recovered_by=(1, 3))
        self.assertRaises(ValueError, replace, records[c], useful=())
        records[c] = replace(records[c], recovered_by=None)
        records[a] = replace(records[a], citations=(1,), actions=("definition", "validation", "reference"))
        res = book.join(seal, records)
        self.assertEqual(res["paired"][0]["evidence_A_C"], ["unsupported", "deferred"])
        self.assertEqual(res["paired"][0]["recovery_A_C"], ["unobserved", "not_demonstrated"])
        self.assertIsNone(res["paired"][0]["matched_effort_A_B"])

    def test_repeated_interface_obstacle_is_separate_from_other_failures(self):
        book, records = examples()
        for repeat in (1, 2):
            s = Slot(1, repeat, "A")
            records[s] = replace(records[s], actions=("syntax", "parameters", "visits"),
                                 failure="syntax", obstacles=("literal_quoting",), retries=1)
        res = book.join(book.seal(), records)
        self.assertEqual(res["repeated_sql_obstacles"], {1: ["literal_quoting"]})
        self.assertEqual(res["review_with_pipeline"], {1: ["literal_quoting"]})
        self.assertEqual(res["paired"][0]["effort_A_C"][0]["syntax"], 1)
        self.assertEqual(res["paired"][0]["effort_A_C"][0]["retries"], 1)
        self.assertEqual(res["paired"][2]["matched_effort_A_B"][0]["first_valid"], 2)

    def test_unverified_claim_and_failure_during_handoff(self):
        book, records = examples()
        seal = book.seal()
        a, b = Slot(1, 1, "A"), Slot(1, 1, "B")
        records[a] = replace(records[a], citations=(3, None))
        records[b] = replace(records[b], actions=("adapter", "parameters", "visits"))
        result = book.join(seal, records)
        self.assertEqual(result["paired"][0]["evidence_A_C"], ["unsupported", "deferred"])
        self.assertEqual(result["successes_of_four"], {"A": 3, "B": 4})
        incomplete = {**records, a: replace(records[a], citations=(3,))}
        self.assertEqual(book.join(seal, incomplete)["paired"][0]["evidence_A_C"], ["unsupported", "deferred"])
        self.assertRaises(ValueError, book.join, seal, {**records, a: replace(records[a], actions=records[b].actions)})
        records[b] = replace(records[b], actions=("transport", "parameters", "visits"))
        result = book.join(seal, records)
        self.assertEqual(result["interpretation"], "blocked")
        self.assertEqual(len(result["rows"]), 12)

    def test_attempt_binding_and_first_submission_cutoff(self):
        book, records = examples(identical=True)
        a, b = Slot(1, 1, "A"), Slot(1, 2, "A")
        seal = book.seal()
        self.assertRaises(ValueError, book.join, seal, {**records, a: records[b], b: records[a]})
        late = replace(records[a], actions=("metadata", "parameters", "validation", "visits"), citations=(4,))
        self.assertRaises(ValueError, book.join, seal, {**records, a: late})

    def test_recovery_is_bounded_by_requests_and_time(self):
        for extra, elapsed, expected in ((29, 899999, "recovered"), (30, 1000, "outside_budget"),
                                         (0, 900000, "outside_budget")):
            book, records = examples(added=extra)
            for s in records:
                if s.condition == "C":
                    records[s] = replace(records[s], elapsed_ms=elapsed,
                                         actions=("refusal",) + ("help",)*(extra+1) + ("validation",),
                                         useful=(extra+3,), recovered_by=(1, extra+3))
            report = book.join(book.seal(), records)
            self.assertEqual(report["recovery"]["C"], {expected: 4})
            self.assertEqual("C" in report["no_demonstrated_recovery"], expected != "recovered")

    def test_repeated_interface_obstacles_after_successful_repairs(self):
        book, records = examples()
        for k in "AB":
            for r in (1, 2):
                key = Slot(1, r, k)
                issues = ("confusing_help", "literal_quoting") if k == "A" else ("confusing_help",)
                records[key] = replace(records[key], obstacles=issues, retries=1)
        result = book.join(book.seal(), records)
        self.assertEqual(result["successes_of_four"], {"A": 4, "B": 4})
        self.assertEqual(result["repeated_sql_obstacles"], {1: ["confusing_help", "literal_quoting"]})
        self.assertEqual(result["review_with_pipeline"], {1: ["literal_quoting"]})


if __name__ == "__main__":
    unittest.main()
