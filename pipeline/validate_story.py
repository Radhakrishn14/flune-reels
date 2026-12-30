"""Rejects stories that break the channel rules."""
import json, sys
from pathlib import Path
CFG = json.loads((Path(__file__).resolve().parent.parent / "config.json").read_text())

def problems(story):
    p = []
    for k in ("id", "date", "topic", "title", "caption", "hashtags", "lines", "sources"):
        if not story.get(k): p.append(f"missing {k}")
    if len(story.get("hashtags", [])) > CFG["max_hashtags"]: p.append("more than 5 hashtags")
    if not story.get("facts_verified"): p.append("facts_verified is not true")
    for s in story.get("sources", []):
        if not (s.get("url", "").startswith("https://") and s.get("checked_on") and s.get("claim")):
            p.append("each source needs https url, checked_on and claim")
    for l in story.get("lines", []):
        if l.get("speaker") not in CFG["characters"]: p.append(f"unknown speaker {l.get('speaker')}")
        if not l.get("tenglish"): p.append("empty line")
    if story.get("kind") != "promo" and story.get("lines") and story["lines"][-1].get("tenglish", "").find("FLUNE DEALS") < 0 and not any("FLUNE DEALS" in l.get("tenglish","") for l in story["lines"][-3:]):
        p.append("ending needs a FLUNE DEALS follow reminder")
    return p

if __name__ == "__main__":
    story = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    errs = problems(story)
    print("OK" if not errs else "\n".join(errs)); sys.exit(1 if errs else 0)
