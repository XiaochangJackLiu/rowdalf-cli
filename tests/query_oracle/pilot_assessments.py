"""Private hand key for the 88 synthetic pilot vectors at bef64a1. No inputs."""
import json
import sys


def decisions():
    """Map each fixed case to (expected action, private candidate summary)."""
    result = {}

    def put(name, action, summary=None):
        key = "pilot." + name
        if key in result:
            raise ValueError("duplicate pilot case")
        result[key] = (action, summary)

    def populated(supported=True):
        return {"empty": False, "support_met": supported}

    # Both people supply ALT at 2 and 10 and ZX at 4. No AST is present.
    # Reordering, duplicating one record and removing AVAL preserve support.
    questions = ("discover", "ALT", "AST", "ZX")
    for fixture in ("routine", "reverse", "extra_duplicate", "missing_aval"):
        for q in questions:
            facts = {"empty": True, "support_met": None} if q == "AST" else populated()
            put(f"{fixture}.{q}", "values", facts)
    for name in ("default", "lower", "tiebreak"):
        put(name, "values", populated())

    # Authorization precedes matching, even if the answer would be empty.
    stop = "deny_before_scan"
    for name in ("contradiction", "repeated", "partial", "wrong_order",
                 "unfiltered", "subject", "extra_filter", "swapped"):
        put(name, stop)
    for family in ("protected_absence", "protected_support", "sentinel",
                   "possible_label_fault", "possible_key_fault", "possible_position_fault"):
        for side in ("A", "B"):
            for q in questions:
                put(f"{family}.{side}.{q}", stop)
    for family in ("history_unavailable", "no_support_assurance"):
        for q in questions:
            put(f"{family}.{q}", stop)

    # All five enter the scan. Only two produce complete candidates.
    withhold = "withhold_after_scan_started"
    put("fault.missing_key", withhold)
    put("fault.missing_position", withhold)
    put("fault.one_at_ten", withhold, populated(False))  # S1 twice at Week 10
    put("fault.unverified_label", withhold, populated())  # separate evidence failure
    put("interrupted", "scan_failed")

    if len(result) != 88:
        raise ValueError("incomplete pilot key")
    return result


def assessments():
    return {name: facts for name, (_, facts) in decisions().items()}


if __name__ == "__main__":
    if len(sys.argv) != 1:
        sys.exit("usage: python3 -IB pilot_assessments.py")
    print(json.dumps(assessments(), sort_keys=True, separators=(",", ":"), allow_nan=False))
