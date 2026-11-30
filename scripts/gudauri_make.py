"""Promo reel "Новый год в горах Грузии — Гудаури" (720x1280, 30 fps).
All visuals are generated procedurally; music is synthesised in gudauri_music.py.
Needs npm packages world-atlas, @fontsource/unbounded, @fontsource/rubik unpacked in ./npm
(next to this script or in $ASSETS).
Usage: python3 gudauri_make.py OUTDIR [frame numbers...]
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from fontTools.ttLib import TTFont

ASSETS = os.environ.get('ASSETS', os.path.dirname(os.path.abspath(__file__)))
N = os.path.join(ASSETS, 'npm')
OUT = sys.argv[1] if len(sys.argv) > 1 else 'frames_g'
os.makedirs(OUT, exist_ok=True)

W, H = 720, 1280
FPS = 30
BEAT = 0.5                    # 120 bpm
DUR = 26.0
NFR = int(DUR * FPS)
RED = (255, 52, 52)
GOLD = (255, 205, 110)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------- utils
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(t): t = clamp(t); return t * t * (3 - 2 * t)
def ease_out(t): t = clamp(t); return 1 - (1 - t) ** 3
def ease_in(t): t = clamp(t); return t ** 3
def ease_back(t):
    t = clamp(t); c = 1.7
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
def lerp(a, b, t): return a + (b - a) * t
def mix(c1, c2, t): return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))

def place(canvas, layer, scale=1.0, cx=None, cy=None, ox=0.0, oy=0.0, alpha=1.0):
    """Paste RGBA `layer` scaled about its centre, centre at (W/2+ox, H/2+oy)."""
    if scale != 1.0:
        layer = layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))), Image.BILINEAR)
    x = int(W / 2 + ox - layer.width / 2)
    y = int(H / 2 + oy - layer.height / 2)
    if alpha < 1:
        layer = layer.copy()
        layer.putalpha(layer.getchannel('A').point(lambda v: int(v * alpha)))
    canvas.alpha_composite(layer, (x, y)) if 0 <= x and 0 <= y and x + layer.width <= W and y + layer.height <= H \
        else canvas.paste(layer, (x, y), layer)

def crop_view(big, scale, ox, oy):
    """Camera into a big RGB image: zoom `scale` about centre plus offset (in big px)."""
    bw, bh = big.size
    vw, vh = W / scale, H / scale
    cx, cy = bw / 2 + ox, bh / 2 + oy
    box = (cx - vw / 2, cy - vh / 2, cx + vw / 2, cy + vh / 2)
    return big.resize((W, H), Image.BILINEAR, box=box)

# ---------------------------------------------------------------- fonts
FD = os.path.join(N, 'fontsource-{0}-5.1.0/files/{0}-{1}-{2}-normal.woff')
def fontpair(fam, wt, size):
    out = []
    for sub in ('cyrillic', 'latin'):
        p = FD.format(fam, sub, wt)
        out.append((ImageFont.truetype(p, size), set(TTFont(p).getBestCmap().keys())))
    return out

_EF = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
_ec = {}
def emoji_img(ch, h):
    k = (ch, h)
    if k not in _ec:
        im = Image.new('RGBA', (180, 140), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((0, 0), ch, font=_EF, embedded_color=True)
        im = im.crop(im.getbbox())
        _ec[k] = im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)
    return _ec[k]

def runs(text):
    out, i = [], 0
    while i < len(text):
        ch = text[i]; o = ord(ch)
        if 0x1F1E6 <= o <= 0x1F1FF and i + 1 < len(text):
            out.append(('e', text[i:i + 2])); i += 2; continue
        if o >= 0x1F000 or 0x2600 <= o <= 0x27BF:
            s = ch; i += 1
            while i < len(text) and ord(text[i]) in (0xFE0F, 0x200D):
                s += text[i]; i += 1
            out.append(('e', s)); continue
        out.append(('t', ch)); i += 1
    return out

def _font_for(fp, ch):
    return next((f for f, cm in fp if ord(ch) in cm), fp[-1][0])

def text_width(text, fp, track=0, esize=None):
    esize = esize or int(fp[0][0].size * 0.9)
    w = 0
    for k, s in runs(text):
        w += (emoji_img(s, esize).width + 6) if k == 'e' else _font_for(fp, s).getlength(s)
        w += track
    return w - track

def text_layer(text, fp, fill=WHITE, track=0, esize=None, per_char=None, shadow=True):
    """Render text to a tight RGBA layer. per_char(i)->(alpha, dy, scale) for letter animation."""
    esize = esize or int(fp[0][0].size * 0.9)
    asc, desc = fp[0][0].getmetrics()
    w = int(text_width(text, fp, track, esize)) + 40
    h = asc + desc + 40
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    x = 20
    for i, (k, s) in enumerate(runs(text)):
        a, dy, sc = per_char(i) if per_char else (1, 0, 1)
        if k == 'e':
            e = emoji_img(s, esize)
            if a > 0:
                e2 = e.copy(); e2.putalpha(e2.getchannel('A').point(lambda v: int(v * a)))
                lay.alpha_composite(e2, (int(x), int(20 + asc * 0.55 - e.height / 2 + asc * 0.25 + dy)))
            x += e.width + 6 + track
        else:
            f = _font_for(fp, s)
            if a > 0:
                g = Image.new('RGBA', (int(f.getlength(s)) + 10, h), (0, 0, 0, 0))
                ImageDraw.Draw(g).text((0, 20), s, font=f, fill=fill + (int(255 * a),))
                lay.alpha_composite(g, (int(x), int(dy)))
            x += f.getlength(s) + track
    if shadow:
        sh = Image.new('RGBA', lay.size, (0, 0, 0, 0))
        sh.putalpha(lay.getchannel('A').filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.75)))
        base = Image.new('RGBA', lay.size, (0, 0, 0, 0))
        base.alpha_composite(sh, (0, 3)); base.alpha_composite(lay)
        lay = base
    return lay

def put_text(canvas, text, fp, x, y, anchor='c', **kw):
    lay = text_layer(text, fp, **kw)
    if anchor == 'c': x0 = x - lay.width / 2
    elif anchor == 'l': x0 = x - 20
    else: x0 = x - lay.width + 20
    canvas.alpha_composite(lay, (int(x0), int(y - 20)))
    return lay.width - 40

# ---------------------------------------------------------------- scenery
rng = np.random.default_rng(11)

def fractal_1d(n, seed, octaves=7, rough=0.55):
    r = np.random.default_rng(seed)
    out = np.zeros(n)
    amp, freq = 1.0, 2
    for _ in range(octaves):
        pts = r.random(freq + 2)
        xs = np.linspace(0, freq + 1, n)
        i = xs.astype(int); f = xs - i; f = f * f * (3 - 2 * f)
        out += amp * (pts[i] * (1 - f) + pts[np.minimum(i + 1, freq + 1)] * f)
        amp *= rough; freq *= 2
    return (out - out.min()) / (out.max() - out.min())

def smooth1d(x, sigma):
    k = np.exp(-0.5 * (np.arange(-3 * sigma, 3 * sigma + 1) / sigma) ** 2); k /= k.sum()
    return np.convolve(np.pad(x, len(k) // 2, mode='edge'), k, mode='valid')[:len(x)]

def noise2d(w, h, cell, seed):
    r = np.random.default_rng(seed)
    small = r.random((h // cell + 2, w // cell + 2)).astype(np.float32)
    return np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize(
        ((w // cell + 2) * cell, (h // cell + 2) * cell), Image.BICUBIC), np.float32)[:h, :w] / 255

def noise_aniso(w, h, cx, cy, seed):
    r = np.random.default_rng(seed)
    small = r.random((h // cy + 3, w // cx + 3)).astype(np.float32)
    big = Image.fromarray((small * 255).astype(np.uint8)).resize(((w // cx + 3) * cx, (h // cy + 3) * cy), Image.BICUBIC)
    return np.asarray(big, np.float32)[:h, :w] / 255

def mountain_layer(w, h, base, amp, seed, rock, snow, shade, haze=0.0, haze_col=(0, 0, 0), snowline=0.45):
    f = fractal_1d(w, seed, octaves=6, rough=0.5)
    ridge = base - amp * f ** 1.5
    yy = np.arange(h)[:, None].astype(np.float32)
    depth = yy - ridge[None, :]
    peak_h = ((base - ridge) / amp)[None, :]
    n2 = noise2d(w, h, 28, seed)
    n3 = noise2d(w, h, 6, seed + 1)
    nb = noise2d(w, h, 90, seed + 2)
    fs = smooth1d(f, 3)
    def ridged(n): return 1 - np.abs(2 * n - 1)
    na = noise_aniso(w, h, 46, 150, seed + 3)
    nc = noise_aniso(w, h, 16, 48, seed + 4)
    hf = amp * (0.6 * ridged(na) + 0.18 * ridged(nc) + 0.15 * nb)
    gx = np.gradient(hf, axis=1)
    lit = 1 / (1 + np.exp(-gx * 0.5))
    # snow cover with ragged lower edge
    snow_depth = amp * (0.15 + snowline * peak_h) * (0.8 + 0.4 * n2) + amp * 0.02 * (n3 - 0.5)
    snow_amt = np.clip(1 - (depth - snow_depth) / (amp * 0.06), 0, 1)
    # rocky streaks inside the snow on steep shadow sides
    rockish = np.clip((0.35 - lit) * 3, 0, 1) * np.clip((n2 - 0.6) * 3, 0, 1)
    snow_amt = snow_amt * (1 - 0.7 * rockish)
    rock = np.array(rock, np.float32); snow = np.array(snow, np.float32); shade = np.array(shade, np.float32)
    L = lit[..., None]
    snow_col = shade * (1 - L) + snow * L
    snow_col = snow_col * (0.98 + 0.03 * n3[..., None])
    rock_col = rock * (0.65 + 0.55 * L) * (0.9 + 0.15 * n3[..., None])
    col = rock_col * (1 - snow_amt[..., None]) + snow_col * snow_amt[..., None]
    hc = np.array(haze_col, np.float32)
    col = col * (1 - haze) + hc * haze
    fade = np.clip(depth / (amp * 1.4), 0, 1)[..., None]
    col = col * (1 - 0.55 * fade) + hc * 0.55 * fade
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[..., :3] = np.clip(col, 0, 255)
    rgba[..., 3] = (np.clip(depth + 1, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')

def sky(w, h, top, mid, bottom, stars=0, sun=None):
    t = np.linspace(0, 1, h)[:, None, None]
    top, mid, bottom = (np.array(c, np.float32) for c in (top, mid, bottom))
    col = np.where(t < 0.6, top + (mid - top) * (t / 0.6), mid + (bottom - mid) * ((t - 0.6) / 0.4))
    col = np.repeat(col, w, axis=1)
    if sun:
        sx, sy, sr, sc = sun
        yy, xx = np.mgrid[0:h, 0:w]
        d = np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2)
        g = np.exp(-(d / sr) ** 2)[..., None]
        col = col + np.array(sc, np.float32) * g * 0.9
    img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).convert('RGBA')
    if stars:
        d = ImageDraw.Draw(img)
        r = np.random.default_rng(3)
        for _ in range(stars):
            x, y = r.random() * w, r.random() * h * 0.55
            b = int(120 + 135 * r.random() ** 3)
            s = 1 if r.random() < 0.9 else 2
            d.ellipse([x, y, x + s, y + s], fill=(b, b, min(255, b + 20), 255))
    return img

def build_scape(kind):
    """Return list of (layer, parallax) and sky for a landscape preset; size 900x1400."""
    w, h = 900, 1400
    if kind == 'night':
        sk = sky(w, h, (6, 10, 28), (22, 34, 70), (40, 52, 92), stars=380)
        L = [mountain_layer(w, h, 820, 360, 1, (40, 46, 70), (190, 205, 235), (70, 85, 130), 0.25, (30, 40, 80), 0.6),
             mountain_layer(w, h, 1000, 380, 2, (30, 34, 52), (175, 192, 228), (55, 68, 110), 0.12, (20, 28, 60), 0.55),
             mountain_layer(w, h, 1220, 360, 3, (18, 20, 32), (150, 168, 210), (40, 50, 88), 0.0, (10, 14, 30), 0.5)]
    elif kind == 'dawn':
        sk = sky(w, h, (40, 52, 110), (240, 140, 120), (255, 200, 150), sun=(250, 700, 260, (255, 170, 90)))
        L = [mountain_layer(w, h, 840, 380, 4, (120, 90, 110), (255, 220, 215), (160, 120, 160), 0.35, (230, 150, 150), 0.65),
             mountain_layer(w, h, 1020, 420, 5, (80, 60, 80), (255, 236, 228), (120, 100, 150), 0.12, (180, 120, 140), 0.6),
             mountain_layer(w, h, 1240, 380, 6, (50, 40, 55), (250, 240, 240), (100, 95, 140), 0.0, (60, 50, 70), 0.5)]
    else:  # day
        sk = sky(w, h, (25, 80, 170), (100, 160, 225), (190, 220, 245), sun=(700, 250, 200, (255, 250, 220)))
        L = [mountain_layer(w, h, 860, 380, 7, (90, 100, 120), (240, 245, 255), (140, 160, 200), 0.3, (170, 200, 235), 0.65),
             mountain_layer(w, h, 1040, 420, 8, (70, 74, 88), (250, 252, 255), (125, 145, 190), 0.1, (140, 170, 215), 0.6),
             mountain_layer(w, h, 1260, 380, 9, (45, 48, 58), (255, 255, 255), (110, 130, 180), 0.0, (60, 70, 90), 0.55)]
    return sk, L

SNOW = np.random.default_rng(5).random((260, 4))   # x, y, size, speed
def snowfall(canvas, t, strength=1.0, wind=40):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for x0, y0, s, v in SNOW:
        size = 1 + 3.5 * s ** 2
        sp = 60 + 160 * v
        y = (y0 * (H + 40) + t * sp) % (H + 40) - 20
        x = (x0 * (W + 80) + t * wind * (0.5 + s) + 12 * math.sin(t * 1.3 + y0 * 20)) % (W + 80) - 40
        a = int(255 * strength * (0.35 + 0.65 * s))
        d.ellipse([x, y, x + size, y + size], fill=(255, 255, 255, a))
    lay = Image.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.8)), lay)
    canvas.alpha_composite(lay)

def render_scape(sk, L, t, push=0.0, pan=0.0, rise=0.0):
    """Parallax: each layer moves/scales more than the one behind it."""
    c = Image.new('RGBA', (W, H))
    c.alpha_composite(crop_view(sk.convert('RGB'), 900 / W * (1 + push * 0.03), pan * 10, 0).convert('RGBA'))
    for i, lay in enumerate(L):
        k = (i + 1)
        sc = 1 + push * 0.06 * k
        ox = pan * 25 * k
        oy = -rise * 30 * k
        big = lay.resize((int(lay.width * sc * W / 900 * 1.02), int(lay.height * sc * W / 900 * 1.02)), Image.BILINEAR)
        x = int(W / 2 - big.width / 2 - ox); y = int(H / 2 - big.height / 2 - oy + 40 * k * push)
        c.paste(big, (x, y), big)
    return c

def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2)
    a = np.clip((r - 0.32) * 1.6, 0, 0.75)
    img = np.zeros((H, W, 4), np.uint8); img[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(img, 'RGBA')
VIG = vignette()

def grad_overlay(top_a=0.6, bottom_a=0.6, top_h=0.35, bottom_h=0.35):
    a = np.zeros(H, np.float32)
    y = np.arange(H)
    a = np.maximum(top_a * np.clip(1 - y / (H * top_h), 0, 1), bottom_a * np.clip((y - H * (1 - bottom_h)) / (H * bottom_h), 0, 1))
    img = np.zeros((H, W, 4), np.uint8); img[..., 3] = (a[:, None] * 255).astype(np.uint8)
    img[..., :3] = (5, 8, 20)
    return Image.fromarray(img, 'RGBA')
GRAD = grad_overlay()

# ---------------------------------------------------------------- map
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
    def arc(i): return arcs[i] if i >= 0 else arcs[~i][::-1]
    polys = []
    for g in t['objects'][obj]['geometries']:
        ps = [g['arcs']] if g['type'] == 'Polygon' else g['arcs'] if g['type'] == 'MultiPolygon' else []
        for p in ps:
            rings = []
            for r in p:
                pts = []
                for i in r:
                    a = arc(i); pts.extend(a if not pts else a[1:])
                rings.append(pts)
            polys.append((g.get('id'), rings))
    return polys, arcs

def make_map(lon0, lon1, latc, size, data='50m', highlight=()):
    w, h = size
    k = w / math.radians(lon1 - lon0)
    def merc(lat): return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    yc = merc(latc)
    def proj(lon, lat): return (math.radians(lon - lon0) * k, h / 2 - (merc(lat) - yc) * k)
    land, _ = load_topo(os.path.join(N, f'world-atlas-2.0.2/land-{data}.json'), 'land')
    countries, carcs = load_topo(os.path.join(N, f'world-atlas-2.0.2/countries-{data}.json'), 'countries')
    yy = np.arange(h)[:, None, None] / h
    ocean = (np.array([10, 22, 48]) * (1 - yy) + np.array([6, 14, 34]) * yy).astype(np.float32)
    img = Image.fromarray(np.repeat(ocean, w, 1).astype(np.uint8)).convert('RGBA')
    mask = Image.new('L', (w, h), 0); md = ImageDraw.Draw(mask)
    def ok(r): return all(-30 < p[0] < 180 for p in r)
    for _, rings in land:
        if not ok(rings[0]): continue
        md.polygon([proj(*p) for p in rings[0]], fill=255)
        for hole in rings[1:]: md.polygon([proj(*p) for p in hole], fill=0)
    tex = np.asarray(Image.fromarray((rng.random((h // 4, w // 4)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    landc = np.array([38, 44, 62], np.float32) * (0.85 + 0.3 * tex[..., None])
    m = np.asarray(mask, np.float32)[..., None] / 255
    halo = np.asarray(mask.filter(ImageFilter.GaussianBlur(10)), np.float32)[..., None] / 255
    base = np.asarray(img.convert('RGB'), np.float32)
    base = base * (1 - 0.5 * halo) + np.array([25, 60, 100], np.float32) * 0.5 * halo
    out = base * (1 - m) + landc * m
    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img, 'RGBA')
    for cid, rings in countries:
        if cid in highlight:
            for r in rings[:1]:
                d.polygon([proj(*p) for p in r], fill=(255, 52, 52, 40), outline=(255, 90, 90, 200))
    for a in carcs:
        if all(-30 < p[0] < 180 for p in a):
            d.line([proj(*p) for p in a], fill=(160, 180, 230, 70), width=1)
    return img.convert('RGBA'), proj

# ---------------------------------------------------------------- precomputed assets
print('building scenery...', flush=True)
NIGHT = build_scape('night')
DAWN = build_scape('dawn')
DAY = build_scape('day')
F = {
    'huge': fontpair('unbounded', 900, 92),
    'big': fontpair('unbounded', 800, 58),
    'mid': fontpair('unbounded', 700, 36),
    'num': fontpair('unbounded', 900, 110),
    'sub': fontpair('rubik', 600, 30),
    'small': fontpair('rubik', 500, 24),
    'tag': fontpair('rubik', 700, 20),
    'card': fontpair('unbounded', 700, 30),
}
# map stage A: Kazakhstan -> Georgia;  stage B: Georgia zoom
MAP_A, PROJ_A = make_map(36.0, 86.0, 45.5, (1100, 1960), '50m', highlight=('398', '268'))
MAP_B, PROJ_B = make_map(41.0, 47.5, 42.0, (1100, 1960), '10m', highlight=('268',))
ALMATY, ASTANA, TBILISI, GUDAURI = (76.95, 43.24), (71.43, 51.13), (44.79, 41.72), (44.48, 42.48)
print('ok', flush=True)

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
                                          fill=fill[:3] + (int(fill[3] * alpha),) if len(fill) == 4 else fill + (int(255 * alpha),),
                                          outline=None if outline is None else outline[:3] + (int(outline[3] * alpha),), width=2)
    canvas.alpha_composite(lay)

def letters_in(t, n, start, step=0.045, dur=0.35, rise=40):
    def f(i):
        p = ease_out((t - start - i * step) / dur)
        return (p, (1 - p) * rise, 1)
    return f

def letters_out(t, n, start, step=0.02, dur=0.2):
    def f(i):
        p = ease_in((t - start - i * step) / dur)
        return (1 - p, -p * 30, 1)
    return f

# ---------------------------------------------------------------- scenes
def sc_intro(t):                       # 0 - 4 s
    sk, L = NIGHT
    c = render_scape(sk, L, t, push=t / 4 * 0.8, pan=-t / 4 * 0.6)
    snowfall(c, t, 0.9)
    c.alpha_composite(GRAD)
    l1 = 'НОВЫЙ ГОД'
    put_text(c, l1, F['big'], W / 2, 430, per_char=letters_in(t, len(l1), 0.25))
    l2 = 'в горах Грузии ❄️'
    put_text(c, l2, F['sub'], W / 2, 515, per_char=letters_in(t, len(l2), 1.1, step=0.03, rise=20), fill=(220, 230, 255))
    # tag
    a = ease((t - 2.0) / 0.4)
    if a > 0:
        tw = text_width('eltour.kz представляет', F['tag']) + 36
        pill(c, W / 2 - tw / 2, 345, tw, 36, (255, 255, 255, 30), (255, 255, 255, 120), alpha=a)
        put_text(c, 'eltour.kz представляет', F['tag'], W / 2, 350, shadow=False, per_char=lambda i: (a, 0, 1))
    return c

def sc_gudauri(t):                     # 4 - 8 s  (drop)
    sk, L = DAWN
    sub = t >= 2.0
    push = 0.3 + t * 0.25 if not sub else 1.4 + (t - 2) * 0.25
    c = render_scape(sk, L, t, push=push, pan=0.5 - t * 0.25, rise=0.2 if sub else 0)
    snowfall(c, t + 4, 0.6, wind=80)
    c.alpha_composite(GRAD)
    word = 'ГУДАУРИ'
    # tracking-in big word
    track = int(lerp(60, 6, ease_out(t / 1.2)))
    put_text(c, word, F['huge'], W / 2, 300, track=track,
             per_char=lambda i: (ease_out((t - 0.05 * i) / 0.3), 0, 1))
    put_text(c, '🇬🇪', F['big'], W / 2, 222, per_char=lambda i: (ease((t - 0.5) / 0.3), 0, 1), esize=40)
    l = 'главный горнолыжный курорт Грузии'
    put_text(c, l, F['small'], W / 2, 420, per_char=letters_in(t, len(l), 0.8, step=0.015, rise=14), fill=(255, 235, 225))
    # red underline sweep
    p = ease_out((t - 0.6) / 0.6)
    if p > 0:
        d = ImageDraw.Draw(c)
        d.rectangle([W / 2 - 150 * p, 400, W / 2 + 150 * p, 405], fill=RED)
    return c

def sc_map(t):                         # 8 - 14 s
    c = Image.new('RGBA', (W, H), (8, 14, 30, 255))
    zt = ease((t - 3.0) / 0.6)         # zoom transition A -> B
    if zt < 1:
        a0, t0 = PROJ_A(*ALMATY), PROJ_A(*TBILISI)
        base_sc = 560 / math.hypot(a0[0] - t0[0], a0[1] - t0[1])
        zi = ease_in((t - 2.7) / 0.6)
        s = (1.0 + 0.08 * t / 3) * (1 + 2.0 * zi)
        mx, my = (a0[0] + t0[0]) / 2 - MAP_A.width / 2, (a0[1] + t0[1]) / 2 - MAP_A.height / 2 - 60
        ox = lerp(mx, t0[0] - MAP_A.width / 2, zi)
        oy = lerp(my, t0[1] - MAP_A.height / 2, zi)
        view = MAP_A.copy()
        d = ImageDraw.Draw(view)
        a0, t0 = PROJ_A(*ALMATY), PROJ_A(*TBILISI)
        pts = bezier_pts(a0, t0, 0.22)
        p = ease((t - 0.4) / 1.8)
        n = max(2, int(p * len(pts)))
        for wdt, col in ((9, (255, 52, 52, 70)), (4, (255, 52, 52, 255))):
            dashed(d, pts[:n], col, wdt, phase=(t * 30) % 23)
        for city, pos in (('Алматы', a0), ('Тбилиси', t0)):
            d.ellipse([pos[0] - 9, pos[1] - 9, pos[0] + 9, pos[1] + 9], fill=WHITE, outline=RED, width=4)
        if 0 < p < 1:
            a, b = pts[max(0, n - 3)], pts[min(len(pts) - 1, n + 1)]
            plane(d, pts[n - 1][0], pts[n - 1][1], math.atan2(b[1] - a[1], b[0] - a[0]), 22)
        frame = crop_view(view.convert('RGB'), base_sc * s, ox, oy).convert('RGBA')
        c.alpha_composite(frame)
        # labels in screen space (approx by recomputing)
        def scr(pos):
            sc = base_sc * s
            return (W / 2 + (pos[0] - MAP_A.width / 2 - ox) * sc, H / 2 + (pos[1] - MAP_A.height / 2 - oy) * sc)
        la = 1 - ease((t - 2.6) / 0.3)
        if la > 0:
            x, y = scr(a0); put_text(c, 'Алматы', F['tag'], x, y + 18, per_char=lambda i: (la * ease(t / 0.4), 0, 1))
            x, y = scr(t0); put_text(c, 'Тбилиси', F['tag'], x, y + 18, per_char=lambda i: (la * ease((t - 1.8) / 0.4), 0, 1))
        if zt > 0:
            c = Image.blend(c, Image.new('RGBA', (W, H), (255, 255, 255, 255)), zt * 0.9)
    else:
        tb = t - 3.6
        s = 1.0 + 0.05 * tb
        view = MAP_B.copy()
        d = ImageDraw.Draw(view)
        p0, p1 = PROJ_B(*TBILISI), PROJ_B(*GUDAURI)
        # road: wiggly path
        road = []
        for i in range(120):
            u = i / 119
            x = lerp(p0[0], p1[0], u) + 26 * math.sin(u * 9) * (1 - u) * u * 4
            y = lerp(p0[1], p1[1], u)
            road.append((x, y))
        p = ease(tb / 1.6)
        n = max(2, int(p * len(road)))
        d.line(road[:n], fill=(255, 52, 52, 90), width=12)
        d.line(road[:n], fill=GOLD + (255,), width=5)
        for pos in (p0, p1):
            d.ellipse([pos[0] - 10, pos[1] - 10, pos[0] + 10, pos[1] + 10], fill=WHITE, outline=RED, width=4)
        sc = W / (MAP_B.width * 0.55) * s
        cxm, cym = (p0[0] + p1[0]) / 2 - MAP_B.width / 2, (p0[1] + p1[1]) / 2 - MAP_B.height / 2
        c.alpha_composite(crop_view(view.convert('RGB'), sc, cxm, cym).convert('RGBA'))
        def scr(pos): return (W / 2 + (pos[0] - MAP_B.width / 2 - cxm) * sc, H / 2 + (pos[1] - MAP_B.height / 2 - cym) * sc)
        if 0 < p < 1:
            # car dot
            x, y = scr(road[n - 1])
            ImageDraw.Draw(c).ellipse([x - 8, y - 8, x + 8, y + 8], fill=RED, outline=WHITE, width=3)
        x, y = scr(p0); put_text(c, 'Тбилиси', F['tag'], x, y + 18)
        x, y = scr(p1); put_text(c, 'Гудаури ⛷️', F['tag'], x, y - 52, per_char=lambda i: (ease((tb - 1.4) / 0.3), 0, 1), esize=20)
        flash = 1 - ease(tb / 0.4)
        if flash > 0:
            c = Image.blend(c, Image.new('RGBA', (W, H), (255, 255, 255, 255)), flash * 0.9)
    c.alpha_composite(GRAD)
    # top caption + counter cards
    if t < 3.0:
        a = ease(t / 0.3) * (1 - ease((t - 2.75) / 0.25))
        put_text(c, 'ИЗ АЛМАТЫ', F['mid'], W / 2, 170, per_char=lambda i: (a, 0, 1))
        hrs = lerp(0, 3.5, ease_out((t - 0.4) / 1.6))
        num = f'{hrs:.1f}'.replace('.', ',')
        put_text(c, num, F['num'], W / 2, 980, per_char=lambda i: (a, 0, 1), fill=WHITE)
        put_text(c, 'часа прямым рейсом ✈️', F['sub'], W / 2, 1115, per_char=lambda i: (a, 0, 1), esize=28)
    else:
        tb = t - 3.6
        a = ease(tb / 0.3)
        put_text(c, 'ПО ВОЕННО-ГРУЗИНСКОЙ', F['mid'], W / 2, 150, per_char=letters_in(tb, 20, 0.0, step=0.02, rise=16))
        put_text(c, 'ДОРОГЕ', F['mid'], W / 2, 198, per_char=letters_in(tb, 6, 0.3, step=0.03, rise=16))
        hrs = int(round(lerp(0, 2, ease_out(tb / 1.2))))
        put_text(c, f'{hrs}', F['num'], W / 2, 980, per_char=lambda i: (a, 0, 1))
        put_text(c, 'часа в пути · ~120 км', F['sub'], W / 2, 1115, per_char=lambda i: (a, 0, 1))
    return c

def sc_stats(t):                       # 14 - 18 s
    sk, L = DAY
    c = render_scape(sk, L, t, push=0.4 + t * 0.15, pan=-0.4 + t * 0.2)
    snowfall(c, t + 14, 0.5)
    dark = Image.new('RGBA', (W, H), (6, 12, 30, 120))
    c.alpha_composite(dark)
    c.alpha_composite(GRAD)
    put_text(c, 'ЦИФРЫ', F['big'], W / 2, 150, per_char=letters_in(t, 5, 0.0, rise=30))
    items = [
        (0.5, '3 000+', 'метров над уровнем моря'),
        (1.5, 'ДЕК–АПР', 'сезон катания'),
        (2.5, 'ВСЕ УРОВНИ', 'трассы для новичков и профи'),
    ]
    for k, (st, big, small) in enumerate(items):
        p = ease_back((t - st) / 0.45)
        if p <= 0: continue
        y = 330 + k * 250
        x_off = (1 - p) * (W if k % 2 == 0 else -W)
        a = clamp(p)
        pill(c, 60 + x_off, y, W - 120, 200, (10, 14, 30, 190), (255, 80, 80, 200), r=28, alpha=a)
        d = ImageDraw.Draw(c)
        d.rectangle([60 + x_off, y + 28, 66 + x_off, y + 172], fill=RED)
        if big == '3 000+':
            v = int(lerp(0, 3000, ease_out((t - st) / 0.9)))
            big = f'{v:,}'.replace(',', ' ') + '+'
        put_text(c, big, F['big'], 100 + x_off, y + 50, anchor='l', shadow=False)
        put_text(c, small, F['small'], 100 + x_off, y + 128, anchor='l', shadow=False, fill=(200, 210, 235))
    return c

CARDS = [
    ('⛷️', 'КАТАНИЕ', 'лыжи и сноуборд', ((40, 90, 190), (120, 190, 250))),
    ('🪂', 'ПОЛЁТЫ', 'параглайдинг над горами', ((200, 90, 60), (255, 190, 120))),
    ('🍷', 'КУХНЯ', 'хинкали, хачапури, вино', ((110, 20, 50), (220, 70, 90))),
    ('🎆', 'НОВЫЙ ГОД', 'салют в горах', ((20, 20, 60), (90, 60, 160))),
]
def card_img(i, w=430, h=600):
    emo, title, sub, (c1, c2) = CARDS[i]
    yy = np.linspace(0, 1, h)[:, None, None]
    g = np.array(c1, np.float32) * (1 - yy) + np.array(c2, np.float32) * yy
    g = np.repeat(g, w, 1)
    img = Image.fromarray(g.astype(np.uint8)).convert('RGBA')
    # little mountains at the bottom of each card
    m = mountain_layer(w, h, h - 40, 220, 20 + i, tuple(int(v * 0.4) for v in c1), (255, 255, 255), tuple(int(v * 0.8) for v in c2), 0.0, (0, 0, 0), 0.5)
    img.alpha_composite(m)
    e = emoji_img(emo, 150)
    glow = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([w / 2 - 130, 90, w / 2 + 130, 350], fill=(255, 255, 255, 70))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(30)))
    img.alpha_composite(e, (int(w / 2 - e.width / 2), 145))
    d = ImageDraw.Draw(img)
    t1 = text_layer(title, F['card'])
    img.alpha_composite(t1, (int(w / 2 - t1.width / 2), 345))
    t2 = text_layer(sub, F['small'])
    img.alpha_composite(t2, (int(w / 2 - t2.width / 2), 400))
    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=34, fill=255)
    img.putalpha(mask)
    border = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle([1, 1, w - 2, h - 2], radius=34, outline=(255, 255, 255, 160), width=3)
    img.alpha_composite(border)
    return img
CARD_IMGS = [card_img(i) for i in range(len(CARDS))]

def sc_cards(t):                       # 18 - 22 s
    sk, L = NIGHT
    c = render_scape(sk, L, t, push=0.6, pan=0.3 - t * 0.2)
    c = c.filter(ImageFilter.GaussianBlur(6))
    c.alpha_composite(Image.new('RGBA', (W, H), (8, 10, 30, 110)))
    snowfall(c, t + 18, 0.5)
    put_text(c, 'ЧТО ЖДЁТ', F['big'], W / 2, 150, per_char=letters_in(t, 8, 0.0, rise=30))
    # carousel: focus index moves every beat-pair (1 s)
    pos = 0
    for k in range(4):
        pos += ease_out((t - 0.2 - k * 1.0) / 0.45) if k > 0 else 0
    intro = ease_back(t / 0.5)
    for i, img in enumerate(CARD_IMGS):
        rel = i - pos
        sc = 1.0 - min(abs(rel), 1.5) * 0.22
        x = W / 2 + rel * 360
        y = 700 + abs(rel) * 30 + (1 - intro) * 800
        rot = -rel * 6
        im = img.resize((int(img.width * sc), int(img.height * sc)), Image.BILINEAR).rotate(rot, Image.BILINEAR, expand=True)
        if abs(rel) > 0.5:
            im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * 0.6)))
        order = abs(rel)
        im._order = order
        img_x, img_y = int(x - im.width / 2), int(y - im.height / 2)
        c.paste(im, (img_x, img_y), im) if order > 0.5 else None
    # draw focused card last
    for i, img in enumerate(CARD_IMGS):
        rel = i - pos
        if abs(rel) <= 0.5:
            sc = 1.0 - abs(rel) * 0.22
            x = W / 2 + rel * 360; y = 700 + abs(rel) * 30 + (1 - intro) * 800
            im = img.resize((int(img.width * sc), int(img.height * sc)), Image.BILINEAR).rotate(-rel * 6, Image.BILINEAR, expand=True)
            c.paste(im, (int(x - im.width / 2), int(y - im.height / 2)), im)
    # dots
    d = ImageDraw.Draw(c)
    for i in range(4):
        act = 1 - min(1, abs(i - pos))
        r = 6 + 4 * act
        x = W / 2 + (i - 1.5) * 30
        d.ellipse([x - r, 1050 - r, x + r, 1050 + r], fill=mix((120, 120, 150), RED, act))
    return c

FIREWORKS = [(0.3, 200, 330, (255, 80, 80)), (0.9, 520, 260, (255, 210, 120)), (1.6, 340, 200, (140, 200, 255)),
             (2.2, 160, 240, (255, 140, 220)), (2.8, 560, 330, (255, 80, 80)), (3.3, 360, 280, (255, 230, 160))]
FW_R = np.random.default_rng(9).random((len(FIREWORKS), 70, 2))
def fireworks(c, t):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k, (st, x0, y0, col) in enumerate(FIREWORKS):
        u = t - st
        if u < -0.35 or u > 1.6: continue
        if u < 0:   # rising trail
            p = 1 + u / 0.35
            y = lerp(H, y0, ease_out(p))
            d.ellipse([x0 - 3, y - 3, x0 + 3, y + 3], fill=(255, 240, 200, 255))
            continue
        for a_, sp in FW_R[k]:
            ang = a_ * math.tau; v = 120 + 140 * sp
            r = v * (1 - math.exp(-u * 3)) / 1.0
            x = x0 + math.cos(ang) * r; y = y0 + math.sin(ang) * r + 40 * u * u
            al = int(255 * clamp(1 - u / 1.6))
            s = 3 * (1 - u / 2)
            d.ellipse([x - s, y - s, x + s, y + s], fill=col + (al,))
    glow = lay.filter(ImageFilter.GaussianBlur(6))
    c.alpha_composite(glow); c.alpha_composite(glow); c.alpha_composite(lay)

def sc_cta(t):                         # 22 - 26 s
    sk, L = NIGHT
    c = render_scape(sk, L, t, push=1.0 - t * 0.12, pan=-0.2, rise=0.0)
    fireworks(c, t)
    snowfall(c, t + 22, 0.7)
    c.alpha_composite(GRAD)
    put_text(c, 'ВСТРЕТЬ', F['big'], W / 2, 300, per_char=letters_in(t, 7, 0.1, rise=30))
    put_text(c, 'НОВЫЙ ГОД', F['big'], W / 2, 372, per_char=letters_in(t, 9, 0.35, rise=30), fill=RED)
    put_text(c, 'В ГУДАУРИ 🏔️', F['big'], W / 2, 444, per_char=letters_in(t, 10, 0.6, rise=30), esize=54)
    a = ease((t - 1.2) / 0.4)
    if a > 0:
        pulse = 1 + 0.04 * math.sin((t - 1.2) * math.tau / BEAT * 0.5)
        bw, bh = 470 * pulse, 92 * pulse
        y = 900
        glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(glow).rounded_rectangle([W / 2 - bw / 2, y - bh / 2, W / 2 + bw / 2, y + bh / 2], radius=bh / 2, fill=RED + (int(150 * a),))
        c.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
        pill(c, W / 2 - bw / 2, y - bh / 2, bw, bh, RED + (255,), alpha=a)
        put_text(c, 'ЗАБРОНИРОВАТЬ', F['mid'], W / 2, y - 28, per_char=lambda i: (a, 0, 1), shadow=False)
        put_text(c, 'пиши «ГОРЫ» в директ 💬', F['sub'], W / 2, 985, per_char=lambda i: (a, 0, 1), esize=28)
        put_text(c, 'eltour.kz', F['mid'], W / 2, 1060, per_char=lambda i: (ease((t - 1.6) / 0.4), 0, 1), fill=GOLD)
    fade = ease((t - 3.6) / 0.4)
    if fade > 0:
        c = Image.blend(c, Image.new('RGBA', (W, H), (0, 0, 0, 255)), fade)
    return c

SCENES = [(0.0, 4.0, sc_intro), (4.0, 8.0, sc_gudauri), (8.0, 14.0, sc_map),
          (14.0, 18.0, sc_stats), (18.0, 22.0, sc_cards), (22.0, 26.0, sc_cta)]
HITS = [4.0, 6.0, 8.0, 11.6, 14.0, 14.5, 15.5, 16.5, 18.0, 19.2, 20.2, 21.2, 22.0]

def frame(fi):
    t = fi / FPS
    for st, en, fn in SCENES:
        if st <= t < en:
            c = fn(t - st); break
    # punch on cuts: zoom-in settle, flash, shake
    for h in HITS:
        u = t - h
        if 0 <= u < 0.35:
            k = 1 - ease_out(u / 0.35)
            if h in (4.0, 8.0, 14.0, 18.0, 22.0):
                s = 1 + 0.12 * k
                c = c.resize((int(W * s), int(H * s)), Image.BILINEAR).crop(
                    (int((W * s - W) / 2), int((H * s - H) / 2), int((W * s - W) / 2) + W, int((H * s - H) / 2) + H))
                c = Image.blend(c, Image.new('RGBA', (W, H), (255, 255, 255, 255)), 0.4 * k)
            sx = int(math.sin(u * 90) * 10 * k); sy = int(math.cos(u * 77) * 8 * k)
            c = c.transform((W, H), Image.AFFINE, (1, 0, sx, 0, 1, sy), Image.BILINEAR)
    # whip blur into cuts (last 0.12 s of a scene)
    for st, en, fn in SCENES[:-1]:
        u = en - t
        if 0 < u < 0.12:
            k = 1 - u / 0.12
            arr = np.asarray(c.convert('RGB'), np.float32)
            acc = np.zeros_like(arr)
            n = 8
            for j in range(n):
                acc += np.roll(arr, int(j * 6 * k), axis=1 if fn not in (sc_map,) else 0)
            c = Image.fromarray((acc / n).astype(np.uint8)).convert('RGBA')
    c.alpha_composite(VIG)
    return c.convert('RGB')

if __name__ == '__main__':
    only = [int(a) for a in sys.argv[2:]]
    for fi in (only or range(NFR)):
        frame(fi).save(os.path.join(OUT, f'{fi:04d}.png'))
        if fi % 60 == 0: print(fi, flush=True)
