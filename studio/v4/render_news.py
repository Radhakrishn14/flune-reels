"""FLUNE DEALS news Reel renderer (v4): ONE narrator voice, NO characters. Full-screen original motion graphics + kinetic captions.
Everything on screen is an original animation (never a fake screenshot, headline, document or footage); scenes are labelled "Animated illustration".
Usage: FLUNE_STORY=story.json python render_news.py OUTDIR ICON.png FINAL.mp4"""
import cairo, json, math, os, subprocess, sys, re
STORY = json.load(open(os.environ["FLUNE_STORY"], encoding="utf-8")); NEWS = STORY["news"]
OUT, ICONP, FINAL = sys.argv[1], sys.argv[2], sys.argv[3]
TL = json.load(open(OUT + "/timeline.json")); W, H, FPS = 1080, 1920, 30
START, VOICED, WORDS, EVN = TL["start"], TL["voiced"], TL["words"], TL["events"]; TOTAL = TL["total"]; NL = len(START)
PAL = dict(navy="#070b24", navy2="#121a4d", orange="#ff8a1f", yellow="#ffc933", red="#ff4d4d", pink="#ff5e8a", ice="#8fd8ff", green="#3ddc97", white="#ffffff", ink="#1b1530")
def rgb(h, a=1): h = h.lstrip("#"); return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)
sm = lambda p: (lambda q: q * q * (3 - 2 * q))(max(0, min(1, p)))
ease = lambda p: 1 - (1 - max(0, min(1, p))) ** 3
def pop(p): p = max(0, min(1, p)); return 1 + 2.7 * (p - 1) ** 3 + 1.7 * (p - 1) ** 2 if p > 0 else 0
def S(c, v): v = max(v, .001); c.scale(v, v)
def font(c, s): c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(s)
def tw(c, s, size): font(c, size); return c.text_extents(s).x_advance
def fit(c, t, size, maxw):
    while size > 20 and tw(c, t, size) > maxw: size -= 2
    return size
def txt(c, s, x, y, size, col="#ffffff", out=0, a=1, center=True):
    font(c, size); x -= c.text_extents(s).x_advance / 2 if center else 0; c.move_to(x, y)
    if out: c.text_path(s); c.set_line_join(1); c.set_line_width(out); c.set_source_rgba(.03, .02, .08, a); c.stroke_preserve(); c.set_source_rgba(*rgb(col, a)); c.fill()
    else: c.set_source_rgba(*rgb(col, a)); c.show_text(s)
def rr(c, x, y, w, h, r):
    c.new_sub_path()
    for cx, cy, a in ((x + w - r, y + r, -math.pi / 2), (x + w - r, y + h - r, 0), (x + r, y + h - r, math.pi / 2), (x + r, y + r, math.pi)): c.arc(cx, cy, r, a, a + math.pi / 2)
    c.close_path()
def card(c, x, y, w, h, col, r=30, a=1, shadow=True):
    if shadow: rr(c, x + 6, y + 12, w, h, r); c.set_source_rgba(0, 0, 0, .35 * a); c.fill()
    rr(c, x, y, w, h, r); c.set_source_rgba(*rgb(col, a)); c.fill()
def glow(c, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *rgb(col, a)); g.add_color_stop_rgba(1, *rgb(col, 0)); c.set_source(g); c.arc(x, y, r, 0, 7); c.fill()
def poly(c, pts, col, a=1):
    c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path(); c.set_source_rgba(*rgb(col, a)); c.fill()
ICON = cairo.ImageSurface.create_from_png(ICONP)
def icon(c, x, y, r):
    c.save(); c.arc(x, y, r, 0, 7); c.clip(); s = 2 * r * 1.08 / 256; c.translate(x - 128 * s, y - 128 * s); c.scale(s, s); c.set_source_surface(ICON, 0, 0); c.paint(); c.restore()

# ---------- timing helpers: scenes follow the narration; cues fire on the spoken word ----------
SC = NEWS["scenes"]
SC_START = [max(0, START[s["from"]] - .12) if i else 0 for i, s in enumerate(SC)]
def scene_idx(T): return max(i for i in range(len(SC)) if SC_START[i] <= T)
def word_t(line, word, default=None):
    for w, t0, t1 in WORDS[line]:
        if word.lower() in re.sub(r"[^\w]", "", w.lower()) or re.sub(r"[^\w]", "", w.lower()) == word.lower(): return t0
    return START[line] if default is None else default
def cue(name):
    line, word = NEWS["cues"][name]; return word_t(line, word)

# ---------- background: animated, tinted per scene ----------
def background(c, T, acc, sc_t):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgba(0, *rgb(PAL["navy"])); g.add_color_stop_rgba(1, *rgb(PAL["navy2"])); c.set_source(g); c.paint()
    glow(c, 540 + 300 * math.sin(T * .6), 520 + 160 * math.cos(T * .5), 760, acc, .20); glow(c, 540 - 320 * math.sin(T * .45), 1350 + 120 * math.cos(T * .7), 820, PAL["orange"], .12)
    c.save(); c.set_source_rgba(*rgb(acc, .10)); c.set_line_width(2)                                              # perspective grid floor sliding toward the viewer
    hz = 1180
    for k in range(-14, 15): c.move_to(540 + k * 60, hz); c.line_to(540 + k * 330, H + 60)
    for k in range(10):
        y = hz + ((k + (T * .6) % 1) ** 2.1) * 9.5; c.move_to(0, y); c.line_to(W, y)
    c.stroke(); c.restore()
    for n in range(34):                                                                                        # rising particles
        x = (n * 197 + 40 * math.sin(T * .8 + n)) % W; y = (H + 80 - ((T * (60 + n % 5 * 22) + n * 331) % (H + 160))); r = 3 + n % 4 * 2
        c.arc(x, y, r, 0, 7); c.set_source_rgba(*rgb([acc, PAL["yellow"], PAL["ice"]][n % 3], .35)); c.fill()
    for n in range(3):                                                                                         # slow light sweeps
        x0 = ((T * 160 + n * 420) % 1700) - 300; poly(c, [(x0, 0), (x0 + 110, 0), (x0 - 160, H), (x0 - 270, H)], "#ffffff", .035)

# ---------- stage scenes (all original motion graphics) ----------
def tag(c, s, x, y, col, size=40, rot=0, k=1, a=1):
    c.save(); c.translate(x, y); c.rotate(rot); S(c, k); w = tw(c, s, size) + 60; card(c, -w / 2, -size * .95, w, size * 1.6, col, 18, a, False); txt(c, s, 0, 0, size, "#ffffff", a=a); c.restore()
def stamp(c, s, x, y, col, t, size=70, rot=-.09):
    if t < 0: return
    k = 3 - 2 * ease(t * 5); a = min(1, t * 8); c.save(); c.translate(x, y); c.rotate(rot); S(c, k)
    w = tw(c, s, size) + 70; rr(c, -w / 2, -size * .95, w, size * 1.6, 14); c.set_source_rgba(*rgb(col, .18 * a)); c.fill_preserve(); c.set_line_width(9); c.set_source_rgba(*rgb(col, a)); c.stroke(); txt(c, s, 0, 0, size, col, a=a); c.restore()
def phone(c, x, y, w, h, T, sim=None, scan=None):
    card(c, x - w / 2, y - h / 2, w, h, "#0c1030", 44, 1, True); rr(c, x - w / 2 + 14, y - h / 2 + 18, w - 28, h - 36, 30); g = cairo.LinearGradient(0, y - h / 2, 0, y + h / 2); g.add_color_stop_rgba(0, *rgb("#25327a")); g.add_color_stop_rgba(1, *rgb("#101645")); c.set_source(g); c.fill()
    ell_(c, x, y - h * .12, 64, "#25d366", .95); txt(c, "chat", x, y - h * .12 + 14, 40, "#ffffff")                              # generic chat bubble badge, not an app logo
    if sim is not None:
        sx, sy = x - 34, y + h * .16; poly(c, [(sx, sy), (sx + 50, sy), (sx + 68, sy + 20), (sx + 68, sy + 80), (sx, sy + 80)], PAL["yellow"] if sim else "#59608a", 1 if sim else .55)
        c.rectangle(sx + 16, sy + 32, 36, 28); c.set_source_rgba(*rgb("#b98a00" if sim else "#3e4468")); c.fill()
    if scan is not None:
        yy = y - h / 2 + 40 + (h - 80) * scan; c.save(); rr(c, x - w / 2 + 14, y - h / 2 + 18, w - 28, h - 36, 30); c.clip(); glow(c, x, yy, 140, PAL["ice"], .55); c.set_source_rgba(*rgb(PAL["ice"], .95)); c.rectangle(x - w / 2, yy - 3, w, 6); c.fill(); c.restore()
def ell_(c, x, y, r, col, a=1): c.arc(x, y, r, 0, 7); c.set_source_rgba(*rgb(col, a)); c.fill()
def tick(c, x, y, ok, col, k=1):
    c.save(); c.translate(x, y); S(c, k); c.set_line_width(22); c.set_line_cap(1); c.set_source_rgba(*rgb(col))
    if ok: c.move_to(-34, 0); c.line_to(-10, 28); c.line_to(40, -34)
    else: c.move_to(-30, -30); c.line_to(30, 30); c.move_to(30, -30); c.line_to(-30, 30)
    c.stroke(); c.restore()
def scene_claim(c, T, t, acc):
    for n in range(4):                                                                                         # alert rings
        p = ((t * .9 + n / 4) % 1); c.arc(540, 700, 120 + p * 640, 0, 7); c.set_line_width(10 * (1 - p) + 2); c.set_source_rgba(*rgb(PAL["red"], .55 * (1 - p))); c.stroke()
    if int(t * 7) % 5: tag(c, "VIRAL CLAIM", 540, 290, PAL["pink"], 44, -.03, pop(t * 4))
    words = [("NO SIM", 190, 560, "#ffffff", .15), ("= LOGGED", 150, 770, "#ffffff", .5), ("OUT?", 230, 1010, PAL["red"], .85)]
    for s, size, y, col, t0 in words:
        u = pop((t - t0) * 4.5)
        if u > 0:
            c.save(); c.translate(540, y); c.rotate(-.025 + .01 * math.sin(T * 3)); S(c, u)
            if t - t0 < .35: txt(c, s, 9 * math.sin(t * 90), 0, size, PAL["ice"], 6, .5); txt(c, s, -9 * math.sin(t * 90), 4, size, PAL["pink"], 6, .5)
            txt(c, s, 0, 0, size, col, 14); c.restore()
    txt(c, "Checking the official release" + "." * (int(T * 3) % 4), 540, 1230, 40, PAL["ice"], a=min(1, t))
def scene_official(c, T, t, acc):
    stamp(c, "OFFICIAL", 330, 290, PAL["green"], t - .05, 84)
    u = pop((t - .45) * 3.5)
    if u > 0:
        c.save(); c.translate(540, 450); S(c, u); card(c, -470, -80, 940, 160, "#0f1a3d", 30); txt(c, "MINISTRY OF COMMUNICATIONS", 0, -8, fit(c, "MINISTRY OF COMMUNICATIONS", 56, 860), "#ffffff"); txt(c, "PIB  |  12 DEC 2026", 0, 52, 40, PAL["yellow"]); c.restore()
    td = t - (cue("date") - SC_START[scene_idx(T)]); q = ease(td * 2.2)
    if td > -.05:
        c.save(); c.translate(540, 900); c.rotate(-.04 * (1 - q) + .02); S(c, pop(td * 3)); card(c, -330, -250, 660, 500, "#fff8ea", 44); rr(c, -330, -250, 660, 120, 44); c.rectangle(-330, -190, 660, 60); c.set_source_rgba(*rgb(PAL["red"])); c.fill()
        txt(c, "JANUARY", 0, -170, 66, "#ffffff"); txt(c, "1", 0, 70, 300, PAL["ink"]); txt(c, "2027", 0, 200, 110, PAL["orange"]); c.restore()
    tl = t - (cue("sim") - SC_START[scene_idx(T)])
    if tl > -.05:
        c.save(); c.translate(540, 1240); S(c, pop(tl * 3.5)); card(c, -440, -60, 880, 120, PAL["green"], 34); txt(c, "NEW ACCOUNTS: SIM BINDING ONLY", 0, 18, fit(c, "NEW ACCOUNTS: SIM BINDING ONLY", 50, 810), "#06261a"); c.restore()
def scene_check(c, T, t, acc):
    txt(c, "AUTOMATIC SIM CHECK", 540, 330, 66, "#ffffff", 8, min(1, t * 3))
    sim = (t % 3.2) < 1.6; scan = (t * .55) % 1; phone(c, 340, 800, 360, 640, T, sim, scan)
    c.set_line_width(14); c.set_line_cap(1); c.set_source_rgba(*rgb(PAL["ice"], .9)); c.set_dash([26, 18], -T * 120); c.move_to(540, 800); c.line_to(660, 800); c.stroke(); c.set_dash([]); poly(c, [(650, 760), (720, 800), (650, 840)], PAL["ice"])
    for j, (lab, ok, col) in enumerate((("SIM FOUND", True, PAL["green"]), ("SIM MISSING", False, PAL["orange"]))):
        on = (j == 0) == sim; c.save(); c.translate(870, 640 + j * 280); S(c, 1 + (.08 * math.sin(T * 9) if on else 0)); card(c, -190, -110, 380, 220, "#0f1a3d", 34, 1 if on else .45); tick(c, 0, -22, ok, col, 1.2 if on else .8); txt(c, lab, 0, 72, 38, col, a=1 if on else .5); c.restore()
    txt(c, "Registered number's SIM in this phone?", 540, 1200, fit(c, "Registered number's SIM in this phone?", 44, 960), PAL["ice"], a=min(1, t * 2))
def scene_steps(c, T, t, acc):
    base = 1230; rows = [("1", "PROMPTS", PAL["green"], 300), ("2", "LIMITS", PAL["orange"], 500), ("3", "LOGOUT", PAL["red"], 700)]
    for j, (n, lab, col, h) in enumerate(rows):
        u = ease((t - .35 - j * .55) * 2.2)
        if u > 0:
            x = 90 + j * 310; c.save(); card(c, x, base - h * u, 290, h * u, col, 30); txt(c, n, x + 145, base - h * u + 120, 130, "#ffffff", 8, min(1, u * 2)); txt(c, lab, x + 145, base - h * u + 190, 46, "#ffffff", a=min(1, u * 2)); c.restore()
    ball = max(0, min(2.0, (t - .8) / .9)); bx = 235 + 310 * ball; by = base - 300 - 200 * ball - 40 - abs(math.sin(T * 6)) * 60 * (ball < 2 and t > .8)
    if t > .8: glow(c, bx, by, 70, PAL["yellow"], .7); ell_(c, bx, by, 32, PAL["yellow"])
    k = pop((t - cue("notinst") + SC_START[scene_idx(T)]) * 3.5)
    c.save(); c.translate(540, 360); c.rotate(-.04); S(c, k); txt(c, "NOT INSTANT", 0, 0, fit(c, "NOT INSTANT", 150, 900), "#ffffff", 14); c.restore()
    txt(c, "graded steps, per the official release", 540, 470, 42, PAL["ice"], a=min(1, t))
def scene_unknown(c, T, t, acc):
    cx, cy = 540, 760; c.save(); c.translate(cx, cy); c.rotate(math.sin(T * 1.2) * .03)
    poly(c, [(-170, -260), (170, -260), (22, 0), (170, 260), (-170, 260), (-22, 0)], "#ffffff", .12); c.set_line_width(14); c.set_source_rgba(*rgb(PAL["ice"])); c.move_to(-190, -270); c.line_to(190, -270); c.move_to(-190, 270); c.line_to(190, 270); c.stroke()
    sand = (t * .25) % 1; poly(c, [(-130 + 70 * sand, -240 + 200 * sand), (130 - 70 * sand, -240 + 200 * sand), (10, -20), (-10, -20)], PAL["yellow"], .9); poly(c, [(-120, 250), (120, 250), (0, 250 - 220 * sand - 20)], PAL["yellow"], .9); c.restore()
    k = pop((t - .15) * 3.5); c.save(); c.translate(540, 360); S(c, k); txt(c, "HOW LONG?", 0, 0, fit(c, "HOW LONG?", 170, 900), "#ffffff", 14); c.restore()
    stamp(c, "NOT STATED OFFICIALLY", 540, 1150, PAL["orange"], t - (cue("official") - SC_START[scene_idx(T)]), 62)
def scene_link(c, T, t, acc):
    txt(c, "WHATSAPP WEB / DESKTOP", 540, 330, fit(c, "WHATSAPP WEB / DESKTOP", 62, 980), "#ffffff", 8, min(1, t * 3))
    phone(c, 230, 800, 300, 520, T, True); c.save(); c.translate(790, 780); card(c, -230, -170, 460, 290, "#0c1030", 24); rr(c, -212, -152, 424, 254, 12); c.set_source_rgba(*rgb("#25327a")); c.fill(); card(c, -300, 120, 600, 30, "#8a8fa8", 14, 1, False); txt(c, "LAPTOP", 0, -10, 52, "#ffffff"); c.restore()
    c.set_line_width(12); c.set_line_cap(1); c.set_source_rgba(*rgb(PAL["green"], .9)); c.set_dash([22, 16], -T * 140); c.move_to(390, 800); c.line_to(560, 780); c.stroke(); c.set_dash([])
    for n in range(3): p = ((t * .8 + n / 3) % 1); ell_(c, 390 + 170 * p, 800 - 20 * p, 12, PAL["green"], 1 - abs(p - .5))
    k = pop((t - .5) * 3.5)
    c.save(); c.translate(540, 1130); S(c, k); card(c, -420, -70, 840, 140, PAL["green"], 36); tick(c, -330, 0, True, "#06261a", .8); txt(c, "NO SIM NEEDED IN LAPTOP", 60, 18, fit(c, "NO SIM NEEDED IN LAPTOP", 52, 640), "#06261a"); c.restore()
def scene_outro(c, T, t, acc):
    if T < TOTAL - 1.8:
        k = pop(t * 3.5); c.save(); c.translate(540, 620); S(c, k); poly(c, [(0, -230), (190, -150), (170, 60), (0, 240), (-170, 60), (-190, -150)], PAL["ice"], .95); c.set_line_width(14); c.set_source_rgba(*rgb(PAL["navy"])); c.move_to(-70, 0); c.line_to(-15, 60); c.line_to(80, -60); c.stroke(); c.restore()
        c.save(); c.translate(540, 1000); S(c, pop((t - .35) * 3.5)); txt(c, "STOPS MISUSE", 0, 0, fit(c, "STOPS MISUSE", 120, 900), "#ffffff", 12); txt(c, "of mobile numbers", 0, 80, 56, PAL["yellow"]); txt(c, "as stated by the Govt", 0, 150, 40, PAL["ice"]); c.restore()
    else:
        q = T - (TOTAL - 1.8); glow(c, 540, 760, 700 * ease(q * 1.6), PAL["orange"], .45)
        for n in range(24): a = n * math.pi / 12 + q; r0 = 140 + 520 * ease(q * 1.4); c.move_to(540 + math.cos(a) * r0, 760 + math.sin(a) * r0); c.line_to(540 + math.cos(a) * (r0 + 200), 760 + math.sin(a) * (r0 + 200)); c.set_source_rgba(*rgb(PAL["yellow"], .5 * (1 - ease(q * .9)))); c.set_line_width(6); c.stroke()
        c.save(); c.translate(540, 700); S(c, pop(q * 2.6)); ell_(c, 0, 0, 215, PAL["yellow"]); icon(c, 0, 0, 205); c.restore()
        txt(c, "FLUNE DEALS", 540, 1060, 120, "#ffffff", 14, min(1, q * 3)); txt(c, NEWS.get("sting_sub", "VERIFIED NEWS IN TENGLISH"), 540, 1130, 42, PAL["yellow"], a=min(1, (q - .2) * 3)); txt(c, NEWS.get("sting_cta", "FOLLOW FOR THE REAL STORY"), 540, 1200, 50, "#ffffff", a=min(1, (q - .4) * 3))

# ---------- money / book promo scenes ----------
def coin(c, x, y, r, a=1):
    ell_(c, x, y, r, "#b8860b", a); ell_(c, x, y, r * .86, PAL["yellow"], a); txt(c, "₹", x, y + r * .3, r * 1.0, "#8a5a00", a=a)
def scene_wallet(c, T, t, acc):
    tag(c, "MONTH END", 540, 290, PAL["pink"], 44, -.03, pop(t * 4))
    c.save(); c.translate(540, 900); c.rotate(-.04 + .02 * math.sin(T * 2)); S(c, pop(t * 3))
    card(c, -300, -170, 600, 380, "#7a3f17", 40); rr(c, -300, -170, 600, 130, 40); c.set_source_rgba(*rgb("#a8581f")); c.fill(); card(c, 130, -40, 190, 110, "#5c2d0e", 30, 1, False); ell_(c, 190, 15, 22, PAL["yellow"])
    c.restore()
    for n in range(5):                                                                                                    # coins fly out and the wallet stays empty
        p = ((t * .55 + n / 5) % 1); x = 540 + (n - 2) * 140 + 60 * math.sin(n * 2 + t); y = 780 - 380 * ease(p); coin(c, x, y, 38, max(0, 1 - p * 1.3))
    k = pop((t - .6) * 3.5); c.save(); c.translate(540, 1250); S(c, k); txt(c, "MONEY GONE", 0, 0, 130, "#ffffff", 14); txt(c, "ALREADY?", 0, 130, 150, PAL["red"], 14); c.restore()
def scene_expenses(c, T, t, acc):
    txt(c, "WHERE DID IT GO?", 540, 330, fit(c, "WHERE DID IT GO?", 90, 980), "#ffffff", 10, min(1, t * 3))
    c.save(); card(c, 140, 420, 800, 140, "#0c1030", 30); txt(c, "POCKET MONEY", 540, 480, 38, PAL["ice"]); left = 1 - .8 * sm((t - .4) / 4.0)
    rr(c, 190, 505, 700, 34, 17); c.set_source_rgba(1, 1, 1, .15); c.fill(); rr(c, 190, 505, max(10, 700 * left), 34, 17); c.set_source_rgba(*rgb(PAL["green"] if left > .5 else (PAL["yellow"] if left > .3 else PAL["red"]))); c.fill(); c.restore()
    for n, (lab, col) in enumerate((("TEA", PAL["orange"]), ("FOOD DELIVERY", PAL["pink"]), ("AUTO", PAL["ice"]))):
        u = pop((t - .5 - n * .55) * 3.2)
        if u > 0:
            c.save(); c.translate(540 + (1 - min(1, u)) * 700, 740 + n * 210); card(c, -400, -75, 800, 150, "#151c58", 36); ell_(c, -310, 0, 48, col)
            txt(c, lab, -230, 16, fit(c, lab, 56, 420), "#ffffff", center=False); coin(c, 330, 0, 44); c.restore()
    if t > 2.4: txt(c, "SMALL SPENDS ADD UP", 540, 1420, 62, PAL["yellow"], 8, min(1, (t - 2.4) * 3))
def scene_budget(c, T, t, acc):
    tag(c, "BUDGET FIRST", 540, 290, PAL["green"], 46, -.02, pop(t * 4))
    c.save(); c.translate(540, 880); c.rotate(.02); S(c, pop(t * 3)); card(c, -380, -420, 760, 840, "#fff7e0", 36); rr(c, -380, -420, 760, 110, 36); c.set_source_rgba(*rgb(PAL["orange"])); c.fill()
    txt(c, "MY BUDGET", 0, -345, 66, "#ffffff", 0)
    for n, (lab, col, fill) in enumerate((("NEEDS", PAL["ice"], .6), ("SAVINGS", PAL["green"], .45), ("FUN", PAL["pink"], .3))):
        y = -190 + n * 210; u = sm((t - .6 - n * .6) / 1.0); txt(c, lab, -330, y, 50, "#1b1530", center=False); rr(c, -330, y + 30, 660, 44, 22); c.set_source_rgba(0, 0, 0, .12); c.fill(); rr(c, -330, y + 30, max(14, 660 * fill * u), 44, 22); c.set_source_rgba(*rgb(col)); c.fill()
        if u > .98: c.save(); c.translate(300, y - 14); tick(c, 0, 0, True, PAL["green"], .55); c.restore()
    c.restore()
    txt(c, "PLAN BEFORE YOU SPEND", 540, 1440, fit(c, "PLAN BEFORE YOU SPEND", 64, 960), PAL["yellow"], 8, min(1, (t - 1.5) * 3))
def scene_piggy(c, T, t, acc):
    txt(c, "SAVE SMALL", 540, 330, 120, "#ffffff", 12, min(1, t * 3)); txt(c, "START TODAY", 540, 450, 100, PAL["yellow"], 10, min(1, (t - .2) * 3))
    bob = 6 * math.sin(T * 6) * (1 if int(t * 1.6) != int(t * 1.6 + .01) else 0); c.save(); c.translate(540, 1000 + bob); S(c, pop(t * 3))
    for dx in (-130, 130): rr(c, dx - 38, 150, 76, 130, 24); c.set_source_rgba(*rgb("#e8486f")); c.fill()
    c.save(); c.scale(1, .82); ell_(c, 0, 0, 330, PAL["pink"]); c.restore(); poly(c, [(-170, -200), (-90, -330), (-40, -190)], "#e8486f"); poly(c, [(170, -200), (90, -330), (40, -190)], "#e8486f")
    card(c, 270, -60, 130, 120, "#e8486f", 50, 1, False); ell_(c, 335, -10, 12, "#7a1530"); ell_(c, 335, 25, 12, "#7a1530"); ell_(c, 180, -120, 18, "#1b1530"); rr(c, -90, -250, 190, 26, 13); c.set_source_rgba(*rgb("#7a1530")); c.fill(); c.restore()
    for n in range(6):                                                                                                    # coins drop through the slot
        p = ((t * .7 + n / 6) % 1); y = 560 + 340 * p; coin(c, 540 + 5 * math.sin(n), y, 44, 1 if y < 880 else max(0, 1 - (y - 880) / 20))
def scene_book(c, T, t, acc):
    glow(c, 540, 900, 600, PAL["yellow"], .25 * min(1, t * 2))
    c.save(); c.translate(540, 900); c.rotate(-.05 + .02 * math.sin(T * 1.6)); S(c, pop(t * 2.6) * (1 + .02 * math.sin(T * 2)))
    card(c, -300, -440, 640, 880, "#0b1a52", 26); rr(c, -300, -440, 70, 880, 26); c.set_source_rgba(*rgb("#07113a")); c.fill(); rr(c, -280, -420, 600, 840, 18); c.set_line_width(6); c.set_source_rgba(*rgb(PAL["yellow"], .8)); c.stroke()
    for n, (lab, sz, col, y) in enumerate((("POCKET", 108, "#ffffff", -230), ("MONEY", 118, PAL["yellow"], -110), ("TO", 70, PAL["ice"], -20), ("SAVINGS", 104, PAL["green"], 90))): txt(c, lab, 20, y, sz, col, 8)
    for k in range(5): coin(c, -150 + k * 85, 250 - 20 * math.sin(T * 3 + k), 36)
    txt(c, "FOR STUDENTS", 20, 380, 50, "#ffffff"); c.restore()
    txt(c, "KINDLE BOOK", 540, 1400, 70, PAL["yellow"], 8, min(1, (t - .4) * 3))
def scene_cta(c, T, t, acc):
    if T >= TOTAL - 1.8: return scene_outro(c, T, t, acc)
    c.save(); c.translate(540, 700); S(c, pop(t * 3)); card(c, -400, -150, 800, 300, "#ffffff", 70); poly(c, [(-120, 150), (-40, 150), (-160, 240)], "#ffffff"); txt(c, "LINK", 0, 50, 170, "#1b1530"); c.restore()
    txt(c, "COMMENT", 540, 1060, 120, "#ffffff", 12, min(1, (t - .3) * 3)); txt(c, "\"LINK\"", 540, 1190, 120, PAL["yellow"], 12, min(1, (t - .5) * 3))
    for n in range(3):
        y = 1250 + n * 45 + 12 * math.sin(T * 6 - n); a = .4 + .6 * (1 if n == int(T * 3) % 3 else .3); c.save(); c.translate(540, y); poly(c, [(-60, -20), (60, -20), (0, 30)], PAL["orange"], a); c.restore()
    txt(c, "I'LL SEND IT TO YOUR DM", 540, 1410, fit(c, "I'LL SEND IT TO YOUR DM", 52, 940), PAL["ice"], 6, min(1, (t - 1) * 3))
SCENES = dict(wallet=scene_wallet, expenses=scene_expenses, budget=scene_budget, piggy=scene_piggy, book=scene_book, cta=scene_cta, claim=scene_claim, official=scene_official, check=scene_check, steps=scene_steps, unknown=scene_unknown, link=scene_link, outro=scene_outro)

# ---------- overlays: brand bug, progress, kinetic captions, source bar ----------
def captions(c, T):
    i = max([k for k in range(NL) if START[k] - .05 <= T] or [0])
    if T > VOICED[i][1] + .45 and i < NL - 1: return
    words = WORDS[i]; emph = {re.sub(r"[^\w]", "", e.lower()) for e in STORY["lines"][i].get("emph", [])}
    cur = max([n for n, w in enumerate(words) if T >= w[1]] or [-1])
    FS = 80; GAP = lambda f: .42 * f
    def wid(f, g): return sum(tw(c, w[0], f) for w in g) + GAP(f) * (len(g) - 1)
    groups, g_ = [], []                                                                                                     # greedy packing: up to 4 words, always fits the plate
    for n, w in enumerate(words):
        if g_ and (len(g_) == 4 or wid(60, [x[1] for x in g_] + [w]) > 940): groups.append(g_); g_ = []
        g_.append((n, w))
    groups.append(g_); gi = next(k for k, g in enumerate(groups) if any(n == max(cur, 0) for n, _ in g)); g0 = groups[gi][0][0]; grp = [w for _, w in groups[gi]]
    while FS > 52 and wid(FS, grp) > 940: FS -= 4
    total = wid(FS, grp); card(c, 540 - total / 2 - 40, 1470, total + 80, 190, "#0a0820", 40, .72, False); x = 540 - total / 2
    for n, (wd, t0, t1) in enumerate(grp):
        k = g0 + n; on = k == cur; key = re.sub(r"[^\w]", "", wd.lower()) in emph; col = PAL["yellow"] if on else (PAL["orange"] if key else "#ffffff"); a = 1 if k <= cur else .35
        sc = 1 + (.14 * max(0, 1 - (T - t0) * 7) if on else 0) + (.06 if key and k <= cur else 0); wx = tw(c, wd, FS); c.save(); c.translate(x + wx / 2, 1590); S(c, sc); txt(c, wd, 0, 0, FS, col, 14, a); c.restore(); x += wx + GAP(FS)
def overlays(c, T):
    icon(c, 92, 100, 46); txt(c, "FLUNE DEALS", 160, 114, 34, "#ffffff", 8, center=False);     BADGE = NEWS.get("badge", "VERIFIED NEWS"); w_ = tw(c, BADGE, 28); txt(c, BADGE, W - 50 - w_, 112, 28, PAL["yellow"], 6, center=False)
    c.rectangle(0, 0, W * T / TOTAL, 8); c.set_source_rgba(*rgb(PAL["orange"])); c.fill()
    c.save(); card(c, 40, 1745, 1000, 96, "#0a0820", 30, .85, False); sb = NEWS["source_bar"] if T < TOTAL - 1.8 else NEWS["source_end"]; txt(c, sb, 540, 1805, fit(c, sb, 36, 940), "#ffffff"); c.restore()
    txt(c, "Animated illustration", 54, 1700, 26, "#9aa3d6", center=False)
def frame(c, f):
    T = f / FPS; i = scene_idx(T); s = SC[i]; t = T - SC_START[i]; dur = (SC_START[i + 1] if i + 1 < len(SC) else TOTAL) - SC_START[i]; acc = s.get("accent", PAL["orange"])
    c.save(); z = 1 + .06 * sm(t / dur); shake = 0
    for hb in EVN.get("hits", []):
        d = T - hb
        if 0 <= d < .3: shake = 10 * (1 - d / .3)
    c.translate(540 + shake * math.sin(T * 90), 960 + shake * math.cos(T * 77)); S(c, z); c.translate(-540, -960)
    background(c, T, acc, t); SCENES[s["kind"]](c, T, t, acc); c.restore()
    g = cairo.RadialGradient(540, 940, 620, 540, 960, 1300); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .5); c.set_source(g); c.paint()
    overlays(c, T); captions(c, T)
    for b in SC_START[1:]:                                                                                         # fast diagonal colour wipe between scenes
        d = (T - b + .02) / .2
        if -1 < d < 1:
            for n, col in enumerate((PAL["red"], PAL["orange"], PAL["yellow"])):
                x = d * 1900 + n * 110 - 200; poly(c, [(x, 0), (x + 1000, 0), (x + 750, H), (x - 250, H)], col)
def main():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); NF = int(TOTAL * FPS)
    vf = "eq=contrast=1.05:saturation=1.12,unsharp=5:5:0.5:5:5:0.0,format=yuv420p"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", OUT + "/master.wav", "-vf", vf,
                           "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high", "-level", "4.2", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{TOTAL:.3f}", "-movflags", "+faststart", FINAL], stdin=subprocess.PIPE)
    for f in range(NF):
        c = cairo.Context(surf); frame(c, f); surf.flush(); ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close(); assert ff.wait() == 0
if __name__ == "__main__": main()
