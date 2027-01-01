"""Common managed exercise profile and mirrored synthetic fixtures. No agent access."""
import json

from driver import Audience, DEFINITION, ORGANIZATION
from install import digest, sha

# This is a separate policy revision. A and B share it. C removes only the
# permission to deliver values. The reference route is identical for all three.
HANDLES = """
[query.scopes.handles]
dataset = "ADLB"
visible = ["PARAMCD", "PARAM", "AVISIT", "AVISITN"]
selectable = ["PARAMCD", "PARAM", "AVISIT", "AVISITN"]
filterable = ["PARAMCD", "PARAM", "AVISIT", "AVISITN"]
orderable = ["PARAMCD", "PARAM", "AVISIT", "AVISITN"]
input = "dataset-or-reference"
output = "reference"
distinct = false
compute = true
deliver = true
compute_floor = 1
delivery_floor = 1
compute_ceiling = 1
delivery_ceiling = 1
compute_review = false
delivery_review = false
"""
CODES = ("ALT", "AST")
RELEASED = """epoch=1
[defaults."ADLB.PARAMCD".domain]
id="laboratory"
source="Published synthetic specification"
version="2"
terms=[{code="ALT",meaning="Alanine"},{code="AST",meaning="Aspartate"}]
"""


def profile(condition, *, changed=False):
    if condition not in ("A", "B", "C"):
        raise ValueError("unrecognized exercise")
    rules = (DEFINITION.replace("adlb-synthetic-1", "adlb-exploration-1")
             .replace('permitted_shapes = ["discovery", "visits"]',
                      'permitted_shapes = ["discovery", "visits", "reference"]'))
    assert rules.count("deliver = true") == 1
    if condition == "C":
        rules = rules.replace("deliver = true", "deliver = false")
    if changed:
        # A separately isolated training audience. No participant or history
        # is migrated. Keep the family name so related cuts remain explicit.
        rules = (rules.replace('cut = "locked-input-1"', 'cut = "locked-input-2"')
                 .replace('audience = "isolated-lab"', 'audience = "changed-lab"')
                 .replace('principal = "synthetic-agent"', 'principal = "second-agent"'))
    return rules + HANDLES


def catalog(released):
    """Previously approved lesson metadata, independent of record values."""
    fields = [dict(name=v, data_type="integer" if v == "AVISITN" else "string")
              for v in ("PARAMCD", "PARAM", "AVISIT", "AVISITN")]
    if released:
        fields[0]["codelist"] = dict(
            source="Published synthetic specification", id="laboratory", version="2",
            terms=[dict(code="ALT", meaning="Alanine"), dict(code="AST", meaning="Aspartate")])
    return dict(discover=dict(kind="discovery", datasets=["ADLB"]),
                describe=dict(kind="description", fields=fields))


def catalog_digest(released):
    return sha(json.dumps(catalog(released), sort_keys=True, separators=(",", ":")).encode())


def provision(work, variant, condition, *, released=True, expires=None, comparison=None):
    central = ORGANIZATION + ('release=["ADLB.PARAMCD"]\n' if released else "")
    changed = variant in ("changed", "changed_twin")
    policy = comparison.assignment.policy() if comparison else profile(condition, changed=changed)
    study = Audience(work, variant, "json", policy, central, comparison=comparison)
    study.deployment["catalog_digest"] = catalog_digest(released)
    if released:
        clinical = study.root / "clinical.toml"
        clinical.write_text(RELEASED)
        study.deployment["clinical"] = digest(clinical)
    if expires is not None:
        study.deployment["expires"] = expires
    if comparison is not None:
        try:
            comparison.bind(study, variant)
        except BaseException:
            study.close()
            raise
    return study


def public_rows(work, variant):
    # Reference cells come from the generated fixture, never from a product
    # response, materialized result or candidate planner.
    manifest = json.loads((work / "manifest.json").read_bytes())
    member = variant + "/adlb.json"
    source = work / manifest["fixture_root"] / member
    assert digest(source) == manifest["inputs"][member] and source.stat().st_size <= 1 << 20
    dataset = json.loads(source.read_bytes())
    assert dataset["name"] == "ADLB" and dataset["records"] == len(dataset["rows"])
    assert [(v["name"], v["dataType"]) for v in dataset["columns"]] == [
        ("USUBJID", "string"), ("PARAMCD", "string"), ("PARAM", "string"),
        ("AVISIT", "string"), ("AVISITN", "integer"), ("AVAL", "double")]
    return dataset["rows"]
