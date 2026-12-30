import csv
import json
import tempfile
import unittest
from pathlib import Path

from followup.data import ROOT, load_json
from followup.evaluate import score
from followup.stress import prepare
from tests.test_rules import perfect_output


class Evaluate(unittest.TestCase):
    def test_expected_labels_pass(self):
        rows, errors = score("holdout", json.dumps(perfect_output()))
        self.assertEqual(errors, [])
        self.assertTrue(all(r["correct"] and r["quote_ok"] for r in rows))
        self.assertFalse(any(r["gate_violation"] for r in rows))

    def test_missed_change_of_mind_breaks_the_gate(self):
        # H06 renewal, then H07 repayment. Without H07, T015 wrongly looks settled.
        output = perfect_output()
        next(o for o in output if o["message_id"] == "H07")["label"] = "acknowledged"
        rows, _ = score("holdout", json.dumps(output))
        self.assertTrue(any(r["gate_violation"] for r in rows if r["transaction_id"] == "T015"))

    def test_contradictory_duplicate_is_not_correct(self):
        output = perfect_output()
        output.append({**output[0], "label": "unclear"})
        rows, _ = score("holdout", json.dumps(output))
        self.assertFalse(all(r["correct"] for r in rows))

    def test_wrong_transaction_is_reported_as_a_plan_and_a_gap(self):
        # F05 is about T001 but names T002.
        rows, _ = score("fresh", json.dumps([{"message_id": "F05", "transaction_id": "T002", "label": "renewal",
                                              "quote": "she wants to renew"}]))
        f05 = {r["transaction_id"]: r for r in rows if r["message_id"] == "F05"}
        self.assertTrue(f05["T002"]["gate_violation"])
        self.assertFalse(f05["T001"]["correct"])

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

    def test_stress_set_reaches_quick_without_answers_and_scores(self):
        with tempfile.TemporaryDirectory() as folder:
            service = prepare(Path(folder) / "stress.db")
            ok, items = service.pending_for_quick()
        self.assertTrue(ok)
        self.assertEqual(len(items), 100)
        self.assertEqual(set(items[0]), {"message_id", "thread_transaction_id", "body"})
        bodies = {m["message_id"]: m["body"] for m in items}
        perfect = [{"message_id": e["message_id"], "transaction_id": e["transaction_id"], "label": e["label"],
                    "quote": bodies[e["message_id"]]} for e in load_json("expected/replies_stress.json")]
        rows, errors = score("stress", json.dumps(perfect))
        self.assertEqual((errors, len(rows)), ([], 109))
        self.assertTrue(all(r["correct"] and not r["gate_violation"] for r in rows))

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
