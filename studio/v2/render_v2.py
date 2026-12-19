"""Stage 3: animated 1080x1920 render driven by timeline.json (lip-sync, gestures, camera, effects), then mux with the mastered audio.
Usage: python render_v2.py OUTDIR ICON.png FINAL.mp4"""
import cairo, json, math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from characters_v2 import draw, CAST, BRAND, rgb, ell, rr, fill, limb, path
from testlines import TEST
OUT, ICONP, FINAL = sys.argv[1], sys.argv[2], sys.argv[3]
TL = json.load(open(OUT + "/timeline.json")); W, H, FPS = 1080, 1920, 30; FLOOR = 1420
START, VOICED, SPK, SHAPE, OPEN, EMPH, EV, WHO = (TL[k] for k in ("start", "voiced", "speaker", "shape", "open", "emph", "events", "who"))
SHOTS = EV["shots"]; NF = TL["frames"]
sm = lambda p: (lambda q: q * q * (3 - 2 * q))(max(0, min(1, p)))
ease = lambda p: 1 - (1 - max(0, min(1, p))) ** 3
def pop(p): p = max(0, min(1, p)); return 1 + 2.7 * (p - 1) ** 3 + 1.7 * (p - 1) ** 2 if p > 0 else 0
def grad(c, a, b, y0, y1, x0=-400, x1=W + 400):
    g = cairo.LinearGradient(0, y0, 0, y1); g.add_color_stop_rgba(0, *rgb(a)); g.add_color_stop_rgba(1, *rgb(b)); c.set_source(g); c.rectangle(x0, y0, x1 - x0, y1 - y0); c.fill()
def glow(c, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *rgb(col, a)); g.add_color_stop_rgba(1, *rgb(col, 0)); c.set_source(g); c.arc(x, y, r, 0, 7); c.fill()
def font(c, s): c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(s)
def tw(c, s, size): font(c, size); return c.text_extents(s).x_advance
def text(c, s, x, y, size, col="#ffffff", outline=0, center=True, a=1):
    font(c, size); x -= c.text_extents(s).x_advance / 2 if center else 0; c.move_to(x, y)
    if outline: c.text_path(s); c.set_line_join(1); c.set_line_width(outline); c.set_source_rgba(.07, .04, .09, a); c.stroke_preserve(); c.set_source_rgba(*rgb(col, a)); c.fill()
    else: c.set_source_rgba(*rgb(col, a)); c.show_text(s)
def card(c, x, y, w, h, col, r=30, shadow=True, a=1):
    if shadow: rr(c, x + 8, y + 14, w, h, r); c.set_source_rgba(0, 0, 0, .3 * a); c.fill()
    rr(c, x, y, w, h, r); c.set_source_rgba(*rgb(col, a)); c.fill()
ICON = cairo.ImageSurface.create_from_png(ICONP)
def icon(c, x, y, r):
    c.save(); c.arc(x, y, r, 0, 7); c.clip(); s = 2 * r * 1.08 / 256; c.translate(x - 128 * s, y - 128 * s); c.scale(s, s); c.set_source_surface(ICON, 0, 0); c.paint(); c.restore()
def cam(c, z, fx, fy): c.translate(540, 960); c.scale(z, z); c.translate(-fx, -fy)

# ---------- dynamic background (parallax layer) ----------
def bg(c, T):
    tint = .5 + .5 * math.sin(T * .6)
    grad(c, "#3a6ea8", "#f0a56b", -200, FLOOR)
    glow(c, 780, 500, 900, "#8fd8ff" if tint > .5 else "#c9a6ff", .18)
    card(c, 90, 330, 360, 420, "#f2e6d0", 24)
    c.save(); rr(c, 108, 348, 324, 384, 14); c.clip(); grad(c, "#63c3ff", "#d8f3ff", 348, 732, 108, 432)
    ell(c, 340, 440, 46, 46, "#ffd23f", False)
    for k in range(3): x = 108 + ((k * 140 + T * 22) % 420) - 60; ell(c, x, 470 + k * 60, 70, 24, "#ffffff", False, .75); ell(c, x + 40, 462 + k * 60, 44, 20, "#ffffff", False, .75)
    for k, (bx, bw, bh) in enumerate([(108, 60, 130), (178, 44, 90), (226, 70, 160), (300, 50, 110), (356, 76, 140)]): c.rectangle(bx, 732 - bh, bw, bh); c.set_source_rgba(*rgb("#3c5a99", .85)); c.fill()
    c.restore(); c.rectangle(264, 348, 12, 384); c.rectangle(108, 534, 324, 12); c.set_source_rgba(*rgb("#f2e6d0")); c.fill()
    card(c, 650, 560, 350, 26, "#8a5236", 8)
    for n, (w, h, col) in enumerate([(40, 150, "#ff8a1f"), (34, 120, "#8fd8ff"), (46, 170, "#d93a2b"), (30, 135, "#ffc933"), (44, 155, "#46b57a")]): rr(c, 670 + n * 58, 560 - h, w, h, 6); fill(c, col, True, 5)
    card(c, 700, 330, 240, 150, "#ffc933", 14); icon(c, 820, 405, 66)
    grad(c, "#8b5a44", "#4a2d2a", FLOOR, H + 300)
    for n in range(-3, 10): c.move_to(n * 170, FLOOR); c.line_to(n * 170 - 260 + n * 30, H + 300); c.set_source_rgba(0, 0, 0, .18); c.set_line_width(5); c.stroke()
    c.rectangle(-400, FLOOR - 12, W + 800, 16); c.set_source_rgba(*rgb("#3a2233")); c.fill()
    a = .07 + .035 * math.sin(T * 1.7)                                       # light shafts from the window
    for k in range(3):
        x0 = 120 + k * 110; path(c, [(x0, 360), (x0 + 90, 360), (x0 + 520 + k * 60, FLOOR), (x0 + 250 + k * 60, FLOOR)]); c.set_source_rgba(1, .95, .75, a); c.fill()
    for n in range(9):                                                       # drifting bokeh
        x = (n * 211 + T * (14 + n * 3)) % 1500 - 200; y = 300 + (n * 137) % 900 + 30 * math.sin(T * .8 + n); ell(c, x, y, 40 + n % 4 * 22, 40 + n % 4 * 22, "#ffffff", False, .05 + .02 * math.sin(T + n))
def shot_at(T): return max(k for k in range(len(SHOTS)) if SHOTS[k] <= T)

# ---------- performance: camera, poses, expressions ----------
CAMS = [((1.00, 540, 1000), (1.12, 470, 990)), ((1.38, 770, 1000), (1.58, 800, 985)), ((1.80, 330, 940), (2.0, 330, 930)), ((1.22, 590, 1010), (1.04, 540, 1050))]
def camera_for(T):
    k = shot_at(T); t0 = SHOTS[k]; t1 = SHOTS[k + 1] if k + 1 < len(SHOTS) else TL["total"]; p = sm((T - t0) / (t1 - t0)); a, b = CAMS[k]
    z, fx, fy = (a[i] + (b[i] - a[i]) * p for i in range(3))
    if k == 2: z *= 1 + .16 * max(0, 1 - (T - t0) / .28) ** 2                 # zoom punch on the WOW cut
    return k, z, fx, fy
def pose(who, T, f, k, em):
    """Return mood, arms, point, tilt, look, bounce for each character at time T."""
    s = math.sin; line_of = {"bunny": [0, 2], "teja": [1, 3]}[who]; speaking = SPK[f] in line_of and SHAPE[f] != "closed"
    if who == "bunny":
        if k == 0:
            hands = T < VOICED[0][1] + .3
            return ("panic" if T < 2.0 else "sad"), (((2.45 + .1 * s(T * 13), 1.15), (2.45 + .1 * s(T * 13 + 1), 1.15)) if hands else ((.35, .2), (.35, .2))), None, .05 * s(T * 5) + .03 * em, ((1, 0) if T > 1.6 else (0, 0)), 0
        if k == 1: return "curious", ((.3, .2), (.3, .2)), None, .06, (1, 0), 0
        if k == 2:
            t = T - SHOTS[2]; return ("shock" if t < .9 else "happy"), (((2.6, .9), (2.6, .9)) if t < .9 else ((.4, .2), (2.3, .6 + .3 * s(T * 10)))), None, .04 * s(T * 9) + .03 * em, (1, 0), abs(s(T * 8)) * 10 * (t > .9)
        return "happy", ((.3, .2), (2.4, .7 + .25 * s(T * 9))), None, .03 * s(T * 4), (1, 0), abs(s(T * 7)) * 14
    if k == 0: return "happy", ((.4, .2), (.4, .2)), None, 0, (-1, 0), 0
    if k == 1:
        t = T - EV["kin_text"]; up = 0 <= t < 1.8
        return ("proud" if up else "happy"), ((.75 + .35 * em, .5), ((2.1 + .12 * s(T * 8), .7) if up else (.3, .2))), None, .03 * s(T * 3) + .03 * em, (-.3, 0), 0
    if k == 2: return "proud", ((.3, .2), (.3, .2)), None, .04 * s(T * 6), (-1, 0), 0
    last = T > TL["total"] - 1.6
    return ("wink" if last else "happy"), ((1.5, .05), (.3, .2)), -1, .02 * s(T * 4) + .03 * em, (-1, 0), 0
def draw_char(c, who, T, f, k, x, y, scale, walk=None):
    mood, arms, pt, tilt, look, bounce = pose(who, T, f, k, EMPH[f])
    mine = SPK[f] in ([0, 2] if who == "bunny" else [1, 3])
    vis = SHAPE[f] if mine else "closed"; op = OPEN[f] if mine else 0
    draw(c, who, x, y - bounce, scale, T, mood, op, arms, pt, look, tilt, walk, False, True, vis)

# ---------- overlays (screen space) ----------
def kinetic(c, T):
    t = T - EV["kin_text"]
    if not (0 <= t < 2.2): return
    out = 1 - sm((t - 1.8) / .4)
    for i, (w, col) in enumerate((("FREE", "#3ddc97"), ("AI", "#ffc933"), ("TOOL", "#ff8a1f"))):
        s = pop((t - i * .16) * 4.5) * (.6 + .4 * out)
        if s <= 0: continue
        x = 540 + (i - 1) * 270; c.save(); c.translate(x, 250); c.rotate(-.05 + .04 * i); c.scale(s, s); text(c, w, 0, 0, 104, col, 20, a=out); c.restore()
    c.set_source_rgba(*rgb("#ffc933", out)); c.set_line_width(12); c.set_line_cap(1); x1 = 150 + 780 * ease((t - .5) * 2.5); c.move_to(150, 300); c.line_to(x1, 300); c.stroke()
    for n in range(8):
        a = n * .785 + t; r = 120 * ease(t * 2); ell(c, 540 + math.cos(a) * (200 + r), 240 + math.sin(a) * (80 + r * .3), 7, 7, "#ffe14d", False, max(0, 1 - t) * .9)
def podcast_card(c, T):
    t = T - EV["podcast_card"]
    if not (0 <= t < 3.2): return
    s = pop(t * 3.2) * (1 - sm((t - 2.8) / .4))
    if s <= 0: return
    c.save(); c.translate(300, 1250); c.scale(s, s); card(c, -230, -110, 460, 220, "#101936", 36)
    card(c, -205, -80, 110, 150, "#f5f7ff", 14, False)
    for k in range(5): c.rectangle(-190, -60 + k * 26, 80 - (k % 2) * 20, 8); c.set_source_rgba(*rgb("#a8b0d8")); c.fill()
    text(c, "→", -40, 20, 70, "#ffc933")
    for n in range(10): h = 14 + 52 * abs(math.sin(T * 8 + n * .8)) * abs(math.sin(n * .4 + 1)); rr(c, 20 + n * 18, -h / 2 - 4, 11, h, 5); c.set_source_rgba(*rgb("#ffc933")); c.fill()
    text(c, "NOTES → PODCAST", 0, 100, 30, "#8fd8ff"); c.restore()
def wow(c, T):
    t = T - EV["wow"]
    if not (-.05 <= t < 1.4): return
    s = pop(max(0, t) * 5) * (1 - sm((t - 1.1) / .3))
    for n in range(20):
        a = n * math.pi / 10 + .15; r0 = 260 + 700 * ease(t * 3); c.move_to(540 + math.cos(a) * r0, 760 + math.sin(a) * r0 * 1.15); c.line_to(540 + math.cos(a) * (r0 + 380), 760 + math.sin(a) * (r0 + 380) * 1.15); c.set_source_rgba(*rgb("#ffc933", .7 * (1 - sm((t - .5) / .5)))); c.set_line_width(14); c.stroke()
    c.save(); c.translate(540, 250); c.rotate(-.04); c.scale(max(.01, s), max(.01, s)); text(c, "WOW!", 0, 0, 150, "#ffc933", 26); c.restore()
def logo_sting(c, T):
    t = T - EV["sting"]
    if t < 0: return
    s = pop(t * 3); c.save(); c.translate(540, 225); c.scale(s, s); ell(c, 0, 0, 140, 140, "#ffc933", False); icon(c, 0, 0, 132)
    ang = t * 5; c.save(); c.arc(0, 0, 132, 0, 7); c.clip(); path(c, [(-30 + math.cos(ang) * 400, -300), (30 + math.cos(ang) * 400, -300), (-80 + math.cos(ang) * 400, 300), (-140 + math.cos(ang) * 400, 300)]); c.set_source_rgba(1, 1, 1, .25); c.fill(); c.restore(); c.restore()
    text(c, "FLUNE DEALS", 540, 440, 78, "#ffffff", 14, a=min(1, t * 3))
def subtitles(c, T):
    i = max((k for k in range(len(START)) if START[k] - .05 <= T), default=None)
    if i is None or T > VOICED[i][1] + .4 + (0 if i < len(START) - 1 else .4): return
    words = TEST[i][2].split(); v0, v1 = VOICED[i]; wts = [len(w) + 1 for w in words]; tot = sum(wts); acc = 0; ts = []
    for wd in wts: ts.append(v0 + (v1 - v0) * acc / tot); acc += wd
    cur = max([n for n, x in enumerate(ts) if T >= x] or [-1]); y = 1545; who = WHO[i]
    nm = CAST[who]["name"]; w_ = tw(c, nm, 32); card(c, 540 - w_ / 2 - 26, y - 118, w_ + 52, 50, CAST[who]["top"], 25, False); text(c, nm, 540, y - 82, 32, "#ffffff")
    rows = [[]]
    for n, wd in enumerate(words):
        if rows[-1] and tw(c, " ".join(words[m] for m, _ in rows[-1]) + " " + wd, 62) > 940: rows.append([])
        rows[-1].append((n, wd))
    wmax = max(tw(c, " ".join(w for _, w in r), 62) for r in rows); card(c, 540 - wmax / 2 - 30, y - 62, wmax + 60, len(rows) * 80 + 14, "#140a22", 34, False, .55)
    for row in rows:
        x = 540 - tw(c, " ".join(w for _, w in row), 62) / 2
        for n, wd in row:
            a = 1 if n <= cur else .55; col = "#ffc933" if n == cur else "#ffffff"; sc = 1 + .08 * max(0, 1 - (T - ts[n]) * 8) if n == cur else 1
            c.save(); wx = tw(c, wd, 62); c.translate(x + wx / 2, y); c.scale(sc, sc); text(c, wd, 0, 0, 62, col, 14, a=a); c.restore(); x += tw(c, wd + " ", 62)
        y += 80
def sparkles(c, T):
    for n in range(16):
        x = (n * 173 + T * (30 + n % 4 * 12)) % 1200 - 60; y = (n * 311 - T * (50 + n % 3 * 20)) % 2000 - 40; r = 4 + n % 3 * 3
        c.save(); c.translate(x, y); c.rotate(T + n); path(c, [(-r * 2, 0), (0, -r), (r * 2, 0), (0, r)]); c.set_source_rgba(*rgb([BRAND["orange"], BRAND["yellow"], BRAND["ice"]][n % 3], .5)); c.fill(); c.restore()

# ---------- frame ----------
def frame(c, f):
    T = f / FPS; k, z, fx, fy = camera_for(T); fi = min(f, NF - 1)
    c.save(); zb = 1 + (z - 1) * .55; cam(c, zb, 540 + (fx - 540) * .55, 960 + (fy - 960) * .45); bg(c, T); c.restore()
    c.save(); cam(c, z, fx, fy)
    for who, x, y, sc in (("bunny", 330, 1450, .86), ("teja", 790, 1450, .9)):
        walk = None
        if who == "teja" and k == 0:
            q = ease((T - .1) / 1.5); x = 1500 - 710 * q; walk = T * 11 if q < .98 else None
        glow(c, x, y - 500 * sc, 420, "#ffd98a", .13)
        draw_char(c, who, T, fi, k, x, y, sc, walk)
    c.restore(); sparkles(c, T)
    g = cairo.RadialGradient(540, 940, 560, 540, 960, 1300); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .45); c.set_source(g); c.paint()
    kinetic(c, T); podcast_card(c, T); wow(c, T); logo_sting(c, T); subtitles(c, T)
    if T < TL["total"] - 1.4: icon(c, 95, 110, 52); text(c, "FLUNE DEALS", 165, 124, 32, "#ffffff", 8, False)
    for b in SHOTS[1:]:                                                      # phoenix-coloured wipe
        d = (T - b) / .2
        if -1 < d < 1:
            for n, col in enumerate((BRAND["red"], BRAND["orange"], BRAND["yellow"])):
                x = d * 1900 + n * 110 - 200; path(c, [(x, 0), (x + 1000, 0), (x + 750, H), (x - 250, H)]); c.set_source_rgba(*rgb(col)); c.fill()
def main():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    vf = "eq=contrast=1.06:saturation=1.12:brightness=0.01,unsharp=5:5:0.5:5:5:0.0,format=yuv420p"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", OUT + "/master.wav", "-vf", vf,
                           "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high", "-level", "4.2", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{TL['total']:.3f}", "-movflags", "+faststart", FINAL], stdin=subprocess.PIPE)
    for f in range(int(TL["total"] * FPS)):
        c = cairo.Context(surf); frame(c, f); surf.flush(); ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close(); assert ff.wait() == 0
if __name__ == "__main__": main()
