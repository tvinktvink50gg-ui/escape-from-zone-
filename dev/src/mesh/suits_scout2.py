"""«Военный разведчик» v2: тяжёлый маскхалат-накидка из слоёв мешковины («чешуя») поверх
бронекомплекта — противогаз с двумя линзами и фильтром, плитник с подсумками, наручи со шлангами,
наколенники с шарнирами, высокие ботинки. Кости и координаты — как в suits_lp."""
import numpy as np
from lp import Builder, Prim, arc, bez
from suits_lp import servo

PAL_SCOUT2 = dict(
    camo=['#4b4e3b', '#3c3f30', '#5a5a46', '#2f3228'],
    shag='#6b6a47', shag2='#5c5d3e', shag3='#4c4f35',          # мешковина: светлая / средняя / тёмная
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


def scout2():
    b = Builder(PAL_SCOUT2)
    PI = np.pi
    # ================= голова: противогаз — резиновая маска, наклонные окуляры в латунных обоймах,
    # клапанная коробка по центру, фильтр на правой щеке, клапан вдоха слева, оголовье
    b.box('head', (-3.9, 24.0, -3.9), (3.9, 31.8, 3.9), 1.5, 'fabric', soft=True)                    # подкапюшонник
    b.box('head', (-3.7, 24.3, -4.3), (3.7, 30.6, -3.3), 1.1, 'rubber', soft=True)                   # лицевая часть
    b.box('head', (-3.2, 24.7, -4.5), (3.2, 30.0, -4.0), 0.9, 'rubber', soft=True)                   # рельеф маски
    b.box('head', (-1.9, 23.7, -4.45), (1.9, 25.0, -3.4), 0.5, 'rubber', soft=True)                  # подбородок
    b.box('head', (-0.4, 27.0, -4.72), (0.4, 28.9, -4.35), 0.3, 'rubber', soft=True)                 # переносица
    for sx in (-1, 1):                                                                                 # окуляры
        cx, cy = sx * 1.75, 28.55
        rot = (0, sx * 10, sx * -9)
        b.box('head', (cx - 1.3, cy - 1.0, -4.95), (cx + 1.3, cy + 1.0, -4.3), 0.3, 'brass', rot=rot, pivot=(cx, cy, -4.6))
        b.box('head', (cx - 0.98, cy - 0.7, -5.0), (cx + 0.98, cy + 0.7, -4.85), 0.08, 'lens', rot=rot, pivot=(cx, cy, -4.6))
        b.box('head', (cx - 0.95, cy - 0.67, -5.04), (cx + 0.95, cy + 0.67, -4.98), 0.05, 'glass', emit='glass', rot=rot, pivot=(cx, cy, -4.6))
        for dx in (-1.05, 1.05):                                                                       # заклёпки обоймы
            b.box('head', (cx + dx - 0.12, cy - 0.12, -5.02), (cx + dx + 0.12, cy + 0.12, -4.9), 0.04, 'steel', rot=rot, pivot=(cx, cy, -4.6))
    # клапанная коробка: усечённая пирамида из двух ступеней
    b.box('head', (-1.0, 24.9, -5.0), (1.0, 26.9, -4.3), 0.35, 'metal2', rot=(12, 0, 0), pivot=(0, 25.9, -4.6))
    b.box('head', (-0.62, 25.25, -5.45), (0.62, 26.55, -4.9), 0.25, 'steel', rot=(12, 0, 0), pivot=(0, 25.9, -4.6))
    for yy in (25.5, 25.85, 26.2):
        b.box('head', (-0.45, yy, -5.52), (0.45, yy + 0.16, -5.4), 0.03, 'dark', rot=(12, 0, 0), pivot=(0, 25.9, -4.6))
    b.box('head', (-0.65, 23.6, -4.75), (0.65, 24.5, -4.0), 0.2, 'dark')                              # клапан под подбородком
    # фильтр на правой щеке (смотрит вперёд-вбок)
    b.cyl('head', (-2.3, 25.9, -4.25), (-2.8, 25.7, -4.85), 0.7, 'metal2', seg=12)                    # горловина с резьбой
    b.cyl('head', (-2.75, 25.72, -4.78), (-3.75, 25.3, -5.95), 1.15, 'filter', seg=16, bevel=0.15)   # коробка фильтра
    for t in (0.3, 0.65):
        p0 = np.array((-2.75, 25.72, -4.78)) + (np.array((-3.75, 25.3, -5.95)) - np.array((-2.75, 25.72, -4.78))) * t
        p1 = p0 + (np.array((-3.75, 25.3, -5.95)) - np.array((-2.75, 25.72, -4.78))) * 0.06
        b.cyl('head', p0, p1, 1.2, 'metal2', seg=16)                                                    # рёбра
    b.cyl('head', (-3.72, 25.31, -5.92), (-3.8, 25.28, -6.02), 0.48, 'dark', seg=10)                  # входное отверстие
    # клапан вдоха на левой щеке
    b.box('head', (1.7, 25.1, -4.85), (3.0, 26.5, -4.1), 0.3, 'dark', rot=(0, -25, 0), pivot=(2.35, 25.8, -4.45))
    b.box('head', (1.95, 25.35, -5.0), (2.75, 26.25, -4.8), 0.1, 'metal2', rot=(0, -25, 0), pivot=(2.35, 25.8, -4.45))
    # оголовье: ремни по вискам и щекам с пряжками
    for y0 in (29.4, 25.8):
        b.box('head', (-4.05, y0, -3.4), (-3.75, y0 + 0.5, 1.6), 0.08, 'rubber', mirror=True)
        b.box('head', (-4.1, y0 - 0.05, -2.6), (-3.85, y0 + 0.55, -2.0), 0.05, 'steel', mirror=True)
    # ================= маскхалат: капюшон по голове (плотнее), подложка без щелей, закрытая макушка
    band(b, 'head', (0, 0, 0.35), 4.3, 4.15, 33.1, 8.9, 0.15, -PI * 0.82, PI * 0.82, 'shag3', n=24, wav=0.0, seed=60)   # подложка
    band(b, 'head', (0, 0, 0.3), 0.05, 0.05, 34.15, 0.5, 3.0, -PI, PI, 'shag3', n=18, wav=0.0, seed=61)                # макушка
    band(b, 'head', (0, 0, 0.3), 1.6, 1.6, 34.1, 1.1, 1.3, -PI, PI, 'shag', n=18, wav=0.05, seed=1)
    shingles(b, 'head', (0, 0, 0.35), 3.0, 3.1, [33.6, 33.0], 1.2, 0.55, 0.7, -PI, PI, seed=2, n=24, wav=0.05)
    shingles(b, 'head', (0, 0, 0.35), 4.42, 4.27, [32.4, 31.4, 30.4, 29.4, 28.4, 27.4, 26.4, 25.4], 1.4, 0.07, 0.45,
             -PI * 0.81, PI * 0.81, seed=3, n=26, wav=0.12)
    for i, y in enumerate([31.4, 29.4, 27.4]):
        r = 4.42 + 0.07 * (2 + 2 * i) + 0.4
        fringe(b, 'head', (0, 0, 0.35), r, r * 0.966, y - 1.25, -PI * 0.8, PI * 0.8, 24, 0.8, seed=40 + i)
    fringe(b, 'head', (0, 0, 0.35), 5.4, 5.2, 24.3, -PI * 0.8, PI * 0.8, 36, 1.0, seed=8)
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
    band(b, 'body', (0, 0, 0.4), 6.3, 3.4, 25.3, 3.6, 0.6, -PI * 0.86, PI * 0.86, 'shag3', n=26, wav=0.0, seed=70)   # подложка плеч
    band(b, 'body', (0, 0, 1.3), 5.95, 2.2, 23.0, 15.6, 0.45, -PI * 0.42, PI * 0.42, 'shag3', n=22, wav=0.0, seed=71)  # подложка спины
    shingles(b, 'body', (0, 0, 0.4), 6.6, 3.6, [25.2, 24.3, 23.4], 1.5, 0.35, 1.3, -PI * 0.86, PI * 0.86, seed=11, n=28, wav=0.14)
    fringe(b, 'body', (0, 0, 0.4), 8.6, 5.0, 21.9, -PI * 0.86, PI * 0.86, 70, 1.4, seed=13)
    shingles(b, 'body', (0, 0, 1.3), 6.2, 2.4, [22.4, 21.2, 20.0, 18.8, 17.6, 16.4, 15.2, 14.0, 12.8, 11.6, 10.4, 9.2, 8.0],
             1.6, 0.05, 0.75, -PI * 0.42, PI * 0.42, seed=12, n=24, wav=0.16)
    for i, y in enumerate([20.0, 16.4, 12.8, 9.2]):
        fringe(b, 'body', (0, 0, 1.3), 6.6 + 0.1 * i * 3, 2.8 + 0.04 * i * 3, y - 1.5, -PI * 0.42, PI * 0.42, 22, 1.1, seed=50 + i)
    fringe(b, 'body', (0, 0, 1.3), 6.9, 3.1, 6.6, -PI * 0.42, PI * 0.42, 45, 1.8, seed=14)
    # ================= руки: наплечный слой маскхалата, рукав, наруч, перчатка
    for mx in (1, -1):
        bone = 'right_arm' if mx > 0 else 'left_arm'
        cx = -6.0 * mx
        a0, a1 = (-PI, 0.0) if mx > 0 else (0.0, PI)
        band(b, bone, (cx, 0, 0), 2.3, 2.3, 24.1, 4.8, 0.2, a0, a1, 'shag3', n=14, wav=0.0, seed=72 + mx)   # подложка
        shingles(b, bone, (cx, 0, 0), 2.45, 2.45, [23.8, 22.8, 21.8, 20.8, 19.8], 1.3, 0.06, 0.55, a0, a1, seed=20 + mx, n=14, wav=0.06)
        fringe(b, bone, (cx, 0, 0), 3.0, 3.0, 18.6, a0, a1, 18, 1.2, seed=26 + mx)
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
