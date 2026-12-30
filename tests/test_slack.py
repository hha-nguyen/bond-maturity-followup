import json
import time
import unittest
from unittest import mock

from followup import service as service_module
from followup.data import load_csv
from followup.service import Forbidden, Service
from followup.slack import Slack, SlackError, SlackUnknown
from tests.test_app import Base


class FakeSlack:
    def __init__(self):
        self.posts, self.threads, self.error, self.found = [], {}, None, None

    def post(self, sales_id, text):
        if self.error:
            raise self.error
        self.posts.append((sales_id, text))
        return "C" + sales_id, f"{len(self.posts)}.0"

    def find(self, sales_id, text, since):
        return self.found

    def replies(self, channel, ts):
        if self.error:
            raise self.error
        return self.threads.get((channel, ts), [])


def reply(ts, body, edited=""):
    return {"ts": ts, "edited": edited, "user": "U1", "sent_at": f"2027-01-06T0{ts}", "body": body}


class SlackFlow(Base):
    def setUp(self):
        super().setUp()
        self.slack = FakeSlack()
        self.s = Service(self.s.store.path, slack=self.slack)

    def send(self, tid="T001"):
        self.approve(tid)
        return self.s.send(self.ops, tid)

    def label(self, label, quote):
        m = self.s.export_for_quick(self.ops)[0]
        self.s.import_quick(self.ops, json.dumps([{"message_id": m["message_id"], "transaction_id": "T001",
                                                   "label": label, "quote": quote}]))

    def test_only_approved_reminders_are_posted_and_only_once(self):
        self.s.send(self.ops, "T001")
        self.assertEqual(self.slack.posts, [])
        self.assertTrue(self.send()[0])
        self.s.send(self.ops, "T001")
        self.assertEqual([p[0] for p in self.slack.posts], ["S01"])

    def test_refused_post_can_be_retried(self):
        self.slack.error = SlackError("channel missing")
        self.assertFalse(self.send()[0])
        self.assertEqual(self.s.reminder(self.ops, "T001")["status"], "FAILED")
        self.slack.error = None
        self.assertTrue(self.s.send(self.ops, "T001")[0])

    def test_unknown_result_blocks_retry_until_checked(self):
        self.slack.error = SlackUnknown("timeout")
        self.send()
        self.slack.error = None
        self.assertFalse(self.s.send(self.ops, "T001")[0])
        self.assertFalse(self.s.cancel(self.ops, "T001")[0])
        self.assertFalse(self.s.check_slack(self.ops, "T001")[0])  # too early
        self.assertEqual(self.slack.posts, [])
        self.slack.found = ("CS01", "9.0")
        with mock.patch("followup.service.time.time", return_value=time.time() + 60):
            self.assertTrue(self.s.check_slack(self.ops, "T001")[0])
        self.assertEqual(len(self.sent("T001")), 1)
        self.assertFalse(self.s.send(self.ops, "T001")[0])

    def test_unknown_result_not_found_in_slack_can_be_retried(self):
        self.slack.error = SlackUnknown("timeout")
        self.send()
        self.slack.error = None
        with mock.patch("followup.service.time.time", return_value=time.time() + 60):
            self.s.check_slack(self.ops, "T001")
        self.assertTrue(self.s.send(self.ops, "T001")[0])
        self.assertEqual(len(self.slack.posts), 1)

    def test_edited_reply_loses_its_label(self):
        self.send()
        self.slack.threads[("CS01", "1.0")] = [reply("9", "She wants to renew")]
        self.s.receive_replies(self.ops)
        self.label("renewal", "wants to renew")
        self.assertEqual(self.s.replies(self.ops, "T001")[0]["outcome"], "PROPOSED_PLAN")
        self.slack.threads[("CS01", "1.0")] = [reply("9", "She wants to renew? No, repayment", "10")]
        self.s.receive_replies(self.ops)
        self.assertEqual([r["outcome"] for r in self.s.replies(self.ops, "T001")], ["NEEDS_REVIEW"])

    def test_old_answer_does_not_settle_a_new_maturity_date(self):
        self.send()
        self.slack.threads[("CS01", "1.0")] = [reply("9", "She wants to renew")]
        self.s.receive_replies(self.ops)
        self.label("renewal", "wants to renew")
        rows = [{**t, "maturity_date": "2027-01-09"} if t["transaction_id"] == "T001" else t
                for t in load_csv("data/transactions.csv")]
        waiting = lambda: [a["transaction_id"] for a in self.s.overview(self.ops)["attention"]]
        self.assertNotIn("T001", waiting())
        with mock.patch.object(service_module, "load_csv",
                               side_effect=lambda p: rows if "transactions" in p else load_csv(p)):
            self.assertIn("T001", waiting())
            self.assertTrue(self.send()[0])
            self.assertIn("T001", waiting())
            self.s.receive_replies(self.ops)
            self.assertIn("T001", waiting())

    def test_slack_outage_keeps_earlier_replies(self):
        self.send()
        self.slack.threads[("CS01", "1.0")] = [reply("9", "OK")]
        self.s.receive_replies(self.ops)
        self.s.receive_replies(self.ops)
        self.slack.error = SlackUnknown("timeout")
        self.assertFalse(self.s.receive_replies(self.ops)[0])
        self.assertEqual(len(self.s.export_for_quick(self.ops)), 1)

    def test_sales_cannot_fetch_or_check(self):
        for call in (lambda u: self.s.receive_replies(u), lambda u: self.s.check_slack(u, "T001")):
            with self.assertRaises(Forbidden):
                call(self.users["S01"])


class SlackClient(unittest.TestCase):
    def test_thread_skips_the_reminder_and_bots_and_reads_all_pages(self):
        pages = [{"messages": [{"ts": "1.0", "text": "reminder"}, {"ts": "2.0", "bot_id": "B1", "text": "bot"}],
                  "response_metadata": {"next_cursor": "x"}},
                 {"messages": [{"ts": "3.0", "user": "U1", "text": "A &amp; B"}, {"ts": "4.0", "user": "U1", "text": ""}]}]
        slack = Slack("test")
        with mock.patch.object(slack, "call", side_effect=pages):
            self.assertEqual([m["body"] for m in slack.replies("C1", "1.0")], ["A & B", "(message without text)"])

    def test_channel_must_include_the_app(self):
        slack = Slack("test")
        page = {"channels": [{"id": "C1", "name": "bond-s01", "is_member": False}]}
        with mock.patch.object(slack, "call", return_value=page):
            with self.assertRaises(SlackError):
                slack.channel("S01")


if __name__ == "__main__":
    unittest.main()
