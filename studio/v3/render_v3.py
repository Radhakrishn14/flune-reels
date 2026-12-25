"""Stage 3: animated 1080x1920 render driven by timeline.json (lip-sync, gestures, camera, effects), then mux with the mastered audio.
Episode 02+ renderer: story-driven. Usage: FLUNE_STORY=story.json python render_v3.py OUTDIR ICON.png FINAL.mp4"""
import cairo, json, math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "v2"))
from characters_v2 import draw, CAST, BRAND, rgb, ell, rr, fill, limb, path
STORY = json.load(open(os.environ["FLUNE_STORY"], encoding="utf-8")); TEST = [(l["speaker"], l["telugu"], l["tenglish"]) for l in STORY["lines"]]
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

# ---------- performance: camera, poses, expressions (story-driven) ----------
CAMS = [((1.00, 540, 1000), (1.10, 500, 990)), ((1.00, 540, 1010), (1.10, 540, 1000)), ((1.05, 330, 995), (1.12, 330, 990)), ((1.08, 700, 1005), (1.14, 740, 1000)), ((1.20, 590, 1010), (1.04, 540, 1050))]
def camera_for(T):
    k = shot_at(T); t0 = SHOTS[k]; t1 = SHOTS[k + 1] if k + 1 < len(SHOTS) else TL["total"]; p = sm((T - t0) / (t1 - t0)); a, b = CAMS[min(k, len(CAMS) - 1)]
    z, fx, fy = (a[i] + (b[i] - a[i]) * p for i in range(3))
    if abs(T - EV["wow"]) < .3 and T >= EV["wow"]: z *= 1 + .07 * max(0, 1 - (T - EV["wow"]) / .28) ** 2   # zoom punch on the WOW cut
    return k, z, fx, fy
def arms_for(name, T, em):
    s = math.sin
    return {"rest": ((.3, .2), (.3, .2)), "head": ((2.45 + .1 * s(T * 13), 1.15), (2.45 + .1 * s(T * 13 + 1), 1.15)), "explain": ((.75 + .35 * em, .5), (2.1 + .12 * s(T * 8), .7)),
            "hold": ((2.0, .8 + .1 * s(T * 3)), (.35, .2)), "cheer": ((.4, .2), (2.3, .6 + .3 * s(T * 10))), "wow": ((2.6, .9), (2.6, .9)), "present": ((1.5, .05), (.3, .2))}[name]
def pose(who, T, f, k, em):
    s = math.sin; cur = max([i for i in range(len(START)) if START[i] - .05 <= T] or [0]); cfg = STORY["lines"][cur][who]; mood, arms = cfg["mood"], cfg["arms"]
    t = T - START[cur]
    if mood == "shock" and t > .9: mood, arms = "happy", "cheer"
    if mood == "panic" and t > VOICED[cur][1] - START[cur] + .3: arms = "rest"
    speaking = WHO[cur] == who
    tilt = (.04 * s(T * 6) + .03 * em) if speaking else .02 * s(T * 3)
    look = (1, 0) if who == "bunny" else (-1, 0)
    bounce = abs(s(T * 8)) * 12 if (mood == "happy" and arms == "cheer") else 0
    pt = -1 if arms == "present" else None
    if who == "teja" and cur == len(START) - 1 and T > TL["total"] - 1.6: mood = "wink"
    return mood, arms_for(arms, T, em if speaking else 0), pt, tilt, look, bounce
def draw_char(c, who, T, f, k, x, y, scale, walk=None):
    mood, arms, pt, tilt, look, bounce = pose(who, T, f, k, EMPH[f])
    mine = SPK[f] >= 0 and WHO[SPK[f]] == who
    vis = SHAPE[f] if mine else "closed"; op = OPEN[f] if mine else 0
    draw(c, who, x, y - bounce, scale, T, mood, op, arms, pt, look, tilt, walk, False, True, vis)

# ---------- phone prop: the Circle to Search demo (generic illustration, not a real app screenshot) ----------
PX, PY, PW, PH = 540, 85, 400, 540
PH_DEF = dict(header="Maths  -  Homework", intro="Solve for x:", main="2x + 6 = 14", sub="", pill="Circle to Search", result_title="Step-by-step", steps=["2x = 14 - 6", "2x = 8", "x = 4"], stamp="TRY FIRST, THEN CHECK")
PHN = dict(PH_DEF, **STORY.get("phone", {}))
def fit(c, t, size, maxw):
    while size > 22 and tw(c, t, size) > maxw: size -= 2
    return size
def phone(c, T):
    t = T - EV["phone_in"]
    if t < 0 or T > TL["total"] - 1.4: return
    s = pop(t * 3.2); c.save(); c.translate(PX, PY + PH / 2); c.scale(s, s); c.translate(0, -PH / 2)
    card(c, -PW / 2, 0, PW, PH, "#0d1224", 44); sx, sy, sw, sh = -PW / 2 + 16, 18, PW - 32, PH - 36
    c.save(); rr(c, sx, sy, sw, sh, 30); c.clip(); grad(c, "#f7f3e8", "#efe6d2", sy, sy + sh, sx, sx + sw)
    text(c, PHN["header"], 0, sy + 52, 26, "#6b5b4a")
    for k in range(3): c.rectangle(sx + 26, sy + 80 + k * 18, sw - 52 - k * 60, 6); c.set_source_rgba(.6, .55, .48, .35); c.fill()
    text(c, PHN["intro"], 0, sy + 190, 32, "#2b2433"); text(c, PHN["main"], 0, sy + 250, fit(c, PHN["main"], 54, 330), "#1b1530")
    if PHN["sub"]: text(c, PHN["sub"], 0, sy + 292, fit(c, PHN["sub"], 28, 330), "#6b5b4a")
    for k in range(4): c.rectangle(sx + 26, sy + 300 + k * 18, sw - 52 - (k % 2) * 90, 6); c.set_source_rgba(.6, .55, .48, .3); c.fill()
    th = T - EV["hold"]; tc = T - EV["circle"]; tr = T - EV["wow"] - .15
    if th >= 0 and tr < .2:                                                    # press-and-hold glow along the bottom edge + search pill
        a = min(1, th * 3) * (.7 + .3 * math.sin(T * 6)); g = cairo.LinearGradient(0, sy + sh - 150, 0, sy + sh); g.add_color_stop_rgba(0, *rgb("#4285f4", 0)); g.add_color_stop_rgba(.5, *rgb("#a259ff", .5 * a)); g.add_color_stop_rgba(1, *rgb("#ff5e8a", .8 * a))
        c.set_source(g); c.rectangle(sx, sy + sh - 150, sw, 150); c.fill()
        card(c, sx + 40, sy + sh - 72, sw - 80, 48, "#ffffff", 24, False, min(1, th * 3)); text(c, PHN["pill"], 0, sy + sh - 38, 24, "#4a3f66", a=min(1, th * 3))
    if tc >= 0:                                                                 # finger draws a circle around the equation
        p = ease(tc / .9); ang = p * 2 * math.pi; cx, cy, rx, ry = 0, sy + 238, 160, 50
        c.set_line_width(9); c.set_line_cap(1); c.set_source_rgba(*rgb("#ff5e8a", min(1, 1.2 - max(0, tr))))
        c.new_path()
        for a_ in [i * .05 for i in range(int(ang / .05) + 1)]: c.line_to(cx + rx * math.sin(a_), cy - ry * math.cos(a_))
        c.stroke()
        if p < 1: ell(c, cx + rx * math.sin(ang), cy - ry * math.cos(ang), 16, 16, "#ffffff", False, .85)
    if tr >= 0:                                                                 # result sheet slides up with the steps
        q = ease(tr / .5); top = sy + sh - (sh * .54) * q; card(c, sx, top, sw, sh, "#ffffff", 30, False)
        c.rectangle(-30, top + 12, 60, 6); c.set_source_rgba(.75, .75, .8, 1); c.fill(); text(c, PHN["result_title"], 0, top + 58, 28, "#1b1530")
        for j, ln in enumerate(PHN["steps"]):
            u = pop((T - EV["steps"] - j * .7) * 4)
            if u > 0: c.save(); c.translate(0, top + 118 + j * 62); c.scale(u, u); text(c, ln, 0, 0, fit(c, ln, 40 if j < len(PHN["steps"]) - 1 else 46, 340), "#1b1530" if j < len(PHN["steps"]) - 1 else "#1f9d63"); c.restore()
    c.restore()
    tt_ = T - EV["tip"]
    if tt_ >= 0:                                                                # final tip stamp
        c.save(); c.translate(70, -30); c.rotate(-.04); u = pop(tt_ * 4); c.scale(u, u); w_ = tw(c, PHN["stamp"], 34) + 50; card(c, -w_ / 2, -34, w_, 68, "#3ddc97", 34, True); text(c, PHN["stamp"], 0, 12, 34, "#0b2a1c"); c.restore()
    c.restore()

# ---------- news panel: original animated explainer (never a fake screenshot, headline or document) ----------
NEWS = STORY.get("news")
NX, NY, NW, NH = 50, 150, 980, 560
def wrap(c, s_, size, maxw):
    rows = [""]
    for w_ in s_.split():
        if rows[-1] and tw(c, rows[-1] + " " + w_, size) > maxw: rows.append(w_)
        else: rows[-1] = (rows[-1] + " " + w_).strip()
    return rows
def chip(c, label, x, y, col, fg="#ffffff", size=30):
    w_ = tw(c, label, size) + 44; card(c, x, y, w_, 54, col, 27, False); text(c, label, x + w_ / 2, y + 38, size, fg); return w_
def tick(c, x, y, ok, col):
    c.set_line_width(14); c.set_line_cap(1); c.set_source_rgba(*rgb(col))
    if ok: c.move_to(x - 26, y); c.line_to(x - 6, y + 22); c.line_to(x + 30, y - 24)
    else: c.move_to(x - 24, y - 24); c.line_to(x + 24, y + 24); c.move_to(x + 24, y - 24); c.line_to(x - 24, y + 24)
    c.stroke()
def phone_icon(c, x, y, w_, h_, sim=None, col="#1b1530"):
    card(c, x - w_ / 2, y - h_ / 2, w_, h_, col, 26, True); rr(c, x - w_ / 2 + 10, y - h_ / 2 + 14, w_ - 20, h_ - 28, 16); fill(c, "#2a3358", False)
    if sim is not None:
        sx_, sy_ = x - 30, y - 34; path(c, [(sx_, sy_), (sx_ + 44, sy_), (sx_ + 60, sy_ + 18), (sx_ + 60, sy_ + 70), (sx_, sy_ + 70)]); c.set_source_rgba(*rgb("#ffc933" if sim else "#5a6180", 1 if sim else .6)); c.fill()
        c.rectangle(sx_ + 14, sy_ + 28, 32, 24); c.set_source_rgba(*rgb("#b98a00" if sim else "#444a66")); c.fill()
def news_panel(c, T):
    if T > TL["total"] - 1.4 or T < START[0]: return
    sc = NEWS["scenes"]; idx = max([i for i, s_ in enumerate(sc) if START[s_["from"]] - .05 <= T] or [0]); s_ = sc[idx]; t = T - START[s_["from"]]; k = s_["kind"]
    u = pop(t * 3.4) if idx else pop((T - START[0]) * 3.4); c.save(); c.translate(NX + NW / 2, NY + NH / 2); c.scale(max(u, .001), max(u, .001)); c.translate(-NW / 2, -NH / 2)
    card(c, 0, 0, NW, NH, "#fff8ea", 46); c.save(); rr(c, 0, 0, NW, NH, 46); c.clip()
    c.rectangle(0, 0, NW, 16); c.set_source_rgba(*rgb(s_.get("accent", "#ff8a1f"))); c.fill(); c.restore()
    chip(c, s_["chip"], 34, 36, s_.get("accent", "#ff8a1f")); lab = "Animated illustration"; text(c, lab, NW - 34 - tw(c, lab, 24), 72, 24, "#8a7a66", center=False)
    if k in ("claim", "official"):
        y = 112
        if s_.get("src"): text(c, s_["src"], NW / 2, y + 40, fit(c, s_["src"], 32, NW - 80), "#6b5b4a"); y += 62
        bs = fit(c, max(s_["big"].split("|"), key=len), 118 if k == "official" else 104, NW - 90)
        for ln in s_["big"].split("|"): text(c, ln, NW / 2, y + bs * .95, bs, "#1b1530"); y += int(bs * 1.08)
        for j, ln in enumerate(s_.get("body", [])):
            v = pop((t - .5 - j * .55) * 3.4)
            if v > 0:
                c.save(); c.translate(NW / 2, y + 52 + j * 82); c.scale(max(v, .001), max(v, .001)); card(c, -NW / 2 + 40, -34, NW - 80, 64, "#ffffff", 22, False); text(c, ln, 0, 10, fit(c, ln, 38, NW - 130), "#1b1530"); c.restore()
    elif k == "check":
        phone_icon(c, 215, 290, 170, 290, sim=(T * 1.2 % 4) < 2); text(c, "App checks", 215, 462, 32, "#1b1530"); text(c, "automatically", 215, 500, 32, "#1b1530")
        c.set_line_width(9); c.set_source_rgba(*rgb("#6b5b4a")); c.move_to(325, 290); c.line_to(400, 290); c.stroke(); path(c, [(398, 266), (436, 290), (398, 314)]); c.fill()
        text(c, s_["q"][0], 700, 150, 36, "#1b1530"); text(c, s_["q"][1], 700, 196, 36, "#1b1530")
        for j, (lab_, ok, col) in enumerate(s_["answers"]):
            v = pop((t - .8 - j * .8) * 3.4)
            if v > 0: c.save(); c.translate(700, 290 + j * 110); c.scale(max(v, .001), max(v, .001)); card(c, -230, -45, 460, 90, "#ffffff", 28, False); tick(c, -185, 0, ok, col); text(c, lab_, 35, 13, 34, col); c.restore()
    elif k == "steps":
        for j, (num, lab_, col) in enumerate(s_["rows"]):
            v = pop((t - .25 - j * .9) * 3.4)
            if v > 0:
                c.save(); c.translate(NW / 2, 170 + j * 108); c.scale(max(v, .001), max(v, .001)); card(c, -NW / 2 + 40, -46, NW - 80, 92, "#ffffff", 28, True); ell(c, -NW / 2 + 106, 0, 33, 33, col, False); text(c, str(num), -NW / 2 + 106, 15, 42, "#ffffff"); text(c, lab_, 50, 14, fit(c, lab_, 44, NW - 300), "#1b1530"); c.restore()
        v = pop((t - 3.2) * 3.4)
        if v > 0: c.save(); c.translate(NW / 2, 500); c.scale(max(v, .001), max(v, .001)); text(c, s_["note"], 0, 0, fit(c, s_["note"], 30, NW - 80), "#6b5b4a"); c.restore()
    elif k == "link":
        phone_icon(c, 230, 290, 160, 270, sim=True); c.save(); c.translate(700, 285); card(c, -200, -125, 400, 235, "#1b1530", 20, True); rr(c, -184, -110, 368, 205, 10); fill(c, "#2a3358", False); card(c, -260, 108, 520, 22, "#8a8fa8", 10, False); c.restore()
        c.set_line_width(8); c.set_line_cap(1); c.set_source_rgba(*rgb("#3ddc97")); c.set_dash([18, 14], (-T * 40) % 32); c.move_to(320, 300); c.line_to(480, 290); c.stroke(); c.set_dash([])
        text(c, "Phone with SIM", 230, 455, 32, "#1b1530"); text(c, "Laptop: no SIM needed", 700, 455, 32, "#1b1530")
    if s_.get("foot") and t > .6: text(c, s_["foot"], NW / 2, NH - 26, fit(c, s_["foot"], 28, NW - 80), "#6b5b4a", a=min(1, (t - .6) * 3))
    c.restore()
    c.save(); c.translate(NX, NY + NH + 14); card(c, 0, 0, NW, 58, "#140a22", 29, False, .8); sb = NEWS["source_bar"]; text(c, sb, NW / 2, 40, fit(c, sb, 29, NW - 60), "#ffffff"); c.restore()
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
    def layout(fs):
        rr_ = [[]]
        for n, wd in enumerate(words):
            if rr_[-1] and tw(c, " ".join(words[m] for m, _ in rr_[-1]) + " " + wd, fs) > 940: rr_.append([])
            rr_[-1].append((n, wd))
        return rr_
    FS = 62; rows = layout(FS)
    while len(rows) > 4 and FS > 42: FS -= 4; rows = layout(FS)     # long lines get a smaller font instead of running off the screen
    LH = int(FS * 1.29)
    wmax = max(tw(c, " ".join(w for _, w in r), FS) for r in rows); card(c, 540 - wmax / 2 - 30, y - 62, wmax + 60, len(rows) * LH + 14, "#140a22", 34, False, .55)
    for row in rows:
        x = 540 - tw(c, " ".join(w for _, w in row), FS) / 2
        for n, wd in row:
            a = 1 if n <= cur else .55; col = "#ffc933" if n == cur else "#ffffff"; sc = 1 + .08 * max(0, 1 - (T - ts[n]) * 8) if n == cur else 1
            c.save(); wx = tw(c, wd, FS); c.translate(x + wx / 2, y); c.scale(sc, sc); text(c, wd, 0, 0, FS, col, 14, a=a); c.restore(); x += tw(c, wd + " ", FS)
        y += LH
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
        if who == "teja" and T < 1.9:
            q = ease((T - .1) / 1.5); x = 1500 - 710 * q; walk = T * 11 if q < .98 else None
        glow(c, x, y - 500 * sc, 420, "#ffd98a", .13)
        draw_char(c, who, T, fi, k, x, y, sc, walk)
    c.restore(); sparkles(c, T)
    g = cairo.RadialGradient(540, 940, 560, 540, 960, 1300); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .45); c.set_source(g); c.paint()
    (news_panel if NEWS else phone)(c, T); wow(c, T); logo_sting(c, T); subtitles(c, T)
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
