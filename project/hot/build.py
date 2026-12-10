#!/usr/bin/env python3
"""Сторис «Горящий тур» Eltour: логотип, белая карточка с инфо, фото снизу. 1080×1920 PNG/JPG.
python3 build.py"""
import os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(HERE, "../cartoon/logo/eltour_white.png")
W, H = 1080, 1920
BLUE = (24, 112, 255); NAVY = (14, 44, 110); INK = (22, 34, 64); GREY = (96, 108, 132)
HOT = (255, 86, 38); STAR = (255, 160, 0); WHITE = (255, 255, 255)
FD = "/usr/share/fonts/opentype/inter/"
def F(w, s, disp=True): return ImageFont.truetype(FD + (f"InterDisplay-{w}.otf" if disp else f"Inter-{w}.otf"), s)

TOURS = [
    dict(key="egypt", country="Египет", city="Шарм-эль-Шейх", tag="Красное море и всё включено",
         pills=["из Астаны", "вылет 11 декабря", "8 ночей", "All Inclusive"],
         stars=5, hotel="Dreams Beach Resort", sub="Standard · 2 взрослых", price=659_000, who="на двоих", photo="egypt.png", py=0.55),
    dict(key="rak", country="ОАЭ", city="Рас-эль-Хайма", tag="Отдых на острове Марджан",
         pills=["из Астаны", "вылет 14 декабря", "7 ночей", "Завтраки"],
         stars=4, hotel="Hampton by Hilton Marjan Island", sub="King/Queen Island View · 2 взрослых", price=681_000, who="на двоих", photo="rak.png", py=0.35),
    dict(key="vietnam", country="Вьетнам", city="Фукуок", tag="Тропики в разгар зимы",
         pills=["из Астаны", "вылет 15 декабря", "7+1 ночей", "Завтраки"],
         stars=4, hotel="Isola Boutique Hotel Phu Quoc", sub="(ex. Ocean Pearl) · Superior · 2 взрослых", price=912_500, who="на двоих", photo="vietnam.png", py=0.5),
    dict(key="goa", country="Индия", city="Гоа", tag="Солнце и океан в декабре",
         pills=["из Астаны", "вылет 22 декабря", "7 ночей", "Завтраки"],
         stars=4, hotel="Regent Laguna", sub="Deluxe AC · 2 взрослых", price=631_500, who="на двоих", photo="goa.png", py=0.35),
]

def tw(d, t, f): return d.textlength(t, font=f)

def ctext(d, y, t, f, fill, maxw=860):
    while tw(d, t, f) > maxw: f = ImageFont.truetype(f.path, f.size - 4)
    bb = d.textbbox((0, 0), t, font=f)
    d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y - bb[1]), t, font=f, fill=fill)
    return y + (bb[3] - bb[1])

def star(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5; rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)

def flame(d, cx, cy, s, fill):
    pts = []
    for i in range(60):
        t = i / 59 * 2 * math.pi
        x = math.sin(t) * (0.55 if math.cos(t) < 0 else 0.55) * (1 - 0.35 * (1 - math.cos(t)) / 2)
        y = -math.cos(t)
        k = (1 - math.cos(t)) / 2  # 0 низ .. 1 верх
        x = math.sin(t) * 0.5 * (1 - k) ** 0.6 * (1 + 0.3 * (1 - k))
        y = 0.55 - 1.4 * k if k > 0.5 else 0.55 * math.cos(t) ** 1
        pts.append((cx + x * s, cy + y * s))
    d.ellipse((cx - 0.5 * s, cy - 0.15 * s, cx + 0.5 * s, cy + 0.6 * s), fill=fill)
    d.polygon([(cx - 0.5 * s, cy + 0.2 * s), (cx + 0.05 * s, cy - 0.95 * s), (cx + 0.5 * s, cy + 0.2 * s)], fill=fill)
    d.ellipse((cx - 0.2 * s, cy + 0.15 * s, cx + 0.2 * s, cy + 0.5 * s), fill=WHITE)

def shadow(base, box, r, blur, a, dy):
    m = Image.new("L", base.size, 0); ImageDraw.Draw(m).rounded_rectangle((box[0], box[1] + dy, box[2], box[3] + dy), r, fill=a)
    m = m.filter(ImageFilter.GaussianBlur(blur))
    sh = Image.new("RGBA", base.size, (10, 30, 80, 255)); sh.putalpha(m); base.alpha_composite(sh)

def pill_row(d, rows, y, f, h=74, gap=14):
    for row in rows:
        ws = [tw(d, t, f) + 56 for t in row]; x = (W - sum(ws) - gap * (len(ws) - 1)) / 2
        for t, w in zip(row, ws):
            d.rounded_rectangle((x, y, x + w, y + h), h // 2, fill=NAVY)
            bb = d.textbbox((0, 0), t, font=f)
            d.text((x + (w - (bb[2] - bb[0])) / 2 - bb[0], y + (h - (bb[3] - bb[1])) / 2 - bb[1]), t, font=f, fill=WHITE)
            x += w + gap
        y += h + gap
    return y

def build(T):
    im = Image.new("RGBA", (W, H))
    # небо: градиент сверху
    g = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H
        g.line((0, y, W, y), fill=(int(20 + 120 * k), int(96 + 110 * k), int(235 + 15 * k), 255))
    # фото снизу с мягким переходом
    ph = Image.open(os.path.join(HERE, "src", T["photo"])).convert("RGB")
    PH = 1060
    sc = max(W / ph.width, PH / ph.height); ph = ph.resize((int(ph.width * sc + 1), int(ph.height * sc + 1)), Image.LANCZOS)
    x0 = (ph.width - W) // 2; y0 = int((ph.height - PH) * T["py"]); ph = ph.crop((x0, y0, x0 + W, y0 + PH)).convert("RGBA")
    m = Image.new("L", (W, PH), 255); md = ImageDraw.Draw(m)
    for y in range(260): md.line((0, y, W, y), fill=int(255 * (y / 260) ** 1.4))
    ph.putalpha(m); im.alpha_composite(ph, (0, H - PH))
    # логотип
    lg = Image.open(LOGO).convert("RGBA"); lw = 300; lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
    im.alpha_composite(lg, ((W - lw) // 2, 70))
    top = 70 + lg.height + 70
    # карточка — сначала считаем высоту
    d = ImageDraw.Draw(im)
    fP = F("Bold", 36, False)
    pills = T["pills"]; rows = [pills[:2], pills[2:]]
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
    y = top + 92
    y = ctext(cd, y, T["country"], F("Black", 128), NAVY) + 26
    y = ctext(cd, y, T["city"], F("ExtraBold", 66), BLUE) + 26
    y = ctext(cd, y, T["tag"], F("SemiBold", 40, False), GREY) + 40
    y = pill_row(cd, rows, y, fP) + 26
    for i in range(T["stars"]):
        star(cd, W / 2 + (i - (T["stars"] - 1) / 2) * 56, y + 22, 24, STAR)
    y += 66
    y = ctext(cd, y, f'{T["hotel"]} {T["stars"]}*', F("Bold", 50), INK) + 16
    y = ctext(cd, y, T["sub"], F("Medium", 34, False), GREY) + 40
    # цена
    num = f'{T["price"]:,}'.replace(",", " ") + " ₸"
    fo, fn, fw = F("Bold", 48), F("Black", 104), F("SemiBold", 38, False)
    wo, wn, ww = tw(cd, "от ", fo), tw(cd, num, fn), tw(cd, f'  {T["who"]}', fw)
    x = (W - wo - wn - ww) / 2; bb = cd.textbbox((0, 0), num, font=fn); base = y + (bb[3] - bb[1])
    cd.text((x, y - bb[1]), num and "", font=fn)
    cd.text((x, base), "от ", font=fo, fill=NAVY, anchor="ls")
    cd.text((x + wo, base), num, font=fn, fill=BLUE, anchor="ls")
    cd.text((x + wo + wn, base), f'  {T["who"]}', font=fw, fill=GREY, anchor="ls")
    y = base + 34
    cd.line((200, y, W - 200, y), fill=(214, 222, 236), width=3); y += 24
    for line in ["*Цена актуальна на момент публикации и может измениться.",
                 "Точную стоимость рассчитает менеджер при бронировании."]:
        y = ctext(cd, y, line, F("Medium", 25, False), GREY) + 10
    bot = y + 70
    box = (64, top, W - 64, bot)
    shadow(im, box, 56, 30, 120, 16)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(box, 56, fill=(255, 255, 255, 246))
    # декоративная дуга внутри карточки
    arc = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ad = ImageDraw.Draw(arc)
    ad.ellipse((560, top + 120, 1400, top + 960), outline=(232, 240, 255, 255), width=90)
    cm = Image.new("L", (W, H), 0); ImageDraw.Draw(cm).rounded_rectangle(box, 56, fill=255)
    arc.putalpha(Image.composite(arc.getchannel("A"), Image.new("L", (W, H), 0), cm)); im.alpha_composite(arc)
    im.alpha_composite(card)
    # ярлык «Горящий тур»
    fT = F("ExtraBold", 46); t = "Горящий тур"; tw_ = tw(d, t, fT) + 70 + 64; th = 90
    tx = (W - tw_) / 2; ty = top - th / 2
    shadow(im, (tx, ty, tx + tw_, ty + th), th // 2, 14, 110, 8); d = ImageDraw.Draw(im)
    d.rounded_rectangle((tx, ty, tx + tw_, ty + th), th // 2, fill=HOT)
    flame(d, tx + 58, ty + th / 2 + 2, 34, WHITE)
    bb = d.textbbox((0, 0), t, font=fT); d.text((tx + 92 - bb[0], ty + (th - (bb[3] - bb[1])) / 2 - bb[1]), t, font=fT, fill=WHITE)
    # кнопка
    fB = F("ExtraBold", 46); t = "Бронируйте в Direct"; bw = tw(d, t, fB) + 110; bh = 104
    bx = (W - bw) / 2; by = bot - bh / 2
    shadow(im, (bx, by, bx + bw, by + bh), bh // 2, 16, 130, 10); d = ImageDraw.Draw(im)
    d.rounded_rectangle((bx, by, bx + bw, by + bh), bh // 2, fill=HOT)
    bb = d.textbbox((0, 0), t, font=fB); d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], by + (bh - (bb[3] - bb[1])) / 2 - bb[1]), t, font=fB, fill=WHITE)
    out = os.path.join(HERE, "out", f'{T["key"]}.jpg')
    im.convert("RGB").save(out, quality=94); return out

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    outs = [build(T) for T in TOURS]
    sh = Image.new("RGB", (4 * 540, 960))
    for i, o in enumerate(outs): sh.paste(Image.open(o).resize((540, 960)), (i * 540, 0))
    sh.save(os.path.join(HERE, "out/sheet.jpg"), quality=88); print(outs)
