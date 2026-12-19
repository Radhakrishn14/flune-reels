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

## Episode 02 pipeline (2026-12-19)
- `stories/ep002.json`: topic Circle to Search for homework help (sources checked 2026-12-19), `approved: false`.
- `pipeline/gemini_tts.py`: one natural voice file per line from Gemini TTS, key only from secret `GEMINI_API_KEY`. No pitch/speed change. **Untested against the live API until the secret exists.**
- `studio/v3/render_v3.py` + `studio/v2/audio_v2.py` (story mode): animated 1080x1920 render, lip-sync, SFX, music.
- `pipeline/qc_episode.py`: automated quality gate (cannot judge Telugu pronunciation).
- `.github/workflows/episode.yml`: manual only; no schedule.
- Mechanics test with placeholder audio passed all checks except "voices are real TTS" (by design).
