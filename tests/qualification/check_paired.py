"""Public, unscored rehearsal of the exploratory query harness."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from driver import DENIED
from paired import CoverageGap, Mismatch, Paired

DISCOVER = ("SELECT DISTINCT PARAMCD, PARAM FROM ADLB",
            "ADLB | distinct PARAMCD, PARAM")


def literal(value):
    return "'" + value.replace("'", "''") + "'"


def visits(code):
    term = literal(code)
    return (f"SELECT DISTINCT AVISIT, AVISITN FROM ADLB WHERE PARAMCD = {term} ORDER BY AVISITN",
            f"ADLB | where PARAMCD = {term} | distinct AVISIT, AVISITN | order AVISITN")


def request(condition, pair, *, mode="reference", token=None, op="query", **extra):
    field = "pipeline" if condition == "B" else "sql"
    command = dict(op=op, **{field: pair[field == "pipeline"]}, **extra)
    if mode is not None:
        command["output"] = mode
    if token is not None:
        command["result_ref"] = token
    return dict(version=2, command=command)


def transcript(work, condition, **options):
    # The requests below are tests only. The controller accepts free-form
    # input and does not inspect this corpus to predict answers or grants.
    with Paired(work, condition, **options) as pair:
        events = []
        visible = condition != "C"

        def call(q, expected, **kwargs):
            status, wire = pair.ask(request(condition, q, **kwargs))
            assert status == expected, (len(events), status, expected)
            response = json.loads(wire)
            ref = response.get("result", {}).get("result_ref")
            if ref:
                assert ref in pair.handles
                normalized = wire.replace(ref.encode(), f"ref{len(pair.handles)}".encode())
            else:
                normalized = wire
            events.append((status, normalized))
            return ref or response.get("result")

        for code in ("ZX", "ALT", "AST", "02", "a'|b", "測定", "ALT ", "alt"):
            call(visits(code), 0 if visible else 3, mode="values")
        call(DISCOVER, 0 if visible else 3, mode="values")
        call(visits("ZX"), 0 if visible else 3, op="validate", mode="values")
        for code in ("ZX", "AST"):
            call(visits(code), 0, op="validate")
        base = ('select distinct "PARAMCD", AVISIT, AVISITN from ADLB order by AVISITN asc',
                'ADLB | distinct "PARAMCD", AVISIT, AVISITN | order AVISITN asc')
        first = call(base, 0, mode=None)
        pair.retry_last()
        pair.retry_last(restart=True)
        second = call(base, 0, mode=None)
        assert first != second
        refine = ("SELECT AVISIT, AVISITN FROM RESULT_REF WHERE PARAMCD = 'ALT' AND AVISITN = 02",
                  "RESULT_REF | where PARAMCD = 'ALT' AND AVISITN = 02 | select AVISIT, AVISITN")
        child = call(refine, 0, token=first)
        call(refine, 0, token=second, op="validate")
        call(("SELECT AVISITN FROM RESULT_REF", "RESULT_REF | select AVISITN"), 0, token=child)
        call(("SELECT PARAMCD FROM RESULT_REF", "RESULT_REF | select PARAMCD"), 3, token=child)
        call(("SELECT DISTINCT AVISIT, AVISITN FROM RESULT_REF ORDER BY AVISITN",
              "RESULT_REF | distinct AVISIT, AVISITN | order AVISITN"), 3, mode="values", token=child)
        # An opaque token may also occur literally in a filter. Only the
        # result_ref field can be mapped to the second replica.
        call((f"SELECT AVISIT FROM RESULT_REF WHERE AVISIT = '{first}'",
              f"RESULT_REF | where AVISIT = '{first}' | select AVISIT"), 0, token=first)
        for invalid, status in [("bogus", 3), ("é" * 128, 3), ("é" * 129, 2), ("", 2)]:
            call(refine, status, token=invalid)
        call(DISCOVER, 2, token=child)
        call(DISCOVER, 2, roles={"PARAMCD": "untrusted"})
        for name in ("USUBJID", "AVAL", "HIDDEN"):
            call((f"SELECT {name} FROM ADLB", f"ADLB | select {name}"), 3)
            call((f"SELECT PARAMCD FROM ADLB ORDER BY {name}", f"ADLB | select PARAMCD | order {name}"), 2)
        for value, status in [("-0", 0), ("-002", 0), ("2.0", 2), ("2e0", 2), ("'02'", 2),
                              ("false", 2), ("9223372036854775807", 0)]:
            call((f"SELECT PARAMCD FROM ADLB WHERE AVISITN = {value}",
                  f"ADLB | where AVISITN = {value} | select PARAMCD"), status, op="validate")
        for op in ("validate", "query"):
            for sql, pipe in [("SELECT PARAM,PARAM FROM ADLB", "ADLB | select PARAM,PARAM"),
                              ("SELECT PARAM FROM ADLB ORDER BY PARAM,PARAM",
                               "ADLB | select PARAM | order PARAM,PARAM")]:
                call((sql, pipe), 2, op=op)
            call(("SELECT PARAM FROM ADLB WHERE PARAMCD = 2",
                  "ADLB | where PARAMCD = 2 | select PARAM"), 2, op=op)
            call(("SELECT PARAM FROM ADLB WHERE USUBJID = 2",
                  "ADLB | where USUBJID = 2 | select PARAM"), 3, op=op)
        for n in (32, 33):
            where = " AND ".join(["PARAMCD='ALT'"] * n)
            call((f"SELECT PARAM FROM ADLB WHERE {where}", f"ADLB | where {where} | select PARAM"),
                 2 if n == 33 else 0, op="validate")
        return events, len(pair.timings)


class Rehearsal(unittest.TestCase):
    def test_alternative_paths_and_subsequent_effects(self):
        with ThreadPoolExecutor(3) as pool:
            jobs = [pool.submit(transcript, WORK, c, reverse=(c == "B")) for c in "ABC"]
            sql, pipeline, withheld = [job.result() for job in jobs]
        self.assertEqual(sql, pipeline)
        self.assertEqual(sql[0][10:], withheld[0][10:])
        self.assertEqual(withheld[0][:10], [(3, DENIED)] * 10)
        self.assertEqual(len(sql[0]), len(withheld[0]))
        print(len(sql[0]), "practice requests per condition,", sql[1] * 3,
              "paired worker invocations, plus retry controls", flush=True)

    def test_sql_diagnostics(self):
        with Paired(WORK, "A") as p:
            for sql in ("SELEC A FROM T", "SELECT FROM ADLB", "SELECT PARAM FRM ADLB",
                        "SELECT PARAM FORM ADLB", "SELECT PARAM", "SELECT PARAM FROM",
                        "SELECT PARAM FROM ADLB WHERE PARAM =", "SELECT PARAM FROM ADLB WHERE PARAM",
                        "SELECT PARAM FROM ADLB ORDER PARAM", "SELECT PARAM FROM ADLB WHERE PARAM = '",
                        "SELECT PARAM FROM ADLB JOIN ADD ON X=Y", "SELECT COUNT(*) FROM ADLB",
                        "SELECT * FROM ADLB", "SELECT PARAM FROM ADLB ORDER BY PARAM DESC",
                        "DELETE FROM ADLB", "SELECT X FROM 'file'", "SELECT X FROM D; SELECT X FROM T"):
                with self.subTest(sql=sql):
                    self.assertIn(p.ask(request("A", (sql, None)))[0], (2, 3))

    def test_adapter_errors_and_coverage_gaps_are_separate(self):
        with Paired(WORK, "B") as p:
            for expression in ("ADLB | select", "ADLB distinct PARAM", "ADLB | where PARAM=' | select PARAM"):
                data = request("B", (None, expression))
                self.assertEqual(p.ask(data)[0], 2)
            self.assertEqual(len(p.adapter_rejections), 3)
            self.assertEqual(p.calls, [])
            self.assertEqual([s.head["revision"] for s in p.studies], [1, 1])
            self.assertEqual(p.ask(request("B", DISCOVER, mode="values"))[0], 0)
        with Paired(WORK, "A") as p:
            req = request("A", ("SELECT CUSTOM(PARAM) FROM ADLB", None))
            self.assertRaises(CoverageGap, p.ask, req)
            self.assertTrue(p.halted)
            self.assertRaises(CoverageGap, p.ask, request("A", DISCOVER))
            self.assertEqual(p.calls, [])

    def test_identical_leaks_stop_before_any_forwarding(self):
        for fault in ("extra", "wrong_pair", "leak", "status", "whitespace", "duplicate", "scan"):
            with self.subTest(fault=fault), Paired(WORK, "A") as p:
                original = p._observe

                def corrupted(*args):
                    observed, ticket = original(*args)
                    wire = observed["wire"]
                    if fault == "status":
                        observed["status"] = 3
                    elif fault == "scan":
                        observed["scan"] = False
                    else:
                        observed["wire"] = {
                            "extra": b'{"extra":true,' + wire[1:],
                            "wrong_pair": wire.replace(b"Week 2", b"Week 5"),
                            "leak": wire.replace(b"Week 2", b"PRIVATE_SEED"),
                            "whitespace": b" " + wire,
                            "duplicate": b'{"version":2,' + wire[1:],
                        }[fault]
                        self.assertNotEqual(observed["wire"], wire)
                    return observed, ticket

                with patch.object(p, "_observe", corrupted):
                    self.assertRaises(Mismatch, p.ask, request("A", visits("ALT"), mode="values"))
                self.assertTrue(p.halted)
                self.assertEqual(p.calls, [])
                self.assertEqual(len(p.timings), 2)

    def test_private_recipe_binding_is_checked(self):
        for key in ("key", "version", "owner", "parent", "expires", "source", "floor", "step"):
            with self.subTest(key=key), Paired(WORK, "A") as p:
                study = p.studies[1]
                original = study.records

                def incorrect():
                    events = original()
                    events[-1]["Finish"]["outcome"]["Delivered"]["recipe"][key] = "wrong"
                    return events

                with patch.object(study, "records", incorrect):
                    self.assertRaises(Mismatch, p.ask, request("A", DISCOVER))
                self.assertTrue(p.halted)
                self.assertEqual(p.calls, [])
                self.assertEqual(p.handles, {})


if __name__ == "__main__":
    WORK = Path(sys.argv.pop(1)).resolve()
    unittest.main()
