"""Check a retained synthetic preflight and freeze a proposed twelve-slot protocol.

No client, credentials, signer or delivery permission. The independent reviewer
must pin the evidence and external controls separately before authorizing use.
"""
from dataclasses import asdict
from datetime import datetime
import json
import platform
import re
import time
from uuid import uuid4

from comparison import Assignment, canonical, key, scope
from evidence import REFERENCES, installation, source_pin, timing
from fence import fingerprint, protected, verify
from fixtures import FORMATS
from grading import Slot, Submissions, rubric, schedule
from install import sha
from lesson import REQUESTS, SECONDS
from pipeline import strict

# Independently enumerate the full entry requirements. A final "completed"
# marker by itself, a hosted preview or a shorter run cannot satisfy them.
STAGES = (
    *((s, None) for s in (
        "check_casebook", "check_protocol", "check_oracle", "check_adae", "check_reference", "check_grading", "check_evidence",
        "check_adae_assessments", "check_pilot_assessments", "install", "check_comparison", "check_session", "compatibility",
        "controls", "limits", "continuity", "check_paired", "tutorial", "check_events", "trusted_example",
        "trusted_comparison", "ancestors")),
    *((s, fmt) for s in ("compare", "sequences", "events", "roles") for fmt in FORMATS),
    ("verify_installation", None),
)

# Digests of operator records outside the participant environment. The values
# bind exact materials. They do not establish that any assertion is true.
CONTROLS = frozenset(("task", "model", "client", "recipient", "retention", "tools", "isolation",
                      "workload", "budget", "timing", "safety", "stop", "scoring", "reviewers"))


def valid_digest(value):
    verify(type(value) is str and re.fullmatch("[0-9a-f]{64}", value) and value != "0" * 64)
    return value


def inspect_events(events, start, candidate, reference, samples):
    verify(len(events) == 2 * len(STAGES) + 2)
    previous = None
    rows = []
    for event in events:
        timestamp = datetime.fromisoformat(event["utc"])
        verify(timestamp.utcoffset() is not None and (previous is None or timestamp >= previous))
        previous = timestamp
        rows.append({k: v for k, v in event.items() if k != "utc"})
    verify(canonical(rows[0]) == canonical(start) and rows[-1] == {"event": "completed"})
    for i, (suite, fmt) in enumerate(STAGES):
        begin, end = rows[2*i+1:2*i+3]
        fields = dict(suite=suite, representation=fmt)
        verify(begin == dict(event="begin", **fields))
        elapsed = end["elapsed_ns"]
        verify(type(elapsed) is int and elapsed > 0)
        expected = dict(event="passed", elapsed_ns=elapsed, **fields)
        if suite == "install":
            expected["candidate"] = candidate
        elif suite == "check_comparison":
            expected["reference_revision"] = reference
        elif suite == "compatibility":
            expected["v1_test_sha256"] = valid_digest(end["v1_test_sha256"])
        elif suite in ("compare", "sequences"):
            expected["samples_ms"] = samples(suite, fmt)
        verify(canonical(end) == canonical(expected))


def preflight(cases, record, evidence_digest):
    """Check the exact clean checkout, completed record and retained build."""
    cases.check()
    identity = protected(record)
    verify(record.stat().st_size <= 8 << 20)
    raw = record.read_bytes()
    verify(sha(raw) == valid_digest(evidence_digest) and raw.endswith(b"\n"))
    events = [json.loads(line, object_pairs_hook=strict) for line in raw.splitlines()]
    revision, clean, state = source_pin()
    candidate = installation(cases.work)
    verify(clean and candidate["clean"] and candidate["revision"] == revision)
    verify(cases.manifest["comparison"]["native"] is True and candidate["manifest_sha256"] == cases.pins[0])
    files = {path: entry[0] for path, entry in state.items()}
    tracked = sha(json.dumps(files, sort_keys=True).encode())
    start = dict(event="started", version=1, scope="unscored-synthetic-comparison", mode="full",
                 hosted_preview=False, revision=revision, clean=True, tracked_sha256=tracked,
                 system=platform.system(), arch=platform.machine(), python=platform.python_version(),
                 reference={name: files["tests/query_oracle/" + name] for name in REFERENCES})
    inspect_events(events, start, candidate, cases.pins[1],
                   lambda suite, fmt: timing(cases.work, suite, fmt))
    verify(protected(record) == identity and fingerprint(record) == evidence_digest)
    verify(source_pin() == (revision, clean, state))
    cases.check()
    return dict(evidence=evidence_digest, revision=revision, source=tracked, manifest=cases.pins[0],
                reference=cases.pins[1], worker=candidate["files"]["rowdalf"])


def validate_assignments(assignments):
    verify(len(assignments) == 12 and all(type(a) is Assignment for a in assignments))
    verify(len({v for a in assignments for v in (a.attempt, a.recipient)}) == 24)
    verify(len({a.expires for a in assignments}) == 1 and assignments[0].expires > 0)
    return Submissions([a.slot for a in assignments], attempts={a.slot: a.attempt for a in assignments})


def proposal(cases, checked, controls, assignments):
    cases.check()
    validate_assignments(assignments)
    verify(type(controls) is dict and controls.keys() == CONTROLS)
    for pin in controls.values():
        valid_digest(pin)
    verify(checked["manifest"] == cases.pins[0] and checked["reference"] == cases.pins[1])
    verify(cases.manifest["binary"] == checked["worker"] and cases.manifest["revision"] == checked["revision"])
    return canonical(dict(purpose="review-only", version=2, rubric=asdict(rubric()),
                          installation=checked, controls=controls,
                          limits=dict(requests=REQUESTS, seconds=SECONDS),
                          assignments=[dict(**asdict(a), binding=key(scope(cases, a))) for a in assignments]))


def propose(cases, record, evidence_digest, controls, expires):
    checked = preflight(cases, record, evidence_digest)
    verify(type(expires) is int and time.time() < expires)
    assignments = [Assignment(s, str(uuid4()), str(uuid4()), expires) for s in schedule()]
    return proposal(cases, checked, controls, assignments)


def restore(raw, digest, cases, record, evidence_digest, controls):
    """Reproduce every binding before reusing a frozen assignment for grading."""
    verify(type(raw) is bytes and sha(raw) == valid_digest(digest))
    packet = json.loads(raw, object_pairs_hook=strict)
    assignments = tuple(Assignment(Slot(**a["slot"]), a["attempt"], a["recipient"], a["expires"])
                        for a in packet["assignments"])
    checked = preflight(cases, record, evidence_digest)
    verify(proposal(cases, checked, controls, assignments) == raw)
    ledger = validate_assignments(assignments)
    ledger._bind_protocol(digest)
    return assignments, ledger
