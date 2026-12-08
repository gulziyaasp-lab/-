#!/usr/bin/env python3
"""Ролик «Где остановиться на Фукуоке» для ELTOUR, 1080×1920.
Стоковые клипы (Mixkit) + своя анимированная карта острова + титры + логотип ELTOUR сверху + мужской голос + музыка."""
import json, math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
W, H, FPS, SR = 1080, 1920, 30, 48000
FD = "/usr/share/fonts/opentype/inter/"; F = lambda w, s: ImageFont.truetype(FD + f"Inter-{w}.otf", s)
def clamp(x): return min(max(x, 0.0), 1.0)
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eio(x): x = clamp(x); return x * x * (3 - 2 * x)
def bo(x): x = clamp(x); k = 1.7; return 1 + (k + 1) * (x - 1) ** 3 + k * (x - 1) ** 2

VO = os.environ.get("VO", "vo"); OUTN = os.environ.get("OUTN", "phuquoc_v1")
L = json.load(open(f"{VO}/lines.json"))
GAP = 0.28; t = 0.35
for l in L: l["t0"] = t; l["t1"] = t + l["dur"]; t = l["t1"] + GAP
L[-1]["t1"] += 0.0; DUR = L[-1]["t1"] + 2.2

# визуальные сегменты: (номер реплики, список (источник, начало, cx))
MAP = "MAP"
PLAN = [
    (0, [("2888", 0.0, 0.5), ("51500", 3.0, 0.5)]),
    (1, [(MAP, "north", None)]),
    (2, [("45181", 1.0, 0.45), ("11360", 6.0, 0.42), ("3667", 4.0, 0.36), ("45376", 9.0, 0.35)]),
    (3, [(MAP, "center", None)]),
    (4, [("49555", 2.0, 0.5), ("9902", 20.0, 0.5)]),
    (5, [("2597", 2.0, 0.5), ("u2", 0.0, 0.5)]),
    (6, [(MAP, "south", None)]),
    (7, [("44395", 9.0, 0.5), ("4167", 1.0, 0.45)]),
    (8, [("11081", 3.0, 0.5), ("30424", 1.0, 0.5)]),
    (9, [("u1", 0.0, 0.5), ("u3", 1.9, 0.5)]),
    (10, [("44499", 1.5, 0.62)]),
]
SEGS = []  # (t0, t1, src, a, b)
for k, (li, shots) in enumerate(PLAN):
    a = L[li]["t0"] - 0.12 if k else 0.0
    b = L[PLAN[k + 1][0]]["t0"] - 0.12 if k + 1 < len(PLAN) else DUR
    n = len(shots)
    for j, s in enumerate(shots): SEGS.append((a + (b - a) * j / n, a + (b - a) * (j + 1) / n, *s))

# ---------- карта ----------
MS = 2; OX, OY = 360, 640  # база карты с полями вокруг острова (координаты контура заданы в 720×1280)
POLY = [((x + OX) * MS, (y + OY) * MS) for x, y in json.load(open("island.json"))]
PINS = {"north": (215, 575), "center": (350, 790), "south": (468, 1205)}
NAMES = {"north": "СЕВЕР", "center": "ЦЕНТР", "south": "ЮГ"}
def build_map():
    BW, BH = 1440 * MS, 2560 * MS
    yy = np.linspace(0, 1, BH)[:, None, None]
    sea = (np.array([10, 38, 86]) * (1 - yy) + np.array([16, 62, 120]) * yy) * np.ones((1, BW, 1))
    img = Image.fromarray(sea.astype(np.uint8))
    m = Image.new("L", (BW, BH), 0); ImageDraw.Draw(m).polygon(POLY, fill=255)
    halo = m.filter(ImageFilter.MaxFilter(27)).filter(ImageFilter.GaussianBlur(28))
    img.paste(Image.new("RGB", (BW, BH), (40, 150, 170)), (0, 0), halo.point(lambda v: int(v * 0.75)))
    rng = np.random.default_rng(3)
    land = np.zeros((BH, BW, 3)); g = np.linspace(0, 1, BH)[:, None]
    land[:] = (np.array([46, 100, 58]) * (1 - g) + np.array([58, 112, 60]) * g)[:, None, :] if False else 0
    base = Image.new("RGB", (BW, BH), (48, 104, 60))
    blobs = Image.new("L", (BW, BH), 0); d = ImageDraw.Draw(blobs)
    for _ in range(140):
        x, y, r = (rng.uniform(100, 640) + OX) * MS, (rng.uniform(280, 1260) + OY) * MS, rng.uniform(25, 110)
        d.ellipse((x - r, y - r, x + r, y + r), fill=int(rng.uniform(60, 160)))
    d.ellipse(((350 + OX) * MS, (300 + OY) * MS, (600 + OX) * MS, (730 + OY) * MS), fill=200)  # нацпарк — темнее
    blobs = blobs.filter(ImageFilter.GaussianBlur(40))
    base.paste(Image.new("RGB", (BW, BH), (24, 70, 40)), (0, 0), blobs)
    coast = m.filter(ImageFilter.MinFilter(21)); edge = Image.eval(Image.composite(Image.new("L", m.size, 0), m, coast), lambda v: v)
    base.paste(Image.new("RGB", (BW, BH), (196, 178, 120)), (0, 0), edge.filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.55)))
    img.paste(base, (0, 0), m.filter(ImageFilter.GaussianBlur(2)))
    # дорога и подписи-точки городов
    d = ImageDraw.Draw(img)
    road = [((p[0] + OX) * MS, (p[1] + OY) * MS) for p in [(470, 1235), (470, 1120), (430, 1000), (380, 880), (350, 790), (330, 700), (300, 620), (230, 575), (300, 470), (420, 400), (520, 360)]]
    d.line(road, fill=(222, 182, 92), width=7, joint="curve")
    # пунктир по берегу
    pts = POLY + [POLY[0]]; acc = 0; dash = 18
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0); n = max(1, int(seg / 6))
        for i in range(n):
            px, py = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            col = (230, 45, 55) if int(acc / dash) % 2 == 0 else (255, 255, 255)
            d.ellipse((px - 4, py - 4, px + 4, py + 4), fill=col); acc += seg / n
    return img
MAPIMG = None
PIN = None
def make_pin(s=1.0):
    S = 4; w, h = int(120 * s), int(165 * s)
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = w * S / 2
    d.ellipse((0, 0, w * S, w * S), fill=(226, 35, 45, 255))
    d.polygon([(r * 0.28, r * 1.62), (r * 1.72, r * 1.62), (r, h * S)], fill=(226, 35, 45, 255))
    d.ellipse((r * 0.55, r * 0.55, r * 1.45, r * 1.45), fill=(255, 255, 255, 255))
    return im.resize((w, h), Image.LANCZOS)
def map_frame(which, lt, dur):
    """полный остров → наезд к району, булавка падает, круг пульсирует"""
    px, py = PINS[which]
    full = (360, 770, 1.18)                    # центр (в 720-координатах) и масштаб от вида целиком
    tgt = (px, py + 40, 1.75)
    k = eio((lt - 0.25) / 1.3)
    cx = full[0] + (tgt[0] - full[0]) * k; cy = full[1] + (tgt[1] - full[1]) * k; z = full[2] + (tgt[2] - full[2]) * k
    z *= 1 + 0.02 * lt
    # окно в базовой карте: вид целиком = 720×1280 базовых единиц × MS
    vw, vh = 720 * MS / z, 1280 * MS / z
    x0, y0 = (cx + OX) * MS - vw / 2, (cy + OY) * MS - vh / 2
    fr = MAPIMG.transform((W, H), Image.EXTENT, (x0, y0, x0 + vw, y0 + vh), Image.BILINEAR).convert("RGBA")
    sx, sy = ((px + OX) * MS - x0) * W / vw, ((py + OY) * MS - y0) * H / vh
    d = ImageDraw.Draw(fr, "RGBA")
    kp = (lt - 0.9) / 0.45
    if kp > 0:
        for ph in (0.0, 0.5):  # пульсирующий круг
            q = ((lt - 1.1 + ph) % 1.2) / 1.2
            if lt > 1.1:
                rx, ry = 40 + 70 * q, 14 + 24 * q
                d.ellipse((sx - rx, sy - ry, sx + rx, sy + ry), outline=(255, 70, 80, int(220 * (1 - q))), width=5)
        d.ellipse((sx - 34, sy - 11, sx + 34, sy + 11), fill=(0, 0, 0, 90))
        drop = (1 - bo(kp)) * 260
        fr.alpha_composite(PIN, (int(sx - PIN.width / 2), int(sy - PIN.height - drop)))
        # подпись района
        kt = eo((lt - 1.25) / 0.4)
        if kt > 0:
            lab = text_img(NAMES[which], F("ExtraBold", 54), track=6)
            a = lab.getchannel("A").point(lambda v: int(v * kt)); lab.putalpha(a)
            fr.alpha_composite(lab, (int(sx - lab.width / 2), int(sy + 30 + 20 * (1 - kt))))
    return fr

# ---------- текст ----------
def text_img(txt, font, fill=(255, 255, 255), track=0.0, shadow=0.55):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    ws = [d.textlength(c, font=font) for c in txt]; tw = int(sum(ws) + track * (len(txt) - 1)) + 80
    a, b = font.getmetrics(); hh = a + b + 60
    m = Image.new("L", (tw, hh), 0); dm = ImageDraw.Draw(m); x = 40
    for c, w in zip(txt, ws): dm.text((x, 30), c, font=font, fill=255); x += w + track
    im = Image.new("RGBA", (tw, hh), (0, 0, 0, 0))
    im.paste(Image.new("RGBA", (tw, hh), (0, 0, 0, 255)), (0, 0), m.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * shadow)))
    im.paste(Image.new("RGBA", (tw, hh), fill + (255,)), (0, 0), m)
    return im
def wrap(txt, font, maxw):
    d = ImageDraw.Draw(Image.new("L", (1, 1))); out, line = [], ""
    for w in txt.split(" "):
        tt = (line + " " + w).strip()
        if d.textlength(tt, font=font) > maxw and line: out.append(line); line = w
        else: line = tt
    out.append(line)
    # ровнее: если последняя строка из одного короткого слова — перенесём слово с предыдущей
    if len(out) > 1 and len(out[-1].split()) == 1 and len(out[-2].split()) > 2:
        p = out[-2].split(); out[-2] = " ".join(p[:-1]); out[-1] = p[-1] + " " + out[-1]
    return out
CAP_CACHE = {}
def caption(txt):
    if txt in CAP_CACHE: return CAP_CACHE[txt]
    f = F("SemiBold", 52); lines = wrap(txt, f, 860); lh = 64
    w = 1000; hh = lh * len(lines) + 80
    m = Image.new("L", (w, hh), 0); dm = ImageDraw.Draw(m)
    for i, l in enumerate(lines): dm.text((w / 2, 40 + i * lh), l, font=f, fill=255, anchor="ma")
    im = Image.new("RGBA", (w, hh), (0, 0, 0, 0))
    im.paste(Image.new("RGBA", (w, hh), (0, 0, 0, 255)), (0, 0), m.filter(ImageFilter.GaussianBlur(12)).point(lambda v: min(255, int(v * 0.85))))
    im.paste(Image.new("RGBA", (w, hh), (0, 0, 0, 255)), (0, 0), m.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.45)))
    im.paste(Image.new("RGBA", (w, hh), (255, 255, 255, 255)), (0, 0), m)
    CAP_CACHE[txt] = im; return im
LOGO = Image.open("../cartoon/logo/eltour_white.png"); LOGO = LOGO.resize((330, int(LOGO.height * 330 / LOGO.width)), Image.LANCZOS)
_lm = LOGO.getchannel("A"); LOGO_SH = Image.new("RGBA", LOGO.size, (0, 0, 0, 0)); LOGO_SH.putalpha(_lm.filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.5)))
BIGLOGO = Image.open("../cartoon/logo/eltour_white.png"); BIGLOGO = BIGLOGO.resize((760, int(BIGLOGO.height * 760 / BIGLOGO.width)), Image.LANCZOS)
TOPSHADE = None
def topshade():
    a = np.zeros((H, 1), np.float32); y = np.arange(H)
    a[:, 0] = np.clip(1 - y / 820, 0, 1) ** 1.6 * 0.62
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im.putalpha(Image.fromarray((np.repeat(a, W, 1) * 255).astype(np.uint8))); return im

# ---------- клипы ----------
def SRC(src): return f"src/{src}.mov" if src.startswith("u") else f"src/{src}.mp4"
class Clip:
    def __init__(self, src, start, cx, dur):
        self.n = int(round(dur * FPS)) + 2
        info = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", SRC(src)], capture_output=True, text=True).stdout.split("\n")[0].split(",")
        iw, ih = int(info[0]), int(info[1]); self.zw, self.zh = int(W * 1.08), int(H * 1.08)
        if iw > ih: cw = ih * 9 / 16; crop = f"crop={int(cw)}:{ih}:{int((iw - cw) * cx)}:0,"
        else: crop = ""
        vf = f"{crop}scale={self.zw}:{self.zh}:flags=lanczos,unsharp=5:5:0.6,fps={FPS}"
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(start), "-i", SRC(src), "-t", str(dur + 0.5), "-vf", vf,
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last = None; self.i = 0
    def frame(self, k):
        raw = self.p.stdout.read(self.zw * self.zh * 3)
        if len(raw) == self.zw * self.zh * 3: self.last = np.frombuffer(raw, np.uint8).reshape(self.zh, self.zw, 3)
        a = self.last; z = 1.0 + 0.08 * (1 - k)    # плавный наезд 1.08 → 1.0 по ширине окна
        cw, ch = int(W * 1.08 / z), int(H * 1.08 / z); x0, y0 = (self.zw - cw) // 2, (self.zh - ch) // 2
        sub = a[y0:y0 + ch, x0:x0 + cw]
        im = Image.fromarray(sub)
        return im if (cw, ch) == (W, H) else im.resize((W, H), Image.BILINEAR)
    def close(self):
        self.p.stdout.close(); self.p.kill()

# ---------- звук ----------
def load(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()
def audio():
    n = int(DUR * SR) + SR
    voice = np.zeros(n, np.float32)
    for l in L:
        a = load(l["wav"]); i = int(l["t0"] * SR); voice[i:i + len(a)] += a[:n - i]
    mus = load("src/music.mp3")
    mus = np.concatenate([mus, mus])[:n]
    # дакинг: тише под голосом
    env = np.convolve((np.abs(voice) > 0.02).astype(np.float32), np.ones(int(0.25 * SR)) / (0.25 * SR), "same")
    env = np.clip(env * 3, 0, 1); gain = 0.42 - 0.25 * env
    fade = np.ones(n); fo = int(1.8 * SR); end = int(DUR * SR); fade[end - fo:end] = np.linspace(1, 0, fo); fade[end:] = 0
    fi = int(0.4 * SR); fade[:fi] *= np.linspace(0, 1, fi)
    vn = voice / (np.abs(voice).max() + 1e-9) * 0.9
    mn = mus / (np.abs(mus).max() + 1e-9)
    # «вжух» на картах
    rng = np.random.default_rng(2); wh = np.zeros(n, np.float32)
    for t0, t1, src, *_ in SEGS:
        if src == MAP:
            d = 0.6; x = np.arange(int(d * SR)) / SR; s = np.cumsum(rng.standard_normal(len(x))); s -= np.convolve(s, np.ones(150) / 150, "same")
            s = s / np.abs(s).max() * np.sin(np.pi * x / d) ** 2; i = int(max(0, t0 - 0.1) * SR); wh[i:i + len(s)] += s * 0.18
            # «тук» булавки
            x = np.arange(int(0.25 * SR)) / SR; s = np.sin(2 * np.pi * (140 + 260 * np.exp(-x * 30)) * x) * np.exp(-x * 20); i = int((t0 + 1.32) * SR); wh[i:i + len(s)] += s * 0.35
    mix = vn + mn * gain * fade + wh
    mix = mix[:int((DUR + 0.05) * SR)]
    mix.astype(np.float32).tofile(f"out/mix_{OUTN}.f32")

# ---------- рендер ----------
def main():
    global MAPIMG, PIN, TOPSHADE
    os.makedirs("out", exist_ok=True)
    MAPIMG = build_map(); PIN = make_pin(); TOPSHADE = topshade()
    MAPIMG.resize((540, 960)).save("/tmp/claude-0/s/581473754555/scratchpad/pq_map.jpg")
    audio()
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", f"out/mix_{OUTN}.f32",
                            "-af", "loudnorm=I=-14:TP=-1.5", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", f"out/{OUTN}.mp4"], stdin=subprocess.PIPE)
    N = int(DUR * FPS); cur = None; cur_i = -1
    for fi in range(N):
        t = fi / FPS
        si = next(i for i, s in enumerate(SEGS) if s[0] <= t < s[1]) if t < SEGS[-1][1] else len(SEGS) - 1
        t0, t1, src, a, b = SEGS[si]
        if si != cur_i:
            if cur: cur.close()
            cur = None if src == MAP else Clip(src, a, b, t1 - t0); cur_i = si
        lt = t - t0
        fr = map_frame(a, lt, t1 - t0) if src == MAP else cur.frame(lt / (t1 - t0)).convert("RGBA")
        fr.alpha_composite(TOPSHADE)
        # финал: большой логотип по центру
        last = (si == len(SEGS) - 1)
        if not last or t < L[-1]["t1"] - 0.2:
            fr.alpha_composite(LOGO_SH, ((W - LOGO.width) // 2, 168)); fr.alpha_composite(LOGO, ((W - LOGO.width) // 2, 165))
        else:
            k = eo((t - L[-1]["t1"] + 0.2) / 0.5); bl = BIGLOGO.copy(); bl.putalpha(bl.getchannel("A").point(lambda v: int(v * k)))
            fr.alpha_composite(bl, ((W - bl.width) // 2, int(H * 0.42 - bl.height / 2 + 30 * (1 - k))))
        # титр текущей реплики
        for l in L:
            if l["t0"] - 0.1 <= t < l["t1"] + 0.22:
                k = eo((t - l["t0"] + 0.1) / 0.25) * (1 - eo((t - l["t1"] - 0.1) / 0.12))
                c = caption(l["sub"]); cc = c.copy(); cc.putalpha(c.getchannel("A").point(lambda v: int(v * k)))
                fr.alpha_composite(cc, ((W - c.width) // 2, int(300 + 16 * (1 - k))))
        enc.stdin.write(fr.convert("RGB").tobytes())
        if fi % 150 == 0: print(f"{fi}/{N}", flush=True)
    if cur: cur.close()
    enc.stdin.close(); enc.wait(); print("ok", round(DUR, 2))

if __name__ == "__main__":
    main()
