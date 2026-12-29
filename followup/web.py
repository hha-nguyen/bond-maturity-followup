"""A plain local web page. It holds no rules: every check is in service.py."""
import json
from html import escape as e
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlparse

from .service import REVIEW_DECISIONS, Forbidden, NotFound, content_hash

CSS = """
body{font:15px/1.5 system-ui,sans-serif;margin:0;background:#f5f6f8;color:#1c2430}
header{background:#1c2f4a;color:#fff;padding:10px 24px;display:flex;gap:20px;align-items:center;flex-wrap:wrap}
header a{color:#fff} header form{margin-left:auto} main{max-width:1100px;margin:0 auto;padding:20px 24px}
section{background:#fff;border:1px solid #dde1e7;border-radius:8px;padding:14px 18px;margin-bottom:18px;overflow-x:auto}
h1{font-size:22px} h2{font-size:17px;margin:0 0 8px} table{border-collapse:collapse;width:100%}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid #e8ebef;vertical-align:top}
.tag{border-radius:4px;padding:1px 7px;font-size:13px;background:#e8ebef;white-space:nowrap}
.high,.NEEDS_REVIEW,.DATA_ISSUE,.OVERDUE,.FAILED{background:#fde3df;color:#8f1d0e}
.PROPOSED_PLAN,.SENT,.APPROVED{background:#dff3e4;color:#14602b}.STILL_OPEN,.DRAFT,.normal{background:#fff1d0;color:#7a4d00}
textarea{width:100%;box-sizing:border-box;font:13px/1.5 ui-monospace,monospace} pre{white-space:pre-wrap}
.sim{background:#fff8e1;border:1px solid #f0d98a;padding:6px 10px;border-radius:6px;font-size:14px}
.msg{background:#e4eefc;border:1px solid #a9c6f0;padding:8px 12px;border-radius:6px}
form.inline{display:inline} button,select{font:inherit;padding:5px 12px} blockquote{margin:0;padding-left:10px;border-left:3px solid #a9c6f0}
"""


def tag(value):
    return f'<span class="tag {e(str(value))}">{e(str(value).replace("_", " ").lower())}</span>' if value else "-"


def table(head, rows):
    return ("<table><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>")


def link(transaction_id):
    return f'<a href="/transactions/{quote(transaction_id)}">{e(transaction_id)}</a>'


def button(path, label, **fields):
    hidden = "".join(f'<input type="hidden" name="{k}" value="{e(v)}">' for k, v in fields.items())
    return f'<form class="inline" method="post" action="{e(path)}">{hidden}<button>{label}</button></form> '


def overview_page(service, user):
    data, config, sales = service.overview(user), service.config(), service.sales()
    name = lambda t: e(sales[t["sales_id"]]["name"]) if t["sales_id"] in sales else e(t["sales_id"] or "none")
    page = (f"<h1>Bond maturity follow-up</h1><p class='sim'>Demo with synthetic data. Reference date "
            f"{config['reference_date']} ({e(config['time_zone'])}), window {config['window_days']} calendar days, "
            "today included. Login, sending and replies are simulated.</p>")
    page += "<section><h2>Needs a person</h2>" + table(
        ["Transaction", "Priority", "Reason"],
        [[link(a["transaction_id"]), tag(a["priority"]), e(a["reason"].replace("_", " ").lower())]
         for a in data["attention"]]) + "</section>"
    page += "<section><h2>All transactions, with the reason</h2>" + table(
        ["ID", "Customer", "Maturity", "Sales", "Decision", "Why", "Reminder", "Reply"],
        [[link(t["transaction_id"]), e(t["customer_name"]), e(t["maturity_date"] or "missing"), name(t),
          tag(t["decision"]), e(t["explanation"]), tag(t["reminder"]), tag(t["outcome"])]
         for t in data["transactions"]]) + "</section>"
    return page


def transaction_page(service, user, transaction_id):
    t = service.transaction(user, transaction_id)
    operations, base = user["role"] == "operations", f"/transactions/{quote(transaction_id)}"
    page = (f"<h1>{e(transaction_id)}</h1><section><p>{tag(t['decision'])} {e(t['explanation'])}</p>"
            + table(["Customer", "Bond", "Maturity", "Sales", "Source"],
                    [[e(t["customer_name"]), e(t["bond_code"]), e(t["maturity_date"] or "missing"),
                      e(t["sales_id"] or "none"), f"transactions.csv, record {t['row']}"]]) + "</section>")
    r = service.reminder(user, transaction_id) if t["decision"] == "INCLUDED" else None
    if r:
        page += (f"<section><h2>Reminder {tag(r['status'])}</h2><p>To: {e(r['recipient'])}<br>"
                 f"Subject: {e(r['subject'])}</p><pre>{e(r['body'])}</pre>")
        if operations:
            if r["status"] == "DRAFT":
                page += button(base + "/approve", "Approve", hash=content_hash(r))
            if r["status"] in ("DRAFT", "APPROVED", "FAILED"):
                page += button(base + "/cancel", "Cancel")
            page += button(base + "/send", "Send (simulated)")
            if r["status"] not in ("SENT", "CANCELLED"):
                page += (f'<details><summary>Edit text</summary><form method="post" action="{base}/edit">'
                         f'<textarea name="body" rows="9">{e(r["body"])}</textarea><button>Save</button></form></details>')
        page += "<h2>Delivery log (simulated)</h2>" + table(
            ["Time (UTC)", "To", "Result", "Error"],
            [[e(d["at"]), e(d["recipient"]), tag(d["result"]), e(d["error"] or "")]
             for d in service.deliveries(user, transaction_id)]) + "</section>"
    results = service.replies(user, transaction_id)
    if results:
        page += "<section><h2>Replies and what Quick suggested</h2>" + table(
            ["Message", "Original text", "Quick label", "Quoted evidence", "Outcome", "Why a person is needed"],
            [[e(x["message_id"]), f"<blockquote>{e(x['body'])}</blockquote>", e(str(x["label"] or "none")),
              e(x["quote"] or "none"), tag(x["outcome"]), e((x["review_reason"] or "").replace("_", " ").lower())]
             for x in results])
        review = service.current_review(transaction_id, results)
        if review:
            page += (f"<p>Reviewed by {e(review['actor'])}: <b>{e(review['decision'])}</b>, {e(review['note'])}. "
                     "This is a proposed plan, not a customer instruction.</p>")
        if operations:
            options = "".join(f'<option value="{d}">{d.replace("_", " ")}</option>' for d in REVIEW_DECISIONS)
            page += (f'<form method="post" action="{base}/review"><select name="decision">{options}</select> '
                     '<input name="note" size="40" placeholder="Why? (required)" required> <button>Save review</button></form>')
        page += "</section>"
    return page


def replies_page(service, user):
    items = service.export_for_quick(user)
    page = "<h1>Replies and Amazon Quick</h1>"
    if not items:
        return page + "<section>" + button("/replies/receive", "Load simulated replies") + "</section>"
    return page + (
        "<section><h2>1. Copy this into the Quick agent (manual step)</h2><p>IDs and text only, no customer names.</p>"
        f'<textarea rows="10" readonly>{e(json.dumps(items, ensure_ascii=False, indent=1))}</textarea></section>'
        "<section><h2>2. Paste what Quick returned</h2><p>Code checks it first. It cannot approve, send or confirm anything.</p>"
        '<form method="post" action="/replies/import"><textarea name="raw" rows="10" required></textarea><button>Import</button></form></section>')


def audit_page(service, user):
    return "<h1>Audit log</h1><section>" + table(
        ["Time (UTC)", "Who", "Action", "Transaction", "Detail"],
        [[e(a["at"]), e(a["actor"]), e(a["action"]), e(a["transaction_id"] or ""), e(a["detail"])]
         for a in service.audit(user)]) + "</section>"


def make_handler(service):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _user(self):
            cookie = SimpleCookie(self.headers.get("Cookie", ""))
            return service.users().get(cookie["user"].value) if "user" in cookie else None

        def _reply(self, status, body, headers=()):
            user, users = self._user(), service.users()
            options = "".join(f'<option value="{e(u["id"])}"{" selected" if user and u["id"] == user["id"] else ""}>'
                              f'{e(u["name"])} ({u["role"]})</option>' for u in users.values())
            menu = '<a href="/">Transactions</a>'
            if user and user["role"] == "operations":
                menu += ' <a href="/replies">Replies</a> <a href="/audit">Audit log</a>'
            switch = (f'<form method="post" action="/login">Simulated login: <select name="user">{options}</select> '
                      "<button>Switch</button></form>") if user else ""
            page = (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                    f"<title>Bond follow-up</title><style>{CSS}</style><header>{menu}{switch}</header><main>{body}</main></html>").encode()
            self.send_response(status)
            for key, value in (("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(page))),
                               ("Cache-Control", "no-store"), *headers):
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(page)

        def _run(self, action):
            try:
                action()
            except NotFound:
                self._reply(404, "<h1>Not found</h1><p>It does not exist or is not assigned to you.</p>")
            except Forbidden:
                self._reply(403, "<h1>Not allowed</h1><p>This page is for operations only.</p>")

        def do_GET(self):
            self._run(self._get)

        def do_POST(self):
            self._run(self._post)

        def _get(self):
            url, user = urlparse(self.path), self._user()
            if not user:
                choices = "".join(button("/login", f"{e(u['name'])} ({u['role']})", user=u["id"])
                                  for u in service.users().values())
                return self._reply(200, "<h1>Choose a user to continue</h1><p class='sim'>Login is simulated, "
                                        f"there is no password.</p><section>{choices}</section>")
            message = parse_qs(url.query).get("m", [""])[0]
            note = f"<p class='msg'>{e(message)}</p>" if message else ""
            parts = url.path.strip("/").split("/")
            if url.path == "/":
                page = overview_page(service, user)
            elif url.path == "/replies":
                page = replies_page(service, user)
            elif url.path == "/audit":
                page = audit_page(service, user)
            elif len(parts) == 2 and parts[0] == "transactions":
                page = transaction_page(service, user, parts[1])
            else:
                raise NotFound(url.path)
            self._reply(200, note + page)

        def _post(self):
            origin = self.headers.get("Origin")
            if origin and urlparse(origin).netloc != self.headers.get("Host"):
                raise Forbidden("Cross-site request")
            length = int(self.headers.get("Content-Length", 0))
            if length > 1_000_000:
                raise Forbidden("Too large")
            form = {k: v[0] for k, v in parse_qs(self.rfile.read(length).decode("utf-8")).items()}
            path, user = urlparse(self.path).path, self._user()
            if path == "/login":
                if form.get("user") not in service.users():
                    raise NotFound("user")
                return self._go("/", cookie=form["user"])
            if not user:
                raise Forbidden("Choose a user")
            parts = path.strip("/").split("/")
            if path == "/replies/receive":
                return self._go("/replies", service.receive_replies(user)[1])
            if path == "/replies/import":
                return self._go("/replies", service.import_quick(user, form.get("raw", ""))[1])
            if len(parts) == 3 and parts[0] == "transactions":
                tid = parts[1]
                actions = {
                    "approve": lambda: service.approve(user, tid, form.get("hash", "")),
                    "cancel": lambda: service.cancel(user, tid),
                    "send": lambda: service.send(user, tid),
                    "edit": lambda: service.edit(user, tid, form.get("body", "")),
                    "review": lambda: service.review(user, tid, form.get("decision", ""), form.get("note", "")),
                }
                if parts[2] in actions:
                    return self._go(f"/transactions/{quote(tid)}", actions[parts[2]]()[1])
            raise NotFound(path)

        def _go(self, path, message="", cookie=None):
            self.send_response(303)
            self.send_header("Location", path + (f"?m={quote(message)}" if message else ""))
            if cookie:
                self.send_header("Set-Cookie", f"user={cookie}; Path=/; HttpOnly; SameSite=Strict")
            self.send_header("Content-Length", "0")
            self.end_headers()

    return Handler


def make_server(service, port):
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(service))
