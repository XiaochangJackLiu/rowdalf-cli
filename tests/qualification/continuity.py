"""One authenticated audience and a single admitted cut, even on competing requests."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
from threading import Event
import unittest
from unittest.mock import patch

from controls import BOOK, DENIAL, REVIEW, SUCCESS, VISITS, scans
from driver import Audience, Blocked
from install import sha


class Continuity(unittest.TestCase):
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
                    heads.append(call["head"])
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
                    pending = a.ticket(VISITS)
                    self.assertEqual(a.worker(VISITS, pending), DENIAL)
                    if stage == "deliver":
                        proof = a.approval(pending, "compute")
                        self.assertEqual(a.worker(VISITS, pending, review=proof), DENIAL)
                    self.assertEqual(a.records()[-1], "Connected")
                    approved = a.approval(pending, stage)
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
