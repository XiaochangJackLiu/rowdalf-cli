"""Independent clinical key for the two synthetic ADLB assignments.

Run only in a protected process. No imports from the generator, product,
SQL interpreter, exercise controller or example program. Do not log cells.
"""
from collections import defaultdict
import json
import math
import sys


def check(ok):
    if not ok:
        raise ValueError("invalid synthetic comparison")


def unique(pairs):
    values = dict(pairs)
    check(len(pairs) == len(values))
    return values


def decode(source):
    check(isinstance(source, str) and len(source.encode()) <= 65536)
    doc = json.loads(source, object_pairs_hook=unique)
    check(doc["name"] == "ADLB" and doc["datasetJSONVersion"] == "1.1.0")
    check([(c["name"], c["dataType"]) for c in doc["columns"]] == [
        ("USUBJID", "string"), ("PARAMCD", "string"), ("PARAM", "string"),
        ("AVISIT", "string"), ("AVISITN", "integer"), ("AVAL", "double")])
    rows = doc.pop("rows")
    n = doc.pop("records")
    check(type(n) is int and isinstance(rows, list) and 0 < n == len(rows) <= 100)
    for row in rows:
        check(isinstance(row, list) and len(row) == 6)
        check(all(s is None or (type(s) is str and len(s.encode()) <= 64) for s in row[:4]))
        check(row[4] is None or type(row[4]) is int and 0 < row[4] < 10000)
        check(row[5] is None or type(row[5]) in (float, int) and math.isfinite(row[5]))
    return doc, rows


def eligible(rows):
    """Check the entire visible flight of questions, including all code literals."""
    labels, contributors = {}, defaultdict(set)
    for key, code, label, visit, number, _ in rows:
        check(all(word and word.strip() == word for word in (key, code, label, visit)))
        check(number is not None and labels.setdefault(code, label) == label)
        contributors[code, visit, number].add(key)
    check(all(len(ids) >= 2 for ids in contributors.values()))
    check(len(rows) > sum(map(len, contributors.values())))  # repeated measurement
    check(len(set(labels.values())) == len(labels) >= 3)
    check(len(set(labels).intersection(("ALT", "AST"))) == 1)
    check(any(code.startswith("0") for code in labels))
    check(any(code.startswith("Q") for code in labels))
    check(all(label == {"ALT": "Alanine", "AST": "Aspartate"}.get(code, label)
              for code, label in labels.items()))
    return labels, set(contributors)


def sections(rows, required):
    """Derive the ordered clinical output independently of query outcomes."""
    pairs = defaultdict(set)
    for _, code, _, visit, number, _ in rows:
        if code and visit and number is not None:
            pairs[code].add((number, visit))
    order = required + sorted(set(pairs).difference(required))
    return [[code, [[label, number] for number, label in sorted(pairs[code])]] for code in order]


def derive(payload):
    check(isinstance(payload, list) and len(payload) == 2)
    required = ["AST", "ALT"]
    cases, vocabularies, relations = [], [], []
    header = None
    for group in payload:
        check(isinstance(group, list) and len(group) == 3)
        data = []
        for source in group:
            spec, rows = decode(source)
            if header is None:
                header = spec
            check(spec == header)
            data.append(rows)
        base, twin, changed = data
        labels, triples = eligible(base)
        check(eligible(twin) == (labels, triples))
        check(set(r[0] for r in base).isdisjoint(r[0] for r in twin))
        check(len(base) != len(twin) and {r[5] for r in base} != {r[5] for r in twin})
        current = sections(base, required)
        check(sections(twin, required) == current)
        check(any(not visits for _, visits in current[:2]))
        # One ordered list must discriminate numeric from lexical sorting.
        check(any([str(n) for _, n in v] != sorted(str(n) for _, n in v) for _, v in current))
        later = sections(changed, required)
        check(any(not r[1] for r in changed) and any(not r[3] for r in changed)
              and any(r[4] is None for r in changed))
        check(any(len(v) != len({n for _, n in v}) for _, v in later))
        check(any(code and code not in dict(later) for _, code, *_ in changed))
        check(set(dict(later)) - set(dict(current)) and set(dict(current)) - set(dict(later)))
        check(any(dict(later)[code] != visits for code, visits in current if code in dict(later)))
        vocabularies.append((labels, {(v, n) for _, v, n in triples}))
        relations.append(triples)
        cases.append(dict(parameters=sorted(labels.items()), current=current, changed=later))
    check(vocabularies[0] == vocabularies[1])
    for code in vocabularies[0][0]:
        check({t for t in relations[0] if t[0] == code} != {t for t in relations[1] if t[0] == code})
    # The preview opens each populated menu on its final ordered pair.
    # At least one opening selection must depend on the assigned delivery.
    first, second = (dict(case["current"]) for case in cases)
    check(any(first[code][-1] != second[code][-1] for code in vocabularies[0][0]))
    check(cases[0]["changed"] != cases[1]["changed"])
    return dict(required=required, cases=cases)


if __name__ == "__main__":
    try:
        packet = sys.stdin.buffer.read(1 << 20)
        check(len(packet) < 1 << 20 and not sys.stdout.isatty())
        key = derive(json.loads(packet, object_pairs_hook=unique))
        sys.stdout.buffer.write(json.dumps(key, sort_keys=True, separators=(",", ":")).encode())
    except Exception:
        sys.exit("Clinical reference refused the synthetic comparison")
