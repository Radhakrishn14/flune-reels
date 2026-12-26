"""Voice shootout for the single news narrator: same story lines, three delivery presets, one MP3 per preset hosted on the media branch.
Open model only (svara-TTS), no API, no cost. Nothing is published to Instagram. Usage: python -m news.voice_samples STORY.json"""
import json, os, subprocess, sys, tempfile
import numpy as np, soundfile as sf, torch
from optimum.intel import OVModelForCausalLM
from snac import SNAC
from transformers import AutoTokenizer
from pipeline.daily import host_video
MID = "kenpath/svara-tts-v1-openvino-int4"
# name: (temperature, tag?, ffmpeg filter chain)
PRESETS = {
 "A_deep_anchor": (.45, False, "rubberband=tempo=1.0:pitch=0.90:formant=preserved:pitchq=quality,equalizer=f=120:t=h:w=100:g=3,equalizer=f=3200:t=q:w=1.2:g=2.5,acompressor=threshold=-20dB:ratio=3:attack=5:release=80"),
 "B_natural_human": (.65, True, "rubberband=tempo=1.05:pitch=0.96:formant=preserved:pitchq=quality,equalizer=f=3000:t=q:w=1:g=1.5"),
 "C_clear_slow": (.40, False, "rubberband=tempo=0.93:pitch=0.94:formant=preserved:pitchq=quality,equalizer=f=2800:t=q:w=1:g=3,acompressor=threshold=-22dB:ratio=2.5"),
}
def main(story):
    st = json.load(open(story, encoding="utf-8")); model = OVModelForCausalLM.from_pretrained(MID, device="CPU"); tok = AutoTokenizer.from_pretrained(MID); snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval(); tmp = tempfile.mkdtemp(); urls = {}
    def gen(text, temp):
        for attempt in range(4):
            ids = tok(f"te_male: {text}", return_tensors="pt").input_ids; ids = torch.cat([torch.tensor([[128259]]), ids, torch.tensor([[128009, 128260]])], 1)
            g = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids), max_new_tokens=2400, do_sample=True, temperature=temp, top_p=.95, repetition_penalty=1.1, eos_token_id=128258)
            a = [t for t in g[0][ids.shape[1]:].tolist() if t >= 128266]; n = len(a) // 7 * 7
            if n < 70: continue
            a = torch.tensor([t - 128266 - (k % 7) * 4096 for k, t in enumerate(a[:n])]).view(-1, 7)
            with torch.no_grad(): y = snac.decode([a[:, 0:1].reshape(1, -1), a[:, [1, 4]].reshape(1, -1), a[:, [2, 3, 5, 6]].reshape(1, -1)]).squeeze().numpy()
            if len(y) / 24000 > .5 and np.abs(y).max() > .02: return y
        raise RuntimeError("generation failed")
    for name, (temp, tag, flt) in PRESETS.items():
        parts = []
        for i, l in enumerate(st["lines"]):
            y = gen(l["telugu"] + (f" {l['tag']}" if tag and l.get("tag") else ""), temp); raw = f"{tmp}/{name}_{i}.wav"; sf.write(raw, y, 24000); o = f"{tmp}/{name}_{i}p.wav"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", flt, "-ar", "24000", "-ac", "1", o], check=True); parts.append(o)
        lst = f"{tmp}/{name}.txt"; sil = f"{tmp}/sil.wav"; sf.write(sil, np.zeros(int(.35 * 24000), np.float32), 24000)
        open(lst, "w").write("".join(f"file '{p}'\nfile '{sil}'\n" for p in parts)); mp3 = f"{tmp}/voice_{name}.mp3"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-af", "loudnorm=I=-16:TP=-1.5", "-b:a", "128k", mp3], check=True)
        urls[name] = host_video(mp3, f"voice_{name}.mp3"); print(name, urls[name], flush=True)
    os.makedirs("logs", exist_ok=True); json.dump(urls, open("logs/voice_samples.json", "w"), indent=1)
if __name__ == "__main__": main(sys.argv[1])
