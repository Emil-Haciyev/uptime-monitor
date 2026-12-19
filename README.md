# Uptime Monitor

**[See the live status page](https://emil-haciyev.github.io/uptime-monitor/)**

Checks websites on a schedule, sends a Telegram alert when one goes down or recovers, and publishes a public status page. It runs entirely on GitHub Actions and GitHub Pages, so there is no server to pay for or look after.

![Status page](docs/screenshot.png)

The screenshot uses demo data.

## How it works

```mermaid
flowchart LR
  A[Scheduled GitHub Action] --> B[Check every site]
  B --> C{Status changed?}
  C -- yes --> D[Telegram alert]
  B --> E[(data branch)]
  E --> F[Status page on GitHub Pages]
```

- **No false alarms.** A site counts as down only after three failed tries in a row.
- **One alert per outage.** You get a message when a site goes down and another when it recovers, with how long it lasted.
- **Alerts are not lost.** If Telegram cannot be reached, the alert is sent on the next run.
- **Clean history.** Results live in a `data` branch with a single commit, so automatic updates never clutter `main`.
- **No dependencies.** The monitor uses only the Python standard library.

## Set up your own

1. Fork this repository and edit `sites.json`.
2. In **Settings > Pages**, set the source to **GitHub Actions**.
3. In **Actions > Monitor**, press **Run workflow**. After that it runs on its own.

For Telegram alerts, create a bot with [@BotFather](https://t.me/BotFather), send it a message, and add two secrets in **Settings > Secrets and variables > Actions**: `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.

### Site options

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | Unique name that ties a site to its history |
| `name` | yes | Shown on the page and in alerts |
| `url` | yes | Address to check |
| `keyword` | no | Text that must be on the page |
| `timeout` | no | Seconds to wait, 10 by default |

## Run it locally

Needs Python 3.10 or newer.

```bash
python -m monitor          # check every site once

pip install pytest
python -m pytest           # run the tests
```

## Limits

The workflow asks for a check every 10 minutes, but GitHub runs schedules on a best-effort basis: they can start late or be skipped, and a new repository can wait hours for its first one. This suits small sites and portfolios rather than services that need alerts within minutes. GitHub also pauses schedules in public repositories after 60 days without activity; one click in the Actions tab turns them back on.
