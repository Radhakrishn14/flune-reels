# Status (honest list)

## Tested locally
- Story checks and duplicate detection (5 unit tests pass).
- Python files compile; workflow file is valid YAML.
- `run_daily` stops safely when the queue is empty.

## Written but NOT tested
- Instagram publishing (`pipeline/publish.py`) and public hosting (`pipeline/host.py`). Instagram may or may not accept GitHub release links.
- The GitHub Actions job has never run. Scheduled runs can start late; the job starts early and waits for 6:00 PM IST.
- Episode 1 renderer and open-source Telugu voice work only for Episode 1.

## Not built yet
- A renderer that turns any story file into a video (scenes are hard-coded for Episode 1).
- Automatic topic research. With no paid AI service, stories are written in batches and approved by the owner.
- Voice generation in the cloud job (the model is about 1.5 GB and needs downloading).

## Needs the owner
- Meta developer app and Instagram token (never share them in chat).
- Repository secrets `IG_USER_ID` and `IG_ACCESS_TOKEN`, added in GitHub Settings.
