"""Какой асфальт где лежит. Дороги и дворы сначала кладутся обычным асфальтом, а в самом конце здесь переписываются по месту: город — ровный с заплатами, за городом — трещины, ямы, грязь по краям, под берёзами — листва, цеха — масло, военные — плиты, лагерь — мох. И стёртая разметка на прямых."""
from ground import *
ZONES_ = dict(baza=[('ind', (190, 192, 328, 330))], quarry=[('city', (200, 828, 430, 1002)), ('ind', (170, 196, 340, 434)), ('mil', (650, 428, 694, 474))], zona=[('old', (190, 150, 412, 320)), ('ind', (340, 517, 392, 548)), ('mil', (700, 326, 890, 400)), ('mil', (736, 396, 752, 476)), ('ind', (655, 588, 895, 870))], lager=[('camp', (96, 232, 306, 264)), ('old', (208, 330, 220, 398)), ('city', (100, 456, 410, 646)), ('ind', (110, 470, 168, 502))])
CROSS = dict(baza=[], quarry=[(301, 905, 'NSWE'), (264, 905, 'W')], zona=[(300, 253, 'S'), (776, 705, 'NS'), (776, 844, 'N')], lager=[(215, 510, 'EW'), (336, 510, 'W')])
LINES = dict(lager=[(x, z, z + 5) for z in (460, 479, 486) for x in range(178, 256, 4) if not (z == 460 and 206 < x < 222)])      # разметка мест на стоянке: столбец, от, до
KIND = ['asphalt', 'asphalt_city', 'asphalt_broken', 'asphalt_holes', 'asphalt_moss', 'asphalt_leaves', 'asphalt_dirt', 'asphalt_oil', 'asphalt_plates']; AS_, CI, BR, HO, MO, LE, DI, OI, PL = range(9)
def lay(q, hi):
    A = q.A; zz, xx = np.indices(hi.shape); nm = [n.split(':')[1] if n.startswith('staldecor:asphalt') else '' for n, _ in R.states]; isa = np.array([bool(n) for n in nm]); lev = np.array([int(dict(p).get('layers', 0)) if n else 0 for n, (_, p) in zip(nm, R.states)]); ty = np.full(hi.shape, -1)
    for dy in (-1, 0, 1): y = np.clip(hi + dy, 0, H - 1); m = isa[A[y, zz, xx]]; ty[m] = y[m]
    ok = ty >= 0; st = A[np.maximum(ty, 0), zz, xx]; lv = np.where(ok, lev[st], 0); e = ni.distance_transform_edt(ok); W_ = X.astype(int), Z.astype(int)
    def pct(f): o = np.zeros(hi.shape, np.float32); v = f[ok]; o[ok] = np.argsort(np.argsort(v, kind='stable'), kind='stable') / max(1, len(v)); return o
    big, mid, sml, lo = pct(n2 * .6 + n3 * .4), pct(n3 * .45 + n6 * .55), pct(n5), pct(n6 * .5 + n4 * .5)
    tr = np.zeros(hi.shape, np.float32); pin = tr.copy()      # стволы: лиственные и хвойные
    for i, (n, p) in enumerate(R.states):
        if n.startswith('stalflora:tree_') and dict(p).get('cell') == '0': c = (A == i).any(0); (pin if 'pine' in n else tr).__iadd__(c * (.35 if 'bush' in n or 'dead' in n else 1.))
    lf = ni.gaussian_filter(tr, 5.) * 157; fo = lf + ni.gaussian_filter(pin, 5.) * 157      # сколько деревьев в круге 7 блоков
    zone = np.zeros(hi.shape, int); names = ['out', 'city', 'ind', 'mil', 'old', 'camp']
    for z, b in ZONES_[NAME]: zone[(rect(*b) <= 0) | (rect(*b) < 2 + (n5 - .5) * 6)] = names.index(z)
    k = np.full(hi.shape, AS_); z = lambda n: zone == names.index(n); edge = lambda a, b: ((e < 1.6) & (sml > a)) | ((e < 2.6) & (sml > b))
    m = z('out'); k[m & (big > .6)] = BR; k[m & (mid < .15)] = MO; k[m & (mid > .74) & (big > .3)] = HO; k[m & (fo > 1.2) & (lo < .3)] = MO; k[m & edge(.42, .78)] = DI; k[m & ((lf > .3) & (lo > .74 - lf * .35) | (lo > .93))] = LE
    m = z('city'); k[m] = CI; k[m & (big > .74)] = AS_; k[m & (mid > .9)] = BR; k[m & (mid < .05)] = HO; k[m & edge(.74, .95)] = DI; k[m & ((lf > .25) & (lo > .72 - lf * .35) | (lo > .95))] = LE
    m = z('ind'); k[m & (big > .5)] = OI; k[m & (mid > .8)] = BR; k[m & (mid < .1)] = HO; k[m & edge(.55, .85)] = DI; k[m & (lf > .3) & (lo > .8 - lf * .3)] = LE
    m = z('mil'); k[m] = PL; k[m & edge(.62, .93)] = DI; k[m & (lf > .3) & (lo > .8 - lf * .3)] = LE
    m = z('old'); k[m] = CI; k[m & (big > .55)] = AS_; k[m & (mid > .82)] = BR; k[m & (mid < .24)] = MO; k[m & (lo > .93)] = HO; k[m & edge(.6, .88)] = DI; k[m & (lf > .25) & (lo > .7 - lf * .35)] = LE
    m = z('camp'); k[m] = MO; k[m & (big > .45)] = AS_; k[m & (mid > .85)] = BR; k[m & edge(.6, .9)] = DI; k[m & (lo > .6 - lf * .3)] = LE
    if NAME == 'lager': k[(lo > .8) & z('out')] = LE
    print('деревьев у дороги', np.round(np.percentile(lf[ok], (50, 75, 90, 97)), 2)); w = ni.gaussian_filter(ok.astype(np.float32), .8); sc = np.stack([ni.gaussian_filter(((k == i) & ok).astype(np.float32), .8) for i in range(9)]); k = np.argmax(sc, 0)      # без одиночных клеток
    # разметка: середина прямых ровных отрезков
    mk = np.zeros(hi.shape, int); flat = ok & (lv == 0)
    for ax in (0, 1):
        o = flat if ax == 0 else flat.T; g = np.zeros(o.shape, bool); C = np.full(o.shape[0], -1); 
        d = np.diff(np.pad(o.astype(np.int8), ((0, 0), (1, 1))), axis=1); runs = {}
        for r_, a in np.argwhere(d == 1): b = a + np.argmax(d[r_, a:] == -1); (6 <= b - a <= 14) and runs.setdefault((a + b - 1) // 2, []).append(r_)
        for c, rr in runs.items():
            for s_ in np.split(np.array(rr), np.where(np.diff(rr) > 1)[0] + 1):
                if len(s_) >= 9: s_ = s_[2:-2]; g[s_[(s_ % 9) < 3], c] = True
        g = g if ax == 0 else g.T; mk[g & (mk == 0)] = 1 + ax
    cr = np.zeros(hi.shape, bool)
    for cx, cz, dd in CROSS[NAME]:      # «зебра» поперёк дороги: 4 полосы-блока вдоль, перед ней стоп-линия
        for d_ in dd:
            vx, vz = dict(N=(0, -1), S=(0, 1), W=(-1, 0), E=(1, 0))[d_]; t = 0
            while t < 16 and (ok[cz + vz * t - 7 if vx == 0 else cz - 7, cx - 7 if vx == 0 else cx + vx * t] or ok[cz + vz * t if vx == 0 else cz + 7, cx + 7 if vx == 0 else cx + vx * t]): t += 1      # выйти из перекрёстка
            for a in range(t + 1, t + 7):
                x, z_ = cx + vx * a, cz + vz * a
                for sg in (-1, 1):
                    for b in range(0 if sg > 0 else 1, 9):
                        xx_, zz_ = (x + sg * b, z_) if vx == 0 else (x, z_ + sg * b)
                        if not flat[zz_, xx_]: break
                        cr[zz_, xx_] = True; mk[zz_, xx_] = (3 if vx == 0 else 4) if a < t + 5 else 0 if a == t + 5 else (5 if vx == 0 else 6) if sg == (1 if vx + vz > 0 else -1) * (1 if vx == 0 else -1) else 0
    mk[(k == DI) | (k == LE) | (k == HO) | (k == PL)] = 0; mk[~flat] = 0; mk[(sml > .8) & ~cr] = 0
    for x, a, b in LINES.get(NAME, ()): m = flat[a:b + 1, x]; mk[a:b + 1, x][m] = 1; k[a:b + 1, x][m] = np.where((k[a:b + 1, x][m] == DI) | (k[a:b + 1, x][m] == LE) | (k[a:b + 1, x][m] == HO), AS_, k[a:b + 1, x][m])
    for i, n in enumerate(KIND):
        for j in np.unique(lv[ok & (k == i)]): m = ok & (k == i) & (lv == j); A[ty[m], zz[m], xx[m]] = T(n + '_layer', layers=int(j)) if j else T(n)
    for v in range(1, 7):
        for i in range(8): m = ok & (mk == v) & (k == i); A[ty[m], zz[m], xx[m]] = T(KIND[i], mark=v) if m.any() else 0
    c = np.bincount(k[ok], minlength=9); print('асфальт:', {n: f'{v * 100 // max(1, ok.sum())}%' for n, v in zip(KIND, c)}, 'разметка', int((mk > 0).sum()), 'переходы', int(cr.sum())); return k, ok, mk
if __name__ == '__main__':      # проба на готовой карте
    import pickle; q = Q(); q.A = np.load(WD + '/A.npy'); S = pickle.load(open(WD + '/S.pkl', 'rb')); R.states[:] = S[0]; R.ids.clear(); R.ids.update({v: i for i, v in enumerate(S[0])}); k, ok, mk = lay(q, S[3]); P = np.array([(120, 120, 120), (70, 70, 70), (60, 90, 200), (0, 0, 255), (60, 160, 60), (0, 200, 255), (40, 80, 110), (0, 0, 0), (230, 230, 230)], np.uint8); im = np.full((NZ, N, 3), (90, 130, 90), np.uint8); im[ok] = P[k[ok]]; im[mk > 0] = (255, 120, 255); cv2.imwrite(f'/tmp/k_{NAME}.png', im)
