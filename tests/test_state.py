from datetime import datetime, timedelta, timezone

from monitor.checker import Result
from monitor.state import KEEP_CHECKS, KEEP_DAYS, duration, mark_announced, pending_alert, update

SITE = {"id": "demo", "name": "Demo", "url": "https://example.com"}
START = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
UP = Result(ok=True, ms=120)
DOWN = Result(ok=False, error="HTTP 500")


def run(results, delivered=True, step=timedelta(minutes=10)):
    """Feed results in order and return the last record and all messages."""
    record, messages = None, []
    for i, result in enumerate(results):
        now = START + i * step
        record = update(record, SITE, result, now)
        message = pending_alert(record, now)
        if message:
            messages.append(message)
        if message is None or delivered:
            mark_announced(record)
    return record, messages


def test_no_alert_while_up():
    assert run([UP, UP, UP])[1] == []


def test_one_alert_per_outage_and_one_on_recovery():
    _, messages = run([UP, DOWN, DOWN, DOWN, UP, UP])
    assert len(messages) == 2
    assert "is down" in messages[0] and "HTTP 500" in messages[0]
    assert "back up after 30 min" in messages[1]


def test_new_site_that_is_down_sends_an_alert():
    assert len(run([DOWN])[1]) == 1


def test_undelivered_alert_is_tried_again():
    assert len(run([UP, DOWN, DOWN], delivered=False)[1]) == 2


def test_since_changes_only_with_the_status():
    record, _ = run([UP, DOWN, DOWN])
    assert record["since"] == (START + timedelta(minutes=10)).isoformat()


def test_daily_counts():
    record, _ = run([UP, DOWN, UP])
    assert record["days"] == {"2026-12-19": {"checks": 3, "failed": 1}}


def test_old_history_is_dropped():
    assert len(run([UP] * (KEEP_CHECKS + 5))[0]["checks"]) == KEEP_CHECKS
    assert len(run([UP] * (KEEP_DAYS + 5), step=timedelta(days=1))[0]["days"]) == KEEP_DAYS


def test_duration():
    assert duration(timedelta(seconds=20)) == "1 min"
    assert duration(timedelta(hours=2, minutes=5)) == "2 h 5 min"
    assert duration(timedelta(days=1)) == "1 d"
