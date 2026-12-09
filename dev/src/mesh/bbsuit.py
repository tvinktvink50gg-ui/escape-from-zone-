"""Костюмы в стиле Blockbench: кубы (и цилиндры) + пиксельная текстура, покрашенная по мировым координатам.
Один источник -> .bbmodel (открывается в Blockbench) и .glb для stalzone (как export_glb.py).
Координаты — пиксели модели Minecraft: y вверх от ступней, перед = -z, шея на y=24 (как в lp.py)."""
import io, json, base64, struct, uuid, math
import numpy as np
from PIL import Image

PX = 4                         # текселей на единицу модели
BONES = ['head', 'body', 'right_arm', 'left_arm', 'right_leg', 'left_leg']
PIVOT = {'head': (0, 24, 0), 'body': (0, 24, 0), 'right_arm': (-5, 22, 0), 'left_arm': (5, 22, 0),
         'right_leg': (-1.9, 12, 0), 'left_leg': (1.9, 12, 0)}
MIRROR = {'right_arm': 'left_arm', 'left_arm': 'right_arm', 'right_leg': 'left_leg', 'left_leg': 'right_leg',
          'head': 'head', 'body': 'body'}


def rotm(rot):
    """Поворот (градусы) по осям X, Y, Z — используется только одна ось."""
    ax, ay, az = np.radians(rot)
    Rx = np.array([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]])
    Ry = np.array([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]])
    Rz = np.array([[math.cos(az), -math.sin(az), 0], [math.sin(az), math.cos(az), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


# грань куба: (имя, ось, знак, ось u, направление u, ось v (вниз по картинке), направление v)
# угол (0,0) картинки грани -> координаты; v растёт вниз.
FACES = {
    'north': (2, -1, 0, -1, 1, -1),   # смотрим с -z: слева +x
    'south': (2, +1, 0, +1, 1, -1),
    'east':  (0, +1, 2, -1, 1, -1),   # смотрим с +x: слева +z
    'west':  (0, -1, 2, +1, 1, -1),
    'up':    (1, +1, 0, +1, 2, +1),   # сверху: верх картинки = север (-z)
    'down':  (1, -1, 0, +1, 2, -1),   # снизу: верх картинки = юг (+z)
}


class Face:
    def __init__(self, el, name, corners, normal, w, h):
        self.el, self.name = el, name
        self.c = np.array(corners, float)          # 4 угла в мире: (0,0) (1,0) (1,1) (0,1) в координатах (u,v)
        self.n = np.array(normal, float)
        self.w, self.h = w, h                      # размеры в текселях
        self.rect = None                           # (x, y) в атласе

    def world(self, U, V):
        """U,V в долях [0,1] -> мировые точки."""
        c = self.c
        a = c[0] + (c[1] - c[0]) * U[..., None]
        b = c[3] + (c[2] - c[3]) * U[..., None]
        return a + (b - a) * V[..., None]


class Element:
    def __init__(self, kind, bone, name, mat, lo=None, hi=None, rot=(0, 0, 0), origin=None, deco=None,
                 skip=(), axis=0, sides=12, radius=1.0, x0=0, x1=0, center=None, tags=(), r=None, px=None):
        self.kind, self.bone, self.name, self.mat = kind, bone, name, mat
        self.lo, self.hi = (np.array(lo, float) if lo is not None else None), (np.array(hi, float) if hi is not None else None)
        self.rot = tuple(float(r) for r in rot)
        self.origin = np.array(origin, float) if origin is not None else (
            (self.lo + self.hi) / 2 if lo is not None else np.array(center, float))
        self.deco = deco or []
        self.skip = set(skip)
        self.sides, self.radius, self.x0, self.x1 = sides, radius, x0, x1
        self.center = np.array(center, float) if center is not None else None
        self.tags = set(tags)
        self.faces = []
        if r is None and lo is not None:          # фаска по умолчанию: заметная на крупных деталях, нет на мелочи
            m = float(np.min(self.hi - self.lo))
            r = 0.0 if m < 0.9 else min(0.45, 0.2 * m)
        self.r = r or 0.0
        self.px = px or PX

    # --- геометрия
    def _bevel(self, tr):
        _bevel_faces(self, tr)

    def R(self):
        return rotm(self.rot)

    def build(self):
        R, o = self.R(), self.origin
        tr = lambda p: (np.asarray(p) - o) @ R.T + o
        self.faces = []
        if self.kind == 'cube' and self.r > 0:
            self._bevel(tr)
        elif self.kind == 'cube':
            lo, hi = self.lo, self.hi
            for nm, (ax, sg, ua, ud, va, vd) in FACES.items():
                if nm in self.skip: continue
                def corner(us, vs):
                    p = np.where(np.arange(3) == ax, hi[ax] if sg > 0 else lo[ax], 0.0)
                    p = p.astype(float)
                    p[ua] = (lo[ua] if ud > 0 else hi[ua]) if us == 0 else (hi[ua] if ud > 0 else lo[ua])
                    p[va] = (hi[va] if vd < 0 else lo[va]) if vs == 0 else (lo[va] if vd < 0 else hi[va])
                    return p
                cs = [tr(corner(0, 0)), tr(corner(1, 0)), tr(corner(1, 1)), tr(corner(0, 1))]
                n = np.zeros(3); n[ax] = sg; n = n @ R.T
                w = max(1, int(round(abs(hi[ua] - lo[ua]) * self.px)))
                h = max(1, int(round(abs(hi[va] - lo[va]) * self.px)))
                self.faces.append(Face(self, nm, cs, n, w, h))
        else:   # цилиндр вдоль оси X: стороны + торцы
            cy, cz = self.center[1], self.center[2]
            r = self.radius / math.cos(math.pi / self.sides)          # радиус вершин (radius — апофема)
            angs = [2 * math.pi * (k + 0.5) / self.sides for k in range(self.sides)]
            ring = [(cy + r * math.cos(a), cz + r * math.sin(a)) for a in angs]
            L = abs(self.x1 - self.x0); side = 2 * r * math.sin(math.pi / self.sides)
            for k in range(self.sides):
                (y0, z0), (y1, z1) = ring[k], ring[(k + 1) % self.sides]
                cs = [(self.x0, y0, z0), (self.x0, y1, z1), (self.x1, y1, z1), (self.x1, y0, z0)]
                cs = [tr(c) for c in cs]
                am = (angs[k] + angs[(k + 1) % self.sides] + (2 * math.pi if k == self.sides - 1 else 0)) / 2
                n = np.array([0, math.cos(am), math.sin(am)]) @ R.T
                self.faces.append(Face(self, f's{k}', cs, n, max(1, round(side * self.px)), max(1, round(L * self.px))))
            if 'caps' in self.tags:
                for xe, sg in ((self.x0, -1), (self.x1, 1)):
                    c0 = tr((xe, cy, cz))
                    for k in range(self.sides):
                        (y0, z0), (y1, z1) = ring[k], ring[(k + 1) % self.sides]
                        a, b = tr((xe, y0, z0)), tr((xe, y1, z1))
                        n = np.array([sg, 0, 0.0]) @ R.T
                        w = max(1, round(r * self.px))
                        f = Face(self, f'cap{sg}_{k}', [c0, a, b, b], n, w, w); f.tri = True
                        self.faces.append(f)
            self.ring = ring
        return self


def _bevel_faces(el, tr):
    """Куб с фаской r: 6 граней (уменьшенных на r по краям), 12 фасок по рёбрам, 8 треугольников в углах."""
    lo, hi, r = el.lo, el.hi, el.r
    R = el.R()
    def P(p): return tr(np.array(p, float))
    def ext(ax, sg): return hi[ax] if sg > 0 else lo[ax]
    for nm, (ax, sg, ua, ud, va, vd) in FACES.items():
        if nm in el.skip: continue
        def corner(us, vs):
            p = np.zeros(3); p[ax] = ext(ax, sg)
            a0, a1 = (lo[ua] + r, hi[ua] - r) if ud > 0 else (hi[ua] - r, lo[ua] + r)
            b0, b1 = (hi[va] - r, lo[va] + r) if vd < 0 else (lo[va] + r, hi[va] - r)
            p[ua] = a0 if us == 0 else a1; p[va] = b0 if vs == 0 else b1
            return P(p)
        cs = [corner(0, 0), corner(1, 0), corner(1, 1), corner(0, 1)]
        n = np.zeros(3); n[ax] = sg
        w = max(1, int(round(abs(hi[ua] - lo[ua] - 2 * r) * el.px))); h = max(1, int(round(abs(hi[va] - lo[va] - 2 * r) * el.px)))
        el.faces.append(Face(el, nm, cs, n @ R.T, w, h))
    k = 0
    for a in range(3):
        for b in range(a + 1, 3):
            c = 3 - a - b
            for sa in (-1, 1):
                for sb in (-1, 1):
                    def pt(tc, on_a):
                        p = np.zeros(3)
                        p[a] = ext(a, sa) if on_a else ext(a, sa) - sa * r
                        p[b] = ext(b, sb) - sb * r if on_a else ext(b, sb)
                        p[c] = tc
                        return P(p)
                    c0, c1 = lo[c] + r, hi[c] - r
                    cs = [pt(c0, True), pt(c0, False), pt(c1, False), pt(c1, True)]
                    n = np.zeros(3); n[a] = sa; n[b] = sb; n /= np.linalg.norm(n)
                    w = max(1, int(round(r * 1.414 * el.px))); h = max(1, int(round((c1 - c0) * el.px)))
                    el.faces.append(Face(el, f'ch{k}', cs, n @ R.T, w, h)); k += 1
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                e = np.array([ext(0, sx), ext(1, sy), ext(2, sz)]); s3 = np.array([sx, sy, sz])
                p0 = e - s3 * r * np.array([0, 1, 1]); p1 = e - s3 * r * np.array([1, 0, 1]); p2 = e - s3 * r * np.array([1, 1, 0])
                n = s3 / np.linalg.norm(s3)
                w = max(1, int(round(r * 1.414 * el.px)))
                f = Face(el, f'co{k}', [P(p0), P(p1), P(p2), P(p2)], n @ R.T, w, w); f.tri = True
                el.faces.append(f); k += 1


class Lathe:
    """Гладкая оболочка: ряды (y, a) снизу вверх, в плане суперэллипс |x/a|^n+|z/a|^n=1.
    shape(i, th, y, a) -> (y, ax, az) позволяет менять ряд по углу (козырёк, юбка каски)."""
    def __init__(self, bone, name, mat, rows, center=(0, 0), n=3.2, seg=32, shape=None, deco=None, tags=(), cut=None,
                 thick=0.0, inner_mat=None, px=None, disp=None):
        self.kind, self.bone, self.name, self.mat = 'lathe', bone, name, mat
        self.rows, self.cx, self.cz, self.n, self.seg, self.shape, self.cut = rows, center[0], center[1], n, seg, shape, cut
        self.deco = deco or []; self.tags = set(tags) | {'smooth'}
        self.rot = (0.0, 0.0, 0.0); self.origin = np.array([center[0], rows[0][0], center[1]], float)
        self.skip = set(); self.faces = []; self.r = 0.0; self.lo = self.hi = None
        self.thick, self.inner_mat = thick, inner_mat or mat
        self.px = px or PX
        self.disp = disp

    def R(self):
        return np.eye(3)

    def pt(self, i, th, inset=0.0):
        y, a = self.rows[i]
        a = max(a - inset, 0.0)
        ax = az = a
        if self.shape: y, ax, az = self.shape(i, th, y, a)
        c, s_ = math.cos(th), math.sin(th)
        e = 2.0 / self.n
        x = ax * math.copysign(abs(c) ** e, c); z = az * math.copysign(abs(s_) ** e, s_)
        p = np.array([self.cx + x, y, self.cz + z])
        return self.disp(p) if (self.disp and inset == 0.0) else p

    def build(self):
        self.faces = []
        R, S = len(self.rows), self.seg
        ths = [2 * math.pi * j / S for j in range(S + 1)]
        G = np.array([[self.pt(i, th) for th in ths] for i in range(R)])
        # нормали в узлах — по соседям, наружу
        Nn = np.zeros_like(G)
        for i in range(R):
            for j in range(S + 1):
                dth = G[i, (j + 1) % S] - G[i, (j - 1) % S]
                dv = G[min(i + 1, R - 1), j] - G[max(i - 1, 0), j]
                n = np.cross(dv, dth)
                out = G[i, j] - [self.cx, G[i, j][1], self.cz]
                if np.dot(n, out) < 0 and np.linalg.norm(out) > 0.3: n = -n
                if np.linalg.norm(out) <= 0.3: n = np.array([0, 1.0, 0])
                Nn[i, j] = n / max(np.linalg.norm(n), 1e-9)
        cutm = np.zeros((R - 1, S), bool)
        for i in range(R - 1):
            for j in range(S):
                cutm[i, j] = bool(self.cut and self.cut((ths[j] + ths[j + 1]) / 2, (G[i, j][1] + G[i + 1, j][1]) / 2))
        def add(name, cs, cn, n, mat=None):
            w = max(1, int(round(np.linalg.norm(cs[1] - cs[0]) * self.px)))
            h = max(1, int(round(np.linalg.norm(cs[3] - cs[0]) * self.px)))
            f = Face(self, name, cs, n, w, h); f.cn = cn
            if mat: f.mat = mat
            if np.linalg.norm(cs[1] - cs[0]) < 1e-6: f.tri = True; f.c = np.array([cs[0], cs[2], cs[3], cs[3]])
            self.faces.append(f); return f
        for i in range(R - 1):
            for j in range(S):
                if cutm[i, j]: continue
                cs = [G[i + 1, j], G[i + 1, j + 1], G[i, j + 1], G[i, j]]
                cn = [Nn[i + 1, j], Nn[i + 1, j + 1], Nn[i, j + 1], Nn[i, j]]
                n = np.mean(cn, 0); n /= np.linalg.norm(n)
                add(f'l{i}_{j}', cs, cn, n)
        if self.thick > 0:
            Gi = np.array([[self.pt(i, th, self.thick) for th in ths] for i in range(R)])
            for i in range(R - 1):
                for j in range(S):
                    if cutm[i, j]: continue
                    cs = [Gi[i + 1, j + 1], Gi[i + 1, j], Gi[i, j], Gi[i, j + 1]]
                    cn = [-Nn[i + 1, j + 1], -Nn[i + 1, j], -Nn[i, j], -Nn[i, j + 1]]
                    n = np.mean(cn, 0); n /= max(np.linalg.norm(n), 1e-9)
                    f = add(f'in{i}_{j}', cs, cn, n, self.inner_mat); f.inner = True
                    # торцы (толщина) у границ выреза и по нижнему краю
                    edges = []
                    if j + 1 < S and cutm[i, j + 1] or (j + 1 == S and cutm[i, 0]): edges.append((G[i, j + 1], G[i + 1, j + 1], Gi[i + 1, j + 1], Gi[i, j + 1]))
                    if cutm[i, j - 1]: edges.append((G[i + 1, j], G[i, j], Gi[i, j], Gi[i + 1, j]))
                    if i + 1 < R - 1 and cutm[i + 1, j]: edges.append((G[i + 1, j + 1], G[i + 1, j], Gi[i + 1, j], Gi[i + 1, j + 1]))
                    if i == 0 or cutm[i - 1, j]: edges.append((G[i, j], G[i, j + 1], Gi[i, j + 1], Gi[i, j]))
                    for k, e in enumerate(edges):
                        e = [np.asarray(p) for p in e]
                        mid = (e[0] + e[1] + e[2] + e[3]) / 4
                        cell = (G[i, j] + G[i + 1, j + 1] + Gi[i, j] + Gi[i + 1, j + 1]) / 4
                        n = mid - cell; n /= max(np.linalg.norm(n), 1e-9)
                        cs = [e[0], e[1], e[2], e[3]]
                        f = add(f'cap{i}_{j}_{k}', cs, [n] * 4, n); f.cap = True
        self.G = G
        return self

    def a_at(self, y):
        ys = [r[0] for r in self.rows]; as_ = [r[1] for r in self.rows]
        return np.interp(y, ys, as_, left=0, right=0)


class Suit:
    def __init__(self, name, pal):
        self.name, self.pal, self.els = name, pal, []

    def cube(self, bone, name, lo, hi, mat, mirror=False, **kw):
        e = Element('cube', bone, name, mat, lo, hi, **kw); self.els.append(e)
        if mirror: self.els.append(self._mir(e))
        return e

    def cyl(self, bone, name, x0, x1, center, radius, mat, sides=12, mirror=False, **kw):
        e = Element('cyl', bone, name, mat, center=center, radius=radius, x0=x0, x1=x1, sides=sides, **kw)
        self.els.append(e)
        if mirror: self.els.append(self._mir(e))
        return e

    def lathe(self, *a, **kw):
        e = Lathe(*a, **kw); self.els.append(e); return e

    def _mir(self, e):
        f = Element(e.kind, MIRROR[e.bone], e.name + '_l', e.mat, deco=e.deco, sides=e.sides, radius=e.radius,
                    tags=e.tags | {'mirrored'}, r=e.r, px=e.px)
        if e.kind == 'cube':
            f.lo = np.array([-e.hi[0], e.lo[1], e.lo[2]]); f.hi = np.array([-e.lo[0], e.hi[1], e.hi[2]])
            f.skip = {({'east': 'west', 'west': 'east'}.get(s, s)) for s in e.skip}
        else:
            f.center = e.center * [-1, 1, 1]; f.x0, f.x1 = -e.x1, -e.x0
        f.rot = (e.rot[0], -e.rot[1], -e.rot[2])
        f.origin = e.origin * [-1, 1, 1]
        return f

    # ------------------------------------------------------------- геометрия, атлас
    def layout(self, size=512):
        for e in self.els: e.build()
        # грани, целиком утопленные в другой элемент той же кости, не красим
        faces = []
        for e in self.els:
            others = [o for o in self.els if o is not e and o.bone == e.bone and o.kind == 'cube' and 'thin' not in o.tags]
            for f in e.faces:
                if e.kind == 'lathe': f.hidden = False; faces.append(f); continue
                g = np.linspace(0.03, 0.97, 7)
                U, V = np.meshgrid(g, g)
                pts = f.world(U, V).reshape(-1, 3) + f.n * 0.02
                cov = np.zeros(len(pts), bool)
                for o in others: cov |= inside_many(o, pts)
                hidden = bool(cov.all())
                if hidden: f.hidden = True; continue
                f.hidden = False; faces.append(f)
        faces.sort(key=lambda f: -(f.h * 1000 + f.w))
        x = y = rowh = 0; pad = 1
        for f in faces:
            if x + f.w + 2 * pad > size: x = 0; y += rowh; rowh = 0
            f.rect = (x + pad, y + pad); x += f.w + 2 * pad; rowh = max(rowh, f.h + 2 * pad)
        if y + rowh > size: return self.layout(size * 2)
        H = 1 << max(6, int(math.ceil(math.log2(y + rowh))))
        self.W, self.H = size, H
        self.faces = faces
        return self

    # ------------------------------------------------------------- покраска
    def paint(self, painters):
        img = np.zeros((self.H, self.W, 4), np.float32)
        self.ao_els = [e for e in self.els if e.kind == 'cube' or e.kind == 'cyl']
        for f in self.faces:
            ys, xs = np.mgrid[0:f.h, 0:f.w]
            U, V = (xs + 0.5) / f.w, (ys + 0.5) / f.h
            P = f.world(U, V)
            ctx = Ctx(self, f, U, V, xs, ys, P)
            col = painters[getattr(f, 'mat', f.el.mat)](ctx)
            alpha = None
            if col.shape[-1] == 4: alpha, col = col[..., 3], col[..., :3]
            for d in f.el.deco: col = d(ctx, col)
            col = finish(ctx, col)
            x0, y0 = f.rect
            img[y0:y0 + f.h, x0:x0 + f.w, :3] = col
            img[y0:y0 + f.h, x0:x0 + f.w, 3] = 1
            # поля вокруг грани — копия краёв (против протечек на стыках)
            img[y0 - 1, x0:x0 + f.w, :3] = col[0]; img[y0 + f.h, x0:x0 + f.w, :3] = col[-1]
            img[y0:y0 + f.h, x0 - 1, :3] = col[:, 0]; img[y0:y0 + f.h, x0 + f.w, :3] = col[:, -1]
            img[y0 - 1, x0 - 1, :3] = col[0, 0]; img[y0 - 1, x0 + f.w, :3] = col[0, -1]
            img[y0 + f.h, x0 - 1, :3] = col[-1, 0]; img[y0 + f.h, x0 + f.w, :3] = col[-1, -1]
            img[y0 - 1:y0 + f.h + 1, x0 - 1:x0 + f.w + 1, 3] = 1
            if alpha is not None:
                img[y0 - 1:y0 + f.h + 1, x0 - 1:x0 + f.w + 1, 3] = np.pad(alpha, 1, mode='edge')
        self.tex = (np.clip(img, 0, 1) * 255).astype(np.uint8)
        return self.tex

    # ------------------------------------------------------------- экспорт .bbmodel
    def bbmodel(self, path):
        W, H = self.W, self.H
        tex_uuid = str(uuid.uuid4())
        b = io.BytesIO(); Image.fromarray(self.tex).save(b, 'PNG')
        src = 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
        elements, groups = [], {}
        for bone in BONES:
            groups[bone] = {'name': bone, 'uuid': str(uuid.uuid4()), 'origin': list(PIVOT[bone]), 'rotation': [0, 0, 0],
                            'export': True, 'visibility': True, 'mirror_uv': False, 'reset': False, 'color': 0,
                            'autouv': 0, 'shade': True, 'locked': False}
        children = {b: [] for b in BONES}
        for e in self.els:
            eu = str(uuid.uuid4()); children[e.bone].append(eu)
            fmap = {f.name: f for f in e.faces if not f.hidden}
            if e.kind == 'cube' and e.r == 0:
                faces = {}  # обычный куб
                for nm in FACES:
                    f = fmap.get(nm)
                    if f is None: faces[nm] = {'uv': [0, 0, 0, 0], 'texture': None}
                    else:
                        x0, y0 = f.rect
                        faces[nm] = {'uv': [x0, y0, x0 + f.w, y0 + f.h], 'texture': 0}
                elements.append({'name': e.name, 'box_uv': False, 'rescale': False, 'locked': False, 'light_emission': 0,
                                 'render_order': 'default', 'allow_mirror_modeling': True,
                                 'from': e.lo.tolist(), 'to': e.hi.tolist(), 'autouv': 0, 'color': BONES.index(e.bone),
                                 'origin': e.origin.tolist(), 'rotation': list(e.rot), 'faces': faces, 'type': 'cube', 'uuid': eu})
            else:
                o = e.origin
                verts, faces = {}, {}
                R = e.R()
                # вершины без поворота элемента, относительно origin; Blockbench повернёт сам
                for k, f in enumerate(e.faces):
                    if f.hidden: continue
                    nv = 3 if getattr(f, 'tri', False) else 4
                    keys = []
                    for j in range(nv):
                        p = (f.c[j] - o) @ R
                        kk = f'v{k}_{j}'; verts[kk] = [round(float(t), 5) for t in p]; keys.append(kk)
                    x0, y0 = f.rect
                    uvs = [(x0, y0), (x0 + f.w, y0), (x0 + f.w, y0 + f.h), (x0, y0 + f.h)]
                    uvm = {keys[j]: list(uvs[j]) for j in range(nv)}
                    if np.dot(np.cross(f.c[1] - f.c[0], f.c[2] - f.c[0]), f.n) < 0: keys = keys[::-1]
                    faces[f'f{k}'] = {'vertices': keys, 'uv': uvm, 'texture': 0}
                elements.append({'name': e.name, 'color': BONES.index(e.bone), 'origin': o.tolist(), 'rotation': list(e.rot),
                                 'export': True, 'visibility': True, 'locked': False, 'render_order': 'default',
                                 'allow_mirror_modeling': True, 'vertices': verts, 'faces': faces, 'type': 'mesh', 'uuid': eu})
        outliner = [{'uuid': groups[b]['uuid'], 'isOpen': False, 'children': children[b]} for b in BONES]
        doc = {'meta': {'format_version': '5.0', 'model_format': 'free', 'box_uv': False},
               'name': self.name, 'model_identifier': '', 'visible_box': [1, 2, 0],
               'resolution': {'width': W, 'height': H}, 'elements': elements, 'groups': list(groups.values()),
               'outliner': outliner,
               'textures': [{'path': '', 'name': self.name + '.png', 'folder': '', 'namespace': '', 'id': '0',
                             'width': W, 'height': H, 'uv_width': W, 'uv_height': H, 'particle': False,
                             'use_as_default': False, 'layers_enabled': False, 'sync_to_project': '', 'render_mode': 'default',
                             'render_sides': 'auto', 'frame_time': 1, 'frame_order_type': 'loop', 'frame_order': '',
                             'frame_interpolate': False, 'visible': True, 'internal': True, 'saved': False,
                             'uuid': tex_uuid, 'relative_path': '', 'source': src}]}
        json.dump(doc, open(path, 'w'), separators=(',', ':'))

    # ------------------------------------------------------------- экспорт .glb (как export_glb.py)
    def glb(self, out_glb, out_png=None):
        tex = self.tex
        if out_png: Image.fromarray(tex).save(out_png)
        H, W = tex.shape[:2]
        nrm = np.zeros((H, W, 4), np.uint8); nrm[...] = (128, 128, 255, 255)
        mr = np.zeros((H, W, 4), np.uint8); mr[...] = (0, 235, 0, 255)
        def png(a):
            b = io.BytesIO(); Image.fromarray(a).save(b, 'PNG'); return b.getvalue()
        images = [png(tex), png(nrm), png(mr)]
        bin_ = bytearray(); views = []; accessors = []
        def add_view(data, target=None):
            while len(bin_) % 4: bin_.append(0)
            v = {'buffer': 0, 'byteOffset': len(bin_), 'byteLength': len(data)}
            if target: v['target'] = target
            bin_.extend(data); views.append(v); return len(views) - 1
        img_views = [add_view(im) for im in images]
        GPIV = {'head': (0, 0, 0), 'body': (0, 0, 0), 'right_arm': (-5, 2, 0), 'left_arm': (5, 2, 0),
                'right_leg': (-1.9, 12, 0), 'left_leg': (1.9, 12, 0)}
        meshes, nodes = [], []
        for bi, bone in enumerate(BONES):
            P, N, UV, I = [], [], [], []
            px, py, pz = GPIV[bone]
            for f in self.faces:
                if f.el.bone != bone: continue
                base = len(P)
                x0, y0 = f.rect
                uvs = [(x0, y0), (x0 + f.w, y0), (x0 + f.w, y0 + f.h), (x0, y0 + f.h)]
                for j in range(4):
                    v = f.c[j]
                    P.append(((v[0] - px) / 16, ((24 - v[1]) - py) / 16, (v[2] - pz) / 16))
                    nn = f.cn[j] if hasattr(f, 'cn') else f.n
                    N.append((nn[0], -nn[1], nn[2]))
                    UV.append((uvs[j][0] / W, uvs[j][1] / H))
                # порядок обхода: наружу
                e1, e2 = f.c[1] - f.c[0], f.c[3] - f.c[0]
                out = np.dot(np.cross(e1, e2), f.n) > 0
                q = [base, base + 1, base + 2, base + 3]
                # в glb ось Y перевёрнута -> обход меняется
                I += ([q[0], q[2], q[1], q[0], q[3], q[2]] if out else [q[0], q[1], q[2], q[0], q[2], q[3]])
            P = np.array(P, np.float32); N = np.array(N, np.float32); UV = np.array(UV, np.float32); I = np.array(I, np.uint32)
            acc = []
            for arr, typ in ((P, 'VEC3'), (N, 'VEC3'), (UV, 'VEC2')):
                v = add_view(arr.tobytes(), 34962)
                a = {'bufferView': v, 'componentType': 5126, 'count': len(arr), 'type': typ}
                if arr is P: a['min'] = P.min(0).tolist(); a['max'] = P.max(0).tolist()
                accessors.append(a); acc.append(len(accessors) - 1)
            v = add_view(I.tobytes(), 34963)
            accessors.append({'bufferView': v, 'componentType': 5125, 'count': len(I), 'type': 'SCALAR'})
            meshes.append({'name': f'b{bi}', 'primitives': [{'attributes': {'POSITION': acc[0], 'NORMAL': acc[1], 'TEXCOORD_0': acc[2]},
                                                             'indices': len(accessors) - 1, 'material': 0}]})
            nodes.append({'name': f'b{bi}', 'mesh': bi})
        gl = {'asset': {'version': '2.0', 'generator': 'stalker-zone bbsuit'},
              'buffers': [{'byteLength': 0}], 'bufferViews': views, 'accessors': accessors, 'nodes': nodes, 'meshes': meshes,
              'materials': [
                  {'name': 'cloth', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 1.0, 'roughnessFactor': 1.0,
                                                             'metallicRoughnessTexture': {'index': 2}},
                   'alphaMode': 'MASK', 'doubleSided': True, 'normalTexture': {'index': 1, 'scale': 1.0}, 'alphaCutoff': 0.1}],
              'textures': [{'source': i, 'sampler': 0} for i in range(3)],
              'images': [{'bufferView': img_views[i], 'mimeType': 'image/png'} for i in range(3)],
              'samplers': [{'magFilter': 9728, 'minFilter': 9728, 'wrapS': 33071, 'wrapT': 33071}],
              'scenes': [{'name': f'b{i}', 'nodes': [i]} for i in range(6)], 'scene': 0}
        while len(bin_) % 4: bin_.append(0)
        gl['buffers'][0]['byteLength'] = len(bin_)
        js = json.dumps(gl, separators=(',', ':')).encode()
        while len(js) % 4: js += b' '
        out = (struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)) + struct.pack('<II', len(js), 0x4E4F534A) + js
               + struct.pack('<II', len(bin_), 0x004E4942) + bytes(bin_))
        open(out_glb, 'wb').write(out)


def _inside(o, p, eps=0.0):
    """Точка внутри элемента o (куб — точно, цилиндр — по радиусу)."""
    if o.kind == 'lathe': return bool(inside_many(o, np.asarray(p)[None])[0])
    q = (np.asarray(p) - o.origin) @ o.R() + o.origin
    if o.kind == 'cube':
        return bool(np.all(q > o.lo + eps) and np.all(q < o.hi - eps))
    dy, dz = q[1] - o.center[1], q[2] - o.center[2]
    return min(o.x0, o.x1) + eps < q[0] < max(o.x0, o.x1) - eps and dy * dy + dz * dz < (o.radius - eps) ** 2


def inside_many(o, P, eps=0.0):
    if o.kind == 'lathe':
        a = o.a_at(P[..., 1])
        dx, dz = np.abs(P[..., 0] - o.cx), np.abs(P[..., 2] - o.cz)
        with np.errstate(divide='ignore', invalid='ignore'):
            v = (dx / np.maximum(a, 1e-6)) ** o.n + (dz / np.maximum(a, 1e-6)) ** o.n
        return (a > 0.05) & (v < 1)
    q = (P - o.origin) @ o.R() + o.origin
    if o.kind == 'cube':
        return np.all((q > o.lo + eps) & (q < o.hi - eps), axis=-1)
    dy, dz = q[..., 1] - o.center[1], q[..., 2] - o.center[2]
    return (q[..., 0] > min(o.x0, o.x1) + eps) & (q[..., 0] < max(o.x0, o.x1) - eps) & (dy * dy + dz * dz < (o.radius - eps) ** 2)


# ------------------------------------------------------------- контекст покраски, шум, свет
def hexc(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def hash3(P, seed=0):
    """Детерминированный «шум» на точку (по округлённым координатам текселя)."""
    q = np.floor(P * PX * 2 + 0.5).astype(np.int64)
    h = (q[..., 0] * 73856093) ^ (q[..., 1] * 19349663) ^ (q[..., 2] * 83492791) ^ (seed * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def vnoise(P, scale, seed=0):
    """Гладкий value-noise 3D."""
    Q = P * scale + seed * 17.13
    i = np.floor(Q); f = Q - i; f = f * f * (3 - 2 * f)
    def h(dx, dy, dz):
        c = (i + [dx, dy, dz]).astype(np.int64)
        v = (c[..., 0] * 374761393 + c[..., 1] * 668265263 + c[..., 2] * 2147483647 + seed * 1442695041) & 0xFFFFFFFF
        v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
        return (v & 0xFFFF) / 65535.0
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * h(dx, dy, dz)
    return out


def fbm(P, scale, seed=0, oct=3):
    s, a, t = 0, 1.0, 0
    for k in range(oct):
        s = s + a * vnoise(P, scale * (2 ** k), seed + k * 31); t += a; a *= 0.5
    return s / t


class Ctx:
    def __init__(self, suit, f, U, V, xs, ys, P):
        self.suit, self.f, self.U, self.V, self.xs, self.ys, self.P = suit, f, U, V, xs, ys, P
        self.el = f.el; self.n = f.n; self.w, self.h = f.w, f.h
        self.pal = suit.pal

    def c(self, key):
        return hexc(self.pal[key])

    def fill(self, key):
        return np.broadcast_to(self.c(key), (self.h, self.w, 3)).copy()

    @property
    def vertical(self):
        return abs(self.n[1]) < 0.5

    def local(self):
        """Точки в координатах элемента (без поворота)."""
        o = self.el.origin
        return (self.P - o) @ self.el.R() + o


def ao(ctx):
    """Затенение от соседних элементов (той же кости + тело/голова для шеи)."""
    f, P = ctx.f, ctx.P
    bone = f.el.bone
    near = {bone} | ({'body'} if bone == 'head' else set()) | ({'head'} if bone == 'body' else set())
    others = [o for o in ctx.suit.els if o is not f.el and o.bone in near and 'noao' not in o.tags]
    n = f.n
    t1 = np.cross(n, [0, 1, 0] if abs(n[1]) < 0.9 else [1, 0, 0]); t1 /= np.linalg.norm(t1)
    t2 = np.cross(n, t1)
    dirs = []
    for d in (0.35, 0.8, 1.4):
        dirs.append(n * d)
        for a in range(6):
            ang = a * math.pi / 3
            dirs.append(n * d * 0.6 + (t1 * math.cos(ang) + t2 * math.sin(ang)) * d * 0.9)
    occ = np.zeros(P.shape[:2], np.float32)
    S = P + n * 0.02
    wsum = 0
    for k, dv in enumerate(dirs):
        wgt = 1.0 / (1 + k // 7)
        Q = S + dv
        hit = np.zeros(P.shape[:2], bool)
        for o in others:
            hit |= inside_many(o, Q)
        occ += hit * wgt; wsum += wgt
    return 1 - 0.55 * np.clip(occ / wsum * 1.8, 0, 1)


def shade(col, k):
    """Тень с холодным сдвигом, свет — с тёплым (пиксель-арт)."""
    k = k[..., None] if np.ndim(k) == 2 else k
    cool = np.array([0.16, 0.18, 0.24], np.float32); warm = np.array([1.0, 0.95, 0.80], np.float32)
    dark = col * k + cool * (1 - k) * 0.25
    lite = col + (warm - col) * (k - 1) * 0.9
    return np.where(k < 1, dark, lite)


def finish(ctx, col):
    k = ao(ctx)
    if 'smooth' in ctx.el.tags:
        pass
    elif ctx.vertical:
        # мягкий градиент сверху вниз по грани и обвод нижнего/верхнего ряда
        g = 1.04 - 0.08 * ctx.V
        k = k * g
        k = np.where(ctx.ys == ctx.h - 1, k * 0.86, k)
        k = np.where((ctx.ys == 0) & (ctx.h > 3), k * 1.07, k)
    else:
        k = k * (1.03 if ctx.n[1] > 0 else 0.9)
    edge = (ctx.xs == 0) | (ctx.xs == ctx.w - 1)
    k = np.where(edge & ctx.vertical & (ctx.w > 3) & ('smooth' not in ctx.el.tags), k * 0.95, k)
    # грязь снизу (ноги, ботинки)
    y = ctx.P[..., 1]
    dirt = np.clip((4.5 - y) / 4.5, 0, 1) * (0.35 + 0.65 * fbm(ctx.P, 0.6, 77))
    dirt = np.clip(dirt * 0.8, 0, 0.6) * (0 if 'clean' in ctx.el.tags else 1)
    col = col * (1 - dirt[..., None]) + hexc(ctx.pal.get('dirt', '#5b4c39')) * dirt[..., None]
    return np.clip(shade(col, k), 0, 1)
