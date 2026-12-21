"""Exercise the installed CLI on the disposable account created by demo.py."""

import json
import os
from pathlib import Path
import pwd
import subprocess
import time
import uuid

from check_package import require


FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures"
ERRORS = {1: "unavailable", 2: "invalid_request", 3: "denied"}
MARKERS = (b"PRIVATE_", b"SYN-00")
POLICY = """visible = true
metadata = ["TRTEMFL", "AEDECOD"]
compute = ["TRTEMFL", "AEDECOD"]
expose = []
audit_decision = true
[attributes]
TRTEMFL = ["codelist_availability", "provenance"]
"""
QUERY = dict(dataset="ADAE", equals={"column": "TRTEMFL", "value": "Y"},
             columns=["TRTEMFL", "AEDECOD"])
TERMS = [{"code": "Y", "meaning": "Treatment-emergent"},
         {"code": "01", "meaning": "Review"}, {"code": "aB", "meaning": "Review"}]


def protected(data):
    return any(marker in data for marker in MARKERS)


def opaque(result, kind, key):
    require(set(result) == {"kind", key} and result["kind"] == kind, "Unexpected " + kind)
    require(uuid.UUID(result[key]).version == 4, "Invalid opaque identifier")
    return result[key]


def check_study(binary):
    require(os.environ.get("GITHUB_ACTIONS") == "true" and
            os.environ.get("BUILD_HOST") == "github-hosted", "Only run on disposable CI hosts")
    uid = os.geteuid()
    root = Path(pwd.getpwuid(uid).pw_dir) / ".rowdalf"
    config = root / "config.toml"
    demo = f"[workspaces.demo]\nuid = {uid}\n"
    require(not config.is_symlink() and config.read_text() == demo, "Expected fresh demo grants")
    require(protected(b'{"rows":[["PRIVATE_SEED"]]}'), "Marker control failed")
    old_mask = os.umask(0o077)
    try:
        first = Study(binary, root, "trialA").exercise("Y")
        second = Study(binary, root, "trialB").exercise("N")
        require(first == second, "Paired responses differ")
        print("Paired installed study checks passed for metadata, validation, queries, tasks, audit and revocation.")
    finally:
        config.write_text(demo)
        os.umask(old_mask)


class Study:
    def __init__(self, binary, root, name):
        self.command = [binary, "--workspace", name]
        self.config = root / "config.toml"
        self.audit = root / "audit/events.jsonl"
        self.workspace = root / "workspaces" / name
        self.workspace.mkdir()
        self.policies = self.workspace / "policies"
        self.policies.mkdir()
        self.identity = f"[workspaces.{name}]\nuid = {os.geteuid()}\n"
        self.config.write_text(self.identity)
        self.trace = []

    def call(self, op, *, admin=False, status=0, **fields):
        request = {"version": 1, "command": {"op": op, **fields}}
        if admin:
            self.config.write_text(self.identity + "register=true\npolicy=true\nreceipt=true\n")
        try:
            proc = subprocess.run(self.command + (["admin"] if admin else []),
                                  input=json.dumps(request).encode(), capture_output=True, timeout=30)
        finally:
            if admin:
                self.config.write_text(self.identity)
        require(not protected(proc.stdout + proc.stderr), "Synthetic marker escaped via " + op)
        require(proc.returncode == status and not proc.stderr, f"{op} exit {proc.returncode}, expected {status}")
        body = json.loads(proc.stdout)
        if status:
            require(body == {"version": 1, "error": ERRORS[status]}, "Unexpected error for " + op)
        else:
            require(set(body) == {"version", "result"} and body["version"] == 1, "Unexpected envelope")
        result = body.get("result", {})
        # Compare every completed public response. Poll counts depend on worker scheduling.
        if not admin and result != {"kind": "pending"}:
            normalized = dict(result)
            for key in ("handle", "task_id", "async_session"):
                if key in normalized:
                    normalized[key] = "<opaque>"
            self.trace.append((op, status, normalized))
        return result

    def apply(self, op, dataset, base, status=0):
        result = self.call(op, admin=True, status=status, dataset=dataset, base=base, reason="Synthetic study")
        if status == 0:
            require(result["kind"] == "revision" and result["revision"] == base + 1, "Bad revision")
        return result

    def collect(self, task):
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            result = self.call("expose", task_id=task)
            if result != {"kind": "pending"}:
                return result
            time.sleep(0.1)
        raise SystemExit("Worker did not finish")

    def assess(self, selection, structure="valid", compute="permitted", terminology="unverified"):
        expected = dict(kind="validation", structure=structure, compute=compute, terminology=terminology)
        require(self.call("validate", **selection) == expected, "Unexpected validation response")

    def readers(self, flag):
        # Also exercise explicit delivery on trial design, with the same
        # predicate denied against the corresponding demographics dataset.
        binding = self.workspace / "workspace.toml"
        for suffix, fmt in (("sas7bdat", "sas7bdat"), ("v5.xpt", "xpt_v5"), ("v8.xpt", "xpt_v8")):
            for dataset in ("DM", "TA"):
                path = FIXTURES / "synthetic-sas" / f"{dataset.lower()}.{suffix}"
                binding.write_text(f"[sources.{dataset}]\npath={json.dumps(str(path))}\n"
                                   f"format='{fmt}'\nprofile='sdtm_{dataset.lower()}'\n")
                grant = "['ARMCD','ARM']" if dataset == "TA" else "[]"
                (self.policies / f"{dataset}.toml").write_text(
                    "visible=true\nmetadata=['ARMCD','ARM']\ncompute=['ARMCD','ARM']\n"
                    f"expose={grant}\nexpose_cardinality={str(dataset == 'TA').lower()}\n"
                    "[attributes]\nARMCD=['label','provenance']\n")
                base = {"sas7bdat": 0, "xpt_v5": 2, "xpt_v8": 4}[fmt]
                self.apply("register", dataset, base)
                self.apply("activate_policy", dataset, base + 1)
                require(self.call("describe", dataset=dataset) == {"kind": "description", "fields": [
                    {"name": "ARMCD", "data_type": "string", "provenance": fmt, "label": "Planned Arm Code"},
                    {"name": "ARM", "data_type": "string"}]}, "Unexpected SAS field metadata")
                selection = dict(dataset=dataset, equals={"column": "ARMCD", "value": "01"}, columns=["ARM"])
                self.assess(selection)
                if dataset == "DM":
                    opaque(self.call("query", **selection), "handle", "handle")
                    self.call("query", **selection, output="rows", status=3)
                else:
                    require(self.call("query", **selection, output="rows") ==
                            {"kind": "exposure", "columns": ["ARM"], "rows": [["Design A"]]},
                            "Unexpected trial design result")

        path = FIXTURES / "synthetic-json/adae.json"
        binding.write_text(f"[sources.JSONAE]\npath={json.dumps(str(path))}\n"
                           "format='dataset_json'\nprofile='generic'\n")
        (self.policies / "JSONAE.toml").write_text(POLICY)
        self.apply("register", "JSONAE", 0)
        self.apply("activate_policy", "JSONAE", 1)
        require(self.call("describe", dataset="JSONAE") == {"kind": "description", "fields": [
            {"name": "TRTEMFL", "data_type": "string", "provenance": "dataset_json",
             "codelist_availability": "not_present"},
            {"name": "AEDECOD", "data_type": "string"}]}, "Unexpected JSON field metadata")
        selection = dict(QUERY, dataset="JSONAE")
        self.assess(selection)
        opaque(self.call("query", **selection), "handle", "handle")
        self.call("query", **selection, output="rows", status=3)
        for dataset, filename, column, dtype, value in (
            ("ADSL", f"adsl-{flag}.rds", "SAFFL", "string", "Y"),
            ("ADPC", "adpc-secs.rds", "ATM", "time", "01:00:00"),
        ):
            path = FIXTURES / "synthetic-rds" / filename
            binding.write_text(f"[sources.{dataset}]\npath={json.dumps(str(path))}\n"
                               "format='rds'\nprofile='generic'\n")
            (self.policies / f"{dataset}.toml").write_text(
                f"visible=true\nmetadata=['{column}']\ncompute=['{column}']\nexpose=[]\n")
            self.apply("register", dataset, 0)
            self.apply("activate_policy", dataset, 1)
            require(self.call("describe", dataset=dataset) == {"kind": "description", "fields": [
                {"name": column, "data_type": dtype}]}, "Unexpected RDS metadata")
            selection = dict(dataset=dataset, equals={"column": column, "value": value}, columns=[column])
            if dtype == "time":
                self.assess(selection, structure="unsupported_type")
                self.call("query", **selection, status=3)
            else:
                self.assess(selection)
                opaque(self.call("query", **selection), "handle", "handle")
            self.call("query", **selection, output="rows", status=3)

        inventory = ["ADAE", "ADPC", "ADSL", "DM", "JSONAE", "TA"]
        require(self.call("discover") == {"kind": "discovery", "datasets": inventory},
                "Unexpected installed inventory")

    def exercise(self, flag):
        source = self.workspace / "adae.rds"
        source.write_bytes((FIXTURES / f"synthetic-rds/adae-{flag}.rds").read_bytes())
        binding = self.workspace / "workspace.toml"
        policy = self.policies / "ADAE.toml"
        base = f"[sources.ADAE]\npath={json.dumps(str(source))}\nformat='rds'\nprofile='generic'\n"
        binding.write_text(base)
        policy.write_text(POLICY)
        self.apply("register", "ADAE", 0)
        active = self.apply("activate_policy", "ADAE", 1)
        require(self.call("discover") == {"kind": "discovery", "datasets": ["ADAE"]}, "Discovery failed")
        self.call("describe", dataset="UNKNOWN", status=3)
        desc = self.call("describe", dataset="ADAE")
        field = {"name": "TRTEMFL", "data_type": "string", "codelist_availability": "not_present",
                 "provenance": "rds"}
        expected = {"kind": "description", "fields": [field, {"name": "AEDECOD", "data_type": "string"}]}
        require(desc == expected, "Unexpected initial metadata")
        event = json.loads(self.audit.read_bytes().splitlines()[-1])
        require(event["phase"] == "completed" and event["op"] == "describe", "Missing audit pair")
        require(self.call("audit", event=event["event_id"]) == {"kind": "audit", "decision": "allow"},
                "Unexpected audit view")
        self.assess(QUERY)
        self.assess(dict(QUERY, equals={"column": "TRTEMFL", "value": 1}), structure="literal_type_mismatch")
        self.call("validate", **QUERY, output="rows", status=2)
        for name in ("USUBJID", "ABSENT"):
            self.call("validate", **dict(QUERY, columns=[name]), status=3)
        parent = opaque(self.call("query", **QUERY), "handle", "handle")
        refine = dict(result_ref=parent, equals=QUERY["equals"], columns=["AEDECOD"])
        child = opaque(self.call("query", **refine), "handle", "handle")
        require(child != parent, "Expected a distinct child")
        self.call("expose", handle=child, columns=["AEDECOD"], status=3)
        self.call("query", **refine, output="rows", status=3)
        self.call("query", **QUERY, output="rows", status=3)
        for name in ("USUBJID", "ABSENT"):
            self.call("query", **dict(QUERY, columns=[name]), status=3)

        session = opaque(self.call("open_async_session"), "session", "async_session")
        deferred = dict(QUERY, mode="async", async_session=session)
        self.call("query", **deferred, output="rows", status=3)
        task = opaque(self.call("query", **deferred), "task", "task_id")
        opaque(self.collect(task), "handle", "handle")
        require(not list((self.workspace / "state/results").glob("*")), "Unexpected staged subject artifact")

        policy.write_text(POLICY.replace("AEDECOD", "ABSENT"))
        self.apply("activate_policy", "ADAE", 2, status=3)
        require(self.call("status", admin=True, dataset="ADAE") == active, "Rejected change went live")
        restricted = "visible=true\nmetadata=['TRTEMFL']\ncompute=[]\nexpose=[]\n"
        policy.write_text(restricted)
        self.apply("activate_policy", "ADAE", 1, status=3)
        require(self.call("describe", dataset="ADAE") == expected, "Proposal affected active policy")
        self.apply("activate_policy", "ADAE", 2)
        require(self.call("describe", dataset="ADAE") == {"kind": "description", "fields": [
            {"name": "TRTEMFL", "data_type": "string"}]}, "Revocation failed")
        self.call("validate", **QUERY, status=3)
        self.assess(dict(QUERY, columns=["TRTEMFL"]), compute="denied")
        assessment = json.loads(self.audit.read_bytes().splitlines()[-1])
        require(assessment["phase"] == "completed" and assessment["op"] == "validate",
                "Missing validation decision")
        self.call("audit", event=assessment["event_id"], status=3)
        self.call("query", **QUERY, status=3)
        self.call("query", **refine, status=3)
        self.call("expose", task_id=task, status=3)
        self.call("audit", event=event["event_id"], status=3)
        self.call("end_async_session", async_session=session)
        policy.write_text(POLICY)
        self.apply("activate_policy", "ADAE", 3)
        opaque(self.call("query", **QUERY), "handle", "handle")
        self.call("query", **refine, status=3)

        # Change only the cut. Registration resets visibility and invalidates older handles.
        other = "N" if flag == "Y" else "Y"
        source.write_bytes((FIXTURES / f"synthetic-rds/adae-{other}.rds").read_bytes())
        self.call("describe", dataset="ADAE", status=3)
        self.call("query", **QUERY, status=3)
        self.call("validate", **QUERY, status=3)
        self.apply("activate_policy", "ADAE", 4, status=3)
        for version, revision in (("1", 4), ("2", 7)):
            terms = ", ".join(f'{{code="{t["code"]}",meaning="{t["meaning"]}"}}' for t in TERMS)
            binding.write_text(base + "[sources.ADAE.codelists.TRTEMFL]\nsource='Study protocol'\n"
                               f"id='FLAGS'\nversion='{version}'\nterms=[{terms}]\n")
            self.apply("register", "ADAE", revision)
            self.call("describe", dataset="ADAE", status=3)
            if version == "2":
                self.apply("activate_policy", "ADAE", revision + 1, status=3)
            policy.write_text(POLICY)
            self.apply("activate_policy", "ADAE", revision + 1)
            field["codelist_availability"] = "present"
            field.pop("codelist", None)
            require(self.call("describe", dataset="ADAE") == expected, "Withheld terminology escaped")
            self.assess(QUERY)
            policy.write_text(POLICY + f"[codelists]\nTRTEMFL='{version}'\n")
            self.apply("activate_policy", "ADAE", revision + 2)
            field["codelist"] = dict(source="Study protocol", id="FLAGS", version=version, terms=TERMS)
            require(self.call("describe", dataset="ADAE") == expected, "Wrong terminology version")
            self.assess(QUERY, terminology="declared")
            assessment = json.loads(self.audit.read_bytes().splitlines()[-1])
            require(assessment["op"] == "validate" and self.call("audit", event=assessment["event_id"]) ==
                    {"kind": "audit", "decision": "allow"}, "Unexpected validation audit view")
            self.assess(dict(QUERY, equals={"column": "TRTEMFL", "value": "AB"}),
                        terminology="absent_from_version")

        self.config.write_text(self.identity + "async_idle_seconds=1\n")
        expired = opaque(self.call("open_async_session"), "session", "async_session")
        time.sleep(1.2)
        self.call("renew_async_session", async_session=expired, status=3)
        self.config.write_text(self.identity)
        # The hosted account owns a synthetic journal. Restore it even on failure.
        saved = self.audit.with_suffix(".saved")
        self.audit.rename(saved)
        try:
            self.audit.mkdir()
            self.call("describe", dataset="ADAE", status=1)
            self.call("validate", **QUERY, status=1)
        finally:
            if self.audit.is_dir():
                self.audit.rmdir()
            saved.rename(self.audit)
        require(self.call("describe", dataset="ADAE") == expected, "Audit recovery failed")
        self.readers(flag)
        require(not protected(self.audit.read_bytes()), "Private marker in audit log")
        return self.trace
