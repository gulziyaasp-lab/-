#!/usr/bin/env python3
"""Видео-сторис «Горящий тур»: фон — пляжные кадры, карточка (как в build2.py) собирается
по элементам с анимацией, цена со счётчиком, кнопка пульсирует. Музыка Mixkit «Summer Fun».
python3 video.py [--sheet]"""
import os, sys, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from build2 import W, H, BLUE, NAVY, INK, GREY, HOT, STAR, WHITE, F, tw, wrap, star, flame

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30; DUR = 13.0
T = dict(key="vietnam_boulevard", country="Вьетнам", city="Фукуок", route="Астана → Вьетнам", date="30.12", nights="6 ночей",
         meal="BB", stars=3, hotel="Boulevard Hotel Phu Quoc, 3*", room="Superior Garden View Room · 2Ad", price=1_230_000)
OUT = os.path.join(HERE, f"out/{T['key']}.mp4")
PQ = os.path.join(HERE, "../phuquoc/src")
CLIPS = [(f"{PQ}/1573.mp4", 4.0, 3.4), (f"{PQ}/2888.mp4", 0.2, 3.4), (f"{PQ}/4686.mp4", 1.0, 3.2), (f"{PQ}/44499.mp4", 3.0, DUR)]

# ---------- фон: клипы встык, медленный наезд ----------
def clip_frames():
    t_acc = 0.0
    for k, (path, ss, d) in enumerate(CLIPS):
        d = min(d, DUR - t_acc)
        n = int(round(d * FPS))
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(ss), "-i", path, "-t", f"{d + 0.2:.2f}",
                              "-vf", f"scale=-2:{H}:flags=lanczos,crop={W}:{H},fps={FPS},eq=saturation=1.12:contrast=1.04",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        last = None
        for i in range(n):
            b = p.stdout.read(W * H * 3)
            if len(b) == W * H * 3: last = Image.frombuffer("RGB", (W, H), b)
            z = 1.0 + 0.06 * i / max(1, n)
            cw, ch = W / z, H / z
            yield last.resize((W, H), Image.BICUBIC, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))
        p.kill(); t_acc += d
        if t_acc >= DUR - 1e-6: return

# ---------- элементы карточки ----------
def piece(fn):
    """рисует fn(d) на прозрачном кадре и обрезает по содержимому → (img, x, y)"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fn(ImageDraw.Draw(im))
    bb = im.getbbox(); return im.crop(bb), bb[0], bb[1]

def ctext_at(y, t, f, fill, maxw=860):
    while tw(ImageDraw.Draw(Image.new("L", (1, 1))), t, f) > maxw: f = ImageFont.truetype(f.path, f.size - 3)
    def fn(d):
        bb = d.textbbox((0, 0), t, font=f); d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y - bb[1]), t, font=f, fill=fill)
    im, x, yy = piece(fn); return im, x, yy, yy + im.height

def pill_row(row, y, f, h=74, gap=16):
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    ws = [tw(d0, t, f) + 64 for t in row]; x = (W - sum(ws) - gap * (len(ws) - 1)) / 2; out = []
    for t, w in zip(row, ws):
        def fn(d, x=x, t=t, w=w):
            d.rounded_rectangle((x, y, x + w, y + h), h // 2, fill=NAVY)
            bb = d.textbbox((0, 0), t, font=f)
            d.text((x + (w - (bb[2] - bb[0])) / 2 - bb[0], y + (h - (bb[3] - bb[1])) / 2 - bb[1]), t, font=f, fill=WHITE)
        out.append(piece(fn)); x += w + gap
    return out, y + h + gap

def shadow_layer(box, r, blur, a, dy):
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle((box[0], box[1] + dy, box[2], box[3] + dy), r, fill=a)
    sh = Image.new("RGBA", (W, H), (10, 30, 60, 255)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(blur))); return sh

EL = []  # (img, x, y, t0, anim)
def add(p, t0, anim="rise"): EL.append((p[0], p[1], p[2], t0, anim))

top = 372; y = top + 80
title = ctext_at(y, T["country"], F("Black", 150), NAVY); add(title[:3], 0.85, "blur"); y = title[3] + 46
city = ctext_at(y, T["city"], F("ExtraBold", 80), BLUE); add(city[:3], 1.25, "rise"); y = city[3] + 44
fP = F("Bold", 44)
r1, y = pill_row([T["route"], T["date"]], y, fP); r2, y = pill_row([T["nights"], T["meal"]], y, fP)
for k, p in enumerate(r1 + r2): add(p, 1.6 + 0.14 * k, "pop")
y += 28
for i in range(T["stars"]):
    cx = W / 2 + (i - (T["stars"] - 1) / 2) * 64
    add(piece(lambda d, cx=cx, y=y: star(d, cx, y + 26, 29, STAR)), 2.3 + 0.1 * i, "pop")
y += 78
fh = F("Bold", 56); dd = ImageDraw.Draw(Image.new("L", (1, 1)))
for k, line in enumerate(wrap(dd, T["hotel"], fh, 820)):
    l = ctext_at(y, line, fh, INK); add(l[:3], 2.75 + 0.15 * k, "rise"); y = l[3] + 18
room = ctext_at(y + 6, T["room"], F("Medium", 38, False), GREY); add(room[:3], 3.2, "rise"); y = room[3] + 52
# цена — динамическая
fn_, fk = F("Black", 150), F("Bold", 46)
full = f'{T["price"]:,}'.replace(",", " ")
while tw(dd, full, fn_) + 18 + tw(dd, "KZT", fk) > 860: fn_ = ImageFont.truetype(fn_.path, fn_.size - 6)
bbp = dd.textbbox((0, 0), full, font=fn_); PRICE_BASE = y + (bbp[3] - bbp[1]); PRICE_W = tw(dd, full, fn_) + 18 + tw(dd, "KZT", fk)
PRICE_T0, PRICE_T1 = 3.7, 5.0
def price_img(v):
    num = f"{v:,}".replace(",", " ")
    im = Image.new("RGBA", (int(PRICE_W) + 40, bbp[3] + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = 20; base = bbp[3] + 20
    d.text((x + tw(d, full, fn_) - tw(d, num, fn_), base), num, font=fn_, fill=BLUE, anchor="ls")  # выравнивание по правому краю
    d.text((x + tw(d, full, fn_) + 18, base), "KZT", font=fk, fill=GREY, anchor="ls")
    return im
PRICE_XY = ((W - PRICE_W) / 2 - 20, PRICE_BASE - bbp[3] - 20)
y = PRICE_BASE + 30
line = piece(lambda d, y=y: d.line((180, y, W - 180, y), fill=(214, 220, 232), width=3)); add(line, 5.1, "fade"); y += 26
for k, s in enumerate(["*Цена актуальна на момент публикации и может измениться.",
                       "Точную стоимость рассчитает менеджер при бронировании."]):
    l = ctext_at(y, s, F("Medium", 28, False), GREY, maxw=880); add(l[:3], 5.2 + 0.1 * k, "fade"); y = l[3] + 14
bot = y + 70
BOX = (60, top, W - 60, bot)
CARD_SH = shadow_layer(BOX, 56, 30, 110, 16)
card2 = CARD_SH.copy(); ImageDraw.Draw(card2).rounded_rectangle(BOX, 56, fill=(255, 255, 255, 250))
CARD = card2.crop((0, top - 60, W, bot + 120)); CARD_Y = top - 60
# ярлык и кнопка
fT = F("ExtraBold", 50); tt = "Горящий тур"; tw_ = tw(dd, tt, fT) + 150; th = 96; tx = (W - tw_) / 2; ty = top - th / 2
def tag_fn(d):
    d.rounded_rectangle((tx, ty, tx + tw_, ty + th), th // 2, fill=HOT); flame(d, tx + 62, ty + th / 2 + 2, 36, WHITE)
    bb = d.textbbox((0, 0), tt, font=fT); d.text((tx + 100 - bb[0], ty + (th - (bb[3] - bb[1])) / 2 - bb[1]), tt, font=fT, fill=WHITE)
TAG = piece(tag_fn)
fB = F("ExtraBold", 52); bt = "Бронируйте в Direct"; bw = tw(dd, bt, fB) + 130; bh = 98; bx = (W - bw) / 2; by = bot - bh / 2
def btn_fn(d):
    d.rounded_rectangle((bx, by, bx + bw, by + bh), bh // 2, fill=HOT)
    bb = d.textbbox((0, 0), bt, font=fB); d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], by + (bh - (bb[3] - bb[1])) / 2 - bb[1]), bt, font=fB, fill=WHITE)
BTN = piece(btn_fn)
BTN_SH = shadow_layer((bx, by, bx + bw, by + bh), bh // 2, 16, 130, 10).crop((0, int(by) - 60, W, int(by + bh) + 80)); BTN_SH_Y = int(by) - 60
TAG_SH = shadow_layer((tx, ty, tx + tw_, ty + th), th // 2, 14, 110, 8).crop((0, int(ty) - 50, W, int(ty + th) + 60)); TAG_SH_Y = int(ty) - 50

# ---------- анимация ----------
def ease_out(p): return 1 - (1 - p) ** 3
def back_out(p, s=2.0): p -= 1; return 1 + (s + 1) * p ** 3 + s * p ** 2
def alpha(im, a):
    if a >= 1: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a))); return im
def put(fr, im, x, y, sc=1.0, a=1.0, blur=0):
    if a <= 0.01: return
    if sc != 1.0:
        nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
        x += (im.width - nw) / 2; y += (im.height - nh) / 2; im = im.resize((nw, nh), Image.BILINEAR)
    if blur > 0.4: im = im.filter(ImageFilter.GaussianBlur(blur))
    fr.alpha_composite(alpha(im, a), (int(x), int(y)))

CARD_T0 = 0.30
def render(bg, t):
    fr = bg.convert("RGBA")
    # карточка выезжает снизу
    p = min(1, max(0, (t - CARD_T0) / 0.55))
    if p <= 0: return fr.convert("RGB")
    e = back_out(p, 1.3); put(fr, CARD, 0, CARD_Y + 260 * (1 - e), a=min(1, p * 2.5))
    for im, x, y, t0, anim in EL:
        if t < t0: continue
        q = min(1, (t - t0) / (0.34 if anim != "fade" else 0.4)); e = ease_out(q)
        if anim == "rise": put(fr, im, x, y + 30 * (1 - e), a=min(1, q * 2.2))
        elif anim == "blur": put(fr, im, x, y, sc=1.08 - 0.08 * e, a=min(1, q * 2), blur=12 * (1 - e))
        elif anim == "pop": put(fr, im, x, y, sc=0.5 + 0.5 * back_out(q) if q < 1 else 1.0, a=min(1, q * 3))
        else: put(fr, im, x, y, a=q)
    if t >= PRICE_T0:
        q = min(1, (t - PRICE_T0) / (PRICE_T1 - PRICE_T0)); v = int(round(T["price"] * ease_out(q) / 1000)) * 1000
        k = min(1, (t - PRICE_T0) / 0.42)
        sc = 0.55 + 0.45 * back_out(k) if k < 1 else (1.0 + 0.05 * math.sin(min(1, (t - PRICE_T1) / 0.3) * math.pi) if t >= PRICE_T1 else 1.0)
        put(fr, price_img(v), *PRICE_XY, sc=sc, a=min(1, k * 3))
    # ярлык
    if t >= 0.55:
        k = min(1, (t - 0.55) / 0.4); sc = 0.5 + 0.5 * back_out(k) if k < 1 else 1.0
        put(fr, TAG_SH, 0, TAG_SH_Y, a=min(1, k * 2)); put(fr, *TAG, sc=sc, a=min(1, k * 3))
    # кнопка: появляется и пульсирует
    if t >= 5.6:
        k = min(1, (t - 5.6) / 0.42)
        sc = 0.5 + 0.5 * back_out(k) if k < 1 else 1.0 + 0.045 * max(0, math.sin((t - 6.0) * math.pi / 0.6)) ** 2 * (((t - 6.0) % 1.8) < 0.6)
        put(fr, BTN_SH, 0, BTN_SH_Y, a=min(1, k * 2)); put(fr, *BTN, sc=sc, a=min(1, k * 3))
    # блик по кнопке
    if t >= 6.6:
        ph = (t - 6.6) % 2.4
        if ph < 0.6:
            gx = bx - 120 + (bw + 240) * ph / 0.6
            g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).polygon([(gx, by), (gx + 50, by), (gx + 10, by + bh), (gx - 40, by + bh)], fill=(255, 255, 255, 110))
            m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle((bx, by, bx + bw, by + bh), bh // 2, fill=255)
            g.putalpha(Image.composite(g.getchannel("A").filter(ImageFilter.GaussianBlur(6)), Image.new("L", (W, H), 0), m)); fr.alpha_composite(g)
    if t > DUR - 0.4: fr = Image.blend(fr, Image.new("RGBA", (W, H), (0, 0, 0, 255)), (t - DUR + 0.4) / 0.4)
    return fr.convert("RGB")

def sfx(path):
    sr = 48000; n = int(DUR * sr) + sr; a = np.zeros(n, np.float32); rng = np.random.default_rng(3)
    def addw(t, sig, g):
        s = int(t * sr); e = min(n, s + len(sig)); a[s:e] += sig[: e - s] * g
    def pop(f=760, d=0.16):
        m = int(d * sr); tt = np.arange(m) / sr; fr = f * (1 + 0.5 * np.exp(-tt * 60))
        return (np.sin(2 * np.pi * np.cumsum(fr) / sr) * np.exp(-tt * 28)).astype(np.float32)
    def tick(d=0.03):
        m = int(d * sr); tt = np.arange(m) / sr; return (np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt * 180)).astype(np.float32)
    def whoosh(d=0.5):
        m = int(d * sr); x = rng.standard_normal(m).astype(np.float32); env = np.sin(np.linspace(0, np.pi, m)) ** 2
        y = np.convolve(x, np.ones(18) / 18, "same") - np.convolve(x, np.ones(90) / 90, "same")
        return (y * env / (np.abs(y).max() + 1e-6)).astype(np.float32)
    db = lambda x: 10 ** (x / 20)
    addw(CARD_T0 - 0.1, whoosh(0.6), db(-20)); addw(0.55, pop(), db(-22))
    for im, x, y, t0, anim in EL:
        if anim == "pop": addw(t0, pop(900, 0.12), db(-30))
    addw(PRICE_T0, pop(700), db(-18)); k = PRICE_T0 + 0.1
    while k < PRICE_T1: addw(k, tick(), db(-32)); k += 0.07
    addw(5.6, pop(820), db(-20))
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    if "--sheet" in sys.argv:
        want = [0.5, 1.0, 1.9, 2.6, 3.3, 4.2, 5.4, 6.0, 7.0, 10.5, 12.8]; idx = {int(round(x * FPS)) for x in want}; shots = []
        for i, bg in enumerate(clip_frames()):
            if i in idx: shots.append(render(bg, i / FPS).resize((360, 640)))
        sh = Image.new("RGB", (6 * 360, 2 * 640))
        for k, s in enumerate(shots): sh.paste(s, ((k % 6) * 360, (k // 6) * 640))
        sh.save(os.path.join(HERE, "out/video_sheet.jpg"), quality=85); print("sheet"); sys.exit()
    tmpv = OUT + ".v.mp4"; sw = os.path.join(HERE, "out/video_sfx.wav"); sfx(sw)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", tmpv], stdin=subprocess.PIPE)
    for i, bg in enumerate(clip_frames()):
        enc.stdin.write(render(bg, i / FPS).tobytes())
    enc.stdin.close(); enc.wait()
    mus = os.path.join(HERE, "src/music_summer.mp3")
    fc = (f"[0:a]aresample=48000,atrim=0:{DUR},afade=t=in:d=0.2,afade=t=out:st={DUR - 1.2}:d=1.2,volume=0.55[m];"
          f"[1:a]aresample=48000[s];[m][s]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11,atrim=0:{DUR}[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mus, "-i", sw, "-i", tmpv, "-filter_complex", fc, "-map", "2:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", str(DUR), OUT], check=True)
    os.remove(tmpv); print("OK", OUT)
