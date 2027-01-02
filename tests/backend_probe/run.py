"""Optional Rust backend comparison with a frozen reader and public inputs only."""
import argparse
import io
import json
import os
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import sys
import tarfile
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = "e1afcedf2fdf802a50e052ff1d337a2ea50f844270b8e545a78262bafa2765e1"
FORMATS = ["json", "rds", "sas7bdat", "v5.xpt", "v8.xpt"]
ENGINES = ["direct", "fusion", "lazy", "duck"]


def stage(dest):
    # No API in the production binary can invoke these ungoverned probes.
    archive = subprocess.check_output(
        ["git", "archive", BASE, "src", "Cargo.toml", "rust-toolchain.toml",
         "tests/fixtures/query"], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tree:
        tree.extractall(dest, filter="data")
    (dest / "tests/fixtures/query").rename(dest / "inputs")
    with (dest / "Cargo.toml").open("a") as manifest:
        manifest.write("\n" + (HERE / "dependencies.toml").read_text())
    shutil.copyfile(HERE / "Cargo.lock", dest / "Cargo.lock")
    shutil.copyfile(HERE / "bench.rs", dest / "src/gateway/bench.rs")
    with (dest / "src/gateway/mod.rs").open("a") as lib:
        lib.write("\npub mod bench;\n")
    (dest / "src/bin/compare.rs").write_text("fn main() { rowdalf::gateway::bench::run() }\n")


def measure(binary, scratch, suffix, case):
    env = dict(os.environ, TMPDIR=str(scratch), POLARS_MAX_THREADS="1")
    start = time.perf_counter_ns()
    pid = os.posix_spawn(str(binary), [str(binary), suffix, case], env)
    _, status, usage = os.wait4(pid, 0)
    elapsed = (time.perf_counter_ns() - start) / 1e6
    if status or any(scratch.iterdir()):
        raise RuntimeError(f"failed or left scratch files: {suffix} {case} {status}")
    rss = usage.ru_maxrss / (1024**2 if sys.platform == "darwin" else 1024)
    return elapsed, rss


def run(engine, dest, repeats):
    target = Path(os.environ.get("CARGO_TARGET_DIR", dest / "target")).resolve()
    cmd = ["cargo", "build", "--locked", "--release", "--bin", "compare",
           "--target-dir", str(target)]
    if engine != "direct":
        cmd += ["--features", engine]
    subprocess.run(cmd, cwd=dest, check=True)
    binary = target / "release/compare"
    scratch = dest / "scratch"
    scratch.mkdir(exist_ok=True)
    for case in ("routine", "absent", "cancel", "limit", "over"):
        times = []
        peaks = []
        for suffix in FORMATS:
            runs = [measure(binary, scratch, suffix, case) for _ in range(repeats)]
            times.append(round(statistics.median(t for t, _ in runs), 3))
            peaks.extend(m for _, m in runs)
        print(json.dumps(dict(engine=engine, system=platform.system(), arch=platform.machine(),
                              stripped_bytes=binary.stat().st_size, case=case, samples=repeats,
                              peak_mib=round(max(peaks), 2), median_ms=dict(zip(FORMATS, times)))),
              flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", choices=ENGINES)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="rowdalf-bench-") as tmp:
        dest = Path(tmp)
        stage(dest)
        for engine in ([args.engine] if args.engine else ENGINES):
            run(engine, dest, args.repeats)
