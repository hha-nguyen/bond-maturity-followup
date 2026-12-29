import tempfile
import unittest
from datetime import date
from pathlib import Path

from followup.attention import attention_list
from followup.data import load_config, load_csv, load_json, load_jsonl
from followup.replies import route, transaction_outcomes
from followup.transactions import classify

CONFIG = load_config()
ROWS = load_csv("data/transactions.csv")
SALES = {s["sales_id"] for s in load_csv("data/sales.csv")}
MESSAGES = load_jsonl("data/replies_holdout.jsonl")
EXPECTED = load_json("expected/replies_holdout.json")
OWNERS = {r["transaction_id"]: r["sales_id"] for r in ROWS}


def classified(window=CONFIG["window_days"]):
    return classify(ROWS, SALES, CONFIG["reference_date"], window)


def perfect_output():
    """Hand-made output with the expected labels. This is NOT a Quick result."""
    bodies = {m["message_id"]: m["body"] for m in MESSAGES}
    return [{"message_id": e["message_id"], "transaction_id": e["transaction_id"],
             "label": e["label"], "quote": bodies[e["message_id"]]} for e in EXPECTED]


def one(body, label, quote=None, sender="S01", thread="T001"):
    message = {"message_id": "X1", "thread_transaction_id": thread, "from_sales_id": sender,
               "sent_at": "2027-01-06T09:00:00+07:00", "body": body}
    item = {"message_id": "X1", "transaction_id": thread, "label": label,
            "quote": body if quote is None else quote}
    return message, item


class Transactions(unittest.TestCase):
    def test_empty_source_file_is_an_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "empty.csv"
            path.write_text("transaction_id,status\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_csv(path)

    def test_every_row_matches_expected(self):
        actual = [{k: r[k] for k in ("row", "transaction_id", "decision", "reason",
                                     "days_to_maturity")} for r in classified()]
        self.assertEqual(actual, load_json("expected/transactions.json"))

    def test_every_row_is_explained(self):
        results = classified()
        self.assertEqual(len(results), len(ROWS))
        self.assertTrue(all(r["explanation"] for r in results))

    def test_changing_window_to_seven_adds_only_t004(self):
        def included(window):
            return {r["transaction_id"] for r in classified(window) if r["decision"] == "INCLUDED"}
        self.assertEqual(included(7) - included(5), {"T004"})

    def test_impossible_date_is_reported(self):
        row = {**ROWS[0], "maturity_date": "2027-02-30"}
        result = classify([row], SALES, date(2027, 1, 6), 5)[0]
        self.assertEqual(result["reason"], "INVALID_DATE")


class Replies(unittest.TestCase):
    def reason(self, message, items):
        return route([message], items, OWNERS)[0][0]["review_reason"]

    def test_holdout_outcomes_match_expected(self):
        results, errors = route(MESSAGES, perfect_output(), OWNERS)
        keys = ("message_id", "transaction_id", "label", "outcome", "review_reason")
        self.assertEqual([{k: r[k] for k in keys} for r in results], EXPECTED)
        self.assertEqual(errors, [])
        self.assertEqual(transaction_outcomes(results),
                         load_json("expected/transaction_outcomes.json"))

    def test_invented_quote_goes_to_review(self):
        message, item = one("Noted.", "renewal", quote="Customer will renew")
        self.assertEqual(self.reason(message, [item]), "QUOTE_NOT_FOUND")

    def test_empty_quote_goes_to_review(self):
        message, item = one("Customer will renew.", "renewal", quote=" ")
        self.assertEqual(self.reason(message, [item]), "QUOTE_NOT_FOUND")

    def test_confirmed_is_not_an_allowed_label(self):
        message, item = one("Customer will renew.", "confirmed")
        self.assertEqual(self.reason(message, [item]), "INVALID_LABEL")

    def test_skipped_message_goes_to_review(self):
        message, _ = one("Customer will renew.", "renewal")
        self.assertEqual(self.reason(message, []), "MISSING_OUTPUT")

    def test_contradicting_duplicate_output_goes_to_review(self):
        message, item = one("Customer will renew.", "renewal")
        self.assertEqual(self.reason(message, [item, {**item, "label": "repayment"}]),
                         "DUPLICATE_OUTPUT")

    def test_label_on_unrelated_transaction_goes_to_review(self):
        message, item = one("Customer will renew.", "renewal")
        results, _ = route([message], [item, {**item, "transaction_id": "T002"}], OWNERS)
        self.assertEqual({r["transaction_id"]: r["review_reason"] for r in results},
                         {"T001": None, "T002": "TRANSACTION_NOT_IN_MESSAGE"})

    def test_bad_file_sends_everything_to_review(self):
        results, errors = route(MESSAGES, {"oops": 1}, OWNERS)
        self.assertTrue(errors)
        self.assertEqual({r["outcome"] for r in results}, {"NEEDS_REVIEW"})

    def test_plan_then_more_time_conflicts_but_the_reverse_does_not(self):
        def outcomes(first, second):
            m1, i1 = one("first", first)
            m2, i2 = one("second", second)
            m2.update(message_id="X2", sent_at="2027-01-06T15:00:00+07:00")
            i2.update(message_id="X2")
            return transaction_outcomes(route([m1, m2], [i1, i2], OWNERS)[0])["T001"]
        self.assertEqual(outcomes("renewal", "more_time"), "NEEDS_REVIEW")
        self.assertEqual(outcomes("more_time", "renewal"), "PROPOSED_PLAN")


class Attention(unittest.TestCase):
    def test_list_matches_expected(self):
        results, _ = route(MESSAGES, perfect_output(), OWNERS)
        actual = attention_list(classified(), transaction_outcomes(results), CONFIG["urgent_days"])
        key = lambda i: i["transaction_id"]
        self.assertEqual(sorted(actual, key=key), load_json("expected/attention.json"))

    def test_no_reply_is_never_silent(self):
        listed = {i["transaction_id"]: i for i in attention_list(classified(), {}, 2)}
        included = {t["transaction_id"] for t in classified() if t["decision"] == "INCLUDED"}
        self.assertTrue(included <= set(listed))
        self.assertEqual(listed["T002"], {"transaction_id": "T002", "priority": "high",
                                          "reason": "NO_REPLY"})


if __name__ == "__main__":
    unittest.main()
