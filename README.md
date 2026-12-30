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
| Code | 88 of 88 tests pass |
| Quick reads replies, held-out set | 12 of 12 messages, same labels in three runs |
| Quick reads replies, harder set | 10 of 10 messages, one run |
| Quick answers questions over the list | 4 of 5. It read "today" as the real date |
| Access between users inside Quick | Not run, no second identity |

Small synthetic sets: they show the method, not accuracy on real replies.

## Where to look

| Path | Content |
|---|---|
| [docs/solution-note.md](docs/solution-note.md) | Problem, scope, assumptions, data flow, decisions, limits |
| [docs/requirements-check.md](docs/requirements-check.md) | Every request in the brief, with status and evidence |
| [evidence/test-evidence.md](evidence/test-evidence.md) | Inputs, expected and actual results, status |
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
