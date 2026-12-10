#!/usr/bin/env python3
"""Монтаж «Дубай на декабрьские» — говорящая голова, 4 клипа. Стиль «Цены: синие плашки» (taste.md):
субтитры над головой (мелкий белый + сжатый капс), синие плашки, цены со счётчиком под лицом. Без музыки.
python3 build.py [out.mp4] [--sheet]"""
import sys, os, math, subprocess, wave, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = [os.path.join(HERE, f"src/d{i}.mov") for i in (1, 2, 3, 4)]
OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "out/dubai_deals_v1.mp4")
SHEET = "--sheet" in sys.argv
W, H, FPS = 1080, 1920, 30
NF = [637, 575, 419, 296]
OFF = [sum(NF[:i]) / FPS for i in range(4)]
HOLD = 0.7
END = sum(NF) / FPS
TOTAL = END + HOLD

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
    """Синяя плашка «507 000 ₸» (точная цена — без «от»)."""
    num = f"{val:,}".replace(",", " ")
    sz = 190
    while True:
        b = text_img(num, F("Black", sz), WHITE, squeeze=0.82, track=-3)
        c = text_img("₸", F("Black", int(sz * 0.63)), WHITE)
        gap = 24; px, py = 64, 44
        cw = b.width + gap + c.width
        if cw + 2 * px <= 900 or sz < 120: break
        sz -= 8
    bw = max(full_w or 0, cw + 2 * px); bh = b.height + 2 * py
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    g = Image.new("RGBA", (1, bh))
    for y in range(bh):
        k = y / bh; g.putpixel((0, y), tuple(int(BLUE2[i] * (1 - k) + BLUE[i] * k) for i in range(3)) + (255,))
    g = g.resize((bw, bh)); m = Image.new("L", (bw, bh), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, bw - 1, bh - 1), 52, fill=255)
    im.paste(g, (0, 0), m)
    ImageDraw.Draw(im).rounded_rectangle((2, 2, bw - 3, bh - 3), 50, outline=(255, 255, 255, 90), width=2)
    x = (bw - cw) // 2; base = py + b.height
    im.alpha_composite(b, (x, py)); x += b.width + gap
    im.alpha_composite(c, (x, base - c.height))
    return shadowed(im, 30, 150, 18, (20, 70, 200))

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
def group(t0, t1, rows, y_bottom=505):
    """rows: [(kind, text, t, color)] kind: s=small, b=big, p=pill, pw=white pill"""
    BP.update(r[1] for r in rows if r[0] == "bp"); imgs = []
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

BP = set()
O1, O2, O3, O4 = OFF
# ---------- субтитры над головой ----------
# клип 1
group(0.00, 1.34, [("s", "я знаю,", 0.0, None), ("b", "как провести", 0.62, None)])
group(1.34, 2.58, [("s", "декабрьские", 1.36, None), ("b", "праздники", 2.02, None)])
group(2.58, 4.08, [("s", "очень выгодно", 2.60, None), ("b", "интересно", 3.40, None)])
group(4.08, 5.74, [("s", "и на берегу", 4.10, None), ("b", "моря", 5.04, None)])
group(5.74, 7.88, [("s", "предлагаю полететь", 5.78, None), ("b", "в Эмираты", 7.10, None)])
group(7.88, 9.20, [("s", "а именно", 7.90, None), ("bp", "Дубай", 8.40, None)])
group(9.20, 11.90, [("s", "цена", 10.10, None)])
group(11.90, 13.36, [("s", "отель", 11.93, None), ("bb", "Queen Elizabeth", 12.25, None)])
group(13.36, 15.50, [("s", "вылет", 13.38, None), ("bp", "14 декабря", 13.86, None)])
group(15.50, 16.45, [("bp", "6 ночей", 15.52, None)])
group(16.45, 18.36, [("s", "следующий отель", 16.47, None), ("bb", "Millennium Place", 17.20, None)])
group(18.36, 19.24, [("s", "Millennium Place", 18.36, None), ("bb", "Barsha Heights", 18.38, None)])
group(19.24, O2 + 1.00, [("s", "цена", 19.26, None)])
# клип 2
o = O2
group(o + 1.00, o + 2.60, [("s", "из пятизвёздочных", 1.02 + o, None), ("b", "отелей", 2.06 + o, None)])
group(o + 2.60, o + 5.95, [("bb", "Grand Cosmopolitan", o + 2.62, None), ("s", "район Аль-Барша", o + 4.62, None)])
group(o + 5.95, o + 8.56, [("s", "цена", o + 6.14, None)])
group(o + 8.56, o + 10.12, [("s", "это очень", o + 8.56, None), ("b", "выгодные цены", o + 9.18, None)])
group(o + 10.12, o + 12.30, [("s", "а если у вас", o + 10.14, None), ("bp", "2 взрослых + 2 детей", o + 10.86, None)])
group(o + 12.30, o + 14.78, [("s", "и хотите отдохнуть", o + 12.30, None), ("b", "в отеле", o + 13.92, None)])
group(o + 14.78, o + 16.22, [("s", "на", o + 14.80, None), ("b", "первой линии", o + 14.96, None)])
group(o + 16.22, o + 17.76, [("s", "с питанием", o + 16.28, None), ("bp", "all inclusive", o + 16.72, None)])
group(o + 17.76, O3, [("s", "тоже есть", o + 17.78, None), ("b", "вариант", o + 18.64, None)])
# клип 3
o = O3
group(o + 0.00, o + 3.70, [("s", "отель", o + 0.0, None), ("bb", "DoubleTree by Hilton", o + 0.70, None), ("s", "Marjan Island", o + 1.90, None)])
group(o + 3.70, o + 4.80, [("s", "в эмирате", o + 3.10, None), ("b", "Рас-эль-Хайма", o + 3.82, None)])
group(o + 4.80, o + 7.05, [("s", "питание", o + 5.02, None), ("bp", "all inclusive", o + 5.95, None)])
group(o + 7.05, o + 9.50, [("s", "и повторяю", o + 7.08, None), ("b", "даты", o + 8.60, None)])
group(o + 9.50, O4, [("s", "вылет", o + 9.55, None), ("bp", "14 — 20 декабря", o + 10.32, None)])
# клип 4
o = O4
group(o + 0.00, o + 2.66, [("s", "и цена на тот отель", o + 0.0, None), ("s", "который я озвучивала", o + 1.58, None)])
group(o + 2.66, o + 4.20, [("bb", "DoubleTree by Hilton", o + 2.66, None)])
group(o + 4.20, o + 5.58, [("s", "питание", o + 4.22, None), ("b", "всё включено", o + 4.58, None)])
group(o + 5.58, o + 7.70, [("s", "цена", o + 5.62, None)])
group(o + 7.70, TOTAL + 1, [("s", "поверьте, это очень", o + 7.70, None), ("b", "выгодные цены", o + 8.65, None)])

# ---------- карточка цены под лицом ----------
WH = []; PUNCH = []
def card(t_in, t_out, price, t_price, t_end, tags=()):
    """tags: [(text, t, style)] style: w=белая, b=синяя — пилюли под ценой"""
    WH.append(t_price); PUNCH.append(t_price)
    final = price_plate(price); fw = final.width - 2 * 90
    def mk(t, price=price, t0=t_price, t1=t_end, fw=fw):
        p = min(1, max(0, (t - t0) / max(0.2, t1 - t0)))
        v = int(round(price * ease_out(p) / 1000)) * 1000
        return price_plate(v, fw)
    ELS.append(El(final, W / 2, 1330, t_price, t_out, "pop", 0.42, maker=mk)); ELS[-1].cnt_end = t_end
    if tags:
        ims = [pill(tx, 56, WHITE, BLUE, w="Bold", px=38, py=18, border=(190, 214, 255)) if st == "w" else
               pill(tx, 56, BLUE, WHITE, w="Bold", px=38, py=18) for tx, _, st in tags]
        gap = -60; tw = sum(i.width for i in ims) + gap * (len(ims) - 1); x = W / 2 - tw / 2
        for im, (tx, t, st) in zip(ims, tags):
            ELS.append(El(im, x + im.width / 2, 1525, t, t_out, "rise", 0.24)); x += im.width + gap

card(10.46, 16.45, 507000, 10.48, 11.78, [("на двоих", 10.9, "w"), ("6 ночей", 15.52, "b")])
card(19.50, O2 + 1.00, 539000, 19.50, 20.74, [("на двоих", O2 + 0.22, "w")])
card(O2 + 6.94, O2 + 10.12, 626000, O2 + 6.94, O2 + 8.16, [("5 звёзд", O2 + 7.2, "b"), ("на двоих", O2 + 7.6, "w")])
card(O4 + 5.93, TOTAL + 1, 1125000, O4 + 5.93, O4 + 7.30, [("2 + 2", O4 + 6.4, "b"), ("всё включено", O4 + 6.7, "w")])

# ---------- зум камеры на лице (без осветления — человек в кадре) ----------
def zoom(t):
    i = max(k for k in range(4) if OFF[k] <= t) if t < END else 3
    z = 1.0 + 0.04 * min(1, (t - OFF[i]) / (NF[i] / FPS))
    for p in PUNCH:
        if p <= t < p + 3.0: z += 0.06 * ease_out(min(1, (t - p) / 0.35))
    return z

def apply_zoom(im, z):
    if z <= 1.001: return im
    cw, ch = W / z, H / z; cx, cy = 540, 860
    x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, cy - ch * 0.45), H - ch)
    return im.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))

def render_frame(src, t):
    fr = apply_zoom(src, zoom(t)).convert("RGBA")
    for e in ELS: e.draw(fr, t)
    return fr.convert("RGB")

def frames():
    i = 0; last = None
    for path in SRC:
        for im in reader(path):
            last = im; yield i, im; i += 1
    for _ in range(int(HOLD * FPS)):
        yield i, last; i += 1

# ---------- кадры ----------
def reader(path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-"],
                         stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield Image.frombuffer("RGB", (W, H), b)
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
    for a_ in WH: add(a_ - 0.08, whoosh(0.36), db(-25))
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
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    if SHEET:
        want = [float(x) for x in os.environ["TIMES"].split(",")]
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
        if i % 300 == 0: print("frame", i, flush=True)
    enc.stdin.close(); enc.wait()
    ins = []
    for k, s in enumerate(SRC): ins += ["-i", s]
    fc = ("".join(f"[{k}:a]aresample=48000,atrim=0:{NF[k] / FPS:.4f},asetpts=N/SR/TB[a{k}];" for k in range(4)) +
          "[a0][a1][a2][a3]concat=n=4:v=0:a=1,highpass=f=70,afftdn=nr=8,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000,"
          f"apad=pad_dur={HOLD + 0.2}[v];[4:a]aresample=48000[s];[v][s]amix=inputs=2:normalize=0:duration=first,"
          f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,atrim=0:{TOTAL:.3f}[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-i", sfxw, "-i", tmpv, "-filter_complex", fc,
                    "-map", "5:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-t", f"{TOTAL:.3f}", OUT], check=True)
    os.remove(tmpv); print("OK", OUT, round(TOTAL, 2))
