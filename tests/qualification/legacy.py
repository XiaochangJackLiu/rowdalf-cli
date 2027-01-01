"""Shared compatibility controls. Only the hosted packaging check uses the demo account."""
import json
import os
from pathlib import Path
import pwd
import shutil
import subprocess
import sys
import tarfile
import uuid

from driver import Blocked, DENIED, WORKSPACE, encode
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
[datasets.ADAE]
collection="events"
format="dataset_json"
fields={{TRTEMFL="string",AEDECOD="string",AESEV="string"}}
compute=["TRTEMFL","AEDECOD","AESEV"]
'''
PROJECT = f'''version=1
workspace="{WORKSPACE}"
template="compatibility"
[[sources]]
collection="labs"
datasets=["ADLB"]
[[sources]]
collection="events"
datasets=["ADAE"]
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


def event_fixture():
    # The documented v1 example needs severity. Include a non-emergent
    # severe event so loss of the parent predicate changes the replay.
    source = json.loads((ROOT / "tests/fixtures/query/adae.json").read_bytes())
    source["columns"].append(dict(name="AESEV", label="Severity", dataType="string",
                                  itemOID="IT.ADAE.AESEV"))
    source["rows"] = [["S01", "Y", "Headache", "A", 1, "MILD"],
                      ["S02", "N", "Fatigue", "B", 1, "SEVERE"],
                      ["S03", "Y", "Nausea", "A", 1, "SEVERE"]]
    source["records"] = len(source["rows"])
    return encode(source)


def installed(binary):
    def send(data, args):
        proc = subprocess.run([binary, "--workspace", WORKSPACE, *args], timeout=15,
                              capture_output=True, cwd=binary.parent, input=data)
        assert not proc.stderr
        return proc.returncode, proc.stdout
    return send


def exercise_legacy(study, send, replay, withdraw):
    def call(command, status=0, *, args=()):
        assert (command is None) == bool(args)
        data = b"" if args else encode(dict(version=1, command=command)).encode()
        actual, wire = send(data, args)
        assert actual == status
        reply = json.loads(wire)
        assert wire == (encode(reply) + "\n").encode()
        if status:
            assert reply == {"version": 1, "error": "denied"}
            return
        assert set(reply) == {"version", "result"} and reply["version"] == 1
        return reply["result"]

    seen = set()

    def issue(query, *, args=()):
        result = call(None if args else query, args=args)
        handle = result["handle"]
        assert result == dict(kind="handle", handle=handle) and uuid.UUID(handle).version == 4
        assert handle not in seen
        seen.add(handle)
        call(dict(query, output="rows"), 3)
        return handle

    assert call(dict(op="apply", base=0, epoch=1, project=PROJECT))["revision"] == 1
    # DS-00013. Only the parent has a short CLI spelling. Refine both
    # handles through the existing JSON result_ref operation.
    events = dict(op="query", dataset="ADAE", equals=dict(column="TRTEMFL", value="Y"),
                  columns=["AEDECOD", "AESEV"])
    args = ("query", "ADAE", "TRTEMFL", '"Y"', "AEDECOD", "AESEV")

    def severe_events(parent):
        return dict(op="query", result_ref=parent, equals=dict(column="AESEV", value="SEVERE"),
                    columns=["AEDECOD"])

    event_handles = []
    for parent in (issue(events, args=args), issue(events)):
        replay(parent, [["Headache", "MILD"], ["Nausea", "SEVERE"]])
        severity = severe_events(parent)
        resolved = issue(severity)
        replay(resolved, [["Nausea"]])
        call(dict(severity, columns=["TRTEMFL"]), 3)
        event_handles.append((parent, resolved))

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
        replay(new, None)
        for handle in (root, child):
            for op in ("validate", "query"):
                for output in ("reference", "values"):
                    q = request(interface, CHILD, op=op, mode=output, token=handle)
                    assert study.ask(q) == (3, DENIED)
                    assert "compute" not in study.trace
                    assert not study.records()[-1]["Denial"]["receipt"]["scan_started"]
        status, payload = study.ask(request(interface, CHILD, token=new))
        assert status == 0
        refined = json.loads(payload)["result"]["result_ref"]
        assert refined not in (root, child, new)
        call(dict(refine, result_ref=refined), 3)
        replay(refined, None)
        assert study.ask(request(interface, CHILD, token=refined))[0] == 0
    # Rejection of imports cannot invalidate ordinary, still authorized refinement.
    assert issue(dict(refine, result_ref=child)) != child
    positive = issue(dict(legacy, equals=dict(column="PARAMCD", value="ZX")))
    replay(positive, [["ZX", "Example"], ["ZX", "Example"]])
    replay(child, [])
    narrower = ASSIGNMENT.replace("epoch=1", "epoch=2").replace(
        'compute=["PARAMCD","PARAM","USUBJID"]', 'compute=["PARAM"]').replace(
        'compute=["TRTEMFL","AEDECOD","AESEV"]', 'compute=["AEDECOD","AESEV"]')
    withdraw(narrower)
    assert call(dict(op="apply", base=1, epoch=2, project=PROJECT))["revision"] == 2
    for handle in (positive, child):
        replay(handle, None)
        call(dict(refine, result_ref=handle), 3)
    call(None, 3, args=args)
    call(events, 3)
    for parent, resolved in event_handles:
        replay(parent, None)
        replay(resolved, None)
        call(severe_events(parent), 3)
    # A new query using only the remaining permission still works.
    allowed = dict(op="query", dataset="ADAE", equals=dict(column="AESEV", value="SEVERE"),
                   columns=["AEDECOD"])
    replay(issue(allowed), [["Fatigue"], ["Nausea"]])
    grant = study.root / "clinical.toml"
    original = grant.read_bytes()
    grant.write_text('epoch=2\ndeny_compute=["ADLB.PARAMCD"]\n')
    stale = request("sql", CHILD, token=refined)
    assert study.ask(stale) == (3, DENIED) and study.suspended.is_file()
    assert "compute" not in study.trace and not study.records()[-1]["Denial"]["receipt"]["scan_started"]
    grant.write_bytes(original)
    try:
        study.ask(stale)
    except Blocked:
        pass
    else:
        raise AssertionError("restoring a policy reopened a suspended history")
    print("Verified documented ADAE short and JSON queries, protected refinement and revocation")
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
        events = workspace / "collections/events"
        events.mkdir()
        (events / "adae.json").write_text(event_fixture())
        (workspace / "assignment.toml").write_text(ASSIGNMENT)
        try:
            config.write_text(f"[workspaces.{WORKSPACE}]\nuid = {uid}\nmanaged = true\n")
            exercise_legacy(study, installed(binary), check_replay, (workspace / "assignment.toml").write_text)
        finally:
            config.write_text(demo)


if __name__ == "__main__":
    main(*[Path(v).resolve() for v in sys.argv[1:]])
