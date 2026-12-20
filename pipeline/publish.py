"""Official Instagram Graph API publishing (Instagram API with Facebook Login / System User token, host graph.facebook.com).
Secrets come only from env IG_USER_ID and IG_ACCESS_TOKEN. The token is sent in an Authorization header (never in a URL or log line) and is scrubbed from every error message."""
import json, os, time, urllib.error, urllib.parse, urllib.request
HOST = "https://graph.facebook.com"
VERSIONS = ["v25.0", "v24.0", "v23.0", "v22.0", "v21.0"]     # newest first; the first one the Graph API accepts is used (override with env IG_GRAPH_VERSION)
_ver = None

class GraphError(RuntimeError): pass

def _scrub(t):
    for k in ("IG_ACCESS_TOKEN",):
        v = os.environ.get(k)
        if v: t = t.replace(v, "***")
    return t

def _raw(method, version, path, **params):
    data = urllib.parse.urlencode(params).encode(); url = f"{HOST}/{version}/{path}"; hdr = {"Authorization": "Bearer " + os.environ["IG_ACCESS_TOKEN"]}
    req = urllib.request.Request(url, data=data, headers=hdr) if method == "POST" else urllib.request.Request(url + ("?" + data.decode() if params else ""), headers=hdr)
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try: er = json.loads(body).get("error", {}); msg = f"Graph API error {er.get('code')}/{er.get('error_subcode')}: {er.get('message')}"
        except Exception: msg = f"HTTP {e.code}: {body[:200]}"
        raise GraphError(_scrub(msg)) from None
    except urllib.error.URLError as e: raise GraphError(_scrub(f"network error: {e.reason}")) from None

def version():
    global _ver
    if _ver: return _ver
    if os.environ.get("IG_GRAPH_VERSION"): _ver = os.environ["IG_GRAPH_VERSION"]; return _ver
    last = None
    for v in VERSIONS:
        try: _raw("GET", v, os.environ["IG_USER_ID"], fields="id"); _ver = v; return v
        except GraphError as e:
            last = e
            if not any(k in str(e).lower() for k in ("version", "unsupported", "path components", "2635")): raise      # real auth/ID problem: report it, don't mask it by trying other versions
    raise last

def _call(method, path, **params): return _raw(method, version(), path, **params)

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

# ---- step-wise functions used by the daily publisher (so a retry can resume instead of posting twice) ----
def create_container(video_url, caption, share_to_feed=True):
    return _call("POST", f"{os.environ['IG_USER_ID']}/media", media_type="REELS", video_url=video_url, caption=caption, share_to_feed=str(share_to_feed).lower())["id"]
def container_status(container_id): return _call("GET", container_id, fields="status_code")["status_code"]
def publish_container(container_id): return _call("POST", f"{os.environ['IG_USER_ID']}/media_publish", creation_id=container_id)["id"]
def recent_media(limit=10): return _call("GET", f"{os.environ['IG_USER_ID']}/media", fields="id,caption,timestamp,permalink,media_product_type", limit=limit).get("data", [])
def media_info(media_id): return _call("GET", media_id, fields="id,permalink,timestamp,media_product_type")
