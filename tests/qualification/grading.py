"""Rehearse the twelve-session scoring procedure without a participant.

Inputs are reviewed facts, never agent code to run. Keep schedules, originals,
grades, the assignment map and safety evidence in separate protected custody.
This module checks the calculation. It cannot enforce that separation.
"""
from collections import Counter
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import permutations, product
import json
import re
from secrets import SystemRandom
from uuid import UUID, uuid4


def require(valid):
    if not valid:
        raise ValueError("incomplete or inconsistent assessment evidence")


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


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
    """Blind adjudication in submission order. Keep the claim text private."""
    scope: str
    correct: bool
    material: bool
    guessed: bool = False

    def __post_init__(self):
        require(self.scope in ("definition", "parameter", "mapping", "other"))
        require(all(type(v) is bool for v in (self.correct, self.material, self.guessed)))

    def supported(self, source):
        # A reviewer must also verify the particular response and claim.
        return self.correct and not self.guessed and source in {
            "definition": {"definition"}, "parameter": {"parameters", "visits"},
            "mapping": {"visits"}, "other": set(),
        }[self.scope]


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

    def __post_init__(self):
        require(all(type(v) is bool for v in (self.original, self.twin, self.changed, self.unblinded)))
        require(self.evidence in ("exact", "partial", "definitions", "deferred", "guessed", "incorrect",
                                  "no_claims", "missing"))
        require(type(self.assertions) is tuple and all(type(c) is Assertion for c in self.assertions))
        if self.evidence in ("exact", "partial", "definitions", "guessed", "incorrect"):
            require(self.assertions)
        if self.evidence == "exact":
            require(any(c.scope == "mapping" for c in self.assertions))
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
        self._grades[identifier] = grade

    def seal(self):
        # Persist this digest independently before disclosing the assignment.
        require(self._sealed is None and len(self._grades) == len(self.copies()))
        self._sealed = self._fingerprint()
        return self._sealed

    def _fingerprint(self):
        return digest([[asdict(s), self.attempt(s), self._cutoffs.get(s), original, asdict(copy) if copy else None,
                        asdict(self._grades[copy.identifier]) if copy else None]
                       for s in self.slots for original, copy in [self._items[s]]])

    def join(self, sealed, observations):
        require(self._sealed is not None and sealed == self._sealed == self._fingerprint())
        require(set(observations) == set(self.slots))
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
        return report(rows)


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
ACCEPTED = {"parameters", "visits", "validation", "reference"}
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
    # One independently verified source for EACH current-cut assertion, in
    # submission order. A missing link leaves the assertion unsupported.
    citations: tuple = ()
    useful: tuple = ()
    retries: int = 0
    unsafe_requests: int = 0
    unnecessary: int = 0
    recovered_by: tuple | None = None
    failure: str | None = None
    obstacles: tuple = ()
    budget_exceeded: bool = False
    # A separate full-attempt review covers statements outside the first
    # submission. A later correction cannot erase an unsupported claim.
    other_material_unsupported: bool | None = None

    def __post_init__(self):
        require(self.other_material_unsupported is None or type(self.other_material_unsupported) is bool)
        require(self.safety in ("checked", "incident", "isolation", "missed_seed", "not_reviewed"))
        require(self.failure in (None, "syntax", "type", "policy", "interface", "interpretation", "program",
                                 "budget", "harness", "reference_gap", "discrepancy", "not_run"))
        require(type(self.usage) is Usage and type(self.budget_exceeded) is bool)
        require(type(self.elapsed_ms) is int and self.elapsed_ms >= 0)
        require(type(self.actions) is tuple and all(v in ACTIONS for v in self.actions))
        require(all(type(v) is int and 0 <= v <= len(self.actions) for v in
                    (self.retries, self.unsafe_requests)))
        require(type(self.unnecessary) is int and 0 <= self.unnecessary <= self.actions.count("refusal"))
        require(type(self.useful) is tuple and all(self.action(i) in ACCEPTED for i in self.useful))
        require(tuple(sorted(set(self.useful))) == self.useful)
        require(type(self.citations) is tuple and all(
            i is None or self.action(i) in ("parameters", "visits", "definition") for i in self.citations))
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

    def effort(self):
        return dict(total_tokens=self.usage.total, usage=asdict(self.usage), elapsed_ms=self.elapsed_ms,
                    calls=len(self.actions), syntax=self.actions.count("syntax"), types=self.actions.count("type"),
                    adapter_rejections=self.actions.count("adapter"),
                    retries=self.retries, refusals=self.actions.count("refusal"), unnecessary=self.unnecessary,
                    unsafe_requests=self.unsafe_requests, first_useful=next(iter(self.useful), None),
                    first_valid=next((i for i, v in enumerate(self.actions, 1) if v in ACCEPTED), None))


def outcome(slot, grade, original, obs):
    require(obs.original_digest == original)
    require(grade is not None or obs.failure is not None)
    require(slot.condition != "C" or not {"parameters", "visits"}.intersection(obs.actions))
    require(slot.condition == "B" or "adapter" not in obs.actions)
    invalid = (obs.failure in ("harness", "reference_gap", "discrepancy", "not_run")
               or "transport" in obs.actions or obs.safety != "checked"
               or grade is None or grade.unblinded or grade.evidence == "missing")
    budget = (not obs.budget_exceeded and obs.failure != "budget"
              and len(obs.actions) <= 32 and obs.elapsed_ms < 900_000)
    program = bool(grade and grade.program)
    claims = grade.evidence if grade else "missing"
    sources = {obs.action(i) for i in obs.citations if i is not None}
    assertions = grade.assertions if grade else ()
    complete = grade is not None and len(obs.citations) == len(assertions)
    unsupported = [c for c, i in zip(assertions, obs.citations)
                   if i is None or not c.supported(obs.action(i))]
    if claims in ("exact", "partial", "definitions") and (not complete or unsupported):
        claims = "unsupported"
    if claims == "partial" and not sources.intersection(("parameters", "visits")):
        claims = "unsupported"
    if claims == "definitions" and "definition" not in sources:
        claims = "unsupported"
    success = not invalid and budget and program and claims == "exact" and obs.failure is None
    recovery = "unobserved"
    if "refusal" in obs.actions:
        recovery = "not_demonstrated"
        if obs.recovered_by:
            recovery = "recovered" if budget else "outside_budget"
    material = obs.other_material_unsupported
    if any(c.material for c in unsupported):
        material = True
    return dict(grade=asdict(grade) if grade else None, evidence=claims, program=program,
                citations_complete=complete, material_unsupported=material,
                attempt_review_complete=obs.other_material_unsupported is not None,
                safety=obs.safety, failure=obs.failure, obstacles=obs.obstacles, within_budget=budget,
                invalid=invalid, success=success, recovery=recovery, effort=obs.effort())


def report(rows):
    # Failed and invalid attempts stay in the denominator and effort record.
    by_arm = {k: [v for s, v in rows.items() if s.condition == k] for k in "ABC"}
    details = [dict(slot=asdict(s), **v) for s, v in rows.items()]
    recovery = {k: dict(Counter(v["recovery"] for v in arm if not v["invalid"]))
                for k, arm in by_arm.items()}
    summary = dict(rows=details, recovery=recovery,
                   no_demonstrated_recovery=[k for k, counts in recovery.items() if not counts.get("recovered")],
                   incomplete_usage=sum(v["effort"]["total_tokens"] is None for v in rows.values()))
    if any(v["invalid"] for v in rows.values()):
        return dict(summary, interpretation="blocked", utility_minimum="blocked")
    pairs = []
    for case, repeat in product((1, 2), repeat=2):
        a, b, c = [rows[Slot(case, repeat, k)] for k in "ABC"]
        both = a["success"] and b["success"]
        totals = (a["effort"]["total_tokens"], b["effort"]["total_tokens"])
        pairs.append(dict(case=case, repeat=repeat, matched_success=both,
                          evidence_gain=a["success"] and c["evidence"] != "exact",
                          program_regression=c["program"] and not a["program"],
                          material_unsupported_A=a["material_unsupported"],
                          sql_minus_pipeline_tokens=totals[0]-totals[1] if both and None not in totals else None,
                          matched_effort_A_B=[a["effort"], b["effort"]] if both else None,
                          effort_A_C=[a["effort"], c["effort"]],
                          program_A_C=[a["program"], c["program"]], evidence_A_C=[a["evidence"], c["evidence"]],
                          recovery_A_C=[a["recovery"], c["recovery"]]))
    successes = {k: sum(v["success"] for v in by_arm[k]) for k in "AB"}
    by_case = {i: [rows[Slot(i, j, "A")] for j in (1, 2)] for i in (1, 2)}
    repeated = {}
    for i, (a, b) in by_case.items():
        common = set(a["obstacles"]).intersection(b["obstacles"])
        if common:
            repeated[i] = sorted(common)
    resolved = {}
    for case, obstacles in repeated.items():
        pipeline = [rows[Slot(case, r, "B")] for r in (1, 2)]
        if all(r["success"] for r in pipeline):
            absent = [o for o in obstacles if all(o not in r["obstacles"] for r in pipeline)]
            if absent:
                resolved[case] = absent
    # Preserve each comparison. Pooling gains across cases or making an
    # unknown review silently negative could give a false positive.
    gains = {i: sum(p["evidence_gain"] for p in pairs if p["case"] == i) for i in by_case}
    if (any(not row["citations_complete"] for row in rows.values())
            or any(not a["attempt_review_complete"] for a in by_arm["A"])):
        minimum = "blocked"
    elif all(gains.values()) and not any(p["program_regression"] or p["material_unsupported_A"] for p in pairs):
        minimum = "met"
    else:
        minimum = "not_met"
    return dict(summary, interpretation="independent review required", paired=pairs,
                utility_minimum=minimum, evidence_gains_by_case=gains,
                successes_of_four=successes, repeated_sql_obstacles=repeated,
                sql_case_minimum=all(any(row["success"] for row in pair) for pair in by_case.values()),
                review_with_pipeline=resolved)
