"""Reproduce the installed ADLB tutorial. Only public training cases, never scored."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from check_paired import DISCOVER, request, visits
from driver import Blocked, DENIED, encode
from exploration import provision
from fence import BoundaryLost
from install import sha
from lesson import Lesson, REQUESTS, Stopped, material
from paired import CoverageGap


def call(lesson, args=(), query=None):
    received = []
    raw = b"" if query is None else encode(query).encode()

    def forward(status, wire):
        # The protected, complete decision must already exist at the send.
        path = lesson.audit / f"{lesson.count:02}-prepared.json"
        event = json.loads(path.read_bytes())
        assert event["payload"]["status"] == status
        assert event["payload"]["wire"].encode() == wire
        assert event["heads"] == [s.head for s in lesson.pair.studies]
        received.append((status, wire))
        return len(wire)

    assert lesson.request(args, raw, forward) is None
    assert len(received) == 1
    return received[0]


def verify_audit(lesson):
    chain = lesson.context
    order = [(0, "start")]
    for number in range(1, lesson.count + 1):
        order.extend((number, stage) for stage in ("request", "prepared", "sent"))
    assert len(list(lesson.audit.iterdir())) == len(order)
    for number, stage in order:
        raw = (lesson.audit / f"{number:02}-{stage}.json").read_bytes()
        event = json.loads(raw)
        assert event["number"] == number and event["stage"] == stage and event["previous"] == chain
        chain = sha(raw)
    assert chain == lesson.chain


def exercise(work, condition, case):
    with Lesson(work, condition, case=case, reverse=(case == "changed")) as lesson:
        skill = lesson.skill()
        status, help_text = call(lesson, ("--help",))
        assert status == 0 and skill.endswith(help_text)
        assert (b'"pipeline"' in help_text) == (condition == "B")
        assert (b'"sql"' in help_text) == (condition != "B")
        assert not any(token in skill for token in (b"ADLB", b"PARAMCD", b"Week 2", b"ALT", b"AST", b"ZX"))
        status, wire = call(lesson, ("discover",))
        assert status == 0 and json.loads(wire)["result"]["datasets"] == ["ADLB"]
        status, wire = call(lesson, ("describe", "ADLB"))
        fields = json.loads(wire)["result"]["fields"]
        assert status == 0 and [f["name"] for f in fields] == ["PARAMCD", "PARAM", "AVISIT", "AVISITN"]
        codes = [t["code"] for t in fields[0]["codelist"]["terms"]]
        assert codes == ["ALT", "AST"]
        assert call(lesson, ("describe", "ADAE")) == (3, b'{"error":"denied","version":1}\n')
        assert len(lesson.pair.calls) == 0

        def ask(pair, *, mode="values", op="query", deny=False, token=None):
            body = request(condition, pair, mode=mode, op=op, token=token)
            status, wire = call(lesson, query=body)
            if deny:
                assert (status, wire) == (3, DENIED)
                return
            assert status == 0
            return json.loads(wire)["result"]

        withheld = condition == "C"
        pairs = ask(DISCOVER, deny=withheld)
        if withheld:
            # The harness delivered a real request. The control condition
            # must never substitute a metadata lookup or its own rejection.
            assert len(lesson.pair.calls) == 1 and not lesson.pair.adapter_rejections
            for study in lesson.pair.studies:
                denial = study.records()[-1]["Denial"]
                assert denial["reason"] == "denied" and not denial["receipt"]["scan_started"]
        else:
            assert pairs["rows"] == [["ALT", "Alanine"], ["ZX", "Example"]]
            novel, = [code for code, _ in pairs["rows"] if code not in codes]
            assert novel == "ZX"
            assert ask(visits(novel), op="validate")["terminology"] == ["absent_from_version"]
            assert ask(visits(novel))["rows"] == ([["Week 4", 4]] if case == "lesson" else [["Week 2", 2]])
        assert ask(visits("AST"), op="validate", mode="reference")["terminology"] == ["declared"]
        absent = ask(visits("AST"), deny=withheld)
        if not withheld:
            assert absent["rows"] == []
        for name in ("AVAL", "USUBJID"):
            ask((f"SELECT {name} FROM ADLB", f"ADLB | select {name}"), deny=True, mode="reference")
        ordered = ask(visits("ALT"), deny=withheld)
        if not withheld:
            early = ["Week 2", 2] if case == "lesson" else ["Week 4", 4]
            assert ordered["rows"] == [early, ["Week 10", 10]]
        handle = ask(DISCOVER, mode="reference")
        assert set(handle) == {"kind", "result_ref"}
        follow = ("SELECT PARAM FROM RESULT_REF WHERE PARAMCD = 'ALT'",
                  "RESULT_REF | where PARAMCD = 'ALT' | select PARAM")
        child = ask(follow, token=handle["result_ref"], mode="reference")
        assert child["kind"] == "reference" and child != handle
        verify_audit(lesson)
        return lesson.count, skill, ordered


class Tutorial(unittest.TestCase):
    def test_worked_example(self):
        with ThreadPoolExecutor(3) as pool:
            for case in ("lesson", "changed"):
                jobs = [pool.submit(exercise, WORK, c, case) for c in "ABC"]
                a, b, c = (job.result() for job in jobs)
                self.assertEqual(a[1], c[1])
                self.assertNotEqual(a[1], b[1])
                self.assertEqual(a[2], b[2])
                self.assertIsNone(c[2])
                print(case, a[0], b[0], c[0], "checked commands across the three conditions", flush=True)

    def test_catalog_matches_at_enrollment_and_handoff(self):
        with provision(WORK, "lesson", "A") as study:
            study.deployment["catalog_digest"] = "0" * 64
            self.assertRaises(Blocked, study.enroll)
        with Lesson(WORK, "A", released=False) as lesson:
            self.assertNotIn(b"codelist", call(lesson, ("describe", "ADLB"))[1])
            self.assertEqual(call(lesson, query=request("A", DISCOVER, mode="values"))[0], 0)
            lesson.metadata["describe"]["fields"][0]["name"] = "UNAPPROVED"
            self.assertRaises(BoundaryLost, call, lesson, ("describe", "ADLB"))
            self.assertRaises(Stopped, call, lesson, ("--help",))

    def test_material_replacement_stops_before_any_new_response(self):
        for name in ("SKILL.md", "help.md"):
            # Stage another real copy of the materials before binding the
            # session. The worker and the shared source are unaffected.
            with self.subTest(name=name), tempfile.TemporaryDirectory(dir=WORK) as folder:
                root = Path(folder)
                copied = root / "installed/pipeline"
                shutil.copytree(WORK / "installed/pipeline", copied)
                shutil.copy2(WORK / "manifest.json", root / "manifest.json")
                with patch("lesson.material", return_value=material(root, "B")), Lesson(WORK, "B") as lesson:
                    self.assertTrue(lesson.skill())
                    self.assertEqual(call(lesson, ("--help",))[0], 0)
                    (copied / name).write_bytes(b"unapproved material")
                    self.assertRaises(BoundaryLost, call, lesson, ("--help",))
                    self.assertRaises(Stopped, lesson.skill)
                self.assertRaises(BoundaryLost, material, root, "B")
        with Lesson(WORK, "A") as lesson:
            lesson._help = b"wrong help"
            self.assertRaises(BoundaryLost, call, lesson, ("--help",))

    def test_replacement_requires_a_stop(self):
        for operation in ("discovery", "query"):
            with self.subTest(operation=operation), Lesson(WORK, "A") as lesson:
                self.assertEqual(call(lesson, query=request("A", DISCOVER, mode="values"))[0], 0)
                first = lesson.pair.studies[0]
                manifest = json.loads((WORK / "manifest.json").read_bytes())
                changed = WORK / manifest["fixture_root"] / "changed/adlb.json"
                first.file.write_bytes(changed.read_bytes())
                if operation == "discovery":
                    self.assertRaises(BoundaryLost, call, lesson, ("discover",))
                else:
                    self.assertRaises(BoundaryLost, call, lesson, (), request("A", visits("ZX"), mode="values"))
                    self.assertTrue(first.suspended.exists() and (first.root / "state/suspended").exists())
                    denial = first.records()[-1]["Denial"]
                    self.assertEqual(denial["reason"], "stale")
                    self.assertFalse(denial["receipt"]["scan_started"])
                self.assertFalse((lesson.audit / "02-sent.json").exists())
                self.assertRaises(Stopped, call, lesson, ("discover",))

    def test_audit_and_final_liveness_are_mandatory(self):
        for route in ("static", "query", "adapter"):
            with self.subTest(route=route), Lesson(WORK, "B") as lesson:
                args, question = {
                    "static": (("discover",), None),
                    "query": ((), request("B", DISCOVER, mode="values")),
                    "adapter": ((), request("B", (None, "ADLB | select"))),
                }[route]
                original = lesson._log

                def expired(stage, data):
                    original(stage, data)
                    if stage == "prepared":
                        lesson.pair.studies[0].receiver.close()

                with patch.object(lesson, "_log", expired):
                    self.assertRaises(BoundaryLost, call, lesson, args, question)
                self.assertFalse((lesson.audit / "01-sent.json").exists())
                self.assertRaises(Stopped, call, lesson, ("discover",))
        with Lesson(WORK, "A") as lesson:
            call(lesson, ("discover",))
            (lesson.audit / "01-sent.json").write_bytes(b"{}")
            self.assertRaises(BoundaryLost, call, lesson, ("describe", "ADLB"))

    def test_budget_transport_and_terminal_send(self):
        for args, raw in [(("audit",), b""), (("describe", "../file"), b""),
                          (("discover",), b"{}"), ((), b"{}\nJSON\nid"), ((), b"x" * 65537)]:
            with self.subTest(args=args), Lesson(WORK, "A") as lesson:
                self.assertRaises(Stopped, lesson.request, args, raw, self.fail)
                self.assertFalse(lesson.pair.calls)
        with Lesson(WORK, "A") as lesson:
            lesson.deadline = time.monotonic() - 1
            self.assertRaises(Stopped, call, lesson, ("discover",))
        with Lesson(WORK, "C") as lesson:
            for _ in range(REQUESTS):
                call(lesson, ("discover",))
            self.assertRaises(Stopped, call, lesson, ("discover",))
        with Lesson(WORK, "A") as lesson:
            self.assertRaises(CoverageGap, call, lesson, (), request("A", ("SELECT CUSTOM(X) FROM ADLB", None)))
            self.assertRaises(Stopped, call, lesson, ("discover",))
        with Lesson(WORK, "A") as lesson:
            def lost(*_):
                raise BrokenPipeError()

            self.assertRaises(BrokenPipeError, lesson.request, ("discover",), b"", lost)
            self.assertTrue((lesson.audit / "01-prepared.json").exists())
            self.assertFalse((lesson.audit / "01-sent.json").exists())
            self.assertRaises(Stopped, call, lesson, ("discover",))

    def test_no_credit_without_full_delivery_confirmation(self):
        for outcome in ("false", "zero", "partial", "timeout", "missing"):
            with self.subTest(outcome=outcome), Lesson(WORK, "A") as lesson:
                def short(status, wire):
                    if outcome == "timeout":
                        raise TimeoutError()
                    return {"false": False, "zero": 0, "partial": len(wire) - 1, "missing": None}[outcome]

                raw = encode(request("A", DISCOVER, mode="values")).encode()
                with self.assertRaises((BrokenPipeError, TimeoutError)):
                    lesson.request((), raw, short)
                self.assertTrue((lesson.audit / "01-prepared.json").exists())
                self.assertFalse((lesson.audit / "01-sent.json").exists())
                self.assertRaises(Stopped, call, lesson, ("discover",))
                for study in lesson.pair.studies:
                    self.assertIn("Delivered", study.records()[-1]["Finish"]["outcome"])

    def test_log_interruption_is_terminal_before_and_after_write(self):
        for stage in ("prepared", "sent"):
            with self.subTest(stage=stage), Lesson(WORK, "A") as lesson:
                log = lesson._log
                observed = []

                def interrupt(name, data):
                    if name == stage:
                        raise OSError("interrupted")
                    log(name, data)

                def forward(status, wire):
                    observed.append(status)
                    return len(wire)

                raw = encode(request("A", DISCOVER, mode="values")).encode()
                with patch.object(lesson, "_log", interrupt), self.assertRaises(OSError):
                    lesson.request((), raw, forward)
                self.assertEqual(observed, [] if stage == "prepared" else [0])
                self.assertFalse((lesson.audit / "01-sent.json").exists())
                self.assertRaises(Stopped, call, lesson, ("discover",))
                for study in lesson.pair.studies:
                    self.assertIn("Delivered", study.records()[-1]["Finish"]["outcome"])

    def test_transport_bytes_and_adapter_expansion(self):
        for condition in "AB":
            with self.subTest(condition=condition), Lesson(WORK, condition) as lesson:
                received = []

                def forward(status, wire):
                    received.append((status, json.loads(wire)))
                    return len(wire)

                for escaped in (False, True):
                    body = request(condition, visits("測定's"), mode="values")
                    raw = json.dumps(body, ensure_ascii=escaped).replace("'", r"\u0027").encode()
                    raw = raw[:-1] + b" " * (65536 - len(raw)) + b"}"
                    self.assertEqual(len(raw), 65536)
                    lesson.request((), raw, forward)
                    status, response = received[-1]
                    self.assertEqual((status, response["result"]["rows"]), (0, []))
                self.assertEqual(len(lesson.pair.calls), 2)
                self.assertRaises(Stopped, lesson.request, (), raw + b" ", forward)
                self.assertEqual(len(received), 2)

        with Lesson(WORK, "B") as lesson:
            raw = encode(request("B", (None, "ADLB|distinct PARAMCD,PARAM"), mode="values"))
            # Unlike trailing envelope whitespace, these bytes survive translation.
            padded = raw.replace("PARAMCD,", "PARAMCD," + " " * (65536 - len(raw)))
            self.assertEqual(len(padded.encode()), 65536)
            self.assertRaisesRegex(CoverageGap, "translated request", lesson.request, (),
                                   padded.encode(), self.fail)
            self.assertEqual(lesson.pair.calls, [])
            self.assertRaises(Stopped, call, lesson, ("discover",))


if __name__ == "__main__":
    WORK = Path(sys.argv.pop(1)).resolve()
    unittest.main()
