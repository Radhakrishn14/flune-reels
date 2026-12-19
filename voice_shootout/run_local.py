"""Locally runnable open Telugu voices. NO API, NO keys, NO tokens. Usage: python voice_shootout/run_local.py syspin|svara OUTDIR
Each engine renders the same dialogue twice: 'mixed' (English words in Latin letters) and 'teluguscript' (English words written in Telugu letters), because some models cannot read Latin letters.
Nothing is pitch/speed processed. Failures are recorded, never faked."""
import glob, json, os, subprocess, sys, time, traceback
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(HERE + "/dialogue.json", encoding="utf-8")); eng, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
rep = dict(engine=eng, status="FAILED", variants={}, notes=[])
def save(): json.dump(rep, open(OUT + "/report.json", "w"), indent=1, ensure_ascii=False)
def info(path):
    y, sr = sf.read(path, dtype="float32"); y = y.mean(1) if y.ndim > 1 else y; r = dict(sec=round(len(y) / sr, 2), sr=sr, peak=round(float(np.abs(y).max()), 3))
    try:
        import librosa; f = librosa.yin(y, fmin=70, fmax=400, sr=sr, frame_length=2048); e = librosa.feature.rms(y=y, frame_length=2048, hop_length=512)[0][:len(f)]; r["median_f0_hz"] = round(float(np.median(f[:len(e)][e > np.percentile(e, 50)])))
    except Exception: pass
    return r
def assemble(vdir, files):
    for who in ("bunny", "teja", None):
        parts = []
        for w, f in files:
            if who and w != who: continue
            y, sr = sf.read(f, dtype="float32"); y = y.mean(1) if y.ndim > 1 else y; parts += [y, np.zeros(int(.45 * sr), np.float32)]
        n = f"{vdir}/{who or 'conversation'}_all.wav"; sf.write(n, np.concatenate(parts), sr); subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", n, "-codec:a", "libmp3lame", "-q:a", "2", n[:-4] + ".mp3"], check=True)
def run_variants(synth):
    for var, key in (("mixed", "text"), ("teluguscript", "text_teluguscript")):
        vdir = f"{OUT}/{var}"; os.makedirs(vdir, exist_ok=True); files = []; res = dict(lines=[], ok=True)
        for i, l in enumerate(D["lines"], 1):
            p = f"{vdir}/{i:02d}_{l['who']}.wav"; t0 = time.time()
            try: synth(l[key], l["who"], p)
            except Exception as e: res["ok"] = False; res["error"] = f"line {i}: {type(e).__name__}: {str(e)[:300]}"; traceback.print_exc(); break
            res["lines"].append(dict(line=i, who=l["who"], gen_seconds=round(time.time() - t0), **info(p))); files.append((l["who"], p))
        if res["ok"]: assemble(vdir, files)
        rep["variants"][var] = res; save()
    rep["status"] = "TESTED" if any(v["ok"] for v in rep["variants"].values()) else "FAILED"

if eng == "syspin":
    from huggingface_hub import snapshot_download
    from espnet2.bin.tts_inference import Text2Speech
    root = snapshot_download("SYSPIN/Telugu_Male_TTS"); rep["notes"].append("files: " + ", ".join(sorted(os.path.relpath(p, root) for p in glob.glob(root + "/**/*", recursive=True) if os.path.isfile(p)))[:600])
    try: m = Text2Speech.from_pretrained("SYSPIN/Telugu_Male_TTS")
    except Exception as e:
        rep["notes"].append(f"from_pretrained failed ({str(e)[:120]}); loading from files"); cfg = sorted(glob.glob(root + "/**/config.yaml", recursive=True))[0]; mf = sorted(glob.glob(root + "/**/*.pth", recursive=True), key=os.path.getsize)[-1]
        m = Text2Speech(train_config=cfg, model_file=mf, device="cpu")
    def synth(text, who, path): w = m(text)["wav"]; sf.write(path, w.view(-1).cpu().numpy(), m.fs)
    run_variants(synth)
elif eng == "svara":
    import torch
    from optimum.intel import OVModelForCausalLM
    from transformers import AutoTokenizer
    from snac import SNAC
    mid = "kenpath/svara-tts-v1-openvino-int4"; model = OVModelForCausalLM.from_pretrained(mid, device="CPU"); tok = AutoTokenizer.from_pretrained(mid); snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval()
    def decode(ids):
        ids = [t for t in ids if t >= 128266]; n = len(ids) // 7 * 7; ids = [t - 128266 - (k % 7) * 4096 for k, t in enumerate(ids[:n])]
        if not ids: raise RuntimeError("model produced no audio tokens")
        a = torch.tensor(ids).view(-1, 7); c0 = a[:, 0:1].reshape(1, -1); c1 = a[:, [1, 4]].reshape(1, -1); c2 = a[:, [2, 3, 5, 6]].reshape(1, -1)
        with torch.no_grad(): return snac.decode([c0, c1, c2]).squeeze().numpy()
    def synth(text, who, path):
        tag = next((l["svara_tag"] for l in D["lines"] if text in (l["text"], l["text_teluguscript"])), "") if os.environ.get("SVARA_TAGS") else ""
        prompt = f"te_male: {text}" + (f" {tag}" if tag else "")   # both characters use the model's one Telugu male speaker
        ids = tok(prompt, return_tensors="pt").input_ids; ids = torch.cat([torch.tensor([[128259]]), ids, torch.tensor([[128009, 128260]])], 1)
        out = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids), max_new_tokens=2400, do_sample=True, temperature=.6, top_p=.95, repetition_penalty=1.1, eos_token_id=128258)
        sf.write(path, decode(out[0][ids.shape[1]:].tolist()), 24000)
    run_variants(synth)

elif eng == "svara_teja":
    # Teja-only candidates: unprocessed takes (no pitch/speed change). Different seeds of the Telugu male, plus other male speakers of the same model reading the Telugu text (experimental).
    import torch
    from optimum.intel import OVModelForCausalLM
    from transformers import AutoTokenizer
    from snac import SNAC
    mid = "kenpath/svara-tts-v1-openvino-int4"; model = OVModelForCausalLM.from_pretrained(mid, device="CPU"); tok = AutoTokenizer.from_pretrained(mid); snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval()
    def decode(ids):
        ids = [t for t in ids if t >= 128266]; n = len(ids) // 7 * 7; ids = [t - 128266 - (k % 7) * 4096 for k, t in enumerate(ids[:n])]
        a = torch.tensor(ids).view(-1, 7); c0 = a[:, 0:1].reshape(1, -1); c1 = a[:, [1, 4]].reshape(1, -1); c2 = a[:, [2, 3, 5, 6]].reshape(1, -1)
        with torch.no_grad(): return snac.decode([c0, c1, c2]).squeeze().numpy()
    CANDS = [("A_te_seed1", "te_male", 1, .5), ("B_te_seed2", "te_male", 2, .5), ("C_te_seed3", "te_male", 3, .6), ("D_ta_male", "ta_male", 1, .5), ("E_kn_male", "kn_male", 1, .5), ("F_hi_male", "hi_male", 1, .5)]
    lines = [(i, l) for i, l in enumerate(D["lines"], 1) if l["who"] == "teja"]; rep["variants"]["teja_candidates"] = dict(ok=True, lines=[], candidates={c[0]: dict(speaker=c[1], seed=c[2], temperature=c[3]) for c in CANDS})
    for name, spk, seed, temp in CANDS:
        files = []
        for i, l in lines:
            torch.manual_seed(seed); ids = tok(f"{spk}: {l['text_teluguscript']}", return_tensors="pt").input_ids; ids = torch.cat([torch.tensor([[128259]]), ids, torch.tensor([[128009, 128260]])], 1); t0 = time.time()
            try:
                out = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids), max_new_tokens=2400, do_sample=True, temperature=temp, top_p=.95, repetition_penalty=1.1, eos_token_id=128258)
                p = f"{OUT}/teja_candidates/{name}_{i:02d}.wav"; os.makedirs(os.path.dirname(p), exist_ok=True); sf.write(p, decode(out[0][ids.shape[1]:].tolist()), 24000); files.append(p)
                rep["variants"]["teja_candidates"]["lines"].append(dict(cand=name, line=i, gen_seconds=round(time.time() - t0), **info(p)))
            except Exception as e: rep["variants"]["teja_candidates"].setdefault("errors", []).append(f"{name} line {i}: {str(e)[:150]}")
            save()
        if len(files) == 2:
            parts = []
            for f in files: y, sr = sf.read(f, dtype="float32"); parts += [y, np.zeros(int(.4 * sr), np.float32)]
            n = f"{OUT}/teja_candidates/{name}_teja.wav"; sf.write(n, np.concatenate(parts), sr); subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", n, "-codec:a", "libmp3lame", "-q:a", "2", n[:-4] + ".mp3"], check=True)
    rep["status"] = "TESTED"

elif eng == "svara_ep2":
    # Extra Episode 02 lines in the approved settings: Teja = te_male seed 1 temp .5, no tag (candidate A); Bunny = te_male temp .6 with emotion tag (as in expressive file 4). Unprocessed.
    import torch
    from optimum.intel import OVModelForCausalLM
    from transformers import AutoTokenizer
    from snac import SNAC
    mid = "kenpath/svara-tts-v1-openvino-int4"; model = OVModelForCausalLM.from_pretrained(mid, device="CPU"); tok = AutoTokenizer.from_pretrained(mid); snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval()
    def decode(ids):
        ids = [t for t in ids if t >= 128266]; n = len(ids) // 7 * 7; ids = [t - 128266 - (k % 7) * 4096 for k, t in enumerate(ids[:n])]
        a = torch.tensor(ids).view(-1, 7); c0 = a[:, 0:1].reshape(1, -1); c1 = a[:, [1, 4]].reshape(1, -1); c2 = a[:, [2, 3, 5, 6]].reshape(1, -1)
        with torch.no_grad(): return snac.decode([c0, c1, c2]).squeeze().numpy()
    EXTRA = [("04_teja", "teja", "ఇప్పుడు ఆ ప్రాబ్లమ్ చుట్టూ వేలితో ఒక సర్కిల్ గీయి. అంతే!", "", .5, 1),
             ("07_bunny", "bunny", "మరి ఆన్సర్ తప్పు వస్తే?", "<fear>", .6, None),
             ("08_teja", "teja", "అందుకే ముందు నువ్వే ట్రై చెయ్, తర్వాత స్టెప్స్ తో చెక్ చేసుకో. ఇలాంటి ట్రిక్స్ కోసం ఫ్లూన్ డీల్స్ ని ఫాలో అవ్వు!", "", .5, 1)]
    rep["variants"]["extra"] = dict(ok=True, lines=[]); os.makedirs(OUT + "/extra", exist_ok=True)
    for name, who, text, tag, temp, seed in EXTRA:
        if seed is not None: torch.manual_seed(seed)
        ids = tok(f"te_male: {text}" + (f" {tag}" if tag else ""), return_tensors="pt").input_ids; ids = torch.cat([torch.tensor([[128259]]), ids, torch.tensor([[128009, 128260]])], 1)
        out = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids), max_new_tokens=2400, do_sample=True, temperature=temp, top_p=.95, repetition_penalty=1.1, eos_token_id=128258)
        p = f"{OUT}/extra/{name}.wav"; sf.write(p, decode(out[0][ids.shape[1]:].tolist()), 24000); rep["variants"]["extra"]["lines"].append(dict(name=name, text=text, **info(p))); save()
    rep["status"] = "TESTED"
save(); print(json.dumps({k: v for k, v in rep.items() if k != "variants"}, indent=1)); print({k: (v["ok"], v.get("error")) for k, v in rep["variants"].items()})
