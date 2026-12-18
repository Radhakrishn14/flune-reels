"""Daily pipeline. Dry run by default; nothing is published unless PUBLISH=true AND the story has approved=true."""
import datetime as dt, json, os, sys, time
from pathlib import Path
from . import history
from .validate_story import problems
ROOT = Path(__file__).resolve().parent.parent

def next_story(data):
    used = {e["id"] for e in data["episodes"]}
    for f in sorted((ROOT / "stories" / "queue").glob("*.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        if s["id"] not in used: return s
    return None

def wait_until_utc(hhmm):
    h, m = map(int, hhmm.split(":")); now = dt.datetime.now(dt.timezone.utc)
    target = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if target > now: time.sleep((target - now).total_seconds())

def main():
    cfg = json.loads((ROOT / "config.json").read_text())
    data = history.load(); story = next_story(data)
    if not story: print("No unused story in stories/queue. Add one."); return 1
    errs = problems(story) or ([r] if (r := history.find_duplicate(story, data)) else [])
    if errs: print("Rejected:", *errs, sep="\n  "); return 1
    print(f"Story {story['id']} passed checks.")
    if not story.get("approved"): print("Not approved by the owner. Stopping before render."); return 0
    # NOT IMPLEMENTED YET: render studio video from the story (voice, scenes, subtitles) -> out/{id}.mp4
    video = ROOT / "out" / f"{story['id']}.mp4"
    if not video.exists(): print(f"Renderer not connected yet; no {video}. Stopping."); return 2
    if os.environ.get("PUBLISH") != "true": print("Dry run: would host and publish. Set PUBLISH=true to go live."); return 0
    from . import host, publish
    history.record(story, data, "publishing"); history.save(data)   # record first so a retry cannot double post
    url = host.upload(str(video), story["id"], os.environ["GITHUB_REPOSITORY"])
    wait_until_utc(cfg["publish_time_utc"])
    res = publish.publish_reel(url, story["caption"] + "\n\n" + " ".join(story["hashtags"]), cfg["share_to_feed"])
    history.record(story, data, "published", published_at=dt.datetime.now(dt.timezone.utc).isoformat(), **res); history.save(data)
    print("Published:", res["permalink"]); return 0

if __name__ == "__main__": sys.exit(main())
