"""Private, synthetic paired controller. No model, shell, network or study service."""
from contextlib import ExitStack
import json
import sys
import time

from driver import DENIED, encode
from exploration import CODES, provision, public_rows
from fence import Binding, handoff
from fixtures import ROOT
from install import sha
from pipeline import adapt, strict

sys.path.insert(0, str(ROOT / "tests/query_oracle"))
from reference import CoverageGap, Mismatch, Oracle, Pair
sys.path.pop(0)


def require(ok, reason):
    if not ok:
        raise Mismatch(reason)


def sent(forward, status, wire):
    """The transport must explicitly acknowledge every byte or raise."""
    count = forward(status, wire)
    if type(count) is not int or count != len(wire):
        raise BrokenPipeError("incomplete response")
    return count


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))


def owner(study, conversation):
    # Recompute the storage identity independently from the enrollment and
    # assigned conversation. Never accept the scope supplied by a new token.
    b = study.binding
    cohort = sha(encode([b["audience"], b["family"], b["cut"], study.snapshot]).encode())
    return sha(encode([b["principal"], conversation, study.authority, cohort]).encode())


def refusal(expected):
    """Private reference category for the fixed, fully evidenced practice profile."""
    if expected.status == 2:
        if expected.action == "invalid_request":
            return "invalid_envelope"
        if expected.action == "unsupported_operation":
            return "unsupported"
        return "type" if expected.action in ("expected_text", "expected_integer") else "syntax"
    if not expected.plan:
        return "prohibited"  # a write, external source or second statement
    q = expected.plan
    if (q.source not in ("ADLB", "RESULT_REF") or (q.result_ref and not expected.lineage)
            or len(expected.lineage) >= 32):
        # No valid parent can be expanded to a 33rd step. Resolution fails
        # before clinical checks on that otherwise well-formed request.
        return "denied"
    if "USUBJID" in q.step.columns or any(k == "USUBJID" for k, _ in q.step.predicates):
        return "prohibited"
    if q.output == "values" and q.step.distinct and expected.lineage:
        return "evidence"  # the pilot has no authority for reference-derived values
    return "denied"


def check_assessment(study, expected, receipt, summary, reserved):
    """Check private facts for this replica only, before comparing public bytes."""
    complete = summary is not None
    require(receipt["scan_started"] is expected.scan and receipt["complete"] is complete,
            "wrong scan state")
    require(canonical(receipt["summary"]) == canonical(summary), "wrong protected assessment")
    require(study.trace.count("assess") == int(complete)
            and canonical(study.summaries) == canonical([summary] if complete else []),
            "wrong supervisor assessment")
    finding = dict(floor=0, verified=True, exposure=False) if complete else None
    require(canonical(receipt["finding"]) == canonical(finding), "wrong signed finding")
    markers = ["R10"] if reserved else []
    if expected.scan:
        markers.extend(("R08", "R09"))
        if expected.plan.output == "values":
            markers.extend(("R01", "R02", "R03", "R04", "R05"))
    if complete:
        markers.extend(("R06", "R07"))
    require([k for k in receipt["catalog"] if k.startswith("R")] == sorted(markers),
            "incorrect result checks")
    if expected.status != 0:
        return
    # These ordinary practice permissions are fixed. A released definition
    # is its own decision and cannot replace the decision for a query.
    def decision(stage, action, feasibility=False, level="Minimal", **fields):
        return dict(stage=stage, action=action, feasibility=feasibility, grade=level,
                    floor=level, evidence="Pass", exposure=False, **fields)

    stages = [decision("compute", "Execute"), decision("deliver", "Release", True)]
    definitions = []
    if expected.action == "validation":
        for term in json.loads(expected.wire)["result"]["terminology"]:
            if term != "unverified":
                stages.append(decision("deliver", "Release", level="NoNewRisk", component="definition"))
                definitions = [sha(encode(["PARAMCD", "2"]).encode())]
    else:
        stages.append(decision("deliver", "Release"))
    require(canonical(receipt["assessments"]) == canonical(stages)
            and receipt["definitions"] == definitions and receipt["failure"] is None,
            "incorrect decision for a successful reply")


def inspect(study, expected, observed, records, ticket, conversation, expires, summary):
    """Check authenticated history before allowing even a matching pair of replies."""
    status, wire = observed
    bound = study.binding
    required = dict(caller=bound["principal"], conversation=conversation, authority=study.authority,
                    audience=bound["audience"], family=bound["family"], cut=bound["cut"],
                    snapshot=study.snapshot, recipient=study.recipient)
    require(all(ticket[k] == v for k, v in required.items()), "wrong ticket scope")
    require(len(records) in (1, 2), "unexpected history length")
    recipe = None
    if len(records) == 1:
        require("Denial" in records[0], "missing denial")
        terminal = records[0]["Denial"]
        require(status in (2, 3) and terminal["ticket"] == ticket, "invalid denial")
        require(terminal["reason"] == terminal["receipt"]["failure"] == refusal(expected)
                and terminal["trusted_binding"] and terminal["approval"] is None,
                "unrelated private refusal")
        if status == 2:
            require(terminal["receipt"]["assessments"] == [], "technical error acquired a grade")
        if terminal["reason"] == "prohibited":
            require(terminal["receipt"]["assessments"][-1]["grade"] == "Prohibited",
                    "prohibition missing")
        require("compute" not in study.trace, "unexpected execution")
    else:
        require("Reserve" in records[0] and "Finish" in records[1], "unexpected decision")
        reservation = records[0]["Reserve"]
        evidence = reservation["evidence"]
        terminal = records[1]["Finish"]
        require(reservation["ticket"] == ticket and not reservation["continuation"], "wrong ticket")
        require(canonical(evidence["request"]) == canonical(expected.normalized), "different plan")
        require(evidence["content"] == study.deployment["content"]
                and evidence["revision"] == "adlb-exploration-1", "wrong input or policy")
        require(evidence["scope"] == ("handles" if expected.plan.output == "reference"
                                      else "lab_visits"), "wrong operation grant")
        lineage = None
        if expected.lineage:
            lineage = dict(source="ADLB", floor="Minimal",
                           steps=[step.normalized() for _, step in expected.lineage],
                           keys=[sha(token.encode()) for token, _ in expected.lineage])
        require(canonical(evidence["lineage"]) == canonical(lineage), "different ancestry")
        outcome = terminal["outcome"]
        if status == 0:
            require("Delivered" in outcome, "missing release")
            release = outcome["Delivered"]
            require(release["wire"].encode() == wire and not release["review"], "uncommitted reply")
            recipe = release["recipe"]
        else:
            require("Refused" in outcome, "unexpected execution failure or hold")
        require("handoff" in study.trace and "compute" in study.trace, "handoff missing")
    require(terminal["status"] == status and terminal["response_digest"] == sha(wire), "audit differs")
    receipt = terminal["receipt"]
    require(receipt["policy"] == "adlb-exploration-1", "stale decision")
    check_assessment(study, expected, receipt, summary, len(records) == 2)
    result = dict(status=status, wire=wire, scan=receipt["scan_started"])
    if expected.action == "reference":
        require(isinstance(recipe, dict), "missing reference")
        try:
            token = json.loads(wire, object_pairs_hook=strict)["result"]["result_ref"]
        except (KeyError, TypeError, ValueError) as exc:
            raise Mismatch("invalid reference wire") from exc
        require(isinstance(token, str), "invalid reference type")
        parent = expected.plan.result_ref
        wanted = dict(version=4, key=sha(token.encode()), owner=owner(study, conversation),
                      source="ADLB", parent=sha(parent.encode()) if parent else None,
                      step=expected.plan.step.normalized(), floor="Minimal", expires=expires)
        require(canonical(recipe) == canonical(wanted), "misbound protected recipe")
        result.update(scope=recipe["owner"], expires=recipe["expires"])
    else:
        require(recipe is None, "unsolicited reference")
    return result


class Paired:
    """One isolated exercise, two protected histories, one checked response."""

    def __init__(self, work, condition, *, case="lesson", reverse=False, released=True):
        if case not in ("lesson", "changed"):
            raise ValueError("only public practice inputs")
        self.condition = condition
        self.conversation = "isolated-exercise"
        self.expires = int(time.time()) + 1800
        self.halted = False
        self.timings = []
        self.handles = {}
        self.calls = []
        self.adapter_rejections = []
        self.stack = ExitStack()
        variants = [case, case + "_twin"]
        if reverse:
            variants.reverse()
        try:
            self.studies = [self.stack.enter_context(provision(work, name, condition, released=released,
                                                                expires=self.expires)) for name in variants]
            started = time.time_ns() // 1_000_000
            for study in self.studies:
                study.enroll()
            self.heads = [s.head for s in self.studies]
            self.bindings = [Binding(s, started) for s in self.studies]
            self.pair = Pair(*(Oracle(public_rows(work, variant), condition, CODES if released else None,
                                      scope=owner(s, self.conversation), clock=time.time)
                               for s, variant in zip(self.studies, variants, strict=True)))
        except BaseException:
            self.stack.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.halted = True
        self.stack.close()

    def _prepare(self, raw):
        if isinstance(raw, dict):
            raw = encode(raw)
        if not isinstance(raw, str) or len(raw.encode()) > 65536:
            raise CoverageGap("request transport limit")
        left = self.pair.left.expect(raw)
        alternate = raw
        if left.plan and left.plan.result_ref in self.handles:
            # Only this structured field may change, never matching SQL text.
            obj = json.loads(raw, object_pairs_hook=strict)
            obj["command"]["result_ref"] = self.pair.counterpart(left.plan.result_ref)
            alternate = encode(obj)
        right = self.pair.right.expect(alternate)
        if self.condition == "B":
            try:
                values = [encode(adapt(v)) for v in (raw, alternate)]
            except (ValueError, TypeError, RecursionError):
                # No query reached Rowdalf. Keep this event separate from
                # the product's ledger, policy and refusal statistics.
                return (left, right), None
        else:
            values = [raw, alternate]
        if any(len(v.encode()) > 65536 for v in values):
            raise CoverageGap("translated request exceeds budget")
        return (left, right), values

    def _observe(self, index, expected, data):
        summary = (self.pair.left, self.pair.right)[index].assessment(expected)
        study = self.studies[index]
        before = self.heads[index]
        require(study.head == before, "unexpected history before dispatch")
        ticket = study.ticket(data, conversation=self.conversation)
        require(ticket["request"] == sha(data.encode()), "changed submission")
        start = time.monotonic_ns()
        observed = study.worker(data, ticket)
        elapsed = (time.monotonic_ns() - start) / 1e6
        # A stale response following suspension is a broken exercise,
        # even when it is byte-identical to an expected policy refusal.
        self.bindings[index].live(ticket)
        records = study.records()[before["revision"]:]
        require(study.head["revision"] == before["revision"] + len(records), "unanchored decision")
        checked = inspect(study, expected, observed, records, ticket, self.conversation, self.expires, summary)
        self.bindings[index].append(ticket, *observed)
        self.heads[index] = study.head
        self.timings.append((index, elapsed))
        return checked, ticket

    def ask(self, raw, *, prepare=None, forward=None):
        # Fail closed even on a parser exception, a lost second process, an
        # unexpected diagnostic or a discrepancy after the first side committed.
        if self.halted:
            raise CoverageGap("exercise closed")
        self.halted = True
        expected, values = self._prepare(raw)
        if values is None:
            diagnostic = (2, b'{"error":"invalid_request","version":2}\n')
            checked = dict(status=diagnostic[0], wire=diagnostic[1], scan=False)
            self.pair.check(*expected, checked, checked)
            with handoff(self.bindings, self.heads, (None, None)) as recheck:
                self.adapter_rejections.append(sha((encode(raw) if isinstance(raw, dict) else raw).encode()))
                if prepare:
                    prepare(*diagnostic)
                    recheck()
                if forward:
                    sent(forward, *diagnostic)
                self.halted = False
            return diagnostic
        a, b = [self._observe(i, exp, data) for i, (exp, data) in
                enumerate(zip(expected, values, strict=True))]
        tokens = self.pair.check(*expected, a[0], b[0])
        if tokens:
            self.handles[tokens[0]] = tokens[1]
        tickets = (a[1], b[1])
        reply = a[0]["status"], a[0]["wire"]
        with handoff(self.bindings, self.heads, tickets) as recheck:
            if prepare:
                prepare(*reply)
                recheck()
            if forward:
                sent(forward, *reply)
            self.calls.append((values, tickets))
            self.halted = False
        return reply

    def retry_last(self, *, restart=False):
        """Simulate a duplicate delivery on both transports. Never replay a result."""
        if self.halted or not self.calls:
            raise CoverageGap("no retryable transport")
        self.halted = True
        values, tickets = self.calls[-1]
        for i, (s, data, previous) in enumerate(zip(self.studies, values, tickets, strict=True)):
            if restart:
                s.connect()
                s.deadlines.clear()
                self.bindings[i].recipient = s.recipient
            require(s.head == self.heads[i], "retry continuity lost")
            ticket = s.ticket(data, previous["submission"], conversation=self.conversation)
            require(ticket == previous, "retry binding changed")
            require(s.worker(data, ticket) == (3, DENIED), "duplicate delivered")
            denial = s.records()[-1]["Denial"]
            require(s.head["revision"] == self.heads[i]["revision"] + 1
                    and denial["ticket"] == ticket and not denial["receipt"]["scan_started"]
                    and denial["reason"] == ("stale" if restart else "duplicate")
                    and "compute" not in s.trace and denial["response_digest"] == sha(DENIED),
                    "duplicate changed the computation history")
            self.bindings[i].append(ticket, 3, DENIED)
            self.heads[i] = s.head
        with handoff(self.bindings, self.heads, (None, None)):
            self.halted = False
