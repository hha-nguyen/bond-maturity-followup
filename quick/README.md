# Running Amazon Quick (manual)

1. In Quick: Customize > Agents > Create. Name it `Bond reply reader`. Paste `agent_instructions.md` into Instructions. Link no Space, connector or action, and turn web search off if the option is shown.
2. Open a new chat with this agent. Paste the content of `input/dev.json` and send.
3. Save the full answer, unedited, as `runs/dev-1.json`.
4. Run `python3 -m followup evaluate`. If a dev result is wrong, change the instructions, note the change in `CHANGELOG.md`, and run dev again.
5. When dev is good enough, freeze and commit the instructions. Then run `input/holdout.json` three times, each in a new chat, and save `runs/holdout-1.json`, `-2` and `-3`.
6. Do not change the instructions after seeing holdout results. Report failures as they are.
7. Ask the questions in `questions.md` and record the answers in `evidence/quick-questions.md`.

Take a screenshot of each run and put it in `evidence/screenshots/`.
