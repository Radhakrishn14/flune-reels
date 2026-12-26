"""Natural-voice generation with the open svara-TTS model (runs on the Actions runner CPU; no API, no key, no cost).
Settings = the voices approved on 2026-12-19: Teja: te_male, seed 1, temperature 0.5, untouched. Bunny: te_male, temperature 0.6, emotion tags, then formant-preserving tempo x1.15 / pitch x1.06.
Usage: python -m pipeline.voice_svara STORY.json OUTDIR   -> OUTDIR/raw/NN.wav (+ voice_log.json). A line that decodes badly or has an implausible length is retried (new seed), never faked."""
import json, os, subprocess, sys, time
import numpy as np, soundfile as sf, torch
from optimum.intel import OVModelForCausalLM
from snac import SNAC
from transformers import AutoTokenizer
MID = "kenpath/svara-tts-v1-openvino-int4"
def main(story_path, out):
    st = json.load(open(story_path, encoding="utf-8")); os.makedirs(out + "/raw", exist_ok=True); os.makedirs(out + "/svara_raw", exist_ok=True)
    model = OVModelForCausalLM.from_pretrained(MID, device="CPU"); tok = AutoTokenizer.from_pretrained(MID); snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval(); log = []
    def decode(ids):
        ids = [t for t in ids if t >= 128266]; n = len(ids) // 7 * 7
        if n < 7 * 10: raise RuntimeError("too few audio tokens")
        ids = [t - 128266 - (k % 7) * 4096 for k, t in enumerate(ids[:n])]; a = torch.tensor(ids).view(-1, 7)
        with torch.no_grad(): return snac.decode([a[:, 0:1].reshape(1, -1), a[:, [1, 4]].reshape(1, -1), a[:, [2, 3, 5, 6]].reshape(1, -1)]).squeeze().numpy()
    for i, l in enumerate(st["lines"]):
        who = l["speaker"]; text = l["telugu"] + (f" {l['tag']}" if who in ("bunny", "narrator") and l.get("tag") else ""); n = len(l["tenglish"]); ok = False
        for attempt in range(4):
            seed = 1 + attempt * 11 if who == "teja" else None; temp = .5 if who == "teja" else (.6 if who == "narrator" else .6)
            if seed is not None: torch.manual_seed(seed)
            ids = tok(f"te_male: {text}", return_tensors="pt").input_ids; ids = torch.cat([torch.tensor([[128259]]), ids, torch.tensor([[128009, 128260]])], 1); t0 = time.time()
            try:
                g = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids), max_new_tokens=2400, do_sample=True, temperature=temp, top_p=.95, repetition_penalty=1.1, eos_token_id=128258)
                y = decode(g[0][ids.shape[1]:].tolist()); d = len(y) / 24000
                if not (.03 * n <= d <= .13 * n + 1) or np.abs(y).max() < .02: raise RuntimeError(f"implausible take: {d:.1f}s for {n} chars")
                raw = f"{out}/svara_raw/{i + 1:02d}_{who}.wav"; sf.write(raw, y, 24000); o = f"{out}/raw/{i + 1:02d}.wav"
                if who in ("bunny", "narrator"): subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", ("rubberband=tempo=1.05:pitch=0.93:formant=preserved:pitchq=quality,equalizer=f=120:t=h:w=100:g=2,equalizer=f=3000:t=q:w=1:g=1.5,acompressor=threshold=-22dB:ratio=2.5" if who == "narrator" else "rubberband=tempo=1.15:pitch=1.06:formant=preserved:pitchq=quality"), "-ar", "24000", "-ac", "1", o], check=True)
                else: subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-ar", "24000", "-ac", "1", o], check=True)
                log.append(dict(line=i + 1, who=who, attempt=attempt + 1, seconds=round(d, 2), gen_s=round(time.time() - t0))); ok = True; break
            except Exception as e: log.append(dict(line=i + 1, who=who, attempt=attempt + 1, error=str(e)[:160]))
        json.dump(log, open(out + "/voice_log.json", "w"), indent=1)
        if not ok: sys.exit(f"voice generation failed for line {i + 1}")
    print("voice lines:", len(st["lines"]))
if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
