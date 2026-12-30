# Handover

## Works

- Follow-up list with a reason for every row
- Approve, cancel, edit, simulated send, failure and retry, duplicate prevention
- Server-side access per sales person
- Slack mode: checked with automated tests and a fake client, plus one manual run in a real demo workspace (T001 sent and answered, T014 failed). Unknown results after a timeout: only tested with the fake client
- Import and checking of Quick output, human review, attention list, audit log
- Amazon Quick fetches replies and returns labels by itself through two MCP tools, see `quick-automation.md`
- Amazon Quick reading replies: 12 of 12 messages on a small synthetic set, same labels in three runs by copy and paste and three through the tools, plus 10 of 10 harder messages in one run. Questions over the list: 4 of 5, see `../evidence/quick-questions.md`

## Incomplete or not tested

- Access inside Quick (Spaces, sharing): not run, it needs a second Quick identity
- Hosting: the MCP tools run on a laptop behind a temporary tunnel. A pilot needs a hosted endpoint, a real identity provider and an alarm when a scheduled run is missed
- Real login, email, Slack user mapping, monitoring, backups: not built

## Confirm before a pilot

| Question | Evidence needed |
|---|---|
| **How well does Quick read real replies?** The biggest uncertainty | Past replies, anonymised, labelled by two people. Count unclear replies shown as clear plans. To claim an error below 2% with 95% confidence, 149 replies without a plan must all pass |
| Calendar or business days? Is today included? | Decision by operations |
| How many transactions per day? | One month of counts. It decides if single approval is a bottleneck |
| Is the assigned sales person always correct in the source? | Sample check against the source system |
| May reply text be processed in Quick, and in which region? | Decision by security and compliance |
| Could sales choose from three options instead of free text? | Short test with a few sales staff |

## Practical next step

Two to four weeks in parallel with the manual process, with one operations team and a few sales staff. Compare missed transactions, wrong readings and time spent. Keep approval for every reminder during the pilot.

## Clean-up

After the demo session: stop the tunnel, delete the Quick schedule, connector and trial account, revoke the Slack bot token, delete the MCP secret and the local databases.
