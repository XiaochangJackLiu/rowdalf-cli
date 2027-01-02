"""Private installed role and reference controls, outside the scored ADLB task."""
import argparse
import json
from pathlib import Path
import uuid

from compare import expected_bytes
from driver import Audience, DEFINITION, DENIED, ORGANIZATION, encode
from exploration import catalog
from fixtures import FORMATS, oracle
from install import sha
from pipeline import adapt, strict

BASE = (DEFINITION.replace("adlb-synthetic-1", "flag-rehearsal")
        .replace('permitted_shapes = ["discovery", "visits"]',
                 'permitted_shapes = ["discovery", "visits", "reference"]'))
CENTRAL = ORGANIZATION.replace('"ADLB.AVISITN"]', '"ADLB.AVISITN", "ADLB.ANL03FL"]')
RULE = """
[[query.rules]]
datasets = ["ADLB"]
variables = ["ANL[0-9][0-9]FL"]
type = "string"
profile = "descriptor"
"""
AUTO = """
[[query.activate]]
datasets = ["ADLB"]
variables = ["ANL[0-9][0-9]FL"]
type = "string"
role = "analysis-flag"
"""
PRIVATE = 'domain = { allowed = ["Y", "N"], allow_missing = true }\n'
SCOPES = """
[query.scopes.flags]
dataset = "ADLB"
visible = ["PARAMCD", "AVISITN", "ANL03FL"]
selectable = ["PARAMCD", "AVISITN"]
filterable = ["ANL03FL", "AVISITN"]
orderable = ["PARAMCD", "AVISITN"]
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

[query.scopes.schedule]
dataset = "ADLB"
visible = ["PARAMCD", "AVISIT", "AVISITN"]
selectable = ["AVISIT", "AVISITN"]
filterable = ["PARAMCD"]
orderable = ["AVISIT", "AVISITN"]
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
FLAG = ("SELECT PARAMCD, AVISITN FROM ADLB WHERE ANL03FL = 'Y'",
        "ADLB | where ANL03FL = 'Y' | select PARAMCD, AVISITN")
CHILD = ("SELECT PARAMCD FROM RESULT_REF WHERE AVISITN = 2",
         "RESULT_REF | where AVISITN = 2 | select PARAMCD")
SCHEDULE = ("SELECT AVISIT, AVISITN FROM ADLB WHERE PARAMCD = 'ALT'",
            "ADLB | where PARAMCD = 'ALT' | select AVISIT, AVISITN")
INVALID = ("SELECT PARAMCD FROM ADLB WHERE ANL03FL = 3",
           "ADLB | where ANL03FL = 3 | select PARAMCD")
DISCOVER = ("SELECT DISTINCT PARAMCD, PARAM FROM ADLB",
            "ADLB | distinct PARAMCD, PARAM")
DENIAL = (3, DENIED)
TYPE = (2, b'{"error":"expected_text","version":2}\n')
VALID = (0, b'{"result":{"compute":"permitted","kind":"validation","structure":"valid",'
            b'"terminology":["unverified"]},"version":2}\n')


def request(interface, pair, op="query", token=None, mode="reference"):
    command = dict(op=op, output=mode)
    if token is not None:
        command["result_ref"] = token
    if interface == "sql":
        command["sql"] = pair[0]
        return dict(version=2, command=command)
    command["pipeline"] = pair[1]
    translated = adapt(encode(dict(version=2, command=command)))
    assert translated["command"]["sql"] == pair[0]
    return translated


def study(work, fmt, variant, case):
    config = BASE + RULE + AUTO + SCOPES
    if case == "private":
        config = BASE + RULE + AUTO + PRIVATE + SCOPES
    if case == "conflict":
        config += AUTO.replace("analysis-flag", "conflicting-flag")
    if case == "narrower":
        config = config.replace("[query.source.routine]",
                                '[query.source.routine]\ndeny_filterable = ["ANL03FL"]')
    a = Audience(work, "flag_" + variant, fmt, config, CENTRAL)
    if case != "missing":
        a.assurance["declarations"]["ANL03FL"] = "analysis-flag"
    return a


class Transcript:
    def __init__(self, a, interface):
        self.a = a
        self.interface = interface
        self.refs = []
        self.results = []

    def query(self, pair, expected, *, token=None, op="query", mode="reference", supplied=None,
              inherited=("ANL03FL", "Y")):
        data = request(self.interface, pair, op, token, mode)
        if supplied:
            data["command"].update(supplied)
        index = self.a.head["revision"]
        status, wire = self.a.ask(data)
        records = self.a.records()[index:]
        if status:
            assert expected == (status, wire) and len(records) == 1
            receipt = records[0]["Denial"]["receipt"]
            assert not receipt["scan_started"] and not receipt["complete"]
            self.results.append((status, wire))
            return None
        assert len(records) == 2
        reservation = records[0]["Reserve"]
        receipt = records[1]["Finish"]["receipt"]
        assert receipt["scan_started"] == (op == "query")
        release = records[1]["Finish"]["outcome"]["Delivered"]
        assert release["wire"].encode() == wire
        if expected != "reference":
            assert expected == (status, wire) and release["recipe"] is None
            self.results.append((status, wire))
            return None
        raw = json.loads(wire, object_pairs_hook=strict)
        ref = raw["result"]["result_ref"]
        assert str(uuid.UUID(ref)) == ref and uuid.UUID(ref).version == 4 and ref not in self.refs
        assert wire == (encode({"result": {"kind": "reference", "result_ref": ref}, "version": 2}) + "\n").encode()
        recipe = release["recipe"]
        assert recipe["version"] == 4 and recipe["key"] == sha(ref.encode())
        assert recipe["expires"] == self.a.deployment["expires"] and recipe["source"] == "ADLB"
        assert recipe["parent"] == (sha(token.encode()) if token else None)
        assert recipe["step"] == reservation["evidence"]["request"]["step"]
        if token:
            assert token in self.refs
            lineage = reservation["evidence"]["lineage"]
            assert lineage["keys"][-1] == sha(token.encode())
            assert lineage["steps"][0]["predicates"][0]["column"] == inherited[0]
            assert lineage["steps"][0]["predicates"][0]["value"] == inherited[1]
        self.refs.append(ref)
        self.results.append((status, wire.replace(ref.encode(), f"ref{len(self.refs)}".encode()),
                             recipe["step"], self.refs.index(token) if token else None))
        return ref


def flag_catalog(fmt):
    # An independent metadata grant covers the name and storage type of
    # the flag. It cannot reveal the private pass/fail result or confer a role.
    metadata = catalog(False)
    fields = metadata["describe"]["fields"]
    if fmt == "rds":
        fields[0]["data_type"] = "factor"
    if fmt in ("sas7bdat", "v5.xpt", "v8.xpt"):
        fields[-1]["data_type"] = "number"
    fields.append(dict(name="ANL03FL", data_type="string"))
    return metadata


def scenario(work, fmt, variant, case, interface, prior=None):
    with study(work, fmt, variant, case) as a:
        if case == "private":
            # Enrollment computes both real managed projections and refuses
            # if either differs from these independently approved bytes.
            metadata = flag_catalog(fmt)
            a.deployment["catalog_digest"] = sha(json.dumps(
                metadata, sort_keys=True, separators=(",", ":")).encode())
        a.enroll()
        activation = a.records()[0]["Enroll"]["activation"]
        active = case in ("schema", "narrower") and variant == "eligible"
        assert ("ANL03FL" in activation["roles"]) == active
        if case == "private":
            assert activation["private_domains"] == {"ANL03FL": variant in ("eligible", "missing")}
        else:
            assert not activation["private_domains"]
        test = Transcript(a, interface)
        if case == "private":
            assert prior
            for op in ("validate", "query"):
                test.query(CHILD, DENIAL, token=prior, op=op)
            # Issue an unrelated handle before asking about the flag.
            stable = test.query(SCHEDULE, "reference")
        allow = active and case != "narrower"
        test.query(FLAG, VALID if allow else DENIAL, op="validate")
        test.query(INVALID, TYPE if allow else DENIAL)
        test.query(("SELECT ANL03FL FROM ADLB", "ADLB | select ANL03FL"), DENIAL)
        test.query(FLAG, DENIAL, mode="values")
        test.query(FLAG, (2, b'{"error":"invalid_request","version":2}\n'),
                   supplied={"roles": {"ANL03FL": "analysis-flag"}})
        parent = test.query(FLAG, "reference" if allow else DENIAL)
        if parent:
            a.connect()
            child = test.query(CHILD, "reference", token=parent)
            test.query(CHILD, "reference", token=parent)
            test.query(CHILD, DENIAL, token=child)  # AVISITN was projected away.
            test.query(("SELECT AVISITN FROM RESULT_REF WHERE PARAMCD = 'ALT'",
                        "RESULT_REF | where PARAMCD = 'ALT' | select AVISITN"), DENIAL, token=parent)
            test.query(("SELECT PARAMCD FROM RESULT_REF WHERE USUBJID = 'invented'",
                        "RESULT_REF | where USUBJID = 'invented' | select PARAMCD"), DENIAL, token=parent)
        test.query(CHILD, DENIAL, token="foreign-v1-reference")
        test.query(("SELECT PARAMCD FROM ADLB ORDER BY USUBJID",
                    "ADLB | select PARAMCD | order USUBJID"),
                   (2, b'{"error":"unsupported_operation","version":2}\n'))
        test.query(("SELECT PARAMCD, USUBJID FROM ADLB ORDER BY USUBJID",
                    "ADLB | select PARAMCD, USUBJID | order USUBJID"), DENIAL)
        test.query(("SELECT AVISIT FROM ADLB WHERE ANL03FL = 'Y'",
                    "ADLB | where ANL03FL = 'Y' | select AVISIT"), DENIAL)
        # Unrelated grants survive denial of the new field.
        test.query(SCHEDULE, "reference")
        test.query(DISCOVER, expected_bytes(KEY["pilot.routine.discover"]), mode="values")
        if case == "private":
            a.connect()
            for op in ("validate", "query"):
                test.query(("SELECT AVISIT FROM RESULT_REF WHERE ANL03FL = 'Y'",
                            "RESULT_REF | where ANL03FL = 'Y' | select AVISIT"),
                           DENIAL, token=stable, op=op)
            test.query(("SELECT AVISIT FROM RESULT_REF", "RESULT_REF | select AVISIT"),
                       "reference", token=stable, inherited=("PARAMCD", "ALT"))
        if parent:
            path = a.root / "clinical.toml"
            path.write_text('epoch=1\ndeny_compute=["ADLB.ANL03FL"]\n')
            test.query(CHILD, DENIAL, token=parent)
            assert a.suspended.exists()
        return test.results, parent


KEY = oracle("expected", "--suite", "pilot")


def run(work, fmt):
    scenarios = [("eligible", "schema"), ("wrong_type", "schema"),
                 ("eligible", "missing"), ("eligible", "conflict"), ("eligible", "narrower")]
    scenarios += [(name, "private") for name in ("eligible", "nonconforming", "missing", "all_missing")]
    protected = None
    prior = {}
    total = 0
    for variant, case in scenarios:
        pair = {}
        for interface in ("sql", "pipeline"):
            pair[interface], parent = scenario(work, fmt, variant, case, interface, prior.get(interface))
            if parent:
                prior[interface] = parent
        sql, pipeline = pair["sql"], pair["pipeline"]
        assert sql == pipeline
        total += 2 * len(sql)
        if case == "private":
            if protected is None:
                protected = sql
            assert protected == sql
    print(fmt, len(scenarios), "activation cases,", total, "requests and paired references,"
          " 8 protected discovery and description comparisons", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("formats", nargs="*")
    args = parser.parse_args()
    for suffix in args.formats or FORMATS:
        run(args.work.resolve(), suffix)
