"""Сторис «Отказной тур» в фирменном стиле Eltour (синий фон, оранжевые плашки)."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

D = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
ORANGE = (255, 87, 34)
STAR = (255, 196, 61)
WHITE = (255, 255, 255)

def M(w, s): return ImageFont.truetype(f"{D}/fonts/montserrat-{w}.ttf", s)

T = dict(
    tag="Китай, Хайнань",
    title=["ОТКАЗНОЙ", "ТУР"],
    sub="Санья, бухта Дадунхай, из Астаны",
    date="ВЫЛЕТ 2 ЯНВАРЯ",
    pills=[["6 ночей", "Цена на двоих"]],
    hotel="Sanya Pearl River Garden Hotel",
    room="Deluxe Ocean View, King size",
    price="1 330 000 ₸*",
    stars=5, area="Дадунхай", meal="завтраки",
    bg=f"{D}/../months/src/51500.jpg", fx=0.5,
    out="out/refusal_sanya.jpg",
)

def background(path, fx):
    im = Image.open(path).convert("RGB")
    w, h = im.size; cw = int(h * W / H); x0 = int((w - cw) * fx)
    im = im.crop((x0, 0, x0 + cw, h)).resize((W, H), Image.LANCZOS)
    im = ImageEnhance.Color(im).enhance(1.2)
    # синяя заливка: плотная сверху, сходит на нет к низу
    blue = Image.new("RGB", (W, H), (34, 96, 196))
    mask = Image.linear_gradient("L").resize((W, H)).point(lambda v: int(225 - 0.80 * v))
    mask = mask.point(lambda v: max(v, 25))
    top = im.filter(ImageFilter.GaussianBlur(5))
    m2 = Image.linear_gradient("L").resize((W, H)).point(lambda v: 255 - v)
    im = Image.composite(top, im, m2)
    return Image.composite(blue, im, mask).convert("RGBA")

def shadow_text(base, items, blur=8, alpha=120):
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    for x, y, t, f, c in items:
        ds.text((x + 2, y + 4), t, font=f, fill=(0, 0, 0, alpha))
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    d = ImageDraw.Draw(base)
    for x, y, t, f, c in items:
        d.text((x, y), t, font=f, fill=c)

def star(d, cx, cy, r, fill):
    import math
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5; rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)

def build(T):
    im = background(T["bg"], T["fx"]); d = ImageDraw.Draw(im)
    X = 70
    # плашка-тег и сайт
    ft = M(800, 38); tw = d.textlength(T["tag"], font=ft)
    d.rounded_rectangle((X, 232, X + tw + 68, 310), 39, fill=ORANGE)
    d.text((X + 34, 271), T["tag"], font=ft, fill=WHITE, anchor="lm")
    d.text((W - 70, 271), "eltour.kz", font=M(800, 36), fill=WHITE, anchor="rm")
    # заголовок
    TX = 66; size = 220
    while max(d.textlength(l, font=M(900, size)) for l in T["title"]) > W - 2 * TX: size -= 2
    fT = M(900, size); lh = int(size * 1.02)
    items = [(TX - 4, 335 + i * lh, l, fT, WHITE) for i, l in enumerate(T["title"])]
    shadow_text(im, items, blur=12, alpha=120)
    y = 335 + len(T["title"]) * lh + 30
    shadow_text(im, [(X, y, T["sub"], M(700, 38), WHITE)]); y += 82
    # дата вылета — крупно, белая плашка
    fdt = M(900, 70); dw = d.textlength(T["date"], font=fdt) + 76
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((X, y + 8, X + dw, y + 112), 30, fill=(0, 0, 0, 80))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((X, y, X + dw, y + 104), 30, fill=WHITE)
    d.text((X + dw / 2, y + 54), T["date"], font=fdt, fill=(24, 70, 170), anchor="mm")
    y += 128
    # пилюли
    fp = M(700, 34)
    for row in T["pills"]:
        x = X
        for p in row:
            pw = d.textlength(p, font=fp) + 60
            d.rounded_rectangle((x, y, x + pw, y + 70), 35, outline=WHITE, width=3)
            d.text((x + pw / 2, y + 35), p, font=fp, fill=WHITE, anchor="mm")
            x += pw + 16
        y += 84
    y += 50
    # отель
    fh = M(800, 46)
    shadow_text(im, [(X, y, T["hotel"], fh, WHITE)]); y += 62
    shadow_text(im, [(X, y, T["room"], M(600, 32), (225, 236, 255))]); y += 58
    # цена
    fpr = M(900, 72); pw = d.textlength(T["price"], font=fpr) + 64
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((X, y + 8, X + pw, y + 106), 26, fill=(0, 0, 0, 90))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((X, y, X + pw, y + 98), 26, fill=ORANGE)
    d.text((X + 32, y + 49), T["price"], font=fpr, fill=WHITE, anchor="lm")
    sx = X + pw + 34
    for i in range(T["stars"]):
        star(d, sx + 14 + i * 32, y + 30, 14, STAR)
    fs = M(700, 34)
    shadow_text(im, [(sx + T["stars"] * 32 + 14, y + 8, T["area"], fs, WHITE),
                     (sx, y + 52, T["meal"], fs, WHITE)])
    y += 150
    shadow_text(im, [(X, y, "*Цена действительна на момент публикации", M(600, 26), WHITE),
                     (X, y + 34, "и может меняться", M(600, 26), WHITE)], alpha=150)
    os.makedirs(f"{D}/out", exist_ok=True)
    im.convert("RGB").save(f"{D}/{T['out']}", quality=94)

if __name__ == "__main__":
    build(T); print("ok")
