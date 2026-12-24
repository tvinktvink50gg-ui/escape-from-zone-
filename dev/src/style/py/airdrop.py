"""Аирдроп (мод stalcases, исходников у нас нет): python3 airdrop.py [landed|fall] <stalcases.jar> → style/res/stylepack/assets/stalcases — своя сетка и картинка поверх чужих.
Размер и посадка как у старой модели (ящик 1,95 блока, купол до 6,14), меняется только вид. Единицы — 1/32 блока, y вверх. Мастерская — loot/kit.py (только берём оттуда).
Формат сетки: SAD3, вершин, треугольников, вершины (xyz, нормаль), номера, uv на угол — всё big-endian."""
import sys, os, struct, zipfile, io
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../../loot'); from kit import *
from PIL import ImageDraw as ID_
OUT = H + '/../res/stylepack/assets/stalcases/'; K = 32.
WOOD = (((62, 70, 43), .46), ((82, 66, 45), .57), ((39, 40, 33), .61), ((128, 118, 82), .7))                            # тёмный «лес»: зелень, бурый, чёрный, редкий песок
CAM = mat((90, 95, 58), camo=WOOD, ec=(120, 118, 96), es=.42, dirt=.42, mid=.13, big=.16, gr=.07, rust=.06); CLO = mat((88, 93, 58), camo=WOOD, es=.06, dirt=.34, mid=.12, big=.16, gr=.12)
OLV = mat((72, 77, 50), ec=(128, 126, 106), es=.6, dirt=.4, rust=.16, metal=.12); STL = mat((88, 90, 85), ec=(168, 166, 156), es=.7, metal=.4, rust=.26, dirt=.4); HRD = mat((104, 104, 98), ec=(190, 188, 178), metal=.45, rust=.18); DRK = mat((30, 31, 28), ec=(80, 80, 74), dirt=.3)
WEB = mat((106, 98, 68), ec=(110, 104, 78), es=.2, dirt=.4, gr=.1, stripe=(1, .9, (76, 70, 48), .2)); WBX = dict(WEB, stripe=(2, .9, (76, 70, 48), .2)); COR = mat((86, 82, 62), es=.1, dirt=.3, gr=.12); PLY = mat((104, 84, 56), ec=(150, 126, 90), dirt=.55, gr=.14, mid=.24, stripe=(0, 2.6, (88, 70, 46), .5)); LMP = mat((206, 96, 28), ao=.2, dirt=.1); INK = (186, 182, 162)
YR = lambda q: rot(1, q)
def bolts(m, pts, ax, at, sd, r=.62, M_=HRD):
    for u, w in pts:
        c = np.zeros(3); c[(ax + 1) % 3], c[(ax + 2) % 3], c[ax] = u, w, at; d = np.zeros(3); d[ax] = sd * .42; m.cyl(c, c + d, r, M_, 6)
def star(n=420):
    im = Image.new('L', (n, n), 0); d = ID_.Draw(im); c = n / 2; d.ellipse((6, 6, n - 6, n - 6), fill=255); d.ellipse((34, 34, n - 34, n - 34), fill=0); P = [(c + (c * .74 if i % 2 == 0 else c * .285) * np.sin(i * np.pi / 5), c - (c * .74 if i % 2 == 0 else c * .285) * np.cos(i * np.pi / 5)) for i in range(10)]; d.polygon(P, fill=255)
    a = np.array(im).astype(np.float32)
    r = np.random.default_rng(4); w = cv2.GaussianBlur(r.random((n, n)).astype(np.float32), (0, 0), 5); w = (w - w.min()) / np.ptp(w); f = cv2.GaussianBlur(r.random((n, n)).astype(np.float32), (0, 0), 1.2); f = (f - f.min()) / np.ptp(f); a *= np.clip((w * .7 + f * .5 - .3) * 5, .12, .92); return Image.fromarray(np.dstack([np.full((n, n, 3), INK, np.uint8), a.astype(np.uint8)]), 'RGBA')
def text(w, h, l, wear=.2): return label(w, h, INK + (0,), l, None, wear)
def crate(m):
    """ящик на полозьях: камуфляжные щиты, рама, стальные углы, стяжные ремни с пряжками, защёлки, ручки, маячок"""
    for z in (-19, 0, 19): m.box((-28, 0, z - 4), (28, 4.2, z + 4), PLY, .5)
    m.box((-30, 4.2, -30), (30, 6.4, 30), STL, .6); m.box((-28.6, 6, -28.6), (28.6, 58, 28.6), CAM, .6); m.box((-29.3, 47.4, -29.3), (29.3, 48.6, 29.3), DRK, .1); m.box((-30, 48.6, -30), (30, 60, 30), CAM, 1.4); m.box((-24, 59.6, -24), (24, 60.7, 24), CAM, .5)
    for q in (0, 90, 180, 270):
        T = YR(q); B = lambda a, b, M_, bev=.4: m.box(a, b, M_, bev, T); side = q in (90, 270)
        for s in (1, -1): B((s * 23.6, 6, 28), (s * 30, 47.4, 30), OLV, .7)
        B((-24, 6, 28), (24, 10.6, 30), OLV, .6); B((-24, 43.4, 28), (24, 47.4, 30), OLV, .6); B((-24, 49.6, 29.6), (24, 52, 30.7), OLV, .4)
        B((-12.6, 13, 28.2), (12.6, 41, 29.2), CAM, .5)                                                              # щит под трафарет
        for s in (1, -1):
            B((s * 14.2, 10.6, 28.2), (s * 15.6, 43.4, 29.4), OLV, .4)
            for y in np.arange(13.5, 42, 5.4): m.cyl(*[T(np.array([[s * 14.9, y, z]]))[0] for z in (29.3, 29.75)], .55, HRD, 6)
            for x in (s * 17.6,):
                M_ = WEB; B((x - 2.3, 5, 30.1), (x + 2.3, 60.9, 30.85), M_, .2) if not side else None               # стяжной ремень
                if not side:
                    B((x - 3.2, 34, 30.8), (x + 3.2, 41, 31.6), HRD, .3); B((x - 2.2, 35.4, 31.4), (x + 2.2, 39.6, 32), DRK, .1); m.tube([T(np.array([[x + d, y, 32.4]]))[0] for d, y in ((-3, 40.4), (3, 40.4))], .55, HRD, 8); B((x - 2.9, 33, 31.6), (x - 2.1, 40.8, 33), HRD, .2); B((x + 2.1, 33, 31.6), (x + 2.9, 40.8, 33), HRD, .2); B((x - 2.1, 22, 30.8), (x + 2.1, 34.2, 31.3), WEB, .15)      # пряжка с храповиком и хвост ремня
            if side:                                                                                                  # защёлка крышки
                x = s * 19.4; B((x - 2.6, 38.6, 29.8), (x + 2.6, 46.8, 30.9), STL, .35); B((x - 1.7, 40, 30.8), (x + 1.7, 47.8, 32), HRD, .4); B((x - 2.4, 50, 30.4), (x + 2.4, 54.4, 31.5), STL, .35); m.tube([T(np.array([p]))[0] for p in ((x - 1.5, 45.4, 32), (x - 1.5, 52.4, 32), (x + 1.5, 52.4, 32), (x + 1.5, 45.4, 32))], .38, HRD, 6); [m.cyl(*[T(np.array([[x + d, 39.6, z]]))[0] for z in (30.8, 31.2)], .4, HRD, 6) for d in (-1.8, 1.8)]
        if side:                                                                                                      # откидные ручки
            for s in (1, -1): x = s * 19.4; B((x - 3.6, 26.4, 28.2), (x + 3.6, 30.4, 30.2), STL, .4); m.tube([T(np.array([p]))[0] for p in ((x - 2.8, 28.6, 30.4), (x - 2.8, 27, 31.6), (x - 2.8, 22, 32), (x - 2, 20.6, 32), (x + 2, 20.6, 32), (x + 2.8, 22, 32), (x + 2.8, 27, 31.6), (x + 2.8, 28.6, 30.4))], .62, HRD, 8)
    for x in (-1, 1):                                                                                                 # ремни через крышку
        m.box((x * 17.6 - 2.3, 60.6, -30.8), (x * 17.6 + 2.3, 61.3, 30.8), WBX, .2)
        for z in (-1, 1):
            for y in (0, 1):                                                                                           # стальные углы
                Y = (4.4, 13) if y == 0 else (52.4, 61); m.box((x * 22.4, Y[0], z * 22.4), (x * 31.1, Y[1], z * 31.1), STL, .8); c = [(26.8 + d, sum(Y) / 2 + e) for d, e in ((-2.6, -2.6), (2.6, -2.6), (-2.6, 2.6), (2.6, 2.6))]
                bolts(m, [(y_, z * u) for u, y_ in c], 0, x * 31.1, x); bolts(m, [(x * u, y_) for u, y_ in c], 2, z * 31.1, z)
                if y: bolts(m, [(z * (26.8 + d), x * (26.8 + e)) for d, e in ((-2.6, -2.6), (2.6, -2.6), (-2.6, 2.6), (2.6, 2.6))], 1, 61, 1)
            m.box((x * 7.4, 60.4, z * 17), (x * 14, 61.5, z * 24), STL, .4); m.box((x * 9, 61.4, z * 20 - 1), (x * 12.4, 63.4, z * 20 + 1), STL, .4); m.torus((x * 10.7, 64.4, z * 20), 2.5, .55, HRD, 20, 8, ax=2)     # рым с кольцом
    m.box((-5, 60.5, -4), (5, 64.6, 4), OLV, .5); m.box((-3.9, 64.4, -3), (3.9, 65, 3), DRK, .2); m.lathe([(0, 0), (1.5, 0), (1.5, 1.6), (.9, 2.5), (0, 2.8)], LMP, 14, mv(-2, 64.8, 0)); m.tube([(3.2, 64.8, 1.4), (3.2, 74, 1.4)], .22, DRK, 6); m.cyl((3.2, 64.8, 1.4), (3.2, 66.6, 1.4), .6, DRK, 8)      # маячок
    for z in (1, -1): m.decal(2, z, (-11, 16, z * 29.2 - .3), (11, 38, z * 29.2 + .3), star()); m.decal(2, z, (-15, 53, z * 30 - .3), (15, 57.6, z * 30 + .3), text(900, 138, [('HEAVY DROP  ·  CLASS V', .5, .5, .62, INK, 'c')]))
    for x in (1, -1):
        a, b = (x * 29.2 - .3, 15, -12), (x * 29.2 + .3, 40, 12); m.decal(0, x, a, b, text(960, 1000, [('U.S. ARMY', .5, .13, .18, INK, 'c'), ('SUPPLY DROP', .5, .32, .155, INK, 'c'), ('NSN 8140-01-252', .5, .53, .105, INK, 'c'), ('WT 980 LB', .5, .66, .105, INK, 'c'), ('rect', .06, .765, .94, .785, INK), ('THIS SIDE UP', .5, .88, .12, INK, 'c')]))
        m.decal(0, x, (x * 30 - .3, 53, -9), (x * 30 + .3, 57.6, 9), text(560, 150, [('SALVAGE CHUTE', .5, .5, .55, INK, 'c')]))
def ribbon(m, P, w, t, M_, side=None):
    """лента вдоль пути: ширина w, толщина t"""
    d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; u = np.cross(d, [0, 1, 0]) if side is None else np.broadcast_to(np.array(side, float), d.shape); u = u / (np.linalg.norm(u, axis=1)[:, None] + 1e-9); n = np.cross(u, d); V = np.concatenate([[p + a * w * u_ + b * t * n_ for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p, u_, n_ in zip(P, u, n)]); k = len(P); m.add(V, [(i * 4 + 4 + j, i * 4 + 4 + (j + 1) % 4, i * 4 + (j + 1) % 4, i * 4 + j) for i in range(k - 1) for j in range(4)] + [(0, 1, 2, 3), tuple(4 * k - 1 - j for j in range(4))], M_)
def old(jar, n):
    b = zipfile.ZipFile(jar).read(f'assets/stalcases/airdrop/airdrop_{n}.bin'); V, T = struct.unpack('>ii', b[4:12]); return np.frombuffer(b, '>f4', V * 6, 12).reshape(-1, 6)[:, :3].astype(float), np.frombuffer(b, '>i4', T * 3, 12 + V * 24).reshape(-1, 3).astype(int)
def landed(jar):
    import trimesh, fast_simplification as fs; m = Mesh(); crate(m); v, i = old(jar, 'landed'); t = v[i] * K; t = t[(t[:, :, 2].mean(1) > 30) & (t[:, :, 1].mean(1) < 36)]; r = np.random.default_rng(1)        # куча купола — из старой сетки, без ступенек и старых ремней; h — её рельеф сверху
    x0, z0, w_, d_ = -48, 28, 97, 56; h = np.zeros((d_ * 2, w_ * 2), np.float32)
    for _ in range(60): a = r.random((len(t), 2)); a = np.where(a.sum(1, keepdims=True) > 1, 1 - a, a); p = t[:, 0] + (t[:, 1] - t[:, 0]) * a[:, :1] + (t[:, 2] - t[:, 0]) * a[:, 1:]; q = ((p[:, [2, 0]] - (z0, x0)) * 2).astype(int); k = np.all((q >= 0) & (q < h.shape), 1); np.maximum.at(h, tuple(q[k].T), p[k, 1].astype(np.float32))
    e_ = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)); h = cv2.morphologyEx(h, cv2.MORPH_CLOSE, e_(7)); o = cv2.morphologyEx(h, cv2.MORPH_OPEN, e_(19)); h = np.minimum(h, o + 2.2); h[:10] = np.maximum(h[:10], h[10:20].min(0) * .9); h = cv2.GaussianBlur(h, (0, 0), 1.7); h = np.minimum(h, 27)
    G = np.where(cv2.erode((h > 3).astype(np.uint8), e_(11)) > 0, h - 3.2, -.5)[::4, ::4]; Z, X = np.mgrid[0:G.shape[0], 0:G.shape[1]]; p = np.dstack([X * 2. + x0, G, Z * 2. + z0]).reshape(-1, 3); n_ = G.shape[1]; m.add(p, [(a * n_ + b, (a + 1) * n_ + b, (a + 1) * n_ + b + 1, a * n_ + b + 1) for a in range(G.shape[0] - 1) for b in range(n_ - 1) if G[a:a + 2, b:b + 2].max() > 0], CLO)      # подкладка под складками
    c = v[i].mean(1); lim = h[np.clip(((c[:, 2] * K - z0) * 2).astype(int), 0, h.shape[0] - 1), np.clip(((c[:, 0] * K - x0) * 2).astype(int), 0, h.shape[1] - 1)]; s = (c[:, 2] > .97) & (c[:, 1] * K < lim + 1.6); w, inv = np.unique(np.round(v, 4), axis=0, return_inverse=True); t = trimesh.Trimesh(w, inv.ravel()[i][s], process=True); t = max(t.split(only_watertight=False), key=lambda q: len(q.faces)); trimesh.smoothing.filter_taubin(t, iterations=16); p, f = fs.simplify(t.vertices.astype(np.float32), t.faces.astype(np.int32), target_count=10000); p = p * K; p[:, 2] -= 1.6; p[:, 1] = np.maximum(p[:, 1], -.4); m.add(p, [tuple(q) for q in f], CLO)
    top = lambda x, z: max(p[(np.abs(p[:, 0] - x) < 2) & (np.abs(p[:, 2] - z) < 2), 1].max(initial=0), .4)
    for x in (-1, 1):                                                                                                  # стропы: от колец через край в кучу
        X = x * 10.7; e = np.array([X * .9, top(X * .9, 45) + .4, 45]); P = [(X, 66, 20.4), (X, 63.6, 23), (X, 61.9, 27), (X, 61.6, 30.4), (X, 58.8, 32)]; q = np.linspace(0, 1, 9)[1:, None]; P += list(np.array([X, 58.8, 32.]) * (1 - q) + e * q - np.c_[q * 0, 9 * q * (1 - q), q * 0]); ribbon(m, np.array(P), 1.3, .25, WEB, (1, 0, 0)); ribbon(m, np.array([(X, 66, -19.6), (X, 62.6, -16), (X, 61.2, -10), (X, 61.2, 6), (X, 61.6, 14), (X, 65.6, 19.6)]), 1.3, .25, WBX, (1, 0, 0))
        m.box(e - (2.2, .6, 1.6), e + (2.2, 1.2, 1.6), HRD, .4); r = np.random.default_rng(5 + x)
        for k in range(6): a = r.uniform(-1.2, 1.2); L = r.uniform(9, 19); q = np.linspace(0, 1, 9); xs, zs = e[0] + np.sin(a) * L * q, e[2] + np.cos(a) * L * q; m.tube([(x_, top(x_, z_) + .35 + .8 * np.sin(np.pi * u) * (1 - u) if u else e[1] + .4, z_) for u, x_, z_ in zip(q, xs, zs)], .32, COR, 5)
    return m
def fall(jar):
    m = Mesh(); crate(m); n, g, S = 20, 6, 18; J = np.array([0, 82., 0])                                                # 20 клиньев купола, наполненных воздухом; два слоя ткани
    def pt(a, t, off=0):                                                                                               # t: 0 — вершина, 1 — край
        k = abs(np.sin(a * n / 2)); f = .055 + t * 1.62; r = 75 * np.sin(min(f, np.pi / 2)) - 3.5 * max(0, t - .93) / .07; y = 113 + 83 * np.cos(f) * (1 if f < np.pi / 2 else .75); q = (r * (1 + .062 * k * min(1, t * 3)) - off); return (q * np.cos(a), y - off * .6 + 3.4 * k * t ** 3, q * np.sin(a))
    N = n * g; A = np.arange(N) * 2 * np.pi / N
    for off, fl in ((0, False), (.9, True)): V = [pt(a, t, off) for t in np.linspace(0, 1, S + 1) for a in A]; F = [(i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j) for i in range(S) for j in range(N)]; m.add(V, F if not fl else [f[::-1] for f in F], CLO)
    V = [pt(a, 1, o) for o in (0, .9) for a in A]; m.add(V, [(N + j, N + (j + 1) % N, (j + 1) % N, j) for j in range(N)], WEB)
    for i in range(n):
        a = i * 2 * np.pi / n; m.tube([pt(a, t, -.15) for t in np.linspace(0, 1, 15)], .5, WEB, 5); p = np.array(pt(a, 1)); m.tube([p + (0, .4, 0), p * .5 + J * .5 + (0, 1.2 * 0, 0), J + (np.cos(a) * 1.1, 1.4, np.sin(a) * 1.1)], .27, COR, 5)
    m.torus((0, 113 + 83 * np.cos(.055), 0), 75 * np.sin(.055), .55, WEB, 20, 6); m.torus(J, 2, .6, HRD, 20, 8, ax=2); m.box(J - (1.6, 2.4, 1.6), J + (1.6, 0, 1.6), HRD, .4)
    for x in (-1, 1):
        for z in (-1, 1): ribbon(m, np.array([J - (0, 1.6, 0), J * (1, .5, 1) + np.array([x * 5.35, 33.2 - .0, z * 10]), (x * 10.7, 66.2, z * 20)]), 1.4, .28, WEB)
    return m
def png(f, img): Image.fromarray(img[..., :3]).quantize(256, Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG).save(f, optimize=True)      # 256 красок: на глаз то же, файл втрое меньше
def write(n, m, size, unit):
    P, img = build(m, size, unit); T, N, UV = P['main']; T = T / K; v = np.concatenate([np.round(T * 2048) / 2048, np.round(N * 128) / 128], 2).reshape(-1, 6).astype(np.float32); UV = np.round(UV * 16384) / 16384; w, inv = np.unique(v, axis=0, return_inverse=True); os.makedirs(OUT + 'airdrop', exist_ok=True); os.makedirs(OUT + 'textures/models', exist_ok=True)
    with open(OUT + f'airdrop/airdrop_{n}.bin', 'wb') as f: f.write(b'SAD3' + struct.pack('>ii', len(w), len(T)) + w.astype('>f4').tobytes() + inv.astype('>i4').tobytes() + UV.astype('>f4').tobytes())
    png(OUT + f'textures/models/airdrop_{n}.png', img); print(n, 'треугольников', len(T), 'размер', T.reshape(-1, 3).min(0).round(2), T.reshape(-1, 3).max(0).round(2), 'яркость', img[..., :3].mean().round(1)); cv2.imwrite(f'/tmp/ad_{n}.jpg', np.vstack([np.hstack([shot(P, img, e, 900, 760)[..., :3] for e in q]) for q in (((1, .5, 1.2), (-1, .35, 1.1)), ((-.8, .5, -1.2), (.25, -.25 if n == 'fall' else 1.3, .9)))]))
if __name__ == '__main__':
    for n, f, s, u in (('landed', landed, 2048, 44), ('fall', fall, 2048, 60)):
        if n in sys.argv or len(sys.argv) < 3: write(n, f(sys.argv[-1]), s, u)
