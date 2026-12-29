# AI assistance log

The brief asks for one or two concrete examples of how AI output was verified, corrected or rejected.
Record only what really happened: what the AI produced, how it was checked, what changed.

| # | Date | AI output | How it was checked | Result |
|---|---|---|---|---|
| 1 | 2026-12-29 | The data script reported success, but `transactions.csv` was committed empty (the file was not closed before the commit) | The rule tests failed because no rows were loaded. The assistant then checked the committed file | Data restored from the same definitions, expected results unchanged. The loader now rejects an empty file, because an empty source would look like "nothing is due" |

Role of AI so far: the assistant wrote the analysis and proposed decisions D1 to D16. The candidate reviewed and accepted them on 2026-12-29.

Example 1 was found and fixed by the assistant through tests, not by the candidate.

To add during the work: Quick answers that were wrong, and code the candidate corrected.
