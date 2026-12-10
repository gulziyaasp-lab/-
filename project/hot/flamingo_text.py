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
sh_text((W / 2, 1185 if os.environ.get("NO_SUB") else 1085), "ГОРЯЩИЕ ТУРЫ", F("InterDisplay-Black", 122), (255, 255, 255), r=14, a=210)
import sys
SCRIPT = sys.argv[1] if len(sys.argv) > 1 else "great-vibes"
SZ = {"great-vibes": 185, "marck-script": 120, "bad-script": 104, "lobster": 112}[SCRIPT]
fs = ImageFont.truetype(os.path.join(HERE, f"fonts/{SCRIPT}-cyrillic-400-normal.ttf"), SZ)
COL = {"white": (255, 255, 255), "pink": (255, 128, 178), "gold": (244, 204, 120)}[sys.argv[2] if len(sys.argv) > 2 else "white"]
if os.environ.get("NO_SUB"):
    pass
else:
    sh_text((W / 2, 1232), "в декабре", fs, COL, r=10, a=200)

if os.environ.get("NO_SUB"):
    im.convert("RGB").save(os.path.join(HERE, "out/flamingo_hot_v3.jpg"), quality=95); sys.exit()
im.convert("RGB").save(os.path.join(HERE, f"out/flamingo_hot_{SCRIPT}_{sys.argv[2] if len(sys.argv) > 2 else 'white'}.jpg"), quality=95)
