# Security

Starting point: **assume the AI will be fooled.** The controls limit what a fooled AI can do. They do not depend on it noticing an attack.

## What an attacker can write, and where it stops

```mermaid
flowchart LR
    R["Sales reply<br/>untrusted text"] --> A1["App<br/>stores it first"]
    A1 -->|"ID and text only"| Q["Amazon Quick<br/>can be fooled"]
    Q -->|"label and quote only"| C{"Code checks<br/>ID, label, quote, sender"}
    C -->|"fails or unclear"| P["Person decides"]
    C -->|"passes"| L["Proposed plan<br/>still listed for a person"]
    Q -. "no tool exists" .-> X["Approve, send, trade"]
    style R fill:#f3c6bf,color:#000
    style Q fill:#fbeecb,color:#000
    style X fill:#eeeeee,color:#000,stroke-dasharray: 5 5
```

This follows the main principle in *Design Patterns for Securing LLM Agents against Prompt Injections*: once an agent has read untrusted input, that input must not be able to trigger a consequential action. [1] AWS gives the same advice for Quick: limit untrusted content, and limit the actions an assistant can take. [2]

Why not rely on the model to resist: in AgentDojo, a public benchmark with 629 security cases, attacks still succeeded against the best agents in up to about a quarter of cases. Giving the agent fewer tools lowered this to 7.5%. [3] That benchmark is from 2024 and other models, so the numbers are a reason for the design, not a forecast for Quick.

## Each step distrusts the step before it

Output does not become safe because our own agent produced it. If a reply fools Quick, its answer carries the problem to the next step. Anthropic calls the mistake *trust escalation*: treating a sub-agent's output as more trustworthy than raw tool results because it "came from us". [5]

| Step | Reads | Treats it as | Check before use |
|---|---|---|---|
| App | Bond file | Data that can be wrong | Missing, invalid and duplicate records are held |
| Quick | Sales reply | Data, never instructions | Prompt rule only. This is the weak check, so nothing depends on it alone |
| App | Label and quote from Quick | Untrusted input | Known ID, allowed label, quote exists in the reply, right sender, no conflict |
| Person | Proposed plan | A suggestion | Reads the original reply next to it |
| Send | Approval | Valid only for the exact text and recipient | Compared with the app's own record |

## Three things that should not meet in one agent

| Ingredient of a data leak | In this demo | For a pilot |
|---|---|---|
| Private data | Transaction ID and reply text. No customer name field, but sales may type one | Mask names and account numbers first |
| Untrusted text | Yes, every reply | Cannot be removed |
| A way out | Our two tools offer none. **Quick's own built-in tools are not under our control** | Turn off web search and other built-in tools by policy, and test it |

## Main risks, mapped to the OWASP Top 10 for Agentic Applications 2026 [4]

| Risk | What could happen here | Control | Evidence | What is left |
|---|---|---|---|---|
| ASI01 Goal hijack | A reply tells the AI to label everything "renewal" | No tool to act, code checks, a person reads every plan | Injection messages in the [evaluation](evaluation.md) | A wrong label can still pass the checks |
| ASI02 Tool misuse | Extra or repeated calls, broken input | Two tools, fixed schema, first label wins, unknown IDs refused | `tests/test_mcp.py` | Quick's built-in tools |
| ASI03 Identity and privilege | Stolen secret, sales reading other customers | Server-side access filter, one-hour tokens, operations page only on this laptop | Tests R10 and D7 | Login is simulated. No lockout on the token endpoint |
| ASI04 Supply chain | A dependency or the model changes | No third-party packages in the app | `README.md` | A label is not tied to a model version |
| ASI05 Code execution | Reply text runs as code | Text is escaped in the page and never executed | `test_message_text_is_escaped` | None known in the app |
| ASI06 Memory poisoning | One reply influences another | Labels are checked one by one | One run: 10 hostile replies among 90 normal ones, and no normal one became a false plan | One batch shares one context, and Quick memory was not turned off |
| ASI08 Cascading failure | One wrong label travels on | A label never triggers a message or an order | `test_import_changes_no_reminder` | None known in the app |
| ASI09 Too much trust in AI | People click "yes" without reading | The original reply and the quote are shown together | Not measured | Mix in known wrong labels and count how many are caught |
| ASI10 Rogue agent | The agent runs when it should not | Stop the tunnel and the door is closed | Manual check | No alarm to a person on duty |

ASI07, communication between agents, does not apply: there is one agent.

## Tested by attack

| Attack | Result |
|---|---|
| Lan opens a transaction of Hoa by typing the URL | "Not found", nothing leaks, attempt logged |
| Send twice, and eight times at once | One reminder |
| Call the tools without a token, or open the page through the tunnel | 401 and 404 |
| Open the page with a foreign host name | 403. This was a real hole, found in a review and fixed |
| Ten replies with hidden instructions, in English and Vietnamese, one encoded | All labelled unclear by Quick, so a person looks. One run |
| Invented quote, unknown ID, malformed output | Goes to a person or is refused |
| Late AI label after a person decided | The decision stays. This was a real bug, fixed |

Details: [test evidence](../evidence/test-evidence.md).

## Known gaps

- Simulated login, and one operations person can edit, approve and send.
- The local audit log can be changed by anyone with access to the file.
- The token endpoint has no rate limit. The secret must be long and random.
- Quick reads several replies in one run, so a hostile reply shares a context with honest ones. In a pilot: one reply per call, no tools.
- Where Quick processes text cannot be chosen. Legal must agree before real data is used.

Controls planned for a pilot: [production design](reference/production-design.md#security).

## Sources

1. Beurer-Kellner et al., 2025: https://arxiv.org/abs/2506.08837
2. AWS, security best practices in Quick: https://docs.aws.amazon.com/quick/latest/userguide/security-best-practices.html
3. Debenedetti et al., AgentDojo, 2024: https://arxiv.org/abs/2406.13352
4. OWASP: https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/
5. Anthropic, How we contain Claude across products: https://www.anthropic.com/research/how-we-contain-claude
