"""MECHANICS TEST ONLY: speech-shaped placeholder audio (buzz with syllable rhythm) so the animation, timing and mastering can be tested without a voice service.
It is NOT a voice. Writes a STANDIN marker; QC and publishing refuse any episode that contains it."""
import json, os, sys, numpy as np, soundfile as sf
def main(story, out):
    st = json.load(open(story, encoding="utf-8")); os.makedirs(out + "/raw", exist_ok=True); sr = 24000; rng = np.random.default_rng(3)
    for i, l in enumerate(st["lines"], 1):
        d = max(1.2, len(l["tenglish"]) * .062); t = np.arange(int(d * sr)) / sr; f0 = 150 if l["speaker"] == "bunny" else 105
        syl = np.clip(np.sin(2 * np.pi * (3.6 + .5 * rng.random()) * t + rng.random() * 6), 0, 1) ** .7
        sig = sum(np.sin(2 * np.pi * f0 * (1 + .04 * np.sin(2 * np.pi * .7 * t)) * h * t) / h for h in range(1, 12))
        y = (sig * syl * np.minimum(1, t * 20) * np.minimum(1, (d - t) * 20) * .3).astype(np.float32); sf.write(f"{out}/raw/{i:02d}.wav", y, sr)
    open(out + "/STANDIN", "w").write("placeholder audio, mechanics test only\n")
if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
