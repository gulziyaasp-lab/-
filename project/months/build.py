"""Карусель «12 стран для путешествий по месяцам в 2027 году» для Eltour (1080x1350)."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1350
FD = "/usr/share/fonts/opentype/inter/"
UNB = f"{D}/../hot/fonts/unbounded-%d.ttf"
LOGO = Image.open(f"{D}/../cartoon/logo/eltour_white.png").convert("RGBA")

def F(path, s): return ImageFont.truetype(path, s)

# (файл фото, заголовок, описание, y верха текстового блока)
SLIDES = [
    (2, "ЯНВАРЬ — МАЛЬДИВЫ", "Разгар сухого сезона: штиль, солнце и вода прозрачная, как в бассейне. Лучшее время для снорклинга и встречи с китовыми акулами.", 560),
    (3, "ФЕВРАЛЬ — ШРИ-ЛАНКА", "Сезон на юго-западном побережье в самом разгаре. У Мириссы выходят к китам, а в нацпарках можно увидеть диких слонов.", 170),
    (4, "МАРТ — ЯПОНИЯ", "В конце марта зацветает сакура: парки Токио и Киото утопают в розовом. А в Осаке проходит весенний турнир по сумо.", 170),
    (13, "АПРЕЛЬ — ИНДИЯ", "Последний месяц сезона: тёплое море Гоа и сниженные цены. Успейте увидеть храмы, дворцы Раджастхана и пустыню Тар до летней жары.", 170),
    (6, "МАЙ — МАРОККО", "Комфортные +25 °C для прогулок по голубому Шефшауэну и медине Марракеша. В Долине роз собирают урожай и проводят Фестиваль роз.", 170),
    (7, "ИЮНЬ — ТАНЗАНИЯ", "Начинается сухой сезон и Великая миграция: миллионы антилоп гну и зебр движутся через Серенгети на север.", 170),
    (8, "ИЮЛЬ — ЮАР", "Зима в ЮАР — время китов и пингвинов. У побережья проходит Sardine Run: косяки сардин собирают дельфинов, китов и морских птиц.", 580),
    (14, "АВГУСТ — ТУРЦИЯ", "Самый пляжный месяц: море до +28 °C, сезон в Анталии и Бодруме в разгаре. А на рассвете — полёт на шаре над Каппадокией.", 170),
    (10, "СЕНТЯБРЬ — БАЛИ", "Конец сухого сезона: минимум дождей, отличные волны для сёрфинга и лучшие виды на скалы Нуса Пениды.", 170),
    (11, "ОКТЯБРЬ — МЕКСИКА", "Страна готовится ко Дню мёртвых: улицы украшают алтарями, цветами и огнями. А на Карибском побережье — тёплое море.", 170),
    (12, "НОЯБРЬ — ОМАН", "Жара спадает до +28 °C. Время для каньонов-вади, гор Хаджар и ночёвки в пустынном лагере под звёздами.", 170),
    (5, "ДЕКАБРЬ — ИОРДАНИЯ", "Днём комфортные +20 °C — идеально для Петры и пустыни Вади-Рам. А в Акабе на Красном море можно купаться даже зимой.", 170),
]

def wrap(d, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur); return lines

def shadow_text(base, xy_list, blur=10, alpha=170):
    """xy_list: [(x, y, text, font, fill, anchor)] — рисует с мягкой тенью."""
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    for x, y, t, f, fill, a in xy_list:
        ds.text((x, y + 3), t, font=f, fill=(0, 0, 0, alpha), anchor=a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(sh)
    d = ImageDraw.Draw(base)
    for x, y, t, f, fill, a in xy_list:
        d.text((x, y), t, font=f, fill=fill, anchor=a)

def glow(base, y0, y1, strength=120):
    """Мягкое затемнение полосы за текстом."""
    g = Image.new("L", (W, H), 0); dg = ImageDraw.Draw(g)
    dg.rounded_rectangle((40, y0, W - 40, y1), 80, fill=strength)
    g = g.filter(ImageFilter.GaussianBlur(70))
    base.alpha_composite(Image.merge("RGBA", (*[Image.new("L", (W, H), 0)] * 3, g)))

def logo(base, cx, y, w=230):
    lg = LOGO.resize((w, int(LOGO.height * w / LOGO.width)), Image.LANCZOS)
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    a = lg.split()[3].point(lambda v: v * 0.6)
    sh.paste(Image.new("RGBA", lg.size, (0, 0, 0, 255)), (cx - w // 2, y + 3), a)
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    base.alpha_composite(lg, (cx - w // 2, y))
    return y + lg.height

def month(k, title, desc, ty):
    im = Image.open(f"{D}/src/clean_{k:02d}.png").convert("RGBA")
    d = ImageDraw.Draw(im)
    ft = F(UNB % 600, 54)
    while d.textlength(title, font=ft) > 960: ft = F(UNB % 600, ft.size - 2)
    fd = F(FD + "Inter-Medium.otf", 33)
    lines = wrap(d, desc, fd, 900)
    ly = ty - 110 if ty < 300 else ty - 115
    if ty < 300: ly = 75
    block_end = ty + 80 + len(lines) * 44
    glow(im, (ly if ty < 300 else ty - 30) - 20, block_end + 20, 125)
    if ty < 300: logo(im, W // 2, ly)
    items = [(W // 2, ty, title, ft, (255, 255, 255), "mt")]
    for i, l in enumerate(lines):
        items.append((W // 2, ty + 82 + i * 44, l, fd, (255, 255, 255), "mt"))
    shadow_text(im, items)
    if ty >= 300:  # текст посередине — логотип сверху отдельно
        glow(im, 40, 190, 90); logo(im, W // 2, 75)
    return im.convert("RGB")

def cover():
    im = Image.open(f"{D}/src/clean_01.png").convert("RGBA")
    glow(im, 60, 230, 70); logo(im, W // 2, 85, 260)
    glow(im, 420, 760, 110)
    f1 = F(UNB % 700, 150); f2 = F(UNB % 500, 50); f3 = F(FD + "Inter-SemiBold.otf", 40)
    shadow_text(im, [(W // 2, 450, "12 СТРАН", f1, (255, 255, 255), "mt"),
                     (W // 2, 625, "для путешествий", f2, (255, 255, 255), "mt"),
                     (W // 2, 695, "по месяцам в 2027 году", f3, (255, 236, 200), "mt")], blur=14, alpha=200)
    return im.convert("RGB")

def final():
    im = Image.open(f"{D}/src/clean_02.png").convert("RGBA")
    im = im.filter(ImageFilter.GaussianBlur(6))
    im.alpha_composite(Image.new("RGBA", (W, H), (10, 30, 60, 120)))
    logo(im, W // 2, 300, 320)
    d = ImageDraw.Draw(im)
    f1 = F(UNB % 600, 56); f2 = F(FD + "Inter-Medium.otf", 38)
    shadow_text(im, [(W // 2, 520, "КУДА ПОЕДЕТЕ", f1, (255, 255, 255), "mt"),
                     (W // 2, 595, "ВЫ В 2027?", f1, (255, 255, 255), "mt"),
                     (W // 2, 720, "Подберём тур под ваш месяц и бюджет", f2, (255, 255, 255), "mt"),
                     (W // 2, 770, "Сохраняйте, чтобы не потерять", f2, (220, 235, 255), "mt")])
    fb = F(FD + "Inter-Bold.otf", 42); t = "Пишите в Direct"
    bw = d.textlength(t, font=fb) + 120
    d.rounded_rectangle((W / 2 - bw / 2, 880, W / 2 + bw / 2, 980), 50, fill=(255, 255, 255))
    d.text((W // 2, 930), t, font=fb, fill=(24, 38, 102), anchor="mm")
    return im.convert("RGB")

if __name__ == "__main__":
    os.makedirs(f"{D}/out", exist_ok=True)
    pages = [cover()] + [month(*s) for s in SLIDES] + [final()]
    for i, p in enumerate(pages, 1):
        p.save(f"{D}/out/{i:02d}.jpg", quality=93)
    sh = Image.new("RGB", (7 * 360, 2 * 450))
    for i, p in enumerate(pages):
        sh.paste(p.resize((360, 450)), ((i % 7) * 360, (i // 7) * 450))
    sh.save(f"{D}/out/_sheet.jpg", quality=85)
    print(len(pages))
