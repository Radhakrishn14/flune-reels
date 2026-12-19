"""Bring natural neural voice audio (e.g. from Google AI Studio) into the pipeline. No pitch/speed processing is applied.
Usage:
  python ingest_voice.py OUT CONVERSATION.json --lines DIR      # DIR holds 01.wav, 02.wav ... one per line
  python ingest_voice.py OUT CONVERSATION.json --dialogue F.wav  # one file with all lines; split at pauses
Then: FLUNE_CONVERSATION=CONVERSATION.json python audio_v2.py OUT && FLUNE_CONVERSATION=... python render_v2.py OUT ICON FINAL.mp4"""
import argparse, glob, json, os, re, subprocess, sys
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("conv"); ap.add_argument("--lines"); ap.add_argument("--dialogue")
ap.add_argument("--pause", type=float, default=.35, help="seconds of silence that separates lines"); ap.add_argument("--noise", default="-38dB"); a = ap.parse_args()
conv = json.load(open(a.conv, encoding="utf-8")); os.makedirs(a.out + "/raw", exist_ok=True); files = []
if a.lines:
    files = sorted(glob.glob(a.lines + "/*.wav") + glob.glob(a.lines + "/*.mp3"))
else:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.dialogue, "-af", f"silencedetect=n={a.noise}:d={a.pause}", "-f", "null", "-"], capture_output=True, text=True).stderr
    dur = float(re.search(r"Duration: (\d+):(\d+):([\d.]+)", r).expand(r"\1 \2 \3").split()[0]) * 3600 + float(re.search(r"Duration: (\d+):(\d+):([\d.]+)", r).group(2)) * 60 + float(re.search(r"Duration: (\d+):(\d+):([\d.]+)", r).group(3))
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]; en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    cuts = []; t0 = en[0] if st and st[0] < .05 and en else 0.0
    if st and st[0] < .05: st, en = st[1:], en[1:]
    for s_, e_ in zip(st, en): cuts.append((t0, s_)); t0 = e_
    if dur - t0 > .3: cuts.append((t0, dur))
    if len(cuts) != len(conv): sys.exit(f"Found {len(cuts)} spoken parts but the conversation has {len(conv)} lines. Try --pause (longer/shorter) or --noise, or send one file per line.")
    for i, (x, y) in enumerate(cuts, 1):
        p = f"{a.out}/raw/line{i:02d}.wav"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(max(0, x - .05)), "-to", str(y + .05), "-i", a.dialogue, p], check=True); files.append(p)
if len(files) != len(conv): sys.exit(f"{len(files)} audio files but {len(conv)} lines.")
man = [{"line": i, "chunk": 0, "who": l["who"], "end": ".", "file": os.path.abspath(f), "text": l["telugu"], "supplied": True} for i, (l, f) in enumerate(zip(conv, files))]
json.dump(man, open(a.out + "/manifest.json", "w"), ensure_ascii=False, indent=1); print("manifest written:", len(man), "lines")
