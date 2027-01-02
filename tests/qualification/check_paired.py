"""Public, unscored rehearsal of the exploratory query harness."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

from driver import Blocked, DENIED
from fence import BoundaryLost
from paired import CoverageGap, Mismatch, Paired


class PairedResult(unittest.TextTestResult):
    """Preserve typed failures without copying a trace into the report."""
    gaps = False
    mismatches = False

    def remember(self, err):
        if err is not None:
            self.gaps |= isinstance(err[1], CoverageGap)
            self.mismatches |= isinstance(err[1], Mismatch)

    def addError(self, test, err):
        self.remember(err)
        super().addError(test, err)

    def addSubTest(self, test, subtest, err):
        self.remember(err)
        super().addSubTest(test, subtest, err)

    def exit_code(self):
        if self.wasSuccessful():
            return 0
        if self.gaps or self.mismatches:
            return 80 + int(self.gaps) + 2 * int(self.mismatches)
        return 1


def paired_main():
    class Runner(unittest.TextTestRunner):
        resultclass = PairedResult

    result = unittest.main(testRunner=Runner, exit=False).result
    raise SystemExit(result.exit_code())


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

    def test_integer_literal_bounds_in_both_interfaces(self):
        # Literal bounds are wider than the signed values in the fixture.
        # In-range equality can produce a reference without confirming a match.
        cases = [("2", True), (str(-(2**63)), True), (str(2**63 - 1), True),
                 (str(2**63), True), (str(2**64 - 1), True),
                 ("000" + str(2**64 - 1), True), (str(2**64), False),
                 (str(-(2**63) - 1), False), ("9" * 5000, False)]
        for condition in "AB":
            with self.subTest(condition=condition), Paired(WORK, condition) as p:
                for literal, valid in cases:
                    pair = (f"SELECT AVISITN FROM ADLB WHERE AVISITN = {literal}",
                            f"ADLB | where AVISITN = {literal} | select AVISITN")
                    for op in ("validate", "query"):
                        status, wire = p.ask(request(condition, pair, op=op))
                        reply = json.loads(wire)
                        if valid:
                            self.assertEqual(status, 0)
                            kind = "validation" if op == "validate" else "reference"
                            self.assertEqual(reply["result"]["kind"], kind)
                        else:
                            self.assertEqual((status, reply),
                                             (2, {"version": 2, "error": "unsupported_operation"}))
                self.assertEqual(p.adapter_rejections, [])
                self.assertEqual(len(p.timings), 4 * len(cases))

    def test_real_range_is_distinct_from_an_integer_type_error(self):
        # A representable real never becomes an integer, even at exact zero.
        # The reference and receipt checks also require no membership scan.
        cases = {
            "unsupported_operation": ("1e9999", "-1E+9999", "1e-324", "-0.01e-9999",
                                      "1.7976931348623159e308"),
            "expected_integer": ("0.0", "-0e9999", "0.000E-9999", "5e-324", "-5e-324",
                                 "2.0", "2e0", "1.7976931348623157e308"),
        }
        for condition in "AB":
            with self.subTest(condition=condition), Paired(WORK, condition) as p:
                for expected, literals in cases.items():
                    for literal in literals:
                        pair = (f"SELECT AVISITN FROM ADLB WHERE AVISITN = {literal}",
                                f"ADLB | where AVISITN = {literal} | select AVISITN")
                        for op in ("validate", "query"):
                            status, wire = p.ask(request(condition, pair, op=op))
                            self.assertEqual((status, json.loads(wire)),
                                             (2, {"version": 2, "error": expected}))
                self.assertEqual(p.adapter_rejections, [])
                self.assertEqual(len(p.timings), 4 * sum(map(len, cases.values())))

    def test_sql_diagnostics(self):
        with Paired(WORK, "A") as p:
            for sql in ("SELEC A FROM T", "SELECT FROM ADLB", "SELECT PARAM FRM ADLB",
                        "SELECT PARAM ADLB", "SELECT * FROM 'file'",
                        "SELECT * FROM file:///example.json",
                        "SELECT PARAM FORM ADLB", "SELECT PARAM", "SELECT PARAM FROM",
                        "SELECT PARAM FROM ADLB WHERE PARAM =", "SELECT PARAM FROM ADLB WHERE PARAM",
                        "SELECT PARAM FROM ADLB WHERE PARAM = ORDER BY PARAM",
                        "SELECT PARAM FROM ADLB WHERE PARAM = AND PARAMCD = 'x'",
                        "SELECT PARAM FROM ADLB ORDER PARAM", "SELECT PARAM FROM ADLB WHERE PARAM = '",
                        "SELECT PARAM FROM ADLB JOIN ADD ON X=Y", "SELECT COUNT(*) FROM ADLB",
                        "SELECT * FROM ADLB", "SELECT PARAM FROM ADLB ORDER BY PARAM DESC",
                        "DELETE FROM ADLB", "SELECT X FROM 'file'", "SELECT X FROM D; SELECT X FROM T"):
                with self.subTest(sql=sql):
                    self.assertIn(p.ask(request("A", (sql, None)))[0], (2, 3))

    def test_adapter_errors_and_coverage_gaps_are_separate(self):
        with Paired(WORK, "B") as p:
            for expression in ("ADLB | select", "ADLB distinct PARAM", "ADLB | select FROM",
                               "ADLB | where PARAM=' | select PARAM"):
                data = request("B", (None, expression))
                self.assertEqual(p.ask(data)[0], 2)
            self.assertEqual(len(p.adapter_rejections), 4)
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
        # Prove both callbacks are live on an intact reply. Corrupt each
        # observation after its worker returns, before comparing the pair.
        def prepare(status, wire):
            callbacks.append(("prepare", status, len(wire)))

        def forward(status, wire):
            callbacks.append(("forward", status, len(wire)))
            return len(wire)

        answers = {}
        for condition in "ABC":
            callbacks = []
            with Paired(WORK, condition) as p:
                question = request(condition, visits("ALT"), mode="values")
                reply = p.ask(question, prepare=prepare, forward=forward)
                self.assertEqual(callbacks, [(step, reply[0], len(reply[1]))
                                             for step in ("prepare", "forward")])
                answers[condition] = reply
        self.assertEqual(answers["A"][0], 0)
        self.assertTrue(answers["B"] == answers["A"])
        self.assertTrue(answers["C"] == (3, DENIED))

        faults = ("extra", "wrong_pair", "leak", "status", "whitespace", "duplicate", "scan")
        cases = [(c, fault) for c in "AB" for fault in faults]
        # A genuine answer for A is itself a leak under C's narrower grant.
        for condition, fault in [*cases, ("C", "withheld")]:
            callbacks, injected = [], []
            with self.subTest(condition=condition, fault=fault), Paired(WORK, condition) as p:
                original = p._observe

                def corrupted(*args):
                    observed, ticket = original(*args)
                    wire = observed["wire"]
                    if fault == "withheld":
                        observed.update(status=answers["A"][0], wire=answers["A"][1], scan=True)
                    elif fault == "status":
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
                    injected.append(observed.copy())
                    return observed, ticket

                with patch.object(p, "_observe", corrupted):
                    question = request(condition, visits("ALT"), mode="values")
                    with self.assertRaises(Mismatch):
                        p.ask(question, prepare=prepare, forward=forward)
                self.assertEqual(len(injected), 2)
                self.assertTrue(injected[0] == injected[1])
                self.assertEqual(callbacks, [])
                self.assertTrue(p.halted)
                self.assertEqual(p.calls, [])
                self.assertEqual([index for index, _ in p.timings], [0, 1])
                self.assertEqual(p.adapter_rejections, [])
                self.assertRaises(CoverageGap, p.ask, question)

    def test_lost_authority_during_second_replica_never_forwards(self):
        for fault in ("disconnect", "suspend", "cut", "clinical", "checkpoint", "audit", "interrupted",
                      "replacement", "identity", "ambiguous"):
            with self.subTest(fault=fault), Paired(WORK, "A") as p:
                first, second = p.studies
                original = second.worker
                sent = []

                def between(*args, **kw):
                    if fault == "disconnect":
                        first.receiver.close()
                    elif fault == "suspend":
                        first.suspended.touch()
                    elif fault == "cut":
                        first.file.write_bytes(first.file.read_bytes() + b" ")
                    elif fault == "replacement":
                        other = first.file.with_suffix(".new")
                        other.write_bytes(first.file.read_bytes())
                        other.replace(first.file)
                    elif fault == "identity":
                        # Identical bytes, path and inode. The change time alone differs.
                        stamp = first.file.stat()
                        os.utime(first.file, ns=(stamp.st_atime_ns, stamp.st_mtime_ns - 1))
                        self.assertNotEqual(first.file.stat().st_ctime_ns, stamp.st_ctime_ns)
                    elif fault == "ambiguous":
                        first.file.with_name("AdLb.XpT").touch()
                    elif fault == "clinical":
                        (first.root / "clinical.toml").write_text("epoch=2\n")
                    elif fault == "checkpoint":
                        first.commit_head(dict(revision=0, chain="mismatch"))
                    elif fault == "audit":
                        (first.root / "audit/events.jsonl").write_text("")
                    elif fault == "interrupted":
                        kw["fault"] = "handoff"
                    return original(*args, **kw)

                question = request("A", DISCOVER, mode="values")
                with patch.object(second, "worker", between):
                    with self.assertRaises(Blocked if fault == "interrupted" else BoundaryLost):
                        p.ask(question, forward=lambda status, wire: sent.append(status) or len(wire))
                self.assertEqual(sent, [])
                self.assertRaises(CoverageGap, p.ask, question)
                for study in (first, second):
                    self.assertIn("Delivered", study.records()[-1]["Finish"]["outcome"])

    def test_permissions_are_part_of_authority(self):
        for path, mode in (("clinical.toml", 0o666), ("state", 0o755), ("audit", 0o755),
                           ("audit/events.jsonl", 0o644), ("workspaces", 0o777)):
            with self.subTest(path=path), Paired(WORK, "A") as p:
                first, second = p.studies
                original = second.worker
                sent = []

                def loss(*args, **kwargs):
                    (first.root / path).chmod(mode)
                    return original(*args, **kwargs)

                with patch.object(second, "worker", loss):
                    with self.assertRaises(BoundaryLost):
                        p.ask(request("A", DISCOVER), forward=lambda *v: sent.append(v))
                self.assertEqual(sent, [])
                self.assertTrue(p.halted)

    def test_final_liveness_follows_slow_checks(self):
        with Paired(WORK, "A") as p:
            first, last = p.bindings
            original = last.check
            sent = []

            def disconnect(*args):
                original(*args)
                first.study.receiver.close()

            with patch.object(last, "check", disconnect):
                with self.assertRaises(BoundaryLost):
                    p.ask(request("A", DISCOVER), forward=lambda *v: sent.append(v))
            self.assertEqual(sent, [])
            self.assertTrue(p.halted)

    def test_inactive_ticket_discards_even_a_real_denial(self):
        # Lose liveness after the first worker returns but before its refusal
        # can become evidence. The diagnostic stays inside the test supervisor.
        reasons = {"wall": "ticket expired", "elapsed": "deadline elapsed",
                   "restart": "deadline missing", "socket": "recipient unavailable"}
        for fault, reason in reasons.items():
            with self.subTest(fault=fault), Paired(WORK, "C") as pair:
                study, other = pair.studies
                original = study.worker
                before = other.head
                sent = []

                def intervene(data, ticket):
                    reply = original(data, ticket)
                    self.assertEqual(reply, (3, DENIED))
                    if fault == "wall":
                        clock.time.return_value = ticket["until"]
                    elif fault == "elapsed":
                        study.deadlines[ticket["submission"]] = time.monotonic()
                    elif fault == "restart":
                        study.deadlines.clear()
                    else:
                        study.receiver.close()
                    return reply

                query = request("C", DISCOVER, mode="values")
                with patch("driver.time", wraps=time) as clock, patch.object(study, "worker", intervene):
                    with self.assertRaisesRegex(BoundaryLost, "^" + reason + "$"):
                        pair.ask(query, forward=lambda *args: sent.append(args))
                self.assertEqual(other.head, before)
                self.assertEqual(sent, [])
                self.assertEqual(pair.calls, [])
                self.assertRaises(CoverageGap, pair.ask, query)

    def test_stale_denial_cannot_count_as_a_policy_refusal(self):
        with Paired(WORK, "C") as p:
            study = p.studies[1]
            original = study.records

            def stale():
                records = original()
                denial = records[-1]["Denial"]
                denial["reason"] = denial["receipt"]["failure"] = "stale"
                return records

            with patch.object(study, "records", stale):
                with self.assertRaisesRegex(Mismatch, "unrelated private refusal"):
                    p.ask(request("C", DISCOVER, mode="values"))
            self.assertTrue(p.halted)
            self.assertEqual(p.calls, [])

    def test_malformed_private_journal_stops_before_handoff(self):
        for fault in ("extra", "duplicate", "timestamp", "uuid", "link"):
            with self.subTest(fault=fault), Paired(WORK, "A") as p:
                study = p.studies[1]
                path = study.root / "audit/events.jsonl"
                original = study.worker
                sent = []

                def bad_journal(*args):
                    reply = original(*args)
                    lines = path.read_bytes().splitlines(keepends=True)
                    line = lines[-1]
                    prefix = b"".join(lines[:-1])
                    if fault == "link":
                        os.link(path, study.external / "copy")
                    elif fault == "duplicate":
                        path.write_bytes(prefix + b'{"transform":"PRIVATE_SEED",' + line[1:])
                    else:
                        record = json.loads(line)
                        key = dict(extra="unreviewed", timestamp="timestamp_ms", uuid="event_id")[fault]
                        record[key] = "PRIVATE_SEED"
                        path.write_bytes(prefix + json.dumps(record, separators=(",", ":")).encode() + b"\n")
                    return reply

                with patch.object(study, "worker", bad_journal):
                    with self.assertRaises(BoundaryLost):
                        p.ask(request("A", DISCOVER, mode="values"), forward=lambda *v: sent.append(v))
                self.assertEqual(sent, [])
                self.assertTrue(p.halted)

    def test_changed_case_and_unreleased_definitions(self):
        results = []
        for case in ("lesson", "changed"):
            with Paired(WORK, "A", case=case, released=False) as p:
                validate = request("A", visits("ALT"), op="validate")
                self.assertEqual(json.loads(p.ask(validate)[1])["result"]["terminology"], ["unverified"])
                results.append([p.ask(request("A", q, mode="values"))
                                for q in (DISCOVER, visits("ALT"), visits("ZX"), visits("AST"))])
        self.assertEqual(results[0][0], results[1][0])
        self.assertNotEqual(results[0][1], results[1][1])
        self.assertNotEqual(results[0][2], results[1][2])
        self.assertEqual(results[0][3], results[1][3])

    def test_foreign_handle_is_neither_forwarded_nor_reactivated(self):
        refine = ("SELECT PARAMCD FROM RESULT_REF", "RESULT_REF | select PARAMCD")
        for condition in "ABC":
            with self.subTest(condition=condition):
                with Paired(WORK, condition) as first:
                    wire = first.ask(request(condition, DISCOVER))[1]
                    parent = json.loads(wire)["result"]["result_ref"]
                    first.ask(request(condition, refine, token=parent))
                    stale = [token for pair in first.handles.items() for token in pair]
                    self.assertEqual(len(set(stale)), 4)
                with Paired(WORK, condition, case="changed") as second:
                    # The trusted test injects every old parent and child on
                    # both sides, including the side on which it was issued.
                    # No old mapping may become a new issuance.
                    for token in stale:
                        for op in ("validate", "query"):
                            self.assertEqual(second.ask(request(condition, refine, token=token, op=op)),
                                             (3, DENIED))
                            for s in second.studies:
                                denial = s.records()[-1]["Denial"]
                                self.assertEqual(denial["reason"], "denied")
                                self.assertFalse(denial["receipt"]["scan_started"])
                    self.assertEqual(second.handles, {})
                    wire = second.ask(request(condition, DISCOVER))[1]
                    fresh = json.loads(wire)["result"]["result_ref"]
                    self.assertNotIn(fresh, stale)
                    self.assertEqual(second.ask(request(condition, refine, token=fresh))[0], 0)
                    self.assertEqual(second.ask(request(condition, refine, token=parent)), (3, DENIED))

    def test_lineage_bound_precedes_unsupported_result_or_subject_filter(self):
        refine = ("SELECT DISTINCT PARAMCD, PARAM FROM RESULT_REF",
                  "RESULT_REF | distinct PARAMCD, PARAM")
        subject = ("SELECT PARAM FROM RESULT_REF WHERE USUBJID = 'forbidden'",
                   "RESULT_REF | where USUBJID = 'forbidden' | select PARAM")

        def exercise(condition):
            with Paired(WORK, condition) as p:
                wire = p.ask(request(condition, DISCOVER))[1]
                for _ in range(31):
                    token = json.loads(wire)["result"]["result_ref"]
                    wire = p.ask(request(condition, refine, token=token))[1]
                token = json.loads(wire)["result"]["result_ref"]
                self.assertEqual(len(p.handles), 32)
                for op in ("validate", "query"):
                    for question, mode in ((refine, "values"), (subject, "reference")):
                        test = request(condition, question, mode=mode, token=token, op=op)
                        self.assertEqual(p.ask(test), (3, DENIED))
                        for replica in p.studies:
                            denial = replica.records()[-1]["Denial"]
                            self.assertEqual(denial["reason"], "denied")
                            self.assertFalse(denial["receipt"]["scan_started"])

        with ThreadPoolExecutor(2) as pool:
            list(pool.map(exercise, "AB"))

    def test_final_write_failure_is_terminal_and_committed(self):
        with Paired(WORK, "A") as p:
            def closed(*_):
                raise BrokenPipeError()

            question = request("A", DISCOVER, mode="values")
            self.assertRaises(BrokenPipeError, p.ask, question, forward=closed)
            self.assertRaises(CoverageGap, p.ask, question)
            for study in p.studies:
                self.assertIn("Delivered", study.records()[-1]["Finish"]["outcome"])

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

    def test_a_matching_wire_cannot_excuse_wrong_private_authority(self):
        for fault in ("refusal", "checks", "approval", "spent", "compute", "review", "role", "profile",
                      "preflight", "assurance", "scope", "ticket", "definition"):
            condition = "C" if fault in ("refusal", "checks") else "A"
            with self.subTest(fault=fault), Paired(WORK, condition) as p:
                study = p.studies[1]
                original = study.records
                sent = []

                def corrupted():
                    rows = original()
                    if condition == "C":
                        receipt = rows[-1]["Denial"]["receipt"]
                        if fault == "refusal":
                            receipt["assessments"][-1]["action"] = "Release"
                        else:
                            receipt["catalog"].remove("Q04")
                    else:
                        pending = rows[-2]["Reserve"]
                        ev = pending["evidence"]
                        if fault == "approval":
                            pending["spent"] = dict(approval="unrelated")
                        elif fault == "spent":
                            rows[-1]["Finish"]["spent"] = dict(approval="unrelated")
                        elif fault == "compute":
                            ev["compute"] = "NoNewRisk"
                        elif fault == "review":
                            ev["review"] = True
                        elif fault == "role":
                            ev["roles"]["AVISIT"] = "test-code"
                        elif fault == "profile":
                            ev["profiles"]["USUBJID"] = ["descriptor"]
                        elif fault == "preflight":
                            ev["preflight"]["assessments"] = []
                        elif fault == "assurance":
                            ev["assurance"]["prior_history"] = False
                        elif fault == "scope":
                            ev["preflight"]["scope"] = rows[-1]["Finish"]["receipt"]["scope"] = "0" * 64
                        elif fault == "ticket":
                            pending["delivery_request"] = dict(stage="deliver")
                        else:
                            ev["preflight"]["definitions"] = []
                    return rows

                q = request(condition, visits("ZX"), mode="values",
                            op="validate" if fault == "definition" else "query")
                with patch.object(study, "records", corrupted):
                    with self.assertRaises(Mismatch):
                        p.ask(q, forward=lambda status, wire: sent.append(status) or len(wire))
                self.assertEqual(sent, [])
                self.assertTrue(p.halted)
                self.assertFalse(p.handles or p.calls)

    def test_independent_assessment_precedes_forwarding(self):
        questions = (
            ("empty", request("A", visits("ALT"), mode="values")),
            ("support", request("A", visits("ALT"), mode="values")),
            ("supervisor", request("A", visits("AST"), mode="values")),
            ("both", request("A", visits("AST"), mode="values")),
            ("catalog", request("A", DISCOVER, mode="values")),
            ("grade", request("A", DISCOVER, mode="values")),
            ("reference", request("A", visits("AST"))),
            ("spurious", request("A", DISCOVER, op="validate")),
        )
        for fault, question in questions:
            with self.subTest(fault=fault), Paired(WORK, "A") as p:
                study = p.studies[1]
                original = study.records
                seen = []

                def corrupted():
                    entries = original()
                    rc = entries[-1]["Finish"]["receipt"]
                    if fault == "catalog":
                        rc["catalog"].remove("R05")
                    elif fault == "grade":
                        rc["assessments"][-1]["grade"] = "Prohibited"
                    elif fault == "supervisor":
                        study.summaries[0]["empty"] = False
                    elif fault == "spurious":
                        study.summaries.append(dict(empty=True, support_met=None))
                    elif fault == "support":
                        rc["summary"]["support_met"] = False
                    else:
                        rc["summary"]["empty"] = not rc["summary"]["empty"]
                        if fault in ("both", "reference"):
                            study.summaries[0] = dict(rc["summary"])
                    return entries

                def send(status, wire):
                    seen.append(status)
                    return len(wire)

                with patch.object(study, "records", corrupted):
                    self.assertRaises(Mismatch, p.ask, question, forward=send)
                self.assertEqual(seen, [])
                self.assertTrue(p.halted)
                self.assertEqual(p.calls, [])
                self.assertEqual(p.handles, {})


if __name__ == "__main__":
    WORK = Path(sys.argv.pop(1)).resolve()
    paired_main()
