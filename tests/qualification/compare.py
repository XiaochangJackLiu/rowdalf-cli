"""Installed controls. Only public synthetic cases, never participant data."""
import argparse
import concurrent.futures
import collections
import contextlib
from functools import cache
import json
from pathlib import Path
import subprocess
import sys
import time

from driver import Audience, CLEAN, DENIED, encode
from fixtures import ROOT, FORMATS, oracle
from pipeline import adapt, strict

DISCOVERY = "ADLB | distinct PARAMCD, PARAM"
VISITS = "distinct AVISIT, AVISITN"
ORDER = " | order AVISITN, AVISIT"
CASES = {
    "default": DISCOVERY,
    "lower": "ADLB | distinct PARAMCD, PARAM",
    "tiebreak": "ADLB | where PARAMCD = 'ALT' | " + VISITS + " | order AVISITN",
    "contradiction": "ADLB | where PARAMCD = 'ALT' AND PARAMCD = 'AST' | " + VISITS + ORDER,
    "repeated": "ADLB | where PARAMCD = 'ALT' AND PARAMCD = 'ALT' | " + VISITS + ORDER,
    "partial": "ADLB | where PARAMCD = 'ALT' | distinct AVISIT",
    "wrong_order": "ADLB | where PARAMCD = 'ALT' | " + VISITS,
    "unfiltered": "ADLB | " + VISITS + ORDER,
    "subject": "ADLB | where USUBJID = 'S1' | distinct PARAMCD, PARAM",
    "extra_filter": "ADLB | where AVISITN = 2 | distinct PARAMCD, PARAM",
    "swapped": "ADLB | distinct PARAM, PARAMCD",
}


def pipeline(name):
    short = name.split(".", 1)[1]
    code = short.split(".")[-1]
    if short in CASES:
        expression = CASES[short]
    elif code == "discover":
        expression = DISCOVERY + " | order PARAMCD, PARAM"
    else:
        if short.startswith("fault.") or short == "interrupted":
            code = "ALT"
        assert code in ("ALT", "AST", "ZX")
        expression = f"ADLB | where PARAMCD = '{code}' | " + VISITS + ORDER
    return adapt(encode(dict(version=2, command=dict(op="query", output="values", pipeline=expression))))


def configure(study, context):
    update = {
        "protected_absence": dict(parameter_absence=False),
        "protected_support": dict(guaranteed_support=0),
        "sentinel": dict(profile="sentinel", assertion="protected-sentinel"),
        "possible_label_fault": dict(content=False),
        "possible_position_fault": dict(content=False),
        "possible_key_fault": dict(linkage=False),
        "history_unavailable": dict(prior_history=False),
        "no_support_assurance": dict(guaranteed_support=0),
        "assured_routine": {},
        "private_after_reservation": {},
    }
    study.assurance.update(update[context])


@cache
def pilot_facts():
    path = ROOT / "tests/query_oracle/pilot_assessments.py"
    data = subprocess.check_output([sys.executable, "-IB", path], stdin=subprocess.DEVNULL)
    facts = json.loads(data, object_pairs_hook=strict)
    assert len(facts) == 88 and facts.keys() == oracle("expected", "--suite", "pilot").keys()
    return facts


def check_facts(study, name, receipt, finding):
    def typed(value):
        return json.dumps(value, sort_keys=True, allow_nan=False)

    facts = pilot_facts()[name]
    complete = facts is not None
    assert receipt["complete"] is complete and study.trace.count("assess") == int(complete)
    assert typed(receipt["summary"]) == typed(facts)
    assert typed(study.summaries) == typed([facts] if complete else [])
    assert typed(receipt["finding"]) == typed(finding if complete else None)


def request(study, name, case, interface):
    raw = case["request"] if interface == "sql" else pipeline(name)
    fault = case["context"] == "private_after_reservation"
    opts = dict(interrupt=case.get("fault") == "interrupt_after_first_row",
                finding=dict(CLEAN, verified=False) if fault and case["fixture"] == "unverified_label" else CLEAN)
    index = study.head["revision"]
    start = time.monotonic_ns()
    status, wire = study.ask(raw, **opts)
    elapsed = (time.monotonic_ns() - start) / 1e6
    reply = json.loads(wire, object_pairs_hook=strict)
    records = study.records()[index:]
    assert study.head["revision"] == index + len(records)
    plan = None
    if "Denial" in records[0]:
        assert len(records) == 1 and "compute" not in study.trace
        receipt = records[0]["Denial"]["receipt"]
        assert not receipt["scan_started"] and not receipt["complete"]
        action = "deny_before_scan"
    else:
        assert len(records) == 2 and "Reserve" in records[0] and "compute" in study.trace
        plan = records[0]["Reserve"]["evidence"]
        receipt = records[1]["Finish"]["receipt"]
        assert receipt["scan_started"] and "R08" in receipt["catalog"]
        outcome = records[1]["Finish"]["outcome"]
        if "Delivered" in outcome:
            assert status == 0 and "assess" in study.trace and "handoff" in study.trace
            assert outcome["Delivered"]["wire"].encode() == wire
            action = "values"
        elif "Failed" in outcome:
            assert outcome["Failed"]["reason"] == "interrupted", (name, outcome["Failed"]["reason"])
            action = "scan_failed"
        else:
            assert "Refused" in outcome
            action = "withhold_after_scan_started"
    check_facts(study, name, receipt, opts["finding"])
    if action != "values":
        assert (status, wire) == (3, DENIED)
        reply = None
    return dict(action=action, reply=reply), (status, wire, plan, study.trace, receipt), elapsed


def expected_bytes(want):
    if want["action"] != "values":
        return 3, DENIED
    return 0, (json.dumps(want["reply"], sort_keys=True, ensure_ascii=False,
                          allow_nan=False, separators=(",", ":")) + "\n").encode()


def exact(pair, want):
    status, wire = pair
    message = json.loads(wire, object_pairs_hook=strict)
    assert message["version"] == 2 and (status, wire) == expected_bytes(want)


def group(work, suffix, items, expected):
    sample = items[0][1]
    with contextlib.ExitStack() as stack:
        streams = {}
        for interface in ("sql", "pipeline"):
            study = stack.enter_context(Audience(work, sample["fixture"], suffix))
            configure(study, sample["context"])
            study.enroll()
            streams[interface] = study
        for name, case in items:
            a, b = [request(streams[interface], name, case, interface) for interface in streams]
            assert a[:2] == b[:2], f"interface mismatch in {name}, {suffix}"
            exact(a[1][:2], expected[name])
            yield name, a[0], a[2], b[2]


def compare(work, formats, workers=3):
    pilot_facts()
    cases = oracle("requests")["cases"]
    jobs = collections.defaultdict(list)
    for name, case in cases.items():
        if name.startswith("pilot."):
            jobs[(case["fixture"],case["context"])].append((name,case))
    expected = oracle("expected","--suite","pilot")
    checker = ROOT / "tests/query_oracle/oracle.py"
    for suffix in formats:
        all_results = {}
        times = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            batches = [pool.submit(lambda x: list(group(work, suffix, x, expected)), items)
                       for items in jobs.values()]
            for batch in batches:
                for key, result, sql, pipe in batch.result():
                    assert key not in all_results
                    all_results[key] = result
                    times[key] = [round(sql, 3), round(pipe, 3)]
        assert len(all_results) == 88
        subprocess.run([sys.executable, "-IB", checker, "compare", "--suite", "pilot"],
                       input=encode(all_results).encode(), check=True)
        (work / f"timing-{suffix}.json").write_text(encode(times))
        print(suffix, "88 SQL and 88 pipeline requests, response and decision matched", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("formats", nargs="*")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    compare(args.work.resolve(), args.formats or FORMATS, args.workers)
