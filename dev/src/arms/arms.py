"""Реалистичные руки от первого лица (мод stalarms), v2.

Рукав куртки со складками и манжетой + тактическая перчатка (как в Таркове/в жизни): ладонь из песочной
синтетической кожи со строчкой, тыльная сторона из тёмной стрейч-ткани, резиновые накладки на костяшках и фалангах,
усиленные кончики пальцев, манжета на липучке с язычком.

Позы кисти (одинаковая топология — мод плавно смешивает их по вершинам, так пальцы «двигаются»):
  open — раскрытая ладонь, relaxed — расслабленная, grip — кулак/рукоятка, support — под цевьём.

Координаты построения — «телесные» пиксели Minecraft: y вверх, перед = −z, правая рука вдоль x = −6
(плечо y = 24, конец ванильной руки y = 12). При записи — локальные координаты ModelPart руки
(X = (x − pivot)/16, Y = ((24 − y) − pivot)/16), как у костюмов stalmil. Левая рука — зеркало (делает мод).

Запуск: python3 arms.py <папка ресурсов>  → assets/stalarms/arms.bin, textures/arms.png; превью /tmp/arms_preview.png
"""
import math, struct, sys, os
import numpy as np

PIV = (-5.0, 2.0, 0.0)
WRIST_Y = 14.3
ARM_X = -6.0
HAND_SCALE = 1.36
PALM_LEN = 2.0

# плитки атласа 4×2 (по 256 px)
T_SLEEVE, T_PALM, T_BACK, T_RUBBER, T_VELCRO, T_TIP, T_CUFF, T_TAB = range(8)


# =================================================================== геометрия
class Part:
    def __init__(self): self.V, self.N, self.UV, self.T, self.F = [], [], [], [], []

    def add(self, V, F, tile, uv, N=None):
        """tile — номер плитки или массив по вершинам; uv — 0..1 внутри плитки"""
        base = sum(len(v) for v in self.V)
        if N is None: N = smooth_normals(V, F)
        t = np.full(len(V), tile) if np.isscalar(tile) else np.asarray(tile)
        self.V.append(V); self.N.append(N); self.F.append(F + base); self.UV.append(np.clip(uv, 0.002, 0.998)); self.T.append(t)

    def arrays(self):
        V, N, UV, T, F = (np.vstack(self.V), np.vstack(self.N), np.vstack(self.UV), np.concatenate(self.T), np.vstack(self.F))
        AU = (T % 4 + UV[:, 0]) / 4.0; AV = (T // 4 + UV[:, 1]) / 2.0
        return V, N, np.c_[AU, AV], T, F


def smooth_normals(V, F):
    N = np.zeros_like(V)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for k in range(3): np.add.at(N, F[:, k], fn)
    return -N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)   # грани заданы по часовой — нормаль наружу


def frame_tube(path, radius, seg=16, cap0=True, cap1=True, rfun=None, ref=None):
    """трубка вдоль пути: кольца по seg+1 вершин (шов продублирован — UV без разрыва); возвращает V, F, UV, кольцо каждой вершины"""
    path = np.asarray(path, float); k = len(path)
    T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    if ref is None: ref = np.array([1.0, 0, 0]) if abs(T[0][0]) < 0.9 else np.array([0, 0, 1.0])
    n = np.cross(T[0], ref); n /= np.linalg.norm(n)
    V, UV, RING = [], [], []
    for i in range(k):
        n = n - T[i] * np.dot(n, T[i]); n /= np.linalg.norm(n); b = np.cross(T[i], n)
        r = radius[i] if hasattr(radius, '__len__') else radius
        for s in range(seg + 1):
            th = 2 * math.pi * s / seg
            m = rfun(i, th) if rfun else 1.0
            V.append(path[i] + (math.cos(th) * n + math.sin(th) * b) * r * m)
            UV.append((s / seg, i / max(1, k - 1))); RING.append(i)
    F = []
    for i in range(k - 1):
        for s in range(seg):
            a = i * (seg + 1) + s; c = a + seg + 1
            F += [(a, c, a + 1), (a + 1, c, c + 1)]
    V = np.array(V); UV = np.array(UV, float); RING = np.array(RING)
    for end, sgn, on in ((0, -1, cap0), (k - 1, 1, cap1)):
        if not on: continue
        ci = len(V); V = np.vstack([V, path[end]]); UV = np.vstack([UV, [0.5, end / max(1, k - 1)]]); RING = np.append(RING, end)
        for s in range(seg):
            a = end * (seg + 1) + s
            F.append((ci, a + 1, a) if sgn < 0 else (ci, a, a + 1))
    return V, np.array(F), UV, RING


def blob(c, h, n=10, e=0.55):
    """скруглённый брусок-суперэллипсоид: центр c, полуразмеры h"""
    c, h = np.array(c, float), np.array(h, float)
    us, vs = np.linspace(0, 2 * math.pi, 2 * n + 1), np.linspace(-math.pi / 2, math.pi / 2, n + 1)
    sp = lambda w, p: np.sign(w) * np.abs(w) ** p
    V, UV = [], []
    for j, v in enumerate(vs):
        for i, u in enumerate(us):
            V.append(c + np.array([sp(math.cos(v), e) * sp(math.cos(u), e), sp(math.sin(v), e), sp(math.cos(v), e) * sp(math.sin(u), e)]) * h)
            UV.append((i / (len(us) - 1), j / (len(vs) - 1)))
    F, W = [], len(us)
    for j in range(len(vs) - 1):
        for i in range(len(us) - 1):
            a = j * W + i; b = a + W
            F += [(a, a + 1, b), (a + 1, b + 1, b)]
    return np.array(V), np.array(F), np.array(UV, float)


def rot_z(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def rot_x(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rot_y(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


# =================================================================== рукав
def sleeve(P, seed=3):
    rng = np.random.default_rng(seed)
    ys = np.linspace(30.0, 15.0, 44)                                            # выше плеча — запас, чтобы край рукава не попадал в кадр
    path = np.c_[np.full_like(ys, ARM_X), ys, np.zeros_like(ys)]
    path[:, 2] += 0.12 * np.sin((ys - 15) / 9 * math.pi)
    rad = np.interp(ys, [15.0, 17.5, 19.2, 20.5, 23.9, 30.0], [1.82, 1.95, 2.06, 2.10, 2.20, 2.35])
    ph = rng.uniform(0, 6.3, 5)
    def folds(i, th):
        y = ys[i]; elbow = math.exp(-((y - 19.3) / 1.5) ** 2)
        m = 1 + 0.028 * math.sin(5 * th + y * 1.9 + ph[0]) + 0.016 * math.sin(9 * th - y * 2.7 + ph[1])
        m += elbow * 0.06 * max(0.0, math.sin(y * 7.0 + ph[2] + 0.8 * math.sin(th))) ** 2 * (0.5 + 0.5 * math.cos(th - 1.2))
        m += 0.03 * max(0.0, math.sin(y * 3.1 + ph[3])) ** 4 * (0.5 + 0.5 * math.sin(2 * th + ph[4]))
        return m
    V, F, UV, _ = frame_tube(path, rad, seg=30, cap0=True, cap1=False, rfun=folds)
    V[:, 2] *= 0.95
    P.add(V, F, T_SLEEVE, UV)
    ys2 = np.linspace(23.5, 15.5, 20)                                           # шов по внутренней стороне
    sp = np.c_[ARM_X + np.interp(ys2, ys[::-1], rad[::-1]) * 0.985, ys2, np.full_like(ys2, 0.35)]
    V, F, UV, _ = frame_tube(sp, 0.05, seg=6); P.add(V, F, T_TAB, UV * [1, 0.2])
    yc = np.linspace(15.8, 14.75, 7)                                            # манжета рукава
    V, F, UV, _ = frame_tube(np.c_[np.full(7, ARM_X), yc, np.zeros(7)], [1.86, 1.98, 2.01, 2.02, 2.01, 1.98, 1.86], seg=30,
                             rfun=lambda i, th: 1 + 0.012 * math.sin(14 * th))
    P.add(V, F, T_CUFF, UV)
    V, F, UV = blob((ARM_X - 1.98, 15.2, 0), (0.14, 0.38, 0.8), n=6, e=0.4)     # хлястик
    P.add(V, F, T_CUFF, UV)


# =================================================================== рукав из двух частей (для пустых рук с локтем, IK)
ELBOW_Y = WRIST_Y + 9.0          # предплечье 9 px
SHOULDER_Y = ELBOW_Y + 9.5       # плечо 9.5 px


def sleeve_part(P, y0, y1, r0, r1, seed, elbow_cap=False, cuff=False):
    """кусок рукава от y0 (ближе к телу) до y1, складки; elbow_cap — шар-локоть в начале"""
    rng = np.random.default_rng(seed)
    n = max(8, int(abs(y0 - y1) * 2.4))
    ys = np.linspace(y0, y1, n)
    path = np.c_[np.full_like(ys, ARM_X), ys, np.zeros_like(ys)]
    rad = np.linspace(r0, r1, n)
    ph = rng.uniform(0, 6.3, 5)
    def folds(i, th):
        y = ys[i]; t = i / (n - 1)
        near = math.exp(-((t - (0.0 if elbow_cap else 1.0)) / 0.25) ** 2)       # складки у локтя
        m = 1 + 0.026 * math.sin(5 * th + y * 1.9 + ph[0]) + 0.015 * math.sin(9 * th - y * 2.7 + ph[1])
        m += near * 0.07 * max(0.0, math.sin(y * 6.5 + ph[2] + 0.9 * math.sin(th))) ** 2 * (0.5 + 0.5 * math.cos(th - 1.2))
        return m
    V, F, UV, _ = frame_tube(path, rad, seg=30, cap0=False, cap1=False, rfun=folds)
    V[:, 2] *= 0.95
    P.add(V, F, T_SLEEVE, UV)
    if elbow_cap:
        V, F, UV = blob((ARM_X, y0, 0), (r0 * 1.02, r0 * 1.0, r0 * 0.98), n=12, e=0.9)
        P.add(V, F, T_SLEEVE, UV)
    if cuff:
        yc = np.linspace(y1 + 1.5, y1 + 0.45, 7)
        V, F, UV, _ = frame_tube(np.c_[np.full(7, ARM_X), yc, np.zeros(7)], [1.86, 1.98, 2.01, 2.02, 2.01, 1.98, 1.86], seg=30,
                                 rfun=lambda i, th: 1 + 0.012 * math.sin(14 * th))
        P.add(V, F, T_CUFF, UV)
        V, F, UV = blob((ARM_X - 1.98, y1 + 0.95, 0), (0.14, 0.38, 0.8), n=6, e=0.4)
        P.add(V, F, T_CUFF, UV)


# =================================================================== кисть
FINGERS = [  # смещение по ширине ладони z, длины фаланг, радиус
    (-1.08, (1.00, 0.63, 0.48), 0.355),   # указательный (−z, к большому)
    (-0.36, (1.10, 0.70, 0.50), 0.365),   # средний
    (0.37, (1.02, 0.65, 0.47), 0.35),     # безымянный
    (1.06, (0.80, 0.50, 0.40), 0.31),     # мизинец
]
POSES = {   # сгибы фаланг (градусы) × 4 пальца, разворот веером (рад), поза большого
    'open':    ([(4, 6, 3), (2, 5, 3), (4, 6, 3), (6, 8, 4)], (-0.16, -0.05, 0.06, 0.18), 'open'),
    'relaxed': ([(16, 24, 14), (20, 28, 16), (24, 32, 18), (28, 36, 20)], (-0.07, -0.02, 0.03, 0.08), 'rest'),
    'grip':    ([(74, 92, 55), (80, 95, 58), (82, 96, 58), (84, 98, 60)], (0.03, 0.0, -0.02, -0.05), 'wrap'),
    'support': ([(40, 48, 26), (44, 52, 28), (48, 56, 30), (52, 60, 32)], (0, 0, 0, 0), 'side'),
}
THUMB = {   # путь большого пальца от основания
    'open':  [(0, 0, 0), (0.25, -0.30, -0.55), (0.35, -0.75, -1.05), (0.38, -1.20, -1.40)],
    'rest':  [(0, 0, 0), (0.35, -0.40, -0.45), (0.55, -1.00, -0.55), (0.62, -1.55, -0.45)],
    'wrap':  [(0, 0, 0), (0.55, -0.45, -0.55), (1.35, -0.95, -0.45), (1.80, -1.25, 0.15)],
    'side':  [(0, 0, 0), (0.40, -0.35, -0.55), (0.85, -0.95, -0.85), (1.15, -1.55, -0.95)],
}


def finger_tube(p0, d0, lens, angs, r, spread):
    """путь пальца с суставами; путь, радиусы, «ладонная» нормаль точки, длина вдоль пальца, полная длина"""
    d = rot_x(spread) @ d0
    pts = [p0.copy()]; rads = [r]; palm = [np.array([1.0, 0, 0])]; along = [0.0]
    cum = 0.0; total = sum(lens)
    for seg_i, (L, a) in enumerate(zip(lens, angs)):
        steps = 5
        for s in range(1, steps + 1):
            ang = math.radians(a) * min(1.0, s / 2.0)                          # сгиб в начале фаланги (сустав)
            R = rot_z(math.radians(cum) + ang)
            pts.append(pts[-1] + (R @ d) * L / steps)
            knuckle = 0.05 * math.exp(-((s - 0.5) / 0.9) ** 2)                # утолщение сустава
            rads.append(r * (1 - 0.07 * seg_i - 0.025 * s / steps + knuckle))
            palm.append(R @ np.array([1.0, 0, 0])); along.append(along[-1] + L / steps)
        cum += a
    tip_d = rot_z(math.radians(cum)) @ d
    tip = pts[-1]
    for k, f in enumerate((0.85, 0.6, 0.25)):
        pts.append(tip + tip_d * r * (0.3 + 0.26 * k)); rads.append(rads[-1] * f); palm.append(palm[-1]); along.append(total + r)
    return np.array(pts), np.array(rads), np.array(palm), np.array(along), total


def hand(pose):
    curls, spread, tpose = POSES[pose]
    H = Part(); S = HAND_SCALE
    yw = np.linspace(1.35, -0.35, 7)                                            # краги под манжетой
    V, F, UV, _ = frame_tube(np.c_[np.zeros(7), yw, np.zeros(7)], [1.64, 1.63, 1.58, 1.50, 1.42, 1.36, 1.33], seg=28)
    H.add(V, F, T_BACK, UV)
    yv = np.linspace(0.55, -0.05, 4)                                            # ремешок на липучке
    V, F, UV, _ = frame_tube(np.c_[np.zeros(4), yv, np.zeros(4)], [1.50, 1.56, 1.56, 1.47], seg=28)
    H.add(V, F, T_VELCRO, UV)
    V, F, UV = blob((-1.55, 0.25, 0.55), (0.12, 0.33, 0.42), n=6, e=0.4)       # язычок
    H.add(V, F, T_TAB, UV)
    # ладонь: ладонная сторона (+x) — кожа, тыльная — ткань
    V, F, UV = blob((0.0, -PALM_LEN / 2 + 0.02, 0.0), (0.66, PALM_LEN / 2 + 0.16, 1.55), n=14, e=0.62)
    V[:, 0] -= 0.14 * (1 - (V[:, 2] / 1.55) ** 2) * (V[:, 0] < 0)              # выпуклая тыльная сторона
    V[:, 0] += 0.08 * (V[:, 0] > 0) * np.exp(-((V[:, 1] + 1.0) / 0.5) ** 2)    # подушечка
    N = smooth_normals(V, F)
    H.add(V * S, F, np.where(N[:, 0] > 0.1, T_PALM, T_BACK), np.c_[(V[:, 2] + 1.7) / 3.4, (-V[:, 1] + 0.3) / 2.6], N)
    # пальцы
    for fi, (z, lens, r) in enumerate(FINGERS):
        p0 = np.array([0.02, -PALM_LEN + 0.12 - (0.12 if fi in (0, 3) else 0.0), z])
        pts, rads, palm, along, total = finger_tube(p0, np.array([0, -1.0, 0]), lens, curls[fi], r, spread[fi])
        V, F, UV, RING = frame_tube(pts, rads, seg=14, ref=np.array([0, 0, 1.0]))
        N = smooth_normals(V, F)
        tile = np.where((N * palm[RING]).sum(1) > 0.05, T_PALM, T_BACK)
        tile = np.where(along[RING] > total - lens[2] * 0.55, T_TIP, tile)      # усиленные кончики
        H.add(V * S, F, tile, np.c_[UV[:, 0], along[RING] / (total + r)], N)
        # резиновые пластинки на тыльной стороне основной и средней фаланг
        for (a0, a1, th) in ((0.15, lens[0] * 0.8, 0.12), (lens[0] + 0.12, lens[0] + lens[1] * 0.75, 0.1)):
            sel = [i for i in range(len(pts)) if a0 <= along[i] <= a1]
            if len(sel) < 2: continue
            q = pts[sel] - palm[sel] * (rads[sel][:, None] * 0.92)
            V, F, UV, _ = frame_tube(q, [th] * len(sel), seg=10, ref=np.array([0, 0, 1.0]))
            V[:, 2] = q[:, 2].mean() + (V[:, 2] - q[:, 2].mean()) * (rads[sel].mean() * 1.2 / th)
            H.add(V * S, F, T_RUBBER, UV)
    for fi, (z, lens, r) in enumerate(FINGERS):                                 # накладки на костяшках
        V, F, UV = blob((-0.60, -PALM_LEN + 0.18, z), (0.17, 0.30, r * 1.05), n=8, e=0.45)
        H.add(V * S, F, T_RUBBER, UV)
    V, F, UV = blob((-0.70, -0.95, 0.0), (0.10, 0.55, 1.15), n=10, e=0.4)       # пластина на тыле
    H.add(V * S, F, T_RUBBER, UV)
    # большой палец
    path = np.array(THUMB[tpose], float) + [0.42, -0.50, -1.22]
    t = np.linspace(0, 1, 16)
    pts = np.array([np.interp(t, np.linspace(0, 1, len(path)), path[:, k]) for k in range(3)]).T
    rads = np.interp(t, [0, 0.3, 1], [0.50, 0.40, 0.32])
    tip = pts[-1]; dd = pts[-1] - pts[-2]; dd /= np.linalg.norm(dd)
    pts = np.vstack([pts] + [tip + dd * 0.32 * (0.3 + 0.26 * k) for k in range(3)])
    rads = np.r_[rads, rads[-1] * np.array([0.85, 0.6, 0.25])]
    V, F, UV, RING = frame_tube(pts, rads, seg=14, ref=np.array([0, 1.0, 0]))
    N = smooth_normals(V, F)
    tile = np.where(N[:, 0] - 0.3 * N[:, 2] > 0.15, T_PALM, T_BACK)
    tile = np.where(RING >= len(pts) - 7, T_TIP, tile)
    H.add(V * S, F, tile, UV, N)
    V, F, UV = blob((0.48, -0.72, -1.08), (0.36, 0.62, 0.52), n=10, e=0.8)       # мышца большого пальца
    H.add(V * S, F, T_PALM, UV)
    for i in range(len(H.V)): H.V[i] = H.V[i] + np.array([ARM_X, WRIST_Y, 0.0])
    return H


# =================================================================== текстура (атлас 4×2 по 256 px, цвет в текстуре)
def atlas():
    R = 256
    rng = np.random.default_rng(5)
    y, x = np.mgrid[0:R, 0:R].astype(float)

    def tn(freq, seed, oct=5):
        r = np.random.default_rng(seed); out = np.zeros((R, R)); amp = 1.0
        for o in range(oct):
            for k in range(6):
                fx, fy = r.integers(1, freq * (o + 1) + 2, 2); ph = r.uniform(0, 6.3)
                out += amp * np.sin((fx * x + fy * y) / R * 2 * math.pi + ph)
            amp *= 0.55
        return (out - out.min()) / (out.max() - out.min())

    def col(base, shade): return np.clip(np.stack([shade * base[0], shade * base[1], shade * base[2]], -1), 0, 1)

    tiles = []
    # 0 рукав: оливковая саржа, потёртости, грязь
    tw = 0.5 + 0.5 * np.sin((x + y) * math.pi / 2.2)
    sh = 0.82 + 0.08 * tw + 0.10 * (tn(6, 1) - 0.5) + 0.05 * (rng.random((R, R)) - 0.5)
    sh -= 0.25 * np.clip(tn(3, 2) - 0.68, 0, 1) * 3
    wear = np.clip(tn(5, 3) - 0.72, 0, 1) * 2.5
    tiles.append(np.clip(col((0.42, 0.40, 0.30), sh) + wear[..., None] * 0.07, 0, 1))
    # 1 ладонь: песочная синтетическая кожа, зерно, двойная строчка
    grain = tn(60, 4, 3)
    sh = 0.86 + 0.12 * grain ** 1.5 + 0.06 * (tn(4, 5) - 0.5) + 0.04 * (rng.random((R, R)) - 0.5)
    for yy in (70, 150, 210):
        st = ((np.abs(y - yy) < 1.2) & ((x // 5) % 2 == 0)) | ((np.abs(y - yy - 6) < 1.2) & (((x + 2) // 5) % 2 == 0))
        sh = np.where(st, sh * 0.62, sh); sh = np.where(np.abs(y - yy - 3) < 3.5, sh * 0.93, sh)
    sh -= 0.15 * np.clip(tn(4, 6) - 0.7, 0, 1) * 3
    for k in range(9):                                                         # складки-заломы кожи
        y0 = rng.uniform(20, 236); a = rng.uniform(-0.25, 0.25); w = rng.uniform(1.2, 2.6)
        dist = np.abs(y - (y0 + a * (x - 128) + 4 * np.sin(x / 23 + k)))
        sh -= 0.10 * np.exp(-(dist / w) ** 2) * (0.5 + 0.5 * np.sin(x / 40 + k * 1.7))
    tiles.append(col((0.66, 0.55, 0.40), sh))
    # 2 тыл: тёмная стрейч-ткань, трикотаж
    knit = 0.5 + 0.5 * np.sin(x * math.pi / 1.5) * np.cos(y * math.pi / 2.0)
    sh = 0.80 + 0.10 * knit + 0.08 * (tn(8, 7) - 0.5) + 0.05 * (rng.random((R, R)) - 0.5)
    for xx in (64, 192):                                                       # шов панели со строчкой
        sh = np.where(np.abs(x - xx) < 2.0, sh * 0.78, sh)
        sh = np.where((np.abs(x - xx - 5) < 1.0) & ((y // 5) % 2 == 0), sh * 1.35, sh)
    sh += 0.05 * np.clip(tn(3, 11) - 0.6, 0, 1) * 3                           # пыль, потёртости
    tiles.append(col((0.25, 0.255, 0.24), sh))
    # 3 резина: соты
    hx = (np.sin(x / 7.0) + np.sin((x * 0.5 + y * 0.866) / 7.0) + np.sin((x * 0.5 - y * 0.866) / 7.0)) / 3
    tiles.append(col((0.17, 0.17, 0.17), 0.80 + 0.14 * (hx > 0.25) + 0.06 * (tn(10, 8) - 0.5)))
    # 4 липучка
    tiles.append(col((0.13, 0.13, 0.13), 0.75 + 0.25 * rng.random((R, R)) ** 2 + 0.08 * ((y // 3) % 2)))
    # 5 кончики: замша темнее
    tiles.append(col((0.53, 0.44, 0.32), 0.82 + 0.16 * tn(30, 9, 3) + 0.05 * (rng.random((R, R)) - 0.5)))
    # 6 манжета рукава: олива темнее, рубчик
    tiles.append(col((0.33, 0.32, 0.24), 0.80 + 0.10 * (0.5 + 0.5 * np.sin(x * math.pi / 3)) + 0.08 * (tn(6, 10) - 0.5)))
    # 7 лента/язычок
    tiles.append(col((0.20, 0.20, 0.19), 0.85 + 0.1 * (0.5 + 0.5 * np.sin(y * math.pi / 2)) + 0.05 * (rng.random((R, R)) - 0.5)))
    img = (np.concatenate([np.concatenate(tiles[0:4], 1), np.concatenate(tiles[4:8], 1)], 0) * 255).astype(np.uint8)
    return np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])


# =================================================================== AO в цвет вершин
def bake_ao(P):
    from scipy.spatial import cKDTree
    V, N, UV, T, F = P.arrays()
    tree = cKDTree(V); occ = np.zeros(len(V))
    for d in (0.25, 0.5, 0.9):
        occ += np.clip(np.array([len(q) for q in tree.query_ball_point(V + N * d, d * 0.9)]) / 25.0, 0, 1)
    ao = 1 - 0.5 * np.clip(occ / 3, 0, 1)
    return V, N, UV, np.c_[ao, ao, ao], F


# =================================================================== запись
def write_bin(path, chunks):
    """STA1: кусок = имя, число вершин (кратно 4, треугольник = вырожденный квад), вершины по 11 float (поз, норм, uv, цвет)"""
    with open(path, 'wb') as f:
        f.write(struct.pack('>ii', 0x53544131, len(chunks)))
        px, py, pz = PIV
        for name, (V, N, UV, C, F) in chunks:
            idx = np.c_[F, F[:, 2]].reshape(-1)
            arr = np.zeros((len(idx), 11), '>f4')
            arr[:, 0] = (V[idx, 0] - px) / 16; arr[:, 1] = ((24 - V[idx, 1]) - py) / 16; arr[:, 2] = (V[idx, 2] - pz) / 16
            arr[:, 3] = N[idx, 0]; arr[:, 4] = -N[idx, 1]; arr[:, 5] = N[idx, 2]
            arr[:, 6:8] = UV[idx]; arr[:, 8:11] = C[idx]
            nb = name.encode(); f.write(struct.pack('>h', len(nb))); f.write(nb); f.write(struct.pack('>i', len(arr))); f.write(arr.tobytes())


def render_tris(chunks, tex, W, H, fov=70.0, bg=40, ortho=None):
    """z-буфер. chunks — (V в системе камеры: x вправо, y вверх, смотрим в −z; N; UV; C; F). ortho — px на единицу"""
    L = np.array([0.35, 0.8, 0.45]); L /= np.linalg.norm(L)
    zb = np.full((H, W), 1e9); cb = np.full((H, W, 3), bg / 255.0)
    th, tw = tex.shape[:2]
    fo = 1 / math.tan(math.radians(fov) / 2)
    for (V, N, UV, C, F) in chunks:
        Z = -V[:, 2]
        if ortho: X = V[:, 0] * ortho + W / 2; Y = -V[:, 1] * ortho + H / 2
        else:
            Zc = np.maximum(Z, 0.02)
            X = np.where(Z > 0.02, V[:, 0] / Zc * fo * H / 2 + W / 2, -1e5); Y = np.where(Z > 0.02, -V[:, 1] / Zc * fo * H / 2 + H / 2, -1e5)
        lam = 0.35 + 0.8 * np.clip(N @ L, 0, 1)
        for tri in F:
            xs, ys = X[tri], Y[tri]
            if xs.min() < -1e4: continue
            x0, x1 = int(max(0, xs.min())), int(min(W - 1, xs.max()) + 1); y0, y1 = int(max(0, ys.min())), int(min(H - 1, ys.max()) + 1)
            if x1 <= x0 or y1 <= y0: continue
            d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(d) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
            w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
            w2 = 1 - w0 - w1
            m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not m.any(): continue
            z = w0 * Z[tri[0]] + w1 * Z[tri[1]] + w2 * Z[tri[2]]
            sub = zb[y0:y1, x0:x1]; m &= z < sub
            sub[m] = z[m]
            u = w0 * UV[tri[0], 0] + w1 * UV[tri[1], 0] + w2 * UV[tri[2], 0]; v = w0 * UV[tri[0], 1] + w1 * UV[tri[1], 1] + w2 * UV[tri[2], 1]
            tc = tex[np.clip((v * th).astype(int), 0, th - 1), np.clip((u * tw).astype(int), 0, tw - 1)]
            sh = w0[..., None] * (C[tri[0]] * lam[tri[0]]) + w1[..., None] * (C[tri[1]] * lam[tri[1]]) + w2[..., None] * (C[tri[2]] * lam[tri[2]])
            cb[y0:y1, x0:x1][m] = np.clip(tc * sh * 1.25, 0, 1)[m]
    return cb


def preview(chunks, out):
    import cv2
    tex = atlas()[:, :, :3].astype(float) / 255
    rows = []
    for pose in POSES:
        row = []
        for yaw, pitch, cy, sc in ((-35, 20, 15.2, 18), (-35, 20, 12.0, 33), (60, 10, 12.0, 33), (150, 30, 12.0, 33), (-90, -55, 12.0, 33)):
            Rm = rot_x(math.radians(pitch)) @ rot_y(math.radians(yaw))
            ch = []
            for nm in ('sleeve', 'hand_' + pose):
                V, N, UV, C, F = chunks[nm]
                ch.append(((V - [ARM_X, cy, 0]) @ Rm.T, N @ Rm.T, UV, C, F))
            img = render_tris(ch, tex, 560, 560, ortho=sc * 2)
            row.append(cv2.resize((img[:, :, ::-1] * 255).astype(np.uint8), (280, 280), interpolation=cv2.INTER_AREA))
        rows.append(np.hstack(row))
    cv2.imwrite(out, np.vstack(rows))


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/arms_res'
    A = os.path.join(out, 'assets', 'stalarms'); os.makedirs(os.path.join(A, 'textures'), exist_ok=True)
    sl = Part(); sleeve(sl)
    chunks = {'sleeve': bake_ao(sl)}
    up = Part(); sleeve_part(up, SHOULDER_Y + 1.0, ELBOW_Y - 0.2, 2.35, 2.12, 7); chunks['upper'] = bake_ao(up)
    fo = Part(); sleeve_part(fo, ELBOW_Y, WRIST_Y + 0.6, 2.12, 1.82, 9, elbow_cap=True, cuff=True); chunks['fore'] = bake_ao(fo)
    ref = bake_ao(hand('relaxed'))                       # AO общий для всех поз (топология одна — смешиваются без мигания)
    for pose in POSES:
        V, N, UV, T, F = hand(pose).arrays()
        assert len(V) == len(ref[0]), 'позы должны иметь одинаковую топологию'
        chunks['hand_' + pose] = (V, N, UV, ref[3], F)
    write_bin(os.path.join(A, 'arms.bin'), list(chunks.items()))
    from PIL import Image
    Image.fromarray(atlas()).save(os.path.join(A, 'textures', 'arms.png'))
    for nm, c in chunks.items(): print(nm, len(c[4]), 'tri')
    if '--nopreview' not in sys.argv: preview(chunks, '/tmp/arms_preview.png')
