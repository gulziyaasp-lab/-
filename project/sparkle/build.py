#!/usr/bin/env python3
"""Новогоднее поздравление Eltour: блёстки на сертификатах + динамичный монтаж
(наезды на ключевых словах, вспышка на переходе, заголовки, звуки). python3 build.py [--sheet]"""
import sys, os, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src/in.mov")
OUT = os.path.join(HERE, "out/eltour_ny_v2.mp4")
SHEET = "--sheet" in sys.argv
W, H, FPS = 1080, 1920, 30
NFR = 603; SRC_DUR = NFR / FPS; ENDC = 1.8; TOTAL = SRC_DUR + ENDC

BLUE = (24, 112, 255); BLUE2 = (64, 150, 255); NAVY = (12, 28, 64); WHITE = (255, 255, 255)
FD = "/usr/share/fonts/opentype/inter/"
_fc = {}
def F(w, s):
    k = (w, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(FD + f"Inter-{w}.otf", s)
    return _fc[k]

# ---------- примитивы графики ----------
def text_img(txt, font, fill, squeeze=1.0, track=0):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    if track:
        ws = [d.textlength(c, font=font) + track for c in txt]; w = int(sum(ws) - track) + 4
    else:
        w = int(d.textlength(txt, font=font)) + 4
    asc, desc = font.getmetrics()
    im = Image.new("RGBA", (w, asc + desc), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    if track:
        x = 0
        for c, cw in zip(txt, ws): dd.text((x, 0), c, font=font, fill=fill); x += cw
    else:
        dd.text((0, 0), txt, font=font, fill=fill)
    bb = im.getbbox(); im = im.crop((bb[0], 0, bb[2], asc + desc))
    # обрезка по высоте капса
    cap = font.getbbox("Н"); top = min(cap[1], font.getbbox(txt)[1])
    im = im.crop((0, top - 2, im.width, cap[3] + max(2, int(desc * 0.15)) + (font.size // 6 if any(c in txt for c in "уйрдцщф,") else 0)))
    if squeeze != 1.0:
        im = im.resize((max(1, int(im.width * squeeze)), im.height), Image.LANCZOS)
    return im

def pad(im, p):
    o = Image.new("RGBA", (im.width + 2 * p, im.height + 2 * p), (0, 0, 0, 0)); o.alpha_composite(im, (p, p)); return o

def shadowed(im, r=14, a=110, dy=6, col=(0, 0, 0)):
    p = r * 3; im = pad(im, p)
    sh = Image.new("RGBA", im.size, col + (0,)); al = im.getchannel("A").point(lambda v: v * a // 255)
    sh.putalpha(al); sh = sh.filter(ImageFilter.GaussianBlur(r))
    o = Image.new("RGBA", im.size, (0, 0, 0, 0)); o.alpha_composite(sh, (0, dy)); o.alpha_composite(im); return o

def big(txt, size=176, fill=WHITE, shadow=True, maxw=880):
    while True:
        im = text_img(txt.upper(), F("Black", size), fill, squeeze=0.80, track=-int(size * 0.02))
        if im.width <= maxw: break
        size -= 6
    return shadowed(im, 16, 120 if fill == WHITE else 70, 6, (0, 0, 0) if fill == WHITE else (10, 40, 120)) if shadow else pad(im, 40)

def small(txt, size=50, fill=WHITE, w="SemiBold", shadow=True):
    im = text_img(txt, F(w, size), fill)
    if not shadow: return pad(im, 30)
    a = shadowed(im, 12, 210, 3); b = shadowed(im, 3, 170, 1)
    a.alpha_composite(b, ((a.width - b.width) // 2, (a.height - b.height) // 2)); return a

def pill(txt, size=44, bg=BLUE, fg=WHITE, w="Bold", px=30, py=16, border=None, shadow=True):
    t = text_img(txt, F(w, size), fg)
    bw, bh = t.width + 2 * px, t.height + 2 * py
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), bh // 2 if bh < 110 else 44, fill=bg, outline=border, width=3 if border else 0)
    im.alpha_composite(t, (px, py))
    return shadowed(im, 18, 90, 8, (10, 50, 140)) if shadow else pad(im, 40)

# ---------- анимация элементов ----------
def ease_out(p): return 1 - (1 - p) ** 3
def back_out(p, s=2.2): p -= 1; return 1 + (s + 1) * p ** 3 + s * p ** 2

class El:
    def __init__(s, img, cx, cy, t0, t1, anim="blur", dur=0.30, maker=None, mk_t=None):
        s.img, s.cx, s.cy, s.t0, s.t1, s.anim, s.dur, s.maker, s.mk_t = img, cx, cy, t0, t1, anim, dur, maker, mk_t; s.cnt_end = 0
    def draw(s, fr, t):
        if t < s.t0 or t >= s.t1: return
        img = s.maker(t) if s.maker else s.img
        p = min(1, (t - s.t0) / s.dur); e = ease_out(p)
        q = min(1, (s.t1 - t) / 0.16)  # выход
        sc, blur, a, dy = 1.0, 0, 1.0, 0
        if s.anim == "blur":
            sc = 1.10 - 0.10 * e; blur = 14 * (1 - e); a = min(1, p * 2.2)
        elif s.anim == "pop":
            sc = 0.55 + 0.45 * back_out(p) if p < 1 else 1.0; a = min(1, p * 3); blur = 6 * (1 - e)
        elif s.anim == "rise":
            dy = 26 * (1 - e); a = min(1, p * 2.5)
        elif s.anim == "none":
            pass
        if q < 1:
            a *= q; blur = max(blur, 8 * (1 - q)); dy -= 18 * (1 - q)
        if a <= 0.01: return
        im = img
        if sc != 1.0:
            im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BILINEAR)
        if blur > 0.4:
            im = im.filter(ImageFilter.GaussianBlur(blur))
        if a < 1:
            al = im.getchannel("A").point(lambda v: int(v * a)); im = im.copy(); im.putalpha(al)
        fr.alpha_composite(im, (int(s.cx - im.width / 2), int(s.cy - im.height / 2 + dy)))

# ---------- субтитры на лице (над головой, как в референсе) ----------
ELS = []

ELS = []
CUT = 14.0  # переход к крупному плану
def head(txt, t0, t1, cy=360, kind="b"):
    if kind == "b": im = big(txt, 140, WHITE, maxw=880)
    else:
        t_ = text_img(txt.upper(), F("Black", 120), WHITE, squeeze=0.80, track=-3)
        if t_.width > 860: t_ = t_.resize((860, int(t_.height * 860 / t_.width)), Image.LANCZOS)
        px, py = 40, 26; im = Image.new("RGBA", (t_.width + 2 * px, t_.height + 2 * py), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle((0, 0, im.width - 1, im.height - 1), 34, fill=BLUE)
        ImageDraw.Draw(im).rounded_rectangle((2, 2, im.width - 3, im.height - 3), 32, outline=(255, 255, 255, 90), width=2)
        im.alpha_composite(t_, (px, py)); im = shadowed(im, 22, 120, 12, (10, 50, 140))
    ELS.append(El(im, W / 2, cy, t0, t1, "pop" if kind == "bp" else "blur", 0.36 if kind == "bp" else 0.32))


# ---------- блёстки ----------
# ключевые точки (t, cx, cy, rx, ry, интенсивность)
TRACKS = [
    # конверт на макушке ёлки → в руках
    [(0.0, 355, 555, 120, 100, 1.0), (6.5, 355, 555, 120, 100, 1.0), (7.0, 330, 540, 130, 110, 1.0), (7.5, 450, 555, 140, 120, 1.0),
     (8.0, 465, 960, 150, 120, 0.6), (8.5, 435, 1125, 150, 120, 1.0), (9.0, 525, 1080, 160, 120, 1.0), (9.5, 450, 1020, 160, 120, 1.0),
     (10.0, 450, 1005, 160, 120, 1.0), (11.0, 450, 990, 160, 120, 1.0), (11.5, 510, 1005, 160, 120, 1.0), (13.0, 480, 1005, 160, 120, 1.0),
     (13.95, 480, 1020, 160, 120, 1.0)],
    # маленький конверт на ёлке
    [(0.0, 215, 1120, 90, 70, 0.45), (13.95, 215, 1110, 90, 70, 0.45)],
    # крупный план: конверт, потом сертификат
    [(14.0, 615, 1080, 330, 300, 1.6), (14.6, 560, 900, 380, 380, 1.6), (15.0, 450, 500, 380, 320, 1.6), (15.5, 600, 520, 340, 300, 1.6),
     (16.0, 640, 600, 330, 320, 1.6), (16.5, 700, 720, 340, 340, 1.6), (17.0, 700, 760, 340, 340, 1.6), (17.5, 520, 760, 360, 360, 1.6),
     (18.0, 580, 760, 360, 360, 1.6), (18.5, 620, 760, 360, 360, 1.6), (19.5, 620, 800, 360, 360, 1.6), (SRC_DUR, 620, 800, 360, 360, 1.6)],
]
def track_at(tr, t):
    if t < tr[0][0] or t > tr[-1][0]: return None
    for a, b in zip(tr, tr[1:]):
        if a[0] <= t <= b[0]:
            k = (t - a[0]) / max(1e-6, b[0] - a[0]); return tuple(a[i] + (b[i] - a[i]) * k for i in range(1, 6))
    return tr[-1][1:]

def glint(r):
    """четырёхлучевая звёздочка со свечением, RGBA r×r*2"""
    s = int(r * 2.4); im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = s / 2
    glow = Image.new("RGBA", (s, s), (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse((c - r * 0.55, c - r * 0.55, c + r * 0.55, c + r * 0.55), fill=(255, 225, 150, 150))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(r * 0.3)))
    for ang in (0, 90):
        L, w = r, max(1.5, r * 0.09)
        if ang == 0: d.polygon([(c - L, c), (c, c - w), (c + L, c), (c, c + w)], fill=(255, 250, 230, 255))
        else: d.polygon([(c, c - L), (c - w, c), (c, c + L), (c + w, c)], fill=(255, 250, 230, 255))
    for ang in (45, 135):
        a = math.radians(ang); L = r * 0.45; w = max(1, r * 0.05)
        d.line((c - L * math.cos(a), c - L * math.sin(a), c + L * math.cos(a), c + L * math.sin(a)), fill=(255, 240, 200, 200), width=int(w) + 1)
    d.ellipse((c - r * 0.12, c - r * 0.12, c + r * 0.12, c + r * 0.12), fill=(255, 255, 255, 255))
    return im
GL = {r: glint(r) for r in range(8, 61, 2)}

rng = np.random.default_rng(7)
PARTS = []  # (t0, life, track_idx, u, v, size, drift)
for ti, tr in enumerate(TRACKS):
    t = tr[0][0]
    while t < tr[-1][0]:
        p = track_at(tr, t); rate = 16 * p[4]
        t += rng.exponential(1 / rate)
        ang = rng.uniform(0, 2 * math.pi); rr = math.sqrt(rng.uniform(0, 1))
        PARTS.append((t, rng.uniform(0.45, 0.95), ti, rr * math.cos(ang), rr * math.sin(ang),
                      rng.uniform(14, 34) * (1.35 if ti == 2 else 1.0) * (0.8 if ti == 1 else 1.0), rng.uniform(-50, -20)))
# мелкая «пыльца»
DUST = [(rng.uniform(0, SRC_DUR), rng.uniform(0.6, 1.3), int(rng.integers(0, 3)), *(lambda a, r: (r * math.cos(a), r * math.sin(a)))(rng.uniform(0, 6.28), math.sqrt(rng.uniform(0, 1.3))), rng.uniform(2, 5))
        for _ in range(900)]

def sparkles(fr, t):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for (t0, life, ti, u, v, sz) in DUST:
        if not (t0 <= t < t0 + life): continue
        p = track_at(TRACKS[ti], t)
        if p is None: continue
        k = (t - t0) / life; a = math.sin(math.pi * k) * (0.9 if ti == 2 else 0.7)
        x, y = p[0] + u * p[2], p[1] + v * p[3] - 30 * k
        d.ellipse((x - sz / 2, y - sz / 2, x + sz / 2, y + sz / 2), fill=(255, 236, 180, int(255 * a)))
    lay = lay.filter(ImageFilter.GaussianBlur(0.8))
    for (t0, life, ti, u, v, sz, dr) in PARTS:
        if not (t0 <= t < t0 + life): continue
        p = track_at(TRACKS[ti], t)
        if p is None: continue
        k = (t - t0) / life; s = math.sin(math.pi * k) ** 1.5
        r = int(max(8, min(60, sz * s)) // 2 * 2)
        if s < 0.12: continue
        g = GL[r].rotate(k * 40, resample=Image.BICUBIC)
        if p[4] < 1: g = g.copy(); g.putalpha(g.getchannel("A").point(lambda q, m=p[4]: int(q * m)))
        x, y = p[0] + u * p[2], p[1] + v * p[3] + dr * k
        lay.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
    # «аддитивно»: подсвечиваем экраном
    base = np.asarray(fr.convert("RGB")).astype(np.float32); L = np.asarray(lay).astype(np.float32)
    al = L[..., 3:4] / 255.0; col = L[..., :3]
    out = 255 - (255 - base) * (1 - col / 255.0 * al)  # screen
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")

# ---------- камера: джамп-каты общий/крупный + плавные наезды ----------
# (t, z, cx, cy) — с момента t кадр резко (джамп-кат) встаёт в эту крупность, потом медленно наезжает
SHOTS = [(0.00, 1.00, 560, 900), (1.92, 1.22, 700, 760), (2.84, 1.00, 560, 900), (3.92, 1.25, 720, 760),
         (5.51, 1.08, 600, 860), (6.40, 1.00, 540, 900), (7.95, 1.18, 640, 860), (9.50, 1.06, 560, 900),
         (10.02, 1.28, 560, 880), (11.42, 1.00, 560, 900), (12.90, 1.20, 640, 840),
         (CUT, 1.00, 540, 900), (15.62, 1.12, 560, 760), (17.37, 1.00, 560, 900), (18.85, 1.10, 600, 820)]
def cam(t):
    sh = [s for s in SHOTS if s[0] <= t][-1]
    dt = t - sh[0]
    z = sh[1] + 0.022 * dt + 0.035 * (1 - ease_out(min(1, dt / 0.22)))  # лёгкий «толчок» на склейке
    # мягкое «дыхание» камеры
    return z, sh[2] + 6 * math.sin(t * 1.3), sh[3] + 5 * math.sin(t * 1.1 + 1)

def apply_zoom(im, z, cx, cy):
    if z <= 1.001: return im.copy()
    cw, ch = W / z, H / z
    x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, cy - ch / 2), H - ch)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))

def zoom_blur(im, z, cx, cy, amt, n=6):
    acc = np.zeros((H, W, 3), np.float32)
    for k in range(n):
        acc += np.asarray(apply_zoom(im, z * (1 + amt * k / n), cx, cy).convert("RGB"), np.float32)
    return Image.fromarray((acc / n).astype(np.uint8))

TR_IN, TR_OUT = 0.18, 0.22  # переход с зум-размытием
def camera(src, t):
    z, cx, cy = cam(t)
    if CUT - TR_IN <= t < CUT:
        k = (t - CUT + TR_IN) / TR_IN; return zoom_blur(src, z * (1 + 0.45 * k ** 2), cx, cy, 0.10 * k)
    if CUT <= t < CUT + TR_OUT:
        k = 1 - (t - CUT) / TR_OUT; return zoom_blur(src, z * (1 + 0.35 * k ** 2), cx, cy, 0.10 * k)
    return apply_zoom(src, z, cx, cy)

def flash(fr, t):
    if CUT - 0.06 <= t < CUT + 0.20:
        a = (t - CUT + 0.06) / 0.06 if t < CUT else 1 - (t - CUT) / 0.20
        return Image.blend(fr, Image.new("RGB", (W, H), (255, 248, 236)), max(0, min(1, a)) * 0.7)
    return fr

# ---------- снег ----------
SNOW = [(rng.uniform(0, W), rng.uniform(-H, H), rng.uniform(2, 7), rng.uniform(60, 160), rng.uniform(0, 6.28), rng.uniform(0.35, 0.85)) for _ in range(140)]
def snow(fr, t):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for x0, y0, r, v, ph, a in SNOW:
        y = (y0 + v * t * (r / 4)) % (H + 40) - 20; x = x0 + 25 * math.sin(t * 0.9 + ph)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(255 * a)))
    lay = lay.filter(ImageFilter.GaussianBlur(1.6))
    fr = fr.convert("RGBA"); fr.alpha_composite(lay); return fr.convert("RGB")

# ---------- концовка: логотип с блёстками ----------
LOGO = Image.open(os.path.join(HERE, "../cartoon/logo/eltour_white.png")).convert("RGBA")
LAST = None
END_PARTS = [(rng.uniform(0, 1.2), rng.uniform(0.5, 0.9), rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(16, 40)) for _ in range(45)]
def end_card(t):
    lt = t - SRC_DUR
    bg = LAST.filter(ImageFilter.GaussianBlur(18))
    bg = Image.blend(bg, Image.new("RGB", (W, H), (8, 12, 26)), 0.62).convert("RGBA")
    p = ease_out(min(1, lt / 0.6)); sc = 0.85 + 0.15 * back_out(min(1, lt / 0.6)) if lt < 0.6 else 1.0
    lw = int(620 * sc); lg = LOGO.resize((lw, int(LOGO.height * lw / LOGO.width)), Image.LANCZOS)
    if p < 1: lg.putalpha(lg.getchannel("A").point(lambda v: int(v * p)))
    bg.alpha_composite(lg, ((W - lg.width) // 2, (H - lg.height) // 2))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for t0, life, u, v, sz in END_PARTS:
        if not (t0 <= lt < t0 + life): continue
        k = (lt - t0) / life; s = math.sin(math.pi * k) ** 1.5; r = int(max(8, min(60, sz * s)) // 2 * 2)
        if s < 0.12: continue
        g = GL[r]; x = W / 2 + u * 360; y = H / 2 + v * 130
        lay.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
    bg.alpha_composite(lay)
    fade = min(1, (TOTAL - t) / 0.35)
    out = bg.convert("RGB")
    return out if fade >= 1 else Image.blend(Image.new("RGB", (W, H)), out, max(0, fade))

def render_frame(src, t):
    if t >= SRC_DUR: return snow(end_card(t), t)
    s = sparkles(src.convert("RGBA"), t).convert("RGB")
    fr = camera(s, t)
    return flash(snow(fr, t), t)

def reader(path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield Image.frombuffer("RGB", (W, H), b)

def frames():
    global LAST
    i = 0
    for im in reader(SRC):
        if i / FPS < 19.2: LAST = im   # до затемнения оригинала
        yield i, im; i += 1
    while i / FPS < TOTAL:
        yield i, LAST; i += 1

def sfx(path):
    sr = 48000; n = int(TOTAL * sr) + sr; a = np.zeros(n, np.float32); r = np.random.default_rng(3)
    def add(t, sig, g):
        s = int(t * sr); e = min(n, s + len(sig)); a[s:e] += sig[: e - s] * g
    def bell(f, d=1.2):
        m = int(d * sr); tt = np.arange(m) / sr
        return (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt * 6)) * np.exp(-tt * 4.5)
    def chime(t, g):
        for i, f in enumerate([2093, 2637, 3136, 4186]):
            add(t + i * 0.06, bell(f).astype(np.float32), g * (0.9 - 0.12 * i))
    def whoosh(d=0.5):
        m = int(d * sr); x = r.standard_normal(m).astype(np.float32); env = np.sin(np.linspace(0, np.pi, m)) ** 2
        y = np.convolve(x, np.ones(18) / 18, "same") - np.convolve(x, np.ones(90) / 90, "same")
        return (y * env / (np.abs(y).max() + 1e-6)).astype(np.float32)
    db = lambda x: 10 ** (x / 20)
    chime(0.3, db(-30)); chime(6.9, db(-31)); chime(CUT + 0.05, db(-27)); chime(SRC_DUR + 0.05, db(-24))
    add(CUT - 0.35, whoosh(0.55), db(-21)); add(SRC_DUR - 0.25, whoosh(0.45), db(-26))
    for s_ in SHOTS[1:]:
        if s_[0] != CUT: add(s_[0] - 0.02, whoosh(0.16), db(-36))
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    if SHEET:
        want = [float(x) for x in os.environ["TIMES"].split(",")]
        fidx = {int(round(x * FPS)): x for x in want}; shots = []
        for i, im in frames():
            if i in fidx: shots.append(render_frame(im, i / FPS).resize((360, 640)))
            if i > max(fidx): break
        cols = 6; rows = (len(shots) + cols - 1) // cols
        sh = Image.new("RGB", (cols * 360, rows * 640))
        for k, s in enumerate(shots): sh.paste(s, ((k % cols) * 360, (k // cols) * 640))
        sh.save(os.path.join(HERE, "out/sheet.jpg"), quality=88); print("sheet ok"); sys.exit()
    tmpv = OUT + ".video.mp4"; sfxw = os.path.join(HERE, "out/sfx.wav"); sfx(sfxw)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", tmpv], stdin=subprocess.PIPE)
    for i, im in frames():
        enc.stdin.write(render_frame(im, i / FPS).tobytes())
        if i % 150 == 0: print("frame", i, flush=True)
    enc.stdin.close(); enc.wait()
    mus = os.path.join(HERE, "src/music.mp3")
    fc = (f"[0:a]aresample=48000,loudnorm=I=-15:TP=-2:LRA=9,apad=pad_dur={ENDC + 0.2}[v];"
          f"[1:a]aresample=48000,atrim=0:{TOTAL:.3f},afade=t=in:d=0.4,afade=t=out:st={TOTAL - 1.0:.3f}:d=1.0,volume=0.16[m0];"
          "[v]asplit[v1][vk];[m0][vk]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=300[m];"
          "[2:a]aresample=48000[s];[v1][m][s]amix=inputs=3:normalize=0:duration=first,"
          f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,atrim=0:{TOTAL:.3f}[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-i", mus, "-i", sfxw, "-i", tmpv, "-filter_complex", fc,
                    "-map", "3:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-t", f"{TOTAL:.3f}", OUT], check=True)
    os.remove(tmpv); print("OK", OUT)
