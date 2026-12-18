#!/usr/bin/env python3
"""Сторис «Горящий тур», вариант 2 (по макету пользователя): фото на весь фон, белая карточка,
пилюли «Астана → Страна», дата, ночи, питание; цена «857 000 KZT» без «от». python3 build2.py"""
import os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
BLUE = (37, 99, 235); NAVY = (24, 38, 102); INK = (18, 22, 40); GREY = (96, 104, 124)
HOT = (232, 102, 58); STAR = (250, 176, 30); WHITE = (255, 255, 255)
FD = "/usr/share/fonts/opentype/inter/"
def F(w, s, disp=True): return ImageFont.truetype(FD + (f"InterDisplay-{w}.otf" if disp else f"Inter-{w}.otf"), s)

TOURS = [
    dict(key="vietnam_muongthanh", country="Вьетнам", city="Фукуок", route="Астана → Вьетнам", date="23.12", nights="6 ночей",
         meal="HB", stars=4, hotel="Muong Thanh Luxury Phu Quoc Hotel, 4*", room="Deluxe Twin · 2Ad", price=1_022_000,
         photo="vn2.png", fx=0.35),
    dict(key="srilanka_habitat", country="Шри-Ланка", city="Косгода", route="Астана → Шри-Ланка", date="23.12", nights="7 ночей",
         meal="BB", stars=4, hotel="The Habitat, 4*", room="Deluxe Room · 2Ad", price=846_000, photo="lk.png", fx=0.12),
    dict(key="india_whitewharf", country="Индия", city="Морджим", route="Астана → Индия", date="22.12", nights="7 ночей",
         meal="BB", stars=5, hotel="White Wharf Beach Resort, 5*", room="Deluxe Room with Balcony · Dbl", price=555_000,
         photo="in3.png", fx=0.85),
]

def tw(d, t, f): return d.textlength(t, font=f)

def ctext(d, y, t, f, fill, maxw=860):
    while tw(d, t, f) > maxw: f = ImageFont.truetype(f.path, f.size - 3)
    bb = d.textbbox((0, 0), t, font=f)
    d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y - bb[1]), t, font=f, fill=fill)
    return y + (bb[3] - bb[1])

def wrap(d, t, f, maxw):
    words, lines, cur = t.split(), [], ""
    for w in words:
        nxt = (cur + " " + w).strip()
        if tw(d, nxt, f) <= maxw or not cur: cur = nxt
        else: lines.append(cur); cur = w
    lines.append(cur)
    if len(lines) == 2 and tw(d, lines[1], f) < 0.4 * tw(d, lines[0], f):  # ровнее по строкам
        ws = t.split(); best = None
        for k in range(1, len(ws)):
            a, b = " ".join(ws[:k]), " ".join(ws[k:])
            m = max(tw(d, a, f), tw(d, b, f))
            if m <= maxw and (best is None or m < best[0]): best = (m, [a, b])
        if best: lines = best[1]
    return lines

def star(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5; rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)

def flame(d, cx, cy, s, fill):
    d.ellipse((cx - 0.5 * s, cy - 0.15 * s, cx + 0.5 * s, cy + 0.6 * s), fill=fill)
    d.polygon([(cx - 0.5 * s, cy + 0.2 * s), (cx + 0.05 * s, cy - 0.95 * s), (cx + 0.5 * s, cy + 0.2 * s)], fill=fill)

def shadow(base, box, r, blur, a, dy):
    m = Image.new("L", base.size, 0); ImageDraw.Draw(m).rounded_rectangle((box[0], box[1] + dy, box[2], box[3] + dy), r, fill=a)
    sh = Image.new("RGBA", base.size, (10, 30, 60, 255)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(blur))); base.alpha_composite(sh)

def pill_rows(d, rows, y, f, h=74, gap=16):
    for row in rows:
        ws = [tw(d, t, f) + 64 for t in row]; x = (W - sum(ws) - gap * (len(ws) - 1)) / 2
        for t, w in zip(row, ws):
            d.rounded_rectangle((x, y, x + w, y + h), h // 2, fill=NAVY)
            bb = d.textbbox((0, 0), t, font=f)
            d.text((x + (w - (bb[2] - bb[0])) / 2 - bb[0], y + (h - (bb[3] - bb[1])) / 2 - bb[1]), t, font=f, fill=WHITE)
            x += w + gap
        y += h + gap
    return y

def build(T):
    ph = Image.open(os.path.join(HERE, "src", T["photo"])).convert("RGB")
    sc = max(W / ph.width, H / ph.height); ph = ph.resize((int(ph.width * sc + 1), int(ph.height * sc + 1)), Image.LANCZOS)
    x0 = int((ph.width - W) * T["fx"]); y0 = (ph.height - H) // 2
    im = ph.crop((x0, y0, x0 + W, y0 + H)).convert("RGBA")
    top = 372
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
    y = top + 80
    y = ctext(cd, y, T["country"], F("Black", 150), NAVY) + 46
    y = ctext(cd, y, T["city"], F("ExtraBold", 80), BLUE) + 44
    y = pill_rows(cd, [[T["route"], T["date"]], [T["nights"], T["meal"]]], y, F("Bold", 44)) + 28
    for i in range(T["stars"]):
        star(cd, W / 2 + (i - (T["stars"] - 1) / 2) * 64, y + 26, 29, STAR)
    y += 78
    fh = F("Bold", 56)
    for line in wrap(cd, T["hotel"], fh, 820):
        y = ctext(cd, y, line, fh, INK) + 18
    y = ctext(cd, y + 6, T["room"], F("Medium", 38, False), GREY) + 52
    # цена: «857 000 KZT»
    num = f'{T["price"]:,}'.replace(",", " ")
    fn, fk = F("Black", 150), F("Bold", 46)
    while tw(cd, num, fn) + 18 + tw(cd, "KZT", fk) > 860: fn = ImageFont.truetype(fn.path, fn.size - 6)
    wn, wk = tw(cd, num, fn), tw(cd, "KZT", fk)
    bb = cd.textbbox((0, 0), num, font=fn); base = y + (bb[3] - bb[1])
    x = (W - wn - 18 - wk) / 2
    cd.text((x, base), num, font=fn, fill=BLUE, anchor="ls")
    cd.text((x + wn + 18, base), "KZT", font=fk, fill=GREY, anchor="ls")
    y = base + 30
    cd.line((180, y, W - 180, y), fill=(214, 220, 232), width=3); y += 26
    for line in ["*Цена актуальна на момент публикации и может измениться.",
                 "Точную стоимость рассчитает менеджер при бронировании."]:
        y = ctext(cd, y, line, F("Medium", 28, False), GREY, maxw=880) + 14
    bot = y + 70
    box = (60, top, W - 60, bot)
    shadow(im, box, 56, 30, 110, 16)
    d = ImageDraw.Draw(im); d.rounded_rectangle(box, 56, fill=(255, 255, 255, 250))
    im.alpha_composite(card)
    # ярлык
    fT = F("ExtraBold", 50); t = "Горящий тур"; w_ = tw(d, t, fT) + 150; h_ = 96
    tx = (W - w_) / 2; ty = top - h_ / 2
    shadow(im, (tx, ty, tx + w_, ty + h_), h_ // 2, 14, 110, 8); d = ImageDraw.Draw(im)
    d.rounded_rectangle((tx, ty, tx + w_, ty + h_), h_ // 2, fill=HOT)
    flame(d, tx + 62, ty + h_ / 2 + 2, 36, WHITE)
    bb = d.textbbox((0, 0), t, font=fT); d.text((tx + 100 - bb[0], ty + (h_ - (bb[3] - bb[1])) / 2 - bb[1]), t, font=fT, fill=WHITE)
    # кнопка
    fB = F("ExtraBold", 52); t = "Бронируйте в Direct"; bw = tw(d, t, fB) + 130; bh = 98
    bx = (W - bw) / 2; by = bot - bh / 2
    shadow(im, (bx, by, bx + bw, by + bh), bh // 2, 16, 130, 10); d = ImageDraw.Draw(im)
    d.rounded_rectangle((bx, by, bx + bw, by + bh), bh // 2, fill=HOT)
    bb = d.textbbox((0, 0), t, font=fB); d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], by + (bh - (bb[3] - bb[1])) / 2 - bb[1]), t, font=fB, fill=WHITE)
    out = os.path.join(HERE, "out", f'{T["key"]}.jpg')
    im.convert("RGB").save(out, quality=94); return out

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    outs = [build(T) for T in TOURS]
    sh = Image.new("RGB", (len(outs) * 540, 960))
    for i, o in enumerate(outs): sh.paste(Image.open(o).resize((540, 960)), (i * 540, 0))
    sh.save(os.path.join(HERE, "out/sheet2.jpg"), quality=88); print(outs)
