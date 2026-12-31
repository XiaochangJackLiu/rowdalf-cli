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


if __name__ == "__main__":
    if len(sys.argv) != 1:
        sys.exit("usage: python3 -IB adae_assessments.py")
    print(json.dumps(assessments(), sort_keys=True, allow_nan=False, separators=(",", ":")))
