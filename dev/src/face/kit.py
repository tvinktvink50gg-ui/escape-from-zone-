"""Обувь и мелочи одежды для body.py: берцы со шнуровкой, рабочие ботинки, резиновые сапоги, накладные карманы, наколенники — формы полями расстояний (armor/gear/lib.py), своя краска.
Единицы u = 1/5 точки (x вправо, y вверх, z вперёд), левая нога (x > 0); правая — отражение. python3 kit.py [вид] → превью /tmp/kit.jpg"""
import sys, os; R0 = '/home/claude/escape-from-zone-/dev/src/'; sys.path[:0] = [R0 + 'armor/gear']
import numpy as np, lib; K = 5.
def grid(lo, hi, vx, cv=1.2):
    lib.CV, lib.VX = cv, vx; lib.LO = np.array(lo, float); lib.HI = np.array(hi, float); lib.SH = np.round((lib.HI - lib.LO) / vx).astype(int); lib.SM.clear()
grid((-1., -131., -15.), (23., -62., 25.), .30)
from lib import *; from scipy.spatial import cKDTree
def bodyenv():
    """расстояние до штанины (без ботинок) в нашей сетке"""
    f = '/home/claude/w/gear/legenv.npy'
    if os.path.exists(f): return np.load(f)
    b = np.load('/home/claude/w/gear/bodysurf.npz'); m = (b['W'][:, 5] > .5) & (b['V'][:, 1] < 22.6); V = b['V'][m] * K * [1, -1, -1]; N = b['N'][m] * [1, -1, -1]; t = cKDTree(V); ax = [lib.LO[i] + (np.arange(lib.SH[i]) + .5) * lib.VX for i in range(3)]; P = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3).astype(np.float32); d = np.empty(len(P), np.float32)
    for a in range(0, len(P), 400000): q = P[a:a + 400000]; r, i = t.query(q, 4); s = ((q[:, None] - V[i]) * N[i]).sum(2).mean(1); d[a:a + 400000] = np.where(s < 0, -r[:, 0], r[:, 0])
    d = ni.gaussian_filter(d.reshape(tuple(lib.SH)), 4.); np.save(f, d); return d
lib.ENV = bodyenv(); lib.env = lambda s=0: lib.ENV
MT.update(boot=('#2b2724', .20, .34, ('#6a5f52', .50), .55), welt=('#1a1918', .1, .10, ('#4a4742', .4), .6), lace=('#1d1c1b', .2, .05, ('#444', .2), .3), eyelet=('#6c6a62', .2, .8, ('#a5a39a', .5), .2), pocket=('#55593f', .10, .02, ('#7c7f63', .25), .22), padk=('#25272a', .15, .22, ('#5a5c5e', .45), .35), padw=('#34362f', .15, .05, ('#5a5c50', .3), .3), gum=('#232524', .16, .42, ('#4c4e4c', .3), .55))
SY = -128.6                                                     # подошва
def foot(g, o=0.):
    """колодка: носок к +z; o — припуск"""
    z = g.Z; c = 10.3 + .35 * ss(0, 14, z); w = np.interp(z, [-7.2, -4, 1, 8, 13, 17.6], [3.9, 4.5, 4.3, 5.6, 5.2, 3.7]); top = np.interp(z, [-7, -3, 1, 5, 9, 13, 18], [-112, -110, -111, -117.2, -121.4, -122.6, -123.6])
    a = np.abs(g.X - c) - w - o; e = smax(a, g.Y - top - o, 3.6); e = smax(e, np.maximum(-7.2 - z, z - 17.8) - o, 3.4); return smax(e, SY + 2.2 - g.Y, .4)
def shaft(g, top, o=0., wide=0.):
    t = np.clip((g.Y + 118) / 20, 0, 1); a, b = 5.7 + .9 * t + wide, 6.3 + .9 * t + wide; cx, cz = 10.5 + .35 * t, -.6 - .9 * t; r = np.sqrt(((g.X - cx) / a) ** 2 + ((g.Z - cz) / b) ** 2); return smax((r - 1) * a - o, np.maximum(g.Y - top, -121 - g.Y), .8)
def sole(g, o=.75, heel=True):
    z = g.Z; c = 10.3 + .35 * ss(0, 14, z); w = np.interp(z, [-7.2, -4, 1, 8, 13, 17.6], [3.9, 4.5, 4.1, 5.6, 5.2, 3.7]); d = smax(np.abs(g.X - c) - w - o, np.maximum(-7.2 - z, z - 17.8) - o, 3.2); d = smax(d, np.maximum(g.Y - SY - 2.9, SY - g.Y), .35)
    if heel: d = np.maximum(d, -box(g, (10, SY - .2, .2), (9, 1.0, 2.3), .3))
    return np.maximum(d, -np.where((np.abs(((z + 1.2) / 2.3) % 1 - .5) < .17) & (np.abs(g.X - c) > w - 1.1), (g.Y - SY) - .9, 9.))
def boots(t, top, rubber=False):
    B = (1, SY - 1, -12), (22, top + 4, 23); up = lambda o=0.: lambda g: smin(foot(g, o), shaft(g, top, o, .55 if rubber else 0), 3.2); f0 = up()
    if rubber:
        t.add('gum', *B, up(.35)); t.add('gum', *B, lambda g: np.maximum(up(.9)(g), np.abs(g.Y - top + 1.2) - 1.1)); t.add('gum', *B, lambda g: np.maximum(up(.75)(g), g.Y - SY - 4.6)); t.add('welt', *B, lambda g: sole(g, 1.0)); return
    t.add('boot', *B, f0)
    t.add('boot', *B, lambda g: smax(up(.55)(g), smax(g.Y + 114.5 + .35 * g.Z, g.Z + 1.5, .8), .3))                     # задник
    t.add('boot', *B, lambda g: smax(up(.45)(g), 11.2 - g.Z + .10 * (g.X - 10.4) ** 2 * .5, .3))                          # носок
    t.add('boot', *B, lambda g: smax(up(1.0)(g), np.abs(g.Y - top + 1.6) - 1.5, .7))                                       # мягкий край
    fz = lambda y: np.interp(y, [-121, -118, -114, -110, -100], [8.6, 6.6, 5.7, 5.6, 5.2]); fr = lambda y: float(fz(y)) + .55
    t.add('welt', *B, lambda g: smax(smax(up(.42)(g), np.abs(g.X - 10.5) - 1.55, .2), np.maximum(2.6 - g.Z, -120.6 - g.Y), .2))      # язык
    for s in (-1, 1): t.add('boot', *B, lambda g, s=s: smax(smax(up(.72)(g), np.abs((g.X - 10.5) * s - 2.75) - 1.05, .2), np.maximum(1.8 - g.Z, -121.4 - g.Y), .2))   # берцы вдоль шнуровки
    ys = np.arange(-119.6, top - 1.5, 2.55)
    for k, y in enumerate(ys):
        z0 = fr(y) + .35; z1 = fr(y + 2.3) + .35
        for s in (-1, 1):
            t.add('eyelet', *B, lambda g, y=y, z=z0, s=s: ell(g, (10.5 + s * 2.7, y, z - .25), (.62, .62, .55)))
            if k < len(ys) - 1: t.add('lace', *B, lambda g, y=y, a=z0, b=z1, s=s: cap(g, [(10.5 + s * 2.7, y, a + .1), (10.5, y + 1.2, (a + b) / 2 + .75), (10.5 - s * 2.7, y + 2.5, b + .1)], .40))
        t.add('lace', *B, lambda g, y=y, z=z0: cap(g, [(7.8, y, z + .1), (10.5, y, z + .6), (13.2, y, z + .1)], .38))
    y, z = ys[-1], fr(ys[-1]) + .9
    for s in (-1, 1): t.add('lace', *B, lambda g, s=s: np.minimum(cap(g, curve([(10.5, y, z), (10.5 + s * 2.2, y + 1.0, z + .9), (10.5 + s * 3.0, y - .8, z + .7), (10.5 + s * .4, y - .4, z + .3)], 8), .34), cap(g, [(10.5, y, z), (10.5 + s * 1.5, y - 3.4, z + .5)], .32)))
    t.add('welt', *B, lambda g: sole(g))
def cargo(t):
    """накладной карман на бедре"""
    L = (12, -90, -9), (23, -68, 9); y0 = -79.; rr = lambda g, hx, hy: np.maximum(np.abs(g.Z - .4) - hx, np.abs(g.Y - y0) - hy)
    t.add('pocket', *L, lambda g: smax(smax(g.D() - 1.35 - .25 * np.sin(g.Y * .9 + g.Z * .5), .1 - g.D(), .3), np.maximum(rr(g, 5.2, 7.2), 13.5 - g.X), .9)); t.add('pocket', *L, lambda g: smax(smax(g.D() - 2.0, .3 - g.D(), .3), np.maximum(np.maximum(np.abs(g.Z - .4) - 5.6, np.abs(g.Y - y0 - 5.4) - 2.3), 13.5 - g.X), .5))
    for z in (-3.0, 3.8): t.add('eyelet', *L, lambda g, z=z: ell(g, (0, 0, 0), (1, 1, 1)) * 0 + np.maximum(np.hypot(g.Z - z, g.Y - y0 - 4.2) - .7, np.maximum(g.D() - 2.4, 13.5 - g.X)))
def pads(t):
    """наколенник: скорлупа, мягкая подложка, два ремня"""
    L = (1, -106, -13), (21, -82, 17); ky = -94.2; oval = lambda g, a, b: np.sqrt(((g.X - 10.3) / a) ** 2 + ((g.Y - ky) / b) ** 2) - 1
    t.add('padw', *L, lambda g: smax(smax(g.D() - 1.5, -.3 - g.D(), .4), np.maximum(oval(g, 6.4, 8.2) * 6, 1.5 - g.Z), .8)); t.add('padk', *L, lambda g: smax(smax(g.D() - 3.1 + .5 * np.clip(oval(g, 5.4, 6.6) + 1, 0, 1), 1.0 - g.D(), .4), np.maximum(oval(g, 5.4, 6.6) * 5.4, 1.5 - g.Z), .9)); t.add('padk', *L, lambda g: np.maximum(np.maximum(g.D() - 3.6, np.abs(np.abs(g.Y - ky) - 2.0) - .55), np.maximum(oval(g, 3.8, 6.) * 4, 1.5 - g.Z)))
    for y in (ky + 5.2, ky - 5.6): t.add('padw', *L, lambda g, y=y: smax(np.abs(g.D() - .55) - .55, np.maximum(np.abs(g.Y - y) - 1.35, g.Z - 6.5), .2))
KIND = dict(army=(-98.5, dict(cargo=1, pads=1)), field=(-98.5, dict(cargo=1)), high=(-98.5, {}), work=(-107., {}), rubber=(-97., dict(rubber=1)))
_C = {}
def shape(kind, n):
    """→ поле, сетка левой ноги"""
    if (kind, n) in _C: return _C[kind, n]
    if kind not in _C:
        top, o = KIND[kind]; t = Item(); boots(t, top, bool(o.get('rubber')))
        if o.get('cargo'): cargo(t)
        if o.get('pads'): pads(t)
        _C[kind] = t, t.field()
    t, F = _C[kind]; V, T = mesh(F, n); _C[kind, n] = t, F, V, T; return _C[kind, n]
def make(kind, S, over, pocket=None, seed=1, n=2300):
    """→ [(место в точках игры, развёртка, нормаль)] для левой ноги, картинка S×S; pocket(P в точках) → цвет ткани штанов"""
    t, F, V, T = shape(kind, n); ex = None
    if pocket is not None:
        def ex(C, P, N, mt):
            k = mt == 'pocket'
            if k.any(): b = np.array([0x3f, 0x59, 0x55], np.float32).mean(); C[k] = pocket(P[k] / K * [1, -1, -1]) * np.clip(C[k].mean(1, keepdims=True) / 62, .5, 1.5)
            return C
    vm, ix, uv, im = bake(t, F, V, T.astype(np.uint32), S, over, None, seed, ex); X = soup_(F, V, ix, uv, vm); X[:, :3] *= np.array([1, -1, -1]) / K; X[:, 5:] *= [1, -1, -1]; return X, im
if __name__ == '__main__':
    rows = []
    for k in sys.argv[1:] or KIND:
        X, im = make(k, 1024, {}); A = X.copy(); A[:, [1, 2, 6, 7]] *= -1; c = np.array([2.1, -20.5, 0]); rows.append(np.hstack([pv.render(A.astype(np.float32), im, c + nrm(e) * 60, c, 17, 330, 420) for e in ((.15, .1, 1), (1, .15, .35), (1, .1, -.6), (-1, .2, .3))])); print(k, len(X) // 3)
    cv2.imwrite('/tmp/kit.jpg', np.vstack(rows)); cv2.imwrite('/tmp/kt.jpg', im)
