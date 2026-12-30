# How AI was used

An AI assistant (Claude) wrote most of the code and documents and operated Quick in the browser. The candidate set the direction, questioned the design and decided. The rule was simple: **AI output counts only after something other than the AI's own claim has checked it.**

## The way of working

```mermaid
flowchart LR
    A["Brief<br/>rules and assumptions"] --> B["Expected results<br/>written first"]
    B --> C["AI writes code"]
    C --> D["Tests"]
    D --> E["Separate AI reviewers<br/>attack it with scripts"]
    E -->|"bug"| B
    E --> F["Candidate questions<br/>and decides"]
    F -->|"change"| B
    F --> G["Commit"]
```

| Control | Why | Where to see it |
|---|---|---|
| Expected results committed before code and before each Quick test set is run | The answer cannot be fitted to the output | Git history, for example `41aa054` before `6b5a21f`. After the submission, commits were split by topic and renamed; dates, order and content stayed the same |
| Decisions written down with options and cost | The AI proposes, a person decides | [Decision log](reference/decision-log.md) |
| Reviewers with a fresh context: security, architecture, evaluation, production | The author does not see its own mistakes | Example 3 below |
| Labels made twice, the second time blind | One AI's reading is not the truth | [Evaluation](evaluation.md) |
| Failures stay in the evidence | A hidden failure cannot be discussed | [Test evidence](../evidence/test-evidence.md) |

## Where AI was wrong

| # | Date | AI output | How it was checked | Result |
|---|---|---|---|---|
| 1 | 2026-12-29 | The data script reported success, but `transactions.csv` was committed empty (the file was not closed before the commit) | The rule tests failed because no rows were loaded. The assistant then checked the committed file | Data restored from the same definitions, expected results unchanged. The loader now rejects an empty file, because an empty source would look like "nothing is due" |
| 2 | 2026-12-30 | Quick answered "none" to "Which open transactions mature today?" The expected answer was T002 | Compared with the answer fixed before the run. Quick used the real date, not the demo date | Rejected. Adding `reference_date` to the file did not fix it. Asking for "the reference date in the file" did. Rule: code resolves relative dates before anything goes to Quick |
| 3 | 2026-12-30 | AI-written code passed its own 71 tests | Three separate AI reviewers (AWS architecture, evaluation, production) tried to break it and reproduced the bugs with scripts | Fixed, each with a test: a colleague's message could be shown to the wrong sales person, a later AI label could replace a person's decision, and the scorer printed PASS for a wrong plan. A wrong claim about the Slack connector was also removed |
| 4 | 2026-12-30 | The assistant kept copy and paste between Quick and the app (D3) | The candidate rejected it and asked for automation | Replaced by two MCP tools and a schedule (D21) |
| 5 | 2026-12-31 | The assistant proposed DynamoDB for production | The candidate argued for PostgreSQL. The options were compared by how operations will query the data | Changed to PostgreSQL (D22) |
| 6 | 2026-12-31 | AI-written code dropped reminded cases from the attention list when the window became shorter | The candidate said reminded cases must not change. Trying 3 days in a copy showed T003, T007 and T014 disappearing | Fixed, with a test |
| 7 | 2026-12-31 | The assistant reported Quick results of almost 100% | The candidate did not trust them and asked for more and harder tests | 100 stress messages with labels fixed first: 104 of 109. The mistakes and the limits are in `evaluation.md` |

Examples 1 to 3 were caught by tests, fixed answers and AI reviewers. Examples 4 to 7 came from the candidate.

## For the next person who works here with AI

`CLAUDE.md` holds the rules that must not break. `.claude/skills/` holds two procedures used in this project: changing a business rule, and testing Quick. They were written at the end, from what was learned, and did not guide the earlier work.

There are no separate specification files. The brief, the [data and rules](reference/data-and-rules.md) with expected results, and the decision log did that job for a project of this size.
