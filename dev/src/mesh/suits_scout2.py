"""«Военный разведчик» v2: тяжёлый маскхалат-накидка из слоёв мешковины («чешуя») поверх
бронекомплекта — противогаз с двумя линзами и фильтром, плитник с подсумками, наручи со шлангами,
наколенники с шарнирами, высокие ботинки. Кости и координаты — как в suits_lp."""
import numpy as np
from lp import Builder, Prim, arc, bez
from suits_lp import servo

PAL_SCOUT2 = dict(
    camo=['#4a4f37', '#3a3f2c', '#5d5c40', '#2c3024'],
    shag='#74723f', shag2='#63632f', shag3='#52552c',          # слои мешковины (светлый / средний / тёмный)
    fabric='#3c4031', strap='#4a3e2e', leather='#5a4634', dark='#232520', rubber='#1c1d1a',
    metal='#4c5044', metal2='#3d4137', servo='#34372f', steel='#7d7b70', boot='#4b3b2c',
    hose='#6e6a45', glow='#d2392a', glass='#3c4a46', lens='#2a3532', mask='#2b2d27', bolt='#6e6c64')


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


def scout2():
    b = Builder(PAL_SCOUT2)
    PI = np.pi
    # ================= голова: противогаз под капюшоном
    b.box('head', (-3.9, 24.0, -3.9), (3.9, 31.8, 3.9), 1.5, 'fabric', soft=True)                    # подшлемник
    b.box('head', (-3.7, 24.4, -4.7), (3.7, 30.6, -3.3), 1.3, 'mask', soft=True)                     # лицевая часть
    b.box('head', (-2.4, 23.9, -4.6), (2.4, 25.4, -3.0), 0.6, 'mask', soft=True)                     # подбородок
    for x in (-1.75, 1.75):                                                                            # линзы
        b.cyl('head', (x, 28.5, -4.5), (x, 28.5, -5.25), 1.35, 'metal2', seg=12, bevel=0.15)
        b.cyl('head', (x, 28.5, -5.2), (x, 28.5, -5.35), 1.05, 'lens', seg=12)
        b.cyl('head', (x, 28.5, -5.3), (x, 28.5, -5.4), 0.95, 'glass', seg=12, emit='glass')
    b.cyl('head', (0, 26.2, -4.5), (0, 26.2, -5.6), 1.05, 'mask', seg=12, bevel=0.2)                 # клапан
    b.cyl('head', (0, 26.2, -5.5), (0, 26.2, -6.9), 1.3, 'metal', seg=12, bevel=0.25)                # фильтр
    b.cyl('head', (0, 26.2, -6.85), (0, 26.2, -7.05), 0.85, 'steel', seg=10)
    for x in (-3.3, 3.3):                                                                              # щёчные клапаны
        b.cyl('head', (x, 26.6, -3.8), (x * 1.18, 26.6, -4.4), 0.7, 'metal2', seg=8)
    b.box('head', (-4.15, 27.2, -1.0), (4.15, 28.0, 1.0), 0.2, 'strap')                               # ремни маски
    b.box('head', (-3.2, 30.6, -4.0), (3.2, 31.3, -3.4), 0.25, 'strap')                               # налобник
    # капюшон: макушка и «чешуя» вокруг лица (лицо открыто)
    band(b, 'head', (0, 0, 0.3), 2.2, 2.2, 34.4, 1.5, 1.6, -PI, PI, 'shag', n=14, seed=1)
    shingles(b, 'head', (0, 0, 0.4), 3.6, 3.8, [33.8, 33.0, 32.1], 1.6, 0.55, 1.1, -PI, PI, seed=2, n=20, wav=0.06)
    shingles(b, 'head', (0, 0, 0.6), 4.9, 4.7, [31.6, 30.4, 29.2, 28.0, 26.8, 25.6], 1.7, 0.16, 0.75,
             -PI * 0.80, PI * 0.80, seed=3, n=18)
    for s in (-1, 1):                                                                                  # края капюшона у лица
        band(b, 'head', (0, 0, 0.6), 5.0, 4.8, 31.8, 7.6, 0.6, s * PI * 0.80, s * PI * 0.86, 'shag3', n=2, wav=0.1, seed=7 + s)
    # ================= корпус
    b.box('body', (-4.2, 12.0, -2.3), (4.2, 24.0, 2.3), 1.2, 'camo', soft=True)                       # куртка
    b.box('body', (-3.6, 22.4, -2.9), (3.6, 24.6, 2.9), 0.8, 'shag3', soft=True)                       # горловина
    # плитник
    b.box('body', (-4.4, 14.4, -3.3), (4.4, 22.6, -2.1), 0.7, 'fabric', soft=True)
    b.box('body', (-4.4, 14.4, 2.1), (4.4, 22.6, 3.3), 0.7, 'fabric', soft=True)
    b.box('body', (-4.7, 12.8, -2.9), (4.7, 16.2, 2.9), 0.6, 'fabric', soft=True)                      # камербанд
    b.box('body', (-4.0, 22.2, -2.9), (-2.4, 24.4, 2.9), 0.3, 'strap', mirror=True)                   # плечевые лямки
    for i, x0 in enumerate((-4.0, -2.0, 0.0, 2.0)):                                                     # подсумки под магазины
        b.box('body', (x0 + 0.1, 15.0, -4.4), (x0 + 1.9, 19.2, -3.2), 0.35, 'leather' if i % 3 else 'strap', soft=True)
        b.box('body', (x0 + 0.05, 18.6, -4.55), (x0 + 1.95, 19.6, -3.1), 0.2, 'strap')
        b.box('body', (x0 + 0.75, 17.6, -4.6), (x0 + 1.25, 18.7, -4.45), 0.05, 'steel')
    b.box('body', (-3.6, 19.8, -4.0), (3.6, 21.6, -3.1), 0.3, 'strap')                                  # админ-панель
    b.box('body', (-3.0, 20.2, -4.12), (-1.2, 21.2, -3.95), 0.1, 'metal2')
    b.box('body', (2.6, 20.5, -4.15), (3.1, 21.0, -3.95), 0.05, 'glow', emit=True)                      # индикатор
    b.box('body', (-4.95, 14.0, -1.6), (-4.4, 17.0, 1.6), 0.2, 'strap', mirror=True)                   # боковые подсумки
    b.box('body', (-4.6, 11.4, -2.8), (4.6, 12.8, 2.8), 0.4, 'leather')                                # ремень
    b.box('body', (-0.8, 11.6, -3.0), (0.8, 12.6, -2.75), 0.1, 'steel')
    b.box('body', (1.6, 10.0, -3.4), (3.9, 12.6, -2.1), 0.4, 'strap', soft=True)                       # сухарка
    b.box('body', (-3.9, 10.2, -3.2), (-2.2, 12.4, -2.1), 0.3, 'leather', soft=True)
    b.tube('body', bez((-2.8, 24.4, -2.9), (-3.4, 22.0, -4.6), (-1.0, 19.6, -4.8), (0.4, 18.6, -4.6)), 0.22, 'hose', seg=6)
    # накидка: «чешуя» по плечам и спине до бёдер
    shingles(b, 'body', (0, 0, 0.3), 5.0, 3.4, [24.6, 23.4], 1.7, 0.6, 1.2, -PI * 0.62, PI * 0.62, seed=11, n=16)
    shingles(b, 'body', (0, 0, 1.2), 5.6, 2.5, [22.0, 20.4, 18.8, 17.2, 15.6, 14.0, 12.4, 10.8], 1.9, 0.07, 0.7,
             -PI * 0.36, PI * 0.36, seed=12, n=16, wav=0.12)
    # ================= руки: наплечные «чешуйки», рукав, наруч с гидрошлангом, перчатка
    for mx in (1, -1):
        bone = 'right_arm' if mx > 0 else 'left_arm'
        cx = -6.0 * mx
        shingles(b, bone, (cx, 0, 0), 2.5, 2.5, [24.9, 23.8, 22.7], 1.5, 0.08, 0.6,
                 -PI if mx > 0 else 0.0, 0.0 if mx > 0 else PI, seed=20 + mx, n=10)
        band(b, bone, (cx, 0, 0), 2.4, 2.4, 25.0, 1.0, 0.7, -PI, PI, 'shag2', n=12, wav=0.05, seed=24 + mx)
    b.box('right_arm', (-8.0, 13.6, -2.0), (-4.0, 24.0, 2.0), 1.0, 'camo', mirror=True, soft=True)
    b.box('right_arm', (-8.5, 15.6, -2.4), (-5.4, 19.0, 2.4), 0.6, 'metal', mirror=True, soft=True)   # наплечный щиток
    b.box('right_arm', (-8.45, 12.6, -2.35), (-3.55, 16.0, 2.35), 0.55, 'metal2', mirror=True, soft=True)  # наруч
    b.box('right_arm', (-8.6, 13.4, -1.1), (-8.3, 15.4, 1.1), 0.1, 'steel', mirror=True)
    b.box('right_arm', (-8.0, 10.9, -2.05), (-4.0, 13.0, 2.05), 0.8, 'rubber', mirror=True, soft=True)  # перчатка
    b.box('right_arm', (-8.15, 12.5, -2.2), (-3.85, 13.2, 2.2), 0.25, 'strap', mirror=True)
    b.tube('right_arm', bez((-8.3, 19.2, 1.6), (-9.6, 17.6, 2.6), (-9.4, 15.2, 2.4), (-8.4, 14.4, 1.6)), 0.25, 'hose', seg=6, mirror=True)
    servo(b, 'right_arm', (-8.2, 17.8, 0.0), -1, r=0.85, depth=0.5)
    b.box('right_arm', (-8.6, 15.9, -0.6), (-8.35, 16.3, -0.2), 0.05, 'glow', emit=True)
    # ================= ноги: штаны, набедренники, наколенники с шарниром, шина, ботинки
    b.box('right_leg', (-4.1, 3.4, -2.15), (0.1, 12.2, 2.15), 1.0, 'camo', mirror=True, soft=True)
    b.box('right_leg', (-4.7, 7.6, -1.7), (-3.8, 10.8, 1.7), 0.35, 'strap', mirror=True, soft=True)   # карман/подсумок
    b.box('right_leg', (-4.4, 8.6, -2.5), (0.3, 9.2, 2.5), 0.15, 'leather', mirror=True)               # стяжка
    b.box('right_leg', (-3.9, 5.0, -3.1), (-0.1, 7.8, -1.7), 0.7, 'metal', mirror=True, soft=True)    # наколенник
    b.box('right_leg', (-3.4, 5.6, -3.25), (-0.6, 7.2, -3.0), 0.2, 'metal2', mirror=True)
    servo(b, 'right_leg', (-4.1, 6.4, 0.0), -1, r=0.9, depth=0.45)                                    # шарнир
    b.box('right_leg', (-4.55, 2.6, -0.5), (-4.1, 6.0, 0.5), 0.15, 'metal2', mirror=True)             # шина
    b.box('right_leg', (-4.55, 7.0, -0.5), (-4.1, 10.6, 0.5), 0.15, 'metal2', mirror=True)
    b.tube('right_leg', bez((-4.6, 10.2, 1.0), (-5.6, 8.4, 2.0), (-5.4, 5.0, 2.0), (-4.6, 3.6, 1.2)), 0.22, 'hose', seg=6, mirror=True)
    b.box('right_leg', (-4.4, 0.0, -3.2), (0.4, 4.4, 2.5), 1.0, 'boot', mirror=True, soft=True)         # ботинок
    b.box('right_leg', (-4.5, 0.0, -3.3), (0.5, 0.7, 2.6), 0.25, 'rubber', mirror=True)                # подошва
    for y in (1.4, 2.6, 3.8):
        b.box('right_leg', (-4.48, y, -3.28), (0.48, y + 0.45, 2.58), 0.12, 'leather', mirror=True)     # ремешки
        b.box('right_leg', (-2.8, y, -3.38), (-2.2, y + 0.45, -3.24), 0.05, 'steel', mirror=True)
    return b
