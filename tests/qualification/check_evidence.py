"""Local report controls. No signing material, study inputs or external service."""
import json
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from evidence import ROOT, installation, report, timing
from install import digest


class Records(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.path = self.base / "checks.jsonl"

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


if __name__ == "__main__":
    unittest.main()
