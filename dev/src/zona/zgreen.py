"""Деревья, трава, камыш — общие для «Зоны» и лагеря."""
from kit import *
def green(clear, sites, warm=lambda x, z: False):
    """лес и трава. clear — [(прямоугольник, отступ)], где лес не растёт; sites — дворы (высокой травы нет); warm — где меньше хвойных"""
    OF = {}
    for l in open(D + '/../map18/off.txt'): n, v = l.strip().split(':'); a = [int(t) for t in v.strip(',').split(',')]; OF[n] = [a[i:i + 3] for i in range(0, len(a), 3)]
    hi, rd, wet, rv, bog = I['hi'], I['road'], I['wet'], I['riv'], I['bog']; cd, pod = R.id('coarse_dirt'), R.id('podzol', snowy='false'); mud = R.id('mud'); ed = np.minimum(np.minimum(X - P0, P1 - X), np.minimum(Z - PZ0, PZ1 - Z)); f = (n4 * .55 + n2 * .45 > .46) | (ed < 20) | (hi > 90)
    for b, m in clear: f &= rect(*b) > m + (n2 - .5) * 6
    f &= ~bog & (rv > 7); full = np.zeros((NZ, N), bool); bl = ni.binary_dilation(s.occ, iterations=3) | (rd < 3.4) | wet | (rv < 3) | (I['sl'] > 1.9); nt = 0; site = np.minimum.reduce([rect(*b) for b in sites]) < 1 if sites else np.zeros((NZ, N), bool)
    def tree(x, z, t):
        y = int(hi[z, x]) + 1; C_ = OF[t]
        for a, b, c in C_:
            xx, yy, zz = x + a, y + b, z + c
            if not (0 <= xx < N and 0 <= zz < NZ) or full[zz, xx] or s.occ[zz, xx] or q.A[yy, zz, xx]: return 0
        for i, (a, b, c) in enumerate(C_): q.A[y + b, z + c, x + a] = R.id('stalflora:tree_' + t, cell=i, rot=0); full[z + c, x + a] = True
        full[max(0, z - 1):z + 2, max(0, x - 1):x + 2] = True; return 1
    for x, z, t in PLANT: nt += tree(x, z, t)
    for gz in range(2, NZ - 6, 4):
        for gx in range(2, N - 6, 4):
            x, z = gx + r.randint(0, 3), gz + r.randint(0, 3); far = ed[z, x] < -50
            if bl[z, x] or r.random() > (.45 if far else .1 if bog[z, x] else .64 if f[z, x] else .012 if site[z, x] else .03): continue
            u, k = r.random(), n1[z, x] + (0 if warm(x, z) else .12) + (.1 if hi[z, x] > 88 else 0)
            t = r.choice(['dead_1', 'dead_2', 'dead_3']) if u < (.7 if bog[z, x] else .06) else r.choice(['bush_1', 'bush_2', 'bush_3']) if u < .2 or bog[z, x] else r.choice(['log_1', 'log_2', 'stump_1', 'stump_2']) if u < .245 else r.choice(['spruce_1', 'spruce_2', 'pine_1', 'pine_2']) if k > .53 else r.choice(['birch_1', 'birch_2', 'birch_3', 'pine_1', 'birch_2']); nt += tree(x, z, t)
    dt = R.id('dirt'); air = q.A == 0; e = np.zeros_like(air); e[:, 1:] |= air[:, :-1]; e[:, :-1] |= air[:, 1:]; e[..., 1:] |= air[..., :-1]; e[..., :-1] |= air[..., 1:]; e &= q.A == dt; q.A[e] = cd                # срезы земли — щебнистая глина, а не «кирпичная» грязь
    u = np.random.default_rng(8).random((NZ, N)); zz, xx = np.indices((NZ, N)); top = q.A[hi, zz, xx]; ab = q.A[np.minimum(hi + 1, H - 1), zz, xx]; ok = np.isin(top, [GB, cd, pod, mud]) & (ab == 0) & (hi < H - 3); m = ok & f & (u < .3) & (top == GB); q.A[hi[m], zz[m], xx[m]] = pod; dn = .42 + .35 * n2; GR = lambda k, **p: R.id('stalflora:' + k, **p)
    ok &= ~(ni.binary_dilation(s.occ, iterations=2) & (np.random.default_rng(9).random((NZ, N)) < .62)); shore = ni.binary_dilation(wet, iterations=3) & ~wet; m = ok & (shore | bog & (n3 > .5)) & (u < .5); q.A[hi[m] + 1, zz[m], xx[m]] = GR('sedge'); m2 = m & (u < .3) & (q.A[np.minimum(hi + 2, H - 1), zz, xx] == 0); q.A[hi[m2] + 1, zz[m2], xx[m2]] = GR('reeds', half='lower'); q.A[hi[m2] + 2, zz[m2], xx[m2]] = GR('reeds', half='upper'); ok &= ~m
    for lo, hi_, b in ((0, .5, GR('zone_grass')), (.5, .7, GR('dry_grass')), (.7, .78, GR('weeds'))): m = ok & (u >= dn * lo) & (u < dn * hi_); q.A[hi[m] + 1, zz[m], xx[m]] = b
    nr = ni.binary_dilation(s.occ, iterations=4) | site; m = ok & ~f & ~nr & (u >= dn * .78) & (u < dn * .94) & (q.A[np.minimum(hi + 2, H - 1), zz, xx] == 0); q.A[hi[m] + 1, zz[m], xx[m]] = GR('zone_tall_grass', half='lower'); q.A[hi[m] + 2, zz[m], xx[m]] = GR('zone_tall_grass', half='upper'); m = ok & f & (u > .86); q.A[hi[m] + 1, zz[m], xx[m]] = GR('fern'); print('деревьев', nt)
