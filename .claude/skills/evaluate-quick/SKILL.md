---
name: evaluate-quick
description: Test how Amazon Quick reads replies on a new set of messages. Use after a change of prompt, tool or model, or to add harder cases.
disable-model-invocation: true
---

1. Write new messages. Do not reuse a set that was already scored to judge a prompt change.
2. Label them before any run. Let a second labeller, a person if possible, label them without seeing the first labels.
3. Commit messages and both label sets.
4. Run Quick once through the tools: `python3 -m followup stress --quick <tunnel address> --save quick/runs/stress-<n>.json`. It needs the set-up in `docs/reference/quick-automation.md`. The command uses the existing stress set; for a new set, add its files and name in `followup/stress.py` and `followup/evaluate.py`.
5. Commit the raw output before scoring.
6. Run `python3 -m followup evaluate`. Read every mistake. Count false plans separately: one is a fail.
7. Update `docs/evaluation.md`. Write what the number does not prove.
