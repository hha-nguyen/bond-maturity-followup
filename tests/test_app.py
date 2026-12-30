import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from unittest import mock
from urllib.parse import urlencode
import json

from followup import service as service_module
from followup.data import load_csv
from followup.service import Forbidden, NotFound, Service, content_hash
from followup.web import make_server
from tests.test_rules import perfect_output


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.s = Service(Path(folder.name) / "test.db")
        self.users = self.s.users()
        self.ops = self.users["OPS"]

    def approve(self, tid):
        return self.s.approve(self.ops, tid, content_hash(self.s.reminder(self.ops, tid)))

    def sent(self, tid):
        return [d for d in self.s.deliveries(self.ops, tid) if d["result"] == "SENT"]

    def send_all(self):
        for t in self.s.transactions(self.ops):
            if t["decision"] == "INCLUDED":
                self.approve(t["transaction_id"])
                self.s.send(self.ops, t["transaction_id"])
                self.s.send(self.ops, t["transaction_id"])  # T014 fails once

    def import_perfect(self):
        self.send_all()
        self.s.receive_replies(self.ops)
        return self.s.import_quick(self.ops, json.dumps(perfect_output()))


class Reminders(Base):
    def test_draft_cannot_be_sent(self):
        self.assertFalse(self.s.send(self.ops, "T001")[0])
        self.assertEqual(self.s.deliveries(self.ops, "T001"), [])

    def test_approved_is_sent_to_the_assigned_sales(self):
        self.assertTrue(self.approve("T001")[0])
        self.assertTrue(self.s.send(self.ops, "T001")[0])
        self.assertEqual([d["recipient"] for d in self.sent("T001")], ["lan.tran@sales.example"])

    def test_cancelled_cannot_be_approved_or_sent(self):
        self.s.cancel(self.ops, "T003")
        self.assertFalse(self.approve("T003")[0])
        self.assertFalse(self.s.send(self.ops, "T003")[0])
        self.assertEqual(self.s.deliveries(self.ops, "T003"), [])

    def test_approved_then_cancelled_is_not_sent(self):
        self.approve("T003")
        self.s.cancel(self.ops, "T003")
        self.assertFalse(self.s.send(self.ops, "T003")[0])

    def test_sending_twice_creates_one_delivery(self):
        self.approve("T001")
        self.s.send(self.ops, "T001")
        ok, message = self.s.send(self.ops, "T001")
        self.assertFalse(ok)
        self.assertIn("Already sent", message)
        self.assertEqual(len(self.sent("T001")), 1)

    def test_simultaneous_sends_create_one_delivery(self):
        self.approve("T001")
        threads = [threading.Thread(target=self.s.send, args=(self.ops, "T001")) for _ in range(8)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(len(self.sent("T001")), 1)

    def test_failed_delivery_is_visible_and_retry_sends_once(self):
        self.approve("T014")
        self.assertFalse(self.s.send(self.ops, "T014")[0])
        self.assertEqual(self.s.reminder(self.ops, "T014")["status"], "FAILED")
        self.assertTrue(self.s.send(self.ops, "T014")[0])
        self.assertFalse(self.s.send(self.ops, "T014")[0])
        self.assertEqual([d["result"] for d in self.s.deliveries(self.ops, "T014")], ["FAILED", "SENT"])

    def test_edit_after_approval_needs_new_approval(self):
        self.approve("T001")
        self.s.edit(self.ops, "T001", "New text")
        self.assertFalse(self.s.send(self.ops, "T001")[0])

    def test_cannot_approve_text_that_changed_after_opening(self):
        old = content_hash(self.s.reminder(self.ops, "T001"))
        self.s.edit(self.ops, "T001", "New text")
        self.assertFalse(self.s.approve(self.ops, "T001", old)[0])

    def test_reassigned_sales_resets_the_approval(self):
        self.approve("T001")
        rows = load_csv("data/transactions.csv")
        rows[0]["sales_id"] = "S02"
        real = service_module.load_csv
        fake = lambda p: rows if "transactions" in p else real(p)
        with mock.patch.object(service_module, "load_csv", fake):
            self.assertFalse(self.s.send(self.ops, "T001")[0])
            self.assertEqual(self.s.reminder(self.ops, "T001")["recipient"], "minh.le@sales.example")

    def test_excluded_transaction_has_no_reminder(self):
        for tid in ("T004", "T005", "T008", "T011"):
            self.assertFalse(self.s.send(self.ops, tid)[0], tid)


class Access(Base):
    def test_sales_list_contains_only_own_transactions(self):
        for uid, user in self.users.items():
            if user["role"] == "sales":
                rows = self.s.overview(user)
                self.assertEqual({t["sales_id"] for t in rows["transactions"]}, {uid})
                own = {t["transaction_id"] for t in rows["transactions"]}
                self.assertTrue({a["transaction_id"] for a in rows["attention"]} <= own)

    def test_direct_access_to_another_sales_transaction_is_refused(self):
        self.import_perfect()
        for call in (self.s.transaction, self.s.reminder, self.s.deliveries, self.s.replies):
            with self.assertRaises(NotFound):
                call(self.users["S01"], "T006")

    def test_duplicate_id_is_hidden_from_sales(self):
        for uid in ("S01", "S02"):
            with self.assertRaises(NotFound):
                self.s.transaction(self.users[uid], "T013")

    def test_sales_cannot_act_even_on_own_transaction(self):
        u = self.users["S01"]
        for call in (lambda: self.s.approve(u, "T001", ""), lambda: self.s.send(u, "T001"),
                     lambda: self.s.cancel(u, "T001"), lambda: self.s.edit(u, "T001", "x"),
                     lambda: self.s.review(u, "T001", "renewal", "x", ""), lambda: self.s.export_for_quick(u),
                     lambda: self.s.import_quick(u, "[]"), lambda: self.s.audit(u)):
            with self.assertRaises(Forbidden):
                call()


class QuickOutput(Base):
    def test_no_reply_before_its_reminder_is_sent(self):
        self.s.receive_replies(self.ops)
        self.assertEqual(self.s.export_for_quick(self.ops), [])
        self.approve("T001")
        self.s.send(self.ops, "T001")
        self.assertEqual({m["thread_transaction_id"] for m in self.s.export_for_quick(self.ops)}, {"T001"})

    def test_export_has_no_names_or_sales_identity(self):
        self.send_all()
        self.s.receive_replies(self.ops)
        for item in self.s.export_for_quick(self.ops):
            self.assertEqual(set(item), {"message_id", "thread_transaction_id", "body"})

    def test_import_changes_no_reminder(self):
        self.approve("T002")
        self.s.send(self.ops, "T002")
        self.approve("T001")
        self.s.receive_replies(self.ops)
        state = lambda: ({t: self.s.reminder(self.ops, t)["status"] for t in ("T001", "T002", "T016")},
                         self.s.store.rows("SELECT * FROM deliveries"))
        before = state()
        self.assertEqual(before[0], {"T001": "APPROVED", "T002": "SENT", "T016": "DRAFT"})
        self.assertTrue(self.s.import_quick(self.ops, json.dumps(perfect_output()))[0])
        self.assertEqual(state(), before)

    def test_text_that_is_not_json_is_refused(self):
        self.send_all()
        self.s.receive_replies(self.ops)
        self.assertFalse(self.s.import_quick(self.ops, "Sure! Here is the result")[0])

    def test_json_inside_a_code_fence_is_accepted(self):
        self.send_all()
        self.s.receive_replies(self.ops)
        self.assertTrue(self.s.import_quick(self.ops, "```json\n[]\n```")[0])

    def test_before_import_every_reply_needs_a_person(self):
        self.send_all()
        self.s.receive_replies(self.ops)
        self.assertEqual({t["outcome"] for t in self.s.overview(self.ops)["transactions"] if t["outcome"]},
                         {"NEEDS_REVIEW"})

    def test_review_settles_a_case_until_the_evidence_changes(self):
        self.import_perfect()
        outcome = lambda: {t["transaction_id"]: t["outcome"] for t in self.s.overview(self.ops)["transactions"]}["T015"]
        self.assertEqual(outcome(), "NEEDS_REVIEW")
        seen = self.s.evidence(self.s.replies(self.ops, "T015"))
        self.assertFalse(self.s.review(self.ops, "T015", "repayment", " ", seen)[0])
        self.s.review(self.ops, "T015", "repayment", "Called Minh, repayment is the latest wish", seen)
        self.assertEqual(outcome(), "PROPOSED_PLAN")
        self.s.import_quick(self.ops, "[]")  # New AI output is not new evidence.
        self.assertEqual(outcome(), "PROPOSED_PLAN")
        with mock.patch.object(self.s, "_messages", return_value=[
                {**m, "body": m["body"] + " Wait, no."} for m in self.s._messages()]):
            self.assertEqual(outcome(), "NEEDS_REVIEW")
            self.assertFalse(self.s.review(self.ops, "T015", "repayment", "From an old page", seen)[0])

    def test_a_later_label_does_not_override_a_person(self):
        self.send_all()
        self.s.receive_replies(self.ops)
        seen = self.s.evidence(self.s.replies(self.ops, "T002"))
        self.s.review(self.ops, "T002", "follow_up", "I will call", seen)
        self.s.import_quick(self.ops, json.dumps(perfect_output()))
        data = self.s.overview(self.ops)
        self.assertIn("T002", [a["transaction_id"] for a in data["attention"]])

    def test_ai_plans_are_listed_until_a_person_checks_them(self):
        self.import_perfect()
        self.assertIn("T002", self.s.overview(self.ops)["unchecked_plans"])
        self.s.review(self.ops, "T002", "repayment", "Read it", self.s.evidence(self.s.replies(self.ops, "T002")))
        self.assertNotIn("T002", self.s.overview(self.ops)["unchecked_plans"])

    def test_sales_never_see_a_colleagues_message(self):
        self.send_all()
        self.s.receive_replies(self.ops)
        mine = next(m for m in self.s._messages() if m["from_sales_id"] == "S01")
        self.s.import_quick(self.ops, json.dumps([{"message_id": mine["message_id"], "transaction_id": "T006",
                                                   "label": "renewal", "quote": mine["body"]}]))
        bodies = lambda user: [r["body"] for r in self.s.replies(user, "T006")]
        self.assertIn(mine["body"], bodies(self.ops))
        self.assertNotIn(mine["body"], bodies(self.users["S03"]))

    def test_shorter_window_keeps_cases_that_were_already_asked(self):
        self.approve("T007")
        self.s.send(self.ops, "T007")
        config = {**self.s.config(), "window_days": 3}
        with mock.patch.object(self.s, "config", return_value=config):
            waiting = [a["transaction_id"] for a in self.s.overview(self.ops)["attention"]]
        self.assertIn("T007", waiting)      # 4 days left, reminder sent, no answer
        self.assertNotIn("T003", waiting)   # 5 days left, never asked

    def test_old_plan_does_not_answer_a_new_maturity_date(self):
        self.import_perfect()
        rows = [{**t, "maturity_date": "2027-01-09"} if t["transaction_id"] == "T002" else t
                for t in load_csv("data/transactions.csv")]
        with mock.patch.object(service_module, "load_csv", side_effect=lambda p: rows if "transactions" in p else load_csv(p)):
            data = self.s.overview(self.ops)
            self.assertIn("T002", [a["transaction_id"] for a in data["attention"]])


class Chat(Base):
    """The built-in chat: the whole demo without Slack or Quick."""
    def setUp(self):
        super().setUp()
        self.lan = self.users["S01"]

    def test_only_the_assigned_sales_person_can_reply_after_sending(self):
        self.assertFalse(self.s.post_reply(self.lan, "T001", "She wants to renew.")[0])
        self.approve("T001")
        self.s.send(self.ops, "T001")
        self.assertTrue(self.s.post_reply(self.lan, "T001", "She wants to renew.")[0])
        self.assertFalse(self.s.post_reply(self.ops, "T001", "Renewal.")[0])
        with self.assertRaises(NotFound):
            self.s.post_reply(self.users["S03"], "T001", "Renewal.")
        self.assertFalse(self.s.post_reply(self.lan, "T001", "  ")[0])
        self.assertEqual([r["body"] for r in self.s.replies(self.ops, "T001")], ["She wants to renew."])

    def test_typed_reply_waits_for_a_person_until_quick_labels_it(self):
        self.approve("T001")
        self.s.send(self.ops, "T001")
        self.s.post_reply(self.lan, "T001", "She wants to renew.")
        outcome = lambda: self.s.replies(self.ops, "T001")[0]["outcome"]
        self.assertEqual(outcome(), "NEEDS_REVIEW")
        item = self.s.export_for_quick(self.ops)[0]
        self.s.import_quick(self.ops, json.dumps([{"message_id": item["message_id"], "transaction_id": "T001",
                                                   "label": "renewal", "quote": "wants to renew"}]))
        self.assertEqual(outcome(), "PROPOSED_PLAN")

    def test_recorded_answers_label_the_samples_and_a_later_reply_reopens(self):
        self.send_all()
        self.assertFalse(self.s.use_recorded_labels(self.ops)[0])
        self.s.receive_replies(self.ops)
        self.assertTrue(self.s.use_recorded_labels(self.ops)[0])
        self.assertFalse(self.s.use_recorded_labels(self.ops)[0])
        case = lambda: next(t["outcome"] for t in self.s.overview(self.ops)["transactions"] if t["transaction_id"] == "T001")
        self.assertEqual(case(), "PROPOSED_PLAN")
        self.s.post_reply(self.lan, "T001", "Wait, she changed her mind.")
        self.assertEqual(case(), "NEEDS_REVIEW")
        with self.assertRaises(Forbidden):
            self.s.use_recorded_labels(self.lan)


class Http(Base):
    def setUp(self):
        super().setUp()
        self.server = make_server(self.s, 0)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def call(self, method, path, user=None, form=None, headers=None):
        con = HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        head = {"Content-Type": "application/x-www-form-urlencoded", **(headers or {})}
        if user:
            head["Cookie"] = f"user={user}"
        con.request(method, path, urlencode(form or {}), head)
        response = con.getresponse()
        body = response.read().decode()
        con.close()
        return response.status, body

    def test_page_answers_only_on_this_laptop(self):
        for method, form in (("GET", None), ("POST", {"user": "OPS"})):
            head = {"Host": "evil.example", "Origin": "http://evil.example"}
            status, body = self.call(method, "/login" if form else "/", "OPS", form, head)
            self.assertEqual(status, 403)
            self.assertNotIn("Demo Customer", body)

    def test_url_guessing_is_refused_and_leaks_nothing(self):
        status, body = self.call("GET", "/transactions/T006", "S01")
        self.assertEqual(status, 404)
        self.assertNotIn("Demo Customer", body)
        self.assertEqual(self.call("GET", "/transactions/T006", "S03")[0], 200)

    def test_sales_cannot_post_actions_or_open_operations_pages(self):
        self.assertEqual(self.call("POST", "/transactions/T001/send", "S01")[0], 403)
        self.assertEqual(self.call("GET", "/audit", "S01")[0], 403)
        self.assertEqual(self.call("GET", "/replies", "S01")[0], 403)

    def test_no_user_sees_no_data(self):
        self.assertNotIn("Demo Customer", self.call("GET", "/")[1])
        self.assertEqual(self.call("POST", "/transactions/T001/send")[0], 403)

    def test_first_page_offers_every_user(self):
        body = self.call("GET", "/")[1]
        for uid in self.users:
            self.assertIn(f'name="user" value="{uid}"', body)
        self.assertEqual(self.call("POST", "/login", form={"user": "OPS"})[0], 303)

    def test_cross_site_post_is_refused(self):
        self.assertEqual(self.call("POST", "/transactions/T001/cancel", "OPS",
                                   headers={"Origin": "http://evil.example"})[0], 403)

    def test_chat_form_and_escaping(self):
        self.approve("T001")
        self.s.send(self.ops, "T001")
        self.assertIn("/transactions/T001/reply", self.call("GET", "/transactions/T001", "S01")[1])
        self.assertNotIn("/transactions/T001/reply", self.call("GET", "/transactions/T001", "OPS")[1])
        self.assertEqual(self.call("POST", "/transactions/T001/reply", "S01", {"body": "<script>alert(1)</script>"})[0], 303)
        self.assertNotIn("<script>alert", self.call("GET", "/transactions/T001", "OPS")[1])

    def test_message_text_is_escaped(self):
        self.s.edit(self.ops, "T001", "<script>alert(1)</script>")
        self.assertNotIn("<script>alert", self.call("GET", "/transactions/T001", "OPS")[1])


if __name__ == "__main__":
    unittest.main()
