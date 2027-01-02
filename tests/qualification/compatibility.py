"""Run the real v1 parser, managed operations and replay against a temporary account.

Only the ordinary library's test target has the socket entry point. No root
override, home lookup or replay command is added to either production binary.
"""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

from driver import WORKSPACE, encode
from exploration import provision
from fixtures import ROOT
from install import digest
from legacy import ASSIGNMENT, event_fixture, exercise_legacy


def ordinary(work):
    env = dict(os.environ, CARGO_NET_OFFLINE="true", LZMA_API_STATIC="1",
               RUSTFLAGS=f"--remap-path-prefix={Path.home()}=build-home "
               f"--remap-path-prefix={ROOT}=source --remap-path-scope=all")
    target = work / "build"
    report = subprocess.run(
        ["cargo", "test", "--no-run", "--release", "--offline", "--locked", "--lib",
         "--target-dir", target, "--message-format=json-render-diagnostics"],
        stdout=subprocess.PIPE, cwd=ROOT, env=env, check=True, timeout=360)
    messages = [json.loads(line) for line in report.stdout.splitlines()]
    [artifact] = [m for m in messages if m.get("executable") and m["target"]["kind"] == ["lib"]]
    assert "private-qualification" not in artifact["features"] and artifact["profile"]["test"]
    binary = Path(artifact["executable"])
    assert Path(artifact["manifest_path"]) == ROOT / "Cargo.toml"
    assert binary.resolve(strict=True) == binary and binary.is_relative_to(target / "release")
    return binary


def exercise(binary, study):
    parent, child = socket.socketpair()
    parent.settimeout(30)
    args = [binary, "gateway::tests::compatibility::exchange", "--ignored", "--exact"]
    with parent, child, subprocess.Popen(args, stdin=child, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, cwd=binary.parent,
                                        env={"LANG": "C", "TMPDIR": str(study.base)}) as proc:
        child.close()
        try:
            with parent.makefile("rb") as reader:
                def rpc(name, body):
                    parent.sendall((encode({name: body}) + "\n").encode())
                    row = reader.readline(65536)
                    assert row.endswith(b"\n"), "ordinary test process failed"
                    packet = json.loads(row)
                    assert set(packet) == {"response", "scans"}
                    return packet["response"], packet["scans"]

                def send(data, args):
                    response, scans = rpc("request", dict(input=data.decode(), args=args))
                    # The reference operation can register a recipe. A denied
                    # imported parent or child can never run a query scan.
                    if response["status"] == 3:
                        assert scans == 0
                    return response["status"], response["wire"].encode()

                def replay(handle, expected):
                    reply, scans = rpc("replay", dict(workspace=WORKSPACE, handle=handle, expected=expected))
                    assert reply is None and scans == int(expected is not None)

                def withdraw(policy):
                    assert rpc("withdraw", policy) == (None, 0)

                assert rpc("setup", dict(adlb=study.file.read_text(), adae=event_fixture(),
                                         assignment=ASSIGNMENT)) == (None, 0)
                exercise_legacy(study, send, replay, withdraw)
                parent.sendall(b'"end"\n')
                assert reader.read(1) == b""
            out, err = proc.communicate(timeout=10)
            assert proc.returncode == 0 and not err and b"1 passed; 0 failed" in out
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def check(work):
    os.umask(0o077)
    binary = ordinary(work)
    before = digest(binary)
    with provision(work, "lesson", "A") as study:
        study.enroll()
        exercise(binary, study)
    assert digest(binary) == before
    print("Cross-version replay and scan checks passed on the disposable v1 test target.")
    return before


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(strict=True))
