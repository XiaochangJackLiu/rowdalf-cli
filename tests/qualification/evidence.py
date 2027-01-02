"""Local evidence for public synthetic rehearsals. Never collect transcripts or tickets."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import math
import os
import platform
import re
import stat
import subprocess
import time

from fixtures import FORMATS, ROOT, oracle
from install import digest, sha


REFERENCES = ("oracle.py", "adae.py", "reference.py", "pilot_assessments.py", "adae_assessments.py",
              "visit_reference.py")


def require(value):
    if not value:
        raise ValueError("invalid rehearsal evidence")


def failures(suite, exc):
    if isinstance(exc, KeyboardInterrupt):
        return ["interrupted"]
    if isinstance(exc, subprocess.CalledProcessError) and suite in (
            "check_paired", "check_comparison", "check_session", "tutorial", "worked_example"):
        if exc.returncode in (81, 82, 83):
            flags = exc.returncode - 80
            return [kind for mask, kind in ((1, "reference_gap"), (2, "discrepancy")) if flags & mask]
    return ["unresolved"]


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


def source_pin():
    # Record content and local identity separately. Restoring the original
    # bytes after changing a file must not hide a witnessed replacement.
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT)

    revision = git("rev-parse", "HEAD").decode().strip()
    require(re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", revision))
    state = {}
    for name in git("ls-files", "-z").decode().rstrip("\0").split("\0"):
        path = ROOT / name
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode))
        state[name] = (digest(path), info.st_dev, info.st_ino, info.st_ctime_ns)
    return revision, not git("status", "--porcelain"), state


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
        record = Evidence()
        yield record
        record.verify()
        return
    folder = path.parent.resolve(strict=True)
    require(not folder.is_relative_to(ROOT) and path.name not in ("", ".", ".."))
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        require(info.st_uid == os.geteuid() and not info.st_mode & 0o077)
        out = os.open(path.name, os.O_CREAT | os.O_EXCL | os.O_APPEND | os.O_RDWR | os.O_NOFOLLOW,
                      0o600, dir_fd=fd)
        with os.fdopen(out, "ab+") as stream:
            os.fsync(fd)
            record = Evidence(stream, path.absolute(), fd)
            try:
                yield record
                record.verify()
            except BaseException:
                record.write("stopped")
                raise
            record.write("completed")
    finally:
        os.close(fd)


class Evidence:
    def __init__(self, stream=None, path=None, directory=None):
        self.stream = stream
        self.path = path
        self.directory = directory
        self.prefix = bytearray()
        self.source = None

    def verify(self):
        if self.source is not None:
            require(source_pin() == self.source)

    def check_destination(self):
        folder = os.fstat(self.directory)
        file = os.fstat(self.stream.fileno())
        require(os.path.samestat(folder, self.path.parent.stat()))
        require(os.path.samestat(file, self.path.lstat()))
        require(folder.st_uid == file.st_uid == os.geteuid())
        require(not folder.st_mode & 0o077 and stat.S_IMODE(file.st_mode) == 0o600)
        require(stat.S_ISREG(file.st_mode) and file.st_nlink == 1 and file.st_size == len(self.prefix))
        require(os.pread(self.stream.fileno(), file.st_size, 0) == self.prefix)

    def write(self, event, **fields):
        if self.stream is None:
            return
        self.check_destination()
        row = dict(event=event, utc=datetime.now(timezone.utc).isoformat(), **fields)
        raw = (json.dumps(row, allow_nan=False, sort_keys=True) + "\n").encode()
        require(self.stream.write(raw) == len(raw))
        self.stream.flush()
        os.fsync(self.stream.fileno())
        self.prefix.extend(raw)
        self.check_destination()

    def start(self, mode, hosted, *, comparison=False):
        require(mode in ("tutorial", "json", "full") and type(hosted) is bool)
        self.source = source_pin()
        revision, clean, files = self.source
        require(clean or self.stream is None)
        content = {k: v[0] for k, v in files.items()}
        scope = "unscored-synthetic-comparison" if comparison else "public-synthetic-only"
        self.write("started", version=1, scope=scope, mode=mode, hosted_preview=hosted,
                   revision=revision, clean=clean, tracked_sha256=sha(json.dumps(content, sort_keys=True).encode()),
                   system=platform.system(), arch=platform.machine(), python=platform.python_version(),
                   reference={name: content["tests/query_oracle/" + name] for name in REFERENCES})

    @contextmanager
    def step(self, name, fmt=None):
        require(fmt is None or fmt in FORMATS)
        self.write("begin", suite=name, representation=fmt)
        start = time.monotonic_ns()
        extra = {}
        try:
            self.verify()
            yield extra
            self.verify()
            if self.source is not None and name == "install":
                candidate = extra["candidate"]
                require((candidate["revision"], candidate["clean"]) == self.source[:2])
        except BaseException as exc:
            # Never serialize exceptions, commands, environment or a child log.
            self.write("failed", suite=name, representation=fmt, elapsed_ns=time.monotonic_ns() - start,
                       findings=failures(name, exc),
                       exit_code=exc.returncode if isinstance(exc, subprocess.CalledProcessError) else None)
            raise
        self.write("passed", suite=name, representation=fmt, elapsed_ns=time.monotonic_ns() - start, **extra)
