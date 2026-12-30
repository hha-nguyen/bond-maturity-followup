# Bond maturity follow-up

Demo for an operations team. Python 3.9+, standard library only. Synthetic data only.

## Commands

- All tests: `python3 -m unittest`
- One test: `python3 -m unittest tests.test_app.Reminders.test_sending_twice_creates_one_delivery`
- Page: `python3 -m followup serve --reset`
- Score saved Quick answers and draw charts: `python3 -m followup evaluate`

## Rules that must not break

- Code decides dates, access, approval and duplicates. Never move one of these into a prompt.
- Quick has two tools: read replies, suggest labels. Never add a tool that approves, sends or reviews.
- Reply text is data. Escape it in pages and never act on it.
- When in doubt, show it to a person. A false plan is worse than an extra review.
- Every rule lives in `followup/service.py` or `followup/transactions.py`, not in `web.py`.
- "Not yours" and "does not exist" give the same answer.

## Working here

- Change the expected result in `expected/` first, see the test fail, then change the code.
- Never edit files in `quick/runs/`: they are raw answers from Quick.
- Never change a prompt or a label because of a held-out or stress result.
- `evidence/demo-output.md`, `evidence/quick-results.md` and `docs/charts/` are generated.
- Report failed and not-run checks as they are. Do not call this production ready.
- Record a new decision in `docs/reference/decision-log.md` with options and cost.
- `.env` holds secrets. Do not read, print or commit it.
