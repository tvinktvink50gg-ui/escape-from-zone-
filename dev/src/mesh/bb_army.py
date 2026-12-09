"""«Солдат» (army) в стиле Blockbench: каска СШ-68 с резиновым кольцом, балаклава и шемаг, куртка «Флора»,
«лифчик» на 4 магазина с гранатными подсумками, крест-накрест лямки, скатка плащ-палатки, фляга, берцы.
python3 bb_army.py <папка>  -> army.bbmodel, army.glb, army.png"""
import sys, os, math
import numpy as np
import bbsuit as B
from bbsuit import hexc, fbm, vnoise, hash3

PAL = dict(
    flora='#4f583b', flora_l='#7b7853', flora_d='#323a27', flora_b='#55432f',
    canvas='#5d5a3d', canvas_d='#46442e', web='#3f3d2a',
    knit='#383c33', skin='#b58a69', sclera='#e4ddcc', iris='#3c4d4f', pupil='#0e0d0b',
    shemagh='#6c6849', shemagh_p='#36362a',
    helmet='#434c31', helmet_d='#2b3021', chip='#5e5e55', rubber='#262723',
    leather='#2e2925', leather_d='#1c1916', sole='#22211e', lace='#181614',
    metal='#7b796f', poncho='#4d5338', strap='#4a3a29', glove='#30332c', dirt='#5b4c39',
)


# ---------------------------------------------------------------- материалы
def grain(ctx, col, amt=0.05, seed=0):
    h = hash3(ctx.P, seed)
    step = np.where(h > 0.78, 1 + amt, np.where(h < 0.22, 1 - amt, 1.0))
    return col * step[..., None]


def flora(ctx, dark=1.0):
    P = ctx.P
    warp = vnoise(P, 0.25, 5) * 2.5
    Q = np.stack([P[..., 0] + P[..., 2] * 0.7 + warp, P[..., 1] * 0.16, P[..., 2] - P[..., 0] * 0.3], -1)
    n1 = fbm(Q, 0.8, 11); n2 = fbm(Q * [1, 1.3, 1] + 40, 0.85, 23); n3 = fbm(P * [0.9, 0.3, 0.9] + 9, 0.7, 31)
    col = ctx.fill('flora')
    col = np.where((n1 > 0.58)[..., None], ctx.c('flora_l'), col)
    col = np.where((n2 > 0.6)[..., None], ctx.c('flora_d'), col)
    col = np.where(((n3 > 0.71) & (n1 <= 0.58))[..., None], ctx.c('flora_b'), col)
    # плетение ткани: шахматка ±2%
    col = col * np.where(((ctx.xs + ctx.ys) % 2 == 0), 1.02, 0.98)[..., None]
    return grain(ctx, col * dark, 0.04)


def flora_d(ctx):
    return flora(ctx, 0.86)


def canvas(ctx, key='canvas'):
    col = ctx.fill(key) * (0.94 + 0.12 * fbm(ctx.P, 0.9, 3))[..., None]
    col = col * np.where(ctx.ys % 2 == 0, 1.03, 0.97)[..., None]
    return grain(ctx, col, 0.05, 2)


def web(ctx):
    col = ctx.fill('web')
    # продольные нити ленты
    col = col * np.where((ctx.ys if ctx.w >= ctx.h else ctx.xs) % 2 == 0, 1.05, 0.93)[..., None]
    return grain(ctx, col, 0.04, 5)


def knit(ctx):
    col = ctx.fill('knit')
    rib = (ctx.xs % 2 == 0) if ctx.vertical else (ctx.ys % 2 == 0)
    col = col * np.where(rib, 1.07, 0.93)[..., None]
    return grain(ctx, col, 0.05, 7)


def shemagh(ctx):
    P = ctx.P
    col = ctx.fill('shemagh')
    # клетка по миру: дуга вокруг головы/шеи и высота -> тонкие линии через 1 ед. (4 px)
    u = np.arctan2(P[..., 2] - 0.1, P[..., 0]) * 4.2
    iu = np.floor(u * 4).astype(int); iv = np.floor(P[..., 1] * 4).astype(int)
    gx, gy = iu % 4 == 1, iv % 4 == 1
    col = np.where((gx | gy)[..., None], col * 0.8 + ctx.c('shemagh_p') * 0.2, col)
    col = np.where((gx & gy)[..., None], ctx.c('shemagh_p'), col)
    # складки намотки: наклонные полосы
    fold = 0.5 + 0.5 * np.sin(P[..., 1] * 3.0 + u * 0.35 + vnoise(P, 0.8, 3) * 2.0)
    col = col * (0.86 + 0.2 * fold)[..., None]
    return grain(ctx, col * 0.92, 0.05, 11)


def helmet(ctx):
    P = ctx.P
    col = ctx.fill('helmet') * (0.9 + 0.16 * fbm(P, 0.55, 13))[..., None]
    h = hash3(P, 21)
    low = P[..., 1] < 29.65 - 1.4 * (P[..., 2] > -3.5)                  # нижняя кромка
    chip = (h > 0.992) | (low & (h > 0.9))
    col = np.where(chip[..., None], ctx.c('chip'), col)
    col = np.where((low & (h > 0.6) & ~chip)[..., None], col * 0.86, col)
    # потёки и царапины: короткие вертикальные штрихи
    st = vnoise(P * [3.0, 0.4, 3.0], 1.0, 41) > 0.78
    return np.where(st[..., None], col * 0.9, col)


def rubber(ctx):
    return grain(ctx, ctx.fill('rubber'), 0.08, 4)


def leather(ctx):
    col = ctx.fill('leather') * (0.88 + 0.22 * fbm(ctx.P, 1.1, 17))[..., None]
    crease = (np.abs(np.sin(ctx.P[..., 1] * 5 + ctx.P[..., 0])) > 0.93) & ctx.vertical
    col = np.where(crease[..., None], ctx.c('leather_d'), col)
    return grain(ctx, col, 0.05, 6)


def sole(ctx):
    col = ctx.fill('sole')
    if ctx.vertical:                                  # протектор на боку
        col = col * np.where(ctx.xs % 2 == 0, 1.12, 0.92)[..., None]
    return col


def metal(ctx):
    col = ctx.fill('metal')
    col = np.where(((ctx.xs == 0) | (ctx.ys == 0))[..., None], col * 1.25, col)
    col = np.where(((ctx.xs == ctx.w - 1) | (ctx.ys == ctx.h - 1))[..., None], col * 0.7, col)
    return col


def poncho(ctx):
    col = ctx.fill('poncho') * (0.9 + 0.2 * fbm(ctx.P, 0.8, 19))[..., None]
    return grain(ctx, col, 0.05, 8)


def strap(ctx):
    return grain(ctx, ctx.fill('strap') * np.where(ctx.ys % 2 == 0, 1.05, 0.95)[..., None], 0.06, 12)


def glove(ctx):
    col = ctx.fill('glove')
    col = col * np.where((ctx.xs + ctx.ys // 2) % 2 == 0, 1.05, 0.95)[..., None]
    return grain(ctx, col, 0.05, 14)


PAINT = dict(flora=flora, flora_d=flora_d, canvas=canvas, canvas_d=lambda c: canvas(c, 'canvas_d'), web=web, knit=knit,
             shemagh=shemagh, helmet=helmet, rubber=rubber, leather=leather, sole=sole, metal=metal, poncho=poncho,
             strap=strap, glove=glove)


# ---------------------------------------------------------------- детали (накладываются на грань)
def on(faces, fn):
    def d(ctx, col):
        return fn(ctx, col) if (faces is None or ctx.f.name in faces) else col
    return d


def stitch(inset=1, k=1.28, faces=None):
    """Строчка пунктиром по контуру грани."""
    def fn(ctx, col):
        x, y, w, h = ctx.xs, ctx.ys, ctx.w, ctx.h
        if w < 2 * inset + 3 or h < 2 * inset + 3: return col
        ring = (((x == inset) | (x == w - 1 - inset)) & (y >= inset) & (y <= h - 1 - inset)) | \
               (((y == inset) | (y == h - 1 - inset)) & (x >= inset) & (x <= w - 1 - inset))
        dash = (x + y) % 2 == 0
        return np.where((ring & dash)[..., None], np.clip(col * k, 0, 1), col)
    return on(faces, fn)


def stud(faces=('north',), fy=0.45):
    """Кнопка-застёжка по центру клапана."""
    def fn(ctx, col):
        cx, cy = ctx.w // 2, int(ctx.h * fy)
        m = (ctx.xs >= cx - 1) & (ctx.xs <= cx) & (ctx.ys >= cy - 1) & (ctx.ys <= cy)
        hi = m & (ctx.xs == cx - 1) & (ctx.ys == cy - 1)
        c = np.where(m[..., None], hexc(PAL['metal']) * 0.85, col)
        return np.where(hi[..., None], hexc('#b9b6a8'), c)
    return on(faces, fn)


def rows(step=3, k=0.8, faces=None, axis='y'):
    """Тёмные поперечные полосы (складки, швы)."""
    def fn(ctx, col):
        a = ctx.ys if axis == 'y' else ctx.xs
        return np.where((a % step == step - 1)[..., None], col * k, col)
    return on(faces, fn)


def eyes(ctx, col):
    """Прорезь балаклавы: кожа, глаза (белок, радужка, зрачок), тень от каски."""
    if ctx.n[2] > -0.5: return col
    X, Y = ctx.P[..., 0], ctx.P[..., 1]
    skin = hexc(PAL['skin'])
    slit = (Y > 27.6) & (Y < 28.75) & (np.abs(X) < 2.75)
    c = np.where(slit[..., None], skin, col)
    c = np.where((slit & (Y > 28.5))[..., None], skin * 0.6, c)            # бровь в тени каски
    c = np.where((slit & (Y < 27.85))[..., None], skin * 0.85, c)          # скулы
    for sx in (-1, 1):
        ex = sx * 1.4
        eye = slit & (np.abs(X - ex) < 0.63) & (Y > 27.85) & (Y < 28.35)
        c = np.where(eye[..., None], hexc(PAL['sclera']), c)
        ix = ex - sx * 0.12
        iris = eye & (np.abs(X - ix) < 0.26)
        c = np.where(iris[..., None], hexc(PAL['iris']), c)
        pup = iris & (np.abs(X - ix + sx * 0.12) < 0.13) & (Y < 28.1)
        c = np.where(pup[..., None], hexc(PAL['pupil']), c)
        lid = slit & (np.abs(X - ex) < 0.75) & (Y >= 28.35) & (Y < 28.5)
        c = np.where(lid[..., None], skin * 0.45, c)
    edge = slit & ((np.abs(np.abs(X) - 2.75) < 0.26) | (Y > 28.62))
    return np.where(edge[..., None], col * 0.75, c)


def laces(ctx, col):
    """Шнуровка на голенище спереди: язычок, перекрестья, люверсы."""
    if ctx.f.name != 'north': return col
    X, Y = ctx.P[..., 0], ctx.P[..., 1]
    cx = -2.0 if X.mean() < 0 else 2.0
    tongue = (np.abs(X - cx) < 0.62) & (Y > 0.75)
    c = np.where(tongue[..., None], hexc(PAL['leather']) * 1.12, col)
    yy = ((Y - 0.75) * 4).astype(int)
    cross = tongue & ((yy % 2 == 0) & (np.abs(X - cx) < 0.6))
    c = np.where(cross[..., None], hexc(PAL['lace']), c)
    eyelet = (np.abs(np.abs(X - cx) - 0.85) < 0.13) & (yy % 2 == 0) & (Y > 0.75) & (Y < 2.7)
    return np.where(eyelet[..., None], hexc(PAL['metal']), c)


def toecap(ctx, col):
    if ctx.f.name not in ('north', 'up'): return col
    m = ctx.P[..., 2] < -2.6
    return np.where(m[..., None], col * 0.78, col)


def sole_line(ctx, col):
    return np.where((ctx.ys == 0)[..., None] & ctx.vertical, col * 1.6, col)


def buckle(ctx, col):
    if ctx.f.name != 'north': return col
    x, y, w, h = ctx.xs, ctx.ys, ctx.w, ctx.h
    frame = (x == 0) | (x == w - 1) | (y == 0) | (y == h - 1)
    inner = ~frame & ((x == 1) | (x == w - 2) | (y == 1) | (y == h - 2))
    c = np.where(frame[..., None], hexc(PAL['metal']) * 1.1, hexc(PAL['web']) * 0.9)
    c = np.where(inner[..., None], hexc(PAL['metal']) * 0.6, c)
    return np.where(((x == w // 2) & ~frame)[..., None], hexc(PAL['metal']), c)


def roll_ends(ctx, col):
    """Торец скатки: спираль слоёв ткани."""
    if ctx.f.name not in ('east', 'west'): return col
    P = ctx.P
    r = np.hypot(P[..., 1] - 23.25, P[..., 2] - 3.75)
    a = np.arctan2(P[..., 2] - 3.75, P[..., 1] - 23.25)
    spiral = np.sin((r * 6.5 + a) * 2.0) > 0.35
    return np.where(spiral[..., None], col * 0.62, col * 1.08)


def roll_straps(ctx, col):
    X = ctx.P[..., 0]
    band = (np.abs(np.abs(X) - 2.6) < 0.38)
    c = np.where(band[..., None], hexc(PAL['strap']) * (0.95 + 0.1 * (ctx.ys % 2))[..., None], col)
    return np.where((band & (np.abs(np.abs(X) - 2.6) > 0.25))[..., None], c * 0.75, c)


def cuff(ctx, col):
    """Манжета перчатки — рубчик сверху, кожаные накладки на костяшках."""
    Y = ctx.P[..., 1]
    c = np.where(((Y > 13.0) & (ctx.xs % 2 == 0))[..., None], col * 0.82, col)
    if ctx.f.name == 'north':
        kn = (Y > 12.15) & (Y < 12.9)
        c = np.where(kn[..., None], hexc(PAL['leather']) * 1.05, c)
    return c


def patch(ctx, col):
    """Шеврон: щит с тусклой звездой."""
    if ctx.f.name != 'east': return col
    x, y, w, h = ctx.xs, ctx.ys, ctx.w, ctx.h
    cx = (w - 1) / 2
    shield = (y < h - 2) | (np.abs(x - cx) < (h - y) * 0.9)
    c = np.where(shield[..., None], hexc('#3f442f'), col)
    border = shield & ((x == 0) | (x == w - 1) | (y == 0))
    c = np.where(border[..., None], hexc('#8c8660'), c)
    # звезда 5x5
    star = ['..#..', '.###.', '#####', '.###.', '##.##']
    sy, sx0 = 2, int(cx) - 2
    for j, row in enumerate(star):
        for i, ch in enumerate(row):
            if ch == '#':
                c = np.where(((x == sx0 + i) & (y == sy + j))[..., None], hexc('#8a7a4a'), c)
    return c


def lens(ctx, col):
    return col * 0.8


def lens_glass(ctx, col):
    if ctx.f.name != 'north': return col
    x, y, w, h = ctx.xs, ctx.ys, ctx.w, ctx.h
    inner = (x > 0) & (x < w - 1) & (y > 0) & (y < h - 1)
    g = np.where(inner[..., None], hexc('#2b3a3a') * (1.0 + 0.5 * (y < h // 2))[..., None], col)
    glint = inner & (x == 1) & (y == 1)
    return np.where(glint[..., None], hexc('#a9c0b8'), g)


def sheath(ctx, col):
    c = np.where((ctx.P[..., 1] < 9.8)[..., None], hexc(PAL['metal']) * 0.8, col)
    return np.where(((ctx.ys % 5 == 0) & (ctx.P[..., 1] > 9.8))[..., None], c * 0.75, c)


def fold_h(ctx, col):
    """Напуск штанин: горизонтальные складки."""
    f = np.sin(ctx.P[..., 1] * 9 + ctx.P[..., 0] * 1.3)
    return col * (0.88 + 0.16 * (f > 0))[..., None]


def placket(ctx, col):
    """Планка куртки с пуговицами и швы карманов (видны вокруг «лифчика»)."""
    if ctx.f.name != 'north': return col
    X, Y = ctx.P[..., 0], ctx.P[..., 1]
    c = np.where((np.abs(X - 0.1) < 0.14)[..., None], col * 0.7, col)
    btn = (np.abs(X - 0.45) < 0.2) & (np.abs((Y % 2.2) - 1.1) < 0.2)
    c = np.where(btn[..., None], hexc('#2f2c22'), c)
    return c


# ---------------------------------------------------------------- модель
def build():
    s = B.Suit('army', PAL)
    C = s.cube
    # ---- голова
    C('head', 'balaclava', (-4.25, 27.4, -4.25), (4.25, 32.25, 4.25), 'knit', deco=[eyes], r=0.8)
    C('head', 'jaw', (-3.6, 24.5, -3.9), (3.6, 27.55, 3.6), 'knit', r=1.0)
    # шемаг облегает низ лица и сходится к шее
    s.lathe('head', 'shemagh', 'shemagh', [(24.3, 2.95), (24.7, 3.6), (25.3, 4.0), (26.2, 4.18), (27.0, 4.3), (27.6, 4.36)],
            center=(0, 0.0), n=4.5, seg=40)
    C('head', 'nose', (-1.0, 26.3, -4.55), (1.0, 27.5, -4.1), 'shemagh', r=0.35)
    def neck_sh(i, th, y, a): return y, a, a * 0.8
    s.lathe('head', 'neck', 'shemagh', [(22.6, 2.75), (23.5, 2.8), (24.5, 3.0)], center=(0, 0.15), n=2.6, seg=28, shape=neck_sh)
    # каска СШ-68: гладкая оболочка, юбка опускается на висках и затылке, спереди — небольшой козырёк
    def ssh68(i, th, y, a):
        front = min(1.0, max(0.0, (-math.sin(th) - 0.55) / 0.3))          # 1 — спереди, 0 — бока и зад
        drop = {0: 1.55, 1: 1.2}.get(i, 0.0) * (1 - front)
        flare = {0: 0.2, 1: 0.08}.get(i, 0.0) * front
        return y - drop, a + flare, a + flare
    s.lathe('head', 'helmet', 'helmet', [(29.05, 5.4), (29.4, 5.2), (29.8, 4.95), (30.75, 4.95), (31.75, 4.95), (32.65, 4.85),
                                         (33.45, 4.55), (34.1, 4.0), (34.55, 3.2), (34.85, 2.1), (34.97, 0.9), (35.0, 0.0)],
            center=(0, 0.2), n=3.2, seg=36, shape=ssh68)
    s.lathe('head', 'h_band', 'rubber', [(30.9, 5.03), (31.5, 5.03)], center=(0, 0.2), n=3.2, seg=36)
    # очки-«консервы» на каске
    C('head', 'gog_strap', (-3.9, 30.7, -5.05), (3.9, 31.15, -4.9), 'rubber')
    for sx in (-1, 1):
        C('head', f'gog_{sx}', (sx * 1.75 - 1.05, 30.25, -5.55), (sx * 1.75 + 1.05, 31.7, -4.85), 'metal', deco=[lens])
        C('head', f'gog_rim_{sx}', (sx * 1.75 - 0.85, 30.45, -5.7), (sx * 1.75 + 0.85, 31.5, -5.5), 'rubber', deco=[lens_glass])
    C('head', 'gog_bridge', (-0.7, 30.7, -5.35), (0.7, 31.1, -4.95), 'rubber')
    C('head', 'h_strap', (-4.62, 25.4, -1.0), (-4.42, 27.7, -0.5), 'strap', mirror=True)
    C('head', 'h_buckle', (-4.7, 26.1, -1.1), (-4.45, 26.6, -0.4), 'metal', mirror=True)
    # ---- тело
    C('body', 'jacket', (-4.25, 12, -2.25), (4.25, 24, 2.25), 'flora', deco=[placket])
    def col_sh(i, th, y, a): return y, a, a * 0.74
    s.lathe('body', 'collar', 'flora', [(22.4, 3.5), (23.3, 3.45), (24.05, 3.3), (24.25, 3.05)], center=(0, 0.1), n=3.0, seg=32,
            shape=col_sh)
    C('body', 'belt', (-4.5, 12.5, -2.5), (4.5, 13.75, 2.5), 'web')
    C('body', 'buckle', (-0.875, 12.375, -2.75), (0.875, 13.875, -2.45), 'metal', deco=[buckle])
    C('body', 'rig', (-4.0, 14.25, -3.0), (4.0, 20.25, -2.2), 'canvas', deco=[stitch(1, 1.2, ('north',))])
    for i, x0 in enumerate((-3.75, -1.75, 0.25, 2.25)):
        C('body', f'mag{i}', (x0, 14.5, -4.0), (x0 + 1.5, 18.75, -2.95), 'canvas', deco=[rows(4, 0.85, ('north',))])
        C('body', f'flap{i}', (x0 - 0.125, 18.5, -4.25), (x0 + 1.625, 19.75, -2.9), 'canvas_d',
          deco=[stitch(1, 1.25, ('north',)), stud()])
    C('body', 'gren', (-5.0, 15.0, -1.75), (-4.2, 18.0, 1.0), 'canvas', mirror=True)
    C('body', 'gren_flap', (-5.2, 17.25, -1.85), (-4.2, 18.25, 1.1), 'canvas_d', mirror=True,
      deco=[stitch(1, 1.25, ('west', 'east')), stud(('west', 'east'))])
    C('body', 'strap_f', (-3.5, 20.0, -2.625), (-2.5, 22.75, -2.2), 'web', mirror=True)
    C('body', 'strap_top', (-3.5, 24.2, -2.55), (-2.5, 24.55, 2.55), 'web', mirror=True)
    C('body', 'x_a', (-0.5, 13.25, 2.2), (0.5, 24.75, 2.55), 'web', rot=(0, 0, 31), origin=(0, 19, 2.4))
    C('body', 'x_b', (-0.5, 13.25, 2.3), (0.5, 24.75, 2.65), 'web', rot=(0, 0, -31), origin=(0, 19, 2.45))
    C('body', 'roll_a', (-4.6, 22.0, 3.0), (4.6, 24.5, 4.5), 'poncho', deco=[roll_ends, roll_straps])
    C('body', 'roll_b', (-4.55, 22.5, 2.5), (4.55, 24.0, 5.0), 'poncho', deco=[roll_ends, roll_straps])
    C('body', 'knife', (4.25, 9.25, -0.75), (4.85, 13.75, 0.5), 'leather', deco=[sheath])
    C('body', 'knife_hilt', (4.3, 13.6, -0.5), (4.8, 15.0, 0.25), 'rubber')
    C('body', 'flask', (-3.75, 11.25, 2.45), (-1.25, 14.75, 3.75), 'canvas', deco=[stitch(1, 1.2, ('south',))])
    C('body', 'flask_cap', (-3.0, 14.7, 2.8), (-2.0, 15.4, 3.4), 'metal')
    # ---- руки (правая, левая зеркально)
    C('right_arm', 'sleeve', (-8.25, 13.5, -2.25), (-3.75, 24.25, 2.25), 'flora', mirror=True)
    s.cyl('right_arm', 'shoulder', -8.0, -3.6, (0, 22.0, 0.0), 2.4, 'flora', sides=12, mirror=True)
    C('right_arm', 'elbow', (-7.75, 15.5, 2.2), (-4.25, 18.5, 2.5), 'flora_d', mirror=True, deco=[stitch(1, 1.2, ('south',))])
    C('right_arm', 'pocket', (-8.5, 18.75, -1.25), (-8.2, 21.25, 1.25), 'flora_d', deco=[stitch(1, 1.2, ('west',))])
    C('right_arm', 'pocket_flap', (-8.65, 20.75, -1.4), (-8.2, 21.75, 1.4), 'flora_d', deco=[stud(('west',))])
    C('left_arm', 'patch', (8.2, 19.25, -1.25), (8.45, 22.0, 1.25), 'flora', deco=[patch])
    C('right_arm', 'glove', (-8.375, 12.0, -2.375), (-3.625, 14.0, 2.375), 'glove', mirror=True, deco=[cuff])
    # ---- ноги
    C('right_leg', 'pants', (-4.25, 2.5, -2.25), (-0.02, 12.0, 2.25), 'flora', mirror=True)
    C('right_leg', 'blouse', (-4.375, 2.25, -2.375), (0.1, 3.5, 2.375), 'flora', mirror=True, deco=[fold_h])
    C('right_leg', 'knee', (-3.75, 5.25, -2.5), (-0.25, 7.75, -2.2), 'flora_d', mirror=True, deco=[stitch(1, 1.2, ('north',))])
    C('right_leg', 'cargo', (-4.5, 6.25, -1.25), (-4.2, 9.25, 1.5), 'flora_d', mirror=True, deco=[stitch(1, 1.2, ('west', 'east'))])
    C('right_leg', 'cargo_flap', (-4.625, 8.5, -1.375), (-4.2, 9.5, 1.625), 'flora_d', mirror=True,
      deco=[stud(('west', 'east'))])
    C('right_leg', 'shaft', (-4.25, 0.5, -2.25), (0.0, 2.75, 2.25), 'leather', mirror=True, deco=[laces])
    C('right_leg', 'toe', (-4.0, 0.5, -3.25), (0.0, 1.75, -2.2), 'leather', mirror=True, deco=[toecap])
    C('right_leg', 'sole', (-4.375, 0.0, -3.5), (0.15, 0.5, 2.5), 'sole', mirror=True, deco=[sole_line])
    C('right_leg', 'heel', (-4.3, 0.05, 1.0), (0.1, 0.8, 2.45), 'sole', mirror=True)
    return s


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    s = build().layout(512)
    s.paint(PAINT)
    s.bbmodel(os.path.join(out, 'army.bbmodel'))
    s.glb(os.path.join(out, 'army.glb'), os.path.join(out, 'army.png'))
    print('atlas', s.W, s.H, 'faces', len(s.faces), 'elements', len(s.els))
