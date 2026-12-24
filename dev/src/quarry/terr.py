"""Рельеф карьера: уступы, пласты, съезд, отвалы, дороги, озеро, лес по краям."""
from qw import *
import cv2; from scipy import ndimage as ni
X, Z = np.meshgrid(np.arange(N, dtype=np.float32), np.arange(N, dtype=np.float32)); ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
C = (484., 362.); AX = (138., 106.); P0, P1, PZ0, PZ1 = 165, 735, 160, 650       # играбельная часть: x P0…P1, z PZ0…PZ1
FLOOR = 74                                                                     # дно карьера; уступ 88, край 100
EXC = (490.5, 354.5, 130)                                                       # ротор: место и поворот
SH = dict(plant=(-28, 0), vil=(0, -176), bnk=(-130, -93))                       # сдвиг участков относительно их собственных координат
n1, n2, n3, n4 = noise(N, 200, 5, 1), noise(N, 60, 4, 2), noise(N, 22, 3, 3), noise(N, 90, 4, 4); n5, n6 = noise(N, 9, 3, 6), noise(N, 14, 3, 7)      # n5, n6 — пятна поверхности
G = 100.
def rect(x0, z0, x1, z1): return np.hypot(np.maximum(np.maximum(x0 - X, X - x1), 0), np.maximum(np.maximum(z0 - Z, Z - z1), 0))      # расстояние до прямоугольника
IND, VIL, BNK = (176, 196, 336, 420), (188, 474, 424, 640), (800. - 130, 455. - 93)
DUMPS = ((648, 222, 40, 23), (694, 250, 34, 17), (606, 208, 28, 13))
def build():
    h = G + (n1 - .5) * 16 + (n2 - .5) * 3; ed = (1 - ((abs(X - (P0 + P1) / 2) / ((P1 - P0) / 2 + 20)) ** 5 + (abs(Z - (PZ0 + PZ1) / 2) / ((PZ1 - PZ0) / 2 + 20)) ** 5) ** .2) * 270 + (n4 - .5) * 30; h += ss(10, -90, ed) * (14 + 26 * n4)                      # холмы за границей
    for (x0, z0, x1, z1), k in ((IND, 1.), (VIL, .55), ((340, 196, 438, 250), 1.)): d = rect(x0, z0, x1, z1); t = ss(34, 2, d) * k; h = h * (1 - t) + G * t
    # холм бункера
    dh = np.hypot((X - BNK[0]) / 58, (Z - BNK[1]) / 72) + (n2 - .5) * .25; h = np.maximum(h, h * 0 + G + 17 * ss(1.05, .35, dh) + (n2 - .5) * 2) * (dh < 1.05) + h * (dh >= 1.05)
    # отвалы на северо-востоке
    for x, z, r, t in DUMPS: d = np.hypot(X - x, Z - z) + (n2 - .5) * 16; h = np.maximum(h, G - 2 + np.minimum(t, (r - d) * .62) + (n3 - .5) * 1.6)
    # карьер
    rr = np.hypot((X - C[0]) / AX[0], (Z - C[1]) / AX[1]); d = (1 - rr) * AX[1] + (n2 - .5) * 13 + (n3 - .5) * 3; rim = h.copy(); lv = np.interp(d, [0, 6, 7, 24, 31, 32, 400], [100, 88.5, 88, 88, 74.5, 74, 74]) + (n3 - .5) * 1.1; pit = d > 0; h = np.where(pit, np.where(lv > 99, rim, np.minimum(rim, lv)), h)
    # нижняя чаша с озером
    d2 = (1 - np.hypot((X - 446) / 32, (Z - 312) / 15)) * 15 + (n2 - .5) * 8; h = np.where((d2 > 0) & (d > 34), np.minimum(h, 74 - np.interp(d2, [0, 3, 7, 15], [0, 2.6, 3.6, 5])), h)
    return h, d, d2
def line(pts, step=1.):
    P = np.array(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]; t = np.arange(0, s[-1], step); from scipy.interpolate import PchipInterpolator as PI; return np.stack([PI(s, P[:, i])(t) if len(P) > 2 else np.interp(t, s, P[:, i]) for i in range(P.shape[1])], 1)
def road(h, pts, w, cut=1.1, smooth=0):
    """выровнять полосу под дорогу: точки (x, z, y); y=None — по рельефу. Возвращает расстояние до оси и долю полосы"""
    P = [(x, z, h[int(z), int(x)] if y is None else y) for x, z, y in pts]; Lp = line(P); 
    if smooth: Lp[:, 2] = ni.uniform_filter1d(np.array([h[int(np.clip(z, 0, N - 1)), int(np.clip(x, 0, N - 1))] for x, z, _ in Lp]), smooth, mode='nearest')
    m = np.ones((N, N), np.uint8); lab = np.zeros((N, N), np.int32); q = np.round(Lp[:, :2]).astype(int); k = (q >= 0).all(1) & (q < N).all(1); m[q[k, 1], q[k, 0]] = 0; d, (iz, ix) = ni.distance_transform_edt(m, return_indices=True); yy = np.zeros((N, N), np.float32); yy[q[k, 1], q[k, 0]] = Lp[k, 2]; y = yy[iz, ix]; y = np.where(d < 26, ni.gaussian_filter(y, 1.6), y); e = np.maximum(d - w / 2, 0); h[:] = np.where(d <= w / 2, y, np.where(h > y, np.minimum(h, y + e * cut), np.where(e < 14, np.maximum(h, y - e * .7), h))); return d
def ring(t, dd): a = math.radians(t); r = 1 - dd / AX[1]; return C[0] + AX[0] * r * math.cos(a), C[1] + AX[1] * r * math.sin(a)
RAMP = [(328, 446, 100), (352, 440, 99)] + [(*ring(t, dd), y) for t, dd, y in ((148, 8, 94), (135, 14, 89), (122, 15, 88), (106, 16, 87.6), (92, 20, 85.5), (78, 26, 82), (64, 32, 78), (52, 38, 75), (40, 44, 74), (28, 50, 74))]
MAIN = [(0, 512, None), (90, 486, None), (165, 456, None), (240, 447, None), (328, 446, 100)]; TOIND = [(264, 446, None), (258, 434, None), (256, 420, 100)]; TOVIL = [(304, 446, 100), (306, 474, None), (306, 560, None), (306, 640, None), (310, 760, None), (300, 1023, None)]
SIDE = [(306, 572, None), (424, 576, None)]; SOUTH = [(424, 576, None), (500, 556, None), (590, 540, None), (648, 512, None), (670, 484, 100), (670, 431, 100)]; RAIL = [(-5, 185, 100), (640, 185, 100)]; EAST = [(628, 522, None), (664, 590, None), (682, 700, None), (690, 1023, None)]
def surface(q, h, d, d2, roads):
    """пласты и поверхность"""
    Y = np.arange(H)[:, None, None]; hi = np.round(h).astype(int); r = np.random.default_rng(5); A = q.A; w = (n2 - .5) * 7 + (n1 - .5) * 5; layers = [(200, 'clay_yellow'), (95, 'sand_brown'), (89, 'clay_yellow'), (84, 'clay_gray'), (78, 'lignite'), (70, 'clay_gray'), (66, 'sand_brown'), (61, 'lignite'), (52, 'limestone'), (40, None)]
    top = [(a, T(m) if m else R.id('stone')) for a, m in layers]; yy = np.arange(H)[:, None, None] - w[None]
    for y0 in range(H):
        t = y0 - w; v = np.full((N, N), R.id('stone'), np.uint16)
        for a, b in top[::-1]: v = np.where(t <= a, v, b) if False else v
        for (a, b), (a2, _) in zip(top, top[1:]): v = np.where((t <= a) & (t > a2), b, v)
        A[y0] = np.where(y0 <= hi, v, 0)
    gz, gx = np.gradient(h); sl = np.hypot(gx, gz); pit = d > -1; grass = R.id('grass_block', snowy='false'); dirt = R.id('dirt'); cd = R.id('coarse_dirt'); pod = R.id('podzol', snowy='false'); idx = np.arange(N); zz, xx = np.meshgrid(idx, idx, indexing='ij'); u = r.random((N, N))
    base = np.where((n5 > .63) | (u < .015), cd, grass); out = ~pit; dump = np.zeros((N, N), bool)
    for x, z, rad, _ in DUMPS: dump |= np.hypot(X - x, Z - z) + (n2 - .5) * 16 < rad + 3
    for k in range(1, 4): m = out & ~dump; A[np.maximum(hi - k, 0)[m], zz[m], xx[m]] = dirt
    A[hi[out], zz[out], xx[out]] = np.where(sl > 1.15, np.where(n5 < .5, cd, T('clay_yellow')), base)[out]
    dm = np.where(n3 > .56, T('lignite'), np.where(n2 > .5, T('clay_gray'), np.where(n4 > .5, T('clay_yellow'), T('crushed'))))
    for k in range(0, 30): m = dump & (hi - k > G - 3); A[(hi - k)[m], zz[m], xx[m]] = dm[m]
    m = dump & (n5 > .6); A[hi[m], zz[m], xx[m]] = cd
    # уступы: ровное — укатанная порода, кромка с травой
    fl = pit & (sl < .45); A[hi[fl], zz[fl], xx[fl]] = np.where(n5 > .47, T('dirt_road'), np.where(n6 > .5, T('crushed'), A[hi, zz, xx]))[fl]; m = (d > -4 + n5 * 3) & (d < 2); A[hi[m], zz[m], xx[m]] = cd
    for dist, w_, kind, mark in roads:
        br = w_ / 2 + (n3 - .5) * (1.6 if kind == 'asphalt' else 2.2); m = dist < br
        if kind == 'rail': A[hi[m], zz[m], xx[m]] = T('crushed'); continue
        if kind == 'asphalt': A[hi[m], zz[m], xx[m]] = np.where(n5 * .6 + n2 * .4 > .56, T('asphalt_broken'), T('asphalt'))[m]; e = (dist >= br) & (dist < br + 2); A[hi[e], zz[e], xx[e]] = np.where(n5 < .5, T('crushed'), cd)[e]
        else: rut = abs(dist - w_ * .27) < .8; A[hi[m], zz[m], xx[m]] = np.where(rut & (n5 > .4), T('crushed'), T('dirt_road'))[m]
    lake = (d2 > 0) & (h < 72.6) & (d > 34); 
    for y0 in range(66, 73): m = lake & (hi < y0); A[y0][m] = R.id('water', level=0)
    m = lake; A[np.minimum(hi, H - 1)[m], zz[m], xx[m]] = T('clay_gray'); return hi, sl, pit, dump, lake
def make(q):
    h, d, d2 = build(); ro = []
    r1 = road(h, RAMP, 11, 1.4); r2 = road(h, MAIN, 8, smooth=41); r3 = road(h, TOIND, 8, smooth=15); r4 = road(h, TOVIL, 7, smooth=41); r5 = road(h, SOUTH, 7, smooth=41); r6 = road(h, EAST, 6, smooth=41); r7 = road(h, SIDE, 5, smooth=31); r8 = road(h, RAIL, 17, 1.0)
    r9 = road(h, [(670, 512, None), (670, 470, 100), (670, 431, 100)], 9)
    # забой ротора: выемка дугой перед колесом
    px, pz, yw = EXC; vx, vz = math.sin(math.radians(yw)), math.cos(math.radians(yw)); fw = (X - px) * vx + (Z - pz) * vz; sd = abs((X - px) * vz - (Z - pz) * vx); rr = np.hypot(X - px, Z - pz); a = np.arctan2(sd, fw); m = (a < .62) & (rr < 94 + (n3 - .5) * 3); h = np.where(m, np.minimum(h, 74), h); m = (rr < 60) & (d > 10) & (sd < 30); h = np.where(m, np.minimum(h, 74), h)
    # траншея под галерею (x = 402): низ галереи у z = 374
    gx = 430 + SH['plant'][0]; e = abs(X - gx); y = 60 + (430 - Z) / 4; m = (Z > 262) & (Z < 378) & (e < 5); h = np.where(m, np.minimum(h, y - 2.5), h); e2 = np.maximum(e - 5, 0); m = (Z > 262) & (Z < 378) & (e < 20); h = np.where(m, np.minimum(h, np.maximum(y - 2.5 + e2 * 2.2, y - 2.5)), h); m = (Z > 360) & (Z < 384) & (X > gx - 6) & (X < gx + 16); h = np.where(m, 74, h)
    m = (abs(Z - BNK[1]) < 9) & (X > 690 + SH['bnk'][0]) & (X < 717 + SH['bnk'][0]); h = np.where(m, 74, h)
    ro = [(r8, 17, 'rail', 0), (r9, 8, 'asphalt', 0), (r7, 5, 'dirt', 0), (r6, 6, 'dirt', 0), (r5, 7, 'asphalt', 0), (r4, 7, 'asphalt', 1), (r3, 8, 'asphalt', 0), (r2, 8, 'asphalt', 1), (r1, 11, 'dirt', 0)]; hi, sl, pit, dump, lake = surface(q, h, d, d2, ro); dist = np.minimum.reduce([r[0] - r[1] / 2 for r in ro]); return dict(h=h, hi=hi, sl=sl, pit=pit, dump=dump, lake=lake, d=d, road=dist, rim=G)
# ---- карта сверху
PAL = {'grass_block': (92, 106, 62), 'dirt': (110, 85, 60), 'coarse_dirt': (105, 84, 60), 'water': (74, 110, 104), 'podzol': (92, 74, 48), 'stone': (125, 125, 125)}
def topview(q, f, s=1, box=None):
    global _tc
    import json; col = np.zeros((len(R.states), 3), np.float32)
    for i, (n, p) in enumerate(R.states):
        ns, k = n.split(':')
        if k in PAL: col[i] = PAL[k]
        elif ns == 'staldecor' and k != 'decor':
            im = cv2.imread(f'{DRES}/assets/staldecor/textures/block/t/{k}.png'); col[i] = im.reshape(-1, 3).mean(0)[::-1] if im is not None else 128
        elif k == 'decor': col[i] = (205, 120, 60)
        else: h_ = hash(k) % 60; col[i] = (120 + h_ - 30, 120, 110) if 'leaves' not in k and 'tree' not in k else (62, 84, 46); 
        if ns == 'stalflora': col[i] = (60, 80, 44) if k.startswith('tree') else (104, 112, 66)
    A = q.A if box is None else q.A[:, box[1]:box[3], box[0]:box[2]]; top = H - 1 - np.argmax((A != 0)[::-1], 0); zz, xx = np.indices(top.shape); c = col[A[top, zz, xx]]; g = np.gradient(ni.gaussian_filter(top.astype(np.float32), .7)); sh = np.clip(1 + (g[1] + g[0]) * -.16, .45, 1.5); im = np.clip(c * sh[..., None] * (.75 + (top[..., None] - 60) / 160), 0, 255).astype(np.uint8); cv2.imwrite(f, cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST)[..., ::-1])
if __name__ == '__main__': import time; t = time.time(); q = Q(); I = make(q); topview(q, '/tmp/top.png'); print(time.time() - t, len(R.states))
