"""Send alerts through a Telegram bot."""

import json
import os
import urllib.request


def send(text: str) -> bool:
    """Return True when the alert needs no retry: it was sent, or Telegram is off."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("  Telegram is not set up, so no alert was sent")
        return True

    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=json.dumps({"chat_id": chat_id, "text": text}).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=10):
            return True
    except Exception as exc:
        # Only the type and code: the full error could show the URL with the token.
        code = getattr(exc, "code", "")
        print(f"  Telegram alert failed ({type(exc).__name__} {code}), will retry next run")
        return False
