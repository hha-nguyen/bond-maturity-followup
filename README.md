# Bond maturity follow-up: demo

Helps an operations team see bond transactions maturing in the next five days, approve reminders to the right sales staff, and track their replies. Code decides dates, access and approval. Amazon Quick interprets free-text replies. A person decides anything unclear.

All data is synthetic. Login is simulated. Sending and replies are simulated by default, or use a real Slack demo workspace.

## Run

Python 3.9 or later. No packages to install, no secrets needed.

```bash
python3 -m unittest                    # automated checks
python3 -m followup serve --reset      # web page at http://127.0.0.1:8080
python3 -m followup serve --slack      # same page with a real Slack workspace, see docs/slack-setup.md
python3 -m followup serve --slack --quick https://...  # Quick fetches and labels replies by itself, see docs/quick-automation.md
python3 -m followup demo               # full workflow, writes evidence/demo-output.md
python3 -m followup evaluate           # scores saved Quick outputs, writes evidence/quick-results.md
```

Reproducing the Quick part: `quick/README.md`.

## Where to look

| Path | Content |
|---|---|
| `docs/solution-note.md` | Problem, scope, assumptions, data flow, decisions, limits |
| `docs/handover.md` | What works, what does not, what to confirm before a pilot |
| `evidence/test-evidence.md` | Inputs, expected and actual results, status |
| `docs/decision-log.md` | Every decision, with options and cost |
| `docs/03-data-and-expected.md` | Business rules and expected outcomes |
| `docs/ai-assistance-log.md` | How AI output was checked and corrected |
| `docs/*.vi.md` | Working notes in Vietnamese |
| `data/config.json` | Reference date, window and urgency rule |

## Changing the rule

Set `window_days` to 7 in `data/config.json` and refresh the page: T004 is now included. The tests then fail on purpose, because the expected results were agreed for 5 days.
