# Daily automation: how it works and what you must configure
- 10:30 UTC (4:00 PM IST) **Daily Prepare**: takes the next approved story from `stories/queue/`, generates voices (open svara model, runs on the runner), renders the animation, runs the QC gate, hosts the MP4 on branch `media`, marks it `ready` in `data/history.json`.
- 12:30 UTC (6:00 PM IST) **Daily Publish**: publishes today's `ready` episode. A second run at 13:15 UTC exists only as a safety net; publishing is idempotent (history state + container id + a check of recent @flune_deals posts), so it cannot post twice.
- If voice generation or any QC check fails, the episode is never marked `ready`, so nothing is published that day. The failure is saved in `logs/`.
- When the queue runs out, a GitHub issue "story queue is empty" is opened and nothing is published.

## One-time configuration (only you can do this)
1. **Instagram credentials as repository secrets** `IG_USER_ID` and `IG_ACCESS_TOKEN` (Settings > Secrets and variables > Actions > Secrets). The token must come from your own Meta developer app (Instagram API with the `instagram_content_publish` permission) and is a long-lived token that expires about every 60 days: renew it and replace the secret. Never paste it in chat or a file.
2. **Turn the schedule on** by adding the repository *variable* `DAILY_ENABLED` = `true` (Variables tab). Remove or set it to anything else to stop all scheduled runs instantly.
3. Keep `stories/queue/` stocked. Stories are written and fact-checked in batches (each lists its sources); a story is only used if `approved: true` and not a duplicate of earlier topics.

## Manual runs
- *Daily Prepare* > Run workflow: `dry_run=true` builds and checks an episode without touching history or publishing.
- *Daily Publish* > Run workflow: needs `confirm=yes`.
