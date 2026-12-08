#!/usr/bin/env python3
"""Мультик ELTOUR «Новый год на море» — 2D-анимация кодом (cairo + Pillow), 1080×1920.
Арман и Айгерим не успели купить тур → друг советует ELTOUR → менеджер Айгуль находит тур → Новый год на море.
Голоса: voices/*.mp3 (piper), губы двигаются по громкости реплики. В конце — out/outro.mp4."""
import cairo, math, random, subprocess, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
W, H, FPS, SR = 1080, 1920, 30, 48000
FD = "/usr/share/fonts/opentype/inter/"; F = lambda w, s: ImageFont.truetype(FD + f"Inter-{w}.otf", s)
PI = math.pi

# ---------- утилиты ----------
def C(h, a=1.0):
    h = h.lstrip("#"); return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)
def mix(h1, h2, k):
    a, b = C(h1), C(h2); return "#%02x%02x%02x" % tuple(int(255 * (a[i] + (b[i] - a[i]) * k)) for i in range(3))
def fill(c, h, a=1.0): c.set_source_rgba(*C(h, a)); c.fill()
def stroke(c, h, w, a=1.0):
    c.set_source_rgba(*C(h, a)); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
def ell(c, x, y, rx, ry):
    c.save(); c.translate(x, y); c.scale(max(rx, .01), max(ry, .01)); c.new_sub_path(); c.arc(0, 0, 1, 0, 2 * PI); c.restore()
def rr(c, x, y, w, h, r):
    r = max(0, min(r, w / 2, h / 2)); c.new_sub_path()
    c.arc(x + w - r, y + r, r, -PI / 2, 0); c.arc(x + w - r, y + h - r, r, 0, PI / 2)
    c.arc(x + r, y + h - r, r, PI / 2, PI); c.arc(x + r, y + r, r, PI, 1.5 * PI); c.close_path()
def lgrad(c, x0, y0, x1, y1, stops):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for o, h, *a in stops: g.add_color_stop_rgba(o, *C(h, a[0] if a else 1))
    c.set_source(g)
def rgrad(c, x, y, r, stops):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    for o, h, *a in stops: g.add_color_stop_rgba(o, *C(h, a[0] if a else 1))
    c.set_source(g)
def clamp(x): return min(max(x, 0.0), 1.0)
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eio(x): x = clamp(x); return x * x * (3 - 2 * x)
def bo(x): x = clamp(x); k = 1.7; return 1 + (k + 1) * (x - 1) ** 3 + k * (x - 1) ** 2

def surf_to_pil(s):
    a = np.ndarray((H, W, 4), np.uint8, s.get_data()); return Image.fromarray(a[:, :, [2, 1, 0]].copy())
def pil_to_surf(im):
    a = np.zeros((H, W, 4), np.uint8); a[:, :, :3] = np.asarray(im.convert("RGB"))[:, :, ::-1]; a[:, :, 3] = 255
    return cairo.ImageSurface.create_for_data(memoryview(a), cairo.FORMAT_RGB24, W, H, W * 4), a

# ---------- голоса и тайминг ----------
def load_audio(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()
def trim(a, th=0.01):
    i = np.where(np.abs(a) > th)[0]; return a[max(0, i[0] - 800): i[-1] + 2400] if len(i) else a

V = {k: trim(load_audio(p)) for k, p in [
    ("1", "voices/scena1_aigerim.mp3"), ("2", "voices/scena2_arman.mp3"), ("3", "voices/scena3_aigerim.mp3"),
    ("4", "voices/scena4_arman.mp3"), ("5", "voices/scena5_drug.mp3"), ("6", "voices/scena6_arman.mp3"),
    ("7", "voices/scena7_aigul.mp3"), ("8", "voices/scena8_arman.mp3"), ("ura", "vo/09.wav"),
    ("9a", "voices/scena9a_aigerim.mp3"), ("9b", "voices/scena9b_arman.mp3")]}
WHO = {"1": "aigerim", "2": "arman", "3": "aigerim", "4": "arman", "5": "friend", "6": "arman", "7": "aigul",
       "8": "arman", "ura": "aigerim", "9a": "aigerim", "9b": "arman"}
SUB = {"1": "Арман, ну что, летим на Новый год на море?", "2": "Айгерим… я не успел. Все туры раскупили…",
       "3": "Эх… Опять Новый год дома", "4": "Хотел жену на море увезти… а мест нигде нет",
       "5": "Ты в ELTOUR писал? Там Айгуль на любые даты подберёт!",
       "6": "Айгуль, здравствуйте! Нам на море, вдвоём, прямо на Новый год!", "7": "Нашла! Вылет тридцать первого",
       "8": "Собирай чемодан — летим на море!", "ura": "Ура-а-а!", "9a": "Вот это Новый год!", "9b": "Спасибо, ELTOUR!"}
LINE = {}
def say(k, t): LINE[k] = (t, t + len(V[k]) / SR); return LINE[k][1]

SC = []  # (имя, t0, t1)
t = 0.0
s0 = t; t = say("1", t + 0.8) + 0.45; SC.append(("room", s0, t))
s0 = t; t += 2.7; SC.append(("phone", s0, t))
s0 = t; t = say("2", t + 0.25) + 0.35; SC.append(("room_shock", s0, t))
s0 = t; t = say("3", t + 0.35) + 0.6; SC.append(("room_sad", s0, t))
s0 = t; t = say("4", t + 1.0) + 0.3; t = say("5", t) + 0.6; SC.append(("cafe", s0, t))
s0 = t; t = say("6", t + 0.6) + 0.3; t = say("7", t) + 1.0; SC.append(("agency", s0, t))
s0 = t; t = say("8", t + 0.45) + 0.15; t = say("ura", t) + 0.9; SC.append(("room_happy", s0, t))
s0 = t; t += 2.4; SC.append(("plane", s0, t))
s0 = t; t = say("9a", t + 0.7) + 0.25; t = say("9b", t) + 1.0; SC.append(("beach", s0, t))
DUR = t
STAMPS = [SC[1][1] + 0.45 + 0.5 * i for i in range(4)]
DING = LINE["5"][0] + 0.9
print("длительность без заставки:", round(DUR, 2))

def env(a):
    n = int(len(a) / SR * FPS) + 1; e = np.array([np.sqrt(np.mean(a[int(i * SR / FPS): int((i + 1) * SR / FPS)] ** 2) + 1e-12) for i in range(n)])
    e = e / (np.percentile(e, 92) + 1e-9); e = np.clip((e - 0.12) / 0.8, 0, 1)
    return np.convolve(e, [0.25, 0.5, 0.25], "same")
ENV = {k: env(a) for k, a in V.items()}
def mouth(who, tt):
    for k, (a, b) in LINE.items():
        if WHO[k] == who and a <= tt < b:
            e = ENV[k]; i = min(len(e) - 1, int((tt - a) * FPS)); return float(e[i])
    return 0.0
def speaking(who, tt): return any(WHO[k] == who and a - 0.05 <= tt < b + 0.1 for k, (a, b) in LINE.items())
def blink(tt, ph): return ((tt + ph) % 3.9) < 0.11

# ---------- персонажи ----------
PEOPLE = {
    "arman":   dict(skin="#E2AA80", hair="#1C1716", shirt="#8DC3EE", bw=170, mustache=True, style="man", ph=0.0),
    "aigerim": dict(skin="#E8B590", hair="#171213", shirt="#F7E9DC", flowers="#EE9A9A", bw=140, style="pony", lashes=True, ph=1.3),
    "friend":  dict(skin="#D7A079", hair="#2A2220", shirt="#4F8B5C", bw=165, style="man2", glasses=True, ph=2.1),
    "aigul":   dict(skin="#EFC3A0", hair="#121014", shirt="#22325A", bw=140, style="bob", lashes=True, blazer=True, ph=0.7),
}
def person(c, name, x, y, s, tt, mood="neutral", arms=("down", "down"), look=(0, 0), hold=None, hat=None, legs=False,
           outfit=None, dy=0, wave=0.0):
    P = dict(PEOPLE[name]);
    if outfit: P.update(outfit)
    m = mouth(name, tt); talk = speaking(name, tt)
    tilt = (3.0 * math.sin(tt * 4.3 + P["ph"]) * min(1, m * 2) if talk else 0) + 1.2 * math.sin(tt * 0.9 + P["ph"])
    br = 3 * math.sin(tt * 2.2 + P["ph"]); bw = P["bw"]
    c.save(); c.translate(x, y + dy); c.scale(s, s)
    # ноги (для пляжа)
    if legs:
        for sx in (-1, 1):
            rr(c, sx * 62 - 33, 560, 66, 250, 33); fill(c, P["skin"])
            ell(c, sx * 66, 812, 52, 22); fill(c, mix(P["skin"], "#000000", 0.25))
        if P.get("skirt"):
            c.move_to(-bw + 10, 420); c.line_to(bw - 10, 420); c.line_to(bw + 45, 690); c.curve_to(60, 715, -60, 715, -bw - 45, 690); c.close_path(); fill(c, P["skirt"])
        else:
            rr(c, -bw + 8, 440, 2 * bw - 16, 200, 40); fill(c, P.get("shorts", "#F2A541"))
    # туловище
    rr(c, -bw, 118 + br, 2 * bw, 470, bw * 0.62); c.save(); c.clip_preserve(); fill(c, P["shirt"])
    if P.get("flowers"):
        rnd = random.Random(7)
        for _ in range(60):
            fx, fy = rnd.uniform(-bw, bw), rnd.uniform(120, 590)
            for k in range(5):
                ell(c, fx + 9 * math.cos(k * 1.256), fy + 9 * math.sin(k * 1.256), 7, 7); fill(c, P["flowers"], 0.85)
    if P.get("hawaii"):
        rnd = random.Random(3)
        for _ in range(40):
            fx, fy = rnd.uniform(-bw, bw), rnd.uniform(120, 590)
            for k in range(5): ell(c, fx + 11 * math.cos(k * 1.256), fy + 11 * math.sin(k * 1.256), 9, 9); fill(c, "#FFFFFF", 0.8)
            ell(c, fx, fy, 6, 6); fill(c, "#FFD54A")
    lgrad(c, 0, 118, 0, 590, [(0, "#000000", 0), (1, "#000000", 0.12)]); c.rectangle(-bw, 118, 2 * bw, 480); c.fill()
    if P.get("blazer"):
        c.move_to(-50, 118 + br); c.line_to(0, 260 + br); c.line_to(50, 118 + br); c.close_path(); fill(c, "#FFFFFF")
        c.move_to(-50, 118 + br); c.line_to(0, 260 + br); c.line_to(-30, 300 + br); stroke(c, "#18233F", 8)
        c.move_to(50, 118 + br); c.line_to(0, 260 + br); c.line_to(30, 300 + br); stroke(c, "#18233F", 8)
        rr(c, bw - 95, 330 + br, 50, 12, 4); fill(c, "#FFFFFF", 0.9)   # бейдж
    elif P["style"] in ("man", "man2") and not P.get("hawaii"):
        c.move_to(-46, 120 + br); c.line_to(0, 165 + br); c.line_to(-8, 196 + br); c.line_to(-60, 150 + br); c.close_path(); fill(c, mix(P["shirt"], "#FFFFFF", 0.35))
        c.move_to(46, 120 + br); c.line_to(0, 165 + br); c.line_to(8, 196 + br); c.line_to(60, 150 + br); c.close_path(); fill(c, mix(P["shirt"], "#FFFFFF", 0.35))
        c.move_to(0, 165 + br); c.line_to(0, 250 + br); stroke(c, mix(P["shirt"], "#000000", 0.2), 5)
    c.restore()
    # руки
    sh = [(-bw * 0.8, 190 + br), (bw * 0.8, 190 + br)]
    POSE = {"down": (bw * 0.95, 470), "front": (62, 345), "up": (215, -30), "table": (95, 390), "raise": (195, 40),
            "show": (-150, 250), "out": (240, 300)}
    hands = []
    for i, side in enumerate((-1, 1)):
        p = arms[i]; hx, hy = POSE[p]; hx = side * hx
        if p == "show": hx = -150 if side == -1 else 150
        if p == "up": hx += side * 18 * math.sin(tt * 9) * wave; hy += 10 * math.sin(tt * 9) * wave
        sx, sy = sh[i]; ex, ey = (sx + hx) / 2 + side * 48, (sy + hy) / 2 + 25
        if p in ("up", "raise"): ex, ey = sx + side * 95, (sy + hy) / 2 + 40
        c.move_to(sx, sy); c.curve_to(ex, ey, ex, ey, hx, hy); stroke(c, mix(P["shirt"], "#000000", 0.08), 62)
        hands.append((hx, hy))
    # предметы в руках
    if hold == "brochure":
        c.save(); c.translate(0, 300); c.rotate(-0.05)
        rr(c, -115, -80, 230, 160, 10); fill(c, "#FFFFFF")
        rr(c, -105, -70, 210, 100, 6); c.save(); c.clip(); lgrad(c, 0, -70, 0, 30, [(0, "#5EC8F2"), (0.55, "#9BE3FF"), (0.56, "#19B5C9"), (1, "#0F9DB3")]); c.paint()
        ell(c, 60, -45, 18, 18); fill(c, "#FFD54A"); c.restore()
        rr(c, -105, 38, 120, 12, 6); fill(c, "#2C6FD6"); rr(c, -105, 56, 80, 9, 4); fill(c, "#B9C4D2")
        c.restore()
    if hold == "tickets":
        for k, (ox, rot) in enumerate([(-30, -0.12), (25, 0.1)]):
            c.save(); c.translate(ox, 300); c.rotate(rot); rr(c, -95, -45, 190, 90, 10); fill(c, "#FFFFFF")
            rr(c, -95, -45, 60, 90, 10); fill(c, "#1E7A3E"); c.move_to(-35, -40); c.line_to(-35, 40); c.set_dash([6, 6]); stroke(c, "#9AA5B1", 3); c.set_dash([])
            rr(c, -20, -20, 90, 12, 6); fill(c, "#B9C4D2"); rr(c, -20, 4, 60, 10, 5); fill(c, "#B9C4D2"); c.restore()
    if hold == "phone_show":
        hx, hy = hands[0]; c.save(); c.translate(hx + 10, hy - 85); c.rotate(-0.12)
        rr(c, -55, -95, 110, 190, 18); fill(c, "#15161B"); rr(c, -47, -86, 94, 172, 12); fill(c, "#1F8A47")
        rr(c, -30, -12, 60, 24, 6); fill(c, "#FFFFFF"); c.restore()
    if hold == "phone":
        hx, hy = hands[1]; c.save(); c.translate(hx - 20, hy - 40); c.rotate(0.25)
        rr(c, -40, -70, 80, 140, 14); fill(c, "#15161B"); rr(c, -33, -62, 66, 124, 9); fill(c, "#DCE9FF"); c.restore()
    for (hx, hy), p in zip(hands, arms):
        ell(c, hx, hy, 30, 30); fill(c, P["skin"])
        if hold == "coconut" and p == "raise":
            c.save(); c.translate(hx, hy - 30)
            ell(c, 0, 0, 46, 42); fill(c, "#7A4A2A"); ell(c, 0, -30, 40, 12); fill(c, "#F3E7D3")
            c.move_to(10, -32); c.line_to(32, -95); stroke(c, "#FF5C8A", 7)
            c.move_to(-26, -60); c.line_to(0, -84); c.line_to(26, -60); c.close_path(); fill(c, "#FFD54A")
            c.move_to(0, -82); c.line_to(0, -44); stroke(c, "#8B5E3C", 3); c.restore()
    # голова
    c.save(); c.translate(0, 95); c.rotate(math.radians(tilt)); c.translate(0, -95)
    st = P["style"]; hair = P["hair"]; skin = P["skin"]
    if st == "bob": rr(c, -128, -105, 256, 215, 100); fill(c, hair)
    if st == "pony":
        c.save(); c.translate(92, -70); c.rotate(0.28 + 0.05 * math.sin(tt * 3)); ell(c, 0, 95, 38, 135); fill(c, hair); ell(c, 8, 60, 12, 70); fill(c, mix(hair, "#FFFFFF", 0.12)); c.restore()
        ell(c, 70, -95, 30, 22); fill(c, "#E8556B")  # резинка
    rr(c, -34, 60, 68, 85, 24); fill(c, mix(skin, "#000000", 0.12))
    for sx in (-1, 1): ell(c, sx * 99, 12, 20, 25); fill(c, mix(skin, "#000000", 0.05))
    ell(c, 0, 0, 102, 110); fill(c, skin)
    rgrad(c, -30, -40, 150, [(0, "#FFFFFF", 0.13), (1, "#FFFFFF", 0)]); ell(c, 0, 0, 102, 110); c.fill()
    # волосы сверху
    c.save(); c.rectangle(-140, -200, 280, 168 if st != "bob" else 170); c.clip()
    ell(c, 0, -40, 109, 84); fill(c, hair); c.restore()
    if st in ("man", "man2"):
        for sx in (-1, 1): rr(c, sx * 104 - 9, -60, 18, 58, 8); fill(c, hair)
        c.move_to(-95, -40); c.curve_to(-40, -95, 30, -60, 98, -42); c.line_to(98, -60); c.curve_to(30, -120, -60, -110, -95, -60); c.close_path(); fill(c, hair)
        if st == "man2": ell(c, 25, -98, 60, 30); fill(c, hair)
    if st == "pony":
        c.move_to(-104, -20); c.curve_to(-80, -90, 40, -110, 104, -30); c.line_to(104, -60); c.curve_to(30, -130, -90, -120, -104, -50); c.close_path(); fill(c, hair)
        c.move_to(-5, -108); c.curve_to(-15, -80, -40, -60, -60, -52); stroke(c, mix(hair, "#FFFFFF", 0.15), 4)
    if st == "bob":
        c.move_to(-110, -10); c.curve_to(-100, -70, 0, -70, 40, -48); c.curve_to(70, -40, 100, -30, 110, -10); c.line_to(110, -60); c.curve_to(60, -130, -60, -130, -110, -60); c.close_path(); fill(c, hair)
    # лицо
    blinking = blink(tt, P["ph"])
    big = mood in ("shock",)
    for sx in (-1, 1):
        ex, ey = sx * 40, 4
        rx, ry = (24, 28) if big else (20, 23)
        if blinking:
            c.move_to(ex - rx, ey + 2); c.curve_to(ex - 8, ey + 10, ex + 8, ey + 10, ex + rx, ey + 2); stroke(c, "#2A1A16", 5)
        else:
            ell(c, ex, ey, rx, ry); fill(c, "#FFFFFF")
            ix, iy = ex + look[0] * 6, ey + look[1] * 6 + 2
            ell(c, ix, iy, 13 if not big else 12, 15 if not big else 13); fill(c, "#4A2C1E")
            ell(c, ix, iy, 7, 8); fill(c, "#120B08")
            ell(c, ix + 4, iy - 6, 4.5, 4.5); fill(c, "#FFFFFF")
            # веко
            c.new_path(); c.arc(ex, ey + (6 if mood == "sad" else 0), rx + 1, PI * 1.1, PI * 1.9); stroke(c, "#2A1A16", 5 if not P.get("lashes") else 7)
            if mood == "sad":
                c.save(); ell(c, ex, ey, rx + 1, ry + 1); c.clip(); c.rectangle(ex - 30, ey - 40, 60, 30); fill(c, skin); c.restore()
                c.move_to(ex - rx, ey - 10); c.line_to(ex + rx, ey - 10); stroke(c, "#2A1A16", 4)
            if P.get("lashes"):
                c.move_to(ex + sx * rx * 0.9, ey - ry * 0.55); c.line_to(ex + sx * (rx + 10), ey - ry * 0.95); stroke(c, "#2A1A16", 4)
        if P.get("glasses"): ell(c, ex, ey, 33, 31); stroke(c, "#2B2B2B", 6)
        # брови
        by = {"neutral": (-42, -44), "sad": (-34, -56), "happy": (-50, -54), "shock": (-62, -64)}[mood]
        c.move_to(sx * 64, by[0]); c.curve_to(sx * 48, by[0] - 8, sx * 30, by[1] - 6, sx * 16, by[1]); stroke(c, hair, 10)
    if P.get("glasses"): c.move_to(-8, 2); c.line_to(8, 2); stroke(c, "#2B2B2B", 6)
    for sx in (-1, 1): ell(c, sx * 66, 40, 19, 11); fill(c, "#F28B82", 0.35)
    ell(c, 0, 26, 14, 10); fill(c, mix(skin, "#000000", 0.14)); ell(c, -4, 23, 5, 3); fill(c, "#FFFFFF", 0.35)
    if P.get("mustache"):
        c.move_to(-34, 47); c.curve_to(-20, 33, -4, 36, 0, 42); c.curve_to(4, 36, 20, 33, 34, 47); c.curve_to(18, 44, 6, 47, 0, 48); c.curve_to(-6, 47, -18, 44, -34, 47); fill(c, hair)
    my = 64
    if m > 0.06:
        rx, ry = 20 + 7 * m, 5 + 19 * m
        ell(c, 0, my, rx, ry); fill(c, "#5A1B22")
        c.save(); ell(c, 0, my, rx, ry); c.clip(); c.rectangle(-30, my - ry, 60, ry * 0.45); fill(c, "#FFFFFF"); ell(c, 0, my + ry, rx * 0.8, ry * 0.6); fill(c, "#E2727E"); c.restore()
    elif mood == "shock":
        ell(c, 0, my + 4, 11, 14); fill(c, "#5A1B22")
    elif mood == "sad":
        c.new_path(); c.arc(0, my + 26, 24, PI * 1.2, PI * 1.8); stroke(c, "#7A3B2E", 6)
    else:
        w = 28 if mood == "happy" else 22
        c.new_path(); c.arc(0, my - 22, w, PI * 0.22, PI * 0.78); stroke(c, "#C94B5B" if P.get("lashes") else "#7A3B2E", 8 if P.get("lashes") else 6)
        if mood == "happy":
            c.move_to(-w * 0.62, my - 22 + w * 0.78); c.curve_to(-10, my + 18, 10, my + 18, w * 0.62, my - 22 + w * 0.78); c.close_path(); fill(c, "#5A1B22", 0.9)
    if P.get("lashes") and m <= 0.06 and mood not in ("shock",):
        pass
    # шапка Деда Мороза
    if hat == "santa":
        sw = 8 * math.sin(tt * 3 + P["ph"])
        c.move_to(-100, -78); c.curve_to(-70, -190, 60, -230, 150 + sw, -150); c.curve_to(110, -150, 80, -120, 100, -78); c.close_path(); fill(c, "#D7263D")
        ell(c, 152 + sw, -150, 26, 26); fill(c, "#FFFFFF")
        rr(c, -114, -98, 228, 42, 21); fill(c, "#FFFFFF")
    c.restore()
    c.restore()

# ---------- фоны ----------
RND = random.Random(11)
SNOW = [(RND.uniform(0, 1), RND.uniform(0, 1), RND.uniform(0.6, 1.4), RND.uniform(0, 6)) for _ in range(90)]
def window(c, x, y, w, h, tt, day=False):
    rr(c, x - 18, y - 18, w + 36, h + 36, 16); fill(c, "#F4EEE4")
    c.save(); c.rectangle(x, y, w, h); c.clip()
    if day: lgrad(c, 0, y, 0, y + h, [(0, "#BFD9F2"), (1, "#E8F1FA")])
    else: lgrad(c, 0, y, 0, y + h, [(0, "#0E1A47"), (1, "#2D3F86")])
    c.paint()
    # дома напротив
    for i, (bx, bh) in enumerate([(0.0, 0.42), (0.24, 0.58), (0.52, 0.36), (0.72, 0.5)]):
        c.rectangle(x + bx * w, y + h * (1 - bh), w * 0.22, h * bh); fill(c, "#B8C3D3" if day else "#1B2452")
        for r in range(int(bh * 9)):
            for q in range(3):
                lit = (not day) and ((i * 7 + r * 3 + q) % 4 != 0)
                c.rectangle(x + bx * w + 14 + q * w * 0.065, y + h * (1 - bh) + 18 + r * 34, 14, 18); fill(c, "#FFD27A" if lit else ("#9AAABD" if day else "#2C376B"))
    if not day:
        ell(c, x + w * 0.8, y + h * 0.17, 34, 34); fill(c, "#FFF4CC")
        for k in range(2):  # салют
            ph = (tt + k * 1.4) % 2.8
            if ph < 1.3:
                cx, cy = x + w * (0.25 + 0.4 * k), y + h * (0.22 + 0.08 * k); r = 70 * eo(ph / 1.3); al = 1 - ph / 1.3
                for j in range(14):
                    a = j * 2 * PI / 14; c.move_to(cx + r * 0.6 * math.cos(a), cy + r * 0.6 * math.sin(a)); c.line_to(cx + r * math.cos(a), cy + r * math.sin(a))
                    stroke(c, ["#FF6B8B", "#FFD54A", "#7BE0FF"][k % 3], 5, al)
    for fx, fy, sp, ph in SNOW:
        yy = y + ((fy * h + tt * 60 * sp) % h); xx = x + fx * w + 12 * math.sin(tt * sp + ph)
        ell(c, xx, yy, 3.2 * sp, 3.2 * sp); fill(c, "#FFFFFF", 0.9)
    c.restore()
    c.rectangle(x + w / 2 - 8, y, 16, h); fill(c, "#F4EEE4"); c.rectangle(x, y + h * 0.42 - 8, w, 16); fill(c, "#F4EEE4")
    rr(c, x - 40, y + h + 14, w + 80, 26, 8); fill(c, "#E5DCCD")

def tree(c, x, y, s, tt):
    c.save(); c.translate(x, y); c.scale(s, s)
    rr(c, -22, 330, 44, 70, 6); fill(c, "#6B4226")
    for i, (w, yy) in enumerate([(170, 330), (140, 230), (105, 130), (70, 40)]):
        c.move_to(-w, yy); c.line_to(0, yy - 150); c.line_to(w, yy); c.close_path(); fill(c, ["#1F6B46", "#23784F", "#2A8659", "#319563"][i])
    rnd = random.Random(5)
    for j in range(26):
        yy = rnd.uniform(-60, 320); w = 40 + (yy + 100) * 0.38; xx = rnd.uniform(-w * 0.8, w * 0.8)
        on = 0.5 + 0.5 * math.sin(tt * 3 + j)
        col = ["#FFD54A", "#FF6B8B", "#7BE0FF", "#FFFFFF"][j % 4]
        rgrad(c, xx, yy, 22, [(0, col, 0.6 * on), (1, col, 0)]); ell(c, xx, yy, 22, 22); c.fill()
        ell(c, xx, yy, 7, 7); fill(c, col)
    c.save(); c.translate(0, -112); c.rotate(tt * 0.6)
    for k in range(10):
        r = 34 if k % 2 == 0 else 15; a = k * PI / 5
        (c.move_to if k == 0 else c.line_to)(r * math.sin(a), -r * math.cos(a))
    c.close_path(); fill(c, "#FFD54A"); c.restore()
    c.restore()

def garland(c, tt, y0=210):
    c.move_to(0, y0)
    for i in range(41): x = i * W / 40; c.line_to(x, y0 + 55 * math.sin(PI * (x % 540) / 540))
    stroke(c, "#3A5A3A", 4)
    for i in range(1, 26):
        x = i * W / 26; yy = y0 + 55 * math.sin(PI * (x % 540) / 540) + 12
        on = 0.5 + 0.5 * math.sin(tt * 4 + i * 1.7); col = ["#FF5C7A", "#FFD54A", "#5CD6FF", "#7CF29A"][i % 4]
        rgrad(c, x, yy, 26, [(0, col, 0.55 * on), (1, col, 0)]); ell(c, x, yy, 26, 26); c.fill(); ell(c, x, yy, 8, 11); fill(c, col)

def room(c, tt, mood="normal"):
    lgrad(c, 0, 0, 0, H, [(0, "#E9D6B8"), (0.7, "#D8BE96"), (1, "#C7A77B")]); c.paint()
    for i in range(0, W, 90): c.rectangle(i, 0, 3, 1230); fill(c, "#FFFFFF", 0.12)
    window(c, 250, 330, 580, 560, tt)
    for sx, x in ((-1, 150), (1, 930)):  # шторы
        c.move_to(x - 85, 280); c.line_to(x + 85, 280); c.curve_to(x + 60, 700, x + 95, 1000, x + 75, 1150); c.line_to(x - 75, 1150); c.curve_to(x - 95, 1000, x - 60, 700, x - 85, 280); c.close_path()
        lgrad(c, x - 85, 0, x + 85, 0, [(0, "#F3E3C7"), (0.5, "#FBF1DE"), (1, "#E8D2AE")]); c.fill()
    rr(c, 40, 262, 1000, 20, 10); fill(c, "#8A6A48")
    garland(c, tt, 150)
    tree(c, 905, 760, 1.05, tt)
    c.rectangle(0, 1450, W, H - 1450); lgrad(c, 0, 1450, 0, H, [(0, "#A4714A"), (1, "#7E5234")]); c.fill()
    for i in range(0, W + 200, 160): c.move_to(i, 1450); c.line_to(i - 120, H); stroke(c, "#6E4529", 3, 0.5)
    ell(c, 540, 1690, 520, 120); fill(c, "#E6E0D6"); ell(c, 540, 1690, 440, 90); stroke(c, "#C9BBA4", 6)

def sofa_back(c):
    rr(c, 50, 1000, 980, 360, 70); lgrad(c, 0, 1000, 0, 1360, [(0, "#9FB4C7"), (1, "#7F98AF")]); c.fill()
    for x in (95, 560): rr(c, x, 1040, 425, 270, 50); fill(c, "#ADC1D2")
def sofa_front(c):
    rr(c, 50, 1300, 980, 230, 46); lgrad(c, 0, 1300, 0, 1530, [(0, "#8FA6BC"), (1, "#6F89A2")]); c.fill()
    for x in (90, 555): rr(c, x, 1300, 435, 60, 26); fill(c, "#A5BACB")
    for x in (20, 900): rr(c, x, 1150, 160, 390, 60); lgrad(c, x, 0, x + 160, 0, [(0, "#9AB0C4"), (1, "#7E97AE")]); c.fill()
    rr(c, 90, 1530, 30, 40, 6); fill(c, "#5A3D28"); rr(c, 960, 1530, 30, 40, 6); fill(c, "#5A3D28")
    # подушка-акцент
    c.save(); c.translate(150, 1235); c.rotate(-0.15); rr(c, -60, -60, 120, 120, 30); fill(c, "#E5A84B"); c.restore()

def rain_cloud(c, x, y, tt):
    for dx, dy, r in [(-60, 10, 45), (-10, -15, 60), (50, 5, 48), (0, 25, 50)]: ell(c, x + dx, y + dy, r, r * 0.8); fill(c, "#8C97AD")
    for i in range(9):
        xx = x - 80 + i * 20; yy = y + 50 + ((tt * 420 + i * 37) % 120)
        c.move_to(xx, yy); c.line_to(xx - 4, yy + 22); stroke(c, "#7FB2FF", 4, 0.8)

CONF = [(RND.uniform(0, W), RND.uniform(-1.2, 0), RND.uniform(0.8, 1.3), RND.uniform(0, 6), ["#FF5C7A", "#FFD54A", "#5CD6FF", "#7CF29A", "#B983FF"][i % 5]) for i in range(80)]
def confetti(c, lt):
    for x, y0, sp, ph, col in CONF:
        y = (y0 + lt * 0.55 * sp) * H
        if 0 < y < H:
            c.save(); c.translate(x + 30 * math.sin(lt * 2 + ph), y); c.rotate(lt * 4 * sp + ph); c.rectangle(-9, -5, 18, 10); fill(c, col); c.restore()

def cafe(c, tt):
    lgrad(c, 0, 0, 0, H, [(0, "#2F5A57"), (1, "#24474A")]); c.paint()
    for i in range(0, W, 120): c.rectangle(i, 900, 4, 500); fill(c, "#FFFFFF", 0.05)
    c.rectangle(0, 880, W, 14); fill(c, "#1E3B3D")
    window(c, 300, 300, 480, 460, tt, day=True)
    for x in (140, 940):
        c.move_to(x, 0); c.line_to(x, 330); stroke(c, "#1A1A1A", 3)
        rgrad(c, x, 390, 230, [(0, "#FFD99A", 0.5), (1, "#FFD99A", 0)]); ell(c, x, 390, 230, 230); c.fill()
        c.move_to(x - 70, 400); c.curve_to(x - 60, 330, x + 60, 330, x + 70, 400); c.close_path(); fill(c, "#E9A23B")
        ell(c, x, 402, 26, 12); fill(c, "#FFF1C8")
    # полка с растением
    rr(c, 820, 860, 200, 16, 6); fill(c, "#7A5134"); rr(c, 860, 790, 70, 75, 14); fill(c, "#D9CBB6")
    for k in range(6): c.save(); c.translate(895, 795); c.rotate(-1.2 + k * 0.45); ell(c, 0, -45, 16, 46); fill(c, "#3E8E5A"); c.restore()
def cafe_table(c, tt):
    rr(c, -40, 1340, W + 80, 60, 14); fill(c, "#B07A4E"); c.rectangle(0, 1395, W, H - 1395); lgrad(c, 0, 1395, 0, H, [(0, "#7A4E31"), (1, "#5B3923")]); c.fill()
    for x, col in ((250, "#FFFFFF"), (830, "#F4D35E")):
        rr(c, x - 50, 1250, 100, 105, 22); fill(c, col); c.new_path(); c.arc(x + 58, 1300, 24, -PI / 2, PI / 2); stroke(c, col, 12)
        ell(c, x, 1255, 50, 12); fill(c, "#6B3F22")
        for k in range(3):
            ph = (tt * 0.6 + k * 0.33) % 1; yy = 1235 - ph * 120; xx = x - 20 + k * 20 + 10 * math.sin(tt * 3 + k)
            c.move_to(xx, yy + 30); c.curve_to(xx - 12, yy + 15, xx + 12, yy, xx, yy - 15); stroke(c, "#FFFFFF", 5, 0.5 * (1 - ph))

def pil_rgba_to_surf(im):
    a = np.asarray(im.convert("RGBA")).astype(np.float32); al = a[:, :, 3:4] / 255
    pm = np.concatenate([a[:, :, :3] * al, a[:, :, 3:4]], 2).astype(np.uint8)[:, :, [2, 1, 0, 3]].copy()
    return cairo.ImageSurface.create_for_data(memoryview(pm), cairo.FORMAT_ARGB32, im.width, im.height, im.width * 4), pm
_logo = Image.open("logo/eltour_green.png"); _logo = _logo.resize((1000, int(_logo.height * 1000 / _logo.width)), Image.LANCZOS)
LOGO_S, _LOGO_BUF = pil_rgba_to_surf(_logo)
def agency(c, tt):
    lgrad(c, 0, 0, 0, H, [(0, "#F3F7FB"), (1, "#E2EBF3")]); c.paint()
    c.rectangle(0, 1050, W, 400); fill(c, "#D6E2EC")
    for x0 in (60, 760):  # постеры с пляжем
        rr(c, x0 - 12, 600, 284, 344, 10); fill(c, "#FFFFFF")
        c.save(); c.rectangle(x0, 612, 260, 320); c.clip()
        lgrad(c, 0, 612, 0, 932, [(0, "#4FB9F0"), (0.5, "#BDEBFF"), (0.51, "#16B3C6"), (0.75, "#2CC7CF"), (0.76, "#F6DFA8"), (1, "#EED08E")]); c.paint()
        ell(c, x0 + 190, 680, 30, 30); fill(c, "#FFD54A")
        c.move_to(x0 + 50, 932); c.curve_to(x0 + 60, 840, x0 + 40, 780, x0 + 70, 720); stroke(c, "#7A5134", 12)
        for k in range(5): c.save(); c.translate(x0 + 70, 720); c.rotate(-2.4 + k * 0.9); ell(c, 0, -38, 12, 42); fill(c, "#2E8B57"); c.restore()
        c.restore()
    # фикус
    rr(c, 960, 1240, 90, 110, 16); fill(c, "#FFFFFF")
    for k in range(9): c.save(); c.translate(1005, 1245); c.rotate(-1.4 + k * 0.35 + 0.03 * math.sin(tt * 1.5 + k)); ell(c, 0, -110 - (k % 3) * 25, 22, 55); fill(c, "#3E8E5A"); c.restore()
def agency_desk(c, tt):
    # монитор с пляжем
    rr(c, 70, 1040, 300, 200, 14); fill(c, "#1E2430"); c.save(); rr(c, 82, 1052, 276, 176, 8); c.clip()
    lgrad(c, 0, 1052, 0, 1228, [(0, "#4FB9F0"), (0.5, "#BDEBFF"), (0.51, "#16B3C6"), (0.78, "#2CC7CF"), (0.79, "#F6DFA8"), (1, "#EED08E")]); c.paint()
    ell(c, 300, 1090, 20, 20); fill(c, "#FFD54A"); c.restore()
    rr(c, 200, 1240, 40, 70, 6); fill(c, "#2A303C"); rr(c, 150, 1300, 140, 16, 8); fill(c, "#2A303C")
    rr(c, -40, 1310, W + 80, 50, 12); fill(c, "#C99B6B"); c.rectangle(0, 1355, W, H - 1355); lgrad(c, 0, 1355, 0, H, [(0, "#FFFFFF"), (1, "#E6ECF2")]); c.fill()
    c.rectangle(0, 1355, W, 8); fill(c, "#B78A5C", 0.5)
    rr(c, 640, 1255, 130, 70, 10); fill(c, "#FFFFFF"); ell(c, 705, 1262, 55, 10); fill(c, "#6B3F22")  # чашка
    c.new_path(); c.arc(778, 1290, 18, -PI / 2, PI / 2); stroke(c, "#FFFFFF", 9)

CLOUDS = [(RND.uniform(-200, W + 200), RND.uniform(150, 1700), RND.uniform(0.5, 1.4)) for _ in range(12)]
def cloud(c, x, y, s, a=1.0):
    for dx, dy, r in [(-70, 10, 50), (-20, -20, 70), (50, 0, 60), (100, 20, 40), (10, 25, 55)]: ell(c, x + dx * s, y + dy * s, r * s, r * s * 0.85)
    fill(c, "#FFFFFF", a)
def plane_scene(c, lt):
    lgrad(c, 0, 0, 0, H, [(0, "#2F8FE0"), (0.6, "#8FD0FF"), (1, "#D9F1FF")]); c.paint()
    for x, y, s in CLOUDS:
        xx = (x - lt * 420 * s) % (W + 500) - 250; cloud(c, xx, y, s, 0.85)
    k = 0.15 * eio(lt / 2.4) + 0.85 * clamp(lt / 2.4); px, py = -420 + (W + 840) * k, 1250 - 600 * k
    for i in range(30):  # след
        tk = k - i * 0.012
        if tk < 0: break
        ell(c, -420 + (W + 840) * tk - 330, 1250 - 600 * tk + 110, 14 + i, 10 + i * 0.6); fill(c, "#FFFFFF", 0.5 * (1 - i / 30))
    c.save(); c.translate(px, py); c.rotate(-0.36); c.scale(1.6, 1.6)
    c.move_to(-60, 10); c.line_to(-150, 120); c.line_to(-90, 120); c.line_to(40, 20); c.close_path(); fill(c, "#C7D3E0")
    rr(c, -260, -46, 520, 92, 46); lgrad(c, 0, -46, 0, 46, [(0, "#FFFFFF"), (1, "#DCE5EF")]); c.fill()
    c.move_to(-250, -20); c.line_to(-300, -140); c.line_to(-220, -140); c.line_to(-160, -30); c.close_path(); fill(c, "#1E7A3E")
    c.rectangle(-240, 8, 480, 12); fill(c, "#1E7A3E")
    for i in range(9): ell(c, -130 + i * 38, -12, 9, 11); fill(c, "#3B4B6B")
    rr(c, 200, -32, 50, 30, 12); fill(c, "#3B4B6B")
    c.move_to(-40, 0); c.line_to(-110, -90); c.line_to(-70, -90); c.line_to(30, -5); c.close_path(); fill(c, "#B4C2D1")
    c.restore()

FW = [(RND.uniform(150, 930), RND.uniform(220, 650), RND.uniform(0, 3), ["#FF5C7A", "#FFD54A", "#7BE0FF", "#7CF29A", "#FFFFFF"][i % 5]) for i in range(7)]
def palm(c, x, y, s, tt, flip=1):
    c.save(); c.translate(x, y); c.scale(s * flip, s)
    sw = 0.05 * math.sin(tt * 1.3 + x)
    c.move_to(0, 0); c.curve_to(30, -250, -20, -420, 60, -560); stroke(c, "#7A5134", 34)
    for k in range(7):
        c.save(); c.translate(60, -560); c.rotate(-2.6 + k * 0.78 + sw)
        c.move_to(0, 0); c.curve_to(60, -30, 150, -20, 220, 40); c.curve_to(140, 10, 60, 20, 0, 0); fill(c, ["#1F7A4C", "#2A8C5A"][k % 2]); c.restore()
    for k in range(3): ell(c, 50 + k * 18, -545, 16, 16); fill(c, "#6B4226")
    c.restore()
def beach(c, tt):
    lgrad(c, 0, 0, 0, 1060, [(0, "#2B2F7A"), (0.45, "#C0508A"), (0.8, "#FF9A5A"), (1, "#FFD08A")]); c.paint()
    rgrad(c, 540, 1000, 300, [(0, "#FFE7A8", 0.9), (1, "#FFE7A8", 0)]); ell(c, 540, 1000, 300, 300); c.fill()
    ell(c, 540, 1010, 120, 120); fill(c, "#FFD36A")
    for x, y, ph, col in FW:  # салют
        p = (tt + ph) % 2.6
        if p < 1.4:
            r = 110 * eo(p / 1.4); a = 1 - p / 1.4
            for j in range(18):
                an = j * 2 * PI / 18; c.move_to(x + r * 0.55 * math.cos(an), y + r * 0.55 * math.sin(an) + 20 * p); c.line_to(x + r * math.cos(an), y + r * math.sin(an) + 20 * p); stroke(c, col, 5, a)
    c.rectangle(0, 1040, W, 260); lgrad(c, 0, 1040, 0, 1300, [(0, "#2C6FA8"), (1, "#22B3C2")]); c.fill()
    c.rectangle(440, 1040, 200, 200); lgrad(c, 0, 1040, 0, 1240, [(0, "#FFD36A", 0.6), (1, "#FFD36A", 0)]); c.fill()
    for i in range(6):
        yy = 1070 + i * 38
        c.move_to(0, yy)
        for x in range(0, W + 30, 30): c.line_to(x, yy + 6 * math.sin(x / 60 + tt * 2 + i))
        stroke(c, "#FFFFFF", 3, 0.25)
    c.move_to(0, 1300)
    for x in range(0, W + 30, 30): c.line_to(x, 1290 + 12 * math.sin(x / 90 + tt * 1.6))
    c.line_to(W, H); c.line_to(0, H); c.close_path(); lgrad(c, 0, 1290, 0, H, [(0, "#F4D7A1"), (1, "#E3B978")]); c.fill()
    c.move_to(0, 1300)
    for x in range(0, W + 30, 30): c.line_to(x, 1290 + 12 * math.sin(x / 90 + tt * 1.6))
    stroke(c, "#FFFFFF", 10, 0.7)
    palm(c, 70, 1500, 1.25, tt); palm(c, 1010, 1440, 1.05, tt, -1)

# ---------- субтитры и подписи (PIL) ----------
FS = F("SemiBold", 50)
def wrap(d, txt, font, maxw):
    out, line = [], ""
    for w in txt.split(" "):
        tt_ = (line + " " + w).strip()
        if d.textlength(tt_, font=font) > maxw and line: out.append(line); line = w
        else: line = tt_
    out.append(line); return out
_cache = {}
def text_layer(txt, font, maxw=880, fill=(255, 255, 255)):
    key = (txt, id(font))
    if key in _cache: return _cache[key]
    d = ImageDraw.Draw(Image.new("L", (1, 1))); lines = wrap(d, txt, font, maxw)
    lh = int(font.size * 1.22); w = max(int(d.textlength(l, font=font)) for l in lines) + 60; h = lh * len(lines) + 50
    m = Image.new("L", (w, h), 0); dm = ImageDraw.Draw(m); st = Image.new("L", (w, h), 0); ds = ImageDraw.Draw(st)
    for i, l in enumerate(lines):
        dm.text((w / 2, 25 + i * lh), l, font=font, fill=255, anchor="ma")
        ds.text((w / 2, 25 + i * lh), l, font=font, fill=255, anchor="ma", stroke_width=5, stroke_fill=255)
    sh = st.filter(ImageFilter.GaussianBlur(10)).point(lambda v: min(255, int(v * 1.3)))
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    im.paste(Image.new("RGBA", (w, h), (0, 0, 0, 150)), (0, 0), sh)
    im.paste(Image.new("RGBA", (w, h), (18, 20, 32, 255)), (0, 0), st)
    im.paste(Image.new("RGBA", (w, h), fill + (255,)), (0, 0), m)
    _cache[key] = im; return im
def put(fr, el, cx, cy, k, dy=24):
    if k <= 0: return
    a = el.getchannel("A").point(lambda v: int(v * k)); e = el.copy(); e.putalpha(a)
    fr.alpha_composite(e, (int(cx - el.width / 2), int(cy - el.height / 2 + dy * (1 - k))))
SUBY = {"room": 1700, "room_shock": 1700, "room_sad": 1700, "room_happy": 1700, "cafe": 1640, "agency": 1640, "beach": 1720}
CAPS = [("30 декабря", 0, SC[0][2]), ("на следующий день…", SC[4][1], SC[4][1] + 2.6), ("31 декабря — летим!", SC[7][1], SC[7][2])]
FCAP = F("Medium", 44)

# ---------- сцены ----------
def cam(c, z, cx, cy): c.translate(cx, cy); c.scale(z, z); c.translate(-cx, -cy)
def zoom_in(c, lt, cx=W / 2, cy=H / 2, z0=1.06, slow=0.012):
    z = 1 + (z0 - 1) * (1 - eo(lt / 0.4)) + slow * lt
    c.translate(cx, cy); c.scale(z, z); c.translate(-cx, -cy)

def draw_room_scene(c, tt, lt, kind):
    c.save()
    if kind == "room_shock": zoom_in(c, lt, 720, 900, 1.25, 0.0); c.translate(720, 900); c.scale(1.35, 1.35); c.translate(-720, -900)
    else: zoom_in(c, lt)
    cam(c, 1.27, 540, 1120)
    room(c, tt); sofa_back(c)
    if kind == "room":
        person(c, "aigerim", 350, 920, 1.05, tt, "happy", ("front", "front"), look=(0.6, 0), hold="brochure")
        person(c, "arman", 730, 930, 1.05, tt, "neutral", ("down", "front"), look=(-0.2, 0.9), hold="phone")
    elif kind == "room_shock":
        person(c, "aigerim", 350, 920, 1.05, tt, "neutral", ("front", "front"), look=(0.8, 0), hold="brochure")
        person(c, "arman", 730, 930, 1.05, tt, "sad" if lt > 0.6 else "shock", ("down", "front"), look=(-0.6, 0.1), hold="phone")
    elif kind == "room_sad":
        person(c, "aigerim", 350, 935, 1.05, tt, "sad", ("down", "down"), look=(0, 0.7))
        person(c, "arman", 730, 945, 1.05, tt, "sad", ("down", "down"), look=(-0.5, 0.6))
    elif kind == "room_happy":
        u0 = LINE["ura"][0]; jump = abs(math.sin((tt - u0) * 7)) * 60 * clamp((tt - u0) / 0.2) if tt > u0 else 0
        person(c, "aigerim", 350, 920, 1.05, tt, "happy" if tt > LINE["8"][0] + 0.8 else "shock",
               ("up", "up") if tt > u0 - 0.1 else ("down", "down"), look=(0.7, 0), dy=-jump, wave=1)
        person(c, "arman", 730, 925, 1.05, tt, "happy", ("front", "front"), look=(-0.6, 0), hold="tickets")
    sofa_front(c)
    if kind == "room_sad":
        rain_cloud(c, 730, 600, tt)
        c.rectangle(0, 0, W, H); fill(c, "#1B2A5A", 0.22)
    if kind == "room_happy" and tt > LINE["ura"][0] - 0.1: confetti(c, tt - LINE["ura"][0] + 0.1)
    c.restore()

PHONE_BG = None
def draw_phone(c, tt, lt):
    c.set_source_surface(PHONE_BG[0], 0, 0); c.paint()
    dy = 10 * math.sin(lt * 2.2); z = 1 + 0.05 * (1 - eo(lt / 0.35))
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2 + dy)
    ell(c, 560, 1820, 330, 330); fill(c, "#E2AA80")
    rr(c, 200, 230, 680, 1420, 90); fill(c, "#121318"); rr(c, 222, 252, 636, 1376, 72); fill(c, "#F2F5FA")
    rr(c, 470, 272, 140, 34, 17); fill(c, "#121318")
    for i in range(4):
        y = 520 + i * 270; rr(c, 250, y, 580, 240, 26); fill(c, "#FFFFFF")
        c.save(); rr(c, 268, y + 18, 190, 204, 18); c.clip()
        lgrad(c, 0, y + 18, 0, y + 222, [(0, ["#4FB9F0", "#F2B05E", "#57C3F2", "#F7C46B"][i]), (0.55, "#BDEBFF"), (0.56, "#16B3C6"), (0.8, "#2CC7CF"), (0.81, "#F6DFA8"), (1, "#EED08E")]); c.paint(); c.restore()
        rr(c, 480, y + 150, 150, 18, 9); fill(c, "#D9DEE6")
    for sx, sy in [(212, 800), (212, 980), (865, 760), (865, 940), (865, 1120)]:  # пальцы
        ell(c, sx, sy, 42, 70); fill(c, "#E2AA80")
    c.restore()
    return dy, z

def draw_cafe(c, tt, lt):
    c.save(); zoom_in(c, lt); cam(c, 1.3, 540, 1150); cafe(c, tt)
    shows = tt > LINE["5"][0] + 0.5
    person(c, "arman", 300, 1010, 1.0, tt, "sad" if tt < LINE["5"][0] + 1.2 else "shock", ("table", "table"), look=(0.7 if tt > LINE["5"][0] else 0.2, 0.4 if tt < LINE["5"][0] else 0))
    person(c, "friend", 780, 1000, 1.0, tt, "happy", ("show" if shows else "table", "table"), look=(-0.7, 0), hold="phone_show" if shows else None)
    cafe_table(c, tt); c.restore()

def draw_agency(c, tt, lt):
    c.save(); zoom_in(c, lt); cam(c, 1.25, 540, 1000); agency(c, tt)
    lw = 640; lh = LOGO_S.get_height() * lw / LOGO_S.get_width()
    c.save(); c.translate(540 - lw / 2, 450 - lh / 2); c.scale(lw / LOGO_S.get_width(), lw / LOGO_S.get_width()); c.set_source_surface(LOGO_S, 0, 0); c.paint(); c.restore()
    found = tt > LINE["7"][0] + 0.2; joy = tt > LINE["7"][1] - 0.4
    person(c, "arman", 410, 1000, 1.0, tt, "happy" if joy else ("neutral" if tt < LINE["7"][0] else "shock"),
           ("up", "up") if joy else ("table", "table"), look=(0.8, 0), wave=1)
    person(c, "aigul", 790, 990, 1.0, tt, "happy", ("table", "out" if found else "table"), look=(-0.8, 0))
    agency_desk(c, tt); c.restore()

def draw_beach(c, tt, lt):
    c.save(); zoom_in(c, lt, z0=1.08); cam(c, 1.15, 540, 1250); beach(c, tt)
    b = 4 * math.sin(tt * 3)
    person(c, "aigerim", 390, 900, 0.82, tt, "happy", ("raise", "down"), look=(0.6, 0), hold="coconut", hat="santa", legs=True,
           outfit=dict(shirt="#FF6F61", skirt="#FF6F61", flowers=None), dy=b)
    person(c, "arman", 700, 905, 0.82, tt, "happy", ("down", "raise"), look=(-0.6, 0), hold="coconut", hat="santa", legs=True,
           outfit=dict(shirt="#19A7A0", hawaii=True, shorts="#F2A541"), dy=-b)
    c.restore()

# ---------- звук ----------
def sfx_track():
    a = np.zeros(int(SR * (DUR + 0.5)), np.float32)
    def add(t0, s, g=1.0):
        i = int(t0 * SR); s = (s * g).astype(np.float32); a[i:i + len(s)] += s[:max(0, len(a) - i)]
    tt = lambda d: np.arange(int(SR * d)) / SR
    rng = np.random.default_rng(1)
    def whoosh(d=0.45):
        n = rng.standard_normal(int(SR * d)); x = tt(d); env = np.sin(np.pi * x / d) ** 2
        f = np.cumsum(n); f -= np.convolve(f, np.ones(200) / 200, "same"); return f / np.abs(f).max() * env
    def thud():
        x = tt(0.35); return np.sin(2 * np.pi * (60 + 90 * np.exp(-x * 25)) * x) * np.exp(-x * 12) + 0.3 * rng.standard_normal(len(x)) * np.exp(-x * 60)
    def ding():
        x = tt(1.2); return (np.sin(2 * np.pi * 1318 * x) + 0.6 * np.sin(2 * np.pi * 1976 * x)) * np.exp(-x * 4)
    def pop():
        x = tt(0.12); return np.sin(2 * np.pi * (300 + 900 * np.exp(-x * 40)) * x) * np.exp(-x * 30)
    for k, (a0, b0) in LINE.items(): add(a0, V[k], 1.0)
    for name, s0, s1 in SC[1:]: add(max(0, s0 - 0.2), whoosh(), 0.12)
    for st in STAMPS: add(st, thud(), 0.55)
    add(DING, ding(), 0.25)
    add(LINE["7"][0] + 0.05, ding(), 0.2)
    u = LINE["ura"][0]
    for i in range(12): add(u + i * 0.07, pop(), 0.12)
    p0 = SC[7][1]; add(p0, np.concatenate([whoosh(2.2)]), 0.35)
    jet = rng.standard_normal(int(SR * 2.4)); jet = np.convolve(jet, np.ones(60) / 60, "same"); add(p0, jet / np.abs(jet).max() * np.sin(np.pi * tt(2.4) / 2.4), 0.12)
    b0 = SC[8][1]  # волны + хлопки салюта
    wv = rng.standard_normal(int(SR * (DUR - b0))); wv = np.convolve(wv, np.ones(400) / 400, "same"); x = tt(DUR - b0)
    add(b0, wv / np.abs(wv).max() * (0.6 + 0.4 * np.sin(2 * np.pi * x / 3.5)), 0.18)
    for x, y, ph, col in FW:
        t0 = b0 + ((-ph) % 2.6)
        while t0 < DUR: add(t0, pop(), 0.05); t0 += 2.6
    # тихая новогодняя «музыкальная шкатулка» под домашними сценами
    notes = [659, 659, 659, 0, 659, 659, 659, 0, 659, 784, 523, 587, 659, 0, 0, 0]
    for k in range(int(SC[6][2] / 0.32)):
        f = notes[k % len(notes)]
        if f and not (SC[3][1] < k * 0.32 < SC[3][2]): add(k * 0.32, np.sin(2 * np.pi * f * tt(0.5)) * np.exp(-tt(0.5) * 7), 0.035)
    return a

# ---------- рендер ----------
def main():
    global PHONE_BG
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
    room(c, 0); sofa_back(c); sofa_front(c)
    bg = surf_to_pil(s).filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * 0.75)); PHONE_BG = pil_to_surf(bg)
    os.makedirs("out", exist_ok=True)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "out/cartoon_body.mp4"], stdin=subprocess.PIPE)
    N = int(DUR * FPS); stamp_imgs = {}
    for i in range(N):
        tt = i / FPS; sc = next(x for x in SC if x[1] <= tt < x[2]) if tt < SC[-1][2] else SC[-1]
        name, s0, s1 = sc; lt = tt - s0
        c.save(); c.set_source_rgb(0, 0, 0); c.paint()
        phone_dy = 0
        if name.startswith("room"): draw_room_scene(c, tt, lt, name)
        elif name == "phone": phone_dy, pz = draw_phone(c, tt, lt)
        elif name == "cafe": draw_cafe(c, tt, lt)
        elif name == "agency": draw_agency(c, tt, lt)
        elif name == "plane": plane_scene(c, lt)
        elif name == "beach": draw_beach(c, tt, lt)
        c.restore(); s.flush()
        fr = surf_to_pil(s).convert("RGBA")
        if name == "phone":
            d = ImageDraw.Draw(fr); oy = phone_dy
            d.text((540, 360 + oy), "Туры на Новый год", font=F("Bold", 46), fill=(20, 24, 33), anchor="ma")
            d.text((540, 425 + oy), "вылет 30–31 декабря · 2 взрослых", font=F("Medium", 28), fill=(120, 128, 140), anchor="ma")
            for k, nm in enumerate(["Турция", "Египет", "Таиланд", "ОАЭ"]):
                y = 520 + k * 270 + oy
                d.text((480, y + 40), nm, font=F("Bold", 44), fill=(20, 24, 33)); d.text((480, y + 100), "7 ночей", font=F("Medium", 30), fill=(120, 128, 140))
                ks = (tt - STAMPS[k]) / 0.16
                if ks > 0:
                    if k not in stamp_imgs:
                        st = Image.new("RGBA", (520, 170), (0, 0, 0, 0)); ds = ImageDraw.Draw(st)
                        ds.rounded_rectangle((10, 10, 510, 160), 22, outline=(220, 38, 52, 255), width=12)
                        ds.text((260, 85), "МЕСТ НЕТ", font=F("Black", 84), fill=(220, 38, 52, 255), anchor="mm")
                        stamp_imgs[k] = st.rotate(-10 + 6 * k, expand=True, resample=Image.BICUBIC)
                    sc_ = 1 + 1.2 * (1 - eo(ks)); im = stamp_imgs[k]
                    im = im.resize((int(im.width * sc_ * 0.62), int(im.height * sc_ * 0.62)))
                    a = im.getchannel("A").point(lambda v: int(v * clamp(ks) * 0.92)); im.putalpha(a)
                    fr.alpha_composite(im, (650 - im.width // 2, int(y + 165 - im.height // 2)))
        # подписи
        for txt, a0, a1 in CAPS:
            if a0 <= tt < a1 + 0.3:
                k = eo((tt - a0 - 0.15) / 0.4) * (1 - eo((tt - a1) / 0.3))
                put(fr, text_layer(txt, FCAP), W / 2, 300, k, 0)
        for k, (a0, b0) in LINE.items():
            if a0 - 0.05 <= tt < b0 + 0.15:
                kk = eo((tt - a0 + 0.05) / 0.18) * (1 - eo((tt - b0 - 0.05) / 0.12))
                put(fr, text_layer(SUB[k], FS), W / 2, SUBY.get(name, 1700), kk, 14)
        enc.stdin.write(fr.convert("RGB").tobytes())
        if i % 150 == 0: print(f"{i}/{N}", flush=True)
    enc.stdin.close(); enc.wait()
    a = sfx_track(); np.clip(a, -1, 1).astype(np.float32).tofile("out/cartoon_body.f32")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "out/cartoon_body.mp4", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "out/cartoon_body.f32",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest", "out/cartoon_body_a.mp4"], check=True)
    # склейка с заставкой + громкость
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "out/cartoon_body_a.mp4", "-i", "out/outro.mp4", "-filter_complex",
                    "[1:a]aresample=48000,aformat=channel_layouts=stereo[oa];[0:v][0:a][1:v][oa]concat=n=2:v=1:a=1[v][a];[a]loudnorm=I=-14:TP=-1.5[an]",
                    "-map", "[v]", "-map", "[an]", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "out/eltour_cartoon_v1.mp4"], check=True)
    print("ok")

if __name__ == "__main__":
    main()
