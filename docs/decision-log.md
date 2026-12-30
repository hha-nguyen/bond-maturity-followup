# Decision log

Rule: every decision is added here when it is made, not reconstructed at the end.
Status: Proposed (suggested by the AI assistant, not yet reviewed), Accepted, Changed, Rejected.
Only the candidate changes a status. D1 to D16 were proposed by the AI assistant and accepted by the candidate on 2026-12-29 (D12 came from the candidate's question). Changed decisions stay in the log with the reason.

## Summary

| ID | Decision | Status |
|---|---|---|
| D1 | Treat a wrongly "clear" reply as the worst error | Accepted |
| D2 | Quick interprets sales replies; reminders use a code template | Accepted |
| D3 | Quick with manual file transfer; Plus trial replaced by Enterprise trial | Changed |
| D4 | "Next five days" = calendar days, today included | Accepted |
| D5 | Fixed reference date 2027-01-06, Asia/Ho_Chi_Minh | Accepted |
| D6 | Code validates Quick output before anyone sees it as a plan | Accepted |
| D7 | Access filter in the app, not in a prompt | Accepted |
| D8 | SQLite with a UNIQUE constraint for duplicate prevention | Accepted |
| D9 | Conflicting replies go to a person; the latest does not win | Accepted |
| D10 | Do not call the result production ready | Accepted |
| D11 | Fix data and expected results before code and before running Quick | Accepted |
| D12 | Keep human approval in the demo, relax it by risk after a pilot | Accepted |
| D13 | Add an "acknowledged" reply type that keeps the item open | Accepted |
| D14 | Score Quick on a held-out set, three runs, exact match, no LLM judge | Accepted |
| D15 | Send Quick only IDs and message text, no customer names | Accepted |
| D16 | Raise structured replies as a cheaper alternative to AI | Accepted |
| D17 | Every edge case alerts a person, with two priority levels | Accepted |
| D18 | Tie approval to the exact text and recipient | Proposed |
| D19 | Real sending and replies through Slack, simulated mode kept | Accepted |
| D20 | Do not send relative dates to Quick; code states the date | Proposed |
| D21 | Quick calls the app through two MCP tools on a schedule; copy and paste becomes the fallback | Accepted, replaces D3 |
| D22 | PostgreSQL, not DynamoDB, in the production proposal | Accepted, proposed by the candidate |

## Details

### D1. A wrongly "clear" reply is the worst error
- Options: optimise for fewer reviews, or for fewer wrong plans.
- Why: an extra review costs minutes. A wrong plan misstates what the customer wants.
- Cost: operations reviews some replies that were fine.
- Would change if: pilot data shows the review queue is too long to be useful.
- Say it: "I'd rather ask a person one extra time than misstate a customer's decision."

### D2. Quick interprets replies, a template writes reminders
- Options: Quick for questions over the list, for drafting, or for reading replies.
- Why: free text is where rules are weak and a model helps. A reminder needs the exact ID, date and recipient, which a template always gets right.
- Cost: reminders read less naturally.
- Would change if: the client wants reminders adapted to each salesperson.
- Say it: "I used AI where language is messy, and code where the answer must be exact."

### D3. Quick Plus trial with manual file transfer
- Options: Plus trial (no AWS account), or Enterprise trial (API access).
- Why: AWS documentation lists API access as Enterprise only. Enterprise needs an AWS account and is billed after 30 days. The brief accepts manual transfer.
- Cost: not automated, and a person can paste the wrong file. Import checks reduce that risk.
- Would change if: the client moves to a pilot.
- Say it: "The transfer is manual, and I say so. The checks at import are what I would keep in a pilot."

### D3 update, 2026-12-29
- Plus sign-up failed at AWS phone verification (`startSMS` returned `INTERMITTENT`), so Quick was set up as an Enterprise trial on an existing AWS account.
- API access is now possible, but the transfer stays manual to fit the four-hour limit. The API is a next step.
- The trial must be deleted before it is billed.

### D4. "Next five days" = calendar days, today included
- Options: calendar or business days; today included or not.
- Why: simplest reading, and including today avoids missing the most urgent case.
- Cost: over a weekend, staff have fewer working days to act.
- Would change if: operations works in business days. This should be the first question to the client.
- Say it: "The rule is in one place, so I can change it in front of you."

### D5. Fixed reference date 2027-01-06, Asia/Ho_Chi_Minh
- Options: today's real date, or a fixed date.
- Why: results stay the same on every run. This window crosses a weekend, so it shows the effect of D4.
- Cost: the demo does not follow the real clock.

### D6. Code validates Quick output first
- Options: trust Quick, review everything, or validate then route.
- Why: code can check the format, the IDs and whether the quoted text exists in the message. Anything failed, vague or conflicting goes to a person. A clear reply is still only "proposed".
- Cost: a valid quote can still be misread, so this lowers the risk and does not remove it.
- Rejected: using the model's own confidence score as a gate. It has not been calibrated.
- Say it: "The model proposes, code checks, and a person decides."

### D7. Access filter in the app
- Options: instructions in the prompt, one Quick Space per salesperson, or a filter in the app.
- Why: a prompt is not an access control. The Space with all records is for operations only.
- Cost: users are picked from a list, so identity is simulated. Quick permissions are untested until a second identity is available.
- Would change if: a pilot provides company login.

### D8. SQLite with a UNIQUE constraint
- Options: JSON files, or a small database.
- Why: the database refuses a second reminder even if the button is clicked twice.
- Cost: one local file, not built for many users.
- Would change if: this moves to AWS, for example PostgreSQL on RDS with the same unique keys (D22).
- Say it: "Duplicate prevention lives in the database, not in the button."

### D9. Conflicting replies go to a person
- Options: the latest reply wins, or a person decides.
- Why: a later message may be a correction or a mistake, and the system cannot know which.
- Cost: more reviews.

### D10. Do not call it production ready
- Why: the brief says synthetic examples do not establish production readiness. Login, monitoring, real email and real data are missing.
- Instead: list what works, what is simulated, and what a pilot must confirm.
- Say it: "The core rules are tested. It is a demo, and here is what is missing for a pilot."

### D11. Expected results come first
- Why: writing them after seeing the output would make the test meaningless.
- Evidence: file history will show the expected results were saved before the first Quick run.

### D12. Keep human approval now, relax it by risk later
- Raised by the candidate: does approval become a bottleneck, and can it be removed once tests pass?
- Options: always approve, never approve, or decide by the cost of a mistake.
- Why: the brief requires approval, and synthetic tests are not enough evidence to remove it. After a pilot, routine internal reminders could go out automatically. A customer's decision should still be confirmed by a person.
- Reference: Amazon Treasury sets this boundary by how costly a mistake is.
- Unknown: daily volume. Ask the client.
- Say it: "Where a person stays depends on how costly a mistake is."

### D13. "Acknowledged" is not an answer
- Why: "Noted, I'll call the customer" shows the reminder was read, but gives no plan. The item stays open.
- Reference: in the Amazon Treasury workflow, an acknowledgment leaves the task open.

### D14. How Quick is scored
- Options: one run on all examples, an LLM judge, or exact match on a held-out set.
- Why: the labels are a fixed list, so code can compare them exactly. Outputs vary, so the held-out set runs three times.
- Hard gate: no unclear reply may appear as a clear plan. One case fails the check.
- Cost: about 24 replies is small. ByteByteGo suggests starting with 50 to 100. Report this as a limit.
- Say it: "This shows the method. It doesn't prove accuracy on real replies."

### D15. No customer names in Quick
- Why: Quick needs the message and its ID to interpret a reply. Code joins the customer data back afterwards.
- Cost: a real message may contain names in its text, so a pilot needs masking.

### D16. Question the need for AI
- Alternative: sales choose Repayment, Renewal or Need more time, with an optional note.
- Why: it removes most ambiguity at the source. The brief asks for free text, so the demo handles free text.
- Say it: "Before a pilot, I'd ask if sales could just pick an option. That may be cheaper than AI."

### D17. Every edge case alerts a person
- Raised by the candidate: edge cases should always alert a human.
- Gap it fixed: "OK" or "couldn't reach her" stayed open, but nobody was told.
- Rule: anything without a clear proposed plan is on the attention list. Data issues, overdue items and anything maturing within 2 days are high priority.
- Cost: a longer list, so the two priorities keep urgent items visible. The 2-day limit is an assumption to confirm with the client.
- Say it: "Nothing stays open silently."

### D18. Approval is tied to the exact text and recipient
- Options: approve the reminder as a whole, or approve one exact version.
- Why: otherwise someone could approve one text and send another. If the text or the sales person changes, approval is lost.
- Cost: a small correction needs a second approval.
- Say it: "You approve what you saw, not whatever is there later."

### D19. Slack for sending and replies
- Requested by the candidate: "Do it properly, with Slack or Teams."
- Options: simulated inbox only, Slack, or Teams.
- Why Slack: a free workspace and an internal app are enough. Teams usually needs a business tenant and admin approval.
- Why one private channel per sales person: only its members see the customer data. Threads tie each reply to one transaction.
- Why a button and not live events: events need a public server or an open connection. A button is enough for a demo.
- Also fixes a flaw: replies used to appear for reminders that were never sent.
- Cost: one secret to protect, one more failure mode (unknown result), and more code to explain. Simulated mode stays, so a reviewer can run everything without Slack.
- Say it: "If Slack does not answer, we do not guess. We check the channel before sending again."

### D20. No relative dates in questions to Quick
- Found on 2026-12-30: "mature today" was answered with the real date, even when the file stated its reference date.
- Options: tell Quick the date in the instructions, or state the date in every question.
- Why: the date is a business rule, and rules belong to code (D6).
- Cost: free questions typed by operations can still contain "today". A pilot needs a prepared question list or a check.
- Say it: "Quick wasn't wrong about the calendar. My question was unclear, so now the date is always explicit."

### D21. Quick calls the app, two tools only
- Options: keep copy and paste; the Slack connector built into Quick; our own MCP tools.
- Why not the Slack connector: it can read threads, but it would give Quick wide access to Slack and skip our checks on who replied to which reminder.
- Why our own tools: Quick sees IDs and text only, and the existing checks stay in code.
- Cost: a public address with OAuth, one more thing that can fail, and up to 15 minutes of delay.
- Found on the way: Quick refused to publish the first wording of the instructions, which quoted attack phrases. The rule now describes them instead.
- Say it: "The AI has two tools into our app. Neither can approve or send. It can still suggest a wrong label, so a person checks every plan."

### D22. PostgreSQL in the production proposal
- Proposed by the candidate. The AI assistant had first written DynamoDB.
- Options: PostgreSQL on RDS, Aurora PostgreSQL, DynamoDB.
- Why: the data is relational, and operations will keep asking for new filters and reports. Row-level security adds a second access check. "We need ACID" is not the reason, because DynamoDB also has transactions.
- Cost: instance size, failover and connections have to be managed.
- Would change if: queries are few and fixed (DynamoDB), or the load is much larger (Aurora).
- The audit log goes to S3 with Object Lock, because it is only added to and must not change.
- Say it: "Both can work. I choose PostgreSQL because operations will keep asking new questions."
