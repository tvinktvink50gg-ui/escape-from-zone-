"""Свои складные прицельные вместо коробочек add_irons: python3 irons.py <пак> [ид,ид]  (один раз; метка — кость irons73)
Целик с кольцом и мушка с ушками на зажимах планки; без прицела подняты (кость sight), с прицелом сложены (sight_folded). Размеры в мм, y = 0 — верх планки."""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import numpy as np, packpatch as pp, addparts as ap, cv2
from scopekit import S, pi2, ex, side, ring, cyl, lathe, frame, rrect, screw, nut, put, fix
def base(L=26):
    """зажим и ушки шарнира"""
    c = [ex([(-13, 4.6), (13, 4.6), (14.6, 3), (14.6, -3.8), (11.4, -6.6), (8.9, -5), (10.9, -2.7), (8.4, 0), (-8.4, 0), (-10.9, -2.7), (-8.9, -5), (-11.4, -6.6), (-14.6, -3.8), (-14.6, 3)], -L / 2, L / 2, .9)]
    for x in (-9.6, 6.6): c.append(side([(-5.6, 3.6), (5.6, 3.6), (4.4, 9.2), (2.4, 11), (-2.4, 11), (-4.4, 9.2)], x, x + 3, .6))
    c += [put(cyl(1.7, -11.2, 11.2, .4, 18), 'x', (0, 7.4, 0))]; c += [put(t, 'x', (14.4, -.4, -5)) for t in nut(3.4, 2.6)] + [put(t, '-x', (-14.4, -.4, -5)) for t in screw(3.2, 1.8)]; return c
def stem(H, top):
    y0, y1 = 4.9, H - top; w = 12.4; return [frame(rrect(w, y1 - y0, 2.2, (0, (y0 + y1) / 2)), rrect(w - 6.2, max(y1 - y0 - 7.5, 2.4), 1.1, (0, (y0 + y1) / 2 + 1.2)), -1.7, 1.7, .5), put(cyl(3.3, -6.2, 6.2, .5, 22), 'x', (0, 7.4, 0))]
def rear(H): return stem(H, 6.2) + [ring(8.4, 4.5, -1.9, 1.9, .7, 40) + [0, H, 0], ring(5.4, 3.9, -.7, .7, .3, 32) + [0, H, 0], put(cyl(3.6, 5.6, 11.2, .6, teeth=16, k=.45), 'x', (0, 7.4 + (H - 13) * .45, 0))]
def front(H):
    a = np.radians(np.linspace(122, 418, 26)); O = np.c_[8.6 * np.cos(a), 8.6 * np.sin(a)]; I = np.c_[6.2 * np.cos(a), 6.2 * np.sin(a)]; return stem(H, 6.6) + [ex(np.r_[O, I[::-1]] + [0, H - .4], -3.4, 3.4, .5), put(cyl(2.5, 0, 3.2, .4, 20), '-y', (0, H - 7.6 + 3.2, 0)), put(lathe([(0, 0), (0, 1.35), (6.6, 1.0), (7.6, .95), (7.6, 0)], 16), '-y', (0, H, 0))]
def turn(T, a, h=7.4):
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); q = np.asarray(T, float) - [0, h, 0]; return np.stack([q[..., 0], q[..., 1] * c - q[..., 2] * s, q[..., 1] * s + q[..., 2] * c], -1) + [0, h, 0]
# пушка: (верх планки, z целика, z мушки, высота линии над планкой мм, длина зажима)
AT = dict(aug=(10.62, 2.6, -7.9, 38, 26), l96a1=(10.11, -.5, -8.2, 38, 26), g36=(None, 1.8, -11.6, 36, 26), g28=(10.19, 2.7, -25.9, 38, 26), p90=(12.53, 3.1, -3.3, 24, 24), vector=(9.39, 5.2, -7.2, 27, 24))
def m249(pack):
    """у M249 прицельные свои и стоят на одной линии: убрать приставленные коробочки, глаз — в отверстие целика"""
    geo = pp.load(pack, 'm249'); bones = geo['minecraft:geometry'][0]['bones']; B = {b['name']: b for b in bones}; n = 0
    if 'irons73' in B: return
    for bn, box in (('lower', [(-.77, 10.41, -28.68, .76, 13.9, -27.4)]), ('cover', [(-.77, 12.38, -.58, .77, 14.8, .66)])):
        pm = B[bn]['poly_mesh']; P, k = ap.parts_of(pm); Q = pm['polys']; q = np.array(Q)[:, :, 0]; keep = np.ones(len(Q), bool)
        for i in np.unique(k):
            v = P[np.unique(q[k == i])]; lo, hi = v.min(0), v.max(0)
            if any((lo >= np.array(b[:3]) - .02).all() and (hi <= np.array(b[3:]) + .02).all() for b in box): keep[k == i] = False
        pm['polys'] = [p for p, z in zip(Q, keep) if z]; n += (~keep).sum()
    pm = B['cover']['poly_mesh']; P = np.array(pm['positions'], float); r = np.hypot(P[:, 0] + .125, P[:, 1] - 12.63); s = (r < .17) & (P[:, 2] > 6.7) & (P[:, 2] < 7.2); P[s, 0] = -.125 + (P[s, 0] + .125) * 1.45; P[s, 1] = 12.63 + (P[s, 1] - 12.63) * 1.45; pm['positions'] = P.round(5).tolist(); print('  отверстие шире: точек', int(s.sum()))
    B['iron_view']['pivot'] = [-.125, 12.63, 13.0]; bones.insert(bones.index(B['sight']) + 1, dict(name='irons73', parent=B['sight']['parent'], pivot=[0, 0, 0])); pp.save(pack, 'm249', geo); print('m249: снято граней', n)
def boxes(geo, ry):
    """основания старых коробочек: 12-гранные бруски на планке"""
    pm = {b['name']: b for b in geo['minecraft:geometry'][0]['bones']}['lower']['poly_mesh']; P, k = ap.parts_of(pm); q = np.array(pm['polys'])[:, :, 0]; keep = np.ones(len(q), bool)
    for i in np.unique(k):
        v = P[np.unique(q[k == i])]; lo, hi = v.min(0), v.max(0)
        if (k == i).sum() <= 14 and lo[1] > ry - .1 and ry + .2 < hi[1] < ry + .9 and abs(lo[0] + hi[0]) < .05 and hi[0] > .3: keep[k == i] = False
    pm['polys'] = [p for p, z in zip(pm['polys'], keep) if z]; print('  старых коробочек: граней', int((~keep).sum()))
def run(pack, g):
    if g == 'm249': return m249(pack)
    ry, zr, zf, H, L = AT[g]; geo = pp.load(pack, g); bones = geo['minecraft:geometry'][0]['bones']; B = {b['name']: b for b in bones}
    if 'irons73' in B: print(g, 'уже'); return
    if ry: boxes(geo, ry)
    P, k = ap.parts_of(B['lower']['poly_mesh']); q = np.array(B['lower']['poly_mesh']['polys'])[:, :, 0]
    if g != 'm249' and B['sight'].get('poly_mesh'): B['sight'].pop('poly_mesh')
    a_, b_, c_ = P[q[:, 0]], P[q[:, 1]], P[q[:, 2]]; w = np.linalg.norm(np.cross(b_ - a_, c_ - a_), axis=1); rng = np.random.default_rng(1); i_ = rng.choice(len(q), 400000, p=w / w.sum()); u, v = rng.random((2, len(i_))); f_ = u + v > 1; u[f_], v[f_] = 1 - u[f_], 1 - v[f_]; X = a_[i_] + (b_ - a_)[i_] * u[:, None] + (c_ - a_)[i_] * v[:, None]
    top = lambda z: float(np.percentile(X[(abs(X[:, 2] - z) < .7) & (abs(X[:, 0]) < .4) & (X[:, 1] > 8)][:, 1], 99.5))
    if ry is None: ry = top(zr); print(g, 'верх планки', round(ry, 2), 'у мушки', round(top(zf), 2) if zf else '')
    yf = ry if zf is None or AT[g][0] is not None else top(zf)
    if H is None: H = (B['iron_view']['pivot'][1] - ry) / S
    eye = ry + H * S; at = lambda T, y, z: np.concatenate([np.asarray(t) for t in T]) * S + [0, y, z]; Gs = []
    for z, y, f, a in ((zr, ry, rear, -90), (zf, yf, front, 90)):
        if z is None: continue
        h = (eye - y) / S; lf = f(h); Gs += [(['lower'], at(base(L), y, z), 'dark', 34), (['sight'], at(lf, y, z), 'dark', 34), (['sight_folded'], at([turn(t, a) for t in lf], y, z), 'dark', 34)]
    i = bones.index(B['sight']); 
    if 'sight_folded' not in B: bones.insert(i + 1, dict(name='sight_folded', parent=B['sight']['parent'], pivot=B['sight']['pivot']))
    bones.insert(i + 1, dict(name='irons73', parent=B['sight']['parent'], pivot=[0, 0, 0])); print(g, 'линия', round(B['iron_view']['pivot'][1], 2), '->', round(eye, 2)); B['iron_view']['pivot'][1] = round(eye, 4); B['iron_view']['pivot'][0] = 0.; pp.save(pack, g, geo)
    area = sum(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2 for _, t, _, _ in Gs); W = cv2.imread(f'{pack}/assets/zone/textures/gun/uv/{g}.png').shape[1]; ap.grow(pack, g, int(np.ceil(area * 80 ** 2 * 3.0 / (W * .8) / 32) * 32)); ap.add(pack, g, Gs, dens=80)
if __name__ == '__main__':
    for g in (sys.argv[2].split(',') if len(sys.argv) > 2 else [*AT, 'm249']): run(sys.argv[1], g)
