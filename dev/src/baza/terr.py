"""Рельеф: ровная площадка базы, вокруг лес на пригорках, дорога с юга, пути с запада."""
from ground import *
P0, P1, PZ0, PZ1 = 186, 334, 190, 330; G, WL = 77., 60; SH = {}; GL = 77; GT = GL; HILL = []
BASE = (188, 190, 332, 330)
ROADS = dict(main=([(256, 300, 77), (256, 330, 77), (254, 372, None), (262, 430, None), (256, 517, None)], 6, 'asphalt'))
PATHS = [[(186, 246), (150, 262), (120, 300), (96, 380)]]
R_ = {}
def build():
    h = G + (n1 - .5) * 8 + (n2 - .5) * 3; d = np.hypot(np.maximum(0, abs(X - 260) - 74), np.maximum(0, abs(Z - 260) - 72)); h += ss(24, 110, d) * (9 + 16 * n4); rail = np.maximum(0, abs(Z - 240) - 12); cut = ss(22, 2, rail) * (X < 200); h = h * (1 - cut) + GL * cut          # выемка под пути
    t = ss(22, 1, rect(*BASE)); return h * (1 - t) + GL * t
def make(q):
    h = build(); A = q.A
    for n, P in enumerate(PATHS): R_[f'p{n}'] = (road(h, [(*p, None) for p in P], 2.2, .8, 13), 2)
    for k, (P, w, _) in ROADS.items(): R_[k] = (road(h, P, w, smooth=21), w)
    hi = np.round(h).astype(int); zz, xx = np.meshgrid(np.arange(NZ), np.arange(N), indexing='ij'); u = np.random.default_rng(5).random((NZ, N)); gz, gx = np.gradient(h); sl = np.hypot(gx, gz); grass, dirt, cd, st = R.id('grass_block', snowy='false'), R.id('dirt'), R.id('coarse_dirt'), R.id('stone'); Y = np.arange(H)[:, None, None]
    A[:] = np.where(Y <= hi, np.where(Y > hi - 4, dirt, st), 0); top = np.where((n5 > .66) | (u < .012), cd, grass); top = np.where(sl > 1.3, cd, top); A[hi, zz, xx] = top
    drop = paint(q, h, hi, [(R_[n][0], R_[n][1], 'path') for n in R_ if n[0] == 'p'] + [(R_['main'][0], 6, 'asphalt')], np.zeros((NZ, N), bool), zz, xx); wet = np.zeros((NZ, N), bool)
    dd = np.minimum.reduce([a - w / 2 + (2 if n[0] == 'p' else 0) for n, (a, w) in R_.items()]); return dict(h=h, hi=hi, sl=sl, wet=wet, bog=np.zeros_like(wet), riv=np.zeros_like(h) + 99, road=dd, drop=drop)
