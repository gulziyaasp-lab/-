"""Gudauri reel v2: stock footage backgrounds + animated map + titles.
Usage: python3 gudauri2_make.py BGDIR OUTDIR [frame numbers...]
Reuses text/map helpers from gudauri_make.py (everything before its precomputed assets).
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'gudauri_make.py')).read()
_src = _src[:_src.index('# ---------------------------------------------------------------- precomputed assets')]
_argv = sys.argv; sys.argv = [_argv[0], '/tmp/_unused_frames']
exec(compile(_src, 'gudauri_make_helpers', 'exec'))
sys.argv = _argv
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BG = sys.argv[1]; OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)
DUR = 30.0; NFR = int(DUR * FPS)

F = {
    'huge': fontpair('unbounded', 900, 92),
    'big': fontpair('unbounded', 800, 56),
    'mid': fontpair('unbounded', 700, 34),
    'num': fontpair('unbounded', 900, 100),
    'sub': fontpair('rubik', 600, 30),
    'small': fontpair('rubik', 500, 24),
    'tag': fontpair('rubik', 700, 21),
    'cap': fontpair('unbounded', 700, 28),
}
MAP_A, PROJ_A = make_map(36.0, 86.0, 46.5, (1100, 1960), '50m', highlight=('398', '268'))
MAP_B, PROJ_B = make_map(41.0, 47.5, 42.0, (1100, 1960), '10m', highlight=('268',))
ALMATY, ASTANA, TBILISI, GUDAURI = (76.95, 43.24), (71.43, 51.13), (44.79, 41.72), (44.48, 42.48)

def bezier_pts(p0, p2, bend=0.18, n=160):
    mx, my = (p0[0] + p2[0]) / 2, (p0[1] + p2[1]) / 2
    dx, dy = p2[0] - p0[0], p2[1] - p0[1]
    L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
    p1 = (mx + nx * L * bend, my + ny * L * bend)
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in np.linspace(0, 1, n)]

def dashed(d, pts, color, width, dash=14, gap=9, phase=0):
    acc = -phase; on = True; cur = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        acc += math.hypot(b[0] - a[0], b[1] - a[1]); cur.append(b)
        if acc >= (dash if on else gap):
            if on and len(cur) > 1: d.line(cur, fill=color, width=width)
            on = not on; acc = 0; cur = [b]
    if on and len(cur) > 1: d.line(cur, fill=color, width=width)

def plane(d, x, y, ang, s, fill=WHITE):
    P = [(1.0, 0), (0.75, 0.08), (0.15, 0.1), (-0.25, 0.75), (-0.42, 0.75), (-0.18, 0.1),
         (-0.65, 0.1), (-0.8, 0.35), (-0.92, 0.35), (-0.85, 0.0)]
    full = P + [(px, -py) for px, py in reversed(P[1:-1])]
    ca, sa = math.cos(ang), math.sin(ang)
    d.polygon([(x + (px * ca - py * sa) * s, y + (px * sa + py * ca) * s) for px, py in full], fill=fill)

def pill(canvas, x, y, w, h, fill, outline=None, r=None, alpha=1.0):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle([x, y, x + w, y + h], radius=r or h / 2,
        fill=fill[:3] + (int(fill[3] * alpha),),
        outline=None if outline is None else outline[:3] + (int(outline[3] * alpha),), width=2)
    canvas.alpha_composite(lay)

def letters_in(t, start, step=0.045, dur=0.35, rise=40):
    def f(i):
        p = ease_out((t - start - i * step) / dur)
        return (p, (1 - p) * rise, 1)
    return f

def fade_all(a):
    return lambda i: (a, 0, 1)

GRAD2 = grad_overlay(0.7, 0.75, 0.38, 0.42)

def bg(fi, push=0.0):
    im = Image.open(os.path.join(BG, f'{fi:04d}.png')).convert('RGBA')
    if push:
        s = 1 + push
        im = im.resize((int(W * s), int(H * s)), Image.BILINEAR)
        x, y = (im.width - W) // 2, (im.height - H) // 2
        im = im.crop((x, y, x + W, y + H))
    return im

def shot_push(t, t0, t1, amount=0.06):
    """slow Ken-Burns push within a shot"""
    return amount * clamp((t - t0) / max(0.1, t1 - t0))

def caption(c, text, y, t, start, font='cap', fill=WHITE, step=0.03):
    put_text(c, text, F[font], W / 2, y, per_char=letters_in(t, start, step=step, rise=24), fill=fill)

# ---------------------------------------------------------------- scenes
def sc_hook(fi, t):                       # 0 - 4.5
    t0, t1 = (0, 2.0) if t < 2.0 else (2.0, 4.5)
    c = bg(fi, shot_push(t, t0, t1, 0.07))
    c.alpha_composite(GRAD2)
    put_text(c, 'НОВЫЙ ГОД', F['big'], W / 2, 300, per_char=letters_in(t, 0.2))
    put_text(c, 'в горах Грузии ❄️', F['sub'], W / 2, 385, per_char=letters_in(t, 0.9, step=0.03, rise=20), fill=(230, 238, 255))
    a = ease((t - 2.2) / 0.4)
    if a > 0:
        put_text(c, '−20° дома?', F['cap'], W / 2, 1010, per_char=lambda i: (a * (1 - ease((t - 4.1) / 0.3)), 0, 1), fill=(170, 210, 255))
    return c

def sc_gudauri(fi, t):                    # 4.5 - 8
    lt = t - 4.5
    t0, t1 = (4.5, 6.5) if t < 6.5 else (6.5, 8.0)
    c = bg(fi, shot_push(t, t0, t1, 0.08))
    c.alpha_composite(GRAD2)
    track = int(lerp(60, 6, ease_out(lt / 1.2)))
    put_text(c, 'ГУДАУРИ', F['huge'], W / 2, 270, track=track, per_char=lambda i: (ease_out((lt - 0.05 * i) / 0.3), 0, 1))
    put_text(c, '🇬🇪', F['big'], W / 2, 190, per_char=lambda i: (ease((lt - 0.5) / 0.3), 0, 1), esize=40)
    p = ease_out((lt - 0.6) / 0.6)
    if p > 0:
        ImageDraw.Draw(c).rectangle([W / 2 - 150 * p, 372, W / 2 + 150 * p, 377], fill=RED)
    put_text(c, 'главный горнолыжный курорт Грузии', F['small'], W / 2, 392,
             per_char=letters_in(lt, 0.8, step=0.015, rise=14), fill=(255, 245, 235))
    return c

def sc_map(fi, t):                        # 8 - 14
    lt = t - 8.0
    c = Image.new('RGBA', (W, H), (8, 14, 30, 255))
    if lt < 3.6:
        al, ast, tb = PROJ_A(*ALMATY), PROJ_A(*ASTANA), PROJ_A(*TBILISI)
        xs = [al[0], ast[0], tb[0]]; ys = [al[1], ast[1], tb[1]]
        base_sc = 600 / (max(xs) - min(xs))
        zi = ease_in((lt - 2.7) / 0.6)
        s = (1.0 + 0.08 * lt / 3) * (1 + 2.2 * zi)
        mx = (max(xs) + min(xs)) / 2 - MAP_A.width / 2
        my = (max(ys) + min(ys)) / 2 - MAP_A.height / 2 - 40
        ox = lerp(mx, tb[0] - MAP_A.width / 2, zi); oy = lerp(my, tb[1] - MAP_A.height / 2, zi)
        view = MAP_A.copy(); d = ImageDraw.Draw(view)
        for k, (src, bend) in enumerate(((ast, -0.15), (al, 0.2))):
            pts = bezier_pts(src, tb, bend)
            p = ease((lt - 0.3 - 0.25 * k) / 1.7)
            n = max(2, int(p * len(pts)))
            for wdt, col in ((9, (255, 52, 52, 70)), (4, (255, 52, 52, 255))):
                dashed(d, pts[:n], col, wdt, phase=(lt * 30) % 23)
            if 0 < p < 1:
                a_, b_ = pts[max(0, n - 3)], pts[min(len(pts) - 1, n + 1)]
                plane(d, pts[n - 1][0], pts[n - 1][1], math.atan2(b_[1] - a_[1], b_[0] - a_[0]), 22)
        for pos in (al, ast, tb):
            d.ellipse([pos[0] - 9, pos[1] - 9, pos[0] + 9, pos[1] + 9], fill=WHITE, outline=RED, width=4)
        sc = base_sc * s
        c.alpha_composite(crop_view(view.convert('RGB'), sc, ox, oy).convert('RGBA'))
        def scr(pos): return (W / 2 + (pos[0] - MAP_A.width / 2 - ox) * sc, H / 2 + (pos[1] - MAP_A.height / 2 - oy) * sc)
        la = 1 - ease((lt - 2.6) / 0.3)
        for name, pos, st in (('Астана', ast, 0.0), ('Алматы', al, 0.1), ('Тбилиси', tb, 1.8)):
            x, y = scr(pos)
            put_text(c, name, F['tag'], x, y + 16, per_char=fade_all(la * ease((lt - st) / 0.4)))
        if zi > 0:
            c = Image.blend(c, Image.new('RGBA', (W, H), (255, 255, 255, 255)), zi * 0.9)
    else:
        tb_ = lt - 3.6
        s = 1.0 + 0.05 * tb_
        view = MAP_B.copy(); d = ImageDraw.Draw(view)
        p0, p1 = PROJ_B(*TBILISI), PROJ_B(*GUDAURI)
        road = [(lerp(p0[0], p1[0], u) + 26 * math.sin(u * 9) * (1 - u) * u * 4, lerp(p0[1], p1[1], u))
                for u in np.linspace(0, 1, 120)]
        p = ease(tb_ / 1.6); n = max(2, int(p * len(road)))
        d.line(road[:n], fill=(255, 52, 52, 90), width=12)
        d.line(road[:n], fill=GOLD + (255,), width=5)
        for pos in (p0, p1):
            d.ellipse([pos[0] - 10, pos[1] - 10, pos[0] + 10, pos[1] + 10], fill=WHITE, outline=RED, width=4)
        sc = W / (MAP_B.width * 0.55) * s
        cxm, cym = (p0[0] + p1[0]) / 2 - MAP_B.width / 2, (p0[1] + p1[1]) / 2 - MAP_B.height / 2
        c.alpha_composite(crop_view(view.convert('RGB'), sc, cxm, cym).convert('RGBA'))
        def scr(pos): return (W / 2 + (pos[0] - MAP_B.width / 2 - cxm) * sc, H / 2 + (pos[1] - MAP_B.height / 2 - cym) * sc)
        if 0 < p < 1:
            x, y = scr(road[n - 1])
            ImageDraw.Draw(c).ellipse([x - 8, y - 8, x + 8, y + 8], fill=RED, outline=WHITE, width=3)
        x, y = scr(p0); put_text(c, 'Тбилиси', F['tag'], x, y + 18)
        x, y = scr(p1); put_text(c, 'Гудаури ⛷️', F['tag'], x, y - 52, per_char=fade_all(ease((tb_ - 1.4) / 0.3)), esize=20)
        flash = 1 - ease(tb_ / 0.4)
        if flash > 0:
            c = Image.blend(c, Image.new('RGBA', (W, H), (255, 255, 255, 255)), flash * 0.9)
    c.alpha_composite(GRAD)
    if lt < 3.0:
        a = ease(lt / 0.3) * (1 - ease((lt - 2.75) / 0.25))
        put_text(c, 'ПРЯМЫЕ РЕЙСЫ', F['mid'], W / 2, 190, per_char=fade_all(a))
        y = 900
        for k, (city, hrs) in enumerate((('из Астаны', 3.5), ('из Алматы', 4.5))):
            v = lerp(0, hrs, ease_out((lt - 0.4 - 0.2 * k) / 1.4))
            yy = y + k * 130
            pill(c, 110, yy, W - 220, 108, (10, 14, 30, 200), (255, 80, 80, 200), r=24, alpha=a)
            put_text(c, f'{v:.1f} ч'.replace('.', ','), F['big'], 150, yy + 22, anchor='l', per_char=fade_all(a), shadow=False)
            put_text(c, city, F['sub'], W - 150, yy + 34, anchor='r', per_char=fade_all(a), shadow=False, fill=(210, 220, 240))
    else:
        tb_ = lt - 3.6
        a = ease(tb_ / 0.3)
        put_text(c, 'ВОЕННО-ГРУЗИНСКАЯ', F['mid'], W / 2, 170, per_char=letters_in(tb_, 0.0, step=0.02, rise=16))
        put_text(c, 'ДОРОГА', F['mid'], W / 2, 218, per_char=letters_in(tb_, 0.3, step=0.03, rise=16))
        hrs = int(round(lerp(0, 2, ease_out(tb_ / 1.2))))
        put_text(c, f'{hrs}', F['num'], W / 2, 930, per_char=fade_all(a))
        put_text(c, 'часа в пути · ~120 км', F['sub'], W / 2, 1060, per_char=fade_all(a))
    return c

STATS = [(14.0, 15.5, '3 000+ м', 'высота склонов'),
         (15.5, 17.0, 'ДО АПРЕЛЯ', 'сезон катания'),
         (17.0, 19.0, 'ВСЕ УРОВНИ', 'от новичков до фрирайда')]
def sc_stats(fi, t):                      # 14 - 19
    for t0, t1, big, small in STATS:
        if t0 <= t < t1: break
    c = bg(fi, shot_push(t, t0, t1, 0.07))
    c.alpha_composite(GRAD2)
    lt = t - t0
    p = ease_back(lt / 0.4)
    x_off = (1 - p) * W
    a = clamp(p)
    y = 960
    pill(c, 60 + x_off, y, W - 120, 170, (10, 14, 30, 200), (255, 80, 80, 210), r=28, alpha=a)
    ImageDraw.Draw(c).rectangle([60 + x_off, y + 26, 66 + x_off, y + 144], fill=RED)
    if big == '3 000+ м':
        v = int(lerp(0, 3000, ease_out(lt / 0.9)))
        big = f'{v:,}'.replace(',', ' ') + '+ м'
    put_text(c, big, F['big'], 100 + x_off, y + 34, anchor='l', shadow=False)
    put_text(c, small, F['small'], 100 + x_off, y + 108, anchor='l', shadow=False, fill=(205, 215, 240))
    return c

EVENING = [(19.0, 20.0, 'шашлык на углях 🔥'), (20.0, 21.0, 'домашнее вино 🍷'), (21.0, 22.0, 'сыр и свежий хлеб'),
           (22.0, 23.0, 'большое застолье'), (23.0, 24.0, 'тосты до утра 🥂')]
def sc_evening(fi, t):                    # 19 - 24
    for t0, t1, cap in EVENING:
        if t0 <= t < t1: break
    c = bg(fi, shot_push(t, t0, t1, 0.09))
    c.alpha_composite(GRAD2)
    put_text(c, 'А ВЕЧЕРОМ…', F['big'], W / 2, 210, per_char=letters_in(t - 19.0, 0.0, rise=30))
    lt = t - t0
    p = ease_out(lt / 0.25)
    tw = text_width(cap, F['sub'], esize=28) + 60
    pill(c, W / 2 - tw / 2, 1040 + (1 - p) * 40, tw, 64, (255, 52, 52, 235), alpha=p)
    put_text(c, cap, F['sub'], W / 2, 1052 + (1 - p) * 40, per_char=fade_all(p), shadow=False, esize=28)
    return c

def sc_cta(fi, t):                        # 24 - 30
    lt = t - 24.0
    t0, t1 = (24.0, 26.5) if t < 26.5 else (26.5, 30.0)
    c = bg(fi, shot_push(t, t0, t1, 0.06))
    c.alpha_composite(GRAD2)
    put_text(c, 'ВСТРЕТЬ', F['big'], W / 2, 250, per_char=letters_in(lt, 0.1, rise=30))
    put_text(c, 'НОВЫЙ ГОД', F['big'], W / 2, 322, per_char=letters_in(lt, 0.35, rise=30), fill=RED)
    put_text(c, 'В ГОРАХ 🏔️', F['big'], W / 2, 394, per_char=letters_in(lt, 0.6, rise=30), esize=52)
    a = ease((lt - 2.5) / 0.4)
    if a > 0:
        pulse = 1 + 0.04 * math.sin((lt - 2.5) * math.tau)
        bw, bh = 470 * pulse, 92 * pulse
        y = 960
        glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(glow).rounded_rectangle([W / 2 - bw / 2, y - bh / 2, W / 2 + bw / 2, y + bh / 2], radius=bh / 2, fill=RED + (int(150 * a),))
        c.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
        pill(c, W / 2 - bw / 2, y - bh / 2, bw, bh, RED + (255,), alpha=a)
        put_text(c, 'ЗАБРОНИРОВАТЬ', F['mid'], W / 2, y - 26, per_char=fade_all(a), shadow=False)
        put_text(c, 'пиши в директ 💬', F['sub'], W / 2, 1040, per_char=fade_all(a), esize=28)
    fade = ease((lt - 5.5) / 0.5)
    if fade > 0:
        c = Image.blend(c, Image.new('RGBA', (W, H), (0, 0, 0, 255)), fade)
    return c

SCENES = [(0.0, 4.5, sc_hook), (4.5, 8.0, sc_gudauri), (8.0, 14.0, sc_map),
          (14.0, 19.0, sc_stats), (19.0, 24.0, sc_evening), (24.0, 30.0, sc_cta)]
BIG_HITS = [4.5, 8.0, 14.0, 19.0, 24.0]
HITS = [2.0, 4.5, 6.5, 8.0, 11.6, 14.0, 15.5, 17.0, 19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 26.5]

def frame(fi):
    t = fi / FPS
    for st, en, fn in SCENES:
        if st <= t < en:
            c = fn(fi, t); break
    for h in HITS:
        u = t - h
        if 0 <= u < 0.3:
            k = 1 - ease_out(u / 0.3)
            s = 1 + (0.12 if h in BIG_HITS else 0.05) * k
            c = c.resize((int(W * s), int(H * s)), Image.BILINEAR).crop(
                (int((W * s - W) / 2), int((H * s - H) / 2), int((W * s - W) / 2) + W, int((H * s - H) / 2) + H))
            if h in BIG_HITS:
                c = Image.blend(c, Image.new('RGBA', (W, H), (255, 255, 255, 255)), 0.35 * k)
                sx = int(math.sin(u * 90) * 10 * k); sy = int(math.cos(u * 77) * 8 * k)
                c = c.transform((W, H), Image.AFFINE, (1, 0, sx, 0, 1, sy), Image.BILINEAR)
    for h in BIG_HITS:
        u = h - t
        if 0 < u < 0.12:
            k = 1 - u / 0.12
            arr = np.asarray(c.convert('RGB'), np.float32); acc = np.zeros_like(arr)
            for j in range(8): acc += np.roll(arr, int(j * 6 * k), axis=1)
            c = Image.fromarray((acc / 8).astype(np.uint8)).convert('RGBA')
    c.alpha_composite(VIG)
    return c.convert('RGB')

if __name__ == '__main__':
    only = [int(a) for a in sys.argv[3:]]
    for fi in (only or range(NFR)):
        frame(fi).save(os.path.join(OUT, f'{fi:04d}.png'))
