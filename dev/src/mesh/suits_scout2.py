"""«Военный разведчик» v2: тяжёлый маскхалат-накидка из слоёв мешковины («чешуя») поверх
бронекомплекта — противогаз с двумя линзами и фильтром, плитник с подсумками, наручи со шлангами,
наколенники с шарнирами, высокие ботинки. Кости и координаты — как в suits_lp."""
import numpy as np
from lp import Builder, Prim, arc, bez
from suits_lp import servo

PAL_SCOUT2 = dict(
    camo=['#4b4e3b', '#3c3f30', '#5a5a46', '#2f3228'],
    shag='#6b6a47', shag2='#5c5d3e', shag3='#4c4f35', cloak='#626243', leaf='#4f5832', leaf2='#5d6238',          # мешковина: светлая / средняя / тёмная
    fabric='#3d4033', strap='#443d31', leather='#4f4134', dark='#222420', rubber='#2c2d29',
    metal='#46493f', metal2='#393c34', servo='#33352f', steel='#77766c', boot='#3f352b',
    hose='#56543f', brass='#6a5c34', filter='#55573a', glow='#c43a2c', glass='#2f3a37', lens='#262c2a', mask='#35362f', bolt='#6e6c64')


def band(b, bone, c, rx, rz, y, h, flare, a0, a1, mat, n=16, wav=0.0, seed=0, tilt=0.0):
    """Полоса ткани по дуге эллипса вокруг кости (y — верхний край, h — высота), нижний край
    отходит наружу на flare. Углы: 0 — спина (+z), ±pi — лицо (-z). Двусторонняя."""
    rng = np.random.default_rng(seed)
    p = Prim(bone, b._mat(mat, False), 0, 0.0)
    t = np.linspace(a0, a1, n + 1)
    cx, cy, cz = c
    top = np.stack([cx + rx * np.sin(t), np.full_like(t, y + b.yoff), cz + rz * np.cos(t)], 1)
    k = 1 + flare / max(rx, rz)
    dh = h * (1 + wav * (rng.random(n + 1) - 0.5) * 2)
    bot = np.stack([cx + rx * k * np.sin(t), y + b.yoff - dh + tilt * np.cos(t), cz + rz * k * np.cos(t)], 1)
    seglen = np.linalg.norm(np.diff(top, axis=0), axis=1)
    L = np.concatenate([[0], np.cumsum(seglen)])
    H = float(np.mean(np.linalg.norm(bot - top, axis=1)))
    isl = p.island(L[-1], H)
    for side in (1, -1):
        ids_t, ids_b = [], []
        for i in range(n + 1):
            tang = top[min(i + 1, n)] - top[max(i - 1, 0)]
            down = bot[i] - top[i]
            nr = np.cross(down, tang); nr = nr / (np.linalg.norm(nr) + 1e-9)
            if np.dot(nr, [np.sin(t[i]), 0, np.cos(t[i])]) < 0: nr = -nr
            off = 0.0 if side > 0 else -0.06          # изнанка чуть внутрь — без мерцания
            ids_t.append(p.vert(top[i] + nr * off, nr * side, (L[i], 0.0), isl))
            ids_b.append(p.vert(bot[i] + nr * off, nr * side, (L[i], H), isl))
        for i in range(n):
            q = (ids_t[i], ids_t[i + 1], ids_b[i + 1], ids_b[i])
            p.Q.append(q if side > 0 else q[::-1])
    b._mirror(p, 1, bone)


def _se(t, a, b, n=4.0):
    """Суперэллипс (скруглённый прямоугольник) — точка на контуре по углу t (0 — спина +z, ±pi — лицо)."""
    st, ct = np.sin(t), np.cos(t)
    return a * np.sign(st) * np.abs(st) ** (2 / n), b * np.sign(ct) * np.abs(ct) ** (2 / n)


def shell(b, bone, cx, cz, a, bb, prof, t0, t1, mat, nt=40, ridge=(0.22, 1.5), noise=0.16, seed=0, n=4.0,
          edge_wave=0.35, closed=False):
    import lp; nt = max(8, nt // (1, 2, 4)[lp.DETAIL])
    """Цельная ткань вокруг кости: контур — суперэллипс a×bb, профиль prof = [(y, масштаб, отступ), …] сверху вниз.
    Мягкие горизонтальные складки (ridge), неровности (noise), волнистый нижний край. Двусторонняя."""
    rng = np.random.default_rng(seed)
    from bake import VNoise
    nz = VNoise(seed + 101)
    prof = np.array(prof, float)
    # плотнее по профилю: интерполяция по длине
    seglen = np.hypot(np.diff(prof[:, 0]), np.diff(prof[:, 1] * max(a, bb)))
    L = np.concatenate([[0], np.cumsum(seglen)])
    nv = max(4, int(L[-1] / (0.5, 0.9, 1.6)[__import__("lp").DETAIL]) + 1)
    sl = np.linspace(0, L[-1], nv)
    ys = np.interp(sl, L, prof[:, 0]); sc = np.interp(sl, L, prof[:, 1]); off = np.interp(sl, L, prof[:, 2])
    ts = np.linspace(t0, t1, nt + 1)
    G = np.zeros((nv, nt + 1, 3))
    for j, t in enumerate(ts):
        ex, ez = _se(t, a, bb, n)
        d = np.array([ex, ez]); dl = np.linalg.norm(d); d = d / dl if dl > 1e-6 else np.array([np.sin(t), np.cos(t)])
        for i in range(nv):
            y = ys[i]
            r_add = off[i] + ridge[0] * (0.5 + 0.5 * np.sin(2 * np.pi * y / ridge[1] + 0.7 * np.sin(t * 3 + seed)))
            r_add += noise * (nz(np.array([[np.sin(t) * 2.2 + 5, y * 0.55, np.cos(t) * 2.2]]))[0] - 0.5) * 2
            if i == nv - 1:
                r_add += 0.15
                y = y - edge_wave * (0.5 + 0.5 * np.sin(t * 7 + seed)) * rng.uniform(0.6, 1.0)
            G[i, j] = (cx + ex * sc[i] + d[0] * r_add, y + b.yoff, cz + ez * sc[i] + d[1] * r_add)
    if closed: G[:, -1] = G[:, 0]
    p = Prim(bone, b._mat(mat, False), 0, 0.0)
    # нормали из сетки
    du = np.gradient(G, axis=1); dv = np.gradient(G, axis=0)
    N = np.cross(dv, du)
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
    cen = np.array([cx, 0, cz])
    radial = G - cen; radial[..., 1] = (G[..., 1] - (ys.max() - 1.5))[..., None][..., 0] * 0.3
    flip = np.sum(N * radial, axis=2) < 0
    N[flip] *= -1
    # развёртка: u — длина по контуру (средняя), v — по профилю
    uu = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2).mean(0))])
    vv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
    isl = p.island(uu[-1], vv[-1])
    for side in (1, -1):
        ids = np.zeros((nv, nt + 1), int)
        for i in range(nv):
            for j in range(nt + 1):
                ids[i, j] = p.vert(G[i, j] + N[i, j] * (0.0 if side > 0 else -0.05), N[i, j] * side, (uu[j], vv[i]), isl)
        for i in range(nv - 1):
            for j in range(nt):
                q = (ids[i, j], ids[i, j + 1], ids[i + 1, j + 1], ids[i + 1, j])
                p.Q.append(q if side > 0 else q[::-1])
    b._mirror(p, 1, bone)


def sband(b, bone, cx, cz, a, bb, y, h, off, flare, t0, t1, mat, nt=26, wav=0.12, seed=0, n=4.0):
    """Ряд «чешуи» по контуру суперэллипса (как у цельной накидки) — лежит поверх неё, без зазора."""
    rng = np.random.default_rng(seed)
    p = Prim(bone, b._mat(mat, False), 0, 0.0)
    ts = np.linspace(t0, t1, nt + 1)
    top, bot, nrm = [], [], []
    for t in ts:
        ex, ez = _se(t, a, bb, n)
        d = np.array([ex, ez]); d = d / max(np.linalg.norm(d), 1e-6)
        dh = h * (1 + wav * (rng.random() - 0.5) * 2)
        top.append((cx + ex + d[0] * off, y + b.yoff, cz + ez + d[1] * off))
        bot.append((cx + ex + d[0] * (off + flare), y + b.yoff - dh, cz + ez + d[1] * (off + flare)))
        nrm.append((d[0], flare / max(h, 0.1) * 0.3, d[1]))
    top, bot, nrm = np.array(top), np.array(bot), np.array(nrm)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    Lw = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(top, axis=0), axis=1))])
    H = float(np.mean(np.linalg.norm(bot - top, axis=1)))
    isl = p.island(Lw[-1], H)
    for side in (1, -1):
        it, ib = [], []
        for i in range(nt + 1):
            o = 0.0 if side > 0 else -0.05
            it.append(p.vert(top[i] + nrm[i] * o, nrm[i] * side, (Lw[i], 0.0), isl))
            ib.append(p.vert(bot[i] + nrm[i] * o, nrm[i] * side, (Lw[i], H), isl))
        for i in range(nt):
            q = (it[i], it[i + 1], ib[i + 1], ib[i])
            p.Q.append(q if side > 0 else q[::-1])
    b._mirror(p, 1, bone)


def leaves(b, bone, cx, cz, a, bb, y0, y1, off, t0, t1, count, seed, size=(0.5, 1.4), n=4.0,
           mats=('leaf', 'leaf2', 'shag', 'shag2')):
    """Листва и лоскуты мешковины, пришитые к накидке: висят по поверхности, чуть отходят наружу."""
    rng = np.random.default_rng(seed)
    for k in range(count):
        t = rng.uniform(t0, t1); y = rng.uniform(y1, y0)
        ex, ez = _se(t, a, bb, n)
        d = np.array([ex, ez]); d = d / max(np.linalg.norm(d), 1e-6)
        x = cx + ex + d[0] * off; z = cz + ez + d[1] * off
        w = rng.uniform(0.35, 0.75); L = rng.uniform(*size)
        ang = np.degrees(np.arctan2(d[0], d[1]))
        b.flap(bone, x, y, z, w, L, mats[int(rng.integers(0, len(mats)))], 'f',
               (rng.uniform(-22, -6), 180 - ang, rng.uniform(-25, 25)))


def closer(b, bone, cx, cz, ao, bo, offo, ai, bi, y, t0, t1, mat='cloak', nt=32, cz_in=None, n=4.0):
    """Перегородка-кольцо цвета маскхалата: от края накидки внутрь до поверхности костюма, чтобы снизу не было щелей."""
    czi = cz if cz_in is None else cz_in
    p = Prim(bone, b._mat(mat, False), 0, 0.0)
    ts = np.linspace(t0, t1, nt + 1)
    outer, inner = [], []
    for t in ts:
        ex, ez = _se(t, ao, bo, n); d = np.array([ex, ez]); d = d / max(np.linalg.norm(d), 1e-6)
        outer.append((cx + ex + d[0] * offo, y + b.yoff, cz + ez + d[1] * offo))
        ix, iz = _se(t, ai, bi, n)
        inner.append((cx + ix, y + b.yoff, czi + iz))
    outer, inner = np.array(outer), np.array(inner)
    Lw = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(outer, axis=0), axis=1))])
    W = float(np.mean(np.linalg.norm(outer - inner, axis=1)))
    isl = p.island(Lw[-1], max(W, 0.2))
    for side in (1, -1):
        nrm = np.array([0, -side, 0], float)
        io = [p.vert(outer[i] + nrm * 0.0, nrm, (Lw[i], 0.0), isl) for i in range(nt + 1)]
        ii = [p.vert(inner[i], nrm, (Lw[i], W), isl) for i in range(nt + 1)]
        for i in range(nt):
            q = (io[i], io[i + 1], ii[i + 1], ii[i])
            p.Q.append(q if side < 0 else q[::-1])
    b._mirror(p, 1, bone)


def wall(b, bone, pts_out, pts_in, mat='cloak'):
    """Вертикальная перегородка между краем накидки и телом (списки точек сверху вниз)."""
    p = Prim(bone, b._mat(mat, False), 0, 0.0)
    po, pi = np.array(pts_out, float), np.array(pts_in, float)
    po[:, 1] += b.yoff; pi[:, 1] += b.yoff
    H = float(np.sum(np.linalg.norm(np.diff(po, axis=0), axis=1)))
    W = float(np.mean(np.linalg.norm(po - pi, axis=1)))
    isl = p.island(max(W, 0.2), max(H, 0.2))
    vs = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(po, axis=0), axis=1))])
    e1 = po[-1] - po[0]; e2 = pi[0] - po[0]
    nrm = np.cross(e1, e2); nrm = nrm / max(np.linalg.norm(nrm), 1e-6)
    for side in (1, -1):
        a = [p.vert(po[i], nrm * side, (0.0, vs[i]), isl) for i in range(len(po))]
        c = [p.vert(pi[i], nrm * side, (W, vs[i]), isl) for i in range(len(pi))]
        for i in range(len(po) - 1):
            q = (a[i], c[i], c[i + 1], a[i + 1])
            p.Q.append(q if side > 0 else q[::-1])
    b._mirror(p, 1, bone)


def shingles(b, bone, c, rx0, rz0, ys, h, grow, flare, a0, a1, seed, mats=('shag', 'shag2'), n=16, wav=0.1):
    """Ряды перекрывающихся полос сверху вниз — «чешуя» маскхалата."""
    rng = np.random.default_rng(seed)
    for i, y in enumerate(ys):
        rx, rz = rx0 + grow * i, rz0 + grow * i * (rz0 / rx0)
        mat = mats[i % len(mats)]
        band(b, bone, c, rx, rz, y, h, flare, a0, a1, mat, n=n, wav=wav, seed=seed * 31 + i)


def fringe(b, bone, c, rx, rz, y, a0, a1, count, length, seed, mats=('shag', 'shag2', 'shag3')):
    """Бахрома: узкие полоски мешковины по нижнему краю ряда, чуть отходят наружу."""
    rng = np.random.default_rng(seed)
    cx, cy, cz = c
    for k in range(count):
        t = rng.uniform(a0, a1)
        x = cx + rx * np.sin(t); z = cz + rz * np.cos(t)
        L = length * rng.uniform(0.55, 1.25); w = rng.uniform(0.22, 0.42)
        ang = np.degrees(t)
        # полоска в плоскости касательной: поворот вокруг Y на угол дуги, наклон наружу
        b.flap(bone, x, y + rng.uniform(-0.2, 0.2), z, w, L, mats[int(rng.integers(0, len(mats)))], 'f',
               (rng.uniform(-14, -4), 180 - ang, rng.uniform(-10, 10)))


def scout2(cape=False):
    """cape=False — спинной плащ рисует мод stalneck (живая ткань), в модели только плечевая накидка."""
    b = Builder(PAL_SCOUT2)
    PI = np.pi
    # ================= голова: противогаз — резиновая маска (утоплена в капюшон), наклонные окуляры в латунных
    # обоймах, клапанная коробка по центру, фильтр на правой щеке, клапан вдоха слева, оголовье
    Z = 0.5                                                                                             # насколько маска утоплена
    b.box('head', (-3.9, 24.0, -3.9), (3.9, 31.8, 3.9), 1.5, 'cloak', soft=True)                       # подкапюшонник (цвет маскхалата)
    b.box('head', (-3.7, 24.3, -4.3 + Z), (3.7, 30.6, -3.3), 1.1, 'rubber', soft=True)                 # лицевая часть
    b.box('head', (-3.2, 24.7, -4.5 + Z), (3.2, 30.0, -3.6), 0.9, 'rubber', soft=True)                 # рельеф маски
    b.box('head', (-1.9, 23.7, -4.45 + Z), (1.9, 25.0, -3.4), 0.5, 'rubber', soft=True)                # подбородок
    b.box('head', (-0.4, 27.0, -4.72 + Z), (0.4, 28.9, -4.35 + Z), 0.3, 'rubber', soft=True)           # переносица
    for sx in (-1, 1):                                                                                 # окуляры
        cx, cy = sx * 1.75, 28.55
        rot = (0, sx * 10, sx * -9); pv = (cx, cy, -4.6 + Z)
        b.box('head', (cx - 1.3, cy - 1.0, -4.95 + Z), (cx + 1.3, cy + 1.0, -4.3 + Z), 0.3, 'brass', rot=rot, pivot=pv)
        b.box('head', (cx - 0.98, cy - 0.7, -5.0 + Z), (cx + 0.98, cy + 0.7, -4.85 + Z), 0.08, 'lens', rot=rot, pivot=pv)
        b.box('head', (cx - 0.95, cy - 0.67, -5.04 + Z), (cx + 0.95, cy + 0.67, -4.98 + Z), 0.05, 'glass', emit='glass', rot=rot, pivot=pv)
        for dx in (-1.05, 1.05):                                                                       # заклёпки обоймы
            b.box('head', (cx + dx - 0.12, cy - 0.12, -5.02 + Z), (cx + dx + 0.12, cy + 0.12, -4.9 + Z), 0.04, 'steel', rot=rot, pivot=pv)
    # клапанная коробка: усечённая пирамида из двух ступеней
    pv = (0, 25.9, -4.6 + Z)
    b.box('head', (-1.0, 24.9, -5.0 + Z), (1.0, 26.9, -4.3 + Z), 0.35, 'metal2', rot=(12, 0, 0), pivot=pv)
    b.box('head', (-0.62, 25.25, -5.35 + Z), (0.62, 26.55, -4.9 + Z), 0.25, 'steel', rot=(12, 0, 0), pivot=pv)
    for yy in (25.5, 25.85, 26.2):
        b.box('head', (-0.45, yy, -5.42 + Z), (0.45, yy + 0.16, -5.3 + Z), 0.03, 'dark', rot=(12, 0, 0), pivot=pv)
    b.box('head', (-0.65, 23.6, -4.75 + Z), (0.65, 24.5, -4.0 + Z), 0.2, 'dark')                       # клапан под подбородком
    # фильтр на правой щеке (смотрит вперёд-вбок, короткий)
    f0, f1 = np.array((-2.7, 25.72, -4.25 + Z)), np.array((-3.35, 25.42, -4.95 + Z))
    b.cyl('head', (-2.3, 25.9, -4.0 + Z), (-2.75, 25.7, -4.35 + Z), 0.7, 'metal2', seg=12)              # горловина с резьбой
    b.cyl('head', f0, f1, 1.0, 'filter', seg=16, bevel=0.15)                                           # коробка фильтра
    for t in (0.3, 0.65):
        b.cyl('head', f0 + (f1 - f0) * t, f0 + (f1 - f0) * (t + 0.07), 1.05, 'metal2', seg=16)        # рёбра
    b.cyl('head', f1 - (f1 - f0) * 0.03, f1 + (f1 - f0) * 0.08, 0.42, 'dark', seg=10)                # входное отверстие
    # клапан вдоха на левой щеке
    pv = (2.35, 25.8, -4.45 + Z)
    b.box('head', (1.7, 25.1, -4.85 + Z), (3.0, 26.5, -4.1 + Z), 0.3, 'dark', rot=(0, -25, 0), pivot=pv)
    b.box('head', (1.95, 25.35, -5.0 + Z), (2.75, 26.25, -4.8 + Z), 0.1, 'metal2', rot=(0, -25, 0), pivot=pv)
    # оголовье: ремни по вискам и щекам с пряжками
    for y0 in (29.4, 25.8):
        b.box('head', (-4.05, y0, -3.4), (-3.75, y0 + 0.5, 1.6), 0.08, 'rubber', mirror=True)
        b.box('head', (-4.1, y0 - 0.05, -2.6), (-3.85, y0 + 0.55, -2.0), 0.05, 'steel', mirror=True)
    # ================= маскхалат: цельный капюшон с мягкими складками, открыт только овал лица
    N_H = 3.0                                                                                            # круглее, чем у тела
    shell(b, 'head', 0, 0.2, 4.35, 4.3, [(34.3, 0.02, 0.0), (34.2, 0.4, 0.1), (33.85, 0.7, 0.2), (33.2, 0.9, 0.28),
                                          (32.3, 1.0, 0.32), (30.6, 1.0, 0.35)],
          -np.pi, np.pi, 'cloak', nt=48, ridge=(0.26, 1.45), seed=1, closed=True, edge_wave=0.0, n=N_H)
    shell(b, 'head', 0, 0.2, 4.35, 4.3, [(31.2, 1.0, 0.35), (28.0, 1.0, 0.38), (25.9, 0.99, 0.4), (24.6, 0.98, 0.42)],
          -np.pi * 0.80, np.pi * 0.80, 'cloak', nt=44, ridge=(0.28, 1.45), seed=2, edge_wave=0.2, n=N_H)
    closer(b, 'head', 0, 0.2, 4.35 * 0.98, 4.3 * 0.98, 0.85, 3.95, 3.95, 24.75, -np.pi * 0.8, np.pi * 0.8, cz_in=0.0, n=N_H)
    # «чешуя» прошлого маскхалата поверх цельного капюшона
    for i, y in enumerate([34.0, 33.4]):
        sband(b, 'head', 0, 0.2, 4.35 * (0.55 + 0.25 * i), 4.3 * (0.55 + 0.25 * i), y, 0.9, 0.25, 0.35, -np.pi, np.pi, 'shag', nt=30, seed=80 + i, n=N_H)
    for i, y in enumerate([32.6, 31.6, 30.6, 29.6, 28.6, 27.6, 26.6]):
        full = y > 31.0
        sband(b, 'head', 0, 0.2, 4.35, 4.3, y, 1.3, 0.45 + 0.01 * i, 0.28, -np.pi if full else -np.pi * 0.78,
              np.pi if full else np.pi * 0.78, ('shag', 'shag2')[i % 2], nt=36, seed=90 + i, n=N_H)
    leaves(b, 'head', 0, 0.2, 4.35, 4.3, 32.2, 25.4, 0.8, -np.pi * 0.77, np.pi * 0.77, 60, seed=95, n=N_H)
    for sx in (-1, 1):                                                                                   # валик-кромка вокруг лица
        t = sx * np.pi * 0.80
        ex, ez = _se(t, 4.35, 4.3, N_H)
        b.tube('head', [(ex * 1.0 + sx * 0.05, yy, 0.2 + ez - 0.05) for yy in np.linspace(24.4, 31.0, 8)], 0.42, 'cloak', seg=7)
    b.tube('head', [(x, 31.0 + 0.25 * np.cos(x / 3.6 * np.pi / 2), -4.2 + 0.0 * x) for x in np.linspace(-3.0, 3.0, 9)], 0.42, 'cloak', seg=7)
    # ================= корпус
    b.box('body', (-4.2, 12.0, -2.3), (4.2, 24.0, 2.3), 1.2, 'camo', soft=True)                       # куртка
    # плитник
    b.box('body', (-4.4, 14.4, -3.25), (4.4, 22.4, -2.1), 0.7, 'fabric', soft=True)
    b.box('body', (-4.4, 14.4, 2.1), (4.4, 22.4, 3.25), 0.7, 'fabric', soft=True)
    b.box('body', (-4.65, 12.8, -2.85), (4.65, 16.2, 2.85), 0.6, 'fabric', soft=True)                 # камербанд
    b.box('body', (-4.0, 22.0, -2.85), (-2.4, 24.2, 2.85), 0.3, 'strap', mirror=True)                 # плечевые лямки
    for i, x0 in enumerate((-4.0, -2.0, 0.0, 2.0)):                                                     # подсумки под магазины
        b.box('body', (x0 + 0.12, 15.0, -4.2), (x0 + 1.88, 19.0, -3.15), 0.35, 'leather' if i % 3 else 'strap', soft=True)
        b.box('body', (x0 + 0.08, 18.5, -4.32), (x0 + 1.92, 19.4, -3.1), 0.2, 'strap')
        b.box('body', (x0 + 0.75, 17.7, -4.38), (x0 + 1.25, 18.6, -4.22), 0.05, 'steel')
    b.box('body', (-3.6, 19.7, -3.85), (3.6, 21.5, -3.1), 0.3, 'strap')                                # админ-панель
    b.box('body', (-3.0, 20.1, -3.95), (-1.2, 21.1, -3.8), 0.1, 'metal2')
    b.box('body', (2.6, 20.4, -3.95), (3.0, 20.8, -3.82), 0.05, 'glow', emit=True)                      # индикатор
    b.box('body', (-4.85, 14.0, -1.6), (-4.4, 17.0, 1.6), 0.2, 'strap', mirror=True)                   # боковые подсумки
    b.box('body', (-4.6, 11.4, -2.8), (4.6, 12.8, 2.8), 0.4, 'leather')                                # ремень
    b.box('body', (-0.8, 11.6, -2.98), (0.8, 12.6, -2.75), 0.1, 'steel')
    b.box('body', (1.6, 10.1, -3.25), (3.9, 12.6, -2.2), 0.4, 'strap', soft=True)                      # сухарка
    b.box('body', (-3.9, 10.3, -3.1), (-2.2, 12.4, -2.2), 0.3, 'leather', soft=True)
    # ================= маскхалат: накидка — плечи, грудь сверху, спина до колен
    shell(b, 'body', 0, 0.2, 4.55, 2.75, [(25.0, 0.55, 0.15), (24.75, 0.85, 0.25), (24.3, 1.0, 0.3), (23.2, 1.0, 0.38), (21.4, 1.02, 0.45)],
          -np.pi, np.pi, 'cloak', nt=48, ridge=(0.18, 1.5), seed=11, closed=True, edge_wave=0.45)
    closer(b, 'body', 0, 0.2, 4.55 * 1.02, 2.75 * 1.02, 0.85, 4.25, 2.35, 21.5, -np.pi, np.pi, nt=48, cz_in=0.0)
    if cape:
        shell(b, 'body', 0, 0.4, 4.6, 2.8, [(23.0, 1.0, 0.42), (16.0, 1.02, 0.5), (11.0, 1.06, 0.6), (7.6, 1.12, 0.75)],
              -np.pi * 0.36, np.pi * 0.36, 'cloak', nt=22, ridge=(0.22, 1.6), seed=12, edge_wave=0.5)
        for sx in (-1, 1):                                                                                   # боковые стенки спинной накидки
            t = sx * np.pi * 0.36
            ys = np.linspace(23.0, 11.6, 9)
            outs, ins = [], []
            for y in ys:
                k = (23.0 - y) / (23.0 - 7.6); sc = 1.0 + 0.12 * k; off = 0.42 + 0.33 * k
                ex, ez = _se(t, 4.6 * sc, 2.8 * sc); d = np.array([ex, ez]); d /= np.linalg.norm(d)
                outs.append((ex + d[0] * (off + 0.3), y, 0.4 + ez + d[1] * (off + 0.3)))
                ins.append((ex * 0.85, y, 2.3))
            wall(b, 'body', outs, ins)
        closer(b, 'body', 0, 0.4, 4.6 * 1.03, 2.8 * 1.03, 0.85, 4.15, 2.0, 12.2, -np.pi * 0.36, np.pi * 0.36, nt=20, cz_in=0.4)
    for i, y in enumerate([24.7, 23.7, 22.7]):
        sband(b, 'body', 0, 0.2, 4.55, 2.75, y, 1.3, 0.45 + 0.05 * i, 0.4, -np.pi, np.pi, ('shag', 'shag2')[i % 2], nt=40, seed=110 + i)
    if cape:
        for i, y in enumerate([21.6, 20.3, 19.0, 17.7, 16.4, 15.1, 13.8, 12.5, 11.2, 9.9, 8.6]):
            sband(b, 'body', 0, 0.4, 4.6, 2.8, y, 1.55, 0.55 + 0.02 * i, 0.35, -np.pi * 0.35, np.pi * 0.35, ('shag', 'shag2', 'shag3')[i % 3], nt=20, seed=120 + i)
    leaves(b, 'body', 0, 0.2, 4.55, 2.75, 24.6, 21.6, 1.0, -np.pi, np.pi, 60, seed=130)
    if cape:
        leaves(b, 'body', 0, 0.4, 4.6, 2.8, 21.5, 8.5, 1.0, -np.pi * 0.34, np.pi * 0.34, 90, seed=131, size=(0.7, 1.8))
    # ================= руки: наплечный слой маскхалата, рукав, наруч, перчатка
    from suits_mil import shoulder
    shoulder(b, 'cloak', 2.4)
    for mx in (1, -1):
        bone = 'right_arm' if mx > 0 else 'left_arm'
        cx = -6.0 * mx
        shell(b, bone, cx, 0, 2.05, 2.05, [(24.45, 0.3, 0.1), (24.25, 0.75, 0.2), (23.8, 1.0, 0.26), (21.5, 1.0, 0.32), (19.6, 1.04, 0.4)],
              -np.pi, np.pi, 'cloak', nt=28, ridge=(0.16, 1.4), seed=20 + mx, closed=True, edge_wave=0.35)
        closer(b, bone, cx, 0, 2.05 * 1.04, 2.05 * 1.04, 0.85, 2.0, 2.0, 19.75, -np.pi, np.pi, nt=28)
        for i, y in enumerate([24.1, 23.0, 21.9, 20.8]):
            sband(b, bone, cx, 0, 2.05, 2.05, y, 1.25, 0.36 + 0.03 * i, 0.3, -np.pi, np.pi, ('shag', 'shag2')[i % 2], nt=24, seed=140 + i + 10 * mx)
        leaves(b, bone, cx, 0, 2.05, 2.05, 24.0, 19.8, 0.75, -np.pi, np.pi, 26, seed=150 + mx, size=(0.5, 1.2))
    b.box('right_arm', (-8.0, 13.6, -2.0), (-4.0, 24.0, 2.0), 1.0, 'camo', mirror=True, soft=True)
    b.box('right_arm', (-8.4, 12.6, -2.3), (-3.6, 16.0, 2.3), 0.55, 'metal2', mirror=True, soft=True)   # наруч
    b.box('right_arm', (-8.5, 13.4, -1.0), (-8.3, 15.2, 1.0), 0.08, 'steel', mirror=True)
    b.box('right_arm', (-8.0, 10.9, -2.05), (-4.0, 13.0, 2.05), 0.8, 'rubber', mirror=True, soft=True)  # перчатка
    b.box('right_arm', (-8.12, 12.5, -2.15), (-3.88, 13.15, 2.15), 0.25, 'strap', mirror=True)
    b.cyl('right_arm', (-8.0, 17.4, 0.0), (-8.35, 17.4, 0.0), 0.7, 'metal2', seg=12, mirror=True)       # шарнир локтя (вровень)
    b.cyl('right_arm', (-8.3, 17.4, 0.0), (-8.42, 17.4, 0.0), 0.32, 'steel', seg=8, mirror=True)
    b.tube('right_arm', bez((-8.3, 18.6, 1.7), (-8.55, 17.6, 2.05), (-8.55, 16.2, 2.05), (-8.3, 15.4, 1.8)), 0.16, 'hose', seg=6, mirror=True)
    # ================= ноги
    b.box('right_leg', (-4.1, 3.4, -2.15), (0.1, 12.2, 2.15), 1.0, 'camo', mirror=True, soft=True)
    b.box('right_leg', (-4.55, 7.6, -1.6), (-3.9, 10.6, 1.6), 0.3, 'strap', mirror=True, soft=True)   # набедренный подсумок
    b.box('right_leg', (-4.25, 8.6, -2.35), (0.25, 9.1, 2.35), 0.12, 'leather', mirror=True)           # стяжка
    b.box('right_leg', (-3.85, 5.0, -2.95), (-0.15, 7.7, -1.9), 0.6, 'metal', mirror=True, soft=True)  # наколенник
    b.box('right_leg', (-3.4, 5.6, -3.05), (-0.6, 7.1, -2.85), 0.15, 'metal2', mirror=True)
    b.cyl('right_leg', (-4.05, 6.4, 0.0), (-4.35, 6.4, 0.0), 0.75, 'metal2', seg=12, mirror=True)      # шарнир колена (вровень)
    b.cyl('right_leg', (-4.3, 6.4, 0.0), (-4.42, 6.4, 0.0), 0.32, 'steel', seg=8, mirror=True)
    b.box('right_leg', (-4.35, 2.8, -0.45), (-4.05, 5.7, 0.45), 0.1, 'metal2', mirror=True)           # шина
    b.box('right_leg', (-4.35, 7.1, -0.45), (-4.05, 10.4, 0.45), 0.1, 'metal2', mirror=True)
    b.tube('right_leg', bez((-4.25, 10.0, 1.3), (-4.45, 8.6, 1.9), (-4.45, 5.0, 1.9), (-4.25, 3.8, 1.4)), 0.14, 'hose', seg=6, mirror=True)
    b.box('right_leg', (-4.35, 0.0, -3.1), (0.35, 4.3, 2.45), 0.9, 'boot', mirror=True, soft=True)      # ботинок
    b.box('right_leg', (-4.45, 0.0, -3.2), (0.45, 0.65, 2.55), 0.22, 'rubber', mirror=True)            # подошва
    for y in (1.4, 2.6, 3.7):
        b.box('right_leg', (-4.42, y, -3.18), (0.42, y + 0.42, 2.52), 0.1, 'leather', mirror=True)     # ремешки
        b.box('right_leg', (-2.8, y, -3.26), (-2.2, y + 0.42, -3.14), 0.04, 'steel', mirror=True)
    return b
