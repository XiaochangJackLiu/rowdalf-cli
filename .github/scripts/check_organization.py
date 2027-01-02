"""Rehearse the packaged agent route on two disposable, centrally governed studies."""
import json
import os
from pathlib import Path
import pwd
import subprocess
import sys
import tempfile

from check_package import require

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples"))
from organization import provision_pair


def exercise(install, root):
    binary = install / "rowdalf"
    skill = (install / "SKILL.md").read_text()
    require('"op":"initialize"' in skill, "Package lacks the organization workflow")
    provision_pair(root, ["assigned", "ongoing"], exception=True)

    def call(*args, request=None, status=0):
        payload = b"" if request is None else json.dumps({"version": 1, "command": request}).encode()
        result = subprocess.run([binary, "--workspace", name, *args], input=payload,
                                timeout=30, capture_output=True, cwd=install)
        require(result.returncode == status and not result.stderr, "Unexpected organization status")
        require(not any(marker in result.stdout for marker in
                        [b"PRIVATE_", b"collections/", b".toml", b'"profile"', b'"rows"']),
                "Protected evidence escaped the data route")
        body = json.loads(result.stdout)
        if status:
            require(body == {"version": 1, "error": "denied"}, "Unexpected denial")
        return body.get("result", {})

    for name in ["assigned", "ongoing"]:
        inv = call("inventory")
        require(inv == call(request={"op": "inventory"}) and inv["setup"] == "initialize",
                "Missing safe setup")
        ids = [d for group in inv["sources"] for d in group["datasets"]]
        require(ids == ["ADAE", "ADSL", "DM", "TA"], "Unrecognized study members")
        call(request={"op": "apply", "base": 0, "epoch": 1, "project": "version=1"}, status=3)
        activation = call("initialize", "0", "1", *ids)
        require(activation == call(request={"op": "initialize", "base": 1, "epoch": 1, "datasets": ids})
                and activation["revision"] == 1, "Non-idempotent initialization")
        require(call("discover")["datasets"] == ids, "Missing approved data")
        flag = call("lookup", "safety_population_flag")["facts"][0]
        require(flag["role"]["status"] == "suggested", "A convention became a declaration")
        arm = call("explain", "ADSL", "TRT01A")["fact"]
        validation = call("validate", "ADSL", "SAFFL", '"01"', "SAFFL", "TRT01A")
        if name == "assigned":
            require(flag["role"]["source"] == "Clinical naming guide" and
                    arm["declared"]["order"] == ["Control", "Active"] and
                    validation["terminology"] == "declared", "Missing central definitions")
        else:
            require(flag["missing_evidence"] == ["approved_code_definition"] and
                    "domain" not in flag and "declared" not in arm and
                    validation["terminology"] == "unverified", "Override inherited a withheld code")
            call("query", "ADAE", "TRTEMFL", '"Y"', "AEDECOD", status=3)
        call("explain", "ADSL", "NOTE", status=3)
        call("explain", "ADAE", "AESEQ", status=3)
        require(call("refresh", "1", "1", "ADSL") == activation, "Unchanged refresh advanced")
    print("Installed organization policy, file-free setup and study exceptions passed.")


def check_organization(install):
    require(os.environ.get("GITHUB_ACTIONS") == "true" and
            os.environ.get("BUILD_HOST") == "github-hosted", "Use a disposable runner")
    root = Path(pwd.getpwuid(os.geteuid()).pw_dir) / ".rowdalf"
    mask = os.umask(0o077)
    try:
        with tempfile.TemporaryDirectory(dir=root.parent) as scratch:
            root.mkdir(mode=0o700)  # Exclusive. Never reuse an account.
            created = root.lstat()
            try:
                exercise(install, root)
            finally:
                require(os.path.samestat(created, root.lstat()), "Test root changed")
                root.rename(Path(scratch) / "synthetic")
    finally:
        os.umask(mask)
