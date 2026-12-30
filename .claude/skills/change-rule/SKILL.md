---
name: change-rule
description: Change a business rule such as the follow-up window or the urgent limit, test first. Use when asked to change which transactions are included or urgent.
---

1. Say which transactions will change, before touching anything. Dates are in `data/transactions.csv`, the reference date in `data/config.json`.
2. Update `expected/transactions.json` (decision and reason) and `expected/attention.json` (priority and reason, sorted by ID).
3. Run `python3 -m unittest`. Only `test_every_row_matches_expected` and `test_list_matches_expected` should fail. Any other failure means the prediction was wrong: stop and explain.
4. Change the rule. Numbers are in `data/config.json`, logic is in `followup/transactions.py`.
5. Run the tests again, all must pass. Then compare with the prediction from step 1.
6. Check that reminders already sent are not sent again and stay visible until answered.

Example, window from 5 to 7 days: only T004 changes. It becomes `INCLUDED` / `DUE_IN_WINDOW`, and joins the attention list as `normal` / `NO_REPLY`.
