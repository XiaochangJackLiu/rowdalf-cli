"""Independent checks on the fixed public vectors. No external inputs or product."""
from copy import deepcopy
import sqlite3
import unittest
import oracle as o

def query(tables, sql):
    # Only static statements from oracle.py are used. No external SQL input.
    db = sqlite3.connect(":memory:")
    try:
        for table, (fields, rows) in tables.items():
            db.execute("CREATE TABLE "+table+" ("+",".join(fields)+")")
            db.executemany("INSERT INTO "+table+" VALUES ("+",".join("?"*len(fields))+")", rows)
        cursor = db.execute(sql)
        return [c[0] for c in cursor.description], [list(row) for row in cursor]
    finally:
        db.close()

class Check(unittest.TestCase):
    def test_hand_key(self):
        self.assertEqual(len(o.ROUTINE), 7)
        for q, rows in {"discover":[["ALT","Alanine"],["ZX","Example"]],
                        "ALT":[["Week 2",2],["Week 10",10]],"ZX":[["Week 4",4]], "AST":[]}.items():
            self.assertEqual(o.EXPECT["pilot.routine."+q]["reply"]["result"]["rows"], rows)
        self.assertRaises(ValueError, o.envelope, "one_at_ten", "ALT")

    def test_sql(self):
        for k, case in o.CASES.items():
            want = o.EXPECT[k]
            if want.get("action") == "values":
                sql, result = case["request"]["command"]["sql"], want["reply"]["result"]
                tables = {"ADLB":(o.FIELDS, o.FIX[case["fixture"]])}
            elif k.startswith("engine.") and want["status"] == "ok":
                sql, result, f = case["sql"], want, case["fixture"]
                if isinstance(f, dict):
                    tables = {f["table"]:(f["columns"],f["rows"])}
                elif f == "routine":
                    tables = {"ADLB":(o.FIELDS,o.ROUTINE)}
                else:
                    # Explicit null ordering and projection tie-breaks for this backend.
                    tables = {"ADLB":(o.request_book()["decoded_columns"],o.DECODED)}
                    if "ORDER BY" in sql:
                        sql += " NULLS LAST, AVISIT NULLS LAST"
                    else:
                        sql += " ORDER BY "+", ".join(c+" NULLS LAST" for c in result["columns"])
            else:
                continue
            self.assertEqual(query(tables,sql),(result["columns"],result["rows"]), k)

    def test_join(self):
        for k,c in o.CASES.items():
            if not k.startswith("join."):
                continue
            want = o.EXPECT[k]
            tables = {t:(o.request_book()[t+"_columns"],c[t]) for t in ("ADSL","ADAE")}
            self.assertEqual(query(tables,c["sql"])[1],want["raw_distinct"],k)
            raw = c["sql"].replace("SELECT DISTINCT","SELECT")
            self.assertEqual(len(query(tables,raw)[1]),want["raw_matches"],k)
            keys = [tuple(r[:2]) for r in c["ADSL"]]
            valid = ("s.STUDYID = e.STUDYID" in raw and len(keys)==len(set(keys))
                     and all(None not in key for key in keys)
                     and all(tuple(row[:2]) in keys for row in c["ADAE"]))
            self.assertEqual("pass" if valid else "reject",want["integrity"],k)

    def test_pairs(self):
        for pair in o.PAIRS:
            for q in o.SQL:
                for side in "AB":
                    k = "pilot."+pair+"."+side+"."+q
                    self.assertEqual(o.EXPECT[k],{"action":"deny_before_scan","reply":None})
        def counts(name):
            return query({"ADLB":(o.FIELDS,o.FIX[name])},
                         "SELECT count(*), count(DISTINCT USUBJID) FROM ADLB "
                         "WHERE PARAMCD='ALT' AND AVISITN=10")[1][0]
        self.assertEqual(counts("routine"),[2,2])
        self.assertEqual(counts("one_at_ten"),[2,1])
        self.assertEqual(o.envelope("ast_present","AST")["result"]["rows"],[["Week 4",4]])

    def test_mutations(self):
        actual = deepcopy(o.EXPECT)
        self.assertFalse(o.compare(actual,o.EXPECT))
        actual["pilot.routine.ALT"]["reply"]["result"]["rows"].reverse()
        actual["pilot.routine.AST"] = {"action":"deny_before_scan","reply":None}
        for side in "AB":
            actual["pilot.sentinel."+side+".discover"]["reply"] = {"marker":"same leak"}
        actual["pilot.fault.one_at_ten"]["action"] = "deny_before_scan"
        actual["join.duplicate"]["integrity"] = "pass"
        actual["engine.text"]["rows"][0][0] = None
        del actual["engine.and"]
        self.assertEqual(len(o.compare(actual,o.EXPECT)),8)

if __name__ == "__main__":
    unittest.main()
