import json, unittest
from pathlib import Path
from pipeline import history
from pipeline.validate_story import problems
S = json.loads((Path(__file__).resolve().parent.parent / "stories" / "ep001.json").read_text(encoding="utf-8"))

class T(unittest.TestCase):
    def test_sample_story_valid(self): self.assertEqual(problems(S), [])
    def test_six_hashtags_rejected(self):
        s = dict(S, hashtags=S["hashtags"] + ["#x"]); self.assertIn("more than 5 hashtags", problems(s))
    def test_unverified_rejected(self): self.assertTrue(problems(dict(S, facts_verified=False)))
    def test_duplicate_detected(self):
        d = {"episodes": []}; history.record(S, d, "published")
        self.assertIsNotNone(history.find_duplicate(dict(S, id="ep002"), d))
    def test_new_topic_allowed(self):
        d = {"episodes": []}; history.record(S, d, "published")
        s2 = dict(S, id="ep002", topic="Free website to compare phone prices", lines=[{"speaker": "bunny", "tenglish": "Different words entirely"}])
        self.assertIsNone(history.find_duplicate(s2, d))
if __name__ == "__main__": unittest.main()
