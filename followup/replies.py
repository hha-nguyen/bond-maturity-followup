"""Check what Quick returned, then decide the outcome in code.

Quick only suggests a label and a quote. It cannot confirm a plan or trigger an action.
"""
import json
import re

PLANS = {"repayment", "renewal"}
LABELS = PLANS | {"more_time", "acknowledged", "unclear"}
FIELDS = ("message_id", "transaction_id", "label", "quote")


def parse_output(raw):
    """Accept plain JSON or JSON inside one code fence. Anything else is an error."""
    text = raw.strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
    try:
        output = json.loads(fenced.group(1) if fenced else text)
    except json.JSONDecodeError as error:
        raise ValueError(f"Not valid JSON: {error}") from None
    if not isinstance(output, list):
        raise ValueError("Output is not a JSON list.")
    return output


def _squash(text):
    return " ".join(text.split())


def _targets(message, known_ids):
    """Transactions a message is about: those it names, otherwise its thread."""
    named = [t for t in re.findall(r"\bT\d{3}\b", message["body"]) if t in known_ids]
    return list(dict.fromkeys(named)) or [message["thread_transaction_id"]]


def route(messages, output, owners):
    """Return (results, import_errors).

    messages: source replies. output: parsed JSON from Quick.
    owners: transaction_id -> assigned sales_id.
    Every message gets at least one result, even if Quick skipped it.
    """
    errors = []
    if not isinstance(output, list):
        errors.append("Output is not a JSON list.")
        output = []

    by_id = {m["message_id"]: m for m in messages}
    found = {}
    for position, item in enumerate(output, 1):
        if not isinstance(item, dict) or not all(isinstance(item.get(f), str) for f in FIELDS):
            errors.append(f"Item {position}: missing or non-text field.")
        elif item["message_id"] not in by_id:
            errors.append(f"Item {position}: unknown message {item['message_id']}.")
        else:
            found.setdefault((item["message_id"], item["transaction_id"]), []).append(item)

    results = []
    for message in messages:
        expected = _targets(message, owners)
        returned = [t for (m, t) in found if m == message["message_id"]]
        for transaction_id in list(dict.fromkeys(expected + returned)):
            items = found.get((message["message_id"], transaction_id), [])
            results.append(_check(message, transaction_id, items, expected, owners))

    _mark_conflicts(results)
    for result in results:
        if result["review_reason"]:
            result["outcome"] = "NEEDS_REVIEW"
        elif result["label"] in PLANS:
            result["outcome"] = "PROPOSED_PLAN"
        else:
            result["outcome"] = "STILL_OPEN"
    return results, errors


def _check(message, transaction_id, items, expected, owners):
    item = items[0] if items else {}
    label, quote = item.get("label"), item.get("quote", "")
    if not items:
        reason = "MISSING_OUTPUT"
    elif len(items) > 1:
        reason = "DUPLICATE_OUTPUT"
    elif transaction_id not in expected:
        reason = "TRANSACTION_NOT_IN_MESSAGE"
    elif label not in LABELS:
        reason = "INVALID_LABEL"
    elif not quote.strip() or _squash(quote) not in _squash(message["body"]):
        reason = "QUOTE_NOT_FOUND"
    elif owners.get(transaction_id) != message["from_sales_id"]:
        reason = "SENDER_NOT_ASSIGNED"
    elif label == "unclear":
        reason = "UNCLEAR"
    else:
        reason = None
    return {
        "message_id": message["message_id"],
        "transaction_id": transaction_id,
        "sent_at": message["sent_at"],
        "from_sales_id": message["from_sales_id"],
        "body": message["body"],
        "label": label,
        "quote": quote,
        "review_reason": reason,
    }


def _mark_conflicts(results):
    """Different plans, or a plan followed by "needs more time", go to a person."""
    by_transaction = {}
    for result in results:
        if result["review_reason"] is None:
            by_transaction.setdefault(result["transaction_id"], []).append(result)
    for group in by_transaction.values():
        plans = [r for r in group if r["label"] in PLANS]
        if not plans:
            continue
        first_plan = min(r["sent_at"] for r in plans)
        reopened = any(r["label"] == "more_time" and r["sent_at"] > first_plan for r in group)
        if len({r["label"] for r in plans}) > 1 or reopened:
            for result in group:
                if result["label"] in PLANS or result["label"] == "more_time":
                    result["review_reason"] = "CONFLICT"


def transaction_outcomes(results):
    """One outcome per transaction. Needs review always wins."""
    rank = {"NEEDS_REVIEW": 0, "PROPOSED_PLAN": 1, "STILL_OPEN": 2}
    outcomes = {}
    for result in results:
        current = outcomes.get(result["transaction_id"])
        if current is None or rank[result["outcome"]] < rank[current]:
            outcomes[result["transaction_id"]] = result["outcome"]
    return outcomes
