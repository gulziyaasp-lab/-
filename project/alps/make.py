#!/usr/bin/env python3
"""Карусель «Почему зимой все едут в Альпы» — 8 слайдов 1080×1350. Сдержанный стиль:
фото на весь кадр, мягкое затемнение под текст, белый текст, без логотипов и цен."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1350
FD = "/usr/share/fonts/opentype/inter/"
F = lambda w, s: ImageFont.truetype(FD + f"Inter-{w}.otf", s)
WHITE = (255, 255, 255)

def photo(name, cx=0.5, zoom=1.0):
    im = Image.open(os.path.join(HERE, "src", name + ".png")).convert("RGB")
    sh = im.height / zoom; sw = sh * W / H
    x0 = min(max(0, im.width * cx - sw / 2), im.width - sw); y0 = (im.height - sh) / 2
    im = im.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + sw, y0 + sh))
    im = im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=60, threshold=2))
    return im

def shade(im, top=0.62, until=0.55, bottom=0.0, from_=0.8, center=0.0):
    """затемнение: сверху (до until*H), снизу (от from_*H), лёгкое общее"""
    m = Image.new("L", (1, H))
    for y in range(H):
        k = y / H; a = center
        if k < until: a = max(a, top * (1 - k / until) ** 1.6)
        if bottom and k > from_: a = max(a, bottom * ((k - from_) / (1 - from_)) ** 1.4)
        m.putpixel((0, y), int(255 * a))
    m = m.resize((W, H))
    return Image.composite(Image.new("RGB", (W, H), (8, 12, 20)), im, m)

def tracked(d, xy, txt, font, fill, track=0.0, anchor_center=False):
    ws = [d.textlength(c, font=font) for c in txt]; tw = sum(ws) + track * (len(txt) - 1)
    x, y = xy
    if anchor_center: x -= tw / 2
    for c, w in zip(txt, ws): d.text((x, y), c, font=font, fill=fill); x += w + track
    return tw

def condensed(txt, size, squeeze=0.74):
    f = F("Black", size); d = ImageDraw.Draw(Image.new("L", (1, 1)))
    w = int(d.textlength(txt, font=f)) + 10; a, b = f.getmetrics()
    im = Image.new("L", (w, a + b), 0); ImageDraw.Draw(im).text((0, 0), txt, font=f, fill=255)
    bb = im.getbbox(); im = im.crop((bb[0], bb[1], bb[2], bb[3]))
    return im.resize((int(im.width * squeeze), im.height), Image.LANCZOS)

def paste_mask(base, mask, xy, color=WHITE, shadow=True):
    if shadow:
        sh = Image.new("L", base.size, 0); sh.paste(mask, (xy[0], xy[1] + 6)); sh = sh.filter(ImageFilter.GaussianBlur(18))
        base.paste(Image.new("RGB", base.size, (0, 0, 0)), (0, 0), sh.point(lambda v: v * 0.45))
    base.paste(Image.new("RGB", mask.size, color), xy, mask)

def wrap(d, txt, font, maxw):
    out = []
    for para in txt.split("\n"):
        line = ""
        for w in para.split(" "):
            t = (line + " " + w).strip()
            if d.textlength(t, font=font) > maxw and line: out.append(line); line = w
            else: line = t
        out.append(line)
    return out

def mark(d, n, total=8):
    """тихая служебная строка вместо логотипа: «Альпы · зима» и номер"""
    f = F("Medium", 26)
    tracked(d, (80, 92), "АЛЬПЫ  ·  ЗИМА", f, (255, 255, 255, 230), track=3.2)
    s = f"{n:02d} / {total:02d}"; tw = sum(d.textlength(c, font=f) for c in s) + 2.5 * (len(s) - 1)
    tracked(d, (W - 80 - tw, 92), s, f, (255, 255, 255, 200), track=2.5)
    d.line((80, 140, W - 80, 140), fill=(255, 255, 255, 70), width=1)

def pill(im, txt, cy):
    d = ImageDraw.Draw(im, "RGBA"); f = F("Medium", 40)
    tw = sum(d.textlength(c, font=f) for c in txt) + 1.5 * (len(txt) - 1)
    bw, bh = tw + 96, 84; x0 = (W - bw) / 2; y0 = cy - bh / 2
    # «стекло»: размытый фон + полупрозрачная подложка + тонкий контур
    box = tuple(int(v) for v in (x0, y0, x0 + bw, y0 + bh))
    reg = im.crop(box).filter(ImageFilter.GaussianBlur(14)); m = Image.new("L", reg.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, reg.width - 1, reg.height - 1), bh // 2, fill=255); im.paste(reg, box[:2], m)
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle(box, bh // 2, fill=(255, 255, 255, 34), outline=(255, 255, 255, 190), width=2)
    tracked(d, (W / 2, y0 + 19), txt, f, WHITE, 1.5, anchor_center=True)

def text_slide(n, img, title, body, cx=0.5, zoom=1.0, top=0.66, until=0.62, center=0.06):
    im = shade(photo(img, cx, zoom), top=top, until=until, center=center)
    base = im; im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA"); mark(d, n)
    tf = F("SemiBold", 66); y = 300
    for line in title.split("\n"):
        tracked(d, (80, y), line, tf, WHITE, -1.2); y += 78
    y += 34; bf = F("Regular", 35)
    for i, para in enumerate(body):
        for line in wrap(d, para, bf, W - 160):
            d.text((80, y), line, font=bf, fill=(255, 255, 255, 236)); y += 48
        y += 18
    # мягкое «стекло» под текстом: размытие + затемнение, плавно уходит вниз
    yb = y + 40; fade = 220
    m = Image.new("L", (1, H))
    for yy in range(H):
        m.putpixel((0, yy), 255 if yy < yb else max(0, int(255 * (1 - (yy - yb) / fade) ** 1.5)) if yy < yb + fade else 0)
    m = m.resize((W, H))
    fr = ImageEnhance.Brightness(base.filter(ImageFilter.GaussianBlur(16))).enhance(0.62)
    base = Image.composite(fr, base, m)
    a = im.getchannel("A"); sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh.putalpha(a.filter(ImageFilter.GaussianBlur(10)).point(lambda v: v * 0.55))
    base = base.convert("RGBA"); base.alpha_composite(sh); base.alpha_composite(im)
    return base.convert("RGB")

def cover(n, img, lines, sub=None, date=None, cx=0.5, zoom=1.0, y0=330, size=190):
    im = shade(photo(img, cx, zoom), top=0.55, until=0.6, bottom=0.55, from_=0.62, center=0.12)
    d = ImageDraw.Draw(im, "RGBA"); mark(d, n)
    y = y0
    for ln in lines:
        m = condensed(ln, size)
        if m.width > W - 150: m = m.resize((W - 150, int(m.height * (W - 150) / m.width)), Image.LANCZOS)
        paste_mask(im, m, ((W - m.width) // 2, y)); y += m.height + 26
    d = ImageDraw.Draw(im, "RGBA")
    if sub:
        y += 22; f = F("Medium", 46)
        for ln in sub:
            tracked(d, (W / 2, y), ln, f, WHITE, 1.0, anchor_center=True); y += 58
    if date: pill(im, date, H - 210)
    return im

DATE = "26–30 ЯНВАРЯ 2027"
slides = [
    cover(1, "4396", ["ЗА ЧТО ВСЕ ЛЮБЯТ", "АЛЬПЫ ЗИМОЙ"], date=DATE, cx=0.42, y0=330, size=200),
    text_slide(2, "42151", "APRÈS-SKI:\nЖИЗНЬ ПОСЛЕ ЛЫЖ",
               ["Après-ski в переводе с французского — «после лыж». Это любимая альпийская традиция: подъёмники "
                "останавливаются, и все перебираются на террасы. Музыка, разговоры, бокал вина и закат над вершинами"],
               cx=0.32, top=0.82, until=0.7, center=0.10),
    text_slide(3, "3362", "ЗАГАР В ЯНВАРЕ",
               ["Наверху, на высоте около двух километров, зимнее солнце греет по-настоящему — обедать на террасе "
                "можно без куртки. Домой обычно привозят самый узнаваемый сувенир: светлые следы от горнолыжных очков"],
               cx=0.53, top=0.78, until=0.6),
    text_slide(4, "3350", "РОЗОВЫЙ ЧАС",
               ["Вечером вершины Доломитов на несколько минут становятся розово-золотыми. Местные называют это "
                "явление энросадира",
                "Всё дело в доломите: эта горная порода по-особенному отражает закатный свет"],
               cx=0.72, top=0.7, until=0.58),
    text_slide(5, "4641", "СПА ПОСЛЕ СКЛОНА",
               ["Лучший финал горнолыжного дня — бассейн с панорамными окнами, тёплая сауна и тишина, "
                "по которой так скучаешь в большом городе"],
               cx=0.5, top=0.9, until=0.66, center=0.12),
    text_slide(6, "4017", "СТИЛЬ НА СКЛОНЕ",
               ["Кататься умеют не все, зато выглядеть хорошо успевает каждый: меховые шапки, белоснежные "
                "комбинезоны и солнцезащитные очки, которые не снимают даже за обедом"],
               cx=0.2, top=0.72, until=0.6),
    text_slide(7, "3348", "ПОЧЕМУ ХОЧЕТСЯ\nВЕРНУТЬСЯ",
               ["Здесь за один день можно и замёрзнуть на вершине, и загореть на террасе, и вкусно поужинать, "
                "и танцевать до ночи. Поэтому в Альпы возвращаются снова и снова"],
               cx=0.6, top=0.8, until=0.66),
    cover(8, "4281", ["ПИШИТЕ", "«АЛЬПЫ»"], sub=["ОТПРАВИМ ПРОГРАММУ", "ПОЕЗДКИ"], date=DATE, cx=0.5, y0=300, size=250),
]
os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
for i, s in enumerate(slides, 1):
    s.save(os.path.join(HERE, "out", f"alps_{i:02d}.jpg"), quality=94, subsampling=0)
sheet = Image.new("RGB", (4 * 270, 2 * 338), (0, 0, 0))
for i, s in enumerate(slides): sheet.paste(s.resize((270, 338)), ((i % 4) * 270, (i // 4) * 338))
sheet.save(os.path.join(HERE, "out", "sheet.jpg"), quality=90)
print("ok")
