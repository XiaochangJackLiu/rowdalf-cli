"""Expected private decisions for the public ADLB lesson only.

The clinical reference supplies the plan and expected outcome. This verifier
binds them to the fixed practice grants, separate from Rowdalf's policy code.
"""
import json

from driver import encode
from install import sha


ROLES = dict(PARAMCD="test-code", PARAM="test-label", AVISIT="visit-label",
             AVISITN="visit-position", USUBJID="private-support-key", AVAL="private-measurement")
PROFILES = dict.fromkeys(("PARAMCD", "PARAM", "AVISIT", "AVISITN"), ["descriptor"])
PROFILES.update(USUBJID=["participant_key"], AVAL=["observation"])


def step_order(step):
    # A digest uses the protocol field order, not sorted object keys.
    return dict(columns=step.columns,
                predicates=[dict(column=k, value=v) for k, v in step.predicates],
                distinct=step.distinct, order=step.order)


def lineage(expected):
    if expected.lineage:
        return dict(source="ADLB", keys=[sha(t.encode()) for t, _ in expected.lineage],
                    steps=[step_order(s) for _, s in expected.lineage], floor="Minimal")
    return None


def scope(expected):
    p = expected.plan
    if (not p or expected.action == "invalid_request" or (p.result_ref and not expected.lineage)
            or len(expected.lineage) >= 32):
        return None
    request = dict(op=p.op, output=p.output, result_ref=p.result_ref,
                   source=p.source, step=step_order(p.step))
    return sha(encode([request, lineage(expected)]).encode())


def checks(expected, failure):
    # Every submitted exercise has an authenticated ticket. An unresolved
    # source or parent never reaches the role or disclosure checks.
    names = ["Q01", "Q02", "Q03", "Q09"]
    p = expected.plan
    if scope(expected) is not None and p.source in ("ADLB", "RESULT_REF"):
        names.extend(("Q04", "Q10"))
        if failure != "prohibited":
            names.append("Q08")
            if p.output != "values" or (p.step.distinct and not expected.lineage):
                names.extend(("Q05", "Q06"))
    return sorted(names)


def decision(stage, action, feasibility=False, level="Minimal", **fields):
    return dict(stage=stage, action=action, feasibility=feasibility, grade=level,
                floor=level, evidence="Pass", exposure=False, **fields)


def withheld(condition, p):
    # Only in C is one of the two otherwise eligible questions refused
    # specifically because of its delivery grant. A hidden column, subject
    # predicate or unsupported shape does not reach this decision.
    if condition != "C" or not p or p.source != "ADLB" or p.output != "values" or not p.step.distinct:
        return False
    s = p.step
    if s.columns == ("PARAMCD", "PARAM"):
        return not s.predicates and s.order == s.columns
    return (s.columns == ("AVISIT", "AVISITN") and s.order == ("AVISITN", "AVISIT")
            and len(s.predicates) == 1 and s.predicates[0][0] == "PARAMCD")


def expected_preflight(expected, condition, failure):
    stages = []
    definitions = []
    if failure == "prohibited":
        stages.append(dict(stage="compute", action="Block", grade="Prohibited",
                           floor="Prohibited", feasibility=False, evidence="confirmed"))
    elif expected.status == 0 or expected.scan:
        stages = [decision("compute", "Execute"), decision("deliver", "Release", True)]
        if expected.action == "validation":
            for term in json.loads(expected.wire)["result"]["terminology"]:
                if term != "unverified":
                    stages.append(decision("deliver", "Release", level="NoNewRisk", component="definition"))
                    definitions = [sha(encode(["PARAMCD", "2"]).encode())]
    elif expected.status == 3 and withheld(condition, expected.plan):
        stages = [decision("compute", "Execute"),
                  dict(decision("deliver", "Withhold", True), grade=None)]
    return dict(assessments=stages, definitions=definitions, scope=scope(expected),
                catalog=checks(expected, failure), restricted=None, policy="adlb-exploration-1",
                failure=failure, complete=False, scan_started=False, summary=None, finding=None)


def reservation(study, expected, ticket, preflight):
    values = expected.plan.output == "values"
    evidence = dict(request=expected.normalized, lineage=lineage(expected), scope="lab_visits" if values else "handles",
                    content=study.deployment["content"], revision="adlb-exploration-1", roles=ROLES,
                    profiles=PROFILES, compute="Minimal", review=False, assurance=study.deployment["assurance"],
                    preflight=preflight)
    return dict(ticket=ticket, evidence=evidence, continuation=None, delivery_request=None, spent=None)
