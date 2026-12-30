# Agent instruction versions

- v1, 2026-12-29: first version, written from the label definitions. Dev run on 2026-12-30: 13/13, no change needed. Frozen before the holdout runs.

Automatic mode, `agent_instructions_auto.md`, 2026-12-30: same labels and rules, input and output go through the tools. Rule 5 and the unclear label were reworded because Quick refused to publish quoted attack phrases. Frozen before the tool-holdout runs, no change after. The dev set was not run again with this wording.

`runs/tool-holdout-*.json` are the labels stored by the app after each run, each with an empty database and a new chat. The three files are identical because Quick returned the same labels and quotes each time.
