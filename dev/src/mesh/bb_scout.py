"""«Разведчик» (milscout) на новом персонаже: та же скруглённая голова и капюшон, что у базового персонажа,
но в маскхалате-«леший» с листвой, в противогазе с латунными окулярами и фильтром на щеке, наручи, наколенники.
Спинной плащ рисует stalneck.   python3 bb_scout.py <папка> -> milscout.bbmodel, milscout.glb, milscout.png"""
import sys, os, math
import numpy as np
import bbsuit as B
from bbsuit import hexc, fbm, vnoise, hash3
import bb_army as A
import bb_base as BB

PAL = dict(BB.PAL)
PAL.update(flora='#4b4e3b', flora_l='#5a5a46', flora_d='#2f3228', flora_b='#3c3f30',
           shag='#6b6a47', shag2='#5c5d3e', shag3='#4c4f35', shag4='#3e4230', leaf='#4f5832', leaf2='#5d6238', leaf3='#6b6a3e',
           mask='#4a4c41', mask_d='#2e3029', brass='#6a5c34', lens='#262c2a', glass='#2f3a37', filter='#55573a',
           metal2='#393c34', glove='#2d2f29', leather='#2f2822', web='#3b3a2a', strap='#443d31')


# ---------------------------------------------------------------- материалы
def cloak(ctx):
    """Маскхалат «леший»: вертикальные пряди мешковины в 4 тона + пятна."""
    P = ctx.P
    col = ctx.fill('shag2')
    strand = hash3(np.stack([P[..., 0] * 1.0 + P[..., 2] * 1.0, np.floor(P[..., 1] * 0.7), P[..., 2] * 0], -1), 31)
    n1 = fbm(P * [1.2, 0.35, 1.2], 0.7, 32)
    col = np.where((n1 > 0.58)[..., None], ctx.c('shag'), col)
    col = np.where((n1 < 0.4)[..., None], ctx.c('shag3'), col)
    col = np.where((strand > 0.82)[..., None], ctx.c('shag4'), col)
    col = np.where((strand < 0.12)[..., None], ctx.c('shag') * 1.08, col)
    # нарисованные листья
    lv = vnoise(P * 1.6, 1.0, 33) > 0.72
    col = np.where(lv[..., None], ctx.c('leaf'), col)
    col = np.where((lv & (hash3(P, 34) > 0.6))[..., None], ctx.c('leaf2'), col)
    col = col * np.where(ctx.ys % 2 == 0, 1.04, 0.96)[..., None]
    return A.grain(ctx, col, 0.06, 35)


def mask(ctx):
    P = ctx.P
    col = ctx.fill('mask') * (0.9 + 0.16 * fbm(P, 0.9, 41))[..., None]
    return A.grain(ctx, col, 0.03, 42)


def leaf(ctx):
    """Лист с вырезом по форме (прозрачность), прожилка, свой оттенок у каждого листа."""
    U, V = ctx.U, ctx.V
    k = sum(map(ord, ctx.el.name)) % 3
    base = ctx.c(('leaf', 'leaf2', 'leaf3')[k])
    du, dv = np.abs(U - 0.5) * 2, np.abs(V - 0.5) * 2
    inside = du ** 1.4 + (dv * (1 + 0.6 * du)) ** 2 < 1.0
    col = np.broadcast_to(base, (ctx.h, ctx.w, 3)).copy() * (0.85 + 0.3 * (1 - V))[..., None]
    col = np.where((np.abs(U - 0.5) < 0.06)[..., None], col * 0.7, col)
    a = inside.astype(np.float32)
    return np.concatenate([col, a[..., None]], -1)


def brass(ctx):
    col = ctx.fill('brass') * (0.85 + 0.3 * fbm(ctx.P, 1.5, 43))[..., None]
    return np.where(((ctx.xs == 0) | (ctx.ys == 0))[..., None], col * 1.3, col)


def filt(ctx):
    col = ctx.fill('filter')
    if ctx.f.name.startswith('s'):
        col = col * np.where(ctx.ys % 3 == 0, 0.75, 1.0)[..., None]        # рёбра банки
    else:
        r = np.hypot(ctx.P[..., 1] - 26.0, ctx.P[..., 2] + 2.6)
        col = np.where(((r > 0.35) & (r < 0.55))[..., None], col * 0.6, col)
    return A.grain(ctx, col, 0.04, 44)


PAINT = dict(BB.PAINT, cloak=cloak, mask=mask, leaf=leaf, brass=brass, filt=filt,
             lens=lambda c: c.fill('lens'), metal2=lambda c: A.grain(c, c.fill('metal2'), 0.05, 45))


# ---------------------------------------------------------------- детали
def mask_detail(ctx, col):
    """Противогаз: швы, тёмные впадины у окуляров и под маской."""
    if ctx.n[2] > -0.3: return col
    X, Y = ctx.P[..., 0], ctx.P[..., 1]
    c = col
    seam = np.abs(np.abs(X) - 3.1) < 0.1
    c = np.where(seam[..., None], c * 0.7, c)
    ring = (np.abs(np.hypot((np.abs(X) - 1.65) / 1.15, (Y - 28.95) / 0.95) - 1) < 0.12)
    c = np.where(ring[..., None], c * 0.65, c)
    chin = np.clip((25.3 - Y) / 1.0, 0, 1)
    u, v = X / 3.9, (Y - 28.0) / 4.0
    muzzle = np.exp(-((u / 0.45) ** 2 + ((v + 0.38) / 0.32) ** 2))
    top = np.clip((Y - 29.8) / 1.5, 0, 1)
    c = c * (1 - 0.3 * chin + 0.18 * top - 0.12 * np.clip(np.abs(u) - 0.6, 0, 1) * 3)[..., None]
    c = c * (1 + 0.15 * muzzle * (v > -0.38) - 0.25 * muzzle * (v < -0.5))[..., None]
    return c


def lens_glint(ctx, col):
    if ctx.n[2] > -0.5: return col
    g = (ctx.xs == 1) & (ctx.ys <= 2) | (ctx.xs == 2) & (ctx.ys == 1)
    c = col * (1 + 0.6 * (ctx.ys < ctx.h // 2))[..., None]
    return np.where(g[..., None], hexc('#a9c0b8'), c)


def grille(ctx, col):
    if ctx.n[2] > -0.5: return col
    return np.where(((ctx.ys % 2 == 0) & (ctx.xs > 0) & (ctx.xs < ctx.w - 1))[..., None], col * 0.55, col)


def straps(ctx, col):
    Y = ctx.P[..., 1]
    m = (np.abs(Y - 14.4) < 0.18) | (np.abs(Y - 15.6) < 0.18)
    return np.where(m[..., None], hexc(PAL['strap']), col)


def mask_relief(p):
    """Профиль противогаза: вытянутая вперёд морда у рта, плоские окуляры, без носа."""
    x, y, z = p
    if z > -2.0: return p
    u, v = x / 3.9, (y - 28.0) / 4.0
    m = np.clip((0.92 - abs(u)) / 0.2, 0, 1) * np.clip((0.95 - v) / 0.25, 0, 1) * np.clip((v + 0.98) / 0.12, 0, 1)
    d = 0.5 * math.exp(-((u / 0.45) ** 2 + ((v + 0.38) / 0.32) ** 2)) + 0.12 * math.exp(-((abs(u) - 0.42) / 0.25) ** 2 - ((v - 0.24) / 0.18) ** 2)
    return np.array([x, y, z - d * m])


# ---------------------------------------------------------------- модель
def build():
    s = B.Suit('milscout', PAL)
    C = s.cube
    rng = np.random.default_rng(7)
    # ---- голова в противогазе
    def jaw(i, th, y, a):
        return y, a, (3.95 if math.sin(th) < 0 and y < 27.0 else a)
    ys = [24.15, 24.45, 24.75] + list(np.arange(25.0, 31.51, 0.25)) + [32.1, 32.45, 32.55]
    prof = [(24.15, 2.6), (24.45, 3.05), (24.9, 3.42), (25.5, 3.7), (26.3, 3.87), (27.0, 3.95), (29.0, 3.95), (30.4, 3.9),
            (31.4, 3.6), (32.1, 2.8), (32.45, 1.5), (32.55, 0.0)]
    rows = [(float(y), float(np.interp(y, [p[0] for p in prof], [p[1] for p in prof]))) for y in ys]
    s.lathe('head', 'head', 'mask', rows, center=(0, 0.0), n=4.5, seg=64, deco=[mask_detail], px=8, shape=jaw, disp=mask_relief)
    for sx in (-1, 1):
        C('head', f'eye_fr{sx}', (sx * 1.65 - 0.95, 28.15, -4.25), (sx * 1.65 + 0.95, 29.75, -3.7), 'brass', r=0.25,
          rot=(0, 0, 6 * sx), origin=(sx * 1.65, 28.95, -4.0), px=8)
        C('head', f'eye_gl{sx}', (sx * 1.65 - 0.72, 28.35, -4.34), (sx * 1.65 + 0.72, 29.55, -4.2), 'lens',
          rot=(0, 0, 6 * sx), origin=(sx * 1.65, 28.95, -4.0), deco=[lens_glint], px=8)
    C('head', 'valve', (-0.85, 25.3, -4.85), (0.85, 26.75, -4.0), 'metal2', r=0.3, deco=[grille], px=8)
    s.cyl('head', 'filter', -5.45, -3.7, (0, 25.9, -2.6), 1.05, 'filt', sides=14, tags=('caps',))
    C('head', 'filter_neck', (-4.05, 25.45, -3.4), (-3.2, 26.35, -2.0), 'mask', r=0.25)
    # ---- капюшон маскхалата (как у базового персонажа)
    def hood_cut(th, y, half=0.56, top=31.75, rd=0.3, rr=2.0):
        d = abs(math.atan2(math.sin(th - 1.5 * math.pi), math.cos(th - 1.5 * math.pi)))
        if d >= half or y >= top: return False
        if d > half - rd and y > top - rr:
            return ((d - (half - rd)) / rd) ** 2 + ((y - (top - rr)) / rr) ** 2 < 1
        return True
    hp = [(23.9, 4.25), (24.6, 4.4), (25.5, 4.58), (26.5, 4.74), (27.5, 4.85), (28.3, 4.88), (30.0, 4.86), (31.4, 4.78), (32.5, 4.52)]
    hy = list(np.arange(23.9, 32.51, 0.35))
    hood_rows = [(float(y), float(np.interp(y, [p[0] for p in hp], [p[1] for p in hp]))) for y in hy] + \
                [(33.25, 4.0), (33.7, 3.05), (33.92, 1.6), (33.98, 0.0)]
    def tuck(i, th, y, a):
        back = max(0.0, math.sin(th)); k = max(0.0, 0.3 * (1 - (y - 23.9) / 1.0)) * back
        front = max(0.0, -math.sin(th)); t = min(1.0, max(0.0, (25.9 - y) / 2.0)) ** 1.3 * front
        return y, a * (1 - 0.3 * t), a * (1 - k) * (1 - 0.32 * t)
    hood = s.lathe('head', 'hood', 'cloak', hood_rows, center=(0, 0.4), n=5.5, seg=64, cut=hood_cut, shape=tuck,
                   deco=[BB.hood_folds, BB.cap_light], tags=('noao',), thick=0.6, inner_mat='mask')
    # листья на капюшоне (сверху, по бокам и сзади)
    for k in range(40):
        th = rng.uniform(-0.35 * math.pi, 1.35 * math.pi)
        if abs(math.atan2(math.sin(th - 1.5 * math.pi), math.cos(th - 1.5 * math.pi))) < 0.75: continue
        y = rng.uniform(26.5, 33.4)
        a = float(np.interp(y, [r[0] for r in hood_rows], [r[1] for r in hood_rows])) + 0.12
        x = a * math.copysign(abs(math.cos(th)) ** (2 / 5.5), math.cos(th)); z = 0.4 + a * math.copysign(abs(math.sin(th)) ** (2 / 5.5), math.sin(th))
        w, h = rng.uniform(1.1, 1.7), rng.uniform(0.7, 1.05)
        ry = math.degrees(math.atan2(-math.cos(th), -math.sin(th)))
        C('head', f'hleaf{k}', (x - w / 2, y - h / 2, z - 0.03), (x + w / 2, y + h / 2, z + 0.03), 'leaf',
          rot=(0, ry, 0), origin=(x, y, z), skip=('east', 'west', 'up', 'down'), tags=('noao', 'thin'), r=0)
    # ---- тело: маскхалат поверх, «хомут» капюшона
    C('body', 'jacket', (-4.3, 11.0, -2.3), (4.3, 24, 2.3), 'cloak', deco=[BB.yoke])
    def cowl_sh(i, th, y, a): return y, a, a * 0.7
    s.lathe('body', 'cowl', 'cloak', [(21.9, 4.35), (22.8, 4.7), (23.7, 4.72), (24.6, 4.6)], center=(0, 0.35), n=5.5, seg=48,
            shape=cowl_sh, cut=BB.front_cut(0.6), deco=[BB.hood_folds, BB.cap_light], tags=('noao',), thick=0.5, inner_mat='mask')
    C('body', 'neck_sh', (-2.2, 22.3, -2.9), (2.2, 24.2, -2.0), 'mask', r=0.4)          # шланг/горло противогаза
    C('body', 'belt', (-4.5, 11.6, -2.5), (4.5, 12.85, 2.5), 'web')
    C('body', 'buckle', (-0.8, 11.5, -2.72), (0.8, 12.95, -2.45), 'metal', deco=[A.buckle])
    C('body', 'pouch', (2.0, 10.2, -2.9), (4.0, 12.7, -2.3), 'web', deco=[A.stitch(1, 1.25, ('north',))])
    C('body', 'pouch_fl', (1.9, 12.0, -3.05), (4.1, 12.9, -2.3), 'web', deco=[A.stud(fy=0.5)])
    C('body', 'sling', (-0.55, 11.5, -2.62), (0.55, 25.0, -2.35), 'strap', rot=(0, 0, -38), origin=(0, 18, -2.5), r=0)
    for k in range(14):                                                   # листья на плечах и груди
        sx = 1 if k % 2 else -1
        x = sx * rng.uniform(1.0, 4.2); y = rng.uniform(19.5, 23.8)
        front = k % 3 != 0
        z = -2.36 if front else 2.36
        w, h = rng.uniform(0.9, 1.3), rng.uniform(0.6, 0.85)
        C('body', f'bleaf{k}', (x - w / 2, y - h / 2, z - 0.03), (x + w / 2, y + h / 2, z + 0.03), 'leaf',
          rot=(0, 0, rng.uniform(-35, 35)), origin=(x, y, z), skip=('east', 'west', 'up', 'down'), tags=('noao', 'thin'), r=0)
    # ---- руки
    C('right_arm', 'sleeve', (-8.3, 13.6, -2.3), (-3.7, 24.3, 2.3), 'cloak', mirror=True)
    s.cyl('right_arm', 'shoulder', -8.05, -3.6, (0, 22.0, 0.0), 2.45, 'cloak', sides=12, mirror=True)
    C('right_arm', 'bracer', (-8.45, 13.7, -2.45), (-3.55, 16.3, 2.45), 'leather', mirror=True, deco=[straps], r=0.3)
    C('right_arm', 'glove', (-8.35, 12.0, -2.35), (-3.65, 13.9, 2.35), 'glove', mirror=True, r=0.3)
    for k in range(10):                                                   # листья на плечах рук
        sx = 1 if k % 2 else -1
        bone = 'left_arm' if sx > 0 else 'right_arm'
        y = rng.uniform(20.0, 24.0); zz = rng.uniform(-1.8, 1.8)
        x = sx * 8.33
        w, h = rng.uniform(0.9, 1.3), rng.uniform(0.6, 0.85)
        C(bone, f'aleaf{k}', (x - 0.03, y - h / 2, zz - w / 2), (x + 0.03, y + h / 2, zz + w / 2), 'leaf',
          rot=(rng.uniform(-35, 35), 0, 0), origin=(x, y, zz), skip=('north', 'south', 'up', 'down'), tags=('noao', 'thin'), r=0)
    # ---- ноги
    C('right_leg', 'pants', (-4.25, 2.6, -2.25), (-0.02, 12.0, 2.25), 'flora', mirror=True)
    C('right_leg', 'knee', (-3.85, 5.0, -2.95), (-0.15, 7.7, -2.1), 'mask', mirror=True, r=0.45)
    s.cyl('right_leg', 'hinge', -4.6, -4.15, (0, 6.4, 0.0), 0.75, 'metal2', sides=12, mirror=True, tags=('caps',))
    C('right_leg', 'wrap', (-4.4, 2.1, -2.4), (0.12, 3.9, 2.4), 'wrap', mirror=True)
    C('right_leg', 'shaft', (-4.25, 0.5, -2.25), (0.0, 2.4, 2.25), 'leather', mirror=True, deco=[A.laces])
    C('right_leg', 'toe', (-4.0, 0.5, -3.25), (0.0, 1.75, -2.2), 'leather', mirror=True, deco=[A.toecap])
    C('right_leg', 'sole', (-4.375, 0.0, -3.5), (0.15, 0.5, 2.5), 'sole', mirror=True, deco=[A.sole_line])
    C('right_leg', 'heel', (-4.3, 0.05, 1.0), (0.1, 0.8, 2.45), 'sole', mirror=True)
    return s


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    A.PAL.update(PAL); BB.PAL.update(PAL)
    s = build().layout(512)
    s.paint(PAINT)
    s.bbmodel(os.path.join(out, 'milscout.bbmodel'))
    s.glb(os.path.join(out, 'milscout.glb'), os.path.join(out, 'milscout.png'))
    print('atlas', s.W, s.H, 'faces', len(s.faces), 'elements', len(s.els))
