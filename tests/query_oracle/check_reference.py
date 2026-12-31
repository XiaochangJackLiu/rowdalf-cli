"""Offline checks. Run with python3 -IB check_reference.py in this directory."""
from dataclasses import replace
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
                     "SELECT param FROM ADLB",
                     "SELECT PARAM,USUBJID FROM ADLB ORDER BY USUBJID",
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
        for sql in ("SELECT PARAM FROM ADLB --comment", "SELECT CUSTOM(X) FROM ADLB",
                    "SELECT PARAM FROM ADLB WHERE PARAM IS NULL", "DESCRIBE ADLB"):
            with self.assertRaises(ref.CoverageGap):
                self.a.expect(req(sql))
        for rows in (ROWS * 15, [[1]], [["p", "a", "b", "c", True, None]]):
            with self.assertRaises(ref.CoverageGap):
                ref.Oracle(rows)

    def diagnostic(self, expected, reason):
        wire = ('{"error":"' + reason + '","version":2}\n').encode()
        self.assertEqual((expected.status, expected.scan, expected.action, expected.wire),
                         (2, False, reason, wire))

    def test_structure_precedes_binding(self):
        wide = ",".join("X%d" % i for i in range(17))
        for cols, order in (("PARAM,PARAM", ""), ('PARAM,"PARAM"', ""),
                            ("PRIVATE,PRIVATE", ""), ("PARAM", "PARAM,PARAM"),
                            ("PARAM", "AVISIT"), ("PARAM", "USUBJID"),
                            ("PARAM", "UNKNOWN"), (wide, ""), ("PARAM", wide)):
            sql = "SELECT " + cols + " FROM ADLB" + (" ORDER BY " + order if order else "")
            pipe = "ADLB | select " + cols + (" | order " + order if order else "")
            for oracle, text, b in [(self.a, sql, False), (self.b, pipe, True),
                                    (ref.Oracle([], "C"), sql, False)]:
                for validate, values in itertools.product((True, False), repeat=2):
                    with self.subTest(text=text, validate=validate, values=values):
                        self.diagnostic(oracle.expect(req(text, b=b, validate=validate,
                                                          values=values)), "unsupported_operation")
        for name in ("USUBJID", "UNKNOWN"):
            self.denied(self.a.expect(req(f"SELECT {name} FROM ADLB ORDER BY {name}")))
            self.denied(self.b.expect(req(f"ADLB | select {name} | order {name}", b=True)))
        sixteen = ",".join("X%d" % i for i in range(16))
        self.denied(self.a.expect(req(f"SELECT {sixteen} FROM ADLB ORDER BY {sixteen}")))

    def test_explicit_vs_expanded(self):
        for o, b in ((self.a, False), (self.b, True)):
            def statement(source, n):
                filters = " AND ".join(["PARAM='X'"] * n)
                return (source + " | where " + filters + " | select PARAM" if b else
                        "SELECT PARAM FROM " + source + " WHERE " + filters)
            h = issue(o, statement("ADLB", 1), 1, b=b)
            for v in (False, True):
                for src, parent in (("ADLB", None), ("RESULT_REF", h)):
                    def get(n):
                        return o.expect(req(statement(src, n), token=parent, b=b, validate=v))
                    self.diagnostic(get(33), "unsupported_operation")
                    limit = 31 if parent else 32
                    e = get(limit)
                    self.assertEqual((e.status, e.scan, len(e.plan.step.predicates)),
                                     (0, not v, limit))
                    if parent:
                        self.denied(get(32))

    def test_sql_diagnostics(self):
        base = "SELECT PARAM FROM ADLB"
        cases = {
            "expected_select": ["SELEC PARAM FROM ADLB"],
            "expected_identifier": ["SELECT", "SELECT DISTINCT FROM ADLB",
                                    "SELECT PARAM, FROM ADLB", "SELECT PARAM FROM",
                                    base + " ORDER BY", base + " WHERE"],
            "expected_from": ["SELECT PARAM", "SELECT PARAM ADLB",
                              "SELECT PARAM FORM ADLB", "SELECT PARAM FRM ADLB"],
            "expected_by": [base + " ORDER", base + " ORDER PARAM"],
            "expected_literal": [base + " WHERE PARAM =", base + " WHERE PARAM=;"],
            "expected_equality": [base + " WHERE PARAM", base + " WHERE PARAM;"],
            "syntax_error": [base + " WHERE PARAM='ALT", 'SELECT "PARAM FROM ADLB'],
            "unsupported_operation": ["SELECT * FROM ADLB", "SELECT ADLB.* FROM ADLB",
                                      "SELECT COUNT(*) FROM ADLB", "SELECT AVG(AVAL) FROM ADLB",
                                      base + " LEFT JOIN ADSL ON ADLB.USUBJID=ADSL.USUBJID",
                                      "SELECT l.PARAM FROM ADLB l JOIN ADSL d ON l.X=d.X",
                                      base + " ORDER BY PARAM DESC", base + " WHERE AVISITN>=2"],
        }
        for reason, texts in cases.items():
            for text in texts:
                for validate in (True, False):
                    with self.subTest(sql=text, validate=validate):
                        self.diagnostic(self.a.expect(req(text, validate=validate)), reason)

    def test_prohibited_text_and_literals(self):
        for sql in ("UPDATE ADLB SET AVAL=3", "DELETE FROM ADLB",
                    "INSERT INTO ADLB VALUES (1)", "DROP TABLE X",
                    "SELECT PARAM INTO T FROM ADLB", DISC + "; DROP TABLE X",
                    DISC + ";" + DISC + ";", "SELECT * FROM '/tmp/synthetic.json'",
                    'SELECT PARAM FROM "../synthetic.json"', "SELECT PARAM FROM /example/data",
                    "SELECT PARAM FROM ./example.json", "SELECT PARAM FROM data/example.json",
                    "SELECT * FROM file:///example.json", "SELECT PARAM FROM example.csv",
                    'SELECT PARAM FROM "example.rds"', "SELECT * FROM read_csv('example.csv')"):
            self.denied(self.a.expect(req(sql)))
        sql = "SELECT PARAM FROM ADLB WHERE PARAM='JOIN ; DROP TABLE ''T'' / DESC *';"
        e = self.a.expect(req(sql))
        self.assertEqual(e.action, "reference")
        self.assertEqual(e.plan.step.predicates[0][1], "JOIN ; DROP TABLE 'T' / DESC *")

    def test_reference_envelope(self):
        for condition, query, child in [
                ("A", "SELECT PARAM FROM ADLB", "SELECT PARAM FROM RESULT_REF"),
                ("B", "ADLB | select PARAM", "RESULT_REF | select PARAM")]:
            o = ref.Oracle(ROWS, condition, token_ok=lambda t: True, clock=lambda: 0)
            b = condition == "B"
            long = "β" * 128
            for ok in ("X", "x" * 255, "x" * 256, long):
                self.denied(o.expect(req(child, token=ok, b=b)))
            for bad in ("", "x" * 257, long + "z", "β" * 129, False, 1, []):
                self.diagnostic(o.expect(req(child, token=bad, b=b)), "invalid_request")
            for invalid in (req(query, token="X", b=b), req(child, b=b)):
                self.diagnostic(o.expect(invalid), "invalid_request")
            raw = req(child, b=b)
            raw["command"]["result_ref"] = None
            self.diagnostic(o.expect(raw), "invalid_request")
            original = o.expect(req(query, b=b))
            with self.assertRaises(ref.Mismatch):
                o.bind(original, long + "x", scope="rehearsal", expires=1)
            o.bind(original, long, scope="rehearsal", expires=1)
            # Decoded UTF-8 length, independent of JSON escape spelling.
            e = o.expect(json.dumps(req(child, b=b, token=long), ensure_ascii=True))
            self.assertEqual((e.action, len(e.lineage)), ("reference", 1))

    def test_decimal_integers(self):
        rows = [["P", "C", "Label", str(n), n, None] for n in (0, 2, 10, -2)]
        for b in (False, True):
            o = ref.Oracle(rows, "B" if b else "A", scope="run", clock=lambda: 0)
            for i, (literal, value) in enumerate((("02", 2), ("-0", 0), ("010", 10), ("-02", -2))):
                text = self.integer_filter(literal, b)
                parsed = o.expect(req(text, b=b)).plan.step.predicates[0][1]
                self.assertIs(type(parsed), int)
                self.assertEqual(parsed, value)
                self.assertEqual(o.private_rows(issue(o, text, i, b=b)), ((value,),))

    @staticmethod
    def integer_filter(literal, b):
        predicate = "AVISITN=" + literal
        return ("ADLB | where " + predicate + " | select AVISITN" if b else
                "SELECT AVISITN FROM ADLB WHERE " + predicate)

    def test_integer_boundaries(self):
        lo, hi, unsigned = -(2**63), 2**63 - 1, 2**64 - 1
        rows = [["P", "C", "Label", "V", n, None] for n in (lo, hi, -1, 0)]
        for b in (False, True):
            o = ref.Oracle(rows, "B" if b else "A", scope="run", clock=lambda: 0)
            for i, n in enumerate((lo, hi, hi + 1, unsigned)):
                for pad in ("", "000"):
                    with self.subTest(pipeline=b, n=n, pad=pad):
                        literal = ("-" if n < 0 else "") + pad + str(abs(n))
                        text = self.integer_filter(literal, b)
                        for validate in (True, False):
                            e = o.expect(req(text, b=b, validate=validate))
                            self.assertEqual((e.status, e.scan, e.action),
                                             (0, not validate, "validation" if validate else "reference"))
                            value = e.normalized["step"]["predicates"][0]["value"]
                            self.assertIs(type(value), int)
                            self.assertEqual(value, n)
                            facts = None if validate else dict(empty=n > hi, support_met=None)
                            self.assertEqual(o.assessment(e), facts)
                        # The two unsigned-only literals must not wrap to lo or -1.
                        handle = issue(o, text, 2 * i + int(bool(pad)), b=b)
                        self.assertEqual(o.private_rows(handle), () if n > hi else ((n,),))

    def test_integer_overflow(self):
        for b, o in ((False, self.a), (True, self.b)):
            for literal in ("-9223372036854775809", "18446744073709551616",
                            "-0009223372036854775809", "00018446744073709551616",
                            "9" * 10000, "-" + "9" * 10000):
                text = self.integer_filter(literal, b)
                for validate in (True, False):
                    with self.subTest(pipeline=b, literal=literal[:24], validate=validate):
                        e = o.expect(req(text, b=b, validate=validate))
                        self.diagnostic(e, "unsupported_operation")
                        self.assertIsNone(e.plan)
                        self.assertIsNone(o.assessment(e))

    def test_real_literal_boundaries(self):
        tiny = float.fromhex("0x1p-1074")
        cases = (("1e9999", None), ("-1E+9999", None), ("1e-324", None),
                 ("-0.01e-9999", None), ("1.7976931348623159e308", None),
                 ("0.0", 0.0), ("-0e9999", -0.0), ("0.000E-9999", 0.0),
                 ("5e-324", tiny), ("-5e-324", -tiny), ("2.0", 2.0),
                 ("2e0", 2.0), ("1.7976931348623157e308", sys.float_info.max))
        for b, o in ((False, self.a), (True, self.b)):
            for literal, value in cases:
                for validate in (True, False):
                    with self.subTest(pipeline=b, literal=literal, validate=validate):
                        e = o.expect(req(self.integer_filter(literal, b), b=b, validate=validate))
                        self.assertIsNone(o.assessment(e))
                        if value is None:
                            self.diagnostic(e, "unsupported_operation")
                            self.assertIsNone(e.plan)
                        else:
                            self.diagnostic(e, "expected_integer")
                            parsed = e.plan.step.predicates[0][1]
                            self.assertIs(type(parsed), float)
                            self.assertEqual(parsed.hex(), value.hex())

    def test_integer_padding_at_request_limit(self):
        for b, o in ((False, self.a), (True, self.b)):
            raw = json.dumps(req(self.integer_filter("2", b), b=b)).encode()
            padded = raw.replace(b"AVISITN=2", b"AVISITN=" + b"0" * (65536 - len(raw)) + b"2")
            self.assertEqual(len(padded), 65536)
            self.assertEqual(o.expect(padded).plan.step.predicates, (("AVISITN", 2),))
            self.diagnostic(o.expect(padded + b" "), "invalid_request")

    def test_visit_fixture_remains_signed(self):
        for n in (-(2**63) - 1, 2**63, 2**64 - 1, True, 1.0):
            with self.subTest(n=n), self.assertRaisesRegex(ref.CoverageGap, "AVISITN schema"):
                ref.Oracle([["P", "C", "Label", "V", n, None]])

    def test_adapter_errors(self):
        for command in ("", "ADLB", "ADLB | selec PARAM", "ADLB | select",
                        "ADLB | where PARAM= | select PARAM", "ADLB | select PARAM | order by PARAM",
                        "ADLB | select PARAM | where PARAM='X'", "ADLB | select PARAM;",
                        "ADLB | where PARAM='ALT | select PARAM", "ADLB | select DISTINCT PARAM",
                        "ADLB | select PARAM |", "ADLB || select PARAM", "SELECT PARAM FROM ADLB"):
            with self.subTest(command=command):
                self.diagnostic(self.b.expect(req(command, b=True)), "invalid_request")
        for ambiguous in ("ADLB | where AVISITN=- 02 | select PARAM",
                          "ADLB | select COUNT(*)", "ADLB | select *",
                          "ADLB | select PARAM | order PARAM DESC"):
            with self.assertRaises(ref.CoverageGap):
                self.b.expect(req(ambiguous, b=True))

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
        statement = req(VIS, values=True, validate=True)
        self.assertEqual(ref.Oracle([], codelist=["ALT"]).expect(statement).wire,
                         ref.Oracle(ROWS, codelist=["ALT"]).expect(statement).wire)

    def test_assessment_reference_and_inherited_predicates(self):
        for condition in "ABC":
            b = condition == "B"
            o = ref.Oracle(ROWS, condition, scope="run", clock=lambda: self.now)
            parent = ("ADLB | where PARAMCD='ALT' | distinct AVISIT,AVISITN" if b else
                      "SELECT DISTINCT AVISIT, AVISITN FROM ADLB WHERE PARAMCD='ALT'")
            e = o.expect(req(parent, b=b))
            self.assertEqual(o.assessment(e), dict(empty=False, support_met=None))
            # No issuance is needed to assess, and assessment must not spend one.
            o.bind(e, token(1), scope="run", expires=80)
            for n, empty in [(2, False), (4, True)]:
                # Week 4 exists in the source, but only for ZX. The ancestor
                # filtered ALT and removed PARAMCD from the retained fields.
                text = (f"RESULT_REF | where AVISITN={n} | select AVISIT" if b else
                        f"SELECT AVISIT FROM RESULT_REF WHERE AVISITN={n}")
                child = o.expect(req(text, token=token(1), b=b))
                self.assertEqual(o.assessment(child), dict(empty=empty, support_met=None))
                o.bind(child, token(n), scope="run", expires=90)
                text = "RESULT_REF | select AVISIT" if b else "SELECT AVISIT FROM RESULT_REF"
                grandchild = o.expect(req(text, token=token(n), b=b))
                self.assertEqual(len(grandchild.lineage), 2)
                self.assertEqual(o.assessment(grandchild), dict(empty=empty, support_met=None))
            self.assertEqual(o.assessment(e), dict(empty=False, support_met=None))

    def test_assessment_complete_tuple_support(self):
        one = ["A", "ALT", "Alanine", "Week 2", 2, None]
        two = ["B", *one[1:]]
        other = ["B", "ZX", "Example", "Week 2", 2, None]
        rare = ["A", "ALT", "Alanine", "Unscheduled", 2, None]
        for rows, enough in (([one] * 20, False), ([one, one, other], False),
                             ([one, two, rare, rare], False), ([one, two, one], True)):
            for b in (False, True):
                o = ref.Oracle(rows, "B" if b else "A")
                text = ("ADLB | where PARAMCD='ALT' | distinct AVISIT,AVISITN | order AVISITN"
                        if b else VIS)
                e = o.expect(req(text, b=b, values=True))
                self.assertEqual(e.status, 0 if enough else 3)
                self.assertIs(e.scan, True)
                facts = o.assessment(e)
                self.assertEqual(set(facts), {"empty", "support_met"})
                self.assertIs(facts["empty"], False)
                self.assertIs(facts["support_met"], enough)
                # Same predicates and rows, but a reference never assesses support.
                r = o.expect(req(text, b=b))
                self.assertEqual(o.assessment(r), {"empty": False, "support_met": None})
        o = ref.Oracle([one, two, other])
        mixed = o.expect(req(DISC, values=True))
        self.denied(mixed, scan=True)
        self.assertEqual(o.assessment(mixed), dict(empty=False, support_met=False))
        self.assertEqual(o.assessment(o.expect(req(VIS, values=True))),
                         dict(empty=False, support_met=True))

    def test_assessment_empty_completed_scans(self):
        for rows, text, values, status in [
                (ROWS, VIS.replace("'ALT'", "'ABSENT'"), True, 0),
                ([], DISC, True, 3), ([], DISC, False, 0),
                (ROWS, "SELECT PARAM FROM ADLB WHERE AVISITN=4 AND AVISITN=2", False, 0)]:
            o = ref.Oracle(rows)
            e = o.expect(req(text, values=values))
            self.assertEqual((e.status, e.scan), (status, True))
            self.assertEqual(o.assessment(e), dict(empty=True, support_met=None))

    def test_assessment_no_assessment(self):
        for request in (req(VIS, validate=True, values=True), req(DISC, validate=True),
                        req("SELECT USUBJID FROM ADLB"), req("SELECT * FROM ADLB"),
                        req("SELECT PARAM FROM RESULT_REF", token=token(9)),
                        req("SELECT PARAM FROM ADLB WHERE AVISITN='2'"), {}):
            e = self.a.expect(request)
            self.assertFalse(e.scan)
            self.assertIsNone(self.a.assessment(e))
        c = ref.Oracle(ROWS, "C")
        for validate in (True, False):
            e = c.expect(req(DISC, values=True, validate=validate))
            self.denied(e)
            self.assertIsNone(c.assessment(e))
        for index, bad in ((0, None), (1, ""), (3, " "), (4, None)):
            rows = [row[:] for row in ROWS]
            rows[0][index] = bad  # Evidence failure outside the ALT predicate.
            o = ref.Oracle(rows)
            e = o.expect(req(VIS, values=True))
            self.denied(e, scan=True)
            self.assertIsNone(o.assessment(e))
            self.assertEqual(o.assessment(o.expect(req(VIS))), dict(empty=False, support_met=None))

    def test_assessment_gaps_and_provenance(self):
        e = self.a.expect(req(DISC))
        other = ref.Oracle([])
        same_wire = other.expect(req(DISC))
        self.assertEqual(e, same_wire)
        for foreign in (same_wire, replace(e, scan=False), e.report(), None):
            with self.assertRaises(ref.CoverageGap):
                self.a.assessment(foreign)
        self.assertRaises(ref.CoverageGap, self.a.expect, req("SELECT CUSTOM(X) FROM ADLB"))
        for n in (1, 2):
            parent = issue(self.a, DISC, n, expires=20)
            query = req("SELECT PARAM FROM RESULT_REF", token=parent)
            child = self.a.expect(query)
            self.assertFalse(self.a.assessment(child)["empty"])
            if n == 1:
                self.a.revoke(parent)
            else:
                self.now = 20
            self.assertRaises(ref.CoverageGap, self.a.assessment, child)
            self.assertIsNone(self.a.assessment(self.a.expect(query)))

    def test_assessment_never_serialized(self):
        # Identical reference request, opposite private answers.
        baseline = None
        for rows in ([], ROWS):
            o = ref.Oracle(rows)
            q = req(DISC)
            e = o.expect(q)
            before = e.report()
            facts = o.assessment(e)
            self.assertIs(facts["empty"], not rows)
            facts["empty"] = not facts["empty"]
            self.assertIs(o.assessment(e)["empty"], not rows)
            self.assertEqual(before, e.report())
            self.assertEqual(set(before), {"status", "wire", "scan", "action", "request", "lineage"})
            self.assertEqual(e.wire, b'{"result":{"kind":"reference","result_ref":"<fresh-result-ref>"},"version":2}\n')
            proc = subprocess.run([sys.executable, "-IB", str(path)],
                                  input=json.dumps(dict(rows=rows, condition="A", request=q)).encode(),
                                  capture_output=True)
            self.assertEqual((proc.returncode, proc.stderr), (0, b""))
            self.assertEqual(json.loads(proc.stdout), before)
            for key in (b'"support_met"', b'"empty"', b'"assessment"'):
                self.assertNotIn(key, proc.stdout)
                self.assertNotIn(key, e.render(token(3)))
            if baseline is not None:
                self.assertEqual(proc.stdout, baseline)
            baseline = proc.stdout
        for rows, wire in ((ROWS, TWO), (ROWS[:3], DENIED), ([], EMPTY)):
            o = ref.Oracle(rows)
            e = o.expect(req(VIS, values=True))
            before = e.report()
            self.assertIsNotNone(o.assessment(e))
            self.assertEqual(e.report(), before)
            self.assertEqual(e.wire, wire)

    def test_cli(self):
        packet = dict(condition="A", rows=ROWS, request=req(DISC, values=True))
        def cli():
            return subprocess.run([sys.executable, "-IB", str(path)], input=json.dumps(packet),
                                  capture_output=True, text=True)
        good = cli()
        self.assertEqual(good.returncode, 0)
        self.assertEqual(json.loads(good.stdout)["wire"].encode(), TERMS)
        packet["request"] = req("SELECT * FROM ADLB")
        technical = cli()
        self.assertEqual(technical.returncode, 0)
        report = json.loads(technical.stdout)
        self.assertEqual((report["status"], report["scan"], report["action"]),
                         (2, False, "unsupported_operation"))
        packet["request"] = req("SELECT PARAM FROM ADLB /*unknown*/")
        gap = cli()
        self.assertEqual(gap.returncode, 2)
        self.assertTrue(gap.stderr.startswith("CoverageGap"))
        self.assertEqual(gap.stdout, "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
