"""Local report controls. No signing material, study inputs or external service."""
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from check_paired import CoverageGap, Mismatch, PairedResult
from evidence import REFERENCES, ROOT, failures, installation, report, timing
from install import digest


class Records(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.path = self.base / "checks.jsonl"
        self.files = {"tests/query_oracle/" + name: ("c"*64, 0, i, 1) for i, name in enumerate(REFERENCES)}
        self.files["tests/qualification/run.py"] = ("d"*64, 0, 100, 1)
        self.pin = self.enterContext(patch("evidence.source_pin", return_value=("a"*40, True, self.files)))

    def read(self):
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        raw = self.path.read_text()
        self.assertNotIn("PRIVATE_SEED", raw)
        self.assertNotIn(str(self.base), raw)
        return [json.loads(item) for item in raw.splitlines()]

    def test_failure_survives_cleanup_without_command_text_or_diagnostics(self):
        with self.assertRaises(subprocess.CalledProcessError):
            with report(self.path) as record:
                record.start("json", False)
                with record.step("compare", "json"):
                    raise subprocess.CalledProcessError(2, ["PRIVATE_SEED"], stderr=b"PRIVATE_SEED")
        result = self.read()
        self.assertEqual([r["event"] for r in result], ["started", "begin", "failed", "stopped"])
        self.assertEqual(result[2]["exit_code"], 2)
        self.assertEqual(result[2]["representation"], "json")
        self.assertEqual(result[2]["suite"], "compare")
        self.assertGreaterEqual(result[2]["elapsed_ns"], 0)

    def test_unexpected_gap_and_mismatch_remain_distinct(self):
        for exceptions, labels in (((CoverageGap,), ["reference_gap"]), ((Mismatch,), ["discrepancy"]),
                                   ((CoverageGap, Mismatch), ["reference_gap", "discrepancy"]),
                                   ((RuntimeError,), ["unresolved"])):
            class Injected(unittest.TestCase):
                def runTest(self):
                    for error in exceptions:
                        with self.subTest(error=error):
                            raise error("PRIVATE_SEED")

            result = unittest.TextTestRunner(stream=io.StringIO(), resultclass=PairedResult).run(Injected())
            error = subprocess.CalledProcessError(result.exit_code(), ["PRIVATE_SEED"])
            self.assertEqual(failures("check_paired", error), labels)
            self.assertEqual(failures("check_comparison", error), labels)
            self.assertEqual(failures("installation", error), ["unresolved"])
            self.assertNotIn("PRIVATE_SEED", json.dumps(labels))

    def test_completion_is_explicit_and_interruptions_do_not_pass(self):
        with report(self.path) as record:
            record.start("tutorial", False)
            with record.step("worked_example"):
                self.assertEqual(self.read()[-1]["event"], "begin")
            self.assertEqual(self.read()[-1]["event"], "passed")
        self.assertEqual(self.read()[-1]["event"], "completed")
        self.path = self.base / "interrupted.jsonl"
        with self.assertRaises(KeyboardInterrupt):
            with report(self.path) as record:
                with record.step("install"):
                    raise KeyboardInterrupt()
        self.assertEqual(self.read()[-1]["event"], "stopped")

    def test_output_must_be_private_new_and_separate(self):
        self.path.write_text("prior")
        symlink = self.base / "link"
        symlink.symlink_to(self.path)
        for target in (self.path, symlink):
            with self.assertRaises(FileExistsError), report(target):
                pass
        self.assertEqual(self.path.read_text(), "prior")
        with self.assertRaises(ValueError), report(ROOT / "forbidden.jsonl"):
            pass
        self.base.chmod(0o755)
        try:
            with self.assertRaises(ValueError), report(self.base / "public.jsonl"):
                pass
        finally:
            self.base.chmod(0o700)

    def test_installation_export_rechecks_files_and_omits_private_fields(self):
        directory = self.base / "installed"
        for name in ("rowdalf", "SKILL.md", "sql/SKILL.md", "sql/help.md", "pipeline/SKILL.md", "pipeline/help.md"):
            path = directory / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(b"PRIVATE_SEED")
        checksum = digest(directory / "rowdalf")
        lessons = {syntax: {"SKILL.md": checksum, "help.md": checksum} for syntax in ("pipeline", "sql")}
        m = dict(revision="a"*40, clean=True, release=True, binary=checksum, skill=checksum, lessons=lessons,
                 inputs={"PRIVATE_SEED": checksum}, signer="PRIVATE_SEED", fixture_root=str(self.base))
        (self.base / "manifest.json").write_text(json.dumps(m))
        with report(self.path) as record:
            with record.step("install") as data:
                data["candidate"] = installation(self.base)
        self.assertEqual(self.read()[1]["candidate"]["synthetic_inputs"], 1)
        (directory / "sql/help.md").write_bytes(b"changed")
        self.assertRaises(ValueError, installation, self.base)

    def test_only_exact_numeric_timing_samples_can_be_exported(self):
        path = self.base / "timing-json.json"
        with patch("evidence.oracle", return_value={"pilot.routine.ALT": {}}):
            good = {"pilot.routine.ALT": [1.235, 13]}
            path.write_text(json.dumps(good))
            self.assertEqual(timing(self.base, "compare", "json"), good)
            for wrong in ([], [1], [1, 2, 3], [1, True], [1, float("nan")], [1, -1], ["PRIVATE_SEED", 2]):
                path.write_text(json.dumps({"pilot.routine.ALT": wrong}))
                self.assertRaises(ValueError, timing, self.base, "compare", "json")
            for text in ('{"PRIVATE_SEED":[0,1]}', '{"pilot.routine.ALT":[0,1],"pilot.routine.ALT":[0,1]}'):
                path.write_text(text)
                self.assertRaises(ValueError, timing, self.base, "compare", "json")

    def test_post_creation_changes_cannot_complete(self):
        for fault in ("unlink", "file", "parent", "folder_mode", "mode", "link", "contents"):
            with self.subTest(fault=fault):
                folder = self.base / fault
                folder.mkdir(mode=0o700)
                path = folder / "record"
                with self.assertRaises((ValueError, OSError)), report(path) as record:
                    with record.step("compare"):
                        if fault == "unlink":
                            path.unlink()
                        elif fault == "file":
                            path.rename(folder / "saved")
                            path.write_bytes(b"")
                        elif fault == "parent":
                            folder.rename(self.base / "moved")
                            folder.mkdir(mode=0o700)
                        elif fault == "folder_mode":
                            folder.chmod(0o755)
                        elif fault == "mode":
                            path.chmod(0o644)
                        elif fault == "link":
                            os.link(path, folder / "other")
                        else:
                            raw = path.read_bytes()
                            path.write_bytes(raw.replace(b"begin", b"other"))
                if path.exists():
                    self.assertNotIn(b"completed", path.read_bytes())

    def test_changed_source_or_unrelated_build_never_completes(self):
        for fault in ("oracle", "runner", "restored", "commit", "dirty", "other_build", "other_state"):
            with self.subTest(fault=fault):
                self.path = self.base / (fault + ".jsonl")
                pin = "a"*40, True, self.files
                self.pin.return_value = pin
                with self.assertRaises(ValueError), report(self.path) as record:
                    record.start("full", False)
                    with record.step("install") as data:
                        data["candidate"] = dict(revision="b"*40 if fault == "other_build" else pin[0],
                                                 clean=fault != "other_state")
                    with record.step("compare", "json"):
                        if fault in ("runner", "oracle", "restored"):
                            filename = ("tests/qualification/run.py" if fault == "runner"
                                        else "tests/query_oracle/reference.py")
                            new = dict(self.files)
                            value, dev, ino, changed = new[filename]
                            new[filename] = (value if fault == "restored" else "b"*64, dev, ino, changed+1)
                            self.pin.return_value = pin[0], True, new
                        else:
                            self.pin.return_value = ("b"*40 if fault == "commit" else pin[0],
                                                     fault != "dirty", self.files)
                events = [line["event"] for line in self.read()]
                self.assertEqual(events[-2:], ["failed", "stopped"])
                self.assertNotIn("completed", events)


if __name__ == "__main__":
    unittest.main()
