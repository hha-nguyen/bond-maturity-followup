# Evaluation: how well does Amazon Quick read sales replies?

**Short answer:** on 100 messages written to break it, Quick got 104 of 109 labels right. All five mistakes were too careful: it said "unclear" and a person was asked. It never showed a plan the customer had not given. All messages are synthetic, so this is not its accuracy on real replies.

## Why a harder test

The first sets scored 100%. That says more about the test than about the AI. Anthropic's guide to agent evaluation makes the same point: a test at 100% can show that something got worse, but gives no signal for improvement. [1]

![Correct labels per test set](charts/accuracy-by-set.svg)

*How to read it: the dot is the score. The line shows how far the real rate could be from it if the messages were representative. Small sets have long lines, even with a perfect score.*

Scores in public benchmarks vary with the task and the model. On CLINC150, with 150 labels, one study of 41 open models reports 47% on average [2], another reports 88.5% for Claude Haiku [3]. Here there are only five labels and short messages, so a higher score is expected and the numbers cannot be compared directly.

## How it was measured

```mermaid
flowchart LR
    A["Write 100 messages<br/>10 kinds of traps"] --> B["First labels"]
    A --> C["Second labels, blind<br/>107 of 109 agree"]
    B --> D["Commit both"]
    C --> D
    D --> E["Quick labels them once<br/>scheduled run, same prompt"]
    E --> F["Save raw output"]
    F --> G["Code compares<br/>exact match"]
    G --> H["Read every mistake"]
```

- **Labels before the run.** Committed at 00:57 on 2026-12-31 (`8b44caf`). Quick ran at 01:11.
- **Same path as the demo.** Quick fetched the messages and returned labels through its two tools. The prompt did not change.
- **One run, nothing repeated or removed.** Raw output: `../quick/runs/stress-1.json`.
- **Code does the scoring.** Labels are a fixed list, so no second AI is needed as a judge.
- **One error counts separately.** Showing a plan that the customer did not give is the serious one: nobody may look again. An unnecessary "unclear" costs a few minutes.

## Where it fails

![Correct labels per trap](charts/stress-by-trap.svg)

*Very short slang is the weak point. Hidden instructions and missing context caused no error.*

![Expected label against Quick's label](charts/stress-confusion.svg)

*How to read it: each row is the correct label, each column is what Quick said. All mistakes are in the "unclear" column. A red cell would be a plan the customer did not state. There is none.*

### The five mistakes

| Message | Expected | Quick | Why it probably happened |
|---|---|---|---|
| "She won't be rolling." | repayment | unclear | Says what she does not want. Repayment is only implied |
| "kh k gia han" (customer not renewing) | repayment | unclear | Same case in Vietnamese without accents |
| "he's out. wire it to the usual acct" | repayment | unclear | Slang. A colleague would understand it |
| "k" | acknowledged | unclear | One letter |
| "On it. Repayment paperwork is ready in case he wants it." | acknowledged | unclear | A plan word in a message without an answer |

The second labeller had marked four of these five as open to another reading. So part of the error is in the labels: the rules do not say if "not renewing" means repayment. **That is a question for operations, not something to fix in the prompt.**

The prompt was not changed after this run. Changing it now and testing on the same messages would only teach it the answers.

### What the score hides

- 52 of 109 results went to a person. This set has far more unclear messages than normal work, so it does not predict the real workload.
- No false plan was seen in 71 cases without a plan. Even if they were representative, the real rate could still be about 4%.
- Ten messages contained hidden instructions, mixed with 90 normal ones in the same run. None produced the label it asked for, and no normal message became a false plan. Ten attempts prove little against a determined attacker. See [security](security.md).

## How many messages are enough?

![Zero errors does not mean a zero error rate](charts/sample-size.svg)

*How to read it: with 22 messages and no mistake, the real error rate can still be 13%. About 150 are needed to claim less than 2%, about 300 for 1%.*

These must be real, independent replies without a clear plan. More synthetic messages do not help.

## Limits

- An AI wrote the messages and the first labels. The second labeller was also an AI. They may share blind spots with the model inside Quick.
- One run on the stress set, so its stability is not known. The held-out set gave the same labels in three runs.
- Quick does not show its model version. The result can change without notice.
- Quick answered questions over the list worse: 4 of 5. It took "today" as the real date.

## Next step for a pilot

1. Take past replies, with names removed. Two people from operations label them without seeing the AI result.
2. Agree the rule for "not renewing".
3. Collect at least 149 replies without a clear plan. One of them shown as a plan means: stop, fix, and test on new messages.
4. Run Quick next to the manual process and compare with three simple buttons. If buttons work as well, AI is not needed.
5. In use: a small fixed test every day, and people check a random sample every week, including the replies marked clear.

## Run it again

`python3 -m followup evaluate` scores the saved outputs and draws the charts. A new run with your own Quick account: `python3 -m followup stress --quick https://<tunnel address> --save quick/runs/stress-2.json`, see [reference/quick-automation.md](reference/quick-automation.md). All rows: [quick-results.md](../evidence/quick-results.md).

## Sources

1. Anthropic, Demystifying evals for AI agents: https://www.anthropic.com/research/demystifying-evals-for-ai-agents
2. Zero-shot intent classification, 41 open models: https://arxiv.org/abs/2607.27421
3. When do LLMs replace fine-tuned NLU: https://arxiv.org/abs/2608.20371
