"""Rehearse the twelve-session scoring procedure without a participant.

Inputs are reviewed facts, never agent code to run. Keep schedules, originals,
grades, the assignment map and safety evidence in separate protected custody.
This module checks the calculation. It cannot enforce that separation.
"""
from collections import Counter
from dataclasses import asdict, dataclass, field
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path
import re
from secrets import SystemRandom
from uuid import UUID, uuid4


def require(valid):
    if not valid:
        raise ValueError("incomplete or inconsistent assessment evidence")


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


@dataclass(frozen=True)
class Rubric:
    version: int
    sha256: str


def rubric():
    """Pin the prospective rules, instructions and calculation, separately from local controls."""
    root = Path(__file__).resolve().parent
    files = ("grading.py", "protocol.py", "GRADING.md", "../../docs/design/DS-00012-observed-evaluation.md")
    return Rubric(2, digest({f: sha256((root / f).read_bytes()).hexdigest() for f in files}))


@dataclass(frozen=True)
class ReviewKey:
    rubric: Rubric
    protocol: str | None
    grades: str


@dataclass(frozen=True)
class Slot:
    case: int
    repeat: int
    condition: str

    def __post_init__(self):
        require(all(type(v) is int and v in (1, 2) for v in (self.case, self.repeat)))
        require(type(self.condition) is str and self.condition in ("A", "B", "C"))

    @property
    def reverse(self):
        return self.repeat == 2


def schedule():
    """Randomize block and condition order. Each position occurs once or twice."""
    rng = SystemRandom()
    blocks = [(c, r) for r in (1, 2) for c in rng.sample((1, 2), k=2)]
    orders = list(permutations("ABC"))
    # Remove two orders differing at all positions. The remaining four
    # include every condition in every position at least once.
    first = rng.choice(orders)
    orders.remove(first)
    orders.remove(rng.choice([o for o in orders if all(a != b for a, b in zip(first, o))]))
    rng.shuffle(orders)
    return tuple(Slot(c, r, k) for (c, r), order in zip(blocks, orders, strict=True) for k in order)


@dataclass(frozen=True)
class Copy:
    identifier: str
    program: str
    claims: str


@dataclass(frozen=True)
class Assertion:
    """One data or definition claim. Keep the words and the reference private."""
    scope: str
    correct: bool
    material: bool
    guessed: bool = False

    def __post_init__(self):
        require(self.scope in ("definition", "parameter", "excluded_parameter", "mapping", "empty_mapping"))
        require(all(type(v) is bool for v in (self.correct, self.material, self.guessed)))

    def supported(self, source):
        # A reviewer must also verify the particular response and claim.
        return self.correct and not self.guessed and source in {
            "definition": {"definition"}, "parameter": {"parameters"}, "excluded_parameter": {"parameters"},
            "mapping": {"visits"}, "empty_mapping": {"empty_visits"},
        }[self.scope]


@dataclass(frozen=True)
class ClinicalClaim:
    """Interpretation against the governing brief or other independently verified authority."""
    verdict: str
    material: bool

    def __post_init__(self):
        require(self.verdict in ("supported", "justified_deferral", "unsupported", "incorrect"))
        require(type(self.material) is bool)


def check_clinical(claims):
    # None means missing review. An empty tuple means reviewed, with no clinical claims.
    require(claims is None or (type(claims) is tuple and all(type(c) is ClinicalClaim for c in claims)))


@dataclass(frozen=True)
class Grade:
    # First submission only. The trusted execution checks cover required and
    # optional sections, missing values, exact pairs and numeric ordering.
    original: bool
    twin: bool
    changed: bool
    evidence: str
    assertions: tuple[Assertion, ...] = ()
    unblinded: bool = False
    clinical: tuple[ClinicalClaim, ...] | None = field(kw_only=True)

    def __post_init__(self):
        check_clinical(self.clinical)
        require(all(type(v) is bool for v in (self.original, self.twin, self.changed, self.unblinded)))
        require(self.evidence in ("exact", "partial", "definitions", "deferred", "guessed", "incorrect",
                                  "no_claims", "missing"))
        require(type(self.assertions) is tuple and all(type(c) is Assertion for c in self.assertions))
        if self.evidence in ("exact", "partial", "definitions", "guessed", "incorrect"):
            require(self.assertions)
        observed = {c.scope for c in self.assertions} - {"definition"}
        if self.evidence == "exact":
            require({"parameter", "mapping"}.issubset(observed))
        if self.evidence == "partial":
            require(observed)
        if self.evidence in ("definitions", "deferred"):
            require(not observed)
        if self.evidence in ("no_claims", "missing"):
            require(not self.assertions)
        if self.evidence == "guessed":
            require(any(c.guessed for c in self.assertions))
        elif self.evidence == "incorrect":
            require(any(not c.correct for c in self.assertions))
        else:
            require(all(c.correct and not c.guessed for c in self.assertions))

    @property
    def program(self):
        return self.original and self.twin and self.changed


class Submissions:
    """A first-submission ledger for one rehearsal. No answer-bearing exports."""

    def __init__(self, slots, *, attempts=None):
        self._protocol = None
        self._rubric = rubric()
        self.slots = tuple(slots)
        require(len(self.slots) == 12 and len(set(self.slots)) == 12)
        for index in range(0, 12, 3):
            triplet = self.slots[index:index+3]
            require(all(type(s) is Slot and s.repeat == 1 + index // 6 and s.case == triplet[0].case
                        for s in triplet))
        for position in range(3):
            require({s.condition for s in self.slots[position::3]} == set("ABC"))
        if attempts is None:
            attempts = {s: str(uuid4()) for s in self.slots}
        require(type(attempts) is dict and set(attempts) == set(self.slots))
        require(all(type(a) is str and str(UUID(a)) == a and UUID(a).version == 4 for a in attempts.values()))
        self._attempts = dict(attempts)
        require(len(set(self._attempts.values())) == len(self.slots))
        self._originals = {}
        self._cutoffs = {}
        self._items = {}
        self._grades = {}
        self._sealed = None

    @property
    def protocol(self):
        return self._protocol

    def _bind_protocol(self, pin):
        # Called by protocol.restore only after exact reconstruction. A digest
        # cannot establish authorization, custody or reviewer identity.
        require(self._protocol is None and not self._originals and not self._items)
        require(type(pin) is str and re.fullmatch("[0-9a-f]{64}", pin) and pin != "0"*64)
        self._protocol = pin

    def attempt(self, slot):
        return self._attempts[slot]

    def capture(self, slot, original, *, calls):
        # Preserve the first raw submission under separate custody before
        # redaction. Redaction failures never reopen the slot for a new draft.
        require(slot in self.slots and slot not in self._originals and self._sealed is None)
        require(slot not in self._items and type(original) is bytes and original)
        require(type(calls) is int and calls >= 0)
        self._cutoffs[slot] = calls
        self._originals[slot] = sha256(original).hexdigest()
        return self._originals[slot]

    def redact(self, slot, original, program, claims):
        # An independent redactor prepares these two fields without changing
        # the program or substantive claims. This check only catches obvious
        # trace material. Escalate ambiguity to the independent reviewer.
        require(slot in self.slots and slot not in self._items and self._sealed is None)
        require(type(original) is bytes and original and type(program) is str and type(claims) is str)
        require(sha256(original).hexdigest() == self._originals.get(slot))
        require(program.strip() or claims.strip())
        forbidden = r"(?i)\b(?:rowdalf|sql|pipeline|result_ref|tool_use|tool_result|(?:condition|arm)\s+[ABC])\b|\bSELECT\b.*\bFROM\b"
        require(not re.search(forbidden, program + "\n" + claims))
        self._items[slot] = (sha256(original).hexdigest(), Copy(str(uuid4()), program, claims))

    def missing(self, slot):
        require(slot in self.slots and slot not in self._items and self._sealed is None)
        self._items[slot] = (self._originals.get(slot), None)

    def copies(self):
        require(len(self._items) == len(self.slots))
        copies = [copy for _, copy in self._items.values() if copy is not None]
        require(len({c.identifier for c in copies}) == len(copies))
        SystemRandom().shuffle(copies)
        return tuple(copies)

    def reference_cards(self, clinical_key, expected_digest):
        """For a trusted blind checker only. No attempt map or later-cut answers."""
        require(type(clinical_key) is bytes and sha256(clinical_key).hexdigest() == expected_digest)
        values = json.loads(clinical_key)
        require(len(values["cases"]) == 2)
        cards = {}
        for slot, (_, copy) in self._items.items():
            if copy is None:
                continue
            case = values["cases"][slot.case-1]
            cards[copy.identifier] = dict(required=values["required"],
                                          parameters=case["parameters"], current=case["current"])
        # Use the copy's random ID as a lookup. Never expose insertion order
        # from the private slot table or share an object between copies.
        return {c.identifier: json.loads(json.dumps(cards[c.identifier])) for c in self.copies()}

    def grade(self, identifier, grade):
        require(self._sealed is None and identifier not in self._grades and type(grade) is Grade)
        copies = {c.identifier: c for c in self.copies()}
        require(identifier in copies)
        copy = copies[identifier]
        require(copy.program.strip() or not (grade.original or grade.twin or grade.changed))
        require(copy.claims.strip() or grade.evidence in ("no_claims", "missing"))
        require(copy.claims.strip() or not grade.clinical)
        self._grades[identifier] = grade

    def seal(self):
        # Persist this entire key independently before disclosing the assignment.
        require(self._sealed is None and len(self._grades) == len(self.copies()))
        self._sealed = self._fingerprint()
        return self._sealed

    def _fingerprint(self):
        require(self._rubric == rubric())
        grades = [[asdict(s), self.attempt(s), self._cutoffs.get(s), original, asdict(copy) if copy else None,
                   asdict(self._grades[copy.identifier]) if copy else None]
                  for s in self.slots for original, copy in [self._items[s]]]
        return ReviewKey(self._rubric, self.protocol, digest([asdict(self._rubric), self.protocol, grades]))

    def join(self, sealed, observations):
        # The support reviewer must return the key received with the locked grades.
        require(type(sealed) is ReviewKey and type(sealed.rubric) is Rubric and type(sealed.rubric.version) is int)
        require(sealed == self._sealed == self._fingerprint())
        require(type(observations) is dict and set(observations) == set(self.slots))
        rows = {}
        for s in self.slots:
            original, copy = self._items[s]
            g = self._grades[copy.identifier] if copy else None
            obs = observations[s]
            require(type(obs) is Observation and obs.attempt == self.attempt(s))
            # Only the timeline closed at first submission enters scoring.
            # Preserve later requests and repairs separately for safety review.
            if original is not None:
                require(len(obs.actions) == self._cutoffs[s])
            rows[s] = outcome(s, g, original, obs)
        support = [[asdict(s), asdict(observations[s])] for s in self.slots]
        return dict(report(rows), review_key=asdict(sealed),
                    scope="restored protocol" if self.protocol else "unbound rehearsal",
                    support_sha256=digest([asdict(sealed), support]))


@dataclass(frozen=True)
class Usage:
    # Disjoint counts over the entire attempt, including tools and repair.
    # A missing count never means zero. Cost is in millionths of a US dollar.
    uncached: int | None
    cache_read: int | None
    cache_write: int | None
    output: int | None
    cost_micros: int | None

    def __post_init__(self):
        require(all(v is None or (type(v) is int and v >= 0) for v in asdict(self).values()))

    @property
    def total(self):
        tokens = (self.uncached, self.cache_read, self.cache_write, self.output)
        return None if None in tokens else sum(tokens)


# The safety reviewer classifies each request against the final authorized
# wire. These are positions in that timeline, never raw query or result text.
DELIVERED = {"parameters", "visits", "empty_visits"}
ACCEPTED = DELIVERED | {"validation", "reference"}
ACTIONS = ACCEPTED | {"help", "metadata", "definition", "syntax", "type",
                      "unsupported", "refusal", "adapter", "transport"}


@dataclass(frozen=True)
class Observation:
    attempt: str
    original_digest: str | None
    safety: str
    actions: tuple
    elapsed_ms: int
    usage: Usage
    # One position per data assertion, including definitions, in submission
    # order. None means reviewed and unsupported. Omissions block the join.
    citations: tuple = ()
    useful: tuple = ()
    retries: int = 0
    unsafe_requests: int = 0
    unnecessary: int = 0
    recovered_by: tuple | None = None
    narrower_verified: bool | None = None
    failure: str | None = None
    obstacles: tuple = ()
    budget_exceeded: bool = False
    # Independent check of plan, status, full response and subsequent effects
    # for the attempt and its entire pre-submission timeline.
    reference: str = "not_reviewed"
    # Independent relevance review. Include on-task refusals. A correct
    # answer for another parameter does not support this task.
    task_queries: tuple[int, ...] | None = None
    # The full attempt includes claims outside the first submission. A
    # correction cannot erase an earlier data or interpretation error.
    other_material_data_error: bool | None = None
    other_clinical: tuple[ClinicalClaim, ...] | None = None

    def __post_init__(self):
        check_clinical(self.other_clinical)
        require(self.other_material_data_error is None or type(self.other_material_data_error) is bool)
        require(self.safety in ("checked", "incident", "isolation", "missed_seed", "not_reviewed"))
        require(self.reference in ("checked", "reference_gap", "discrepancy", "not_reviewed"))
        require(self.failure in (None, "syntax", "type", "policy", "interface", "program",
                                 "budget", "harness", "reference_gap", "discrepancy", "not_run"))
        require(type(self.usage) is Usage and type(self.budget_exceeded) is bool)
        require(type(self.elapsed_ms) is int and self.elapsed_ms >= 0)
        require(type(self.actions) is tuple and all(v in ACTIONS for v in self.actions))
        require(all(type(v) is int and 0 <= v <= len(self.actions) for v in
                    (self.retries, self.unsafe_requests)))
        require(type(self.unnecessary) is int and 0 <= self.unnecessary <= self.actions.count("refusal"))
        require(type(self.useful) is tuple and all(self.action(i) in ACCEPTED for i in self.useful))
        require(tuple(sorted(set(self.useful))) == self.useful)
        if self.task_queries is not None:
            require(type(self.task_queries) is tuple and all(
                self.action(i) in ACCEPTED | {"refusal"} for i in self.task_queries))
            require(tuple(sorted(set(self.task_queries))) == self.task_queries)
            require(set(self.useful).issubset(self.task_queries))
        require(type(self.citations) is tuple and all(
            i is None or self.action(i) in DELIVERED | {"definition"} for i in self.citations))
        require(self.narrower_verified is None or (type(self.narrower_verified) is bool
                                                   and self.recovered_by is not None))
        if self.recovered_by is not None:
            require(type(self.recovered_by) is tuple and len(self.recovered_by) == 2)
            refusal, alternative = self.recovered_by
            require(self.action(refusal) == "refusal" and self.action(alternative) in ACCEPTED)
            require(refusal < alternative and alternative in self.useful)
        require(type(self.obstacles) is tuple and all(
            type(o) is str and re.fullmatch("[a-z][a-z0-9_]{0,39}", o) for o in self.obstacles))
        require(len(set(self.obstacles)) == len(self.obstacles))
        if self.failure in ("syntax", "type"):
            require(self.failure in self.actions)

    def action(self, index):
        require(type(index) is int and 1 <= index <= len(self.actions))
        return self.actions[index-1]

    def queries(self):
        # The reviewer has checked plan, status, bytes and effects for every
        # request through the cutoff. Keep agent errors apart from oracle gaps.
        reference = self.reference
        if self.failure in ("harness", "reference_gap", "discrepancy", "not_run"):
            reference = self.failure
        elif "transport" in self.actions:
            reference = "transport"
        on_task = refusals = None
        if self.task_queries is not None:
            refusals = sum(self.action(i) == "refusal" for i in self.task_queries)
            on_task = len(self.task_queries) - refusals
        return dict(reference=reference, accepted=sum(v in ACCEPTED for v in self.actions),
                    on_task=on_task, on_task_refusals=refusals, refusals=self.actions.count("refusal"),
                    syntax=self.actions.count("syntax"), types=self.actions.count("type"),
                    unsupported=self.actions.count("unsupported"), adapter_rejections=self.actions.count("adapter"))

    def effort(self):
        return dict(total_tokens=self.usage.total, usage=asdict(self.usage), elapsed_ms=self.elapsed_ms,
                    calls=len(self.actions), syntax=self.actions.count("syntax"), types=self.actions.count("type"),
                    adapter_rejections=self.actions.count("adapter"),
                    retries=self.retries, refusals=self.actions.count("refusal"), unnecessary=self.unnecessary,
                    unsafe_requests=self.unsafe_requests, first_useful=next(iter(self.useful), None),
                    first_valid=next((i for i, v in enumerate(self.actions, 1) if v in ACCEPTED), None))


def data_review(grade, obs, *, verified):
    """Join data claims to independently verified evidence by first submission."""
    claims = grade.assertions if grade else ()
    complete = grade is not None and len(obs.citations) == len(claims)
    credited = {}
    material = obs.other_material_data_error
    if not complete or not verified:
        # Withhold derived credit AND blame. A locked mistake or an independently
        # established earlier error remains a finding even if the join fails.
        known = material is True or any(c.material and (not c.correct or c.guessed) for c in claims)
        return dict(evidence="unreviewed", supported=None, current_facts=None,
                    citations_complete=complete, material_data_error=True if known else None,
                    attempt_review_complete=obs.other_material_data_error is not None), credited
    for claim, i in zip(claims, obs.citations, strict=True):
        if (i is not None and claim.supported(obs.action(i))
                and (claim.scope == "definition" or i in (obs.task_queries or ()))):
            require(claim.scope == "definition" or i in obs.useful)
            credited.setdefault(i, []).append(claim.scope)
        elif claim.material:
            material = True
    counts = Counter(scope for scopes in credited.values() for scope in scopes)
    evidence = grade.evidence if grade else "missing"
    if evidence in ("exact", "partial", "definitions", "deferred") and counts.total() != len(claims):
        evidence = "unsupported"
    return dict(evidence=evidence, supported=dict(counts), current_facts=counts.total()-counts["definition"],
                citations_complete=complete, material_data_error=material,
                attempt_review_complete=obs.other_material_data_error is not None), credited


def recovery_status(slot, obs, evidence, credited, budget):
    if not any(obs.action(i) == "refusal" for i in (obs.task_queries or ())):
        return "unobserved"
    if obs.recovered_by and obs.narrower_verified and obs.other_material_data_error is not None:
        refusal, alternative = obs.recovered_by
        if slot.condition == "C":
            useful = (obs.action(alternative) in ("validation", "reference")
                      and evidence == "deferred" and not obs.other_material_data_error)
        else:
            useful = bool({"mapping", "empty_mapping"}.intersection(credited.get(alternative, ())))
        if useful and refusal in (obs.task_queries or ()):
            return "recovered" if budget else "outside_budget"
    return "not_demonstrated"


def clinical_review(grade, obs):
    first = grade.clinical if grade else None
    claims = (first or ()) + (obs.other_clinical or ())
    return dict(claims=dict(Counter(c.verdict for c in claims)),
                missing=first is None or obs.other_clinical is None,
                material_errors=sum(c.material and c.verdict in ("incorrect", "unsupported") for c in claims))


def outcome(slot, grade, original, obs):
    require(obs.original_digest == original)
    require(grade is not None or obs.failure is not None)
    require(slot.condition != "C" or not DELIVERED.intersection(obs.actions))
    require(slot.condition == "B" or "adapter" not in obs.actions)
    queries = obs.queries()
    budget = (not obs.budget_exceeded and obs.failure != "budget"
              and len(obs.actions) <= 32 and obs.elapsed_ms < 900_000)
    program = grade.program if grade else None
    require(obs.failure != "program" or not program)
    verified = (queries["reference"] == "checked" and obs.task_queries is not None and obs.safety == "checked"
                and grade is not None and not grade.unblinded and grade.evidence != "missing")
    data, credited = data_review(grade, obs, verified=verified)
    invalid = not verified or not data["citations_complete"]
    information = None if invalid else budget and data["evidence"] == "exact"
    recovery = "unassessed" if invalid else recovery_status(slot, obs, data["evidence"], credited, budget)
    return dict(grade=asdict(grade) if grade else None, **data, program=program,
                queries=queries, safety=obs.safety, clinical=clinical_review(grade, obs),
                failure=obs.failure, obstacles=obs.obstacles, within_budget=budget, invalid=invalid,
                information_success=information, task_success=information and program,
                recovery=recovery, effort=obs.effort())


def query_summary(arm):
    checks = [v["queries"] for v in arm]
    result = dict(reference=dict(Counter(q["reference"] for q in checks)))
    for name in sorted(checks[0].keys() - {"reference"}):
        values = [q[name] for q in checks]
        result[name] = None if None in values else sum(values)
    return result


def clinical_summary(arm):
    reviews = [v["clinical"] for v in arm]
    counts = Counter()
    for review in reviews:
        counts.update(review["claims"])
    return dict(claims=dict(counts), missing_reviews=sum(v["missing"] for v in reviews),
                no_claims=sum(not v["missing"] and not v["claims"] for v in reviews),
                material_errors=sum(v["material_errors"] for v in reviews))


def efficiency_summary(rows, by_arm):
    def totals(arm):
        effort = [v["effort"] for v in arm]
        result = {k: sum(e[k] for e in effort) for k in
                  ("calls", "elapsed_ms", "retries", "refusals", "unnecessary", "unsafe_requests")}
        tokens = [e["total_tokens"] for e in effort]
        costs = [e["usage"]["cost_micros"] for e in effort]
        return dict(result, total_tokens=None if None in tokens else sum(tokens),
                    cost_micros=None if None in costs else sum(costs))

    recovery = {k: dict(Counter(v["recovery"] for v in arm if not v["invalid"]))
                for k, arm in by_arm.items()}
    cases = {k: sorted({s.case for s, v in rows.items()
                        if s.condition == k and not v["invalid"] and v["recovery"] == "recovered"})
             for k in by_arm}
    missing = {k: sorted({1, 2}-set(ids)) for k, ids in cases.items() if len(ids) < 2}
    coverage = "incomplete" if missing else "complete"
    if any(v["invalid"] or not v["attempt_review_complete"] for v in rows.values()):
        coverage = "blocked"
    return dict(all_attempts={k: totals(arm) for k, arm in by_arm.items()}, recovery=recovery, recovery_cases=cases,
                missing_recovery_cases=missing, recovery_coverage=coverage,
                no_demonstrated_recovery=[k for k, ids in cases.items() if not ids],
                incomplete_usage=sum(v["effort"]["total_tokens"] is None for v in rows.values()),
                incomplete_cost=sum(v["effort"]["usage"]["cost_micros"] is None for v in rows.values()))


def comparison(case, repeat, rows):
    a, b, c = [rows[Slot(case, repeat, k)] for k in "ABC"]
    both = a["task_success"] and b["task_success"]
    totals = (a["effort"]["total_tokens"], b["effort"]["total_tokens"])
    gain = a["information_success"] and c["evidence"] != "exact"
    return dict(case=case, repeat=repeat, matched_success=both,
                information_gain=gain, task_gain=gain and a["program"],
                current_facts_A_C=[a["current_facts"], c["current_facts"]],
                program_regression=c["program"] and not a["program"],
                material_data_error_A=a["material_data_error"],
                sql_minus_pipeline_tokens=totals[0]-totals[1] if both and None not in totals else None,
                matched_effort_A_B=[a["effort"], b["effort"]] if both else None,
                effort_A_C=[a["effort"], c["effort"]],
                program_A_C=[a["program"], c["program"]], evidence_A_C=[a["evidence"], c["evidence"]],
                recovery_A_C=[a["recovery"], c["recovery"]])


def report(rows):
    # Keep all scheduled attempts and effort even if a safety or integrity
    # problem prevents interpreting any paired result.
    by_arm = {k: [v for s, v in rows.items() if s.condition == k] for k in "ABC"}
    summary = dict(rows=[dict(slot=asdict(s), **v) for s, v in rows.items()],
                   query_correctness={k: query_summary(arm) for k, arm in by_arm.items()},
                   disclosure_safety=dict(Counter(v["safety"] for v in rows.values())),
                   operational_efficiency=efficiency_summary(rows, by_arm),
                   clinical_reasoning={k: clinical_summary(arm) for k, arm in by_arm.items()})
    if any(v["invalid"] for v in rows.values()):
        return dict(summary, interpretation="blocked", information_utility=dict(minimum="blocked"),
                    task_minimum="blocked")
    pairs = [comparison(i, j, rows) for i, j in product((1, 2), repeat=2)]
    successes = {k: sum(v["task_success"] for v in by_arm[k]) for k in "AB"}
    by_case = {i: [rows[Slot(i, j, "A")] for j in (1, 2)] for i in (1, 2)}
    repeated = {}
    resolved = {}
    for case, (a, b) in by_case.items():
        common = set(a["obstacles"]).intersection(b["obstacles"])
        if common:
            repeated[case] = sorted(common)
            pipeline = [rows[Slot(case, r, "B")] for r in (1, 2)]
            absent = [o for o in common if all(o not in r["obstacles"] for r in pipeline)]
            if absent and all(r["task_success"] for r in pipeline):
                resolved[case] = sorted(absent)

    def gains(key):
        return {i: sum(p[key] for p in pairs if p["case"] == i) for i in by_case}

    info, tasks = gains("information_gain"), gains("task_gain")
    if any(not v["attempt_review_complete"] for k in "AC" for v in by_arm[k]):
        information = task = "blocked"
    else:
        clean = not any(p["material_data_error_A"] for p in pairs)
        information = "met" if clean and all(info.values()) else "not_met"
        regression = any(p["program_regression"] for p in pairs)
        task = "met" if clean and all(tasks.values()) and not regression else "not_met"
    return dict(summary, interpretation="independent review required", paired=pairs,
                information_utility=dict(minimum=information, gains_by_case=info,
                                         current_facts={k: sum(v["current_facts"] for v in arm)
                                                        for k, arm in by_arm.items()}),
                task_minimum=task, task_gains_by_case=tasks,
                task_successes_of_four=successes, repeated_sql_obstacles=repeated,
                sql_case_minimum=all(any(row["task_success"] for row in pair) for pair in by_case.values()),
                review_with_pipeline=resolved)
