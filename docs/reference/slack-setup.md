# Slack setup

Optional. Without it, sending and replies are simulated and everything still runs. Use a separate demo workspace with synthetic data only.

1. Create a free workspace at https://slack.com/get-started.
2. Create private channels `bond-s01`, `bond-s02`, `bond-s03`. Leave out `bond-s04` to show a real delivery failure for T014; create it later and retry.
3. Open https://api.slack.com/apps > Create New App > From a manifest. Choose the workspace and paste `slack/manifest.json`. Then open App Manifest in the app settings and check that the name is "Bond follow-up" and three bot scopes are listed.
4. Install the app to the workspace. Copy the Bot User OAuth Token.
5. In each channel, type `/invite @Bond follow-up`.
6. Create a file named `.env` in the project folder with one line: `SLACK_BOT_TOKEN=your token`. Git ignores this file. Never share the token.
7. Check: `python3 -m followup slack-check`
8. Start: `python3 -m followup serve --slack --reset --db slack-demo.db`

`--reset` forgets what was sent, so reminders can be posted again. Leave it out to continue an earlier run.

The app has three permissions: post messages, list private channels it was invited to, and read their history. It cannot read any other channel.

Reply inside the thread of the reminder. A message outside a thread is not read.

After the demo, delete the app or revoke its token.
