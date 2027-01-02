"""Challenge the independent clinical key without exposing any generated mapping."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import casebook
from install import build


class ClinicalKey(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.inputs, self.private = self.root / "inputs", self.root / "private"
        self.inputs.mkdir()
        self.private.mkdir()
        self.files = casebook.generate(self.inputs, self.private)
        self.original = casebook.reference(self.inputs, self.private)

    def edit(self, file, change):
        body = json.loads(file.read_bytes())
        change(body)
        file.write_text(json.dumps(body))
        with self.assertRaises(ValueError):
            casebook.reference(self.inputs, self.private)

    def test_distinct_aggregates_and_private_runner_inputs(self):
        book = casebook.seal(self.inputs, self.private)
        self.assertEqual(len(self.files), 4)
        self.assertEqual(len(book["later"]), 2)
        self.assertTrue(set(book["later"].values()).isdisjoint(casebook.sha(p.read_bytes()) for p in self.files))
        self.assertTrue((self.private / "clinical-key.json").read_bytes() == self.original)
        self.assertEqual(len(json.loads(self.original)["cases"]), 2)
        with self.assertRaises(FileExistsError):
            casebook.seal(self.inputs, self.private)

    def test_reuse_and_external_inputs_refused(self):
        with self.assertRaises(FileExistsError):
            build(self.root, comparison=True, native=False, release=True)
        with self.assertRaises(ValueError):
            build(self.root / "other", comparison=True, native=False)
        with self.assertRaises(TypeError):
            casebook.generate(self.inputs, self.private, source=self.root)
        with self.assertRaises(TypeError):
            casebook.generate(self.inputs, self.private, seed=0)

    def test_changed_metadata(self):
        self.edit(self.files[1], lambda d: d["columns"][2].update(label="Different"))

    def test_swapped_twin(self):
        self.files[1].write_bytes(self.files[3].read_bytes())
        with self.assertRaises(ValueError):
            casebook.reference(self.inputs, self.private)

    def test_duplicate_subjects_cannot_qualify_a_tuple(self):
        def collapse(d):
            for row in d["rows"]:
                row[0] = "common"
        self.edit(self.files[0], collapse)

    def test_identical_error_on_both_replicas(self):
        for name in self.files[:2]:
            obj = json.loads(name.read_bytes())
            obj["rows"][0][4] = True
            name.write_text(json.dumps(obj))
        with self.assertRaises(ValueError):
            casebook.reference(self.inputs, self.private)

    def test_cases_with_same_relationship(self):
        for dest, same in zip(self.files[2:], self.files[:2], strict=True):
            dest.write_bytes(same.read_bytes())
        with self.assertRaises(ValueError):
            casebook.reference(self.inputs, self.private)

    def test_different_menus_with_identical_opening_choices_are_insufficient(self):
        # Rotate only the early choices. All relationships change and both
        # vocabularies stay the same, but a fixed set of defaults would work.
        for target, source in zip(self.files[2:], self.files[:2], strict=True):
            data = json.loads(source.read_bytes())
            early = sorted({(r[4], r[3]) for r in data["rows"] if r[4] < 10})
            self.assertGreater(len(early), 1)
            change = dict(zip(early, early[1:] + early[:1], strict=True))
            for row in data["rows"]:
                if row[4] < 10:
                    row[4], row[3] = change[row[4], row[3]]
            target.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            casebook.reference(self.inputs, self.private)

    def test_changed_delivery_missing_controls(self):
        later = self.private / casebook.LATER[0] / "adlb.json"
        later.write_bytes(self.files[0].read_bytes())
        with self.assertRaises(ValueError):
            casebook.reference(self.inputs, self.private)

    def test_no_duplicate_json_keys(self):
        self.files[0].write_text('{"name":"ADLB",' + self.files[0].read_text()[1:])
        with self.assertRaises(ValueError):
            casebook.reference(self.inputs, self.private)

    def test_no_linked_input(self):
        replacement = self.inputs / "copy"
        self.files[0].rename(replacement)
        self.files[0].symlink_to(replacement)
        with self.assertRaises(ValueError):
            casebook.reference(self.inputs, self.private)

    def test_no_cells_in_diagnostics(self):
        marker = b"PRIVATE_TEST_MARKER"
        result = subprocess.run([sys.executable, "-IB", casebook.ORACLE],
                                input=b'["' + marker + b'"]', capture_output=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn(marker, result.stderr)
        self.assertEqual(result.stdout, b"")


if __name__ == "__main__":
    os.umask(0o077)
    unittest.main()
