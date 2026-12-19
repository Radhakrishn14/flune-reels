"""Voice shootout. Usage: python voice_shootout/run.py gemini|sarvam|parler OUTDIR
Same dialogue for every service. No pitch/speed processing, no placeholder or fallback voices: if a service cannot be reached or a key is missing,
that is recorded as NOT TESTED / FAILED in report.json and nothing is faked."""
import base64, json, os, subprocess, sys, time, urllib.request, urllib.error, wave
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
D = json.load(open(HERE + "/dialogue.json", encoding="utf-8")); svc, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
report = dict(service=svc, status="NOT TESTED", pairs={}, chars_sent=0, notes=[])
def save_report(): json.dump(report, open(f"{OUT}/report.json", "w"), indent=1, ensure_ascii=False)

def stats(path):
    y, sr = sf.read(path, dtype="float32"); y = y.mean(1) if y.ndim > 1 else y; info = dict(sec=round(len(y) / sr, 2), sample_rate=sr, peak=round(float(np.abs(y).max()), 3), rms_db=round(float(20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)), 1))
    try:
        import librosa; f = librosa.yin(y, fmin=70, fmax=400, sr=sr, frame_length=2048); r = librosa.feature.rms(y=y, frame_length=2048, hop_length=512)[0][:len(f)]; info["median_f0_hz"] = round(float(np.median(f[:len(r)][r > np.percentile(r, 50)])))
    except Exception: pass
    return info
def assemble(pdir, files):
    """Plain concatenation of the untouched line files (0.45 s silence between lines) so each character and the conversation can be auditioned."""
    cache = {}
    for who in ("bunny", "teja", None):
        parts = []
        for (w, f) in files:
            if who and w != who: continue
            y, sr = sf.read(f, dtype="float32"); y = y.mean(1) if y.ndim > 1 else y; parts += [y, np.zeros(int(.45 * sr), np.float32)]
        name = f"{pdir}/{who or 'conversation'}_all.wav"; sf.write(name, np.concatenate(parts), sr)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", name, "-codec:a", "libmp3lame", "-q:a", "2", name[:-4] + ".mp3"], check=True)

def to_wav(raw, path):
    if raw[:4] == b"RIFF": open(path, "wb").write(raw)
    else:
        with wave.open(path, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(raw)

def post(url, headers, body, tries=3):
    for n in range(tries):
        req = urllib.request.Request(url, json.dumps(body).encode(), headers)
        try:
            with urllib.request.urlopen(req, timeout=180) as r: return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            t = e.read().decode("utf-8", "replace")[:300]
            for k in ("GEMINI_API_KEY", "SARVAM_API_KEY"):
                if os.environ.get(k): t = t.replace(os.environ[k], "***")
            if e.code in (429, 500, 503) and n < tries - 1: time.sleep(25 * (n + 1)); continue
            return e.code, {"error": t}
        except Exception as e: return 0, {"error": str(e)[:200]}
    return 0, {"error": "gave up"}

def run_pairs(synth_line):
    ok_any = False
    for pname, pair in D["pairs"][svc].items():
        pdir = f"{OUT}/pair_{pname}"; os.makedirs(pdir, exist_ok=True); files = []; res = dict(voices=pair, lines=[], ok=True)
        for i, l in enumerate(D["lines"], 1):
            path = f"{pdir}/{i:02d}_{l['who']}.wav"; err = synth_line(l, pair[l["who"]], path)
            if err: res["ok"] = False; res["error"] = f"line {i} ({l['who']}, {pair[l['who']]}): {err}"; break
            res["lines"].append(dict(line=i, who=l["who"], **stats(path))); files.append((l["who"], path)); report["chars_sent"] += len(l["text"])
        if res["ok"]:
            assemble(pdir, files); ok_any = True
            f0 = {w: [x["median_f0_hz"] for x in res["lines"] if x["who"] == w and "median_f0_hz" in x] for w in ("bunny", "teja")}
            if all(f0.values()): res["median_f0_hz"] = {w: int(np.median(v)) for w, v in f0.items()}
        report["pairs"][pname] = res; save_report()
    report["status"] = "TESTED" if ok_any else "FAILED"

if svc == "gemini":
    from pipeline import gemini_tts as G
    if not G.KEY: report["notes"].append("GEMINI_API_KEY secret missing - NOT TESTED")
    else:
        def synth(l, voice, path):
            for rt in (("doc", "gemini-3.8-flash-tts"), ("doc", "gemini-3.8-flash-lite-tts"), ("legacy", "gemini-3.1-flash-tts-preview"), ("legacy", "gemini-2.5-flash-preview-tts")):
                code, resp = G.synth(l["text"], l["style"], voice, rt); raw = G.find_audio(resp) if code == 200 else None; time.sleep(7)
                if raw: G.to_wav(raw, path); report.setdefault("model_used", rt[1]); report["notes"].append(f"{rt[1]} ({rt[0]} request) worked") if f"{rt[1]} ({rt[0]} request) worked" not in report["notes"] else None; return None
                last = f"{rt[1]}: HTTP {code} {str(resp.get('error', 'no audio'))[:150]}"
            return last
        run_pairs(synth)
elif svc == "sarvam":
    KEY = os.environ.get("SARVAM_API_KEY", "").strip()
    if not KEY: report["notes"].append("SARVAM_API_KEY secret missing - NOT TESTED")
    else:
        def synth(l, voice, path):
            code, resp = post("https://api.sarvam.ai/text-to-speech", {"api-subscription-key": KEY, "Content-Type": "application/json"},
                              {"text": l["text"], "language_code": "te-IN", "model": "bulbul:v3", "speaker": voice, "speech_sample_rate": 24000})
            if code != 200 or not resp.get("audios"): return f"HTTP {code} {str(resp.get('error', resp))[:200]}"
            open(path, "wb").write(base64.b64decode(resp["audios"][0])); return None
        run_pairs(synth)
        report["notes"].append("model bulbul:v3, default pace/pitch/temperature. Cost estimate at pay-as-you-go Rs 3 per 1,000 characters: Rs %.2f (covered by the Rs 100 free credit)" % (report["chars_sent"] * 3 / 1000))
elif svc == "parler":
    import torch
    from parler_tts import ParlerTTSForConditionalGeneration
    from transformers import AutoTokenizer
    t0 = time.time(); model = ParlerTTSForConditionalGeneration.from_pretrained("ai4bharat/indic-parler-tts"); tok = AutoTokenizer.from_pretrained("ai4bharat/indic-parler-tts")
    dtok = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path); report["notes"].append(f"model loaded on CPU in {time.time() - t0:.0f}s")
    def synth(l, voice, path):
        try:
            desc = D["parler_description"][l["who"]].format(spk=voice); d = dtok(desc, return_tensors="pt"); p = tok(l["text"], return_tensors="pt"); t1 = time.time()
            with torch.no_grad(): g = model.generate(input_ids=d.input_ids, attention_mask=d.attention_mask, prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask)
            sf.write(path, g.cpu().numpy().squeeze(), model.config.sampling_rate); report["notes"].append(f"{os.path.basename(path)} generated in {time.time() - t1:.0f}s"); return None
        except Exception as e: return str(e)[:200]
    run_pairs(synth)
save_report(); print(json.dumps({k: v for k, v in report.items() if k != "pairs"}, indent=1)); print({p: (r["ok"], r.get("error")) for p, r in report["pairs"].items()})
