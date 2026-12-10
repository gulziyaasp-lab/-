#!/usr/bin/env python3
"""«Сколько можно успеть в Дубае за 1 день?» — ролик ELTOUR, 1080×1920, ~18 с.
Стоковые клипы Mixkit, заголовки разделов, логотип ELTOUR сверху, финальная карточка «22 года с нами» + кнопка с кликом."""
import os, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
W, H, FPS, SR = 1080, 1920, 30, 48000
FD = "/usr/share/fonts/opentype/inter/"; F = lambda w, s: ImageFont.truetype(FD + f"Inter-{w}.otf", s)
def clamp(x): return min(max(x, 0.0), 1.0)
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def bo(x): x = clamp(x); k = 1.7; return 1 + (k + 1) * (x - 1) ** 3 + k * (x - 1) ** 2

# (длительность, заголовок, [(клип, старт, cx)])
SECTIONS = [
    (3.2, "СКОЛЬКО МОЖНО\nУСПЕТЬ В ДУБАЕ\nЗА 1 ДЕНЬ?", [("20109", 1.0, 0.5), ("20116", 2.0, 0.45)]),
    (1.7, "ЗАВТРАК С ВИДОМ", [("15642", 2.0, 0.62)]),
    (1.7, "ПЛЯЖ", [("31005", 2.5, 0.56)]),
    (1.7, "САФАРИ В ПУСТЫНЕ", [("4285", 3.2, 0.33)]),
    (1.7, "ПРОГУЛКА НА ЯХТЕ", [("4446", 3.0, 0.5)]),
    (1.7, "УЖИН НА ВЫСОТЕ", [("4076", 4.0, 0.62)]),
    (1.7, "ОГНИ ГОРОДА", [("39451", 2.0, 0.45)]),
    (2.2, "НЕЗАБЫВАЕМЫЕ\nМОМЕНТЫ В ДУБАЕ", [("30985", 3.0, 0.5)]),
]
END = 3.8
SEGS = []; t = 0.0
for dur, title, shots in SECTIONS:
    n = len(shots)
    for j, (src, a, cx) in enumerate(shots): SEGS.append((t + dur * j / n, t + dur * (j + 1) / n, src, a, cx, title, t, t + dur))
    t += dur
T_END = t; DUR = t + END

# ---------- текст ----------
def text_mask(lines, font, lh, track=0.0, align="c", w=1000):
    d = ImageDraw.Draw(Image.new("L", (1, 1))); hh = lh * len(lines) + 80
    m = Image.new("L", (w, hh), 0); dm = ImageDraw.Draw(m)
    for i, l in enumerate(lines):
        ws = [d.textlength(c, font=font) for c in l]; tw = sum(ws) + track * (len(l) - 1); x = (w - tw) / 2
        for c, cw in zip(l, ws): dm.text((x, 40 + i * lh), c, font=font, fill=255); x += cw + track
    return m
def shadowed(m, color=(255, 255, 255), sh=0.6, blur=14):
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    im.paste(Image.new("RGBA", m.size, (0, 0, 0, 255)), (0, 0), m.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: min(255, int(v * sh * 1.6))))
    im.paste(Image.new("RGBA", m.size, (0, 0, 0, 255)), (0, 0), m.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.35)))
    im.paste(Image.new("RGBA", m.size, color + (255,)), (0, 0), m); return im
TITLES = {}
def title_img(title):
    if title not in TITLES:
        lines = title.split("\n"); big = len(lines) > 1
        TITLES[title] = shadowed(text_mask(lines, F("ExtraBold", 66 if big else 64), 80, track=1.5))
    return TITLES[title]
LOGO = Image.open("../cartoon/logo/eltour_white.png")
def logo(w):
    l = LOGO.resize((w, int(LOGO.height * w / LOGO.width)), Image.LANCZOS)
    sh = Image.new("RGBA", l.size, (0, 0, 0, 0)); sh.putalpha(l.getchannel("A").filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.5)))
    return l, sh
TOPLOGO, TOPSH = logo(300)
def topshade():
    y = np.arange(H, dtype=np.float32)
    a = np.clip(1 - y / 760, 0, 1) ** 1.5 * 0.6 + np.clip((y - 1500) / 420, 0, 1) ** 2 * 0.25
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im.putalpha(Image.fromarray((np.repeat(a[:, None], W, 1) * 255).astype(np.uint8))); return im
SHADE = topshade()

# ---------- клипы ----------
class Clip:
    def __init__(self, src, start, cx, dur):
        p = f"src/{src}.mp4"
        iw, ih = map(int, subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.split("\n")[0].split(","))
        self.zw, self.zh = int(W * 1.1), int(H * 1.1)
        cw = ih * 9 / 16
        vf = (f"crop={int(cw)}:{ih}:{int((iw - cw) * cx)}:0,scale={self.zw}:{self.zh}:flags=lanczos,"
              f"eq=contrast=1.06:saturation=1.14:gamma=0.98,unsharp=5:5:0.7,fps={FPS}")
        self.p = subprocess.Popen(["ffmpeg", "-v", "quiet", "-ss", str(start), "-i", p, "-t", str(dur + 0.5), "-vf", vf,
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last = None
    def frame(self, k):
        raw = self.p.stdout.read(self.zw * self.zh * 3)
        if len(raw) == self.zw * self.zh * 3: self.last = np.frombuffer(raw, np.uint8).reshape(self.zh, self.zw, 3)
        z = 1.0 + 0.1 * (1 - eo(k * 0.9 + 0.1 * k))      # плавный наезд
        cw, ch = int(W * 1.1 / z), int(H * 1.1 / z); x0, y0 = (self.zw - cw) // 2, (self.zh - ch) // 2
        im = Image.fromarray(self.last[y0:y0 + ch, x0:x0 + cw])
        return im if (cw, ch) == (W, H) else im.resize((W, H), Image.BILINEAR)
    def close(self): self.p.stdout.close(); self.p.kill()

# ---------- финальная карточка ----------
def end_card(lt):
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
    c1, c2 = np.array([12, 52, 120]), np.array([26, 104, 190])
    k = np.clip(0.55 * y + 0.25 * x + 0.06 * math.sin(lt * 1.2), 0, 1)[..., None]
    bg = (c1 * (1 - k) + c2 * k).astype(np.uint8)
    fr = Image.fromarray(bg).convert("RGBA")
    glow = Image.new("L", (W, H), 0); ImageDraw.Draw(glow).ellipse((140, 520, 940, 1320), fill=90)
    fr.paste(Image.new("RGBA", (W, H), (120, 190, 255, 255)), (0, 0), glow.filter(ImageFilter.GaussianBlur(150)))
    d = ImageDraw.Draw(fr)
    # логотип
    kl = eo(lt / 0.5); lw = int(720 * (0.85 + 0.15 * bo(lt / 0.6)))
    if kl > 0:
        l, sh = logo(lw); l.putalpha(l.getchannel("A").point(lambda v: int(v * kl)))
        fr.alpha_composite(l, ((W - l.width) // 2, int(640 - l.height / 2 + 30 * (1 - kl))))
    # «22 года с нами»
    k2 = eo((lt - 0.45) / 0.5)
    if k2 > 0:
        num = shadowed(text_mask(["22"], F("Black", 210), 220), sh=0.35)
        sub = shadowed(text_mask(["года с нами"], F("SemiBold", 54), 64), sh=0.35)
        s = 0.7 + 0.3 * bo((lt - 0.45) / 0.55)
        n2 = num.resize((int(num.width * s), int(num.height * s)), Image.LANCZOS); n2.putalpha(n2.getchannel("A").point(lambda v: int(v * k2)))
        fr.alpha_composite(n2, ((W - n2.width) // 2, int(830 - n2.height / 2 + 40)))
        s2 = sub.copy(); s2.putalpha(sub.getchannel("A").point(lambda v: int(v * k2)))
        fr.alpha_composite(s2, ((W - s2.width) // 2, int(1010 + 20 * (1 - k2))))
    # кнопка
    k3 = eo((lt - 0.9) / 0.45)
    click = 2.15
    if k3 > 0:
        press = 1 - 0.07 * math.exp(-((lt - click) / 0.08) ** 2)
        bw, bh = 520 * press, 118 * press; cx, cy = W / 2, 1230 + 30 * (1 - k3)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        dl.rounded_rectangle((cx - bw / 2, cy - bh / 2 + 10, cx + bw / 2, cy + bh / 2 + 10), bh / 2, fill=(0, 20, 60, int(90 * k3)))
        dl.rounded_rectangle((cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2), bh / 2, fill=(255, 255, 255, int(255 * k3)))
        f = F("Bold", int(48 * press)); dl.text((cx, cy), "Забронировать", font=f, fill=(16, 72, 160, int(255 * k3)), anchor="mm")
        if lt > click:  # волна от клика
            q = (lt - click) / 0.6
            if q < 1:
                r = 60 + 160 * eo(q)
                dl.ellipse((cx + 120 - r, cy + 20 - r, cx + 120 + r, cy + 20 + r), outline=(255, 255, 255, int(200 * (1 - q))), width=5)
        fr.alpha_composite(lay)
        # курсор-рука: подъезжает, кликает
        km = eo((lt - 1.3) / 0.75); mx = W * 0.82 + (cx + 120 - W * 0.82) * km; my = H * 0.86 + (cy + 20 - H * 0.86) * km
        if lt > 1.3:
            cur = Image.new("RGBA", (90, 110), (0, 0, 0, 0)); dc = ImageDraw.Draw(cur)
            pts = [(10, 4), (10, 80), (30, 62), (44, 96), (58, 90), (44, 56), (72, 56)]
            dc.polygon(pts, fill=(255, 255, 255, 255), outline=(20, 20, 30, 255), width=4)
            s = 1 - 0.15 * math.exp(-((lt - click) / 0.07) ** 2)
            cur = cur.resize((int(90 * s), int(110 * s)), Image.LANCZOS)
            fr.alpha_composite(cur, (int(mx - 10), int(my - 4)))
    return fr

# ---------- звук ----------
def load(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()
def audio():
    n = int((DUR + 0.1) * SR)
    mus = load("src/music.mp3")[int(2.0 * SR):]; mus = np.concatenate([mus, mus])[:n]
    mus = mus / (np.abs(mus).max() + 1e-9) * 0.85
    fade = np.ones(n); fi = int(0.3 * SR); fade[:fi] = np.linspace(0, 1, fi); fo = int(1.2 * SR); e = int(DUR * SR); fade[e - fo:e] = np.linspace(1, 0, fo); fade[e:] = 0
    a = mus * fade
    rng = np.random.default_rng(4)
    def add(t0, s, g):
        i = int(t0 * SR); a[i:i + len(s)] += (s * g)[:max(0, n - i)]
    for dur_t in [s[6] for s in SEGS if s[0] == s[6]][1:] + [T_END]:   # мягкий «вжух» на каждой смене раздела
        d = 0.4; x = np.arange(int(d * SR)) / SR; w = np.cumsum(rng.standard_normal(len(x))); w -= np.convolve(w, np.ones(120) / 120, "same")
        add(dur_t - 0.2, w / np.abs(w).max() * np.sin(np.pi * x / d) ** 2, 0.12)
    x = np.arange(int(0.12 * SR)) / SR  # клик
    add(T_END + 2.15, np.sin(2 * np.pi * (1800 + 1500 * np.exp(-x * 60)) * x) * np.exp(-x * 45), 0.35)
    a.astype(np.float32).tofile("out/mix.f32")

def main():
    os.makedirs("out", exist_ok=True); audio()
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "out/mix.f32", "-af", "loudnorm=I=-14:TP=-1.5",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                            "-shortest", "-movflags", "+faststart", "out/dubai_v1.mp4"], stdin=subprocess.PIPE)
    N = int(DUR * FPS); cur = None; ci = -1
    for fi in range(N):
        t = fi / FPS
        if t >= T_END:
            if cur: cur.close(); cur = None
            fr = end_card(t - T_END)
            if t - T_END < 0.25:  # вспышка-переход
                fr = Image.blend(fr, Image.new("RGBA", (W, H), (255, 255, 255, 255)), 0.5 * (1 - (t - T_END) / 0.25))
        else:
            si = next(i for i, s in enumerate(SEGS) if s[0] <= t < s[1])
            t0, t1, src, a, cx, title, s0, s1 = SEGS[si]
            if si != ci:
                if cur: cur.close()
                cur = Clip(src, a, cx, t1 - t0); ci = si
            fr = cur.frame((t - t0) / (t1 - t0)).convert("RGBA"); fr.alpha_composite(SHADE)
            # заголовок раздела: появление с подъёмом и лёгким размытием
            k = eo((t - s0 - 0.05) / 0.35); ko = 1 - eo((t - (s1 - 0.12)) / 0.12)
            ti = title_img(title); al = k * ko
            if al > 0:
                im = ti if k > 0.95 else ti.filter(ImageFilter.GaussianBlur(6 * (1 - k)))
                im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * al)))
                fr.alpha_composite(im, ((W - im.width) // 2, int(300 + 30 * (1 - k))))
        enc.stdin.write(fr.convert("RGB").tobytes())
        if fi % 120 == 0: print(f"{fi}/{N}", flush=True)
    enc.stdin.close(); enc.wait(); print("ok", round(DUR, 2))

if __name__ == "__main__":
    main()
