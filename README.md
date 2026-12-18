# FLUNE DEALS · flune-reels

Headquarters for the @flune_deals channel: Bunny (student) and Teja (tech friend) tell short Tenglish stories about AI tools, apps and genuine deals. Budget: Rs 0.

## Layout
- `studio/` Episode 1 production code (characters, renderer, voice). Run from inside this folder.
- `assets/` phoenix icon and character reference sheet.
- `episodes/ep001/` finished Episode 1 video.
- `stories/` story files (`ep001.json` shows the format); `stories/queue/` holds upcoming stories.
- `pipeline/` checks, duplicate prevention, hosting and Instagram publishing.
- `data/history.json` every episode used. `logs/` run logs. `config.json` channel settings.
- `.github/workflows/daily-reel.yml` the cloud job (manual only until you enable the schedule).

## Setup
1. Add repository secrets (Settings, Secrets and variables, Actions): `IG_USER_ID` and `IG_ACCESS_TOKEN`. Never put them in files, issues or chat.
2. Run the workflow by hand (Actions tab, Daily Reel, Run workflow) with publish set to false and read the log.
3. Only after a clean dry run and your approval, remove the `#` from the `schedule` lines in the workflow.

## Rules built in
Facts need sources and a check date. At most 5 hashtags. Nothing posts unless the story has `approved: true` and the run has `PUBLISH=true`. History is saved before posting, so a retry cannot double post.

Run the tests: `python -m unittest discover -s tests`. See `docs/STATUS.md` for what is tested and what is not.
