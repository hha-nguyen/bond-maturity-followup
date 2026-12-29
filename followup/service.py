"""Workflow and access rules. The web page and the demo script both go through here."""
import hashlib
import json
from datetime import datetime, timezone

from .attention import attention_list
from .data import load_config, load_csv, load_jsonl
from .replies import parse_output, route, transaction_outcomes
from .store import Store
from .transactions import classify

OPERATIONS = {"id": "OPS", "name": "Operations", "role": "operations"}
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
    def __init__(self, db_path, replies_path="data/replies_holdout.jsonl"):
        self.store = Store(db_path)
        self.replies_path = replies_path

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
                    (*key, t["sales_id"], person["email"], subject, body)).rowcount
                if added:
                    continue
                changed = con.execute(
                    "UPDATE reminders SET sales_id=?, recipient=?, subject=?, body=?, status='DRAFT',"
                    " approved_hash=NULL, approved_by=NULL WHERE transaction_id=? AND maturity_date=?"
                    " AND recipient<>? AND status IN ('DRAFT','APPROVED','FAILED')",
                    (t["sales_id"], person["email"], subject, body, *key, person["email"])).rowcount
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
            if r["status"] in ("SENT", "CANCELLED"):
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
            if r["status"] in ("SENT", "CANCELLED"):
                return False, f"Reminder is {r['status']}."
            con.execute("UPDATE reminders SET status='CANCELLED' WHERE id=?", (r["id"],))
            return True, "Cancelled. Nothing will be sent."
        return self._act(user, transaction_id, "CANCEL", change)

    def send(self, user, transaction_id):
        """SIMULATED: writes to the local deliveries table, never to a real mailbox."""
        fail_first = self.config()["simulated_fail_first_attempt"]

        def change(con, r):
            if r["status"] == "SENT":
                return False, "Already sent. No second reminder was created."
            if r["status"] not in ("APPROVED", "FAILED"):
                return False, f"Not sent: reminder is {r['status']}, approval is required."
            if r["approved_hash"] != _content_hash(r):
                return False, "Not sent: the text differs from the approved version."
            tried = con.execute("SELECT COUNT(*) FROM deliveries WHERE reminder_id=?",
                                (r["id"],)).fetchone()[0]
            failed = r["recipient"] in fail_first and tried == 0
            result, error = ("FAILED", "Simulated mailbox error") if failed else ("SENT", None)
            con.execute("INSERT INTO deliveries (reminder_id, at, recipient, subject, body, result,"
                        " error) VALUES (?,?,?,?,?,?,?)",
                        (r["id"], _now(), r["recipient"], r["subject"], r["body"], result, error))
            con.execute("UPDATE reminders SET status=? WHERE id=?", (result, r["id"]))
            if failed:
                return False, f"Delivery to {r['recipient']} failed: {error}. You can retry."
            return True, f"Sent (simulated) to {r['recipient']}."
        return self._act(user, transaction_id, "SEND", change)

    # ---- replies

    def receive_replies(self, user):
        self._require_operations(user)
        with self.store.write() as con:
            added = con.execute("INSERT OR IGNORE INTO flags VALUES ('replies')").rowcount
            if added:
                self._log(con, user["id"], "REPLIES_RECEIVED", None, "Simulated inbox loaded")
        return bool(added), "Simulated replies loaded." if added else "Replies were already loaded."

    def _messages(self):
        if not self.store.rows("SELECT 1 FROM flags WHERE name='replies'"):
            return []
        return load_jsonl(self.replies_path)

    def export_for_quick(self, user):
        """Only IDs and text. No customer names, no sales identity (D15)."""
        self._require_operations(user)
        return [{k: m[k] for k in ("message_id", "thread_transaction_id", "body")}
                for m in self._messages()]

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

    def _results(self):
        messages = self._messages()
        if not messages:
            return []
        last = self.store.rows("SELECT raw FROM imports ORDER BY id DESC LIMIT 1")
        return route(messages, parse_output(last[0]["raw"]) if last else [], self._owners())[0]

    def replies(self, user, transaction_id):
        self.transaction(user, transaction_id)
        return [r for r in self._results() if r["transaction_id"] == transaction_id]

    @staticmethod
    def _evidence(results):
        return _hash(*[[r["message_id"], r["body"], r["label"], r["review_reason"]] for r in results])

    def review(self, user, transaction_id, decision, note):
        """A person settles an unclear case. The result is still a proposed plan."""
        self._require_operations(user)
        results = self.replies(user, transaction_id)
        if decision not in REVIEW_DECISIONS or not note.strip():
            return False, "Choose a decision and write a note."
        if not results:
            return False, "There is no reply to review."
        with self.store.write() as con:
            con.execute("INSERT INTO reviews (at, actor, transaction_id, evidence, decision, note)"
                        " VALUES (?,?,?,?,?,?)", (_now(), user["id"], transaction_id,
                                                 self._evidence(results), decision, note.strip()))
            self._log(con, user["id"], "REVIEW", transaction_id, f"{decision}: {note.strip()}")
        return True, "Review saved."

    def current_review(self, transaction_id, results):
        """A review counts only for the replies it was based on."""
        rows = self.store.rows("SELECT * FROM reviews WHERE transaction_id=? ORDER BY id DESC LIMIT 1",
                               (transaction_id,))
        return rows[0] if rows and rows[0]["evidence"] == self._evidence(results) else None

    # ---- overview

    def overview(self, user):
        transactions = self.transactions(user)
        mine = {t["transaction_id"] for t in transactions}
        results = [r for r in self._results() if r["transaction_id"] in mine]
        outcomes = transaction_outcomes(results)
        for transaction_id in outcomes:
            review = self.current_review(
                transaction_id, [r for r in results if r["transaction_id"] == transaction_id])
            if review:
                outcomes[transaction_id] = (
                    "STILL_OPEN" if review["decision"] == "follow_up" else "PROPOSED_PLAN")
        self.sync_drafts()
        reminders = {(r["transaction_id"], r["maturity_date"]): r["status"]
                     for r in self.store.rows("SELECT * FROM reminders")}
        for t in transactions:
            included = t["decision"] == "INCLUDED"
            t["reminder"] = reminders.get((t["transaction_id"], t["maturity_date"])) if included else None
            t["outcome"] = outcomes.get(t["transaction_id"])
        return {"transactions": transactions,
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
