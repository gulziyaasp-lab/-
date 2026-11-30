import json, math, os, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from fontTools.ttLib import TTFont

D = os.path.dirname(os.path.abspath(__file__))
N = os.path.join(D, 'npm')
OUT = os.path.join(D, 'frames')
os.makedirs(OUT, exist_ok=True)

S = 2                      # supersampling
W, H = 720 * S, 1280 * S
FPS, DUR = 30, 8
NFR = FPS * DUR

# ---------- projection (Mercator) ----------
LON0, LON1 = 25.0, 127.0
LAT_C = 14.0
k = W / math.radians(LON1 - LON0)
def merc(lat): return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
YC = merc(LAT_C)
Y_SHIFT = 70 * S
def proj(lon, lat):
    lat = max(min(lat, 85), -85)
    x = (math.radians(lon - LON0)) * k
    y = H / 2 - (merc(lat) - YC) * k + Y_SHIFT
    return x, y

# ---------- topojson ----------
def load_topo(path, obj):
    t = json.load(open(path))
    sc, tr = t['transform']['scale'], t['transform']['translate']
    arcs = []
    for a in t['arcs']:
        x = y = 0; pts = []
        for dx, dy in a:
            x += dx; y += dy
            pts.append((x * sc[0] + tr[0], y * sc[1] + tr[1]))
        arcs.append(pts)
    def arc(i):
        return arcs[i] if i >= 0 else arcs[~i][::-1]
    def ring(idx):
        pts = []
        for i in idx:
            a = arc(i)
            pts.extend(a if not pts else a[1:])
        return pts
    polys = []
    for g in t['objects'][obj]['geometries']:
        if g['type'] == 'Polygon': ps = [g['arcs']]
        elif g['type'] == 'MultiPolygon': ps = g['arcs']
        else: continue
        for p in ps:
            polys.append([ring(r) for r in p])
    return polys, arcs

def fix_ring(r):
    if max(p[0] for p in r) < -25: return None
    if max(p[0] for p in r) > 90:
        r = [(x + 360 if x < -100 else x, y) for x, y in r]
    return r

def visible(r):
    xs = [p[0] for p in r]; ys = [p[1] for p in r]
    return max(xs) > 0 and min(xs) < W and max(ys) > 0 and min(ys) < H

# ---------- background ----------
def make_background():
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # ocean: deep navy with lighter shallow tone
    ocean = np.zeros((H, W, 3), np.float32)
    t = yy / H
    ocean[..., 0] = 8 + 10 * (1 - t)
    ocean[..., 1] = 22 + 22 * (1 - t)
    ocean[..., 2] = 48 + 40 * (1 - t)
    ocean_img = Image.fromarray(ocean.clip(0, 255).astype(np.uint8))

    land, _ = load_topo(os.path.join(N, 'world-atlas-2.0.2/land-50m.json'), 'land')
    mask = Image.new('L', (W, H), 0)
    md = ImageDraw.Draw(mask)
    for poly in land:
        rr = [fix_ring(r) for r in poly]
        if rr[0] is None: continue
        rings = [[proj(*p) for p in r] for r in rr if r]
        if not any(visible(r) for r in rings): continue
        md.polygon(rings[0], fill=255)
        for hole in rings[1:]:
            md.polygon(hole, fill=0)

    # shallow-water halo around coasts
    halo = mask.filter(ImageFilter.GaussianBlur(14 * S))
    h = np.asarray(halo, np.float32)[..., None] / 255
    oc = np.asarray(ocean_img, np.float32)
    oc = oc * (1 - 0.55 * h) + np.array([30, 80, 110], np.float32) * 0.55 * h

    # land colour by latitude (cold north -> arid mid -> green tropics)
    lat = np.array([0.0])
    def lat_of_y(y):
        m = YC + (H / 2 + Y_SHIFT - y) / k
        return np.degrees(2 * np.arctan(np.exp(m)) - np.pi / 2)
    L = lat_of_y(yy)
    cold = np.array([150, 150, 145], np.float32)
    arid = np.array([150, 118, 78], np.float32)
    green = np.array([62, 88, 48], np.float32)
    a = np.clip((L - 22) / 22, 0, 1)[..., None]           # 22..44 arid->cold
    b = np.clip((L - 8) / 16, 0, 1)[..., None]            # 8..24 green->arid
    col = green * (1 - b) + arid * b
    col = col * (1 - a) + cold * a
    # noise texture (multi-scale)
    n = np.zeros((H, W), np.float32)
    for sc, amp in [(4, 0.5), (16, 0.3), (64, 0.2)]:
        small = rng.random((H // (sc * S) + 2, W // (sc * S) + 2)).astype(np.float32)
        big = np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
        n += amp * big
    col = col * (0.72 + 0.5 * n[..., None])
    # inland darkening for depth
    inner = np.asarray(mask.filter(ImageFilter.GaussianBlur(30 * S)), np.float32)[..., None] / 255
    col = col * (0.75 + 0.35 * (1 - inner) * 0) * (1.05 - 0.25 * inner)

    m = np.asarray(mask, np.float32)[..., None] / 255
    img = oc * (1 - m) + col * m

    # vignette + darken top/bottom for text readability
    cx, cy = W / 2, H * 0.5
    r = np.sqrt(((xx - cx) / W) ** 2 + ((yy - cy) / H) ** 2)
    vig = np.clip(1 - 0.9 * r ** 2, 0.35, 1)[..., None]
    top = np.clip(1 - (0.30 * H - yy) / (0.30 * H) + 0.25, 0, 1)[..., None]
    bot = np.clip(1 - (yy - 0.80 * H) / (0.20 * H), 0, 1)[..., None]
    shade = 0.25 + 0.75 * np.minimum(top, bot)
    img = img * vig * (0.55 + 0.45 * shade) * 1.0
    base = Image.fromarray(img.clip(0, 255).astype(np.uint8))

    # coastline + borders
    d = ImageDraw.Draw(base, 'RGBA')
    cpolys, carcs = load_topo(os.path.join(N, 'world-atlas-2.0.2/countries-50m.json'), 'countries')
    for a_ in carcs:
        a_ = fix_ring(a_)
        if not a_: continue
        pts = [proj(*p) for p in a_]
        if len(pts) > 1 and visible(pts):
            d.line(pts, fill=(255, 255, 255, 38), width=max(1, S))
    return base

# ---------- fonts with fallback ----------
FD = os.path.join(N, 'fontsource-{}-5.1.0/files/{}-{}-{}-normal.woff')
def fontpair(fam, wt, size):
    out = []
    for sub in ('cyrillic', 'latin'):
        p = FD.format(fam, fam, sub, wt)
        out.append((ImageFont.truetype(p, size * S), set(TTFont(p).getBestCmap().keys())))
    return out
EMOJI = os.path.join('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf')
_emoji_font = ImageFont.truetype(EMOJI, 109)
_emoji_cache = {}
def emoji_img(ch, size):
    key = (ch, size)
    if key not in _emoji_cache:
        im = Image.new('RGBA', (160, 136), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((0, 0), ch, font=_emoji_font, embedded_color=True)
        im = im.crop(im.getbbox())
        h = size * S
        im = im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)
        _emoji_cache[key] = im
    return _emoji_cache[key]

def is_emoji(ch):
    o = ord(ch)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF

def split_runs(text):
    # keep regional-indicator pairs and variation selectors together
    runs, i = [], 0
    while i < len(text):
        ch = text[i]
        if 0x1F1E6 <= ord(ch) <= 0x1F1FF and i + 1 < len(text):
            runs.append(('e', text[i:i + 2])); i += 2; continue
        if is_emoji(ch):
            s = ch; i += 1
            while i < len(text) and ord(text[i]) in (0xFE0F, 0x200D):
                s += text[i]; i += 1
            runs.append(('e', s)); continue
        runs.append(('t', ch)); i += 1
    return runs

def measure(text, fp, esize):
    w = 0
    for kind, s in split_runs(text):
        if kind == 'e': w += emoji_img(s, esize).width + 4 * S
        else:
            f = next((f for f, cm in fp if ord(s) in cm), fp[-1][0])
            w += f.getlength(s)
    return w

def draw_text(img, xy, text, fp, fill, esize=None, anchor='l', shadow=True, alpha=255):
    esize = esize or int(fp[0][0].size / S * 0.95)
    x, y = xy
    w = measure(text, fp, esize)
    if anchor == 'c': x -= w / 2
    elif anchor == 'r': x -= w
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    asc = fp[0][0].getmetrics()[0]
    for kind, s in split_runs(text):
        if kind == 'e':
            e = emoji_img(s, esize)
            layer.alpha_composite(e, (int(x), int(y + asc * 0.5 - e.height / 2 - 2 * S + asc * 0.32)))
            x += e.width + 4 * S
        else:
            f = next((f for f, cm in fp if ord(s) in cm), fp[-1][0])
            d.text((x, y), s, font=f, fill=fill)
            x += f.getlength(s)
    if alpha < 255:
        a = layer.getchannel('A').point(lambda v: v * alpha // 255)
        layer.putalpha(a)
    if shadow:
        sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
        sh.putalpha(layer.getchannel('A').filter(ImageFilter.GaussianBlur(5 * S)).point(lambda v: min(255, int(v * 0.9))))
        img.alpha_composite(sh, (0, 2 * S))
    img.alpha_composite(layer)

# ---------- data ----------
RED = (255, 45, 45)
ORIGIN = (76.9, 43.2)
DEST = [
    # name, flag, lon, lat, air, sea, label dx, dy (px @1x), anchor
    ('Египет',     '🇪🇬', 33.8, 27.2, 23, 23, -20, 12, 'l'),
    ('Дубай',      '🇦🇪', 55.3, 25.2, 25, 23, 0, -58, 'c'),
    ('Оман',       '🇴🇲', 58.4, 23.6, 26, 24, 0, 14, 'c'),
    ('Индия',      '🇮🇳', 73.8, 15.4, 32, 28, 12, -22, 'l'),
    ('Вьетнам',    '🇻🇳', 109.2, 12.2, 30, 27, 0, 14, 'c'),
    ('Филиппины',  '🇵🇭', 121.0, 12.5, 30, 27, 2, -58, 'r'),
    ('Таиланд',    '🇹🇭', 98.3, 7.9, 31, 28, -20, 36, 'c'),
    ('Шри-Ланка',  '🇱🇰', 80.7, 7.2, 30, 28, -13, -33, 'r'),
    ('Мальдивы',   '🇲🇻', 73.4, 3.2, 30, 28, -13, -8, 'r'),
    ('Сейшелы',    '🇸🇨', 55.5, -4.7, 30, 28, 12, -6, 'l'),
    ('Занзибар',   '🇹🇿', 39.3, -6.1, 31, 28, -32, 11, 'l'),
    ('Маврикий',   '🇲🇺', 57.5, -20.3, 30, 27, 12, -7, 'l'),
]

def ease(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)
def ease_out_back(t):
    t = max(0, min(1, t)); c = 1.9
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

def bezier(p0, p1, p2, t):
    return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
            (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])

def route(dst):
    p0 = proj(*ORIGIN); p2 = proj(dst[2], dst[3])
    mx, my = (p0[0] + p2[0]) / 2, (p0[1] + p2[1]) / 2
    dx, dy = p2[0] - p0[0], p2[1] - p0[1]
    L = math.hypot(dx, dy)
    nx, ny = -dy / L, dx / L
    bend = 0.12 * L * (1 if dx < 0 else -1) * -1
    p1 = (mx + nx * bend * 0.0 + nx * bend, my + ny * bend)
    pts = [bezier(p0, p1, p2, i / 200) for i in range(201)]
    return pts

def plane_poly(cx, cy, ang, s):
    # simple airliner silhouette pointing +x
    P = [(1.0, 0), (0.75, 0.08), (0.15, 0.1), (-0.25, 0.75), (-0.42, 0.75), (-0.18, 0.1),
         (-0.65, 0.1), (-0.8, 0.35), (-0.92, 0.35), (-0.85, 0.0)]
    full = P + [(x, -y) for x, y in reversed(P[1:-1])]
    ca, sa = math.cos(ang), math.sin(ang)
    return [(cx + (x * ca - y * sa) * s, cy + (x * sa + y * ca) * s) for x, y in full]

# timing
T_START = 0.9
STAG = 0.32
FLY = 1.5

def render():
    bg = make_background().convert('RGBA')
    title = fontpair('unbounded', 800, 50)
    sub = fontpair('unbounded', 700, 27)
    name_f = fontpair('rubik', 600, 18)
    temp_f = fontpair('rubik', 700, 14)
    small = fontpair('rubik', 500, 22)
    origin_f = fontpair('unbounded', 700, 17)
    routes = [route(d) for d in DEST]
    o = proj(*ORIGIN)

    only = [int(a) for a in sys.argv[1:]]
    for fi in (only or range(NFR)):
        t = fi / FPS
        img = bg.copy()
        glow = Image.new('RGBA', img.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)

        planes = []
        for i, (d, pts) in enumerate(zip(DEST, routes)):
            st = T_START + i * STAG
            p = ease((t - st) / FLY)
            if p <= 0: continue
            n = max(2, int(p * (len(pts) - 1)) + 1)
            seg = pts[:n]
            # dashed line, dashes march
            acc, on, dash, gap = 0.0, True, 9 * S, 6 * S
            off = (t * 22 * S) % (dash + gap)
            cur = [seg[0]]
            acc = -off
            for a, b in zip(seg, seg[1:]):
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                acc += L
                cur.append(b)
                if acc >= (dash if on else gap):
                    if on and len(cur) > 1:
                        ld.line(cur, fill=RED + (255,), width=int(2.6 * S))
                        gd.line(cur, fill=RED + (255,), width=int(7 * S))
                    on = not on; acc = 0; cur = [b]
            if on and len(cur) > 1:
                ld.line(cur, fill=RED + (255,), width=int(2.6 * S))
            # plane
            if p < 1:
                j = len(seg) - 1
                a, b = pts[max(0, j - 2)], pts[min(len(pts) - 1, j + 2)]
                ang = math.atan2(b[1] - a[1], b[0] - a[0])
                planes.append((seg[-1], ang))
            # destination dot + label
            arrive = (t - st - FLY * 0.92) / 0.35
            if arrive > 0:
                ex, ey = pts[-1]
                sc = ease_out_back(arrive)
                r = 6 * S * sc
                gd.ellipse([ex - r * 2, ey - r * 2, ex + r * 2, ey + r * 2], fill=RED + (200,))
                ld.ellipse([ex - r, ey - r, ex + r, ey + r], fill=(255, 255, 255, 255), outline=RED + (255,), width=int(2.5 * S))
                pulse = (t - st - FLY) % 1.6 / 1.6 if t - st - FLY > 0 else None
                if pulse is not None:
                    pr = r + 14 * S * pulse
                    ld.ellipse([ex - pr, ey - pr, ex + pr, ey + pr], outline=RED + (int(200 * (1 - pulse)),), width=int(2 * S))

        # origin
        ld.ellipse([o[0] - 9 * S, o[1] - 9 * S, o[0] + 9 * S, o[1] + 9 * S], fill=RED + (255,), outline=(255, 255, 255, 255), width=int(3 * S))
        gd.ellipse([o[0] - 18 * S, o[1] - 18 * S, o[0] + 18 * S, o[1] + 18 * S], fill=RED + (160,))

        glow = glow.filter(ImageFilter.GaussianBlur(6 * S))
        ga = glow.getchannel('A').point(lambda v: v * 110 // 255)
        glow.putalpha(ga)
        img.alpha_composite(glow)
        img.alpha_composite(lay)

        pl = Image.new('RGBA', img.size, (0, 0, 0, 0))
        pd = ImageDraw.Draw(pl)
        for (x, y), ang in planes:
            pd.polygon(plane_poly(x, y, ang, 13 * S), fill=(255, 255, 255, 255), outline=RED + (255,))
        img.alpha_composite(pl)

        # origin label
        draw_text(img, (o[0] + 16 * S, o[1] - 12 * S), 'КАЗАХСТАН ❄️', origin_f, (255, 255, 255), esize=17)

        # destination labels
        for i, d in enumerate(DEST):
            st = T_START + i * STAG
            a = ease((t - st - FLY * 0.85) / 0.4)
            if a <= 0: continue
            ex, ey = routes[i][-1]
            x = ex + d[6] * S; y = ey + d[7] * S + (1 - a) * 10 * S
            al = int(255 * a)
            l1 = f'{d[1]} {d[0]}'; l2 = f'☀️ +{d[4]}°  🌊 +{d[5]}°'
            pad = 8 * S
            bw = max(measure(l1, name_f, 17), measure(l2, temp_f, 13)) + 2 * pad
            bx = {'l': x, 'r': x - bw, 'c': x - bw / 2}[d[8]]
            pill = Image.new('RGBA', img.size, (0, 0, 0, 0))
            ImageDraw.Draw(pill).rounded_rectangle([bx, y, bx + bw, y + 46 * S], radius=10 * S,
                fill=(12, 14, 22, int(185 * a)), outline=(255, 70, 70, int(120 * a)), width=max(1, S))
            img.alpha_composite(pill)
            tx = {'l': x + pad, 'r': x - pad, 'c': x}[d[8]]
            draw_text(img, (tx, y + 5 * S), l1, name_f, (255, 255, 255), esize=17, anchor=d[8], alpha=al, shadow=False)
            draw_text(img, (tx, y + 26 * S), l2, temp_f, (255, 214, 102), esize=13, anchor=d[8], alpha=al, shadow=False)

        # title
        ta = ease(t / 0.6)
        draw_text(img, (W / 2, 215 * S - (1 - ta) * 20 * S), 'ГДЕ ТЕПЛО', title, (255, 255, 255), anchor='c', alpha=int(255 * ta))
        sa = ease((t - 0.25) / 0.6)
        draw_text(img, (W / 2, 285 * S - (1 - sa) * 20 * S), 'НА НОВЫЙ ГОД 🎄', sub, RED, esize=30, anchor='c', alpha=int(255 * sa))

        ba = ease((t - 4.6) / 0.6)
        if ba > 0:
            draw_text(img, (W / 2, 1040 * S), 'Сохраняй, чтобы не потерять 📌', small, (255, 255, 255), esize=22, anchor='c', alpha=int(255 * ba))

        img.convert('RGB').resize((W // S, H // S), Image.LANCZOS).save(os.path.join(OUT, f'{fi:04d}.png'))

render()
