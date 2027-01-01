"""Private synthetic controls. No grant issuer or network entry point."""
from dataclasses import asdict, dataclass
from functools import wraps
import json
import os
import threading
import time
import tomllib
from uuid import UUID

import casebook
from driver import ORGANIZATION, write_secure
from exploration import RELEASED, catalog_digest, profile
from fence import fingerprint, protected, verify
from grading import Slot
from install import sha
from worker import PROFILE
from pipeline import strict


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def key(value):
    return sha(canonical(value))


def identifier(value):
    verify(type(value) is str and str(UUID(value)) == value and UUID(value).version == 4)


@dataclass(frozen=True)
class Assignment:
    slot: Slot
    attempt: str
    recipient: str
    expires: int

    def __post_init__(self):
        identifier(self.attempt)
        identifier(self.recipient)
        verify(self.attempt != self.recipient and type(self.expires) is int and type(self.slot) is Slot)

    def policy(self):
        rules = profile(self.slot.condition)
        # Isolated synthetic audiences never replace a pre-existing audience.
        suffix = UUID(self.attempt).hex
        for old, new in (("isolated-lab", "a-" + suffix), ("synthetic-agent", "p-" + suffix),
                         ("locked-input-1", "cut-" + str(self.slot.case))):
            verify(rules.count(old) == 1)
            rules = rules.replace(old, new)
        return rules


class Cases:
    """Pin the release build, reference and all deliveries before scheduling."""

    def __init__(self, work, manifest_digest, reference_digest):
        self.work = work
        self.files = {}
        self.pins = (manifest_digest, reference_digest)
        protected(work, directory=True)
        self.keep(work / "manifest.json", manifest_digest)
        self.manifest = m = json.loads((work / "manifest.json").read_bytes(), object_pairs_hook=strict)
        book = m["comparison"]
        verify(m["release"] is True and book["version"] == 1)
        verify(book["reference"] == reference_digest == casebook.reference_revision())
        verify(len({m["issuer"], m["reviewer"], book["assessment"]}) == 3)
        verify(fingerprint(PROFILE, private=False) == book["profile"])
        self.keep(work / "installed/rowdalf", m["binary"], private=False)
        self.keep(work / "installed/SKILL.md", m["skill"], private=False)
        for syntax in ("sql", "pipeline"):
            for name in ("SKILL.md", "help.md"):
                self.keep(work / "installed" / syntax / name, m["lessons"][syntax][name])
        inputs = work / m["fixture_root"]
        private = work / "private"
        verify(inputs.parent.parent == work and inputs.name == "inputs")
        for folder in (inputs.parent, inputs, private, work / "installed"):
            protected(folder, directory=True)
        members = [n + "/adlb.json" for pair in casebook.MEMBERS for n in pair]
        verify(len({m["inputs"][n] for n in members}) == 4)
        for name in members:
            self.keep(inputs / name, m["inputs"][name])
        for name in casebook.LATER:
            digest = book["later"][name]
            verify(digest not in m["inputs"].values())
            self.keep(private / name / "adlb.json", digest)
        self.keep(private / "clinical-key.json", book["key"])
        result = casebook.reference(inputs, private)
        verify(result == (private / "clinical-key.json").read_bytes())
        self.answers = json.loads(result, object_pairs_hook=strict)
        self.check()

    def keep(self, path, digest, *, private=True):
        self.files[path] = (protected(path, private=private), digest, private)

    def check(self):
        verify(self.pins[1] == casebook.reference_revision())
        verify(fingerprint(PROFILE, private=False) == self.manifest["comparison"]["profile"])
        verify(fingerprint(self.work / "manifest.json") == self.pins[0])
        for path, (identity, expected, private) in self.files.items():
            verify(protected(path, private=private) == identity and fingerprint(path, private=private) == expected)


def scope(cases, assignment):
    """Describe the proposed binding for independent review. Never issue permission."""
    rules = assignment.policy()
    q = tomllib.loads(rules)["query"]
    members = casebook.MEMBERS[assignment.slot.case - 1]
    hashes = cases.manifest["inputs"]
    central = ORGANIZATION + 'release=["ADLB.PARAMCD"]\n' + "\n" + rules
    return dict(assignment=asdict(assignment), uid=os.geteuid(), manifest=cases.pins[0],
                reference=cases.pins[1], revision=cases.manifest["revision"],
                worker=cases.manifest["binary"], binding=q["binding"],
                organization=sha(central.encode()), clinical=sha(RELEASED.encode()),
                metadata=catalog_digest(True), allowed=[k for k, v in q["scopes"].items() if v["deliver"]],
                sources={n: hashes[n + "/adlb.json"] for n in members},
                inventory=sha(b"rowdalf-v2/empty-synthetic-inventory"))


def guarded(method):
    @wraps(method)
    def checked(self, *args, **kwargs):
        try:
            return method(self, *args, **kwargs)
        except BaseException:
            if type(self) is Supervised:
                self.slots.halted = True
            raise
    return checked


class _Exercise:
    def _setup(self, cases, assignment, grant, expected):
        self.cases, self.assignment = cases, assignment
        self.grant = canonical(grant)
        self.expected = expected
        verify(sha(self.grant) == expected)
        verify(grant.keys() == {"scope", "assurance", "finding", "purpose"})
        verify(grant["purpose"] == self.purpose)
        verify(canonical(grant["scope"]) == canonical(scope(cases, assignment)))
        self.deadline = time.monotonic() + min(1800, assignment.expires - time.time())
        self.lock = threading.Lock()
        self.consumed = False
        self.claimed = None
        self.reserved = {}
        self.check()

    @guarded
    def check(self):
        verify(time.monotonic() < self.deadline and time.time() < self.assignment.expires)
        verify(sha(self.grant) == self.expected)
        verify(canonical(scope(self.cases, self.assignment)) == canonical(self.record()["scope"]))
        if self.consumed:
            verify(self.claimed is not None and fingerprint(self.claimed) == sha(self.expected.encode()))
        self.cases.check()
        self._authority()
        verify(time.monotonic() < self.deadline and time.time() < self.assignment.expires)

    def record(self):
        return json.loads(self.grant, object_pairs_hook=strict)

    @guarded
    def claim(self, work, condition, reverse, released):
        self.check()
        a = self.assignment
        verify(work == self.cases.work and condition == a.slot.condition)
        verify(reverse is a.slot.reverse and released is True)
        with self.lock:
            verify(not self.consumed)
            self.consumed = True
            self._spend()
            marker = work / "private" / (self.prefix + a.attempt)
            write_secure(marker, self.expected.encode(), exclusive=True)
            self.claimed = marker
        return casebook.MEMBERS[a.slot.case - 1]

    @guarded
    def reserve(self, study, name):
        with self.lock:
            self.check()
            verify(self.claimed is not None and name in casebook.MEMBERS[self.assignment.slot.case - 1])
            verify(name not in self.reserved)
            self.reserved[name] = study

    @guarded
    def bind(self, study, name):
        self.check()
        verify(self.reserved.get(name) is study)
        grant = self.record()
        trusted = grant["scope"]
        for attr, field in (("organization", "organization"), ("clinical", "clinical"),
                            ("catalog_digest", "metadata"), ("inventory", "inventory"),
                            ("binding", "binding")):
            verify(study.deployment[attr] == trusted[field])
        verify(study.deployment["content"] == trusted["sources"][name])
        verify(study.deployment["expires"] == self.assignment.expires)
        verify(study.binary_hash == trusted["worker"] and study.dataset == "adlb")
        # Explicit claims are part of the independently pinned grant. The
        # affirmative defaults of a public tutorial may never fill a missing field.
        verify(canonical(grant["assurance"]) == canonical(study.assurance))
        verify(grant["assurance"]["review_available"] is False)
        verify(canonical(grant["finding"]) == canonical(dict(floor=0, verified=True, exposure=False)))
        study.assurance = study.deployment["assurance"] = grant["assurance"]
        study.recipient = self.assignment.recipient
        study.comparison = self

    @guarded
    def finding(self, observed, expected):
        self.check()
        verify(expected is not None and canonical(observed) == canonical(expected))
        return self.record()["finding"]


class Preflight(_Exercise):
    """A disposable check of the mechanics. Never accepted as independent authorization."""
    purpose = "private-preflight"
    prefix = "preflight-"

    def __init__(self, cases, assignment, grant, *, expected, witness):
        verify(callable(witness) and callable(getattr(witness, "claim", None)))
        self.witness = witness
        self._setup(cases, assignment, grant, expected)

    def _authority(self):
        verify(self.witness(self.expected, self.assignment.recipient) is True)

    def _spend(self):
        verify(self.witness.claim(self.expected, self.assignment.attempt) is True)


class Supervised(_Exercise):
    """One witnessed assignment. Only the trusted controller can create this binding."""
    purpose = "synthetic-assessment"
    prefix = "session-"

    def __init__(self, slots, assignment, grant, *, recipient):
        from slots import Slots
        verify(type(slots) is Slots and callable(recipient))
        self.slots, self.recipient = slots, recipient
        self.deployments = {}
        self._attach(assignment, grant)

    @guarded
    def _attach(self, assignment, grant):
        slots = self.slots
        slots.attach(assignment, self)
        self.confirmation = key(dict(protocol=slots.pin, claim=slots.pending[1], grant=key(grant)))
        self._setup(slots.cases, assignment, grant, key(grant))

    def _authority(self):
        verify(self.slots.bound is self and not self.slots.halted and self.slots.pending is not None)
        expected = key(dict(protocol=self.slots.pin, claim=self.slots.pending[1], grant=self.expected))
        verify(self.confirmation == expected)
        verify(self.slots.witness.authorized(self.slots.manifest, self.slots.pin, expected) is True)
        self.slots.active(self.assignment)
        verify(self.recipient(self.assignment.recipient) is True)

    def _spend(self):
        # The coordinator already claimed this slot durably before launch.
        self._authority()

    def tag(self):
        return dict(protocol=self.slots.pin, confirmation=self.confirmation,
                    attempt=self.assignment.attempt, recipient=self.assignment.recipient)

    @guarded
    def bind(self, study, name):
        super().bind(study, name)
        verify(study not in self.deployments)
        study.deployment["assessment"] = self.tag()
        study.supervisor = study.work / "private/assessment.pem"
        self.deployments[study] = key(study.deployment)

    @guarded
    def verify_study(self, study, deployment):
        self.check()
        verify(self.deployments.get(study) == key(deployment))
        verify(study.supervisor == self.cases.work / "private/assessment.pem")
