"""Which transactions need follow-up, and why. Dates are decided here, never by AI."""
import re
from collections import Counter
from datetime import date

EXPLANATIONS = {
    "DUPLICATE_ID": "The transaction ID appears more than once.",
    "INVALID_STATUS": "The status is not open or closed.",
    "ALREADY_CLOSED": "The transaction is closed.",
    "MISSING_DATE": "There is no maturity date.",
    "INVALID_DATE": "The maturity date is not a valid YYYY-MM-DD date.",
    "MISSING_SALES": "No sales person is assigned.",
    "UNKNOWN_SALES": "The assigned sales person is not in the sales list.",
    "PAST_MATURITY": "The maturity date has passed and the transaction is still open.",
    "DUE_IN_WINDOW": "Matures in {days} day(s), inside the {window}-day window.",
    "OUTSIDE_WINDOW": "Matures in {days} days, outside the {window}-day window.",
}


def parse_date(text):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def classify(rows, sales_ids, reference_date, window_days):
    """Return one result per row, in order. No row is dropped."""
    counts = Counter(row["transaction_id"] for row in rows)
    results = []
    for number, row in enumerate(rows, 1):
        decision, reason, days = _decide(row, counts, sales_ids, reference_date, window_days)
        results.append({
            **row,
            "row": number,
            "decision": decision,
            "reason": reason,
            "days_to_maturity": days,
            "explanation": EXPLANATIONS[reason].format(days=days, window=window_days),
        })
    return results


def _decide(row, counts, sales_ids, reference_date, window_days):
    if counts[row["transaction_id"]] > 1:
        return "DATA_ISSUE", "DUPLICATE_ID", None
    if row["status"] not in ("open", "closed"):
        return "DATA_ISSUE", "INVALID_STATUS", None
    if row["status"] == "closed":
        return "EXCLUDED", "ALREADY_CLOSED", None
    if not row["maturity_date"]:
        return "DATA_ISSUE", "MISSING_DATE", None
    maturity = parse_date(row["maturity_date"])
    if maturity is None:
        return "DATA_ISSUE", "INVALID_DATE", None
    if not row["sales_id"]:
        return "DATA_ISSUE", "MISSING_SALES", None
    if row["sales_id"] not in sales_ids:
        return "DATA_ISSUE", "UNKNOWN_SALES", None
    days = (maturity - reference_date).days
    if days < 0:
        return "OVERDUE", "PAST_MATURITY", days
    if days <= window_days:
        return "INCLUDED", "DUE_IN_WINDOW", days
    return "EXCLUDED", "OUTSIDE_WINDOW", days
