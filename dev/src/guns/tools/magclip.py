"""Магазин не должен проходить сквозь пушку: python3 tools/magclip.py <пак> [ид,ид] [-v]
По кадрам перезарядки берёт точки магазина (нового и старого — additional_magazine) в системе корпуса и считает, сколько их внутри корпуса,
кроме хода по шахте (магазин на оси, без перекоса). Печатает худшую долю точек и время."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import animview as av
from handpose import FK
ROCK = {'aks74u', 'saiga', 'ak74m'}                                       # откидывают магазин на зацепе внутри коробки: без сдвига вбок снаружи не видно
H = .12                                                                      # клетка
def solid(polys, names):
    """клетки (y,z) → список занятых отрезков по x (между самой левой и самой правой гранью в клетке), отдельно верх/низ не нужен"""
    T = np.vstack([polys[n].reshape(-1, 3, 8)[:, :, :3] for n in names if n in polys]); lo = T.reshape(-1, 3).min(0) - H; sh = np.ceil((T.reshape(-1, 3).max(0) + H - lo) / H).astype(int); a = np.full((sh[1], sh[2]), 9e9); b = -a
    for t in T:
        e = max(np.ptp(t[:, 1]), np.ptp(t[:, 2])); n = int(min(60, e / H * 1.5)) + 1; u, v = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, n + 1)); m = u + v <= 1.0001; p = t[0] + u[m][:, None] * (t[1] - t[0]) + v[m][:, None] * (t[2] - t[0])
        iy, iz = ((p[:, 1] - lo[1]) / H).astype(int), ((p[:, 2] - lo[2]) / H).astype(int); np.minimum.at(a, (iy, iz), p[:, 0]); np.maximum.at(b, (iy, iz), p[:, 0])
    return lo, a, b
def inside(S, p, d=.1):
    lo, a, b = S; iy, iz = np.floor((p[:, 1] - lo[1]) / H).astype(int), np.floor((p[:, 2] - lo[2]) / H).astype(int); ok = (iy >= 0) & (iz >= 0) & (iy < a.shape[0]) & (iz < a.shape[1]); r = np.zeros(len(p), bool); r[ok] = (p[ok, 0] > a[iy[ok], iz[ok]] + d) & (p[ok, 0] < b[iy[ok], iz[ok]] - d); return r
def scan(pack, gid, names=('reload_tactical', 'reload_empty', 'inspect'), step=1 / 30):
    bones, polys, anims, tex, V, vs = av.load(pack, gid); R = {}
    if 'mag_standard' not in polys: return R
    M0 = np.unique(polys['mag_standard'][:, :3].round(2), axis=0); M0 = M0[np.linspace(0, len(M0) - 1, min(500, len(M0))).astype(int)]; S = solid(polys, [n for n in polys if n not in ('mag_standard', 'bullet', 'additional_magazine')]); base = inside(S, M0)
    for a in names:
        if a not in anims or gid in ('mossberg', 'r870', 'spas'): continue
        A = anims[a]; L = A['animation_length']; out = []
        for t in np.arange(0, L, step):
            pose = av.pose_at(A, anims['static_idle'], t); fk = FK(bones); B = fk.world('lower', pose) @ np.linalg.inv(fk.world('lower', {}))
            for n in ('mag_standard', 'additional_magazine'):
                if n == 'additional_magazine' and n not in pose or av.hidden(fk, n, pose): continue
                D = np.linalg.inv(B) @ fk.world(n, pose) @ np.linalg.inv(fk.world(n, {})); p = (np.c_[M0[:, 0], 24 - M0[:, 1], M0[:, 2], np.ones(len(M0))] @ D.T)[:, :3]; p[:, 1] = 24 - p[:, 1]
                ang = np.degrees(np.arccos(np.clip((np.trace(D[:3, :3]) - 1) / 2, -1, 1))); c = p.mean(0) - M0.mean(0); f = float(inside(S, p).mean())
                out.append((t, n[:3], f, ang, *c))
        R[a] = (float(base.mean()), out)
    return R
if __name__ == '__main__':
    pack = sys.argv[1]; ids = sys.argv[2].split(',') if len(sys.argv) > 2 else sorted(f[:-9] for f in os.listdir(os.path.join(pack, 'assets/zone/geo_models/gun')) if f.endswith('_geo.json'))
    for g in ids:
        for a, (b, o) in scan(pack, g).items():
            bad = [r for r in o if (r[2] > .06 and (r[3] > 14 or abs(r[4]) > .35) or r[2] > .025 and abs(r[4]) > .5) and not (g in ROCK and abs(r[4]) < .15)]          # не на оси шахты и внутри корпуса
            if '-v' in sys.argv:
                for r in o[::3]: print(g, a, '%.2f %s внутри %.2f угол %.0f сдвиг %.1f %.1f %.1f' % r)
            w = max(bad, key=lambda r: r[2]) if bad else None
            print('%-8s %-16s %s' % (g, a, 'ок' if not bad else 'ПРОХОДИТ: до %.0f%% точек, худшее на %.2f с (%s, угол %.0f°, сдвиг %.1f/%.1f/%.1f), всего %.2f с' % (w[2] * 100, w[0], w[1], *w[3:7], len(bad) / 30)), flush=True)
