#!/usr/bin/env python3
"""Моушен-ролик по программе тура Eltour «Париж и Рим».
python3 build.py out.mp4            — полный рендер
python3 build.py sheet.jpg --sheet 1,2,3  — контактный лист"""
import math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, SR = 1080, 1920, 30, 48000
NAVY = (27, 42, 58); NAVY2 = (19, 30, 42); CREAM = (248, 244, 237); SAND = (236, 228, 214)
GOLD = (190, 152, 92); INK = (27, 42, 58); GREY = (92, 102, 112); WHITE = (255, 255, 255)
PF = os.path.join(HERE, "../fonts/Playfair-{}.ttf"); IN = "/usr/share/fonts/opentype/inter/Inter-{}.otf"
_f = {}
def F(kind, size):
    k = (kind, size)
    if k not in _f:
        _f[k] = ImageFont.truetype(PF.format(400) if kind == "serif" else IN.format(kind), size)
    return _f[k]

# ---------- easing ----------
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def eo(x): x = cl(x); return 1 - (1 - x) ** 3          # ease-out
def eio(x): x = cl(x); return x * x * x * (x * (6 * x - 15) + 10)   # smootherstep
def back(x, k=1.4): x = cl(x) - 1; return 1 + x * x * ((k + 1) * x + k)

# ---------- текст ----------
_tc = {}
def timg(txt, kind, size, fill, track=0):
    key = (txt, kind, size, fill, track)
    if key in _tc: return _tc[key]
    f = F(kind, size); d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    asc, desc = f.getmetrics()
    if track:
        w = sum(d0.textlength(c, font=f) + track for c in txt) - track
    else:
        w = d0.textlength(txt, font=f)
    im = Image.new("RGBA", (int(w) + 8, asc + desc + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if track:
        x = 4
        for c in txt: d.text((x, 4), c, font=f, fill=fill); x += d0.textlength(c, font=f) + track
    else:
        d.text((4, 4), txt, font=f, fill=fill)
    _tc[key] = im; return im

def put(dst, im, x, y, a=1.0, anchor="l"):
    if a <= 0.01: return
    if anchor == "c": x -= im.width / 2
    elif anchor == "r": x -= im.width
    if a < 0.999:
        im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    dst.alpha_composite(im, (int(round(x)), int(round(y))))

def rise(dst, im, x, y, p, anchor="l", dist=40):
    """появление снизу вверх из-под маски (текст «выезжает» из линии)"""
    p = eo(p)
    if p <= 0: return
    h = im.height; off = int((1 - p) * h * 0.9)
    vis = im.crop((0, 0, im.width, h - off)) if off < h else None
    if vis is None or vis.height < 1: return
    put(dst, vis, x, y + off, min(1, p * 1.6), anchor)

def fadeup(dst, im, x, y, p, anchor="l", dist=26):
    p2 = eo(p); put(dst, im, x, y + (1 - p2) * dist, p2, anchor)

# ---------- фото ----------
IMG = {}
def photo(name, w, h, over=1.18):
    k = (name, w, h)
    if k not in IMG:
        im = Image.open(f"{HERE}/img/{name}.png").convert("RGB")
        im = im.crop((3, 3, im.width - 3, im.height - 3))
        tw, th = int(w * over), int(h * over)
        s = max(tw / im.width, th / im.height)
        im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
        im = im.filter(ImageFilter.UnsharpMask(2, 60, 2))
        IMG[k] = im
    return IMG[k]

def kb(name, w, h, p, zoom=(1.0, 1.12), pan=(0.0, 0.0), focus=(0.5, 0.5)):
    """Ken Burns: кадр w×h из фото, плавный зум и сдвиг"""
    src = photo(name, w, h)
    z = zoom[0] + (zoom[1] - zoom[0]) * p
    cw, ch = src.width / z / 1.18 * (w / (src.width / 1.18)) , 0
    # видимая область в координатах src
    base = min(src.width / w, src.height / h)
    vw, vh = w * base / z, h * base / z
    cx = focus[0] * src.width + pan[0] * p * src.width; cy = focus[1] * src.height + pan[1] * p * src.height
    x0 = cl(cx - vw / 2, 0, src.width - vw); y0 = cl(cy - vh / 2, 0, src.height - vh)
    return src.transform((w, h), Image.EXTENT, (x0, y0, x0 + vw, y0 + vh), Image.BICUBIC).convert("RGBA")

def wipe_up(dst, im, x, y, p, a=1.0):
    """фото открывается шторкой снизу вверх"""
    p = eio(p)
    if p <= 0: return
    hh = max(1, int(im.height * p))
    put(dst, im.crop((0, im.height - hh, im.width, im.height)), x, y + im.height - hh, a)

def gold_line(d, x0, x1, y, p, w=3, col=GOLD, a=255):
    p = eio(p)
    if p <= 0: return
    d.rectangle((x0, y, x0 + (x1 - x0) * p, y + w - 1), fill=col + (a,))

LOGO = Image.open(f"{HERE}/img/logo.png").convert("RGBA")
def logo(scale):
    im = LOGO.resize((int(LOGO.width * scale), int(LOGO.height * scale)), Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(1.5, 50, 2))

def plane(size, col, ang=0):
    s = size; im = Image.new("RGBA", (s * 2, s * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = s
    pts = [(c + s * .95, c), (c + s * .55, c - s * .09), (c - s * .1, c - s * .09), (c - s * .45, c - s * .75),
           (c - s * .62, c - s * .75), (c - s * .38, c - s * .09), (c - s * .72, c - s * .09), (c - s * .88, c - s * .32),
           (c - s * .98, c - s * .32), (c - s * .88, c), (c - s * .98, c + s * .32), (c - s * .88, c + s * .32),
           (c - s * .72, c + s * .09), (c - s * .38, c + s * .09), (c - s * .62, c + s * .75), (c - s * .45, c + s * .75),
           (c - s * .1, c + s * .09), (c + s * .55, c + s * .09)]
    d.polygon(pts, fill=col + (255,))
    return im.rotate(-ang, resample=Image.BICUBIC)

# ================= СЦЕНЫ =================
T_COVER, T_ROUTE, T_DAYS, DAY_LEN, N_DAYS = 0.0, 4.4, 9.4, 2.5, 7
T_SUM = T_DAYS + DAY_LEN * N_DAYS          # 26.9
T_OUT = T_SUM + 3.6                        # 30.5
TOTAL = T_OUT + 3.4                        # 33.9

def scene_cover(c, t):
    d = ImageDraw.Draw(c)
    d.rectangle((0, 0, W, H), fill=NAVY + (255,))
    fadeup(c, timg("ПЕРСОНАЛЬНОЕ ПУТЕШЕСТВИЕ", "SemiBold", 30, GOLD, 5), 110, 250, (t - 0.15) / 0.5)
    gold_line(d, 110, 970, 312, (t - 0.1) / 0.8, 2)
    rise(c, timg("Париж", "serif", 178, CREAM), 104, 345, (t - 0.35) / 0.6)
    rise(c, timg("и Рим", "serif", 178, CREAM), 104, 545, (t - 0.55) / 0.6)
    fadeup(c, timg("ФРАНЦИЯ  /  ИТАЛИЯ", "SemiBold", 38, GOLD, 3), 112, 790, (t - 0.9) / 0.5)
    fadeup(c, timg("30 декабря 2026 — 7 января 2027", "Regular", 42, CREAM), 112, 852, (t - 1.05) / 0.5)
    pw, ph = 420, 640
    for i, (nm, fx) in enumerate((("eiffel", 0.5), ("colosseum", 0.55))):
        p0 = (t - 1.2 - i * 0.2) / 0.8
        im = kb(nm, pw, ph, cl(t / 4.4), (1.04, 1.14), focus=(fx, 0.5))
        wipe_up(c, im, 110 + i * 440, 990, p0)
    gold_line(d, 110, 970, 1638, (t - 1.9) / 0.7, 6)
    fadeup(c, timg("Астана — Стамбул — Париж — Рим — Стамбул — Астана", "Regular", 31, (200, 206, 214)),
           W / 2, 1690, (t - 2.2) / 0.5, "c")

ROUTE = [("Астана", "NQZ · вылет 30 декабря"), ("Стамбул", "пересадка · Turkish Airlines"),
         ("Париж", "Ritz Paris · 4 ночи"), ("Рим", "Palazzo Ripetta · 3 ночи"),
         ("Стамбул", "пересадка"), ("Астана", "NQZ · 7 января")]
def scene_route(c, t):
    d = ImageDraw.Draw(c)
    d.rectangle((0, 0, W, H), fill=CREAM + (255,))
    fadeup(c, timg("МАРШРУТ", "SemiBold", 30, GOLD, 5), 110, 250, (t - 0.1) / 0.5)
    rise(c, timg("6 городов, 9 дней", "serif", 92, INK), 104, 300, (t - 0.2) / 0.6)
    x = 190; y0 = 560; step = 182
    prog = eio((t - 0.6) / 3.2) * (len(ROUTE) - 1)
    # линия
    d.line((x, y0, x, y0 + step * (len(ROUTE) - 1)), fill=SAND + (255,), width=4)
    d.line((x, y0, x, y0 + step * prog), fill=GOLD + (255,), width=4)
    for i, (city, sub) in enumerate(ROUTE):
        yy = y0 + step * i
        p = (prog - i + 0.6) / 0.6
        if p > 0:
            r = 16 * back(p) if p < 1 else 16
            d.ellipse((x - r, yy - r, x + r, yy + r), fill=(GOLD if prog >= i else SAND) + (255,))
            d.ellipse((x - r * 0.45, yy - r * 0.45, x + r * 0.45, yy + r * 0.45), fill=CREAM + (255,))
        rise(c, timg(city, "serif", 66, INK), 250, yy - 52, (prog - i + 0.5) / 0.7)
        fadeup(c, timg(sub, "Medium", 30, GREY), 254, yy + 30, (prog - i + 0.3) / 0.7, dist=14)
    if 0 < prog < len(ROUTE) - 1:
        pl = plane(30, NAVY, 90)
        put(c, pl, x - pl.width / 2, y0 + step * prog - pl.height / 2)
    gold_line(d, 110, 970, 1600, (t - 3.2) / 0.6, 2)
    fadeup(c, timg("Turkish Airlines · ITA Airways", "SemiBold", 38, INK), 110, 1640, (t - 3.4) / 0.5)
    fadeup(c, timg("бизнес-класс на всех сегментах", "Regular", 36, GREY), 110, 1696, (t - 3.55) / 0.5)

DAYS = [
    dict(num="30", mon="ДЕКАБРЯ", wd="СРЕДА", reg="ФРАНЦИЯ  /  ПАРИЖ", title=["Прибытие в Париж"],
         img="eiffel", focus=(0.5, 0.42), info="Личный водитель в аэропорту", hotel=("Ritz Paris", "30.12 — 03.01")),
    dict(num="31", mon="ДЕКАБРЯ", wd="ЧЕТВЕРГ", reg="ФРАНЦИЯ  /  ПАРИЖ", title=["Лувр и Новый год", "в Париже"],
         img="louvre", focus=(0.55, 0.4), info="Индивидуальная экскурсия с гидом"),
    dict(num="1", mon="ЯНВАРЯ", wd="ПЯТНИЦА", reg="ФРАНЦИЯ  /  ПАРИЖ", title=["Обзорная экскурсия", "по Парижу"],
         img="eiffel2", focus=(0.45, 0.45), info="История, архитектура, главные места"),
    dict(num="2", mon="ЯНВАРЯ", wd="СУББОТА", reg="ФРАНЦИЯ  /  ВЕРСАЛЬ", title=["Версаль"],
         img="versailles", focus=(0.5, 0.6), info="Резиденция французских королей"),
    dict(num="3", mon="ЯНВАРЯ", wd="ВОСКРЕСЕНЬЕ", reg="ИТАЛИЯ  /  РИМ", title=["Перелёт в Рим"],
         img=None, info="Трансфер в отель", hotel=("Palazzo Ripetta", "03.01 — 06.01")),
    dict(num="4", mon="ЯНВАРЯ", wd="ПОНЕДЕЛЬНИК", reg="ИТАЛИЯ  /  ВАТИКАН", title=["Ватикан и базилика", "Святого Петра"],
         img="vatican", focus=(0.45, 0.45), info="Индивидуальная экскурсия · 5 часов"),
    dict(num="5", mon="ЯНВАРЯ", wd="ВТОРНИК", reg="ИТАЛИЯ  /  РИМ", title=["Колизей"],
         img="colosseum", focus=(0.5, 0.5), info="Индивидуальная экскурсия · 3 часа"),
]
PW, PH = 860, 700

def draw_day(c, i, lt, xo):
    """lt — время от начала дня; xo — горизонтальный сдвиг (переход)"""
    dd = DAYS[i]; d = ImageDraw.Draw(c)
    X = 110 + xo
    rise(c, timg(dd["num"], "serif", 190, GOLD), X - 6, 330, lt / 0.55)
    nw = timg(dd["num"], "serif", 190, GOLD).width
    fadeup(c, timg(dd["mon"], "SemiBold", 34, INK, 3), X + nw + 14, 420, (lt - 0.12) / 0.45)
    fadeup(c, timg(dd["wd"], "Medium", 30, GREY, 3), X + nw + 14, 466, (lt - 0.2) / 0.45)
    y = 590
    for k, line in enumerate(dd["title"]):
        rise(c, timg(line, "serif", 80, INK), X - 4, y + k * 100, (lt - 0.2 - k * 0.1) / 0.55)
    y += len(dd["title"]) * 100 + 40
    if dd["img"]:
        im = kb(dd["img"], PW, PH, cl(lt / (DAY_LEN + 0.6)), (1.02, 1.12), focus=dd["focus"])
        wipe_up(c, im, X, y, (lt - 0.25) / 0.7)
        gold_line(d, X, X + PW, y + PH, (lt - 0.7) / 0.6, 6)
        y += PH + 46
    else:   # перелёт: CDG → FCO с дугой и самолётом
        bh = 420
        d.rectangle((X, y, X + PW, y + bh), fill=NAVY + (int(255 * eo(lt / 0.4)),))
        a = eo((lt - 0.2) / 0.4)
        put(c, timg("CDG", "serif", 120, CREAM), X + 60, y + 150, a)
        put(c, timg("FCO", "serif", 120, CREAM), X + PW - 60, y + 150, a, "r")
        put(c, timg("11:40  Париж", "Medium", 32, GOLD), X + 66, y + 300, a)
        put(c, timg("Рим  13:45", "Medium", 32, GOLD), X + PW - 66, y + 300, a, "r")
        put(c, timg("рейс AZ 319", "Medium", 28, (170, 180, 192)), X + PW / 2, y + 60, a, "c")
        # пунктирная дуга
        p = eio((lt - 0.4) / 1.4)
        ax0, ax1, ay = X + 300, X + PW - 300, y + 230
        pts = []
        for s in np.linspace(0, p, max(2, int(60 * p))):
            px = ax0 + (ax1 - ax0) * s; py = ay - math.sin(math.pi * s) * 110
            pts.append((px, py))
        for k in range(0, len(pts) - 1, 2):
            d.line((pts[k], pts[k + 1]), fill=GOLD + (255,), width=4)
        if 0 < p:
            s = p; px = ax0 + (ax1 - ax0) * s; py = ay - math.sin(math.pi * s) * 110
            ang = math.degrees(math.atan2(-math.cos(math.pi * s) * 110 * math.pi, (ax1 - ax0)))
            pl = plane(28, CREAM, -ang)
            put(c, pl, px - pl.width / 2, py - pl.height / 2)
        y += bh + 46
    fadeup(c, timg(dd["info"], "Regular", 38, GREY), X, y, (lt - 0.6) / 0.5)
    y += 74
    if dd.get("hotel"):
        p = eo((lt - 0.8) / 0.5)
        if p > 0:
            hb = Image.new("RGBA", (PW, 118), SAND + (255,)); hd = ImageDraw.Draw(hb)
            hd.text((32, 22), dd["hotel"][0], font=F("serif", 50), fill=INK)
            hd.text((PW - 32, 40), dd["hotel"][1], font=F("SemiBold", 32), fill=INK, anchor="ra")
            put(c, hb, X, y + (1 - p) * 24, p)

def scene_days(c, t):
    d = ImageDraw.Draw(c)
    d.rectangle((0, 0, W, H), fill=CREAM + (255,))
    i = min(N_DAYS - 1, int(t // DAY_LEN)); lt = t - i * DAY_LEN
    TR = 0.45
    if i > 0 and lt < TR:      # переход: старый уезжает влево, новый въезжает справа
        e = eio(lt / TR)
        draw_day(c, i - 1, lt + DAY_LEN, -W * e)
        draw_day(c, i, lt, W * (1 - e) * 0.6)
    else:
        draw_day(c, i, lt, 0)
    # шапка как в программе
    d.rectangle((0, 0, W, 230), fill=NAVY + (255,))
    lg = logo(1.55); hb = Image.new("RGBA", (lg.width + 16, lg.height + 16), (255, 255, 255, 255))
    hb.alpha_composite(lg, (8, 8)); put(c, hb, 110, 115 - hb.height / 2)
    def reg(j): return timg(DAYS[j]["reg"], "SemiBold", 30, WHITE, 2)
    if i > 0 and lt < TR and DAYS[i - 1]["reg"] != DAYS[i]["reg"]:
        e = eio(lt / TR)
        put(c, reg(i - 1), 970, 96 - e * 20, 1 - e, "r"); put(c, reg(i), 970, 116 - e * 20, e, "r")
    else:
        put(c, reg(i), 970, 96, 1, "r")
    # подвал + прогресс
    d.line((110, 1712, 970, 1712), fill=SAND + (255,), width=2)
    gp = cl((t + 0.0) / (DAY_LEN * N_DAYS))
    d.line((110, 1712, 110 + 860 * eio(gp * 1.0), 1712), fill=GOLD + (255,), width=2)
    put(c, timg("EL TOUR  ·  Индивидуальная программа", "Medium", 28, GREY), 110, 1736)
    put(c, timg(f"{i + 1:02d} / {N_DAYS:02d}", "SemiBold", 28, INK), 970, 1736, 1, "r")

STATS = [(9, "дней", "30 декабря — 7 января"), (2, "страны", "Франция и Италия"),
         (5, "экскурсий", "с личными гидами"), (5, "перелётов", "бизнес-классом")]
def scene_sum(c, t):
    d = ImageDraw.Draw(c)
    d.rectangle((0, 0, W, H), fill=NAVY + (255,))
    fadeup(c, timg("ВСЁ ВКЛЮЧЕНО В ПРОГРАММУ", "SemiBold", 30, GOLD, 5), 110, 290, (t - 0.1) / 0.5)
    gold_line(d, 110, 970, 352, (t - 0.1) / 0.7, 2)
    for k, (n, word, sub) in enumerate(STATS):
        y = 430 + k * 300; p = (t - 0.3 - k * 0.22) / 0.6
        cnt = int(round(n * eo((t - 0.3 - k * 0.22) / 0.9)))
        if p > 0:
            num = timg(str(max(1, cnt)), "serif", 210, GOLD)
            fadeup(c, num, 104, y - 30, p)
            fadeup(c, timg(word, "serif", 80, CREAM), 330, y + 40, p - 0.15)
            fadeup(c, timg(sub, "Regular", 34, (176, 186, 198)), 334, y + 150, p - 0.3)
        if k < 3: gold_line(d, 110, 970, y + 250, p - 0.4, 1, (70, 86, 104))

def scene_out(c, t):
    d = ImageDraw.Draw(c)
    d.rectangle((0, 0, W, H), fill=CREAM + (255,))
    p = eo((t - 0.1) / 0.6); sc = 0.9 + 0.1 * back((t - 0.1) / 0.7)
    lg = logo(3.2 * sc)
    put(c, lg, W / 2, 620 - lg.height / 2 + (1 - p) * 30, p, "c")
    gold_line(d, W / 2 - 230 * eio((t - 0.5) / 0.6), W / 2 + 230 * eio((t - 0.5) / 0.6), 790, 1, 2)
    rise(c, timg("Соберём путешествие", "serif", 84, INK), W / 2, 860, (t - 0.6) / 0.6, "c")
    rise(c, timg("под вас", "serif", 84, INK), W / 2, 965, (t - 0.75) / 0.6, "c")
    fadeup(c, timg("перелёты · отели · гиды · трансферы", "Regular", 36, GREY), W / 2, 1110, (t - 1.0) / 0.5, "c")
    p2 = eo((t - 1.3) / 0.5)
    if p2 > 0:
        bw, bh = 520, 110; bx, by = (W - bw) / 2, 1260 + (1 - p2) * 30
        d.rounded_rectangle((bx, by, bx + bw, by + bh), 55, fill=NAVY + (int(255 * p2),))
        put(c, timg("eltour.kz", "SemiBold", 48, CREAM), W / 2, by + 20, p2, "c")

def cover_wipe(c, t, t0, col, dur=0.5):
    """переход: панель цвета col поднимается снизу, затем уходит вверх"""
    x = (t - t0) / dur
    if x <= 0 or x >= 2: return
    d = ImageDraw.Draw(c)
    if x < 1: top = H * (1 - eio(x)); d.rectangle((0, top, W, H), fill=col + (255,))
    else: bot = H * (1 - eio(x - 1)); d.rectangle((0, 0, W, bot), fill=col + (255,))

def frame(t):
    c = Image.new("RGBA", (W, H), NAVY + (255,))
    if t < T_ROUTE: scene_cover(c, t - T_COVER)
    elif t < T_DAYS: scene_route(c, t - T_ROUTE)
    elif t < T_SUM: scene_days(c, t - T_DAYS)
    elif t < T_OUT: scene_sum(c, t - T_SUM)
    else: scene_out(c, t - T_OUT)
    # шторки между сценами (центр шторки — момент смены сцены)
    cover_wipe(c, t, T_ROUTE - 0.5, GOLD); cover_wipe(c, t, T_DAYS - 0.5, NAVY)
    cover_wipe(c, t, T_SUM - 0.5, GOLD); cover_wipe(c, t, T_OUT - 0.5, NAVY)
    # финал: затемнение
    if t > TOTAL - 0.5:
        ImageDraw.Draw(c).rectangle((0, 0, W, H), fill=(0, 0, 0, int(255 * eio((t - TOTAL + 0.5) / 0.5))))
    return c.convert("RGB")

# ---------- звук: только мягкие синтез-эффекты ----------
def sfx():
    n = int(TOTAL * SR); out = np.zeros(n, np.float32); rng = np.random.default_rng(1)
    def add(t0, sig, db):
        i = int(t0 * SR)
        if i < 0 or i >= n: return
        j = min(n, i + len(sig)); out[i:j] += sig[:j - i] * 10 ** (db / 20)
    def whoosh(d=0.55):
        m = int(d * SR); x = rng.standard_normal(m).astype(np.float32); y = np.zeros(m, np.float32); v = 0.0
        k = np.linspace(0.03, 0.2, m)
        for i in range(m): v += k[i] * (x[i] - v); y[i] = v
        return y * np.sin(np.linspace(0, np.pi, m)) ** 2 * 3
    def pop(f=600, d=0.1):
        tt = np.arange(int(d * SR)) / SR
        return np.sin(2 * np.pi * (f + 400 * np.exp(-tt * 50)) * tt) * np.exp(-tt * 40)
    def tick():
        tt = np.arange(int(0.03 * SR)) / SR; return np.sin(2 * np.pi * 2200 * tt) * np.exp(-tt * 200)
    W1 = whoosh()
    for t0 in (T_ROUTE, T_DAYS, T_SUM, T_OUT): add(t0 - 0.55, W1, -16)
    for i in range(1, N_DAYS): add(T_DAYS + i * DAY_LEN - 0.25, whoosh(0.45), -19)
    for i in range(6): add(T_ROUTE + 0.6 + 3.2 * eio_inv(i / 5) - 0.02, tick(), -20)
    for k in range(4): add(T_SUM + 0.3 + k * 0.22, pop(520 + k * 60), -18)
    add(T_OUT + 0.15, pop(440, 0.18), -14)
    add(0.35, pop(500, 0.16), -16)
    return out

def eio_inv(y):
    lo, hi = 0.0, 1.0
    for _ in range(40):
        m = (lo + hi) / 2
        if eio(m) < y: lo = m
        else: hi = m
    return lo

def main():
    out = sys.argv[1]
    if "--sheet" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--sheet") + 1].split(",")]
        cols = 8; rows = math.ceil(len(ts) / cols)
        sh = Image.new("RGB", (cols * 270, rows * 480), "black")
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
    N = int(round(TOTAL * FPS))
    for i in range(N):
        enc.stdin.write(np.asarray(frame(i / FPS)).tobytes())
    enc.stdin.close(); enc.wait(); os.remove(aw)

if __name__ == "__main__":
    print("длительность", round(TOTAL, 1)); main()
