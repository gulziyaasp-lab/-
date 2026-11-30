#!/usr/bin/env python3
"""Сборка Q&A-ролика турагентов: склейка 6 клипов, чистка пауз, вопросы-карточки,
плашки стран, субтитры, зумы, SFX, громкость -14 LUFS.
python3 build.py out/qa_v1.mp4 [--sheet]"""
import json, math, subprocess, sys, os, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
SR = 48000
INTER = "/usr/share/fonts/opentype/inter/"
CAVEAT = os.path.join(HERE, "../fonts/Caveat-Bold.ttf")
_fc = {}
def font(name, size):
    k = (name, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(CAVEAT if name == "caveat" else INTER + f"Inter-{name}.otf", size)
    return _fc[k]

WHITE = (255, 255, 255); CREAM = (246, 232, 200); SKY = (124, 200, 255)
GLASS = (14, 17, 24); BRAND = "Ель Тур"   # <- проверить написание названия агентства

# ---------------- монтажный лист ----------------
ORDER = ["c1", "c2", "c3", "c5", "c6", "c4"]
KEEP = {  # куски исходника, которые остаются (паузы > 0.8 с без звука ужаты)
    "c1": [(0, 8.45), (9.3, 19.6), (20.25, 28.45), (29.25, None)],
    "c2": [(0, 21.7), (22.4, None)],
    "c3": [(0, 21.65), (22.35, None)],
    "c5": [(0, 13.45), (14.25, None)],
    "c6": [(0, None)],
    "c4": [(0, None)],
}
NOZOOM = {("c1", 0, 2.6), ("c2", 5.2, 7.45)}   # готовые вставки автора: ч/б интро + засвет, мем
MEME = ("c2", 5.27, 7.37)
TAIL = 1.6   # стоп-кадр в конце под название агентства

def dur(c):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", f"{HERE}/src/{c}.mov"]))

SEGS = []   # (clip, src_a, src_b, out_a)
t = 0.0
for c in ORDER:
    D = dur(c)
    for a, b in KEEP[c]:
        b = D if b is None else b
        b = math.floor(b * FPS) / FPS; a = math.ceil(a * FPS) / FPS
        SEGS.append((c, a, b, t)); t += b - a
TOTAL = t + TAIL

def T(c, s):
    """время исходника -> время ролика (None, если вырезано)"""
    for cc, a, b, o in SEGS:
        if cc == c and a - 1e-6 <= s <= b + 1e-6:
            return o + s - a
    last = None
    for cc, a, b, o in SEGS:          # попали в вырез -> ближайшая склейка
        if cc == c and s < a:
            return o
        if cc == c: last = o + b - a
    return last

# ---------------- текст ----------------
WORDS = json.load(open(f"{HERE}/words.json"))
FIX = {  # (клип, start): новый текст ('' = убрать)
    ("c1", 30.74): "", ("c1", 30.82): "ближнего", ("c1", 30.96): "зарубежья,", ("c1", 30.08): "",
    ("c3", 5.48): "олл-инклюзива", ("c3", 5.68): "", ("c3", 26.2): "на 100%", ("c3", 26.36): "",
    ("c4", 7.52): "Бодрум,", ("c4", 8.08): "Каш,", ("c4", 8.44): "Мармарис.", ("c4", 11.64): "Айя-Напа.",
    ("c4", 16.14): "Саадият,", ("c4", 20.62): "турагентство —", ("c4", 21.72): f"{BRAND}!",
    ("c4", 21.04): "это", ("c4", 5.68): "Эгейское,", ("c4", 5.0): "побережье",
    ("c6", 0.0): "Согласна.", ("c6", 4.66): "", ("c6", 5.02): "человеком,", ("c6", 9.16): "",
    ("c6", 13.48): "Диани", ("c2", 11.9): "Ну, потом",
}
def load_words():
    out = []
    for c in ORDER:
        ws = WORDS[c]; merged = []
        for w in ws:
            if w["w"].startswith("-") and merged:      # «Шри -Ланка», «Юго -Восточная»
                merged[-1]["w"] += w["w"]; merged[-1]["end"] = w["end"]
            else:
                merged.append(dict(w))
        for w in merged:
            txt = FIX.get((c, w["start"]), w["w"])
            if not txt:
                continue
            s, e = T(c, w["start"]), T(c, w["end"])
            if s is None:
                continue
            out.append({"w": txt, "s": s, "e": max(e, s + 0.12), "c": c, "src": w["start"]})
    return out
ALLW = load_words()

# Вопросы: (клип, начало, конец звучания, текст, акцент, коротко)
QS = [
    ("c1", 2.62, 3.7, "Самое недооценённое направление?", "недооценённое", "Недооценённые страны"),
    ("c2", 0.0, 1.86, "В какой стране самая вкусная еда?", "вкусная", "Самая вкусная еда"),
    ("c2", 19.92, 21.56, "Лучшая страна для первого путешествия?", "первого", "Первое путешествие"),
    ("c3", 18.58, 21.5, "Страна, которая изменила ваше мировоззрение?", "мировоззрение?", "Страна, что меняет"),
    ("c6", 9.6, 10.95, "Где самые красивые пляжи?", "пляжи?", "Лучшие пляжи"),
    ("c4", 18.8, 21.0, "Самое крутое турагентство?", "турагентство?", "Лучшее турагентство"),
]
QT = [dict(n=i + 1, s=T(c, a), e=T(c, b), text=tx, acc=ac, short=sh, src=(c, a, b))
      for i, (c, a, b, tx, ac, sh) in enumerate(QS)]
for i, q in enumerate(QT):
    q["big_end"] = q["e"] + 0.7
    q["chip_end"] = QT[i + 1]["s"] if i + 1 < len(QT) else T("c4", 21.0)

# Плашки стран: (клип, время, заголовок, [(клип-время, подпись)], конец)
CH = [
    ("c1", 3.9, "Шри-Ланка", [(7.42, "Индийский океан")], 9.0),
    ("c1", 10.04, "Оман", [(15.66, "горы"), (17.16, "лучшие пляжи")], 19.5),
    ("c1", 21.88, "Индия", [(22.4, "+ Азербайджан")], 24.6),
    ("c1", 24.68, "Индия", [(25.72, "невероятно колоритная")], 26.75),
    ("c1", 26.82, "Азербайджан", [(32.2, "крутой сервис")], 32.9),
    ("c2", 2.98, "Казахстан", [], 5.2),
    ("c2", 8.94, "Юго-Восточная Азия", [], 13.6),
    ("c2", 15.04, "Греция", [(15.92, "+ Грузия")], 19.5),
    ("c2", 22.58, "Грузия", [(23.66, "близко"), (24.72, "без языкового барьера"), (27.04, "красиво и вкусно")], 27.7),
    ("c3", 1.2, "Турция", [(3.38, "без барьера"), (5.68, "всё включено")], 10.6),
    ("c3", 14.84, "Азербайджан", [], 16.9),
    ("c3", 17.12, "Узбекистан", [], 18.45),
    ("c3", 23.5, "Япония", [(26.76, "удивит на 100%")], 28.6),
    ("c5", 0.52, "Индия", [(9.52, "колоритная"), (10.54, "разнообразная"), (12.68, "инсайты")], 15.0),
    ("c6", 1.68, "Индия", [(4.1, "возвращаешься другим")], 9.4),
    ("c6", 12.84, "Кения", [(13.48, "Диани Бич")], 15.8),
    ("c4", 3.3, "Турция", [(5.68, "Эгейское побережье"), (7.52, "Бодрум"), (8.08, "Каш"), (8.44, "Мармарис")], 9.9),
    ("c4", 10.3, "Кипр", [(11.64, "Айя-Напа")], 14.1),
    ("c4", 14.56, "ОАЭ", [(16.14, "остров Саадият")], 18.6),
]
CHIPS = []
for c, a, title, subs, b in CH:
    sa, sb = T(c, a), T(c, b)
    CHIPS.append(dict(s=sa, e=sb, title=title.upper(), subs=[(T(c, x), y) for x, y in subs]))
CHIPS.sort(key=lambda x: x["s"])
for i in range(len(CHIPS) - 1):                      # не пересекаются
    CHIPS[i]["e"] = min(CHIPS[i]["e"], CHIPS[i + 1]["s"] - 0.05)

MEME_T = (T(*MEME[:2]), T(MEME[0], MEME[2]))
BRAND_T = T("c4", 21.6)
HOOK_END = T("c1", 2.2)

# субтитры: слова вне вопросов, группы до 3 слов / 20 знаков
def in_q(t):
    return any(q["s"] - 0.05 <= t <= q["e"] + 0.05 for q in QT)
GROUPS = []
cur = []
for w in ALLW:
    if in_q(w["s"]) or w["s"] >= BRAND_T - 0.3:
        if cur: GROUPS.append(cur); cur = []
        continue
    if cur and (len(cur) >= 3 or len(" ".join(x["w"] for x in cur + [w])) > 20
                or w["s"] - cur[-1]["e"] > 0.35 or cur[-1]["c"] != w["c"]):
        GROUPS.append(cur); cur = []
    cur.append(w)
    if w["w"][-1] in ".?!,":
        GROUPS.append(cur); cur = []
if cur: GROUPS.append(cur)
for i, g in enumerate(GROUPS):
    nxt = GROUPS[i + 1][0]["s"] if i + 1 < len(GROUPS) else TOTAL
    g_end = min(g[-1]["e"] + 0.45, nxt)
    for w in g: w["gend"] = g_end

# ---------------- easing / графика ----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x, k=1.6): x = clamp(x); x -= 1; return 1 + x * x * ((k + 1) * x + k)

def text_img(txt, f, fill, shadow=True, blur=0):
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t_, r, b = d0.textbbox((0, 0), txt, font=f)
    pad = 24
    im = Image.new("RGBA", (r - l + pad * 2, b - t_ + pad * 2), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pad - l, pad - t_ + 3), txt, font=f, fill=(0, 0, 0, 150))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    ImageDraw.Draw(im).text((pad - l, pad - t_), txt, font=f, fill=fill)
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
    return im, pad, -t_   # картинка, отступ, смещение базовой линии

_tc = {}
def ctext(txt, fname, size, fill, shadow=True):
    k = (txt, fname, size, fill, shadow)
    if k not in _tc: _tc[k] = text_img(txt, font(fname, size), fill, shadow)
    return _tc[k]

def paste_alpha(dst, im, x, y, alpha=1.0):
    if alpha <= 0.01: return
    if alpha < 0.999:
        im = im.copy(); a = im.getchannel("A").point(lambda v: int(v * alpha)); im.putalpha(a)
    dst.alpha_composite(im, (int(round(x)), int(round(y))))

def glass(frame, ov, box, r, alpha=1.0, dark=150):
    """настоящее «стекло»: размытие подложки + тёмная вуаль + белый контур"""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(W, x1), min(H, y1)
    if x1 - x0 < 4 or y1 - y0 < 4 or alpha <= 0.01: return
    reg = frame.crop((x0, y0, x1, y1))
    sm = reg.resize((max(1, (x1 - x0) // 6), max(1, (y1 - y0) // 6))).filter(ImageFilter.GaussianBlur(4))
    reg = sm.resize(reg.size, Image.BILINEAR).convert("RGBA")
    veil = Image.new("RGBA", reg.size, GLASS + (dark,))
    reg.alpha_composite(veil)
    mask = Image.new("L", reg.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, x1 - x0 - 1, y1 - y0 - 1), r, fill=int(255 * alpha))
    # тень
    sh = Image.new("RGBA", (x1 - x0 + 80, y1 - y0 + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((40, 52, x1 - x0 + 40, y1 - y0 + 40), r, fill=(0, 0, 0, int(70 * alpha)))
    ov.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)), (x0 - 40, y0 - 40))
    ov.paste(reg, (x0, y0), mask)
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), r, outline=(255, 255, 255, int(95 * alpha)), width=2)

def pin(ov, cx, cy, s, alpha):
    d = ImageDraw.Draw(ov); a = int(255 * alpha)
    d.ellipse((cx - s, cy - s - s * 0.4, cx + s, cy + s - s * 0.4), fill=SKY + (a,))
    d.polygon([(cx - s * 0.78, cy), (cx + s * 0.78, cy), (cx, cy + s * 1.35)], fill=SKY + (a,))
    d.ellipse((cx - s * 0.38, cy - s * 0.78, cx + s * 0.38, cy - s * 0.02), fill=GLASS + (a,))

# ----- раскладка вопроса (слова, переносы, акцент) -----
QF, QA = 78, 104
def q_layout(q, maxw=820):
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    toks = q["text"].split(" "); lines = [[]]; widths = [0]
    for tk in toks:
        acc = tk == q["acc"]
        f = font("caveat", QA) if acc else font("Black", QF)
        core = tk.rstrip("?,.!") if acc else tk; tailp = tk[len(core):]
        w = d0.textlength(core, font=f) + (d0.textlength(tailp, font=font("Black", QF)) + 4 if tailp else 0)
        sp = d0.textlength(" ", font=font("Black", QF))
        if lines[-1] and widths[-1] + sp + w > maxw:
            lines.append([]); widths.append(0)
        if lines[-1]: widths[-1] += sp
        lines[-1].append((tk, acc, widths[-1], w)); widths[-1] += w
    return lines, widths

for q in QT:
    q["lay"] = q_layout(q)

def draw_question(frame, ov, q, t):
    lines, widths = q["lay"]
    LH = 100
    bw = max(widths) + 120; bh = 120 + LH * len(lines) + 30
    bx, by = (W - bw) / 2, 360
    # целевая плашка (сжатая) сверху
    lab = f"ВОПРОС {q['n']}/6"
    lab_im, lp, lb = ctext(lab, "Bold", 32, SKY, False)
    sh_im, sp_, sb = ctext(q["short"], "Bold", 44, WHITE, False)
    cw = lab_im.width + sh_im.width - lp * 2 + 22 + 64; ch = 92
    cx, cy = (W - cw) / 2, 232
    tin = ease_out((t - q["s"]) / 0.45)
    tm = ease_io((t - q["big_end"]) / 0.45)                 # морф большая -> маленькая
    tout = 1 - ease_out((t - q["chip_end"]) / 0.3) if t > q["chip_end"] else 1.0
    if tin <= 0 or tout <= 0: return
    sc = 0.9 + 0.1 * back((t - q["s"]) / 0.5)
    BX = bx + (cx - bx) * tm; BY = by + (cy - by) * tm
    BW = bw + (cw - bw) * tm; BH = bh + (ch - bh) * tm
    if tm < 1:
        BW2, BH2 = BW * sc, BH * sc
        BX += (BW - BW2) / 2; BY += (BH - BH2) / 2 + (1 - tin) * 40; BW, BH = BW2, BH2
    glass(frame, ov, (BX, BY, BX + BW, BY + BH), 38 - 6 * tm, alpha=tin * tout)
    big_a = (1 - clamp(tm * 2.2)) * tin * tout
    if big_a > 0.01:
        L, p, b0 = ctext(lab, "Bold", 32, SKY, False)
        paste_alpha(ov, L, (W - L.width) / 2 - 0, BY + 40 - p, big_a)
        # слова проявляются по очереди: подъём + расфокус -> резкость
        n = sum(len(l) for l in lines); k = 0
        span = max(0.6, min(q["e"] - q["s"], 1.6))
        for li, line in enumerate(lines):
            lx = (W - widths[li]) / 2; ly = BY + 112 + li * LH
            for tk, acc, ox, w in line:
                wt = q["s"] + 0.15 + span * k / max(1, n); k += 1
                pa = ease_out((t - wt) / 0.35)
                if pa <= 0: continue
                if acc:
                    core = tk.rstrip("?,.!"); tailp = tk[len(core):]
                    im, p, bl = ctext(core, "caveat", QA, CREAM, True); yoff = -26
                    if tailp:
                        pim, pp_, _ = ctext(tailp, "Black", QF, WHITE, True)
                        cw0 = ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(core, font=font("caveat", QA))
                        paste_alpha(ov, pim, lx + ox + cw0 + 4 - pp_, ly - pp_ + (1 - pa) * 26, pa * big_a)
                else:
                    im, p, bl = ctext(tk, "Black", QF, WHITE, True); yoff = 0
                if pa < 0.7:
                    im = im.filter(ImageFilter.GaussianBlur(6 * (1 - pa / 0.7)))
                paste_alpha(ov, im, lx + ox - p, ly - p + yoff + (1 - pa) * 26, pa * big_a)
    sm_a = clamp((tm - 0.5) * 2) * tout
    if sm_a > 0.01:
        x = cx + 32
        paste_alpha(ov, lab_im, x - lp, cy + 30 - lp, sm_a)
        x += lab_im.width - lp * 2 + 22
        paste_alpha(ov, sh_im, x - sp_, cy + 22 - sp_, sm_a)

def draw_chip(frame, ov, c, t):
    a_in = ease_out((t - c["s"]) / 0.3); a_out = 1 - ease_out((t - c["e"]) / 0.25) if t > c["e"] else 1
    a = a_in * a_out
    if a <= 0.01: return
    ti, tp, _ = ctext(c["title"], "ExtraBold", 52, WHITE, False)
    shown = [s for tt, s in c["subs"] if tt is not None and t >= tt]
    plus = [s for s in shown if s.startswith("+")]
    norm = [s for s in shown if not s.startswith("+")]
    keep = []
    for s_ in reversed(norm):
        if keep and len(" · ".join([s_] + keep)) > 28: break
        keep.insert(0, s_)
    sub = " · ".join(keep)
    title_w = ti.width - tp * 2
    pl_im = None
    if plus:
        pl_im, pp, _ = ctext(plus[-1].replace("+ ", "+ ").upper(), "ExtraBold", 52, CREAM, False)
        title_w += pl_im.width - pp * 2 + 18
    sub_im = None; sw = 0
    if sub:
        sub_im, sp_, _ = ctext(sub, "SemiBold", 38, (236, 240, 246), False); sw = sub_im.width - sp_ * 2
    inner = max(title_w + 62, sw)
    # ширина плавно догоняет содержимое
    h_ = 104 if not sub else 162
    if sub:   # высота раскрывается плавно от момента первой подписи
        first_t = min(tt for tt, s in c["subs"] if s in norm)
        h_ = 104 + 58 * ease_out((t - first_t) / 0.3)
    cw_ = inner
    bw = cw_ + 76; bx = (W - bw) / 2; by = 850 + (1 - a_in) * 30
    sc = 0.9 + 0.1 * back((t - c["s"]) / 0.4)
    bw2, bh2 = bw * sc, h_ * sc
    glass(frame, ov, (bx + (bw - bw2) / 2, by + (h_ - bh2) / 2, bx + (bw + bw2) / 2, by + (h_ + bh2) / 2), 34, a)
    x = (W - inner) / 2 + (inner - title_w - 62) / 2 if inner > title_w + 62 else (W - inner) / 2
    pin(ov, x + 20, by + 50, 17, a)
    paste_alpha(ov, ti, x + 62 - tp, by + 24 - tp, a)
    if pl_im is not None:
        pa = ease_out((t - [tt for tt, s in c["subs"] if s == plus[-1]][0]) / 0.25)
        paste_alpha(ov, pl_im, x + 62 + ti.width - tp * 2 + 18 - pp, by + 24 - pp + (1 - pa) * 14, a * pa)
    if sub_im is not None:
        last_t = max(tt for tt, s in c["subs"] if s in keep)
        pa = ease_out((t - last_t) / 0.3)
        paste_alpha(ov, sub_im, (W - sw) / 2 - sp_, by + 98 - sp_ + (1 - pa) * 8, a * (0.55 + 0.45 * pa))

SUBF = 66
def draw_subs(ov, t):
    act = [w for w in ALLW if "gend" in w and w["s"] - 0.02 <= t <= w["gend"]]
    if not act: return
    g = [w for w in ALLW if "gend" in w and w["gend"] == act[0]["gend"] and w["s"] <= act[0]["gend"]]
    g = [w for w in g if abs(w["gend"] - act[0]["gend"]) < 1e-6]
    f = font("Bold", SUBF); d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    words = [w["w"].rstrip(".,") for w in g]
    sp = d0.textlength(" ", font=f)
    ws_ = [d0.textlength(x, font=f) for x in words]
    tw = sum(ws_) + sp * (len(words) - 1)
    x = (W - tw) / 2; y = 1545
    fade = 1 - ease_out((t - (g[-1]["gend"] - 0.15)) / 0.15) if t > g[-1]["gend"] - 0.15 else 1
    for w, txt, ww in zip(g, words, ws_):
        pa = ease_out((t - w["s"] + 0.04) / 0.16)
        if pa > 0:
            active = w["s"] <= t <= w["e"] + 0.05
            im, p, _ = ctext(txt, "Bold", SUBF, SKY if active else WHITE, True)
            paste_alpha(ov, im, x - p, y - p + (1 - pa) * 12, pa * fade)
        x += ww + sp

def draw_hook(frame, ov, t):
    if t > HOOK_END + 0.4: return
    a_out = 1 - ease_out((t - HOOK_END) / 0.3) if t > HOOK_END else 1
    l1, p1, _ = ctext("6 вопросов", "Black", 118, WHITE, True)
    l2, p2, _ = ctext("турагентам", "caveat", 150, CREAM, True)
    a1 = ease_out((t - 0.1) / 0.45); a2 = ease_out((t - 0.45) / 0.45)
    ga = ease_out(t / 0.35) * a_out; sc = 0.92 + 0.08 * back(t / 0.5)
    gw, gh = 760 * sc, 330 * sc
    glass(frame, ov, ((W - gw) / 2, 230 + (330 - gh) / 2, (W + gw) / 2, 230 + (330 + gh) / 2), 40, ga)
    im1 = l1 if a1 > 0.75 else l1.filter(ImageFilter.GaussianBlur(8 * (1 - a1)))
    im2 = l2 if a2 > 0.75 else l2.filter(ImageFilter.GaussianBlur(8 * (1 - a2)))
    paste_alpha(ov, im1, (W - l1.width) / 2, 270 - p1 + (1 - a1) * 30, a1 * a_out)
    paste_alpha(ov, im2, (W - l2.width) / 2 + 40, 385 - p2 + (1 - a2) * 30, a2 * a_out)

def draw_brand(frame, ov, t):
    if t < BRAND_T: return
    a = ease_out((t - BRAND_T) / 0.4)
    s1, p1, _ = ctext("лучшее турагентство", "caveat", 96, CREAM, True)
    s2, p2, _ = ctext(BRAND.upper(), "Black", 150, WHITE, True)
    bw = max(s1.width - p1 * 2, s2.width - p2 * 2) + 140; bh = 330
    sc = 0.88 + 0.12 * back((t - BRAND_T) / 0.55)
    bx, by = (W - bw * sc) / 2, 380 + (bh - bh * sc) / 2
    glass(frame, ov, (bx, by, bx + bw * sc, by + bh * sc), 40, a)
    paste_alpha(ov, s1, (W - s1.width) / 2, 420 - p1 + (1 - a) * 20, a)
    a2 = ease_out((t - BRAND_T - 0.2) / 0.4)
    im = s2 if a2 > 0.7 else s2.filter(ImageFilter.GaussianBlur(8 * (1 - a2)))
    paste_alpha(ov, im, (W - s2.width) / 2, 530 - p2 + (1 - a2) * 24, a2)

# ---------------- зумы ----------------
ZC = (540, 1180)
def zoom_at(t):
    # сегменты чередуют 1.00 / 1.07 (прячет склейки), вопросы — плавный наезд
    for i, (c, a, b, o) in enumerate(SEGS):
        if o <= t < o + (b - a) or i == len(SEGS) - 1:
            s = a + (t - o)
            if any(c == nc and x <= s <= y for nc, x, y in NOZOOM): return 1.0
            base = 1.0 if i % 2 == 0 else 1.07
            break
    for q in QT:
        if q["s"] <= t <= q["big_end"] + 0.4:
            base += 0.05 * ease_io((t - q["s"]) / (q["big_end"] + 0.4 - q["s"]))
    if t >= BRAND_T: base += 0.06 * ease_io((t - BRAND_T) / 2.0)
    return base

def apply_zoom(im, z):
    if abs(z - 1) < 1e-3: return im
    w, h = W / z, H / z
    x0 = ZC[0] - ZC[0] / z; y0 = ZC[1] - ZC[1] / z
    return im.transform((W, H), Image.EXTENT, (x0, y0, x0 + w, y0 + h), Image.BILINEAR)

# ---------------- звук ----------------
def synth_sfx():
    n = int(TOTAL * SR); sfx = np.zeros(n, np.float32)
    rng = np.random.default_rng(7)
    def add(t0, sig, db):
        i = int(t0 * SR); g = 10 ** (db / 20)
        if i < 0: sig = sig[-i:]; i = 0
        j = min(n, i + len(sig)); sfx[i:j] += sig[:j - i] * g
    def pop(f0=620, d=0.09):
        tt = np.arange(int(d * SR)) / SR
        return np.sin(2 * np.pi * (f0 + 500 * np.exp(-tt * 60)) * tt) * np.exp(-tt * 45)
    def tick():
        tt = np.arange(int(0.03 * SR)) / SR
        return np.sin(2 * np.pi * 2300 * tt) * np.exp(-tt * 220)
    def whoosh(d=0.5):
        m = int(d * SR); x = rng.standard_normal(m).astype(np.float32)
        env = np.sin(np.linspace(0, np.pi, m)) ** 2
        # грубый полосовой: сглаживание, скользящее по частоте
        out = np.zeros(m, np.float32); y = 0.0
        k = np.linspace(0.04, 0.22, m)
        for i in range(m): y += k[i] * (x[i] - y); out[i] = y
        return out * env * 3
    def riser(d=0.9):
        tt = np.arange(int(d * SR)) / SR
        f = 300 + 500 * (tt / d) ** 2
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * (tt / d) ** 2 * 0.6
    for q in QT:
        add(q["s"] - 0.12, whoosh(), -20); add(q["s"] + 0.15, pop(700), -22)
        add(q["big_end"] - 0.05, whoosh(0.35), -27)
    for c in CHIPS:
        add(c["s"], pop(560), -24)
        for tt, s in c["subs"]:
            if tt is not None and tt > c["s"] + 0.2: add(tt, tick(), -27)
    add(BRAND_T - 0.9, riser(), -24); add(BRAND_T, pop(480, 0.14), -18)
    return sfx

def build_audio(path):
    parts = []
    fade = int(0.01 * SR)
    for c, a, b, o in SEGS:
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", f"{a:.4f}", "-t", f"{b - a:.4f}",
                                       "-i", f"{HERE}/src/{c}.mov", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"])
        x = np.frombuffer(raw, np.float32).copy()
        want = int(round((b - a) * SR)); x = np.pad(x, (0, max(0, want - len(x))))[:want]
        x[:fade] *= np.linspace(0, 1, fade); x[-fade:] *= np.linspace(1, 0, fade)
        parts.append(x)
    v = np.concatenate(parts)
    v = np.pad(v, (0, int(TOTAL * SR) - len(v)))
    tail = int(TAIL * SR); v[-tail - fade * 30:-tail] *= np.linspace(1, 0, fade * 30)
    tmp = f"{HERE}/out/voice_raw.wav"; wav_write(tmp, v)
    subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
                           "highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "1",
                           f"{HERE}/out/voice_n.wav"])
    vn = wav_read(f"{HERE}/out/voice_n.wav")
    vn = np.pad(vn, (0, max(0, len(v) - len(vn))))[:len(v)]
    mix = (vn + synth_sfx()[:len(vn)]) * 10 ** (1.9 / 20)   # single-pass loudnorm недобирает ~2 дБ
    mix = np.clip(mix, -0.89, 0.89)
    wav_write(path, mix)

def wav_write(p, x):
    with wave.open(p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
def wav_read(p):
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768

# ---------------- кадры ----------------
GRAIN = np.random.default_rng(3).integers(-5, 6, (4, H, W, 1)).astype(np.int16)

def frames_src():
    """выдаёт кадры исходников по монтажному листу (rgb)"""
    for c, a, b, o in SEGS:
        n = int(round((b - a) * FPS))
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.4f}", "-i", f"{HERE}/src/{c}.mov",
                              "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        last = None; k = 0
        while k < n:
            buf = p.stdout.read(W * H * 3)
            if len(buf) < W * H * 3: break
            last = buf; k += 1; yield buf
        while k < n and last is not None: k += 1; yield last
        p.stdout.close(); p.wait()
    for _ in range(int(TAIL * FPS)): yield last

def render_frame(buf, t):
    fr = Image.frombuffer("RGB", (W, H), buf)
    fr = apply_zoom(fr, zoom_at(t))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    meme = MEME_T[0] <= t <= MEME_T[1]
    draw_hook(fr, ov, t)
    if not meme:
        for c in CHIPS:
            if c["s"] - 0.05 <= t <= c["e"] + 0.3: draw_chip(fr, ov, c, t)
    for q in QT:
        if q["s"] - 0.05 <= t <= q["chip_end"] + 0.35 and not (meme and t > q["big_end"]):
            draw_question(fr, ov, q, t)
    draw_brand(fr, ov, t)
    draw_subs(ov, t)
    out = fr.convert("RGBA"); out.alpha_composite(ov)
    arr = np.asarray(out.convert("RGB")).astype(np.int16)
    arr += GRAIN[int(t * FPS) % 4]
    return np.clip(arr, 0, 255).astype(np.uint8)

def main():
    out = sys.argv[1]; os.makedirs(f"{HERE}/out", exist_ok=True)
    if "--sheet" in sys.argv:
        times = [float(x) for x in sys.argv[sys.argv.index("--sheet") + 1].split(",")]
        tiles = []
        for tt in times:
            # найти кадр исходника
            for c, a, b, o in SEGS:
                if o <= tt < o + (b - a):
                    s = a + tt - o; break
            else:
                c, a, b, o = SEGS[-1]; s = b - 0.05
            buf = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", f"{s:.3f}", "-i", f"{HERE}/src/{c}.mov",
                                           "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
            im = Image.fromarray(render_frame(buf, tt)).resize((270, 480))
            ImageDraw.Draw(im).text((8, 8), f"{tt:.1f}", fill=(255, 0, 0), font=font("Bold", 26))
            tiles.append(im)
        cols = 8; rows = math.ceil(len(tiles) / cols)
        sheet = Image.new("RGB", (cols * 270, rows * 480))
        for i, im in enumerate(tiles): sheet.paste(im, ((i % cols) * 270, (i // cols) * 480))
        sheet.save(out); return
    aud = f"{HERE}/out/mix.wav"; build_audio(aud)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", aud, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                            "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    total = int(round(TOTAL * FPS))
    for i, buf in enumerate(frames_src()):
        if i >= total: break
        enc.stdin.write(render_frame(buf, i / FPS).tobytes())
        if i % 300 == 0: print(f"{i}/{total}", flush=True)
    enc.stdin.close(); enc.wait()

if __name__ == "__main__":
    print("длительность", round(TOTAL, 2))
    main()
