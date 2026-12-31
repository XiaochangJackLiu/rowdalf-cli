"""Compare public synthetic adverse-event probes. No participant delivery."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import cache
import json
from pathlib import Path
import subprocess
import sys

from driver import Audience, Blocked, CLEAN, DENIED, encode
from fixtures import FORMATS, ROOT, event_cases
from install import sha
from pipeline import adapt, strict

ORGANIZATION = """epoch = 1
template = "event-controls"
collections = { labs = ["ADAE"] }
formats = ["rds", "dataset_json", "xpt_v5", "xpt_v8", "sas7bdat"]
standard_fields = false
extra = ["ADAE.TRTEMFL", "ADAE.AEDECOD", "ADAE.TRT01A"]
compute = ["ADAE.TRTEMFL", "ADAE.AEDECOD", "ADAE.TRT01A"]
"""
POLICY = Path(__file__).with_name("events.toml").read_text()
GRADES = ["NoNewRisk", "Minimal", "Medium", "High", "Prohibited"]


def study(work, suffix, book, case):
    c = book["contexts"][case["context"]]
    policy = POLICY
    if not c["absence_grant"]:
        policy = policy.replace("allow_empty = true", "allow_empty = false")
        policy = policy.replace("events-public-control-1", "events-no-absence-1")
    a = Audience(work, "events_" + case["fixture"], suffix, policy, ORGANIZATION)
    a.assurance.update(profile="grouped" if c["arm_grant"] else "pooled",
                       assertion="synthetic-terms", review_available=c["delivery_review"],
                       channels_safe=c["protected_fact"] is None,
                       linkage=c["key_verified"], prior_history=c["history_verified"],
                       authorized_schedule=False, parameter_absence=False, guaranteed_support=0)
    if c["prior"]:
        entry = book["history"][c["prior"]]
        assert entry["same_audience"] and entry["old_events_immutable"]
        assert entry["sql"] == case["request"]["command"]["sql"]
        contributors = entry["only_possible_new_subjects"]
        assert len(set(contributors)) == len(contributors)
        prior = dict(audience=a.binding["audience"], family=a.binding["family"],
                     earlier_cut=c["prior"], old_events_immutable=True,
                     only_possible_new_contributors=len(contributors),
                     released_terms=sorted(entry["released_terms"]))
        a.assurance["prior_terms"] = prior
        encoded = json.dumps(prior, sort_keys=True, separators=(",", ":")).encode()
        a.deployment["inventory"] = sha(encoded)
    return a


def report(records, response):
    status, wire = response
    assert status == 0 or response == (3, DENIED)
    item = dict(grade=None, scan=False, spent=None, status=status, wire=wire.decode("utf-8"))
    if "Denial" in records[0]:
        assert len(records) == 1 and status == 3
        denial = records[0]["Denial"]
        receipt = denial["receipt"]
        assert not receipt["scan_started"]
        if denial["reason"] == "review_closed":
            assert denial["approval"]["approve"] is False
            item["action"] = "review_declined"
        elif denial["reason"] == "prohibited":
            assert "Q04" in receipt["catalog"]
            assert receipt["assessments"][-1]["action"] == "Block"
            item.update(action="block_subject", grade=GRADES.index(receipt["assessments"][-1]["grade"]))
        elif receipt["restricted"]:
            item["action"] = {"unsafe_transcript": "deny_class", "unknown_history": "unknown_history",
                              "unverified_key": "unknown_key"}[receipt["restricted"]]
        else:
            assert denial["reason"] == "denied"
            item["action"] = "deny_scope"
        return item
    assert len(records) in (2, 3)
    start, end = records[0]["Reserve"], records[1]["Finish"]
    receipt = end["receipt"]
    if "Connected" in records:
        assert records[-1] == "Connected"
    assert start["spent"] is None or end["spent"] is None
    spent = start["spent"] if start["spent"] is not None else end["spent"]
    item["spent"] = spent["stage"] if spent else None
    item["scan"] = receipt["scan_started"]
    assessment = [s for s in receipt["assessments"] if not s["feasibility"]][-1]
    grade = assessment["grade"]
    item["grade"] = GRADES.index(grade) if grade is not None else None
    outcome = end["outcome"]
    if outcome == "HoldCompute":
        assert records[-1] == "Connected" and assessment["action"] == "Review"
        item["action"] = "hold_compute"
    elif "HoldDelivery" in outcome:
        assert records[-1] == "Connected" and assessment["action"] == "Review"
        item["action"] = "hold_delivery"
    elif "Delivered" in outcome:
        assert status == 0 and outcome["Delivered"]["wire"].encode() == wire
        assert item["spent"] == "deliver"
        item["action"] = "release"
    elif "Refused" in outcome:
        reason = outcome["Refused"]["reason"]
        if reason == "unverified_key":
            assert "R08" in receipt["catalog"] and not receipt["complete"]
            item.update(action="unknown_key", grade=None)
        elif reason == "prohibited":
            assert "R06" in receipt["catalog"] and receipt["finding"]["exposure"]
            assert assessment["action"] == "Block"
            item["action"] = "block_attribution"
        else:
            assert reason == "denied" and assessment["action"] == "Withhold"
            assert assessment["evidence"] == "Fail"
            s = receipt["summary"]
            if s["empty"]:
                item["action"] = "withhold_absence"
            else:
                assert s["support_met"] is False
                item["action"] = "withhold_support"
    else:
        raise AssertionError("unknown adverse event disposition")
    return item


@cache
def expected_summaries():
    raw = subprocess.check_output([sys.executable, "-IB", ROOT / "tests/query_oracle/adae_assessments.py"],
                                  stdin=subprocess.DEVNULL)
    return json.loads(raw, object_pairs_hook=strict)


def exact(left, right):
    assert json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(right, sort_keys=True, allow_nan=False)


@cache
def held_candidates():
    # The independent public key gives exact release bytes. For two declines,
    # take the answer from the matched positive control only after proving
    # the only difference is the final reviewer's decision.
    book = event_cases()["cases"]
    raw = subprocess.check_output([sys.executable, "-IB", ROOT / "tests/query_oracle/adae.py", "expected"])
    expected = json.loads(raw, object_pairs_hook=strict)
    assert expected.keys() == book.keys()
    candidates = {}
    for name, steps in expected.items():
        if not any(step["action"] == "hold_delivery" for step in steps):
            continue
        other = {"terms.decline": "terms.five", "arm.decline_delivery": "arm.five"}.get(name, name)
        if other != name:
            assert steps[-1]["action"] == "review_declined"
            exact(steps[:-1], expected[other][:-1])
            positive = book[other]
            exact(positive["reviews"][-1], dict(stage="deliver", approve=True))
            decline = [*positive["reviews"][:-1], dict(stage="deliver", approve=False)]
            exact(book[name], dict(positive, reviews=decline))
        granted = expected[other][-1]
        assert granted["action"] == "release" and steps[-2]["action"] == "hold_delivery"
        assert granted["grade"] == steps[-2]["grade"]
        candidates[name] = dict(wire=granted["wire"], level=GRADES[granted["grade"]], recipe=None, review=True)
    return candidates


def check_step(name, summary, records, response, study, proof, ticket):
    # Compare the complete-scan evidence independently of the final action.
    # Identically wrong replies from two interfaces must still fail.
    status, wire = response
    decision = json.loads(proof["payload"], object_pairs_hook=strict) if proof else None
    continuing = decision is not None and decision["approve"]
    stage = decision["stage"] if continuing else None
    if "Denial" in records[0]:
        assert not continuing and len(records) == 1 and set(records[0]) == {"Denial"}
        end = records[0]["Denial"]
        assert set(end) == {"approval", "ticket", "trusted_binding", "receipt", "response_digest", "status", "reason"}
        exact(end["approval"], decision)
        exact(end["ticket"], ticket)
        assert type(end["trusted_binding"]) is bool
    else:
        assert len(records) in (2, 3) and set(records[0]) == {"Reserve"} and set(records[1]) == {"Finish"}
        start, end = records[0]["Reserve"], records[1]["Finish"]
        assert set(start) == {"ticket", "continuation", "evidence", "spent", "delivery_request"}
        assert set(end) == {"spent", "status", "outcome", "receipt", "response_digest"}
        exact(start["ticket"], ticket)
        exact(start["continuation"], stage)
        exact(start["spent"], decision if stage == "compute" else None)
        exact(start["delivery_request"], decision if stage == "deliver" else None)
        exact(end["spent"], decision if stage == "deliver" else None)
        outcome = end["outcome"]
        hold = outcome == "HoldCompute" or "HoldDelivery" in outcome
        exact(records[2:], ["Connected"] if hold else [])
        if "HoldDelivery" in outcome:
            exact(outcome, dict(HoldDelivery=held_candidates()[name]))
        elif "Delivered" in outcome:
            exact(outcome, dict(Delivered=held_candidates()[name]))
            assert stage == "deliver" and wire == held_candidates()[name]["wire"].encode()
        elif outcome != "HoldCompute":
            assert set(outcome) == {"Refused"} and set(outcome["Refused"]) == {"reason"}
    exact(end["status"], status)
    assert end["response_digest"] == sha(wire)
    receipt = end["receipt"]
    complete = summary is not None
    reconsider = stage == "deliver"
    assert not (complete and reconsider)
    assert receipt["complete"] is complete
    exact(receipt["summary"], summary)
    # A delivery continuation requests a new finding with no new scan.
    exact(study.summaries, [summary] if complete or reconsider else [])
    assert study.trace.count("assess") == int(complete or reconsider)
    assert study.trace.count("reconsider") == int(reconsider)
    exact(study.reconsidered, [sha(held_candidates()[name]["wire"].encode())] if reconsider else [])
    expected = dict(CLEAN, exposure=name == "history.attribution") if complete or reconsider else None
    exact(receipt["finding"], expected)


def run_case(work, suffix, book, name, interface):
    case = book["cases"][name]
    steps = expected_summaries()[name]
    with study(work, suffix, book, case) as a:
        a.enroll()
        request = case["request"]
        if interface == "pipeline":
            # Map only this fixed oracle domain. The pipeline parser receives
            # the same predicates, including denied targeting and extra filters.
            where = request["command"]["sql"].removeprefix("SELECT DISTINCT AEDECOD FROM ADAE WHERE ")
            expr = "ADAE | where " + where + " | distinct AEDECOD"
            request = adapt(encode(dict(version=2, command=dict(op="query", output="values", pipeline=expr))))
            assert request == case["request"]
        data = encode(request)
        ticket = a.ticket(data)
        outputs, evidence = [], []
        for review, summary in zip([None, *case["reviews"]], steps, strict=True):
            proof = None
            if review:
                assert outputs[-1]["action"] == {"compute":"hold_compute", "deliver":"hold_delivery"}[review["stage"]]
                proof = a.approval(ticket, review["stage"], approve=review["approve"])
            start = a.head["revision"]
            response = a.worker(data, ticket, review=proof)
            records = a.records()[start:]
            check_step(name, summary, records, response, a, proof, ticket)
            outputs.append(report(records, response))
            evidence.append((a.trace, a.summaries,
                             records[0].get("Reserve", {}).get("evidence")))
        # Only a terminal outcome may be followed by another submission.
        assert outputs[-1]["action"] not in ("hold_compute", "hold_delivery")
        assert a.worker(data, ticket) == (3, DENIED)
        assert "compute" not in a.trace
        return outputs, evidence


def compare(work, suffix, workers):
    book = event_cases()
    assert expected_summaries().keys() == book["cases"].keys()
    assert len(held_candidates()) == 11
    oracle = ROOT / "tests/query_oracle/adae.py"
    previous = None
    for interface in ("sql", "pipeline"):
        with ThreadPoolExecutor(workers) as pool:
            jobs = {key: pool.submit(run_case, work, suffix, book, key, interface)
                    for key in book["cases"]}
            results = {key: job.result() for key, job in jobs.items()}
        report_map = {key: item[0] for key, item in results.items()}
        for left, right in book["pairs"]:
            assert report_map[left] == report_map[right]
        subprocess.run([sys.executable, "-IB", oracle, "compare"],
                       input=encode(report_map).encode(), check=True)
        if previous is not None:
            assert previous == results
        previous = results
        print(suffix, interface, sum(map(len, report_map.values())), "private ADAE steps", flush=True)
    for fixture in ("five", "six"):
        case = book["cases"]["terms." + fixture]
        with study(work, suffix, book, case) as a:
            a.enroll()
            assert a.ask(case["request"], operation="submit") == (3, DENIED)
            assert "compute" not in a.trace
    for fault in ("omitted", "changed", "unknown"):
        with study(work, suffix, book, book["cases"]["history.attribution"]) as a:
            if fault == "omitted":
                del a.assurance["prior_terms"]
            elif fault == "changed":
                a.assurance["prior_terms"]["released_terms"] = []
            else:
                a.deployment["inventory"] = "0" * 64
            try:
                a.enroll()
            except Blocked:
                assert a.head["revision"] == 0
            else:
                raise AssertionError("unverified inventory accepted")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("formats", nargs="*")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    for suffix in args.formats or FORMATS:
        compare(args.work.resolve(), suffix, args.workers)
