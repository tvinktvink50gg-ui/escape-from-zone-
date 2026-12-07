import numpy as np
from PIL import Image
from core import R, N
def render(W, out):
    col = {}
    def c(name):
        if 'grass_block' in name: return (92, 130, 60)
        if 'podzol' in name: return (90, 70, 40)
        if 'farmland' in name: return (110, 80, 50)
        if 'asfalt' in name: return (55, 55, 58)
        if 'path' in name: return (150, 125, 80)
        if 'coarse' in name or 'rooted' in name: return (120, 95, 65)
        if 'gravel' in name: return (130, 125, 120)
        if 'sand' in name: return (210, 200, 150)
        if 'mud' in name: return (70, 60, 55)
        if 'clay' in name: return (150, 155, 170)
        if any(k in name for k in ('stone', 'andesite', 'tuff')): return (128, 128, 128)
        return (100, 100, 100)
    lut = np.array([c(s[0]) for s in R.states], np.uint8)
    img = lut[W.surf].astype(np.float32)
    gy, gx = np.gradient(W.H); shade = np.clip(1 + (gx - gy) * 0.25, 0.6, 1.3)
    img *= shade[..., None]
    wat = W.water > -900; img[wat] = (50, 90, 160)
    for (cx, cz), d in W.sparse.items():
        for (x, y, z), sid in d.items():
            n = R.states[sid][0]
            if 'tree_' in n: img[z, x] = (30, 70, 30) if 'bush' not in n else (60, 100, 40)
            elif 'beton' in n or 'stone_bricks' in n: img[z, x] = (180, 180, 180)
            elif 'carpet' in n: img[z, x] = (230, 230, 230)
            elif 'spruce_planks' in n: img[z, x] = (130, 95, 55)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(out)
