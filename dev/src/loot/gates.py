"""Шлюзы: python3 gates.py [ид] → assets/stalloot/gate/<ид>.bin + textures/gate/<ид>.png + превью /tmp/gate_<ид>.jpg.
Единицы — сантиметры; начало — низ проёма по центру, x вправо, y вверх, +z — к зрителю. Части двигает client/GateRenderer."""
import sys, struct, json; from kit import *; from items import R
OLV = mat((78, 84, 68), ec=(150, 152, 140), es=.45, rust=.2, metal=.18, mid=.13); OLD = mat((62, 67, 55), ec=(132, 134, 122), es=.4, rust=.24, metal=.16); GRM = mat((92, 95, 96), ec=(176, 176, 172), metal=.4, rust=.18); DRK = mat((44, 46, 48), ec=(112, 112, 110), metal=.3, rust=.14); STL = mat((146, 148, 150), ec=(214, 214, 210), metal=.5, rust=.12); CON = mat((112, 110, 104), ec=(150, 148, 140), mid=.2, big=.2, dirt=.4); RUB = mat((26, 26, 27), ec=(60, 60, 60)); YEL = mat((186, 140, 30), ec=(206, 186, 130), rust=.14, es=.4); RED = mat((140, 34, 26), ec=(190, 110, 90), rust=.14); GLS = mat((236, 150, 40), ao=0, dirt=.05, es=.1); BRS = mat((150, 116, 60), ec=(226, 196, 130), metal=.45)
HAZ = lambda ax, per=36: mat((192, 146, 26), ec=(200, 180, 130), rust=.12, stripe=(ax, per, (30, 30, 30), 0), es=.35)
def hazimg(w, h, n, seed=2, flip=False):                       # косые жёлто-чёрные полосы, потёртые
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); p = ((x * (-1 if flip else 1) + y) * n / max(w, h)) % 1; a = np.where((p < .5)[..., None], np.array([196, 150, 30.]), np.array([30, 30, 32.])); r = np.random.default_rng(seed); q = cv2.GaussianBlur(r.random((h, w)).astype(np.float32), (0, 0), 3); q = (q - q.min()) / np.ptp(q); al = np.where(q < .3, 90, 245); return Image.fromarray(np.dstack([a * (.85 + .25 * q[..., None]), al]).astype(np.uint8), 'RGBA')
def text(w, h, s, k=.72, c=(206, 200, 180), bg=(0, 0, 0, 0), b=None, wear=.16): return label(w, h, bg, [(s, .5, .5, k, c)] if isinstance(s, str) else s, b, wear)
def both(f): f(1); f(-1)
def rivets(m, pts, z, r=2.2, h=1.6, M_=STL):                    # мелочь — в часть «имя.d»: рисуется только вблизи
    q = m.part; m.use(q + '.d'); a = np.arange(6) * np.pi / 3; s = np.sign(z)
    for x, y in pts: V = [(x + k * np.cos(t), y + k * np.sin(t), z + o) for k, o in ((r, 0), (r * .62, s * h)) for t in a]; F = [(i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6) for i in range(6)] + [tuple(range(6, 12))]; m.add(V, F if s > 0 else [f[::-1] for f in F], M_)
    m.use(q)

def slide(W, H):
    """двустворчатый: створки с зубьями, диск замка на правой створке, засовы, шестерни над проёмом"""
    m = Mesh(); w = W * 50.; h = H * 100.; A = 55; nb = 5 if H >= 5 else 4; b = h / nb
    # ---- рама: стойки со щелью под створку, балка сверху, порог
    m.use('frame')
    for s in (1, -1):
        X = lambda x: s * x
        for z in (1, -1):
            m.box((X(w - 6), 0, z * 34), (X(w + 100), h + 100, z * A), OLV, 1.5); m.box((X(w - 8), 0, z * 33), (X(w + 14), h, z * (A + 7)), DRK, 1.5); m.decal(2, z, (X(w - 8), 0, z * (A + 7) - 1), (X(w + 14), h, z * (A + 7) + 1), hazimg(66, int(h * 1.4), H * 5, flip=s * z < 0))
            for y in np.arange(b / 2, h + 60, b): m.box((X(w + 18), y - 9, z * A), (X(w + 100), y + 9, z * (A + 5)), OLD, 1.2); rivets(m, [(X(w + 26), y), (X(w + 92), y)], z * (A + 5), 3, 2.4)
            m.tube([(X(w + 84), 0, z * (A + 9)), (X(w + 84), h * .62, z * (A + 9)), (X(w + 78), h * .66, z * (A + 9)), (X(w + 78), h + 20, z * (A + 9))], 4, GRM, 10); m.tube([(X(w + 70), 30, z * (A + 7)), (X(w + 70), h + 30, z * (A + 7))], 2.4, RUB, 8); [m.box((X(w + 64), y, z * A), (X(w + 92), y + 5, z * (A + 14)), DRK, .6) for y in (40, h * .35, h * .8)]
            m.cyl((X(w + 40), h * .2, z * (A + 8)), (X(w + 40), h * .52, z * (A + 8)), 8.5, GRM, 18, bev=1); m.cyl((X(w + 40), h * .52, z * (A + 8)), (X(w + 40), h * .74, z * (A + 8)), 4, STL, 12); [m.box((X(w + 28), y, z * A), (X(w + 52), y + 10, z * (A + 19)), DRK, 1) for y in (h * .2 - 6, h * .74 - 5)]
        m.box((X(w + 94), 0, -34), (X(w + 100), h + 100, 34), OLD, .5)
    for z in (1, -1):
        m.box((-w - 100, h, z * 34), (w + 100, h + 100, z * A), OLV, 1.5); m.box((-w - 14, h - 8, z * 33), (w + 14, h + 12, z * (A + 7)), DRK, 1.5); m.decal(2, z, (-w - 14, h - 8, z * (A + 7) - 1), (w + 14, h + 12, z * (A + 7) + 1), hazimg(int(w * 2.6), 60, W * 5)); m.box((-w - 100, h + 86, z * A), (w + 100, h + 100, z * (A + 6)), OLD, 1.2); rivets(m, [(x, h + 93) for x in np.linspace(-w - 80, w + 80, W * 2 + 3)], z * (A + 6), 3, 2.4)
        m.box((-95, h + 24, z * A), (95, h + 78, z * (A + 5)), DRK, 1.5); m.decal(2, z, (-90, h + 27, z * (A + 5) - 1), (90, h + 75, z * (A + 5) + 1), text(560, 150, [('ШЛЮЗ', .5, .4, .62, (214, 206, 180)), ('НЕ СТОЯТЬ В СТВОРЕ', .5, .82, .2, (196, 150, 40))], bg=(0, 0, 0, 0)))
        for x in (-w * .62, w * .62): m.cyl((x, h + 50, z * (A - 2)), (x, h + 50, z * (A + 3)), 34, DRK, 32, bev=1); m.torus((x, h + 50, z * (A + 11)), 36, 3, OLD, 32, 8, ax=2); m.box((x - 38, h + 47, z * (A + 10)), (x + 38, h + 53, z * (A + 14)), OLD, 1)
        for x in (-w - 20, w + 20): m.box((x - 13, h + 60, z * A), (x + 13, h + 66, z * (A + 26)), DRK, 1); m.cyl((x, h + 66, z * (A + 13)), (x, h + 71, z * (A + 13)), 11, DRK, 20, bev=1); [m.tube([(x + 10 * np.cos(q), h + 70, z * (A + 13) + 10 * np.sin(q)), (x + 10 * np.cos(q), h + 90, z * (A + 13) + 10 * np.sin(q)), (x, h + 96, z * (A + 13))], .7, STL, 6) for q in np.arange(4) * np.pi / 2 + .4]
    m.box((-w, h + 94, -34), (w, h + 100, 34), OLD, .5); m.box((-w - 6, -1, -A), (w + 6, 4, A), GRM, .8); m.box((-w, 3, -30), (w, 4.6, 30), DRK, .3); [m.box((x, 3.5, z * 34), (x + 12, 5.2, z * 50), DRK, .4) for x in np.arange(-w + 8, w - 12, 24) for z in (1, -1)]
    # ---- шестерни
    for i, x in enumerate((-w * .62, w * .62)):
        m.use('gear%d' % i)
        for z in (1, -1): m.cyl((x, h + 50, z * (A + 3)), (x, h + 50, z * (A + 9)), 25, STL, 28, bev=1); [m.box((-3.6, 23, z * (A + 3)), (3.6, 31, z * (A + 9)), STL, .8, seq(rot(2, q), mv(x, h + 50, 0))) for q in range(0, 360, 24)]; m.cyl((x, h + 50, z * (A + 9)), (x, h + 50, z * (A + 12)), 8, BRS, 14, bev=.6); [m.cyl((x + 16 * np.cos(q), h + 50 + 16 * np.sin(q), z * (A + 8)), (x + 16 * np.cos(q), h + 50 + 16 * np.sin(q), z * (A + 9.6)), 3.6, DRK, 10) for q in np.arange(5) * np.pi * .4]
    # ---- створки
    for name, s in (('right', 1), ('left', -1)):
        m.use(name); X = lambda x: s * x; Q = w + 24; m.box((X(30), 2, -22), (X(Q), h - 2, 22), OLD, .8); teeth = [(i * b, (i + 1) * b) for i in range(nb) if (i % 2 == 0) == (s > 0)]
        m.box((X(26), 2, -25), (X(34), h - 2, 25), DRK, .8)
        for y0, y1 in teeth: m.box((X(-24), max(y0, 2) + .6, -26), (X(36), min(y1, h - 2) - .6, 26), GRM, 2.2); m.box((X(-25.5), y0 + 8, -18), (X(-23), y1 - 8, 18), RUB, .5); both(lambda z: m.decal(2, z, (X(-24), y0 + 3, z * 26 - 1), (X(36), y1 - 3, z * 26 + 1), hazimg(180, int(b * 3), 6, flip=s * z < 0)))
        for z in (1, -1):
            for y0, y1 in ((2, 22), (h - 22, h - 2)): m.box((X(36), y0, z * 20), (X(Q), y1, z * 30), OLV, 1.8)
            for x0, x1 in ((40, 58), (w - 26, w - 8)): m.box((X(x0), 2, z * 20), (X(x1), h - 2, z * 30), OLV, 1.8)
            n = 3 if W >= 7 else 2; xs = np.linspace(58, w - 26, n + 1); ys = np.linspace(22, h - 22, nb if nb < 5 else 4)
            for y in ys[1:-1]: m.box((X(58), y - 8, z * 20), (X(w - 26), y + 8, z * 32), OLV, 1.8); rivets(m, [(X(x), y) for x in np.arange(74, w - 34, 34)], z * 32, 2.6, 2)
            for x in xs[1:-1]: m.box((X(x - 7), 22, z * 20), (X(x + 7), h - 22, z * 28), OLV, 1.4)
            for i in range(n):
                for j in range(len(ys) - 1):
                    x0, x1, y0, y1 = xs[i] + 13, xs[i + 1] - 13, ys[j] + 14, ys[j + 1] - 14; m.box((X(x0), y0, z * 20), (X(x1), y1, z * 24.5), OLV, 1.4)
                    if (i + j) % 2: [m.box((X(x0 + 6), y, z * 24), (X(x1 - 6), y + 3.4, z * 26.4), DRK, .5) for y in np.linspace(y0 + 8, y1 - 12, 6)]
                    else: rivets(m, [(X(x), y) for x in (x0 + 5, x1 - 5) for y in (y0 + 5, y1 - 5)], z * 24.5, 2, 1.4)
            rivets(m, [(X(x), y) for x in (49, w - 17) for y in np.arange(30, h - 20, 32)], z * 30, 2.8, 2.2); rivets(m, [(X(x), y) for y in (12, h - 12) for x in np.arange(74, w - 30, 40)], z * 30, 2.8, 2.2)
            m.decal(2, z, (min(X(xs[-2] + 14), X(xs[-1] - 14)), ys[1] + 16, z * 24.5 - 1), (max(X(xs[-2] + 14), X(xs[-1] - 14)), ys[2] - 16 if len(ys) > 2 else h - 40, z * 24.5 + 1), text(300, 300, [('1' if (s > 0) == (z > 0) else 'Ш', .5, .5, .9, (196, 190, 168))], wear=.22)) if (n - 1 + 1) % 2 == 0 else None
    # ---- диск замка и засовы — едут с правой створкой
    cy = h / 2
    m.use('disc')
    for z in (1, -1):
        m.cyl((0, cy, z * 25), (0, cy, z * 40), 58, GRM, 48, bev=3); m.torus((0, cy, z * 40), 50, 3.4, OLD, 48, 8, ax=2); m.cyl((0, cy, z * 40), (0, cy, z * 46), 30, OLD, 40, bev=2); m.cyl((0, cy, z * 46), (0, cy, z * 51), 13, STL, 24, bev=1.6)
        for q in range(0, 360, 60): m.box((-6, 26, z * 38), (6, 49, z * 45), DRK, 1.6, seq(rot(2, q), mv(0, cy, 0))); m.cyl((40 * np.cos(np.radians(q + 30)), cy + 40 * np.sin(np.radians(q + 30)), z * 39), (40 * np.cos(np.radians(q + 30)), cy + 40 * np.sin(np.radians(q + 30)), z * 43), 4, STL, 10, 3)
        m.box((-4, -27, z * 45), (4, 27, z * 49), YEL, 1.4, mv(0, cy, 0))
    m.use('bolts')
    for y in (h * .17, h * .83):
        for z in (1, -1): m.cyl((-46, y, z * 34), (70, y, z * 34), 7, STL, 18, bev=1.4); m.cyl((52, y, z * 34), (60, y, z * 34), 10, DRK, 18, bev=1)
    for name, s in (('right', 1), ('left', -1)):
        m.use(name)
        for y in (h * .17, h * .83):
            for z in (1, -1):
                for x in ((38, 78) if s > 0 else (30,)): m.box((s * x, y - 13, z * 24), (s * (x + 13), y + 13, z * 46), DRK, 2); rivets(m, [(s * (x + 6.5), y + q) for q in (-9, 9)], z * 46, 1.8, 1.2)
    lamps(m, [(x, h + 71, z * (A + 13)) for x in (-w - 20, w + 20) for z in (1, -1)]); return m
def lamps(m, at):
    m.use('lamp'); [m.lathe([(0, 0), (8, 0), (8, 14), (6.4, 18.5), (0, 20)], GLS, 20, mv(*p)) for p in at]

def vault(H=5):
    """круглая гермодверь: диск в квадратной раме, 12 засовов по кругу, штурвал, петля слева"""
    m = Mesh(); h = H * 100.; w = h / 2; cy = 238.; Rr = 236.; A = 55; m.use('frame'); n = 64; a = np.arange(n + 1) * 2 * np.pi / n
    ring = lambda r, z: [(r * np.cos(t), max(cy + r * np.sin(t), 0), z) for t in a[:-1]]
    def sq(t, z):
        c, s = np.cos(t), np.sin(t); k = min((w + 100) / max(abs(c), 1e-6), ((h + 100 - cy) if s > 0 else cy) / max(abs(s), 1e-6)); return (k * c, cy + k * s, z)
    for z in (1, -1):
        V = [sq(t, z * A) for t in a[:-1]] + ring(Rr + 16, z * A); m.add(V, [(i, (i + 1) % n, (i + 1) % n + n, i + n)[::z] for i in range(n)], OLV)
        for r0, r1, z0, z1, M_ in ((Rr + 34, Rr + 16, A + 9, A + 9, GRM), (Rr + 16, Rr - 4, A + 9, A - 4, DRK)): V = ring(r0, z * z0) + ring(r1, z * z1); m.add(V, [(i, (i + 1) % n, (i + 1) % n + n, i + n)[::z] for i in range(n)], M_)
        V = ring(Rr + 34, z * A) + ring(Rr + 34, z * (A + 9)); m.add(V, [(i, (i + 1) % n, (i + 1) % n + n, i + n)[::z] for i in range(n)], GRM)
        rivets(m, [((Rr + 25) * np.cos(t), cy + (Rr + 25) * np.sin(t)) for t in np.arange(24) * np.pi / 12 + .13 if cy + (Rr + 25) * np.sin(t) > 8], z * (A + 9), 4, 3)
        for x in (-w - 50, w + 50): m.box((x - 44, 0, z * A), (x + 44, 26, z * (A + 6)), OLD, 1.5); m.box((x - 44, h + 40, z * A), (x + 44, h + 96, z * (A + 6)), OLD, 1.5); rivets(m, [(x + q, y) for q in (-34, 34) for y in (13, h + 50, h + 86)], z * (A + 6), 3, 2.4); m.tube([(x + 30 * np.sign(x), 26, z * (A + 5)), (x + 30 * np.sign(x), h + 40, z * (A + 5))], 4.5, GRM, 10)
        m.box((-120, h + 46, z * A), (120, h + 92, z * (A + 5)), DRK, 1.5); m.decal(2, z, (-116, h + 48, z * (A + 5) - 1), (116, h + 90, z * (A + 5) + 1), text(700, 130, [('ГЕРМОДВЕРЬ', .5, .5, .6, (214, 206, 180))]))
        for x in (-w + 20, w - 20): m.box((x - 13, h + 60, z * A), (x + 13, h + 66, z * (A + 26)), DRK, 1); m.cyl((x, h + 66, z * (A + 13)), (x, h + 71, z * (A + 13)), 11, DRK, 20, bev=1)
    V = ring(Rr - 4, A - 4) + ring(Rr - 20, 6) + ring(Rr - 20, -6) + ring(Rr - 4, -A + 4); m.add(V, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(3) for i in range(n)], GRM); q = np.sqrt((Rr - 6) ** 2 - cy ** 2 * .82); m.box((-150, -1, -A - 9), (150, 5, A + 9), GRM, .8); [m.box((x, 4.4, z * 12), (x + 14, 6.4, z * 54), DRK, .4) for x in np.arange(-136, 130, 26) for z in (1, -1)]
    for X in (-w - 100, w + 100): m.box((X - np.sign(X) * 5, 0, -A), (X, h + 100, A), OLD, .5)
    m.box((-w - 100, h + 95, -A), (w + 100, h + 100, A), OLD, .5); [m.box((-Rr - 58, y - 34, A), (-Rr - 14, y + 34, A + 22), DRK, 3) for y in (cy - 120, cy + 120)]
    # дверь: ступенчатый диск, выпирает вперёд (+z), открывается к зрителю
    m.use('door'); C = lambda V: V @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]]).T + [0, cy, 0]          # ось y → z
    m.lathe([(0, -26), (Rr - 30, -26), (Rr - 24, -20), (Rr - 24, 8), (Rr - 10, 12), (Rr - 8, 52), (Rr - 16, 60), (0, 60)], OLV, 72, C); m.lathe([(Rr - 52, 60), (Rr - 52, 68), (Rr - 60, 72), (Rr - 84, 72), (Rr - 92, 66), (Rr - 92, 60)], OLD, 72, C); m.lathe([(0, 60), (84, 60), (84, 70), (76, 78), (0, 78)], GRM, 48, C)
    for q in range(0, 360, 30): m.box((-11, 84, 59), (11, Rr - 92, 69), OLD, 2, seq(rot(2, q), mv(0, cy, 0))); m.box((-15, Rr - 48, 59), (15, Rr - 14, 74), DRK, 2, seq(rot(2, q), mv(0, cy, 0))); m.box((-9, 60, -34), (9, Rr - 40, -25), OLD, 2, seq(rot(2, q + 15), mv(0, cy, 0)))
    rivets(m, [((Rr - 72) * np.cos(t), cy + (Rr - 72) * np.sin(t)) for t in np.arange(24) * np.pi / 12 + .13], 72, 4, 3); m.lathe([(0, -26.0), (60, -26), (60, -36), (0, -36)][::-1], GRM, 40, C)
    [m.box((-Rr - 40, y - 24, 62), (-60, y + 24, 80), OLV, 3) for y in (cy - 120, cy + 120)]; [m.cyl((-Rr - 36, y - 32, 70), (-Rr - 36, y + 32, 70), 15, STL, 20, bev=2) for y in (cy - 120, cy + 120)]; m.decal(2, 1, (-60, cy - 190, 59), (60, cy - 150, 61), text(420, 130, [('НЕ ВЛЕЗАЙ', .5, .5, .6, (196, 150, 40))]))
    m.use('bolts')
    for q in range(0, 360, 30): m.cyl((0, Rr - 60, 66), (0, Rr + 8, 66), 9, STL, 16, bev=2, T=seq(rot(2, q), mv(0, cy, 0)))
    m.use('disc'); m.torus((0, cy, 98), 58, 5, RED, 40, 10, ax=2); [m.cyl((0, cy, 98), (58 * np.cos(t), cy + 58 * np.sin(t), 98), 4, RED, 10) for t in np.arange(5) * np.pi * .4 + .3]; m.cyl((0, cy, 76), (0, cy, 104), 13, STL, 20, bev=2)
    lamps(m, [(x, h + 71, z * (A + 13)) for x in (-w + 20, w - 20) for z in (1, -1)]); return m
def panel():
    """пульт: корпус, лампа, гриб-кнопка, щель для ключа/карты; спиной к стене (z=0)"""
    m = Mesh(); m.use('main'); m.box((-14, -20, 0), (14, 20, 7), OLV, 1.4); m.box((-11.4, -17.4, 6.4), (11.4, 17.4, 8.2), DRK, .8); rivets(m, [(x, y) for x in (-12.6, 12.6) for y in (-18.6, 18.6)], 7, .8, .6); m.cyl((0, -1, 8), (0, -1, 9.6), 7.6, YEL, 28, bev=.4); m.cyl((0, -1, 9.4), (0, -1, 10.4), 5.6, RUB, 24); m.box((-9.6, -15.6, 8), (3, -11.2, 9.6), GRM, .5); m.box((-8.6, -13.8, 9.2), (2, -13, 9.8), RUB, .05); m.cyl((7.4, -13.4, 8), (7.4, -13.4, 9.8), 2.2, STL, 16, bev=.3); m.box((7, -14.8, 9.6), (7.8, -12, 9.95), RUB, .05); m.cyl((-6.5, 13, 8), (-6.5, 13, 9), 2.6, STL, 16); m.cyl((6.5, 13, 8), (6.5, 13, 9), 2.6, STL, 16); m.decal(2, 1, (-11, 7.2, 7.8), (11, 10.4, 8.6), text(360, 60, [('ЗАКРЫТО', .2, .5, .5, (190, 184, 164), 'c'), ('ОТКРЫТО', .8, .5, .5, (190, 184, 164), 'c')])); m.tube([(0, 20, 3.5), (0, 27, 3.5), (0, 34, 1.5)], 1.6, RUB, 8); m.box((-6, -26, 0), (6, -20, 4), DRK, .8)
    m.use('button'); m.lathe([(0, 0), (3.6, 0), (3.6, 2), (6, 2.6), (6.4, 4), (5.4, 5.6), (0, 6.2)], mat((168, 30, 22), ec=(210, 120, 100), es=.2), 28, lambda V: V @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]]).T + [0, -1, 10]); m.use('lamp0'); m.lathe([(0, 0), (2, 0), (1.7, 1.2), (0, 1.8)], mat((220, 60, 40), ao=0, dirt=0), 16, lambda V: V @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]]).T + [-6.5, 13, 9]); m.use('lamp1'); m.lathe([(0, 0), (2, 0), (1.7, 1.2), (0, 1.8)], mat((80, 220, 90), ao=0, dirt=0), 16, lambda V: V @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]]).T + [6.5, 13, 9]); return m
KINDS = {'big': (lambda: slide(7, 5), 2048, 40), 'small': (lambda: slide(5, 4), 2048, 36), 'vault': (lambda: vault(), 2048, 40), 'panel': (panel, 256, 24)}
if __name__ == '__main__':
    os.makedirs(R + 'gate', exist_ok=True); os.makedirs(R + 'textures/gate', exist_ok=True)
    for id in (sys.argv[1].split(',') if len(sys.argv) > 1 else KINDS):
        f, S, un = KINDS[id]; m = f(); P, img = build(m, S, un, hide=.004 if id != 'panel' else 0); cv2.imwrite(R + f'textures/gate/{id}.png', img[..., [2, 1, 0]])
        with open(R + f'gate/{id}.bin', 'wb') as o:
            o.write(struct.pack('>i', len(P)))
            for k, (T, N, UV) in P.items():
                A = np.concatenate([T / 100, UV, N], 2).astype(np.float32); G = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); G /= np.linalg.norm(G, axis=1)[:, None] + 1e-9; Q = []; i = 0
                while i < len(A):                          # соседние треугольники одной грани — в четырёхугольник
                    j = i + 1; ok = False
                    if j < len(A) and G[i] @ G[j] > .9995:
                        same = [(x, y) for x in range(3) for y in range(3) if np.abs(A[i, x] - A[j, y]).max() < 2e-4]
                        if len(same) == 2:
                            v0 = 3 - same[0][0] - same[1][0]; r = 3 - same[0][1] - same[1][1]; Q.append([A[i, v0], A[i, (v0 + 1) % 3], A[j, r], A[i, (v0 + 2) % 3]]); ok = True
                    if not ok: Q.append([A[i, 0], A[i, 1], A[i, 2], A[i, 2]])
                    i += 2 if ok else 1
                Q = np.array(Q, np.float32); o.write(struct.pack('>B', len(k)) + k.encode() + struct.pack('>i', len(Q))); o.write(Q.astype('>f4').tobytes()); tot = globals().setdefault('TOT', {}); tot[id] = tot.get(id, 0) + len(Q)
        q = [shot(P, img, e, 900, 700) for e in ((.25, .1, 1), (-.8, .35, 1))]; cv2.imwrite(f'/tmp/gate_{id}.jpg', np.hstack(q)); ic = shot(P, img, (.25, .12, 1), 512, 512); al = (np.abs(ic[..., :3].astype(int) - 255).sum(2) > 6).astype(np.uint8) * 255; ys, xs = np.nonzero(al); r = max(np.ptp(ys), np.ptp(xs)) // 2 + 4; cy, cx = (ys.min() + ys.max()) // 2, (xs.min() + xs.max()) // 2; ic = cv2.resize(np.dstack([ic[..., :3], al])[max(0, cy - r):cy + r, max(0, cx - r):cx + r], (64, 64), interpolation=cv2.INTER_AREA); os.makedirs(R + 'textures/item', exist_ok=True); cv2.imwrite(R + f'textures/item/gate_{id}.png', ic); print(id, 'четырёхугольников', TOT[id], {k: len(v[0]) for k, v in P.items()}, sum(len(v[0]) for v in P.values()))
    js = lambda f, o: (os.makedirs(os.path.dirname(R + f), exist_ok=True), json.dump(o, open(R + f, 'w'), ensure_ascii=False))
    for id in KINDS: js(f'models/item/gate_{id}.json', {'parent': 'item/generated', 'textures': {'layer0': f'stalloot:item/gate_{id}'}})
    js('models/block/gate.json', {'textures': {'particle': 'minecraft:block/iron_block'}})
    for b in ('gate', 'gate_panel'): js(f'blockstates/{b}.json', {'variants': {'': {'model': 'stalloot:block/gate'}}})
    # луч и ореол маячка (складываются со светом)
    y, x = np.mgrid[0:64, 0:64].astype(np.float32) / 63 * 2 - 1; g = np.clip(1 - np.hypot(x, y), 0, 1) ** 2.2; b = np.clip(1 - np.abs(x) / (.12 + .8 * (y + 1) / 2), 0, 1) ** 1.4 * np.clip(1 - (y + 1) / 2, 0, 1) ** 1.6 * .5
    r_ = np.random.default_rng(4); q = sum(cv2.resize(r_.random((k, k)).astype(np.float32), (64, 64), interpolation=cv2.INTER_CUBIC) / i for i, k in ((1, 5), (2, 9), (4, 17))); q = (q - q.min()) / np.ptp(q); d = np.clip(1 - np.hypot(x, y), 0, 1); cv2.imwrite(R + 'textures/gate/puff.png', np.dstack([np.full((64, 64, 3), 255, np.float32), np.clip(d ** 1.3 * (.35 + .9 * q) * 1.5, 0, 1) * 255]).astype(np.uint8))
    for n, a in (('glow', g), ('beam', b)): cv2.imwrite(R + f'textures/gate/{n}.png', np.dstack([a * 60, a * 160, a * 255, np.full_like(a, 255)]).astype(np.uint8))
