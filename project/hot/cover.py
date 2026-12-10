#!/usr/bin/env python3
"""Обложка поста «Горящие туры на декабрь», 1080×1350."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); W, H = 1080, 1350
FD = "/usr/share/fonts/opentype/inter/"
def F(n, s): return ImageFont.truetype(FD + n + ".otf", s)
ph = Image.open(os.path.join(HERE, "src/cover.png")).convert("RGB")
sc = H / ph.height; ph = ph.resize((int(ph.width * sc), H), Image.LANCZOS)
x0 = int((ph.width - W) * 0.62); im = ph.crop((x0, 0, x0 + W, H)).convert("RGBA")
# затемнение сверху и снизу для читаемости
g = Image.new("RGBA", (W, H)); gd = ImageDraw.Draw(g)
for y in range(H):
    a = max(0, 150 * (1 - y / 420)) + max(0, 190 * ((y - 700) / 650)) if y > 700 else max(0, 150 * (1 - y / 420))
    gd.line((0, y, W, y), fill=(10, 14, 30, int(min(210, a))))
im.alpha_composite(g)
def sh_text(xy, t, f, fill, anchor="mm", r=10, a=170):
    l = Image.new("RGBA", (W, H)); ImageDraw.Draw(l).text(xy, t, font=f, fill=(0, 0, 0, a), anchor=anchor)
    im.alpha_composite(l.filter(ImageFilter.GaussianBlur(r))); ImageDraw.Draw(im).text(xy, t, font=f, fill=fill, anchor=anchor)
# логотип
lg = Image.open(os.path.join(HERE, "../cartoon/logo/eltour_white.png")).convert("RGBA"); lw = 230
lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS); im.alpha_composite(lg, ((W - lw) // 2, 70))
sh_text((W / 2, 235), "как провести декабрь в тепле?", F("Inter-SemiBold", 44), (255, 255, 255))
# главный блок снизу
HOT = (255, 86, 38)
sh_text((W / 2, 1068), "на декабрь", F("InterDisplay-LightItalic", 96), (255, 226, 200), r=12)
sh_text((W / 2, 955), "ГОРЯЩИЕ ТУРЫ", F("InterDisplay-Black", 116), (255, 255, 255), r=14, a=200)
d = ImageDraw.Draw(im); d.rounded_rectangle((W / 2 - 190, 1140, W / 2 + 190, 1148), 4, fill=HOT)
sh_text((W / 2, 1210), "Египет · ОАЭ · Вьетнам · Гоа", F("Inter-SemiBold", 44), (255, 255, 255))
im.convert("RGB").save(os.path.join(HERE, "out/cover.jpg"), quality=94)
