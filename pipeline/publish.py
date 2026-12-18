"""Official Instagram Graph API publishing. Secrets come only from environment variables IG_USER_ID and IG_ACCESS_TOKEN."""
import json, os, time, urllib.parse, urllib.request
API = "https://graph.facebook.com/v21.0"

def _call(method, path, **params):
    params["access_token"] = os.environ["IG_ACCESS_TOKEN"]
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    req = urllib.request.Request(url, data=data) if method == "POST" else urllib.request.Request(url + "?" + data.decode())
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())

def publish_reel(video_url, caption, share_to_feed=True, wait_seconds=600):
    uid = os.environ["IG_USER_ID"]
    container = _call("POST", f"{uid}/media", media_type="REELS", video_url=video_url, caption=caption, share_to_feed=str(share_to_feed).lower())["id"]
    deadline = time.time() + wait_seconds
    while True:
        status = _call("GET", container, fields="status_code")["status_code"]
        if status == "FINISHED": break
        if status in ("ERROR", "EXPIRED") or time.time() > deadline:
            raise RuntimeError(f"container {container} ended with {status}")
        time.sleep(15)
    media_id = _call("POST", f"{uid}/media_publish", creation_id=container)["id"]
    permalink = _call("GET", media_id, fields="permalink,timestamp")
    return {"container": container, "media_id": media_id, **permalink}
