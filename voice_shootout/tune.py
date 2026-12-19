"""Test-only speed/pitch variants. Originals are never touched; output goes to a separate folder.
Usage: python voice_shootout/tune.py SRC_DIR OUT_DIR   (SRC_DIR has 01_bunny.wav ... as written by run_local.py)
Formant-preserving rubberband (no effects, no EQ): Bunny tempo 1.15, pitch x1.06 (+1.01 semitone); Teja tempo 1.10, pitch x0.95 (-0.89 semitone)."""
import glob, json, os, subprocess, sys, numpy as np, soundfile as sf
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
ADJ = {"bunny": dict(tempo=1.15, pitch=1.06), "teja": dict(tempo=1.10, pitch=0.95)}
parts = {"bunny": [], "teja": [], "all": []}
for f in sorted(glob.glob(SRC + "/[0-9][0-9]_*.wav")):
    who = os.path.basename(f)[3:-4]; a = ADJ[who]; o = f"{OUT}/{os.path.basename(f)}"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f, "-af", f"rubberband=tempo={a['tempo']}:pitch={a['pitch']}:formant=preserved:pitchq=quality", o], check=True)
    y, sr = sf.read(o, dtype="float32"); y = y.mean(1) if y.ndim > 1 else y; seg = [y, np.zeros(int(.4 * sr), np.float32)]; parts[who] += seg; parts["all"] += seg
for k, v in parts.items():
    n = f"{OUT}/{'conversation' if k == 'all' else k}_all.wav"; sf.write(n, np.concatenate(v), sr); subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", n, "-codec:a", "libmp3lame", "-q:a", "2", n[:-4] + ".mp3"], check=True)
json.dump(dict(adjustments=ADJ, method="ffmpeg rubberband, formant=preserved, pitchq=quality; no EQ/compression/effects", semitones={"bunny": round(12 * np.log2(1.06), 2), "teja": round(12 * np.log2(.95), 2)}), open(OUT + "/adjustments.json", "w"), indent=1)
