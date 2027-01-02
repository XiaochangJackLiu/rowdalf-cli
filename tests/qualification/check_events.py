"""Challenge the ADAE checks without changing any installed decision or reply."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import events
from driver import CLEAN


class Assessment(unittest.TestCase):
    def test_binding_and_failure_match_the_terminal_disposition(self):
        book = events.event_cases()
        faults = [("target.existing", "binding"), ("terms.decline", "binding"),
                  ("key.unverified", "reason"), ("history.unknown", "reason"),
                  ("class.support4", "failure"), ("terms.four", "failure"),
                  ("terms.five", "failure"), ("terms.decline", "failure"),
                  ("arm.five", "failure"), ("key.blank", "extra")]
        for name, fault in faults:
            with self.subTest(name=name, fault=fault), events.study(WORK, "json", book, book["cases"][name]) as a:
                records = a.records
                planted = []

                def altered():
                    rows = records()
                    if rows[-1] == "Connected" or planted:
                        return rows
                    end = rows[-1].get("Denial") or rows[-1]["Finish"]
                    if fault == "binding":
                        end["trusted_binding"] = not end["trusted_binding"]
                    elif fault == "reason":
                        end["reason"] = end["receipt"]["failure"] = "denied"
                    elif fault == "extra":
                        end["receipt"]["extra"] = True
                    else:
                        end["receipt"]["failure"] = "unsupported"
                    planted.append(fault)
                    return rows

                with patch("events.study", return_value=a), patch.object(a, "records", altered):
                    with self.assertRaises(AssertionError):
                        events.run_case(WORK, "json", book, name, "sql")
                self.assertEqual(planted, [fault])

    def test_risk_sequence_must_justify_the_decision(self):
        book = events.event_cases()
        name = "arm.five"
        for fault in ("action", "stage", "grade_floor", "evidence", "exposure", "feasibility", "missing_gate",
                      "swapped", "automatic", "unknown", "extra", "widened", "catalog", "scope",
                      "missing_preflight", "reassigned_role", "private_restriction"):
            with self.subTest(fault=fault), events.study(WORK, "json", book, book["cases"][name]) as a:
                records = a.records
                planted = []

                def altered():
                    rows = records()
                    if rows[-1] == "Connected":
                        return rows
                    receipt = rows[-1]["Finish"]["receipt"]
                    stages = receipt["assessments"]
                    previous = rows[-2]["Reserve"]["evidence"]
                    if fault == "missing_gate":
                        del stages[1]
                    elif fault == "swapped":
                        stages[0], stages[1] = stages[1], stages[0]
                    elif fault == "automatic":
                        stages[0]["action"] = "Execute"
                    elif fault == "extra":
                        stages.append(stages[-1])
                    elif fault == "widened":
                        previous["request"]["step"]["predicates"].pop()
                    elif fault == "catalog":
                        receipt["catalog"].remove("R06")
                    elif fault == "scope":
                        receipt["scope"] = "0"*64
                    elif fault == "missing_preflight":
                        previous["preflight"]["assessments"] = []
                    elif fault == "reassigned_role":
                        previous["roles"]["AEDECOD"] = "descriptor"
                    elif fault == "private_restriction":
                        receipt["restricted"] = "unknown_history"
                    else:
                        stages[-1].update({"action": dict(action="Withhold"), "stage": dict(stage="compute"),
                                           "grade_floor": dict(floor="Medium"), "evidence": dict(evidence="Fail"),
                                           "exposure": dict(exposure=True), "feasibility": dict(feasibility=0),
                                           "unknown": dict(extra=1)}[fault])
                    planted.append(fault)
                    return rows

                with patch("events.study", return_value=a), patch.object(a, "records", altered):
                    with self.assertRaises(AssertionError):
                        events.run_case(WORK, "json", book, name, "pipeline")
                self.assertEqual(planted, [fault])

    def test_held_candidate_and_release_continuity(self):
        book = events.event_cases()
        for fault in ("wire", "review", "level", "recipe", "extra", "result", "finish", "reservation",
                      "status", "digest", "approved", "reconsider", "delivered", "declined"):
            name = "terms.five" if fault in ("approved", "reconsider", "delivered") else "terms.decline"
            with self.subTest(fault=fault), events.study(WORK, "json", book, book["cases"][name]) as a:
                records = a.records
                planted = []

                def altered():
                    rows = records()
                    if planted:
                        return rows
                    if rows[-1] == "Connected":
                        if fault in ("reconsider", "delivered", "declined"):
                            return rows
                        finish = rows[-2]["Finish"]
                        result = finish["outcome"]
                        candidate = result["HoldDelivery"]
                        if fault in ("approved", "wire"):
                            candidate["wire"] = candidate["wire"].replace("HEADACHE", "RASH")
                        elif fault in ("review", "level", "recipe"):
                            candidate[fault] = dict(review=False, level="High", recipe={})[fault]
                        elif fault == "extra":
                            candidate["unapproved"] = True
                        elif fault == "result":
                            result["other"] = {}
                        elif fault == "finish":
                            finish["other"] = True
                        elif fault == "reservation":
                            rows[-3]["Reserve"]["other"] = True
                        elif fault == "status":
                            finish["status"] = 0
                        else:
                            finish["response_digest"] = "f"*64
                    elif fault == "reconsider":
                        a.reconsidered = ["0"*64]
                    elif fault == "delivered":
                        rows[-1]["Finish"]["outcome"]["Delivered"]["review"] = False
                    elif fault == "declined":
                        rows[-1]["Denial"]["response_digest"] = "c"*64
                    else:
                        return rows
                    planted.append(fault)
                    return rows

                with patch("events.study", return_value=a), patch.object(a, "records", altered):
                    with self.assertRaises(AssertionError):
                        events.run_case(WORK, "json", book, name, "sql")
                self.assertEqual(planted, [fault])

    def test_same_wrong_evidence_is_rejected_before_interface_comparison(self):
        book = events.event_cases()
        faults = ("absent_summary", "wrong_support", "extra_field", "numeric_boolean",
                  "missing_channel", "unexpected_finding", "incomplete", "moved_spend",
                  "double_spend", "different_approval", "repeated_summary", "wrong_absence")
        for fault in faults:
            name = "terms.absent" if fault == "wrong_absence" else "arm.five"
            case = book["cases"][name]
            with self.subTest(fault=fault), events.study(WORK, "json", book, case) as a:
                records = a.records
                planted = []

                def altered():
                    # records() returns a private copy. Never write to the ledger.
                    rows = records()
                    if len(rows) < 2 or planted:
                        return rows
                    held = rows[-1] == "Connected"
                    finish = rows[-2 if held else -1]["Finish"]
                    reservation = rows[-3 if held else -2]["Reserve"]
                    receipt = finish["receipt"]
                    if fault == "repeated_summary":
                        if held:
                            return rows
                        receipt["summary"] = dict(empty=False, support_met=True)
                        a.summaries = [receipt["summary"]]
                    elif "HoldDelivery" not in finish["outcome"]:
                        return rows
                    elif fault == "double_spend":
                        finish["spent"] = dict(reservation["spent"], stage="deliver")
                    elif fault == "moved_spend":
                        finish["spent"] = reservation.pop("spent")
                        reservation["spent"] = None
                    elif fault == "different_approval":
                        reservation["spent"]["authorization"] = "unrelated"
                    elif fault == "incomplete":
                        receipt["complete"] = False
                    elif fault == "unexpected_finding":
                        receipt["finding"] = dict(CLEAN, exposure=True)
                    elif fault == "missing_channel":
                        a.summaries = []
                    elif fault == "absent_summary":
                        receipt["summary"] = None
                    else:
                        change = {"wrong_support": dict(support_met=False),
                                  "numeric_boolean": dict(support_met=1),
                                  "extra_field": dict(unexpected=True),
                                  "wrong_absence": dict(empty=False)}[fault]
                        receipt["summary"].update(change)
                        a.summaries = [receipt["summary"]]
                    planted.append(fault)
                    return rows

                with patch("events.study", return_value=a), patch.object(a, "records", altered):
                    with self.assertRaises(AssertionError):
                        events.run_case(WORK, "json", book, name, "sql")
                self.assertEqual(planted, [fault])


if __name__ == "__main__":
    WORK = Path(sys.argv.pop(1)).resolve()
    unittest.main()
