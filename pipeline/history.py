"""Episode history and duplicate prevention."""
import difflib, hashlib, json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
HISTORY = ROOT / "data" / "history.json"

def load(path=HISTORY):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def save(data, path=HISTORY):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()

def script_hash(story):
    text = "|".join(norm(l["tenglish"]) for l in story["lines"])
    return hashlib.sha256(text.encode()).hexdigest()

def find_duplicate(story, data, threshold=0.8):
    """Return a reason string if this story repeats something already used, else None."""
    for ep in data["episodes"]:
        if ep["id"] == story["id"]:
            return f"id {story['id']} already in history"
        if ep.get("script_hash") == script_hash(story):
            return f"same script as {ep['id']}"
        if difflib.SequenceMatcher(None, norm(ep["topic"]), norm(story["topic"])).ratio() >= threshold:
            return f"topic too similar to {ep['id']}: {ep['topic']}"
    return None

def record(story, data, status, **extra):
    entry = {"id": story["id"], "topic": story["topic"], "title": story["title"],
             "script_hash": script_hash(story), "status": status, **extra}
    data["episodes"] = [e for e in data["episodes"] if e["id"] != story["id"]] + [entry]
    return entry
