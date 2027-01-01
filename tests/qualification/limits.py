"""Installed limit checks on generated synthetic members and disposable workers."""
import json
from pathlib import Path
import re
import resource
import signal
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

from controls import VISITS, SUCCESS
from driver import Audience, Blocked, DEFINITION, DENIED, encode, proof


def limits(**settings):
    policy = DEFINITION
    for name, value in settings.items():
        policy, changed = re.subn(rf"(?m)^{name} = [0-9]+$", f"{name} = {value}", policy)
        assert changed == 1
    return policy


class InstalledLimits(unittest.TestCase):
    def test_whole_distinct_response_or_no_values(self):
        policy = limits(source_rows=20002, distinct_tuples=10000)
        request = dict(version=2, command=dict(op="query", output="values",
                       sql="SELECT DISTINCT PARAMCD, PARAM FROM ADLB"))
        for size in (10000, 10001):
            with self.subTest(size=size), Audience(WORK, f"bounds_{size}", policy=policy) as a:
                a.enroll()
                reply = a.ask(request)
                terminal = a.records()[-1]["Finish"]
                receipt = terminal["receipt"]
                self.assertTrue(receipt["scan_started"])
                if size == 10000:
                    pairs = [[f"P{i:05}", "Test"] for i in range(size)]
                    wire = dict(result=dict(columns=["PARAMCD", "PARAM"], kind="values", rows=pairs), version=2)
                    self.assertEqual(reply, (0, (encode(wire) + "\n").encode()))
                    self.assertTrue(receipt["complete"])
                    self.assertEqual(receipt["summary"], dict(empty=False, support_met=True))
                else:
                    self.assertEqual(reply, (3, DENIED))
                    self.assertFalse(receipt["complete"])
                    self.assertIsNone(receipt["summary"])
                    self.assertEqual(terminal["outcome"], dict(Failed=dict(reason="limit")))
                    self.assertNotIn("assess", a.trace)

    def test_narrow_row_wire_and_source_limits(self):
        with Audience(WORK) as measure:
            length = measure.file.stat().st_size
        for name, allowed in (("source_bytes", length), ("source_rows", 7),
                              ("response_bytes", len(SUCCESS[1]))):
            for delta in (0, -1):
                with self.subTest(name=name, delta=delta), Audience(
                        WORK, policy=limits(**{name: allowed + delta})) as a:
                    if name == "source_bytes" and delta:
                        self.assertRaises(Blocked, a.enroll)
                        self.assertEqual(a.head["revision"], 0)
                        continue
                    a.enroll()
                    self.assertEqual(a.ask(VISITS), SUCCESS if not delta else (3, DENIED))
                    if delta:
                        receipt = a.records()[-1]["Finish"]["receipt"]
                        self.assertEqual(receipt["failure"], "limit")
                        self.assertEqual(receipt["complete"], name == "response_bytes")

    def test_process_memory_ceiling_is_checked_before_enrollment(self):
        # This checks rejection on an actual, already running process. It
        # does not claim to cap allocations between RSS samples.
        with Audience(WORK, policy=limits(working_bytes=1)) as a:
            self.assertRaises(Blocked, a.enroll)
            self.assertEqual(a.head["revision"], 0)
            self.assertNotIn("compute", a.trace)

    def test_short_deadline_crossed_after_reservation(self):
        with Audience(WORK, policy=limits(seconds=1)) as a:
            a.enroll()
            delayed = []

            def delay(key, line, fields):
                if json.loads(line)["command"].get("phase") == "compute":
                    delayed.append(True)
                    time.sleep(1.1)
                return proof(key, line, fields)

            with patch("driver.proof", delay):
                self.assertRaises(TimeoutError, a.ask, VISITS)
            self.assertEqual(delayed, [True])
            self.assertIn("Reserve", a.records()[-1])
            self.assertNotIn("handoff", a.trace)
            self.assertNotIn("assess", a.trace)
            self.assertRaises(Blocked, a.ask, VISITS)

    def test_narrow_watchdog_stops_a_stalled_scan_before_assessment(self):
        with Audience(WORK, policy=limits(seconds=1)) as a:
            a.enroll()
            start = subprocess.Popen
            workers = []

            def capture(argv, **kwargs):
                proc = start(argv, **kwargs)
                if argv[0] == a.binary:
                    workers.append(proc)
                return proc

            def stall(phase):
                if phase == "compute":
                    # The reservation is committed. Simulate a decoder which
                    # cannot execute a row callback or check its own deadline.
                    workers[0].send_signal(signal.SIGSTOP)

            before = time.monotonic()
            with patch("driver.subprocess.Popen", capture):
                self.assertRaises(TimeoutError, a.ask, VISITS, fault=stall)
            elapsed = time.monotonic() - before
            self.assertLess(elapsed, 3)
            self.assertGreaterEqual(elapsed, 0.9)
            self.assertEqual(len(workers), 1)
            self.assertEqual(workers[0].poll(), -signal.SIGKILL)
            self.assertIn("Reserve", a.records()[-1])
            self.assertNotIn("assess", a.trace)
            self.assertNotIn("handoff", a.trace)
            self.assertRaises(Blocked, a.ask, VISITS)

    def test_timeout_after_commit_never_replays_a_response(self):
        with Audience(WORK, policy=limits(seconds=1)) as a:
            a.enroll()
            ticket = a.ticket(VISITS)

            def slow_handoff(phase):
                if phase == "handoff":
                    time.sleep(1.1)

            self.assertRaises(TimeoutError, a.worker, VISITS, ticket, fault=slow_handoff)
            snapshot = a.records()
            self.assertIn("Delivered", snapshot[-1]["Finish"]["outcome"])
            self.assertIn("handoff", a.trace)
            self.assertRaises(Blocked, a.worker, VISITS, ticket)
            self.assertRaises(Blocked, a.ask, VISITS)
            self.assertEqual(a.records(), snapshot)

    @unittest.skipUnless(sys.platform == "darwin", "Mac worker allocation controls")
    def test_mac_heap_limits_and_refusal_during_scan(self):
        for ceiling in (128 << 20, 64 << 20):
            with self.subTest(ceiling=ceiling), Audience(WORK, policy=limits(working_bytes=ceiling)) as a:
                a.enroll()
                self.assertEqual(a.resources["rust_heap"], ceiling // 8 * 6)
                self.assertEqual(a.resources["sqlite_heap"], ceiling // 8)
                self.assertIsNone(a.resources["cap"])
                self.assertEqual(a.ask(VISITS), SUCCESS)
                ticket = a.ticket(VISITS)
                self.assertEqual(a.worker(VISITS, ticket, interrupt=True), (3, DENIED))
                history = a.records()
                self.assertIn("Reserve", history[-2])
                terminal = history[-1]["Finish"]
                self.assertEqual(terminal["outcome"], dict(Failed=dict(reason="interrupted")))
                self.assertTrue(terminal["receipt"]["scan_started"])
                self.assertFalse(terminal["receipt"]["complete"])
                self.assertNotIn("assess", a.trace)
                # The fixed refusal also goes through the audited handoff.
                self.assertEqual(a.trace.count("handoff"), 1)
                self.assertEqual(a.worker(VISITS, ticket), (3, DENIED))
                self.assertNotIn("compute", a.trace)
                self.assertEqual(a.ask(VISITS), SUCCESS)
                self.assertEqual(a.records()[:len(history)], history)

    @unittest.skipUnless(sys.platform == "darwin", "Mac private worker allocation abort")
    def test_mac_infallible_allocation_cannot_forward_or_retry(self):
        with Audience(WORK) as a:
            a.enroll()
            ticket = a.ticket(VISITS)
            with self.assertRaisesRegex(Blocked, "^worker allocation aborted$"):
                a.worker(VISITS, ticket, interrupt=True, allocation_abort=True)
            snapshot = a.records()
            self.assertIn("Reserve", snapshot[-1])
            self.assertNotIn("assess", a.trace)
            self.assertNotIn("handoff", a.trace)
            self.assertNotIn("ready", json.loads(a.interlock.read_bytes()))
            self.assertRaises(Blocked, a.worker, VISITS, ticket)
            a.connect()
            self.assertRaises(Blocked, a.ask, VISITS)
            self.assertEqual(a.records(), snapshot)

    @unittest.skipUnless(sys.platform == "linux", "Linux hard address-space control")
    def test_linux_process_ceiling_before_decode(self):
        ceiling = 64 << 20
        with Audience(WORK, policy=limits(working_bytes=ceiling)) as a:
            a.enroll()
            self.assertTrue(0 < a.resources["mapped"] <= a.resources["cap"] <= ceiling)
            print("Before native decoding, bytes", a.resources, flush=True)
            start = subprocess.Popen
            workers, checked = [], []

            def capture(argv, **kwargs):
                proc = start(argv, **kwargs)
                if argv[0] == a.binary:
                    workers.append(proc)
                return proc

            def verify(phase):
                if phase == "compute":
                    soft, hard = resource.prlimit(workers[0].pid, resource.RLIMIT_AS)
                    self.assertTrue(0 < soft <= hard <= ceiling)
                    checked.append(phase)

            with patch("driver.subprocess.Popen", capture):
                self.assertEqual(a.ask(VISITS, fault=verify), SUCCESS)
            self.assertEqual(checked, ["compute"])
            # The signed interruption probe must encounter a real allocator
            # refusal under the Linux cap at the first row, never a release.
            ticket = a.ticket(VISITS)
            self.assertEqual(a.worker(VISITS, ticket, interrupt=True), (3, DENIED))
            history = a.records()
            self.assertIn("Reserve", history[-2])
            terminal = history[-1]["Finish"]
            self.assertEqual(terminal["outcome"], dict(Failed=dict(reason="interrupted")))
            self.assertTrue(terminal["receipt"]["scan_started"])
            self.assertFalse(terminal["receipt"]["complete"])
            self.assertNotIn("assess", a.trace)
            self.assertEqual(a.worker(VISITS, ticket), (3, DENIED))
            self.assertNotIn("compute", a.trace)
            self.assertEqual(a.ask(VISITS), SUCCESS)
            self.assertEqual(a.records()[:len(history)], history)

    def test_supervisor_stops_an_unresponsive_worker(self):
        with Audience(WORK) as a:
            a.enroll()
            start = subprocess.Popen
            workers = []

            def freeze(argv, **kwargs):
                proc = start(argv, **kwargs)
                if argv[0] == a.binary:
                    # Only the disposable subprocess just created by this test.
                    proc.send_signal(signal.SIGSTOP)
                    workers.append(proc)
                return proc

            before = time.monotonic()
            with patch("driver.subprocess.Popen", freeze):
                self.assertRaises(TimeoutError, a.ask, VISITS)
            elapsed = time.monotonic() - before
            self.assertGreaterEqual(elapsed, 9.9)
            self.assertEqual(len(workers), 1)
            self.assertEqual(workers[0].poll(), -signal.SIGKILL)
            self.assertEqual(a.head["revision"], 1)
            self.assertNotIn("handoff", a.trace)
            self.assertRaises(Blocked, a.ask, VISITS)
            print(f"Unresponsive test worker reaped after {elapsed:.2f} seconds", flush=True)


if __name__ == "__main__":
    WORK = Path(sys.argv.pop(1)).resolve()
    unittest.main()
