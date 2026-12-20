"""Set up an intentionally synthetic Rowdalf workspace in a fresh account."""

import hashlib
import json
import os
from pathlib import Path
import pwd
import subprocess
import sys


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def main():
    require(len(sys.argv) == 2 and sys.argv[1] == "--create", "Usage: python3 demo.py --create")
    uid = os.geteuid()
    require(uid != 0, "Run as an ordinary user.")
    binary = Path(__file__).resolve().with_name("rowdalf")
    require(binary.is_file() and os.access(binary, os.X_OK), "Keep demo.py beside the installed CLI.")
    root = Path(pwd.getpwuid(uid).pw_dir) / ".rowdalf"
    os.umask(0o077)
    try:
        root.mkdir(mode=0o700)
    except FileExistsError:
        sys.exit("Refusing to change an existing ~/.rowdalf. Use a fresh account for this example.")
    ws = root / "workspaces" / "demo"
    (ws / "policies").mkdir(parents=True)
    config = root / "config.toml"
    identity = f"[workspaces.demo]\nuid = {uid}\n"
    config.write_text(identity + "register = true\npolicy = true\n")
    source = ws / "arms.csv"
    source.write_text("DOMAIN,ARMCD,ARM,INTERNAL\nTA,01,Design A,restricted\nTA,02,Design B,restricted\n")
    (ws / "workspace.toml").write_text(
        f'[sources.TA]\npath = {json.dumps(str(source), ensure_ascii=False)}\nformat = "csv"\nprofile = "sdtm_ta"\n'
    )
    (ws / "policies/TA.toml").write_text(
        'visible = true\nmetadata = ["ARMCD","ARM"]\ncompute = ["ARMCD","ARM","INTERNAL"]\n'
        'expose = ["ARMCD","ARM"]\nexpose_cardinality = true\n'
    )
    audit = root / "audit" / "events.jsonl"

    def call(cmd, admin=False, code=0):
        args = [binary, "--workspace", "demo"]
        if admin:
            args.append("admin")
        request = json.dumps({"version": 1, "command": cmd}).encode()
        response = subprocess.run(args, input=request, capture_output=True, timeout=30)
        require(response.returncode == code and not response.stderr, f"Unexpected {cmd['op']} outcome")
        body = json.loads(response.stdout)
        require(body["version"] == 1, "Unexpected protocol version")
        if code:
            require(body == {"version": 1, "error": "denied"}, "Expected denial")
        pair = [json.loads(line) for line in audit.read_text().splitlines()[-2:]]
        require([x["phase"] for x in pair] == ["prepared", "completed"], "Incomplete audit pair")
        require(pair[0]["event_id"] == pair[1]["event_id"], "Mismatched audit events")
        for event in pair:
            require(event["op"] == cmd["op"] and event["workspace"] == "demo"
                    and event["decision"] == ("deny" if code else "allow")
                    and event["payload_sha256"] == hashlib.sha256(response.stdout).hexdigest(),
                    "Audit decision or payload mismatch")
        return body.get("result")

    try:
        for revision, op in enumerate(("register", "activate_policy")):
            call({"op": op, "dataset": "TA", "base": revision, "reason": "Synthetic demo"}, admin=True)
    finally:
        config.write_text(identity)
    require(call({"op": "discover"}) == {"kind": "discovery", "datasets": ["TA"]}, "Discovery failed")
    query = {"op": "query", "dataset": "TA", "equals": {"column": "ARMCD", "value": "01"},
             "columns": ["ARM"], "output": "rows"}
    result = call(query)
    require(result == {"kind": "exposure", "columns": ["ARM"], "rows": [["Design A"]]}, "Unexpected result")
    call(dict(query, columns=["INTERNAL"]), code=3)
    print("Demo ready. TA returned Design A. INTERNAL was denied. Audit verified.")


if __name__ == "__main__":
    main()
