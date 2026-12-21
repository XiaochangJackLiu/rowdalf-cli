"""Operator-side, synthetic pilot transport. Do not expose the process host.

One session owns a fixed pair of disposable workspaces. Connect only its data
pipes. Never send a participant an account, the private manifest or stderr.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import pwd
import re
import subprocess
import sys
import time
import tomllib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples'))
from managed import provision

OPS = {"inventory", "apply", "discover", "describe", "lookup", "explain", "validate"}
ALIAS = "assigned"
STOP = {"version": 1, "error": "unavailable"}
DENIED = {"version": 1, "error": "denied"}
MAX = 65536
BUDGET = 32
CONDITIONS = ["metadata", "prose", "structured"]


def require(ok):
    if not ok:
        raise ValueError("Pilot check failed")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fingerprint(root, install, names):
    files = [install / "rowdalf", install / "SKILL.md", root / "config.toml", Path(__file__)]
    for name in names:
        ws = root / "workspaces" / name
        files.append(ws / "assignment.toml")
        files.extend(sorted((ws / "collections").glob("*/*")))
    return [digest(f) for f in files]


def check_pair(left, right):
    require(left == right)
    code, raw = left
    require(len(raw) <= MAX and code in (0, 2, 3))
    value = json.loads(raw)
    require(value.get("version") == 1)
    if code:
        require(value == (DENIED if code == 3 else {"version": 1, "error": "invalid_request"}))
    else:
        require(set(value) == {"version", "result"})
        require(value["result"]["kind"] in {"inventory", "activation", "discovery", "description",
                                             "validation", "matches", "explanation"})
    # A seeded control complements the paired replay. Reviewed public fixtures
    # are still required since identical private facts could occur in both cuts.
    for token in ("PRIVATE_", "assignment.toml", "/collections/", '"rows"', '"profile"',
                  '"content_changed"', '"handle"', '"matches_count"', '"source_version"'):
        require(token not in json.dumps(value))
    return value


def render(value):
    """Render every released leaf with its path and exact representation."""
    def walk(node, path):
        if isinstance(node, dict) and node:
            for key, child in sorted(node.items()):
                yield from walk(child, f"{path} / {key}")
        elif isinstance(node, list) and node:
            for i, child in enumerate(node, 1):
                yield from walk(child, f"{path} / item {i}")
        else:
            yield f"{path} is {json.dumps(node, ensure_ascii=False)}."
    return "\n".join(walk(value, "Study evidence"))


class Session:
    def __init__(self, install, root, names, condition):
        self.install, self.root, self.names, self.condition = install, root, names, condition
        self.count = 0
        self.frozen = fingerprint(root, install, names)
        self.started = time.monotonic()
        self.closed = False

    def request(self, raw):
        if self.closed:
            return STOP
        try:
            self.count += 1
            require(self.count <= BUDGET and time.monotonic() - self.started < 900)
            require(len(raw) <= MAX)
            envelope = json.loads(raw)
            require(set(envelope) == {"version", "command"} and envelope["version"] == 1)
            command = envelope["command"]
            if command["op"] not in OPS:
                return DENIED
            require(self.frozen == fingerprint(self.root, self.install, self.names))
            both = []
            for name in self.names:
                request = dict(command)
                if request["op"] == "apply":
                    project = tomllib.loads(request["project"])
                    if project.get("workspace") != ALIAS:
                        return DENIED
                    # Replace only a standalone workspace declaration, preserving
                    # all other keys for rejection by the CLI's strict decoder.
                    text, changes = re.subn(
                        r'''(?m)^[ \t]*workspace[ \t]*=[ \t]*(['"])assigned\1[ \t]*$''',
                        f'workspace = "{name}"', request["project"])
                    if changes != 1 or tomllib.loads(text) != dict(project, workspace=name):
                        return DENIED
                    request["project"] = text
                proc = subprocess.run([self.install / "rowdalf", "--workspace", name],
                                      input=json.dumps({"version": 1, "command": request}).encode(),
                                      capture_output=True, timeout=20, cwd=self.install,
                                      env={"PATH": "/usr/bin:/bin", "LANG": "C"})
                require(not proc.stderr)
                both.append((proc.returncode, proc.stdout))
            require(self.frozen == fingerprint(self.root, self.install, self.names))
            response = check_pair(*both)
            if self.condition == "prose" and command["op"] in {"lookup", "explain", "describe"} and "result" in response:
                return {"version": 1, "result": {"kind": "prose", "text": render(response["result"])}}
            return response
        except Exception:
            self.closed = True
            return STOP


def seed_test():
    a = (0, b'{"version":1,"result":{"kind":"matches","facts":[]}}')
    marker = (0, b'{"version":1,"result":{"kind":"matches","facts":["PRIVATE_SEED"]}}')
    for left, right in [(a, marker), (marker, marker), (a, (3, a[1]))]:
        try:
            check_pair(left, right)
        except ValueError:
            continue
        raise ValueError("Disclosure control missed")


def rehearse(session):
    """Scripted plumbing check only. No model is used or scored."""
    def call(op, **kw):
        return session.request(json.dumps({"version": 1, "command": dict(op=op, **kw)}).encode())
    require(call("register") == DENIED and call("review") == DENIED)
    require(call("query") == DENIED and call("expose") == DENIED)
    inv = call("inventory")["result"]
    project = f"""version = 1
workspace = "assigned"
template = "{inv['template']}"
[[sources]]
collection = "analysis"
datasets = ["ADSL","ADAE"]
"""
    require(call("apply", base=inv["base"], epoch=inv["epoch"], project=project)["result"]["revision"] == 1)
    require(call("discover")["result"]["datasets"] == ["ADAE", "ADSL"])
    for op, fields in [("describe", {"dataset": "ADSL"}),
                       ("lookup", {"role": "safety_population_flag"}),
                       ("explain", {"dataset": "ADSL", "field": "TRT01A"})]:
        response = call(op, **fields)["result"]
        require((response["kind"] == "prose") == (session.condition == "prose"))
        text = response.get("text", json.dumps(response))
        if op == "explain":
            require(("Control" in text) == (session.condition != "metadata"))
    require(call("explain", dataset="ADSL", field="NOTE") == DENIED)
    require(call("explain", dataset="ADSL", field="ABSENT") == DENIED)
    result = call("validate", dataset="ADSL", equals={"column": "SAFFL", "value": "01"},
                  columns=["SAFFL", "TRT01A"])["result"]
    require(result["terminology"] == ("unverified" if session.condition == "metadata" else "declared"))
    require(not session.closed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("install", type=Path)
    parser.add_argument("--condition", choices=CONDITIONS)
    parser.add_argument("--reverse", action="store_true")
    parser.add_argument("--rehearse", action="store_true")
    parser.add_argument("--manifest", required=True, type=Path)
    args = parser.parse_args()
    require(args.rehearse != bool(args.condition))
    seed_test()
    install = args.install.resolve(strict=True)
    require(os.geteuid() != 0 and (install / "rowdalf").is_file() and (install / "SKILL.md").is_file())
    root = Path(pwd.getpwuid(os.geteuid()).pw_dir) / ".rowdalf"
    os.umask(0o077)
    root.mkdir(mode=0o700)  # Refuse an existing account, including symlinks.
    with args.manifest.open("x") as private:
        runs = [(c, r) for c in CONDITIONS for r in (False, True)] if args.rehearse else [(args.condition, args.reverse)]
        for i, (condition, reverse) in enumerate(runs):
            names = [f"pilot{i}a", f"pilot{i}b"]
            config = "".join(provision(root, name, bool(j) == reverse, condition != "metadata")
                             for j, name in enumerate(names))
            if condition=="metadata":
                # No conventions, planned definitions or semantic links in the baseline.
                for name in names:
                    assignment=root / "workspaces" / name / "assignment.toml"
                    raw=assignment.read_text().split("[planned.",1)[0]
                    assignment.write_text("\n".join(s for s in raw.splitlines() if not s.startswith("suggest ="))+"\n")
            (root / "config.toml").write_text(config)
            session = Session(install, root, names, condition)
            receipt = {"platform": platform.platform(), "condition": condition, "reverse": reverse,
                       "rehearsal": args.rehearse, "inputs": session.frozen,
                       "operations": sorted(OPS), "budget": BUDGET}
            print(json.dumps(receipt), file=private, flush=True)
            if args.rehearse:
                rehearse(session)
            else:
                for _ in range(BUDGET):
                    line = sys.stdin.buffer.readline(MAX + 1)
                    if not line:
                        break
                    answer = session.request(line)
                    print(json.dumps(answer), flush=True)
                    if session.closed:
                        break
            print(json.dumps({"calls": session.count, "closed": session.closed,
                              "elapsed": time.monotonic() - session.started}), file=private, flush=True)
        if args.rehearse:
            print("Six scripted pilot routes passed, including paired response and seeded failure checks.")


if __name__ == "__main__":
    main()
