"""Финальная заставка 1080×1920, 4.5 с: логотип ELTOUR + призыв. Небо-море, мягкое появление."""
import subprocess, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS, DUR = 1080, 1920, 30, 4.5
FD = "/usr/share/fonts/opentype/inter/"; F = lambda w, s: ImageFont.truetype(FD + f"Inter-{w}.otf", s)
def eo(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def bo(x): x = min(max(x, 0), 1); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
# фон: вертикальный градиент закатное небо → бирюзовое море
y = np.linspace(0, 1, H)[:, None]
top, mid, bot = np.array([18, 70, 160]), np.array([40, 150, 220]), np.array([20, 190, 200])
g = np.where(y < 0.6, top + (mid - top) * (y / 0.6), mid + (bot - mid) * ((y - 0.6) / 0.4))
BG = Image.fromarray(np.repeat(g[:, None, :], W, 1).reshape(H, W, 3).astype(np.uint8))
glow = Image.new("L", (W, H), 0); ImageDraw.Draw(glow).ellipse((140, 420, 940, 1220), fill=110)
BG.paste(Image.new("RGB", (W, H), (255, 214, 140)), (0, 0), glow.filter(ImageFilter.GaussianBlur(160)))
logo = Image.open("logo/eltour_white.png"); lw = 860; logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
def text(txt, font, fill=(255, 255, 255)):
    d = ImageDraw.Draw(Image.new("L", (1, 1))); bb = d.textbbox((0, 0), txt, font=font)
    im = Image.new("RGBA", (bb[2] - bb[0] + 40, bb[3] - bb[1] + 40), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((20 - bb[0], 20 - bb[1]), txt, font=font, fill=fill); return im
L1 = text("Не успели с туром?", F("ExtraBold", 74)); L2 = text("Напишите нам —", F("Medium", 52))
L3 = text("подберём тур на ваши даты", F("Medium", 52)); L4 = text("eltour.kz", F("SemiBold", 44), (255, 255, 255))
def put(base, el, cx, cy, t0, t, kind="rise"):
    k = eo((t - t0) / 0.45)
    if k <= 0: return
    s = bo((t - t0) / 0.5) if kind == "pop" else 1
    im = el if s == 1 else el.resize((max(1, int(el.width * s)), max(1, int(el.height * s))), Image.LANCZOS)
    dy = 0 if kind == "pop" else int(40 * (1 - k))
    a = im.getchannel("A").point(lambda v: v * k)
    sh = Image.new("RGBA", im.size, (0, 0, 20, 0)); sh.putalpha(a.filter(ImageFilter.GaussianBlur(12)).point(lambda v: v * 0.5))
    x, y = int(cx - im.width / 2), int(cy - im.height / 2 + dy)
    base.alpha_composite(sh, (x, y + 6)); im2 = im.copy(); im2.putalpha(a); base.alpha_composite(im2, (x, y))
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "out/outro_silent.mp4"], stdin=subprocess.PIPE)
for i in range(int(DUR * FPS)):
    t = i / FPS; z = 1 + 0.03 * t / DUR
    fr = BG.resize((int(W * z), int(H * z))).crop((int(W * (z - 1) / 2), int(H * (z - 1) / 2), int(W * (z - 1) / 2) + W, int(H * (z - 1) / 2) + H)).convert("RGBA")
    put(fr, logo, W / 2, 760, 0.15, t, "pop")
    put(fr, L1, W / 2, 1010, 0.7, t); put(fr, L2, W / 2, 1110, 1.0, t); put(fr, L3, W / 2, 1180, 1.15, t)
    put(fr, L4, W / 2, 1330, 1.5, t)
    fade = eo((t - (DUR - 0.4)) / 0.4)
    if fade > 0: fr = Image.blend(fr, Image.new("RGBA", (W, H), (0, 0, 0, 255)), fade * 0)  # без затемнения: финал держится
    p.stdin.write(fr.convert("RGB").tobytes())
p.stdin.close(); p.wait()
# звук: мягкий «поп» логотипа + тихий звон
sr = 48000; a = np.zeros(int(sr * DUR))
def add(t, s): i = int(t * sr); a[i:i + len(s)] += s[:len(a) - i]
tt = np.arange(int(sr * 0.25)) / sr
add(0.15, 0.6 * np.sin(2 * np.pi * (180 + 500 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 18))
tt = np.arange(int(sr * 1.5)) / sr
add(0.7, 0.18 * (np.sin(2 * np.pi * 1318 * tt) + 0.6 * np.sin(2 * np.pi * 1976 * tt)) * np.exp(-tt * 3.5))
(a / max(1e-9, np.abs(a).max()) * 0.8 * 32767).astype(np.int16).tofile("out/outro.raw")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "out/outro_silent.mp4", "-f", "s16le", "-ar", str(sr), "-ac", "1", "-i", "out/outro.raw",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "out/outro.mp4"], check=True)
print("ok")
