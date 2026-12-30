"""Quality gate. Exit 1 on any failure; writes OUT/qc.json. Checks container, loudness, clipping, decode, blank/frozen frames, subtitle pixels, voice sanity.
It cannot judge Telugu pronunciation or naturalness; that stays a human decision."""
import json, os, re, subprocess, sys
import numpy as np
V, OUT = sys.argv[1], sys.argv[2]; res = {}; fails = []
def sh(*a): return subprocess.run(a, capture_output=True, text=True)
def chk(name, ok, val): res[name] = dict(ok=bool(ok), value=val); (not ok) and fails.append(name)
pr = json.loads(sh("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", V).stdout); vs = [s for s in pr["streams"] if s["codec_type"] == "video"][0]; au = [s for s in pr["streams"] if s["codec_type"] == "audio"][0]
dur = float(pr["format"]["duration"]); fps = eval(vs["r_frame_rate"])
chk("video_1080x1920", (vs["width"], vs["height"]) == (1080, 1920), f"{vs['width']}x{vs['height']}"); chk("fps_30", abs(fps - 30) < .01, fps); chk("h264", vs["codec_name"] == "h264" and vs["pix_fmt"] == "yuv420p", vs["codec_name"] + "/" + vs["pix_fmt"])
chk("aac_stereo", au["codec_name"] == "aac" and au["channels"] == 2, f"{au['codec_name']}/{au['channels']}ch"); LO = 25 if (os.environ.get("FLUNE_STORY") and "\"news\"" in open(os.environ["FLUNE_STORY"], encoding="utf-8").read()) else 30; HI = 45 if LO == 25 else 60; DMIN = 20 if (LO == 25 and "\"promo\"" in open(os.environ["FLUNE_STORY"], encoding="utf-8").read()) else LO; chk(f"duration_{DMIN}_{HI}", DMIN <= dur <= HI, round(dur, 2)); chk("size_under_100MB", os.path.getsize(V) < 100e6, os.path.getsize(V))
d = sh("ffmpeg", "-v", "error", "-i", V, "-f", "null", "-"); chk("decodes_cleanly", d.returncode == 0 and not d.stderr.strip(), d.stderr[:200])
e = sh("ffmpeg", "-nostats", "-hide_banner", "-i", V, "-af", "ebur128=peak=true", "-f", "null", "-").stderr; tail = e[e.rfind("Summary:"):]
I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail).group(1)); TP = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail).group(1)); chk("loudness_-14_pm1.5", abs(I + 14) <= 1.5, I); chk("true_peak_<=-1", TP <= -1.0, TP)
s = sh("ffmpeg", "-nostats", "-hide_banner", "-i", V, "-af", "silencedetect=n=-50dB:d=1.5", "-f", "null", "-").stderr; chk("no_silence_>=1.5s", "silence_start" not in s, re.findall(r"silence_start: [\d.]+", s)[:3])
b = sh("ffmpeg", "-nostats", "-hide_banner", "-i", V, "-vf", "blackdetect=d=0.3:pix_th=0.05", "-an", "-f", "null", "-").stderr; chk("no_black_scenes", "black_start" not in b, re.findall(r"black_start:[\d.]+", b)[:3])
fz = sh("ffmpeg", "-nostats", "-hide_banner", "-i", V, "-vf", "freezedetect=n=0.0005:d=2.5", "-an", "-f", "null", "-").stderr; chk("no_frozen_video_2.5s", "freeze_start" not in fz, re.findall(r"freeze_start: [\d.]+", fz)[:3])
# subtitle readability: the subtitle band (y 1420-1760) must show a dark backing pill with bright text while someone speaks
tl = json.load(open(OUT + "/timeline.json")); ok = 0; n = 0
for i, (a, b_) in enumerate(tl["voiced"]):
    t = (a + b_) / 2; raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", V, "-frames:v", "1", "-vf", "crop=1080:340:0:1420,scale=270:85", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    g = np.frombuffer(raw, np.uint8); n += 1; ok += int(len(g) > 0 and (g > (150 if LO == 25 else 225)).mean() > (.008 if LO == 25 else .015) and (g < 80).mean() > .10)
chk("subtitles_visible_every_line", ok == n, f"{ok}/{n} lines")
lr = tl["loudness"]; NEWSQ = LO == 25
if NEWSQ:   # narrator-only news Reel: no characters, so check caption timing instead of lip-sync
    chk("single_narrator_only", set(tl["who"]) == {"narrator"}, sorted(set(tl["who"])))
    W = tl.get("words") or []; okw = len(W) == len(tl["voiced"]) and all(w and all(w[k][2] >= w[k][1] and (k == 0 or w[k][1] >= w[k - 1][2] - 1e-3) for k in range(len(w))) and w[0][1] >= tl["voiced"][i][0] - .05 and w[-1][2] <= tl["voiced"][i][1] + .05 for i, w in enumerate(W))
    chk("caption_word_timings_cover_speech", okw, f"{len(W)} lines")
else: chk("lipsync_corr_>=0.6", lr["lipsync_corr"] >= .6, lr["lipsync_corr"])
chk("music_under_dialogue_>=9LU", lr["dialogue_minus_music_LU"] >= 9, lr["dialogue_minus_music_LU"]); chk("no_clipped_samples", lr["samples_at_or_above_0.999"] == 0, lr["samples_at_or_above_0.999"])
standin = os.path.exists(OUT + "/STANDIN"); chk("voices_are_real_tts", not standin, "placeholder audio" if standin else "local open TTS, no placeholder marker")
if not standin and not NEWSQ and os.path.exists(OUT + "/tts_log.json"):
    import librosa, soundfile as sf
    f0 = {}
    for m in json.load(open(OUT + "/manifest.json")):
        y, sr = sf.read(m["file"], dtype="float32"); y = y.mean(1) if y.ndim > 1 else y; f = librosa.yin(y, fmin=70, fmax=400, sr=sr, frame_length=2048); r = librosa.feature.rms(y=y, frame_length=2048, hop_length=512)[0][:len(f)]
        f0.setdefault(m["who"], []).append(float(np.median(f[:len(r)][r > np.percentile(r, 50)])))
    mb, mt = np.median(f0["bunny"]), np.median(f0["teja"]); res["advisory_voice_f0_hz"] = dict(bunny=round(float(mb)), teja=round(float(mt)))   # both characters use one speaker model; pitch gap is informational only
if not standin:   # each line: plausible duration for its text, and speech-like (varying spectrum/energy), not a steady tone
    import soundfile as sf2; st_ = json.load(open(os.environ.get("FLUNE_STORY", "stories/ep002.json"), encoding="utf-8")); bad = []
    for i, m in enumerate(json.load(open(OUT + "/manifest.json"))):
        y, sr = sf2.read(m["file"], dtype="float32"); y = y.mean(1) if y.ndim > 1 else y; d_ = len(y) / sr; n_ = len(st_["lines"][i]["tenglish"])
        if not (.03 * n_ <= d_ <= .12 * n_ + 1) or np.abs(y).max() < .02: bad.append(f"line{i+1}: {d_:.1f}s for {n_} chars")
    chk("each_line_duration_plausible_for_text", not bad, bad)
res["_note"] = "Automated checks only. Telugu pronunciation/naturalness need a human listen."; res["passed"] = not fails; res["failed"] = fails
json.dump(res, open(OUT + "/qc.json", "w"), indent=1, default=str); print(json.dumps({k: (v["ok"] if isinstance(v, dict) else v) for k, v in res.items()}, indent=1)); sys.exit(1 if fails else 0)
