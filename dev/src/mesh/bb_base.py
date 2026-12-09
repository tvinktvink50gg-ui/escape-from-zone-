"""Базовый персонаж (вместо Стива у игроков без костюма): форма «Флора» как у «Солдата», без каски и снаряжения,
открытое лицо, короткая стрижка, шея, голые кисти.  python3 bb_base.py <папка> -> base.bbmodel, base.glb, base.png"""
import sys, os
import numpy as np
import bbsuit as B
from bbsuit import hexc, fbm, vnoise, hash3
import bb_army as A

PAL = dict(A.PAL)
PAL.update(skin='#bf8f6f', skin_d='#9a6c53', skin_dd='#6f4a3a', skin_l='#d3a585', hair='#2d251d', hair_l='#463a2d',
           brow='#33281f', lip='#8a5444', stubble='#7d6656')


def skin(ctx):
    col = ctx.fill('skin') * (0.96 + 0.06 * fbm(ctx.P, 1.3, 51))[..., None]
    return A.grain(ctx, col, 0.025, 52)


def head(ctx):
    """Голова: короткая стрижка сверху, по бокам и сзади; лицо и уши — кожа."""
    P, n = ctx.P, ctx.n
    X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
    h = hash3(P, 61)
    edge_noise = (h - 0.5) * 0.35
    if n[1] > 0.5:
        hair = np.ones(X.shape, bool)
    elif n[2] < -0.5:                                     # лицо: линия роста волос
        hair = Y > 31.0 + edge_noise - 0.2 * (np.abs(X) > 2.8)
    elif n[2] > 0.5:                                      # затылок
        hair = Y > 25.9 + edge_noise
    else:                                                 # бока и фаски: висок, за ухом
        hair = (Y > 29.4 + edge_noise - 1.3 * (Z > 0.9)) | ((Z > 1.6) & (Y > 26.2 + edge_noise))
        if n[2] < -0.3: hair = Y > 30.9 + edge_noise
        if n[2] > 0.3: hair = Y > 26.0 + edge_noise
    sk = skin(ctx)
    hc = ctx.fill('hair') * (0.85 + 0.3 * (h > 0.7))[..., None]
    hc = np.where((hash3(P, 62) > 0.85)[..., None], ctx.c('hair_l'), hc)
    col = np.where(hair[..., None], hc, sk)
    # переход: короткая стрижка — кожа просвечивает у края
    fade = ~hair & (np.abs(Y - (31.0 if n[2] < -0.5 else 29.4)) < 0.3) & (h > 0.5)
    return np.where(fade[..., None], sk * 0.8 + hc * 0.2, col)


def face(ctx, col):
    """Лицо: брови, глаза, нос, рот, лёгкая щетина."""
    if ctx.n[2] > -0.5: return col
    X, Y = ctx.P[..., 0], ctx.P[..., 1]
    ax = np.abs(X)
    sk, d, dd, l = hexc(PAL['skin']), hexc(PAL['skin_d']), hexc(PAL['skin_dd']), hexc(PAL['skin_l'])
    c = col
    def put(m, v):
        nonlocal c
        c = np.where(m[..., None], v, c)
    # щетина на щеках и подбородке
    st = (Y < 27.6) & (hash3(ctx.P, 71) > 0.45) & ~((Y > 26.2) & (Y < 26.85) & (ax < 1.3))
    put(st, c * 0.86 + hexc(PAL['stubble']) * 0.14)
    put((ax > 3.2) & (Y < 30.5), c * 0.9)                                   # тень по краям лица
    put((Y < 25.2), c * 0.88)                                               # под подбородком
    # брови
    put((Y > 29.5) & (Y < 29.78) & (ax > 0.55) & (ax < 2.7), hexc(PAL['brow']))
    put((Y > 29.5) & (Y < 29.78) & (ax > 2.45) & (ax < 2.7), hexc(PAL['brow']) * 1.25)
    # веко/тень над глазом и под глазом
    put((Y > 29.22) & (Y < 29.5) & (ax > 0.75) & (ax < 2.5), d)
    put((Y > 28.5) & (Y < 28.76) & (ax > 0.85) & (ax < 2.4), sk * 0.93)
    # глаза
    eye = (Y > 28.74) & (Y < 29.24) & (ax > 0.85) & (ax < 2.35)
    put(eye, hexc(PAL['sclera']))
    iris = eye & (np.abs(ax - 1.6) < 0.26)
    put(iris, hexc(PAL['iris']))
    put(iris & (ax < 1.6) & (Y < 29.0), hexc(PAL['pupil']))
    # нос: переносица светлее, бок и низ в тени
    put((ax < 0.26) & (Y > 27.75) & (Y < 28.75), l)
    put((X < -0.24) & (X > -0.76) & (Y > 27.5) & (Y < 28.5), d)
    put((Y > 27.48) & (Y < 27.76) & (ax < 0.76), d)
    put((Y > 27.48) & (Y < 27.76) & (np.abs(ax - 0.38) < 0.14), dd)
    # рот
    put((Y > 26.5) & (Y < 26.76) & (ax < 1.26), hexc(PAL['lip']) * 0.8)
    put((Y > 26.5) & (Y < 26.76) & (ax > 1.0) & (ax < 1.26), dd)
    put((Y > 26.24) & (Y < 26.5) & (ax < 0.76), sk * 0.94 + hexc(PAL['lip']) * 0.06)
    put((Y > 25.75) & (Y < 26.0) & (ax < 0.5), d)                           # ямка подбородка
    return c


def ear(ctx, col):
    if abs(ctx.n[0]) < 0.5: return col
    inner = (ctx.xs > 0) & (ctx.xs < ctx.w - 1) & (ctx.ys > 0) & (ctx.ys < ctx.h - 1)
    return np.where(inner[..., None], col * 0.78, col)


def fingers(ctx, col):
    """Кисть: щели между пальцами спереди и снизу, костяшки."""
    X, Y = ctx.P[..., 0], ctx.P[..., 1]
    c = col
    if ctx.f.name in ('north', 'down'):
        ax = np.abs(X)
        gap = (np.abs(((ax - 4.0) % 1.0) - 0.5) > 0.38) & (Y < 12.9)
        c = np.where(gap[..., None], c * 0.75, c)
    if ctx.f.name == 'north':
        c = np.where(((Y > 12.9) & (Y < 13.15))[..., None], c * 0.86, c)
    return c


def cuff_btn(ctx, col):
    if ctx.f.name != 'north': return col
    cx = ctx.w // 2
    m = (np.abs(ctx.xs - cx) <= 0) & (ctx.ys == ctx.h // 2)
    return np.where(m[..., None], hexc('#2f2c22'), col)


PAINT = dict(A.PAINT, skin=skin, head=head)


def build():
    s = B.Suit('base', PAL)
    C = s.cube
    # ---- голова и шея
    C('head', 'head', (-4, 24.5, -4), (4, 32, 4), 'head', deco=[face], r=0.3)
    C('head', 'ear', (-4.45, 27.5, -0.25), (-3.95, 29.25, 1.0), 'skin', mirror=True, deco=[ear], r=0.12)
    def neck_sh(i, th, y, a): return y, a, a * 0.8
    s.lathe('head', 'neck', 'skin', [(22.6, 2.55), (23.5, 2.6), (24.3, 2.75)], center=(0, 0.15), n=2.6, seg=28, shape=neck_sh)
    # ---- тело
    C('body', 'jacket', (-4.25, 12, -2.25), (4.25, 24, 2.25), 'flora', deco=[A.placket])
    def col_sh(i, th, y, a): return y, a, a * 0.74
    s.lathe('body', 'collar', 'flora', [(22.4, 3.5), (23.3, 3.45), (24.05, 3.3), (24.25, 3.05)], center=(0, 0.1), n=3.0, seg=32,
            shape=col_sh)
    C('body', 'pocket', (-3.75, 17.5, -2.5), (-0.75, 20.5, -2.2), 'flora_d', mirror=True, deco=[A.stitch(1, 1.2, ('north',))])
    C('body', 'pocket_flap', (-3.875, 19.75, -2.7), (-0.625, 20.9, -2.2), 'flora_d', mirror=True,
      deco=[A.stitch(1, 1.25, ('north',)), A.stud()])
    C('body', 'belt', (-4.5, 12.5, -2.5), (4.5, 13.75, 2.5), 'web')
    C('body', 'buckle', (-0.875, 12.375, -2.75), (0.875, 13.875, -2.45), 'metal', deco=[A.buckle])
    # ---- руки
    C('right_arm', 'sleeve', (-8.25, 13.75, -2.25), (-3.75, 24.25, 2.25), 'flora', mirror=True)
    s.cyl('right_arm', 'shoulder', -8.0, -3.6, (0, 22.0, 0.0), 2.4, 'flora', sides=12, mirror=True)
    C('right_arm', 'elbow', (-7.75, 15.5, 2.2), (-4.25, 18.5, 2.5), 'flora_d', mirror=True, deco=[A.stitch(1, 1.2, ('south',))])
    C('right_arm', 'pocket', (-8.5, 18.75, -1.25), (-8.2, 21.25, 1.25), 'flora_d', mirror=True, deco=[A.stitch(1, 1.2, ('west', 'east'))])
    C('right_arm', 'pocket_flap', (-8.65, 20.75, -1.4), (-8.2, 21.75, 1.4), 'flora_d', mirror=True, deco=[A.stud(('west', 'east'))])
    C('right_arm', 'cuff', (-8.375, 13.35, -2.375), (-3.625, 14.35, 2.375), 'flora_d', mirror=True, deco=[cuff_btn])
    C('right_arm', 'hand', (-8.0, 12.0, -2.0), (-4.0, 13.6, 2.0), 'skin', mirror=True, deco=[fingers], r=0.3)
    # ---- ноги
    C('right_leg', 'pants', (-4.25, 2.5, -2.25), (-0.02, 12.0, 2.25), 'flora', mirror=True)
    C('right_leg', 'blouse', (-4.375, 2.25, -2.375), (0.1, 3.5, 2.375), 'flora', mirror=True, deco=[A.fold_h])
    C('right_leg', 'knee', (-3.75, 5.25, -2.5), (-0.25, 7.75, -2.2), 'flora_d', mirror=True, deco=[A.stitch(1, 1.2, ('north',))])
    C('right_leg', 'cargo', (-4.5, 6.25, -1.25), (-4.2, 9.25, 1.5), 'flora_d', mirror=True, deco=[A.stitch(1, 1.2, ('west', 'east'))])
    C('right_leg', 'cargo_flap', (-4.625, 8.5, -1.375), (-4.2, 9.5, 1.625), 'flora_d', mirror=True, deco=[A.stud(('west', 'east'))])
    C('right_leg', 'shaft', (-4.25, 0.5, -2.25), (0.0, 2.75, 2.25), 'leather', mirror=True, deco=[A.laces])
    C('right_leg', 'toe', (-4.0, 0.5, -3.25), (0.0, 1.75, -2.2), 'leather', mirror=True, deco=[A.toecap])
    C('right_leg', 'sole', (-4.375, 0.0, -3.5), (0.15, 0.5, 2.5), 'sole', mirror=True, deco=[A.sole_line])
    C('right_leg', 'heel', (-4.3, 0.05, 1.0), (0.1, 0.8, 2.45), 'sole', mirror=True)
    return s


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    A.PAL.update(PAL)                      # декорации из bb_army берут цвета из своей палитры
    s = build().layout(512)
    s.paint(PAINT)
    s.bbmodel(os.path.join(out, 'base.bbmodel'))
    s.glb(os.path.join(out, 'base.glb'), os.path.join(out, 'base.png'))
    print('atlas', s.W, s.H, 'faces', len(s.faces), 'elements', len(s.els))
