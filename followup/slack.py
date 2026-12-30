"""Slack client: post a reminder, read its thread. Standard library only."""
import html
import json
import os
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .data import ROOT

# Slack says these can happen after part of the work was done.
MAYBE_DONE = {"fatal_error", "internal_error", "request_timeout", "service_unavailable"}


class SlackError(Exception):
    """Slack refused the call. Nothing was posted."""


class SlackUnknown(Exception):
    """No clear answer. The message may or may not have been posted."""


def token_from_env():
    if os.environ.get("SLACK_BOT_TOKEN"):
        return os.environ["SLACK_BOT_TOKEN"]
    path = ROOT / ".env"
    for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
        key, _, value = line.partition("=")
        if key.strip() == "SLACK_BOT_TOKEN" and value.strip():
            return value.strip().strip("\"'")
    raise SystemExit("SLACK_BOT_TOKEN is missing. See docs/slack-setup.md.")


def channel_name(sales_id):
    return f"bond-{sales_id.lower()}"


class Slack:
    def __init__(self, token):
        self._token = token

    def call(self, method, **params):
        request = Request(f"https://slack.com/api/{method}", urlencode(params).encode(),
                          {"Authorization": f"Bearer {self._token}"})
        try:
            with urlopen(request, timeout=10) as response:
                data = json.load(response)
        except HTTPError as error:
            kind = SlackUnknown if error.code >= 500 else SlackError
            raise kind(f"HTTP {error.code}") from None
        except (URLError, OSError, ValueError) as error:
            raise SlackUnknown(f"No answer from Slack ({type(error).__name__})") from None
        if not data.get("ok"):
            code = data.get("error", "unknown_error")
            raise (SlackUnknown if code in MAYBE_DONE else SlackError)(code)
        return data

    def _pages(self, method, key, **params):
        cursor = ""
        while True:
            data = self.call(method, limit=200, **params, **({"cursor": cursor} if cursor else {}))
            yield from data[key]
            cursor = data.get("response_metadata", {}).get("next_cursor", "")
            if not cursor:
                return

    def channel(self, sales_id):
        """The private channel of one sales person. Only its members can read it."""
        name = channel_name(sales_id)
        for c in self._pages("conversations.list", "channels", types="private_channel", exclude_archived="true"):
            if c["name"] == name and c.get("is_member"):
                return c["id"]
        raise SlackError(f"private channel #{name} not found, or the app is not invited")

    def post(self, sales_id, text):
        try:
            channel = self.channel(sales_id)
        except SlackUnknown as error:  # Failed before posting, so a retry is safe.
            raise SlackError(str(error)) from None
        data = self.call("chat.postMessage", channel=channel, text=html.escape(text, quote=False),
                         mrkdwn="false", unfurl_links="false")
        return data["channel"], data["ts"]

    def find(self, sales_id, text, since):
        """Look for a reminder whose delivery result is unknown."""
        channel = self.channel(sales_id)
        wanted = html.escape(text, quote=False).splitlines()[0]
        for m in self._pages("conversations.history", "messages", channel=channel, oldest=f"{since:.6f}"):
            if m.get("bot_id") and html.unescape(m.get("text", "")).startswith(html.unescape(wanted)):
                return channel, m["ts"]
        return None

    def replies(self, channel, thread_ts):
        """Messages written by people in one thread. The edit time marks a changed text."""
        found = []
        for m in self._pages("conversations.replies", "messages", channel=channel, ts=thread_ts):
            if m["ts"] == thread_ts or m.get("bot_id"):
                continue
            found.append({
                "ts": m["ts"], "edited": m.get("edited", {}).get("ts", ""), "user": m.get("user", ""),
                "sent_at": datetime.fromtimestamp(float(m["ts"]), timezone.utc).isoformat(timespec="microseconds"),
                "body": html.unescape(m.get("text", "")) or "(message without text)"})
        return found
