"""One local synthetic audience. All controller state is outside the agent view.

This driver simulates the trusted service for public controls. Its co-located
fixture, signer and reviewer accounts cannot certify live deployment isolation.
"""
import contextlib
import fcntl
import json
import os
from pathlib import Path
import select
import signal
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import tomllib
import uuid

from fixtures import ROOT
from install import digest, sha, sign
from watchdog import watchdog

if not __debug__:
    raise RuntimeError("Private qualification requires Python assertions")

WORKSPACE = "managed-lab-1"
DEFINITION = (ROOT / "docs/design/DS-00016-variable-classification.md").read_text().split(
    "## Synthetic ADLB policy v1", 1)[1].split("```toml\n", 1)[1].split("```", 1)[0]
CLEAN = dict(floor=0, exposure=False, verified=True)
DENIED = b'{"error":"denied","version":2}\n'
ORGANIZATION = """epoch = 1
template = "qualification"
collections = { labs = ["ADLB"] }
formats = ["rds", "dataset_json", "xpt_v5", "xpt_v8", "sas7bdat"]
standard_fields = false
extra = ["ADLB.PARAMCD", "ADLB.PARAM", "ADLB.AVISIT", "ADLB.AVISITN"]
compute = ["ADLB.PARAMCD", "ADLB.PARAM", "ADLB.AVISIT", "ADLB.AVISITN"]
"""


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def proof(key, prefix, data):
    payload = encode(data)
    return dict(payload=payload, signature=sign(key, prefix + payload.encode()))


def write_secure(path, data, *, exclusive=False):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as fp:
        fp.write(data)
        fp.flush()
        os.fsync(fp.fileno())
    if exclusive:
        # Link a complete, synced file into the namespace exactly once.
        # A racing writer cannot replace an already persisted ticket.
        try:
            os.link(fp.name, path)
        finally:
            os.unlink(fp.name)
    else:
        os.replace(fp.name, path)
    fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class Blocked(RuntimeError):
    """A worker exited without handing a payload to the test controller."""


class Audience:
    def __init__(self, work, variant="public_adlb", suffix="json", policy=DEFINITION,
                 organization=ORGANIZATION, *, comparison=None):
        os.umask(0o077)
        # The identity checked below must be the one used to select bytes.
        # Paths and str subclasses can compare differently from their format.
        assert type(variant) is str and type(suffix) is str
        self.work = work
        self.binary = work / "installed/rowdalf"
        manifest = json.loads((work / "manifest.json").read_bytes())
        query = tomllib.loads(policy)["query"]
        self.binding = query["binding"]
        self.dataset = self.binding["dataset"].lower()
        assert self.dataset in ("adlb", "adae")
        input_name = f"{variant}/{self.dataset}.{suffix}"
        assert input_name in manifest["inputs"]
        self.comparison = self._original_comparison = comparison
        from casebook import MEMBERS
        protected = {f"{name}/adlb.json" for pair in MEMBERS for name in pair}
        if comparison is None:
            assert input_name not in protected
            assert manifest["inputs"][input_name] not in {
                manifest["inputs"][name] for name in protected.intersection(manifest["inputs"])}
        else:
            from comparison import Preflight, Supervised
            assert "comparison" in manifest and type(comparison) in (Preflight, Supervised)
            assert input_name in protected and variant in MEMBERS[comparison.assignment.slot.case-1]
            assert work == comparison.cases.work and policy == comparison.assignment.policy()
            comparison.reserve(self, variant)
        self.binary_hash = manifest["binary"]
        assert digest(self.binary) == self.binary_hash
        assert digest(work / "installed/SKILL.md") == manifest["skill"]
        self.base = Path(tempfile.mkdtemp(dir=work, prefix="audience-"))
        self.root = self.base / "account"
        self.external = self.base / "supervisor"
        self.external.mkdir()
        self.checkpoint = self.external / "head.json"
        self.interlock = self.external / "dispatch.json"
        self.injected_stop = None
        self.suspended = self.external / "suspended"
        self.fence = self.external / "writer.lock"
        self.enrollment = str(uuid.uuid4())
        initial = dict(revision=0, chain=sha(("rowdalf-ledger-v1/" + self.enrollment).encode()))
        self.commit_head(initial)
        write_secure(self.interlock, encode(dict(ready=initial)).encode(), exclusive=True)
        self.supervisor = work / "private/supervisor.pem"
        self.reviewer = work / "private/reviewer.pem"
        self.workspace = self.root / "workspaces" / WORKSPACE
        lab = self.workspace / "collections/labs"
        lab.mkdir(parents=True)
        self.worker_seconds = min(10, query["limits"]["seconds"])
        assert type(self.worker_seconds) is int and self.worker_seconds > 0
        fixture = work / manifest["fixture_root"] / input_name
        self.file = lab / (self.dataset + "." + suffix.split(".")[-1])
        # Publish and sync the entire synthetic file before binding identity.
        write_secure(self.file, fixture.read_bytes(), exclusive=True)
        assert digest(self.file) == manifest["inputs"][input_name]
        uid = os.geteuid()
        (self.root / "config.toml").write_text(
            f"organization=true\n[workspaces.{WORKSPACE}]\nuid={uid}\nmanaged=true\n")
        (self.root / "organization.toml").write_text(organization + "\n" + policy)
        (self.root / "clinical.toml").write_text("epoch=1\n")
        self.assurance = dict(profile="routine", assertion="routine-schedule",
                              declarations=dict(query["roles"]), channels_safe=True,
                              prior_history=True, authorized_schedule=True, parameter_absence=True,
                              guaranteed_support=2, content=True, linkage=True,
                              review_available=False, computation=CLEAN.copy(), combined=CLEAN.copy())
        self.deployment = dict(
            uid=uid, root=str(self.root), enrollment=self.enrollment,
            working_bytes=query["limits"]["working_bytes"],
            inventory=sha(b"rowdalf-v2/empty-synthetic-inventory"),
            config=digest(self.root / "config.toml"),
            organization=digest(self.root / "organization.toml"),
            clinical=digest(self.root / "clinical.toml"), fixture=self.file.name,
            content=digest(self.file), binding=self.binding, assurance=self.assurance,
            expires=int(time.time()) + 1800)
        self.authority = None
        self.snapshot = None
        self.trace = []
        self.deadlines = {}
        self.connect()

    def connect(self):
        if hasattr(self, "receiver"):
            self.receiver.close()
            self.endpoint.close()
        self.recipient = str(uuid.uuid4())
        self.receiver, self.endpoint = socket.socketpair()

    def live(self, ticket):
        return self.inactive_reason(ticket) is None

    def inactive_reason(self, ticket):
        """Private supervisor diagnostic. No ticket fields or clocks go on the wire."""
        if self.comparison is not None:
            self.comparison.check()
        # A restarted supervisor has neither this connection nor its deadline.
        # Unexpected inbound bytes also terminate this one-way recipient.
        if self.recipient != ticket["recipient"]:
            return "recipient changed"
        if not time.time() < ticket["until"]:
            return "ticket expired"
        deadline = self.deadlines.get(ticket["submission"])
        if deadline is None:
            return "deadline missing"
        if not time.monotonic() < deadline:
            return "deadline elapsed"
        if select.select([self.endpoint], [], [], 0)[0]:
            return "recipient unavailable"
        return None

    def close(self):
        self.receiver.close()
        self.endpoint.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    @property
    def head(self):
        return json.loads(self.checkpoint.read_bytes())

    def commit_head(self, head):
        write_secure(self.checkpoint, encode(head).encode())

    def enroll(self):
        assert self.authority is None and self.head["revision"] == 0
        msg = self.worker(None, None)
        assert msg["head"] == self.head
        self.resources = msg["resources"]
        fields = {"peak", "mapped", "cap"}
        if sys.platform == "darwin":
            fields.update(("rust_heap", "sqlite_heap"))
            size = self.deployment["working_bytes"] // 8
            assert self.resources["rust_heap"] == size * 6 and self.resources["sqlite_heap"] == size
            assert self.resources["mapped"] is None and self.resources["cap"] is None
        assert set(self.resources) == fields
        assert 0 < self.resources["peak"] <= self.deployment["working_bytes"]
        self.authority, self.snapshot = msg["authority"], msg["snapshot"]

    def ticket(self, data, submission=None, *, conversation="test-session", test_claims=None):
        with self.fence.open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            return self._publish(data, submission, conversation, test_claims)

    def _publish(self, data, submission, conversation, test_claims):
        if self.comparison is not None:
            self.comparison.check()
            assert (test_claims is None and submission is None
                    and conversation == self.comparison.assignment.attempt)
        key = str(uuid.UUID(submission)) if submission is not None else str(uuid.uuid4())
        ticket = dict(submission=key, caller=self.binding["principal"],
                      recipient=self.recipient, until=int(time.time()) + 120,
                      conversation=conversation, audience=self.binding["audience"],
                      family=self.binding["family"], cut=self.binding["cut"],
                      authority=self.authority, snapshot=self.snapshot, request=sha(data.encode()))
        assert self.authority and self.snapshot
        # A separate simulated identity may attempt a request in negative
        # controls. These claims never come from the agent envelope.
        if test_claims:
            assert test_claims.keys() <= {"caller", "authority", "snapshot", "cut", "family", "audience"}
            ticket.update(test_claims)
        path = self.external / key
        try:
            write_secure(path, encode(ticket).encode(), exclusive=True)
        except FileExistsError:
            saved = json.loads(path.read_bytes())
            # Keep the original deadline and live recipient even after restart.
            if saved != dict(ticket, until=saved["until"], recipient=saved["recipient"]):
                raise Blocked("persisted ticket mismatch") from None
            return saved
        self.deadlines[key] = time.monotonic() + 120
        return ticket

    def approval(self, ticket, stage, **changes):
        assert self.comparison is None
        record = dict(authorization=str(uuid.uuid4()), reviewer="independent-test-reviewer",
                      reason="Synthetic single-use control", stage=stage,
                      submission=ticket["submission"], head=self.head,
                      expires=int(time.time()) + 120, approve=True)
        record.update(changes)
        return proof(self.reviewer, b"rowdalf.review.v1\n", record)

    def records(self):
        path = self.root / "state/audience.sqlite3"
        with contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            return [json.loads(row[0]) for row in db.execute(
                "SELECT record FROM history ORDER BY revision")]

    def ask(self, request, **options):
        data = request if isinstance(request, str) else encode(request)
        return self.worker(data, self.ticket(data), **options)

    def _supervised(self, deployment):
        from comparison import Supervised
        supervised = type(self._original_comparison) is Supervised
        try:
            assert self.comparison is self._original_comparison
            assert ("assessment" in deployment) == supervised
            if supervised:
                self.comparison.verify_study(self, deployment)
            return supervised
        except BaseException:
            if supervised:
                self._original_comparison.slots.halted = True
            raise

    def worker(self, data, ticket, *, review=None, interrupt=False, finding=None, fault=None,
               operation=None, test_binding=None, expected_summary=None, allocation_abort=False):
        self._supervised(self.deployment)
        if allocation_abort:
            assert (sys.platform == "darwin" and interrupt and data is not None
                    and ticket is not None and self.comparison is None)
        if self.comparison is not None:
            self.comparison.check()
            assert (review is None and not interrupt and finding is None and fault is None
                    and operation is None and test_binding is None)
            assert (self.recipient == self.comparison.assignment.recipient
                    and self.deployment["assurance"] == self.comparison.record()["assurance"])
            assert (data is None and ticket is None and self.authority is None or
                    data is not None and ticket["conversation"] == self.comparison.assignment.attempt)
        with self.fence.open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if (self.suspended.exists() or not self.interlock.is_file()
                    or json.loads(self.interlock.read_bytes()) != dict(ready=self.head)):
                raise Blocked("installation suspended or dispatch unresolved")
            if ticket is not None:
                path = self.external / str(uuid.UUID(ticket["submission"]))
                saved = path.read_bytes() if path.is_file() else None
                if saved != encode(ticket).encode():
                    raise Blocked("dispatch differs from persisted ticket")
                ticket = json.loads(saved)
                if data is None or ticket["request"] != sha(data.encode()):
                    raise Blocked("payload differs from persisted request")
            self.trace = []
            self.summaries = []
            self.reconsidered = []
            self.injected_stop = None
            if operation is None:
                operation = ("enroll" if data is None else
                             "exercise_adverse_events" if self.dataset == "adae" else "submit")
            call = dict(operation=operation, deployment=self.deployment,
                        head=self.head, ticket=ticket, request=data, review=review,
                        interrupt=interrupt)
            if allocation_abort:
                call["allocation_abort"] = True
            if test_binding:
                assert data is not None and test_binding.keys() <= {
                    "workspace", "principal", "cut", "family", "epoch", "audience"}
                call["deployment"] = dict(self.deployment, binding=dict(self.binding, **test_binding))
            # Persist before starting the worker. An uncertain exit, including
            # a lost suspension request, cannot be erased by a local restore.
            frozen = encode(call).encode()
            pending = dict(previous=self.head, call=sha(frozen))
            write_secure(self.interlock, encode(pending).encode())
            parent, child = socket.socketpair()
            with parent, child:
                assessment = (expected_summary if self.comparison is not None else dict(finding or CLEAN))
                result = self._invoke(parent, child, frozen, fault, assessment)
            if not self.suspended.exists():
                write_secure(self.interlock, encode(dict(ready=self.head)).encode())
            return result

    def _invoke(self, parent, child, frozen_call, fault, finding):
        # The controller sees the complete worker stream. It refuses stray bytes
        # and keeps diagnostic channels away from any simulated recipient.
        started = time.monotonic()
        call = json.loads(frozen_call)
        if sha(frozen_call) != json.loads(self.interlock.read_bytes())["call"]:
            raise Blocked("dispatch no longer matches outstanding operation")
        deadline = started + self.worker_seconds
        result = None
        frozen = None
        rejection = None
        session = ""
        nonces = set()
        workspace = call["deployment"]["binding"]["workspace"]
        supervised = self._supervised(call["deployment"])
        flag = "--assessment-workspace" if supervised else "--workspace"
        domain = "rowdalf.assessment.v1" if supervised else "rowdalf.private.v1"
        prefix = []
        if self.comparison is not None and sys.platform == "darwin":
            from worker import sandbox
            profile = self.comparison.cases.manifest["comparison"]["profile"]
            prefix = sandbox(self.binary, self.root, self.workspace, profile)
        with subprocess.Popen([*prefix, self.binary, flag, workspace], stdin=child,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              cwd=self.work / "installed", env={"LANG": "C"}) as proc, watchdog(proc, deadline):
            child.close()
            try:
                with parent.makefile("rb") as reader:
                    while True:
                        parent.settimeout(max(0.01, deadline - time.monotonic()))
                        line = reader.readline(8192)
                        if not line:
                            break
                        event = json.loads(line)
                        if event.get("action") == "initialization_failed":
                            assert (call["operation"] == "enroll" and result is None
                                    and set(event) == {"action", "stage"} and self.trace == ["open"])
                            assert event["stage"] in {"initialize", "resolve", "fields", "identity",
                                                      "input", "schema", "descriptor", "sas_metadata",
                                                      "registration"}
                            self.trace.append(event["stage"])
                            continue
                        if event.get("action") == "enrolled":
                            assert (call["operation"] == "enroll" and result is None
                                    and self.trace == ["open", "advance"])
                            result = event
                            continue
                        if event.get("action") in ("response", "evaluator_only"):
                            # Enrollment can never emit a query payload, even
                            # when it ends in a refusal or is interrupted.
                            assert call["operation"] != "enroll"
                            if event["action"] == "evaluator_only":
                                if isinstance(call["operation"], dict):
                                    assert set(call["operation"]) == {"exercise_ancestor"}
                                    assert event["status"] == 3
                                else:
                                    assert call["operation"] == "exercise_adverse_events"
                            elif self.dataset == "adae":
                                assert event["status"] == 3
                            assert result is None and 0 < event["length"] <= 1 << 20
                            if fault == "during_write":
                                self.injected_stop = fault
                                proc.kill()
                                break
                            buf = reader.read(event["length"])
                            assert len(buf) == event["length"]
                            if event["status"] != 3:
                                assert sha(buf) == frozen
                                if not self.live(call["ticket"]):
                                    raise Blocked("original recipient disconnected")
                            else:
                                assert buf == DENIED
                            result = event["status"], buf
                            continue
                        assert event["domain"] == domain
                        assert event["session"] == session
                        nonce = str(uuid.UUID(event["challenge"]))
                        assert nonce not in nonces
                        nonces.add(nonce)
                        command = event["command"]
                        action = command["action"]
                        rejection = None
                        if result is not None:
                            assert result == (3, DENIED)
                            assert (action in ("advance", "suspend") or
                                    command.get("phase") == "confirm_hold")
                        self.trace.append(command.get("phase", action))
                        if action == "open":
                            assert command["binary"] == self.binary_hash
                            assert command["workspace"] == workspace
                            assert not event["session"] and len(nonces) == 1
                            answer = call
                        elif action == "suspend":
                            if fault == "lost_suspension_request":
                                # Drop the request before processing it. The worker
                                # has already synced its local suspension marker.
                                proc.kill()
                                break
                            write_secure(self.suspended, encode(self.head).encode())
                            if fault == "lost_suspension":
                                proc.kill()
                                break
                            answer = True
                        elif action == "advance":
                            previous, next_head = command["previous"], command["next"]
                            assert previous == self.head
                            assert next_head["revision"] == previous["revision"] + 1
                            if fault == "lost_checkpoint":
                                proc.kill()
                                break
                            self.commit_head(next_head)
                            answer = True
                        elif action in ("verify", "assess"):
                            assert command["head"] == self.head
                            ticket = call["ticket"]
                            assert command["recipient"] == ticket["recipient"]
                            assert command["until"] == ticket["until"]
                            phase = command.get("phase", action)
                            if phase == "reconsider":
                                self.reconsidered.append(command["wire"])
                            if phase == "commit":
                                frozen = command["wire"]
                            if phase in ("handoff", "confirm_hold"):
                                assert command["wire"] == frozen
                            if phase == "confirm_hold":
                                assert result == (3, DENIED)
                            if fault == phase:
                                self.injected_stop = fault
                                proc.kill()
                                break
                            if callable(fault):
                                fault(phase)
                            # Preserve the actual supervisor decision privately. Checking
                            # again after the worker exits could misattribute a later expiry.
                            inactive = "suspended" if self.suspended.exists() else self.inactive_reason(ticket)
                            answer = inactive is None and fault != "reject:" + phase
                            if action == "verify" and phase in ("handoff", "confirm_hold") and inactive:
                                rejection = f"supervisor rejected {phase} ({inactive})"
                            if fault == "reject:" + phase:
                                self.injected_stop = fault
                            if action == "assess":
                                self.summaries.append(command["summary"])
                                if self.comparison is not None:
                                    assert answer
                                    answer = self.comparison.finding(command["summary"], finding)
                                else:
                                    answer = finding if answer else dict(CLEAN, verified=False)
                        else:
                            raise AssertionError("unknown protected operation")
                        key = self.reviewer if fault == "wrong_key" else self.supervisor
                        signed = proof(key, line, answer)
                        if action == "open":
                            assert signed["payload"].encode() == frozen_call
                        wire = encode(signed).encode() + b"\n"
                        if action == "open":
                            session = sha(line + wire)
                        if time.monotonic() >= deadline:
                            raise TimeoutError("private worker exceeded its deadline")
                        parent.sendall(wire)
                stdout, stderr = proc.communicate(timeout=max(0.01, deadline - time.monotonic()))
                if call.get("allocation_abort"):
                    assert proc.returncode == -signal.SIGABRT and result is None
                    assert not stdout and b"memory allocation" in stderr
                    raise Blocked("worker allocation aborted")
                assert not stdout and not stderr, "unexpected secondary channel"
                if proc.returncode or result is None:
                    if rejection:
                        raise Blocked(rejection)
                    raise Blocked(f"worker withheld response after {self.trace}")
                if time.monotonic() > deadline:
                    raise Blocked("worker deadline")
                return result
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
