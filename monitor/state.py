"""Keep the history of every site and decide when an alert is due."""

from datetime import datetime, timedelta

from .checker import Result

KEEP_CHECKS = 144  # the last 24 hours at one check every 10 minutes
KEEP_DAYS = 90


def update(previous: dict | None, site: dict, result: Result, now: datetime) -> dict:
    """Return the site's new record. The previous one is left unchanged."""
    previous = previous or {}
    status = "up" if result.ok else "down"
    stamp = now.isoformat(timespec="seconds")

    days = {day: dict(counts) for day, counts in previous.get("days", {}).items()}
    today = days.setdefault(now.date().isoformat(), {"checks": 0, "failed": 0})
    today["checks"] += 1
    today["failed"] += 0 if result.ok else 1
    oldest = (now.date() - timedelta(days=KEEP_DAYS - 1)).isoformat()

    return {
        "id": site["id"],
        "name": site["name"],
        "url": site["url"],
        "status": status,
        "since": previous["since"] if previous.get("status") == status else stamp,
        "error": result.error,
        # The status people were last told about. A new site is assumed to be up.
        "announced": previous.get("announced", "up"),
        "down_since": previous.get("down_since"),
        "checks": [
            *previous.get("checks", []),
            {"t": stamp, "ok": result.ok, "ms": result.ms},
        ][-KEEP_CHECKS:],
        "days": {day: counts for day, counts in days.items() if day >= oldest},
    }


def pending_alert(record: dict, now: datetime) -> str | None:
    """Return the message to send, or None if people already know the status."""
    if record["status"] == record["announced"]:
        return None
    if record["status"] == "down":
        return f"🔴 {record['name']} is down\n{record['error']}\n{record['url']}"
    started = record.get("down_since")
    lasted = f" after {duration(now - datetime.fromisoformat(started))}" if started else ""
    return f"🟢 {record['name']} is back up{lasted}\n{record['url']}"


def mark_announced(record: dict) -> None:
    record["announced"] = record["status"]
    record["down_since"] = record["since"] if record["status"] == "down" else None


def duration(delta: timedelta) -> str:
    minutes = max(1, round(delta.total_seconds() / 60))
    days, minutes = divmod(minutes, 1440)
    hours, minutes = divmod(minutes, 60)
    parts = [(days, "d"), (hours, "h"), (minutes, "min")]
    return " ".join(f"{value} {unit}" for value, unit in parts if value)
