# AI assistance log

The brief asks for one or two concrete examples of how AI output was verified, corrected or rejected.
Record only what really happened: what the AI produced, how it was checked, what changed.

| # | Date | AI output | How it was checked | Result |
|---|---|---|---|---|
| 1 | 2026-12-29 | The data script reported success, but `transactions.csv` was committed empty (the file was not closed before the commit) | The rule tests failed because no rows were loaded. The assistant then checked the committed file | Data restored from the same definitions, expected results unchanged. The loader now rejects an empty file, because an empty source would look like "nothing is due" |
| 2 | 2026-12-30 | Quick answered "none" to "Which open transactions mature today?" The expected answer was T002 | Compared with the answer fixed before the run. Quick used the real date, not the demo date | Rejected. Adding `reference_date` to the file did not fix it. Asking for "the reference date in the file" did. Rule: code resolves relative dates before anything goes to Quick |
| 3 | 2026-12-30 | AI-written code passed its own 71 tests | Three separate AI reviewers (AWS architecture, evaluation, production) tried to break it and reproduced the bugs with scripts | Fixed, each with a test: a colleague's message could be shown to the wrong sales person, a later AI label could replace a person's decision, and the scorer printed PASS for a wrong plan. A wrong claim about the Slack connector was also removed |

Role of AI so far: the assistant wrote the analysis and proposed decisions D1 to D16. The candidate reviewed and accepted them on 2026-12-29.

These examples were found and handled by the assistant through tests and fixed expected answers, not by the candidate. The assistant also operated Quick in the browser for the runs on 2026-12-30.

To add: code or decisions the candidate corrected.
