import numpy as np, sys
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGBA'); a = np.asarray(im).astype(np.float32)
rgb = a[..., :3] / 255.0; al = a[..., 3]
H, W = rgb.shape[:2]
lum = (rgb @ np.array([0.299, 0.587, 0.114]))[..., None]
mx = rgb.max(-1, keepdims=True); mn = rgb.min(-1, keepdims=True); sat = (mx - mn) / (mx + 1e-4)
rng = np.random.default_rng(7)
def blur_noise(cell):
    g = rng.random((H // cell + 2, W // cell + 2)).astype(np.float32)
    im2 = Image.fromarray((g * 255).astype(np.uint8)).resize(((W // cell + 2) * cell, (H // cell + 2) * cell), Image.BICUBIC)
    return np.asarray(im2)[:H, :W, None].astype(np.float32) / 255.0
# 1) приглушить насыщенность (сильнее всего у ярко-зелёного) и сдвинуть к оливково-бурому
olive = np.array([0.42, 0.42, 0.33]); 
k_sat = 0.72
grey = lum.repeat(3, -1)
out = grey + (rgb - grey) * k_sat
out = out * 0.80 + (lum * olive / olive.mean()) * 0.20
# 2) сжать контраст пятен камуфляжа вокруг среднего тона
mid = 0.30
out = mid + (out - mid) * 0.86
# 3) чёрные резиновые/тканевые детали — не «пустота», а тёмно-серо-бурые
dark = np.clip((0.16 - lum) / 0.12, 0, 1)
out = out + dark * (np.array([0.115, 0.11, 0.095]) - out) * 0.45
# 4) грязь: крупные пятна пыли (светлее, к хаки) и грязи (темнее, к буро-коричневому)
n1, n2, n3 = blur_noise(48), blur_noise(20), blur_noise(6)
dust = np.clip((n1 * 0.6 + n2 * 0.4 - 0.52) * 3.0, 0, 1) * 0.12
mud = np.clip((n2 * 0.5 + n3 * 0.5 - 0.58) * 3.5, 0, 1) * 0.18
out = out * (1 - dust) + np.array([0.48, 0.45, 0.36]) * dust
out = out * (1 - mud) + (out * np.array([0.62, 0.55, 0.45])) * mud
# 5) мелкое зерно ткани, чтобы не было «пластика»
grain = (rng.random((H, W, 1)).astype(np.float32) - 0.5) * 0.035
out = out + grain
# 6) общая «пасмурная» тонировка и лёгкое затемнение (мир серый, дождливый)
out = out * np.array([0.97, 0.97, 0.94]) * 0.97
out = np.clip(out, 0, 1)
res = np.concatenate([out * 255, al[..., None]], -1).astype(np.uint8)
Image.fromarray(res, 'RGBA').save(dst)
