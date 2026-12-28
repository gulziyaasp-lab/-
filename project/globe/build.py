"""Анимация путешествий за год на 3D-глобусе (1080x1920, 30 fps).
Интро: видео + «в начале года делаю большие ставки на 2026 г», затем глобус «не прогадала ✈️»:
самолётик/машина/поезд/паром идут по маршрутам, камера следит, у городов подписи с флагами.

python3 build.py            — рендер в out/globe.mp4
python3 build.py --sheet    — контакт-лист кадров для проверки
"""
import math, os, subprocess, sys
import cv2, numpy as np
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
VFOV = math.radians(34)
FOC = (H / 2) / math.tan(VFOV / 2)
TANX = (W / 2) / FOC
BG = np.array([30, 31, 34], np.float32)
EARTH_KM = 6371.0

INTRO_CLIP = "/root/.claude/uploads/570c7e53-75bc-5277-a635-0b2b2ecd1b90/41086794-c24b7276-6182-481c-b32a-f954df568b6b.mov"
INTRO_T = 3.45
MUSIC = f"{D}/src/ref_audio.wav"  # звук из видео-примера

FONT = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
FONT_B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

# ---------- данные ----------
C = {  # город: (широта, долгота, флаг)
    "Астана": (51.169, 71.449, "🇰🇿"), "Кокшетау": (53.283, 69.383, "🇰🇿"), "Тайынша": (53.848, 69.764, "🇰🇿"),
    "Боровое": (53.083, 70.300, "🇰🇿"), "Стамбул": (41.008, 28.978, "🇹🇷"), "Болонья": (44.494, 11.343, "🇮🇹"),
    "Комо": (45.808, 9.085, "🇮🇹"), "Венеция": (45.441, 12.316, "🇮🇹"), "Бурано": (45.485, 12.417, "🇮🇹"),
    "Флоренция": (43.769, 11.256, "🇮🇹"), "Париж": (48.857, 2.352, "🇫🇷"), "Брюссель": (50.850, 4.352, "🇧🇪"),
    "Амстердам": (52.370, 4.895, "🇳🇱"), "Милан": (45.464, 9.190, "🇮🇹"), "Ларнака": (34.917, 33.623, "🇨🇾"),
    "Айя-Напа": (34.988, 33.999, "🇨🇾"), "Лимасол": (34.707, 33.022, "🇨🇾"), "Даламан": (36.766, 28.802, "🇹🇷"),
    "Мармарис": (36.855, 28.274, "🇹🇷"), "Каш": (36.202, 29.637, "🇹🇷"), "Александрия": (31.200, 29.918, "🇪🇬"),
    "Шарм-эль-Шейх": (27.915, 34.330, "🇪🇬"), "Пекин": (39.904, 116.407, "🇨🇳"), "Шанхай": (31.230, 121.474, "🇨🇳"),
}
# поездки: список участков (откуда, куда, транспорт, [промежуточные точки])
TRIPS = [
    [("Астана", "Кокшетау", "car"), ("Кокшетау", "Тайынша", "car"), ("Тайынша", "Астана", "car", [(53.283, 69.383)])],
    [("Астана", "Боровое", "car"), ("Боровое", "Астана", "car")],
    [("Астана", "Стамбул", "plane"), ("Стамбул", "Болонья", "plane"), ("Болонья", "Комо", "train"),
     ("Комо", "Болонья", "train"), ("Болонья", "Венеция", "train"), ("Венеция", "Бурано", "ferry"),
     ("Бурано", "Флоренция", "train"), ("Флоренция", "Болонья", "train"), ("Болонья", "Париж", "plane"),
     ("Париж", "Брюссель", "car"), ("Брюссель", "Амстердам", "car"), ("Амстердам", "Париж", "car"),
     ("Париж", "Милан", "plane"), ("Милан", "Стамбул", "plane"), ("Стамбул", "Астана", "plane")],
    [("Астана", "Ларнака", "plane"), ("Ларнака", "Айя-Напа", "car"), ("Айя-Напа", "Лимасол", "car"),
     ("Лимасол", "Ларнака", "car"), ("Ларнака", "Астана", "plane")],
    [("Астана", "Боровое", "car"), ("Боровое", "Астана", "car")],
    [("Астана", "Стамбул", "plane"), ("Стамбул", "Даламан", "plane"), ("Даламан", "Мармарис", "car"),
     ("Мармарис", "Каш", "ship", [(36.62, 28.15), (36.42, 28.75), (36.12, 29.25)]),
     ("Каш", "Александрия", "ship"),
     ("Александрия", "Стамбул", "ship", [(34.6, 27.6), (37.6, 26.0), (39.6, 26.05), (40.25, 26.55), (40.75, 27.9)]),
     ("Стамбул", "Астана", "plane")],
    [("Астана", "Шарм-эль-Шейх", "plane"), ("Шарм-эль-Шейх", "Астана", "plane")],
    [("Астана", "Пекин", "plane"), ("Пекин", "Шанхай", "plane"), ("Шанхай", "Астана", "plane")],
]

# ---------- геометрия ----------
def vec(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    return np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])

def latlon(v):
    v = v / np.linalg.norm(v)
    return math.degrees(math.asin(np.clip(v[2], -1, 1))), math.degrees(math.atan2(v[1], v[0]))

def slerp(a, b, t):
    om = math.acos(np.clip(a @ b, -1, 1))
    if om < 1e-9: return a
    return (math.sin((1 - t) * om) * a + math.sin(t * om) * b) / math.sin(om)

def polyline(points, n_per_rad=900):
    """Точки маршрута по большим кругам между узлами + накопленная длина (рад)."""
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        om = math.acos(np.clip(a @ b, -1, 1)); n = max(4, int(om * n_per_rad))
        out += [slerp(a, b, k / n) for k in range(1, n + 1)]
    out = np.array(out)
    seg = np.arccos(np.clip((out[:-1] * out[1:]).sum(1), -1, 1))
    return out, np.concatenate([[0], np.cumsum(seg)])

def ease(t): return t * t * (3 - 2 * t)

def cam_basis(center):
    n = center / np.linalg.norm(center)
    lat, lon = latlon(n); la, lo = math.radians(lat), math.radians(lon)
    e = np.array([-math.sin(lo), math.cos(lo), 0.0])
    u = np.array([-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)])
    return n, e, u

def project(pts, n, e, u, h):
    """Экранные координаты точек на сфере и флаг видимости."""
    P = (1 + h) * n
    v = pts - P
    z = v @ (-n)
    x = W / 2 + (v @ e) / z * FOC
    y = H / 2 - (v @ u) / z * FOC
    vis = (pts @ n) * (1 + h) > 1.0005
    return np.stack([x, y], 1), vis

# ---------- таймлайн ----------
def leg_time(km): return 0.5 + 0.30 * math.log(1 + km / 250)

def h_for(width_rad): return float(np.clip(width_rad / (2 * TANX), 0.32, 7.0))

GLOBE_H = 7.0
def build_timeline():
    legs, t = [], INTRO_T
    cam_keys = []  # (время, центр-вектор, h) — цели камеры
    astana = vec(*C["Астана"][:2])
    cam_keys.append((t, astana, GLOBE_H)); t += 0.9
    for ti, trip in enumerate(TRIPS):
        if ti > 0:  # между поездками — короткий отлёт к глобусу
            cam_keys.append((t + 0.15, astana, 3.2)); t += 0.55
        for leg in trip:
            a, b, mode = leg[:3]; via = leg[3] if len(leg) > 3 else []
            pts = [vec(*C[a][:2])] + [vec(*p) for p in via] + [vec(*C[b][:2])]
            path, cum = polyline(pts)
            km = cum[-1] * EARTH_KM
            dur = leg_time(km)
            span = math.acos(np.clip(pts[0] @ pts[-1], -1, 1))
            h = h_for(max(span * 1.6, 1300 / EARTH_KM))
            legs.append(dict(a=a, b=b, mode=mode, path=path, cum=cum, t0=t, t1=t + dur, km=km, h=h))
            for k in range(5):
                f = k / 4; tt = t + dur * f
                cam_keys.append((tt, path[int(f * (len(path) - 1))], h))
            t += dur + 0.12
    end_t0 = t + 0.3
    cam_keys.append((end_t0, vec(44, 52), GLOBE_H))
    total = end_t0 + 4.5
    cam_keys.append((total, vec(44, 66), GLOBE_H))
    return legs, cam_keys, total, end_t0

def camera_track(cam_keys, total):
    n = int(total * FPS) + 1
    ts = np.arange(n) / FPS
    kt = np.array([k[0] for k in cam_keys])
    kc = np.array([k[1] for k in cam_keys]); kh = np.log(np.array([k[2] for k in cam_keys]))
    cen = np.stack([np.interp(ts, kt, kc[:, i]) for i in range(3)], 1)
    lh = np.interp(ts, kt, kh)
    s = 0.38 * FPS
    cen = np.stack([cv2.GaussianBlur(cen[:, i:i + 1], (1, 0), sigmaX=1, sigmaY=s, borderType=cv2.BORDER_REPLICATE)[:, 0] for i in range(3)], 1)
    lh = cv2.GaussianBlur(lh[:, None], (1, 0), sigmaX=1, sigmaY=0.5 * FPS, borderType=cv2.BORDER_REPLICATE)[:, 0]
    cen /= np.linalg.norm(cen, axis=1, keepdims=True)
    return cen, np.exp(lh)

# ---------- рендер глобуса ----------
TEX = None
def load_tex():
    global TEX
    t = cv2.cvtColor(cv2.imread(f"{D}/src/earth.jpg"), cv2.COLOR_BGR2RGB)
    TEX = [t]
    while TEX[-1].shape[1] > 1200:
        TEX.append(cv2.pyrDown(TEX[-1]))

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
GX = (xx - W / 2 + 0.5) / FOC
GY = (H / 2 - yy - 0.5) / FOC

def globe(center, h):
    n, e, u = cam_basis(center)
    d = -n[:, None, None] + GX[None] * e[:, None, None] + GY[None] * u[:, None, None]
    d /= np.sqrt((d * d).sum(0))
    P = (1 + h) * n
    b = (P[:, None, None] * d).sum(0)
    c = (1 + h) ** 2 - 1
    disc = b * b - c
    hit = disc > 0
    t = -b - np.sqrt(np.maximum(disc, 0))
    q = P[:, None, None] + t * d
    lat = np.arcsin(np.clip(q[2], -1, 1)); lon = np.arctan2(q[1], q[0])
    # уровень мипмапа по размеру пикселя на земле
    gpx = h / FOC
    lvl = int(np.clip(math.floor(math.log2(max(gpx / (2 * math.pi / TEX[0].shape[1]), 1e-6))), 0, len(TEX) - 1))
    tex = TEX[lvl]; th, tw = tex.shape[:2]
    mx = ((lon + math.pi) / (2 * math.pi) * tw - 0.5).astype(np.float32)
    my = ((math.pi / 2 - lat) / math.pi * th - 0.5).astype(np.float32)
    col = cv2.remap(tex, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
    mu = np.clip(-(q * d).sum(0), 0, 1)
    shade = 0.55 + 0.45 * mu ** 0.6
    img = np.where(hit[..., None], col * shade[..., None], BG)
    # атмосфера у края диска
    dmin = np.sqrt(np.maximum((P @ P) - b * b, 0))
    rad_px = FOC / math.sqrt(max((1 + h) ** 2 - 1, 1e-6))  # масштаб: пикселей на единицу у края
    glow = np.exp(-np.maximum(dmin - 1, 0) * rad_px / 18) * (~hit) * (b < 0)
    rim = np.exp(-np.maximum(1 - dmin, 0) * rad_px / 10) * hit * 0.35
    atm = np.array([120, 170, 255], np.float32)
    a = np.clip(glow * 0.55 + rim, 0, 1)[..., None]
    img = img * (1 - a) + atm * a
    return np.clip(img, 0, 255).astype(np.uint8), (n, e, u)

# ---------- иконки и подписи ----------
_cache = {}
def emoji(ch, size):
    key = ("e", ch, size)
    if key not in _cache:
        f = ImageFont.truetype(EMOJI, 109)
        im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((80, 80), ch, font=f, embedded_color=True, anchor="mm")
        im = im.crop(im.getbbox()); r = size / max(im.size)
        _cache[key] = im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)
    return _cache[key]

def plane_icon(size):
    key = ("plane", size)
    if key not in _cache:
        S = size * 4; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        c = S / 2; u = S / 22
        poly = [(c + 10*u, c), (c + 8*u, c - 0.9*u), (c + 1.5*u, c - 1.1*u), (c - 3*u, c - 8.5*u), (c - 5*u, c - 8.5*u),
                (c - 2*u, c - 1.1*u), (c - 7*u, c - 1.1*u), (c - 9*u, c - 4*u), (c - 10*u, c - 4*u), (c - 9*u, c),
                (c - 10*u, c + 4*u), (c - 9*u, c + 4*u), (c - 7*u, c + 1.1*u), (c - 2*u, c + 1.1*u),
                (c - 5*u, c + 8.5*u), (c - 3*u, c + 8.5*u), (c + 1.5*u, c + 1.1*u), (c + 8*u, c + 0.9*u)]
        d.polygon(poly, fill=(255, 255, 255, 255))
        _cache[key] = im.resize((size, size), Image.LANCZOS)
    return _cache[key]

MODE_EMOJI = {"car": "🚗", "train": "🚆", "ferry": "⛴️", "ship": "🛳️"}

def label_img(name, flag):
    key = ("lbl", name)
    if key not in _cache:
        f = ImageFont.truetype(FONT, 34)
        fl = emoji(flag, 34)
        tw = int(ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(name, font=f))
        w, h = 20 + fl.width + 12 + tw + 20, 58
        im = Image.new("RGBA", (w + 16, h + 16), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((8, 11, 8 + w, 11 + h), 29, fill=(0, 0, 0, 90))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((8, 8, 8 + w, 8 + h), 29, fill=(255, 255, 255, 240))
        im.alpha_composite(fl, (8 + 20, 8 + (h - fl.height) // 2))
        d.text((8 + 20 + fl.width + 12, 8 + h // 2 + 1), name, font=f, fill=(28, 30, 36), anchor="lm")
        _cache[key] = im
    return _cache[key]

def text_layer(lines, size, y, emoji_tail=None):
    """Белый текст с мягкой тенью, по центру; emoji_tail — эмодзи после последней строки."""
    key = ("txt", tuple(lines), size, y, emoji_tail)
    if key in _cache: return _cache[key]
    f = ImageFont.truetype(FONT, size)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    items = []
    for i, l in enumerate(lines):
        tw = d.textlength(l, font=f); ew = 0
        em = None
        if emoji_tail and i == len(lines) - 1:
            em = emoji(emoji_tail, int(size * 1.05)); ew = em.width + 12
        x = (W - tw - ew) / 2; yy_ = y + i * int(size * 1.25)
        items.append((x, yy_, l, em, tw))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    for x, yy_, l, em, tw in items:
        ds.text((x + 2, yy_ + 3), l, font=f, fill=(0, 0, 0, 160))
    lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    for x, yy_, l, em, tw in items:
        d.text((x, yy_), l, font=f, fill=(255, 255, 255, 255))
        if em is not None:
            lay.alpha_composite(em, (int(x + tw + 12), int(yy_ + size * 0.62 - em.height / 2)))
    _cache[key] = lay
    return lay

# ---------- кадр ----------
LEGS = CAM_C = CAM_H = TOTAL = END_T0 = None
INTRO = None

def setup():
    global LEGS, CAM_C, CAM_H, TOTAL, END_T0
    LEGS, keys, TOTAL, END_T0 = build_timeline()
    CAM_C, CAM_H = camera_track(keys, TOTAL)

def stats():
    cities = {l["a"] for l in LEGS} | {l["b"] for l in LEGS}
    flags = {C[c][2] for c in cities}
    km = sum(l["km"] for l in LEGS)
    return len(flags), len(cities), km

def plural(n, one, few, many):
    n10, n100 = n % 10, n % 100
    if n10 == 1 and n100 != 11: return one
    if 2 <= n10 <= 4 and not 12 <= n100 <= 14: return few
    return many

def draw_routes(img, n, e, u, h, t):
    mask = np.zeros((H, W), np.uint8)
    pos = None
    for L in LEGS:
        if t < L["t0"]: break
        f = 1.0 if t >= L["t1"] else ease((t - L["t0"]) / (L["t1"] - L["t0"]))
        k = int(np.searchsorted(L["cum"], f * L["cum"][-1]))
        pts = L["path"][:max(k, 1) + 1]
        xy, vis = project(pts, n, e, u, h)
        # рисуем видимые куски
        run = []
        for p, v in zip(xy, vis):
            if v and -2000 < p[0] < 3000 and -2000 < p[1] < 4000: run.append(p)
            elif len(run) > 1:
                cv2.polylines(mask, [np.int32(np.array(run) * 4)], False, 255, 4, cv2.LINE_AA, shift=2); run = []
            else: run = []
        if len(run) > 1:
            cv2.polylines(mask, [np.int32(np.array(run) * 4)], False, 255, 4, cv2.LINE_AA, shift=2)
        if t < L["t1"]:
            pos = (L, f, k)
    a = (mask.astype(np.float32) / 255 * 0.9)[..., None]
    img = (img * (1 - a) + np.array([215, 232, 255], np.float32) * a).astype(np.uint8)
    return img, pos

def place_labels(lay, n, e, u, h, t, active):
    """Подписи городов: уже посещённые, с «поп»-появлением, без наложений."""
    seen = {}
    for L in LEGS:
        if t >= L["t0"]: seen.setdefault(L["a"], L["t0"])
        if t >= L["t1"] - 0.05: seen.setdefault(L["b"], L["t1"])
    order = sorted(seen, key=lambda c: (c not in active, -seen[c]))
    boxes = []
    d = ImageDraw.Draw(lay)
    for c in order:
        xy, vis = project(vec(*C[c][:2])[None], n, e, u, h)
        if not vis[0]: continue
        x, y = xy[0]
        if not (-100 < x < W + 100 and 150 < y < H - 120): continue
        lbl = label_img(c, C[c][2])
        age = t - seen[c]; s = min(1.0, 0.6 + age / 0.25 * 0.4) if age < 0.25 else 1.0
        lw, lh = int(lbl.width * s), int(lbl.height * s)
        bx, by = int(x + 10), int(y - lh + 6)
        if bx + lw > W - 10: bx = int(x - 10 - lw)
        box = (bx, by, bx + lw, by + lh)
        if any(not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3]) for b in boxes):
            continue
        boxes.append(box)
        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(255, 255, 255, 255), outline=(40, 110, 230, 255), width=3)
        im = lbl if s == 1.0 else lbl.resize((lw, lh), Image.LANCZOS)
        if age < 0.25: im = im.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * min(1, age / 0.2 + 0.2))))
        lay.alpha_composite(im, (bx, by))

def intro_frame(i):
    t = i / FPS
    fr = INTRO[min(i, len(INTRO) - 1)]
    lay = Image.fromarray(fr).convert("RGBA")
    lay.alpha_composite(text_layer(["в начале года делаю", "большие ставки на 2026 г"], 50, 520))
    return np.asarray(lay.convert("RGB"))

def frame(i):
    t = i / FPS
    if t < INTRO_T:
        return intro_frame(i)
    cen, h = CAM_C[i], CAM_H[i]
    img, (n, e, u) = globe(cen, h)
    img, pos = draw_routes(img, n, e, u, h, t)
    lay = Image.fromarray(img).convert("RGBA")
    active = set()
    if pos: active = {pos[0]["a"], pos[0]["b"]}
    place_labels(lay, n, e, u, h, t, active)
    if pos:
        L, f, k = pos
        p = L["path"][min(k, len(L["path"]) - 1)]; p2 = L["path"][min(k + 3, len(L["path"]) - 1)]
        if k + 3 >= len(L["path"]): p, p2 = L["path"][max(k - 3, 0)], L["path"][-1]
        xy, vis = project(np.stack([L["path"][min(k, len(L["path"]) - 1)], p, p2]), n, e, u, h)
        if vis[0]:
            x, y = xy[0]; ang = math.degrees(math.atan2(xy[2][1] - xy[1][1], xy[2][0] - xy[1][0]))
            if L["mode"] == "plane":
                ic = plane_icon(64).rotate(-ang, resample=Image.BICUBIC)
            else:
                ic = emoji(MODE_EMOJI[L["mode"]], 62)
            sh = Image.new("RGBA", (ic.width + 30, ic.height + 30), (0, 0, 0, 0))
            sh.paste((0, 0, 0, 120), (15, 20), ic.split()[3])
            lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)), (int(x - ic.width / 2 - 15), int(y - ic.height / 2 - 15)))
            lay.alpha_composite(ic, (int(x - ic.width / 2), int(y - ic.height / 2)))
    lay.alpha_composite(text_layer(["не прогадала"], 60, 290, "✈️"))
    if t > END_T0 + 0.4:
        a = min(1, (t - END_T0 - 0.4) / 0.5)
        nc, ncity, km = stats()
        txt = [f"{nc} {plural(nc, 'страна', 'страны', 'стран')} · {ncity} {plural(ncity, 'город', 'города', 'городов')}",
               f"{round(km / 1000):d} 000 км в пути"]
        tl = text_layer(txt, 56, 1500)
        if a < 1:
            tl = tl.copy(); tl.putalpha(tl.split()[3].point(lambda v: int(v * a)))
        lay.alpha_composite(tl)
    # мягкий переход из интро
    out = np.asarray(lay.convert("RGB"))
    if t < INTRO_T + 0.15:
        k = (t - INTRO_T) / 0.15
        out = (out * k + 255 * (1 - k)).astype(np.uint8)
    return out

def load_intro():
    global INTRO
    n = int(INTRO_T * FPS) + 2
    cmd = ["ffmpeg", "-v", "error", "-i", INTRO_CLIP, "-t", str(INTRO_T + 0.2), "-vf",
           f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},eq=saturation=1.08",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    INTRO = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)[:n]

def init_worker():
    pass

if __name__ == "__main__":
    load_tex(); setup(); load_intro()
    os.makedirs(f"{D}/out", exist_ok=True)
    nf = int(TOTAL * FPS)
    print(f"длительность {TOTAL:.1f} c, кадров {nf}, участков {len(LEGS)}; итог: {stats()}")
    if "--sheet" in sys.argv:
        idx = np.linspace(0, nf - 1, 24).astype(int)
        with Pool(4) as pool: fr = pool.map(frame, idx)
        th = [Image.fromarray(f).resize((270, 480)) for f in fr]
        sh = Image.new("RGB", (8 * 270, 3 * 480))
        for k, im in enumerate(th):
            ImageDraw.Draw(im).text((5, 5), f"{idx[k] / FPS:.1f}", fill=(255, 255, 0)); sh.paste(im, ((k % 8) * 270, (k // 8) * 480))
        sh.save(f"{D}/out/_sheet.jpg", quality=85); sys.exit()
    silent = f"{D}/out/_silent.mp4"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                           "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for k, f in enumerate(pool.imap(frame, range(nf), chunksize=4)):
            ff.stdin.write(f.tobytes())
            if k % 150 == 0: print(k, flush=True)
    ff.stdin.close(); ff.wait()
    dur = nf / FPS
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", MUSIC, "-filter_complex",
                    f"[1:a]atrim=0:{dur},afade=t=in:d=0.3,afade=t=out:st={dur - 0.8}:d=0.8,loudnorm=I=-14:TP=-1.5[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    f"{D}/out/globe.mp4"], check=True)
    os.remove(silent); print("ok")
