"""Publish a finished episode. Refuses unless: story approved=true, QC passed, voices are real TTS, secrets present, not a duplicate.
Usage: python -m pipeline.publish_episode STORY.json OUTDIR    (env: IG_USER_ID, IG_ACCESS_TOKEN, GH_TOKEN, GITHUB_REPOSITORY)"""
import datetime as dt, json, os, sys
from . import history, host, publish
from .validate_story import problems
def main(story_path, out):
    story = json.load(open(story_path, encoding="utf-8")); data = history.load()
    qc = json.load(open(out + "/qc.json")); errs = problems(story)
    if not story.get("approved"): errs.append("story approved is not true")
    if not qc.get("passed"): errs.append("QC did not pass: " + ", ".join(qc.get("failed", [])))
    if os.path.exists(out + "/STANDIN"): errs.append("placeholder audio")
    if not (os.environ.get("IG_USER_ID") and os.environ.get("IG_ACCESS_TOKEN")): errs.append("IG_USER_ID / IG_ACCESS_TOKEN secrets missing")
    if (d := history.find_duplicate(story, data)): errs.append(d)
    if errs: print("Refusing to publish:", *errs, sep="\n  "); return 1
    history.record(story, data, "publishing"); history.save(data)
    url = host.upload(out + "/episode.mp4", story["id"], os.environ["GITHUB_REPOSITORY"])
    res = publish.publish_reel(url, story["caption"] + "\n\n" + " ".join(story["hashtags"]), True)
    history.record(story, data, "published", published_at=dt.datetime.now(dt.timezone.utc).isoformat(), **res); history.save(data); print("Published:", res["permalink"]); return 0
if __name__ == "__main__": sys.exit(main(sys.argv[1], sys.argv[2]))
