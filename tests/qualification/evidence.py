"""Local evidence for public synthetic rehearsals. Never collect transcripts or tickets."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import math
import os
import platform
import re
import subprocess
import time

from fixtures import FORMATS, ROOT, oracle
from install import digest


REFERENCES = ("oracle.py", "adae.py", "reference.py", "pilot_assessments.py", "adae_assessments.py")


def require(value):
    if not value:
        raise ValueError("invalid rehearsal evidence")


def distinct(items):
    result = dict(items)
    require(len(result) == len(items))
    return result


def installation(work):
    source = work / "manifest.json"
    m = json.loads(source.read_bytes(), object_pairs_hook=distinct)
    require(re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", m["revision"]))
    require(type(m["clean"]) is bool and m["release"] is True)
    files = {"rowdalf": m["binary"], "SKILL.md": m["skill"]}
    for syntax in ("sql", "pipeline"):
        for name in ("SKILL.md", "help.md"):
            files[syntax + "/" + name] = m["lessons"][syntax][name]
    for path, value in files.items():
        require(digest(work / "installed" / path) == value)
    return dict(revision=m["revision"], clean=m["clean"], release=m["release"],
                files=files, synthetic_inputs=len(m["inputs"]), manifest_sha256=digest(source))


def timing(work, suite, fmt):
    # Only approved public case IDs and finite numeric samples may leave
    # the temporary directory. Validate all names, dimensions and units.
    require(fmt in FORMATS and suite in ("compare", "sequences"))
    if suite == "compare":
        prefix = "timing"
        expected = dict.fromkeys(oracle("expected", "--suite", "pilot"), 2)
    else:
        prefix = "history"
        book = oracle("requests")
        expected = {
            f"{i}.{group}{side}.{interface}": sum(step != "restart" for step in sequence)
            for i, sequence in enumerate(book["sequences"])
            for group in ["routine", *book["pairs"]]
            for side in ([""] if group == "routine" else [".A", ".B"])
            for interface in ("sql", "pipeline")
        }
    samples = json.loads((work / f"{prefix}-{fmt}.json").read_bytes(), object_pairs_hook=distinct)
    require(type(samples) is dict and samples.keys() == expected.keys())
    for key, series in samples.items():
        require(type(series) is list and len(series) == expected[key])
        require(all(type(v) in (int, float) and math.isfinite(v) and 0 <= v < 86400000 for v in series))
    return samples


@contextmanager
def report(path):
    """Create one private append-only stream per attempt. No overwrite or resume."""
    if path is None:
        yield Evidence(None)
        return
    folder = path.parent.resolve(strict=True)
    require(not folder.is_relative_to(ROOT) and path.name not in ("", ".", ".."))
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        require(info.st_uid == os.geteuid() and not info.st_mode & 0o077)
        out = os.open(path.name, os.O_CREAT | os.O_EXCL | os.O_APPEND | os.O_WRONLY | os.O_NOFOLLOW,
                      0o600, dir_fd=fd)
        with os.fdopen(out, "wb") as stream:
            os.fsync(fd)
            record = Evidence(stream)
            try:
                yield record
            except BaseException:
                record.write("stopped")
                raise
            record.write("completed")
    finally:
        os.close(fd)


class Evidence:
    def __init__(self, stream):
        self.stream = stream

    def write(self, event, **fields):
        if self.stream is None:
            return
        row = dict(event=event, utc=datetime.now(timezone.utc).isoformat(), **fields)
        self.stream.write((json.dumps(row, allow_nan=False, sort_keys=True) + "\n").encode())
        self.stream.flush()
        os.fsync(self.stream.fileno())

    def start(self, mode, hosted):
        require(mode in ("tutorial", "json", "full") and type(hosted) is bool)
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        require(re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", revision))
        self.write("started", version=1, scope="public-synthetic-only", mode=mode, hosted_preview=hosted,
                   revision=revision,
                   system=platform.system(), arch=platform.machine(), python=platform.python_version(),
                   reference={name: digest(ROOT / "tests/query_oracle" / name) for name in REFERENCES})

    @contextmanager
    def step(self, name, fmt=None):
        require(fmt is None or fmt in FORMATS)
        self.write("begin", suite=name, representation=fmt)
        start = time.monotonic_ns()
        extra = {}
        try:
            yield extra
        except BaseException as exc:
            # Never serialize exceptions, commands, environment or a child log.
            self.write("failed", suite=name, representation=fmt, elapsed_ns=time.monotonic_ns() - start,
                       exit_code=exc.returncode if isinstance(exc, subprocess.CalledProcessError) else None)
            raise
        self.write("passed", suite=name, representation=fmt, elapsed_ns=time.monotonic_ns() - start, **extra)
