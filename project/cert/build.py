"""Подарочный сертификат Eltour: лицевая (зелёная) и оборотная (кремовая) стороны, A5 300 dpi."""
import math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
FONTS = f"{D}/../hot/fonts"
W, H = 2480, 1748                     # A5 альбомная, 300 dpi
GREEN = (46, 74, 62)
CREAM = (248, 244, 236)
INK = (52, 62, 56)
SOFT = (150, 160, 150)

def CG(w, s, st="normal"): return ImageFont.truetype(f"{FONTS}/cormorant-{w}-{st}.ttf", s)
def SCRIPT(s): return ImageFont.truetype(f"{FONTS}/marck-script-cyrillic-400-normal.ttf", s)
def MONT(w, s): return ImageFont.truetype(f"{FONTS}/montserrat-{w}.ttf", s)

def logo(color, width):
    lg = Image.open(f"{D}/../cartoon/logo/eltour_white.png").convert("RGBA")
    lg = lg.resize((width, int(lg.height * width / lg.width)), Image.LANCZOS)
    solid = Image.new("RGBA", lg.size, color + (255,)); solid.putalpha(lg.split()[3])
    return solid

def spaced(d, xy, text, font, fill, track, anchor="mm"):
    """Текст с разрядкой, центрированный по x."""
    widths = [d.textlength(c, font=font) for c in text]
    total = sum(widths) + track * (len(text) - 1)
    x = xy[0] - total / 2 if anchor == "mm" else xy[0]
    for c, w in zip(text, widths):
        d.text((x, xy[1]), c, font=font, fill=fill, anchor="lm"); x += w + track

def flight_path(d, color, width, pts, dash=26, gap=20):
    """Пунктирная дуга маршрута самолёта (квадратичная кривая Безье)."""
    (x0, y0), (cx, cy), (x1, y1) = pts
    path = [((1-t)**2*x0 + 2*(1-t)*t*cx + t*t*x1, (1-t)**2*y0 + 2*(1-t)*t*cy + t*t*y1)
            for t in [i / 600 for i in range(601)]]
    acc, on, seg = 0, True, [path[0]]
    for a, b in zip(path, path[1:]):
        acc += math.dist(a, b); seg.append(b)
        if acc >= (dash if on else gap):
            if on: d.line(seg, fill=color, width=width)
            on, acc, seg = not on, 0, [b]
    return path

def plane(img, x, y, ang, size, color):
    """Простой силуэт самолётика, повёрнутый по направлению полёта."""
    s = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    c = size; u = size / 10
    d.polygon([(c + 9*u, c), (c - 7*u, c - 1.1*u), (c - 7*u, c + 1.1*u)], fill=color)          # фюзеляж
    d.polygon([(c + 1*u, c), (c - 3*u, c - 7*u), (c - 4.5*u, c - 7*u), (c - 2.5*u, c)], fill=color)
    d.polygon([(c + 1*u, c), (c - 3*u, c + 7*u), (c - 4.5*u, c + 7*u), (c - 2.5*u, c)], fill=color)
    d.polygon([(c - 5.5*u, c), (c - 7.5*u, c - 3*u), (c - 8.5*u, c - 3*u), (c - 7.5*u, c)], fill=color)
    d.polygon([(c - 5.5*u, c), (c - 7.5*u, c + 3*u), (c - 8.5*u, c + 3*u), (c - 7.5*u, c)], fill=color)
    s = s.rotate(-ang, resample=Image.BICUBIC)
    img.alpha_composite(s, (int(x - size), int(y - size)))

def front():
    im = Image.new("RGBA", (W, H), GREEN + (255,))
    # лёгкая виньетка
    v = Image.new("L", (W, H), 0); ImageDraw.Draw(v).ellipse((-300, -300, W + 300, H + 300), fill=255)
    v = v.filter(ImageFilter.GaussianBlur(260))
    dark = Image.new("RGBA", (W, H), (28, 48, 40, 255)); dark.putalpha(v.point(lambda p: 255 - p))
    im.alpha_composite(dark)
    d = ImageDraw.Draw(im)
    m = 90; d.rectangle((m, m, W - m, H - m), outline=CREAM + (200,), width=3)
    d.rectangle((m + 18, m + 18, W - m - 18, H - m - 18), outline=CREAM + (110,), width=2)
    # маршрут с самолётиком
    path = flight_path(d, CREAM + (95,), 4, [(430, 1110), (1240, 860), (2050, 1110)])
    k = int(len(path) * 0.80); (x0, y0), (x1, y1) = path[k - 3], path[k + 3]
    plane(im, path[k][0], path[k][1], math.degrees(math.atan2(y1 - y0, x1 - x0)), 46, CREAM + (190,))
    for px, py in (path[0], path[-1]):
        d.ellipse((px - 11, py - 11, px + 11, py + 11), fill=CREAM + (150,))
    lg = logo(CREAM, 1100); im.alpha_composite(lg, ((W - lg.width) // 2, 430))
    spaced(d, (W // 2, 790), "ТУРИСТИЧЕСКОЕ АГЕНТСТВО", MONT(600, 34), CREAM + (190,), 14)
    d.text((W // 2, 1300), "Подарите путешествие", font=SCRIPT(130), fill=CREAM, anchor="mm")
    spaced(d, (W // 2, 1520), "ELTOUR.KZ", MONT(600, 36), CREAM + (170,), 12)
    return im.convert("RGB")

def back(stamp=True):
    im = Image.new("RGBA", (W, H), CREAM + (255,))
    d = ImageDraw.Draw(im)
    # водяной знак: большой маршрут справа
    path = flight_path(d, (226, 222, 210, 255), 5, [(1350, 1650), (2150, 1150), (2380, 260)], 30, 22)
    k = int(len(path) * 0.86); (x0, y0), (x1, y1) = path[k - 3], path[k + 3]
    plane(im, path[k][0], path[k][1], math.degrees(math.atan2(y1 - y0, x1 - x0)), 60, (222, 218, 204, 255))
    m = 90; d.rectangle((m, m, W - m, H - m), outline=GREEN + (255,), width=3)
    d.rectangle((m + 18, m + 18, W - m - 18, H - m - 18), outline=GREEN + (120,), width=2)
    lg = logo(GREEN, 520); im.alpha_composite(lg, ((W - lg.width) // 2, 215))
    spaced(d, (W // 2, 440), "ПОДАРОЧНЫЙ СЕРТИФИКАТ", CG(600, 100), GREEN, 12)
    d.line((W // 2 - 120, 545, W // 2 + 120, 545), fill=GREEN, width=3)
    fl = CG(500, 66, "italic"); X0, X1 = 330, W - 330
    rows = [("на имя", 670), ("на тур / сумму", 800), ("по направлению", 930)]
    for label, y in rows:
        d.text((X0, y), label, font=fl, fill=INK, anchor="ls")
        lx = X0 + d.textlength(label, font=fl) + 36
        d.line((lx, y + 4, X1, y + 4), fill=SOFT, width=3)
    # дата выдачи и номер в одну строку
    y = 1060
    d.text((X0, y), "дата выдачи", font=fl, fill=INK, anchor="ls")
    lx = X0 + d.textlength("дата выдачи", font=fl) + 36
    d.line((lx, y + 4, lx + 560, y + 4), fill=SOFT, width=3)
    nx = X1 - 520; d.text((nx, y), "№", font=fl, fill=INK, anchor="ls")
    d.line((nx + 70, y + 4, X1, y + 4), fill=SOFT, width=3)
    # подпись директора
    y = 1380; fs = CG(600, 60)
    d.text((X0, y), "Директор", font=fs, fill=INK, anchor="ls")
    d.line((X0 + 300, y + 4, X0 + 900, y + 4), fill=SOFT, width=3)
    d.text((X1, y), "Каримова А.С.", font=fs, fill=INK, anchor="rs")
    spaced(d, (W // 2, 1525), "ELTOUR.KZ", MONT(600, 32), GREEN + (220,), 12)
    if stamp:
        st = Image.open(f"{D}/src/stamp.png").convert("RGBA")
        st = st.resize((580, int(st.height * 580 / st.width)), Image.LANCZOS).rotate(-6, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(st, (X0 + 300, y - 245))
    return im.convert("RGB")

def mockup(f, b):
    """Превью как на образцах: две карточки с тенью на сером фоне."""
    bg = Image.new("RGBA", (1600, 2300), (214, 214, 210, 255))
    for i, card in enumerate((f, b)):
        c = card.resize((1240, int(1240 * H / W)), Image.LANCZOS).convert("RGBA")
        x, y = 180, 180 + i * 1060
        sh = Image.new("RGBA", bg.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle((x + 18, y + 28, x + c.width + 18, y + c.height + 28), fill=(0, 0, 0, 110))
        bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(24))); bg.alpha_composite(c, (x, y))
    return bg.convert("RGB")

if __name__ == "__main__":
    os.makedirs(f"{D}/out", exist_ok=True)
    f, b = front(), back(True)
    f.save(f"{D}/out/eltour_cert_front.png", dpi=(300, 300))
    b.save(f"{D}/out/eltour_cert_back.png", dpi=(300, 300))
    f.save(f"{D}/out/eltour_certificate_print.pdf", resolution=300, save_all=True, append_images=[b])
    mockup(f, b).save(f"{D}/out/eltour_cert_preview.jpg", quality=92)
    print("ok")
