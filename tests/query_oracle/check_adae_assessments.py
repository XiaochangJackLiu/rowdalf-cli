"""Check the ADAE hand key. --frozen accepts the two public adae.py exports."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from adae_assessments import assessments, decisions
sys.path.pop(0)

BASE = "SELECT DISTINCT AEDECOD FROM ADAE WHERE TRTEMFL = 'Y'"
ARM = BASE + " AND TRT01A = 'A'"


def unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate key")
    return obj


def candidate(rows, arm=False):
    """Reconstruct the complete contributor sets independently of the hand key."""
    groups = {}
    for person, flag, term, treatment, _ in rows:
        if flag != "Y" or (arm and treatment != "A"):
            continue
        if not person or not person.strip():
            return None, None
        groups.setdefault(term, set()).add(person)
    support = all(len(ids) >= 5 for ids in groups.values()) if groups else None
    return groups, dict(empty=not groups, support_met=support)


class Checks(unittest.TestCase):
    def test_cli_and_types(self):
        run = subprocess.run([sys.executable, "-IB", str(HERE / "adae_assessments.py")],
                             stdin=subprocess.DEVNULL, capture_output=True, check=True)
        self.assertEqual(run.stderr, b"")
        self.assertEqual(run.stdout.count(b"\n"), 1)
        key = json.loads(run.stdout, object_pairs_hook=unique)
        self.assertEqual(key, assessments())
        self.assertEqual(len(key), 37)
        totals = Counter()
        for steps in key.values():
            self.assertIs(type(steps), list)
            self.assertIn(len(steps), (1, 2, 3))
            self.assertLessEqual(sum(s is not None for s in steps), 1)
            for s in steps:
                if s is None:
                    totals[None] += 1
                else:
                    self.assertEqual(set(s), {"empty", "support_met"})
                    self.assertIs(type(s["empty"]), bool)
                    self.assertIs(type(s["support_met"]), type(None) if s["empty"] else bool)
                    totals[s["empty"], s["support_met"]] += 1
        self.assertEqual(totals, {None: 34, (True, None): 4, (False, True): 10, (False, False): 6})

    def test_filter_before_support_and_no_partial_terms(self):
        rows = [[str(i), "Y", "X", "A", 1] for i in range(4)]
        rows += [["3", "Y", "X", "A", 2], ["4", "N", "X", "A", 1], ["5", "Y", "X", "B", 1]]
        self.assertIs(candidate(rows)[1]["support_met"], True)
        self.assertIs(candidate(rows, arm=True)[1]["support_met"], False)
        rows.append(["5", "Y", "Z", "B", 2])
        self.assertIs(candidate(rows)[1]["support_met"], False)
        for invalid in ("", " ", None):
            self.assertIsNone(candidate(rows + [[invalid, "Y", "X", "A", 3]])[1])

    def test_reviews_and_absence(self):
        key = assessments()
        empty = dict(empty=True, support_met=None)
        self.assertEqual(key["arm.absent"], [None, empty, None])
        self.assertEqual(key["arm.absent_ungranted"], [None, empty])
        self.assertEqual(key["terms.absent"], [empty, None])
        self.assertEqual(key["terms.absent_ungranted"], [empty])
        self.assertEqual(key["arm.decline_compute"], [None, None])
        self.assertEqual(key["arm.decline_delivery"], key["arm.five"])
        self.assertEqual(key["terms.decline"], key["terms.five"])

    def test_history_and_class(self):
        key = assessments()
        self.assertEqual(key["history.attribution"], [dict(empty=False, support_met=True)])
        self.assertEqual(key["history.no_prior"], key["history.attribution"] + [None])
        self.assertEqual(key["history.unknown"], [None])
        self.assertEqual([v for k, v in key.items() if k.startswith("class.")], [[None]] * 8)


@unittest.skipUnless("--frozen" in sys.argv, "requires public oracle exports on stdin")
class Frozen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = sys.stdin.read().strip()
        cls.book, pos = json.JSONDecoder(object_pairs_hook=unique).raw_decode(text)
        cls.answers = json.loads(text[pos:], object_pairs_hook=unique)
        cls.key = assessments()

    def test_coverage(self):
        self.assertEqual(self.book["revision"], "adae-public-1")
        self.assertEqual(self.book["minimum"], 5)
        self.assertEqual(self.book["ADAE_columns"], ["USUBJID", "TRTEMFL", "AEDECOD", "TRT01A", "AESEQ"])
        self.assertEqual(self.book["cases"].keys(), self.key.keys())
        self.assertEqual(self.answers.keys(), self.key.keys())
        for a, b in self.book["pairs"]:
            self.assertEqual(self.key[a], self.key[b])
            self.assertEqual(self.answers[a], self.answers[b])

    def test_risk_sequence_by_private_outcome(self):
        expected = decisions()
        self.assertEqual(self.answers.keys(), expected.keys())
        for name, rows in self.answers.items():
            self.assertEqual(len(expected[name]), len(rows))
            for row, stages in zip(rows, expected[name]):
                action = row["action"]
                if not stages:
                    self.assertIn(action, ("deny_class", "deny_scope", "unknown_key", "unknown_history"))
                    self.assertFalse(row["scan"])
                    continue
                self.assertEqual(stages[0]["stage"], "compute")
                if action == "block_subject":
                    self.assertEqual(len(stages), 1)
                    self.assertEqual(stages[0]["action"], "Block")
                    continue
                self.assertTrue(stages[1]["feasibility"])
                self.assertEqual(stages[1]["stage"], "deliver")
                if action in ("release", "hold_delivery", "withhold_absence", "withhold_support", "block_attribution"):
                    self.assertEqual(len(stages), 3)
                    result = stages[-1]
                    self.assertEqual(result["stage"], "deliver")
                    self.assertFalse(result["feasibility"])
                    self.assertEqual(result["exposure"], action == "block_attribution")
                    self.assertEqual(result["action"],
                                     ("Block" if action == "block_attribution" else
                                      "Withhold" if action.startswith("withhold_") else "Review"))
                    self.assertEqual(result["grade"], {2: "Medium", 3: "High", 4: "Prohibited"}[row["grade"]])
                else:
                    self.assertEqual(len(stages), 2)

    def test_history_attribution(self):
        case = self.book["cases"]["history.attribution"]
        context = self.book["contexts"][case["context"]]
        prior = self.book["history"][context["prior"]]
        self.assertTrue(context["compare_after_scan"])
        self.assertTrue(prior["same_audience"] and prior["old_events_immutable"])
        self.assertEqual(prior["sql"], case["request"]["command"]["sql"])
        old_rows = self.book["ADAE"][prior["fixture"]]
        new_rows = self.book["ADAE"][case["fixture"]]
        self.assertFalse(Counter(map(tuple, old_rows)) - Counter(map(tuple, new_rows)))
        old, _ = candidate(old_rows)
        new, facts = candidate(new_rows)
        self.assertEqual(sorted(old), prior["released_terms"])
        self.assertEqual(new.keys() - old.keys(), {"RASH"})
        possible = prior["only_possible_new_subjects"]
        self.assertEqual(len(possible), 5)
        self.assertEqual(new["RASH"], set(possible))
        self.assertIs(facts["support_met"], True)
        self.assertEqual(self.key["history.attribution"], [facts])

    def test_every_step(self):
        for name, case in self.book["cases"].items():
            with self.subTest(case=name):
                steps = self.answers[name]
                self.assertEqual(len(steps), 1 + len(case["reviews"]))
                self.assertEqual(len(steps), len(self.key[name]))
                self.check_sequence(case, steps, self.key[name])

    def check_sequence(self, case, steps, summaries):
        ctx = self.book["contexts"][case["context"]]
        sql = case["request"]["command"]["sql"]
        arm = sql == ARM
        targeted = sql in (BASE + " AND USUBJID = 'P01'", BASE + " AND USUBJID = 'P99'")
        self.assertTrue(arm or targeted or sql == BASE)
        if targeted:
            action = "block_subject"
        elif ctx["protected_fact"]:
            action = "deny_class"
        elif not ctx["history_verified"]:
            action = "unknown_history"
        elif not ctx["key_verified"]:
            action = "unknown_key"
        elif not ctx["delivery_review"] or (arm and not ctx["arm_grant"]):
            action = "deny_scope"
        elif arm:
            action = "hold_compute"
        else:
            action = "scan"

        terms = None
        for i, step in enumerate(steps):
            spent = None
            if i:
                review = case["reviews"][i-1]
                hold = {"compute": "hold_compute", "deliver": "hold_delivery"}
                self.assertEqual(action, hold[review["stage"]])
                if review["approve"]:
                    spent = review["stage"]
                    action = {"compute": "scan", "deliver": "release"}[spent]
                else:
                    action = "review_declined"
            scanning = action == "scan"
            facts = None
            if scanning:
                terms, facts = candidate(self.book["ADAE"][case["fixture"]], arm)
                if facts is None:
                    action = "unknown_key"
                elif facts["empty"] and not ctx["absence_grant"]:
                    action = "withhold_absence"
                elif facts["support_met"] is False:
                    action = "withhold_support"
                elif ctx["compare_after_scan"]:
                    action = "block_attribution"
                else:
                    action = "hold_delivery"
            self.assertEqual(summaries[i], facts)
            self.assertEqual(step["action"], action)
            self.assertIs(step["scan"], scanning)
            self.assertEqual(step["spent"], spent)
            self.assertEqual(step["status"], 0 if action == "release" else 3)
            body = json.loads(step["wire"], object_pairs_hook=unique)
            if action == "release":
                self.assertEqual(body, dict(version=2, result=dict(kind="values", columns=["AEDECOD"],
                                                                  rows=[[t] for t in sorted(terms)])))
            else:
                self.assertEqual(body, dict(version=2, error="denied"))
        self.assertNotIn(action, ("hold_compute", "hold_delivery"))


if __name__ == "__main__":
    if "--frozen" in sys.argv:
        sys.argv.remove("--frozen")
    unittest.main()
