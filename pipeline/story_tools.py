"""Fills in the shared 7-line episode skeleton so a daily story file only needs its content.
Skeleton: 0 Bunny problem | 1 Teja shows the way | 2 Teja action | 3 Bunny WOW | 4 Teja explains + limits | 5 Bunny worry | 6 Teja tip + FLUNE DEALS follow."""
import copy
MOODS = [("panic", "head", "happy", "rest"), ("sad", "rest", "proud", "explain"), ("curious", "hold", "proud", "explain"), ("shock", "wow", "happy", "rest"),
         ("happy", "cheer", "proud", "explain"), ("curious", "hold", "happy", "rest"), ("happy", "cheer", "wink", "present")]
SPEAKERS = ["bunny", "teja", "teja", "bunny", "teja", "bunny", "teja"]
BUNNY_TAGS = {0: "<fear>", 3: "<happy>", 5: "<fear>"}          # svara emotion tags, only on Bunny's lines
EVENTS = {"phone_in": [1, 0.8], "hold": [1, 3.0], "circle": [2, 0.5], "wow": [3, 0.0], "steps": [3, 1.0], "tip": [6, 0.9]}
CUTS = [0, 1, 3, 4, 6]
def resolve(story):
    s = copy.deepcopy(story)
    if "news" in s: return resolve_news(s)
    if "events" in s: return s                                  # already a full (hand-built) story such as ep002
    assert len(s["lines"]) == 7, "daily stories use the 7-line skeleton"
    for i, l in enumerate(s["lines"]):
        assert l["speaker"] == SPEAKERS[i], f"line {i} must be {SPEAKERS[i]}"
        bm, ba, tm, ta = MOODS[i]; l["bunny"] = {"mood": bm, "arms": ba}; l["teja"] = {"mood": tm, "arms": ta}
        l.setdefault("telugu", l.get("tts", "")); l["tts"] = l["telugu"]
        if SPEAKERS[i] == "bunny": l.setdefault("tag", BUNNY_TAGS.get(i, ""))
    s["events"] = EVENTS; s["cuts"] = CUTS; s["voices"] = {"bunny": "svara te_male", "teja": "svara te_male"}
    return s


def resolve_news(s):
    """News Reels: 6-10 lines alternating Bunny (asks) / Teja (explains). Scenes, cuts and events come from the story's own "news" block."""
    n = len(s["lines"]); assert 6 <= n <= 10, "news Reels use 6-10 lines"; nw = s["news"]; wow = nw["wow_line"]
    for i, l in enumerate(s["lines"]):
        assert l["speaker"] == ("bunny" if i % 2 == 0 else "teja"), f"line {i}: Bunny asks on even lines, Teja explains on odd lines"
        if l["speaker"] == "bunny":
            bm, ba = ("panic", "head") if i == 0 else (("shock", "wow") if i == wow else ("curious", "hold")); tm, ta = "happy", "rest"
            l.setdefault("tag", {0: "<fear>", wow: "<happy>"}.get(i, ""))
        else:
            tm, ta = ("happy", "present") if i == n - 1 else ("proud", "explain"); bm, ba = ("happy", "cheer") if i == n - 1 else ("curious", "rest")
        l["bunny"] = {"mood": bm, "arms": ba}; l["teja"] = {"mood": tm, "arms": ta}
        l.setdefault("telugu", l.get("tts", "")); l["tts"] = l["telugu"]
    s["events"] = nw["events"]; s["cuts"] = nw["cuts"]; s["voices"] = {"bunny": "svara te_male", "teja": "svara te_male"}
    return s
