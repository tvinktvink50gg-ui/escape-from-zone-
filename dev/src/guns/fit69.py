"""Точечные правки 0.69: python3 fit69.py <пак> aks74u|l85a1|groza — один раз на модели до правки
АКС-74У — дуло тоньше и короче; L85A1 — мушка и целик на одной линии (раньше глаз смотрел над обоими); «Гроза» — сквозное отверстие в целике"""
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import packpatch as pp
def aks74u(pack):
    geo = pp.load(pack, 'aks74u'); B = {b['name']: b for b in geo['minecraft:geometry'][0]['bones']}; pm = B['lower']['poly_mesh']; P = np.array(pm['positions'], float); ax = 8.2; r = np.hypot(P[:, 0], P[:, 1] - ax); s = (P[:, 2] < -14.05) & (r < .95)
    k = np.interp(P[:, 2], [-18, -16.7, -16.3, -14.78, -14.05], [.74, .80, .82, .86, .93])          # раструб уже всего, к стволу сходит на нет
    P[s, 0] *= k[s]; P[s, 1] = ax + (P[s, 1] - ax) * k[s]; z = P[:, 2].copy(); P[s, 2] = -14.05 + (z[s] + 14.05) * .86; pm['positions'] = P.round(5).tolist(); d = (-14.05 + (-17.84 + 14.05) * .86) + 17.84
    for n in ('muzzle_pos', 'muzzle_flash', 'refit_muzzle_view'): B[n]['pivot'][2] = round(B[n]['pivot'][2] + d, 3)
    print('вершин', s.sum(), 'короче на', round(d, 2)); pp.save(pack, 'aks74u', geo)
def l85a1(pack):
    geo = pp.load(pack, 'l85a1'); B = {b['name']: b for b in geo['minecraft:geometry'][0]['bones']}; pm = B['lower']['poly_mesh']; P = np.array(pm['positions'], float); Y = 12.62          # середина отверстия целика
    s = (abs(P[:, 0]) < .08) & (P[:, 1] > 12.45) & (P[:, 1] < 12.56) & (P[:, 2] < -6) & (P[:, 2] > -6.8); P[s, 1] = Y; pm['positions'] = P.round(5).tolist(); v = B['iron_view']['pivot']; B['iron_view']['pivot'] = [0, Y, 13.8]; print('мушка', s.sum(), v, '->', B['iron_view']['pivot']); pp.save(pack, 'l85a1', geo)
def bore(pm, c, r, z0, z1, n=20):
    """просверлить отверстие вдоль ствола: грани между z0 и z1 режутся по кругу, развёртка и картинка остаются прежними"""
    P, N, U = (np.array(pm[k], float) for k in ('positions', 'normals', 'uvs')); Q = np.array(pm['polys']); a = np.linspace(0, 2 * np.pi, n, endpoint=False); C = np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]; keep, out = [], []
    for q in Q:
        t = np.c_[P[q[:3, 0]], N[q[:3, 1]], U[q[:3, 2]]]; lo, hi = t[:, :3].min(0), t[:, :3].max(0)
        if hi[2] < z0 or lo[2] > z1 or hi[0] < c[0] - r or lo[0] > c[0] + r or hi[1] < c[1] - r or lo[1] > c[1] + r: keep.append(q.tolist()); continue
        R = [t[i] for i in range(3)]; parts = []
        for i in range(n):
            A, B = C[i], C[(i + 1) % n]; d = lambda v: (B[0] - A[0]) * (v[1] - A[1]) - (B[1] - A[1]) * (v[0] - A[0]); I, O = [], []          # > 0 — внутри
            for v, w in zip(R, R[1:] + R[:1]):
                dv, dw = d(v), d(w); (I if dv >= 0 else O).append(v)
                if (dv >= 0) != (dw >= 0): m = v + (w - v) * dv / (dv - dw); I.append(m); O.append(m)
            if len(O) > 2: parts.append(O)
            R = I
            if len(R) < 3: break
        if len(R) < 3: keep.append(q.tolist()); continue
        out += [(g[0], g[i], g[i + 1]) for g in parts for i in range(1, len(g) - 1)]
    pm['polys'] = keep; T = np.array(out); dark = U[np.array(keep)[:, 0, 2]][0]
    w = T[:, :, 6:8].reshape(-1, 2); W = [np.array([[C[i][0], C[i][1], z0], [C[(i + 1) % n][0], C[(i + 1) % n][1], z0], [C[(i + 1) % n][0], C[(i + 1) % n][1], z1], [C[i][0], C[i][1], z1]]) for i in range(n)]
    uv = T[np.abs(T[:, :, 2] - T[:, :, 2].max()).max(1) < .02][:, :, 6:8].reshape(-1, 2).mean(0) if (np.abs(T[:, :, 2] - T[:, :, 2].max()).max(1) < .02).any() else w.mean(0)
    for f in W:
        m = -np.r_[f[:2, :2].mean(0) - c, 0]; m /= np.linalg.norm(m)
        for t in ((0, 2, 1), (0, 3, 2)): T = np.concatenate([T, np.array([[np.r_[f[j], m, uv] for j in t]])])
    o = [len(pm[k]) for k in ('positions', 'normals', 'uvs')]; X = T.reshape(-1, 8); pm['positions'] += X[:, :3].round(5).tolist(); pm['normals'] += X[:, 3:6].round(4).tolist(); pm['uvs'] += X[:, 6:].round(6).tolist()
    pm['polys'] += [[[o[0] + i, o[1] + i, o[2] + i] for i in (3 * k, 3 * k + 1, 3 * k + 2, 3 * k + 2)] for k in range(len(T))]; print('разрезано граней', len(Q) - len(keep), 'новых', len(T))
def groza(pack):
    geo = pp.load(pack, 'groza'); B = {b['name']: b for b in geo['minecraft:geometry'][0]['bones']}; Y = 13.71; bore(B['lower']['poly_mesh'], np.array([0, Y]), .185, -2.45, -.13)          # целик был глухой; мушка — ровно на этой высоте
    B['iron_view']['pivot'] = [0, Y, 6.0]; pp.save(pack, 'groza', geo)
if __name__ == '__main__': globals()[sys.argv[2]](sys.argv[1])
