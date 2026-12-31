"""Challenge the ADAE checks without changing any installed decision or reply."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import events
from driver import CLEAN


class Assessment(unittest.TestCase):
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
