#!/usr/bin/env python3
"""Монтаж «Куда улететь с бюджетом до 1 млн» — стиль референса: белое стекло, синие плашки,
сжатый капс с размытием→резкостью, цены вылетают с акцентом. Без музыки.
python3 build.py [out.mp4] [--sheet]"""
import sys, os, math, subprocess, wave, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = [os.path.join(HERE, "src.mov")]
OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "out/news_v1.mp4")
SHEET = "--sheet" in sys.argv
W, H, FPS = 1080, 1920, 30
N1, N2 = 1010, 0           # кадров в исходниках
O = N1 / FPS                 # старт второго клипа на таймлайне
HOLD = 0.7                   # удержание последнего кадра
TOTAL = (N1 + N2) / FPS + HOLD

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

def price_plate(val, full_w=None):
    """Синяя плашка «от 631 000 ₸». val — целое (для счётчика)."""
    num = f"{val:,}".replace(",", " ")  # тонкий пробел
    a = text_img("от", F("Bold", 76), (215, 232, 255))
    b = text_img(num, F("Black", 190), WHITE, squeeze=0.82, track=-3)
    c = text_img("₸", F("Black", 120), WHITE)
    gap = 26; px, py = 64, 44
    cw = a.width + gap + b.width + gap + c.width
    bw = full_w or cw + 2 * px; bh = b.height + 2 * py
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    # градиентная заливка плашки (сверху светлее)
    g = Image.new("RGBA", (1, bh));
    for y in range(bh):
        k = y / bh; g.putpixel((0, y), tuple(int(BLUE2[i] * (1 - k) + BLUE[i] * k) for i in range(3)) + (255,))
    g = g.resize((bw, bh)); m = Image.new("L", (bw, bh), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, bw - 1, bh - 1), 52, fill=255)
    im.paste(g, (0, 0), m)
    ImageDraw.Draw(im).rounded_rectangle((2, 2, bw - 3, bh - 3), 50, outline=(255, 255, 255, 90), width=2)
    x = (bw - cw) // 2; base = py + b.height
    im.alpha_composite(a, (x, base - a.height - 6)); x += a.width + gap
    im.alpha_composite(b, (x, py)); x += b.width + gap
    im.alpha_composite(c, (x, base - c.height))
    return shadowed(im, 30, 150, 18, (20, 70, 200))

# ---------- анимация элементов ----------
def ease_out(p): return 1 - (1 - p) ** 3
def back_out(p, s=2.2): p -= 1; return 1 + (s + 1) * p ** 3 + s * p ** 2

class El:
    def __init__(s, img, cx, cy, t0, t1, anim="blur", dur=0.30, maker=None, mk_t=None):
        s.img, s.cx, s.cy, s.t0, s.t1, s.anim, s.dur, s.maker, s.mk_t = img, cx, cy, t0, t1, anim, dur, maker, mk_t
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
def group(t0, t1, rows, y_bottom=640):
    """rows: [(kind, text, t, color)] kind: s=small, b=big, p=pill, pw=white pill"""
    imgs = []
    for kind, txt, t, col in rows:
        if kind == "s": im = small(txt, 54, col or WHITE)
        elif kind == "b": im = big(txt, 176, col or WHITE)
        elif kind == "bb": im = big(txt, 150, col or WHITE)
        elif kind == "bp":
            t_ = text_img(txt.upper(), F("Black", 132), WHITE, squeeze=0.80, track=-3)
            if t_.width > 800: t_ = t_.resize((800, int(t_.height * 800 / t_.width)), Image.LANCZOS)
            px, py = 40, 26; im = Image.new("RGBA", (t_.width + 2 * px, t_.height + 2 * py), (0, 0, 0, 0))
            ImageDraw.Draw(im).rounded_rectangle((0, 0, im.width - 1, im.height - 1), 34, fill=BLUE)
            ImageDraw.Draw(im).rounded_rectangle((2, 2, im.width - 3, im.height - 3), 32, outline=(255, 255, 255, 90), width=2)
            im.alpha_composite(t_, (px, py)); im = shadowed(im, 22, 120, 12, (10, 50, 140)); kind = "b"
            im = pad(im, 0)
        elif kind == "p": im = pill(txt, 42, BLUE, WHITE, px=26, py=13)
        else: im = pill(txt, 42, WHITE, BLUE, px=26, py=13)
        imgs.append((kind if txt not in BP else "bp", im, t))
    # раскладка снизу вверх; поля тени учитываем
    def core_h(kind, im):
        return im.height - (2 * 48 if kind in ("b", "bb") else 2 * 66 if kind == "bp" else 2 * 30 if kind == "s" else 2 * 54)
    total = sum(core_h(k, im) for k, im, _ in imgs) + 14 * (len(imgs) - 1)
    y = y_bottom - total
    for kind, im, t in imgs:
        h = core_h(kind, im); cy = y + h / 2
        ELS.append(El(im, W / 2, cy, t, t1, "pop" if kind == "bp" else "blur" if kind in ("b", "bb") else "rise", 0.36 if kind == "bp" else 0.32 if kind in ("b", "bb") else 0.22))
        if kind == "bp": ELS[-1].cnt_end = 0
        y += h + 14

BP = {"новости", "вашего тура"}
group(0.00, 1.84, [("s", "Air Astana,", 0.0, None), ("b", "вы серьёзно?", 0.70, None)])
group(1.84, 3.86, [("s", "сразу две", 1.84, None), ("bb", "замечательные", 2.50, None), ("bp", "новости", 3.34, BLUE)])
group(3.86, 5.92, [("s", "для наших", 3.86, None), ("bb", "путешественников", 4.46, None)])
group(26.55, 29.92, [("s", "так что", 26.55, None), ("bb", "путешествуйте", 27.10, None), ("s", "вместе", 28.03, None)])
group(29.92, 31.85, [("s", "а мы обязательно", 29.92, None), ("b", "поможем", 30.83, None)])
group(31.85, TOTAL + 1, [("s", "в подборе", 31.85, None), ("bp", "вашего тура", 32.45, BLUE)])

# ---------- блоки новостей (на белом стекле) ----------
FROST_IN, FROST_OUT = 5.86, 26.40
BLOCKS = []
def plate(txt, size=170):
    t = text_img(txt.upper(), F("Black", size), WHITE, squeeze=0.82, track=-3)
    if t.width > 780: t = t.resize((780, int(t.height * 780 / t.width)), Image.LANCZOS)
    px, py = 64, 44; bw, bh = t.width + 2 * px, t.height + 2 * py
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    g = Image.new("RGBA", (1, bh))
    for y in range(bh):
        k = y / bh; g.putpixel((0, y), tuple(int(BLUE2[i] * (1 - k) + BLUE[i] * k) for i in range(3)) + (255,))
    g = g.resize((bw, bh)); m = Image.new("L", (bw, bh), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, bw - 1, bh - 1), 52, fill=255)
    im.paste(g, (0, 0), m)
    ImageDraw.Draw(im).rounded_rectangle((2, 2, bw - 3, bh - 3), 50, outline=(255, 255, 255, 90), width=2)
    im.alpha_composite(t, (px, py))
    return shadowed(im, 30, 150, 18, (20, 70, 200))
def counter_plate(n_final, unit, t0, t1):
    def mk(t):
        p = min(1, max(0, (t - t0) / max(0.2, t1 - t0))); v = max(1, int(round(n_final * ease_out(p))))
        return plate(f"{v} {unit}")
    return mk
cx = W / 2
def P(t_in, t_out, n):
    BLOCKS.append((t_in, t_out))
    ELS.append(El(pill(f"новость № {n}", 40, BLUE, WHITE, px=24, py=12), cx, 572, t_in, t_out, "rise", 0.22))
def add(el, pop=False, cnt=0):
    ELS.append(el)
    if pop: ELS[-1].cnt_end = cnt

# новость 1: 5.97 – 13.2
P(5.90, 13.20, 1)
ELS.append(El(small("Air Astana", 56, NAVY, "SemiBold", shadow=False), cx, 664, 8.66, 13.20, "rise", 0.22))
ELS.append(El(big("первая новость", 250, BLUE), cx, 820, 5.97, 7.28, "blur", 0.34))
ELS.append(El(big("11 декабря", 250, BLUE), cx, 820, 7.30, 11.72, "blur", 0.34))
ELS.append(El(big("Бангкок", 250, BLUE), cx, 820, 11.74, 13.20, "blur", 0.34))
ELS.append(El(small("запускает", 50, (40, 56, 92), "Medium", shadow=False), cx, 975, 10.10, 11.74, "rise", 0.24))
ELS.append(El(small("из Астаны", 50, (40, 56, 92), "Medium", shadow=False), cx, 975, 11.76, 13.20, "rise", 0.24))
add(El(plate("прямые рейсы"), cx, 1190, 10.82, 13.20, "pop", 0.42), True, 0)
ELS.append(El(pill("с 11 декабря", 50, WHITE, BLUE, w="Bold", px=36, py=17, border=(190, 214, 255)), cx, 1400, 11.80, 13.20, "rise", 0.24))
# новость 2: 13.25 – 26.4
P(13.22, FROST_OUT + 0.12, 2)
ELS.append(El(small("направления", 56, NAVY, "SemiBold", shadow=False), cx, 636, 15.02, FROST_OUT + 0.12, "rise", 0.22))
ELS.append(El(big("вторая новость", 250, BLUE), cx, 820, 13.25, 15.68, "blur", 0.34))
ELS.append(El(big("Урумчи", 230, BLUE), cx, 790, 15.70, FROST_OUT + 0.12, "blur", 0.34))
ELS.append(El(big("и Пекин", 230, BLUE), cx, 968, 15.95, FROST_OUT + 0.12, "blur", 0.34))
ELS.append(El(small("при покупке даже", 50, (40, 56, 92), "Medium", shadow=False), cx, 1105, 16.82, FROST_OUT + 0.12, "rise", 0.24))
ELS.append(El(small("минимального тарифа", 50, (40, 56, 92), "Medium", shadow=False), cx, 1163, 18.15, FROST_OUT + 0.12, "rise", 0.24))
mk = counter_plate(2, "места багажа", 20.50, 20.80)
add(El(plate("2 места багажа"), cx, 1320, 20.50, FROST_OUT + 0.12, "pop", 0.42, maker=mk), True, 0)
ELS.append(El(pill("1-й — включён в тариф", 46, WHITE, BLUE, w="Bold", px=34, py=16, border=(190, 214, 255)), cx, 1505, 22.20, FROST_OUT + 0.12, "rise", 0.24))
add(El(pill("2-й — бесплатно", 52, BLUE, WHITE, w="Black", px=40, py=20), cx, 1605, 25.66, FROST_OUT + 0.12, "pop", 0.40), True, 0)

# ---------- фон-стекло ----------
def frost_layer(src):
    sm = src.resize((135, 240), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR)
    return Image.blend(sm.convert("RGB"), WASH, 0.80)

def make_wash():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.ones((H, W, 3), np.float32) * np.array([244, 246, 250], np.float32)
    def blob(cx, cy, r, col, k):
        d = np.exp(-(((x - cx) ** 2 + (y - cy) ** 2) / (2 * r * r)))[..., None]
        return d * k * (np.array(col, np.float32) - base)
    base += blob(120, 300, 520, (205, 222, 250), 0.8)
    base += blob(980, 1700, 600, (198, 218, 252), 0.8)
    base += blob(700, 900, 420, (255, 255, 255), 0.9)
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
WASH = make_wash()

def circle_mask(r):
    m = Image.new("L", (W // 4, H // 4), 0)
    ImageDraw.Draw(m).ellipse((W / 8 - r / 4, H / 8 - r / 4, W / 8 + r / 4, H / 8 + r / 4), fill=255)
    return m.filter(ImageFilter.GaussianBlur(2)).resize((W, H), Image.BILINEAR)

RMAX = math.hypot(W, H) / 2 + 40
def frost_amount(t):
    """возвращает (режим, радиус) — 'full', 'in', 'out' или None"""
    if t < FROST_IN or t >= FROST_OUT + 0.36: return None
    if t < FROST_IN + 0.40: return ("r", RMAX * ease_out((t - FROST_IN) / 0.40))
    if t >= FROST_OUT: return ("r", RMAX * (1 - ease_out((t - FROST_OUT) / 0.36)))
    return ("full", 0)

# индикатор 5 направлений
def dots(fr, t):
    cur = None
    for i, (a, b) in enumerate(BLOCKS):
        if a <= t < b: cur = i
    if cur is None: return
    d = ImageDraw.Draw(fr); x = W / 2 - (len(BLOCKS) - 1) * 15 - 36; y = 470
    for i in range(len(BLOCKS)):
        if i == cur:
            d.rounded_rectangle((x, y - 8, x + 72, y + 8), 8, fill=BLUE + (255,)); x += 72 + 14
        else:
            d.ellipse((x, y - 8, x + 16, y + 8), fill=(120, 160, 230, 255) if i < cur else (200, 212, 235, 255)); x += 30

# ---------- зум камеры на лице ----------
def zoom(t):
    def seg(a, b, z0, z1): return z0 + (z1 - z0) * (t - a) / (b - a)
    if t < 1.84: return seg(0, 1.84, 1.0, 1.03)
    if t < 3.86: return seg(1.84, 3.86, 1.08, 1.11)
    if t < 6.3: return seg(3.86, 6.3, 1.0, 1.04)
    if t < 26.4: return 1.0
    if t < 29.92: return seg(26.4, 29.92, 1.0, 1.04)
    if t < 31.85: return seg(29.92, 31.85, 1.09, 1.11)
    return seg(31.85, TOTAL, 1.0, 1.04)

def apply_zoom(im, z):
    if z <= 1.001: return im
    cw, ch = W / z, H / z; cx, cy = 450, 860
    x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, cy - ch * 0.43), H - ch)
    return im.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))

# ---------- кадры ----------
def reader(path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-"],
                         stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield Image.frombuffer("RGB", (W, H), b)

def grain(fr, i):
    return fr

def render_frame(src, t):
    fr = apply_zoom(src, zoom(t)).convert("RGBA")
    fa = frost_amount(t)
    if fa:
        fl = frost_layer(src).convert("RGBA")
        if fa[0] == "full": fr = fl
        else: fr.paste(fl, (0, 0), circle_mask(fa[1]))
    if fa and fa[0] == "full": dots(fr, t)
    for e in ELS: e.draw(fr, t)
    return fr.convert("RGB")

def frames():
    i = 0; last = None
    for path in SRC:
        for im in reader(path):
            last = im; yield i, im; i += 1
    for _ in range(int(HOLD * FPS)):
        yield i, last; i += 1

def sfx(path):
    sr = 48000; n = int(TOTAL * sr) + sr; a = np.zeros(n, np.float32); rng = np.random.default_rng(3)
    def add(t, sig, g):
        s = int(t * sr); e = min(n, s + len(sig)); a[s:e] += sig[: e - s] * g
    def whoosh(d=0.42):
        m = int(d * sr); x = rng.standard_normal(m).astype(np.float32)
        # плавающий фильтр: сглаживание скользящим средним разной длины
        env = np.sin(np.linspace(0, np.pi, m)) ** 2
        y = np.convolve(x, np.ones(18) / 18, "same") - np.convolve(x, np.ones(90) / 90, "same")
        return (y * env / (np.abs(y).max() + 1e-6)).astype(np.float32)
    def pop(f=880, d=0.16):
        m = int(d * sr); tt = np.arange(m) / sr
        fr = f * (1 + 0.5 * np.exp(-tt * 60))
        return (np.sin(2 * np.pi * np.cumsum(fr) / sr) * np.exp(-tt * 28)).astype(np.float32)
    def tick(d=0.03):
        m = int(d * sr); tt = np.arange(m) / sr
        return (np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt * 180)).astype(np.float32)
    db = lambda x: 10 ** (x / 20)
    add(FROST_IN - 0.05, whoosh(0.5), db(-22)); add(FROST_OUT - 0.05, whoosh(0.45), db(-23))
    for a_, b_ in BLOCKS[1:]: add(a_ - 0.08, whoosh(0.34), db(-25))
    for e in ELS:
        if e.anim == "pop":
            add(e.t0, pop(760), db(-20)); add(e.t0 + 0.02, pop(1520, 0.1), db(-28))
            k = e.t0 + 0.10
            while k < e.cnt_end - 0.05:
                add(k, tick(), db(-34)); k += 0.07
        elif e.anim == "blur" and e.img.width > 300:
            add(e.t0, tick(), db(-30))
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if SHEET:
        want = [float(x) for x in os.environ.get("TIMES", "0.3,1.0,2.9,4.5,6.6,7.2,8.0,8.6,10.1,10.9,12.9,15.6,17.0,19.8,21.8,22.8,24.5,26.2,28.3,30.0,31.6,33.5,35.0,37.3,39.0,42.6").split(",")]
        fidx = {int(round(x * FPS)): x for x in want}; shots = []
        for i, im in frames():
            if i in fidx: shots.append(render_frame(im, i / FPS).resize((270, 480)))
            if i > max(fidx): break
        cols = 7; rows = (len(shots) + cols - 1) // cols
        sh = Image.new("RGB", (cols * 270, rows * 480), (0, 0, 0))
        for k, s in enumerate(shots): sh.paste(s, ((k % cols) * 270, (k // cols) * 480))
        sh.save(os.path.join(HERE, "out/sheet.jpg"), quality=88); print("sheet ok"); sys.exit()
    tmpv = OUT + ".video.mp4"; sfxw = os.path.join(HERE, "out/sfx.wav"); sfx(sfxw)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", tmpv], stdin=subprocess.PIPE)
    for i, im in frames():
        enc.stdin.write(render_frame(im, i / FPS).tobytes())
        if i % 150 == 0: print("frame", i, flush=True)
    enc.stdin.close(); enc.wait()
    fc = (f"[0:a]highpass=f=70,afftdn=nr=8,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000,"
          f"apad=pad_dur={HOLD + 0.2}[v];[1:a]aresample=48000[s];[v][s]amix=inputs=2:normalize=0:duration=first,"
          f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,atrim=0:{TOTAL:.3f}[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC[0], "-i", sfxw, "-i", tmpv, "-filter_complex", fc,
                    "-map", "2:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-t", f"{TOTAL:.3f}", OUT], check=True)
    os.remove(tmpv); print("OK", OUT, round(TOTAL, 2))
