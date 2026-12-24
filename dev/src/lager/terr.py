"""Рельеф лагеря: лес, пологий берег, озеро на востоке, дорога от ворот."""
from ground import *
P0, P1, PZ0, PZ1 = 96, 416, 96, 416; G, WL = 77., 69; SH = {}; TOWN = (0, 0, 0, 0); GL = 77; GT = GL
LAG_ = (128, 178, 318, 318)                                                      # территория лагеря
LAKE = (424, 252, 92, 128); HILL = []
ROADS = dict(main=([(-5, 262, None), (60, 256, None), (110, 250, None), (128, 250, 77), (300, 250, 77)], 6, 'asphalt'), shore=([(318, 170, None), (322, 130, None), (300, 60, None), (306, -5, None)], 4, 'dirt'), south=([(214, 318, 77), (210, 350, None), (226, 400, None), (220, 517, None)], 4, 'dirt'))
PATHS = [[(262, 178), (262, 150), (250, 128)], [(128, 214), (112, 190), (120, 150), (170, 128), (250, 126)], [(250, 126), (290, 140), (320, 160)], [(318, 300), (330, 330), (322, 372), (290, 396), (224, 392)], [(150, 318), (140, 350), (170, 384), (222, 392)], [(128, 290), (108, 300), (100, 340), (120, 380), (168, 384)]]
R_ = {}
def lake_(): return 1 - np.hypot((X - LAKE[0]) / LAKE[2], (Z - LAKE[1]) / LAKE[3]) + (n2 - .5) * .22 + (n3 - .5) * .05
def build():
    h = G + (n1 - .5) * 9 + (n2 - .5) * 3; ed = (1 - ((abs(X - 256) / 186) ** 5 + (abs(Z - 256) / 186) ** 5) ** .2) * 186 + (n4 - .5) * 20; h += ss(6, -60, ed) * (8 + 20 * n4)
    x0, z0, x1, z1 = LAG_; t = ss(30, 1, rect(x0, z0, x1, z1)); h = h * (1 - t) + GL * t; return h
def make(q):
    h = build(); A = q.A
    for n, P in enumerate(PATHS): R_[f'p{n}'] = (road(h, [(*p, None) for p in P], 2.2, .8, 13), 2)
    for k, (P, w, _) in ROADS.items(): R_[k] = (road(h, P, w, smooth=0 if k == 'main' else 21), w)
    l = lake_(); d = l * 92; h = np.where(d > -26, np.minimum(h, np.interp(d, [-26, -10, 0, 8, 26, 60], [99, WL + 4.5, WL + .7, WL - 1.6, WL - 5, WL - 8]) + (n3 - .5) * 1.0), h); hi = np.round(h).astype(int)
    zz, xx = np.meshgrid(np.arange(NZ), np.arange(N), indexing='ij'); u = np.random.default_rng(5).random((NZ, N)); gz, gx = np.gradient(h); sl = np.hypot(gx, gz); grass, dirt, cd, st, sand = R.id('grass_block', snowy='false'), R.id('dirt'), R.id('coarse_dirt'), R.id('stone'), T('sand_brown'); Y = np.arange(H)[:, None, None]
    A[:] = np.where(Y <= hi, np.where(Y > hi - 4, dirt, st), 0); top = np.where((n5 > .66) | (u < .012), cd, grass); top = np.where(sl > 1.3, cd, top); m = (d > -12 + n2 * 8) & (d <= 2); top = np.where(m, np.where(n5 < .74, sand, R.id('gravel')), top); top = np.where(d > 2, np.where(n3 > .5, R.id('gravel'), T('clay_gray')), top); A[hi, zz, xx] = top
    drop = paint(q, h, hi, [(R_[n][0], R_[n][1], 'path') for n in R_ if n[0] == 'p'] + [(R_[k][0], R_[k][1], v[2]) for k, v in ROADS.items() if k != 'main'] + [(R_['main'][0], 6, 'asphalt')], d > -1, zz, xx); wet = np.zeros((NZ, N), bool)
    for y in range(56, WL + 1): m = (hi < y) & (d > -8); A[y][m & (A[y] == 0)] = R.id('water', level=0); wet |= m
    dd = np.minimum.reduce([a - w / 2 + (2 if n[0] == 'p' else 0) for n, (a, w) in R_.items()]); return dict(h=h, hi=hi, sl=sl, wet=wet, bog=np.zeros_like(wet), riv=-d, road=dd, drop=drop)
