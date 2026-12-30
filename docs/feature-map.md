# Feature map

From each request in the brief to its code, test and evidence. Checked on 2026-12-31.

## Features

| # | The brief asks for | Code | Main tests | See it |
|---|---|---|---|---|
| F1 | Which transactions need follow-up, whose they are, and why | `followup/transactions.py` | `tests/test_rules.py` Transactions | [Demo output](../evidence/demo-output.md) 1 |
| F2 | Review, approve or cancel a reminder before a simulated send | `followup/service.py` approve, cancel, edit | `tests/test_app.py` Reminders | Demo output 2, 3 |
| F3 | What was sent, to whom, and if it worked | `followup/service.py` send, deliveries | `test_failed_delivery_is_visible_and_retry_sends_once` | Demo output 3 |
| F4 | No duplicate reminder | `followup/store.py` unique keys | `test_sending_twice_creates_one_delivery`, `test_simultaneous_sends_create_one_delivery` | Demo output 3 |
| F5 | Read free-text replies: proposed plan or unresolved | Amazon Quick, then `followup/replies.py` checks it | `tests/test_evaluate.py`, `tests/test_app.py` QuickOutput | [Evaluation](evaluation.md) |
| F6 | What still needs a person | `followup/attention.py`, review in `service.py` | `test_no_reply_is_never_silent` | Demo output 6 |
| F7 | Trace answers to records and messages, keep doubt visible | `followup/replies.py` quote and ID checks | `test_invented_quote_goes_to_review` | Demo output 5 |
| F8 | Sales see only their own transactions | `followup/service.py` transactions, transaction | `test_url_guessing_is_refused_and_leaks_nothing` | Demo output 4 |
| F9 | Amazon Quick does a meaningful part | `followup/mcp.py`, prompts in `quick/` | `tests/test_mcp.py` | [Quick set-up](../quick/README.md) |
| F10 | Messages are data, also when they give orders | No tool to act, checks in `replies.py` | `test_import_changes_no_reminder` | [Security](security.md) |

Added beyond the brief: a built-in chat, optional Slack, and labels fetched by Quick on a schedule.

## What to submit

| The brief asks for | Status | Where |
|---|---|---|
| Implementation, synthetic data, run instructions | Done, run from a clean clone | [README](../README.md) |
| Quick configuration and prompts, no secrets | Done | [quick/](../quick/README.md) |
| Solution note with data flow, decisions, simulated steps, limits | Done | [Solution note](solution-note.md) |
| Test evidence, code and Quick apart | Done. One Quick question and five stress labels failed and are reported | [Test evidence](../evidence/test-evidence.md) |
| Demo outputs and handover | Done | [Handover](handover.md) |
| One or two examples of checking AI | Done, seven examples | [AI usage](ai-usage.md) |

## Not done

- Access between two users inside Quick: not run, there is no second Quick identity.
- Retry of T014 in the real Slack workspace: not run. The simulated retry is tested.
- Real login, email, second reminders, production deployment: out of scope.
