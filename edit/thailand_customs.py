#!/usr/bin/env python3
"""Анимированный рилс «Как в Таиланде вскрывают чемоданы» в фирменном стиле.
Без исходного видео: всё рисуется кодом (PIL) и собирается ffmpeg.
python3 thailand_customs.py out.mp4"""
import json, math, os, subprocess, sys, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
BLUE, NAVY, SKY, ORANGE, WHITE = (30,136,229), (13,35,74), (125,200,255), (255,170,30), (255,255,255)
RED, GREEN, GREY = (229,57,53), (67,160,71), (120,134,156)
FD = "/usr/share/fonts/opentype/inter/"
F = lambda w, s: ImageFont.truetype(FD + f"Inter-{w}.otf", s)
HERE = os.path.dirname(os.path.abspath(__file__))
END = json.load(open(os.path.join(HERE, "config.json")))["end_card"]

DUR_MAIN, EC = 19.0, 1.6
TOTAL = DUR_MAIN + EC
BELT_Y = 1190                       # верх ленты
CX = W // 2

# ---------- сценарий ----------
HOOK = ("КАК В ТАИЛАНДЕ\nВСКРЫВАЮТ ЧЕМОДАНЫ", ["ЧЕМОДАНЫ"], 0.0, 3.0)
SUBS = [
    (0.3, 3.0, "Летите в Таиланд? Вот что ищут в багаже", ["Таиланд?"]),
    (3.0, 6.0, "Таможня просвечивает багаж рентгеном", ["рентгеном"]),
    (6.0, 8.3, "Нашли подозрительное — вскрывают при вас", ["вскрывают"]),
    (8.3, 11.0, "Вейпы запрещены: конфискация, штраф и даже тюрьма", ["запрещены:", "тюрьма"]),
    (11.0, 13.5, "Сигареты — не больше 200 штук", ["200"]),
    (13.5, 16.0, "Алкоголь — не больше 1 литра", ["1", "литра"]),
    (16.0, 19.0, "Проверьте чемодан до вылета", ["до", "вылета"]),
]
ITEMS = [  # (появление, вид, заголовок, подпись, цвет плашки)
    (8.5, "vape", "ВЕЙП", "ЗАПРЕЩЁН", RED),
    (11.0, "cigs", "СИГАРЕТЫ", "ДО 200 ШТ.", ORANGE),
    (13.5, "bottle", "АЛКОГОЛЬ", "ДО 1 Л", ORANGE),
]
CTA_T = 16.0

# ---------- утилиты ----------
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
lerp = lambda a, b, k: a + (b - a) * k
ease = lambda k: 0.5 - 0.5 * math.cos(math.pi * clamp(k))
def back(k, s=1.7):
    k = clamp(k) - 1
    return k * k * ((s + 1) * k + s) + 1
def prog(t, a, d): return clamp((t - a) / d)

def words_line(d, x, y, words, font, accents, fill=WHITE, stroke=None):
    for w in words:
        col = ORANGE if w.strip(".,!?—:;«»") in [a.strip(".,!?—:;«»") for a in accents] else fill
        d.text((x, y), w, font=font, fill=col,
               stroke_width=stroke[0] if stroke else 0, stroke_fill=stroke[1] if stroke else None)
        x += d.textlength(w + " ", font=font)

# ---------- статичный фон: зал прилёта ----------
def make_bg():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H
        c = tuple(int(lerp(NAVY[j], BLUE[j], min(1, k * 1.6)) * (1 - 0.25 * max(0, k - 0.62))) for j in range(3))
        d.line((0, y, W, y), fill=c)
    # окна терминала с силуэтом пальм и самолётом
    for i in range(4):
        x0 = 40 + i * 255
        d.rounded_rectangle((x0, 560, x0 + 230, 900), 18, fill=(70, 160, 235))
        d.rectangle((x0, 820, x0 + 230, 900), fill=(255, 190, 120))
    for px in (150, 610, 900):
        d.line((px, 900, px + 12, 700), fill=NAVY, width=12)
        for a in range(0, 360, 60):
            r = math.radians(a)
            d.line((px + 12, 700, px + 12 + 70 * math.cos(r), 700 + 35 * math.sin(r) + 15), fill=NAVY, width=10)
    for i in range(4):
        x0 = 40 + i * 255
        d.rounded_rectangle((x0, 560, x0 + 230, 900), 18, outline=NAVY, width=10)
    # табло
    d.rounded_rectangle((60, 960, 1020, 1030), 14, fill=(20, 28, 48))
    f = F("Bold", 34)
    d.text((90, 975), "ARRIVALS  ·  BKK  ·  CUSTOMS / ТАМОЖНЯ", font=f, fill=ORANGE)
    # лента
    d.rectangle((0, BELT_Y, W, BELT_Y + 70), fill=(40, 46, 60))
    d.rectangle((0, BELT_Y + 70, W, BELT_Y + 120), fill=(26, 30, 40))
    d.rectangle((0, BELT_Y + 120, W, H), fill=(18, 40, 80))
    return im

def draw_belt(d, t, moving):
    off = int((t * 220) % 60) if moving else 0
    for x in range(-60 + off, W + 60, 60):
        d.line((x, BELT_Y + 6, x, BELT_Y + 64), fill=(62, 70, 88), width=4)

# ---------- рентген-тоннель ----------
TUN = (340, 1020, 740, BELT_Y + 70)
def draw_tunnel(d, t, glow):
    x0, y0, x1, y1 = TUN
    d.rounded_rectangle((x0, y0 - 40, x1, y1), 26, fill=(200, 208, 222))
    d.rectangle((x0 + 30, y0, x1 - 30, y1), fill=(30, 34, 48))
    for i in range(10):  # шторки
        xx = x0 + 34 + i * 33
        d.rectangle((xx, y0 + 4, xx + 26, y1 - 8), fill=(55, 62, 80) if not glow else (90, 40, 40))
    d.rounded_rectangle((x0 + 130, y0 - 30, x1 - 130, y0 - 6), 8, fill=RED if glow and int(t * 6) % 2 else (150, 150, 160))
    d.text((x0 + 140, y0 - 32), "X-RAY", font=F("Black", 24), fill=WHITE)

# ---------- чемодан ----------
SW, SH = 420, 300
def draw_suitcase(im, x, y, open_k=0.0, tint=None):
    """x — центр, y — низ чемодана. open_k 0..1 — откинутая крышка."""
    d = ImageDraw.Draw(im)
    body = (x - SW // 2, y - SH, x + SW // 2, y)
    col = tint or ORANGE
    if open_k > 0:
        lid_h = int(SH * 0.9 * open_k)
        d.rounded_rectangle((body[0], body[1] - lid_h, body[2], body[1] + 10), 26, fill=(210, 130, 20))
        if lid_h > 30: d.rounded_rectangle((body[0] + 18, body[1] - lid_h + 16, body[2] - 18, body[1] - 4), 12, fill=(90, 60, 40))
        # внутренняя «сетка»
        for i in range(1, 4):
            yy = body[1] - lid_h * i / 4
            if lid_h > 40: d.line((body[0] + 30, yy, body[2] - 30, yy), fill=(120, 85, 60), width=3)
    else:  # ручка сверху
        d.rounded_rectangle((x - 70, y - SH - 42, x + 70, y - SH + 10), 18, outline=NAVY, width=16)
    d.rounded_rectangle(body, 30, fill=col)
    if open_k > 0:  # открытая полость с вещами
        d.rounded_rectangle((body[0] + 18, body[1] + 14, body[2] - 18, body[1] + 70), 16, fill=(60, 40, 30))
        d.ellipse((body[0] + 50, body[1] + 24, body[0] + 190, body[1] + 66), fill=(120, 200, 255))
        d.ellipse((body[0] + 170, body[1] + 20, body[0] + 330, body[1] + 66), fill=(240, 240, 245))
    for i in (1, 2, 3):  # рёбра
        xx = body[0] + SW * i / 4
        d.line((xx, body[1] + (90 if open_k > 0 else 30), xx, y - 30), fill=(225, 140, 15), width=8)
    # колёса
    for wx in (body[0] + 50, body[2] - 50):
        d.ellipse((wx - 22, y - 8, wx + 22, y + 36), fill=NAVY)
    # бирка BKK
    d.rounded_rectangle((body[2] - 120, y - 120, body[2] - 30, y - 70), 10, fill=WHITE)
    d.text((body[2] - 108, y - 115), "BKK", font=F("Black", 30), fill=NAVY)

# ---------- предметы ----------
def draw_item(d, kind, cx, cy, s=1.0):
    if kind == "vape":
        d.rounded_rectangle((cx - 28 * s, cy - 95 * s, cx + 28 * s, cy + 95 * s), 22 * s, fill=(50, 56, 72))
        d.rounded_rectangle((cx - 16 * s, cy - 130 * s, cx + 16 * s, cy - 90 * s), 10 * s, fill=(30, 30, 36))
        d.rounded_rectangle((cx - 18 * s, cy - 60 * s, cx + 18 * s, cy - 5 * s), 8 * s, fill=(130, 90, 230))
        d.ellipse((cx - 9 * s, cy + 40 * s, cx + 9 * s, cy + 58 * s), fill=(80, 220, 255))
    elif kind == "cigs":
        d.rounded_rectangle((cx - 120 * s, cy - 70 * s, cx + 120 * s, cy + 70 * s), 12 * s, fill=WHITE)
        d.rectangle((cx - 120 * s, cy - 70 * s, cx + 120 * s, cy - 20 * s), fill=RED)
        d.text((cx - 55 * s, cy - 10 * s), "200", font=F("Black", int(56 * s)), fill=NAVY)
    elif kind == "bottle":
        d.rounded_rectangle((cx - 45 * s, cy - 40 * s, cx + 45 * s, cy + 120 * s), 22 * s, fill=GREEN)
        d.polygon([(cx - 45 * s, cy - 30 * s), (cx - 16 * s, cy - 90 * s), (cx + 16 * s, cy - 90 * s), (cx + 45 * s, cy - 30 * s)], fill=GREEN)
        d.rectangle((cx - 16 * s, cy - 130 * s, cx + 16 * s, cy - 88 * s), fill=GREEN)
        d.rectangle((cx - 18 * s, cy - 140 * s, cx + 18 * s, cy - 122 * s), fill=ORANGE)
        d.rounded_rectangle((cx - 38 * s, cy + 10 * s, cx + 38 * s, cy + 70 * s), 8 * s, fill=(245, 235, 210))
        d.text((cx - 22 * s, cy + 18 * s), "1L", font=F("Black", int(36 * s)), fill=NAVY)

# ---------- оверлеи ----------
def card_shadow(im, box, r=36, alpha=110):
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((box[0], box[1] + 12, box[2], box[3] + 12), r, fill=(0, 0, 0, alpha))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))

def hook_layer():
    text, acc, _, _ = HOOK
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    font = F("Black", 70); lines = text.split("\n")
    widths = [d.textlength(l, font=font) for l in lines]; lh = 88
    bw, bh = max(widths) + 90, lh * len(lines) + 70; bx, by = (W - bw) // 2, 220
    card_shadow(im, (bx, by, bx + bw, by + bh))
    d.rounded_rectangle((bx, by, bx + bw, by + bh), 36, fill=BLUE + (245,))
    rf = F("ExtraBold", 38); r = "ЛАЙФХАК ОТ АВИААГЕНТА"; rw = d.textlength(r, font=rf)
    d.rounded_rectangle(((W - rw) // 2 - 28, by - 34, (W + rw) // 2 + 28, by + 30), 30, fill=ORANGE)
    d.text(((W - rw) // 2, by - 25), r, font=rf, fill=NAVY)
    for i, l in enumerate(lines):
        words_line(d, (W - widths[i]) / 2, by + 42 + i * lh, l.split(" "), font, acc)
    return im

def sub_layer(text, acc):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); font = F("Black", 74)
    lines, cur = [], []
    for w in text.split(" "):
        if cur and d.textlength(" ".join(cur + [w]), font=font) > W - 140: lines.append(cur); cur = []
        cur.append(w)
    lines.append(cur)
    y = 1440
    for l in lines:
        lw = d.textlength(" ".join(l), font=font)
        words_line(d, (W - lw) / 2, y, l, font, acc, stroke=(10, NAVY))
        y += 94
    return im

def item_card(kind, title, note, col):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    box = (130, 250, W - 130, 640)
    card_shadow(im, box)
    d.rounded_rectangle(box, 36, fill=WHITE + (250,))
    draw_item(d, kind, 300, 450, 1.05)
    d.text((440, 330), title, font=F("Black", 64), fill=NAVY)
    nf = F("Black", 52); nw = d.textlength(note, font=nf)
    d.rounded_rectangle((440, 430, 440 + nw + 50, 510), 24, fill=col)
    d.text((465, 440), note, font=nf, fill=WHITE if col == RED else NAVY)
    if col == RED:  # перечёркнутый круг поверх вейпа
        d.ellipse((190, 320, 410, 580), outline=RED, width=16)
        d.line((215, 360, 385, 540), fill=RED, width=16)
    return im

def monitor_layer(t):
    """Экран рентгена: синий силуэт чемодана, мигающий вейп."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    box = (150, 250, W - 150, 760)
    card_shadow(im, box)
    d.rounded_rectangle(box, 30, fill=(20, 24, 36, 250))
    d.rounded_rectangle((box[0] + 20, box[1] + 20, box[2] - 20, box[3] - 20), 20, fill=(8, 30, 60))
    d.text((box[0] + 44, box[1] + 34), "X-RAY  SCAN", font=F("Black", 34), fill=SKY)
    sx0, sy0, sx1, sy1 = 270, 360, 810, 700
    d.rounded_rectangle((sx0, sy0, sx1, sy1), 30, outline=(90, 180, 255), width=8)
    for i, (ex, ey, ew, eh) in enumerate([(300, 400, 180, 110), (520, 390, 250, 90), (300, 560, 260, 100)]):
        d.rounded_rectangle((ex, ey, ex + ew, ey + eh), 20, fill=(40, 110, 190))
    hot = int(t * 5) % 2 == 0
    draw_item(d, "vape", 680, 590, 0.7)
    if hot:
        d.rounded_rectangle((620, 480, 740, 690), 16, outline=RED, width=8)
        d.text((760, 470), "!", font=F("Black", 90), fill=RED)
    # сканирующая линия
    scan_x = sx0 + (sx1 - sx0) * ((t * 0.9) % 1)
    d.line((scan_x, sy0, scan_x, sy1), fill=(120, 255, 200), width=6)
    return im

def stamp_layer():
    im = Image.new("RGBA", (500, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, 492, 162), 18, outline=RED, width=12)
    f = F("Black", 76); tw = d.textlength("ДОСМОТР", font=f)
    d.text(((500 - tw) / 2, 34), "ДОСМОТР", font=f, fill=RED)
    return im.rotate(-10, expand=True, resample=Image.BICUBIC)

def cta_layer():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    box = (50, 230, W - 50, 760)
    card_shadow(im, box)
    d.rounded_rectangle(box, 36, fill=WHITE + (250,))
    d.text((110, 270), "ЧЕК-ЛИСТ ПЕРЕД ТАИЛАНДОМ", font=F("Black", 46), fill=NAVY)
    rows = [("✕", RED, "Вейпы и жидкости — оставить дома"), ("✓", GREEN, "Сигареты — максимум 200 шт."),
            ("✓", GREEN, "Алкоголь — максимум 1 литр")]
    rf = F("Bold", 38); mf = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
    for i, (m, c, txt) in enumerate(rows):
        y = 370 + i * 90
        d.ellipse((110, y, 170, y + 60), fill=c)
        d.text((125 if m == "✓" else 126, y + 4), m, font=mf, fill=WHITE)
        d.text((195, y + 8), txt, font=rf, fill=NAVY)
    # плашка «Сохраняйте»
    sf = F("ExtraBold", 40); s = "Сохраняйте — пригодится перед вылетом"
    sw = d.textlength(s, font=sf)
    d.rounded_rectangle(((W - sw) / 2 - 30, 650, (W + sw) / 2 + 30, 730), 28, fill=ORANGE)
    d.text(((W - sw) / 2, 667), s, font=sf, fill=NAVY)
    return im

def endcard():
    im = Image.new("RGB", (W, H), BLUE); d = ImageDraw.Draw(im)
    for i in range(H):
        k = i / H; d.line((0, i, W, i), fill=tuple(int(SKY[j] * (1 - k) + BLUE[j] * k * 0.8 + NAVY[j] * k * 0.2) for j in range(3)))
    cx, cy = W // 2, 760
    for t in range(0, 360, 12):
        a = math.radians(t); x = cx - 330 + t * 1.6; y = cy + 40 * math.sin(a)
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=WHITE)
    px, py = cx + 270, cy - 10
    d.polygon([(px + 70, py), (px - 50, py - 14), (px - 50, py + 14)], fill=ORANGE)
    d.polygon([(px + 10, py), (px - 30, py - 60), (px - 45, py - 60), (px - 20, py)], fill=ORANGE)
    d.polygon([(px + 10, py), (px - 30, py + 60), (px - 45, py + 60), (px - 20, py)], fill=ORANGE)
    hf, tf = F("Black", 104), F("Bold", 50)
    hw = d.textlength(END["handle"], font=hf); d.text(((W - hw) / 2, 900), END["handle"], font=hf, fill=WHITE)
    tw = d.textlength(END["tagline"], font=tf); d.text(((W - tw) / 2, 1050), END["tagline"], font=tf, fill=NAVY)
    return im

def fade_in(layer, k, dy=0):
    """Появление оверлея: прозрачность + небольшой сдвиг снизу."""
    if k >= 1 and dy == 0: return layer
    a = layer.getchannel("A").point(lambda v: int(v * clamp(k)))
    out = layer.copy(); out.putalpha(a)
    if dy:
        moved = Image.new("RGBA", (W, H), (0, 0, 0, 0)); moved.alpha_composite(out, (0, int(dy * (1 - ease(k))))); return moved
    return out

# ---------- позиция чемодана во времени ----------
def suitcase_state(t):
    """(x, belt_moving, in_tunnel)"""
    if t < 3.0:   x = lerp(-260, CX, ease(t / 3.0)); return x, True
    if t < 6.0:   return CX, False                                  # стоит в тоннеле
    if t < 7.0:   return lerp(CX, CX, 1), False
    return CX, False

# ---------- звук ----------
def make_audio(path, sr=48000):
    n = int(TOTAL * sr); t = np.arange(n) / sr; a = np.zeros(n)
    bpm = 112; beat = 60 / bpm
    for k in range(int(DUR_MAIN / beat)):                     # бочка + хэт
        st = k * beat; i0 = int(st * sr); L = int(0.25 * sr); tt = np.arange(L) / sr
        kick = 0.55 * np.sin(2 * np.pi * (55 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9)
        a[i0:i0 + L] += kick[: max(0, min(L, n - i0))]
        j0 = int((st + beat / 2) * sr); hl = int(0.05 * sr)
        hat = 0.08 * np.random.default_rng(k).standard_normal(hl) * np.exp(-np.arange(hl) / sr * 70)
        a[j0:j0 + hl] += hat[: max(0, min(hl, n - j0))]
    chords = [(220, 277.18, 329.63), (196, 246.94, 293.66), (174.61, 220, 261.63), (196, 246.94, 293.66)]
    bar = beat * 4
    for k in range(int(DUR_MAIN / bar) + 1):                    # мягкий пэд
        i0 = int(k * bar * sr); L = min(int(bar * sr), n - i0, int(DUR_MAIN * sr) - i0)
        if L <= 0: break
        tt = np.arange(L) / sr; env = np.minimum(1, tt / 0.3) * np.minimum(1, (bar - tt) / 0.3)
        for f in chords[k % 4]: a[i0:i0 + L] += 0.045 * np.sin(2 * np.pi * f * tt) * env
    def put(st, sig):
        i0 = int(st * sr); L = min(len(sig), n - i0); a[i0:i0 + L] += sig[:L]
    def tone(f, d, vol, decay=6):
        tt = np.arange(int(d * sr)) / sr; return vol * np.sin(2 * np.pi * f * tt) * np.exp(-tt * decay)
    def whoosh(d=0.35, vol=0.25):
        L = int(d * sr); x = np.random.default_rng(1).standard_normal(L)
        x = np.convolve(x, np.ones(20) / 20, "same"); env = np.sin(np.pi * np.arange(L) / L) ** 2; return vol * x * env * 3
    for k in range(6): put(3.3 + k * 0.45, tone(1400, 0.18, 0.22, 4))   # сигнал рентгена
    put(6.25, tone(90, 0.4, 0.6, 7) + np.pad(0.2 * np.random.default_rng(2).standard_normal(int(0.08 * sr)), (0, int(0.32 * sr))))  # штамп
    put(7.4, whoosh(0.6, 0.3))
    for st, *_ in ITEMS: put(st - 0.1, whoosh()); put(st + 0.25, tone(880, 0.6, 0.25, 5))
    put(CTA_T, whoosh(0.4, 0.3))
    for st, f in ((DUR_MAIN - 0.1, 1046.5), (DUR_MAIN + 0.22, 783.99)):  # фирменный «дзинь»
        tt = np.arange(int(1.3 * sr)) / sr
        put(st, 0.32 * np.exp(-tt * 4.2) * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)))
    a *= np.minimum(1, (TOTAL - t) / 0.4)
    a = a / max(1e-9, np.abs(a).max()) * 0.89
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((a * 32767).astype("<i2").tobytes())

# ---------- рендер ----------
def main(out):
    tmp = tempfile.mkdtemp(prefix="th_")
    wav = os.path.join(tmp, "a.wav"); make_audio(wav)
    bg = make_bg().convert("RGBA")
    hook = hook_layer(); subs = [(a, b, sub_layer(s, acc)) for a, b, s, acc in SUBS]
    cards = [(st, item_card(k, ti, no, c)) for st, k, ti, no, c in ITEMS]
    stamp = stamp_layer(); cta = cta_layer(); ec = endcard().convert("RGBA")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    for fi in range(int(TOTAL * FPS)):
        t = fi / FPS
        if t >= DUR_MAIN:  # заставка выезжает снизу
            k = ease((t - DUR_MAIN) / 0.3)
            fr = frame(t, bg, hook, subs, cards, stamp, cta) if k < 1 else None
            if fr is None: fr = ec.copy()
            else: fr.alpha_composite(ec, (0, int(H * (1 - k))))
        else:
            fr = frame(t, bg, hook, subs, cards, stamp, cta)
        ff.stdin.write(fr.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait()
    print("OK", out, f"{TOTAL:.1f}s")

def frame(t, bg, hook, subs, cards, stamp, cta):
    t = min(t, DUR_MAIN - 1e-3)
    # лёгкий «наезд камеры» на досмотре
    zoom = 1 + 0.08 * ease(prog(t, 6.0, 1.2))
    im = bg.copy(); d = ImageDraw.Draw(im)
    moving = t < 3.0
    draw_belt(d, t, moving)
    x, _ = suitcase_state(t)
    open_k = ease(prog(t, 7.4, 0.8))
    in_tunnel = 2.6 < t < 6.0
    tunnel_alpha = 1 - ease(prog(t, 6.0, 0.6))     # тоннель уезжает вверх после сканирования
    bump = 0
    if 6.2 < t < 6.45: bump = int(14 * math.sin((t - 6.2) / 0.25 * math.pi))  # тряска от штампа
    # тоннель за чемоданом (задняя стенка)
    if tunnel_alpha > 0:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); draw_tunnel(ImageDraw.Draw(layer), t, 3.0 < t < 6.0)
        if tunnel_alpha < 1:
            layer = fade_in(layer, tunnel_alpha)
        im.alpha_composite(layer, (0, -int(500 * (1 - tunnel_alpha))))
    draw_suitcase(im, int(x), BELT_Y + 8 + bump, open_k, tint=(150, 160, 190) if in_tunnel and 3.0 < t < 6.0 else None)
    if 3.0 < t < 6.0:  # шторки поверх чемодана
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        x0, y0, x1, y1 = TUN
        for i in range(10):
            xx = x0 + 34 + i * 33
            ld.rectangle((xx, y0 + 4, xx + 26, y1 - 8), fill=(55, 62, 80, 200))
        im.alpha_composite(layer)
    # предметы вылетают из чемодана к карточке
    for st, kind, *_ in ITEMS:
        k = prog(t, st - 0.5, 0.5)
        if 0 < k < 1:
            px = lerp(CX, 300, k); py = lerp(BELT_Y - SH + 40, 450, k) - 260 * math.sin(math.pi * k)
            draw_item(d, kind, px, py, lerp(0.5, 1.05, k))
    if zoom > 1:
        cw, ch = int(W / zoom), int(H / zoom)
        x0, y0 = (W - cw) // 2, int((H - ch) * 0.62)
        im = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)
    # штамп ДОСМОТР
    if 6.2 <= t < 8.4:
        k = prog(t, 6.2, 0.2); s = lerp(2.2, 1.0, back(k))
        st = stamp.resize((int(stamp.width * s), int(stamp.height * s)), Image.BICUBIC)
        a = 1 - prog(t, 8.1, 0.3)
        st = fade_in(st, min(k * 3, a)) if True else st
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.alpha_composite(st, ((W - st.width) // 2, 860 - st.height // 2 - 300))
        im.alpha_composite(lay)
    # оверлеи
    if HOOK[2] <= t < HOOK[3]:
        im.alpha_composite(fade_in(hook, min(prog(t, 0, 0.25), 1 - prog(t, HOOK[3] - 0.2, 0.2)), 40))
    if 3.0 <= t < 6.0:
        im.alpha_composite(fade_in(monitor_layer(t), min(prog(t, 3.0, 0.25), 1 - prog(t, 5.8, 0.2)), 60))
    for i, (st, card) in enumerate(cards):
        end = cards[i + 1][0] if i + 1 < len(cards) else CTA_T
        if st <= t < end:
            im.alpha_composite(fade_in(card, min(prog(t, st, 0.2), 1 - prog(t, end - 0.15, 0.15)), 70))
    if t >= CTA_T:
        im.alpha_composite(fade_in(cta, prog(t, CTA_T, 0.25), 70))
    for a, b, layer in subs:
        if a <= t < b:
            im.alpha_composite(fade_in(layer, prog(t, a, 0.12)))
    return im

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "thailand_customs.mp4")
