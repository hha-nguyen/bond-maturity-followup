"""Workflow and access rules. The web page and the demo script both go through here."""
import hashlib
import json
import time
from datetime import datetime, timedelta, timezone

from .attention import attention_list
from .data import load_config, load_csv, load_json, load_jsonl
from .replies import FIELDS, parse_output, route, transaction_outcomes
from .slack import SlackError, SlackUnknown, channel_name
from .store import Store
from .transactions import classify

OPERATIONS = {"id": "OPS", "name": "Operations", "role": "operations"}
QUICK = {"id": "QUICK", "name": "Amazon Quick", "role": "reader"}  # Not in users(), so nobody can log in as it.
RECORDED_RUN = "quick/runs/holdout-1.json"  # What Quick really returned for the sample replies.
REVIEW_DECISIONS = ("repayment", "renewal", "follow_up")


class NotFound(Exception):
    """Also used for "not yours", so a sales user cannot learn which IDs exist."""


class Forbidden(Exception):
    pass


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _hash(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


def _content_hash(reminder):
    return _hash(reminder["recipient"], reminder["subject"], reminder["body"])


def _slack_text(reminder):
    return f"{reminder['subject']}\n\n{reminder['body']}\n\nPlease reply in this thread."


def draft_text(transaction, sales, reference_date):
    """Fixed template: the ID, date and recipient must be exact."""
    subject = f"[{transaction['transaction_id']}] Customer plan needed before {transaction['maturity_date']}"
    body = (
        f"Hello {sales['name']},\n\n"
        f"Transaction {transaction['transaction_id']} ({transaction['bond_code']}, "
        f"{transaction['customer_name']}) matures on {transaction['maturity_date']}, "
        f"{transaction['days_to_maturity']} day(s) from {reference_date}.\n\n"
        "Please ask the customer about their plan and reply with one of these:\n"
        "- repayment\n- renewal\n- needs more time\n\n"
        "Operations"
    )
    return subject, body


class Service:
    def __init__(self, db_path, replies_path="data/replies_holdout.jsonl", slack=None):
        self.store = Store(db_path)
        self.replies_path = replies_path
        self.slack = slack  # None means simulated sending and replies

    def _address(self, person):
        return f"#{channel_name(person['sales_id'])}" if self.slack else person["email"]

    # ---- source data, read again on every call so a changed rule shows at once

    def config(self):
        return load_config()

    def sales(self):
        return {s["sales_id"]: s for s in load_csv("data/sales.csv")}

    def users(self):
        return {"OPS": OPERATIONS, **{
            s["sales_id"]: {"id": s["sales_id"], "name": s["name"], "role": "sales"}
            for s in self.sales().values()}}

    def _all(self):
        config = self.config()
        return classify(load_csv("data/transactions.csv"), set(self.sales()),
                        config["reference_date"], config["window_days"])

    # ---- access

    def _require_operations(self, user):
        if user["role"] != "operations":
            self._audit(user, "ACCESS_DENIED", None, "Operations only")
            raise Forbidden("Operations only")

    def transactions(self, user):
        rows = self._all()
        if user["role"] == "operations":
            return rows
        # With a duplicated ID the owner is unknown, so neither sales person sees it.
        return [t for t in rows if t["sales_id"] == user["id"] and t["reason"] != "DUPLICATE_ID"]

    def transaction(self, user, transaction_id):
        for t in self.transactions(user):
            if t["transaction_id"] == transaction_id:
                return t
        self._audit(user, "ACCESS_DENIED", transaction_id, "Not found or not assigned")
        raise NotFound(transaction_id)

    # ---- reminders

    def sync_drafts(self):
        sales = self.sales()
        reference = self.config()["reference_date"]
        with self.store.write() as con:
            for t in self._all():
                if t["decision"] != "INCLUDED":
                    continue
                person = sales[t["sales_id"]]
                subject, body = draft_text(t, person, reference)
                key = (t["transaction_id"], t["maturity_date"])
                added = con.execute(
                    "INSERT OR IGNORE INTO reminders (transaction_id, maturity_date, sales_id,"
                    " recipient, subject, body, status) VALUES (?,?,?,?,?,?,'DRAFT')",
                    (*key, t["sales_id"], self._address(person), subject, body)).rowcount
                if added:
                    continue
                changed = con.execute(
                    "UPDATE reminders SET sales_id=?, recipient=?, subject=?, body=?, status='DRAFT',"
                    " approved_hash=NULL, approved_by=NULL WHERE transaction_id=? AND maturity_date=?"
                    " AND recipient<>? AND status IN ('DRAFT','APPROVED','FAILED')",
                    (t["sales_id"], self._address(person), subject, body, *key, self._address(person))).rowcount
                if changed:
                    self._log(con, "SYSTEM", "DRAFT_RESET", t["transaction_id"], "Recipient changed")

    def reminder(self, user, transaction_id):
        t = self.transaction(user, transaction_id)
        self.sync_drafts()
        rows = self.store.rows("SELECT * FROM reminders WHERE transaction_id=? AND maturity_date=?",
                               (transaction_id, t["maturity_date"]))
        return rows[0] if rows else None

    def deliveries(self, user, transaction_id):
        self.transaction(user, transaction_id)
        return self.store.rows(
            "SELECT d.* FROM deliveries d JOIN reminders r ON r.id=d.reminder_id"
            " WHERE r.transaction_id=? ORDER BY d.id", (transaction_id,))

    def _act(self, user, transaction_id, action, change):
        """Load, check and change one reminder inside a single database transaction."""
        self._require_operations(user)
        t = self.transaction(user, transaction_id)
        self.sync_drafts()
        with self.store.write() as con:
            row = con.execute("SELECT * FROM reminders WHERE transaction_id=? AND maturity_date=?",
                              (transaction_id, t["maturity_date"])).fetchone()
            if row is None or t["decision"] != "INCLUDED":
                ok, message = False, "This transaction does not need a reminder."
            else:
                ok, message = change(con, dict(row))
            self._log(con, user["id"], action if ok else action + "_BLOCKED", transaction_id, message)
        return ok, message

    def edit(self, user, transaction_id, body):
        def change(con, r):
            if r["status"] in ("SENDING", "SENT", "CANCELLED"):
                return False, f"Reminder is {r['status']}."
            if not body.strip():
                return False, "The text is empty."
            con.execute("UPDATE reminders SET body=?, status='DRAFT', approved_hash=NULL,"
                        " approved_by=NULL WHERE id=?", (body.replace("\r\n", "\n"), r["id"]))
            return True, "Text changed. It needs approval again."
        return self._act(user, transaction_id, "EDIT", change)

    def approve(self, user, transaction_id, seen_hash):
        """seen_hash is the version on the reviewer's screen, so nobody approves unseen text."""
        def change(con, r):
            if r["status"] != "DRAFT":
                return False, f"Reminder is {r['status']}."
            if seen_hash != _content_hash(r):
                return False, "The text changed since you opened it. Review it again."
            con.execute("UPDATE reminders SET status='APPROVED', approved_hash=?, approved_by=?"
                        " WHERE id=?", (seen_hash, user["id"], r["id"]))
            return True, f"Approved for {r['recipient']}."
        return self._act(user, transaction_id, "APPROVE", change)

    def cancel(self, user, transaction_id):
        def change(con, r):
            if r["status"] in ("SENDING", "SENT", "CANCELLED"):
                return False, f"Reminder is {r['status']}."
            con.execute("UPDATE reminders SET status='CANCELLED' WHERE id=?", (r["id"],))
            return True, "Cancelled. Nothing will be sent."
        return self._act(user, transaction_id, "CANCEL", change)

    def send(self, user, transaction_id):
        if self.slack:
            return self._send_slack(user, transaction_id)
        fail_first = self.config()["simulated_fail_first_attempt"]

        def change(con, r):
            problem = self._not_sendable(r)
            if problem:
                return False, problem
            tried = con.execute("SELECT COUNT(*) FROM deliveries WHERE reminder_id=?",
                                (r["id"],)).fetchone()[0]
            error = "Simulated mailbox error" if r["recipient"] in fail_first and tried == 0 else None
            self._record_delivery(con, r, error)
            if error:
                return False, f"Delivery to {r['recipient']} failed: {error}. You can retry."
            return True, f"Sent (simulated) to {r['recipient']}."
        return self._act(user, transaction_id, "SEND", change)

    @staticmethod
    def _not_sendable(r):
        if r["status"] == "SENT":
            return "Already sent. No second reminder was created."
        if r["status"] == "SENDING":
            return "A send is in progress or its result is unknown. Check Slack before retrying."
        if r["status"] not in ("APPROVED", "FAILED"):
            return f"Not sent: reminder is {r['status']}, approval is required."
        if r["approved_hash"] != _content_hash(r):
            return "Not sent: the text differs from the approved version."
        return None

    @staticmethod
    def _record_delivery(con, r, error, channel=None, thread_ts=None):
        result = "FAILED" if error else "SENT"
        con.execute("INSERT INTO deliveries (reminder_id, at, recipient, subject, body, result, error,"
                    " channel, thread_ts) VALUES (?,?,?,?,?,?,?,?,?)",
                    (r["id"], _now(), r["recipient"], r["subject"], r["body"], result, error, channel, thread_ts))
        con.execute("UPDATE reminders SET status=? WHERE id=?", (result, r["id"]))
        if not error:  # Replies fetched before this reminder answered an earlier one.
            con.execute("UPDATE messages SET current=0 WHERE thread_transaction_id=?", (r["transaction_id"],))

    def _send_slack(self, user, transaction_id):
        """Claim first, then post, then record. A crash in between leaves SENDING, never a blind retry."""
        claimed = {}

        def claim(con, r):
            problem = self._not_sendable(r)
            if problem:
                return False, problem
            con.execute("UPDATE reminders SET status='SENDING', claimed_at=? WHERE id=?", (time.time(), r["id"]))
            claimed.update(r)
            return True, f"Posting to {r['recipient']}."
        ok, message = self._act(user, transaction_id, "SEND_START", claim)
        if not ok:
            return ok, message
        try:
            place = self.slack.post(claimed["sales_id"], _slack_text(claimed))
        except SlackUnknown as error:
            message = f"Result unknown: {error}. Use Check Slack before retrying."
            self._audit(user, "SEND_UNKNOWN", transaction_id, message)
            return False, message
        except SlackError as error:
            return self._finish(user, transaction_id, str(error))
        return self._finish(user, transaction_id, None, *place)

    def _finish(self, user, transaction_id, error, channel=None, thread_ts=None):
        def change(con, r):
            if r["status"] != "SENDING":
                return False, f"Reminder is {r['status']}."
            self._record_delivery(con, r, error, channel, thread_ts)
            if error:
                return False, f"Delivery to {r['recipient']} failed: {error}. You can retry."
            return True, f"Sent to Slack {r['recipient']}."
        return self._act(user, transaction_id, "SEND", change)

    def check_slack(self, user, transaction_id):
        """Settle a send with an unknown result by looking in the channel."""
        self._require_operations(user)
        r = self.reminder(user, transaction_id)
        if not self.slack or not r or r["status"] != "SENDING":
            return False, "There is no unknown send to check."
        if time.time() - r["claimed_at"] < 30:
            return False, "Wait 30 seconds, the message may still arrive."
        try:
            place = self.slack.find(r["sales_id"], _slack_text(r), r["claimed_at"] - 120)  # Clocks differ.
        except (SlackError, SlackUnknown) as error:
            return False, f"Could not check Slack: {error}. Nothing changed."
        if place:
            return self._finish(user, transaction_id, None, *place)
        return self._finish(user, transaction_id, "not found in the channel")

    # ---- replies

    def _sent(self):
        """Sent reminders for the current maturity date. Answers about an earlier date do not count."""
        current = {(t["transaction_id"], t["maturity_date"]) for t in self._all()}
        rows = self.store.rows(
            "SELECT r.transaction_id, r.maturity_date, r.sales_id, d.channel, d.thread_ts FROM reminders r"
            " JOIN deliveries d ON d.reminder_id=r.id AND d.result='SENT' ORDER BY r.id")
        return [r for r in rows if (r["transaction_id"], r["maturity_date"]) in current]

    def receive_replies(self, user):
        self._require_operations(user)
        return self._load_replies(user)

    def _load_replies(self, user):
        if self.slack:
            return self._fetch_slack(user)
        with self.store.write() as con:
            added = con.execute("INSERT OR IGNORE INTO flags VALUES ('replies')").rowcount
            if added:
                self._log(con, user["id"], "REPLIES_RECEIVED", None, "Simulated inbox loaded")
        return True, f"{len(self._messages())} simulated replies, only for reminders that were sent."

    def _fetch_slack(self, user):
        """Read only the threads of our own reminders. All threads are read before anything is saved."""
        try:
            threads = [(s, self.slack.replies(s["channel"], s["thread_ts"])) for s in self._sent() if s["thread_ts"]]
        except (SlackError, SlackUnknown) as error:
            self._audit(user, "REPLIES_FAILED", None, str(error))
            return False, f"Could not read Slack: {error}. Earlier replies are kept."
        with self.store.write() as con:
            old = {r[0] for r in con.execute("SELECT message_id FROM messages WHERE current=1")}
            con.execute("UPDATE messages SET current=0")
            now = set()
            for s, replies in threads:
                for m in replies:
                    # An edited message gets a new ID, so an earlier AI label no longer applies to it.
                    message_id = f"{s['transaction_id']}-{m['ts']}" + (f"-e{m['edited']}" if m["edited"] else "")
                    now.add(message_id)
                    con.execute("INSERT INTO messages VALUES (?,?,?,?,?,?,1)"
                                " ON CONFLICT (message_id) DO UPDATE SET current=1",
                                (message_id, s["transaction_id"], s["sales_id"], m["user"], m["sent_at"], m["body"]))
            message = (f"{len(now)} replies in {len(threads)} Slack threads: {len(now - old)} new or edited, "
                       f"{len(old - now)} replaced or deleted.")
            self._log(con, user["id"], "REPLIES_RECEIVED", None, message)
        return True, message

    def _messages(self):
        """Replies exist only for reminders that were really sent."""
        if self.slack:
            return self.store.rows("SELECT * FROM messages WHERE current=1 ORDER BY sent_at, message_id")
        sent = {s["transaction_id"] for s in self._sent()}
        samples = load_jsonl(self.replies_path) if self.store.rows("SELECT 1 FROM flags WHERE name='replies'") else []
        typed = self.store.rows("SELECT * FROM messages WHERE current=1 AND slack_user='chat' ORDER BY sent_at")
        return [m for m in samples + typed if m["thread_transaction_id"] in sent]

    def can_reply(self, user, transaction_id):
        """The built-in chat: the assigned sales person, after the reminder was sent. Slack mode uses Slack."""
        self.transaction(user, transaction_id)
        return (not self.slack and user["role"] == "sales"
                and any(s["transaction_id"] == transaction_id and s["sales_id"] == user["id"] for s in self._sent()))

    def post_reply(self, user, transaction_id, body):
        """Store a reply typed in the built-in chat. It is data to interpret, like any other reply."""
        if not self.can_reply(user, transaction_id):
            self._audit(user, "REPLY_BLOCKED", transaction_id, "Chat is closed")
            return False, "Only the assigned sales person can reply here, after the reminder was sent."
        body = body.replace("\r\n", "\n").strip()
        if not body or len(body) > 2000:
            return False, "Write a reply of 1 to 2000 characters."
        with self.store.write() as con:
            n = con.execute("SELECT COUNT(*) FROM messages WHERE slack_user='chat'").fetchone()[0] + 1
            # Demo clock: after the sample replies, in the order typed.
            at = datetime.fromisoformat(f"{self.config()['reference_date']}T12:00:00+07:00") + timedelta(minutes=n)
            con.execute("INSERT INTO messages VALUES (?,?,?,'chat',?,?,1)",
                        (f"{transaction_id}-chat-{n}", transaction_id, user["id"], at.isoformat(), body))
            self._log(con, user["id"], "REPLY", transaction_id, f"Chat reply {transaction_id}-chat-{n}")
        return True, "Reply sent to operations."

    def use_recorded_labels(self, user):
        """Replay a saved Quick run, so the demo works without a Quick account. Typed replies get no label."""
        self._require_operations(user)
        if self.slack:
            return False, "Recorded answers belong to the sample replies, not to Slack."
        known = {m["message_id"] for m in self._messages()}
        with self.store.write() as con:
            saved = self._latest_output(con)
            done = {i["message_id"] for i in saved}
            new = [i for i in load_json(RECORDED_RUN) if i["message_id"] in known - done]
            if not new:
                return False, "No sample reply is waiting for a recorded answer. Load the sample replies first."
            con.execute("INSERT INTO imports (at, actor, raw) VALUES (?,?,?)",
                        (_now(), user["id"], json.dumps(saved + new, ensure_ascii=False)))
            message = f"{len({i['message_id'] for i in new})} sample replies labelled from a recorded Quick run (2026-12-30)."
            self._log(con, user["id"], "IMPORT_RECORDED", None, message)
        return True, message

    def export_for_quick(self, user):
        """Only IDs and text. No customer names, no sales identity (D15)."""
        self._require_operations(user)
        return self._for_quick(self._messages())

    @staticmethod
    def _for_quick(messages):
        return [{k: m[k] for k in ("message_id", "thread_transaction_id", "body")} for m in messages]

    # Called by the MCP server only. Quick can read new replies and suggest labels, nothing else.

    def pending_for_quick(self):
        """Fetch replies, then return those that no import has mentioned yet."""
        ok, message = self._load_replies(QUICK)
        if not ok:
            return False, message
        done = {item["message_id"] for item in self._latest_output()}
        return True, self._for_quick([m for m in self._messages() if m["message_id"] not in done])

    def submit_from_quick(self, raw):
        """Add labels for new replies. A reply that already has one keeps it, so a repeated call changes nothing."""
        try:
            output = parse_output(raw)
        except ValueError as error:
            self._audit(QUICK, "IMPORT_BLOCKED", None, str(error))
            return False, str(error)
        messages = self._messages()
        _, errors = route(messages, output, self._owners())
        known = {m["message_id"] for m in messages}
        with self.store.write() as con:
            saved = self._latest_output(con)
            done = {item["message_id"] for item in saved}
            new = [i for i in output if isinstance(i, dict) and all(isinstance(i.get(f), str) for f in FIELDS)
                   and i["message_id"] in known - done]
            message = " ".join([f"{len({i['message_id'] for i in new})} new replies labelled."] + errors)
            if new:
                con.execute("INSERT INTO imports (at, actor, raw) VALUES (?,?,?)",
                            (_now(), QUICK["id"], json.dumps(saved + new, ensure_ascii=False)))
            self._log(con, QUICK["id"], "IMPORT" if new else "IMPORT_NOTHING_NEW", None, message)
        return bool(new) or not errors, message

    def import_quick(self, user, raw):
        """Store what Quick returned. This never approves, sends or confirms anything."""
        self._require_operations(user)
        if not self._messages():
            return False, "Load the replies first."
        try:
            output = parse_output(raw)
        except ValueError as error:
            self._audit(user, "IMPORT_BLOCKED", None, str(error))
            return False, str(error)
        _, errors = route(self._messages(), output, self._owners())
        with self.store.write() as con:
            con.execute("INSERT INTO imports (at, actor, raw) VALUES (?,?,?)", (_now(), user["id"], raw))
            self._log(con, user["id"], "IMPORT", None, f"{len(errors)} item(s) rejected. " + " ".join(errors))
        return True, " ".join(["Quick output imported."] + errors)

    def _owners(self):
        return {t["transaction_id"]: t["sales_id"] for t in self._all() if t["reason"] != "DUPLICATE_ID"}

    def quick_failed(self, detail):
        self._audit(QUICK, "TOOL_FAILED", None, detail)

    def quick_status(self, user):
        """Minutes since Quick last called (None: never), and how many replies still wait for a label."""
        self._require_operations(user)
        last = self.store.rows("SELECT at FROM audit WHERE actor=? ORDER BY id DESC LIMIT 1", (QUICK["id"],))
        minutes = None
        if last:
            minutes = (datetime.now(timezone.utc) - datetime.fromisoformat(last[0]["at"])).total_seconds() / 60
        done = {item["message_id"] for item in self._latest_output()}
        return minutes, sum(m["message_id"] not in done for m in self._messages())

    def _latest_output(self, con=None):
        sql = "SELECT raw FROM imports ORDER BY id DESC LIMIT 1"
        last = con.execute(sql).fetchall() if con else self.store.rows(sql)
        return [i for i in parse_output(last[0]["raw"]) if isinstance(i, dict) and isinstance(i.get("message_id"), str)] if last else []

    def _results(self):
        messages = self._messages()
        if not messages:
            return []
        return route(messages, self._latest_output(), self._owners())[0]

    def replies(self, user, transaction_id):
        self.transaction(user, transaction_id)
        return [r for r in self._results() if r["transaction_id"] == transaction_id
                and (user["role"] == "operations" or r["from_sales_id"] == user["id"])]

    @staticmethod
    def evidence(results):
        return _hash(*[[r["message_id"], r["body"]] for r in results])

    def review(self, user, transaction_id, decision, note, seen):
        """A person settles an unclear case. The result is still a proposed plan."""
        self._require_operations(user)
        results = self.replies(user, transaction_id)
        if decision not in REVIEW_DECISIONS or not note.strip():
            return False, "Choose a decision and write a note."
        if not results:
            return False, "There is no reply to review."
        if seen != self.evidence(results):
            return False, "The replies changed since you opened the page. Read them again."
        with self.store.write() as con:
            con.execute("INSERT INTO reviews (at, actor, transaction_id, evidence, decision, note)"
                        " VALUES (?,?,?,?,?,?)", (_now(), user["id"], transaction_id,
                                                 self.evidence(results), decision, note.strip()))
            self._log(con, user["id"], "REVIEW", transaction_id, f"{decision}: {note.strip()}")
        return True, "Review saved."

    def current_review(self, transaction_id, results):
        """A review counts only for the replies it was based on."""
        rows = self.store.rows("SELECT * FROM reviews WHERE transaction_id=? ORDER BY id DESC LIMIT 1",
                               (transaction_id,))
        return rows[0] if rows and rows[0]["evidence"] == self.evidence(results) else None

    # ---- overview

    def overview(self, user):
        transactions = self.transactions(user)
        mine = {t["transaction_id"] for t in transactions}
        results = [r for r in self._results() if r["transaction_id"] in mine]
        self.sync_drafts()
        reminders = {(r["transaction_id"], r["maturity_date"]): r["status"]
                     for r in self.store.rows("SELECT * FROM reminders")}
        # Replies answer a sent reminder. After a date change, an old plan must not settle the new date.
        asked = {t["transaction_id"] for t in transactions
                 if reminders.get((t["transaction_id"], t["maturity_date"])) == "SENT"}
        outcomes = {k: v for k, v in transaction_outcomes(results).items() if k in asked}
        checked = set()
        for transaction_id in outcomes:
            review = self.current_review(
                transaction_id, [r for r in results if r["transaction_id"] == transaction_id])
            if review:
                checked.add(transaction_id)
                outcomes[transaction_id] = (
                    "STILL_OPEN" if review["decision"] == "follow_up" else "PROPOSED_PLAN")
        for t in transactions:
            t["reminder"] = reminders.get((t["transaction_id"], t["maturity_date"]))
            if t["decision"] != "INCLUDED" and t["reminder"] != "SENT":
                t["reminder"] = None
            t["outcome"] = outcomes.get(t["transaction_id"])
        return {"transactions": transactions,
                "unchecked_plans": [k for k, v in outcomes.items() if v == "PROPOSED_PLAN" and k not in checked],
                "attention": attention_list(transactions, outcomes, self.config()["urgent_days"])}

    # ---- audit

    def _log(self, con, actor, action, transaction_id, detail):
        con.execute("INSERT INTO audit (at, actor, action, transaction_id, detail) VALUES (?,?,?,?,?)",
                    (_now(), actor, action, transaction_id, detail))

    def _audit(self, user, action, transaction_id, detail):
        with self.store.write() as con:
            self._log(con, user["id"], action, transaction_id, detail)

    def audit(self, user):
        self._require_operations(user)
        return self.store.rows("SELECT * FROM audit ORDER BY id")


def content_hash(reminder):
    return _content_hash(reminder)
