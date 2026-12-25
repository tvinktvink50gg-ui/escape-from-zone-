"""Что потерялось при переносе: исходник glTF против пушки в паке. python3 srccheck.py <пак> <scene.gltf> <ид> <вперёд ±x|y|z> <вверх ±x|y|z> [выход.jpg]
Модель автора накладывается на пушку из пака (масштаб и сдвиг подбираются сами), у каждого куска исходника меряется, какая доля поверхности есть в паке.
Красным на картинке — чего в паке нет. Осознанно снятое (прицел, сошки, патроны) тоже покажет — смотреть глазами."""
import sys, os, json, numpy as np, cv2
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import gltfload, gltf_gun, packview as pv

def sample(P, I, n, rng):
    a, b, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]; w = np.linalg.norm(np.cross(b - a, c - a), axis=1) + 1e-12
    k = rng.choice(len(I), n, p=w / w.sum()); u, v = rng.random((2, n)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    return a[k] + (b - a)[k] * u[:, None] + (c - a)[k] * v[:, None], w.sum() / 2

def pack_tris(pack, gid, skip=('additional', 'bullet', 'shell')):
    geo = json.load(open(f'{pack}/assets/zone/geo_models/gun/{gid}_geo.json'))['minecraft:geometry'][0]; T = []
    for b in geo['bones']:
        pm = b.get('poly_mesh')
        if not pm or not pm['polys'] or b['name'].endswith('_illuminated') or b['name'].startswith(('lefthand', 'righthand')): continue
        P = np.array(pm['positions'], float); q = np.array(pm['polys'])[:, :, 0]; T.append(P[q[:, [0, 1, 2]]]); m = q[:, 3] != q[:, 2]; T.append(P[q[m][:, [0, 2, 3]]])
    return np.concatenate(T)

def source(path, fwd, up):
    g, parts = gltfload.load(path); s = lambda a: (1 if a[0] == '+' else -1) * np.eye(3)['xyz'.index(a[1])]
    f, u = s(fwd), s(up); r = np.cross(f, u); M = np.stack([-r, u, -f])                      # пак: −x — правый бок, вперёд −z
    C = [(p, t) for p in parts for t in gltf_gun.components(p['P'], p['I'])]; return parts, C, M

def fit(A, B):
    """A → B: общий масштаб и сдвиг (оси уже совпали). Перебор масштаба и сдвига вдоль ствола по числу совпавших точек, потом уточнение: простая подгонка сползает, если дуло или приклад у пушки уже другие"""
    la, lb = np.percentile(A, [1, 99], 0), np.percentile(B, [1, 99], 0); s0 = (lb[1] - lb[0])[2] / (la[1] - la[0])[2]; tb = cKDTree(B); X0 = A[::max(1, len(A) // 2500)]; best = (-1, 0, 0)
    def icp(X, s, t, lims, it=8):
        for lim in lims:
            for _ in range(it):
                Y = X * s + t; d, i = tb.query(Y, workers=-1); m = d < lim
                if m.sum() < 50: return s, t
                a, b = X[m], B[i[m]]; ca, cb = a.mean(0), b.mean(0); s = float(((a - ca) * (b - cb)).sum() / ((a - ca) ** 2).sum()); t = cb - s * ca
        return s, t
    for k in np.linspace(.92, 1.10, 19):
        for e in (0, .5, 1):                                                                         # совместить конец приклада, середину, дуло
            s = s0 * k; t = lb.mean(0) - s * la.mean(0); za = la[0][2] * (1 - e) + la[1][2] * e; zb = lb[0][2] * (1 - e) + lb[1][2] * e; t[2] = zb - s * za; t[1] = lb[1][1] - s * la[1][1]
            s, t = icp(X0, s, t, (.8, .3), 5); n = float((tb.query(X0 * s + t, workers=-1)[0] < .06).mean())
            if n > best[0]: best = (n, s, t)
    s, t = icp(A, best[1], best[2], (.2, .08, .05)); return s, t, float((tb.query(A * s + t, workers=-1)[0] < .05).mean())

def run(pack, path, gid, fwd, up, out=None, tol=.09):
    rng = np.random.default_rng(1); parts, C, M = source(path, fwd, up); T = pack_tris(pack, gid); flat = T.reshape(-1, 3); B, _ = sample(flat, np.arange(len(flat)).reshape(-1, 3), 400000, rng); S = []
    for p, t in C:
        q, ar = sample(p['P'] @ M.T, p['I'][t], 400, rng); S.append((q, ar))
    ar = np.array([a for _, a in S]); w = np.concatenate([np.full(max(1, int(4e4 * a / ar.sum())), k) for k, a in enumerate(ar)]); A = np.stack([S[k][0][rng.integers(400)] for k in w]); s, t, med = fit(A, B); tb = cKDTree(B); res = []
    for k, (q, a) in enumerate(S):
        d, _ = tb.query(q * s + t, workers=-1); res.append((float((d > tol).mean()), a * s * s, (q * s + t).min(0), (q * s + t).max(0)))
    print(f'{gid}: кусков {len(C)}, масштаб {s:.4f}, совпало {med*100:.0f}%')
    for k, (f, a, lo, hi) in enumerate(res):
        if f > .25 and a > .05: print(f'  {k:4d} нет {f*100:3.0f}%  площадь {a:6.2f}  x {lo[0]:.2f}…{hi[0]:.2f} y {lo[1]:.2f}…{hi[1]:.2f} z {lo[2]:.2f}…{hi[2]:.2f}')
    V, U = [], []                                                                                    # картинка: исходник, потерянное — красным
    for k, (p, tr) in enumerate(C):
        I = p['I'][tr]; Q = (p['P'] @ M.T) * s + t; N = p['N'] @ M.T; d, _ = tb.query(Q[I].mean(1)); lost = d > tol
        X = np.concatenate([Q[I], np.zeros((len(I), 3, 2)), N[I]], 2); X[..., 3] = np.where(lost, .75, .25)[:, None]; X[..., 4] = .5; V.append(X)
    V = np.concatenate(V).reshape(-1, 8).astype(np.float32); tex = np.zeros((8, 8, 4), np.uint8); tex[..., 3] = 255; tex[:, :4, :3] = 120; tex[:, 4:] = (30, 30, 230, 255); lo, hi = V[:, :3].min(0), V[:, :3].max(0); c = (lo + hi) / 2; L = (hi - lo).max()
    Tp, tx, _ = pv.load(pack, gid); ims = [pv.render(v, x, c + np.array([sd * L * 1.05, L * .25, 0]), c, 40, 1000, 420) for v, x in ((V, tex), (Tp, tx)) for sd in (1, -1)]; cv2.imwrite(out or f'/tmp/sc_{gid}.jpg', np.vstack([np.hstack(ims[:2]), np.hstack(ims[2:])])); return s, t, res
if __name__ == '__main__': run(*sys.argv[1:6], *(sys.argv[6:7]))
