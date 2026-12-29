#!/usr/bin/env python3
"""Нарезка отелей Пхукета в стиле референса: жёсткие склейки, белые надписи по центру.
python3 build.py out.mp4 | python3 build.py sheet.jpg --sheet"""
import os, subprocess, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shots import SHOTS, HOOK
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
OSW = HERE + "/../fonts/Oswald-{}.ttf"
F7 = ImageFont.truetype(OSW.format(700), 64); F6 = ImageFont.truetype(OSW.format(600), 60)
TEXT_Y = int(H * 0.37)

def ease(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def back(x):
    x = max(0.0, min(1.0, x)); c = 1.4; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

_card = []
def profile_card():
    """Скрин страницы eltour.kz со скруглёнными углами и тенью."""
    if _card: return _card[0]
    src = Image.open(HERE + "/src/profile.jpg").convert("RGB")
    cw = 800; ch = round(src.height * cw / src.width); r = 40
    src = src.resize((cw, ch), Image.LANCZOS)
    m = Image.new("L", (cw * 3, ch * 3), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, cw * 3 - 1, ch * 3 - 1), r * 3, fill=255)
    m = m.resize((cw, ch), Image.LANCZOS)
    pad = 60; out = Image.new("RGBA", (cw + 2 * pad, ch + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("L", out.size, 0); sh.paste(m, (pad, pad + 14))
    out.putalpha(sh.filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * 0.6)))
    card = src.convert("RGBA"); card.putalpha(m)
    out.alpha_composite(card, (pad, pad))
    _card.append(out); return out

_tc = {}
def text_block(txt, font, lh):
    if txt in _tc: return _tc[txt]
    lines = txt.split("\n"); d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    ws = [d0.textlength(l, font=font) for l in lines]
    im = Image.new("RGBA", (int(max(ws)) + 80, lh * len(lines) + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sh); d = ImageDraw.Draw(im)
    for i, (l, w) in enumerate(zip(lines, ws)):
        x = (im.width - w) / 2; y = 30 + i * lh
        ds.text((x, y + 3), l, font=font, fill=(0, 0, 0, 170)); d.text((x, y), l, font=font, fill=(255, 255, 255, 255))
    sh = sh.filter(ImageFilter.GaussianBlur(9)); sh.alpha_composite(im)
    _tc[txt] = sh; return sh

END = "ПОДПИСЫВАЙТЕСЬ —\nПОДБЕРЁМ САМЫЕ\nЛУЧШИЕ ОТЕЛИ"
def overlay(label, lt, dur):
    if label == "HOOK": im = text_block(HOOK, F7, 84)
    elif label == "END": im = text_block(END, F7, 84)
    else: im = text_block(label, F6, 80)
    a = min(1, lt / 0.12) if label in ("HOOK", "END") else 1.0
    return im, a

def frames_of(f, a, d):
    n = int(round(d * FPS))
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", f"{HERE}/src/{f}", "-frames:v", str(n),
        "-vf", f"fps={FPS},scale={W}:{H}:flags=lanczos:force_original_aspect_ratio=increase,crop={W}:{H},unsharp=5:5:0.8",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    last = None
    for _ in range(n):
        b = p.stdout.read(W * H * 3)
        if len(b) == W * H * 3: last = b
        yield last
    p.stdout.close(); p.wait()

def compose(buf, label, lt, dur, k):
    fr = Image.frombuffer("RGB", (W, H), buf)
    z = 1.0 + 0.05 * (lt / dur)             # лёгкий наезд внутри плана
    if k == 0 or label == "END": z = 1.0 + 0.03 * (lt / dur)
    w, h = W / z, H / z; x0, y0 = (W - w) / 2, (H - h) / 2
    fr = fr.transform((W, H), Image.EXTENT, (x0, y0, x0 + w, y0 + h), Image.BICUBIC).convert("RGBA")
    im, a = overlay(label, lt, dur)
    ty = TEXT_Y
    if label == "END":
        p = ease((lt - 0.9) / 0.55)
        ty = int(TEXT_Y - 150 * ease((lt - 0.9) / 0.45))
        if p > 0:
            fr.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(70 * p))))
            c = profile_card(); sc = 0.9 + 0.1 * back(p)
            cw, ch = int(c.width * sc), int(c.height * sc)
            cc = c.resize((cw, ch), Image.LANCZOS)
            if p < 1: cc.putalpha(cc.getchannel("A").point(lambda v: int(v * min(1, p * 1.6))))
            fr.alpha_composite(cc, ((W - cw) // 2, int(1060 + 240 * (1 - p)) - ch // 2))
    if a > 0.01:
        if a < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
        fr.alpha_composite(im, ((W - im.width) // 2, ty - im.height // 2))
    return fr.convert("RGB")

def make_music(total):
    """Трек из референса: вступление 0–3.87 с, дальше петля грува 3.87–8.91 (16 полудолей), затухание в конце."""
    import wave
    ref = HERE + "/../ref2/ref.mp4"; wav = HERE + "/out/music_src.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ref, "-vn", "-ac", "2", "-ar", "48000", wav], check=True)
    w = wave.open(wav); sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, 2) / 32768
    a, b = int(3.87 * sr), int(8.91 * sr); xf = int(0.03 * sr)
    out = x[:a].copy(); loop = x[a:b]
    while len(out) < total * sr + sr:
        seg = loop.copy(); r = np.linspace(0, 1, xf)[:, None]
        seg[:xf] = seg[:xf] * r + out[-xf:] * (1 - r) if False else seg[:xf]
        out = np.concatenate([out, seg])
    out = out[:int(total * sr)]
    f = int(1.2 * sr); out[-f:] *= np.linspace(1, 0, f)[:, None] ** 1.5
    out[:int(0.01 * sr)] *= np.linspace(0, 1, int(0.01 * sr))[:, None]
    dst = HERE + "/out/music.wav"; o = wave.open(dst, "wb"); o.setnchannels(2); o.setsampwidth(2); o.setframerate(sr)
    o.writeframes((np.clip(out, -1, 1) * 32767).astype(np.int16).tobytes()); o.close()
    return dst

def main():
    out = sys.argv[1]
    if "--sheet" in sys.argv:
        tiles = []
        for k, (f, a, d, l) in enumerate(SHOTS):
            buf = next(frames_of(f, a + d / 2, 0.04))
            tiles.append(compose(buf, l, d / 2, d, k).resize((180, 320)))
        sh = Image.new("RGB", (180 * len(tiles), 320))
        for i, t in enumerate(tiles): sh.paste(t, (i * 180, 0))
        sh.save(out); return
    total = sum(d for _, _, d, _ in SHOTS)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-i", make_music(total), "-t", f"{total:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for k, (f, a, d, l) in enumerate(SHOTS):
        n = int(round(d * FPS))
        for i, buf in enumerate(frames_of(f, a, d)):
            enc.stdin.write(np.asarray(compose(buf, l, i / FPS, d, k)).tobytes())
    enc.stdin.close(); enc.wait()
    print("длительность", round(total, 1))

if __name__ == "__main__":
    main()
