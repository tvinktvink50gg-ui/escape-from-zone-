"""Гермодверь 384×384 → 9 текстур по 128 (germo_0 — левый низ, 8 — правый верх)."""
import numpy as np, cv2, sys, os
S = 384; rng = np.random.default_rng(5)
def blur_noise(sig, seed):
    w = np.random.default_rng(seed).random((S, S)).astype(np.float32); t = cv2.GaussianBlur(w, (0, 0), sig); return (t - t.min()) / np.ptp(t)
n = blur_noise(3, 1) * .5 + blur_noise(12, 2) * .3 + blur_noise(40, 3) * .2
img = np.zeros((S, S, 3), np.float32)
# стальная коробка (рама)
img[:] = (np.array([58, 60, 56]) * (.7 + .6 * n[..., None]))
# полотно двери: скруглённый прямоугольник, крашенный серо-зелёный
pad = 26; door = np.zeros((S, S), np.uint8)
cv2.rectangle(door, (pad + 30, pad), (S - pad - 30, S - pad), 255, -1)
cv2.rectangle(door, (pad, pad + 30), (S - pad, S - pad - 30), 255, -1)
for cx, cy in ((pad + 30, pad + 30), (S - pad - 30, pad + 30), (pad + 30, S - pad - 30), (S - pad - 30, S - pad - 30)):
    cv2.circle(door, (cx, cy), 30, 255, -1)
m = door.astype(np.float32)[..., None] / 255
paint = np.array([74, 86, 70], np.float32) * (.75 + .5 * n[..., None])
img = img * (1 - m) + paint * m
# фаска полотна
edge = cv2.morphologyEx(door, cv2.MORPH_GRADIENT, np.ones((7, 7), np.uint8)).astype(np.float32)[..., None] / 255
img = img * (1 - edge * .45)
# полосы предупреждения на раме снизу и сверху
for y0 in (4, S - 20):
    for x in range(-20, S, 28):
        pts = np.array([[x, y0], [x + 14, y0], [x + 30, y0 + 16], [x + 16, y0 + 16]], np.int32)
        cv2.fillPoly(img, [pts], (150, 120, 30))
# петли слева
for y in (90, S - 90):
    cv2.rectangle(img, (pad - 14, y - 26), (pad + 18, y + 26), (40, 42, 40), -1)
    cv2.rectangle(img, (pad - 10, y - 22), (pad + 14, y + 22), (66, 68, 64), -1)
# запорные ригели справа
for y in (110, 192, 274):
    cv2.rectangle(img, (S - pad - 50, y - 8), (S - pad + 6, y + 8), (54, 56, 52), -1)
# штурвал в центре
c = (S // 2, S // 2)
cv2.circle(img, c, 70, (30, 30, 30), 9, cv2.LINE_AA); cv2.circle(img, c, 70, (96, 92, 84), 5, cv2.LINE_AA)
for a in range(0, 360, 60):
    r = np.radians(a); p = (int(c[0] + np.cos(r) * 68), int(c[1] + np.sin(r) * 68))
    cv2.line(img, c, p, (30, 30, 30), 9, cv2.LINE_AA); cv2.line(img, c, p, (88, 84, 76), 5, cv2.LINE_AA)
    cv2.circle(img, p, 7, (70, 66, 60), -1, cv2.LINE_AA)
cv2.circle(img, c, 18, (40, 40, 40), -1, cv2.LINE_AA); cv2.circle(img, c, 12, (90, 86, 78), -1, cv2.LINE_AA)
# заклёпки по периметру полотна
for t in np.linspace(0, 1, 28, endpoint=False):
    for (x, y) in ((pad + 40 + t * (S - 2 * pad - 80), pad + 12), (pad + 40 + t * (S - 2 * pad - 80), S - pad - 12)):
        cv2.circle(img, (int(x), int(y)), 4, (36, 38, 34), -1, cv2.LINE_AA); cv2.circle(img, (int(x) - 1, int(y) - 1), 2, (100, 104, 96), -1)
# трафарет
from PIL import Image, ImageDraw, ImageFont
import glob
FONT = (glob.glob('/usr/share/fonts/**/DejaVuSans-Bold.ttf', recursive=True) + glob.glob('/usr/share/fonts/**/*.ttf', recursive=True))[0]
pim = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); dr = ImageDraw.Draw(pim)
dr.text((S // 2, S - pad - 58), "ГД-3", font=ImageFont.truetype(FONT, 34), fill=(176, 166, 128), anchor="mm")
dr.text((S // 2, pad + 50), "ГЕРМОЗОНА", font=ImageFont.truetype(FONT, 22), fill=(160, 46, 34), anchor="mm")
img = np.asarray(pim).astype(np.float32)
# ржавые потёки и сколы краски
st = np.zeros((S, S), np.float32)
for _ in range(60):
    x = rng.integers(S); y = rng.integers(S); L = rng.integers(20, 140)
    st[y:y + L, x:x + rng.integers(1, 4)] += np.linspace(1, 0, min(L, S - y))[:, None] * rng.uniform(.3, 1)
st = cv2.GaussianBlur(st, (0, 0), 1.5)[..., None]
img = img * (1 - np.clip(st, 0, 1) * .5) + np.array([70, 44, 28]) * np.clip(st, 0, 1) * .5
chips = (blur_noise(4, 9) > .78)[..., None]
img = np.where(chips, img * .5 + np.array([60, 40, 28]) * .5, img)
img = np.clip(img, 0, 255).astype(np.uint8)
out = sys.argv[1]
for i in range(9):
    dx, dy = i % 3, i // 3
    tile = img[S - (dy + 1) * 128:S - dy * 128, dx * 128:(dx + 1) * 128]
    cv2.imwrite(os.path.join(out, f'germo_{i}.png'), tile[..., ::-1])
cv2.imwrite('/tmp/germo_full.png', img[..., ::-1]); print('ok')
