#!/usr/bin/env python3
"""Сторис-отзыв: настоящий скриншот переписки на фоне Дубая + цитата. 1080×1920."""
import os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); W, H = 1080, 1920
FD = "/usr/share/fonts/opentype/inter/"
def F(n, s): return ImageFont.truetype(FD + n + ".otf", s)
BLUE = (37, 99, 235); NAVY = (12, 22, 52); WHITE = (255, 255, 255); GOLD = (250, 196, 90)

bg = Image.open(os.path.join(HERE, "src/dubai_bg.png")).convert("RGB")
sc = max(W / bg.width, H / bg.height); bg = bg.resize((int(bg.width * sc) + 1, int(bg.height * sc) + 1), Image.LANCZOS)
x0 = (bg.width - W) // 2; bg = bg.crop((x0, 0, x0 + W, H)).filter(ImageFilter.GaussianBlur(10)).convert("RGBA")
ov = Image.new("RGBA", (W, H)); od = ImageDraw.Draw(ov)
for y in range(H):
    k = y / H; od.line((0, y, W, y), fill=(10, 20, 48, int(150 + 70 * abs(k - 0.35))))
bg.alpha_composite(ov); im = bg; d = ImageDraw.Draw(im)

def shadow(box, r, blur, a, dy, col=(0, 0, 0)):
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle((box[0], box[1] + dy, box[2], box[3] + dy), r, fill=a)
    s = Image.new("RGBA", (W, H), col + (255,)); s.putalpha(m.filter(ImageFilter.GaussianBlur(blur))); im.alpha_composite(s)

# логотип
lg = Image.open(os.path.join(HERE, "../cartoon/logo/eltour_white.png")).convert("RGBA"); lw = 250
lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS); im.alpha_composite(lg, ((W - lw) // 2, 80))
d = ImageDraw.Draw(im)
# заголовок
d.text((W / 2, 225), "ОТЗЫВ ТУРИСТА", font=F("Inter-Bold", 34), fill=GOLD, anchor="mm")
d.text((W / 2, 300), "Вернулись из Дубая", font=F("InterDisplay-Black", 84), fill=WHITE, anchor="mm")
# звёзды
def star(cx, cy, r, fill):
    pts = [(cx + (r if i % 2 == 0 else r * 0.45) * math.cos(-math.pi / 2 + i * math.pi / 5),
            cy + (r if i % 2 == 0 else r * 0.45) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)]
    d.polygon(pts, fill=fill)
for i in range(5): star(W / 2 + (i - 2) * 58, 385, 24, GOLD)
# цитата
q = ["«Спасибо Вам большое", "за организацию отдыха", "и внимательное отношение", "ко всем вопросам", "и на каждом этапе»"]
fq = F("InterDisplay-MediumItalic", 50)
y = 455
for line in q:
    d.text((W / 2, y), line, font=fq, fill=WHITE, anchor="mt"); y += 62
# скриншот переписки
sc_im = Image.open(os.path.join(HERE, "src/review_dubai.jpg")).convert("RGB")
sw = 690; sh_ = int(sc_im.height * sw / sc_im.width); sc_im = sc_im.resize((sw, sh_), Image.LANCZOS)
sx, sy = (W - sw) // 2, y + 40
shadow((sx, sy, sx + sw, sy + sh_), 40, 30, 170, 18)
m = Image.new("L", (sw, sh_), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, sw - 1, sh_ - 1), 40, fill=255)
im.paste(sc_im, (sx, sy), m)
d = ImageDraw.Draw(im)
d.rounded_rectangle((sx, sy, sx + sw, sy + sh_), 40, outline=(255, 255, 255, 200), width=4)
# подпись
d.text((W / 2, sy + sh_ + 70), "Спасибо за доверие!  Ждём вас снова", font=F("Inter-SemiBold", 40), fill=WHITE, anchor="mm")
im.convert("RGB").save(os.path.join(HERE, "out/review_dubai.jpg"), quality=94)
print(sy + sh_ + 70)
