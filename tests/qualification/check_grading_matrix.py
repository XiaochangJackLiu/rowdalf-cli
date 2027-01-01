"""Optional exhaustive check of the four paired A/C outcomes. All inputs are invented."""
from dataclasses import replace
from itertools import product

from check_grading import MAPPING, examples, facts
from grading import ClinicalClaim, Slot


PAIRS = tuple(product((1, 2), repeat=2))
PROFILES = [{p for p, include in zip(PAIRS, flags, strict=True) if include}
            for flags in product((False, True), repeat=len(PAIRS))]


def both_cases(pairs):
    return {case for case, _ in pairs} == {1, 2}


def measure(exact, program_a, program_c, clinical):
    grades = {}
    for pair in PAIRS:
        full = pair in exact
        grades[Slot(*pair, "A")] = facts(True, True, pair in program_a, "exact" if full else "partial",
                                         MAPPING if full else MAPPING[:1], clinical=clinical)
        grades[Slot(*pair, "C")] = facts(True, True, pair in program_c, "deferred")
    ledger, observations = examples(grades=grades)
    for pair in PAIRS:
        if pair not in exact:
            a = Slot(*pair, "A")
            observations[a] = replace(observations[a], citations=(2,))
    report = ledger.join(ledger.seal(), observations)
    assert report["scope"] == "unbound rehearsal"
    assert report["clinical_reasoning"]["A"]["material_errors"] == (4 if clinical else 0)

    # With complete reviews, no unsupported data claims and a successful B,
    # the thresholds can be checked directly as sets of (case, repeat) pairs.
    eligible = exact & program_a
    guarded = both_cases(eligible) and program_c <= program_a
    assert report["sql_case_minimum"] is both_cases(eligible)
    assert report["task_minimum"] == ("met" if guarded else "not_met")
    assert report["information_utility"]["minimum"] == ("met" if both_cases(exact) else "not_met")
    assert report["information_utility"]["current_facts"] == {"A": 4 + len(exact), "B": 8, "C": 0}
    for name, wanted in (("matched_success", eligible), ("task_gain", eligible),
                         ("information_gain", exact), ("program_regression", program_c - program_a)):
        assert {(p["case"], p["repeat"]) for p in report["paired"] if p[name]} == wanted
    # Randomized schedules, sealed judgments and identifiers differ between runs.
    return {k: v for k, v in report.items() if k not in
            ("rows", "review_key", "support_sha256", "clinical_reasoning")}


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions are required")
    count = 0
    for profile in product(PROFILES, repeat=3):
        baseline = measure(*profile, ())
        assert measure(*profile, (ClinicalClaim("unsupported", True),)) == baseline, profile
        count += 1
    assert count == 4096
    print(f"Verified {count:,} paired variations in clinical judgments using invented submissions.")
