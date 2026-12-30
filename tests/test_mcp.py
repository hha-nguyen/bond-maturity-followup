import json
import threading
from http.client import HTTPConnection
from unittest import mock
from urllib.parse import urlencode

from followup.mcp import TOOLS, answer, make_mcp_server
from tests.test_app import Base
from tests.test_rules import perfect_output
from tests.test_slack import FakeSlack


class QuickTools(Base):
    def call(self, name, arguments=None):
        reply = answer(self.s, {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                "params": {"name": name, "arguments": arguments or {}}})["result"]
        return not reply["isError"], reply["content"][0]["text"]

    def pending(self):
        return json.loads(self.call("get_new_replies")[1])

    def outcome(self, tid):
        return next(t["outcome"] for t in self.s.overview(self.ops)["transactions"] if t["transaction_id"] == tid)

    def test_there_is_no_tool_to_approve_send_or_review(self):
        self.assertEqual([t["name"] for t in TOOLS], ["get_new_replies", "submit_labels"])
        self.assertFalse(self.call("approve", {"transaction_id": "T001"})[0])
        self.assertNotIn("QUICK", self.s.users())

    def test_nothing_to_read_before_reminders_are_sent(self):
        self.assertEqual(self.pending(), [])

    def test_only_ids_and_text_leave_the_app(self):
        self.send_all()
        self.assertEqual({k for m in self.pending() for k in m}, {"message_id", "thread_transaction_id", "body"})

    def test_labels_arrive_without_a_person_and_change_no_reminder(self):
        self.send_all()
        before = self.s.store.rows("SELECT * FROM reminders")
        self.assertTrue(self.pending())
        self.assertTrue(self.call("submit_labels", {"items": perfect_output()})[0])
        self.assertEqual(self.pending(), [])
        self.assertEqual(self.s.store.rows("SELECT * FROM reminders"), before)
        self.assertEqual(self.outcome("T001"), "PROPOSED_PLAN")

    def test_labels_can_arrive_in_parts(self):
        self.send_all()
        self.pending()
        items = perfect_output()
        for item in (items[:1], items[1:]):
            self.call("submit_labels", {"items": item})
        self.assertEqual(self.pending(), [])

    def test_a_second_call_cannot_change_a_label(self):
        self.send_all()
        self.pending()
        items = perfect_output()
        self.call("submit_labels", {"items": items})
        before = self.s.overview(self.ops)
        for item in items:
            item["label"] = "repayment"
        self.assertIn("0 new replies", self.call("submit_labels", {"items": items})[1])
        self.assertEqual(self.s.overview(self.ops), before)

    def test_invented_quote_goes_to_a_person_and_is_not_asked_again(self):
        self.send_all()
        first = self.pending()[0]
        self.call("submit_labels", {"items": [{"message_id": first["message_id"], "label": "renewal",
                                               "transaction_id": first["thread_transaction_id"], "quote": "invented"}]})
        self.assertEqual(self.outcome(first["thread_transaction_id"]), "NEEDS_REVIEW")
        self.assertNotIn(first["message_id"], [m["message_id"] for m in self.pending()])

    def test_incomplete_item_can_be_sent_again(self):
        self.send_all()
        first = self.pending()[0]
        self.assertFalse(self.call("submit_labels", {"items": [{"message_id": first["message_id"]}]})[0])
        self.assertIn(first["message_id"], [m["message_id"] for m in self.pending()])

    def test_status_shows_silence_and_waiting_replies(self):
        self.assertEqual(self.s.quick_status(self.ops), (None, 0))
        self.send_all()
        waiting = len(self.pending())
        minutes, count = self.s.quick_status(self.ops)
        self.assertLess(minutes, 1)
        self.assertEqual(count, waiting)

    def test_broken_input_is_refused(self):
        self.send_all()
        self.pending()
        for items in (None, {}, "not json", [1], [{"message_id": ["x"]}], [{"message_id": "nope"}]):
            self.assertFalse(self.call("submit_labels", {"items": items})[0], items)
        self.assertEqual(self.s.store.rows("SELECT * FROM imports"), [])

    def test_slack_failure_is_reported_to_quick(self):
        from followup.slack import SlackError
        self.s.slack = FakeSlack()
        self.approve("T001")
        self.s.send(self.ops, "T001")
        self.s.slack.error = SlackError("down")
        self.assertFalse(self.call("get_new_replies")[0])


class Door(Base):
    def setUp(self):
        super().setUp()
        self.server = make_mcp_server(self.s, 0, "https://demo.example", ("id", "secret"))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def http(self, method, path, body="", headers=None):
        con = HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        con.request(method, path, body, headers or {})
        r = con.getresponse()
        text = r.read().decode()
        con.close()
        return r.status, json.loads(text) if text else None, r.headers

    def token(self, secret="secret"):
        return self.http("POST", "/token", urlencode({"grant_type": "client_credentials", "client_id": "id",
                                                      "client_secret": secret}))

    def test_no_token_no_access(self):
        call = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        for headers in ({}, {"Authorization": "Bearer wrong"}, {"Authorization": "Bearer "}):
            status, _, got = self.http("POST", "/mcp", call, headers)
            self.assertEqual(status, 401)
            self.assertIn("resource_metadata", got["WWW-Authenticate"])
        self.assertEqual(self.token("wrong")[0], 401)

    def test_token_opens_the_tools_and_expires(self):
        token = self.token()[1]["access_token"]
        call = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        ask = lambda: self.http("POST", "/mcp", call, {"Authorization": f"Bearer {token}"})
        self.assertEqual(len(ask()[1]["result"]["tools"]), 2)
        with mock.patch("followup.mcp.time.time", return_value=4e9):
            self.assertEqual(ask()[0], 401)

    def test_malformed_calls_get_an_answer_and_a_log_line(self):
        head = {"Authorization": f"Bearer {self.token()[1]['access_token']}"}
        for params in ([1], {"name": "submit_labels", "arguments": [1]}, {"name": "submit_labels", "arguments": "x"}):
            status, data, _ = self.http("POST", "/mcp", json.dumps(
                {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": params}), head)
            self.assertEqual((status, data["error"]["code"]), (200, -32603))
        self.assertEqual(self.http("POST", "/mcp", "[" * 100_000, head)[0], 400)
        self.assertEqual([a["action"] for a in self.s.audit(self.ops)].count("TOOL_FAILED"), 3)

    def test_operations_page_is_not_on_this_port(self):
        for path in ("/", "/audit", "/replies", "/transactions/T001"):
            self.assertEqual(self.http("GET", path, headers={"Cookie": "user=OPS"})[0], 404)

    def test_initialize_and_notification(self):
        head = {"Authorization": f"Bearer {self.token()[1]['access_token']}"}
        status, data, _ = self.http("POST", "/mcp", json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}}), head)
        self.assertEqual((status, data["result"]["protocolVersion"]), (200, "2025-03-26"))
        self.assertEqual(self.http("POST", "/mcp", json.dumps(
            {"jsonrpc": "2.0", "method": "notifications/initialized"}), head)[0], 202)
