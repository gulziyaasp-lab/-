#!/usr/bin/env python3
"""Надпись «ГОРЯЩИЕ ТУРЫ / в декабре» на очищенном фото фламинго."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); FD = "/usr/share/fonts/opentype/inter/"
def F(n, s): return ImageFont.truetype(FD + n + ".otf", s)
im = Image.open(os.path.join(HERE, "out/flamingo_clean.jpg")).convert("RGBA"); W, H = im.size
g = Image.new("RGBA", (W, H)); gd = ImageDraw.Draw(g)
for y in range(H):
    a = max(0, 140 * (1 - y / 260)) + (max(0, 175 * (y - 930) / (H - 930)) if y > 930 else 0)
    gd.line((0, y, W, y), fill=(8, 14, 24, int(min(190, a))))
im.alpha_composite(g)
def sh_text(xy, t, f, fill, r=12, a=190):
    l = Image.new("RGBA", (W, H)); ImageDraw.Draw(l).text(xy, t, font=f, fill=(0, 0, 0, a), anchor="mm")
    im.alpha_composite(l.filter(ImageFilter.GaussianBlur(r))); ImageDraw.Draw(im).text(xy, t, font=f, fill=fill, anchor="mm")
lg = Image.open(os.path.join(HERE, "../cartoon/logo/eltour_white.png")).convert("RGBA"); lw = 230
lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS); im.alpha_composite(lg, ((W - lw) // 2, 60))
sh_text((W / 2, 1110), "ГОРЯЩИЕ ТУРЫ", F("InterDisplay-Black", 122), (255, 255, 255), r=14, a=210)
sh_text((W / 2, 1222), "в декабре", F("InterDisplay-LightItalic", 92), (255, 226, 200))
ImageDraw.Draw(im).rounded_rectangle((W / 2 - 170, 1290, W / 2 + 170, 1298), 4, fill=(255, 86, 38))
im.convert("RGB").save(os.path.join(HERE, "out/flamingo_hot.jpg"), quality=95)
