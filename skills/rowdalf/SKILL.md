---
name: rowdalf
description: Resolve a declared study code and query a governed Rowdalf result by
  reference.
---

# Rowdalf CLI skill

Use the governed CLI to obtain query handles when an analysis needs a subset
of a protected dataset. Keep intermediate results inside the workspace.
This example uses protocol v1 and a synthetic adverse-events dataset.

## Install the CLI and project skill offline

The first public version targets only Ubuntu 24.04 LTS x86-64. For this offline
procedure, stage `install.sh`, `archive.sha256`, `package.sha256` and one
`rowdalf-VERSION-ubuntu-24.04-x86_64.tar.gz` using its approved version in
the filename. The archive contains the executable and this matching skill.

Run this step as the ordinary installation owner on Ubuntu 24.04 LTS x86-64.
Stage one version in a trusted directory. Set `ROWDALF_BUNDLE` to its absolute
path, `ROWDALF_INSTALL` to a new absolute path under a directory you own, and
`ROWDALF_PROJECT` to the physical path of an existing project you own on the
harness filesystem. Inside a Git repository, use the nearest Git root. Choose
directories that other users cannot write to.

Obtain the installer SHA-256 (`ROWDALF_INSTALLER_SHA256`) and the Ubuntu record
SHA-256 (`ROWDALF_REVIEW_SHA256`) independently of the staged files. For a
private candidate, use the owner's exact review record. For a public release,
first authenticate the publisher through an independent channel and verify the
signed release record for these assets. Stop if either trusted digest is
missing. The installer takes the verified record digest as input.

```sh
set -eu
: "${ROWDALF_BUNDLE:?set the trusted staging directory}"
: "${ROWDALF_PROJECT:?set the existing project root}"
: "${ROWDALF_INSTALL:?choose a new installation directory}"
: "${ROWDALF_INSTALLER_SHA256:?supply the verified installer digest}"
: "${ROWDALF_REVIEW_SHA256:?supply the verified Ubuntu record digest}"
actual=$(sha256sum < "$ROWDALF_BUNDLE/install.sh")
test "$actual" = "$ROWDALF_INSTALLER_SHA256  -" || { echo 'Installer checksum mismatch' >&2; exit 1; }
sh "$ROWDALF_BUNDLE/install.sh" --review-sha256 "$ROWDALF_REVIEW_SHA256" \
  --project "$ROWDALF_PROJECT" "$ROWDALF_BUNDLE" "$ROWDALF_INSTALL"
```

On success, the installer prints the executable and project skill paths. The
pair is `$ROWDALF_INSTALL/rowdalf` and
`$ROWDALF_PROJECT/.agents/skills/rowdalf/SKILL.md`. The operator supplies the
verified executable path and assigned workspace ID to the caller. Start a fresh
agent session in the project and check that its skill catalog resolves
`rowdalf` to that exact file. If another skill takes precedence, stop and ask
the operator to resolve the conflict.

## Discover your workspace

**Human or agent caller.** Obtain the verified installation path and assigned
workspace ID from the operator as `ROWDALF_INSTALL` and `ROWDALF_WORKSPACE`.
Start here if the operator has already installed the pair. Use the supplied
executable directly and the verified skill resolved by the harness. The operator
registers the workspace and assigns grants.

```sh
set -eu
: "${ROWDALF_INSTALL:?use the verified installation directory}"
: "${ROWDALF_WORKSPACE:?use the workspace ID supplied by the operator}"
printf '%s\n' '{"version":1,"command":{"op":"discover"}}' |
  "$ROWDALF_INSTALL/rowdalf" --workspace "$ROWDALF_WORKSPACE"
```

Exit 0 returns protocol v1 JSON with result kind `discovery` and a list of
visible dataset names, which can be empty. On exit 3, ask the operator to
confirm the assigned workspace and grants. The examples below use the name
`rowdalf`: the operator can set `export PATH="$ROWDALF_INSTALL:$PATH"` in
the caller's launch environment and verify `command -v rowdalf` resolves
to the supplied executable. The Python examples require Python 3 on the
caller. The installed CLI itself runs without it.

## Run the example

Each request below starts a separate CLI process in the operator-configured environment.
The operator supplies workspace `study` with dataset `AE`, compute access to
`TRTEMFL`, `AINTGR` and `AESEQ`, and metadata access to the intensity field.

Select treatment-emergent events, then use the declared term “Severe” from
the study's INTENSITY list (pilot-1) to refine that result. The first handle
retains the intensity and sequence columns. The child projects the sequence
column. Use the code exactly as declared, including case and leading zeros.
An RDS factor accepts the same text predicate as a string column.

```sh
python3 - <<'PY'
import json
import subprocess
import sys


def call(op, **fields):
    envelope = {"version": 1, "command": {"op": op, **fields}}
    proc = subprocess.run(["rowdalf", "--workspace", "study"],
                          input=json.dumps(envelope), text=True, capture_output=True)
    if proc.returncode:
        sys.exit(f"{op} stopped with CLI exit {proc.returncode}")
    body = json.loads(proc.stdout)
    if body["version"] != 1:
        sys.exit("Unsupported Rowdalf response version")
    return body["result"]


if "AE" not in call("discover")["datasets"]:
    sys.exit("AE is unavailable in this workspace")
fields = call("describe", dataset="AE")["fields"]
parent = call("query", dataset="AE", equals={"column": "TRTEMFL", "value": "Y"},
              columns=["AINTGR", "AESEQ"])["handle"]
print("Parent handle:", parent)

identity = {"source": "Synthetic study terminology", "id": "INTENSITY", "version": "pilot-1"}
mapping = next((field.get("codelist") for field in fields if field["name"] == "AINTGR"), None)
codes = []
if mapping and all(mapping.get(key) == value for key, value in identity.items()):
    codes = [term["code"] for term in mapping["terms"] if term["meaning"] == "Severe"]
if len(codes) == 1:
    child = call("query", result_ref=parent, equals={"column": "AINTGR", "value": codes[0]},
                 columns=["AESEQ"])["handle"]
    print("Child handle:", child)
else:
    print("Please provide the study code for Severe in INTENSITY pilot-1.")
PY
```

A missing mapping, a different list version or an ambiguous meaning leaves
the parent available. The example asks for the code and stops there. A
handle identifies a result. Reading rows requires separate disclosure grants.

## Governed delivery and session lifetime

The operator has registered synthetic
TA and DM in workspace study. TA grants staged design rows and cardinality.
DM permits computation only. Supply ROWDALF_AUDIT_EVENT for a permitted TA
decision. An inconclusive denial reveals no information about the subject.
Use a separate idle-test session and set ROWDALF_IDLE_SECONDS to the study's
configured interval, in seconds. The final check waits that long.

```sh
python3 - <<'PY'
import json
import os
import subprocess
import time


def invoke(op, exit_code=0, **fields):
    message = {"version": 1, "command": {"op": op, **fields}}
    reply = subprocess.run(["rowdalf", "--workspace", "study"], input=json.dumps(message),
                           text=True, capture_output=True, timeout=30)
    body = json.loads(reply.stdout)
    if reply.returncode != exit_code or reply.stderr or body.get("version") != 1:
        raise RuntimeError(f"Unexpected CLI outcome for {op}")
    if exit_code:
        if body != {"version": 1, "error": "denied"}:
            raise RuntimeError(f"Unexpected denial for {op}")
        return
    return body["result"]


def require(actual, expected):
    if actual != expected:
        raise RuntimeError("Unexpected response to synthetic example")


def collect(task):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        result = invoke("expose", task_id=task)
        if result != {"kind": "pending"}:
            return result
        time.sleep(0.1)
    raise RuntimeError("Task still pending")


query = {"dataset": "TA", "equals": {"column": "ARMCD", "value": "01"}, "columns": ["ARM"]}
patient = dict(query, dataset="DM", output="rows")
expected = {"kind": "exposure", "columns": ["ARM"], "rows": [["Design A"]]}
require(invoke("query", **query, output="rows"), expected)
invoke("query", **patient, exit_code=3)
require(invoke("audit", event=os.environ["ROWDALF_AUDIT_EVENT"]), {"kind": "audit", "decision": "allow"})

session = invoke("open_async_session")["async_session"]
ack = {"kind": "acknowledged"}
require(invoke("renew_async_session", async_session=session), ack)
mode = {"mode": "async", "async_session": session}
invoke("query", **patient, **mode, exit_code=3)
task = invoke("query", **query, output="rows", **mode)["task_id"]
require(collect(task), expected)
ref_task = invoke("query", **query, **mode)["task_id"]
parent = collect(ref_task)["handle"]
refine = {"result_ref": parent, "equals": {"column": "ARM", "value": "Design A"}, "columns": ["ARM"]}
child = invoke("query", **refine)["handle"]
if not child or child == parent:
    raise RuntimeError("Expected a distinct child handle")
require(invoke("end_async_session", async_session=session), ack)
invoke("expose", task_id=task, exit_code=3)
invoke("query", **refine, exit_code=3)

idle = invoke("open_async_session")["async_session"]
time.sleep(int(os.environ["ROWDALF_IDLE_SECONDS"]) + 1)
invoke("renew_async_session", async_session=idle, exit_code=3)
print("Synthetic delivery and session checks passed.")
PY
```

## Inspect an outstanding task

The operator supplies ROWDALF_TASK from a successful submission in the same
workspace and active session. A pending reply confirms that the request is
still running. Completion can occur between polls. A denial is inconclusive.

```sh
python3 - <<'PY'
import json
import os
import subprocess

task = os.environ["ROWDALF_TASK"]
request = {"version": 1, "command": {"op": "expose", "task_id": task}}
reply = subprocess.run(["rowdalf", "--workspace", "study"], input=json.dumps(request),
                       text=True, capture_output=True, timeout=30)
body = json.loads(reply.stdout)
if reply.stderr or body.get("version") != 1:
    raise RuntimeError("Unexpected task response")
if reply.returncode == 3 and body == {"version": 1, "error": "denied"}:
    print("Task unavailable to this caller.")
elif reply.returncode == 0 and body["result"]["kind"] in ("pending", "exposure", "handle"):
    print(body["result"]["kind"])
else:
    raise RuntimeError("Task retrieval failed")
PY
```
