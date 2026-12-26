"""Stage 2: voices -> clean dialogue, lip-sync data, SFX, music, ducked mix, loudness mastering. Free tools only (ffmpeg, numpy, scipy).
Usage: python audio_v2.py OUTDIR"""
import os, sys, json, re, subprocess, numpy as np, soundfile as sf
from scipy.signal import fftconvolve
SR, FPS = 48000, 30
OUT = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
rng = np.random.default_rng(11)
VOICE = {"bunny": dict(pitch=1.07, tempo=1.04), "teja": dict(pitch=0.80, tempo=0.98), "narrator": dict(pitch=1.0, tempo=1.0)}   # one open model, two characters via formant-preserving pitch
PROS = {"!": (1.04, 1.04, .22), "?": (1.03, 1.0, .25), "...": (1.0, .93, .40), ".": (1.0, 1.0, .20)}  # pitch x, tempo x, pause after (s)

def ff(*a):
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *a], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr[-800:])
def loud(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    tail = r[r.rfind("Summary:"):]
    g = lambda pat: float(re.search(pat, tail).group(1))
    return dict(I=g(r"I:\s+(-?[\d.]+) LUFS"), LRA=g(r"LRA:\s+(-?[\d.]+) LU"), TP=g(r"Peak:\s+(-?[\d.]+) dBFS"))
def rd(p): y, _ = sf.read(p, dtype="float32"); return y.mean(1) if y.ndim > 1 else y
def fade(x, n=240): x = x.copy(); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n); return x

# ---------- dialogue ----------
man = json.load(open(OUT + "/manifest.json")); T = os.path.join(OUT, "tmp"); os.makedirs(T, exist_ok=True)
lines = {}
SUPPLIED = any(m.get("supplied") for m in man)   # natural neural voices: never alter pitch or speed, no denoise
for m in man:
    v = VOICE[m["who"]]; pm, tm, pause = PROS[m["end"]]
    o = f"{T}/c{m['line']}_{m['chunk']}.wav"
    if m.get("supplied"):
        ff("-i", m["file"], "-af", "aresample=48000,silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.04,areverse,silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.08,areverse", "-ac", "1", o)
        lines.setdefault(m["line"], []).append((fade(rd(o)), 0.0, m["who"])); continue
    ff("-i", m["file"], "-af", f"aresample=48000,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.01,areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.03,areverse,rubberband=pitch={v['pitch']*pm:.4f}:tempo={v['tempo']*tm:.4f}:formant=preserved:pitchq=quality", "-ac", "1", o)
    lines.setdefault(m["line"], []).append((fade(rd(o)), pause, m["who"]))
CHAIN = ("highpass=f=75,afftdn=nr=9:nf=-48:tn=0,equalizer=f=220:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=2.5,"
         "deesser=i=0.35:m=0.5:f=0.5,acompressor=threshold=0.056:ratio=3:attack=6:release=120:makeup=2.5,alimiter=limit=0.89:attack=2:release=40")
if SUPPLIED: CHAIN = "highpass=f=70,acompressor=threshold=0.09:ratio=2:attack=10:release=160:makeup=1.4,alimiter=limit=0.89:attack=2:release=40"
L = []; report = {"lines": [], "voice_mode": "supplied natural voices (no pitch/speed change)" if SUPPLIED else "local open-source voice + DSP"}
for i in sorted(lines):
    parts = lines[i]; who = parts[0][2]; segs = []
    for k, (x, pause, _) in enumerate(parts):
        segs.append(x)
        if k < len(parts) - 1: segs.append(np.zeros(int(pause * SR), np.float32))
    raw = f"{T}/line{i}_raw.wav"; sf.write(raw, np.concatenate(segs), SR); pr = f"{T}/line{i}_pro.wav"
    ff("-i", raw, "-af", CHAIN, pr); a = loud(pr); gain = min(12, -18 - a["I"])
    y = rd(pr) * 10 ** (gain / 20); y = np.clip(y, -.89, .89)
    L.append(dict(who=who, y=y.astype(np.float32))); report["lines"].append(dict(line=i, who=who, secs=round(len(y) / SR, 2), lufs_before_gain=round(a["I"], 1), gain_db=round(gain, 1)))

# ---------- timeline ----------
LEAD, GAP, TAIL = .45, .30, 1.1
t = LEAD; start = []
for l in L: start.append(t); t += len(l["y"]) / SR + GAP
TOTAL = t - GAP + TAIL; NF = int(np.ceil(TOTAL * FPS)); N = int(TOTAL * SR)
dlg = np.zeros(N, np.float32)
for s, l in zip(start, L): a = int(s * SR); dlg[a:a + len(l["y"])] += l["y"][:N - a]

# ---------- lip-sync data from the final dialogue audio ----------
def visemes(y, s0):
    """Audio-driven mouth shapes. Approximation, not phoneme-accurate forced alignment."""
    w = 1600; n = int(len(y) / SR * FPS) + 1; sh = ["closed"] * n; op = np.zeros(n); em = np.zeros(n)
    rms = np.zeros(n); lo = np.zeros(n); hi = np.zeros(n)
    win = np.hanning(w)
    for f in range(n):
        c = int(f / FPS * SR); seg = y[max(0, c - w // 2):c + w // 2]
        if len(seg) < w: seg = np.pad(seg, (0, w - len(seg)))
        sp = np.abs(np.fft.rfft(seg * win)) ** 2; fr = np.fft.rfftfreq(w, 1 / SR)
        tot = sp[(fr > 80) & (fr < 8000)].sum() + 1e-12
        rms[f] = 10 * np.log10(np.mean(seg ** 2) + 1e-12); lo[f] = sp[(fr > 80) & (fr < 900)].sum() / tot; hi[f] = sp[(fr > 3000) & (fr < 8000)].sum() / tot
    ref = np.percentile(rms, 92); e = np.clip((rms - (ref - 26)) / 26, 0, 1)
    for f in range(n):
        if e[f] < .14: sh[f] = "closed"
        elif hi[f] > .30 and e[f] < .75: sh[f] = "ee"
        elif lo[f] > .62: sh[f] = "oo"
        else: sh[f] = "aa"
    # median filter on shapes, EMA on openness, 1-frame lead (animators lead the sound slightly)
    sh2 = sh[:]
    for f in range(1, n - 1):
        tri = sh[f - 1:f + 2]; sh2[f] = max(set(tri), key=tri.count)
    o = 0.0
    for f in range(n): o = e[f] * .65 + o * .35 if e[f] > o else e[f] * .45 + o * .55; op[f] = o
    em = np.convolve(e, np.ones(5) / 5, "same")
    idx = np.where(e >= .14)[0]; v0, v1 = (idx[0] / FPS, idx[-1] / FPS) if len(idx) else (0, len(y) / SR)
    return sh2, op, em, v0 + s0, v1 + s0
shape = ["closed"] * NF; openn = np.zeros(NF); emph = np.zeros(NF); spk = [-1] * NF; voiced = []
for i, (s, l) in enumerate(zip(start, L)):
    sh, op, em, v0, v1 = visemes(l["y"], s); voiced.append([round(v0, 3), round(v1, 3)]); f0 = int(round(s * FPS)) - 1
    for k in range(len(sh)):
        f = f0 + k
        if 0 <= f < NF: shape[f] = sh[k]; openn[f] = op[k]; emph[f] = em[k]; spk[f] = i

# ---------- word timings (approximate: character-weighted across the voiced span, each boundary snapped to the nearest energy dip) ----------
def word_times(y, s0, v0, v1, text):
    hop = int(.01 * SR); e = np.array([np.sqrt(np.mean(y[k:k + 2 * hop] ** 2) + 1e-12) for k in range(0, max(1, len(y) - 2 * hop), hop)]); ws = text.split(); wts = [len(w) + 1 for w in ws]; tot = sum(wts); acc = 0; b = [v0]
    for w_ in wts[:-1]:
        acc += w_; tgt = v0 + (v1 - v0) * acc / tot; k0 = int((tgt - s0 - .09) * 100); k1 = int((tgt - s0 + .09) * 100); k0 = max(0, k0); k1 = min(len(e), max(k0 + 1, k1))
        b.append(s0 + (k0 + int(np.argmin(e[k0:k1]))) / 100 if k1 > k0 else tgt)
    b.append(v1); b = [max(b[0], min(b[-1], x)) for x in b]; b = list(np.maximum.accumulate(b))
    return [[w, round(float(b[n]), 3), round(float(b[n + 1]), 3)] for n, w in enumerate(ws)]
WORDS = []
if os.environ.get("FLUNE_STORY"):
    _st = json.load(open(os.environ["FLUNE_STORY"], encoding="utf-8"))
    for i, (s_, l_) in enumerate(zip(start, L)): WORDS.append(word_times(l_["y"], s_, voiced[i][0], voiced[i][1], _st["lines"][i]["tenglish"]))
# sync self-check: best lag between mouth openness and the audio envelope (frames; expect about -1 = deliberate lead)
env = np.array([np.sqrt(np.mean(dlg[int(f / FPS * SR):int((f + 1) / FPS * SR)] ** 2) + 1e-12) for f in range(NF)]); env /= env.max()
best = max(range(-4, 5), key=lambda L_: np.corrcoef(np.roll(openn, -L_), env)[0, 1])
report["lipsync_lag_frames"] = int(best); report["lipsync_corr"] = round(float(np.corrcoef(np.roll(openn, -best), env)[0, 1]), 3)

# ---------- sound effects ----------
def pan(x, p): return np.stack([x * np.cos((p + 1) * np.pi / 4), x * np.sin((p + 1) * np.pi / 4)], 1)
def tt(d): return np.arange(int(d * SR)) / SR
def rev(x, wet=.25, d=.9):
    ir = rng.standard_normal(int(d * SR)) * np.exp(-tt(d) / (d / 4)); ir /= np.abs(ir).sum() ** .5 * 6
    y = fftconvolve(x, ir)[:len(x)]; return x + wet * y
def bp(x, lo, hi):
    from scipy.signal import butter, sosfilt; return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)
def whoosh(d=.45): x = tt(d); n = bp(rng.standard_normal(len(x)), 500, 5000) * np.sin(np.pi * x / d) ** 2 * .6; return n.astype(np.float32)
def pop(): x = tt(.12); return (np.sin(2 * np.pi * (900 * x - 4000 * x * x)) * np.exp(-x * 40) * .5).astype(np.float32)
def ding(f=1318): x = tt(1.2); y = sum(a * np.sin(2 * np.pi * f * m * x) * np.exp(-x * d) for m, a, d in ((1, 1, 4), (2.76, .35, 7), (5.4, .15, 11))); return rev((y * .22).astype(np.float32), .35)
def riser(d=.9): x = tt(d); n = bp(rng.standard_normal(len(x)), 800, 7000) * (x / d) ** 2; s = np.sin(2 * np.pi * (250 * x + 900 * x * x / d)) * (x / d) ** 2; return ((n * .5 + s * .25) * np.minimum(1, (d - x) * 30 + .0)).astype(np.float32)
def boom(): x = tt(1.1); y = np.sin(2 * np.pi * (95 * x - 60 * x * x)) * np.exp(-x * 3.2) + bp(rng.standard_normal(len(x)), 60, 900) * np.exp(-x * 9) * .6; return rev((y * .55).astype(np.float32), .3, 1.0)
def step(): x = tt(.09); return (np.sin(2 * np.pi * (120 * x - 500 * x * x)) * np.exp(-x * 38) * .35).astype(np.float32)
def sting():
    out = np.zeros(int(1.8 * SR), np.float32)
    for k, f in enumerate((784, 988, 1175, 1568)):
        d = ding(f) * .8; a = int(k * .09 * SR); n = min(len(d), len(out) - a); out[a:a + n] += d[:n]
    return out
sfx = np.zeros((N + 2 * SR, 2), np.float32)
def put(at, x, p=0.0, g=1.0):
    a = int(at * SR); y = pan(x * g, p); n = min(len(y), len(sfx) - a)
    if n > 0 and a >= 0: sfx[a:a + n] += y[:n]
STORY = json.load(open(os.environ["FLUNE_STORY"], encoding="utf-8")) if os.environ.get("FLUNE_STORY") else None
NEWS = STORY.get("news") if STORY else None
if NEWS:    # news Reel: one narrator, scene changes follow the narration, sound hits land on the spoken cue words
    sc_ = NEWS["scenes"]; shots = [0.0] + [max(.1, start[s_["from"]] - .12) for s_ in sc_[1:]]
    def cue_t(name): ln, wd = NEWS["cues"][name]; return next((w[1] for w in WORDS[ln] if wd.lower() in re.sub(r"[^\w]", "", w[0].lower())), start[ln])
    hits = [0.25] + [b + .02 for b in shots[1:]] + [cue_t(n) for n in NEWS.get("hit_cues", [])]
    EV = dict(shots=shots, sting=TOTAL - 1.8, hits=[round(h, 3) for h in hits])
    put(.25, boom(), 0, .8); put(0.0, riser(.25), 0, .5)
    for k, b in enumerate(shots[1:]): put(b - .2, whoosh(.3), -.5 if k % 2 == 0 else .5, .9); put(b + .02, boom(), 0, .55); put(b + .05, pop(), 0, .8)
    for n in NEWS.get("hit_cues", []): put(cue_t(n) - .5, riser(.5), 0, .5); put(cue_t(n), pop(), 0, 1.0); put(cue_t(n) + .05, ding(1568), 0, .5)
    put(EV["sting"] - .5, riser(.5), 0, .7); put(EV["sting"], sting(), 0, .9); put(EV["sting"], boom(), 0, .8)
elif STORY:   # story-driven cues (Episode 02+): cuts and events are placed relative to dialogue lines
    cuts = STORY.get("cuts", [0]); shots = [0.0] + [max(.1, start[c] - .12) for c in cuts if c > 0]
    EV = {k: start[li] + off for k, (li, off) in STORY["events"].items()}; EV["shots"] = shots; EV["sting"] = TOTAL - 1.25
    for k, b in enumerate(shots[1:]): put(b - .22, whoosh(), -.5 if k % 2 == 0 else .5, .9)
    for k in range(5): put(.45 + k * .34, step(), -.15, .5)                       # Teja walking in
    put(EV["phone_in"], whoosh(.35), .3, .8); put(EV["phone_in"] + .15, pop(), .3, .9)
    put(EV["hold"], ding(880), 0, .5); put(EV["circle"], riser(.7), .2, .6); put(EV["circle"] + .7, pop(), .2, .9)
    put(EV["wow"] - .85, riser(.9), 0, .8) if EV["wow"] > .9 else None; put(EV["wow"], boom(), 0, .9); put(EV["wow"] + .05, ding(1976), 0, .35)
    for j in range(3): put(EV["steps"] + j * .7, pop(), .3, .7); put(EV["steps"] + j * .7 + .08, ding(1318 + 220 * j), .3, .35)
    put(EV["tip"], pop(), 0, 1.0); put(EV["tip"] + .12, ding(1568), 0, .6)
    put(EV["sting"], sting(), 0, .7)
else:
    shots = [0.0] + [max(.1, s - .12) for s in start[1:]]
    EV = dict(shots=shots, kin_text=start[1] + .75, podcast_card=start[1] + 2.0, wow=start[2], sting=TOTAL - 1.25)
    for k, b in enumerate(shots[1:]): put(b - .22, whoosh(), -.5 if k % 2 == 0 else .5, .9)
    for k in range(5): put(.45 + k * .34, step(), -.15, .5)                       # Teja walking in
    put(EV["kin_text"], pop(), 0, 1.0); put(EV["kin_text"] + .12, ding(1568), .2, .7); put(EV["podcast_card"], pop(), .3, .8)
    put(EV["wow"] - .85, riser(.9), 0, .8); put(EV["wow"], boom(), 0, .9); put(EV["wow"] + .05, ding(1976), 0, .35)
    put(EV["sting"], sting(), 0, .7)

# ---------- music (original, synthesized) ----------
mus = np.zeros((N, 2), np.float32); beat = 60 / (118 if NEWS else 100)
def note(f, d, dec, h=.25): x = tt(d); return ((np.sin(2 * np.pi * f * x) + h * np.sin(4 * np.pi * f * x)) * np.exp(-x * dec) * np.minimum(1, x * 150)).astype(np.float32)
chords = [(220, 261.6, 329.6), (174.6, 220, 261.6), (261.6, 329.6, 392), (196, 246.9, 293.7)]
b = 0
while b * beat < TOTAL:
    at = b * beat; ch = chords[(b // 4) % 4]
    if b % 4 == 0:
        x = tt(beat * 4)
        for k, f in enumerate(ch):
            for dt, p in ((1.003, -.6), (.997, .6)):
                y = (np.sin(2 * np.pi * f * dt * x) + .3 * np.sin(4 * np.pi * f * dt * x)) * np.minimum(1, x * 3) * np.minimum(1, (beat * 4 - x) * 3) * .05
                a = int(at * SR); y2 = pan(y.astype(np.float32), p); n = min(len(y2), N - a); mus[a:a + n] += y2[:n]
    for off, idx in ((0, b % 3), (.5, (b + 2) % 3)):
        y = pan(note(ch[idx] * 2, .3, 11, .15) * (.22 if off == 0 else .14), .25 if off else -.25); a = int((at + off * beat) * SR); n = min(len(y), N - a)
        if n > 0: mus[a:a + n] += y[:n]
    y = pan(note(ch[0] / 2, beat * .9, 3) * .5, 0); a = int(at * SR); n = min(len(y), N - a); mus[a:a + n] += y[:n]
    if b % 2 == 0:
        x = tt(.18); k_ = (np.sin(2 * np.pi * (110 * x - 330 * x * x)) * np.exp(-x * 22) * .45).astype(np.float32); y = pan(k_, 0); a = int(at * SR); n = min(len(y), N - a); mus[a:a + n] += y[:n]
    x = tt(.05); h = (np.diff(rng.standard_normal(len(x) + 1)) * np.exp(-x * 90) * .05).astype(np.float32); y = pan(h, .3); a = int((at + beat / 2) * SR); n = min(len(y), N - a)
    if n > 0: mus[a:a + n] += y[:n]
    b += 1
mus[:int(.4 * SR)] *= np.linspace(0, 1, int(.4 * SR))[:, None]; mus[-SR:] *= np.linspace(1, 0, SR)[:, None]

# ---------- mix + mastering ----------
stems = dict(dialogue=np.stack([dlg, dlg], 1), music=mus, sfx=sfx[:N])
for k, v in stems.items(): sf.write(f"{OUT}/stem_{k}.wav", v, SR, subtype="FLOAT")
D, M, X = (f"{OUT}/stem_{k}.wav" for k in ("dialogue", "music", "sfx"))
DUCK = "[1:a]highpass=f=60,lowpass=f=11000,volume=1.0[m];[m][d2]sidechaincompress=threshold=0.015:ratio=12:attack=12:release=380:makeup=1[md]"
ff("-i", D, "-i", M, "-filter_complex", f"[0:a]anull[d2];{DUCK};[md]anull[o]", "-map", "[o]", f"{OUT}/stem_music_ducked.wav")
ff("-i", D, "-i", M, "-i", X, "-filter_complex", f"[0:a]asplit=2[d1][d2];{DUCK};[2:a]volume=0.8[sx];[d1][md][sx]amix=inputs=3:normalize=0:duration=longest,highpass=f=30,acompressor=threshold=0.25:ratio=1.8:attack=15:release=200:makeup=1,alimiter=limit=0.89:attack=3:release=60:level=0[o]", "-map", "[o]", "-t", f"{TOTAL:.3f}", f"{OUT}/pre.wav")
p1 = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f"{OUT}/pre.wav", "-af", "loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
J = json.loads(p1[p1.rfind("{"):p1.rfind("}") + 1])
ff("-i", f"{OUT}/pre.wav", "-af", f"loudnorm=I=-14:TP=-1.5:LRA=7:measured_I={J['input_i']}:measured_TP={J['input_tp']}:measured_LRA={J['input_lra']}:measured_thresh={J['input_thresh']}:offset={J['target_offset']}:linear=true,alimiter=limit=0.89:level=0", "-ar", "48000", f"{OUT}/master.wav")
report["master"] = loud(f"{OUT}/master.wav"); fm = sf.read(f"{OUT}/master.wav")[0]; report["samples_at_or_above_0.999"] = int((np.abs(fm) >= .999).sum())
report["stem_lufs"] = {k: loud(f"{OUT}/stem_{k}.wav")["I"] for k in ("dialogue",)}; report["stem_lufs"]["music_ducked"] = loud(f"{OUT}/stem_music_ducked.wav")["I"]
report["dialogue_minus_music_LU"] = round(report["stem_lufs"]["dialogue"] - report["stem_lufs"]["music_ducked"], 1)
report["total_seconds"] = round(TOTAL, 2)
json.dump(dict(fps=FPS, total=TOTAL, frames=NF, start=start, voiced=voiced, speaker=spk, shape=shape, open=[round(float(x), 3) for x in openn], emph=[round(float(x), 3) for x in emph], events=EV, who=[l["who"] for l in L], words=WORDS, loudness=report), open(f"{OUT}/timeline.json", "w"))
print(json.dumps(report, indent=1))
