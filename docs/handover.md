# Handover

## Works

- Follow-up list with a reason for every row
- Approve, cancel, edit, simulated send, failure and retry, duplicate prevention
- Server-side access per sales person
- Slack mode: checked with automated tests and a fake client, plus one manual run in a real demo workspace (T001 sent and answered, T014 failed). Unknown results after a timeout: only tested with the fake client
- Import and checking of Quick output, human review, attention list, audit log
- Amazon Quick reading replies: 39 of 39 on a small synthetic set. Questions over the list: 4 of 5, see `../evidence/quick-questions.md`

## Incomplete or not tested

- Access inside Quick (Spaces, sharing): not run, it needs a second Quick identity
- Quick API integration: not built, transfer is manual
- Real login, email, Slack user mapping, monitoring, backups: not built

## Confirm before a pilot

| Question | Evidence needed |
|---|---|
| **How well does Quick read real replies?** The biggest uncertainty | 100 to 200 past replies, anonymised, labelled by operations. Count unclear replies shown as clear plans |
| Calendar or business days? Is today included? | Decision by operations |
| How many transactions per day? | One month of counts. It decides if single approval is a bottleneck |
| Is the assigned sales person always correct in the source? | Sample check against the source system |
| May reply text be processed in Quick, and in which region? | Decision by security and compliance |
| Could sales choose from three options instead of free text? | Short test with a few sales staff |

## Practical next step

Two to four weeks in parallel with the manual process, with one operations team and a few sales staff. Compare missed transactions, wrong readings and time spent. Keep approval for every reminder during the pilot.

## Clean-up

Delete the Amazon Quick trial account after the demo session.
