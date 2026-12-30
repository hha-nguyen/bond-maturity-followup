# Automatic mode: Amazon Quick calls the app

Status: code and the public door are tested. The first run by Quick itself is recorded in `../evidence/quick-results.md` when done.

```
Slack thread -> [app] get_new_replies -> [Amazon Quick, on a schedule] label + quote -> submit_labels -> [app] checks
```

Quick gets two tools over MCP and nothing else. There is no tool to approve, send, review or read customer names. A person still approves every reminder.

## Run

1. Put `MCP_CLIENT_ID` and `MCP_CLIENT_SECRET` (long random values) in `.env`.
2. Start a tunnel to the tools port only: `ngrok http 8095`.
3. `python3 -m followup serve --slack --db slack-demo.db --quick https://<tunnel address>`
4. In Quick: Customize > Connectors > Create > Cloud connector > Model Context Protocol. Endpoint `https://<tunnel address>/mcp`, service authentication, token URL `https://<tunnel address>/token`.
5. Create an agent with `../quick/agent_instructions_auto.md`, link the two tools, publish it, then add a schedule. AWS documents 15 minutes as the shortest interval.

## Controls

- The operations page is on another port and is not reachable through the tunnel.
- Tokens last one hour. Wrong or missing tokens get 401.
- Every label goes through the same checks as a manual import.
- A reply keeps its first label. A repeated or late call changes nothing.
- An edited Slack message counts as new and is read again.
- Stop the tunnel and the door is closed. Manual copy and paste stays as the fallback on the Replies page.
