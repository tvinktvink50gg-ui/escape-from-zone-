"""Реалистичные руки от первого лица (мод stalarms): рукав куртки с манжетой и складками + перчатка с пальцами.

Координаты построения — «телесные» пиксели Minecraft: y вверх, перед = −z, правая рука вдоль x = −6
(плечо y = 24, конец ванильной руки y = 12). При записи переводятся в локальные координаты ModelPart руки
(как у костюмов stalmil: X = (x − pivot)/16, Y = ((24 − y) − pivot)/16).

Позы кисти: grip — кулак на пистолетной рукоятке, support — левая под цевьём, relaxed — пустая рука.
Запуск: python3 arms.py <папка ресурсов>  → <папка>/assets/stalarms/arms.bin, textures/arms.png, превью /tmp/arms_preview.png
"""
import math, struct, sys, os
import numpy as np

PIV = {'R': (-5.0, 2.0, 0.0), 'L': (5.0, 2.0, 0.0)}
WRIST_Y = 14.3          # запястье (телесные пиксели)
ARM_X = -6.0            # ось правой руки

# --- материалы: базовый цвет (вершинный) и участок атласа (0 — ткань, 1 — кожа, 2 — резина/накладки)
MAT = {
    'sleeve': ((0.36, 0.34, 0.27), 0), 'cuff': ((0.29, 0.28, 0.22), 0), 'strap': ((0.17, 0.17, 0.15), 2),
    'glove': ((0.31, 0.28, 0.24), 1), 'pad': ((0.22, 0.21, 0.19), 2), 'seam': ((0.27, 0.25, 0.21), 1),
}


# =================================================================== геометрия
class Part:
    def __init__(self): self.V, self.N, self.UV, self.C, self.F = [], [], [], [], []

    def add(self, V, F, mat, uv, N=None):
        base = sum(len(v) for v in self.V)
        col, tile = MAT[mat]
        if N is None: N = smooth_normals(V, F)
        self.V.append(V); self.N.append(N); self.F.append(F + base)
        self.UV.append(np.c_[uv[:, 0] * 0.3333 % 0.3333 + tile * 0.3333, uv[:, 1] % 1.0])
        self.C.append(np.tile(np.array(col), (len(V), 1)))

    def arrays(self):
        return (np.vstack(self.V), np.vstack(self.N), np.vstack(self.UV), np.vstack(self.C), np.vstack(self.F))


def smooth_normals(V, F):
    N = np.zeros_like(V)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for k in range(3): np.add.at(N, F[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)


def frame_tube(path, radius, seg=16, cap0=True, cap1=True, rfun=None):
    """трубка вдоль пути; radius — число или массив; rfun(i, theta) — множитель радиуса (складки)"""
    path = np.asarray(path, float); k = len(path)
    T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    ref = np.array([1.0, 0, 0]) if abs(T[0][0]) < 0.9 else np.array([0, 0, 1.0])
    n = np.cross(T[0], ref); n /= np.linalg.norm(n)
    V, UV = [], []
    for i in range(k):
        n = n - T[i] * np.dot(n, T[i]); n /= np.linalg.norm(n); b = np.cross(T[i], n)
        r = radius[i] if hasattr(radius, '__len__') else radius
        for s in range(seg + 1):
            th = 2 * math.pi * s / seg
            m = rfun(i, th) if rfun else 1.0
            V.append(path[i] + (math.cos(th) * n + math.sin(th) * b) * r * m)
            UV.append((s / seg * 3, i / max(1, k - 1) * 2))
    F = []
    for i in range(k - 1):
        for s in range(seg):
            a = i * (seg + 1) + s; c = a + seg + 1
            F += [(a, c, a + 1), (a + 1, c, c + 1)]
    V = np.array(V); UV = np.array(UV, float)
    for end, sgn, on in ((0, -1, cap0), (k - 1, 1, cap1)):
        if not on: continue
        ci = len(V); V = np.vstack([V, path[end] + T[end] * sgn * 0.0]); UV = np.vstack([UV, [0.5, 0.5]])
        for s in range(seg):
            a = end * (seg + 1) + s
            F.append((ci, a + 1, a) if sgn < 0 else (ci, a, a + 1))
    return V, np.array(F), UV


def rounded_box(lo, hi, r, n=8, e=0.35):
    """скруглённый брусок (суперэллипсоид-ish) — для ладони и накладок"""
    lo, hi = np.array(lo, float), np.array(hi, float); c, h = (lo + hi) / 2, (hi - lo) / 2
    us, vs = np.linspace(0, 2 * math.pi, 4 * n + 1), np.linspace(-math.pi / 2, math.pi / 2, 2 * n + 1)
    V, UV = [], []
    sp = lambda w, p: np.sign(w) * np.abs(w) ** p
    for j, v in enumerate(vs):
        for i, u in enumerate(us):
            x = sp(math.cos(v), e) * sp(math.cos(u), e); y = sp(math.sin(v), e); z = sp(math.cos(v), e) * sp(math.sin(u), e)
            V.append(c + np.array([x, y, z]) * h); UV.append((i / len(us) * 2, j / len(vs)))
    F = []
    W = len(us)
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
    """рукав куртки: от плеча до запястья, сужается, у локтя складки «гармошкой», манжета с липучкой"""
    rng = np.random.default_rng(seed)
    ys = np.linspace(23.9, 15.0, 30)
    path = np.c_[np.full_like(ys, ARM_X), ys, np.zeros_like(ys)]
    path[:, 2] += 0.12 * np.sin((ys - 15) / 9 * math.pi)                     # лёгкий изгиб в локте
    rad = np.interp(ys, [15.0, 17.5, 19.2, 20.5, 23.9], [1.80, 1.93, 2.05, 2.08, 2.18])
    ph = rng.uniform(0, 6.3, 4)
    def folds(i, th):
        y = ys[i]
        elbow = math.exp(-((y - 19.3) / 1.4) ** 2)                            # у локтя ткань собирается
        m = 1 + 0.030 * math.sin(5 * th + y * 1.9 + ph[0]) + 0.018 * math.sin(9 * th - y * 2.7 + ph[1])
        m += elbow * (0.05 * max(0.0, math.sin(y * 7.5 + ph[2])) ** 2) * (0.6 + 0.4 * math.cos(th - 1.2))
        m += 0.02 * math.sin(3 * th + ph[3]) * (1 - elbow)
        return m * (1.0 if math.cos(th) > -2 else 1)
    V, F, UV = frame_tube(path, rad, seg=28, cap0=True, cap1=False, rfun=folds)
    V[:, 2] = V[:, 2] * 0.95                                                   # сечение чуть сплюснутое
    P.add(V, F, 'sleeve', UV)
    # шов по внутренней стороне
    ys2 = np.linspace(23.5, 15.4, 20)
    sp = np.c_[ARM_X + np.interp(ys2, ys[::-1], rad[::-1]) * 0.985, ys2, np.zeros_like(ys2) + 0.35]
    V, F, UV = frame_tube(sp, 0.07, seg=5); P.add(V, F, 'seam', UV)
    # манжета
    yc = np.linspace(15.75, 14.65, 6)
    V, F, UV = frame_tube(np.c_[np.full(6, ARM_X), yc, np.zeros(6)], [1.86, 1.97, 1.99, 1.99, 1.97, 1.86], seg=28,
                          rfun=lambda i, th: 1 + 0.012 * math.sin(14 * th))
    P.add(V, F, 'cuff', UV)
    V, F, UV = rounded_box((ARM_X - 2.05, 14.85, -0.75), (ARM_X - 1.80, 15.55, 0.75), 0.1)    # липучка снаружи
    P.add(V, F, 'strap', UV)


# =================================================================== кисть
FINGERS = [  # (смещение вдоль ширины ладони z, длины фаланг, радиус)
    (-1.06, (0.95, 0.60, 0.46), 0.33),   # указательный (спереди, −z)
    (-0.35, (1.05, 0.68, 0.48), 0.34),   # средний
    (0.36, (0.98, 0.63, 0.45), 0.325),   # безымянный
    (1.02, (0.76, 0.48, 0.38), 0.285),   # мизинец
]
POSES = {   # углы сгиба фаланг (градусы) для каждого пальца, поза большого пальца
    'grip':    ([(72, 92, 55), (78, 95, 58), (80, 96, 58), (82, 98, 60)], 'wrap'),
    'support': ([(40, 48, 26), (44, 52, 28), (48, 56, 30), (52, 60, 32)], 'side'),
    'relaxed': ([(14, 20, 12), (18, 24, 14), (22, 28, 16), (26, 32, 18)], 'rest'),
}
PALM_LEN = 1.95
HAND_SCALE = 1.38


def hand(P, pose):
    """кисть в локальной системе: запястье в (0,0,0), к плечу +y, ладонь смотрит в +x; потом ставится на руку"""
    curls, thumb = POSES[pose]
    H = Part()
    # запястье-краги перчатки (уходят под манжету)
    yw = np.linspace(1.25, -0.35, 6)
    V, F, UV = frame_tube(np.c_[np.zeros(6), yw, np.zeros(6)], [1.62, 1.60, 1.52, 1.42, 1.36, 1.33], seg=24)
    H.add(V, F, 'glove', UV)
    # ладонь: тыльная сторона чуть выпуклая
    V, F, UV = rounded_box((-0.62, -PALM_LEN - 0.2, -1.52), (0.64, 0.12, 1.52), 0.4, e=0.6)
    V[:, 0] -= 0.12 * (1 - ((V[:, 2] / 1.48) ** 2)) * (V[:, 0] < 0)              # горб тыльной стороны
    H.add(V, F, 'glove', UV)
    # накладка на костяшки и тыльную сторону (тактическая перчатка)
    V, F, UV = rounded_box((-0.78, -PALM_LEN - 0.02, -1.34), (-0.50, -PALM_LEN + 0.42, 1.34), 0.12)
    H.add(V, F, 'pad', UV)
    # пальцы
    for fi, (z, lens, r) in enumerate(FINGERS):
        angs = curls[fi]
        p = np.array([0.0, -PALM_LEN + 0.05 - (0.1 if fi in (0, 3) else 0), z])
        d = np.array([0.0, -1.0, 0.0])
        spread = {'relaxed': (-0.08, -0.03, 0.03, 0.09)}.get(pose, (0, 0, 0, 0))[fi]
        d = rot_x(spread) @ d
        pts = [p.copy()]; rads = [r]
        for seg_i, (L, a) in enumerate(zip(lens, angs)):
            d = rot_z(math.radians(a)) @ d                                       # сгиб к ладони (+x)
            steps = 4
            for s in range(1, steps + 1):
                pts.append(pts[-1] + d * L / steps)
                rads.append(r * (1 - 0.06 * seg_i - 0.02 * s / steps))
        pts = np.array(pts)
        # скругление кончика
        tip = pts[-1]; dd = d
        for k, f in enumerate((0.75, 0.45, 0.12)):
            pts = np.vstack([pts, tip + dd * r * (0.35 + 0.25 * k)]); rads.append(rads[-1] * f)
        V, F, UV = frame_tube(pts, rads, seg=12, cap0=True, cap1=True)
        H.add(V, F, 'glove', UV)
        # шов-усиление на средней фаланге
        mid = len(lens) * 4 // 2 + 1
        V, F, UV = frame_tube(pts[mid - 1:mid + 2], [rads[mid] * 1.06] * 3, seg=12, cap0=False, cap1=False)
        H.add(V, F, 'pad', UV)
    # большой палец: основание у указательного на ладонной стороне
    base = np.array([0.45, -0.55, -1.25])
    if thumb == 'wrap':      # поперёк кулака — поверх средних фаланг указательного и среднего
        path = [base, base + [0.55, -0.45, -0.55], base + [1.35, -0.95, -0.45], base + [1.80, -1.25, 0.15], base + [1.85, -1.35, 0.55]]
    elif thumb == 'side':    # вдоль цевья
        path = [base, base + [0.40, -0.35, -0.55], base + [0.85, -0.95, -0.85], base + [1.15, -1.55, -0.95]]
    else:                    # расслабленно, у указательного
        path = [base, base + [0.35, -0.40, -0.45], base + [0.55, -1.00, -0.55], base + [0.62, -1.55, -0.45]]
    path = np.array(path, float)
    t = np.linspace(0, 1, 14)
    pts = np.array([np.interp(t, np.linspace(0, 1, len(path)), path[:, k]) for k in range(3)]).T
    rads = list(np.interp(t, [0, 0.35, 1], [0.48, 0.38, 0.30]))
    tip = pts[-1]; dd = (pts[-1] - pts[-2]); dd /= np.linalg.norm(dd)
    for k, f in enumerate((0.75, 0.45, 0.12)):
        pts = np.vstack([pts, tip + dd * 0.3 * (0.35 + 0.25 * k)]); rads.append(rads[-1] * f)
    V, F, UV = frame_tube(pts, rads, seg=12)
    H.add(V, F, 'glove', UV)
    # мускул у основания большого пальца
    V, F, UV = rounded_box((0.2, -1.3, -1.6), (0.85, -0.1, -0.5), 0.3, e=0.8)
    H.add(V, F, 'glove', UV)
    for i in range(1, len(H.V)): H.V[i] = H.V[i] * HAND_SCALE                       # кисть крупнее (пропорции к толщине рукава)
    for i in range(len(H.V)): H.V[i] = H.V[i] + np.array([ARM_X, WRIST_Y, 0.0])     # запястье на конец рукава
    return H


def build_hand(pose): return hand(None, pose)


# =================================================================== атлас (ткань | кожа | резина), 384×128
def atlas():
    rng = np.random.default_rng(5)
    W, H = 128, 128
    def tileable_noise(scale, seed):
        r = np.random.default_rng(seed); out = np.zeros((H, W))
        y, x = np.mgrid[0:H, 0:W] / W * 2 * math.pi
        for k in range(24):
            fx, fy = r.integers(1, scale, 2); ph = r.uniform(0, 6.3)
            out += np.sin(fx * x + fy * y + ph) / (1 + 0.15 * (fx + fy))
        return (out - out.min()) / (out.max() - out.min())
    y, x = np.mgrid[0:H, 0:W]
    weave = 0.5 + 0.5 * np.sin(x * math.pi / 1.5) * np.sin(y * math.pi / 1.5)                  # саржа
    twill = 0.5 + 0.5 * np.sin((x + y) * math.pi / 2.0)
    fabric = 0.86 + 0.07 * weave + 0.05 * twill + 0.10 * (tileable_noise(9, 1) - 0.5)
    fabric -= 0.10 * np.clip(tileable_noise(4, 2) - 0.62, 0, 1) * 3                            # потёртости и грязь
    grain = tileable_noise(40, 3)
    leather = 0.84 + 0.16 * grain ** 2 + 0.06 * (tileable_noise(6, 4) - 0.5)
    leather = np.where(np.abs(((y % 32) - 16)) < 0.6, leather * 0.82, leather)                    # строчка
    rubber = 0.82 + 0.12 * (tileable_noise(30, 6) - 0.5) + 0.06 * ((x // 6 + y // 6) % 2)       # рифление
    img = np.concatenate([fabric, leather, rubber], 1)
    img = np.clip(img, 0, 1)
    rgb = (np.stack([img] * 3, -1) * 255).astype(np.uint8)
    return np.dstack([rgb, np.full(img.shape, 255, np.uint8)])


# =================================================================== ambient occlusion в цвет вершин
def bake_ao(P):
    from scipy.spatial import cKDTree
    V, N, UV, C, F = P.arrays()
    tree = cKDTree(V); occ = np.zeros(len(V))
    for d in (0.25, 0.5, 0.9):
        cnt = np.array([len(q) for q in tree.query_ball_point(V + N * d, d * 0.9)])
        occ += np.clip(cnt / 25.0, 0, 1)
    ao = 1 - 0.55 * np.clip(occ / 3, 0, 1)
    return V, N, UV, C * ao[:, None], F


# =================================================================== запись
def write_bin(path, chunks):
    """STA1: число кусков; кусок = имя (utf), число вершин (кратно 4, треугольник = вырожденный квад), вершины по 11 float"""
    with open(path, 'wb') as f:
        f.write(struct.pack('>ii', 0x53544131, len(chunks)))
        for name, side, (V, N, UV, C, F) in chunks:
            px, py, pz = PIV[side]
            if side == 'L':                                           # зеркало правой руки
                V = V * [-1, 1, 1]; N = N * [-1, 1, 1]; F = F[:, ::-1]
            buf = bytearray(); n = 0
            for tri in F:
                for i in (tri[0], tri[1], tri[2], tri[2]):
                    buf += struct.pack('>11f', (V[i, 0] - px) / 16, ((24 - V[i, 1]) - py) / 16, (V[i, 2] - pz) / 16,
                                       N[i, 0], -N[i, 1], N[i, 2], UV[i, 0], UV[i, 1], *C[i])
                    n += 1
            nb = name.encode(); f.write(struct.pack('>h', len(nb))); f.write(nb); f.write(struct.pack('>i', n)); f.write(buf)


def preview(chunks, out, views=((-30, 15, 15.5, 20), (200, 15, 15.5, 20), (-35, 25, 12.8, 55), (55, 10, 12.8, 55), (140, 30, 12.8, 55), (-90, -60, 12.8, 55))):
    """z-буфер с плавным освещением. views: (поворот, наклон, центр по y, масштаб px→пиксели)"""
    import cv2
    tex = atlas()[:, :, :3].astype(float) / 255
    S = 300; SS = 2; W = S * SS
    L = np.array([0.45, 0.75, -0.5]); L /= np.linalg.norm(L)
    tiles = []
    for (yaw, pitch, cy, sc) in views:
        R = rot_x(math.radians(pitch)) @ rot_y(math.radians(yaw))
        zb = np.full((W, W), 1e9); cb = np.full((W, W, 3), 40 / 255.0)
        for name, side, (V, N, UV, C, F) in chunks:
            Vc = (V - [ARM_X, cy, 0]) @ R.T
            X = Vc[:, 0] * sc * SS + W / 2; Y = -Vc[:, 1] * sc * SS + W / 2; Z = Vc[:, 2]
            lam = 0.30 + 0.85 * np.clip(N @ L, 0, 1)
            t = tex[(UV[:, 1] * 127).astype(int) % 128, (UV[:, 0] * 383).astype(int) % 384]
            col = np.clip(C * t * lam[:, None] * 1.5, 0, 1)
            for tri in F:
                xs, ys = X[tri], Y[tri]
                x0, x1 = int(max(0, xs.min())), int(min(W - 1, xs.max()) + 1); y0, y1 = int(max(0, ys.min())), int(min(W - 1, ys.max()) + 1)
                if x1 <= x0 or y1 <= y0: continue
                gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
                d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
                if abs(d) < 1e-9: continue
                w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
                w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
                w2 = 1 - w0 - w1
                m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
                if not m.any(): continue
                z = w0 * Z[tri[0]] + w1 * Z[tri[1]] + w2 * Z[tri[2]]
                sub = zb[y0:y1, x0:x1]; m &= z < sub
                sub[m] = z[m]
                c = w0[..., None] * col[tri[0]] + w1[..., None] * col[tri[1]] + w2[..., None] * col[tri[2]]
                cb[y0:y1, x0:x1][m] = c[m]
        tiles.append(cv2.resize((cb[:, :, ::-1] * 255).astype(np.uint8), (S, S), interpolation=cv2.INTER_AREA))
    cv2.imwrite(out, np.hstack(tiles))


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/arms_res'
    A = os.path.join(out, 'assets', 'stalarms'); os.makedirs(os.path.join(A, 'textures'), exist_ok=True)
    sl = Part(); sleeve(sl); slA = bake_ao(sl)
    chunks = [('sleeve', 'R', slA)]                     # левая рука — зеркало правой (делает мод при загрузке)
    for pose in POSES: chunks.append((f'hand_{pose}', 'R', bake_ao(build_hand(pose))))
    write_bin(os.path.join(A, 'arms.bin'), chunks)
    from PIL import Image
    Image.fromarray(atlas()).save(os.path.join(A, 'textures', 'arms.png'))
    for nm, _, c in chunks: print(nm, len(c[4]), 'tri')
    import cv2
    rows = [cv2.imread(preview([c for c in chunks if c[0] in ('sleeve', f'hand_{p}')], f'/tmp/arms_{p}.png') or f'/tmp/arms_{p}.png') for p in POSES]
    cv2.imwrite('/tmp/arms_preview.png', np.vstack(rows))
