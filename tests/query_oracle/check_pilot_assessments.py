"""Offline self-checks. --frozen also checks the two public oracle.py exports."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pilot_assessments import assessments, decisions
sys.path.pop(0)


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def from_cells(rows, sql):
    # Only the finite scan-eligible SQL forms. No SQL execution.
    discovery = "SELECT DISTINCT PARAMCD, PARAM FROM ADLB"
    if sql in (discovery, discovery + " ORDER BY PARAMCD, PARAM",
               "select distinct PARAMCD, PARAM from ADLB"):
        code = None
    else:
        visits = "SELECT DISTINCT AVISIT, AVISITN FROM ADLB WHERE PARAMCD = "
        forms = {visits + repr(k) + " ORDER BY AVISITN, AVISIT": k for k in ("ALT", "AST", "ZX")}
        forms[visits + "'ALT' ORDER BY AVISITN"] = "ALT"
        code = forms[sql]
    # Check *all* descriptors and identities, even on rows outside the filter.
    if any(any(v is None or v == "" for v in row[:5]) for row in rows):
        return None
    groups = {}
    for person, param, label, visit, position, _ in rows:
        if code is None or code == param:
            pair = (param, label) if code is None else (visit, position)
            groups.setdefault(pair, set()).add(person)
    support = min((len(ids) for ids in groups.values()), default=None)
    return {"empty": not groups, "support_met": None if support is None else support >= 2}


class Check(unittest.TestCase):
    def test_isolated_cli(self):
        out = subprocess.run([sys.executable, "-IB", str(HERE / "pilot_assessments.py")],
                             stdin=subprocess.DEVNULL, capture_output=True, check=True)
        self.assertEqual(out.stderr, b"")
        self.assertEqual(out.stdout.count(b"\n"), 1)
        self.assertEqual(json.loads(out.stdout, object_pairs_hook=unique), assessments())

    def test_private_schema_and_totals(self):
        result = assessments()
        self.assertEqual(len(result), 88)
        for name, facts in result.items():
            self.assertTrue(name.startswith("pilot."))
            if facts is not None:
                self.assertEqual(set(facts), {"empty", "support_met"})
                self.assertIs(type(facts["empty"]), bool)
                self.assertIs(type(facts["support_met"]), type(None) if facts["empty"] else bool)
        self.assertEqual(Counter(None if s is None else (s["empty"], s["support_met"])
                                 for s in result.values()),
                         {None: 67, (False, True): 16, (True, None): 4, (False, False): 1})
        self.assertEqual(Counter(a for a, _ in decisions().values()),
                         dict(values=19, deny_before_scan=64, withhold_after_scan_started=4,
                              scan_failed=1))

    def test_faults_and_empty(self):
        result = assessments()
        self.assertEqual(result["pilot.routine.AST"], dict(empty=True, support_met=None))
        self.assertEqual(result["pilot.fault.unverified_label"], dict(empty=False, support_met=True))
        self.assertEqual(result["pilot.fault.one_at_ten"], dict(empty=False, support_met=False))
        for case in ("fault.missing_key", "fault.missing_position", "interrupted",
                     "protected_absence.A.AST", "protected_absence.B.AST", "contradiction"):
            self.assertIsNone(result["pilot." + case])
        for q in ("ALT", "ZX", "AST", "discover"):
            for base in ("reverse", "extra_duplicate", "missing_aval"):
                self.assertEqual(result[f"pilot.{base}.{q}"], result[f"pilot.routine.{q}"])

    def test_whole_input_and_contributors(self):
        sql = "SELECT DISTINCT AVISIT, AVISITN FROM ADLB WHERE PARAMCD = 'ALT' ORDER BY AVISITN"
        a = ["a", "ALT", "Lab", "Week 2", 2, None]
        b = ["b", *a[1:]]
        other = ["b", "ZX", *b[2:]]
        self.assertIs(from_cells([a, a, other], sql)["support_met"], False)
        self.assertIs(from_cells([a, b, other], sql)["support_met"], True)
        other[4] = None
        self.assertIsNone(from_cells([a, b, other], sql))


@unittest.skipUnless("--frozen" in sys.argv, "requires frozen vectors on stdin")
class Frozen(unittest.TestCase):
    def test_frozen_exports(self):
        # Two complete JSON documents from oracle.py, in the documented order.
        text = sys.stdin.read().strip()
        book, end = json.JSONDecoder(object_pairs_hook=unique).raw_decode(text)
        key = json.loads(text[end:], object_pairs_hook=unique)
        cases = {k: v for k, v in book["cases"].items() if k.startswith("pilot.")}
        self.assertEqual(book["ADLB_columns"], "USUBJID PARAMCD PARAM AVISIT AVISITN AVAL".split())
        self.assertEqual(cases.keys(), key.keys())
        self.assertEqual(cases.keys(), assessments().keys())
        for name, (action, facts) in decisions().items():
            with self.subTest(name=name):
                case = cases[name]
                self.assertEqual(action, key[name]["action"])
                self.assertEqual(action == "values", key[name]["reply"] is not None)
                if action == "deny_before_scan":
                    self.assertIsNone(facts)
                elif case.get("fault") == "interrupt_after_first_row":
                    self.assertEqual(action, "scan_failed")
                    self.assertIsNone(facts)
                else:
                    rows = book["ADLB"][case["fixture"]]
                    self.assertEqual(from_cells(rows, case["request"]["command"]["sql"]), facts)
                    if action == "values":
                        self.assertEqual(facts["empty"], not key[name]["reply"]["result"]["rows"])
                        self.assertIsNot(facts["support_met"], False)


if __name__ == "__main__":
    if "--frozen" in sys.argv:
        sys.argv.remove("--frozen")
    unittest.main()
