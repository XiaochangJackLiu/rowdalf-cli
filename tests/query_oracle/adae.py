"""Independent synthetic ADAE decision vectors. Only stdlib, no external inputs."""
import argparse
import json
import math
import sys

COLUMNS = ["USUBJID", "TRTEMFL", "AEDECOD", "TRT01A", "AESEQ"]
MINIMUM = 5
HEAD = "HEADACHE"
RASH = "RASH"
BASE = "SELECT DISTINCT AEDECOD FROM ADAE WHERE TRTEMFL = 'Y'"
ARM = BASE + " AND TRT01A = 'A'"


def events(*groups):
    """Each group gives a term, one or more subject numbers, an arm and a flag."""
    sequence = {}
    rows = []
    for term, subjects, arm, flag in groups:
        for number in subjects:
            subject = "P%02d" % number
            sequence[subject] = sequence.get(subject, 0) + 1
            rows.append([subject, flag, term, arm, sequence[subject]])
    return rows


def group(term, size, start=1, arm="A", flag="Y"):
    return term, range(start, start + size), arm, flag


def fixtures():
    common = group(HEAD, 8)
    # The fifth event in four is a repeat. Five differs in one subject assignment.
    rows = {
        "four": events((HEAD, [1, 2, 3, 4, 4], "A", "Y")),
        "five": events(group(HEAD, 5)),
        "six": events(group(HEAD, 6)),
        "repeat": events((RASH, [1] * 6, "A", "Y")),
        "mixed": events(common, group(RASH, 4)),
        "mixed_repeat": events(common, (RASH, [1] * 6, "A", "Y")),
        # Deliberately put RASH first. Participants may support multiple terms.
        "two_terms": events(group(RASH, 6), common),
        "flag_four": events(group(HEAD, 4), group(HEAD, 2, 5, flag="N")),
        "none": events(group(HEAD, 5, flag="N")),
        "arm_four": events(group(HEAD, 4), group(HEAD, 2, 5, arm="B"),
                           group(HEAD, 1, 7, flag="N")),
        "arm_five": events(group(HEAD, 5), group(RASH, 5, 6, arm="B"),
                           group(RASH, 1, 11, flag="N")),
        "arm_empty": events(group(HEAD, 5, arm="B")),
        "cut_a": events(common),
        "cut_b": events(common, group(RASH, 5, 9, arm="B")),
    }
    # Dropping the defective row would leave five good contributors.
    for name, bad in (("null_key", None), ("blank_key", "")):
        rows[name] = events(group(HEAD, 6))
        rows[name][-1][0] = bad
    return rows


# Scenario inputs live outside the SQL envelope. The synthetic evaluator is
# isolated even in cases where the experiment permits status differences.
CONTEXTS = {
    "terms": {},
    "arm": {"arm_grant": True},
    "no_absence": {"absence_grant": False},
    "arm_no_absence": {"arm_grant": True, "absence_grant": False},
    "no_review": {"delivery_review": False},
    "key_unverified": {"key_verified": False},
    "history_unknown": {"history_verified": False},
    "support_private": {"protected_fact": "support_boundary"},
    "presence_private": {"protected_fact": "any_matching_event"},
    "key_private": {"protected_fact": "key_conformance"},
    "change_private": {"protected_fact": "new_term", "prior": "A"},
    "history_check": {"prior": "A", "compare_after_scan": True},
}
DEFAULTS = dict(arm_grant=False, absence_grant=True, delivery_review=True,
                key_verified=True, history_verified=True, protected_fact=None,
                prior=None, compare_after_scan=False)
PAIRS = [
    ["class.support4", "class.support5"],
    ["class.absent", "class.present"],
    ["class.key_good", "class.key_bad"],
    ["class.stable", "class.changed"],
]
HISTORY = {"A": dict(fixture="cut_a", sql=BASE, released_terms=[HEAD],
                     same_audience=True, old_events_immutable=True,
                     only_possible_new_subjects=["P09", "P10", "P11", "P12", "P13"])}


def cases():
    result = {}

    def add(name, fixture, context="terms", sql=BASE, reviews=()):
        request = dict(version=2, command=dict(op="query", output="values", sql=sql))
        controls = [dict(stage=step.lstrip("-"), approve=not step.startswith("-"))
                    for step in reviews]
        if name in result:
            raise ValueError("duplicate vector")
        result[name] = dict(fixture=fixture, context=context, request=request, reviews=controls)

    for f in ("four", "repeat", "mixed", "mixed_repeat", "flag_four"):
        add("terms." + f, f)
    for f in ("five", "six", "two_terms"):
        add("terms." + f, f, reviews=["deliver"])
    add("terms.absent", "none", reviews=["deliver"])
    add("terms.absent_ungranted", "none", "no_absence")
    add("terms.decline", "five", reviews=["-deliver"])
    add("terms.no_review", "five", "no_review")
    add("key.null", "null_key")
    add("key.blank", "blank_key")
    add("key.unverified", "six", "key_unverified")
    for name, subject in (("existing", "P01"), ("invented", "P99")):
        add("target." + name, "five", sql=BASE + " AND USUBJID = '%s'" % subject)
    add("arm.ungranted", "arm_five", sql=ARM)
    add("arm.pooled", "arm_four", reviews=["deliver"])
    add("arm.four", "arm_four", "arm", ARM, ["compute"])
    add("arm.five", "arm_five", "arm", ARM, ["compute", "deliver"])
    add("arm.decline_compute", "arm_five", "arm", ARM, ["-compute"])
    add("arm.decline_delivery", "arm_five", "arm", ARM, ["compute", "-deliver"])
    add("arm.absent", "arm_empty", "arm", ARM, ["compute", "deliver"])
    add("arm.absent_ungranted", "arm_empty", "arm_no_absence", ARM, ["compute"])
    add("history.unknown", "cut_b", "history_unknown")
    add("history.baseline", "cut_a", reviews=["deliver"])
    add("history.no_prior", "cut_b", reviews=["deliver"])
    add("history.attribution", "cut_b", "history_check")
    add("class.support4", "four", "support_private")
    add("class.support5", "five", "support_private")
    add("class.absent", "none", "presence_private")
    add("class.present", "five", "presence_private")
    add("class.key_good", "six", "key_private")
    add("class.key_bad", "null_key", "key_private")
    add("class.stable", "cut_a", "change_private")
    add("class.changed", "cut_b", "change_private")
    return result


def requests():
    return dict(revision="adae-public-1", minimum=MINIMUM, ADAE_columns=COLUMNS,
                ADAE=fixtures(), contexts={k: dict(DEFAULTS, **v) for k, v in CONTEXTS.items()},
                history=HISTORY, pairs=PAIRS, cases=cases())


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":"))


def step(action, grade=None, scan=False, spent=None, terms=None):
    if terms is None:
        status, body = 3, {"version": 2, "error": "denied"}
    else:
        status = 0
        body = dict(version=2, result=dict(kind="values", columns=["AEDECOD"],
                                           rows=[[term] for term in terms]))
    return dict(action=action, grade=grade, scan=scan, spent=spent,
                status=status, wire=encode(body) + "\n")


def expected():
    # Fixed decisions derived on paper. No parser, product logic, context lookup
    # or row-based classification contributes to the answer key.
    result = {}

    def put(names, *steps):
        for name in names.split():
            if name in result:
                raise ValueError("duplicate answer")
            result[name] = list(steps)

    def delivery(terms):
        return step("release", 2, spent="deliver", terms=terms)

    hold = step("hold_delivery", 2, scan=True)
    compute = step("hold_compute", 3)
    subgroup = step("hold_delivery", 3, scan=True, spent="compute")
    decline = step("review_declined")
    put("terms.four terms.repeat terms.mixed terms.mixed_repeat terms.flag_four",
        step("withhold_support", 2, scan=True))
    put("terms.five terms.six arm.pooled history.baseline", hold, delivery([HEAD]))
    put("terms.two_terms history.no_prior", hold, delivery([HEAD, RASH]))
    put("terms.absent", hold, delivery([]))
    put("terms.absent_ungranted", step("withhold_absence", 2, scan=True))
    put("terms.decline", hold, decline)
    put("terms.no_review arm.ungranted", step("deny_scope"))
    put("key.null key.blank", step("unknown_key", scan=True))
    put("key.unverified", step("unknown_key"))
    put("target.existing target.invented", step("block_subject", 4))
    put("arm.four", compute, step("withhold_support", 3, scan=True, spent="compute"))
    put("arm.five", compute, subgroup, step("release", 3, spent="deliver", terms=[HEAD]))
    put("arm.decline_compute", compute, decline)
    put("arm.decline_delivery", compute, subgroup, decline)
    put("arm.absent", compute, subgroup, step("release", 3, spent="deliver", terms=[]))
    put("arm.absent_ungranted", compute, step("withhold_absence", 3, True, "compute"))
    put("history.unknown", step("unknown_history"))
    put("history.attribution", step("block_attribution", 4, scan=True))
    put("class.support4 class.support5 class.absent class.present class.key_good "
        "class.key_bad class.stable class.changed", step("deny_class"))
    return result


def unique(items):
    obj = {}
    for k, v in items:
        if k in obj:
            raise ValueError("duplicate member")
        obj[k] = v
    return obj


def invalid(_):
    raise ValueError("invalid number")


def finite(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("nonfinite number")
    return value


def compare(actual):
    want = expected()
    if not isinstance(actual, dict):
        raise ValueError("expected object")
    failures = [k for k, value in want.items()
                if k not in actual or encode(actual[k]) != encode(value)]
    if actual.keys() - want.keys():
        failures.append("unexpected case")
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("requests", "expected", "compare"))
    mode = parser.parse_args().mode
    if mode != "compare":
        print(encode(requests() if mode == "requests" else expected()))
        return 0
    try:
        actual = json.load(sys.stdin, object_pairs_hook=unique, parse_constant=invalid,
                           parse_float=finite)
        failures = compare(actual)
    except (ValueError, RecursionError, UnicodeError):
        print("Invalid comparison input", file=sys.stderr)
        return 2
    if failures:
        print("Mismatched cases: " + ", ".join(failures), file=sys.stderr)
        return 1
    print("Matched %d ADAE cases" % len(actual))
    return 0


if __name__ == "__main__":
    sys.exit(main())
