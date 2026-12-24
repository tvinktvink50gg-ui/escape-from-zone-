"""Рельеф «Зоны»: река с моста на мост, гора с радаром, болото, балка, площадки НИИ, части, завода и деревни."""
from ground import *
P0, P1, PZ0, PZ1 = 80, 944, 80, 944                                             # играбельная часть
G, WL = 76., 68                                                                  # средняя земля; верхний слой воды
NII, VCH, ZAV, VIL = (190, 158, 412, 348), (664, 292, 884, 446), (660, 590, 892, 896), (172, 584, 338, 806); GN, GV, GZ = 80, 82, 77      # площадки и их высота
CHU = (340, 742, 398, 792); SCI_ = (398, 634, 438, 670); GC = 84                                              # холм с церковью
PEAK = (806., 166., 118.); SH = dict(x7=(0, -28)); TOWN = (0, 0, 0, 0); GT = GN
RIV = [(556, -40), (556, 0), (546, 90), (566, 180), (600, 270), (594, 370), (568, 450), (574, 530), (604, 630), (600, 720), (566, 810), (566, 900), (588, 1000), (592, 1070)]
BOG = (478, 690, 62, 60)                                                         # болото у реки: середина и полуоси
BALKA = [(414, 868), (446, 852), (482, 858), (520, 842), (566, 850)]
TRUNK = [(-5, 574, None), (90, 568, None), (180, 558, 76.4), (260, 552, 76.4), (330, 554, 76.4), (420, 548, 76.4), (500, 534, 77), (544, 526, 78), (606, 520, 78), (660, 502, 78), (740, 484, 79), (830, 476, None), (930, 462, None), (1028, 452, None)]
NIIR = [(318, 554, 76.4), (317, 520, None), (308, 460, None), (301, 400, None), (300, 346, 80), (300, 330, 80)]; NIIN = [(214, 170, 80), (206, 150, None), (214, 100, None), (196, 40, None), (204, -5, None)]
STREET = [(252, 554, 76.4), (252, 600, None), (252, 700, None), (252, 806, None), (250, 850, None), (250, 893, 77)]; SOUTH = [(250, 893, 77), (250, 914, 77), (244, 960, None), (232, 1028, None)]
FARMR = [(248, 700, None), (180, 702, None), (150, 706, None), (112, 716, None), (40, 730, None), (-5, 728, None)]; SCIR = [(256, 690, None), (330, 682, None), (384, 664, None), (416, 650, None)]; CHUR = [(256, 770, None), (300, 769, None), (342, 767, 84), (354, 767, 84)]
VCHR = [(742, 484, 79), (744, 460, None), (744, 440, 82)]; HILL = [(776, 300, 82), (776, 284, 82.5), (762, 262, 84.6), (730, 238, 88.4), (706, 208, 92.6), (716, 178, 96), (748, 186, 99), (790, 212, 103), (832, 210, 106.6), (858, 178, 110.6), (842, 142, 114.4), (816, 140, 117), (806, 152, 118)]
ZAVR = [(774, 480, 79), (776, 520, None), (776, 570, None), (776, 600, 77)]; ZAVE = [(886, 740, 77), (920, 742, None), (970, 736, None), (1028, 740, None)]; ZAVW = [(664, 700, 77), (640, 690, None), (624, 662, None), (622, 600, None), (640, 548, None), (662, 502, 78)]
RAIL = [(-5, 905, 77), (1028, 905, 77)]
PATHS = [[(412, 236), (450, 232), (500, 222), (556, 214)], [(590, 214), (630, 226), (664, 250), (700, 240)], [(300, 420), (240, 418), (180, 404), (132, 392)], [(132, 392), (120, 330), (142, 260), (190, 236)], [(530, 214), (524, 290), (520, 360), (510, 430), (524, 516)],
         [(262, 640), (300, 632), (352, 610), (362, 560)], [(436, 650), (470, 640), (520, 616), (556, 600)], [(440, 664), (430, 720), (440, 780), (420, 830), (400, 866), (330, 884), (262, 888)], [(172, 640), (130, 640), (104, 600), (96, 572)], [(880, 330), (916, 340), (930, 400), (924, 458)], [(640, 560), (612, 566), (606, 540)], [(888, 660), (918, 640), (926, 560), (900, 476)], [(130, 392), (112, 450), (126, 510), (140, 560)], [(398, 772), (430, 780)]]
R_ = {}
def build():
    h = G + (n1 - .5) * 13 + (n2 - .5) * 3.4; ed = (1 - ((abs(X - (P0 + P1) / 2) / ((P1 - P0) / 2 + 26)) ** 5 + (abs(Z - (PZ0 + PZ1) / 2) / ((PZ1 - PZ0) / 2 + 26)) ** 5) ** .2) * 460 + (n4 - .5) * 30; h += ss(8, -80, ed) * (10 + 24 * n4)
    # гора на северо-востоке: скалистые бока, ровная макушка
    px, pz, pt = PEAK; d = np.hypot((X - px) / 1.12, Z - pz) + (n2 - .5) * 34 + (n3 - .5) * 7; h = np.maximum(h, np.interp(d, [0, 24, 40, 74, 104, 150], [pt, pt, pt - 10, pt - 26, 84, 74]))
    for (x0, z0, x1, z1), y, w in ((NII, GN, 40), (VCH, GV, 30), (ZAV, GZ, 34), (CHU, GC, 34)): t = ss(w, 1, rect(x0, z0, x1, z1)); h = h * (1 - t) + y * t
    t = ss(40, 4, rect(*VIL)) * .8; h = h * (1 - t) + 76.4 * t
    t = ss(1.25, .7, np.hypot((X - BOG[0]) / BOG[2], (Z - BOG[1]) / BOG[3]) + (n2 - .5) * .4); bog = t > .55; h = h * (1 - t) + (69.2 + (n6 - .5) * 6.5 + (n2 - .5) * 2) * t
    t = ss(26, 1, rect(*SCI_)); h = h * (1 - t) + 74 * t; bog &= t < .5
    # балка: крутые стенки, ручей по дну
    d = dist(line(BALKA)); q_ = line(BALKA); fall = np.interp(X, [414, 566], [73, 69]); w = 5 + (n2 - .5) * 5; h = np.minimum(h, np.where(d < 34, fall + np.maximum(d - w, 0) * 1.05 + (n3 - .5) * 1.6, h)); balka = (d < 16)
    return h, bog, balka
def dist(P):
    m = np.ones((NZ, N), np.uint8); q = np.round(P[:, :2]).astype(int); k = (q >= 0).all(1) & (q[:, 0] < N) & (q[:, 1] < NZ); m[q[k, 1], q[k, 0]] = 0; return cv2.distanceTransform(m, cv2.DIST_L2, 5)
def river(h):
    """русло: промыто после дорог — насыпи у мостов остаются, но в воду не лезут"""
    L_ = line(RIV); d = dist(L_); cx = np.interp(Z[:, 0], L_[:, 1], L_[:, 0])[:, None]; w = 9.5 + (n4 - .5) * 8 + (n3 - .5) * 2; bed = WL + .6 - 6.4 * np.clip(1 - (d / w) ** 2, 0, 1) ** .7; east = X > cx
    k = np.where(east, np.where(n1 > .5, .95, .5), .38); bank = WL + .9 + np.maximum(d - w, 0) * k + (n3 - .5) * 1.2; return np.where(d < w, np.minimum(h, bed), np.minimum(h, np.where(d < 60, bank, h))), d - w
def make(q):
    h, bog, balka = build(); A = q.A; mk = lambda n, P, w, cut=1.1, smooth=0: R_.__setitem__(n, (road(h, P, w, cut, smooth), w))
    for n, P in enumerate(PATHS): mk(f'p{n}', [(*p, None) for p in P], 2.4, .8, 13)
    mk('rail', RAIL, 9, .9); mk('niin', NIIN, 5, smooth=31); mk('farm', FARMR, 5, smooth=31); mk('sci', SCIR, 5, smooth=31); mk('chu', CHUR, 4, .8); mk('south', SOUTH, 5, smooth=21); mk('zave', ZAVE, 6, smooth=31); mk('zavw', ZAVW, 5, smooth=31); mk('hill', HILL, 6, 1.1); mk('street', STREET, 6, smooth=31); mk('niir', NIIR, 7, smooth=0); mk('vchr', VCHR, 7); mk('zavr', ZAVR, 8, smooth=0); mk('trunk', TRUNK, 8)
    for x, y in ((250, 77),): m = (abs(X - x) < 5) & (abs(Z - 905) < 7); h[m] = y                 # переезд
    h, rd = river(h); hi = np.round(h).astype(int); zz, xx = np.meshgrid(np.arange(NZ), np.arange(N), indexing='ij'); u = np.random.default_rng(5).random((NZ, N)); gz, gx = np.gradient(h); sl = np.hypot(gx, gz)
    grass, dirt, cd, st = R.id('grass_block', snowy='false'), R.id('dirt'), R.id('coarse_dirt'), R.id('stone'); Y = np.arange(H)[:, None, None]; A[:] = np.where(Y <= hi, np.where(Y > hi - 4, dirt, np.where((Y > hi - 9) & (n5 > .5), T('limestone'), st)), 0)
    rock = np.where(n5 < .45, st, np.where(n6 < .5, T('limestone'), T('crushed'))); top = np.where((n5 > .64) | (u < .015), cd, grass); top = np.where(sl > 1.25, np.where((hi > 84) | (sl > 1.8), rock, np.where(n5 < .5, cd, T('clay_yellow'))), top)
    m = (rd < 5 + n2 * 5) & (hi <= WL + 2); top = np.where(m, np.where(n5 > .5, T('sand_brown'), np.where(n3 > .5, R.id('gravel'), cd)), top); top = np.where((rd < 0) | (hi < WL - 1), np.where(n3 > .5, R.id('gravel'), T('clay_gray')), top); m = bog & (hi <= 71); top = np.where(m, np.where(n5 > .55, R.id('mud'), np.where(n3 > .52, R.id('podzol', snowy='false'), grass)), top); top = np.where(balka & (n5 > .4) & (hi < 75), T('crushed'), top); top = np.where((hi > 96) & (n5 > .52) & (sl > .7), rock, top); A[hi, zz, xx] = top
    A[np.maximum(hi - 1, 0)[sl > 1.25], zz[sl > 1.25], xx[sl > 1.25]] = rock[sl > 1.25]; A[np.maximum(hi - 2, 0)[sl > 1.5], zz[sl > 1.5], xx[sl > 1.5]] = rock[sl > 1.5]
    # дороги
    kinds = [('rail', 'rail')] + [(n, 'path') for n in R_ if n[0] == 'p'] + [(n, 'dirt') for n in ('niin', 'farm', 'sci', 'chu', 'south', 'zave', 'zavw')] + [('street', 'dirt'), ('hill', 'asphalt'), ('niir', 'asphalt'), ('vchr', 'asphalt'), ('zavr', 'asphalt'), ('trunk', 'asphalt')]
    drop = paint(q, h, hi, [(*R_[n], k) for n, k in kinds], rd < 1.5, zz, xx)
    wet = np.zeros((NZ, N), bool)
    for y in range(58, WL + 1): m = (hi < y) & ((rd < 40) | bog | balka); A[y][m & (A[y] == 0)] = R.id('water', level=0); wet |= m
    dd = np.minimum.reduce([d - w / 2 + (2 if n[0] == 'p' else 0) for n, (d, w) in R_.items()]); return dict(h=h, hi=hi, sl=sl, wet=wet, bog=bog, riv=rd, road=dd, drop=drop, balka=balka)
if __name__ == '__main__':
    import time; t = time.time(); q = Q(); I = make(q); topview(q, '/tmp/ztop.png'); print(round(time.time() - t), 'с'); L_ = line([p for p in HILL]); print('дорога на гору', round(np.linalg.norm(np.diff(L_[:, :2], axis=0), axis=1).sum()))
