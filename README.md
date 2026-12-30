# Bond maturity follow-up: demo

Helps an operations team see bond transactions maturing in the next five days, approve reminders to the right sales staff, and track their replies.

- **Code** decides dates, access, approval and duplicates.
- **Amazon Quick** reads free-text replies and suggests a label with an exact quote.
- **A person** approves every reminder and decides anything unclear.

All data is synthetic. Login is simulated. Sending and replies are simulated by default, or use a real Slack demo workspace. This is a demo, not a production system.

## How it works

![One transaction, from the list to a decision](docs/system-flow.png)

## Architecture

![Current architecture](docs/architecture.png)

Quick calls the app, never the other way round. It has two tools: read new replies and submit labels. It has no tool to approve or send.

The diagram shows the full set-up with Slack and Quick. The default command below needs neither: a built-in chat replaces Slack, and recorded answers replace the live Quick call.

## Run

Python 3.9 or later. No packages to install, no secrets needed.

```bash
python3 -m unittest                    # automated checks
python3 -m followup serve --reset      # web page at http://127.0.0.1:8080
python3 -m followup demo               # full workflow, writes evidence/demo-output.md
python3 -m followup evaluate           # scores saved Quick outputs, writes evidence/quick-results.md
```

### Try the whole flow in the browser

Nothing to set up: no Slack, no Quick account. After `serve --reset`, open the page and choose Operations.

1. Open T001, read the reminder, press **Approve and send**. Try sending again: there is no second reminder.
2. Switch user to Lan Tran, open T001 and answer in the **Conversation** box. Lan cannot open T006, it belongs to Hoa.
3. Switch back to Operations. The typed reply waits for a person, because no AI has read it. Save a review.
4. Send T002, T006 or T007 too. Then on **Replies**, press **Load sample replies** and **Use recorded Quick answers**. These are the answers Quick really returned on 2026-12-30.

To have Quick read your own typed reply, copy the input from the Replies page into the agent and paste its answer back. See [quick/README.md](quick/README.md).

Optional, with your own accounts:

```bash
python3 -m followup serve --slack                      # real Slack workspace, see docs/slack-setup.md
python3 -m followup serve --slack --quick https://...  # Quick fetches replies by itself, see docs/quick-automation.md
```

Reproducing the Quick part: [quick/README.md](quick/README.md).

## Results

| Check | Result |
|---|---|
| Code | 89 of 89 tests pass |
| Quick reads replies, held-out set | 12 of 12 messages, same labels in three runs |
| Quick reads replies, harder set | 10 of 10 messages, one run |
| Quick reads replies, stress set built to break it | 104 of 109 labels, one run. All 5 mistakes were too careful: "unclear", so a person looks |
| Quick answers questions over the list | 4 of 5. It read "today" as the real date |
| Access between users inside Quick | Not run, no second identity |

![Expected label against Quick's label](docs/charts/stress-confusion.svg)

Each row is the correct label, each column is what Quick said. Yellow is a mistake that only costs a person some time. Red would be a plan the customer never gave: there is none.

Synthetic messages: they show the method, not accuracy on real replies. How it was measured, where it fails and how many real replies are needed: [docs/evaluation.md](docs/evaluation.md).

## Security in one minute

Assume the AI will be fooled. It sees only IDs and reply text, and returns only a label and a quote. It has no tool to approve or send, code checks every answer, and a person reads every plan. Threats, attacks tried and known gaps: [docs/security.md](docs/security.md).

## Where to look

| Path | Content |
|---|---|
| [docs/solution-note.md](docs/solution-note.md) | Problem, scope, assumptions, data flow, decisions, limits |
| [docs/requirements-check.md](docs/requirements-check.md) | Every request in the brief, with status and evidence |
| [evidence/test-evidence.md](evidence/test-evidence.md) | Inputs, expected and actual results, status |
| [docs/evaluation.md](docs/evaluation.md) | How Quick was tested, with charts and every mistake |
| [docs/security.md](docs/security.md) | Threats, controls, attacks tried, known gaps |
| [evidence/demo-output.md](evidence/demo-output.md) | Output of the full workflow |
| [docs/handover.md](docs/handover.md) | What works, what does not, what to confirm before a pilot |
| [docs/ai-assistance-log.md](docs/ai-assistance-log.md) | How AI output was checked, corrected or rejected |
| [docs/decision-log.md](docs/decision-log.md) | Every decision, with options and cost |
| [docs/03-data-and-expected.md](docs/03-data-and-expected.md) | Data model, business rules, expected outcomes |
| [docs/production-design.md](docs/production-design.md) | Proposal for after a pilot, not built |
| [docs/time-log.md](docs/time-log.md) | Time spent |

## Changing the rule

Example: five days to seven.

1. In `expected/transactions.json`, set T004 to `INCLUDED` and `DUE_IN_WINDOW`. In `expected/attention.json`, add T004 after T003 with priority `normal` and reason `NO_REPLY`.
2. Run the tests: two fail, because the rule has not changed yet.
3. Set `window_days` to 7 in `data/config.json`.
4. Run the tests again: all pass. Refresh the page: T004 is included. Reminders already sent are not sent again.

## Production proposal

Not built. The brief does not ask for a production deployment; this supports the technical discussion. Details: [docs/production-design.md](docs/production-design.md).

![Production proposal, not built](docs/architecture-production.png)
