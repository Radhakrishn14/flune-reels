import json, unittest
from pipeline.story_tools import resolve_news

class NarratorNews(unittest.TestCase):
    def story(self):
        return json.load(open("stories/news/2026-12-25-sim-binding.json", encoding="utf-8"))
    def test_single_narrator_no_characters(self):
        s = resolve_news(self.story())
        self.assertTrue(all(l["speaker"] == "narrator" for l in s["lines"]))
        self.assertEqual(s["events"], {}); self.assertEqual(list(s["voices"]), ["narrator"])
    def test_character_line_rejected(self):
        s = self.story(); s["lines"][0]["speaker"] = "bunny"
        with self.assertRaises(AssertionError): resolve_news(s)
    def test_cues_point_at_real_words(self):
        s = self.story()
        for name, (ln, wd) in s["news"]["cues"].items():
            self.assertIn(wd.lower(), s["lines"][ln]["tenglish"].lower(), name)
    def test_not_published(self):
        self.assertFalse(self.story()["approved"])
if __name__ == "__main__": unittest.main()
