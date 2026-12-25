import unittest, datetime as dt
from news import probe_sources as p
RSS = b'<rss><channel><item><title>A</title><pubDate>Thu, 24 Dec 2026 10:00:00 GMT</pubDate></item><item><title>B</title><pubDate>Wed, 23 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>'
ATOM = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>C</title><updated>2026-12-24T05:00:00Z</updated></entry></feed>'
class T(unittest.TestCase):
    def test_rss(self):
        items, newest = p.parse_feed(RSS); self.assertEqual(len(items), 2); self.assertEqual(newest.day, 24)
    def test_atom(self):
        items, newest = p.parse_feed(ATOM); self.assertEqual(items[0]["title"], "C"); self.assertEqual(newest.hour, 5)
    def test_bad_xml(self):
        with self.assertRaises(Exception): p.parse_feed(b"<html>not a feed")
    def test_no_secrets_or_publishing_imports(self):
        src = open(p.__file__).read()
        for bad in ("from pipeline", "import pipeline", "environ", "subprocess", "IG_ACCESS_TOKEN", "graph.facebook.com"): self.assertNotIn(bad, src)
if __name__ == "__main__": unittest.main()
