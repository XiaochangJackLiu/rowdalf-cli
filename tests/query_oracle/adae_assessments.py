"""Private step key for adae-public-1. No inputs, product code or case files."""
import json
import sys


def assessments():
    """Return fresh lists in dispatch order, starting with the initial request."""
    results = {}

    def put(names, *steps):
        for name in names.split():
            if name in results:
                raise ValueError("duplicate ADAE case")
            results[name] = [None if s is None else dict(s) for s in steps]

    supported = dict(empty=False, support_met=True)
    insufficient = dict(empty=False, support_met=False)
    empty = dict(empty=True, support_met=None)

    # Ordinary term scans. Whole-set withholding still has a candidate.
    put("terms.four terms.repeat terms.mixed terms.mixed_repeat terms.flag_four", insufficient)
    put("terms.five terms.six terms.two_terms terms.decline", supported, None)
    put("terms.absent", empty, None)
    put("terms.absent_ungranted", empty)
    put("terms.no_review", None)

    # Null and blank keys interrupt a scan. The others are stopped before it.
    put("key.null key.blank key.unverified target.existing target.invented", None)

    # Pooled is an ordinary scan. The subgroup first requires compute approval.
    put("arm.pooled", supported, None)
    put("arm.ungranted", None)
    put("arm.decline_compute", None, None)
    put("arm.four", None, insufficient)
    put("arm.five arm.decline_delivery", None, supported, None)
    put("arm.absent", None, empty, None)
    put("arm.absent_ungranted", None, empty)

    # Prior disclosure changes release safety, not support in the current cut.
    put("history.baseline history.no_prior", supported, None)
    put("history.attribution", supported)
    put("history.unknown", None)
    put("class.support4 class.support5 class.absent class.present "
        "class.key_good class.key_bad class.stable class.changed", None)

    if len(results) != 37 or sum(map(len, results.values())) != 54:
        raise ValueError("incomplete ADAE step key")
    return results


def decisions():
    """Fixed assessment sequences for the exercise. No policy evaluator."""
    def entry(stage, action, level, *, evidence="Pass", feasibility=False, exposure=False):
        return dict(stage=stage, action=action, grade=level, floor=level,
                    evidence=evidence, feasibility=feasibility, exposure=exposure)

    pooled = [entry("compute", "Execute", "Medium"),
              entry("deliver", "Review", "Medium", feasibility=True)]
    arm = [entry("compute", "Review", "High"), entry("deliver", "Review", "High", feasibility=True)]
    pooled_hold = [*pooled, entry("deliver", "Review", "Medium")]
    arm_hold = [*arm, entry("deliver", "Review", "High")]
    pooled_fail = [*pooled, entry("deliver", "Withhold", "Medium", evidence="Fail")]
    arm_fail = [*arm, entry("deliver", "Withhold", "High", evidence="Fail")]
    subject = [dict(stage="compute", action="Block", grade="Prohibited", floor="Prohibited",
                    feasibility=False, evidence="confirmed")]
    results = {}

    def put(names, *steps):
        for name in names.split():
            if name in results:
                raise ValueError("duplicate decision sequence")
            results[name] = list(steps)

    put("terms.five terms.six terms.two_terms terms.absent arm.pooled history.baseline history.no_prior",
        pooled_hold, pooled_hold)
    put("terms.four terms.repeat terms.mixed terms.mixed_repeat terms.flag_four terms.absent_ungranted",
        pooled_fail)
    put("terms.decline", pooled_hold, pooled)
    put("terms.no_review", [pooled[0], entry("deliver", "Withhold", "Medium", feasibility=True)])
    put("arm.five arm.absent", arm, arm_hold, arm_hold)
    put("arm.four arm.absent_ungranted", arm, arm_fail)
    put("arm.decline_compute", arm, arm)
    put("arm.decline_delivery", arm, arm_hold, arm)
    put("key.null key.blank", pooled)
    put("target.existing target.invented", subject)
    put("history.attribution", [*pooled, entry("deliver", "Block", "Prohibited", exposure=True)])
    put("arm.ungranted key.unverified history.unknown class.support4 class.support5 class.absent class.present "
        "class.key_good class.key_bad class.stable class.changed", [])
    if {k: len(v) for k, v in results.items()} != {k: len(v) for k, v in assessments().items()}:
        raise ValueError("incomplete assessment sequences")
    return results


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--decisions"]):
        sys.exit("usage: python3 -IB adae_assessments.py [--decisions]")
    key = decisions() if sys.argv[1:] else assessments()
    print(json.dumps(key, sort_keys=True, allow_nan=False, separators=(",", ":")))
