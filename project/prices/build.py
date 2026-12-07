#!/usr/bin/env python3
"""Монтаж «Куда улететь с бюджетом до 1 млн» — стиль референса: белое стекло, синие плашки,
сжатый капс с размытием→резкостью, цены вылетают с акцентом. Без музыки.
python3 build.py [out.mp4] [--sheet]"""
import sys, os, math, subprocess, wave, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = [os.path.join(HERE, "src1.mov"), os.path.join(HERE, "src2.mov")]
OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "out/prices_v1.mp4")
SHEET = "--sheet" in sys.argv
W, H, FPS = 1080, 1920, 30
N1, N2 = 673, 603           # кадров в исходниках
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
def group(t0, t1, rows, y_bottom=505):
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

BP = {"до 1 000 000 ₸", "подборку", "турменеджерам", "мало"}
# клип 1 — лицо
group(0.00, 1.40, [("s", "куда улететь", 0.0, None), ("b", "отдыхать", 0.70, None)])
group(1.40, 3.68, [("s", "если у вас", 1.40, None), ("p", "бюджет", 2.05, None), ("bp", "до 1 000 000 ₸", 2.55, BLUE)])
group(3.68, 4.90, [("s", "на двоих", 3.68, None), ("b", "взрослых", 4.20, None)])
group(4.90, 6.98, [("s", "давайте посмотрим", 4.90, None), ("s", "поподробнее", 5.70, None), ("bp", "подборку", 6.35, BLUE)])
# клип 2 — лицо (с O+10.15)
o = O
group(o + 10.12, o + 11.85, [("s", "цены указаны на", o + 10.12, None), ("b", "ближайшие даты", o + 10.88, None)])
group(o + 11.85, o + 13.50, [("s", "поэтому если вас", o + 11.85, None), ("bb", "заинтересовало", o + 12.68, None)])
group(o + 13.50, o + 15.50, [("p", "скорее", o + 13.48, None), ("s", "пишите нашим", o + 13.93, None), ("bp", "турменеджерам", o + 14.62, BLUE)])
group(o + 15.50, o + 16.73, [("s", "потому что", o + 15.50, None), ("b", "цены", o + 16.00, None)])
group(o + 16.73, o + 18.05, [("s", "такие долго", o + 16.73, None), ("b", "не держатся", o + 17.45, None)])
group(o + 18.05, TOTAL + 1, [("s", "так как мест на рейсе", o + 18.05, None), ("pw", "очень", o + 19.40, None), ("bp", "мало", o + 19.68, BLUE)])

# ---------- блоки направлений (на белом стекле) ----------
FROST_IN, FROST_OUT = 6.95, o + 9.98
BLOCKS = []  # (t_in, t_out) для индикатора
def block(n, t_in, t_out, name, t_name, country=None, t_country=None, desc=(), price=0, t_price=0, t_price_end=0,
          t_two=0, two="на двоих взрослых", extra_pill=None):
    BLOCKS.append((t_in, t_out))
    cx = W / 2
    row = [pill(f"№ {n}", 40, BLUE, WHITE, px=24, py=12)]
    if extra_pill: row.append(pill("новинка", 40, WHITE, BLUE, px=24, py=12, border=(190, 214, 255)))
    if len(row) == 1:
        ELS.append(El(row[0], cx, 572, t_in, t_out, "rise", 0.22))
    else:
        gap = -60; tw = sum(r.width for r in row) + gap
        x = cx - tw / 2
        for i, r in enumerate(row):
            ELS.append(El(r, x + r.width / 2, 572, t_in + 0.08 * i, t_out, "rise", 0.22)); x += r.width + gap
    if country:
        ELS.append(El(small(country, 56, NAVY, "SemiBold", shadow=False), cx, 664, t_country, t_out, "rise", 0.22))
    if extra_pill:
        ELS.append(El(big(extra_pill, 250, BLUE), cx, 820, t_in + 0.05, t_country, "blur", 0.34))
    ELS.append(El(big(name, 250, BLUE), cx, 820, t_name, t_out, "blur", 0.34))
    for txt, t, yy in desc:
        ELS.append(El(small(txt, 50, (40, 56, 92), "Medium", shadow=False), cx, yy, t, t_out, "rise", 0.24))
    # цена: вылет + счётчик
    final = price_plate(price)
    fw = final.width - 2 * 90
    def mk(t, price=price, t0=t_price, t1=t_price_end, fw=fw):
        p = min(1, max(0, (t - t0) / max(0.2, t1 - t0)))
        v = int(round(price * ease_out(p) / 1000)) * 1000
        return price_plate(v, fw)
    ELS.append(El(final, cx, 1190, t_price, t_out, "pop", 0.42, maker=mk)); ELS[-1].cnt_end = t_price_end
    ELS.append(El(pill(two, 50, WHITE, BLUE, w="Bold", px=36, py=17, border=(190, 214, 255)), cx, 1400, t_two, t_out, "rise", 0.24))

block(1, 6.98, 11.86, "Фукуок", 7.80, "Вьетнам", 7.00, [("самый бархатный сезон", 8.30, 975)],
      631000, 9.62, 10.70, 11.26, "на двоих")
block(2, 11.86, 15.98, "Пхукет", 12.45, "Таиланд", 11.88, [], 737000, 13.50, 14.60, 15.22, "на двоих")
block(3, 15.98, o + 0.0, "Египет", 16.00, None, None, [("всё ещё тепло", 16.92, 978), ("и можно загореть", 17.96, 1040)],
      593000, 19.50, 20.70, 21.36)
block(4, o + 0.0, o + 6.96, "Салала", o + 3.32, "Оман", o + 2.78, [("прямой рейс Air Astana", o + 1.25, 975)],
      781000, o + 3.93, o + 5.25, o + 5.84, extra_pill="новое направление")
block(5, o + 6.96, FROST_OUT + 0.12, "Дубай", o + 6.98, "ОАЭ", o + 6.98, [], 565000, o + 7.60, o + 8.70, o + 9.28)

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
    d = ImageDraw.Draw(fr); x = W / 2 - (4 * 30 + 72) / 2; y = 470
    for i in range(5):
        if i == cur:
            d.rounded_rectangle((x, y - 8, x + 72, y + 8), 8, fill=BLUE + (255,)); x += 72 + 14
        else:
            d.ellipse((x, y - 8, x + 16, y + 8), fill=(120, 160, 230, 255) if i < cur else (200, 212, 235, 255)); x += 30

# ---------- зум камеры на лице ----------
def zoom(t):
    def seg(a, b, z0, z1): return z0 + (z1 - z0) * (t - a) / (b - a)
    if t < 2.55: return seg(0, 2.55, 1.0, 1.03)
    if t < 4.90:
        k = ease_out(min(1, (t - 2.55) / 0.35)); return 1.03 + 0.06 * k + 0.02 * (t - 2.55) / 2.35
    if t < 7.1: return seg(4.90, 7.1, 1.0, 1.04)
    if t < o + 10.2: return 1.0
    if t < o + 13.5: return seg(o + 10.2, o + 13.5, 1.0, 1.04)
    if t < o + 15.5: return seg(o + 13.5, o + 15.5, 1.10, 1.12)
    if t < o + 18.05: return seg(o + 15.5, o + 18.05, 1.0, 1.04)
    return min(1.11, seg(o + 18.05, o + 20.1, 1.08, 1.11))

def apply_zoom(im, z):
    if z <= 1.001: return im
    cw, ch = W / z, H / z; cx, cy = 540, 820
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
    fc = (f"[0:a][1:a]concat=n=2:v=0:a=1,highpass=f=70,afftdn=nr=8,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000,"
          f"apad=pad_dur={HOLD + 0.2}[v];[2:a]aresample=48000[s];[v][s]amix=inputs=2:normalize=0:duration=first,"
          f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,atrim=0:{TOTAL:.3f}[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC[0], "-i", SRC[1], "-i", sfxw, "-i", tmpv, "-filter_complex", fc,
                    "-map", "3:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-t", f"{TOTAL:.3f}", OUT], check=True)
    os.remove(tmpv); print("OK", OUT, round(TOTAL, 2))
