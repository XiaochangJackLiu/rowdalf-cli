"""Installed managed study regression. Synthetic inputs only, no model calls."""
import json
import os
from pathlib import Path
import pwd
import subprocess
import sys
import time
import uuid

from check_package import require

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples"))
from managed import provision


def clean(raw):
    return not any(token in raw for token in
                   [b"PRIVATE_", b"assignment.toml", b"collections/", b"rows", b"matches_count",
                    b'"profile"', b'"source_version"', b'"content_changed"'])


def data_route(binary, name, trace):
    """Each command opens a new installed process. Report no protected bytes."""
    def call(*args, command=None, stdin=b"", status=0):
        if command is not None:
            stdin = json.dumps({"version": 1, "command": command}).encode()
        result = subprocess.run([binary, "--workspace", name, *args], input=stdin,
                                timeout=30, capture_output=True)
        require(result.returncode == status and not result.stderr and clean(result.stdout),
                "Unexpected managed result or disclosure")
        body = json.loads(result.stdout)
        if status:
            require(body == {"version": 1, "error": {2: "invalid_request", 3: "denied"}[status]},
                    "Unexpected error")
        answer = body.get("result", {})
        raw = result.stdout
        if "handle" in answer:
            handle = answer["handle"]
            require(uuid.UUID(handle).version == 4, "Bad handle")
            raw = raw.replace(handle.encode(), b"<opaque>")
        trace.append((status, raw))
        return answer

    return call


def exercise(binary, root, name, positive, defined):
    config = root / "config.toml"
    identity = provision(root, name, positive, defined)
    config.write_text(identity)
    ws = root / "workspaces" / name
    trace = []
    call = data_route(binary, name, trace)
    inv = call("inventory")
    require(inv == call(command={"op": "inventory"}) and inv["base"] == 0, "Bad inventory")
    require(inv["sources"] == [{"collection": "analysis", "datasets": ["ADAE", "ADSL"]},
                                {"collection": "tabulation", "datasets": ["DM", "TA"]}],
            "Missing approved sources")
    project = f'version=1\nworkspace="{name}"\ntemplate="{inv["template"]}"\n'
    for group in inv["sources"]:
        project += ('[[sources]]\ncollection=' + json.dumps(group["collection"])
                    + '\ndatasets=' + json.dumps(group["datasets"]) + '\n')
    call("apply", "0", "1", stdin=(project + "register=true\n").encode(), status=2)
    applied = call("apply", "0", "1", stdin=project.encode())
    require(applied == call(command={"op": "apply", "base": 1, "epoch": 1, "project": project})
            and applied["revision"] == 1, "Repeat activation changed state")
    call("apply", "0", "1", stdin=project.encode(), status=3)
    call("admin", command={"op": "review", "dataset": "ADSL"}, status=3)
    require(call("discover")["datasets"] == ["ADAE", "ADSL", "DM", "TA"], "Bad activation")
    for dataset in ["ADSL", "ADAE", "TA", "DM"]:
        require(call("describe", dataset) == call(command={"op": "describe", "dataset": dataset}),
                "Interface mismatch")
    role = "safety_population_flag"
    flag = call("lookup", role)["facts"]
    require(flag == [call("explain", "ADSL", "SAFFL")["fact"]]
            and flag[0]["role"]["status"] == "suggested", "Unexpected flag evidence")
    treatment = call("explain", "ADSL", "TRT01A")["fact"]
    if defined:
        require(treatment["declared"]["order"] == ["Control", "Active"] and
                treatment["declared"]["reference"] == "Control", "Treatment declaration mismatch")
    else:
        require("domain" not in flag[0] and "declared" not in treatment, "Missing evidence guessed")
    require(call("explain", "ADLB", "PARAMCD")["fact"]["status"] == "planned", "Bad planned status")
    call("describe", "ADLB", status=3)
    for field in ["NOTE", "ABSENT"]:
        call("explain", "ADSL", field, status=3)
    query = {"dataset": "ADSL", "equals": {"column": "SAFFL", "value": "01"}, "columns": ["SAFFL"]}
    v = call("validate", "ADSL", "SAFFL", '"01"', "SAFFL")
    require(v == call(command={"op": "validate", **query}) and
            v["terminology"] == ("declared" if defined else "unverified"), "Bad validation")
    call(command={"op": "query", **query, "output": "rows"}, status=3)
    handle = call("query", "ADSL", "SAFFL", '"01"', "SAFFL")["handle"]
    refine = {"op": "query", "result_ref": handle, "equals": query["equals"], "columns": ["SAFFL"]}
    call(command=refine)
    assignment = ws / "assignment.toml"
    assignment.write_text(assignment.read_text().replace("epoch = 1", "epoch = 2")
                          .replace('compute = ["SAFFL", "TRT01A"]', "compute = []"))
    call(command=refine, status=3)
    call("apply", "1", "2", stdin=project.encode())
    call(command=refine, status=3)
    require(call(command={"op": "validate", **query})["compute"] == "denied", "Revocation failed")
    call("query", "ADSL", "SAFFL", '"01"', "SAFFL", status=3)
    return trace


def check_managed(binary):
    require(os.environ.get("GITHUB_ACTIONS") == "true" and
            os.environ.get("BUILD_HOST") == "github-hosted", "Use a disposable runner")
    root = Path(pwd.getpwuid(os.geteuid()).pw_dir) / ".rowdalf"
    config = root / "config.toml"
    demo = f"[workspaces.demo]\nuid = {os.geteuid()}\n"
    require(not config.is_symlink() and config.read_text() == demo, "Expected fresh demo")
    require(not clean(b'{"error":"PRIVATE_SEED"}'), "Marker control failed")
    mask = os.umask(0o077)
    try:
        for defined in [True, False]:
            traces = []
            for positive in [True, False]:
                start = time.monotonic()
                name = f"trial{int(defined)}{int(positive)}"
                traces.append(exercise(binary, root, name, positive, defined))
                print("Managed synthetic replay", len(traces[-1]), "responses",
                      round(time.monotonic() - start, 3), "seconds")
            require(traces[0] == traces[1], "Paired managed traces differ")
        print("Paired managed activation, semantic lookup and revocation passed.")
    finally:
        config.write_text(demo)
        os.umask(mask)
