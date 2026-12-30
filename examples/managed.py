"""Provision the synthetic Phase 2 tutorial in a fresh, disposable account."""
import argparse
import json
import os
from pathlib import Path
import pwd
import shutil

FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "fixtures"

GRANTS = """
[limits]
bytes = 1048576
rows = 10000
keys = 10000
millis = 5000

[datasets.TA]
collection = "tabulation"
format = "xpt_v5"
fields = { ARMCD = "string", ARM = "string" }

[datasets.DM]
collection = "tabulation"
format = "sas7bdat"
fields = { ARMCD = "string" }

[datasets.ADAE]
collection = "analysis"
format = "rds"
fields = { USUBJID = "string", TRTEMFL = "string", AEDECOD = "string" }
compute = ["TRTEMFL", "AEDECOD"]
suggest = ["TRTEMFL", "AEDECOD"]
refresh = true

[datasets.ADSL]
collection = "analysis"
format = "dataset_json"
fields = { USUBJID = "string", SAFFL = "string", TRT01A = "string" }
compute = ["SAFFL", "TRT01A"]
suggest = ["SAFFL", "TRT01A", "USUBJID"]
refresh = true

[planned.ADLB]
source = "Lab specification"
version = "2"
fields = { PARAMCD = "string" }

[[links]]
source = "Analysis specification"
version = "4"
scope = "study"
from = "ADAE"
to = "ADSL"
keys = ["USUBJID"]
cardinality = "many_to_one"
"""

DEFINITIONS = """
[datasets.ADSL.domains.SAFFL]
id = "safety"
source = "Analysis specification"
version = "4"
terms = [{code="01", meaning="Included"}, {code="00", meaning="Excluded"}]

[datasets.ADSL.domains.TRT01A]
id = "actual-treatment"
source = "Treatment specification"
version = "2"
terms = [{code="Active", meaning="Study treatment"}, {code="Control", meaning="Comparator"}]

[datasets.ADSL.facts.TRT01A]
source = "Table shell"
version = "3"
scope = "period_1"
roles = ["actual_treatment_period_1"]
domain_version = "2"
order = ["Control", "Active"]
reference = "Control"

[datasets.ADAE.domains.TRTEMFL]
id = "emergent"
source = "Analysis specification"
version = "4"
terms = [{code="Y", meaning="Treatment-emergent"}, {code="N", meaning="Other"}]
"""


def sources(root, name, positive):
    ws = root / "workspaces" / name
    ws.mkdir(parents=True, exist_ok=False)
    analysis = ws / "collections" / "analysis"
    tabulation = ws / "collections" / "tabulation"
    analysis.mkdir(parents=True)
    tabulation.mkdir()
    shutil.copyfile(FIXTURES / "synthetic-sas/ta.v5.xpt", tabulation / "ta.xpt")
    shutil.copyfile(FIXTURES / "synthetic-sas/dm.sas7bdat", tabulation / "dm.sas7bdat")
    flag = "Y" if positive else "N"
    shutil.copyfile(FIXTURES / f"synthetic-rds/adae-{flag}.rds", analysis / "adae.rds")
    columns = [{"itemOID": "IT.ADSL." + field, "name": field, "label": label, "dataType": "string"}
               for field, label in [("USUBJID", "Identifier"), ("SAFFL", "Safety"),
                                    ("TRT01A", "Actual treatment"), ("NOTE", "PRIVATE_LABEL")]]
    data = {"datasetJSONVersion": "1.1.0", "datasetJSONCreationDateTime": "2026-12-21T00:00:00Z",
            "name": "ADSL", "itemGroupOID": "IG.ADSL", "label": "Subjects",
            "columns": columns, "records": 1,
            "rows": [["PRIVATE_ID", "01" if positive else "00",
                      "Active" if positive else "Control", "PRIVATE_TEXT"]]}
    (analysis / "adsl.json").write_text(json.dumps(data))
    return ws


def provision(root, name, positive=True, defined=True):
    ws = sources(root, name, positive)
    header = f'workspace = "{name}"\ntemplate = "clinical-v1"\nepoch = 1\n'
    (ws / "assignment.toml").write_text(header + GRANTS + (DEFINITIONS if defined else ""))
    return f"[workspaces.{name}]\nuid = {os.geteuid()}\nmanaged = true\n"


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
    config = provision(root, "assigned") + provision(root, "ongoing", False, False)
    (root / "config.toml").write_text(config)
    print("Synthetic workspaces assigned and ongoing are ready for inventory.")


if __name__ == "__main__":
    main()
