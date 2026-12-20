"""Daily automation. Two steps, both safe to retry:
  python -m pipeline.daily prepare [--dry-run]   build + QC the next queued story; on success host the video and mark it 'ready' for today (IST). Never publishes.
  python -m pipeline.daily publish               publish today's 'ready' episode (resumes a half-finished attempt; never posts twice). Never builds anything.
A broken or unchecked episode is never marked ready, so it can never be published."""
import datetime as dt, glob, hashlib, json, os, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from . import history, publish
from .validate_story import problems
ROOT = Path(__file__).resolve().parent.parent; IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
def today(): return dt.datetime.now(IST).date().isoformat()
def log(msg): print(msg, flush=True)
def write_log(name, data): (ROOT / "logs").mkdir(exist_ok=True); (ROOT / "logs" / f"{name}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")

def sh(args, cwd=None, secret=None):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        err = (r.stderr or r.stdout)[-300:]
        if secret: err = err.replace(secret, "***")
        raise RuntimeError(f"command failed: {args[0]} {args[1] if len(args) > 1 else ''}: {err}")
    return r.stdout.strip()

def git_commit_push(message):
    """Persist state (history/logs) to GitHub right away. No-op outside Actions."""
    if not os.environ.get("GITHUB_ACTIONS"): return
    sh(["git", "config", "user.name", "flune-bot"], ROOT); sh(["git", "config", "user.email", "bot@users.noreply.github.com"], ROOT); sh(["git", "add", "data", "logs"], ROOT)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode == 0: return
    sh(["git", "commit", "-m", message], ROOT)
    for _ in range(4):
        try: sh(["git", "pull", "--rebase", "-q", "origin", "main"], ROOT); sh(["git", "push", "-q", "origin", "HEAD:main"], ROOT); return
        except RuntimeError: time.sleep(5)
    raise RuntimeError("could not push state to GitHub")

def host_video(path, name):
    """Publish the MP4 on the 'media' branch of this repo and return a commit-pinned public raw URL (the Graph API needs a public https URL). Keeps the newest 14 files."""
    repo, tok = os.environ["GITHUB_REPOSITORY"], os.environ["GH_TOKEN"]; url = f"https://x-access-token:{tok}@github.com/{repo}.git"; d = tempfile.mkdtemp()
    try: sh(["git", "clone", "-q", "--depth", "1", "--branch", "media", url, d], secret=tok)
    except RuntimeError: sh(["git", "init", "-q", d]); sh(["git", "checkout", "-q", "--orphan", "media"], d); sh(["git", "remote", "add", "origin", url], d)
    sh(["git", "config", "user.name", "flune-bot"], d); sh(["git", "config", "user.email", "bot@users.noreply.github.com"], d)
    shutil.copy(path, f"{d}/{name}"); files = sorted(glob.glob(d + "/*.mp4"))
    for old in files[:-14]: os.remove(old)
    sh(["git", "add", "-A"], d); sh(["git", "commit", "-q", "-m", f"video {name}"], d)
    for n in range(5):
        try: sh(["git", "push", "-q", "origin", "media"], d, secret=tok); break
        except RuntimeError:
            if n == 4: raise
            time.sleep(4); sh(["git", "pull", "--rebase", "-q", "origin", "media"], d, secret=tok)
    return f"https://raw.githubusercontent.com/{repo}/{sh(['git', 'rev-parse', 'HEAD'], d)}/{name}"

CFG = json.loads((ROOT / "config.json").read_text())
def blocked_hash(sha, data, own_id=None):
    """True if this exact video was already published (including Episode 01 and 02) or is on the never-republish list."""
    seen = set(CFG.get("never_republish", {}).get("video_sha256", [])) | {e.get("video_sha256") for e in data["episodes"] if e["status"] == "published" and e["id"] != own_id}
    return sha in seen

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def next_story(data):
    for f in sorted(glob.glob(str(ROOT / "stories" / "queue" / "*.json"))):
        s = json.loads(Path(f).read_text(encoding="utf-8")); errs = problems(s)
        if not s.get("approved"): errs.append("not approved")
        d = history.find_duplicate(s, data)
        if d: errs.append(d)
        if errs: log(f"skip {Path(f).name}: {'; '.join(errs)}"); continue
        return f, s
    return None, None

def prepare(dry=False, story_file=None):
    data = history.load(); d = today()
    if not dry and any(e.get("publish_date") == d and e["status"] in ("ready", "publishing", "published") for e in data["episodes"]):
        log(f"an episode is already prepared/published for {d}; nothing to do"); return 0
    if story_file and dry:                      # dry run of one named story (no approval needed because nothing is ever published or recorded)
        f = str(ROOT / story_file); story = json.loads(Path(f).read_text(encoding="utf-8")); errs = problems(story) + ([x] if (x := history.find_duplicate(story, data)) else [])
        if errs: log("cannot dry-run: " + "; ".join(errs)); return 1
    for attempt in range(1 if (dry or story_file) else 2):    # a story that fails QC is skipped and reported; the next approved story gets one try in the same run
        if not (story_file and dry): f, story = next_story(data)
        if not story:
            log("story queue is empty"); write_log(f"{d}-prepare", {"status": "queue_empty"})
            if os.environ.get("GITHUB_ACTIONS") and not dry: subprocess.run(["gh", "issue", "create", "--title", "FLUNE DEALS: story queue is empty", "--body", "No approved, unused story is left in stories/queue/. Add new stories to keep the daily Reel going."], cwd=ROOT)
            git_commit_push(f"prepare {d}: queue empty"); return 0
        out = str(ROOT / "out" / story["id"]); shutil.rmtree(out, ignore_errors=True)
        r = subprocess.run([sys.executable, "-m", "pipeline.make_episode", f, out], cwd=ROOT)
        qcp = Path(out) / "qc.json"; qc = json.loads(qcp.read_text()) if qcp.exists() else {"passed": False, "failed": ["no qc.json"]}
        if r.returncode or not qc.get("passed"):
            write_log(f"{d}-prepare-{story['id']}", {"status": "failed", "story": story["id"], "returncode": r.returncode, "qc_failed": qc.get("failed")})
            log(f"{story['id']} failed generation or QC; it will NOT be published")
            if not dry:
                history.record(story, data, "failed", qc_failed=qc.get("failed"), failed_on=d); history.save(data)    # recorded so it is skipped from now on
                if os.environ.get("GITHUB_ACTIONS"): subprocess.run(["gh", "issue", "create", "--title", f"FLUNE DEALS: {story['id']} failed quality checks and was skipped", "--body", f"Failed checks: {qc.get('failed')}. Nothing was published for it. The next approved story is tried automatically."], cwd=ROOT)
                git_commit_push(f"prepare {d}: {story['id']} failed, skipped, nothing published")
            if dry or story_file: return 1
            continue
        video = f"{out}/episode.mp4"
        if blocked_hash(sha256(video), data): log("this exact video was already published; refusing"); return 1
        name = ("dryrun-" if dry else "") + f"{d}-{story['id']}.mp4"; url = host_video(video, name)
        caption = story["caption"] + "\n\n" + " ".join(story["hashtags"])
        if dry: log(f"DRY RUN OK: {story['id']} built and passed QC. video: {url}"); write_log(f"{d}-dryrun-{story['id']}", {"story": story["id"], "video_url": url, "qc": qc}); git_commit_push(f"dry run {story['id']}"); return 0
        history.record(story, data, "ready", publish_date=d, video_url=url, video_sha256=sha256(video), caption=caption, prepared_at=dt.datetime.now(dt.timezone.utc).isoformat()); history.save(data)
        write_log(f"{d}-prepare", {"status": "ready", "story": story["id"], "video_url": url}); git_commit_push(f"prepare {d}: {story['id']} ready"); log(f"READY: {story['id']} for {d}"); return 0
    return 1

def publish_today(api=publish, now=None):
    data = history.load(); d = today(); mine = [e for e in data["episodes"] if e.get("publish_date") == d]
    if any(e["status"] == "published" for e in mine): log("already published today; nothing to do"); return 0
    ep = next((e for e in mine if e["status"] in ("ready", "publishing")), None)
    if not ep: log("no ready episode for today (generation/QC did not succeed). Publishing nothing."); return 0
    if not (os.environ.get("IG_USER_ID") and os.environ.get("IG_ACCESS_TOKEN")): log("ERROR: IG_USER_ID / IG_ACCESS_TOKEN secrets are not set"); return 1
    def save(**kw): ep.update(kw); history.save(data); git_commit_push(f"publish {d}: {ep['id']} {ep['status']}")
    if any(o["id"] != ep["id"] and o["status"] == "published" and o.get("topic") == ep.get("topic") for o in data["episodes"]): log("ERROR: same topic already published; refusing"); return 1
    first = ep["caption"].split("\n")[0]
    for m in api.recent_media(10):                                  # a previous attempt may have succeeded before it could record itself
        if (m.get("caption") or "").split("\n")[0] == first and m.get("media_product_type") == "REELS":
            save(status="published", media_id=m["id"], permalink=m.get("permalink"), published_at=m.get("timestamp"), note="found already live"); log(f"already live: {m.get('permalink')}"); return 0
    cid = ep.get("container_id")
    if cid:
        st = api.container_status(cid)
        if st in ("ERROR", "EXPIRED"): log(f"old container {cid} is {st}; making a new one"); cid = None
    if not cid:
        v = Path(tempfile.mkdtemp()) / "v.mp4"; urllib.request.urlretrieve(ep["video_url"], v)       # refuse to publish a file that changed or is not reachable
        if sha256(v) != ep["video_sha256"]: log("ERROR: hosted video does not match the QC-checked file"); return 1
        if blocked_hash(ep["video_sha256"], data, ep["id"]): log("ERROR: this exact video was already published; refusing"); return 1
        cid = api.create_container(ep["video_url"], ep["caption"], True); save(status="publishing", container_id=cid)
    t0 = time.time()
    while True:
        st = api.container_status(cid)
        if st == "FINISHED": break
        if st in ("ERROR", "EXPIRED") or time.time() - t0 > 900: log(f"ERROR: container ended with {st}"); return 1
        time.sleep(15)
    mid = api.publish_container(cid); save(status="published", media_id=mid)
    info = api.media_info(mid); ok = info.get("media_product_type") == "REELS" and bool(info.get("permalink"))
    save(permalink=info.get("permalink"), published_at=info.get("timestamp"), verified=ok); log(f"PUBLISHED: {info.get('permalink')} verified={ok}"); return 0 if ok else 1

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    sys.exit(prepare("--dry-run" in sys.argv, sys.argv[sys.argv.index("--story") + 1] if "--story" in sys.argv else None) if cmd == "prepare" else publish_today() if cmd == "publish" else print(__doc__) or 2)
