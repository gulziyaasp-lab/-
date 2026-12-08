"""Логотип ELTOUR (векторная перерисовка со скриншота профиля): знак «e + указатель» и надпись."""
from PIL import Image, ImageDraw, ImageFont
import math
def logo(color, out, bg=None, S=4):
    cap = 300 * S                                   # высота заглавных
    f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", int(cap / 0.727))
    W, H = int(cap * 7.4), int(cap * 1.75)
    im = Image.new("RGBA", (W, H), bg or (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    top = int(cap * 0.12)
    # знак: буква «e»
    R = cap * 0.47; cx = R + cap * 0.04; cy = top + R; t = cap * 0.2
    d.arc((cx - R, cy - R, cx + R, cy + R), start=55, end=360, fill=color, width=int(t))  # кольцо, разрыв справа-снизу
    d.rectangle((cx - R + t * 0.6, cy - t * 0.42, cx + R, cy + t * 0.42), fill=color)     # перекладина
    # указатель вниз с выемкой сверху
    ty = cy + R + cap * 0.07; tw = R * 1.05; th = cap * 0.46
    d.polygon([(cx - tw, ty), (cx - tw * 0.22, ty), (cx, ty + th * 0.3), (cx + tw * 0.22, ty),
               (cx + tw, ty), (cx, ty + th)], fill=color)
    # надпись
    x = cx + R + cap * 0.2; bb = f.getbbox("E")
    for ch in "ELTOUR":
        d.text((x, top - bb[1]), ch, font=f, fill=color); x += d.textlength(ch, font=f) + cap * 0.03
    im = im.crop(im.getbbox() if not bg else (0, 0, int(x + cap * 0.1), H))
    if not bg:
        p = int(cap * 0.08); c = Image.new("RGBA", (im.width + 2 * p, im.height + 2 * p), (0, 0, 0, 0)); c.alpha_composite(im, (p, p)); im = c
    im.resize((im.width // S, im.height // S), Image.LANCZOS).save(out)
logo((255, 255, 255, 255), "eltour_white.png")
logo((22, 120, 60, 255), "eltour_green.png")
logo((10, 10, 10, 255), "eltour_black.png")
# превью: белый на зелёном, как на аватарке
w = Image.open("eltour_white.png"); g = Image.new("RGBA", (w.width + 160, w.height + 160), (46, 125, 50, 255)); g.alpha_composite(w, (80, 80)); g.convert("RGB").save("preview.jpg", quality=92)
