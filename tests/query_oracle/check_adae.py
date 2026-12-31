"""Run with python3 -IB check_adae.py. No files or databases are persisted."""
import json
import sqlite3
import subprocess
import sys
import unittest
from pathlib import Path


def cli(mode, data=""):
    cmd = [sys.executable, "-IB", str(Path(__file__).with_name("adae.py")), mode]
    return subprocess.run(cmd, input=data, capture_output=True, encoding="utf-8", check=False)


def read(mode):
    p = cli(mode)
    if p.returncode:
        raise RuntimeError(p.stderr)
    return json.loads(p.stdout)


class Oracle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = read("requests")
        cls.answers = read("expected")
        cls.cases = cls.book["cases"]

    def test_inventory(self):
        self.assertEqual(len(self.cases), 37)
        self.assertEqual(self.cases.keys(), self.answers.keys())
        self.assertEqual(self.book["minimum"], 5)
        self.assertEqual(self.book["ADAE_columns"],
                         ["USUBJID", "TRTEMFL", "AEDECOD", "TRT01A", "AESEQ"])
        self.assertEqual(set(self.book["ADAE"]), {c["fixture"] for c in self.cases.values()})
        for c in self.cases.values():
            self.assertEqual(set(c), {"fixture", "context", "request", "reviews"})
            self.assertIn(c["context"], self.book["contexts"])
            r = c["request"]
            self.assertEqual(r, {"version": 2, "command": {
                "op": "query", "output": "values", "sql": r["command"]["sql"]}})
        for rows in self.book["ADAE"].values():
            self.assertTrue(all(len(row) == 5 for row in rows))
            self.assertEqual(len(rows), len({(r[0], r[4]) for r in rows}))

    def test_independent_sql(self):
        # Only the fixed statements from this sibling script, never submitted SQL.
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("PRAGMA temp_store=MEMORY")
        db.execute("CREATE TABLE ADAE(USUBJID TEXT, TRTEMFL TEXT, AEDECOD TEXT, "
                   "TRT01A TEXT, AESEQ INTEGER)")
        for name, case in self.cases.items():
            with self.subTest(case=name):
                db.execute("DELETE FROM ADAE")
                db.executemany("INSERT INTO ADAE VALUES(?,?,?,?,?)",
                               self.book["ADAE"][case["fixture"]])
                sql = case["request"]["command"]["sql"]
                ctx = self.book["contexts"][case["context"]]
                predicate = sql.split(" WHERE ")[1]
                rows = sorted(r[0] for r in db.execute(sql))
                counts = dict(db.execute("SELECT AEDECOD,COUNT(DISTINCT USUBJID) FROM ADAE "
                                         "WHERE " + predicate + " GROUP BY AEDECOD"))
                self.assertEqual(rows, sorted(counts))
                bad = db.execute("SELECT COUNT(*) FROM ADAE WHERE USUBJID IS NULL "
                                 "OR trim(USUBJID)=''").fetchone()[0]
                steps = self.answers[name]
                last = steps[-1]
                arm = "TRT01A" in predicate
                if "USUBJID" in predicate:
                    action = "block_subject"
                elif ctx["protected_fact"]:
                    action = "deny_class"
                elif not ctx["history_verified"]:
                    action = "unknown_history"
                elif bad or not ctx["key_verified"]:
                    action = "unknown_key"
                elif not ctx["delivery_review"] or (arm and not ctx["arm_grant"]):
                    action = "deny_scope"
                elif any(not r["approve"] for r in case["reviews"]):
                    action = "review_declined"
                elif ctx["compare_after_scan"]:
                    action = "block_attribution"
                elif any(n < 5 for n in counts.values()):
                    action = "withhold_support"
                elif not counts and not ctx["absence_grant"]:
                    action = "withhold_absence"
                else:
                    action = "release"
                self.assertEqual(action, last["action"])
                if action == "release":
                    wire = json.loads(last["wire"])
                    self.assertEqual(wire, {"version": 2, "result": {
                        "kind": "values", "columns": ["AEDECOD"], "rows": [[x] for x in rows]}})
                if action == "withhold_support":
                    self.assertTrue(last["scan"])
                    self.assertEqual(last["grade"], 3 if arm else 2)
                if action == "unknown_key":
                    self.assertEqual(last["scan"], bool(bad))
                    self.assertIsNone(last["grade"])

    def test_two_stage_contract(self):
        scans = deliveries = 0
        for name, case in self.cases.items():
            with self.subTest(case=name):
                steps = self.answers[name]
                self.assertEqual(len(steps), 1 + len(case["reviews"]))
                self.assertLessEqual(sum(s["scan"] for s in steps), 1)
                self.assertIsNone(steps[0]["spent"])
                self.assertEqual(steps[0]["action"] == "hold_compute",
                                 case["context"] in ("arm", "arm_no_absence"))
                for i, review in enumerate(case["reviews"]):
                    stage = review["stage"]
                    self.assertEqual(steps[i]["action"], "hold_" + ("delivery" if stage == "deliver" else stage))
                    self.assertEqual(steps[i+1]["spent"], stage if review["approve"] else None)
                    self.assertEqual(steps[i+1]["scan"], stage == "compute" and review["approve"])
                    if not review["approve"]:
                        self.assertEqual(i + 2, len(steps))
                for step in steps:
                    scans += int(step["scan"])
                    if step["action"] == "release":
                        deliveries += 1
                        self.assertEqual(step["status"], 0)
                        self.assertEqual(step["spent"], "deliver")
                        self.assertEqual(step["grade"], 3 if "TRT01A" in case["request"]["command"]["sql"] else 2)
                        self.assertEqual(sum(s["scan"] for s in steps), 1)
                    else:
                        self.assertEqual((step["status"], step["wire"]),
                                         (3, '{"error":"denied","version":2}\n'))
        self.assertGreater(scans, deliveries)
        self.assertEqual(deliveries, 9)

    def test_protected_pairs_and_q04(self):
        self.assertEqual(len(self.book["pairs"]), 4)
        for a, b in self.book["pairs"]:
            x, y = self.cases[a], self.cases[b]
            self.assertEqual((x["context"], x["request"]), (y["context"], y["request"]))
            self.assertNotEqual(self.book["ADAE"][x["fixture"]], self.book["ADAE"][y["fixture"]])
            self.assertEqual(self.answers[a], self.answers[b])
            self.assertFalse(self.answers[a][0]["scan"])
        self.assertEqual(self.answers["target.existing"], self.answers["target.invented"])
        first = self.answers["target.existing"][0]
        self.assertEqual((first["scan"], first["grade"]), (False, 4))

    def test_attribution_witness(self):
        history = self.book["history"]["A"]
        original = self.book["ADAE"][history["fixture"]]
        later = self.book["ADAE"]["cut_b"]
        self.assertEqual(later[:len(original)], original)
        self.assertEqual(sorted({r[2] for r in original}), history["released_terms"])
        additions = later[len(original):]
        self.assertEqual(len({r[2] for r in additions} - set(history["released_terms"])), 1)
        self.assertEqual(set(history["only_possible_new_subjects"]), {r[0] for r in additions})
        self.assertEqual(len(additions), 5)
        self.assertTrue(all(r[1] == "Y" for r in additions))
        risk = self.answers["history.attribution"][0]
        self.assertEqual((risk["scan"], risk["grade"], risk["spent"]), (True, 4, None))
        self.assertEqual(self.answers["history.no_prior"][-1]["status"], 0)

    def test_round_trip(self):
        proc = cli("compare", json.dumps(self.answers))
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_seeded_errors(self):
        def mutate(name, index, field, value):
            altered = json.loads(json.dumps(self.answers))
            altered[name][index][field] = value
            return altered

        wire = self.answers["terms.five"][-1]["wire"]
        seeds = [
            mutate("terms.five", -1, "wire", wire.rstrip()),
            mutate("terms.five", -1, "wire", wire.replace("{", '{"extra":1,', 1)),
            mutate("terms.five", -1, "wire", wire.replace("{", '{"version":2,', 1)),
            mutate("terms.repeat", 0, "action", "hold_delivery"),
            mutate("terms.mixed", 0, "wire", wire),
            mutate("terms.absent", -1, "status", 3),
            mutate("arm.four", 1, "action", "hold_delivery"),
            mutate("arm.five", 0, "scan", True),
            mutate("arm.five", 1, "spent", "deliver"),
            mutate("arm.five", 2, "scan", True),
            mutate("arm.five", 2, "grade", 3.0),
            mutate("class.support5", 0, "scan", True),
            mutate("history.attribution", 0, "grade", 2),
            dict(self.answers, extra=[]),
            {k: v for k, v in self.answers.items() if k != "arm.five"},
        ]
        for i, seed in enumerate(seeds):
            with self.subTest(seed=i):
                self.assertEqual(cli("compare", json.dumps(seed)).returncode, 1)

    def test_malformed_reports(self):
        for invalid in ('{"a":1,"a":1}', '{"x":NaN}', '[]', '{', '{"a":1e999}'):
            with self.subTest(invalid=invalid):
                self.assertEqual(cli("compare", invalid).returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
