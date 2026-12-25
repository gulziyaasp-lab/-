"""Вырезает фото из скринов карусели, убирает чужой логотип, текст и интерфейс Instagram."""
import cv2, numpy as np, os
from PIL import Image

D = os.path.dirname(os.path.abspath(__file__))
S = 1206 / 920  # масштаб: координаты на превью -> реальный скрин

def sc(x0, y0, x1, y1):
    return int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S)

# зоны текста (в координатах превью 920 px)
TEXT = {1: (140, 690, 760, 875), 2: (150, 770, 770, 915), 3: (140, 438, 780, 585),
        4: (105, 438, 810, 560), 5: (125, 438, 795, 610), 6: (130, 438, 790, 560),
        7: (155, 425, 760, 575), 8: (105, 785, 815, 960), 9: (65, 425, 855, 575),
        10: (150, 425, 770, 575), 11: (95, 425, 825, 575), 12: (95, 425, 825, 600),
        13: (60, 425, 860, 575)}

def clean(k):
    img = cv2.imread(f"{D}/src/shots/{k:02d}.png")
    top = 368 if k <= 6 else 356
    mask = np.zeros(img.shape[:2], np.uint8)
    b, g, r = [img[..., i].astype(int) for i in range(3)]
    mn = np.minimum(np.minimum(r, g), b); mx = np.maximum(np.maximum(r, g), b)
    white = (mn > 175) & (mx - mn < 60)
    # текст
    x0, y0, x1, y1 = sc(*TEXT[k])
    m = np.zeros_like(mask); m[y0:y1, x0:x1] = white[y0:y1, x0:x1]
    mask |= cv2.dilate(m * 255, np.ones((9, 9), np.uint8))
    # логотип (на обложке его нет)
    if k > 1:
        ly = 330 if k <= 6 else 320
        x0, y0, x1, y1 = sc(390, ly, 530, ly + 82)
        mask[y0:y1, x0:x1] = 255
    # счётчик «n/14»
    py = 312 if k <= 6 else 302
    x0, y0, x1, y1 = sc(795, py, 895, py + 66)
    mask[y0:y1, x0:x1] = 255
    # иконки справа (лайк/коммент/репост и цифры)
    x0, y0, x1, y1 = sc(808, 1000, 892, 1440)
    m = np.zeros_like(mask); m[y0:y1, x0:x1] = (mn > 190)[y0:y1, x0:x1]
    mask |= cv2.dilate(m * 255, np.ones((11, 11), np.uint8))
    out = cv2.inpaint(img, mask, 7, cv2.INPAINT_TELEA)
    # смягчаем заплатки
    soft = cv2.GaussianBlur(out, (0, 0), 3)
    fm = cv2.GaussianBlur(mask.astype(np.float32) / 255, (0, 0), 4)[..., None]
    noise = np.random.default_rng(k).normal(0, 4, out.shape)
    out = (out * (1 - fm) + (soft + noise) * fm).clip(0, 255).astype(np.uint8)
    out = out[top + (0 if k != 4 else 0): top + 1508] if k > 6 else out[368:1876]
    im = Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB)).resize((1080, 1350), Image.LANCZOS)
    im.save(f"{D}/src/clean_{k:02d}.png")

if __name__ == "__main__":
    for k in range(1, 14):
        clean(k)
    print("ok")
