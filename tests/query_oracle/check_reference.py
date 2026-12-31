"""Offline checks. Run with python3 -IB check_reference.py in this directory."""
import importlib.util
import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest
import uuid

# Load this one sibling even in isolated mode. Never import from the checkout.
path = Path(__file__).resolve().with_name("reference.py")
spec = importlib.util.spec_from_file_location("reference", path)
ref = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = ref
spec.loader.exec_module(ref)

ROWS = [[person, code, label, visit, n, None]
        for person in ("S1", "S2")
        for code, label, visit, n in [
            ("ZX", "Example", "Week 4", 4),
            ("ALT", "Alanine", "Week 10", 10),
            ("ALT", "Alanine", "Week 2", 2)]]
ROWS.append(ROWS[2][:])
DISC = "SELECT DISTINCT PARAMCD, PARAM FROM ADLB"
VIS = "SELECT DISTINCT AVISIT, AVISITN FROM ADLB WHERE PARAMCD='ALT' ORDER BY AVISITN"
DENIED = b'{"error":"denied","version":2}\n'
TERMS = b'{"result":{"columns":["PARAMCD","PARAM"],"kind":"values","rows":[["ALT","Alanine"],["ZX","Example"]]},"version":2}\n'
TWO = b'{"result":{"columns":["AVISIT","AVISITN"],"kind":"values","rows":[["Week 2",2],["Week 10",10]]},"version":2}\n'
EMPTY = b'{"result":{"columns":["AVISIT","AVISITN"],"kind":"values","rows":[]},"version":2}\n'


def req(text, *, b=False, values=False, validate=False, token=None):
    command = {"op": "validate" if validate else "query", "pipeline" if b else "sql": text}
    if values:
        command["output"] = "values"
    if token is not None:
        command["result_ref"] = token
    return {"version": 2, "command": command}


def token(i):
    return str(uuid.UUID(int=i, version=4))


def issue(o, text, i, parent=None, expires=100, b=False):
    expected = o.expect(req(text, token=parent, b=b))
    fresh = token(i)
    wire = ('{"result":{"kind":"reference","result_ref":"' + fresh + '"},"version":2}\n').encode()
    observed = o.check(expected, 0, wire, True, scope="run", expires=expires)
    o.bind(expected, observed, scope="run", expires=expires)
    return observed


class Reference(unittest.TestCase):
    def setUp(self):
        self.now = 1
        self.a = ref.Oracle(ROWS, scope="run", clock=lambda: self.now)
        self.b = ref.Oracle(ROWS, "B", scope="run", clock=lambda: self.now)

    def denied(self, e, scan=False):
        self.assertEqual((e.status, e.wire, e.scan), (3, DENIED, scan))

    def test_documented_values(self):
        for rows in (ROWS, ROWS[::-1], ROWS * 4):
            oracle = ref.Oracle(rows)
            for sql, wire in ((DISC, TERMS), (DISC + " ORDER BY PARAMCD", TERMS),
                              (VIS, TWO), (VIS + ", AVISIT asc;", TWO),
                              (VIS.replace("'ALT'", "'AST'"), EMPTY)):
                e = oracle.expect(req(sql, values=True))
                self.assertEqual((e.status, e.scan, e.wire), (0, True, wire))

    def test_new_code_ties_and_quotes(self):
        literal = "Z' | FROM AND ; -- /* β"
        rows = [[s, literal, "L", visit, n, 0] for s in ("one", "two")
                for n, visit in [(2, "É"), (2, "A"), (-1, "Y")]]
        text = "'" + literal.replace("'", "''") + "'"
        a = ref.Oracle(rows).expect(req(VIS.replace("'ALT'", text), values=True))
        pipe = ' "ADLB" | WhErE "PARAMCD" = ' + text + ' | Distinct AVISIT,AVISITN | Order AVISITN Asc'
        b = ref.Oracle(rows, "B").expect(req(pipe, b=True, values=True))
        self.assertEqual(a.report(), b.report())
        self.assertEqual(a.wire, '{"result":{"columns":["AVISIT","AVISITN"],"kind":"values","rows":[["Y",-1],["A",2],["É",2]]},"version":2}\n'.encode())

    def test_literal_identity(self):
        for value in ("01", "1", "1 ", "π", "", "ALT", "alt", "A\nB", "β|c", "O''Brien"):
            s = "SELECT PARAMCD FROM ADLB WHERE PARAMCD='" + value + "'"
            p = "ADLB | where PARAMCD='" + value + "' | select PARAMCD"
            first = self.a.expect(req(s))
            self.assertEqual(first.action, "reference")
            self.assertEqual(first.report(), self.b.expect(req(p, b=True)).report())
            self.assertEqual(first.plan.step.predicates, (("PARAMCD", value.replace("''", "'")),))

    def test_projection_and_order_space(self):
        names = ("PARAMCD", "AVISITN", "PARAM", "AVISIT")
        count = 0
        for size in range(1, 5):
            for cols in itertools.permutations(names, size):
                for k in range(size + 1):
                    for order in itertools.permutations(cols, k):
                        for distinct in (True, False):
                            sel = ",".join(cols)
                            keys = ",".join(order)
                            sql = ("select " + ("distinct " if distinct else "") + sel +
                                   " from ADLB" + (" order by " + keys if keys else ""))
                            pipe = ("ADLB | " + ("distinct " if distinct else "select ") + sel +
                                    (" | order " + keys if keys else ""))
                            a = self.a.expect(req(sql))
                            b = self.b.expect(req(pipe, b=True))
                            self.assertEqual(a.action, "reference")
                            self.assertEqual(a, b)
                            self.assertEqual(a.plan.step.order, order + tuple(n for n in cols if n not in order))
                            self.assertEqual(a.plan.step.distinct, distinct)
                            count += 1
        self.assertEqual(count, 4024)

    def test_whole_answer_and_absence(self):
        for rows in (ROWS[:3] + ROWS[:3], ROWS[:4] + ROWS[:2]):
            self.denied(ref.Oracle(rows).expect(req(VIS, values=True)), True)
        # One unsupported term must suppress the supported term too.
        oracle = ref.Oracle(ROWS + [["S1", "R", "Rare", "Week 2", 2, None]])
        self.denied(oracle.expect(req(DISC, values=True)), True)
        self.assertEqual(oracle.expect(req(VIS, values=True)).wire, TWO)
        self.denied(ref.Oracle([]).expect(req(DISC, values=True)), True)
        self.assertEqual(ref.Oracle([]).expect(req(VIS, values=True)).wire, EMPTY)

    def test_bad_evidence_even_outside_filter(self):
        for index, bad in ((0, None), (0, " "), (1, ""), (2, None), (3, ""), (4, None)):
            rows = [row[:] for row in ROWS]
            rows[0][index] = bad  # ZX, outside the ALT filter.
            oracle = ref.Oracle(rows)
            self.denied(oracle.expect(req(VIS, values=True)), True)
            v = oracle.expect(req(VIS, values=True, validate=True))
            self.assertEqual((v.action, v.scan), ("validation", False))

    def test_policy_before_types(self):
        for text in (DISC.replace("DISTINCT ", ""), DISC.replace("PARAMCD, PARAM", "PARAM"),
                     DISC + " ORDER BY PARAM", VIS.split(" ORDER")[0],
                     VIS.replace("ORDER BY", "AND PARAMCD='ALT' ORDER BY"),
                     VIS.replace("ORDER BY", "AND PARAMCD='AST' ORDER BY"),
                     "SELECT DISTINCT PARAMCD,PARAM FROM ADLB WHERE USUBJID=3"):
            for v in (False, True):
                self.denied(self.a.expect(req(text, values=True, validate=v)))
        for text in ("SELECT AVAL FROM ADLB", "SELECT PARAM FROM OTHER",
                     "SELECT param FROM ADLB", "SELECT PARAM,PARAM FROM ADLB",
                     "SELECT PARAM FROM ADLB ORDER BY AVISIT",
                     "SELECT PARAM FROM ADLB ORDER BY PARAM,PARAM",
                     "SELECT PARAM FROM ADLB WHERE PARAM=3 AND PRIVATE=7",
                     "SELECT PARAM FROM ADLB WHERE USUBJID='S1'"):
            self.denied(self.a.expect(req(text)))
        wrong = self.a.expect(req(VIS.replace("'ALT'", "7"), values=True))
        self.assertEqual((wrong.status, wrong.scan, wrong.wire),
                         (2, False, b'{"error":"expected_text","version":2}\n'))
        for value in ("'2'", "false"):
            result = self.a.expect(req("SELECT PARAM FROM ADLB WHERE AVISITN=" + value))
            self.assertEqual((result.status, result.scan, result.action), (2, False, "expected_integer"))

    def test_condition_c(self):
        o = ref.Oracle(ROWS, "C", clock=lambda: 0, scope="run")
        for v in (False, True):
            for sql in (VIS, DISC, VIS.replace("'ALT'", "2")):
                self.denied(o.expect(req(sql, values=True, validate=v)))
        h = issue(o, "SELECT AVISITN FROM ADLB WHERE AVISITN=-2", 1)
        self.assertEqual(o.private_rows(h), ())
        self.assertFalse(o.expect(req("SELECT AVISITN FROM RESULT_REF", token=h, validate=True)).scan)

    def test_validation_only_explicit_terms(self):
        o = ref.Oracle(ROWS, "A", ["AST", "X"], clock=lambda: 0, scope="run")
        h = issue(o, "SELECT PARAMCD,AVISITN FROM ADLB WHERE PARAMCD='X'", 1)
        child = "SELECT PARAMCD FROM RESULT_REF WHERE PARAMCD='AST' AND AVISITN=2 AND PARAMCD='ALT'"
        v = o.expect(req(child, token=h, validate=True))
        self.assertEqual(v.wire, b'{"result":{"compute":"permitted","kind":"validation","structure":"valid","terminology":["declared","unverified","absent_from_version"]},"version":2}\n')
        self.assertEqual((v.scan, len(v.lineage)), (False, 1))
        self.assertEqual(o.expect(req(VIS, values=True)).wire, TWO)
        for codes, terms in ((None, ["unverified"]), ([], ["absent_from_version"])):
            response = ref.Oracle(ROWS, codelist=codes).expect(req(VIS, validate=True))
            self.assertEqual(json.loads(response.wire)["result"]["terminology"], terms)
        self.assertEqual(json.loads(o.expect(req(DISC, validate=True)).wire)["result"]["terminology"], [])

    def test_reference_refinement(self):
        parent = issue(self.a, "SELECT DISTINCT AVISITN,PARAM FROM ADLB WHERE PARAMCD='ALT'", 1)
        self.assertEqual(self.a.private_rows(parent), ((2, "Alanine"), (10, "Alanine")))
        child = issue(self.a, "SELECT PARAM FROM RESULT_REF", 2, parent)
        self.assertEqual(self.a.private_rows(child), (("Alanine",), ("Alanine",)))
        last = issue(self.a, "SELECT DISTINCT PARAM FROM RESULT_REF", 3, child)
        self.assertEqual(self.a.private_rows(last), (("Alanine",),))
        for text in ("SELECT AVISITN FROM RESULT_REF", "SELECT PARAM FROM RESULT_REF WHERE PARAMCD=7"):
            self.denied(self.a.expect(req(text, token=child)))
        e = self.a.expect(req("SELECT PARAM FROM RESULT_REF", token=last))
        self.assertEqual([t for t, s in e.lineage], [parent, child, last])
        self.assertEqual(e.lineage[0][1].predicates, (("PARAMCD", "ALT"),))
        self.a.revoke(parent)
        self.denied(self.a.expect(req("SELECT PARAM FROM RESULT_REF", token=last)))
        with self.assertRaises(ref.Mismatch):
            self.a.bind(e, token(4), scope="run", expires=80)

    def test_pipeline_chain_and_no_upgrade(self):
        h = issue(self.b, "ADLB | select AVISIT, AVISITN, PARAMCD", 1, b=True)
        p = "RESULT_REF | where PARAMCD='ALT' AND AVISITN=2 | distinct AVISIT, AVISITN | order AVISITN"
        h2 = issue(self.b, p, 2, h, b=True)
        self.assertEqual(self.b.private_rows(h2), (("Week 2", 2),))
        for v in (False, True):
            self.denied(self.b.expect(req(p.replace(" AND AVISITN=2", ""), b=True,
                                          token=h, values=True, validate=v)))
        self.denied(self.a.expect(req("SELECT PARAMCD FROM RESULT_REF", token=h)))

    def test_expiry_and_issuance(self):
        p = issue(self.a, "SELECT PARAM FROM ADLB", 1, expires=2)
        c = issue(self.a, "SELECT PARAM FROM RESULT_REF", 2, p)
        self.now = 2
        self.denied(self.a.expect(req("SELECT PARAM FROM RESULT_REF", token=c)))
        e = self.a.expect(req("SELECT PARAM FROM ADLB"))
        for t, scope, expiry in ((p, "run", 10), ("bad", "run", 10),
                                 (token(9), "other", 10), (token(9), "run", 2)):
            with self.assertRaises(ref.Mismatch):
                self.a.bind(e, t, scope=scope, expires=expiry)
        self.a.bind(e, token(3), scope="run", expires=5)
        with self.assertRaises(ref.Mismatch):
            self.a.bind(e, token(4), scope="run", expires=5)
        with self.assertRaises(ref.Mismatch):
            self.b.bind(e, token(5), scope="run", expires=5)

    def test_wire_verification(self):
        e = self.a.expect(req(DISC))
        wire = e.render(token(8))
        for faulty in (wire[:-1], b" " + wire, wire + wire,
                       wire.replace(b"{", b'{"x":0,', 1),
                       wire.replace(b"{", b'{"version":2,', 1)):
            with self.assertRaises(ref.Mismatch):
                self.a.check(e, 0, faulty, True, scope="run", expires=2)
        e = self.a.expect(req(DISC, values=True))
        for status, payload, scan in ((3, TERMS, True), (0, TERMS, False),
                                      (0, TERMS[:-1], True), (0, TERMS + b" ", True)):
            with self.assertRaises(ref.Mismatch):
                self.a.check(e, status, payload, scan)

    def test_limits(self):
        filters = " AND ".join(["PARAM='X'"] * 32)
        p = issue(self.a, "SELECT PARAM FROM ADLB WHERE " + filters, 1)
        self.denied(self.a.expect(req("SELECT PARAM FROM RESULT_REF WHERE PARAM='X'", token=p)))
        for i in range(2, 33):
            p = issue(self.a, "SELECT PARAM FROM RESULT_REF", i, p)
        self.denied(self.a.expect(req("SELECT PARAM FROM RESULT_REF", token=p)))
        raw = json.dumps(req(DISC)).encode().ljust(65536)
        self.assertEqual(self.a.expect(raw).action, "reference")
        self.assertEqual(self.a.expect(raw + b" ").action, "invalid_request")

    def test_envelopes_and_gaps(self):
        for bad in (b'{"version":2,"version":2}', b'\xff', {}, req(DISC, token="wrong"),
                    req("SELECT PARAM FROM RESULT_REF"), req(DISC, b=True),
                    {"version": True, "command": {}}, dict(req(DISC), admin=True)):
            self.assertEqual(self.a.expect(bad).action, "invalid_request")
        for sql in ("SELECT * FROM ADLB", "SELECT PARAM FROM ADLB; DROP TABLE X",
                    "SELECT PARAM FROM ADLB --comment", "SELECT COUNT(*) FROM ADLB",
                    "SELECT PARAM FROM ADLB WHERE PARAM IS NULL", "SELECT PARAM FROM ADLB ORDER BY PARAM DESC"):
            with self.assertRaises(ref.CoverageGap):
                self.a.expect(req(sql))
        for rows in (ROWS * 15, [[1]], [["p", "a", "b", "c", True, None]]):
            with self.assertRaises(ref.CoverageGap):
                ref.Oracle(rows)

    def test_replica_mapping(self):
        pair = ref.Pair(self.a, self.b)
        def obs(e, n):
            return dict(status=0, scan=True, wire=e.render(token(n)), scope="run", expires=80)
        a = self.a.expect(req("SELECT PARAMCD,PARAM FROM ADLB"))
        b = self.b.expect(req("ADLB | select PARAMCD,PARAM", b=True))
        with self.assertRaises(ref.Mismatch):
            pair.check(a, b, obs(a, 1), dict(obs(b, 2), expires=4))
        with self.assertRaises(ref.Mismatch):
            pair.check(a, b, obs(a, 1), obs(b, 1))
        with self.assertRaises(ref.Mismatch):
            pair.check(a, b, obs(a, 1), dict(obs(b, 2), scan=False))
        x, y = pair.check(a, b, obs(a, 1), obs(b, 2))
        self.assertEqual(pair.counterpart(x), y)
        ca = self.a.expect(req("SELECT PARAM FROM RESULT_REF", token=x))
        cb = self.b.expect(req("RESULT_REF | select PARAM", b=True, token=y))
        with self.assertRaises(ref.Mismatch):
            pair.check(ca, cb, obs(ca, 2), obs(cb, 4))
        pair.check(ca, cb, obs(ca, 3), obs(cb, 4))
        self.assertEqual(self.a.private_rows(token(3)), self.b.private_rows(token(4)))
        other_a = self.a.expect(req("SELECT PARAMCD,PARAM FROM ADLB"))
        other_b = self.b.expect(req("ADLB | select PARAMCD,PARAM", b=True))
        pair.check(other_a, other_b, obs(other_a, 5), obs(other_b, 6))
        wrong = self.b.expect(req("RESULT_REF | select PARAM", b=True, token=token(6)))
        again = self.a.expect(req("SELECT PARAM FROM RESULT_REF", token=x))
        with self.assertRaises(ref.Mismatch):
            pair.check(again, wrong, obs(again, 7), obs(wrong, 8))

    def test_numeric_literals_and_codelist_independence(self):
        for expr in ("1.25", "-3e-2", "TRUE"):
            e = self.a.expect(req("SELECT PARAM FROM ADLB WHERE PARAMCD=" + expr))
            self.assertEqual((e.status, e.scan, e.action), (2, False, "expected_text"))
        for n in ("-9223372036854775808", "9223372036854775807"):
            e = self.a.expect(req("SELECT PARAM FROM ADLB WHERE AVISITN=" + n))
            self.assertEqual(e.plan.step.predicates, (("AVISITN", int(n)),))
        for n in ("9223372036854775808", "1e9999"):
            with self.assertRaises(ref.CoverageGap):
                self.a.expect(req("SELECT PARAM FROM ADLB WHERE AVISITN=" + n))
        statement = req(VIS, values=True, validate=True)
        self.assertEqual(ref.Oracle([], codelist=["ALT"]).expect(statement).wire,
                         ref.Oracle(ROWS, codelist=["ALT"]).expect(statement).wire)

    def test_cli(self):
        packet = dict(condition="A", rows=ROWS, request=req(DISC, values=True))
        def cli():
            return subprocess.run([sys.executable, "-IB", str(path)], input=json.dumps(packet),
                                  capture_output=True, text=True)
        good = cli()
        self.assertEqual(good.returncode, 0)
        self.assertEqual(json.loads(good.stdout)["wire"].encode(), TERMS)
        packet["request"] = req("SELECT * FROM ADLB")
        gap = cli()
        self.assertEqual(gap.returncode, 2)
        self.assertTrue(gap.stderr.startswith("CoverageGap"))
        self.assertEqual(gap.stdout, "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
