# AI assistance log

The brief asks for one or two concrete examples of how AI output was verified, corrected or rejected.
Record only what really happened: what the AI produced, how it was checked, what changed.

| # | Date | AI output | How it was checked | Result |
|---|---|---|---|---|
| 1 | 2026-12-29 | The data script reported success, but `transactions.csv` was committed empty (the file was not closed before the commit) | The rule tests failed because no rows were loaded. The assistant then checked the committed file | Data restored from the same definitions, expected results unchanged. The loader now rejects an empty file, because an empty source would look like "nothing is due" |
| 2 | 2026-12-30 | Quick answered "none" to "Which open transactions mature today?" The expected answer was T002 | Compared with the answer fixed before the run. Quick used the real date, not the demo date | Rejected. Adding `reference_date` to the file did not fix it. Asking for "the reference date in the file" did. Rule: code resolves relative dates before anything goes to Quick |
| 3 | 2026-12-30 | AI-written code passed its own 71 tests | Three separate AI reviewers (AWS architecture, evaluation, production) tried to break it and reproduced the bugs with scripts | Fixed, each with a test: a colleague's message could be shown to the wrong sales person, a later AI label could replace a person's decision, and the scorer printed PASS for a wrong plan. A wrong claim about the Slack connector was also removed |
| 4 | 2026-12-30 | The assistant kept copy and paste between Quick and the app (D3) | The candidate rejected it and asked for automation | Replaced by two MCP tools and a schedule (D21) |
| 5 | 2026-12-31 | The assistant proposed DynamoDB for production | The candidate argued for PostgreSQL. The options were compared by how operations will query the data | Changed to PostgreSQL (D22) |
| 6 | 2026-12-31 | AI-written code dropped reminded cases from the attention list when the window became shorter | The candidate said reminded cases must not change. Trying 3 days in a copy showed T003, T007 and T014 disappearing | Fixed, with a test |
| 7 | 2026-12-31 | The assistant reported Quick results of almost 100% | The candidate did not trust them and asked for more and harder tests | 100 stress messages with labels fixed first: 104 of 109. The mistakes and the limits are in `evaluation.md` |

Role of AI so far: the assistant wrote the analysis and proposed decisions D1 to D16. The candidate reviewed and accepted them on 2026-12-29.

Examples 1 to 3 were found and handled by the assistant through tests and fixed expected answers, not by the candidate. The assistant also operated Quick in the browser for the runs on 2026-12-30.
