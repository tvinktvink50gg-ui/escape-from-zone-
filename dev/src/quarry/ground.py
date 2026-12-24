"""Общее для всех карт: шумы, полоса под дорогу, дорога без ступенек, вид сверху. Свою форму земли каждая карта описывает в своём terr.py."""
from qw import *
import cv2; from scipy import ndimage as ni
X, Z = np.meshgrid(np.arange(N, dtype=np.float32), np.arange(NZ, dtype=np.float32)); ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
_ns = lambda *a: (lambda t: np.concatenate([t, t[-2:-2 - (NZ - N):-1]]))(noise(N, *a)); n1, n2, n3, n4 = _ns(200, 5, 1), _ns(60, 4, 2), _ns(22, 3, 3), _ns(90, 4, 4); n5, n6 = _ns(9, 3, 6), _ns(14, 3, 7)      # за 1024 — зеркало: прежняя часть карты не меняется
      # n5, n6 — пятна поверхности
def rect(x0, z0, x1, z1): return np.hypot(np.maximum(np.maximum(x0 - X, X - x1), 0), np.maximum(np.maximum(z0 - Z, Z - z1), 0))      # расстояние до прямоугольника
def line(pts, step=1.):
    P = np.array(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]; t = np.arange(0, s[-1], step); from scipy.interpolate import PchipInterpolator as PI; return np.stack([PI(s, P[:, i])(t) if len(P) > 2 else np.interp(t, s, P[:, i]) for i in range(P.shape[1])], 1)
def road(h, pts, w, cut=1.1, smooth=0):
    """выровнять полосу под дорогу: точки (x, z, y); y=None — по рельефу. Возвращает расстояние до оси и долю полосы"""
    P = [(x, z, h[min(NZ - 1, max(0, int(z))), min(N - 1, max(0, int(x)))] if y is None else y) for x, z, y in pts]; Lp = line(P); 
    if smooth: Lp[:, 2] = ni.uniform_filter1d(np.array([h[int(np.clip(z, 0, NZ - 1)), int(np.clip(x, 0, N - 1))] for x, z, _ in Lp]), smooth, mode='nearest')
    m = np.ones((NZ, N), np.uint8); q = np.round(Lp[:, :2]).astype(int); k = (q >= 0).all(1) & (q[:, 0] < N) & (q[:, 1] < NZ); m[q[k, 1], q[k, 0]] = 0; d, (iz, ix) = ni.distance_transform_edt(m, return_indices=True); yy = np.zeros((NZ, N), np.float32); yy[q[k, 1], q[k, 0]] = Lp[k, 2]; y = yy[iz, ix]; y = np.where(d < 26, ni.gaussian_filter(y, 1.6), y); e = np.maximum(d - w / 2, 0); h[:] = np.where(d <= w / 2, y, np.where(h > y, np.minimum(h, y + e * cut), np.where(e < 14, np.maximum(h, y - e * .7), h))); return d
LAY = {R.id('staldecor:' + m + '_layer', layers=k): k for m in ('asphalt', 'asphalt_broken', 'dirt_road', 'crushed') for k in range(1, 8)}
def smooth_(q, h, hi, m, zz, xx):
    """дорога без ступенек: дробная высота — слоями по 1/8 блока. hi — верхняя занятая клетка (вместе со слоем); возвращает, насколько поверхность ниже её верха"""
    A = q.A; drop = np.zeros(h.shape, np.float32); fl = np.floor(h + 1e-3).astype(int); k = np.round((h - fl) * 8).astype(int); fl = np.where(k == 8, fl + 1, fl); k = np.where((k == 8) | (k < 0), 0, k); lv = fl + k / 8; bump = ni.maximum_filter(np.where(m, lv, -99), 3) - ni.minimum_filter(np.where(m, lv, 999), 3) > .05; mat = A[hi, zz, xx]
    for v in np.unique(mat[m]):
        n = R.states[v][0]
        if n not in ('staldecor:asphalt', 'staldecor:asphalt_broken', 'staldecor:dirt_road', 'staldecor:crushed', 'minecraft:coarse_dirt'): continue
        c = m & (mat == v); n = n if n[:4] == 'stal' else 'staldecor:dirt_road'; w = c & (hi > fl); A[hi[w], zz[w], xx[w]] = 0; A[fl[c], zz[c], xx[c]] = v
        for j in range(1, 8): e = c & (k == j); A[np.minimum(fl + 1, H - 1)[e], zz[e], xx[e]] = R.id(n + '_layer', layers=j); hi[e] = fl[e] + 1; drop[e] = 1 - j / 8
        e = c & (k == 0); hi[e] = fl[e]; e &= bump; A[fl[e], zz[e], xx[e]] = R.id(n + '_layer', layers=8)          # полная клетка на уклоне — тоже слоем: у обычного блока видна тёмная кромка
    return drop
PAL = {'grass_block': (92, 106, 62), 'dirt': (110, 85, 60), 'coarse_dirt': (105, 84, 60), 'water': (74, 110, 104), 'podzol': (92, 74, 48), 'stone': (125, 125, 125)}
def topview(q, f, s=1, box=None):
    global _tc
    import json; col = np.zeros((len(R.states), 3), np.float32)
    for i, (n, p) in enumerate(R.states):
        ns, k = n.split(':')
        if k in PAL: col[i] = PAL[k]
        elif ns == 'staldecor' and k != 'decor':
            im = cv2.imread(f'{DRES}/assets/staldecor/textures/block/t/{k.replace("_layer", "")}.png'); col[i] = im.reshape(-1, 3).mean(0)[::-1] if im is not None else 128
        elif k == 'decor': col[i] = (205, 120, 60)
        else: h_ = hash(k) % 60; col[i] = (120 + h_ - 30, 120, 110) if 'leaves' not in k and 'tree' not in k else (62, 84, 46); 
        if ns == 'stalflora': col[i] = (60, 80, 44) if k.startswith('tree') else (104, 112, 66)
    A = q.A if box is None else q.A[:, box[1]:box[3], box[0]:box[2]]; top = H - 1 - np.argmax((A != 0)[::-1], 0); zz, xx = np.indices(top.shape); c = col[A[top, zz, xx]]; g = np.gradient(ni.gaussian_filter(top.astype(np.float32), .7)); sh = np.clip(1 + (g[1] + g[0]) * -.16, .45, 1.5); im = np.clip(c * sh[..., None] * (.75 + (top[..., None] - 60) / 160), 0, 255).astype(np.uint8); cv2.imwrite(f, cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST)[..., ::-1])
def paint(q, h, hi, roads, skip, zz, xx):
    """полотно дорог: roads — (расстояние до оси, ширина, вид) от второстепенных к главным; skip — где не красить (русло). Возвращает drop для слоёв"""
    A = q.A; cd = R.id('coarse_dirt'); rm = np.zeros((NZ, N), bool)
    for d, w_, kind in roads:
        ok = ~skip
        if kind == 'path': m = (d < 1.25 + (n3 - .5) * 1.5) & (n5 < .66) & ~rm & ok; A[hi[m], zz[m], xx[m]] = np.where(n6 > .62, cd, T('dirt_road'))[m]; rm |= m; continue
        if kind != 'rail': rm |= (d < w_ / 2 + (3.2 if kind == 'asphalt' else 1.4)) & ok
        br = w_ / 2 + (n3 - .5) * (1.6 if kind == 'asphalt' else 2.2); m = (d < br) & ok
        if kind == 'rail': A[hi[m], zz[m], xx[m]] = T('crushed'); continue
        if kind == 'asphalt': A[hi[m], zz[m], xx[m]] = np.where(n5 * .6 + n2 * .4 > .54, T('asphalt_broken'), T('asphalt'))[m]; e = (d >= br) & (d < br + 2) & ok; A[hi[e], zz[e], xx[e]] = np.where(n5 < .72, T('crushed'), T('dirt_road'))[e]
        else: rut = abs(d - w_ * .27) < .8; A[hi[m], zz[m], xx[m]] = np.where(rut & (n5 > .4), T('crushed'), T('dirt_road'))[m]
    return smooth_(q, h, hi, rm, zz, xx)
