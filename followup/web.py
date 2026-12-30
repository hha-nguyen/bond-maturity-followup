"""A plain local web page. It holds no rules: every check is in service.py."""
import json
from html import escape as e
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlparse

from .service import REVIEW_DECISIONS, Forbidden, NotFound, content_hash

CSS = """
:root{--ink:#17191c;--muted:#6b7178;--line:#e9eaec;--soft:#f6f7f5;--green:#17734a;--mint:#e4f1ea;
--amber:#8a5a00;--sand:#f9efd6;--red:#a3341f;--rose:#fbe7e1}
*{box-sizing:border-box} html,body{height:100%}
body{margin:0;background:#fff;color:var(--ink);font:14px/1.5 Inter,system-ui,-apple-system,"Segoe UI",sans-serif}
a{color:inherit;text-decoration:none} h1{font-size:20px;line-height:1.25;margin:0;font-weight:600}
h2{font-size:15px;margin:0 0 10px;font-weight:600} h3{font-size:12px;margin:0 0 8px;color:var(--muted);font-weight:500}
:focus-visible{outline:2px solid var(--green);outline-offset:2px}
.app{display:grid;grid-template-columns:84px minmax(0,1fr);height:100vh}
.rail{border-right:1px solid var(--line);display:flex;flex-direction:column;align-items:center;gap:6px;padding:14px 8px}
.logo{width:36px;height:36px;border-radius:10px;background:var(--ink);color:#fff;display:grid;place-items:center;margin-bottom:12px}
.rail a{width:68px;padding:8px 0;border-radius:10px;display:grid;justify-items:center;gap:3px;font-size:12px;color:var(--muted)}
.rail a:hover{background:var(--soft)} .rail a.on{background:var(--mint);color:var(--green);font-weight:600}
.avatar{margin-top:auto;width:34px;height:34px;border-radius:50%;background:var(--soft);display:grid;place-items:center;font-size:12px;font-weight:600}
.work{display:grid;grid-template-rows:auto auto minmax(0,1fr);min-width:0;height:100vh}
.top{grid-row:1;display:flex;align-items:center;gap:12px;padding:12px 20px;border-bottom:1px solid var(--line);flex-wrap:wrap}
.top small{display:block;color:var(--muted);font-size:12px} .top .right{margin-left:auto;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.msg{grid-row:2;background:var(--mint);color:#0f4f33;padding:9px 20px;border-bottom:1px solid #cfe5d9}
.body{grid-row:3;min-height:0;overflow:auto} .page{padding:20px;display:grid;grid-template-columns:minmax(0,1fr);gap:24px;align-content:start}
.cols{display:grid;grid-template-columns:290px minmax(420px,1fr) 360px;height:100%}
.cols>*{overflow:auto;min-height:0} .list{border-right:1px solid var(--line);padding:14px} .panel{border-left:1px solid var(--line);padding:16px}
.panel section{padding-bottom:16px;margin-bottom:16px;border-bottom:1px solid var(--line)} .panel section:last-child{border:0}
.flow{padding:24px 20px 40px;background-image:radial-gradient(#e6e8ea 1px,transparent 1px);background-size:20px 20px}
.btn,button{font:inherit;font-weight:500;border:1px solid var(--line);background:#fff;color:var(--ink);border-radius:9px;padding:7px 13px;cursor:pointer;display:inline-flex;gap:7px;align-items:center}
button:hover,.btn:hover{background:var(--soft)} button.main{background:var(--green);border-color:var(--green);color:#fff} button.main:hover{background:#115c3a}
select,input,textarea{font:inherit;color:inherit;border:1px solid var(--line);border-radius:9px;padding:8px 11px;background:#fff;max-width:100%}
textarea{width:100%;font:12.5px/1.55 ui-monospace,Menlo,monospace} .list input{width:100%;margin-bottom:12px}
form.inline{display:inline-block;margin:0 6px 6px 0} .stack{display:grid;gap:8px}
.tag{border-radius:99px;padding:2px 9px;font-size:12px;font-weight:500;background:#eef0f1;white-space:nowrap}
.high,.NEEDS_REVIEW,.DATA_ISSUE,.OVERDUE,.FAILED{background:var(--rose);color:var(--red)}
.PROPOSED_PLAN,.SENT,.APPROVED,.INCLUDED{background:var(--mint);color:var(--green)}
.STILL_OPEN,.DRAFT,.SENDING,.normal,.sim{background:var(--sand);color:var(--amber)}
.item{display:grid;grid-template-columns:1fr auto;gap:0 8px;border:1px solid var(--line);border-radius:11px;padding:9px 12px;margin-bottom:7px;background:#fff}
.item:hover{border-color:#c9cdd1} .item.on{border-color:var(--green);background:var(--mint)} .item small{color:var(--muted);grid-column:1/-1}
.group{display:flex;justify-content:space-between;font-weight:600;margin:14px 2px 8px} .group span{color:var(--muted);font-weight:400}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px} .stat{border:1px solid var(--line);border-radius:12px;padding:12px 16px}
.stat b{display:block;font-size:26px;line-height:1.2;font-weight:600;font-variant-numeric:tabular-nums} .stat span{color:var(--muted)}
.scroll{overflow-x:auto;border:1px solid var(--line);border-radius:12px} table{border-collapse:collapse;width:100%}
th{font-weight:500;color:var(--muted);font-size:12px} th,td{text-align:left;padding:9px 14px;border-bottom:1px solid var(--line);vertical-align:top}
tr:last-child td{border-bottom:0} td a{font-weight:600;color:var(--green)}
.step{display:grid;grid-template-columns:minmax(0,330px) minmax(0,300px);column-gap:56px;justify-content:center;position:relative}
.node{border:1px solid var(--line);border-radius:14px;padding:12px 14px;background:#fff;box-shadow:0 2px 6px rgba(20,25,30,.05);min-width:0}
.node header{display:grid;grid-template-columns:32px minmax(0,1fr) auto;gap:10px;align-items:center} .node header small{display:block;color:var(--muted);font-size:12px}
.node p{margin:9px 0 0;color:#454b52;overflow-wrap:anywhere} .node.wait{opacity:.62;box-shadow:none;border-style:dashed} .node.alert{border-color:#e6b3a5}
.ico{width:32px;height:32px;border-radius:9px;display:grid;place-items:center;background:var(--ink);color:#fff}
.ico.ai{background:var(--mint);color:var(--green)} .ico.person{background:var(--rose);color:var(--red)}
.line{width:1px;height:22px;background:#c4c8cc;margin:0 auto} .lane{display:grid;align-content:start}
.ask{position:relative;z-index:1;justify-self:center;border:1px solid #c99a3b;background:var(--sand);color:var(--amber);border-radius:99px;padding:5px 15px;font-weight:600}
.ans{text-align:center;color:var(--muted);font-size:12px} .side{align-self:start;position:relative}
.side:before{content:"";position:absolute;right:100%;top:38px;width:calc(56px + 50%);border-top:1px solid #c4c8cc}
blockquote{margin:9px 0 0;padding:7px 11px;background:var(--soft);border-radius:8px;overflow-wrap:anywhere}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:var(--soft);border-radius:10px;padding:11px;font:12.5px/1.55 ui-monospace,Menlo,monospace;margin:8px 0 12px}
summary{cursor:pointer;color:var(--green);font-weight:500} details form{margin-top:8px} .muted{color:var(--muted)} .panel p{margin:0 0 8px;overflow-wrap:anywhere}
@media(max-width:1120px){.app,.work{height:auto;min-height:100vh}.body{overflow:visible}.cols{grid-template-columns:minmax(0,1fr);height:auto}
.cols>*{overflow:visible;border:0;border-bottom:1px solid var(--line)}.list{order:3}}
@media(max-width:720px){.app{grid-template-columns:minmax(0,1fr)}.rail{flex-direction:row;border:0;border-bottom:1px solid var(--line)}.logo{margin:0}
.avatar{margin:0 0 0 auto}.step{grid-template-columns:minmax(0,1fr);row-gap:10px}.side:before{display:none}}
"""

ICONS = {
    "list": '<path d="M4 6h16M4 12h16M4 18h10"/>',
    "chat": '<path d="M5 5h14v10H10l-5 4z"/>',
    "clock": '<circle cx="12" cy="12" r="8"/><path d="M12 8v4l3 2"/>',
    "file": '<path d="M7 3h7l4 4v14H7zM14 3v4h4"/>',
    "rule": '<path d="M5 6h9M5 12h14M5 18h6"/><path d="M17 4l2 2-2 2"/>',
    "mail": '<path d="M4 6h16v12H4zM4 7l8 6 8-6"/>',
    "send": '<path d="M4 12l16-7-6 15-3-6z"/>',
    "ai": '<path d="M12 4l2 6 6 2-6 2-2 6-2-6-6-2 6-2z"/>',
    "person": '<circle cx="12" cy="8" r="3.5"/><path d="M5 20c1-4 4-6 7-6s6 2 7 6"/>',
    "check": '<path d="M5 12l5 5 9-10"/>',
    "flow": '<rect x="4" y="4" width="6" height="5" rx="1"/><rect x="14" y="15" width="6" height="5" rx="1"/><path d="M7 9v8h7"/>',
}

FILTER_SCRIPT = """<script>
document.getElementById("find").addEventListener("input", function () {
  var text = this.value.toLowerCase();
  document.querySelectorAll(".item").forEach(function (item) {
    item.hidden = item.textContent.toLowerCase().indexOf(text) < 0;
    item.style.display = item.hidden ? "none" : "";
  });
});
</script>"""


def icon(name):
    return (f'<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def words(value):
    return e(str(value).replace("_", " ").lower())


def tag(value):
    return f'<span class="tag {e(str(value))}">{words(value)}</span>' if value else "-"


def table(head, rows):
    return ('<div class="scroll"><table><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table></div>")


def link(transaction_id):
    return f'<a href="/transactions/{quote(transaction_id)}">{e(transaction_id)}</a>'


def button(path, label, main=False, **fields):
    hidden = "".join(f'<input type="hidden" name="{k}" value="{e(v)}">' for k, v in fields.items())
    return (f'<form class="inline" method="post" action="{e(path)}">{hidden}'
            f'<button{" class=main" if main else ""}>{label}</button></form>')


def shell(service, user, path, title, crumb, body, message="", pill="", tools="", live=False):
    """The frame around every page: navigation, title bar, content."""
    links = [("/", "list", "Follow-up")]
    if user and user["role"] == "operations":
        links += [("/replies", "chat", "Replies"), ("/audit", "clock", "Audit log")]
    active = "/" if path.startswith("/transactions") else path
    nav = "".join(f'<a href="{h}"{" class=on aria-current=page" if h == active else ""}>{icon(i)}{t}</a>'
                  for h, i, t in links) if user else ""
    switch = avatar = ""
    if user:
        options = "".join(f'<option value="{e(u["id"])}"{" selected" if u["id"] == user["id"] else ""}>'
                          f'{e(u["name"])} ({u["role"]})</option>' for u in service.users().values())
        switch = ('<form method="post" action="/login"><select name="user" aria-label="Simulated login">'
                  f"{options}</select> <button>Switch user</button></form>")
        avatar = f'<div class="avatar">{e("".join(w[0] for w in user["name"].split())[:2])}</div>'
    label = ("Demo: synthetic data, simulated login, real Slack" if service.slack
             else "Demo: login, sending and replies are simulated")
    note = f'<div class="msg" role="status">{e(message)}</div>' if message else ""
    # Only the overview reloads by itself: the other pages have forms.
    refresh = '<meta http-equiv="refresh" content="15;url=/">' if live and user and path == "/" else ""
    return (f'<!doctype html><html lang="en"><meta charset="utf-8">{refresh}<meta name="viewport" content="width=device-width">'
            f"<title>{e(title)}</title><style>{CSS}</style><div class='app'><nav class='rail'>"
            f"<div class='logo'>{icon('flow')}</div>{nav}{avatar}</nav><div class='work'><div class='top'>"
            f"<div><small>{e(crumb)}</small><h1>{e(title)}</h1></div>{pill}"
            f"<div class='right'><span class='tag sim'>{label}</span>{tools}{switch}</div>"
            f"</div>{note}<div class='body'>{body}</div></div></div></html>")


def quick_banner(service, user):
    minutes, waiting = service.quick_status(user)
    late = minutes is None or minutes > 35
    text = "Quick has not called yet." if minutes is None else f"Last call from Quick: {int(minutes)} min ago."
    text += f" Replies waiting for a label: {waiting}."
    if late:
        text += " It should call every 15 minutes: check the schedule, the tunnel and the permissions in Quick."
    return f'<p><span class="tag {"high" if late else "SENT"}">{"check Quick" if late else "Quick is running"}</span> {e(text)}</p>'


def overview_page(service, user, live=False):
    data, config, sales = service.overview(user), service.config(), service.sales()
    rows = data["transactions"]
    name = lambda t: e(sales[t["sales_id"]]["name"]) if t["sales_id"] in sales else e(t["sales_id"] or "none")
    stats = [("Due in the window", sum(t["decision"] == "INCLUDED" for t in rows)),
             ("Need a person", len(data["attention"])),
             ("Reminders sent", sum(t["reminder"] == "SENT" for t in rows)),
             ("Proposed plans", sum(t["outcome"] == "PROPOSED_PLAN" for t in rows))]
    page = quick_banner(service, user) if live and user["role"] == "operations" else ""
    page += '<div class="stats">' + "".join(f'<div class="stat"><b>{n}</b><span>{s}</span></div>' for s, n in stats) + "</div>"
    page += "<section><h2>Needs a person</h2>" + table(
        ["Transaction", "Priority", "Reason"],
        [[link(a["transaction_id"]), tag(a["priority"]), words(a["reason"])] for a in data["attention"]]) + "</section>"
    if data["unchecked_plans"]:
        page += ("<section><h2>Proposed plans, check before acting</h2><p>Read by AI, not yet checked by a person: "
                 + ", ".join(map(link, data["unchecked_plans"])) + ". Read the reply and save a review.</p></section>")
    page += "<section><h2>All transactions, with the reason</h2>" + table(
        ["ID", "Customer", "Maturity", "Sales", "Decision", "Why", "Reminder", "Reply"],
        [[link(t["transaction_id"]), e(t["customer_name"]), e(t["maturity_date"] or "missing"), name(t),
          tag(t["decision"]), e(t["explanation"]), tag(t["reminder"]), tag(t["outcome"])] for t in rows]) + "</section>"
    crumb = (f"Reference date {config['reference_date']} ({config['time_zone']}), "
             f"window {config['window_days']} calendar days, today included")
    return "Bond maturity follow-up", crumb, f'<div class="page">{page}</div>', "", ""


def side_list(data, current):
    urgent = {a["transaction_id"] for a in data["attention"]}

    def items(rows):
        return "".join(
            f'<a class="item{" on" if t["transaction_id"] == current else ""}" href="/transactions/{quote(t["transaction_id"])}">'
            f'<b>{e(t["transaction_id"])}</b>{tag(t["outcome"] or t["decision"])}'
            f'<small>{e(t["customer_name"])}, {e(t["maturity_date"] or "no date")}</small></a>' for t in rows)

    first = [t for t in data["transactions"] if t["transaction_id"] in urgent]
    rest = [t for t in data["transactions"] if t["transaction_id"] not in urgent]
    return ('<aside class="list"><input id="find" type="search" placeholder="Find a transaction" aria-label="Find a transaction">'
            f'<div class="group">Needs a person <span>{len(urgent)}</span></div>{items(first)}'
            f'<div class="group">Other <span>{len(rest)}</span></div>{items(rest)}</aside>')


def node(kind, image, title, subtitle, text="", badge="", state=""):
    return (f'<div class="node {state}"><header><span class="ico {kind}">{icon(image)}</span>'
            f"<div><b>{title}</b><small>{subtitle}</small></div>{badge}</header>{text}</div>")


def step(main, side=""):
    return f'<div class="step"><div class="lane">{main}</div>{f"<div class=side>{side}</div>" if side else "<div></div>"}</div>'


def question(text, answer):
    return f'<div class="line"></div><div class="ask">{text}</div><div class="ans">{answer}</div><div class="line"></div>'


def flow(t, reminder, deliveries, results, review, live):
    """The path this one transaction has taken so far."""
    line = '<div class="line"></div>'
    out = step(node("", "file", "Source record", f"transactions.csv, record {t['row']}",
                    f"<p>{e(t['customer_name'])}, {e(t['bond_code'])}</p>")
               + line + node("", "rule", "Due date rule", "Code", f"<p>{e(t['explanation'])}</p>", tag(t["decision"])))
    if t["decision"] != "INCLUDED" and not reminder:
        person = t["decision"] in ("DATA_ISSUE", "OVERDUE")
        return out + step(question("Reminder needed?", "No")
                          + (node("person", "person", "Operations checks it", "Person", "<p>On the attention list.</p>", state="alert")
                             if person else node("", "check", "Nothing to do", "Code")))
    status = reminder["status"]
    out += step(line + node("", "mail", "Reminder draft", "Template", f"<p>To {e(reminder['recipient'])}</p>"))
    approved = status in ("APPROVED", "SENDING", "SENT", "FAILED")
    stopped = node("person", "person", "Cancelled", "Person", "<p>Nothing is sent.</p>") if status == "CANCELLED" else ""
    out += step(question("Approved by a person?", "Yes" if approved else "Cancelled" if stopped else "Waiting"), stopped)
    log = "".join(f"<p>{tag(d['result'])} {e(d['error'] or '')}</p>" for d in deliveries)
    out += step(node("", "send", "Send reminder", "Slack" if live else "Simulated",
                    log or ("<p>Result unknown, check Slack.</p>" if status == "SENDING" else "<p>Not sent.</p>"), state="" if deliveries else "wait"))
    if not results:
        return out + step(line + node("", "chat", "Sales reply", "Slack thread" if live else "Simulated inbox", "<p>No reply yet.</p>", state="wait"))
    for r in results:
        suggestion = (f"<p>Evidence: “{e(r['quote'])}”</p>" if r["quote"] else "<p>No valid result for this message.</p>")
        out += step(line + node("", "chat", "Sales reply", e(r["message_id"]), f"<blockquote>{e(r['body'])}</blockquote>")
                    + line + node("ai", "ai", "Amazon Quick reads it", "AI suggestion", suggestion, tag(r["label"]),
                                  "" if r["label"] else "wait"))
        reason = r["review_reason"]
        out += step(question("Passed the code checks?", "No" if reason else "Yes"),
                    node("person", "person", "Needs a person", "Operations", f"<p>{words(reason)}</p>", state="alert") if reason else "")
        if not reason:
            out += step(node("", "check", "Outcome", "Code", "", tag(r["outcome"])))
    if review:
        out += step(line + node("person", "person", "Reviewed by operations", e(review["actor"]),
                                f"<p><b>{words(review['decision'])}</b>: {e(review['note'])}</p>"))
    return out


def conversation(service, user, transaction_id, deliveries, results):
    """The built-in chat, used when Slack is off: the sent reminder and the replies to it."""
    sent = [d for d in deliveries if d["result"] == "SENT"]
    if service.slack or not sent:
        return ""
    names = {k: u["name"] for k, u in service.users().items()}
    out = f"<section><h3>Conversation (simulated chat)</h3><p><b>Operations</b></p><pre>{e(sent[-1]['body'])}</pre>"
    for r in {r["message_id"]: r for r in results}.values():
        out += f"<p><b>{e(names.get(r['from_sales_id'], r['from_sales_id']))}</b></p><blockquote>{e(r['body'])}</blockquote>"
    if service.can_reply(user, transaction_id):
        out += (f'<form class="stack" method="post" action="/transactions/{quote(transaction_id)}/reply">'
                '<textarea name="body" rows="3" maxlength="2000" required aria-label="Your reply" placeholder="What did the customer say?"></textarea>'
                '<button class="main">Reply</button></form>')
    elif user["role"] == "operations":
        out += "<p class='muted'>To answer as sales, switch user at the top right.</p>"
    return out + "</section>"


def transaction_page(service, user, transaction_id):
    t = service.transaction(user, transaction_id)
    operations, base = user["role"] == "operations", f"/transactions/{quote(transaction_id)}"
    r = service.reminder(user, transaction_id)
    if t["decision"] != "INCLUDED" and r and r["status"] != "SENT":
        r = None
    deliveries = service.deliveries(user, transaction_id) if r else []
    results = service.replies(user, transaction_id)
    review = service.current_review(transaction_id, results) if results else None

    panel = ("<section><h3>Transaction</h3>"
             f"<p><b>{e(t['customer_name'])}</b><br>{e(t['bond_code'])}</p>"
             f"<p>Maturity: {e(t['maturity_date'] or 'missing')}<br>Sales: {e(t['sales_id'] or 'none')}</p></section>")
    panel += conversation(service, user, transaction_id, deliveries, results)
    if r:
        panel += (f"<section><h3>Reminder {tag(r['status'])}</h3><p>To: {e(r['recipient'])}<br>Subject: {e(r['subject'])}</p>"
                  f"<pre>{e(r['body'])}</pre>")
        if operations:
            if r["status"] == "DRAFT":
                panel += button(base + "/approve-send", "Approve and send", True, hash=content_hash(r))
                panel += button(base + "/approve", "Approve only", hash=content_hash(r))
            panel += button(base + "/send", "Send to Slack" if service.slack else "Send (simulated)",
                            r["status"] in ("APPROVED", "FAILED"))
            if r["status"] == "SENDING":
                panel += button(base + "/check", "Check Slack", True)
            if r["status"] in ("DRAFT", "APPROVED", "FAILED"):
                panel += button(base + "/cancel", "Cancel")
            if r["status"] not in ("SENDING", "SENT", "CANCELLED"):
                panel += (f'<details><summary>Edit text</summary><form class="stack" method="post" action="{base}/edit">'
                          f'<textarea name="body" rows="9" aria-label="Reminder text">{e(r["body"])}</textarea><button>Save text</button></form></details>')
        panel += "</section>"
    if deliveries:
        panel += "<section><h3>Delivery log</h3>" + "".join(
            f"<p>{tag(d['result'])} {e(d['recipient'])}<br><span class='muted'>{e(d['at'])} {e(d['error'] or '')}</span></p>"
            for d in deliveries) + "</section>"
    if results and operations:
        options = "".join(f'<option value="{d}">{words(d)}</option>' for d in REVIEW_DECISIONS)
        panel += ("<section><h3>Operations review</h3><p>Saved as a proposed plan, not a customer instruction.</p>"
                  f'<form class="stack" method="post" action="{base}/review"><input type="hidden" name="seen" value="{service.evidence(results)}"><select name="decision" aria-label="Decision">{options}</select>'
                  '<input name="note" placeholder="Why? (required)" aria-label="Reason" required><button>Save review</button></form></section>')

    data = service.overview(user)
    ids = list(dict.fromkeys(x["transaction_id"] for x in data["transactions"]))
    at = ids.index(transaction_id)
    tools = "".join(f'<a class="btn" href="/transactions/{quote(ids[i])}">{label}</a>'
                    for i, label in ((at - 1, "Previous"), (at + 1, "Next")) if 0 <= i < len(ids))
    body = (f'<div class="cols">{side_list(data, transaction_id)}<main class="flow">'
            f"{flow(t, r, deliveries, results, review, bool(service.slack))}</main><aside class='panel'>{panel}</aside></div>{FILTER_SCRIPT}")
    return transaction_id, "Follow-up", body, tag(t["decision"]), tools


def replies_page(service, user, live=False):
    items = service.export_for_quick(user)
    load = button("/replies/receive", "Fetch replies from Slack" if service.slack else "Load sample replies", True)
    if not service.slack:
        load += button("/replies/recorded", "Use recorded Quick answers")
        load += ("<p>No Quick account needed: the recorded answers are what Quick really returned for the sample replies on 2026-12-30. "
                 "A reply typed in the chat has no recorded answer. It waits for a person, or for Quick through the steps below.</p>")
    if not items:
        body = ("<section><h2>No replies yet</h2><p>Replies appear only for reminders that were sent.</p>"
                + load + "</section>")
    else:
        body = (
            f"<section>{load}</section>"
            "<section><h2>1. Copy this into the Quick agent</h2><p>Manual step. IDs and text only, no customer names.</p>"
            f'<textarea rows="12" readonly aria-label="Input for Quick">{e(json.dumps(items, ensure_ascii=False, indent=1))}</textarea></section>'
            "<section><h2>2. Paste what Quick returned</h2><p>Code checks it first. It cannot approve, send or confirm anything.</p>"
            '<form class="stack" method="post" action="/replies/import"><textarea name="raw" rows="12" required aria-label="Quick output"></textarea>'
            '<div><button class="main">Import and check</button></div></form></section>')
    if live:
        runs = [a for a in service.audit(user) if a["actor"] == "QUICK"][-8:][::-1]
        body = ("<section><h2>Automatic mode</h2><p>Amazon Quick fetches new replies and returns labels by itself. "
                "Code checks every label. Approval stays with a person.</p>"
                + (table(["Time (UTC)", "Action", "Detail"], [[e(a["at"]), words(a["action"]), e(a["detail"])] for a in runs])
                   if runs else "<p>Quick has not called yet.</p>")
                + f"</section><details><summary>Manual fallback</summary>{body}</details>")
    return "Replies and Amazon Quick", "Operations", f'<div class="page">{body}</div>', "", ""


def audit_page(service, user):
    rows = [[e(a["at"]), e(a["actor"]), words(a["action"]), e(a["transaction_id"] or ""), e(a["detail"])]
            for a in service.audit(user)]
    return "Audit log", "Operations", '<div class="page">' + table(
        ["Time (UTC)", "Who", "Action", "Transaction", "Detail"], rows) + "</div>", "", ""


def make_handler(service, live=False):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _user(self):
            cookie = SimpleCookie(self.headers.get("Cookie", ""))
            return service.users().get(cookie["user"].value) if "user" in cookie else None

        def _reply(self, status, title, crumb, body, pill="", tools=""):
            url = urlparse(self.path)
            message = parse_qs(url.query).get("m", [""])[0]
            page = shell(service, self._user(), url.path, title, crumb, body, message, pill, tools, live).encode()
            self.send_response(status)
            for key, value in (("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(page))),
                               ("Cache-Control", "no-store")):
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(page)

        def _run(self, action):
            try:
                # Only this laptop: another site or a tunnel to this port must not reach the page.
                if self.headers.get("Host") not in [f"{h}:{self.server.server_port}" for h in ("127.0.0.1", "localhost")]:
                    raise Forbidden("Unknown host")
                action()
            except NotFound:
                self._reply(404, "Not found", "Access", "<div class=page>It does not exist or is not assigned to you.</div>")
            except Forbidden:
                self._reply(403, "Not allowed", "Access", "<div class=page>This page is for operations only.</div>")

        def do_GET(self):
            self._run(self._get)

        def do_POST(self):
            self._run(self._post)

        def _get(self):
            url, user = urlparse(self.path), self._user()
            if not user:
                choices = "".join(button("/login", f"{e(u['name'])} ({u['role']})", user=u["id"])
                                  for u in service.users().values())
                return self._reply(200, "Choose a user to continue", "Simulated login, there is no password",
                                   f"<div class=page><section>{choices}</section></div>")
            parts = url.path.strip("/").split("/")
            if url.path == "/":
                page = overview_page(service, user, live)
            elif url.path == "/replies":
                page = replies_page(service, user, live)
            elif url.path == "/audit":
                page = audit_page(service, user)
            elif len(parts) == 2 and parts[0] == "transactions":
                page = transaction_page(service, user, parts[1])
            else:
                raise NotFound(url.path)
            self._reply(200, *page)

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
            if path == "/replies/recorded":
                return self._go("/replies", service.use_recorded_labels(user)[1])
            if path == "/replies/import":
                return self._go("/replies", service.import_quick(user, form.get("raw", ""))[1])
            if len(parts) == 3 and parts[0] == "transactions":
                tid = parts[1]
                def approve_send():
                    done = service.approve(user, tid, form.get("hash", ""))
                    return service.send(user, tid) if done[0] else done

                actions = {
                    "approve-send": approve_send,
                    "approve": lambda: service.approve(user, tid, form.get("hash", "")),
                    "cancel": lambda: service.cancel(user, tid),
                    "send": lambda: service.send(user, tid),
                    "check": lambda: service.check_slack(user, tid),
                    "reply": lambda: service.post_reply(user, tid, form.get("body", "")),
                    "edit": lambda: service.edit(user, tid, form.get("body", "")),
                    "review": lambda: service.review(user, tid, form.get("decision", ""), form.get("note", ""), form.get("seen", "")),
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


def make_server(service, port, live=False):
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(service, live))
