"""Лёгкие (low-poly) модели костюмов с развёрткой и запечённой текстурой.
Координаты — пиксели модели Minecraft: y вверх от ступней, перед = -z, шея на y=24."""
import numpy as np

# ------------------------------------------------------------------ примитивы
class Prim:
    """Набор квадов одного материала. Вершины каждого острова развёртки свои."""
    def __init__(self, bone, mat, kind, r=0.0):
        self.bone, self.mat, self.kind, self.r = bone, mat, kind, r
        self.V, self.N, self.UV, self.I, self.Q = [], [], [], [], []   # I — номер острова у вершины
        self.islands = []                                                 # (w, h) в пикселях модели

    def island(self, w, h):
        self.islands.append((max(w, 0.05), max(h, 0.05))); return len(self.islands) - 1

    def vert(self, v, n, uv, isl):
        self.V.append(v); self.N.append(n); self.UV.append(uv); self.I.append(isl); return len(self.V) - 1

    def done(self):
        self.V, self.N, self.UV = np.array(self.V, float), np.array(self.N, float), np.array(self.UV, float)
        self.I, self.Q = np.array(self.I, int), np.array(self.Q, int)
        return self

def _rot(rot, mx=1):
    ax, ay, az = np.radians(rot); ay *= mx; az *= mx
    Rx = np.array([[1, 0, 0], [0, np.cos(ax), -np.sin(ax)], [0, np.sin(ax), np.cos(ax)]])
    Ry = np.array([[np.cos(ay), 0, np.sin(ay)], [0, 1, 0], [-np.sin(ay), 0, np.cos(ay)]])
    Rz = np.array([[np.cos(az), -np.sin(az), 0], [np.sin(az), np.cos(az), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx

DETAIL = 0   # уровень детализации: 0 — полная модель, 1 — средняя (фаски вместо скруглений, вдвое меньше сегментов), 2 — дальняя (простые коробки, мелочь выкинута)


def _tseg(seg):
    return seg if DETAIL == 0 else (max(5, seg // 2 + 1) if DETAIL == 1 else 4)


def rbox(p, lo, hi, r, seg=1):
    """Параллелепипед с фаской/скруглением радиуса r: seg=1 — фаска, 2–3 — скругление."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    c, h = (lo + hi) / 2, (hi - lo) / 2
    r = max(0.01, min(r, *(h * 0.95)))
    for axis in range(3):
        b, cc = [k for k in range(3) if k != axis]
        for sgn in (-1, 1):
            def ts(hh):
                e = r / hh
                if seg <= 0: return np.array([-1.0, 1.0])
                if seg <= 1: return np.array([-1, -1 + e, 1 - e, 1])
                inner = [-1 + e * (1 - np.cos(np.pi / 2 * k / seg)) for k in range(seg + 1)]
                return np.array(inner + [-x for x in inner[::-1]])
            tb, tc = ts(h[b]), ts(h[cc])
            isl = p.island(2 * h[b], 2 * h[cc])
            idx = np.zeros((len(tb), len(tc)), int)
            for i, u in enumerate(tb):
                for j, v in enumerate(tc):
                    q = np.zeros(3); q[axis] = sgn; q[b] = u; q[cc] = v
                    pt = q * h
                    inner = np.clip(pt, -(h - r), h - r)
                    d = pt - inner
                    ln = np.linalg.norm(d)
                    pos = c + inner + (d / ln * r if ln > 1e-9 else 0)
                    nrm = d / ln if ln > 1e-9 else q
                    idx[i, j] = p.vert(pos, nrm, ((u + 1) * h[b], (v + 1) * h[cc]), isl)
            for i in range(len(tb) - 1):
                for j in range(len(tc) - 1):
                    a0, a1, a2, a3 = idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]
                    p.Q.append((a0, a1, a2, a3) if (sgn > 0) != (axis == 1) else (a0, a3, a2, a1))

def tube(p, path, rad, seg=10, cap=True):
    path = np.array(path, float); k = len(path)
    rad = np.broadcast_to(np.array(rad, float), (k,))
    T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    ref = np.array([0, 1, 0.0]) if abs(T[0][1]) < 0.9 else np.array([1, 0, 0.0])
    nrm = np.cross(T[0], ref); nrm /= np.linalg.norm(nrm)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    circ = 2 * np.pi * rad.max()
    isl = p.island(circ, L[-1])
    rows = []
    for i in range(k):
        nrm = nrm - T[i] * np.dot(nrm, T[i]); nrm /= np.linalg.norm(nrm)
        bb = np.cross(T[i], nrm); row = []
        for s in range(seg + 1):
            a = 2 * np.pi * s / seg
            d = np.cos(a) * nrm + np.sin(a) * bb
            row.append(p.vert(path[i] + d * rad[i], d, (circ * s / seg, L[i]), isl))
        rows.append((row, nrm.copy(), bb.copy()))
    for i in range(k - 1):
        for s in range(seg):
            a, b2 = rows[i][0][s], rows[i][0][s + 1]
            c, d = rows[i + 1][0][s], rows[i + 1][0][s + 1]
            p.Q.append((a, c, d, b2))
    if cap:
        for end, sgn in ((0, -1), (k - 1, 1)):
            row, n0, b0 = rows[end]; rr = rad[end]
            isl = p.island(2 * rr, 2 * rr)
            ci = p.vert(path[end], T[end] * sgn, (rr, rr), isl)
            ring = []
            for s in range(seg + 1):
                a = 2 * np.pi * s / seg
                d = np.cos(a) * n0 + np.sin(a) * b0
                ring.append(p.vert(path[end] + d * rr, T[end] * sgn, (rr + np.cos(a) * rr, rr + np.sin(a) * rr), isl))
            for s in range(seg):
                p.Q.append((ci, ring[s + 1], ring[s], ring[s]) if sgn < 0 else (ci, ring[s], ring[s + 1], ring[s + 1]))

def arc(c, r, a0, a1, ax='y', n=10):
    t = np.linspace(a0, a1, n)
    if ax == 'y': return np.stack([c[0] + r * np.cos(t), np.full(n, c[1]), c[2] + r * np.sin(t)], 1)
    return np.stack([np.full(n, c[0]), c[1] + r * np.cos(t), c[2] + r * np.sin(t)], 1)

def bez(p0, p1, p2, p3, n=8):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = map(np.array, (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3

# ------------------------------------------------------------------ сборщик
class Builder:
    """API как у прежнего, но лёгкая геометрия. kind: 0 — обычный, 1 — светится, 2 — стекло."""
    rscale = 0.42

    def __init__(self, pal):
        self.pal = pal; self.prims = []; self.yoff = 0.0; self.decals = []

    def _emit(self, emit):
        return 2 if emit == 'glass' else (1 if emit else 0)

    def _mat(self, mat, emit):
        if emit == 'glass':
            self.pal.setdefault('glass', self.pal.get('glow')); return 'glass'
        if not isinstance(mat, str):
            name = 'c_%02x%02x%02x' % tuple(int(x * 255) for x in mat)
            self.pal[name] = '#' + name[2:]; return name
        return mat

    def _mirror(self, p, mx, bone):
        p.done()
        if mx < 0:
            p.V[:, 0] *= -1; p.N[:, 0] *= -1; p.Q = p.Q[:, ::-1]
            p.bone = bone.replace('right', 'left')
        self.prims.append(p)

    def box(self, bone, lo, hi, r, mat, n=6, emit=False, mirror=False, round_ax=None, soft=False, rot=(0, 0, 0), pivot=None):
        rr = r if soft else max(0.15, r * self.rscale)
        seg = (2 if soft else 1) if DETAIL == 0 else (1 if DETAIL == 1 else 0)
        if DETAIL == 2 and max(np.abs(np.array(hi, float) - np.array(lo, float))) < 0.8: return   # мелочь вдали не видна
        for mx in ([1, -1] if mirror else [1]):
            lo2, hi2 = np.array(lo, float), np.array(hi, float)
            lo2[1] += self.yoff; hi2[1] += self.yoff
            p = Prim(bone, self._mat(mat, emit), self._emit(emit), rr)
            rbox(p, lo2, hi2, rr, seg)
            p.done()
            if any(rot):
                R = _rot(rot)
                pv = np.array(pivot, float) + [0, self.yoff, 0] if pivot is not None else (lo2 + hi2) / 2
                p.V = (p.V - pv) @ R.T + pv; p.N = p.N @ R.T
            p.V, p.N, p.UV, p.I, p.Q = list(p.V), list(p.N), list(p.UV), list(p.I), list(map(tuple, p.Q))
            self._mirror(p, mx, bone)

    def tube(self, bone, path, rad, mat, seg=8, mirror=False, emit=False):
        for mx in ([1, -1] if mirror else [1]):
            pts = np.array(path, float).copy(); pts[:, 1] += self.yoff
            p = Prim(bone, self._mat(mat, emit), self._emit(emit)); tube(p, pts, rad, _tseg(seg))
            self._mirror(p, mx, bone)

    def cyl(self, bone, p0, p1, rad, mat, seg=10, bevel=0.0, mirror=False, emit=False):
        p0, p1 = np.array(p0, float), np.array(p1, float)
        seg = max(6, min(seg, 12))
        if DETAIL == 2 and rad < 0.45: return
        if bevel > 0 and DETAIL < 2:
            d = (p1 - p0) / np.linalg.norm(p1 - p0)
            path = [p0, p0 + d * bevel, p1 - d * bevel, p1]; rads = [rad - bevel * 0.7, rad, rad, rad - bevel * 0.7]
        else:
            path, rads = [p0, p1], rad
        self.tube(bone, path, rads, mat, seg, mirror, emit)

    def ribbed(self, bone, path, rad, mat, ribs=8, mirror=False):
        self.tube(bone, bez(*path, n=8), rad, 'hose', seg=7, mirror=mirror)

    def rivets(self, bone, pts, z_dir, mat='bolt', mirror=False, r=0.28):
        pass   # заклёпки рисуются в текстуре

    def finish(self):
        return self.prims

def _flap(self, bone, x, y, z, w, L, mat, face, rot):
    """тонкая полоска ткани: два квада (лицо и изнанка), висит вниз от точки крепления"""
    import numpy as np
    p = Prim(bone, self._mat(mat, False), 0, 0.0)
    if face in ('f', 'b'): a, u = np.array([x - w / 2, y, z]), np.array([w, 0, 0])
    else: a, u = np.array([x, y, z - w / 2]), np.array([0, 0, w])
    dn = np.array([0, -L, 0])
    V = [a, a + u, a + u + dn, a + dn]
    n = np.cross(u, dn); n = n / np.linalg.norm(n)
    R = _rot(rot); pv = np.array([x, y + self.yoff, z])
    V = [(np.array(v) + [0, self.yoff, 0] - pv) @ R.T + pv for v in V]; n = n @ R.T
    for sgn, order in ((1, (0, 1, 2, 3)), (-1, (3, 2, 1, 0))):
        isl = p.island(w, L)
        ids = [p.vert(V[i], n * sgn, ((1 if i in (1, 2) else 0) * w, (1 if i in (2, 3) else 0) * L), isl) for i in range(4)]
        p.Q.append(tuple(ids[i] for i in order))
    self._mirror(p, 1, bone)
Builder.flap = _flap
