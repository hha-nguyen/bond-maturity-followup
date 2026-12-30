"""Everything without a clear proposed plan goes to a person (D17)."""


def attention_list(transactions, outcomes, urgent_days):
    items = {}
    for t in transactions:
        if t["decision"] in ("DATA_ISSUE", "OVERDUE"):
            priority, reason = "high", t["reason"]
        elif t["decision"] == "INCLUDED" or (t["reason"] == "OUTSIDE_WINDOW" and t.get("reminder") == "SENT"):
            # Once sales were asked, the case stays open even if a shorter window leaves it out.
            reason = outcomes.get(t["transaction_id"], "NO_REPLY")
            if reason == "PROPOSED_PLAN":
                continue
            priority = "high" if t["days_to_maturity"] <= urgent_days else "normal"
        else:
            continue
        items[t["transaction_id"]] = {
            "transaction_id": t["transaction_id"], "priority": priority, "reason": reason}
    return sorted(items.values(), key=lambda i: (i["priority"] != "high", i["transaction_id"]))
