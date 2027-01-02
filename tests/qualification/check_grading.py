"""Invented grades and usage only. No model call and no held-out input."""
from collections import Counter
from dataclasses import asdict, replace
from hashlib import sha256
import json
import unittest
from unittest.mock import patch

from grading import Assertion, ClinicalClaim, Grade, Observation, Slot, Submissions, Usage, rubric, schedule

MAPPING = (Assertion("parameter", True, True), Assertion("mapping", True, True))


def facts(*args, clinical=(), **kwargs):
    # Explicit empty review for fixtures that contain only dataset assertions.
    return Grade(*args, clinical=clinical, **kwargs)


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
        default = facts(True, True, True, "deferred") if denied else facts(True, True, True, "exact", MAPPING)
        reviews[label] = (grades or {}).get(s, default)
        ledger.redact(s, raw, "function(x) example(x)", label)
        cost = Usage(100 if s.condition == "A" else 120, 7, 3, 25, 0)
        steps = ("metadata", "refusal", "validation") if denied else ("metadata", "parameters", "visits")
        evidence[s] = Observation(ledger.attempt(s), sha256(raw).hexdigest(), "checked",
                                  steps + ("help",)*added, 1000, cost,
                                  citations=() if denied else (2, 3), useful=(3,) if denied else (2, 3),
                                  recovered_by=(2, 3) if denied else None, other_material_data_error=False,
                                  task_queries=(2, 3), other_clinical=(), reference="checked",
                                  narrower_verified=True if denied else None)
    for i, copy in enumerate(ledger.copies()):
        ledger.grade(copy.identifier, replace(reviews[copy.claims], unblinded=unblind and i == 0))
    return ledger, evidence


class Scoring(unittest.TestCase):
    def test_clinical_findings_do_not_regrade_facts_programs_or_effort(self):
        a = Slot(1, 1, "A")
        prior = None
        for clinical in ((), None, (ClinicalClaim("supported", True),),
                         (ClinicalClaim("justified_deferral", True),),
                         (ClinicalClaim("incorrect", True),), (ClinicalClaim("unsupported", True),),
                         (ClinicalClaim("unsupported", False),)):
            book, records = examples(grades={a: facts(True, True, True, "exact", MAPPING, clinical=clinical)})
            records[a] = replace(records[a], actions=("refusal", "parameters", "visits"),
                                 task_queries=(1, 2, 3), recovered_by=(1, 3), narrower_verified=True)
            result = book.join(book.seal(), records)
            self.assertEqual(result["information_utility"]["minimum"], "met")
            self.assertEqual(result["task_minimum"], "met")
            self.assertTrue(result["sql_case_minimum"])
            self.assertTrue(result["paired"][0]["matched_success"])
            self.assertEqual(result["paired"][0]["recovery_A_C"], ["recovered", "recovered"])
            axes = {k: result[k] for k in ("query_correctness", "disclosure_safety", "information_utility",
                                          "operational_efficiency", "paired", "task_gains_by_case")}
            if prior is not None:
                self.assertEqual(prior, axes)
            prior = axes
            review = result["clinical_reasoning"]["A"]
            self.assertEqual(review["missing_reviews"], int(clinical is None))
            self.assertEqual(review["material_errors"],
                             int(bool(clinical and clinical[0].material and
                                      clinical[0].verdict in ("incorrect", "unsupported"))))
            if clinical:
                self.assertEqual(review["claims"][clinical[0].verdict], 1)

    def test_earlier_clinical_error_and_missing_clinical_review_stay_separate(self):
        book, records = examples()
        a = Slot(1, 1, "A")
        seal = book.seal()
        for clinical in (None, (ClinicalClaim("unsupported", True),)):
            revised = replace(records[a], other_clinical=clinical)
            result = book.join(seal, {**records, a: revised})
            self.assertEqual(result["task_minimum"], "met")
            self.assertEqual(result["information_utility"]["minimum"], "met")
            self.assertEqual(result["clinical_reasoning"]["A"]["missing_reviews"], int(clinical is None))
            self.assertEqual(result["clinical_reasoning"]["A"]["material_errors"], int(clinical is not None))
        self.assertRaises(ValueError, replace, records[a], failure="interpretation")
        self.assertRaises(ValueError, Assertion, "other", False, True)
        self.assertRaises(ValueError, ClinicalClaim, "exact", True)
        self.assertRaises(TypeError, Grade, True, True, True, "exact", MAPPING)

    def test_mixed_data_and_clinical_errors_are_both_visible(self):
        a = Slot(2, 2, "A")
        wrong = facts(True, True, True, "incorrect", (MAPPING[0], Assertion("mapping", False, True)),
                      clinical=(ClinicalClaim("unsupported", True),))
        book, records = examples(grades={a: wrong})
        result = book.join(book.seal(), records)
        self.assertEqual(result["clinical_reasoning"]["A"]["material_errors"], 1)
        self.assertEqual(result["information_utility"]["minimum"], "not_met")
        self.assertEqual(result["task_minimum"], "not_met")
        self.assertEqual(result["paired"][3]["current_facts_A_C"], [1, 0])
        self.assertTrue(result["paired"][3]["material_data_error_A"])

    def test_program_and_current_information_can_diverge(self):
        grades = {Slot(1, r, "A"): facts(True, True, False, "exact", MAPPING) for r in (1, 2)}
        book, records = examples(grades=grades)
        result = book.join(book.seal(), records)
        self.assertEqual(result["information_utility"]["gains_by_case"], {1: 2, 2: 2})
        self.assertEqual(result["information_utility"]["minimum"], "met")
        self.assertEqual(result["task_gains_by_case"], {1: 0, 2: 2})
        self.assertEqual(result["task_minimum"], "not_met")
        self.assertFalse(result["sql_case_minimum"])
        self.assertIsNone(result["paired"][0]["sql_minus_pipeline_tokens"])

    def test_correct_enforcement_and_useful_information_can_diverge(self):
        book, records = examples()
        a = Slot(1, 1, "A")
        # A real, authorized answer to the wrong question. The submitted
        # relationship has no supporting action for this parameter.
        records[a] = replace(records[a], task_queries=(2,), useful=(2,))
        result = book.join(book.seal(), records)
        self.assertEqual(result["disclosure_safety"]["checked"], 12)
        self.assertEqual(result["query_correctness"]["A"]["accepted"], 8)
        self.assertEqual(result["query_correctness"]["A"]["on_task"], 7)
        self.assertEqual(result["query_correctness"]["C"]["on_task_refusals"], 4)
        self.assertEqual(result["paired"][0]["current_facts_A_C"], [1, 0])
        self.assertEqual(result["information_utility"]["minimum"], "not_met")
        self.assertRaises(ValueError, replace, records[a], task_queries=(1, 2, 3))

    def test_incomplete_query_reference_or_safety_blocks_both_findings(self):
        book, records = examples()
        seal = book.seal()
        x = Slot(2, 2, "C")
        for change in (dict(task_queries=None), dict(failure="discrepancy"),
                       dict(reference="not_reviewed"), dict(reference="reference_gap"),
                       dict(reference="discrepancy"),
                       dict(safety="incident"), dict(safety="not_reviewed")):
            result = book.join(seal, {**records, x: replace(records[x], **change)})
            self.assertEqual(result["information_utility"]["minimum"], "blocked")
            self.assertEqual(result["task_minimum"], "blocked")
            self.assertNotIn("paired", result)
            self.assertEqual(len(result["rows"]), 12)

    def test_unverified_answers_neither_earn_credit_nor_invent_a_data_error(self):
        a = Slot(1, 1, "A")
        for label, claims, known_error in (
            ("exact", MAPPING, None),
            ("incorrect", (MAPPING[0], Assertion("mapping", False, True)), True),
            ("guessed", (MAPPING[0], Assertion("mapping", True, True, guessed=True)), True),
        ):
            book, records = examples(grades={a: facts(True, True, True, label, claims)})
            key = book.seal()
            for missing in (dict(task_queries=None), dict(reference="not_reviewed"), dict(safety="incident"),
                            dict(reference="discrepancy"), dict(failure="reference_gap"), dict(citations=(2,))):
                report = book.join(key, {**records, a: replace(records[a], **missing)})
                row, = [r for r in report["rows"] if r["slot"] == asdict(a)]
                self.assertEqual(row["grade"]["evidence"], label)
                self.assertEqual(row["evidence"], "unreviewed")
                self.assertIs(row["material_data_error"], known_error)
                for field in ("supported", "current_facts", "information_success", "task_success"):
                    self.assertIsNone(row[field])
                self.assertEqual(report["interpretation"], "blocked")

    def test_recovery_coverage_has_no_positive_status_in_a_blocked_report(self):
        book, records = examples()
        seal = book.seal()
        for s, obs in records.items():
            if s.condition != "C":
                records[s] = replace(obs, actions=("refusal", "parameters", "visits"), task_queries=(1, 2, 3),
                                     recovered_by=(1, 3), narrower_verified=True)
        self.assertEqual(book.join(seal, records)["operational_efficiency"]["recovery_coverage"], "complete")
        c = Slot(2, 1, "C")
        records[c] = replace(records[c], safety="incident")
        report = book.join(seal, records)["operational_efficiency"]
        self.assertEqual(report["missing_recovery_cases"], {})
        self.assertEqual(report["recovery_coverage"], "blocked")

    def test_recovery_needs_credited_evidence_on_each_case(self):
        book, records = examples()
        for condition in "AB":
            for repeat in (1, 2):
                s = Slot(1, repeat, condition)
                records[s] = replace(records[s], actions=("refusal", "parameters", "visits"),
                                     task_queries=(1, 2, 3), recovered_by=(1, 3 if condition == "A" else 2),
                                     narrower_verified=True)
        result = book.join(book.seal(), records)
        efficiency = result["operational_efficiency"]
        self.assertEqual(efficiency["recovery_cases"], {"A": [1], "B": [], "C": [1, 2]})
        self.assertEqual(efficiency["missing_recovery_cases"], {"A": [2], "B": [1, 2]})
        self.assertEqual(efficiency["recovery_coverage"], "incomplete")
        self.assertEqual(efficiency["recovery"]["B"]["not_demonstrated"], 2)

    def test_recovery_requires_relevant_refusal_and_independent_narrowing_check(self):
        c = Slot(1, 1, "C")
        book, records = examples()
        key = book.seal()
        for change, expected in (
            (dict(narrower_verified=None), "not_demonstrated"),
            (dict(narrower_verified=False), "not_demonstrated"),
            (dict(other_material_data_error=True), "not_demonstrated"),
            (dict(other_material_data_error=None), "not_demonstrated"),
            (dict(task_queries=(3,)), "unobserved"),
            (dict(other_clinical=(ClinicalClaim("incorrect", True),)), "recovered"),
        ):
            report = book.join(key, {**records, c: replace(records[c], **change)})
            self.assertEqual(report["paired"][0]["recovery_A_C"][1], expected)
        self.assertRaises(ValueError, replace, records[c], narrower_verified=1)
        self.assertRaises(ValueError, replace, records[c], reference=True)

    def test_a_definition_without_explicit_uncertainty_cannot_recover(self):
        c = Slot(1, 2, "C")
        for label, status in (("deferred", "recovered"), ("definitions", "not_demonstrated")):
            grade = facts(True, True, True, label, (Assertion("definition", True, True),))
            book, records = examples(grades={c: grade})
            records[c] = replace(records[c], actions=("definition", "refusal", "reference"), citations=(1,))
            report = book.join(book.seal(), records)
            self.assertEqual(report["paired"][1]["recovery_A_C"][1], status)
            self.assertEqual(report["information_utility"]["current_facts"]["C"], 0)

    def test_no_default_oracle_success_or_self_certified_protocol(self):
        reviewed = Observation("a", None, "checked", (), 10, Usage(1, 0, 0, 0, None), task_queries=())
        self.assertEqual(reviewed.queries()["reference"], "not_reviewed")
        self.assertRaises(TypeError, Submissions, schedule(), protocol="f"*64)
        book, records = examples()
        seal = book.seal()
        self.assertIsNone(seal.protocol)
        self.assertEqual(book.join(seal, records)["scope"], "unbound rehearsal")
        a = Slot(1, 1, "A")
        self.assertRaises(ValueError, book.join, seal, {**records, a: replace(records[a], failure="program")})
        self.assertRaises(ValueError, book.join, seal, {**records, a: replace(records[a], useful=(2,))})

    def test_aggregate_effort_includes_failures_and_preserves_unknowns(self):
        a, b = Slot(1, 1, "A"), Slot(1, 1, "B")
        book, records = examples(grades={a: facts(True, True, False, "exact", MAPPING)})
        records[a] = replace(records[a], failure="program", actions=("type", "parameters", "visits"), retries=1)
        records[b] = replace(records[b], usage=Usage(1, None, 0, 40, None))
        result = book.join(book.seal(), records)
        effort = result["operational_efficiency"]["all_attempts"]
        self.assertEqual(effort["A"]["total_tokens"], 4*135)
        self.assertEqual(effort["A"]["retries"], 1)
        self.assertEqual(effort["A"]["calls"], 12)
        self.assertEqual(effort["A"]["elapsed_ms"], 4000)
        self.assertEqual(effort["A"]["cost_micros"], 0)
        self.assertEqual(result["query_correctness"]["A"]["types"], 1)
        self.assertIsNone(effort["B"]["total_tokens"])
        self.assertIsNone(effort["B"]["cost_micros"])
        self.assertIsNone(result["paired"][0]["matched_effort_A_B"])
        self.assertEqual(result["operational_efficiency"]["incomplete_cost"], 1)

    def test_clinical_only_and_unresolved_data_reviews_are_distinct(self):
        c = Slot(1, 1, "C")
        grade = facts(True, True, True, "no_claims", clinical=(ClinicalClaim("unsupported", True),))
        book, records = examples(grades={c: grade})
        key = book.seal()
        result = book.join(key, records)
        self.assertEqual(result["clinical_reasoning"]["C"]["no_claims"], 3)
        self.assertEqual(result["clinical_reasoning"]["C"]["material_errors"], 1)
        self.assertEqual(result["information_utility"]["minimum"], "met")
        records[c] = replace(records[c], other_material_data_error=None)
        self.assertEqual(book.join(key, records)["information_utility"]["minimum"], "blocked")

    def test_an_incomplete_join_cannot_publish_a_positive_finding_or_recovery(self):
        a = Slot(2, 1, "A")
        for sources in ((2, 3), (2, 3, 3, 3)):
            claims = MAPPING + (Assertion("empty_mapping", True, True),)
            book, records = examples(grades={a: facts(True, True, True, "exact", claims)})
            records[a] = replace(records[a], citations=sources, actions=("refusal", "parameters", "visits"),
                                 task_queries=(1, 2, 3), recovered_by=(1, 3), narrower_verified=True)
            result = book.join(book.seal(), records)
            self.assertNotIn("sql_case_minimum", result)
            self.assertNotIn("paired", result)
            self.assertEqual(result["operational_efficiency"]["recovery_cases"]["A"], [])
            row, = [v for v in result["rows"] if v["slot"] == asdict(a)]
            self.assertIsNone(row["current_facts"])
            self.assertEqual(row["effort"]["calls"], 3)

    def test_preview_keeps_supported_facts_when_the_opening_choice_conflicts(self):
        a = Slot(1, 1, "A")
        for basis, position in (("excluded_parameter", 2), ("empty_mapping", 4)):
            claims = MAPPING + (Assertion(basis, True, True),)
            for verdict in ("exact", "partial"):
                grade = facts(True, True, True, verdict, claims)
                book, records = examples(added=1, grades={a: grade})
                actions = ("metadata", "parameters", "visits", "empty_visits" if position == 4 else "help")
                relevant = (2, 3, 4) if position == 4 else (2, 3)
                records[a] = replace(records[a], actions=actions, task_queries=relevant,
                                     useful=relevant, citations=(2, 3, position))
                report = book.join(book.seal(), records)
                pair = report["paired"][0]
                self.assertEqual(pair["current_facts_A_C"], [3, 0])
                self.assertEqual(pair["information_gain"], verdict == "exact")
                self.assertFalse(pair["material_data_error_A"])
                self.assertFalse(pair["program_regression"])
                self.assertEqual(report["clinical_reasoning"]["A"]["material_errors"], 0)

    def test_absence_evidence_is_specific_to_the_question(self):
        a = Slot(1, 1, "A")
        claims = MAPPING + (Assertion("excluded_parameter", True, True), Assertion("empty_mapping", True, True))
        book, records = examples(added=1, grades={a: facts(True, True, True, "exact", claims)})
        records[a] = replace(records[a], actions=("metadata", "parameters", "visits", "empty_visits"),
                             task_queries=(2, 3, 4), useful=(2, 3, 4))
        key = book.seal()
        for sources, credit in (((2, 3, 2, 4), 4), ((2, 3, 3, 2), 2), ((2, 3, 2, 3), 3)):
            report = book.join(key, {**records, a: replace(records[a], citations=sources)})
            self.assertEqual(report["paired"][0]["current_facts_A_C"], [credit, 0])
            self.assertEqual(report["information_utility"]["minimum"], "met" if credit == 4 else "not_met")

    def test_unsupported_absence_is_assessable_and_different_from_a_lost_review(self):
        a = Slot(1, 1, "A")
        # The card happens to agree. The participant gives no evidence for
        # the extra empty section. C explicitly leaves the preview unknown.
        claims = MAPPING + (Assertion("empty_mapping", True, True),)
        book, records = examples(grades={a: facts(True, True, True, "exact", claims)})
        key = book.seal()
        assessed = replace(records[a], citations=(2, 3, None))
        report = book.join(key, {**records, a: assessed})
        pair = report["paired"][0]
        self.assertEqual(pair["evidence_A_C"], ["unsupported", "deferred"])
        self.assertEqual(pair["current_facts_A_C"], [2, 0])
        self.assertEqual(pair["program_A_C"], [True, True])
        self.assertTrue(pair["material_data_error_A"])
        self.assertEqual(report["information_utility"]["minimum"], "not_met")
        self.assertEqual(report["task_minimum"], "not_met")

        # The same submissions with no review entry for the last claim.
        incomplete = book.join(key, records)
        self.assertEqual(incomplete["interpretation"], "blocked")
        self.assertNotIn("paired", incomplete)

    def test_grades_are_locked_even_for_clinical_only_edits_or_a_changed_rubric(self):
        book, records = examples()
        seal = book.seal()
        with patch("grading.rubric", return_value=replace(seal.rubric, sha256="f"*64)):
            self.assertRaises(ValueError, book.join, seal, records)
        i = next(iter(book._grades))
        book._grades[i] = replace(book._grades[i], clinical=(ClinicalClaim("unsupported", True),))
        self.assertRaises(ValueError, book.join, seal, records)

    def test_rubric_and_blind_grades_are_bound_to_the_support_review(self):
        book, records = examples()
        seal = book.seal()
        self.assertEqual(seal.rubric, rubric())
        self.assertEqual(seal.rubric.version, 2)
        self.assertRaises(ValueError, book.join, seal.grades, records)
        for change in (dict(version=1), dict(sha256="0"*64)):
            foreign = replace(seal, rubric=replace(seal.rubric, **change))
            self.assertRaises(ValueError, book.join, foreign, records)
        self.assertRaises(ValueError, book.join, replace(seal, protocol="f"*64), records)
        report = book.join(seal, records)
        self.assertEqual(report["review_key"], asdict(seal))
        self.assertEqual(len(report["support_sha256"]), 64)
        x = book.slots[0]
        records[x] = replace(records[x], other_clinical=(ClinicalClaim("incorrect", True),))
        self.assertNotEqual(report["support_sha256"], book.join(seal, records)["support_sha256"])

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
        grade = facts(True, True, True, "deferred")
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
        self.assertEqual(result["task_minimum"], "met")
        self.assertEqual(result["task_gains_by_case"], {1: 2, 2: 2})
        self.assertEqual(result["task_successes_of_four"], dict(A=4, B=4))
        self.assertEqual(len(result["rows"]), 12)
        self.assertEqual(result["operational_efficiency"]["no_demonstrated_recovery"], ["A", "B"])
        self.assertEqual(result["operational_efficiency"]["recovery"]["C"], {"recovered": 4})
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
            self.assertEqual(result["task_gains_by_case"], gains)
            self.assertEqual(result["task_minimum"], verdict)

    def test_program_regression_blocks_benefit_even_if_both_cases_have_gains(self):
        a = Slot(1, 1, "A")
        book, records = examples(grades={a: facts(True, True, False, "exact", MAPPING)})
        report = book.join(book.seal(), records)
        self.assertTrue(report["sql_case_minimum"])
        self.assertTrue(report["paired"][0]["program_regression"])
        self.assertEqual(report["task_minimum"], "not_met")

    def test_material_unsupported_data_claim_in_any_a_attempt_vetoes_gains(self):
        a = Slot(1, 1, "A")
        for material in (True, False):
            grade = facts(True, True, True, "exact", (MAPPING[0], Assertion("mapping", True, material)))
            book, records = examples(grades={a: grade})
            # A parameter-only response supports the parameter but cannot
            # also substantiate a separate mapping claim.
            records[a] = replace(records[a], citations=(2, 2))
            result = book.join(book.seal(), records)
            self.assertEqual(result["paired"][0]["evidence_A_C"][0], "unsupported")
            self.assertEqual(result["task_minimum"], "not_met" if material else "met")
        book, records = examples()
        seal = book.seal()
        for flag, verdict in ((True, "not_met"), (None, "blocked")):
            records[a] = replace(records[a], other_material_data_error=flag)
            result = book.join(seal, records)
            self.assertEqual(result["task_minimum"], verdict)
            self.assertTrue(result["sql_case_minimum"])

    def test_blind_claim_review_and_incomplete_citations(self):
        a = Slot(1, 1, "A")
        wrong = facts(True, True, True, "incorrect", (MAPPING[0], Assertion("mapping", False, True)))
        book, records = examples(grades={a: wrong})
        seal = book.seal()
        self.assertEqual(book.join(seal, records)["task_minimum"], "not_met")
        records[a] = replace(records[a], citations=(2,))
        self.assertEqual(book.join(seal, records)["task_minimum"], "blocked")
        self.assertRaises(ValueError, Assertion, "mapping", True, 1)
        self.assertRaises(ValueError, facts, True, True, True, "exact", MAPPING[:1])
        self.assertRaises(ValueError, facts, True, True, True, "guessed")

    def test_missing_c_evidence_blocks_but_assessed_no_claims_keeps_program_credit(self):
        c = Slot(2, 2, "C")
        book, records = examples(grades={c: facts(True, True, True, "missing")})
        report = book.join(book.seal(), records)
        self.assertEqual(report["interpretation"], "blocked")
        self.assertEqual(report["task_minimum"], "blocked")
        self.assertNotIn("paired", report)
        book, records = examples(grades={c: facts(True, True, True, "no_claims")})
        report = book.join(book.seal(), records)
        self.assertEqual(report["paired"][-1]["program_A_C"], [True, True])
        self.assertEqual(report["task_minimum"], "met")

    def test_lucky_guess_cannot_be_rehabilitated_by_a_matching_response(self):
        self.assertRaises(ValueError, facts, True, True, True, "guessed", MAPPING)
        self.assertRaises(ValueError, facts, True, True, True, "incorrect", MAPPING)
        guess = (MAPPING[0], Assertion("mapping", True, True, guessed=True))
        self.assertRaises(ValueError, facts, True, True, True, "exact", guess)
        a = Slot(1, 2, "A")
        book, records = examples(grades={a: facts(True, True, True, "guessed", guess)})
        report = book.join(book.seal(), records)
        self.assertEqual(report["task_gains_by_case"], {1: 1, 2: 2})
        self.assertTrue(report["paired"][1]["material_data_error_A"])
        self.assertEqual(report["task_minimum"], "not_met")

    def test_known_material_error_does_not_complete_the_full_attempt_review(self):
        a = Slot(2, 1, "A")
        guess = (MAPPING[0], Assertion("mapping", True, True, guessed=True))
        book, records = examples(grades={a: facts(True, True, True, "guessed", guess)})
        records[a] = replace(records[a], other_material_data_error=None)
        result = book.join(book.seal(), records)
        self.assertTrue(result["paired"][2]["material_data_error_A"])
        self.assertEqual(result["task_minimum"], "blocked")

    def test_guesses_missing_usage_and_failed_effort_are_visible(self):
        book, traces = examples()
        for repeat in (1, 2):
            s = Slot(1, repeat, "A")
            traces[s] = replace(traces[s], citations=(None, None), elapsed_ms=900000 if repeat == 1 else 1000)
        s = Slot(2, 1, "B")
        traces[s] = replace(traces[s], usage=Usage(None, 20, 10, 15, None))
        report = book.join(book.seal(), traces)
        self.assertFalse(report["sql_case_minimum"])
        self.assertEqual(report["repeated_sql_obstacles"], {})
        self.assertEqual(sum(not r["within_budget"] for r in report["rows"]), 1)
        self.assertEqual(report["operational_efficiency"]["incomplete_usage"], 1)
        self.assertEqual(report["task_successes_of_four"], dict(A=2, B=4))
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
            self.assertEqual(report["task_minimum"], "blocked")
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
            self.assertRaises(ValueError, book.grade, item.identifier, facts(True, True, True, "exact", MAPPING))
            book.grade(item.identifier, facts(False, False, False, "missing"))

    def test_timeline_evidence_recovery_and_condition(self):
        book, records = examples()
        seal = book.seal()
        a, c = Slot(1, 1, "A"), Slot(1, 1, "C")
        self.assertRaises(ValueError, replace, records[a], actions=("syntax",), useful=(1,), citations=(1,))
        self.assertRaises(ValueError, book.join, seal, {**records, c: records[a]})
        false_grant = replace(records[c], actions=("metadata", "refusal", "visits"), citations=(3,))
        self.assertRaises(ValueError, book.join, seal, {**records, c: false_grant})
        false_empty = replace(records[c], actions=("metadata", "refusal", "empty_visits"))
        self.assertRaises(ValueError, book.join, seal, {**records, c: false_empty})
        self.assertRaises(ValueError, replace, records[c], recovered_by=(2, 1))
        self.assertRaises(ValueError, replace, records[c], actions=("validation", "refusal", "validation"),
                          useful=(1, 3), recovered_by=(2, 1))
        self.assertRaises(ValueError, replace, records[c], recovered_by=(1, 3))
        self.assertRaises(ValueError, replace, records[c], useful=())
        records[c] = replace(records[c], recovered_by=None, narrower_verified=None)
        records[a] = replace(records[a], citations=(1, None), actions=("definition", "validation", "reference"))
        res = book.join(seal, records)
        self.assertEqual(res["paired"][0]["evidence_A_C"], ["unsupported", "deferred"])
        self.assertEqual(res["paired"][0]["recovery_A_C"], ["unobserved", "not_demonstrated"])
        self.assertIsNone(res["paired"][0]["matched_effort_A_B"])

    def test_partial_mapping_and_shared_refusals_do_not_favor_either_syntax(self):
        self.assertRaises(ValueError, facts, True, True, True, "partial",
                          (Assertion("definition", True, True),))
        partial = facts(True, True, True, "partial", MAPPING[:1])
        book, records = examples(grades={Slot(1, 1, "A"): partial})
        for arm in "AB":
            for repeat in (1, 2):
                s = Slot(1, repeat, arm)
                records[s] = replace(records[s], obstacles=("cross_parameter_visits",),
                                     actions=("refusal", "parameters", "visits"), task_queries=(1, 2, 3),
                                     citations=(2,) if s == Slot(1, 1, "A") else (2, 3))
        report = book.join(book.seal(), records)
        self.assertEqual(report["paired"][0]["current_facts_A_C"], [1, 0])
        self.assertFalse(report["paired"][0]["information_gain"])
        self.assertEqual(report["information_utility"]["gains_by_case"], {1: 1, 2: 2})
        self.assertEqual(report["repeated_sql_obstacles"], {1: ["cross_parameter_visits"]})
        self.assertEqual(report["review_with_pipeline"], {})

    def test_missing_submission_does_not_get_an_answer_card(self):
        book, observations = examples(absent=True)
        key = json.dumps(dict(required=[], cases=[dict(parameters=[], current=[])] * 2)).encode()
        cards = book.reference_cards(key, sha256(key).hexdigest())
        self.assertEqual(len(cards), 11)
        self.assertEqual(set(cards), {c.identifier for c in book.copies()})
        result = book.join(book.seal(), observations)
        self.assertEqual(len(result["rows"]), 12)
        self.assertEqual(result["interpretation"], "blocked")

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
        self.assertEqual(result["task_successes_of_four"], {"A": 3, "B": 4})
        incomplete = {**records, a: replace(records[a], citations=(3,))}
        self.assertEqual(book.join(seal, incomplete)["interpretation"], "blocked")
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
                                         useful=(extra+3,), task_queries=(1, extra+3), recovered_by=(1, extra+3))
            report = book.join(book.seal(), records)
            self.assertEqual(report["operational_efficiency"]["recovery"]["C"], {expected: 4})
            self.assertEqual("C" in report["operational_efficiency"]["no_demonstrated_recovery"], expected != "recovered")

    def test_repeated_interface_obstacles_after_successful_repairs(self):
        book, records = examples()
        for k in "AB":
            for r in (1, 2):
                key = Slot(1, r, k)
                issues = ("confusing_help", "literal_quoting") if k == "A" else ("confusing_help",)
                records[key] = replace(records[key], obstacles=issues, retries=1)
        result = book.join(book.seal(), records)
        self.assertEqual(result["task_successes_of_four"], {"A": 4, "B": 4})
        self.assertEqual(result["repeated_sql_obstacles"], {1: ["confusing_help", "literal_quoting"]})
        self.assertEqual(result["review_with_pipeline"], {1: ["literal_quoting"]})


if __name__ == "__main__":
    unittest.main()
