---
name: rowdalf
description: Set up assigned clinical studies, look up approved SDTM and ADaM definitions,
  validate selections and query governed results by reference.
---

# Rowdalf CLI skill

Use this skill with the CLI supplied in the same package or built from the
same commit. If the operator installed a release, use its bundled `SKILL.md`.
The copy on `main` can describe commands that an older release lacks.

Use the governed CLI to draft a downstream program from permitted study facts.
Use `validate` for a proposed selection. Only request a query handle when the
task calls for execution. Keep intermediate results inside the workspace.
These examples use protocol v1 and synthetic datasets.

## Install the project skill

Use the verified Rowdalf CLI archive for your machine. Follow the [release instructions](https://github.com/XiaochangJackLiu/rowdalf-cli#install-a-prebuilt-binary) and keep the CLI and skill from the same archive together. The macOS pre-release is experimental and unnotarized.

Run this from the root of a trusted agent project as the project owner. Set `ROWDALF_INSTALL` to the verified installation directory. Check that the project's `.agents` directory is under your control. Stop if a skill is already present and review it before making any change.

```sh
(
  set -eu
  : "${ROWDALF_INSTALL:?set the verified installation directory}"
  test -x "$ROWDALF_INSTALL/rowdalf"
  test -f "$ROWDALF_INSTALL/SKILL.md"
  test ! -L .agents
  test ! -L .agents/skills
  mkdir -p .agents/skills
  mkdir .agents/skills/rowdalf
  cp "$ROWDALF_INSTALL/SKILL.md" .agents/skills/rowdalf/SKILL.md
)
```

Confirm that the harness resolves the expected skill and executable. Begin a fresh session.

## Set up an assigned managed study

Use this section only for a managed assignment with inventory support. An
operator provisions the trust policy. Use the restricted data tool supplied by
the deployment. Never inspect study paths, run admin commands, read private
reviews or send populated output, screenshots or logs to a model. Where the
tool accepts JSON only, send one version 1 envelope per call.

1. Ask for `inventory`. In an organization workspace the result includes
   `"setup":"initialize"`, the current base and policy epoch, and the approved
   collections. Use only the logical datasets needed for your assignment.
   Never enumerate the host or create a configuration file.
2. Request `initialize` using the returned base and epoch and selected IDs.
   The same agent continues through lookup and program drafting. Examples
   for a fresh assigned study follow. Send each envelope separately.

```json
{"version":1,"command":{"op":"inventory"}}
```

```json
{"version":1,"command":{"op":"initialize","base":0,"epoch":1,"datasets":["ADSL","ADAE"]}}
```

The short equivalents are

```sh
"$ROWDALF_INSTALL/rowdalf" --workspace "$ROWDALF_WORKSPACE" inventory
"$ROWDALF_INSTALL/rowdalf" --workspace "$ROWDALF_WORKSPACE" initialize 0 1 ADSL ADAE
```

3. For a compatible new cut, read inventory again and request `refresh`
   with the current base, epoch and previously initialized datasets. If
   policy changed, initialize the eligible selection at the new epoch.
   On denial, reassess the inventory once and ask for review if unresolved.
   Never attempt to weaken the policy. In a legacy workspace without
   `setup`, use already activated datasets or request operator setup.

```json
{"version":1,"command":{"op":"refresh","base":1,"epoch":1,"datasets":["ADSL","ADAE"]}}
```

4. Use `discover` and `describe`. Ask `lookup` for a role and `explain` for
   an exact field. For example, send these separately.

```json
{"version":1,"command":{"op":"lookup","role":"safety_population_flag"}}
```

```json
{"version":1,"command":{"op":"explain","dataset":"ADSL","field":"TRT01A"}}
```

Other supported suggestions include `treatment_emergent_flag`,
`actual_treatment_period_1`, `subject_identifier`, `severity`, `analysis_visit`,
`parameter_code`, `coded_term` and `verbatim_term`. Search is exact. An empty
result tells you only that no matching role was released.

5. Treat `physical` as a registered field and `planned` as a target definition.
   A suggested role needs confirmation. Cite the source, version and scope of
   declarations. Use exact `domain.terms` codes, the independent
   `declared.order` and `declared.reference` when available. Never deduce
   actual usage, incidence or uniqueness from them. A declared link states
   expected keys and cardinality. Do not join on name similarity alone.
6. Check the approved analysis specification for applicability. When meaning
   is missing or conflicting, leave the choice parameterized and request the
   smallest missing decision. Keep runtime ordering in the downstream code.
   Continue unrelated work. Validate supported selections as below.
7. After any refresh, reacquire definitions and validate again. Discard old
   references. Managed studies allow synchronous references and refinements.
   Skip the manual workspace examples for rows, deferred work and audit.

## Discover your workspace

**Human or agent caller.** Obtain the verified installation path and assigned
workspace ID from the operator as `ROWDALF_INSTALL` and `ROWDALF_WORKSPACE`.
Start here if the operator has already installed the pair. Use the supplied
executable directly and the verified skill resolved by the harness. In an organization workspace begin with inventory and initialize as above.
In a manual workspace the operator registers sources and assigns grants.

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

## Draft a selection without running it

This operation requires validation support. The `v0.1.0-rc.1` binary
predates it. If the CLI rejects the operation, stop and
check the version with the operator. Never substitute an executed query.

1. Use `discover`, then `describe` the authorized dataset. Do not guess a
   hidden field, inspect study files, enumerate observed codes or infer a join.
2. Check the exact source, list ID, version and meaning of the predicate code
   in the disclosed field. Preserve case and leading zeros. If a meaning
   maps to multiple codes, ask the operator to resolve it.
3. Send one equality and a nonempty list of distinct fields to `validate`.
   Use a dataset name. Omit handles, mode, output and session options.

```sh
printf '%s\n' '{"version":1,"command":{"op":"describe","dataset":"ADAE"}}' |
  "$ROWDALF_INSTALL/rowdalf" --workspace "$ROWDALF_WORKSPACE"
printf '%s\n' '{"version":1,"command":{"op":"validate","dataset":"ADAE","equals":{"column":"TRTEMFL","value":"Y"},"columns":["AEDECOD"]}}' |
  "$ROWDALF_INSTALL/rowdalf" --workspace "$ROWDALF_WORKSPACE"
```

An example assessment is

```json
{"version":1,"result":{"kind":"validation","structure":"valid","compute":"permitted","terminology":"declared"}}
```

Check every field even on exit 0.

- **structure** must be `valid`. For `literal_type_mismatch`, check the visible
  field type. For `unsupported_type`, stop and explain the reader limitation.
- **compute** must be `permitted` for a Rowdalf query. With `denied`, report the
  grant needed without attempting execution or another route.
- **terminology** applies to the predicate. `declared` confirms exact code
  membership in a released list. Cite its disclosed definition and version.
  `absent_from_version` means the code was absent from that release.
  `unverified` provides no support for the meaning. Leave an unresolved
  code as a parameter and ask for a reviewed definition.

Exit 3 is inconclusive. Do not distinguish a hidden field from an absent one.
Validation can read source bytes for integrity and schema checks. It produces
no matches, count, handle or lasting grant. If the source, policy or list
changes, refresh the description and reassess the proposal.

Example downstream R code for an authorized environment, after the operator
confirms the flag definition and the agent checks the selection

```r
select_events <- function(adae, flag_code) {
  keep <- !is.na(adae$TRTEMFL) & adae$TRTEMFL == flag_code
  adae[keep, "AEDECOD", drop = FALSE]
}
```

Supply the verified code in that environment. Never request patient rows
to test the draft. State any population, derivation or linkage assumptions
that the supplied metadata cannot establish.

## Execute a separate synthetic query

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
