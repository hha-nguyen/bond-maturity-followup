# Requirements check

Every request in the brief, and where to find it. Status: Done, Partly, or Not done. Checked on 2026-12-31.

## Business outcomes

| Brief | Status | Where |
|---|---|---|
| See transactions needing follow-up, the sales person, and why each is included or excluded | Done | Overview page, `evidence/demo-output.md` section 1 |
| Review a reminder, approve or cancel before a simulated send | Done | Transaction page, demo output sections 2 and 3 |
| See what was sent, to whom, and if it succeeded | Done | Delivery log, demo output section 3 |
| Read free-text replies, separate a proposed plan from an unresolved reply, show what needs a person | Done | Demo output sections 5 and 6 |
| Answers and drafts can be traced to records and messages; uncertain stays visible | Done | Message ID and exact quote for each label, source IDs in `evidence/quick-questions.md` |
| Sales see only their own transactions | Done in the app, login is simulated | Demo output section 4, tests R10 |
| Repeating an action creates no duplicate | Done | Tests R6 |

## Rules

| Brief | Status | Where |
|---|---|---|
| Amazon Quick does a meaningful part | Done | Reads replies on a schedule, answers questions over the list |
| Code for a substantive part | Done | `followup/` |
| Dates, access and approval under application control | Done | `transactions.py`, `service.py` |
| Generated text cannot confirm, authorise or execute | Done | Quick has no such tool; test R11 |
| Source messages are data, also when they try to change instructions | Done | 14 messages with instructions inside (4 in the first sets, 10 in the stress set): all labelled unclear. `security.md` |

## Data and assumptions

| Brief | Status | Where |
|---|---|---|
| Small synthetic dataset with ordinary, boundary, incomplete and conflicting cases | Done | `data/`, 20 rows and 34 replies, plus 100 stress replies for the evaluation |
| Fictional identities, addresses that cannot receive mail | Done | `.example` domain |
| Reference date, time zone, rules, expected outcomes | Done | `03-data-and-expected.md`, `expected/` |
| Brief separated from assumptions | Done | `solution-note.md` |
| What mock data can show, what needs customer data | Done | `solution-note.md` |

## Submission

| Brief | Status | Where |
|---|---|---|
| Implementation, data, dependencies, run instructions | Done, run from a clean clone. No accounts needed for the default flow | `README.md` |
| Quick configuration and prompts, no secrets | Done | `quick/`, `quick-automation.md` |
| Solution note with data-flow diagram, decisions, simulated steps, limits | Done | `solution-note.md` |
| Test evidence with inputs, expected, actual, status; code and Quick separate | Done. One Quick question and five stress labels failed and are reported | `evidence/`, `evaluation.md` |
| Demo outputs, handover, AI examples | Done | `evidence/demo-output.md`, `handover.md`, `ai-assistance-log.md` |
| Four-hour limit | Done by the candidate's estimate; review time was not timed exactly | `time-log.md` |

## Prepared for the session

| Brief | Where |
|---|---|
| Small rule change and its effect | `README.md`, "Changing the rule" |
| An alternative for the AWS discussion | `solution-note.md`, `production-design.md` (proposal, not built) |
| One uncertainty, the evidence, a next step | `handover.md` |

## Not done, and stated as such

- Access between two users inside Quick: not run, there is no second Quick identity.
- Retry of T014 in the real Slack workspace: not run. The simulated retry is tested.
- Real login, email, second reminders, production deployment: out of scope.
