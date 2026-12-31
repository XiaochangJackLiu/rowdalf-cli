"""One ephemeral rehearsal. No repository write, private study or publishing."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from fixtures import FORMATS, ROOT


def run(*args):
    subprocess.run([sys.executable, "-B", *args], cwd=ROOT, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hosted-preview", type=Path, help="Also check the freshly packaged disposable CI installation.")
    parser.add_argument("--json-only", action="store_true",
                        help="Generate variants only as Dataset-JSON. Still test checked-in native files.")
    parser.add_argument("--tutorial-only", action="store_true",
                        help="Run the worked ADLB example, independent of R and the native fixture writers.")
    args = parser.parse_args()
    if args.tutorial_only and args.hosted_preview:
        parser.error("The hosted preview requires the complete rehearsal")
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="rowdalf-qualification-") as folder:
        work = Path(folder).resolve()
        if args.tutorial_only:
            run("tests/qualification/install.py", work, "--release", "--json-only")
            run("tests/qualification/tutorial.py", work, "-v", "Tutorial.test_worked_example",
                "Tutorial.test_replacement_requires_a_stop",
                "Tutorial.test_recover_in_a_separate_isolated_enrollment")
            sys.exit(0)
        options = ["--json-only"] if args.json_only else []
        formats = ["json"] if args.json_only else FORMATS
        run("tests/query_oracle/check_oracle.py")
        run("tests/query_oracle/check_adae.py")
        run("tests/query_oracle/check_reference.py")
        run("tests/qualification/check_grading.py", "-v")
        clinical = b"".join(subprocess.check_output(
            [sys.executable, "-IB", "tests/query_oracle/adae.py", command], cwd=ROOT)
            for command in ("requests", "expected"))
        subprocess.run([sys.executable, "-IB", "tests/query_oracle/check_adae_assessments.py", "--frozen"],
                       cwd=ROOT, check=True, input=clinical)
        exports = b"".join(subprocess.check_output(
            [sys.executable, "-IB", "tests/query_oracle/oracle.py", *args], cwd=ROOT)
            for args in (["requests"], ["expected", "--suite", "pilot"]))
        subprocess.run([sys.executable, "-IB", "tests/query_oracle/check_pilot_assessments.py", "--frozen"],
                       cwd=ROOT, check=True, input=exports)
        run("tests/qualification/install.py", work, "--release", *options)
        if args.hosted_preview:
            run("tests/qualification/legacy.py", work, args.hosted_preview.resolve())
        run("tests/qualification/controls.py", work, "-v")
        run("tests/qualification/limits.py", work, "-v")
        run("tests/qualification/continuity.py", work, "-v")
        run("tests/qualification/check_paired.py", work, "-v")
        run("tests/qualification/tutorial.py", work, "-v")
        if not args.json_only:
            subprocess.run(["node", "tests/qualification/check-program.cjs", work], cwd=ROOT, check=True)
        run("tests/qualification/ancestors.py", work)
        run("tests/qualification/compare.py", work, *formats)
        run("tests/qualification/sequences.py", work, *formats)
        run("tests/qualification/check_events.py", work, "-v")
        run("tests/qualification/events.py", work, *formats)
        run("tests/qualification/roles.py", work, *formats)
