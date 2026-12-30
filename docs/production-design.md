# Production design (proposal, not built)

The demo stays small on purpose: the brief asks for a lightweight solution and says production deployment is not required. This page shows what I would build after a successful pilot. Diagram: `architecture-production.png`.

Sizing assumption, to confirm with the client: 10,000 maturities a day, about 20 requests each, 200,000 a day, about 70 per second at a ten-times peak. Compute is not the bottleneck. People approving one by one, and one AI run reading hundreds of replies, are.

## The main change: ask the customer earlier

Large firms do not read replies faster. They remove the need for a reply.

- Fidelity: the customer enrols in Auto Roll in advance and can cancel. Without it, the money goes to the cash position and no action is needed. [1][2]
- VNDIRECT V-Bond: principal and coupon are paid to the securities account at maturity, no action needed, no automatic reinvestment. [3]

So in production:

1. The customer chooses repayment or renewal in the app, logged in, before maturity.
2. No choice means the contract default. Repayment to cash is assumed here; legal must confirm it for each product.
3. Sales are asked only about customers who have not chosen or who need advice.
4. AI reads only the free text that is left.

## Where a person is needed

The brief requires explicit approval or cancellation before a simulated send, so the demo keeps it. It also asks that approval stays "under explicit application or platform controls", and that a generated reply never authorises anything. A release policy in code fits the second rule. It would replace the first one only with the client's agreement.

| Step | Option A: person | Option B: no person | Proposal |
|---|---|---|---|
| Send an internal reminder | Approve each one, or a batch | Code releases it if every rule passes: due, fixed template, active assigned sales, not sent before, under the daily limit | B after the gates below. The rest is held for a person |
| Read a reply | Operations checks every plan | AI label only starts the next step: the customer gets a link to confirm in the app | B. The customer confirms, not the AI and not operations |
| Unclear, conflicting, late, no answer | Person | Automatic second reminder, then a person | A for what remains |
| Money or orders | Customer instruction or contract default, through the existing order system | None. AI has no access | Never AI |

FINRA's December 2026 report lists as effective practice: limited access that keeps agents away from trading, payment and account changes; thresholds for what needs human authorisation; shutdown procedures; and phased implementation based on demonstrated performance. [4] Morgan Stanley tests each AI use case before deployment, runs a daily regression suite, and advisers review AI output before it is final. [5] MAS expects human oversight in proportion to the risk. [6]

## Earning automation

| Stage | Who acts | Move up only if |
|---|---|---|
| 0 Shadow | People work as today, AI output is hidden and compared | 300 or more real replies without a clear plan, none shown as a plan (95% upper bound 1%) |
| 1 Assist | AI suggests, a person confirms each one | Four weeks without a serious error; people change few suggestions |
| 2 Sample | Policy releases normal cases, a person checks a random sample and all exceptions | The sample stays inside the agreed limits for a quarter; the stop switch was tested |
| 3 Exceptions | People see only exceptions | Reviewed every quarter by risk and compliance |

The numbers are proposals. The client's risk team owns them. Any change of model, prompt or tool goes back to stage 0 on the test set before release. One serious error moves the system down a stage automatically.

## Measuring success

| Level | Measure | Target or alarm (proposal) |
|---|---|---|
| Model | Unclear reply shown as a plan | 0; upper bound under 1% before stage 1 |
| Model | Repayment and renewal swapped | 0; reported separately because it is the costly mistake |
| Model | Clear plans found | Over 90%, by language |
| Agent | Tool calls outside the allowed list, repeated or missing calls | 0; alarm on the first |
| Agent | Share sent to a person, share of suggestions people change | Watched weekly; a sudden change is drift |
| System | Duplicate reminders, sales seeing another person's data | 0; incident |
| System | Oldest unread reply, time since the last AI run | Alarm at 30 minutes |
| Business | Customers with a confirmed choice two days before maturity | Compared with today's process |
| Business | Minutes of work per transaction, cost per resolved transaction | Compared with today's process |

Baseline first: measure the manual process for two weeks. Without it, no saving can be claimed.

## Architecture

- **Source:** the bond ledger sends a daily file and changes. The app compares counts with the ledger, so a missing transaction is noticed.
- **Sales channel:** a task in the CRM the sales team already uses, plus a Teams or Slack notification through an approved, archived channel. US broker-dealers must keep business communications for at least three years with an audit trail or in a non-erasable format. [7] The rules that apply to this client must be confirmed. The channel sits behind one adapter, so Slack in the demo is replaceable.
- **Core:** API Gateway with WAF, Lambda, DynamoDB with conditional writes, SQS with a dead-letter queue for sending. All are managed across Availability Zones.
- **Reading replies:** Bedrock reads each reply when it arrives, with a fixed output format. No 15-minute wait and no large batch. Quick stays for operations questions, dashboards and the pilot.
- **Identity:** company SSO. Sales see their own customers, checked in the API. Each function has its own role.
- **Records:** S3 Object Lock keeps every message, prompt version, model version, label, policy result and approval.
- **Environments:** separate accounts for development, test and production. Terraform, reviewed changes, no manual edits in production.

Lambda, not Kubernetes: load is low and uneven. If the client already runs EKS with a platform team, or must run on its own hardware, the same containers with Helm are the better choice.

## Stop switch

One setting turns AI off. Replies then go to people, and nothing is lost because messages are stored before AI reads them. Another setting stops sending. Both are tested every quarter.

## Still unknown

Contract default for each product, volume, CRM and channel in use, data location, retention period, and who may sign off each stage.

## Sources

1. https://www.fidelity.com/fixed-income-bonds/fixed-income-tools-services/auto-roll-program
2. https://www.fidelity.com/fixed-income-bonds/faqs-bonds-maturities
3. https://dautu.vndirect.com.vn/trai-phieu-v-bond/
4. https://www.finra.org/rules-guidance/guidance/reports/2027-finra-annual-regulatory-oversight-report/ai
5. https://openai.com/index/morgan-stanley/
6. https://www.mas.gov.sg/regulation/guidelines/guidelines-on-artificial-intelligence-risk-management-for-financial-institutions
7. https://www.ecfr.gov/current/title-17/chapter-II/part-240/section-240.17a-4
