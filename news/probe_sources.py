"""READ-ONLY source probe. Makes plain GET requests to public feeds and pages, records what is
reachable from this machine (HTTP status, freshness, parse result, robots.txt). It never publishes,
never uses secrets, and never touches the publishing pipeline."""
import json, sys, time, re, datetime as dt, urllib.request, urllib.error, urllib.parse, urllib.robotparser
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor

UA = "FLUNE-DEALS-source-probe/1.0 (+https://github.com/Radhakrishn14/flune-reels; read-only research)"
NOW = dt.datetime.now(dt.timezone.utc)
YDAY = NOW - dt.timedelta(days=1)

# (group, name, url, kind) kind: feed | json | page
SOURCES = [
 ("discovery", "Google Trends India (trending now RSS)", "https://trends.google.com/trending/rss?geo=IN", "feed"),
 ("discovery", "Google News India top", "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en", "feed"),
 ("discovery", "Google News India technology", "https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=en-IN&gl=IN&ceid=IN:en", "feed"),
 ("discovery", "Google News India science", "https://news.google.com/rss/headlines/section/topic/SCIENCE?hl=en-IN&gl=IN&ceid=IN:en", "feed"),
 ("discovery", "Google News India business", "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=en-IN&gl=IN&ceid=IN:en", "feed"),
 ("discovery", "Google News search: Andhra Pradesh government", "https://news.google.com/rss/search?q=Andhra+Pradesh+government+when:2d&hl=en-IN&gl=IN&ceid=IN:en", "feed"),
 ("discovery", "Hacker News top stories", "https://hacker-news.firebaseio.com/v0/topstories.json", "json"),
 ("discovery", "Wikipedia most viewed (yesterday)", f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{YDAY:%Y/%m/%d}", "json"),
 ("discovery", "Reddit r/india top (expected blocked)", "https://www.reddit.com/r/india/top.json?t=day&limit=5", "json"),
 ("government", "PIB press releases RSS", "https://www.pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3", "feed"),
 ("government", "PIB home", "https://pib.gov.in/", "page"),
 ("government", "RBI press releases RSS", "https://rbi.org.in/pressreleases_rss.xml", "feed"),
 ("government", "RBI notifications RSS", "https://rbi.org.in/notifications_rss.xml", "feed"),
 ("government", "MeitY", "https://www.meity.gov.in/", "page"),
 ("government", "UIDAI", "https://uidai.gov.in/", "page"),
 ("government", "NPCI", "https://www.npci.org.in/", "page"),
 ("government", "CERT-In", "https://www.cert-in.org.in/", "page"),
 ("government", "TRAI", "https://www.trai.gov.in/", "page"),
 ("government", "Andhra Pradesh Government portal", "https://www.ap.gov.in/", "page"),
 ("government", "India.gov.in", "https://www.india.gov.in/", "page"),
 ("government", "Ministry of Education", "https://www.education.gov.in/", "page"),
 ("government", "NTA", "https://nta.ac.in/", "page"),
 ("government", "UPSC", "https://upsc.gov.in/", "page"),
 ("government", "APPSC", "https://psc.ap.gov.in/", "page"),
 ("government", "National Scholarship Portal", "https://scholarships.gov.in/", "page"),
 ("government", "eGazette", "https://egazette.gov.in/", "page"),
 ("tech_official", "Google blog RSS", "https://blog.google/rss/", "feed"),
 ("tech_official", "Google AI blog RSS", "https://blog.google/technology/ai/rss/", "feed"),
 ("tech_official", "Android Developers blog", "https://android-developers.googleblog.com/feeds/posts/default", "feed"),
 ("tech_official", "Chrome releases", "https://chromereleases.googleblog.com/feeds/posts/default", "feed"),
 ("tech_official", "OpenAI news RSS", "https://openai.com/news/rss.xml", "feed"),
 ("tech_official", "Anthropic news (page)", "https://www.anthropic.com/news", "page"),
 ("tech_official", "Microsoft blog RSS", "https://blogs.microsoft.com/feed/", "feed"),
 ("tech_official", "Meta newsroom RSS", "https://about.fb.com/news/feed/", "feed"),
 ("tech_official", "Apple newsroom RSS", "https://www.apple.com/newsroom/rss-feed.rss", "feed"),
 ("tech_official", "Samsung global newsroom RSS", "https://news.samsung.com/global/feed", "feed"),
 ("tech_official", "NVIDIA blog RSS", "https://blogs.nvidia.com/feed/", "feed"),
 ("tech_official", "WhatsApp blog (page)", "https://blog.whatsapp.com/", "page"),
 ("tech_official", "arXiv cs.AI newest (API)", "https://export.arxiv.org/api/query?search_query=cat:cs.AI&sortBy=submittedDate&sortOrder=descending&max_results=5", "feed"),
 ("independent_news", "The Hindu national RSS", "https://www.thehindu.com/news/national/feeder/default.rss", "feed"),
 ("independent_news", "The Hindu sci-tech RSS", "https://www.thehindu.com/sci-tech/feeder/default.rss", "feed"),
 ("independent_news", "Indian Express technology RSS", "https://indianexpress.com/section/technology/feed/", "feed"),
 ("independent_news", "Hindustan Times India RSS", "https://www.hindustantimes.com/feeds/rss/india-news/rssfeed.xml", "feed"),
 ("independent_news", "Mint technology RSS", "https://www.livemint.com/rss/technology", "feed"),
 ("independent_news", "Medianama RSS", "https://www.medianama.com/feed/", "feed"),
 ("independent_news", "Gadgets360 RSS", "https://feeds.feedburner.com/gadgets360-latest", "feed"),
 ("independent_news", "Times of India top RSS", "https://timesofindia.indiatimes.com/rssfeeds/-2128936835.cms", "feed"),
 ("independent_news", "BBC technology RSS", "https://feeds.bbci.co.uk/news/technology/rss.xml", "feed"),
]

def _t(s):
    if not s: return None
    s = s.strip()
    try:
        d = parsedate_to_datetime(s)
    except Exception:
        try: d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception: return None
    if d.tzinfo is None: d = d.replace(tzinfo=dt.timezone.utc)
    return d

def parse_feed(body):
    """Returns (items, newest_datetime) for RSS 2.0 or Atom; raises on invalid XML."""
    root = ET.fromstring(body)
    strip = lambda tag: tag.rsplit("}", 1)[-1]
    items = [e for e in root.iter() if strip(e.tag) in ("item", "entry")]
    out, newest = [], None
    for it in items:
        d = {strip(c.tag): (c.text or "").strip() for c in it if strip(c.tag) in ("title", "pubDate", "published", "updated", "date")}
        when = _t(d.get("pubDate") or d.get("published") or d.get("updated") or d.get("date"))
        if when and (newest is None or when > newest): newest = when
        out.append({"title": d.get("title", "")[:140], "when": when.isoformat() if when else None})
    return out, newest

def robots_ok(url):
    p = urllib.parse.urlsplit(url)
    try:
        rp = urllib.robotparser.RobotFileParser(); rp.set_url(f"{p.scheme}://{p.netloc}/robots.txt")
        req = urllib.request.Request(rp.url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as r: rp.parse(r.read().decode("utf-8", "replace").splitlines())
        return rp.can_fetch(UA, url)
    except Exception:
        return None   # robots.txt unreadable: unknown

def probe(src):
    group, name, url, kind = src
    res = {"group": group, "name": name, "url": url, "kind": kind, "checked_at": dt.datetime.now(dt.timezone.utc).isoformat()}
    res["robots_allows"] = robots_ok(url)
    last = None
    for attempt in range(2):
        t0 = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/atom+xml, application/xml, application/json, text/html;q=0.8, */*;q=0.5", "Accept-Language": "en-IN,en;q=0.8"})
            with urllib.request.urlopen(req, timeout=25) as r:
                body = r.read(2_000_000); res.update(status=r.status, final_url=r.geturl(), content_type=r.headers.get("Content-Type", ""), bytes=len(body), seconds=round(time.time() - t0, 2), last_modified=r.headers.get("Last-Modified"))
            break
        except urllib.error.HTTPError as e:
            res.update(status=e.code, error=f"HTTP {e.code}", seconds=round(time.time() - t0, 2)); last = e
            if e.code in (401, 403, 404, 429): break
        except Exception as e:
            res.update(status=None, error=type(e).__name__ + ": " + str(e)[:120], seconds=round(time.time() - t0, 2)); last = e
        time.sleep(2)
    else:
        body = None
    if res.get("status") != 200:
        res["verdict"] = "blocked" if res.get("status") in (401, 403, 429) else "error"; return res
    text = body.decode("utf-8", "replace")
    res["login_or_captcha_wall"] = bool(re.search(r"captcha|access denied|are you a robot|enable javascript to", text[:5000], re.I))
    try:
        if kind == "feed":
            items, newest = parse_feed(body); res.update(items=len(items), newest=newest.isoformat() if newest else None, sample=[i["title"] for i in items[:3]])
            res["age_hours"] = round((NOW - newest).total_seconds() / 3600, 1) if newest else None
        elif kind == "json":
            j = json.loads(text); n = len(j) if isinstance(j, list) else len(j.get("items", j.get("data", [j])))
            res.update(items=n, sample=[str(j)[:140]])
        else:
            m = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S); res.update(items=None, sample=[(m.group(1).strip()[:140] if m else "")])
        res["parsed"] = True
    except Exception as e:
        res.update(parsed=False, error="parse: " + str(e)[:100])
    if not res.get("parsed"): res["verdict"] = "unparseable"
    elif res["login_or_captcha_wall"]: res["verdict"] = "wall"
    elif kind == "feed" and res.get("age_hours") is not None and res["age_hours"] > 72: res["verdict"] = "stale"
    elif kind == "feed" and not res.get("items"): res["verdict"] = "empty"
    else: res["verdict"] = "ok"
    return res

def markdown(results):
    L = ["# News source probe", f"Run: {NOW:%Y-%m-%d %H:%M} UTC. Read-only. Nothing was published.\n", "| Group | Source | HTTP | Verdict | Items | Newest item age (h) | robots.txt | Notes |", "|---|---|---|---|---|---|---|---|"]
    for r in results:
        note = r.get("error") or ("wall/captcha text" if r.get("login_or_captcha_wall") else "")
        L.append(f"| {r['group']} | {r['name']} | {r.get('status')} | **{r['verdict']}** | {r.get('items','')} | {r.get('age_hours','')} | {r.get('robots_allows')} | {note} |")
    tot = {}
    for r in results: tot[r["verdict"]] = tot.get(r["verdict"], 0) + 1
    L.append("\nTotals: " + ", ".join(f"{k}={v}" for k, v in sorted(tot.items())))
    return "\n".join(L) + "\n"

if __name__ == "__main__":
    with ThreadPoolExecutor(8) as ex: results = list(ex.map(probe, SOURCES))
    out = {"run_at": NOW.isoformat(), "results": results}
    open("logs/news_probe.json", "w", encoding="utf-8").write(json.dumps(out, indent=1, ensure_ascii=False))
    md = markdown(results); open("logs/news_probe.md", "w", encoding="utf-8").write(md); print(md)
