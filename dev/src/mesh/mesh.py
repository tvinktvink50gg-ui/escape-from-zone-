"""Процедурные скруглённые модели костюмов (координаты в пикселях модели Minecraft, y вверх, перед = -z)."""
import numpy as np

class Mesh:
    def __init__(self):
        self.parts = {}   # bone -> list of (V[n,3], N[n,3], C[n,3], F[m,3], emissive)

    def add(self, bone, V, N, F, col, emit=False, wear=None):
        C = np.tile(np.array(col, float), (len(V), 1))
        if wear is not None: C = C * wear[:, None]
        self.parts.setdefault(bone, []).append((V, N, C, F, emit))

def hexc(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])

_rng = np.random.default_rng(7)

def _grid_faces(n):
    """Точки на гранях куба [-1,1]^3 и треугольники."""
    P, F = [], []
    lin = np.linspace(-1, 1, n + 1)
    for axis in range(3):
        for sgn in (-1, 1):
            base = len(P)
            for i in range(n + 1):
                for j in range(n + 1):
                    p = [0, 0, 0]
                    a, b = [k for k in range(3) if k != axis]
                    p[axis] = sgn; p[a] = lin[i]; p[b] = lin[j]
                    P.append(p)
            for i in range(n):
                for j in range(n):
                    v0 = base + i * (n + 1) + j; v1 = v0 + 1; v2 = v0 + (n + 1); v3 = v2 + 1
                    # ориентация наружу
                    t1, t2 = (v0, v2, v1), (v1, v2, v3)
                    if (sgn > 0) == (axis == 1): t1, t2 = (v0, v1, v2), (v1, v3, v2)
                    F += [t1, t2]
    return np.array(P, float), np.array(F, int)

_cache = {}

def rbox(lo, hi, r, n=6, round_ax=(1, 1, 1)):
    """Скруглённый параллелепипед: lo, hi — углы, r — радиус скругления."""
    if n not in _cache: _cache[n] = _grid_faces(n)
    P, F = _cache[n]
    lo, hi = np.array(lo, float), np.array(hi, float)
    c, h = (lo + hi) / 2, (hi - lo) / 2
    r = min(r, *(h * 0.98))
    rr = np.array([r if a else 1e-4 for a in round_ax])
    # равномерная сетка: сгущаем у рёбер
    Q = np.sign(P) * np.abs(P) ** 0.8
    pt = Q * h
    inner = np.clip(pt, -(h - rr), h - rr)
    d = pt - inner
    dn = d / np.maximum(np.linalg.norm(d / rr, axis=1, keepdims=True), 1e-9)
    V = c + inner + dn
    N = d / rr / rr
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    edge = np.clip((np.abs(N) > 0.3).sum(1) - 1, 0, 2) / 2.0    # 0 — плоско, 1 — угол
    return V, N, F, edge

def tube(path, rad, seg=10, cap=True):
    """Трубка вдоль ломаной path (k,3)."""
    path = np.array(path, float)
    k = len(path)
    T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    ref = np.array([0, 1, 0.0]) if abs(T[0][1]) < 0.9 else np.array([1, 0, 0.0])
    V, N, F = [], [], []
    nrm = np.cross(T[0], ref); nrm /= np.linalg.norm(nrm)
    for i in range(k):
        nrm = nrm - T[i] * np.dot(nrm, T[i]); nrm /= np.linalg.norm(nrm)
        b = np.cross(T[i], nrm)
        rr = rad[i] if hasattr(rad, '__len__') else rad
        for s in range(seg):
            a = 2 * np.pi * s / seg
            d = np.cos(a) * nrm + np.sin(a) * b
            V.append(path[i] + d * rr); N.append(d)
    for i in range(k - 1):
        for s in range(seg):
            a, b2 = i * seg + s, i * seg + (s + 1) % seg
            c, d = a + seg, b2 + seg
            F += [(a, c, b2), (b2, c, d)]
    V, N = np.array(V), np.array(N)
    if cap:
        for end, sgn in ((0, -1), (k - 1, 1)):
            ci = len(V); V = np.vstack([V, path[end]]); N = np.vstack([N, T[end] * sgn])
            for s in range(seg):
                a, b2 = end * seg + s, end * seg + (s + 1) % seg
                F.append((ci, b2, a) if sgn < 0 else (ci, a, b2))
    return V, N, np.array(F), np.zeros(len(V))

def cyl(p0, p1, rad, seg=14, bevel=0.0):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    if bevel > 0:
        d = (p1 - p0) / np.linalg.norm(p1 - p0)
        path = [p0, p0 + d * bevel, p1 - d * bevel, p1]
        rads = [rad - bevel, rad, rad, rad - bevel]
        return tube(path, rads, seg)
    return tube([p0, p1], rad, seg)

def arc(c, r, a0, a1, ax='y', n=10):
    t = np.linspace(a0, a1, n)
    if ax == 'y': return np.stack([c[0] + r * np.cos(t), np.full(n, c[1]), c[2] + r * np.sin(t)], 1)
    if ax == 'z': return np.stack([c[0] + r * np.cos(t), c[1] + r * np.sin(t), np.full(n, c[2])], 1)
    return np.stack([np.full(n, c[0]), c[1] + r * np.cos(t), c[2] + r * np.sin(t)], 1)

def bez(p0, p1, p2, p3, n=12):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = map(np.array, (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3

class Builder:
    def __init__(self, pal):
        self.m = Mesh(); self.pal = pal

    def col(self, mat):
        return hexc(self.pal[mat]) if isinstance(mat, str) else np.array(mat)

    rscale = 0.42
    yoff = 0.0

    def box(self, bone, lo, hi, r, mat, n=6, emit=False, mirror=False, round_ax=(1, 1, 1), soft=False, rot=(0, 0, 0), pivot=None):
        r = r if soft else max(0.18, r * self.rscale)
        for mx in ([1, -1] if mirror else [1]):
            l2, h2 = np.array(lo, float), np.array(hi, float)
            if mx < 0: l2[0], h2[0] = -hi[0], -lo[0]
            l2[1] += self.yoff; h2[1] += self.yoff
            V, N, F, edge = rbox(l2, h2, r, n, round_ax)
            if any(rot):
                ax, ay, az = np.radians(rot); az *= mx; ay *= mx
                Rx = np.array([[1, 0, 0], [0, np.cos(ax), -np.sin(ax)], [0, np.sin(ax), np.cos(ax)]])
                Ry = np.array([[np.cos(ay), 0, np.sin(ay)], [0, 1, 0], [-np.sin(ay), 0, np.cos(ay)]])
                Rz = np.array([[np.cos(az), -np.sin(az), 0], [np.sin(az), np.cos(az), 0], [0, 0, 1]])
                R = Rz @ Ry @ Rx
                pv = np.array(pivot, float) + [0, self.yoff, 0] if pivot is not None else (l2 + h2) / 2
                if pivot is not None and mx < 0: pv[0] = -pv[0]
                V = (V - pv) @ R.T + pv; N = N @ R.T
            noise = 1 + _rng.normal(0, 0.06, len(V))
            wear = noise * (1 + 0.45 * edge) if not emit else None
            b = bone if mx > 0 else bone.replace('right', 'left')
            self.m.add(b, V, N, F, self.col(mat), emit, wear)

    def tube(self, bone, path, rad, mat, seg=10, mirror=False, emit=False):
        for mx in ([1, -1] if mirror else [1]):
            p = np.array(path, float).copy(); p[:, 0] *= mx; p[:, 1] += self.yoff
            V, N, F, _ = tube(p, rad, seg)
            if mx < 0: F = F[:, ::-1]
            b = bone if mx > 0 else bone.replace('right', 'left')
            self.m.add(b, V, N, F, self.col(mat), emit, 1 + _rng.normal(0, 0.03, len(V)))

    def cyl(self, bone, p0, p1, rad, mat, seg=14, bevel=0.0, mirror=False, emit=False):
        for mx in ([1, -1] if mirror else [1]):
            a, b2 = np.array(p0, float), np.array(p1, float); a[0] *= mx; b2[0] *= mx; a[1] += self.yoff; b2[1] += self.yoff
            V, N, F, _ = cyl(a, b2, rad, seg, bevel)
            if mx < 0: F = F[:, ::-1]
            bn = bone if mx > 0 else bone.replace('right', 'left')
            self.m.add(bn, V, N, F, self.col(mat), emit, 1 + _rng.normal(0, 0.03, len(V)))

    def rivets(self, bone, pts, z_dir, mat='bolt', mirror=False, r=0.28):
        import numpy as _np
        for p in pts:
            p = _np.array(p, float); d = _np.array(z_dir, float)
            self.cyl(bone, p, p + d * 0.25, r, mat, seg=6, mirror=mirror)

    def ribbed(self, bone, path, rad, mat, ribs=8, mirror=False):
        """Гофрированный шланг."""
        p = bez(*path, n=ribs * 4 + 1)
        rads = [rad * (1.12 if i % 4 == 0 else 0.95) for i in range(len(p))]
        self.tube(bone, p, rads, mat, seg=8, mirror=mirror)


def _vnoise(P, scale, seed):
    """Плавный 3D-шум (сумма синусов) для пятен грязи и износа."""
    r = np.random.default_rng(seed)
    out = np.zeros(len(P))
    for k in range(6):
        d = r.normal(size=3); d /= np.linalg.norm(d)
        f = scale * (1.6 ** k) * r.uniform(0.7, 1.3)
        out += np.sin(P @ d * f + r.uniform(0, 6.28)) / (1.5 ** k)
    return out / 2.2

def finish(mesh, ao_r=1.6, ao_k=0.55):
    """Запекает в цвета вершин: затенение в щелях (AO), пятна грязи, светлые потёртые края."""
    from scipy.spatial import cKDTree
    allV = np.vstack([p[0] for ps in mesh.parts.values() for p in ps])
    tree = cKDTree(allV)
    for bone, ps in mesh.parts.items():
        out = []
        for V, N, C, F, emit in ps:
            if emit: out.append((V, N, C, F, emit)); continue
            occ = np.zeros(len(V))
            for d in (0.6, 1.2, 1.9):
                q = V + N * d
                cnt = np.array([len(x) for x in tree.query_ball_point(q, d * 0.8)])
                occ += np.clip(cnt / 18.0, 0, 1)
            ao = 1 - ao_k * np.clip(occ / 3, 0, 1)
            dirt = _vnoise(V, 0.35, 11)
            grime = 1 - 0.18 * np.clip(dirt, 0, 1) - 0.08 * np.clip(-N[:, 1], 0, 1)   # низ грязнее
            rust = np.clip(_vnoise(V, 0.6, 5) - 0.55, 0, 1) * 1.6
            C2 = C * (ao * grime)[:, None]
            C2 = C2 * (1 - rust[:, None] * 0.5) + rust[:, None] * 0.5 * np.array([0.36, 0.22, 0.12])
            out.append((V, N, C2, F, emit))
        mesh.parts[bone] = out
    return mesh
