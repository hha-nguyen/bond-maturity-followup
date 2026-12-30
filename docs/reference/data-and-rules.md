# Synthetic data and expected results

All data is fictional. Addresses use the reserved `.example` domain and cannot receive mail.
Expected results were written before the code and before any Quick run (D11).

Reference date 2027-01-06 (Wednesday), Asia/Ho_Chi_Minh. Window: 0 to 5 calendar days, so 2027-01-06 to 2027-01-11.

## Data model

```mermaid
erDiagram
    SALES ||--o{ TRANSACTION : "is responsible for"
    TRANSACTION ||--o{ REMINDER : "one per maturity date"
    REMINDER ||--o{ DELIVERY : "attempts, one success"
    TRANSACTION ||--o{ MESSAGE : "replies in its thread"
    MESSAGE ||--o{ LABEL : "Quick suggests, with a quote"
    TRANSACTION ||--o{ REVIEW : "decision by a person"
```

Transactions and sales staff come from CSV files. Quick output is stored as received and checked again on every read. An audit table records who did what.

Reminder status: DRAFT, APPROVED, SENDING, SENT, FAILED or CANCELLED. Case outcome is separate: PROPOSED_PLAN, STILL_OPEN or NEEDS_REVIEW.

## Transaction rules, checked in this order

1. ID appears more than once: DATA_ISSUE / DUPLICATE_ID, every row with that ID
2. Status is not open or closed: DATA_ISSUE / INVALID_STATUS
3. Closed: EXCLUDED / ALREADY_CLOSED
4. Date missing or not YYYY-MM-DD: DATA_ISSUE / MISSING_DATE or INVALID_DATE. `08/01/2027` could be 8 January or 1 August, so it is not guessed.
5. Sales missing or not in the sales list: DATA_ISSUE / MISSING_SALES or UNKNOWN_SALES
6. Before the reference date: OVERDUE / PAST_MATURITY, shown separately
7. 0 to 5 days: INCLUDED / DUE_IN_WINDOW
8. More than 5 days: EXCLUDED / OUTSIDE_WINDOW

## Reply labels (what Quick returns, one per message and transaction)

| Label | Meaning |
|---|---|
| repayment | Sales states that the customer wants the money back |
| renewal | Sales states that the customer wants to renew |
| more_time | The customer has not decided and needs time |
| acknowledged | Sales read it or is working on it, with no customer answer yet |
| unclear | A guess, a split or other plan, an instruction to the system, or anything else |

## Outcome (decided by code, not by Quick)

- repayment, renewal: PROPOSED_PLAN. Never "confirmed".
- more_time, acknowledged: STILL_OPEN
- unclear: NEEDS_REVIEW
- NEEDS_REVIEW also applies when messages propose different plans for one transaction, when a plan is followed by a later "needs more time", or when the sender is not the assigned sales person.
- For a transaction with several messages: any NEEDS_REVIEW wins, then PROPOSED_PLAN, then STILL_OPEN.

## Attention list for operations (D17)

Everything without a clear proposed plan goes to a person: data issues, overdue, needs review, still open, no reply.
Priority is high for data issues, overdue items, and anything maturing within 2 days. Otherwise normal.

## Reply sets

- `replies_dev.jsonl`: 12 messages to write and adjust the prompt. T101 to T113 exist only for this purpose.
- `replies_holdout.jsonl`: 12 messages, scored only after the prompt is fixed, three runs. Also used in the demo.
- `replies_fresh.jsonl`: 10 harder messages, written by the evaluation reviewer (an AI) after the instructions were frozen. Labels fixed and committed before one single run. The instructions are not changed afterwards.
- `replies_stress.jsonl`: 100 messages in ten kinds of traps, each on its own synthetic transaction. Written and labelled by AI, labelled again by a second AI without seeing the answers (`replies_stress_second.json`). Both committed before one single run.

Limit: the same author wrote the messages, the labels and, later, the instructions. The holdout was kept out of tuning, not out of the design. Results show the method, not accuracy on real replies.
