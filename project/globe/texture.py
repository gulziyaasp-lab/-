"""Собирает текстуру Земли: цвета спутникового Blue Marble + рельеф и чёткие берега Natural Earth.
Результат: src/earth.jpg (14400x7200, равнопромежуточная проекция)."""
import os, cv2, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
D = os.path.dirname(os.path.abspath(__file__))
TW, TH = 14400, 7200

def norm_blur(img, mask, sigma):
    """Размытие только по области mask (нормированная свёртка) — цвет суши не «затекает» в море."""
    m = mask.astype(np.float32)
    num = cv2.GaussianBlur(img * m[..., None], (0, 0), sigma)
    den = cv2.GaussianBlur(m, (0, 0), sigma)[..., None]
    return num / np.maximum(den, 1e-4)

ne = np.asarray(Image.open(f"{D}/src/ne/NE1_HR_LC_SR_W.tif").convert("RGB").resize((TW, TH), Image.LANCZOS))
ne = ne.astype(np.float32)
r, g, b = ne[..., 0], ne[..., 1], ne[..., 2]
water = (b - r) > 35
water = cv2.morphologyEx(water.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)

# цвета со спутника: считаем на уменьшенной сетке отдельно для суши и воды
bm = cv2.cvtColor(cv2.imread(f"{D}/src/bluemarble.jpg"), cv2.COLOR_BGR2RGB).astype(np.float32)
sw, sh = 4096, 2048
wm_small = cv2.resize(water.astype(np.float32), (sw, sh), interpolation=cv2.INTER_AREA)
land_c = norm_blur(bm, wm_small < 0.2, 3)
sea_c = norm_blur(bm, wm_small > 0.8, 3)
land_c = cv2.resize(land_c, (TW, TH), interpolation=cv2.INTER_CUBIC)
sea_c = cv2.resize(sea_c, (TW, TH), interpolation=cv2.INTER_CUBIC)

# мелкий рельеф моря из Natural Earth: отношение яркости к сглаженной
luma = 0.3 * r + 0.59 * g + 0.11 * b
detail = luma / np.maximum(cv2.GaussianBlur(luma, (0, 0), 10), 1)
# рельеф и цветовые детали суши (леса, поля, озёра) из карты: поканальное отношение к сильно размытой версии
ne_lo = norm_blur(ne, ~water, 30)
cdet = np.clip(ne / np.maximum(ne_lo, 1), 0.7, 1.4)
detail_sea = np.clip(detail, 0.85, 1.15)

# цвет суши с карты, перекрашенный «под спутник», смешиваем со спутниковым (убирает пятна снега/облаков)
ne_lo_u8 = np.clip(ne_lo, 0, 255).astype(np.uint8)
hsv = cv2.cvtColor(ne_lo_u8, cv2.COLOR_RGB2HSV).astype(np.float32)
hsv[..., 1] = np.clip(hsv[..., 1] * 1.9 + 10, 0, 255); hsv[..., 2] *= 0.62
graded = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)
land_c = 0.35 * land_c + 0.65 * graded
del hsv, graded, ne_lo_u8

wf = cv2.GaussianBlur(water.astype(np.float32), (0, 0), 0.8)[..., None]
tex = land_c * cdet * (1 - wf) + sea_c * detail_sea[..., None] * wf
# лёгкая цветокоррекция «как со спутника»: чуть насыщенности и контраста
tex = np.clip(tex, 0, 255)
hsv = cv2.cvtColor(tex.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
hsv[..., 1] = np.clip(hsv[..., 1] * 1.12, 0, 255)
tex = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)
cv2.imwrite(f"{D}/src/earth.jpg", cv2.cvtColor(tex, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 93])
print("ok", tex.shape)
