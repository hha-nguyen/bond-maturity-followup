# Production design (proposal, not built)

The demo stays small on purpose: the brief asks for a lightweight solution and says production deployment is not required. This page shows what I would build after a successful pilot. Diagram: `../diagrams/architecture-production.png`.

Sizing assumption, to confirm with the client: 10,000 maturities a day, about 20 requests each. That is 200,000 a day, about 7 per second over an 8-hour day, 70 at a ten-times peak. Compute is not the bottleneck. People approving one by one, and one AI run reading hundreds of replies, are.

## The main change: ask the customer earlier

Some products need no reply at all, others need an order in time.

- Fidelity pays matured bonds to cash. Auto Roll is opt-in, for Treasuries and some CDs only. [1][2]
- VNDIRECT V-Bond pays principal and coupon at maturity with no action. [3]
- VNDIRECT DBOND customers must place a sell order before a cut-off, and get an SMS at least 7 days before. [8]

So the default and the cut-off are stored per product, and in production:

1. The customer chooses in the app, logged in, before the product cut-off.
2. No choice means the contract default for that product. Legal confirms each default.
3. Every customer without a choice is reminded on fixed dates. Code decides this, never an AI label.
4. Sales are asked only about customers who have not chosen or who need advice. AI helps to sort what they write.

Reminders count back from the cut-off in business days, not from maturity. Renewal is a new purchase: eligibility, documents, price and availability are checked again.

## Where a person is needed

The brief requires explicit approval or cancellation before a simulated send, so the demo keeps it. It also asks that approval stays "under explicit application or platform controls", and that a generated reply never authorises anything. A release policy in code fits the second rule. It would replace the first one only with the client's agreement.

| Step | Option A: person | Option B: no person | Proposal |
|---|---|---|---|
| Send an internal reminder | Approve each one, or a batch | Code releases it if every rule passes: due, fixed template, active assigned sales, not sent before, under the daily limit | B after its own gate below. The rest, and any recent change of sales person, is held |
| Read a reply | Operations checks every plan | AI sorts replies for staff. The plan counts only when the customer chooses in the app | B. The customer decides, not the AI and not operations |
| Unclear, conflicting, late, no answer | Person | Second reminder on a fixed date, then a person | A for what remains |
| Money or orders | Customer instruction or contract default, through the existing order system | None. AI has no access | Never AI |

FINRA's December 2026 report lists as effective practice: limited access that keeps agents away from trading, payment and account changes; thresholds for human authorisation; shutdown procedures; phased implementation based on demonstrated performance; and all agent activity under human supervision. [4] According to an OpenAI customer story, Morgan Stanley tests each AI use case before deployment and runs a daily regression suite, and advisers review the output of its meeting-notes tool. [5] MAS guidelines, effective from October 2027, expect oversight in proportion to the risk. [6] These are references, not rules for this client.

## Earning automation

| Stage | Who acts | Move up only if |
|---|---|---|
| 0 Shadow | People work as today, AI output is hidden and compared | 300 or more real replies without a clear plan, none shown as a plan (95% upper bound 1%) |
| 1 Assist | AI suggests, a person confirms each one | Reviewers catch at least 95% of deliberately wrong suggestions mixed into their work, and a second independent reading of a sample finds no serious error |
| 2 Sample | Normal cases pass, a person checks a random sample and all exceptions | The sample stays inside the agreed limits for a quarter; the stop switch was tested |
| 3 Exceptions | People see only exceptions | Reviewed every quarter by risk and compliance |

- Reminders have their own gate, because they are code and not AI: the release policy runs in shadow on 300 reminders and releases none that a person would hold.
- The 1% holds only for independent, representative replies, a fresh set and one frozen version. English and Vietnamese are counted separately. Moving from Quick to Bedrock restarts stage 0.
- Any change of model, prompt or tool passes the full test set before release. One serious error moves the system down a stage.
- The numbers are proposals. The client's risk team owns them. A simple start: automate when the error rate is below the cost of a review divided by the cost of an error.

## Measuring success

| Level | Measure | Target or alarm (proposal) |
|---|---|---|
| Model | Unclear reply shown as a plan, and its share of all plans shown | 0; upper bound under 1% before stage 1 |
| Model | Repayment and renewal swapped | 0; reported separately because it is the costly mistake |
| Model | Clear plans found | Over 90%, by language |
| People | Deliberately wrong suggestions caught by reviewers | At least 95%; lower means people just click yes |
| System | Duplicate reminders, sales seeing another person's data | 0; incident |
| System | Oldest unread reply, undelivered reminders before a cut-off | Alarm at 30 minutes; alarm on the first |
| Business | Missed cut-offs per 10,000 | Compared with today's process |
| Business | Customers with a confirmed choice before the product cut-off | Compared with today's process |
| Business | Minutes of work per transaction | Compared with today's process |

Share sent to a person is watched as a sign of drift, not as success.

Proof of value: measure today's process for two weeks, then split sales teams at random into today's process, three buttons, and free text with AI. The buttons may win.

## Architecture

- **Source:** the bond ledger stays the source of truth and is only read: a nightly file or a read replica, outside busy hours. Changes during the day can come later as events or change data capture. The app compares IDs, dates and principal totals with the ledger, so a missing transaction is noticed.
- **Sales channel:** a task in the CRM the sales team already uses, plus a Teams or Slack notification through an approved, archived channel. US broker-dealers must keep business communications for at least three years, with an audit trail or in a non-erasable format. [7] The rules for this client must be confirmed. The channel sits behind one adapter, so Slack in the demo is replaceable.
- **Core:** API Gateway with WAF, Lambda, PostgreSQL on RDS (Multi-AZ, RDS Proxy), SQS with a dead-letter queue.
- **Why PostgreSQL:** operations will keep asking for new filters and reconciliations, the data is relational and the volume is small. DynamoDB also has transactions and would fit if the queries were few and fixed.
- **No duplicate sends:** the state change and the send request are saved in one transaction (an outbox table), then a worker puts the request on the queue. Each send has a fixed key. If the result is unknown, the app checks the channel before retrying.
- **Reading replies:** Bedrock reads each reply when it arrives, with a fixed output format and no tools. Quick stays for operations questions, dashboards and the pilot.
- **Customer instruction:** versioned, locked at the cut-off, sent to the existing order system, then matched with the order and the cash.
- **Records:** message, prompt version, model version, label, policy result and approval for every case.
- **Environments:** separate accounts for development, test and production. Terraform and reviewed changes.

Lambda, not Kubernetes: load is low and uneven. If the client already runs EKS with a platform team, or must run on its own hardware, the same business rules can run in containers with Helm, with new adapters for storage and queues.

## Security

| Risk | Control |
|---|---|
| Wrong person sees or changes data | Company SSO for staff, separate customer identity, ownership checked in the API and again by row-level security in the database, one role per function |
| Phishing through our own messages | Messages never contain a login link, only "open your app". Step-up login, the final choice is shown again, a receipt is sent |
| Replayed or changed instruction | Bound to customer, transaction, version and expiry; used once |
| Prompt injection in a reply | One reply per AI call, no tools, fixed output, code checks. The label cannot send, approve or trade |
| Insider changes text, rules or prompt | Two people for every change of policy, prompt, model or stop switch; the author cannot release it |
| Records changed or deleted | S3 Object Lock in a separate account for IDs and hashes. Message text has its own retention, because locked data cannot be deleted when privacy law asks for it. Legal decides |
| Personal data reaches the model or logs | Names and account numbers masked first; reply text kept out of application logs |
| Data leaves the country | Quick chooses the inference Region itself and this cannot be configured. [9] Legal must accept that, or we use Bedrock in a permitted Region |
| Keys lost or misused | Key administrators are not key users; alarm on a scheduled deletion |

## Stop switch

One setting stops AI calls. Replies then go to people, and nothing is lost because messages are stored before AI reads them. Another setting stops sending. Turning either back on needs two people. Both are tested every quarter.

## Still unknown

Default and cut-off for each product, volume, CRM and channel in use, permitted data location, retention period, recovery targets, and who may sign off each stage.

## Sources

1. https://www.fidelity.com/fixed-income-bonds/fixed-income-tools-services/auto-roll-program
2. https://www.fidelity.com/fixed-income-bonds/faqs-bonds-maturities
3. https://dautu.vndirect.com.vn/trai-phieu-v-bond/
4. https://www.finra.org/rules-guidance/guidance/reports/2027-finra-annual-regulatory-oversight-report/ai
5. https://openai.com/index/morgan-stanley/
6. https://www.mas.gov.sg/news/media-releases/2026/mas-sets-out-supervisory-expectations-on-responsible-ai-adoption-by-financial-institutions
7. https://www.ecfr.gov/current/title-17/chapter-II/part-240/section-240.17a-4
8. https://support.vndirect.com.vn/hc/vi/articles/36447519588889
9. https://docs.aws.amazon.com/quick/latest/userguide/regions.html
