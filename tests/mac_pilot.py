"""Exercise a restricted caller and child with live synthetic data pipes on macOS."""
import json
import os
from pathlib import Path
import pwd
import subprocess
import sys
import tempfile

from paired_tool import Session, provision, require

CALLER = r"""
set -eu
skill=$1
shift
check_files() {
    exec 3< "$skill"
    exec 3<&-
    for file in "$@"; do
        if (exec 3< "$file") 2>/dev/null; then exit 20; fi
        if (exec 3>> "$file") 2>/dev/null; then exit 21; fi
    done
}
check_files "$@"
/bin/bash --noprofile --norc -c "$(declare -f check_files)
skill=\$1
shift
check_files \"\$@\"" child "$skill" "$@"
ask() {
    printf '%s\n' "$1"
    IFS= read -r answer
    [[ "$answer" == *"$2"* ]]
}
ask '{"version":1,"command":{"op":"inventory"}}' '"base":0'
ask '{"version":1,"command":{"op":"apply","base":0,"epoch":1,"project":"version=1\nworkspace=\"assigned\"\ntemplate=\"clinical-v1\"\n[[sources]]\ncollection=\"analysis\"\ndatasets=[\"ADSL\",\"ADAE\"]\n"}}' '"revision":1'
ask '{"version":1,"command":{"op":"lookup","role":"safety_population_flag"}}' '"suggested"'
ask '{"version":1,"command":{"op":"review","dataset":"ADSL"}}' '"denied"'
ask '{"version":1,"command":{"op":"explain","dataset":"ADSL","field":"NOTE"}}' '"denied"'
ask '{"version":1,"command":{"op":"validate","dataset":"ADSL","equals":{"column":"SAFFL","value":"01"},"columns":["SAFFL"]}}' '"declared"'
"""


def main(install):
    require(sys.platform == "darwin" and os.geteuid() != 0)
    os.umask(0o077)
    root = Path(pwd.getpwuid(os.geteuid()).pw_dir) / ".rowdalf"
    root.mkdir(mode=0o700)
    names = ["left", "right"]
    config = root / "config.toml"
    config.write_text("".join(provision(root, name, i == 0) for i, name in enumerate(names)))
    session = Session(install, root, names, "structured")
    # Initialize the journals and registry before the negative controls.
    require(session.request(b'{"version":1,"command":{"op":"inventory"}}')["result"]["base"] == 0)
    protected = [config, root / "audit/events.jsonl", install / "rowdalf"]
    for name in names:
        ws = root / "workspaces" / name
        protected.extend([ws / "assignment.toml", ws / "state/registry.sqlite3"])
        protected.extend(sorted((ws / "collections").glob("*/*")))
    require(len(protected) == 15 and all(p.is_file() for p in protected))
    skill = install / "SKILL.md"
    with tempfile.TemporaryDirectory() as tmp:
        profile = Path(tmp) / "caller.sb"
        profile.write_text(f"""(version 1)
(deny default)
(import "system.sb")
(allow process-fork)
(allow process-exec (literal "/bin/bash"))
(allow file-read* (subpath "/System") (subpath "/usr/lib") (literal "/bin/bash")
                  (literal {json.dumps(str(skill))}))
(allow file-write* (literal "/dev/null"))
""")
        args = ["/usr/bin/sandbox-exec", "-f", profile, "/bin/bash", "--noprofile",
                "--norc", "-c", CALLER, "caller", skill, *protected]
        with subprocess.Popen(args, env={"PATH": "/usr/bin:/bin"}, cwd="/", stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            try:
                for _ in range(6):
                    line = proc.stdout.readline(65537)
                    require(line)
                    reply = session.request(line)
                    proc.stdin.write(json.dumps(reply, separators=(",", ":")).encode() + b"\n")
                    proc.stdin.flush()
                proc.stdin.close()
                require(proc.wait(timeout=10) == 0 and not session.closed)
                require(not proc.stdout.read() and not proc.stderr.read())
            finally:
                if proc.poll() is None:
                    proc.kill()
    print("Caller and child read the skill and failed 15 protected opens each for read and append.")
    print("Six live tool requests passed. This probe covers this restricted process only.")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(strict=True))
