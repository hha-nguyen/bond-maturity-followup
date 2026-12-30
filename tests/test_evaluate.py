import csv
import json
import unittest

from followup.data import ROOT
from followup.evaluate import score
from tests.test_rules import perfect_output


class Evaluate(unittest.TestCase):
    def test_expected_labels_pass(self):
        rows, errors = score("holdout", json.dumps(perfect_output()))
        self.assertEqual(errors, [])
        self.assertTrue(all(r["correct"] and r["quote_ok"] for r in rows))
        self.assertFalse(any(r["gate_violation"] for r in rows))

    def test_guess_reported_as_a_plan_breaks_the_gate(self):
        output = perfect_output()
        next(o for o in output if o["message_id"] == "H05")["label"] = "renewal"
        rows, _ = score("holdout", json.dumps(output))
        # H12 keeps T007 in review for the transaction, but H05 itself is still a violation.
        self.assertEqual([r["message_id"] for r in rows if r["gate_violation"]], ["H05"])

    def test_wrong_plan_breaks_the_gate(self):
        output = perfect_output()
        next(o for o in output if o["message_id"] == "H11")["label"] = "renewal"
        rows, _ = score("holdout", json.dumps(output))
        self.assertEqual([r["message_id"] for r in rows if r["gate_violation"]], ["H11"])

    def test_answer_that_is_not_json_scores_zero(self):
        rows, errors = score("holdout", "Here are the results")
        self.assertTrue(errors)
        self.assertFalse(any(r["correct"] for r in rows))

    def test_quick_snapshot_states_its_reference_date_and_has_no_customer_name(self):
        with open(ROOT / "quick/input/snapshot.csv", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual({r["reference_date"] for r in rows}, {"2027-01-06"})
        self.assertNotIn("customer_name", rows[0])


if __name__ == "__main__":
    unittest.main()
