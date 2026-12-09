"""Базовый персонаж (вместо Стива у игроков без костюма): сталкер-«гражданский» — капюшон, открытое лицо,
кожаная куртка на молнии со свитером под горло, джинсы, обмотки и ботинки.
python3 bb_base.py <папка> -> base.bbmodel, base.glb, base.png"""
import sys, os, math
import numpy as np
import bbsuit as B
from bbsuit import hexc, fbm, vnoise, hash3
import bb_army as A
import face_real

PAL = dict(A.PAL)
PAL.update(skin='#b88a6b', skin_d='#94684f', skin_dd='#6a4636', skin_l='#cc9f80', brow='#2c231b', lip='#86523f',
           stubble='#77604f', hair='#2d251d',
           jacket='#3b3b33', jacket_l='#5a594d', jacket_d='#23231e', lining='#1c1c18',
           knit='#2c2d29', denim='#3a404b', denim_l='#5a616d', denim_d='#272b33', thread='#8a7652',
           wrap='#6a6450', leather='#2e2925', leather_d='#1c1916')


# ---------------------------------------------------------------- материалы
def skin(ctx):
    col = ctx.fill('skin') * (0.96 + 0.06 * fbm(ctx.P, 1.3, 51))[..., None]
    return A.grain(ctx, col, 0.025, 52)


def jacket(ctx):
    """Потёртая кожа: плавные пятна, редкие заломы, светлые потёртости на выступах."""
    P = ctx.P
    col = ctx.fill('jacket') * (0.9 + 0.18 * fbm(P, 0.45, 81))[..., None]
    cr = vnoise(P * [0.8, 3.0, 0.8], 1.1, 82)
    col = np.where((cr > 0.8)[..., None], col * 0.72, col)
    col = np.where(((cr > 0.74) & (cr <= 0.8))[..., None], col * 1.1, col)
    wear = fbm(P, 1.0, 83)
    col = col * (1 - np.clip((wear - 0.62) * 2.5, 0, 0.35))[..., None] + ctx.c('jacket_l') * np.clip((wear - 0.62) * 2.5, 0, 0.35)[..., None]
    return A.grain(ctx, col, 0.02, 84)


def knit2(ctx):
    col = ctx.fill('knit')
    rib = (ctx.xs % 2 == 0) if ctx.vertical else (ctx.ys % 2 == 0)
    return A.grain(ctx, col * np.where(rib, 1.1, 0.9)[..., None], 0.05, 85)


def rib(ctx):
    """Резинка манжет/низа — вертикальный рубчик."""
    col = ctx.fill('jacket_d') * 1.15
    return A.grain(ctx, col * np.where(ctx.xs % 2 == 0, 1.15, 0.85)[..., None], 0.04, 86)


def denim(ctx):
    P = ctx.P
    col = ctx.fill('denim')
    col = col * np.where((ctx.xs + ctx.ys) % 3 == 0, 0.9, 1.03)[..., None]
    fade = fbm(P * [1, 0.6, 1], 0.5, 91)
    front = ctx.n[2] < -0.5
    lite = (fade > 0.55) | (front & (np.abs(P[..., 1] - 7.0) < 1.6) & (fade > 0.4))
    col = np.where(lite[..., None], col * 0.65 + ctx.c('denim_l') * 0.35, col)
    whisk = front & (P[..., 1] > 9.8) & (P[..., 1] < 11.2) & (np.abs(((P[..., 1] * 4) % 2) - 1) < 0.3) & (hash3(P, 92) > 0.3)
    col = np.where(whisk[..., None], col * 1.15, col)
    col = np.where((hash3(P, 93) > 0.97)[..., None], ctx.c('denim_l'), col)
    return A.grain(ctx, col, 0.04, 94)


def wrap(ctx):
    """Обмотки: полосы ткани по диагонали."""
    P = ctx.P
    col = ctx.fill('wrap') * (0.88 + 0.2 * fbm(P, 1.0, 95))[..., None]
    band = ((P[..., 1] * 4 + P[..., 0] * 1.2 + P[..., 2] * 0.8) % 5) < 1
    col = np.where(band[..., None], col * 0.72, col)
    return A.grain(ctx, col, 0.05, 96)


PAINT = dict(A.PAINT, skin=skin, jacket=jacket, knit2=knit2, rib=rib, denim=denim, wrap=wrap)


# ---------------------------------------------------------------- детали
def face(ctx, col):
    """Реалистичное лицо (рельеф и свет), тень от капюшона."""
    if ctx.n[2] > -0.45: return col
    X, Y = ctx.P[..., 0], ctx.P[..., 1]
    ax = np.abs(X)
    sh = np.clip((Y - 30.4) / 1.3, 0, 1) * 0.6 + np.clip((ax - 2.9) / 0.9, 0, 1) * 0.4
    out = face_real.paint_face(ctx.P, ctx.n, PAL, np.clip(sh, 0, 0.75))
    m = (ctx.n[2] < -0.8)
    return out if m else col * 0.5 + out * 0.5


def face_old(ctx, col):
    """Лицо в проёме капюшона: брови, глаза, нос, рот, щетина, тень от капюшона."""
    if ctx.n[2] > -0.45: return col
    X, Y = ctx.P[..., 0], ctx.P[..., 1]
    ax = np.abs(X)
    sk, d, dd, l = hexc(PAL['skin']), hexc(PAL['skin_d']), hexc(PAL['skin_dd']), hexc(PAL['skin_l'])
    c = col
    def put(m, v):
        nonlocal c
        c = np.where(m[..., None], v, c)
    st = (Y < 27.5) & (hash3(ctx.P, 71) > 0.45) & ~((Y > 26.2) & (Y < 26.85) & (ax < 1.3))
    put(st, c * 0.86 + hexc(PAL['stubble']) * 0.14)
    lowb = (ax < 1.2) * 0.1
    put((Y > 29.55 - lowb) & (Y < 29.85 - lowb) & (ax > 0.5) & (ax < 2.75), hexc(PAL['brow']))
    put((Y > 29.22) & (Y < 29.55) & (ax > 0.7) & (ax < 2.55), d)
    put((Y > 28.45) & (Y < 28.75) & (ax > 0.8) & (ax < 2.45), d * 1.05)
    eye = (Y > 28.74) & (Y < 29.24) & (ax > 0.85) & (ax < 2.35)
    put(eye, hexc(PAL['sclera']) * 0.92)
    iris = eye & (np.abs(ax - 1.6) < 0.26)
    put(iris, hexc(PAL['iris']))
    put(iris & (ax < 1.6) & (Y < 29.0), hexc(PAL['pupil']))
    put(eye & ((np.abs(ax - 0.92) < 0.1) | (np.abs(ax - 2.28) < 0.1)), d)
    put((ax < 0.26) & (Y > 27.75) & (Y < 28.9), l)
    put((X < -0.24) & (X > -0.76) & (Y > 27.5) & (Y < 28.6), d)
    put((Y > 27.48) & (Y < 27.76) & (ax < 0.76), d)
    put((Y > 27.48) & (Y < 27.76) & (np.abs(ax - 0.38) < 0.14), dd)
    put((Y > 27.0) & (Y < 28.2) & (ax > 2.3) & (ax < 3.2), c * 0.9)
    put((Y > 26.5) & (Y < 26.76) & (ax < 1.26), hexc(PAL['lip']) * 0.75)
    put((Y > 26.5) & (Y < 26.76) & (ax > 1.0) & (ax < 1.26), dd)
    put((Y > 26.24) & (Y < 26.5) & (ax < 0.76), sk * 0.93 + hexc(PAL['lip']) * 0.07)
    put((Y > 25.7) & (Y < 25.95) & (ax < 0.5), d)
    sh = np.clip((Y - 30.2) / 1.2, 0, 1) * 0.55 + np.clip((ax - 2.6) / 1.0, 0, 1) * 0.45
    return c * (1 - np.clip(sh, 0, 0.75))[..., None]


def hood_edge(ctx, col):
    """Светлый кант по краю проёма капюшона и шов по макушке."""
    P = ctx.P
    th = np.arctan2(P[..., 2] - 0.35, P[..., 0])
    d = np.abs(np.arctan2(np.sin(th + math.pi / 2), np.cos(th + math.pi / 2)))
    near = ((d < 0.82) & (d > 0.58) & (P[..., 1] > 24.3) & (P[..., 1] < 31.8)) | \
           ((d < 0.82) & (np.abs(P[..., 1] - 31.75) < 0.3))
    col = np.where(near[..., None], col * 1.25, col)
    seam = (np.abs(P[..., 0]) < 0.13) & (P[..., 1] > 30.5)
    return np.where(seam[..., None], col * 0.7, col)


def hood_folds(ctx, col):
    """Складки ткани на боках и затылке капюшона, шов по макушке."""
    P = ctx.P
    f = np.sin(P[..., 1] * 1.6 + np.abs(P[..., 0]) * 0.9 + vnoise(P, 0.7, 7) * 3.0)
    c = col * (0.86 + 0.2 * (f > 0.55) - 0.1 * (f < -0.7))[..., None]
    seam = (np.abs(P[..., 0]) < 0.13) & (P[..., 1] > 31.0)
    return np.where(seam[..., None], c * 0.7, c)


def cap_light(ctx, col):
    """Толщина края капюшона — светлее, как подвёрнутый кант."""
    if getattr(ctx.f, 'cap', False): return col * 1.25
    if getattr(ctx.f, 'inner', False): return col * 0.6
    return col


def rim_shade(ctx, col):
    """Валик края: светлее снаружи, тёмная изнанка к лицу."""
    c = col * 1.12
    if ctx.n[2] > 0.5: c = col * 0.45
    if abs(ctx.n[0]) > 0.5 and np.mean(np.abs(ctx.P[..., 0])) < 4.0: c = col * 0.5
    if ctx.n[1] < -0.5: c = col * 0.5
    return c


def zipper(ctx, col):
    if ctx.n[2] > -0.5: return col
    X = ctx.P[..., 0]
    c = np.where((np.abs(X) < 0.38)[..., None], col * 0.75, col)
    teeth = (np.abs(X) < 0.13) & (ctx.ys % 2 == 0)
    c = np.where(teeth[..., None], hexc(PAL['metal']) * 0.9, c)
    return np.where((np.abs(np.abs(X) - 0.5) < 0.12)[..., None], c * 0.8, c)


def yoke(ctx, col):
    Y = ctx.P[..., 1]
    c = np.where((np.abs(Y - 21.6) < 0.13)[..., None], col * 0.72, col)
    return np.where(((np.abs(Y - 21.42) < 0.1) & (ctx.xs % 2 == 0))[..., None], c * 1.25, c)


def gathers(ctx, col):
    f = np.sin(ctx.P[..., 0] * 7 + ctx.P[..., 2] * 7)
    return col * (0.8 + 0.3 * (f > 0.2))[..., None]


def creases(ctx, col):
    Y = ctx.P[..., 1]
    m = (Y > 16.0) & (Y < 19.0) & (np.sin(Y * 6 + ctx.P[..., 2]) > 0.75)
    return np.where(m[..., None], col * 0.68, col)


def jeans_seam(ctx, col):
    P = ctx.P
    if abs(ctx.n[0]) > 0.5:
        col = np.where((np.abs(P[..., 2] - 0.1) < 0.14)[..., None], col * 0.7, col)
        col = np.where(((np.abs(P[..., 2] - 0.35) < 0.1) & (ctx.ys % 2 == 0))[..., None], hexc(PAL['thread']), col)
    if ctx.n[2] > 0.5:
        x = np.abs(P[..., 0]); y = P[..., 1]
        pk = (np.abs(x - 2.1) < 1.25) & (y > 8.6) & (y < 11.3)
        bd = pk & ((np.abs(np.abs(x - 2.1) - 1.12) < 0.13) | (np.abs(y - 8.72) < 0.13))
        col = np.where(pk[..., None], col * 0.93, col)
        col = np.where((bd & (ctx.ys % 2 == 0))[..., None], hexc(PAL['thread']), col)
    return col


def fingers(ctx, col):
    X, Y = ctx.P[..., 0], ctx.P[..., 1]
    c = col
    if ctx.f.name in ('north', 'down'):
        ax = np.abs(X)
        gap = (np.abs(((ax - 4.0) % 1.0) - 0.5) > 0.38) & (Y < 12.9)
        c = np.where(gap[..., None], c * 0.75, c)
    if ctx.f.name == 'north':
        c = np.where(((Y > 12.9) & (Y < 13.15))[..., None], c * 0.86, c)
    return c


def front_cut(half):
    return lambda th, y: abs(math.atan2(math.sin(th - 1.5 * math.pi), math.cos(th - 1.5 * math.pi))) < half


# ---------------------------------------------------------------- модель
def build():
    s = B.Suit('base', PAL)
    C = s.cube
    # ---- голова: скруглённая, в капюшоне
    def jaw(i, th, y, a):
        front = math.sin(th) < 0                                         # спереди плоскость лица не уходит назад
        if y < 23.65: return y, a, a                                    # донышко
        if not front and y < 25.6: return y, a, a * (0.78 + 0.22 * (y - 23.6) / 2.0)   # затылок внизу уже — под капюшоном
        if front and y < 24.2:                                           # под подбородком — к шее
            t = min(1.0, (24.2 - y) / 0.5)
            return y, a, 3.95 * (1 - t) + max(a, 2.3) * t
        return y, a, (3.95 if front and y < 27.0 else a)
    ys = [23.6, 23.7, 23.82, 23.95, 24.15, 24.45, 24.75] + list(np.arange(25.0, 31.51, 0.25)) + [32.1, 32.45, 32.55]
    prof = [(23.6, 0.0), (23.7, 2.6), (23.82, 2.75), (23.95, 2.75), (24.15, 2.9), (24.45, 3.15), (24.9, 3.42), (25.5, 3.7), (26.3, 3.87), (27.0, 3.95), (29.0, 3.95), (30.4, 3.9),
            (31.4, 3.6), (32.1, 2.8), (32.45, 1.5), (32.55, 0.0)]
    rows = [(float(y), float(np.interp(y, [p[0] for p in prof], [p[1] for p in prof]))) for y in ys]
    s.lathe('head', 'head', 'skin', rows, center=(0, 0.0), n=4.5, seg=96, deco=[face], px=12, shape=jaw,
            disp=lambda p: face_real.relief(p, 1.0))
    def hood_cut(th, y, half=0.56, top=31.75, rd=0.3, rr=2.0):
        """Проём лица: прямоугольник со скруглёнными верхними углами."""
        d = abs(math.atan2(math.sin(th - 1.5 * math.pi), math.cos(th - 1.5 * math.pi)))
        if d >= half or y >= top: return False
        if d > half - rd and y > top - rr:
            return ((d - (half - rd)) / rd) ** 2 + ((y - (top - rr)) / rr) ** 2 < 1
        return True
    # капюшон: в плане скруглённый квадрат, плоская макушка, снизу ложится на плечи и спину
    prof = [(23.9, 4.15), (24.6, 4.32), (25.5, 4.5), (26.5, 4.66), (27.5, 4.77), (28.3, 4.8), (30.0, 4.78), (31.4, 4.7), (32.5, 4.45)]
    ys = list(np.arange(23.9, 32.51, 0.35))                               # частые ряды у проёма — ровный край
    hood_rows = [(float(y), float(np.interp(y, [p[0] for p in prof], [p[1] for p in prof]))) for y in ys] + \
                [(33.2, 3.95), (33.6, 3.0), (33.82, 1.6), (33.88, 0.0)]
    def tuck(i, th, y, a):
        back = max(0.0, math.sin(th))                                   # низ капюшона сзади уходит к шее
        k = max(0.0, 0.45 * (1 - (y - 23.9) / 1.4)) * back
        # спереди нижние углы капюшона подворачиваются под подбородок, к шее
        front = max(0.0, -math.sin(th))
        t = min(1.0, max(0.0, (25.9 - y) / 2.0)) ** 1.3 * front
        return y, a * (1 - 0.3 * t), a * (1 - k) * (1 - 0.32 * t)
    s.lathe('head', 'hood', 'jacket', hood_rows, center=(0, 0.4), n=5.5, seg=64, cut=hood_cut, shape=tuck,
            deco=[hood_folds, cap_light], tags=('noao',), thick=0.6, inner_mat='knit2')
    def neck_sh(i, th, y, a): return y, a, a * 0.8
    s.lathe('head', 'neck', 'knit2', [(22.4, 2.75), (23.4, 2.8), (24.4, 2.95)], center=(0, 0.15), n=2.6, seg=28, shape=neck_sh)
    # ---- куртка
    C('body', 'jacket', (-4.3, 11.0, -2.3), (4.3, 24, 2.3), 'jacket', deco=[zipper, yoke])
    def cowl_sh(i, th, y, a): return y, a, a * (0.7 if math.sin(th) < 0 else 0.5)   # сзади не горбится
    s.lathe('body', 'cowl', 'jacket', [(21.9, 4.35), (22.8, 4.7), (23.7, 4.72), (24.6, 4.6)], center=(0, 0.35), n=5.5, seg=48,
            shape=cowl_sh, cut=front_cut(0.6), deco=[hood_folds, cap_light], tags=('noao',), thick=0.5, inner_mat='knit2')
    C('body', 'waist', (-4.45, 16.3, -2.45), (4.45, 17.4, 2.45), 'jacket', deco=[gathers])
    C('body', 'hem', (-4.45, 10.6, -2.45), (4.45, 11.6, 2.45), 'rib')
    for nm, y0, y1 in (('chest', 18.6, 21.0), ('low', 12.2, 15.6)):
        C('body', f'{nm}_pk', (-3.8, y0, -2.55), (-0.8, y1, -2.25), 'jacket', mirror=True, deco=[A.stitch(1, 1.25, ('north',))])
        C('body', f'{nm}_fl', (-3.95, y1 - 1.0, -2.75), (-0.65, y1 + 0.15, -2.25), 'jacket', mirror=True,
          deco=[A.stitch(1, 1.3, ('north',)), A.stud(fy=0.55)])
    C('body', 'epaulet', (-4.0, 24.0, -0.75), (-1.6, 24.4, 0.75), 'jacket', mirror=True, deco=[A.stud(('up',))])
    # ---- руки
    C('right_arm', 'sleeve', (-8.3, 13.6, -2.3), (-3.7, 24.3, 2.3), 'jacket', mirror=True, deco=[creases])
    s.cyl('right_arm', 'shoulder', -8.05, -3.6, (0, 22.0, 0.0), 2.45, 'jacket', sides=12, mirror=True)
    C('right_arm', 'cuff', (-8.4, 12.9, -2.4), (-3.6, 14.0, 2.4), 'rib', mirror=True)
    C('right_arm', 'hand', (-8.0, 12.0, -2.0), (-4.0, 13.4, 2.0), 'skin', mirror=True, deco=[fingers], r=0.3)
    # ---- ноги: джинсы, обмотки, ботинки
    C('right_leg', 'jeans', (-4.25, 2.6, -2.25), (-0.02, 12.0, 2.25), 'denim', mirror=True, deco=[jeans_seam])
    C('right_leg', 'wrap', (-4.4, 2.1, -2.4), (0.12, 3.9, 2.4), 'wrap', mirror=True)
    C('right_leg', 'shaft', (-4.25, 0.5, -2.25), (0.0, 2.4, 2.25), 'leather', mirror=True, deco=[A.laces])
    C('right_leg', 'toe', (-4.0, 0.5, -3.25), (0.0, 1.75, -2.2), 'leather', mirror=True, deco=[A.toecap])
    C('right_leg', 'sole', (-4.375, 0.0, -3.5), (0.15, 0.5, 2.5), 'sole', mirror=True, deco=[A.sole_line])
    C('right_leg', 'heel', (-4.3, 0.05, 1.0), (0.1, 0.8, 2.45), 'sole', mirror=True)
    return s


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    A.PAL.update(PAL)
    s = build().layout(512)
    s.paint(PAINT)
    s.bbmodel(os.path.join(out, 'base.bbmodel'))
    s.glb(os.path.join(out, 'base.glb'), os.path.join(out, 'base.png'))
    print('atlas', s.W, s.H, 'faces', len(s.faces), 'elements', len(s.els))
