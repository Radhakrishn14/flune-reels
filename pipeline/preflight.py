"""Read-only preflight. Publishes NOTHING and creates NO media container. Never prints secret values.
Checks: secrets present, Graph version, token valid for the account, expected username, publishing permission/quota, read access, Episode 01 visible to the duplicate guard,
hosting reachable, queue and history sanity. Exit 1 if any required check fails."""
import json, os, sys, urllib.request, glob
from pathlib import Path
from . import history, publish
from .validate_story import problems
ROOT = Path(__file__).resolve().parent.parent; res = []; EP01 = "DhFkCvFtYG6"
def chk(name, ok, detail="", required=True): res.append(dict(name=name, ok=bool(ok), required=required, detail=str(detail)[:300])); print(("PASS " if ok else ("FAIL " if required else "WARN ")) + name + (": " + str(detail)[:200] if detail else ""), flush=True)
def main():
    uid, tok = os.environ.get("IG_USER_ID", ""), os.environ.get("IG_ACCESS_TOKEN", "")
    chk("secret IG_USER_ID present", bool(uid), "set, %d characters" % len(uid) if uid else "MISSING"); chk("secret IG_ACCESS_TOKEN present", bool(tok), "set, %d characters" % len(tok) if tok else "MISSING")
    chk("IG_USER_ID looks like a numeric id", uid.isdigit(), "numeric" if uid.isdigit() else "not numeric: copy the Instagram account ID, not the username")
    if uid and tok:
        try:
            v = publish.version(); chk("Graph API version accepted", True, v)
            me = publish._call("GET", uid, fields="id,username,media_count"); chk("token can read the Instagram account", me.get("id") == uid, f"id matches: {me.get('id') == uid}")
            chk("account username is flune_deals", me.get("username") == "flune_deals", f"username={me.get('username')}")
            try:
                lim = publish._call("GET", f"{uid}/content_publishing_limit", fields="config,quota_usage"); d = (lim.get("data") or [{}])[0]; q = d.get("config", {}).get("quota_total"); u = d.get("quota_usage")
                chk("content publishing API available (instagram_content_publish)", True, f"quota used {u} of {q} per 24h")
            except publish.GraphError as e: chk("content publishing API available (instagram_content_publish)", False, e)
            try:
                rm = publish.recent_media(25); chk("can list recent media", True, f"{len(rm)} items")
                chk("Episode 01 is visible to the duplicate guard", any(EP01 in (m.get("permalink") or "") for m in rm), "found in recent media" if any(EP01 in (m.get("permalink") or "") for m in rm) else "not in the last 25 posts (guard still blocks it by history)", required=False)
            except publish.GraphError as e: chk("can list recent media", False, e)
            try:
                pm = publish._call("GET", "me/permissions"); g = sorted(x["permission"] for x in pm.get("data", []) if x.get("status") == "granted"); chk("granted permissions listed", True, ", ".join(g) or "none reported", required=False)
                for need in ("instagram_basic", "instagram_content_publish"): chk(f"permission {need}", need in g, "granted" if need in g else "not reported (System User tokens sometimes hide this; the quota check above is the real test)", required=False)
            except publish.GraphError as e: chk("granted permissions listed", False, e, required=False)
        except publish.GraphError as e: chk("Instagram API authentication", False, e)
    h = history.load(); pub = [e for e in h["episodes"] if e["status"] == "published"]; chk("history knows Episode 01 as published", any(e["id"] == "ep001" for e in pub), ", ".join(e["id"] for e in pub))
    qs = sorted(glob.glob(str(ROOT / "stories" / "queue" / "*.json"))); rows = []
    for f in qs:
        s = json.loads(Path(f).read_text(encoding="utf-8")); er = problems(s); d = history.find_duplicate(s, h); rows.append(f"{s['id']} approved={s.get('approved')} problems={er or 'none'} duplicate={d or 'no'}")
    chk("story queue", len(qs) > 0, f"{len(qs)} stories: " + " | ".join(rows), required=False)
    rd = [e for e in h["episodes"] if e["status"] in ("ready", "publishing")]
    for e in rd:
        try:
            r = urllib.request.urlopen(urllib.request.Request(e["video_url"], method="HEAD"), timeout=30); chk(f"hosted video reachable for {e['id']}", r.status == 200, f"{r.headers.get('Content-Length')} bytes")
        except Exception as ex: chk(f"hosted video reachable for {e['id']}", False, ex)
    chk("scheduled runs gated by DAILY_ENABLED", "DAILY_ENABLED" in (ROOT / ".github/workflows/daily-publish.yml").read_text() and "DAILY_ENABLED" in (ROOT / ".github/workflows/daily-prepare.yml").read_text(), "both workflows check the variable")
    ok = all(r["ok"] or not r["required"] for r in res); Path(ROOT / "logs").mkdir(exist_ok=True); (ROOT / "logs" / "preflight.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    summ = os.environ.get("GITHUB_STEP_SUMMARY")
    if summ: open(summ, "a").write("## Preflight " + ("PASSED" if ok else "FAILED") + "\n" + "\n".join(f"- {'✅' if r['ok'] else ('❌' if r['required'] else '⚠️')} **{r['name']}** {r['detail']}" for r in res) + "\n")
    print("PREFLIGHT", "PASSED (nothing was published)" if ok else "FAILED"); return 0 if ok else 1
if __name__ == "__main__": sys.exit(main())
