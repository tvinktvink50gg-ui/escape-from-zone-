"""«Изделие № 62» v2 (форма из Meshy по нашей модели gauss.py). Замена gauss.build(): те же оси, кости и координаты.
load() -> (ext, tex): ext = {кость: [(P, N, UV, I)]}, tex = атлас BGRA 4096x3072. Подробности в README.md"""
import os, numpy as np, cv2
D = os.path.dirname(os.path.abspath(__file__)); AX = 7.4; SY = 9.91
# катушки (z от, z до): 0 — у дула, 6 — у казны
COILS = [(-26.0,-23.9),(-23.5,-21.1),(-20.8,-18.4),(-18.0,-15.6),(-15.2,-13.2),(-12.5,-10.1),(-9.7,-7.3)]
FX = ('arc', 'ring', 'muzzlefx', 'boltfx', 'railfx')
def load():
    d = np.load(os.path.join(D, 'gauss62.npz')); ext = {}
    for k in d.files:
        if k.endswith('|V'):
            b = k[:-2]; V = d[k].astype(float); ext[b] = [(V[:, :3], V[:, 5:8], V[:, 3:5], d[b + '|I'])]
    return ext, cv2.imread(os.path.join(D, 'gauss62_atlas.png'), cv2.IMREAD_UNCHANGED)
