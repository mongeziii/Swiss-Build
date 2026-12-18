# Automations

| Key | What it does | Default schedule |
|---|---|---|
| daily_briefing | Calendar, important mail, operations snapshot into a report | 06:00 Mon-Fri |
| weekly_report | Management report for the last 7 days vs previous | Monday 07:00 |
| supplier_monitor | Flags late suppliers and partial orders, writes evaluation | 08:00 daily |
| document_processing | New `.txt`/`.md` files in `data/inbox/` are classified, stored, summarised | every 15 min |
| inventory_alerts | Low-stock items with replenishment quantities, saved to `data/reports/` | 05:00 daily |

Each run: logged, retried (default 2 retries with backoff), recorded in execution history with status, attempts and live/offline mode, and audited. A job that fails all retries is marked failed.

**Run:** Automation Centre "Run now", or `python scripts/run_automation.py daily_briefing` (exit code 0/1/2 for Task Scheduler or cron). **Schedule:** edit the cron in the Automation Centre; changes apply after the backend restarts (APScheduler loads schedules at start-up).

"Estimated time saved" is a fixed number of minutes per successful run (see `MINUTES_SAVED`), an estimate and not a measurement.
Notifications: status is reported in the dashboard and history; email/Teams notifications are not implemented.
