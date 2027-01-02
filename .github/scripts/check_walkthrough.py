"""Replay the explicit assignment guide on a fresh disposable native runner."""
import json
import os
from pathlib import Path
import pwd
import re
import shlex
import subprocess
import sys
import tempfile

from check_managed import data_route
from check_package import require
from check_study import opaque

REPO = Path(__file__).resolve().parents[2]
GUIDE = REPO / "docs/managed-study.md"


def examples():
    # Compare argument vectors. Never interpret the guide as a shell script.
    text = GUIDE.read_text()
    project, = re.findall(r"^```toml\n(.*?)^```$", text, re.M | re.S)
    commands = [shlex.split(line) for line in text.splitlines()
                if line.startswith("rowdalf --workspace ")]
    refinement, = re.findall(r"^printf '%s\\n' '([^']+)' \|\n  rowdalf --workspace assigned$", text, re.M)
    return project.encode(), commands, json.loads(refinement)


def walkthrough(binary, root):
    project, commands, payload = examples()
    trace = []
    call = data_route(binary, "assigned", trace)

    def step(*args):
        stdin = project if args[0] == "apply" else b""
        expected = ["rowdalf", "--workspace", "assigned", *args]
        if stdin:
            expected += ["<", "rowdalf.toml"]
        require(commands.pop(0) == expected, "Managed guide command drifted")
        return call(*args, stdin=stdin)

    inventory = step("inventory")
    require(inventory["base"] == 0 and inventory["epoch"] == 1 and
            inventory["template"] == "clinical-v1" and len(inventory["sources"]) == 2,
            "Bad initial inventory")
    activation = step("apply", "0", "1")
    require(activation["revision"] == 1 and activation == step("apply", "1", "1"),
            "Repeated application changed the revision")
    require(step("discover")["datasets"] == ["ADAE", "ADSL", "DM", "TA"], "Missing dataset")
    step("describe", "ADAE")
    facts = step("lookup", "safety_population_flag")["facts"]
    flag = step("explain", "ADSL", "SAFFL")["fact"]
    require(facts == [flag] and flag["role"]["status"] == "suggested" and
            flag["status"] == "physical" and flag["domain"]["version"] == "4" and
            {"code": "01", "meaning": "Included"} in flag["domain"]["terms"], "Wrong safety evidence")
    arm = step("explain", "ADSL", "TRT01A")["fact"]["declared"]
    require(arm["order"] == ["Control", "Active"] and arm["reference"] == "Control",
            "Missing treatment order")
    link, = step("explain", "ADAE", "USUBJID")["fact"]["links"]
    require(link["to"] == "ADSL" and link["cardinality"] == "many_to_one", "Missing declared link")
    require(step("explain", "ADLB", "PARAMCD")["fact"]["status"] == "planned", "Wrong ADLB status")
    event = ("ADAE", "TRTEMFL", '"Y"', "TRTEMFL", "AEDECOD")
    for selection in [("ADSL", "SAFFL", '"01"', "SAFFL", "TRT01A"), event]:
        require(step("validate", *selection) == dict(kind="validation", structure="valid",
                compute="permitted", terminology="declared"), "Invalid guide selection")
    parent = opaque(step("query", *event), "handle", "handle")
    refinement = dict(op="query", result_ref="HANDLE", equals=dict(column="TRTEMFL", value="Y"),
                      columns=["AEDECOD"])
    require(not commands and payload == dict(version=1, command=refinement), "Refinement drifted")
    refinement["result_ref"] = parent
    child = opaque(call(command=refinement), "handle", "handle")
    require(child != parent, "Refinement reused the parent")
    call(command=dict(refinement, output="rows"), status=3)
    call("apply", "0", "1", stdin=project, status=3)

    other = data_route(binary, "ongoing", trace)
    require(other("inventory")["base"] == 0, "Second workspace not isolated")
    other("apply", "0", "1", stdin=project, status=3)
    other("apply", "0", "1", stdin=project.replace(b'"assigned"', b'"ongoing"'))
    require("domain" not in other("explain", "ADSL", "SAFFL")["fact"] and
            "declared" not in other("explain", "ADSL", "TRT01A")["fact"], "Inherited declarations")
    other(command=refinement, status=3)

    narrow_policy(binary, root, call)
    call(command=refinement, status=3)
    require(call("inventory")["epoch"] == 2, "No policy update")
    call("apply", "1", "2", stdin=project)
    call(command=refinement, status=3)
    require(call("validate", *event)["compute"] == "denied", "Revocation failed")
    call("query", *event, status=3)
    audit = (root / "audit/events.jsonl").read_bytes()
    last = json.loads(audit.splitlines()[-1])
    require(last["decision"] == "deny" and last["workspace"] == "assigned" and
            last["op"] == "query" and b"PRIVATE_" not in audit, "Missing protected refusal")
    print("Managed guide, new-process refinement, private review and recovery passed.",
          len(trace), "data responses")


def narrow_policy(binary, root, call):
    workspace = root / "workspaces/assigned"
    assignment = workspace / "assignment.toml"
    candidate = workspace / "candidate.toml"
    candidate.write_text(assignment.read_text().replace("epoch = 1", "epoch = 2").replace(
                         'compute = ["TRTEMFL", "AEDECOD"]', "compute = []"))
    config = root / "config.toml"
    grants = config.read_text()
    try:
        config.write_text(grants.replace("managed = true", "managed = true\nreview = true", 1))
        call("inventory", status=3)
        # Never return the private report to the data route or CI output.
        request = dict(version=1, command=dict(op="review", dataset="ADAE"))
        review = subprocess.run([binary, "--workspace", "assigned", "admin"], timeout=30,
                                input=json.dumps(request).encode(), capture_output=True)
        require(review.returncode == 0 and not review.stderr, "Private review failed")
        report = json.loads(review.stdout)["result"]["report"]
        require(report["epoch"] == 2 and report["version_conflicts"] == [] and
                report["profile"]["status"] == "complete", "Unreviewable candidate")
    finally:
        config.write_text(grants)
    candidate.replace(assignment)


def check_walkthrough(binary):
    require(os.environ.get("GITHUB_ACTIONS") == "true" and
            os.environ.get("BUILD_HOST") == "github-hosted", "Use a disposable runner")
    root = Path(pwd.getpwuid(os.geteuid()).pw_dir) / ".rowdalf"
    require(not os.path.lexists(root), "Never reuse account state")
    mask = os.umask(0o077)
    try:
        with tempfile.TemporaryDirectory(dir=root.parent) as scratch:
            create = [sys.executable, REPO / "examples/managed.py", "--create"]
            subprocess.run(create, timeout=30, check=True)
            created = root.lstat()
            try:
                again = subprocess.run(create, capture_output=True, timeout=30)
                require(again.returncode != 0 and b"Refusing" in again.stderr, "Reused account")
                walkthrough(binary, root)
            finally:
                require(os.path.samestat(created, root.lstat()), "Test workspace changed")
                root.rename(Path(scratch) / "synthetic")
    finally:
        os.umask(mask)
