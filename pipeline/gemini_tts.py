"""Generate one natural voice file per dialogue line with Gemini TTS (free API tier; key from env GEMINI_API_KEY only).
Usage: python -m pipeline.gemini_tts STORY.json OUTDIR
- No pitch/speed processing anywhere. Each character keeps one fixed prebuilt voice; fallbacks are used only if a voice errors.
- The key is never printed or written; only HTTP status and short error text are logged.
- API shape: tries the classic generateContent audio route on several TTS models, then the newer interactions route. Which one works is logged."""
import base64, json, os, struct, sys, time, wave, urllib.request, urllib.error
BASE = "https://generativelanguage.googleapis.com/v1beta"

KEY = os.environ.get("GEMINI_API_KEY", "").strip()

def post(url, body, tries=4):
    for n in range(tries):
        req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": KEY})
        try:
            with urllib.request.urlopen(req, timeout=120) as r: return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            txt = e.read().decode("utf-8", "replace")[:300].replace(KEY, "***")
            if e.code in (429, 500, 503) and n < tries - 1:
                time.sleep(25 * (n + 1)); continue          # free tier is rate limited: wait and retry
            return e.code, {"error": txt}
        except Exception as e: return 0, {"error": str(e)[:200]}
    return 0, {"error": "gave up"}

def find_audio(obj):
    """Return bytes of the first base64 audio blob in a response (handles both response shapes)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("data", "inlineData") and isinstance(v, str) and len(v) > 2000: return base64.b64decode(v)
            r = find_audio(v)
            if r: return r
    elif isinstance(obj, list):
        for v in obj:
            r = find_audio(v)
            if r: return r
    return None

def to_wav(raw, path):
    if raw[:4] == b"RIFF": open(path, "wb").write(raw); return                       # already a WAV (24 kHz mono 16-bit)
    with wave.open(path, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(raw)

def synth(text, style, voice, route):
    """route[0]: 'doc' = request shape from Google's current speech-generation page (verbatim transcript in text, delivery in speech_metadata.style,
    voice name in voiceConfig.voice); 'legacy' = older prebuiltVoiceConfig shape with the style written as 'Say in <style>: text'."""
    if route[0] == "doc":
        body = {"contents": [{"role": "user", "parts": [{"text": text, "speech_metadata": {"style": style}}]}],
                "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": voice}}}}
    else:
        body = {"contents": [{"parts": [{"text": f"Say in {style}: {text}"}]}], "generationConfig": {"responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    return post(f"{BASE}/models/{route[1]}:generateContent", body)

def main(story_path, out):
    if not KEY: sys.exit("GEMINI_API_KEY is not set (add it as a GitHub Actions secret).")
    st = json.load(open(story_path, encoding="utf-8")); os.makedirs(out + "/raw", exist_ok=True)
    routes = [("doc", "gemini-3.8-flash-tts"), ("doc", "gemini-3.8-flash-lite-tts"), ("legacy", "gemini-3.1-flash-tts-preview"), ("legacy", "gemini-2.5-flash-preview-tts")]; good = None; used = {}; log = []
    for i, l in enumerate(st["lines"], 1):
        who = l["speaker"]; cands = [st["voices"][who]] + st.get("voice_fallbacks", {}).get(who, [])
        voice = used.get(who, cands[0]); done = False
        for rt in ([good] if good else routes):
            for v in ([voice] if who in used else cands):
                code, resp = synth(l["telugu"], l["style"], v, rt); raw = find_audio(resp) if code == 200 else None
                log.append(dict(line=i, who=who, voice=v, route=rt[1], status=code, ok=bool(raw), err=None if raw else str(resp.get("error", "no audio in response"))[:200]))
                if raw:
                    to_wav(raw, f"{out}/raw/{i:02d}.wav"); good = rt; used[who] = v; done = True; break
                time.sleep(2)
            if done: break
        if not done:
            json.dump(log, open(out + "/tts_log.json", "w"), indent=1); sys.exit(f"Gemini TTS failed on line {i}: {log[-1]['status']} {log[-1]['err']}")
        time.sleep(7)                                                                 # stay under free-tier per-minute limits
    json.dump(dict(voices=used, model=good[1], route=good[0], log=log), open(out + "/tts_log.json", "w"), indent=1)
    print("voices:", used, "model:", good[1], "lines:", len(st["lines"]))
if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
