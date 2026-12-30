# Amazon Quick: configuration and prompts

Quick has no source code to submit. It is configured in its web page, so this folder holds everything needed to set it up again.

| Part | Setting | File |
|---|---|---|
| Agent `Bond reply reader` (manual) | No sources, web search off | `agent_instructions.md` |
| Agent `Bond reply worker` (automatic) | Tools `get_new_replies` and `submit_labels` only | `agent_instructions_auto.md` |
| Connector `Bond follow-up tools` | Model Context Protocol, service authentication | `../docs/reference/quick-automation.md`, code in `../followup/mcp.py` |
| Schedule | Every 15 minutes, every day, this connector only | `../docs/reference/quick-automation.md` |
| Questions over the list | Default agent, web search off, `input/snapshot.csv` attached | `questions.md` |
| Actual answers | Saved unedited | `runs/`, `../evidence/quick-questions.md` |

# Running Amazon Quick (manual)

1. In Quick: Customize > Agents > Create > From chat > Create from scratch. Ask for an agent named `Bond reply reader` that uses `agent_instructions.md` word for word, with no sources and no web search. Then open Edit and compare the saved instructions with the file. The runs here used the draft version.
2. Open a new chat with this agent (Chat with draft). Paste the content of `input/dev.json` and send.
3. Use the Copy button and save the full answer, unedited, as `runs/dev-1.json`. Text selected from the page loses the backslash in escaped quotes.
4. Run `python3 -m followup evaluate`. If a dev result is wrong, change the instructions, note the change in `CHANGELOG.md`, and run dev again.
5. When dev is good enough, freeze and commit the instructions. Then run `input/holdout.json` three times, each in a new chat, and save `runs/holdout-1.json`, `-2` and `-3`.
6. Do not change the instructions after seeing holdout results. Report failures as they are.
7. In a new chat with the default agent, turn web search off, then ask the questions in `questions.md` and record the answers in `evidence/quick-questions.md`.

Take a screenshot of each run and put it in `evidence/screenshots/`.
