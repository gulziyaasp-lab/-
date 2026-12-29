#!/usr/bin/env python3
"""Карусель «Однажды мы с тобой полетим в…» (1080×1440, 3:4). python3 build.py"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = HERE + "/src/"; OUT = HERE + "/out/"
W, H = 1080, 1440
INT = "/usr/share/fonts/opentype/inter/"
def F(name, size): return ImageFont.truetype(INT + name + ".otf", size)
EMO = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
ICON = Image.open(HERE + "/../tour/img/logo.png").convert("RGBA").crop((6, 4, 58, 64))

def cover(path, w, h, fx=0.5, fy=0.5):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    s = max(w / im.width, h / im.height); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = min(max(0, round(im.width * fx - w / 2)), im.width - w); y = min(max(0, round(im.height * fy - h / 2)), im.height - h)
    return im.crop((x, y, x + w, y + h))

def shadow_text(dst, xy, txt, font, fill=(255, 255, 255), blur=14, op=150, spacing=0, anchor="ma", align="center"):
    lay = Image.new("RGBA", dst.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.multiline_text((xy[0], xy[1] + 4), txt, font=font, fill=(0, 0, 0, op), spacing=spacing, anchor=anchor, align=align)
    lay = lay.filter(ImageFilter.GaussianBlur(blur))
    ImageDraw.Draw(lay).multiline_text(xy, txt, font=font, fill=fill, spacing=spacing, anchor=anchor, align=align)
    dst.alpha_composite(lay)

def logo(dst, x, y, h=44, center=False):
    """Белый пин + ELTOUR."""
    ic = ICON.resize((round(h * 52 / 60), h), Image.LANCZOS)
    m = Image.new("RGBA", ic.size, (255, 255, 255, 0)); m.putalpha(ic.convert("L").point(lambda v: 255 if v < 200 else 0))
    f = F("Inter-Bold", round(h * 0.78)); tw = ImageDraw.Draw(dst).textlength("ELTOUR", font=f)
    total = ic.width + 10 + tw
    if center: x = (W - total) / 2
    sh = Image.new("RGBA", dst.size, (0, 0, 0, 0)); sh.alpha_composite(m, (round(x), round(y)))
    ImageDraw.Draw(sh).text((x + ic.width + 10, y + h / 2), "ELTOUR", font=f, fill=(255, 255, 255), anchor="lm")
    a = sh.getchannel("A").filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.45))
    dst.alpha_composite(Image.merge("RGBA", (a.point(lambda v: 0),) * 3 + (a,))); dst.alpha_composite(sh)

def arrow(dst, cx, y, w=130, col=(255, 255, 255)):
    d = ImageDraw.Draw(dst); x0, x1 = cx - w / 2, cx + w / 2
    d.line((x0, y, x1, y), fill=col, width=3)
    d.line((x1 - 16, y - 12, x1, y), fill=col, width=3); d.line((x1 - 16, y + 12, x1, y), fill=col, width=3)

def darken(im, top=0.0, bottom=0.0, flat=0.0):
    g = Image.new("L", (1, H))
    for yy in range(H):
        t = yy / H; v = flat + top * max(0, 1 - t / 0.45) ** 1.6 + bottom * max(0, (t - 0.4) / 0.6) ** 1.4
        g.putpixel((0, yy), int(255 * min(1, v)))
    im.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 255)) if False else Image.merge("RGBA", (Image.new("L", (W, H), 0),) * 3 + (g.resize((W, H)),)))

def flag(code):
    e = "".join(chr(0x1F1E6 + ord(c) - 65) for c in code)
    im = Image.new("RGBA", (160, 136), (0, 0, 0, 0)); ImageDraw.Draw(im).text((0, 0), e, font=EMO, embedded_color=True)
    im = im.crop(im.getbbox()); return im.resize((round(im.width * 62 / im.height), 62), Image.LANCZOS)

def pill(dst, code, name):
    f = F("Inter-ExtraBold", 66); fl = flag(code)
    tw = ImageDraw.Draw(dst).textlength(name, font=f)
    pw, ph = round(fl.width + 22 + tw + 2 * 54), 124; x0, y0 = (W - pw) // 2, (H - ph) // 2
    sh = Image.new("RGBA", dst.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 6, x0 + pw, y0 + ph + 6), 46, fill=(0, 0, 0, 70))
    dst.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(dst); d.rounded_rectangle((x0, y0, x0 + pw, y0 + ph), 46, fill=(255, 255, 255))
    dst.alpha_composite(fl, (x0 + 54, y0 + (ph - fl.height) // 2))
    d.text((x0 + 54 + fl.width + 22, y0 + ph / 2 + 2), name, font=f, fill=(12, 12, 14), anchor="lm")

def grid(files, code, name):
    c = Image.new("RGBA", (W, H)); cw, ch = W // 2, H // 2
    for i, (fn, fx, fy) in enumerate(files):
        c.paste(cover(SRC + fn, cw, ch, fx, fy), ((i % 2) * cw, (i // 2) * ch))
    pill(c, code, name)
    darken_corner = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    logo(c, 54, H - 96, 40); arrow(c, W - 140, H - 76, 110)
    return c

def slide_cover():
    c = cover(SRC + "01_cover.jpg", W, H, 0.5, 0.5).convert("RGBA")
    darken(c, top=0.25, bottom=0.55)
    logo(c, 0, 90, 46, center=True)
    shadow_text(c, (W / 2, 760), "ОДНАЖДЫ\nМЫ С ТОБОЙ\nПОЛЕТИМ В…", F("InterDisplay-Black", 124), spacing=-6, op=170)
    arrow(c, W / 2, 1300, 140)
    return c

def slide_final():
    c = cover(SRC + "06_final.jpg", W, H, 0.5, 0.5).convert("RGBA")
    darken(c, top=0.5, flat=0.05)
    # круглая иконка «отправить»
    r = 50; cx, cy = W // 2, 150
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, 60), outline=(255, 255, 255, 170), width=2)
    pts = [(cx - 22, cy - 18), (cx + 24, cy - 24), (cx + 2, cy + 24), (cx - 4, cy - 2)]
    d.line(pts + [pts[0]], fill=(255, 255, 255), width=4, joint="curve"); d.line((pts[3], pts[1]), fill=(255, 255, 255), width=4)
    c.alpha_composite(g)
    shadow_text(c, (W / 2, 250), "ОТПРАВЬ\nЭТО ТОМУ", F("InterDisplay-Black", 132), spacing=-8, op=140)
    shadow_text(c, (W / 2, 560), "С кем полетишь\nоднажды…", F("Inter-Light", 70), spacing=6, op=140)
    logo(c, 0, H - 100, 40, center=True)
    return c

SLIDES = [
    slide_cover,
    lambda: grid([("02_istanbul_1.jpg", .5, .45), ("02_istanbul_2.jpg", .5, .55), ("02_istanbul_4.jpg", .5, .42), ("02_istanbul_3.jpg", .45, .5)], "TR", "СТАМБУЛ"),
    lambda: grid([("03_morocco_1.jpg", .45, .5), ("03_morocco_4.jpg", .5, .55), ("03_morocco_3.jpg", .5, .5), ("03_morocco_2.jpg", .5, .5)], "MA", "МАРОККО"),
    lambda: grid([("04_india_2.jpg", .5, .5), ("04_india_4.jpg", .5, .5), ("04_india_1.jpg", .5, .5), ("04_india_3.jpg", .5, .6)], "IN", "ИНДИЯ"),
    lambda: grid([("05_maldives_3.jpg", .5, .55), ("05_maldives_1.jpg", .5, .62), ("05_maldives_2.jpg", .5, .6), ("05_maldives_4.jpg", .5, .6)], "MV", "МАЛЬДИВЫ"),
    slide_final,
]

if __name__ == "__main__":
    ims = []
    for i, fn in enumerate(SLIDES, 1):
        im = fn().convert("RGB"); im.save(f"{OUT}eltour_{i}.jpg", quality=95, subsampling=0); ims.append(im)
    sheet = Image.new("RGB", (270 * len(ims) + 10 * (len(ims) - 1), 360), "white")
    for i, im in enumerate(ims): sheet.paste(im.resize((270, 360), Image.LANCZOS), (i * 280, 0))
    sheet.save(OUT + "sheet.jpg")
    print("ok", len(ims))
