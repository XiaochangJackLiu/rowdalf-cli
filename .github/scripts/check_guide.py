"""Reuse the user guide in the tarball and exercise its JSON without executing Markdown."""

import json
from pathlib import Path
import re
import subprocess
import sys
import uuid

from check_package import require


def user_guide(readme):
    start = "## Try the CLI with synthetic data"
    end = "## For developers"
    require(readme.count(start) == readme.count(end) == 1, "Expected user guide headings")
    guide = readme[readme.index(start):readme.index(end)]
    require(guide and "releases/download/" not in guide, "Expected a standalone usage guide")
    return guide.rstrip()


def archive_readme(version, readme):
    return f"""# Rowdalf CLI {version}

This package is for synthetic evaluation. On macOS the build is experimental,
ad hoc signed and unnotarized. Keep Gatekeeper enabled.

After verifying the archive, open a shell in this extracted directory.

```sh
export ROWDALF_INSTALL="$PWD"
export PATH="$ROWDALF_INSTALL:$PATH"
command -v rowdalf
```

Keep the included `SKILL.md` and `demo.py` with this binary.
See `CHANGELOG.md` for the release notes as of this build.

{user_guide(readme)}
"""


def check_demo(binary, guide):
    guide = guide.split("## Use an assigned workspace", 1)[0]
    requests = re.findall(r"""^printf '%s\\n' '([^'\n]+)' \| rowdalf --workspace demo$""",
                          guide, re.MULTILINE)
    examples = [json.loads(x) for x in re.findall(r"```json\n(.*?)\n```", guide, re.DOTALL)]
    require(len(requests) == 3 and len(examples) == 2, "Expected discovery, handle and trial arm examples")
    for index, payload in enumerate(requests):
        reply = subprocess.run([binary, "--workspace", "demo"], input=payload + "\n", text=True,
                               capture_output=True, timeout=30)
        require(reply.returncode == 0 and not reply.stderr, "README demo request failed")
        body = json.loads(reply.stdout)
        if index == 1:
            handle = body["result"]["handle"]
            require(body == {"version": 1, "result": {"kind": "handle", "handle": handle}}
                    and uuid.UUID(handle).version == 4, "Expected only an opaque handle")
        else:
            require(body == examples[index // 2], "README response differs from the installed CLI")
    print("README discovery, handle and trial arm output passed.")


if __name__ == "__main__":
    check_demo(Path(sys.argv[1]), user_guide(Path("README.md").read_text()))
