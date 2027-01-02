"""Synthetic account-wide policy and study exceptions for a disposable account."""
import argparse
import os
from pathlib import Path
import pwd

from managed import sources

POLICY = """
template = "central-clinical"
standard_fields = true
formats = ["rds", "dataset_json", "sas7bdat", "xpt_v5", "xpt_v8"]
refresh = true
hide = ["ADAE.AESEQ"]
compute = ["ADSL.SAFFL", "ADSL.TRT01A", "ADAE.TRTEMFL", "ADAE.AEDECOD"]
release = ["ADSL.SAFFL", "ADSL.TRT01A", "ADAE.TRTEMFL", "ADAE.AEDECOD"]
overridable = ["ADSL.SAFFL", "ADSL.TRT01A", "ADAE.TRTEMFL"]

[collections]
analysis = ["ADSL", "ADAE"]
tabulation = ["DM", "TA"]

[limits]
bytes = 1048576
rows = 10000
keys = 10000
millis = 5000
"""

CLINICAL = """
[defaults."ADSL.SAFFL".convention]
role = "safety_population_flag"
source = "Clinical naming guide"
version = "2"

[defaults."ADSL.SAFFL".domain]
id = "safety"
source = "Analysis specification"
version = "4"
terms = [{code="01", meaning="Included"}, {code="00", meaning="Excluded"}]

[defaults."ADSL.TRT01A".domain]
id = "actual-treatment"
source = "Treatment specification"
version = "2"
terms = [{code="Active", meaning="Study treatment"}, {code="Control", meaning="Comparator"}]

[defaults."ADSL.TRT01A".declaration]
source = "Table shell"
version = "3"
scope = "period_1"
roles = ["actual_treatment_period_1"]
domain_version = "2"
order = ["Control", "Active"]
reference = "Control"

[defaults."ADAE.TRTEMFL".domain]
id = "emergent"
source = "Analysis specification"
version = "4"
terms = [{code="Y", meaning="Treatment-emergent"}, {code="N", meaning="Other"}]
"""

EXCEPTION = """
[studies.ongoing]
deny_compute = ["ADAE.TRTEMFL"]
[studies.ongoing.overrides]
"ADSL.SAFFL" = {}
"ADSL.TRT01A" = {}
"ADAE.TRTEMFL" = {}
"""


def provision_pair(root, names, *, epoch=1, reverse=False, metadata=False, exception=False):
    config = "organization = true\n"
    for index, name in enumerate(names):
        sources(root, name, bool(index) == reverse)
        config += f"[workspaces.{name}]\nuid = {os.geteuid()}\n"
    policy = POLICY
    if metadata:
        policy = "\n".join(line for line in policy.splitlines()
                           if not line.startswith(("release =", "overridable =")))
    clinical = "" if metadata else CLINICAL
    if exception:
        clinical += EXCEPTION
    header = f"epoch = {epoch}\n"
    (root / "organization.toml").write_text(header + policy)
    (root / "clinical.toml").write_text(header + clinical)
    (root / "config.toml").write_text(config)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create", action="store_true", required=True)
    parser.parse_args()
    if os.geteuid() == 0:
        raise SystemExit("Use an ordinary account")
    root = Path(pwd.getpwuid(os.geteuid()).pw_dir) / ".rowdalf"
    os.umask(0o077)
    try:
        root.mkdir(mode=0o700)
    except FileExistsError:
        raise SystemExit("Refusing to change an existing ~/.rowdalf. Use a fresh account.")
    provision_pair(root, ["assigned", "ongoing"], exception=True)
    print("Synthetic workspaces assigned and ongoing share a central policy.")


if __name__ == "__main__":
    main()
