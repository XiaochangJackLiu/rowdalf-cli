"""One synthetic rehearsal. The optional local report excludes transcripts and credentials."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from casebook import reference_revision
from evidence import installation, report, timing
from fixtures import FORMATS, ROOT


def run(*args):
    subprocess.run([sys.executable, "-B", *args], cwd=ROOT, check=True)


def check_key(oracle, checker, expected):
    exports = b"".join(subprocess.check_output(
        [sys.executable, "-IB", f"tests/query_oracle/{oracle}.py", *args], cwd=ROOT)
        for args in (["requests"], expected))
    subprocess.run([sys.executable, "-IB", f"tests/query_oracle/{checker}.py", "--frozen"],
                   cwd=ROOT, check=True, input=exports)


def rehearse(work, args, record):
    options = ["--json-only"] if args.json_only or args.tutorial_only else []
    formats = ["json"] if options else FORMATS
    if args.comparison:
        options.append("--comparison")
        reference_pin = reference_revision()
        with record.step("check_casebook"):
            run("tests/qualification/check_casebook.py", "-v")
        with record.step("check_protocol"):
            run("tests/qualification/check_protocol.py", "-v")
    if not args.tutorial_only:
        for check in ("check_oracle", "check_adae", "check_reference"):
            with record.step(check):
                run(f"tests/query_oracle/{check}.py")
        for check in ("check_grading", "check_evidence"):
            with record.step(check):
                run(f"tests/qualification/{check}.py", "-v")
        with record.step("check_adae_assessments"):
            check_key("adae", "check_adae_assessments", ["expected"])
        with record.step("check_pilot_assessments"):
            check_key("oracle", "check_pilot_assessments", ["expected", "--suite", "pilot"])
    with record.step("install") as data:
        run("tests/qualification/install.py", work, "--release", *options)
        candidate = installation(work)
        data["candidate"] = candidate
    if args.comparison:
        with record.step("check_comparison") as data:
            run("tests/qualification/check_comparison.py", work, candidate["manifest_sha256"],
                reference_pin, "-v")
            data["reference_revision"] = reference_pin
        with record.step("check_session"):
            run("tests/qualification/check_session.py", work, candidate["manifest_sha256"],
                reference_pin, "-v")
        with record.step("compatibility") as data:
            import compatibility
            data["v1_test_sha256"] = compatibility.check(work)
    if args.tutorial_only:
        with record.step("worked_example"):
            run("tests/qualification/tutorial.py", work, "-v", "Tutorial.test_worked_example",
                "Tutorial.test_narrower_question_after_refusal",
                "Tutorial.test_replacement_requires_a_stop",
                "Tutorial.test_recover_in_a_separate_isolated_enrollment")
    else:
        if args.hosted_preview:
            with record.step("legacy"):
                run("tests/qualification/legacy.py", work, args.hosted_preview.resolve())
        for check in ("controls", "limits", "continuity", "check_paired", "tutorial", "check_events"):
            with record.step(check):
                run(f"tests/qualification/{check}.py", work, "-v")
        if not args.json_only:
            with record.step("trusted_example"):
                subprocess.run(["node", "tests/qualification/check-program.cjs", work], cwd=ROOT, check=True)
            if args.comparison:
                with record.step("trusted_comparison"):
                    subprocess.run(["node", "tests/qualification/check-visits.cjs", work,
                                    candidate["manifest_sha256"]], cwd=ROOT, check=True, timeout=90)
        with record.step("ancestors"):
            run("tests/qualification/ancestors.py", work)
        for check in ("compare", "sequences", "events", "roles"):
            for fmt in formats:
                with record.step(check, fmt) as data:
                    run(f"tests/qualification/{check}.py", work, fmt)
                    if check in ("compare", "sequences"):
                        data["samples_ms"] = timing(work, check, fmt)
    with record.step("verify_installation"):
        if installation(work) != candidate:
            raise RuntimeError("installation changed during rehearsal")
        if args.comparison:
            from comparison import Cases
            Cases(work, candidate["manifest_sha256"], reference_pin)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hosted-preview", type=Path, help="Also check the freshly packaged disposable CI installation.")
    parser.add_argument("--json-only", action="store_true",
                        help="Generate variants only as Dataset-JSON. Still test checked-in native files.")
    parser.add_argument("--tutorial-only", action="store_true",
                        help="Run the worked ADLB example, independent of R and the native fixture writers.")
    parser.add_argument("--evidence", type=Path, help="New JSONL file in a private directory outside the checkout.")
    parser.add_argument("--comparison", action="store_true",
                        help="Generate fresh synthetic ADLB cases and run unscored controls")
    parser.add_argument("--retain-installation", type=Path,
                        help="New private directory for the exact full comparison build, outside the checkout")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Assertions are required")
    if args.tutorial_only and args.hosted_preview:
        parser.error("The hosted preview requires the complete rehearsal")
    if args.tutorial_only and args.comparison:
        parser.error("A comparison requires all installed controls")
    if args.retain_installation:
        if not args.comparison or not args.evidence or args.json_only or args.hosted_preview:
            parser.error("Retaining a build requires a full private comparison and evidence")
        dest = args.retain_installation.absolute()
        if (dest.resolve() != dest or dest.is_relative_to(ROOT) or os.path.lexists(dest)
                or not dest.parent.is_dir() or dest.parent.stat().st_uid != os.geteuid()
                or dest.parent.stat().st_mode & 0o077):
            parser.error("Provide a new installation name under an owned private directory")
    os.umask(0o077)
    with report(args.evidence) as record:
        record.start("tutorial" if args.tutorial_only else "json" if args.json_only else "full",
                     args.hosted_preview is not None, comparison=args.comparison)
        if args.retain_installation:
            rehearse(dest, args, record)
        else:
            with tempfile.TemporaryDirectory(prefix="rowdalf-qualification-") as folder:
                rehearse(Path(folder).resolve() / "installation", args, record)
