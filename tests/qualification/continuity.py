"""One authenticated audience and a single admitted cut, even on competing requests."""
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
from pathlib import Path
import sys
from threading import Event
import unittest
import uuid
from unittest.mock import patch

from controls import BOOK, DENIAL, REVIEW, SUCCESS, VISITS, scans
from driver import Audience, Blocked, write_secure
from install import sha


class Continuity(unittest.TestCase):
    def test_mutating_the_original_ticket_after_freeze_cannot_change_signed_claims(self):
        with Audience(WORK) as a:
            a.enroll()
            ticket = a.ticket(VISITS)
            persisted = ticket.copy()
            original = a._invoke

            def change_after_check(*args):
                ticket["conversation"] = "late-replacement"
                return original(*args)

            with patch.object(a, "_invoke", change_after_check):
                self.assertEqual(a.worker(VISITS, ticket), SUCCESS)
            self.assertEqual(a.records()[-2]["Reserve"]["ticket"], persisted)
            self.assertRaises(Blocked, a.worker, VISITS, ticket)

    def test_identical_retry_cannot_see_ticket_before_deadline(self):
        with Audience(WORK) as a:
            a.enroll()
            key = str(uuid.uuid4())
            published, retrying = Event(), Event()

            def overlap(path, *args, **kwargs):
                write_secure(path, *args, **kwargs)
                if path.name == key:
                    with a.fence.open("a") as reader:
                        self.assertRaises(BlockingIOError, fcntl.flock, reader,
                                          fcntl.LOCK_EX | fcntl.LOCK_NB)
                    published.set()
                    self.assertTrue(retrying.wait(timeout=5))

            def retry():
                self.assertTrue(published.wait(timeout=5))
                retrying.set()
                ticket = a.ticket(VISITS, key)
                self.assertTrue(a.live(ticket))
                return ticket

            with patch("driver.write_secure", overlap), ThreadPoolExecutor(2) as pool:
                initial = pool.submit(a.ticket, VISITS, key)
                repeated = pool.submit(retry)
                self.assertEqual(initial.result(), repeated.result())
            self.assertEqual(a.worker(VISITS, repeated.result()), SUCCESS)
            self.assertEqual(a.worker(VISITS, initial.result()), DENIAL)
            self.assertEqual(scans(a), 1)

    def test_one_history_across_signed_principals_aliases_and_cuts(self):
        # These are simulated authenticated identities under one supervisor.
        # The second principal is outside the binding. No new release or
        # independently initialized ledger is permitted for that identity.
        for reverse in (False, True):
            with self.subTest(reverse=reverse), Audience(WORK) as a:
                a.enroll()
                admitted = a.ticket(VISITS)
                foreign = a.ticket(VISITS, conversation="another-session", test_claims=dict(
                    caller="other-user", cut="locked-input-2", authority="alias-authority"))
                args = [(admitted, {}), (foreign, dict(test_binding=dict(
                    principal="other-user", workspace="alias", cut="locked-input-2")))]
                expected = [SUCCESS, DENIAL]
                if reverse:
                    args.reverse()
                    expected.reverse()
                entered, competing = Event(), Event()
                heads = []
                original = a._invoke

                def overlap(parent, child, call, *extra):
                    heads.append(json.loads(call)["head"])
                    if len(heads) == 1:
                        entered.set()
                        self.assertTrue(competing.wait(timeout=5))
                    return original(parent, child, call, *extra)

                def submit(i):
                    ticket, options = args[i]
                    if i:
                        self.assertTrue(entered.wait(timeout=5))
                        competing.set()
                    return a.worker(VISITS, ticket, **options)

                with patch.object(a, "_invoke", overlap), ThreadPoolExecutor(2) as pool:
                    self.assertEqual(list(pool.map(submit, [0, 1])), expected)
                records = a.records()
                self.assertEqual([h["revision"] for h in heads], [1, 2 if reverse else 3])
                self.assertEqual(len(records), 4)
                self.assertEqual(a.head["revision"], 4)
                self.assertEqual(scans(a), 1)
                denial = records[1 if reverse else 3]["Denial"]
                self.assertEqual(denial["ticket"], foreign)
                self.assertEqual(denial["reason"], "stale")
                self.assertEqual(denial["response_digest"], sha(DENIAL[1]))
                self.assertFalse(denial["receipt"]["scan_started"])
                self.assertFalse(denial["trusted_binding"])
                self.assertFalse((a.root / "workspaces/alias").exists())
                a.connect()
                a.deadlines.clear()
                recovered = a.ticket(VISITS, submission=admitted["submission"])
                self.assertEqual(recovered, admitted)
                self.assertEqual(a.worker(VISITS, recovered), DENIAL)
                self.assertEqual(scans(a), 1)
                self.assertEqual(a.ask(VISITS), SUCCESS)
                self.assertEqual(scans(a), 2)
                self.assertEqual(a.head["revision"], 7)

    def hold(self, a, stage):
        pending = a.ticket(VISITS)
        self.assertEqual(a.worker(VISITS, pending), DENIAL)
        if stage == "deliver":
            proof = a.approval(pending, "compute")
            self.assertEqual(a.worker(VISITS, pending, review=proof), DENIAL)
        self.assertEqual(a.records()[-1], "Connected")
        return pending, a.approval(pending, stage)

    def test_changed_binding_alone_blocks_the_original_approval(self):
        # No intervening submission. The reviewer signed this exact live
        # ticket at the current head. Vary one trusted scope attribute only.
        for stage in ("compute", "deliver"):
            for change in (dict(audience="new-group"), dict(cut="next-cut"), dict(epoch=2)):
                with self.subTest(stage=stage, change=change), Audience(WORK, policy=REVIEW) as a:
                    a.assurance["review_available"] = True
                    a.enroll()
                    ticket, proof = self.hold(a, stage)
                    before = a.records()
                    head = a.head
                    claim = json.loads(proof["payload"])
                    self.assertEqual(claim["head"], head)
                    self.assertEqual(claim["submission"], ticket["submission"])
                    self.assertTrue(a.live(ticket))
                    self.assertEqual(scans(a), int(stage == "deliver"))
                    self.assertEqual(a.worker(VISITS, ticket, review=proof, test_binding=change), DENIAL)
                    self.assertEqual(a.head["revision"], head["revision"] + 1)
                    self.assertEqual(a.records()[:-1], before)
                    refusal = a.records()[-1]["Denial"]
                    self.assertEqual(refusal["ticket"], ticket)
                    self.assertEqual(refusal["reason"], "stale")
                    self.assertFalse(refusal["trusted_binding"])
                    self.assertFalse(refusal["receipt"]["scan_started"])
                    self.assertEqual(refusal["response_digest"], sha(DENIAL[1]))
                    self.assertFalse(set(a.trace) & {"compute", "assess", "reconsider", "handoff"})
                    self.assertEqual(scans(a), int(stage == "deliver"))
                    self.assertFalse(any(r[k]["spent"] == claim for r in a.records()
                                         for k in ("Reserve", "Finish") if k in r))

    def test_second_binding_cannot_reset_or_reuse_a_held_decision(self):
        for stage in ("compute", "deliver"):
            for change in (dict(cut="next-cut"), dict(workspace="alias"),
                           dict(principal="other-user"), dict(audience="new-group"), dict(epoch=2)):
                with self.subTest(stage=stage, change=change), Audience(WORK, policy=REVIEW) as a:
                    a.assurance["review_available"] = True
                    a.enroll()
                    first = a.ticket(VISITS)
                    self.assertEqual(a.worker(VISITS, first), DENIAL)
                    self.assertEqual(a.worker(VISITS, first, review=a.approval(first, "compute")), DENIAL)
                    self.assertEqual(a.worker(VISITS, first, review=a.approval(first, "deliver")), SUCCESS)
                    self.assertEqual(a.ask(BOOK["pilot.subject"]["request"]), DENIAL)
                    pending, approved = self.hold(a, stage)
                    before, prior = a.head, a.records()
                    self.assertEqual(scans(a), 1 + int(stage == "deliver"))
                    claims = {k: v for k, v in change.items() if k in ("audience", "cut")}
                    if "principal" in change:
                        claims["caller"] = change["principal"]
                    t = a.ticket(VISITS, test_claims=claims)
                    self.assertEqual(a.worker(VISITS, t, test_binding=change), DENIAL)
                    self.assertEqual(a.head["revision"], before["revision"] + 1)
                    self.assertEqual(a.records()[:-1], prior)
                    self.assertEqual(a.records()[-1]["Denial"]["reason"], "stale")
                    self.assertEqual(a.worker(VISITS, pending, review=approved), DENIAL)
                    self.assertEqual(a.records()[-1]["Denial"]["reason"], "review_closed")
                    a.connect()
                    a.deadlines.clear()
                    self.assertEqual(a.worker(VISITS, pending, review=approved), DENIAL)
                    self.assertEqual(scans(a), 1 + int(stage == "deliver"))
                    self.assertEqual(sum("Enroll" in e for e in a.records()), 1)
                    self.assertRaises(Blocked, a.worker, None, None)
                    self.assertEqual(a.records()[:-3], prior)


if __name__ == "__main__":
    WORK = Path(sys.argv.pop(1)).resolve()
    unittest.main()
