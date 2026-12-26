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
    """News Reels: ONE narrator voice, NO characters. Scenes, cues and sound hits come from the story's own "news" block."""
    n = len(s["lines"]); assert 5 <= n <= 10, "news Reels use 5-10 narration lines"
    for i, l in enumerate(s["lines"]):
        assert l["speaker"] == "narrator", f"line {i}: news Reels use the single narrator voice only"
        l.setdefault("telugu", l.get("tts", "")); l["tts"] = l["telugu"]
    s["events"] = {}; s["cuts"] = []; s["voices"] = {"narrator": "svara te_male, tempo 1.12"}
    return s
