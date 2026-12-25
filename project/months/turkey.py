"""Слайд «Турция»: Каппадокия сверху, Айя-София снизу (стоковые кадры Mixkit 12976, 4005)."""
import os
from PIL import Image, ImageEnhance
D = os.path.dirname(os.path.abspath(__file__))

def half(path, fx=0.5):
    im = Image.open(path).convert("RGB")
    w, h = im.size; cw = int(h * 1080 / 675)
    x0 = int((w - cw) * fx)
    im = im.crop((x0, 0, x0 + cw, h)).resize((1080, 675), Image.LANCZOS)
    return ImageEnhance.Color(im).enhance(1.15)

out = Image.new("RGB", (1080, 1350))
out.paste(half(f"{D}/src/t_12976_0.5.jpg", 0.35), (0, 0))
out.paste(half(f"{D}/src/t_4005_0.2.jpg", 0.5), (0, 675))
out.save(f"{D}/src/clean_14.png")
