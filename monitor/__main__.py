"""Run one round of checks: python -m monitor"""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from . import state, telegram
from .checker import check

ROOT = Path(__file__).resolve().parent.parent
SITES_FILE = Path(os.environ.get("SITES_FILE", ROOT / "sites.json"))
STATUS_FILE = Path(os.environ.get("STATUS_FILE", ROOT / "data" / "status.json"))


def main() -> None:
    sites = json.loads(SITES_FILE.read_text(encoding="utf-8"))
    history = {}
    if STATUS_FILE.exists():
        saved = json.loads(STATUS_FILE.read_text(encoding="utf-8"))
        history = {record["id"]: record for record in saved["sites"]}

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(check, sites))

    now = datetime.now(timezone.utc)
    records = []
    for site, result in zip(sites, results):
        print(f"{site['name']}: {f'up, {result.ms} ms' if result.ok else f'DOWN, {result.error}'}")
        record = state.update(history.get(site["id"]), site, result, now)
        message = state.pending_alert(record, now)
        if message is None or telegram.send(message):
            state.mark_announced(record)
        records.append(record)

    STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
    output = {"updated": now.isoformat(timespec="seconds"), "sites": records}
    STATUS_FILE.write_text(json.dumps(output, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
