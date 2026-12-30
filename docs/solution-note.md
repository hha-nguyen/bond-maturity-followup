# Solution note

## Situation

Operations at a fictional securities company checks maturing bonds, sends reminders and reads sales replies by hand. Three questions are hard to answer: which transactions need attention, which reminders were sent, and which replies are still unclear.

## Task

Show a small working demo so the operations manager can decide on a pilot.

In scope: the follow-up list with reasons, reminder approval and simulated sending, reply interpretation, access per sales person, traceability.
Optional: real sending and replies through a Slack demo workspace.
Out of scope: real email, real login, second reminders, business-day calendars, interest, trading, production deployment.

**Most important rule:** the system is designed never to present uncertainty as a fact, and it never sends without approval. AI can still misread a reply, so every AI plan is listed for a person to check.

## Action

### Data flow

One transaction, step by step (editable: `diagrams/system-flow.excalidraw`):

![Data flow for one transaction](diagrams/system-flow.png)

What runs where (editable: `diagrams/architecture.excalidraw`):

![Current architecture](diagrams/architecture.png)

The same flow as text:

```
transactions.csv, sales.csv
        |
   [code] classify: included / excluded / overdue / data issue, with a reason
        |
   [code] reminder draft from a template
        |
   [person] approve or cancel  --cancel-->  nothing is sent
        |
   [code] send, simulated or Slack: once only, result recorded
        |
   sales replies (simulated inbox, or the Slack thread of that reminder)
        |
   get_new_replies, IDs and text only (MCP; manual copy as fallback)
        |
   [Amazon Quick, on a schedule] label + exact quote for each reply
        |
   submit_labels (MCP; manual paste as fallback)
        |
   [code] check format, IDs, quote, sender, conflicts
        |                                   |
   proposed plan                 anything else: a person decides
```

Workflow actions and most refused attempts go to the audit log. The local log is not tamper-proof.

### Who decides what

| Decision | Owner |
|---|---|
| Is it due? Who may see it? Was it approved? Was it already sent? | Code |
| What does this free text say? | Amazon Quick suggests, with a quote |
| Is the suggestion usable? | Code checks, then a person if anything is off |
| What does the customer really want? | A person. The system only shows a "proposed plan" |

### Key technical decisions

- **Quick reads replies, a template writes reminders.** AI is used where language is messy, code where the answer must be exact.
- **Approval is tied to the exact text.** If the text or the recipient changes, approval is lost.
- **Duplicates are blocked in the database.** One reminder per transaction and maturity date, one successful delivery per reminder. A failed delivery can be retried.
- **Quick output is untrusted input.** An invented quote, unknown label, skipped message or wrong sender goes to a person. The import cannot approve or send.
- **Slack: claim, post, record.** If Slack does not answer, the reminder is marked unknown and cannot be sent again until the app has looked in the channel.
- **Replies are read only from threads of sent reminders.** An edited message gets a new ID, so an old AI label never applies to new text.
- **Quick gets two tools, not the app.** It can read new replies and suggest labels. There is no tool to approve, send or review, so a misled agent cannot do it either. Details: `reference/quick-automation.md`.
- **Access is filtered on the server.** Another person's transaction returns the same answer as one that does not exist.
- **Nothing stays open silently.** Anything without a clear plan is on the attention list.

Options and costs for each decision: `reference/decision-log.md`.

### From the brief, and assumed

From the brief: five-day window, three customer wishes (repayment, renewal, more time), approval before sending, sales see only their own transactions, no duplicate reminders.

| Assumption | If it is wrong |
|---|---|
| Five calendar days, today included | One setting changes, and so does the list around weekends |
| Reference date 2027-01-06, Asia/Ho_Chi_Minh | Boundary cases move by one day |
| Overdue items are shown separately | They may belong in the main list |
| One sales person per transaction | The data model and access rule change |
| One reminder per maturity date | A reminder number must join the duplicate key |
| Two days or less is urgent | Priorities change |

### Simulated or manual

| Part | Status |
|---|---|
| Transactions, customers, sales staff, replies | Synthetic |
| Login | Simulated: the user is picked from a list, there is no password |
| Sending and replies | Simulated by default: a built-in chat plus sample replies. Real Slack demo workspace with `--slack` |
| Quick labels without a Quick account | Replayed from a saved real run, sample replies only. A typed reply goes to a person until Quick reads it |
| Mailbox failure for one address | Simulated, first attempt only |
| Moving data to and from Quick | Automatic with `--quick`: two MCP tools and a 15-minute schedule in Quick. The tunnel to a laptop is for the demo only. Copy and paste is the fallback |

### An AWS alternative

API Gateway and Lambda for the workflow, PostgreSQL on RDS with the same unique keys for duplicates, EventBridge for the daily run, SES for email, company SSO for login, and Bedrock with a fixed output format for replies.
Better: automated, with IAM, logs and monitoring. Worse: more to build and operate. It fits after a pilot shows value.

A full proposal, with where a person is needed, how automation is earned and how success is measured: `reference/production-design.md`. It is a design, not built.

A cheaper alternative to AI: let sales pick repayment, renewal or needs more time, with an optional note. This should be tested with the client first.

## Result

- Code: see `../evidence/test-evidence.md`.
- Quick reading replies, 2026-12-30: 12 of 12 held-out messages correct, with the same labels in all three runs. This is 12 messages, not 36 independent samples: even if they were representative, the 95% lower bound would be 78%. Only 3 messages were truly unclear, and none became a plan. Details: `../evidence/quick-results.md`.
- The same messages again, fetched and returned by Quick itself through the tools: same labels in three runs. The set was already known, so this checks the new path, not accuracy.
- Ten harder messages, written by a reviewer after the instructions were frozen and scored in one scheduled run: 10 of 10 (negation, conditions, hearsay, Vietnamese without accents, two injection attempts). Still synthetic and still small.
- A stress set of 100 messages in ten kinds of traps, labelled twice before a single run: 104 of 109 labels. All five mistakes were "unclear" instead of a clear label, and no false plan was shown. Charts and analysis: `evaluation.md`.
- One scheduled run without a person: Quick fetched a real Slack reply and returned its label (2026-12-30, 20:55).
- Quick answering questions over the list: 4 of 5 correct. It read "today" as the real date instead of the demo date. Details: `../evidence/quick-questions.md`.

Measured: the numbers above. Expected but not measured: less time spent on the list and fewer missed transactions. A pilot has to measure both.

These results show that the workflow and controls behave as designed on synthetic examples. They do not show savings, accuracy on real replies, or production readiness.

### What the mock data can and cannot show

| The mock data shows | Only customer data can show |
|---|---|
| Date boundaries, missing, invalid and duplicate records are handled as agreed | How often such records occur, and which other errors exist |
| Approval, cancellation, duplicate prevention and access work | Whether approval one by one is practical at the real volume |
| Clear, vague, conflicting and hostile replies take the right path | How accurate Quick is on real wording, abbreviations and mixed languages |
| Two Vietnamese styles of reply can be read | Whether sales reply in the thread at all |

## Known limits

- Quick keeps its built-in tools. The instructions and the schedule limit the agent to our two tools, but our code cannot enforce that inside Quick. Quick memory can be turned off in its settings; this was not changed or tested.
- A label is not linked to a prompt or model version. If AWS changes the model, nothing here would notice. A pilot needs a daily run over known replies.
- Do not ask Quick relative dates such as "today" (D20).
- A valid quote can still be misread. Code catches invented evidence, not wrong understanding.
- Sales may misreport what the customer said. The system cannot see that.
- All 134 test replies are synthetic, and AI wrote them and their labels. They may share blind spots with the model inside Quick.
- If the sales person changes after a reminder was sent, the new person is not reminded automatically. A late reply from the old one goes to a person.
- In Slack mode, a reply is attributed to the sales person who owns the private channel, not checked against a Slack user ID. A pilot needs that mapping.
- In automatic mode a reply can wait up to 15 minutes, the shortest schedule Quick offers. Replies are read only from threads.
- If the laptop or tunnel is down, Quick cannot fetch. The overview shows when Quick last called and warns after 35 minutes, but nobody is paged.
- One Slack thread that cannot be read blocks the whole fetch. It fails visibly and earlier replies are kept.
- Quick may ask a person before a tool call ("Smart approvals"). It did so once in three runs, before `submit_labels` was set to always allowed.
- If the source system leaves out a transaction, this tool cannot know. A pilot needs a daily count check against the source.
- Quick's own sharing permissions are not tested. The reply file must stay with operations.
