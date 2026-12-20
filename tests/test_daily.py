import json, os, sys, tempfile, unittest, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import daily, history

class FakeAPI:
    def __init__(self, recent=None, status="FINISHED"): self.calls = []; self.recent = recent or []; self.status = status
    def recent_media(self, n=10): self.calls.append("recent"); return self.recent
    def create_container(self, u, c, s=True): self.calls.append("create"); return "C1"
    def container_status(self, c): self.calls.append("status"); return self.status
    def publish_container(self, c): self.calls.append("publish"); return "M1"
    def media_info(self, m): return {"permalink": "https://www.instagram.com/reel/X/", "timestamp": "t", "media_product_type": "REELS"}

class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); self.vid = Path(self.tmp) / "v.mp4"; self.vid.write_bytes(b"video-bytes"); self.sha = daily.sha256(self.vid)
        self.data = {"episodes": [{"id": "e9", "topic": "t", "title": "t", "status": "ready", "publish_date": daily.today(), "video_url": "https://x/v.mp4", "video_sha256": self.sha, "caption": "First line\nrest"}]}
        history.load = lambda *a, **k: self.data; history.save = lambda d, *a, **k: None
        urllib.request.urlretrieve = lambda u, p: Path(p).write_bytes(self.vid.read_bytes())
        os.environ.update(IG_USER_ID="1", IG_ACCESS_TOKEN="x"); daily.git_commit_push = lambda m: None
    def test_publishes_once_and_retry_is_noop(self):
        api = FakeAPI(); self.assertEqual(daily.publish_today(api), 0); self.assertEqual(api.calls.count("publish"), 1); self.assertEqual(self.data["episodes"][0]["status"], "published")
        api2 = FakeAPI(); self.assertEqual(daily.publish_today(api2), 0); self.assertEqual(api2.calls, [])
    def test_resume_uses_existing_container_without_new_one(self):
        self.data["episodes"][0].update(status="publishing", container_id="C0"); api = FakeAPI(); daily.publish_today(api)
        self.assertNotIn("create", api.calls); self.assertEqual(api.calls.count("publish"), 1)
    def test_already_live_is_detected(self):
        api = FakeAPI(recent=[{"id": "M0", "caption": "First line\nrest", "media_product_type": "REELS", "permalink": "p"}]); daily.publish_today(api)
        self.assertEqual(api.calls, ["recent"]); self.assertEqual(self.data["episodes"][0]["status"], "published")
    def test_nothing_ready_publishes_nothing(self):
        self.data["episodes"][0]["status"] = "failed"; api = FakeAPI(); self.assertEqual(daily.publish_today(api), 0); self.assertEqual(api.calls, [])
    def test_changed_video_is_refused(self):
        self.data["episodes"][0]["video_sha256"] = "0" * 64; api = FakeAPI(); self.assertEqual(daily.publish_today(api), 1); self.assertNotIn("create", api.calls)
    def test_missing_secrets_refused(self):
        os.environ.pop("IG_ACCESS_TOKEN"); api = FakeAPI(); self.assertEqual(daily.publish_today(api), 1); self.assertEqual(api.calls, [])
    def test_queue_skips_used_and_duplicate_topics(self):
        import glob as g
        real0 = daily.json.loads
        daily.json.loads = lambda t, *a, **k: {**real0(t, *a, **k), "approved": False}
        try: self.assertIsNone(daily.next_story({"episodes": []})[1], "unapproved stories must never be picked")
        finally: daily.json.loads = real0
        orig = daily.problems; ap = lambda s: orig(s)
        import pipeline.daily as dm; real = dm.json.loads
        def approve(txt, *a, **k): o = real(txt, *a, **k); o["approved"] = True if isinstance(o, dict) and o.get("id", "").startswith("ep00") else o.get("approved") if isinstance(o, dict) else o; return o
        dm.json.loads = approve
        try:
            d = {"episodes": [{"id": "ep003", "topic": "x", "title": "x", "status": "published"}]}; f, s = daily.next_story(d); self.assertEqual(s["id"], "ep004")
        finally: dm.json.loads = real
    def test_same_video_hash_is_refused(self):
        self.data["episodes"].append({"id": "old", "topic": "other", "title": "o", "status": "published", "video_sha256": self.sha}); api = FakeAPI(); self.assertEqual(daily.publish_today(api), 1); self.assertNotIn("create", api.calls)
    def test_episode_one_hash_is_on_never_list(self):
        self.assertTrue(daily.blocked_hash("8db0dfdfe3634b4a5c2aff0401d697e5e2491122539b2fdeced6f81304c09816", {"episodes": []}))
    def test_failed_story_is_skipped_reported_and_next_one_tried(self):
        import subprocess as sp
        self.data = {"episodes": []}; history.load = lambda *a, **k: self.data
        stories = [{"id": "z1", "topic": "alpha topic one", "title": "a", "lines": [{"tenglish": "a b"}], "caption": "c", "hashtags": ["#x"]}, {"id": "z2", "topic": "beta other thing", "title": "b", "lines": [{"tenglish": "c d"}], "caption": "c", "hashtags": ["#x"]}]
        calls = []; seq = iter(stories)
        orig_ns, orig_run = daily.next_story, daily.subprocess.run; self.addCleanup(lambda: (setattr(daily, "next_story", orig_ns), setattr(daily.subprocess, "run", orig_run)))
        daily.next_story = lambda data: ("f", next(seq))
        def fake_run(cmd, *a, **k):
            calls.append(cmd); return type("R", (), {"returncode": 1})()
        daily.subprocess.run = fake_run; os.environ.pop("GITHUB_ACTIONS", None)
        self.assertEqual(daily.prepare(), 1)
        self.assertEqual([e["status"] for e in self.data["episodes"]], ["failed", "failed"])
        self.assertFalse([e for e in self.data["episodes"] if e["status"] in ("ready", "published")])
if __name__ == "__main__": unittest.main()
