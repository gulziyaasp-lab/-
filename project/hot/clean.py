#!/usr/bin/env python3
"""Убирает надписи и иконки Instagram со скриншота поста (фламинго)."""
import cv2, numpy as np
im = cv2.imread("src/flamingo_shot.png")[371:1879, 0:1206]
hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
v, s = hsv[..., 2].astype(int), hsv[..., 1].astype(int)
white = ((v > 175) & (s < 60)).astype(np.uint8)
orange = ((hsv[..., 0] < 25) & (s > 120) & (v > 150)).astype(np.uint8)
m = np.zeros(white.shape, np.uint8)
def box(x0, y0, x1, y1, src):
    m[y0:y1, x0:x1] |= src[y0:y1, x0:x1]
s_ = 1.311; off = 371
def D(x0, y0, x1, y1): return int(x0 * s_), int(y0 * s_) - off, int(x1 * s_), int(y1 * s_) - off
box(*D(295, 385, 640, 510), white)                       # верхний текст
box(*D(130, 1085, 790, 1320), white)                     # нижний текст
box(*D(270, 1318, 650, 1340), orange | white)            # подчёркивание
box(*D(805, 1005, 895, 1432), white)                     # иконки справа
x0, y0, x1, y1 = D(803, 318, 892, 376); m[y0:y1, x0:x1] = 1   # бейдж 1/10
m = cv2.dilate(m, np.ones((9, 9), np.uint8), iterations=2)
out = cv2.inpaint(im, m * 255, 12, cv2.INPAINT_TELEA)
cv2.imwrite("out/flamingo_mask.png", m * 255)
# сглаживаем «пятна» заливки и возвращаем зерно, чтобы место не выделялось
feather = cv2.GaussianBlur(cv2.dilate(m, np.ones((15, 15), np.uint8)).astype(np.float32), (0, 0), 10)[..., None]
soft = cv2.GaussianBlur(out, (0, 0), 7).astype(np.float32)
rng = np.random.default_rng(1); noise = rng.normal(0, 4.5, out.shape[:2])[..., None]
out = np.clip(out * (1 - feather) + (soft + noise) * feather, 0, 255).astype(np.uint8)
out = cv2.resize(out, (1080, 1350), interpolation=cv2.INTER_LANCZOS4)
cv2.imwrite("out/flamingo_clean.jpg", out, [cv2.IMWRITE_JPEG_QUALITY, 95])
