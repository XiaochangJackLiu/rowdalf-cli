"""Exercise both installed protocols on the disposable hosted demo account only."""
import json
import os
from pathlib import Path
import pwd
import shutil
import subprocess
import sys
import tarfile
import uuid

from driver import DENIED, WORKSPACE, encode
from exploration import provision
from fixtures import ROOT
from install import digest
from roles import DISCOVER, request

ASSIGNMENT = f'''workspace="{WORKSPACE}"
template="compatibility"
epoch=1
[limits]
bytes=1048576
rows=100
keys=100
millis=5000
[datasets.ADLB]
collection="labs"
format="dataset_json"
fields={{PARAMCD="string",PARAM="string",USUBJID="string"}}
compute=["PARAMCD","PARAM","USUBJID"]
'''
PROJECT = f'''version=1
workspace="{WORKSPACE}"
template="compatibility"
[[sources]]
collection="labs"
datasets=["ADLB"]
'''
CHILD = ("SELECT DISTINCT PARAMCD, PARAM FROM RESULT_REF",
         "RESULT_REF | distinct PARAMCD, PARAM")


def install_ordinary(work, folder):
    [archive] = folder.glob("rowdalf-*.tar.gz")
    binary = work / "v1" / "rowdalf"
    binary.parent.mkdir()
    with tarfile.open(archive, "r:gz") as tar:
        [file] = [f for f in tar.getmembers() if f.name.endswith("/rowdalf")]
        assert file.isfile() and 0 < file.size < 256 << 20
        with binary.open("xb") as stream:
            shutil.copyfileobj(tar.extractfile(file), stream)
    binary.chmod(0o700)
    print("Installed ordinary preview", digest(binary))
    return binary


def check_replay(handle, expected):
    # Trusted test process only. Use the same target and release build as
    # native.sh. Never log the private submission, its result or the handle.
    env = dict(os.environ, LZMA_API_STATIC="1", CARGO_NET_OFFLINE="true",
               RUSTFLAGS=f"--remap-path-prefix={Path.home()}=build-home "
               f"--remap-path-prefix={ROOT}=source --remap-path-scope=all")
    result = subprocess.run(["cargo", "test", "--release", "--offline", "--locked", "--lib",
                             "--target", env["TARGET"], "gateway::tests::verify_persisted_query",
                             "--", "--ignored", "--exact"], cwd=ROOT, env=env, capture_output=True,
                            input=encode(dict(handle=handle, workspace=WORKSPACE, expected=expected)).encode())
    assert result.returncode == 0 and b"1 passed; 0 failed" in result.stdout


def exercise_legacy(binary, study, assignment):
    def call(command, status=0):
        proc = subprocess.run([binary, "--workspace", WORKSPACE], timeout=15,
                              capture_output=True, cwd=binary.parent,
                              input=encode(dict(version=1, command=command)).encode())
        assert not proc.stderr and proc.returncode == status
        reply = json.loads(proc.stdout)
        if status:
            assert reply == {"version": 1, "error": "denied"}
            return
        assert reply["version"] == 1
        return reply["result"]

    def issue(query):
        result = call(query)
        handle = result["handle"]
        assert result == dict(kind="handle", handle=handle) and uuid.UUID(handle).version == 4
        call(dict(query, output="rows"), 3)
        return handle

    assert call(dict(op="apply", base=0, epoch=1, project=PROJECT))["revision"] == 1
    legacy = dict(op="query", dataset="ADLB", columns=["PARAMCD", "PARAM"],
                  equals=dict(column="USUBJID", value="synthetic-control"))
    root = issue(legacy)
    refine = dict(op="query", result_ref=root, columns=["PARAMCD", "PARAM"],
                  equals=dict(column="PARAMCD", value="ZX"))
    child = issue(refine)
    for interface in ("sql", "pipeline"):
        status, payload = study.ask(request(interface, DISCOVER))
        assert status == 0
        new = json.loads(payload)["result"]["result_ref"]
        assert new not in (root, child)
        call(dict(refine, result_ref=new), 3)
        for handle in (root, child):
            for op in ("validate", "query"):
                for output in ("reference", "values"):
                    q = request(interface, CHILD, op=op, mode=output, token=handle)
                    assert study.ask(q) == (3, DENIED)
                    assert "compute" not in study.trace
                    assert not study.records()[-1]["Denial"]["receipt"]["scan_started"]
        assert study.ask(request(interface, CHILD, token=new))[0] == 0
    # Rejection of imports cannot invalidate ordinary, still authorized refinement.
    assert issue(dict(refine, result_ref=child)) != child
    positive = issue(dict(legacy, equals=dict(column="PARAMCD", value="ZX")))
    check_replay(positive, [["ZX", "Example"], ["ZX", "Example"]])
    check_replay(child, [])
    narrower = ASSIGNMENT.replace("epoch=1", "epoch=2").replace(
        'compute=["PARAMCD","PARAM","USUBJID"]', 'compute=["PARAM"]')
    assignment.write_text(narrower)
    assert call(dict(op="apply", base=1, epoch=2, project=PROJECT))["revision"] == 2
    for handle in (positive, child):
        check_replay(handle, None)
        call(dict(refine, result_ref=handle), 3)
    print("Replayed positive and empty references privately, then verified both revocations")
    print("Installed v1 subject references refined, rows denied and v1/v2 imports denied both ways")


def main(work, folder):
    if not __debug__ or os.getenv("GITHUB_ACTIONS") != "true" or os.getenv("BUILD_HOST") != "github-hosted":
        raise SystemExit("Requires the disposable hosted demo account")
    os.umask(0o077)
    uid = os.geteuid()
    root = Path(pwd.getpwuid(uid).pw_dir) / ".rowdalf"
    config = root / "config.toml"
    demo = f"[workspaces.demo]\nuid = {uid}\n"
    assert not root.is_symlink() and not config.is_symlink() and config.read_text() == demo
    binary = install_ordinary(work, folder)
    with provision(work, "lesson", "A") as study:
        study.enroll()
        workspace = root / "workspaces" / WORKSPACE
        workspace.mkdir()
        lab = workspace / "collections/labs"
        lab.mkdir(parents=True)
        shutil.copyfile(study.file, lab / "adlb.json")
        (workspace / "assignment.toml").write_text(ASSIGNMENT)
        try:
            config.write_text(f"[workspaces.{WORKSPACE}]\nuid = {uid}\nmanaged = true\n")
            exercise_legacy(binary, study, workspace / "assignment.toml")
        finally:
            config.write_text(demo)


if __name__ == "__main__":
    main(*[Path(v).resolve() for v in sys.argv[1:]])
