#!/usr/bin/env python3
"""Париж + Рим в стиле референса (Оман): узкие заголовки, карточки веером,
синие/чёрные плашки, круговые переходы.
python3 build_ref.py out.mp4 | python3 build_ref.py sheet.jpg --sheet 1,2,3"""
import math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, SR = 1080, 1920, 30, 48000
BLUE = (30, 99, 240); BLACK = (17, 17, 20); WHITE = (255, 255, 255); INK = (20, 22, 28); GREY = (96, 104, 118)
OSW = os.path.join(HERE, "../fonts/Oswald-{}.ttf"); INTER = "/usr/share/fonts/opentype/inter/Inter-{}.otf"
_f = {}
def F(kind, size):
    k = (kind, size)
    if k not in _f:
        _f[k] = ImageFont.truetype(OSW.format(700) if kind == "osw" else INTER.format(kind), size)
    return _f[k]

def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def eo(x): x = cl(x); return 1 - (1 - x) ** 3
def eio(x): x = cl(x); return x * x * x * (x * (6 * x - 15) + 10)
def back(x, k=1.5): x = cl(x) - 1; return 1 + x * x * ((k + 1) * x + k)

# ---------- текст ----------
_tc = {}
def timg(txt, kind, size, fill, shadow=False):
    key = (txt, kind, size, fill, shadow)
    if key in _tc: return _tc[key]
    f = F(kind, size); d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, r, b = d0.textbbox((0, 0), txt, font=f); pad = 30
    im = Image.new("RGBA", (r - l + pad * 2, b - t + pad * 2), (0, 0, 0, 0))
    if shadow:
        s = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(s).text((pad - l, pad - t + 4), txt, font=f, fill=(0, 0, 0, 120))
        im.alpha_composite(s.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(im).text((pad - l, pad - t), txt, font=f, fill=fill)
    _tc[key] = (im, pad); return _tc[key]

def put(dst, im, x, y, a=1.0):
    if a <= 0.01: return
    if a < 0.999:
        im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    dst.alpha_composite(im, (int(round(x)), int(round(y))))

def blur_in(dst, im, cx, y, p, pad=0, dy=18):
    """появление: размытие → резкость + проявление (как в референсе)"""
    p = cl(p)
    if p <= 0: return
    e = eo(p); src = im
    if e < 0.95: src = im.filter(ImageFilter.GaussianBlur(14 * (1 - e)))
    put(dst, src, cx - im.width / 2, y - pad + (1 - e) * dy, min(1, p * 1.5))

def tag(txt, bg, fg, size, ang=-3.0):
    key = ("tag", txt, bg, fg, size, ang)
    if key in _tc: return _tc[key]
    f = F("Bold", size); d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, r, b = d0.textbbox((0, 0), txt, font=f); px, py = int(size * 0.5), int(size * 0.32)
    im = Image.new("RGBA", (r - l + px * 2, b - t + py * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, im.width - 1, im.height - 1), int(size * 0.28), fill=bg + (255,))
    ImageDraw.Draw(im).text((px - l, py - t), txt, font=f, fill=fg)
    im = im.rotate(-ang, expand=True, resample=Image.BICUBIC)
    _tc[key] = im; return im

def pop_tag(dst, im, cx, cy, p):
    p = cl(p)
    if p <= 0: return
    s = 0.6 + 0.4 * back(p, 2.2)
    sm = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BICUBIC)
    put(dst, sm, cx - sm.width / 2, cy - sm.height / 2, min(1, p * 2.5))

def arrow(col, w=70, h=40, t=9):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.line((2, h / 2, w - 16, h / 2), fill=col + (255,), width=t)
    d.polygon([(w - 24, 4), (w - 1, h / 2), (w - 24, h - 4)], fill=col + (255,))
    return im

def title_row(parts, size):
    """строка из кусков [(текст, цвет)] + стрелка '→'"""
    ims = []
    for txt, col in parts:
        if txt == "→": ims.append((arrow(col, int(size * .62), int(size * .4), max(6, size // 11)), 0, True))
        else:
            im, pad = timg(txt, "osw", size, col); ims.append((im, pad, False))
    gap = int(size * 0.18)
    widths = [im.width - (2 * pad if not ar else 0) for im, pad, ar in ims]
    tw = sum(widths) + gap * (len(ims) - 1)
    hh = max(im.height for im, _, _ in ims)
    out = Image.new("RGBA", (tw + 60, hh), (0, 0, 0, 0)); x = 30
    for (im, pad, ar), w_ in zip(ims, widths):
        if ar: out.alpha_composite(im, (x, int(hh / 2 - im.height / 2 + size * 0.06)))
        else: out.alpha_composite(im, (x - pad, 0))
        x += w_ + gap
    return out

# ---------- фото ----------
_ph = {}
def src_img(name):
    if name not in _ph:
        im = Image.open(f"{HERE}/img/{name}.png").convert("RGB")
        _ph[name] = im.crop((3, 3, im.width - 3, im.height - 3))
    return _ph[name]

def fill_crop(name, w, h, z=1.0, focus=(0.5, 0.5)):
    src = src_img(name); base = min(src.width / w, src.height / h)
    vw, vh = w * base / z, h * base / z
    x0 = cl(focus[0] * src.width - vw / 2, 0, src.width - vw); y0 = cl(focus[1] * src.height - vh / 2, 0, src.height - vh)
    return src.transform((w, h), Image.EXTENT, (x0, y0, x0 + vw, y0 + vh), Image.BICUBIC)

_cards = {}
def card(name, w, h, focus=(0.5, 0.5), r=40):
    k = (name, w, h, focus)
    if k not in _cards:
        im = fill_crop(name, w, h, 1.0, focus).filter(ImageFilter.UnsharpMask(2, 70, 2)).convert("RGBA")
        m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
        im.putalpha(m)
        pad = 60; sh = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 18, pad + w, pad + h + 18), r, fill=(20, 30, 60, 90))
        sh = sh.filter(ImageFilter.GaussianBlur(22)); sh.alpha_composite(im, (pad, pad))
        _cards[k] = sh
    return _cards[k]

def place_card(dst, im, cx, cy, ang, scale, alpha, blur):
    if alpha <= 0.01 or scale <= 0.02: return
    s = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if abs(ang) > 0.1: s = s.rotate(-ang, expand=True, resample=Image.BICUBIC)
    if blur > 0.4: s = s.filter(ImageFilter.GaussianBlur(blur))
    put(dst, s, cx - s.width / 2, cy - s.height / 2, alpha)

# ---------- видео-клипы пользователя ----------
class Vid:
    """последовательное чтение клипа через ffmpeg (кадры 30 fps, нужный размер, обрезка по центру)"""
    def __init__(self, path, start, w, h):
        self.path, self.start, self.w, self.h = path, start, w, h
        self.p = None; self.idx = -1; self.last = None
    def _open(self, i):
        if self.p: self.p.kill()
        ss = self.start + i / FPS
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{ss:.3f}", "-i", self.path, "-vf",
            f"fps={FPS},scale={self.w}:{self.h}:force_original_aspect_ratio=increase,crop={self.w}:{self.h}",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.idx = i - 1
    def get(self, lt):
        i = max(0, int(lt * FPS))
        if self.p is None or i <= self.idx - 1 or i > self.idx + 90:
            if i == self.idx and self.last is not None: return self.last
            self._open(i)
        while self.idx < i:
            buf = self.p.stdout.read(self.w * self.h * 3)
            if len(buf) < self.w * self.h * 3: break
            self.last = Image.frombuffer("RGB", (self.w, self.h), buf).copy(); self.idx += 1
        return self.last

VD = f"{HERE}/vid/"
V_INTRO = Vid(VD + "v2.mp4", 0.0, W, H)          # Лувр: проход к пирамиде
V_FLIGHT = Vid(VD + "v2.mp4", 8.0, 380, 660)    # Лувр: общий план
V_PARIS = Vid(VD + "v1.mp4", 2.5, 380, 660)     # Триумфальная арка ночью

_vmask = {}
def vid_card(frame_rgb, r=40):
    w, h = frame_rgb.size
    if (w, h) not in _vmask:
        m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
        pad = 60; sh = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 18, pad + w, pad + h + 18), r, fill=(20, 30, 60, 90))
        _vmask[(w, h)] = (m, sh.filter(ImageFilter.GaussianBlur(22)))
    m, sh = _vmask[(w, h)]
    out = sh.copy(); im = frame_rgb.convert("RGBA"); im.putalpha(m); out.alpha_composite(im, (60, 60))
    return out

def darken(im):
    g = np.zeros((H, 1), np.float32); yy = np.arange(H)
    g[:, 0] = np.clip(1 - yy / 900, 0, 1) ** 1.3 * 0.62 + np.clip((yy - 1300) / 620, 0, 1) ** 1.5 * 0.55
    ov = Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), np.repeat((g * 255).astype(np.uint8), W, 1)]), "RGBA")
    im = im.convert("RGBA"); im.alpha_composite(ov); return im

def fan(dst, names, t, cy=840, focus=None):
    """три карточки: центральная прилетает первой, боковые раскрываются веером"""
    focus = focus or [(0.5, 0.5)] * 3
    CW, CH = 380, 660; SW, SH = 330, 570
    conf = [(names[0], SW, SH, -265, 40, -8, 0.15), (names[2], SW, SH, 265, 40, 8, 0.15), (names[1], CW, CH, 0, 0, 0, 0.0)]
    for k, (nm, w, h, dx, dy, ang, dl) in enumerate(conf):
        p = (t - dl) / 0.75; e = eo(p)
        if p <= 0: continue
        drift = (t - dl) * 6               # медленный дрейф после появления
        im = vid_card(nm.get(t)) if isinstance(nm, Vid) else card(nm, w, h, focus[[0, 2, 1][k]])
        sc = 0.55 + 0.45 * e
        place_card(dst, im, W / 2 + dx * e, cy + 260 * (1 - e) + dy * e - drift * (1 if dx == 0 else 0.5),
                   ang * e, sc, min(1, p * 1.6), 16 * (1 - e))

# ---------- фон ----------
def light_bg():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W * 0.5) / W) ** 2 + ((y - H * 0.42) / H) ** 2 * 1.4)
    k = np.clip(r / 0.75, 0, 1)[..., None] ** 1.6
    c0 = np.array([248, 249, 252], np.float32); c1 = np.array([214, 224, 240], np.float32)
    return Image.fromarray((c0 * (1 - k) + c1 * k).astype(np.uint8)).convert("RGBA")
BG = light_bg()

def full_photo(name, t, dur, focus=(0.5, 0.5), z0=1.05, z1=1.15):
    im = fill_crop(name, W, H, z0 + (z1 - z0) * cl(t / dur), focus)
    im = im.filter(ImageFilter.GaussianBlur(1.2)).convert("RGBA")
    # затемнение сверху и снизу под текст
    g = np.zeros((H, 1), np.float32); yy = np.arange(H)
    g[:, 0] = np.clip(1 - yy / 900, 0, 1) ** 1.3 * 0.62 + np.clip((yy - 1300) / 620, 0, 1) ** 1.5 * 0.55
    ov = Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8),
                                    np.repeat((g * 255).astype(np.uint8), W, 1)]), "RGBA")
    im.alpha_composite(ov)
    return im

ICON = Image.open(f"{HERE}/img/logo.png").convert("RGBA").crop((6, 4, 58, 64))
def brand(dst, dark=True, a=1.0):
    col = WHITE if dark else (150, 160, 176)
    ic = ICON.resize((52, 60), Image.LANCZOS)
    if not dark: pass
    tx, pad = timg("ELTOUR", "Bold", 44, col)
    tw = ic.width + 10 + tx.width - 2 * pad; x = (W - tw) / 2; y = 1560
    m = Image.new("RGBA", ic.size, col + (0,)); m.putalpha(ic.convert("L").point(lambda v: 255 if v < 200 else 0))
    put(dst, m, x, y - 4, a); put(dst, tx, x + ic.width + 10 - pad, y - pad, a)

# ================= СЦЕНЫ =================
S = [0.0, 3.8, 8.0, 12.6, 17.2, 22.2]; TOTAL = 27.4

def sc_intro(c, t):
    c.alpha_composite(darken(V_INTRO.get(t)))
    s, p = timg("новогоднее путешествие", "Bold", 40, WHITE, True); blur_in(c, s, W / 2, 230, (t - 0.2) / 0.5, p)
    s, p = timg("ПАРИЖ", "osw", 190, WHITE, True); blur_in(c, s, W / 2, 290, (t - 0.4) / 0.6, p)
    s, p = timg("+ РИМ", "osw", 190, WHITE, True); blur_in(c, s, W / 2, 500, (t - 0.65) / 0.6, p)
    pop_tag(c, tag("9 дней · бизнес-класс · личные гиды", BLUE, WHITE, 40), W / 2, 760, (t - 1.2) / 0.45)
    brand(c, True)

def sc_flight(c, t):
    c.alpha_composite(BG)
    s, p = timg("летим с Turkish Airlines", "Bold", 38, INK); blur_in(c, s, W / 2, 220, (t - 0.45) / 0.5, p)
    row = title_row([("АСТАНА", INK), ("→", BLUE), ("ПАРИЖ", BLUE)], 112); blur_in(c, row, W / 2, 268, (t - 0.6) / 0.6)
    fan(c, ["eiffel", V_FLIGHT, "louvre"], t, 860, [(0.5, 0.5), (0.5, 0.45), (0.5, 0.5)])
    pop_tag(c, tag("30.12 · 9 дней", BLACK, WHITE, 40), W / 2, 1290, (t - 1.2) / 0.4)
    pop_tag(c, tag("Ritz Paris · 4 ночи", BLACK, WHITE, 40), W / 2, 1365, (t - 1.4) / 0.4)
    pop_tag(c, tag("бизнес-класс на всех рейсах", BLUE, WHITE, 46), W / 2, 1460, (t - 1.65) / 0.45)
    brand(c, False)

def stars(n, size, col):
    f = F("Bold", size)
    im = Image.new("RGBA", (int(size * 1.05 * n) + 10, int(size * 1.4)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i in range(n):
        cx, cy, R, r = size * 0.55 + i * size * 1.05, size * 0.7, size * 0.5, size * 0.2
        pts = [(cx + (R if k % 2 == 0 else r) * math.sin(k * math.pi / 5), cy - (R if k % 2 == 0 else r) * math.cos(k * math.pi / 5)) for k in range(10)]
        d.polygon(pts, fill=col + (255,))
    return im

def sub_row(txt, n_stars, size):
    s, p = timg(txt, "Bold", size, INK)
    if n_stars == 0:
        return s.crop((p - 4, p - 4, s.width - p + 4, s.height - p + 4))
    st = stars(n_stars, int(size * 0.9), BLUE)
    out = Image.new("RGBA", (s.width - 2 * p + 14 + st.width, max(s.height - 2 * p, st.height) + 10), (0, 0, 0, 0))
    out.alpha_composite(s, (-p, -p + 4)); out.alpha_composite(st, (s.width - 2 * p + 14, 0)); return out

def counter(c, n0, n1, suffix, t, y, size=170, col=BLUE):
    p = (t) / 1.1
    if p <= 0: return
    v = int(round(n0 + (n1 - n0) * eo(p)))
    s, pd = timg(f"{v}{suffix}", "osw", size, col)
    blur_in(c, s, W / 2, y, p * 2.2, pd, dy=10)

def sc_paris(c, t):
    c.alpha_composite(BG)
    s, p = timg("Париж · 30.12 — 03.01", "Bold", 38, INK); blur_in(c, s, W / 2, 210, (t - 0.45) / 0.5, p)
    s, p = timg("RITZ PARIS", "osw", 120, INK); blur_in(c, s, W / 2, 252, (t - 0.6) / 0.6, p)
    blur_in(c, sub_row("Place Vendôme", 5, 34), W / 2, 412, (t - 0.85) / 0.5)
    fan(c, ["louvre", V_PARIS, "versailles"], t, 880, [(0.55, 0.45), (0.5, 0.6), (0.5, 0.5)])
    counter(c, 0, 3, " ЭКСКУРСИИ", t - 1.2, 1230, 128)
    pop_tag(c, tag("Лувр · обзорная · Версаль", BLACK, WHITE, 40), W / 2, 1440, (t - 1.8) / 0.4)
    s, p = timg("Новый год в Париже · личные гиды", "Bold", 32, GREY); blur_in(c, s, W / 2, 1490, (t - 2.0) / 0.5, p)
    brand(c, False)

def sc_rome(c, t):
    c.alpha_composite(BG)
    s, p = timg("Рим · 03.01 — 06.01", "Bold", 38, INK); blur_in(c, s, W / 2, 210, (t - 0.45) / 0.5, p)
    s, p = timg("PALAZZO RIPETTA", "osw", 112, INK); blur_in(c, s, W / 2, 256, (t - 0.6) / 0.6, p)
    blur_in(c, sub_row("отель в историческом центре", 0, 34), W / 2, 412, (t - 0.85) / 0.5)
    fan(c, ["vatican", "colosseum", "colosseum2"], t, 880, [(0.55, 0.5), (0.5, 0.5), (0.3, 0.55)])
    counter(c, 0, 8, " ЧАСОВ", t - 1.2, 1230, 128)
    pop_tag(c, tag("Ватикан · Колизей", BLACK, WHITE, 40), W / 2, 1440, (t - 1.8) / 0.4)
    s, p = timg("индивидуальные экскурсии с гидом", "Bold", 32, GREY); blur_in(c, s, W / 2, 1490, (t - 2.0) / 0.5, p)
    brand(c, False)

FLIGHTS = [("30.12", "NQZ", "IST", "TK 355", "02:35–06:35"), ("30.12", "IST", "CDG", "TK 1821", "07:55–09:35"),
           ("03.01", "CDG", "FCO", "AZ 319", "11:40–13:45"), ("06.01", "FCO", "IST", "TK 1862", "11:15–15:55"),
           ("06.01", "IST", "NQZ", "TK 354", "18:20–01:30")]
_rows = {}
def flight_row(k):
    if k in _rows: return _rows[k]
    dt, a, b, fl, tm = FLIGHTS[k]; w, h, pad = 860, 116, 40
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((pad, pad + 10, pad + w, pad + h + 10), 30, fill=(20, 30, 60, 60))
    im = im.filter(ImageFilter.GaussianBlur(14)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((pad, pad, pad + w, pad + h), 30, fill=(255, 255, 255, 255))
    if k >= 3:   # обратные рейсы 6 января — выделены
        d.rounded_rectangle((pad, pad, pad + w, pad + h), 30, outline=BLUE + (255,), width=5)
    cy = pad + h / 2
    d.text((pad + 34, cy), dt, font=F("Bold", 34), fill=GREY, anchor="lm")
    d.text((pad + 150, cy), a, font=F("osw", 54), fill=INK, anchor="lm")
    aw = d.textlength(a, font=F("osw", 54))
    ar = arrow(BLUE, 44, 28, 6); im.alpha_composite(ar, (int(pad + 150 + aw + 16), int(cy - 14)))
    d.text((pad + 150 + aw + 76, cy), b, font=F("osw", 54), fill=INK, anchor="lm")
    d.text((pad + 465, cy), fl, font=F("Bold", 32), fill=BLUE, anchor="lm")
    d.text((pad + w - 34, cy), tm, font=F("SemiBold", 32), fill=INK, anchor="rm")
    _rows[k] = (im, pad); return _rows[k]

def sc_return(c, t):
    c.alpha_composite(BG)
    s, p = timg("6 января · возвращение в Казахстан", "Bold", 38, INK); blur_in(c, s, W / 2, 210, (t - 0.45) / 0.5, p)
    row = title_row([("РИМ", INK), ("→", BLUE), ("АСТАНА", BLUE)], 112); blur_in(c, row, W / 2, 258, (t - 0.6) / 0.6)
    s, p = timg("все перелёты программы", "Bold", 32, GREY); blur_in(c, s, W / 2, 440, (t - 0.85) / 0.5, p)
    for k in range(len(FLIGHTS)):
        im, pad = flight_row(k); pk = (t - 0.9 - k * 0.16) / 0.55; e = eo(pk)
        if pk > 0:
            src = im if e > 0.9 else im.filter(ImageFilter.GaussianBlur(10 * (1 - e)))
            put(c, src, W / 2 - im.width / 2 + (1 - e) * 120, 520 + k * 140 - pad, min(1, pk * 1.6))
    pop_tag(c, tag("Turkish Airlines · ITA Airways", BLACK, WHITE, 40), W / 2, 1290, (t - 2.0) / 0.4)
    pop_tag(c, tag("бизнес-класс на всех сегментах", BLUE, WHITE, 46), W / 2, 1385, (t - 2.2) / 0.45)
    s, p = timg("выезд из Palazzo Ripetta · прилёт в Астану 7 января в 01:30", "Bold", 30, GREY); blur_in(c, s, W / 2, 1450, (t - 2.4) / 0.5, p)
    brand(c, False)

def sc_out(c, t):
    c.alpha_composite(full_photo("colosseum", t, 4.4, (0.5, 0.5), 1.12, 1.02))
    s, p = timg("Париж + Рим · 30.12 — 07.01", "Bold", 38, WHITE, True); blur_in(c, s, W / 2, 230, (t - 0.5) / 0.5, p)
    s, p = timg("ЕВРОПА ЖДЁТ", "osw", 150, WHITE, True); blur_in(c, s, W / 2, 272, (t - 0.7) / 0.6, p)
    pop_tag(c, tag("пишите в Direct — соберём тур", BLUE, WHITE, 44), W / 2, 500, (t - 1.2) / 0.45)
    s, p = timg("перелёты, отели, гиды и трансферы — под ключ", "Medium", 30, (230, 232, 236), True)
    blur_in(c, s, W / 2, 560, (t - 1.5) / 0.5, p)
    # контакты менеджера
    s, p = timg("EL TOUR · Дарига Амраева", "Bold", 38, WHITE, True); blur_in(c, s, W / 2, 1250, (t - 1.8) / 0.5, p)
    s, p = timg("+7 701 888 92 53", "osw", 104, WHITE, True); blur_in(c, s, W / 2, 1300, (t - 2.0) / 0.55, p)
    s, p = timg("sales@eltour.kz · eltour.kz", "SemiBold", 36, (230, 232, 236), True); blur_in(c, s, W / 2, 1450, (t - 2.2) / 0.5, p)
    brand(c, True)

SCENES = [sc_intro, sc_flight, sc_paris, sc_rome, sc_return, sc_out]
# круговые переходы: (момент, центр)
CIRC = {1: (60, H - 60), 2: (60, H - 60), 3: (W - 60, H - 60), 4: (60, H - 60), 5: (W / 2, H * 0.5)}
TRD = 0.7

def frame(t):
    i = max(k for k in range(len(S)) if S[k] <= t)
    c = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    SCENES[i](c, t - S[i])
    # круговое раскрытие новой сцены поверх старой
    if i > 0 and t - S[i] < TRD:
        old = Image.new("RGBA", (W, H), (0, 0, 0, 255)); SCENES[i - 1](old, t - S[i - 1])
        if i == 5:   # как в референсе: сцена очищается до фона, затем круг
            old = Image.blend(old, BG, eio((t - S[i]) / (TRD * 0.35)))
        e = eio((t - S[i]) / TRD); cx, cy = CIRC[i]
        R = math.hypot(max(cx, W - cx), max(cy, H - cy)) * e
        m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).ellipse((cx - R, cy - R, cx + R, cy + R), fill=255)
        old.paste(c, (0, 0), m); c = old
    if t > TOTAL - 0.4:
        ImageDraw.Draw(c).rectangle((0, 0, W, H), fill=(0, 0, 0, int(255 * eio((t - TOTAL + 0.4) / 0.4))))
    return c.convert("RGB")

# ---------- звук ----------
def sfx():
    n = int(TOTAL * SR); out = np.zeros(n, np.float32); rng = np.random.default_rng(2)
    def add(t0, sig, db):
        i = int(t0 * SR)
        if 0 <= i < n: j = min(n, i + len(sig)); out[i:j] += sig[:j - i] * 10 ** (db / 20)
    def whoosh(d=0.6):
        m = int(d * SR); x = rng.standard_normal(m).astype(np.float32); y = np.zeros(m, np.float32); v = 0.0
        k = np.linspace(0.02, 0.25, m)
        for q in range(m): v += k[q] * (x[q] - v); y[q] = v
        return y * np.sin(np.linspace(0, np.pi, m)) ** 2 * 3
    def pop(f=620, d=0.1):
        tt = np.arange(int(d * SR)) / SR; return np.sin(2 * np.pi * (f + 450 * np.exp(-tt * 50)) * tt) * np.exp(-tt * 42)
    def tick():
        tt = np.arange(int(0.025 * SR)) / SR; return np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt * 220)
    for k in range(1, len(S)): add(S[k] - 0.2, whoosh(), -15)
    for k in range(5): add(S[4] + 0.9 + k * 0.16, pop(700, 0.07), -23)
    for s0, tags_ in ((0, [1.2]), (S[1], [1.2, 1.4, 1.65]), (S[2], [1.8]), (S[3], [1.8]), (S[4], [2.0, 2.2]), (S[5], [1.2])):
        for tg in tags_: add(s0 + tg, pop(), -19)
    for s0, nmax in ((S[2], 3), (S[3], 8)):
        for k in range(1, nmax + 1):
            # момент, когда счётчик доходит до k
            lo, hi = 0.0, 1.0
            for _ in range(30):
                m = (lo + hi) / 2
                if (1 - (1 - m) ** 3) * nmax < k - 0.5: lo = m
                else: hi = m
            add(s0 + 1.2 + lo * 1.1, tick(), -21)
    return out

def main():
    out = sys.argv[1]
    if "--sheet" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--sheet") + 1].split(",")]
        cols = 8; rows = math.ceil(len(ts) / cols); sh = Image.new("RGB", (cols * 270, rows * 480))
        for k, tt in enumerate(ts):
            im = frame(tt).resize((270, 480)); ImageDraw.Draw(im).text((6, 4), f"{tt:.1f}", fill=(255, 0, 0), font=F("Bold", 24))
            sh.paste(im, ((k % cols) * 270, (k // cols) * 480))
        sh.save(out); return
    a = sfx(); aw = out + ".wav"
    with wave.open(aw, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", aw, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
                            "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(int(round(TOTAL * FPS))):
        enc.stdin.write(np.asarray(frame(i / FPS)).tobytes())
    enc.stdin.close(); enc.wait(); os.remove(aw)

if __name__ == "__main__":
    main()
