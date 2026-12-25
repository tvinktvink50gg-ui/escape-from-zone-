import os
"""Оружие Зоны: АС «Вал» и ВСС «Винторез».  python3 zone_guns.py <папка пака>"""
import sys, math
import mk
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gauss62'))   # «Изделие № 62» v2
from gunkit import *

# ---------------------------------------------------------------- АС «Вал»
# Обмер по фото сбоку (белый фон, 1 px ≈ 1 мм, длина 857 px = 875 мм). Все контуры — в пикселях фото (x — к дулу, y — вниз),
# из них же строится и модель, и рисованная текстура (сама фотография в пак не идёт).
VK = 0.0489                                       # единиц модели на пиксель
VZ = lambda x: 4.0 - (x - 350) * VK
VY = lambda y: 6.5 + (349 - y) * VK
VAL = {
    'cover':   [(320, 303), (323, 296), (331, 293), (500, 293), (500, 326), (320, 326)],
    'lower':   [(318, 322), (503, 322), (503, 367), (443, 375), (431, 372), (428, 349), (330, 349), (318, 346)],
    'guard':   [(374, 349), (378, 349), (378, 374), (425, 374), (425, 349), (429, 349), (429, 378), (374, 378)],
    'trigger': [(386, 347), (391, 347), (397, 355), (399, 365), (396, 373), (394, 372), (395, 365), (392, 357)],
    'lever':   [(366, 334), (372, 331), (432, 323), (434, 329), (372, 341), (366, 340)],
    'grip':    [(331, 338), (373, 338), (374, 352), (372, 365), (366, 378), (362, 392), (358, 405), (354, 420), (352, 435), (349, 443),
                (338, 446), (318, 444), (306, 440), (310, 420), (316, 400), (322, 380), (326, 365), (330, 349)],
    'mag':     [(444, 360), (442, 375), (446, 400), (452, 425), (460, 450), (470, 477), (480, 500), (490, 522), (496, 533), (510, 528), (530, 518),
                (552, 506), (540, 487), (530, 465), (520, 439), (510, 405), (504, 385), (500, 368), (499, 358)],
    'hguard':  [(497, 293), (600, 294), (602, 300), (602, 342), (590, 343), (560, 348), (520, 355), (497, 360)],
    'rsbase':  [(606, 306), (606, 295), (615, 291), (652, 289), (656, 296), (656, 306)],
    'fspost':  [(889, 307), (889, 287), (892, 284), (895, 287), (895, 307)],
    'hinge':   [(323, 318), (323, 362), (305, 364), (288, 362), (274, 358), (266, 350), (265, 332), (271, 325), (290, 319)],
    'latch':   [(158, 331), (190, 331), (190, 340), (178, 372), (168, 372), (160, 345)],
    'butt':    [(51, 343), (55, 335), (68, 335), (70, 345), (69, 425), (65, 432), (54, 432), (50, 425)],
}
V_UPTUBE = [(272, 334), (60, 341)]
V_LOWTUBE = [(272, 352), (250, 355.5), (200, 377), (150, 400), (110, 417.5), (90, 421.5), (60, 424)]
V_BORE = 323.5; V_SUP = (602, 905, 17.5)          # ось, глушитель: от, до, радиус (px)

def _spline(pts, n):
    """Катмулл-Ром по точкам, n отрезков"""
    P = np.array(pts, float); P = np.vstack([P[0] * 2 - P[1], P, P[-1] * 2 - P[-2]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[1:-1], axis=0), axis=1))]
    out = []
    for t in np.linspace(0, d[-1], n + 1):
        i = min(max(np.searchsorted(d, t) - 1, 0), len(d) - 2); u = (t - d[i]) / max(d[i + 1] - d[i], 1e-9)
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        out.append(0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return [tuple(p) for p in out]

def val_decal(sc=3):
    """рисованная текстура «Вала» в координатах фото (×sc). Свои материалы для каждой части:
    воронёная сталь коробки, матовая крышка, полимер цевья/рукояти/магазина, крашеный глушитель и трубки приклада;
    потёртости до металла по кромкам, сколы краски, царапины, грязь в стыках, пыль, клейма."""
    W, H = 959 * sc, 640 * sc
    rng = np.random.default_rng(7)
    img = np.zeros((H, W, 3), np.float32)
    P = lambda pts: np.round(np.array(pts, float) * sc * 4).astype(np.int32)
    def fill(pts, col): cv2.fillPoly(img, [P(pts)], col, cv2.LINE_AA, shift=2)
    def mask(pts):
        m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [P(pts)], 255, cv2.LINE_AA, shift=2); return m.astype(np.float32) / 255
    L = lambda a, b, c, t=1: cv2.line(img, (int(a[0] * sc), int(a[1] * sc)), (int(b[0] * sc), int(b[1] * sc)), c, max(1, int(round(t * sc))), cv2.LINE_AA)
    def text(t, x, y, size, col):
        m = np.zeros((H, W), np.uint8)
        cv2.putText(m, t, (int(x * sc), int(y * sc)), cv2.FONT_HERSHEY_PLAIN, size * sc, 255, max(1, sc // 2), cv2.LINE_AA)
        k = (m.astype(np.float32) / 255)[:, :, None]; img[:] = img * (1 - k) + np.array(col, np.float32) * k
    def noise(cell, seed):
        r = np.random.default_rng(seed).normal(0, 1, (H // cell + 2, W // cell + 2)).astype(np.float32)
        return cv2.resize(r, (W, H), interpolation=cv2.INTER_CUBIC)[:H, :W]
    n_big, n_mid, n_fine = noise(60 * sc, 1), noise(8 * sc, 2), rng.normal(0, 1, (H, W)).astype(np.float32)
    blued, satin, dark_st = (58, 55, 50), (60, 60, 61), (50, 49, 47)          # BGR: воронение с синевой
    paint, poly_c, grip_c, mag_c = (38, 38, 40), (42, 42, 43), (38, 39, 40), (44, 45, 47)
    img[:] = blued
    sup_box = [(600, V_BORE - 23), (910, V_BORE - 23), (910, V_BORE + 23), (600, V_BORE + 23)]
    fill(sup_box, paint)
    for pts in (_spline(V_LOWTUBE, 24), [V_UPTUBE[0], V_UPTUBE[1]]):
        for i in range(len(pts) - 1): L(pts[i], pts[i + 1], paint, 14)
    fill(VAL['lower'], dark_st); fill(VAL['cover'], satin)
    fill(VAL['hguard'], poly_c); fill(VAL['grip'], grip_c); fill(VAL['mag'], mag_c)
    fill(VAL['hinge'], dark_st); fill(VAL['butt'], paint); fill(VAL['latch'], blued)
    # фактуры: пупырка полимера, зерно стали, мягкие пятна
    polym = np.clip(mask(VAL['hguard']) + mask(VAL['grip']) + mask(VAL['mag']), 0, 1)
    img += ((n_fine * (2 + 4 * polym) + n_mid * 2.5 + n_big * 5))[:, :, None]
    # рукоять: насечка ромбом + гладкая рамка
    g = mask(VAL['grip']); gi = cv2.erode(g, np.ones((int(5 * sc), int(5 * sc)), np.float32))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) / sc
    knurl = (np.sin((xx + yy) * 2.2) * np.sin((xx - yy) * 2.2) > 0.25).astype(np.float32)
    img += (gi * (knurl * 9 - 4))[:, :, None]
    # магазин: рамка-ребро по краю, поперечные рёбра по изгибу, номер
    rear, front = VAL['mag'][1:9], VAL['mag'][11:-1][::-1]
    def along(pts, t):
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(pts, float), axis=0), axis=1))]; s_ = t * d[-1]
        i = max(min(np.searchsorted(d, s_) - 1, len(pts) - 2), 0); f = (s_ - d[i]) / max(d[i + 1] - d[i], 1e-9)
        return np.array(pts[i], float) * (1 - f) + np.array(pts[i + 1], float) * f
    for k in range(13):
        t = 0.07 + k * 0.068
        a, c = along(rear, t), along(front, t); a2, c2 = a + (c - a) * 0.2, a + (c - a) * 0.78
        L(a2, c2, (28, 28, 30), 1.4); L(a2 + (0.3, 1.5), c2 + (0.3, 1.5), (58, 58, 61), 0.5)
    for f_ in (0.12, 0.86):
        pts = [tuple(along(rear, t) + (along(front, t) - along(rear, t)) * f_) for t in np.linspace(0.04, 0.96, 20)]
        for i in range(19): L(pts[i], pts[i + 1], (33, 33, 35), 0.8)
    text('8119', 468, 520, 0.55, (70, 70, 72))
    # ствольная коробка: канавка, крышка окна, заклёпки, стыки, клейма
    L((320, 326), (500, 326), (26, 26, 28), 1.3); L((320, 327.5), (500, 327.5), (70, 68, 64), 0.4)
    L((332, 300), (500, 300), (68, 67, 66), 0.5)
    cv2.rectangle(img, (int(430 * sc), int(302 * sc)), (int(500 * sc), int(326 * sc)), (30, 30, 32), -1)
    cv2.rectangle(img, (int(432 * sc), int(304 * sc)), (int(498 * sc), int(324 * sc)), (55, 54, 52), -1)
    for x in range(440, 495, 6): L((x, 306), (x, 322), (50, 49, 48), 0.4)
    for (x, y) in ((338, 312), (372, 312), (406, 340), (482, 343), (300, 340), (412, 312), (330, 338)):
        cv2.circle(img, (int(x * sc), int(y * sc)), int(2.4 * sc), (80, 79, 77), -1, cv2.LINE_AA)
        cv2.circle(img, (int(x * sc), int(y * sc)), int(1.3 * sc), (44, 43, 42), -1, cv2.LINE_AA)
    L((372, 326), (372, 349), (28, 28, 30), 0.6); L((428, 326), (428, 349), (28, 28, 30), 0.6)
    text('0473', 440, 348, 0.5, (82, 82, 84))
    text('1991', 395, 321, 0.42, (78, 78, 80))
    for k, y in enumerate((331, 336)):                                         # метки переводчика
        L((358, y), (364, y), (90, 90, 92), 0.6)
    # цевьё: литейный шов, винт, кромка
    L((500, 293), (500, 360), (24, 24, 26), 1.2); L((503, 352), (600, 338), (30, 30, 32), 0.8); L((505, 310), (598, 310), (47, 47, 48), 0.4)
    cv2.circle(img, (int(585 * sc), int(320 * sc)), int(3 * sc), (66, 66, 68), -1, cv2.LINE_AA); L((582, 320), (588, 320), (30, 30, 32), 0.6)
    # глушитель: голый металл на пояске и муфте, царапины, сколы, рыжина
    for x0, x1 in ((684, 698), (600, 612), (880, 902)):
        img[int((V_BORE - 23) * sc):int((V_BORE + 23) * sc), int(x0 * sc):int(x1 * sc)] = (72, 72, 74) if x0 == 684 else (48, 48, 50)
    for _ in range(110):
        x = rng.uniform(612, 904); y = V_BORE + rng.uniform(-17, 17); Ln = rng.exponential(5) + 2; c = rng.uniform(10, 30)
        L((x, y), (x + Ln, y + rng.uniform(-0.8, 0.8)), (38 + c, 38 + c, 40 + c), 0.35)
    for _ in range(5):
        x = rng.uniform(620, 900); y = V_BORE + rng.uniform(-14, 14)
        cv2.ellipse(img, (int(x * sc), int(y * sc)), (int(rng.uniform(2, 6) * sc), int(rng.uniform(1, 3) * sc)), rng.uniform(0, 180), 0, 360, (40, 45, 52), -1, cv2.LINE_AA)
    # трубки приклада: блик сверху, стёртость на изгибах
    for pts in (_spline(V_LOWTUBE, 24), [V_UPTUBE[0], V_UPTUBE[1]]):
        for i in range(len(pts) - 1): L(np.array(pts[i]) - (0, 3.5), np.array(pts[i + 1]) - (0, 3.5), (62, 62, 66), 1.4)
    for (x, y) in ((92, 421), (66, 424), (64, 341), (270, 352), (272, 334)):
        cv2.circle(img, (int(x * sc), int(y * sc)), int(5 * sc), (64, 64, 67), -1, cv2.LINE_AA)
    # грязь в стыках
    dirt = np.zeros((H, W), np.float32)
    for a_, b_ in (((320, 326), (500, 326)), ((500, 293), (500, 360)), ((320, 300), (320, 350)), ((602, 300), (602, 345)),
                   ((330, 349), (374, 352)), ((442, 375), (500, 368)), ((270, 322), (270, 360))):
        cv2.line(dirt, (int(a_[0] * sc), int(a_[1] * sc)), (int(b_[0] * sc), int(b_[1] * sc)), 1.0, int(3 * sc), cv2.LINE_AA)
    dirt = cv2.GaussianBlur(dirt, (0, 0), 2 * sc)
    img *= (1 - 0.35 * dirt)[:, :, None]
    # потёртость до металла по кромкам + сколы краски
    m = np.zeros((H, W), np.uint8)
    for n in ('cover', 'lower', 'grip', 'mag', 'hguard', 'butt', 'hinge', 'latch'):
        cv2.fillPoly(m, [np.round(np.array(VAL[n], float) * sc).astype(np.int32)], 255)
    cv2.rectangle(m, (int(600 * sc), int((V_BORE - 17) * sc)), (int(905 * sc), int((V_BORE + 17) * sc)), 255, -1)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 3)
    wear = np.clip(1 - d / (2.8 * sc), 0, 1) * (m > 0) * np.clip(0.4 + n_mid * 0.5, 0, 1)
    chips = ((noise(3 * sc, 5) > 1.9) & (m > 0)).astype(np.float32) * np.clip(1 - d / (10 * sc), 0, 1)
    metal = np.array((92, 92, 95), np.float32)
    k_ = np.clip(wear * 0.8 + chips, 0, 1)[:, :, None]
    img = img * (1 - k_) + metal * k_
    # пыль и общий разнотон
    img *= (1 + 0.05 * n_big)[:, :, None]
    dust = np.clip(n_big * 0.5 + 0.2, 0, 1) * 6
    img += np.stack([dust * 0.6, dust * 0.9, dust], 2)
    img = np.clip(img, 0, 255).astype(np.uint8)
    return img[270 * sc:550 * sc, 40 * sc:920 * sc]


def add_swatch(G, colors):
    """несколько однотонных текселей под атласом (BGR) → их uv; uv остальных кусков пересчитываются"""
    A = G.ext_tex; H0, W = A.shape[:2]; pad = 16
    S = np.zeros((pad, W) + A.shape[2:], A.dtype); uvs = []
    for i, c in enumerate(colors):
        x0 = 16 * i; S[:, x0:x0 + 16, :3] = c
        if A.shape[2] > 3: S[:, x0:x0 + 16, 3] = 255
        uvs.append(np.array([(x0 + 8) / W, (H0 + 8) / (H0 + pad)]))
    k = H0 / (H0 + pad)
    for b, cs in G.ext.items():
        G.ext[b] = [(c[0], c[1], np.c_[c[2][:, 0], c[2][:, 1] * k], c[3]) + tuple(c[4:]) for c in cs]
    G.ext_tex = np.vstack([A, S]); return uvs

def add_shells(G):
    """патрон 12 калибра в левой руке (кость mag_standard — едет с mag_and_lefthand) и у окна выброса (своя кость shell_port)"""
    red, brass = add_swatch(G, [(38, 36, 150), (70, 160, 205)])
    h = G.hand; zp = h['grip_front_z'] - 3.0; yb = _low_y(G, zp)
    c = np.array([0.4, yb - 0.55, zp - 0.6]); G._shell_hand = c                     # над ладонью, вдоль ствола (система костей)
    def shell(c):
        m = np.array([-c[0], c[1], c[2]])                                          # меш зеркалится по x
        return [_box(m + [0, 0, -0.35], (0.95, 0.95, 2.7), red), _box(m + [0, 0, 1.25], (1.0, 1.0, 0.5), brass)]
    G.ext['mag_standard'] = shell(c)
    import anim_gen; rtop, rhw = anim_gen._section(G, h['grip_front_z'] - 4.5)
    e = np.array([-(rhw - 0.5), (rtop if rtop is not None else yb + 3) - 0.2, h['grip_front_z'] - 4.5]); G._shell_port = e
    G.bone('shell_port', 'ak74m', [0, 0, 0]); G.ext['shell_port'] = shell(e)

def _low_y(G, z):
    low = [T[ok][:, :, 1].min() for b, ch in G.ext.items() if b not in ('mag_standard', 'grip', 'shell_port') for c in ch
           for T in [c[0][c[3]]] for ok in [(T[:, :, 2].min(1) <= z + 0.3) & (T[:, :, 2].max(1) >= z - 0.3) & (np.abs(T[:, :, 0]).min(1) < 2.0)] if ok.any()]
    return min(low) if low else 4.0

def fit_left_hand(G, grip_top, grip_front_z, hz, hg_bottom):
    """левая кисть не должна уходить в цевьё, магазин, барабан (handpose.arm_pen — глубина в коробке руки):
    сдвигаем её вдоль цевья, вниз и вбок, пока рука лишь касается пушки"""
    import handpose
    idle = G.anims['static_idle']['bones']; P = handpose._surf(G)
    n0, c0 = handpose.arm_pen(G, idle, 'left', P=P)
    if n0 <= 20: return hz, hg_bottom
    bones = {k: {'pivot': v['pivot'], 'parent': v.get('parent')} for k, v in G.bones.items()}
    mz = None
    if 'mag_standard' in G.ext:
        M = np.vstack([c[0] for c in G.ext['mag_standard']]); mz = (M[:, 2].min() - 2.2, M[:, 2].max() + 2.2)
    def bottom(z, mag=False):
        low = []
        for b, ch in G.ext.items():
            if b == 'mag_standard' and not mag: continue
            for c in ch:
                T = c[0][c[3]]; ok = (T[:, :, 2].min(1) <= z + 0.3) & (T[:, :, 2].max(1) >= z - 0.3) & (np.abs(T[:, :, 0]).min(1) < 2.2) & (T[:, :, 1].min(1) > grip_top - 0.5)
                if ok.any(): low.append(T[ok][:, :, 1].min())
        return min(low) if low else None
    pal = np.array([-0.3, 0.95, 0]); pal /= np.linalg.norm(pal)
    best = (n0 * 10, n0, hz, hg_bottom, idle['lefthand'], G.hand['lx'], G.hand['l_hand'], 0)
    for dz in (0, -1.5, 1.5, -3, 3, -4.5, -6, 4.5, -8):
        z = hz + dz; under_mag = bool(mz and mz[0] < z < mz[1])        # у магазина — только снизу, за сам магазин (Бизон, ППШ)
        if z > grip_front_z - 4: continue                              # не на рукояти
        b0 = bottom(z, under_mag)
        if b0 is None: continue
        for dy in (0, 0.4, 0.8, 1.2):
            for dx, sh, pl in ((0, 0, pal), (0.6, 0, pal), (-0.4, 0, pal), (1.2, 4, (-0.6, 0.8, 0)), (1.8, 7, (-0.8, 0.6, 0))):
                if sh and not (n0 > 200 and best[1] > 60): continue    # руку в сторону — только если иначе никак (барабан, коробка)
                hand = np.array([0.9 + dx, b0 - 1.45 - dy, z]); pv = np.array(pl, float); pv /= np.linalg.norm(pv)
                lp, lf, lh, ls, lx = handpose.solve(bones, 'left', hand, np.array(G.hand['l_sh']) + [sh, 0, 0], pv, G.hand['lx'])
                n, c = handpose.arm_pen(G, dict(idle, lefthand=lp), 'left', P=P)
                if c < 30: continue                                    # рука должна касаться, а не висеть
                score = n * 10 + abs(dz) * 8 + dy * 20 + abs(dx) * 10 + sh * 6 + (150 if under_mag else 0)
                if score < best[0]: best = (score, n, z, b0, lp, lx, hand, sh)
    sc, n, z, b0, lp, lx, hand, sh = best
    if n < n0:
        G.anims['static_idle']['bones']['lefthand'] = lp
        G.hand.update(l_hand=hand, lp=lp, lx=lx, hz=z, hg_bottom=b0, l_sh=np.array(G.hand['l_sh']) + [sh, 0, 0])
    if os.environ.get('GUNDBG'): print('левая кисть: в пушке', n0, '→', n, 'z', round(hz, 2), '→', round(z, 2), 'кисть', np.round(hand, 2))
    return z, b0

def add_hands(G, grip_top, grip_front_z, lh_dz=12.6, kind='under', keep=('shoot', 'static_semi', 'static_auto')):
    """свои позы рук: правая — на рукояти, левая — под оружием в lh_dz впереди рукояти (handpose)"""
    import handpose
    P = np.vstack([c[0] for ch in G.ext.values() for c in ch])
    G.pistol = kind == 'pistol'
    if kind == 'pistol':                                       # пистолет: левая кисть снизу-спереди рукояти, под правой
        hz, hg_bottom = grip_front_z + 0.7, grip_top - 1.6
        G.anims = dict(getattr(G, 'anims', None) or {})
        G.anims['static_idle'] = handpose.static_idle(G, grip_top, grip_front_z, hg_bottom, hz)
        for n, pv in (('grip_pos', [0, grip_top, grip_front_z - 4]), ('laser_pos', [0, grip_top - 0.5, grip_front_z - 3])): G.bones[n]['pivot'] = pv
        import anim_gen
        old = G.anims; G.anims = anim_gen.animations(G, 'under')
        G.anims.update({k: v for k, v in old.items() if k in keep or k == 'static_idle'})
        return
    if 'handguard_default' in G.ext:                           # есть цевьё — рука посередине цевья
        H = np.vstack([c[0] for c in G.ext['handguard_default']]); hz = (H[:, 2].min() + H[:, 2].max()) / 2
    else: hz = max(grip_front_z - lh_dz, P[:, 2].min() + 2.0)
    low = []                                                   # треугольники, через которые проходит сечение z = hz
    for ch in G.ext.values():
        for c in ch:
            T = c[0][c[3]]; z0, z1 = T[:, :, 2].min(1), T[:, :, 2].max(1)
            ok = (z0 <= hz + 0.3) & (z1 >= hz - 0.3) & (np.abs(T[:, :, 0]).min(1) < 2.2) & (T[:, :, 1].min(1) > grip_top - 0.5)
            if ok.any(): low.append(T[ok][:, :, 1].min())
    hg_bottom = min(low) if low else grip_top
    G.anims = dict(getattr(G, 'anims', None) or {})
    G.anims['static_idle'] = handpose.static_idle(G, grip_top, grip_front_z, hg_bottom, hz)
    hz, hg_bottom = fit_left_hand(G, grip_top, grip_front_z, hz, hg_bottom)    # кисть не в цевье/магазине
    G.bones['grip_pos']['pivot'] = [0, hg_bottom, hz]                          # рукоятка / планка снизу цевья
    G.bones['laser_pos']['pivot'] = [-1.0, hg_bottom + 0.8, hz - 1.0]          # ЛЦУ сбоку цевья
    G.bones['refit_grip_view']['pivot'] = [11, hg_bottom - 2, hz]
    G.bones['refit_laser_view']['pivot'] = [-7, hg_bottom, hz - 7.5]
    import anim_gen                                            # все анимации с руками от этой позы — без рывков
    G.action = getattr(G, 'action', '')
    if kind == 'tube': add_shells(G)
    old = G.anims; G.anims = anim_gen.animations(G, kind)
    G.anims.update({k: v for k, v in old.items() if k in keep or (k == 'static_idle' and k not in G.anims)})

def val_traced():
    """(запасной) АС «Вал» по фото сбоку (контуры VAL). Кости — как у АК-74М (анимации tacz:ak74m)."""
    K = VK; Z, Y = VZ, VY
    zy = lambda pts: [(Z(x), Y(y)) for x, y in pts]
    SY = Y(284.3)                                     # линия прицеливания: прорезь целика и вершина мушки (прицел на 6 мм выше фото, чтобы крышка не закрывала мушку)
    AX = Y(V_BORE)
    G = Gun(); skeleton(G, 'ak74m', SY)
    G.bones['iron_view']['pivot'] = [0, SY, 12.0]
    for n, z in (('muzzle_default', Z(906)), ('muzzle_pos', Z(912)), ('muzzle_flash', Z(930))): G.bones[n]['pivot'] = [0, AX, z]
    rp = G.rprism; cy = G.cyl; pf = G.prof

    def seg(parent, name, a, b_, r, mat, n=12):
        z0, yy0, z1, yy1 = Z(a[0]), Y(a[1]), Z(b_[0]), Y(b_[1])
        ang = math.degrees(math.atan2(yy1 - yy0, z1 - z0)); Ln = math.hypot(z1 - z0, yy1 - yy0)
        G.tilt(parent, name, (0, yy0, z0), rx=ang)
        cy(name, 'z', (0, yy0), r, z0 - r * 0.5, z0 + Ln + r * 0.5, mat, n)

    pf('cover', zy(VAL['cover']), -0.68, 0.68, 'steel', 0.16, 0)
    pf('lower', zy(VAL['lower']), -0.72, 0.72, 'steel', 0.14, 0)
    pf('lower', zy(VAL['guard']), -0.14, 0.14, 'steel', 0.05, 0)
    pf('lower', zy(VAL['trigger']), -0.08, 0.08, 'steel', 0.03, 0)
    pf('selector', zy(VAL['lever']), 0.7, 0.8, 'steel', 0.03)
    cy('selector', 'x', (Y(337), Z(369)), 0.17, 0.68, 0.84, 'steel', 12)
    pf('bolt', zy([(431, 303), (499, 303), (499, 325), (431, 325)]), 0.66, 0.76, 'steel', 0.04, 0)     # крышка окна
    cy('bolt', 'x', (Y(318), Z(490)), 0.2, 0.6, 1.0, 'steel', 12)                       # рукоятка затвора
    pf('grip', zy(VAL['grip']), -0.62, 0.62, 'poly', 0.28)
    pf('mag_standard', zy(VAL['mag']), -0.6, 0.6, 'magpoly', 0.16)
    pf('handguard_default', zy(VAL['hguard']), -0.95, 0.95, 'magpoly', 0.3, 0)
    # глушитель
    x0, x1, r = V_SUP
    cy('barrel', 'z', (0, AX), r * K, Z(x1 - 3), Z(x0), 'sup', 28)
    cy('barrel', 'z', (0, AX), (r - 1.5) * K, Z(x1 + 3), Z(x1 - 4), 'sup', 28)
    cy('barrel', 'z', (0, AX), (r + 3.5) * K, Z(612), Z(600), 'steel', 28)          # муфта у цевья
    cy('barrel', 'z', (0, AX), (r + 0.6) * K, Z(698), Z(684), 'steel', 28)          # поясок
    cy('barrel', 'z', (0, AX), 6 * K, Z(x1 + 3.2), Z(x1 + 2), 'rubber', 12)          # канал
    # целик: основание на глушителе, гребень с прорезью, хомутик
    pf('barrel', zy(VAL['rsbase']), -0.3, 0.3, 'steel', 0.05)
    for sx in (-1, 1): pf('barrel', zy([(604, 296), (604, 281.5), (611, 281.5), (611, 296)]), sx * 0.2 - 0.1, sx * 0.2 + 0.1, 'steel', 0.03, 0)
    pf('barrel', zy([(604, 296), (604, 285), (611, 285), (611, 296)]), -0.12, 0.12, 'steel', 0.02, 0)
    pf('barrel', zy([(638, 291), (638, 286), (650, 286), (650, 291)]), -0.36, 0.36, 'steel', 0.05, 0)
    # мушка: хомут, стойка, намушник (кольцо сбоку)
    cy('barrel', 'z', (0, AX), (r + 1.5) * K, Z(902), Z(880), 'steel', 28)
    pf('barrel', zy(VAL['fspost']), -0.07, 0.07, 'steel', 0.03, 0)
    for sx in (-1, 1):
        ring = [(892 + 8 * math.cos(a), 291 - 8 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
        pf('barrel', zy(ring), sx * 0.3 - 0.06, sx * 0.3 + 0.06, 'steel', 0.03, 0)
    # приклад: плавный узел складывания, муфты трубок, ось шарнира, антабка, защёлка с кнопкой
    pf('lower', zy([(315, 319), (323, 319), (323, 352), (315, 350)]), -0.74, 0.74, 'steel', 0.06, 0)   # задняя плита коробки
    pf('stock_default', zy(VAL['hinge']), -0.56, 0.56, 'steel', 0.2, 2)
    cy('stock_default', 'x', (Y(352), Z(311)), 3.5 * K, -0.64, 0.64, 'steel', 14)
    for sx in (-1, 1): cy('stock_default', 'x', (Y(352), Z(311)), 5.5 * K, sx * 0.56 if sx > 0 else -0.68, 0.68 if sx > 0 else -0.56, 'steel', 16)
    cy('stock_default', 'x', (Y(330), Z(290)), 3 * K, -0.62, 0.62, 'steel', 12)
    loop = _spline([(282, 336), (279, 324), (290, 319), (301, 325), (300, 340), (290, 352), (282, 348)], 10)
    for i in range(len(loop) - 1): seg('stock_default', 'sling%d' % i, loop[i], loop[i + 1], 0.06, 'steel', 8)
    seg('stock_default', 'col_up', (275, 334), (259, 334.5), 8 * K, 'steel', 16)
    seg('stock_default', 'col_low', (276, 351.5), (261, 354.5), 8 * K, 'steel', 16)
    seg('stock_default', 'tube_up', V_UPTUBE[0], V_UPTUBE[1], 6 * K, 'tube', 14)
    lt = _spline(V_LOWTUBE, 16)
    for i in range(len(lt) - 1): seg('stock_default', 'tube_low%d' % i, lt[i], lt[i + 1], 6 * K, 'tube', 14)
    pf('stock_default', zy(VAL['latch']), -0.16, 0.16, 'steel', 0.05)
    cy('stock_default', 'x', (Y(347), Z(176)), 3 * K, -0.26, 0.26, 'steel', 12)
    pf('stock_default', zy([(159, 355), (166, 353), (167, 366), (160, 366)]), -0.12, 0.12, 'steel', 0.03, 0)
    for (yy, zz) in ((341, 64), (424, 64)): seg('stock_default', 'bend%d' % yy, (60, yy), (72, yy - (0 if yy == 341 else 0.5)), 6.6 * K, 'tube', 14)
    pf('stock_default', zy(VAL['butt']), -0.5, 0.5, 'steel', 0.2, 2)
    pf('stock_default', zy([(50, 345), (54, 345), (54, 425), (50, 425)]), -0.52, 0.52, 'rubber', 0.15)
    # мелочи коробки, цевья, глушителя
    cy('lower', 'x', (Y(343), Z(381)), 2.6 * K, -0.8, 0.8, 'steel', 12)                       # переводчик за спуском
    pf('lower', zy([(430, 371), (436, 371), (441, 386), (437, 389), (432, 379)]), -0.13, 0.13, 'steel', 0.03, 0)  # защёлка магазина
    for sx in (-1, 1):
        for (x, y) in ((338, 312), (372, 312), (406, 340), (482, 343), (412, 312), (330, 338)):
            cy('lower', 'x', (Y(y), Z(x)), 2.2 * K, 0.7 if sx > 0 else -0.76, 0.76 if sx > 0 else -0.7, 'steel', 10)
    for sx in (-1, 1): cy('handguard_default', 'x', (Y(320), Z(585)), 3 * K, 0.9 if sx > 0 else -0.99, 0.99 if sx > 0 else -0.9, 'steel', 12)
    pf('barrel', zy([(612, 329), (642, 329), (647, 333), (642, 337), (612, 337)]), -0.95, -0.82, 'steel', 0.03, 0)  # защёлка глушителя
    for sx in (-1, 1): cy('barrel', 'x', (Y(296), Z(891)), 2 * K, 0.36 if sx > 0 else -0.42, 0.42 if sx > 0 else -0.36, 'steel', 10)
    sc = 3
    G.photo = {'array': val_decal(sc), 'proj': lambda z, y: ((350 + (4.0 - z) / K - 40) * sc, (349 - (y - 6.5) / K - 270) * sc), 'bg_areas': []}
    return G

# Готовая модель: "AS Val" by Adrian Kozioł, CC BY 4.0, https://sketchfab.com/3d-models/as-val-19866d2cb0bb45099185c93fee408f0a
# Скачать glTF и распаковать в dev/src/guns/ref/asval/ (в репозиторий не кладём — 136 МБ). Без неё собирается val_traced().
VAL_GLTF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref', 'asval', 'scene.gltf')
VAL_PARTS = {   # деталь glTF → кость TACZ (анимации ak74m)
    'magazine_low': 'mag_standard', 'bolt_carrier_low': 'bolt', 'bolt_low': 'bolt', 'safety_low': 'selector',
    'handguard_low': 'handguard_default', 'reciever_cover_low': 'cover', 'cover_latch_low': 'cover', 'recoill_spring_base01_low': 'cover',
    'grip_low': 'grip', 'gripb_low': 'grip', 'grip_bolt_low': 'grip',
    'gunbase_low': 'lower', 'selector_switch_low': 'lower', 'trigger01_low': 'lower', 'magazine_latch_pin_low': 'lower', 'magazine_latch_low': 'lower',
    'silencer_low': 'barrel', 'separator01_low': 'barrel', 'separator_catch_low': 'barrel', 'rear_sight_leaf_low': 'barrel',
    'rear_sight_leaf_pin_low': 'barrel', 'elevating_slide_low': 'barrel',
    # внутренние детали — без них цевьё и окно затвора пустые, сквозь «Вал» видно небо
    'barrel_low': 'barrel', 'swirl_low': 'barrel', 'separator02_low': 'barrel', 'gascamera_low': 'barrel', 'gascamera_button01_low': 'barrel',
    'gascamera_button02_low': 'barrel', 'gastube_low': 'barrel', 'gas_piston_low': 'bolt', 'firing_pin_low': 'bolt', 'ejector_low': 'bolt',
    'extractor_low': 'bolt', 'recoill_spring_base02_low': 'bolt', 'action_spring_base01_low': 'lower', 'action_spring_base02_low': 'bolt',
    'hammer_low': 'lower', 'sear01_low': 'lower', 'sear02_low': 'lower', 'trigger02_low': 'lower', 'trigger03_low': 'lower'}
def _val_bone(name):
    base = name.rsplit('_M_', 1)[0]
    if base.startswith('stock'): return 'stock_default'
    return VAL_PARTS.get(base)

def _val_handguard(G, ylim=6.9, side=int(os.environ.get('VAL_SIDE', '1'))):
    """цевьё «Вала» в модели снизу срезано наискось к стволу — опускаем низ до уровня у магазина: ровный низ, передний край отвесный"""
    ch = G.ext.get('handguard_default')
    if not ch: return
    P = np.vstack([c[0] for c in ch]); yb = P[:, 1].min()
    zb = np.arange(P[:, 2].min(), P[:, 2].max() + 0.5, 0.5)
    lo = np.array([P[(P[:, 2] >= z) & (P[:, 2] < z + 0.5), 1].min() if ((P[:, 2] >= z) & (P[:, 2] < z + 0.5)).any() else np.nan for z in zb])
    ok = ~np.isnan(lo); lo = np.interp(zb, zb[ok], lo[ok])
    out = []
    for c in ch:
        Q = c[0].copy(); m = np.interp(Q[:, 2], zb + 0.25, lo); sel = (Q[:, 1] < ylim) & (m < ylim - 0.05)
        t = (ylim - Q[sel, 1]) / (ylim - m[sel]); Q[sel, 1] = ylim - t * (ylim - yb)
        out.append((Q,) + tuple(c[1:]))
    if side:                                                       # одна сторона — зеркалом другой (в модели снизу у кольца с одного бока вырез)
        sym = []
        for P_, N_, U_, I_ in out:
            cx = P_[I_].mean(1)[:, 0]; keep = side * cx >= -0.02; mir = side * cx > 0.02
            sym.append((P_, N_, U_, I_[keep]))
            sym.append((P_ * [-1, 1, 1], N_ * [-1, 1, 1], U_, I_[mir][:, ::-1]))
        out = sym
    G.ext['handguard_default'] = out

def val():
    if not os.path.exists(VAL_GLTF): return val_traced()
    import gltf_gun
    S = 99.5 * VK * 0.979                             # масштаб подогнан к фото сбоку (длина 857 px)
    GX, GAX = -1.45, 0.8315                           # середина верха рукояти по длине, ось глушителя (glTF)
    AX = VY(V_BORE)
    class XF:
        R = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)
        def __call__(s, P): return np.c_[P[:, 2] * S, AX + (P[:, 1] - GAX) * S, VZ(352) - (P[:, 0] - GX) * S]
    xf = XF()
    SY = AX + (1.157 - GAX) * S                       # вершина мушки
    G = Gun(); skeleton(G, 'ak74m', SY)
    G.bones['iron_view']['pivot'] = [0, SY, 12.0]; G.bones['idle_view']['pivot'] = [3.3, SY + 1.16, 14.0]
    zm = VZ(352) - (4.39 - GX) * S
    for n, dz in (('muzzle_default', 0), ('muzzle_pos', -0.3), ('muzzle_flash', -1.0)): G.bones[n]['pivot'] = [0, AX, zm + dz]
    layout = {'M_externals': (0, 0, 2048), 'M_stock': (2048, 0, 1024), 'M_magazine': (3072, 0, 1024), 'M_internals': (2048, 1024, 1024)}
    G.ext, tex = gltf_gun.build(VAL_GLTF, _val_bone, xf, layout, 4096, 2048, skip=('M_springs', 'M_bullet'))
    G.ext_tex = tex
    _val_handguard(G)
    # точки модификаций и камеры экрана модификаций (Z) — под размеры «Вала»
    ZC = lambda x: VZ(352) - (x - GX) * S                                         # x glTF → z модели
    YC = lambda y: AX + (y - GAX) * S
    G.bones['scope_pos']['pivot'] = [0, YC(1.117) + 0.17, ZC(-0.75)]              # на крышке ствольной коробки
    G.bones['laser_pos']['pivot'] = [-0.2 * S + 0.2, YC(0.80), ZC(0.75)]           # слева на цевье
    G.bones['grip_pos']['pivot'] = [0, YC(0.43), ZC(0.75)]                         # под цевьём
    G.bones['stock_pos']['pivot'] = [0, YC(0.75), ZC(-1.80)]
    G.bones['shell']['pivot'] = [0.6, YC(0.95), ZC(-0.15)]
    zc = (ZC(-4.40) + ZC(4.39)) / 2
    for n, pv in (('refit_view', (27, 7.2, zc)), ('refit_scope_view', (10, YC(1.117) + 3, ZC(-0.75) + 7)),
                  ('refit_laser_view', (-7, 6.0, ZC(0.75) - 6.5)), ('refit_grip_view', (11, 5.5, ZC(0.75))),
                  ('refit_muzzle_view', (12, AX, ZC(4.39) - 9)), ('refit_stock_view', (12, 7, ZC(-3))),
                  ('refit_extended_mag_view', (8.5, 1.3, ZC(0.0) + 1))):
        G.bones[n]['pivot'] = list(pv)
    import val_anim; G.anims = val_anim.animations()
    gp = np.vstack([c[0] for c in G.ext['grip']]); add_hands(G, gp[:, 1].max(), gp[:, 2].min())
    set_shell(G, 'right')
    G.credit = '«AS Val» — Adrian Kozioł, CC BY 4.0 (sketchfab.com/3d-models/as-val-19866d2cb0bb45099185c93fee408f0a)'
    return G


def vss():
    G = Gun(); skeleton(G, 'ak74m'); receiver(G, 'wood'); suppressor(G, 'wood', 8.2, True); mag(G, 20)
    rp = G.rprism
    # деревянный скелетный приклад: гребень с щекой, нижняя планка от рукояти к носку, затыльник
    rp('stock_default', 'z', -0.82, 0.82, 7.55, 9.35, 5.7, 15.0, 'wood2', 0.7)
    rp('stock_default', 'z', -0.86, 0.86, 8.6, 9.55, 7.8, 13.6, 'wood', 0.45)       # щека
    n = 14
    for i in range(n):
        z0 = 5.0 + i * (10.0 / n); y = 2.0 + i * (1.0 / n)
        rp('stock_default', 'z', -0.7, 0.7, y, y + 1.15, z0, z0 + 10.0 / n + 0.05, 'wood2', 0.45)
    rp('stock_default', 'y', -0.84, 0.84, 6.6, 7.9, 1.8, 7.8, 'wood2', 0.5)          # перемычка у рукояти
    rp('stock_default', 'y', -0.82, 0.82, 14.4, 16.9, 2.6, 9.35, 'wood2', 0.6)      # затыльная часть
    rp('stock_default', 'y', -0.86, 0.86, 16.85, 17.3, 2.5, 9.45, 'rubber', 0.35)
    return G

# ================= иконки =================
# ---------------------------------------------------------------- готовые модели (Sketchfab, CC BY) — общий сборщик
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref')
# привязка: середина верха рукояти у образца анимаций TACZ (там же его руки)
GRIP_ANCHOR = {'tacz:ak74m': (4.18, 6.74), 'tacz:m4a1': (0.32, 7.06), 'tacz:aug': (-5.1, 6.91)}

def groza_clean(b):
    """«Гроза»: стереть синюю изоленту на рукояти и красную надпись «Б-25» (на обоих бортах)"""
    hsv = cv2.cvtColor(b, cv2.COLOR_BGR2HSV); H, S, V = cv2.split(hsv)
    blue = ((H > 90) & (H < 130) & (S > 70) & (V > 70)).astype(np.uint8)
    red = (((H < 9) | (H > 168)) & (S > 120) & (V > 90)).astype(np.uint8)
    keep = np.zeros_like(red)
    for x0, y0, x1, y1 in ((3900, 1700, 4096, 2420), (280, 1800, 600, 2450)):   # где написано «Б-25»
        keep[y0:y1, x0:x1] = 1
    m = (blue | (red & keep)) * 255
    m = cv2.dilate(m, np.ones((9, 9), np.uint8))
    src = b.copy()                                           # под лентой — только цвет рукояти: серое вокруг не затекает
    near = cv2.dilate(blue * 255, np.ones((61, 61), np.uint8)) > 0
    grip = near & (blue == 0) & (S > 70) & (V < 140) & ((H < 20) | (H > 160))
    med = np.median(b[grip], axis=0) if grip.any() else np.array([30, 30, 70])
    src[near & ~grip & (blue == 0)] = med
    b0 = b; b = src
    s = 4; small = cv2.resize(b, None, fx=1 / s, fy=1 / s, interpolation=cv2.INTER_AREA)
    ms = (cv2.resize(m, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_MAX if False else cv2.INTER_LINEAR) > 0).astype(np.uint8) * 255
    fill = cv2.inpaint(small, cv2.dilate(ms, np.ones((3, 3), np.uint8)), 12, cv2.INPAINT_TELEA)
    fill = cv2.resize(fill, (b.shape[1], b.shape[0]), interpolation=cv2.INTER_CUBIC)
    # вернуть мелкую фактуру: шум окрестности (разница с размытым) поверх заливки
    b = b0
    a = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 3)[..., None]
    out = b * (1 - a) + np.clip(fill.astype(np.float32), 0, 255) * a
    return np.clip(out, 0, 255).astype(np.uint8)

import gltf_gun; gltf_gun.TEXFIX['GrozaMat'] = groza_clean

def set_shell(G, side='right'):
    """кость shell — у окна выброса: right/left — на боку коробки у затвора, down — снизу коробки (Bren, MG 42, M249).
    Кости не зеркалятся: +x — левый бок игрока, поэтому правое окно — с минусом."""
    import anim_gen
    h = G.hand; z = h['grip_front_z'] - 3.5
    if 'bolt' in G.ext:
        lo, hi = anim_gen._bbox(G, 'bolt'); z = (lo[2] + hi[2]) / 2; y = (lo[1] + hi[1]) / 2
        top, hw = anim_gen._section(G, z); hw = max(hw, max(-lo[0], hi[0]))
    else:
        top, hw = anim_gen._section(G, z); y = (top if top is not None else G.bones['iron_view']['pivot'][1] - 1.5) - 0.9
    if side == 'down':
        low = [c[0][c[3]][:, :, 1].min() for b, chs in G.ext.items() if b not in ('mag_standard', 'grip') for c in chs
               if ((c[0][c[3]][:, :, 2].min(1) <= z + 0.4) & (c[0][c[3]][:, :, 2].max(1) >= z - 0.4)).any()]
        G.bones['shell']['pivot'] = [0, (min(low) if low else y - 1.5) - 0.2, z]
    else:
        G.bones['shell']['pivot'] = [(-1 if side == 'right' else 1) * (hw + 0.15), y, z]

def ready_gun(cfg):
    """с кэшем: ZG_CACHE=1 — брать готовые пушки из ~/.cache/zone_guns, ZG_REBUILD=gid,gid — эти пересобрать"""
    import pickle
    d = os.path.expanduser('~/.cache/zone_guns'); os.makedirs(d, exist_ok=True); f = os.path.join(d, cfg['dir'] + '.pkl')
    reb = os.environ.get('ZG_REBUILD', '').split(',')
    if os.environ.get('ZG_CACHE') and cfg['dir'] not in reb and os.path.exists(f):
        return pickle.load(open(f, 'rb'))
    G = _ready_gun(cfg)
    try: pickle.dump(G, open(f, 'wb'))
    except Exception as e: print('кэш не записан', cfg['dir'], e)
    return G

def eye_render(cfg, comps, xf, SY, xc, shift, ez, out='/tmp/eye_%s.png', W=360):
    """отладка: вид из глаза при прицеливании (красное — мушка, синее — целик, центр — крест)"""
    import cv2
    im = np.full((W, W, 3), 235, np.uint8); tris = []
    dropped = set(cfg.get('drop', [])) | set(cfg.get('gl', []))
    for i, (p_, t_) in enumerate(comps):
        if i in dropped: continue
        T = xf(p_['P'][p_['I'][t_]].reshape(-1, 3)).reshape(-1, 3, 3); T[:, :, 1] += shift.get(i, 0)
        col = (40, 40, 220) if i in (cfg.get('front') or []) else (220, 80, 40) if i in (cfg.get('rear') or []) else None
        for tri in T:
            d = ez - tri[:, 2]
            if d.min() < 0.3: continue
            tris.append((d.mean(), tri, d, col))
    tris.sort(key=lambda t: -t[0])
    f = W / 0.5
    for dm, tri, d, col in tris:
        q = np.stack([W / 2 + (tri[:, 0] - xc) / d * f, W / 2 - (tri[:, 1] - SY) / d * f], -1).astype(np.int32)
        c = col or (int(min(200, 60 + dm * 4)),) * 3
        cv2.fillConvexPoly(im, q, c)
    cv2.line(im, (W // 2 - 8, W // 2), (W // 2 + 8, W // 2), (0, 200, 0), 1); cv2.line(im, (W // 2, W // 2 - 8), (W // 2, W // 2 + 8), (0, 200, 0), 1)
    cv2.imwrite(out % cfg['dir'], im)

OLD_SINK = False      # True — как до 0.73: опускать всё, что выше линии (нужно только tools/unsink.py, чтобы узнать, что было опущено)
def align_sights(cfg, path, xf, zs):
    """мушка и целик на одной линии с центром экрана (туда летит пуля).
    Глаз — на вершине мушки; целик, если он выше линии и закрывает мушку, опускается (кусок целиком, не больше 1,2);
    у кольца (диоптра) середина отверстия ставится на линию. Возвращает (SY, x мушки, {кусок: сдвиг по y})."""
    import gltfload, gltf_gun
    g_, parts_ = gltfload.load(path); comps = [(p_, t_) for p_ in parts_ for t_ in gltf_gun.components(p_['P'], p_['I'])]
    V = {i: xf(comps[i][0]['P'][np.unique(comps[i][0]['I'][comps[i][1]])]) for i in set(cfg.get('front') or []) | set(cfg.get('rear') or []) if i < len(comps)}
    front = [i for i in cfg['front'] if i in V]
    F = np.vstack([V[i] for i in front])
    zl = F[:, 2].max() - F[:, 2].min()
    if zl > 3: F = F[F[:, 2] <= F[:, 2].min() + 0.35 * zl]         # мушка — часть длинного куска (затвор пистолета): только передняя треть
    Ft = F[F[:, 1] > F[:, 1].max() - 0.03]                          # верх мушки: середина верхней грани, а не её угол
    xc = float((Ft[:, 0].min() + Ft[:, 0].max()) / 2) if not cfg.get('front_x0') else 0.0
    if abs(xc) > 0.5: xc = float(np.median(F[:, 0]))              # вершина мушки сбоку (ушки) — тогда середина
    band = lambda P, w=0.1: P[np.abs(P[:, 0] - xc) < w]
    fb = band(F)
    yb = np.sort((fb if len(fb) else F)[:, 1]); top_ = float(yb[-1])
    yt = yb[yb > top_ - cfg.get('hood', 0 if cfg.get('kind') == 'pistol' else 0.8)]                      # мушка в кольце (намушник): вершина — под самым большим зазором вверху
    if len(yt) > 2:
        gaps = np.diff(yt); k = int(np.argmax(gaps))
        over = F[F[:, 1] > yt[k] + 0.5 * gaps[k]]                      # выше зазора должен быть намушник (широкий), а не сама мушка на ножке
        if gaps[k] > 0.12 and (OLD_SINK or np.ptp(over[:, 0]) > 0.22): top_ = float(yt[k])
        if os.environ.get("YTDBG"): print("yt", np.round(yt, 2).tolist())
    SY = top_ - cfg.get('post', 0.03)
    shift = {}
    rear = [i for i in (cfg.get('rear') or []) if i in V]
    if rear and cfg.get('sight') != 'over':
        y = np.sort(np.concatenate([band(V[i])[:, 1] for i in rear] + [np.zeros(0)]))
        if len(y) > 1:
            gaps = np.diff(y); k = int(np.argmax(gaps))
            if os.environ.get('GUNDBG'): print('целик y', round(float(y.min()), 2), round(float(y.max()), 2), 'щель', round(float(gaps[k]), 2), 'на', round(float(y[k]), 2), 'линия', round(SY, 2), 'точек', len(y))
            ring = gaps[k] > cfg.get('ring_gap', 0.12) and k < len(y) - 1 and abs(SY - (y[k] + y[k + 1]) / 2) <= cfg.get('ring_tol', 0.3)
            if ring:                                                # кольцо: середина отверстия — на линию (только чуть подвинуть)
                dy = min(0.0, SY - (y[k] + y[k + 1]) / 2)              # только вниз: поднятый целик висит в воздухе
            else:                                                   # прорезь/глухой целик: верх в середине — чуть ниже линии
                dy = min(0.0, SY - 0.04 - y.max())
            if abs(dy) > 0.01 and abs(dy) <= cfg.get('rear_shift_max', 1.2):
                shift = {i: dy + cfg.get('rear_extra', 0.0) for i in rear}
    # всё, что между глазом и мушкой закрывает её вершину (целик, не попавший в rear, крышка, планка) — опустить под линию
    ez = cfg.get('eye', zs.max() * 0.6); fz = float(F[:, 2].mean()); dF = ez - fz
    dropped = set(cfg.get('drop', [])) | set(cfg.get('gl', [])) | set(front)
    for i, (p_, t_) in enumerate(comps):
        if i in dropped or i in shift: continue
        T = xf(p_['P'][p_['I'][t_]].reshape(-1, 3)).reshape(-1, 3, 3)
        d = ez - T[:, :, 2]; ok = (d.min(1) > 0.3) & (d.max(1) < dF)
        if not ok.any(): continue
        U_ = (T[ok, :, 0] - xc) / d[ok]; V_ = (T[ok, :, 1] - SY) / d[ok]
        hit = False
        for u0_ in (-0.002, 0.0, 0.002):
            v0_ = -(cfg.get('post', 0.03) + cfg.get('post_show', 0.25)) / dF   # видно верх мушки на post_show
            e = [(np.roll(U_, -1, 1) - U_)[:, k] * (v0_ - V_[:, k]) - (np.roll(V_, -1, 1) - V_)[:, k] * (u0_ - U_[:, k]) for k in range(3)]
            if np.any(((e[0] >= 0) & (e[1] >= 0) & (e[2] >= 0)) | ((e[0] <= 0) & (e[1] <= 0) & (e[2] <= 0))): hit = True; break
        if not hit: continue
        P = T[ok].reshape(-1, 3); near = P[np.abs(P[:, 0] - xc) < 0.35]
        near = near if len(near) else P; k_ = np.argmax(near[:, 1])
        dy = (SY + v0_ * (ez - near[k_, 2])) - float(near[k_, 1])
        if -dy <= cfg.get('rear_shift_max', 1.2): shift[i] = dy
        elif os.environ.get('GUNDBG'): print(cfg['dir'], 'мушку закрывает кусок', i, 'выше на', round(-dy, 2))
    if not OLD_SINK:                                                   # деталей не опускаем никогда (тонут в пушке, тянут за собой ствол и колодку): поднимается мушка
        up = max([0.0] + [-v for v in shift.values()])
        if up > 0.01:
            if zl > 3: print(cfg['dir'], 'ВНИМАНИЕ: мушку закрывает деталь на', round(up, 2), '— мушка часть длинного куска, поправить руками')
            else: cfg['front_up'] = (float(F[:, 1].min()), up); SY += up; print(cfg['dir'], 'мушка выше на', round(up, 2))
        return SY, xc, {}
    # опустили кусок — всё, что стоит на нём (кроме прицельных), опускаем вместе с ним, иначе висит в воздухе
    BX = {}; gone_ = set(cfg.get('drop', [])) | set(cfg.get('gl', []))
    for i, (p_, t_) in enumerate(comps):
        if i in gone_: continue
        Q = xf(p_['P'][np.unique(p_['I'][t_])]); BX[i] = (Q.min(0), Q.max(0))
    fzr = [BX[i] for i in front if i in BX]
    if fzr:                                                            # намушник и всё у мушки не трогаем
        fz0 = min(b[0][2] for b in fzr) - 0.6; fz1 = max(b[1][2] for b in fzr) + 0.6
        fb = min(b[0][1] for b in fzr); fx0 = min(b[0][0] for b in fzr); fx1 = max(b[1][0] for b in fzr)
        holds = lambda i: BX[i][1][1] >= fb - 0.15 and BX[i][0][2] < fz1 - 0.6 and BX[i][1][2] > fz0 + 0.6 and BX[i][0][0] < fx1 and BX[i][1][0] > fx0
        shift = {i: v for i, v in shift.items() if i in rear or not ((BX[i][0][2] < fz1 and BX[i][1][2] > fz0 and BX[i][1][2] - BX[i][0][2] < 3.0) or holds(i))}
    for _ in range(4):
        add = {}
        for i, dy in shift.items():
            if i not in BX or dy >= 0: continue
            lo, hi = BX[i]
            for j, (lj, hj) in BX.items():
                if j in shift or j in add or j in front or j in rear: continue
                if lj[2] < hi[2] and hj[2] > lo[2] and lj[0] < hi[0] and hj[0] > lo[0] and lo[1] + 0.02 < lj[1] < hi[1] + 0.25: add[j] = dy
        if os.environ.get('GUNDBG') and add: print('следом опущены', sorted(add))
        if not add: break
        shift.update(add)
    if cfg.get('no_sight_shift'): shift = {i: v for i, v in shift.items() if i in rear}   # двигать только целик (диоптр на линию); планку/коробку — нет, иначе прицельные «летают»
    if os.environ.get('SIGHTDBG'): eye_render(cfg, comps, xf, SY, xc, shift, cfg.get('eye', zs.max() * 0.6))
    if os.environ.get('GUNDBG'): print(cfg['dir'], 'мушка', round(SY, 2), 'x', round(xc, 2), 'целик сдвиг', {k: round(v, 2) for k, v in shift.items()})
    return SY, xc, shift

def _box(c, sz, uv):
    """коробка (центр, размер) → (P, N, U, I) для G.ext; вся — одним тёмным текселем атласа"""
    c = np.asarray(c, float); h = np.asarray(sz, float) / 2; P, N, I = [], [], []
    for ax in range(3):
        for sg in (-1, 1):
            n = np.zeros(3); n[ax] = sg; u_, v_ = [a for a in range(3) if a != ax]
            q = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = c.copy(); p[ax] += sg * h[ax]; p[u_] += a * h[u_]; p[v_] += b * h[v_]; q.append(p)
            k = len(P); P += q; N += [n] * 4
            I += [[k, k + 1, k + 2], [k, k + 2, k + 3]] if sg > 0 else [[k, k + 2, k + 1], [k, k + 3, k + 2]]
    P = np.array(P); return P, np.array(N), np.tile(uv, (len(P), 1)), np.array(I)

def add_irons(G, cfg, zs):
    """свои целик-диоптр и мушка с ушками — для моделей, где прицельные сложены или их нет.
    cfg['irons'] = (z целика, z мушки) в системе меша (z — назад); высота — по верху планки под ними.
    Глаз (iron_view) — ровно на линии: центр отверстия целика = верх мушки."""
    import cv2
    pts = np.vstack([c[0] for b, cs in G.ext.items() for c in cs])
    L = np.ptp(pts[:, 2]); z0, z1 = pts[:, 2].min(), pts[:, 2].max()
    ir = cfg['irons']
    if isinstance(ir, str):                                                 # 'rail' — оба на планке, 'muzzle' — мушка у дула
        r0, r1 = G._rail_z; rz = r1 - 0.08 * (r1 - r0)
        fz = r0 + 0.04 * (r1 - r0) if ir == 'rail' else z0 + 0.05 * L
    else:
        rz, fz = [z1 - (px - 50) / 1500 * (z1 - z0) for px in ir]          # места — в пикселях вида сбоку (sideview, 50…1550 от приклада)
    def rail(z):
        m = (np.abs(pts[:, 2] - z) < 0.02 * L) & (np.abs(pts[:, 0]) < 0.02 * L)
        return float(pts[m, 1].max())
    A = G.ext_tex; g = cv2.blur(cv2.cvtColor(A[..., :3], cv2.COLOR_BGR2GRAY), (9, 9)); yy, xx = np.unravel_index(np.argmin(np.abs(g.astype(int) - 42)), g.shape)   # тёмно-серый воронёный, не чёрная дыра
    uv = np.array([(xx + 0.5) / A.shape[1], (yy + 0.5) / A.shape[0]])
    k = L / 100.0                                                      # 1 % длины пушки
    yf = rail(fz); top = yf + 4.2 * k                                  # мушка: основание, столбик, ушки
    zlo, zhi = min(fz, rz) + 2 * k, max(fz, rz) - 2 * k                # линия не должна упираться в коробку/крышку между ними
    mid = pts[(pts[:, 2] > zlo) & (pts[:, 2] < zhi) & (np.abs(pts[:, 0]) < 1.2 * k)]
    if len(mid): top = max(top, float(mid[:, 1].max()) + 0.9 * k)
    parts = [((0, yf + 0.6 * k, fz), (3.0 * k, 1.2 * k, 2.4 * k)), ((0, (yf + top) / 2, fz), (0.55 * k, top - yf, 0.55 * k))]
    for sx in (-1, 1): parts.append(((sx * 1.1 * k, (yf + top + 0.4 * k) / 2, fz), (0.4 * k, top + 0.4 * k - yf, 1.6 * k)))   # ушки до верха мушки
    yr = rail(rz); hc = top; hs = 1.9 * k; ow = 3.0 * k; d = 0.5 * k          # целик: рамка с отверстием по линии
    parts += [((0, yr + 0.6 * k, rz), (ow, 1.2 * k, 2.4 * k)),
              ((0, (yr + hc - hs / 2) / 2, rz), (ow, hc - hs / 2 - yr, d)),       # низ рамки до отверстия
              ((0, hc + hs / 2 + 0.6 * k, rz), (ow, 1.2 * k, d))]                  # верх
    for sx in (-1, 1): parts.append(((sx * (hs / 2 + (ow - hs) / 4), hc, rz), ((ow - hs) / 2, hs, d)))
    G.ext.setdefault('lower', [])
    for c, sz in parts:
        P, N, U, I = _box(c, sz, uv); G.ext['lower'].append((P, N, U, I))
    G.bones['iron_view']['pivot'] = [0, hc, G.bones['iron_view']['pivot'][2]]
    return hc


def settle(cfg, raw, xf, rshift):
    """ничего не висит в воздухе: мелкий кусок, который после сдвигов ни к чему не прикасается, опускаем на то, что под ним"""
    gone = set(cfg.get('drop', [])) | set(cfg.get('gl', []))
    B = {}
    for i, (lo, hi) in enumerate(raw):
        if i in gone: continue
        c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        Q = xf(c); Q[:, 1] += rshift.get(i, 0.0); B[i] = (Q.min(0), Q.max(0))
    allp = np.array([b for v in B.values() for b in v]); L = np.ptp(allp[:, 2]); e = 0.004 * L
    touch = lambda a, b: np.all(a[0] <= b[1] + e) and np.all(b[0] <= a[1] + e)
    out = dict(rshift)
    for i, bi in B.items():
        if np.ptp([bi[0][2], bi[1][2]]) > 0.08 * L or i in (cfg.get('front') or []) or i in (cfg.get('rear') or []): continue
        if any(touch(bi, bj) for j, bj in B.items() if j != i): continue
        below = [bj[1][1] for j, bj in B.items() if j != i and bj[1][1] <= bi[0][1] + e and bj[0][0] < bi[1][0] and bj[1][0] > bi[0][0] and bj[0][2] < bi[1][2] and bj[1][2] > bi[0][2]]
        if below:
            dy = max(below) - bi[0][1]
            if -0.6 < dy < 0: out[i] = out.get(i, 0.0) + dy
    return out


def sight_line(cfg, path, xf, SY, zs):
    """линия прицеливания по геометрии: узкий столбик (±0,08) по оси прицелов перед глазом.
    Целик-прорезь — дно прорези; кольцо (диоптр) — середина отверстия; ни целика, ни мушки — чуть выше всего на линии."""
    import gltfload, gltf_gun
    g_, parts_ = gltfload.load(path); comps = [(p_, t_) for p_ in parts_ for t_ in gltf_gun.components(p_['P'], p_['I'])]
    dropped = set(cfg.get('drop', [])) | set(cfg.get('gl', []))
    V = {i: xf(p_['P'][np.unique(p_['I'][t_])]) for i, (p_, t_) in enumerate(comps) if i not in dropped}
    sights = (cfg.get('front') or []) + (cfg.get('rear') or [])
    xc = float(np.mean([V[i][:, 0].mean() for i in sights if i in V])) if any(i in V for i in sights) else 0.0
    eye = cfg.get('eye', zs.max() * 0.6)
    band = lambda P: P[(np.abs(P[:, 0] - xc) < 0.08) & (P[:, 2] < eye - 1.5)]
    rear = [i for i in (cfg.get('rear') or []) if i in V]
    if rear and cfg.get('sight') == 'over':                       # целика нет (глухая ручка) — линия по верху целика
        return float(max(band(V[i])[:, 1].max() for i in rear if len(band(V[i]))) + 0.04)
    if rear:
        y = np.sort(np.concatenate([band(V[i])[:, 1] for i in rear] + [np.zeros(0)]))
        if len(y) > 1:
            gaps = np.diff(y); k = int(np.argmax(gaps))
            if gaps[k] > 0.12 and k < len(y) - 1: return float((y[k] + y[k + 1]) / 2)      # кольцо: середина отверстия
            return float(max(SY, y.max() + 0.02))                                           # прорезь: дно прорези (верх столбика)
    other = [band(P) for i, P in V.items() if i not in (cfg.get('front') or [])]
    other = [P[:, 1] for P in other if len(P)]
    if other: SY = max(SY, float(max(o.max() for o in other)) + 0.06)
    return SY

def _ready_gun(cfg):
    """cfg: dir, fwd ('+x'…), up ('+y'), mm (длина), grip/mag/bolt/stock/front/rear — номера кусков (см. /tmp/sideview.py),
    anim — образец анимаций TACZ, eye — z глаза при прицеливании, credit"""
    import gltf_gun
    path = os.path.join(REF, cfg['dir'], 'scene.gltf')
    if not os.path.exists(path): return None
    boxes = gltf_gun.comp_boxes(path); raw = boxes
    if cfg.get('px') or cfg.get('grip_px'):                      # разметка прямоугольниками по картинке sideview (1500 px на длину, поля 50/40)
        ia = 'xyz'.index(cfg['fwd'][1]); iu = 'xyz'.index(cfg['up'][1])
        import gltfload as gl_
        g_, parts_ = gl_.load(path); A_ = np.vstack([p_['P'] for p_ in parts_]); lo_, hi_ = A_.min(0), A_.max(0); Sp = 1500 / (hi_[ia] - lo_[ia])
        add = {}
        for role, x0, y0, x1, y1 in cfg.get('px', []):
            for k, (a, b) in enumerate(boxes):
                ax0, ax1 = 50 + (a[ia] - lo_[ia]) * Sp, 50 + (b[ia] - lo_[ia]) * Sp
                ay0, ay1 = 40 + (hi_[iu] - b[iu]) * Sp, 40 + (hi_[iu] - a[iu]) * Sp
                cx, cy = (ax0 + ax1) / 2, (ay0 + ay1) / 2      # центр в рамке, а сам кусок не больше двух рамок (крупное не цепляется)
                if x0 <= cx <= x1 and y0 <= cy <= y1 and ax1 - ax0 <= 2 * (x1 - x0) + 30 and ay1 - ay0 <= 2 * (y1 - y0) + 30:
                    add.setdefault(role, []).append(k)
        cfg = dict(cfg, **{r: list(cfg.get(r, []) or []) + v for r, v in add.items()})
        if cfg.get('keep'): cfg = dict(cfg, drop=[k for k in cfg.get('drop', []) if k not in cfg['keep']])   # рамка зацепила нужное
        if cfg.get('grip_px'):                                   # верх рукояти, точка на картинке → (вдоль ствола, вверх) в glTF
            sgn = -1 if cfg['fwd'][0] == '-' else 1; x_, y_ = cfg['grip_px']
            cfg = dict(cfg, grip_pt=(sgn * (lo_[ia] + (x_ - 50) / Sp), hi_[iu] - (y_ - 40) / Sp))
    ax = lambda s: np.array([1.0 if s[1] == c else 0.0 for c in 'xyz']) * (1 if s[0] == '+' else -1)
    F, U = ax(cfg['fwd']), ax(cfg['up']); Rt = np.cross(F, U)
    Lv = np.eye(3)
    if cfg.get('level'):                                         # выровнять наклонённую модель по стволу
        import gltfload
        g_, parts_ = gltfload.load(path); pts = []; k_ = 0
        for p_ in parts_:
            for tris in gltf_gun.components(p_['P'], p_['I']):
                if k_ in cfg['level']: pts.append(p_['P'][np.unique(p_['I'][tris])])
                k_ += 1
        Q = np.vstack(pts); Q = Q - Q.mean(0); d = np.linalg.svd(Q, full_matrices=False)[2][0]
        if d @ F < 0: d = -d
        ang = math.atan2(d @ U, d @ F); c_, s_ = math.cos(-ang), math.sin(-ang)
        K = np.array([[0, -Rt[2], Rt[1]], [Rt[2], 0, -Rt[0]], [-Rt[1], Rt[0], 0]])
        Lv = np.eye(3) + s_ * K + (1 - c_) * K @ K                          # Родриг: поворот вокруг Rt
        boxes = [tuple(np.sort(np.array([b0, b1]) @ Lv.T, axis=0)) for b0, b1 in boxes]
    allb = np.array([b for bb in boxes for b in bb]); fl = allb @ F; L = fl.max() - fl.min()
    S = cfg['mm'] * VK / L
    gz, gy = GRIP_ANCHOR[cfg['anim']]
    if 'grip_pt' in cfg: f0, u0 = cfg['grip_pt']                  # (вдоль ствола, вверх) в координатах glTF
    else:
        gl = np.vstack([boxes[i][0] for i in cfg['grip']] + [boxes[i][1] for i in cfg['grip']])
        f0 = ((gl @ F).min() + (gl @ F).max()) / 2; u0 = (gl @ U).max()
    class XF:
        R = np.array([Rt, U, -F]) @ Lv
        def __call__(s, P):
            P = P @ Lv.T
            return np.c_[(P @ Rt - r0) * S, gy + (P @ U - u0) * S, gz - (P @ F - f0) * S]
    r0 = 0.0
    if cfg.get('center'):                                         # модель сдвинута вбок: ось — по рукояти, иначе по середине оставшихся кусков
        dropped = set(cfg.get('drop', [])) | set(cfg.get('gl', []))
        ids = [i for i in (cfg.get('grip') or []) if i < len(raw)] or [i for i in range(len(raw)) if i not in dropped]
        pr = np.array([np.array([raw[i][0], raw[i][1]]) @ Lv.T @ Rt for i in ids])
        r0 = (pr.min() + pr.max()) / 2
    xf = XF()
    def pt(i, which):                                    # точка куска в координатах модели
        lo, hi = raw[i]; c = (lo + hi) / 2
        return xf(np.array([c]))[0] if which == 'c' else xf(np.array([hi if (hi @ U) > (lo @ U) else lo]))[0]
    top = lambda ids: max(xf(np.vstack([raw[i][0], raw[i][1]]))[:, 1].max() for i in ids)
    rawb = np.array([b for bb in raw for b in bb]); zs = xf(rawb)[:, 2]; ys = xf(rawb)[:, 1]
    SY = top(cfg['front']) - cfg.get('post', 0.05) if cfg.get('front') else 0
    if cfg.get('sight_center'): SY = np.mean([pt(i, 'c')[1] for i in cfg['sight_center']])
    if 'notch' in cfg: SY = max(SY, top(cfg['rear']) - cfg['notch'])         # прорезь целика выше мушки
    if 'sy_rail' in cfg: SY = top(cfg['rail']) + cfg['sy_rail']             # мушки и целика нет — линия над планкой (поставить складные — потом)
    rshift = {}; xfront = None
    if cfg.get('auto_sy') and cfg.get('front') and 'sy_rail' not in cfg and cfg.get('sight') != 'over':
        SY, xfront, rshift = align_sights(cfg, path, xf, zs)      # глаз на вершине мушки, целик под линию
    if rshift: rshift = settle(cfg, raw, xf, rshift)              # мелочь, оставшаяся без опоры после сдвигов, — на место
    elif cfg.get('auto_sy'):                                      # мушки нет — высота глаза по самой модели (см. sight_line)
        SY = sight_line(cfg, path, xf, SY, zs)
    if os.environ.get('GUNDBG'): print(cfg['dir'], 'SY', round(SY, 2))
    AXIS = np.mean([pt(i, 'c')[1] for i in cfg['barrel']]) if 'axis_u' not in cfg else gy + (cfg['axis_u'] - u0) * S
    G = Gun(); skeleton(G, 'ak74m', SY)
    sx = [pt(i, 'c')[0] for i in (cfg.get('front') or []) + (cfg.get('rear') or [])] or [pt(i, 'c')[0] for i in cfg.get('sight_center', [])]
    eye_x = -float(np.mean(sx)) if sx else 0.0                     # меши потом зеркалятся по x, кости — нет
    if xfront is not None: eye_x = -xfront                         # глаз — ровно над мушкой
    if cfg.get('kind') == 'pistol':                               # пистолет на вытянутых руках: глаз ~11 позади затвора (как у TACZ Glock)
        eye = cfg.get('eye', zs.max() + 11)
        G.bones['iron_view']['pivot'] = [eye_x, SY + cfg.get('sy_add', 0.0), eye]
        G.bones['idle_view']['pivot'] = [1.0, SY + 2.3, eye - 0.5]
    else:
        G.bones['iron_view']['pivot'] = [eye_x, SY, cfg.get('eye', zs.max() * 0.6)]
        G.bones['idle_view']['pivot'] = [3.3, SY + 1.16 + cfg.get('idle_up', 0), cfg.get('eye', zs.max() * 0.6) + 2 + cfg.get('idle_back', 0)]
    zm = zs.min()
    for n, dz in (('muzzle_default', 0.3), ('muzzle_pos', 0), ('muzzle_flash', -0.6)): G.bones[n]['pivot'] = [0, AXIS, zm + dz]
    rl = cfg.get('rail') or cfg.get('rear') or cfg.get('front')    # нет планки — прицел над целиком, нет и его — над мушкой
    rail_y = top(rl); rz = np.mean([pt(i, 'c')[2] for i in rl])
    G._rail_z = (min(xf(np.vstack([raw[i][0], raw[i][1]]))[:, 2].min() for i in rl), max(xf(np.vstack([raw[i][0], raw[i][1]]))[:, 2].max() for i in rl))
    G.bones['scope_pos']['pivot'] = [0, rail_y + 0.05, rz]
    G.bones['laser_pos']['pivot'] = [-1.0, AXIS - 0.3, zm * 0.45]
    G.bones['shell']['pivot'] = [0.6, AXIS + 0.4, gz - 4]
    zc, yc = (zs.max() + zs.min()) / 2, (ys.max() + ys.min()) / 2; Lm = zs.max() - zs.min()
    for n, pv in (('refit_view', (Lm * 0.72, yc, zc)), ('refit_scope_view', (10, rail_y + 3, rz + 7)), ('refit_laser_view', (-7, AXIS - 1, zm * 0.45 - 6.5)),
                  ('refit_muzzle_view', (12, AXIS, zm - 9)), ('refit_grip_view', (11, AXIS - 2, zm * 0.45))):
        G.bones[n]['pivot'] = list(pv)
    if cfg.get('drop_box'):
        u_, f0_, f1_ = cfg['drop_box']
        cfg = dict(cfg, drop=list(cfg.get('drop', [])) + [i for i, (lo, hi) in enumerate(raw) if ((lo + hi) / 2) @ U > u_ and f0_ < ((lo + hi) / 2) @ F < f1_])
    if cfg.get('mag_box'):                                       # магазин целиком: всё ниже u между f0 и f1 (патроны в окнах и т. п.)
        u_, f0_, f1_ = cfg['mag_box']
        cfg = dict(cfg, mag=list(cfg.get('mag', [])) + [i for i, (lo, hi) in enumerate(raw) if ((lo + hi) / 2) @ U < u_ and f0_ < ((lo + hi) / 2) @ F < f1_])
    if cfg.get('gl'): cfg = dict(cfg, drop=list(cfg.get('drop', [])) + list(cfg['gl']))   # подствольный гранатомёт — потом отдельной модификацией
    for key in cfg.get('absorb', ()):                            # мелочь внутри габаритов указанных кусков — туда же
        ids = list(cfg.get(key, []))
        if not ids: continue
        blo = np.min([raw[i][0] for i in ids], 0) - 1e-3; bhi = np.max([raw[i][1] for i in ids], 0) + 1e-3
        cfg = dict(cfg, **{key: ids + [i for i, (lo, hi) in enumerate(raw) if i not in ids and np.all(lo >= blo) and np.all(hi <= bhi)]})
    bones = {i: None for i in cfg.get('drop', [])}
    for key, bone in (('mag', 'mag_standard'), ('bolt', 'bolt'), ('stock', 'stock_default'), ('grip', 'grip'), ('cover', 'cover')):
        for i in cfg.get(key, []): bones[i] = bone
    mats = list(cfg['mats']); n_ = len(mats)
    texd = os.path.join(REF, cfg['dir'], 'textures')
    gltf_gun.load_texmap(path); textured = [m for m in mats if gltf_gun.find_tex(texd, m)]
    if n_ <= 2: layout = {m: (2048 * j, 0, 2048) for j, m in enumerate(mats)}; Wt, Ht = 2048 * n_, 2048
    elif textured:                                                 # несколько картинок: клетки по 1024 (до 4) или 512
        sz = 1024 if n_ <= 4 else 512; per = 2048 // sz
        layout = {m: (sz * (j % per), sz * (j // per), sz) for j, m in enumerate(mats)}; Wt, Ht = 2048, sz * ((n_ + per - 1) // per)
    elif cfg.get('recolor') and n_ <= 16:                          # перекрас: клетки по 512 — потёртости видно
        layout = {m: (512 * (j % 4), 512 * (j // 4), 512) for j, m in enumerate(mats)}; Wt, Ht = 2048, 512 * ((n_ + 3) // 4)
    else:                                                          # много материалов (часто — просто цвета): сетка 4×4 по 256
        layout = {m: (256 * (j % 8), 256 * (j // 8), 256) for j, m in enumerate(mats)}; Wt, Ht = 2048, 256 * ((n_ + 7) // 8)
    cur = [None]
    def bone_of(i):
        cur[0] = i; return bones.get(i, 'lower') if i not in cfg.get('drop', []) else None
    def xf_s(P):                                                   # сдвиг отдельных кусков (целик под линию прицела)
        out = xf(P)
        if cur[0] in rshift: out = out.copy(); out[:, 1] += rshift[cur[0]]
        if cfg.get('front_up') and cur[0] in cfg['front']: y0, up = cfg['front_up']; out = out.copy(); h = SY - up - y0; out[:, 1] += up * np.clip((out[:, 1] - y0) / max(h * .6, .05), 0, 1)      # вытянуть основание мушки
        k_ = cfg.get('shrink', {}).get(cur[0])
        if k_: c_ = (out.min(0) + out.max(0)) / 2; out = c_ + (out - c_) * np.array(k_ if isinstance(k_, tuple) else (k_,) * 3)   # кусок меньше: (вбок, вверх, вдоль)
        return xf_s.last(out)
    xf_s.last = lambda o: o; xf_s.R = xf.R
    if cfg.get('layout'): layout = cfg['layout']; Wt, Ht = cfg['atlas_wh']       # своя раскладка (общие картинки — одна клетка, без ужатия)
    gltf_gun.WORN.clear()
    if cfg.get('recolor'): gltf_gun.WORN.update(on=True, metal_dark=cfg.get('metal_dark', 0.45), colors=cfg.get('mat_color', {}))   # потёртые материалы вместо заливок
    G.ext, G.ext_tex = gltf_gun.build_comps(path, bone_of, xf_s, layout, Wt, Ht, cut=cfg.get('cut'), uvfix=cfg.get('uvfix'))
    gltf_gun.WORN.clear()
    for (x0, x1, y0, y1, z0, z1, uv, bone) in cfg.get('plate', []):   # заглушка (низ цевья без планки): коробка в координатах glTF, цвет — тексель атласа
        Cn = xf(np.array([[a, b, c] for a in (x0, x1) for b in (y0, y1) for c in (z0, z1)], float))
        G.ext.setdefault(bone, []).append(_box((Cn.min(0) + Cn.max(0)) / 2, Cn.max(0) - Cn.min(0), np.array(uv, float)))
    if cfg.get('irons'): add_irons(G, cfg, zs)                     # свои прицельные (сложенные из модели убраны)
    if 'cover' in G.ext:                                           # крышка коробки открывается вверх на шарнире у переднего края
        C = np.vstack([c[0] for c in G.ext['cover']]); G.bones['cover']['pivot'] = [0, float(C[:, 1].min()), float(C[:, 2].min())]
    G.credit = cfg['credit']
    G.xf_off = xf(np.zeros((1, 3)))[0]; G.xf_lin = (xf(np.eye(3)) - G.xf_off).T     # статичный glTF → меш (для анимаций из glTF)
    G.action = cfg.get('action', '')                               # pump / bolt — затвор после выстрела вручную
    if 'grip' in G.ext and not cfg.get('grip_pt'):
        gp = np.vstack([c[0] for c in G.ext['grip']]); add_hands(G, gp[:, 1].max(), gp[:, 2].min(), cfg.get('lh_dz', 12.6), cfg.get('kind', 'under'))
    else: add_hands(G, gy, gz - 1.2, cfg.get('lh_dz', 12.6), cfg.get('kind', 'under'))
    set_shell(G, cfg.get('eject_side', 'right'))
    if cfg.get('gltf_anim'):                                     # свои анимации модели (части оружия), руки — наши
        import gltf_anim; gltf_anim.apply(G, path, cfg['gltf_anim'])
    return G



def snd(name, silenced=False, file=None):
    pre = f'tacz:{name}/{file or name}'
    return {'shoot': pre + ('_silence' if silenced else '_shoot'), 'shoot_3p': pre + ('_silence_3p' if silenced else '_shoot_3p'),
            'silence': pre + '_silence', 'silence_3p': pre + '_silence_3p', 'draw': pre + '_draw', 'put_away': pre + '_put_away',
            'dry_fire': 'tacz:dry_fire', 'fire_select': 'tacz:fire_select', 'head_hit': 'tacz:head_hit', 'flesh_hit': 'tacz:flesh_hit', 'kill': 'tacz:kill',
            'melee_push': 'tacz:melee_stock/melee_stock_01', 'melee_stock': 'tacz:melee_stock/melee_stock_02'}

READY = {
    'vss': dict(dir='vss', fwd='+x', up='+y', mm=894, shrink={43: (0.89, 1.0, 1.0)}, grip=[], grip_pt=(-1.26, -0.43), mag=[55], bolt=[54], stock=[50], front=[48, 49], rear=[46, 47], barrel=[57],
                anim='tacz:ak74m', mats=['None'], eye=13.0, post=0.08, notch=0.3,
                credit='«VSS Vintorez» — Artem Goyko, CC BY 4.0 (sketchfab.com/3d-models/18e1f60286d346728f650984f4ae70aa)'),
    'lr300': dict(dir='lr300', fwd='-z', up='+y', mm=876, grip=[38], mag=[35], bolt=[48], stock=[39, 40, 45, 43, 44], front=[20, 21], rear=[1, 2, 3, 4, 5, 6, 7, 8],
                  rail=[69], barrel=[36], anim='tacz:m4a1', mats=['LR_300_1', 'LR_300_2'], eye=11.0, post=0.1,
                  credit='«LR-300 ML-A» — Icaro Arrigoni, CC BY 4.0 (sketchfab.com/3d-models/ac375d2498bd4a59a23a878312b6ac43)'),
    'groza': dict(dir='groza', fwd='+z', up='+y', mm=720, grip=[0], mag=[9], bolt=[29], stock=[17], front=[64], rear=[65, 48], barrel=[24, 4], drop=[72, 73],   # 73 — скрепка на боку
                  anim='tacz:aug', mats=['GrozaMat'], eye=11.0, post=0.15, notch=0.35, lh_dz=9.0,
                  credit='«OC-14 GROZA» — Vlasov Daniil, CC BY 4.0 (sketchfab.com/3d-models/237825414bd341e798a0a09321935e60)'),
}

READY.update({
    'sgauss': dict(dir='sgauss', idle_up=0.6, idle_back=1, fwd='+z', up='+y', mm=1300, grip=[192], mag=[117], stock=[206, 94], front=[172], rear=[], rail=[9], drop_box=(2.0, -1.8, 1.6), post=0.1,
                   barrel=[116], anim='tacz:ak74m', mats=['base', 'coil', 'glass'], eye=14.0,
                   credit='«STALKER Gauss Rifle» — badams3D, CC BY 4.0 (sketchfab.com/3d-models/d047d4fa034b4f7c9f4ae58960d159ae)'),
    'pkp': dict(dir='pkp', kind='belt', eject_side='left', idle_up=1.2, idle_back=2, fwd='+z', up='+y', mm=1155, grip=[66], mag=[19, 20, 14, 9, 8, 62, 10, 0, 1, 2, 3, 4, 5, 6, 7, 11, 12, 13, 15, 16, 17, 18], stock=[74], front=[56], rear=[64], post=0.1,
                barrel=[73], rail=[41], drop=[33, 34, 35, 32, 28], drop_box=(4.9, -7.3, -3.0), anim='tacz:ak74m', mats=['blinn1'], eye=12.0,
                credit='«PKP_pecheneg» — chipmunkman, CC BY 4.0 (sketchfab.com/3d-models/ee7b308b1a7d45479776aa1ca57faf0f)'),
    'bren': dict(dir='bren', kind='top', eject_side='down', idle_up=1.0, idle_back=2, fwd='-x', up='+y', mm=1156, grip=[40], mag=[28, 29], stock=[47, 53, 49, 50, 51], front=[2], rear=[45, 46], barrel=[0],
                 level=[0], drop=[13, 9, 14, 5, 12], anim='tacz:ak74m', mats=['14_-_Default'], eye=12.0, post=0.05,
                 credit='«Bren Mk1 LMG» — maximiliaanmaene, CC BY 4.0 (sketchfab.com/3d-models/df74f7e3720d469e8bf425407e7ddc34)'),
    'mg42': dict(dir='mg42', kind='belt', eject_side='down', idle_up=1.0, idle_back=2, fwd='+x', up='+y', mm=1220, grip=[12], mag=[7, 17, 18, 19, 20, 34, 35, 36, 37, 38, 39, 64], stock=[6], front=[15], rear=[63], barrel=[2], anim='tacz:ak74m',
                 mats=['checker1k', 'checker2k'], eye=12.0, post=0.05,
                 credit='«MG42» — AxelK, CC BY 4.0 (sketchfab.com/3d-models/f00a231e6fd046ecb4defb48c8dcd817)'),
    'm249': dict(dir='m249', kind='belt', eject_side='down', idle_up=1.2, idle_back=2, fwd='-y', up='-z', mm=1038, grip=[5], mag=[125, 182, 126, 127] + list(range(146, 182)), stock=[3, 74], front=[15], rear=[85], barrel=[82], anim='tacz:ak74m',
                 mats=['Material'] + ['Material.%03d' % i for i in range(1, 15)], eye=12.0, post=0.05,
                 credit='«Low-Poly M249 SAW» — TastyTony, CC BY 4.0 (sketchfab.com/3d-models/76011c365636451c90a8e3a46c2d8ca5)'),
})

def gauss_gun():
    """«Изделие № 62» — своя модель (mk + gauss.py)"""
    import gauss
    M, tex = gauss.build()
    G = Gun(); skeleton(G, 'ak74m', gauss.SY)
    G.bones['iron_view']['pivot'] = [0, gauss.SY, 13.0]; G.bones['idle_view']['pivot'] = [3.3, gauss.SY + 1.16, 15.0]
    for n, z in (('muzzle_default', -29.4), ('muzzle_pos', -29.6), ('muzzle_flash', -30.2)): G.bones[n]['pivot'] = [0, gauss.AX, z]
    G.bones['scope_pos']['pivot'] = [0, 9.47, 0.5]
    G.bones['laser_pos']['pivot'] = [-1.1, 7.4, -3.0]
    G.bones['shell']['pivot'] = [0.6, 8.4, -2.0]
    for n, pv in (('refit_view', (34, 7.0, -5.0)), ('refit_scope_view', (10, 13.2, 8.0)), ('refit_laser_view', (-7, 6.5, -9.5)),
                  ('refit_muzzle_view', (12, 7.4, -36))):
        G.bones[n]['pivot'] = list(pv)
    for k in range(7):                                             # кости дуг на катушках и сгустка (видны только при выстреле)
        z0 = -26.2 + k * 2.75; G.bone('arc%d' % k, 'barrel', (0, gauss.AX, z0 + 0.875))
        for v in 'ab': G.bone('arc%d%s_illuminated' % (k, v), 'arc%d' % k, (0, gauss.AX, z0 + 0.875))   # два варианта — мерцание
    G.bone('bolt_fx', 'barrel', (0, gauss.AX, -28.6)); G.bone('rail_fx', 'barrel', (0, gauss.AX, -17))
    G.bone('boltfx_illuminated', 'bolt_fx', (0, gauss.AX, -28.6)); G.bone('railfx_illuminated', 'rail_fx', (0, gauss.AX, -17))
    import gauss_anim; G.anims = gauss_anim.animations()
    for p in M.parts:                                              # светящиеся детали (стрелка, полосы батареи, канал) — без освещения
        if p['mat'] == 'glow' and not p['bone'].endswith('_illuminated'):
            nb = p['bone'] + '_glow_illuminated'
            if nb not in G.bones: G.bone(nb, p['bone'], (0, 0, 0))
            p['bone'] = nb
    G.ext = mk.chunks(M); G.ext_tex = tex
    for b, ch in M.fx.items(): G.ext.setdefault(b, []).extend(ch)
    import gauss_anim                                              # вспышки лежат в модели на OFF ниже — без выстрела их не видно нигде
    for b in list(G.ext):                                          # (на земле, в руках у других, в меню), выстрел поднимает их на место
        if b.startswith('arc') or b.startswith(('bolt_fx', 'rail_fx', 'boltfx', 'railfx')):
            G.ext[b] = [(c[0] - [0, gauss_anim.OFF, 0],) + tuple(c[1:]) for c in G.ext[b]]
    gp = np.vstack([c[0] for c in G.ext['grip']]); add_hands(G, gp[:, 1].max(), gp[:, 2].min(), lh_dz=13.5)
    return G

READY.update({   # партия 2: штатный вид, навесное снято (прицелы, ЛЦУ, рукоятки, глушители); подствольный гранатомёт — в gl (потом модификацией)
    'ak74m': dict(dir='ak74m', fwd='+z', up='+y', mm=943, grip=[6], mag=[45, 46], stock=[7, 22, 26], front=[25], rear=[4, 23], barrel=[0, 10], bolt=[11],
                  anim='tacz:ak74m', mats=['Scene_-_Root'], credit='«AK-74M» — Igor Pakov, CC BY 4.0 (sketchfab.com/3d-models/677e001779844eb785b1695ae01e00bf)'),
    'an94': dict(dir='an94', fwd='+x', up='+y', mm=943, grip=[9], mag=[33, 43], stock=[23, 24, 25, 26], front=[16, 32], rear=[], rail=[0], barrel=[13],
                 drop=[4, 10, 39, 40, 41, 42, 44], anim='tacz:ak74m', mats=['material', 'AN-magazine'],
                 credit='«AN-94 with scope» — duyvl12, CC BY 4.0 (sketchfab.com/3d-models/b179411a2c0e40bead03d17868f53585)'),
    'rpk': dict(dir='rpk', fwd='-z', up='+y', mm=1040, grip=[1], mag=[59, 60], stock=[58, 64], front=[8, 26], rear=[2, 15], barrel=[56],
                anim='tacz:ak74m', mats=['RPKS'], credit='«RPK» — Homie, CC BY 4.0 (sketchfab.com/3d-models/6e35e0e2bf6b41899436a63e4c493d11)'),
    'sg550': dict(dir='sg550', fwd='+x', up='+y', mm=998, grip=[35], mag=[51, 52, 53, 54, 55], stock=[45, 46, 47], front=[21, 23, 24, 25, 26, 27], rear=[3, 5, 6],
                  barrel=[33], drop=list(range(56, 67)), anim='tacz:ak74m',
                  mats=['anodised_aluminium', 'tritium', 'dark_olive_brown', 'resin', 'polyamide', 'dark_brown', 'brass', 'copper', 'aluminium'],
                  credit='«low-poly SIG SG-550» — D_U, CC BY 4.0 (sketchfab.com/3d-models/b3d1a00822d848f0b091ad4805918de8)'),
    'l85a1': dict(dir='l85a1', fwd='+x', up='+y', mm=785, grip=[49], mag=[13], stock=[35, 47], front=[33], rear=[32], barrel=[31], bolt=[50],
                  drop=list(range(0, 13)) + [15], sight='over', anim='tacz:ak74m', mats=['brass', 'copper', 'h-190', 'polymer', 'olive_green', 'stell'],
                  credit='«low-poly L85A1» — D_U, CC BY 4.0 (sketchfab.com/3d-models/64ad08c4615c4b1982cb14496ed9c07a)'),
    'm4a1': dict(dir='m4a1', fwd='+z', up='+y', mm=840, grip=[], grip_pt=(-1.125, 0.124), mag=[8], stock=[4, 7, 13, 16], rail=[22], sy_rail=0.6, barrel=[20],
                 anim='tacz:ak74m', mats=['final_gun.002_Baked'],
                 credit='«M4A1 rifle» — Tymon Kasprzak, CC BY 4.0 (sketchfab.com/3d-models/8094386874c84ef395844b3e38a9e790)'),
    'g36': dict(dir='g36', fwd='+z', up='+y', mm=999, grip=[40], mag=[43], stock=[11, 37, 58], front=[20], rail=[38], barrel=[18], bolt=[21],
                drop=[17, 19, 23, 25, 33, 44, 50], gl=[5, 6, 7, 8, 9, 16, 22, 24, 27, 28, 30, 31, 34, 35, 36, 48, 49, 52, 53, 54],
                anim='tacz:ak74m', mats=['material'], credit='«G36» — Siedh, CC BY 4.0 (sketchfab.com/3d-models/2700edb07df64df094253fd60821396a)'),
    'hk416': dict(dir='hk416', fwd='+x', up='+y', mm=900, grip=[148], mag=[149, 150], stock=[139, 140, 141], rail=[5], sy_rail=0.6, barrel=[138],
                  drop=list(range(95, 114)) + list(range(119, 133)), anim='tacz:ak74m',
                  mats=['dao_gui', 'ji_guang', 'miao_zhun_jing', 'qiang_guan', 'wei_bu', 'zhong_bu'],
                  credit='«HK416» — tzq7, CC BY 4.0 (sketchfab.com/3d-models/328c8274c1e1473d9baff4c14a0a6d47)'),
    'aug': dict(dir='aug', fwd='+x', up='+y', mm=790, grip=[], grip_pt=(-0.05, 0.07), mag=[98, 108], rail=[40], sy_rail=0.6, barrel=[105], bolt=[76],
                drop=[1, 92, 109, 120, 121, 122, 123, 124], anim='tacz:ak74m', mats=['Material__4', 'Material__101', 'Material__3', 'Material__5'], lh_dz=9.0,
                credit='«Steyr AUG» — quick_loop, CC BY 4.0 (sketchfab.com/3d-models/5d6189495ac4406f82eca848bbb6fa95)'),
    'scarl': dict(dir='scarl', fwd='+z', up='+y', mm=889, grip=[36], mag=[], mag_box=(-0.15, -0.2, 0.4), stock=[29, 30, 31, 98, 99], front=[91], rear=list(range(78, 91)),
                  barrel=[14, 16], bolt=[7], drop=list(range(47, 78)) + list(range(133, 142)) + [61, 93, 94, 95, 96], anim='tacz:ak74m',
                  mats=['main', 'priklad', 'ruchka', 'modul', 'Glass_2.4'],
                  credit='«FN-SCAR L» — wertat, CC BY 4.0 (sketchfab.com/3d-models/5951c446c76343e2a03bee582881e417)'),
    'scarh': dict(dir='scarh', fwd='-z', up='+y', mm=997, grip=[47], mag=[46, 49], stock=[0, 13, 45, 62], rail=[12], sy_rail=0.6, barrel=[72], bolt=[75],
                  drop=[19, 21, 25, 51, 53, 54, 55, 58, 59, 60, 61, 69, 76], anim='tacz:ak74m',
                  mats=['detailinitialShadingGroup', 'lowpolyinitialShadingGroup'],
                  credit='«FN SCAR-H» — Alex_Z, CC BY 4.0 (sketchfab.com/3d-models/ba1c338e87fa45c99be0baef5aa8ccd7)'),
    'beretta': dict(dir='beretta', fwd='+x', up='+y', mm=217, grip=[0], mag=[1], bolt=[31], front=[31], post=0.05, rail=[31], barrel=[31], kind='pistol',
                    drop=list(range(4, 30)), anim='tacz:ak74m', mats=['h-190', 'polymer', 'brass', 'copper', 'material', 'tritium'],
                    credit='«low-poly Beretta 92FS» — D_U, CC BY 4.0 (sketchfab.com/3d-models/587075dd58aa41d583d70d942af1d100)'),
    'usp': dict(dir='usp', fwd='+z', up='+y', mm=194, grip=[], grip_pt=(-2.32, 1.29), mag=[], front=[0], post=0.1, rail=[0], barrel=[0], axis_u=2.1, kind='pistol',
                anim='tacz:ak74m', mats=['Scene_-_Root'], credit='«HK USP» — sh4m4n, CC BY 4.0 (sketchfab.com/3d-models/677eccfc47004ac7a174c499e154118c)'),
})

READY.update({   # партия 3: разметка рамками px по картинке sideview (1500 px на длину, поля 50/40)
    'l96a1': dict(dir='l96a1', action='bolt', fwd='+z', up='+y', mm=1180, kind='under', anim='tacz:ak74m', mats=['Material__39'], sy_rail=0.6, grip_px=(400, 215),
                  px=[('drop', 385, 30, 775, 124), ('drop', 855, 190, 1200, 240), ('mag', 525, 222, 625, 272), ('rail', 460, 126, 680, 166), ('barrel', 1485, 130, 1555, 170)],
                  credit='«Accuracy International L96A1 / Arctic Warfare» — ruslanzod, CC BY 4.0 (sketchfab.com/3d-models/9a7ae8a6d5164b34bf7d0e83e6721f1d)'),
    'evo3': dict(dir='evo3', fwd='-z', up='+y', mm=670, anim='tacz:ak74m', mats=['Material', 'Scorpion', 'material'],
                 px=[('drop', 45, 130, 436, 222), ('front', 600, 35, 665, 75), ('rear', 1000, 35, 1075, 75), ('grip', 930, 200, 1125, 460), ('mag', 685, 265, 835, 545),
                     ('stock', 1100, 85, 1560, 390), ('barrel', 436, 140, 495, 188), ('rail', 600, 60, 1090, 82), ('bolt', 555, 95, 735, 118)],
                 credit='«CZ Scorpion EVO 3 GameReady» — Plaxa, CC BY 4.0 (sketchfab.com/3d-models/2e18d602a3ce413890071291b74b5244)'),
    # p90: куски 0–14 — ремень и патроны, лежащие рядом с пушкой
    'p90': dict(dir='p90', fwd='+z', up='+y', mm=500, kind='top', drop=list(range(15)), eject_side='down', anim='tacz:ak74m', mats=['Material__26'], sy_rail=0.4, grip_px=(935, 395),
                px=[('drop', 1240, 505, 1470, 620), ('drop', 85, 195, 175, 565), ('mag', 450, 190, 1335, 275), ('rail', 900, 35, 1460, 360), ('barrel', 1400, 280, 1555, 350)],
                credit='«FN P90 - LowPoly model» — Ivan.Konrad, CC BY 4.0 (sketchfab.com/3d-models/af2274dbed31422eb7142d354424bcba)'),
    'hk417': dict(dir='hk417', fwd='+x', up='+y', mm=1000, anim='tacz:ak74m', mats=['palette'], axis_u=17.16, notch=0.3,
                  px=[('front', 1155, 40, 1175, 118), ('rear', 490, 35, 560, 100), ('grip', 395, 225, 525, 390), ('mag', 600, 225, 760, 410), ('stock', 45, 110, 300, 320),
                      ('barrel', 1480, 120, 1555, 170), ('rail', 435, 85, 1240, 120)],
                  credit='«Heckler & Koch HK417» — Shamil_228, CC BY 4.0 (sketchfab.com/3d-models/b0d7dd576c5c472a90e4d0e335d45a80)'),
    'mp7': dict(dir='mp7', fwd='-x', up='+y', mm=640, anim='tacz:ak74m', post=0.1, drop=[5, 7, 69],
                mats=['Suppressor_MAT', 'GREEN_MAT', 'Handle_MAT', 'Wire_MAT', 'RED_MAT', 'Glass_MAT', 'Eotech_MAT', 'BLUE_MAT', 'ORANGE_MAT'],
                px=[('drop', 45, 230, 465, 320), ('drop', 1015, 35, 1260, 165), 
                    ('barrel', 465, 240, 640, 345), ('front', 735, 110, 855, 170), ('rear', 1295, 115, 1430, 172), ('rail', 735, 150, 1430, 170),
                    ('grip', 1075, 255, 1250, 580), ('mag', 1040, 555, 1215, 790), ('stock', 1450, 160, 1560, 500)],
                credit='«H&K MP7 A1» — Steve Henry, CC BY 4.0 (sketchfab.com/3d-models/27cd4b48fb14451c86adad4c559082d6)'),
    'vector': dict(dir='vector', fwd='-x', up='+y', mm=620, anim='tacz:ak74m', mats=['Details', 'Base', 'Extensions'], sy_rail=0.6, grip_px=(905, 171),
                   px=[('drop', 320, 195, 420, 435), ('barrel', 45, 125, 215, 185), ('rail', 290, 30, 1030, 50), ('mag', 590, 400, 770, 680),
                       ('stock', 1025, 35, 1560, 425), ('bolt', 490, 105, 605, 137)],
                   credit='«Kriss Vector» — Robin Vandenberghe, CC BY 4.0 (sketchfab.com/3d-models/47e55aeceb8d441493f77330a33d28b8)'),
    'mossberg': dict(dir='mossberg', kind='tube', action='pump', fwd='-x', up='+y', mm=960, anim='tacz:ak74m', mats=['01_-_Default', '02_-_Default', '03_-_Default'],
                     drop=[5, 6, 7, 8, 22, 25, 26, 27, 28, 29, 30], grip_px=(1265, 160),
                     px=[('drop', 285, 190, 635, 285), ('front', 195, 60, 230, 78), ('barrel', 45, 70, 185, 130), ('stock', 1260, 85, 1560, 290)], bolt=[19, 4],
                     credit='«Mossberg 500» — dolon56, CC BY 4.0 (sketchfab.com/3d-models/fba61dc7d03b44a783cad615bdca6c59)'),
    'bizon': dict(dir='bizon', fwd='+x', up='+y', mm=660, anim='tacz:ak74m', keep=[70, 76], mats=['mat0', 'mat0.001', 'mat0.002', 'mat0.003', 'mat0.004'],
                  px=[('drop', 625, 35, 925, 180), ('drop', 645, 165, 895, 330), ('front', 1425, 145, 1465, 215), ('rear', 995, 150, 1115, 180), ('grip', 560, 325, 705, 580),
                      ('mag', 905, 295, 1420, 430), ('stock', 45, 255, 580, 490), ('barrel', 1460, 235, 1555, 295)],
                  credit='«PP-19 Bizon» — 42manako, CC BY 4.0 (sketchfab.com/3d-models/384b7eb873f6438ca135a20dc67579eb)'),
    'vityaz': dict(dir='vityaz', fwd='+x', up='+y', mm=700, anim='tacz:ak74m', drop=list(range(0, 9)) + list(range(120, 129)) + [130], recolor=True,
                   cut={129: lambda c: (c[:, 2] < 0.37) & (c[:, 1] > 0.52)}, uvfix={81: (0.2762, 0.1208)},
                   plate=[(4.18, 7.16, 0.50, 0.535, -0.33, 0.33, (0.2356, 0.6317), 'lower')],   # планки сбоку и снизу, слитые с цевьём; чёрная полоса по верху коробки
                   layout={'mat0.004': (0, 0, 2048), 'mat0.005': (2048, 0, 1024), 'mat0.003': (3072, 0, 1024), 'mat0': (2048, 1024, 256), 'mat0.001': (2304, 1024, 256), 'mat0.002': (2560, 1024, 256)}, atlas_wh=(4096, 2048),
                   mats=['mat0', 'mat0.001', 'mat0.002', 'mat0.003', 'mat0.004', 'mat0.005'],
                   px=[('drop', 700, 35, 935, 165), ('drop', 1195, 295, 1315, 545), ('front', 1435, 130, 1480, 205), ('rear', 995, 135, 1160, 185), ('grip', 545, 320, 730, 565),
                       ('mag', 925, 370, 1110, 675), ('stock', 45, 175, 590, 440), ('barrel', 1470, 220, 1555, 270)],
                   credit='«PP-19-01 Vityaz-SN» — 42manako, CC BY 4.0 (sketchfab.com/3d-models/43fce0b509a241a8aedb4471758dc5e9)'),
    'r870': dict(dir='r870', kind='tube', action='pump', fwd='+x', up='+y', mm=980, barrel=[30], anim='tacz:ak74m', mats=['Wooden_texSet', 'Metal_texSet'], grip_px=(510, 128),
                 px=[('front', 1500, 30, 1530, 52), ('drop', 1310, 128, 1370, 160), ('bolt', 925, 80, 1210, 152), ('stock', 40, 40, 525, 320)],
                 credit='«Remington 870» — Jazavac, CC BY 4.0 (sketchfab.com/3d-models/d7cd704167ee4ed8a3b266bfd2db6623)'),
    'saiga': dict(dir='saiga', fwd='+x', up='+y', mm=1100, anim='tacz:ak74m', mats=['mat0', 'mat0.001', 'mat0.002'],
                  px=[('front', 1170, 38, 1210, 80), ('rear', 835, 40, 905, 85), ('grip', 425, 180, 530, 360), ('mag', 670, 165, 920, 500), ('stock', 45, 115, 440, 280),
                      ('barrel', 1440, 100, 1555, 145), ('rail', 485, 50, 790, 70)],
                  credit='«Saiga-12» — 42manako, CC BY 4.0 (sketchfab.com/3d-models/2f2cce6204f14a9e8f7812141e8d63a4)'),
    'sr25': dict(dir='sr25', fwd='+z', up='+y', mm=1118, anim='tacz:ak74m',
                 mats=['7.6251mm_Round_1_Material_1', '7.6251mm_Round_1_Material_2', 'SR-25_1_Material_1', 'SR-25_1_Material_2', 'SR-25_1_Material_3', 'SR-25_1_Material_4', 'SR-25_1_Material_5', 'SR-25_1_Material_6'],
                 px=[('front', 1260, 35, 1295, 100), ('rear', 495, 30, 530, 85), ('grip', 410, 195, 560, 365), ('mag', 645, 225, 745, 370), ('stock', 45, 100, 440, 310),   # магазин — только 42, без кусков нижней коробки
                     ('barrel', 1445, 110, 1555, 150), ('rail', 435, 88, 1305, 115), ('bolt', 440, 92, 505, 116)],
                 credit='«SR-25 (Low-Poly)» — GoldbergR, CC BY 4.0 (sketchfab.com/3d-models/e66b6868673743cfaa5ede6b31d8f0cc)'),
    'sv98': dict(dir='sv98', action='bolt', fwd='+z', up='+y', mm=1200, anim='tacz:ak74m', mats=['SV_98.002', 'SCOPE'], grip_px=(430, 200),
                 px=[('drop', 425, 35, 672, 124), ('front', 1445, 95, 1480, 128), ('rear', 660, 115, 715, 135), ('mag', 515, 160, 665, 290), ('stock', 45, 185, 140, 360),
                     ('bolt', 478, 170, 495, 185), ('barrel', 700, 120, 1555, 165)],
                 credit='«SV-98 Sniper Rifle» — Mateusz Woliński, CC BY 4.0 (sketchfab.com/3d-models/9167543c8cee476a9c027dd9e6f5aee4)'),
    'svd': dict(dir='svd', fwd='-x', up='+y', mm=1225, barrel=[2], anim='tacz:ak74m', mats=['material', 'magazine', 'material_2'], grip_px=(1205, 200),
                px=[('drop', 900, 25, 1340, 125), ('drop', 970, 85, 1130, 170), ('front', 155, 105, 195, 135), ('rear', 810, 110, 895, 135), ('mag', 925, 190, 1040, 325),   # верх рамки ниже: куски коробки (13, 40, 56, 58) — не магазин
                    ('bolt', 1135, 170, 1235, 195)],
                credit='«SVD «Dragunov»» — Sergei3D, CC BY 4.0 (sketchfab.com/3d-models/7e5c38ec11b54b08b14e49843ad04ed5)'),
    'spas': dict(dir='spas', kind='tube', fwd='-z', up='+y', mm=1040, anim='tacz:ak74m', mats=['Mat_1.001', 'Mat_2.001'],
                 px=[('front', 115, 50, 155, 92), ('rear', 735, 38, 785, 72), ('drop', 1020, 240, 1065, 350), ('stock', 1100, 70, 1555, 300), ('grip', 1080, 140, 1205, 330),
                     ('bolt', 315, 105, 710, 205), ('barrel', 45, 75, 815, 118)],
                 credit='«The Franchi SPAS-12» — Ecler, CC BY 4.0 (sketchfab.com/3d-models/dfb4e1671b5b49e7b8a54cd120fc4d9f)'),
    'usas': dict(dir='usas', fwd='+x', up='+y', mm=960, anim='tacz:ak74m', mats=['Silver', 'Gunmetal_USAS'],
                 px=[('front', 1215, 40, 1265, 240), ('rear', 505, 55, 545, 85), ('drop', 70, 60, 110, 105), ('grip', 440, 280, 580, 435), ('mag', 710, 215, 890, 615),
                     ('stock', 45, 95, 435, 310), ('barrel', 880, 175, 1555, 222)],
                 credit='«USAS-12» — Greebly_, CC BY 4.0 (sketchfab.com/3d-models/e9403ad693774c8da756273a49c7a404)'),
})

# партия 4 (декабрь): AKM, АКС-74У, Desert Eagle, HK MR762 (вместо HK417), ППШ-41, РПД, РПК-16 — разметка по sideview (/tmp/sideview.py)
READY.update({
    'akm': dict(dir='akm', fwd='-z', up='+y', mm=880, anim='tacz:ak74m', mats=['accessories', 'buttstock', 'lowerReceiver', 'upperReceiver'],
                px=[('drop', 800, 40, 1045, 200), ('mag', 635, 300, 900, 640), ('front', 95, 170, 140, 250), ('rear', 630, 175, 765, 235),
                    ('grip', 1020, 320, 1160, 505), ('stock', 1140, 250, 1555, 440), ('barrel', 50, 240, 250, 285)],
                credit='«AKM Assault Rifle | Game Ready Model» — kennethtzh, CC BY 4.0 (sketchfab.com/3d-models/akm-assault-rifle-game-ready-model-8b6ce77441f8446786e0680d61d327db)'),
    'aks74u': dict(dir='aks74u', fwd='-y', up='-z', mm=730, anim='tacz:ak74m', mats=['aks74u', 'aks74u.wood', 'bullet'],
                   gltf_anim=dict(body='wpn_body_068', palms={'left': 'palm_3_l_051', 'right': 'palm_3_r_025'},
                                  parts=[('wpn_magazine_072', 'magazine'), ('wpn_zatvor_069', 'bolt')],
                                  clips={'draw': 'Put_in', 'put_away': 'Put_out', 'reload_tactical': 'Reload_t', 'reload_empty': 'Reload_f',
                                         'switch_auto': 'Fire_mode_select', 'shoot': 'Fire_single'}, no_hands=('shoot',)),
                   drop=[0, 1, 2, 3, 4, 5, 35, 82], mag=[34, 80, 81], bolt=[61],
                   px=[('grip', 655, 370, 760, 520),
                       ('stock', 760, 410, 1085, 580), ('front', 165, 580, 215, 660), ('rear', 460, 620, 545, 655), ('barrel', 50, 545, 190, 580)],
                   credit='«Animated AKs-74u» — Vlasov Daniil (dan741vlasov), CC BY 4.0 (sketchfab.com/3d-models/animated-aks-74u-34220aaa62e44b34b7d5ac30701f2b5f)'),
    'deagle': dict(dir='deagle', fwd='+z', up='+y', mm=270, kind='pistol', anim='tacz:ak74m', mats=['Bullet', 'Magazine', 'MainBody', 'Slide'], post=0.05,
                   mag=[27, 28, 29], grip=[4, 17], bolt=[0, 18, 19, 20, 21, 22, 25, 26], front=[3], rear=[23], barrel=[24], drop=[30, 31],
                   credit='«Desert Eagle» — ELIZION, CC BY 4.0 (sketchfab.com/3d-models/desert-eagle-cabde59f5cf24effaf80536e35d04e95)'),
    'mr762': dict(dir='mr762', fwd='+x', up='+y', mm=1000, anim='tacz:ak74m', sy_rail=0.6,
                  mat_color={'aluminium': [0.035, 0.035, 0.037, 1], 'glass': [0.05, 0.05, 0.06, 1]},
                  mats=['aluminium', 'anodised_aluminium', 'brass', 'glass', 'polyamide', 'resin'],
                  px=[('drop', 495, 35, 875, 150), ('drop', 860, 280, 1170, 455), ('mag', 705, 305, 845, 460), ('grip', 480, 275, 615, 460),
                      ('stock', 50, 150, 470, 385), ('barrel', 1430, 172, 1555, 218), ('rail', 520, 132, 1435, 158)],
                  credit='«low-poly HK MR762» — D_U, CC BY 4.0 (sketchfab.com/3d-models/low-poly-hk-mr762-46e569f1a43244bd94743c05f9c7016f)'),
    'ppsh': dict(dir='ppsh', fwd='-x', up='+y', mm=843, anim='tacz:ak74m', mats=['Material.001'], grip_px=(1090, 215), barrel=[7],
                 px=[('mag', 580, 120, 690, 405), ('front', 150, 35, 200, 95), ('rear', 790, 50, 895, 95), ('barrel', 50, 85, 120, 160)],
                 credit='«PPSh-41» — Artem Goyko, CC BY 4.0 (sketchfab.com/3d-models/ppsh-41-089bdfb09ada407da3e75cfcbe2180fe)'),
    'rpd': dict(dir='rpd', fwd='+x', up='+y', mm=1037, kind='belt',
                mag=[67, 70, 68, 71, 74, 76, 78, 79, 81, 82, 83, 84, 85, 86, 88, 90, 91, 92, 93, 94, 95, 96, 98, 99, 100, 101, 72, 73, 75, 77, 87, 89, 97, 66], anim='tacz:ak74m', level=[110], barrel=[107],
                mats=['Magazie_RPD', 'Reciver', 'Reciver_0', 'Reciver_1', 'Reciver_2', 'Reciver_3', 'Reciver_4', 'Trunk', 'material', 'wood'],
                px=[('stock', 50, 290, 410, 525), ('grip', 425, 315, 505, 470), ('mag', 685, 335, 845, 530), ('front', 1485, 35, 1535, 100),
                    ('rear', 650, 155, 810, 195), ('barrel', 1300, 95, 1555, 150)],
                credit='«RPD Hand Machinegun» — Polly Hermiston, CC BY 4.0 (sketchfab.com/3d-models/rpd-hand-machinegun-6e6b6f55c3544bb6a817b51b82a42a76)'),
    'rpk16': dict(dir='rpk16', fwd='+x', up='+y', mm=1076, anim='tacz:ak74m', barrel=[183], mats=['mat0', 'mat0.001', 'mat0.002', 'mat0.003', 'mat0.004'],
                  px=[('drop', 640, 35, 830, 142), ('drop', 1040, 255, 1215, 580), ('mag', 685, 262, 880, 540), ('grip', 430, 270, 560, 465),
                      ('stock', 50, 200, 440, 420), ('front', 1290, 95, 1330, 135), ('rear', 510, 98, 630, 132), ('barrel', 1330, 190, 1555, 232)],
                  credit='«RPK-16» — 42manako, CC BY 4.0 (sketchfab.com/3d-models/rpk-16-700a3bdda1c1464db970b0f5555ba07d)'),
})
for _g in ('akm', 'aks74u', 'deagle', 'mr762', 'ppsh', 'rpd', 'rpk16'):
    READY[_g] = dict(READY[_g], center=True, auto_sy=True)
for _g in ('lr300', 'r870', 'mossberg', 'sr25', 'beretta', 'l85a1', 'm249', 'sg550', 'usas', 'mr762', 'aks74u'):   # перекрас: потёртости вместо однотонных заливок
    if _g in READY: READY[_g] = dict(READY[_g], recolor=True)

READY['g28'] = dict(dir='g28', fwd='+x', up='+y', mm=1080, anim='tacz:ak74m', center=True, irons=(560, 1355), rail=[76],
                    mats=['mat0', 'mat0.001', 'mat0.002', 'mat0.003', 'mat0.004', 'mat0.005', 'mat0.006'],
                    drop=list(range(95, 118)) + [168, 169] + [24, 26, 27, 28, 29, 35, 36, 39, 42, 43, 44, 46, 87, 88], layout={'mat0': (0, 0, 2048), 'mat0.001': (0, 0, 2048), 'mat0.002': (0, 0, 2048),
                        'mat0.003': (2048, 0, 1024), 'mat0.004': (2048, 1024, 1024), 'mat0.005': (3072, 0, 128), 'mat0.006': (3072, 128, 128)}, atlas_wh=(4096, 2048),
                    px=[('drop', 985, 262, 1165, 565), ('mag', 665, 250, 828, 505), ('grip', 462, 295, 588, 468),
                        ('stock', 45, 170, 470, 395), ('barrel', 1408, 208, 1555, 250), ],
                    credit='«HK G28 Sniper Rifle» — trolosqlfod, CC BY 4.0 (sketchfab.com/3d-models/hk-g28-sniper-rifle-997840668e1e4c1384c7220563323085)')

for _g, _ir in (('aug', 'rail'), ('l96a1', 'rail'), ('vector', 'rail'), ('p90', 'rail'), ('g36', 'rail'), ('m249', 'muzzle')):   # своих открытых прицельных нет/не годятся
    READY[_g] = dict(READY[_g], irons=_ir, drop=list(READY[_g].get('drop', []) or []) + {'m249': [15, 85]}.get(_g, []))
for _g in ('evo3', 'scarh'): READY[_g] = dict(READY[_g], recolor=True)
READY['evo3'] = dict(READY['evo3'], front_x0=True); READY['scarl'] = dict(READY['scarl'], hood=1.5, post=0.21)   # кольцо над мушкой: вершина мушки на 0,18 ниже кольца
for _g in ('ak74m', 'an94', 'rpk', 'sg550', 'l85a1', 'm4a1', 'g36', 'hk416', 'aug', 'scarl', 'scarh', 'beretta', 'usp',
           'l96a1', 'evo3', 'p90', 'hk417', 'mp7', 'vector', 'mossberg', 'bizon', 'vityaz', 'r870', 'saiga', 'sr25', 'sv98', 'svd', 'spas', 'usas'):
    READY[_g] = dict(READY[_g], center=True, auto_sy=True)   # центровка по рукояти и высота глаза по модели

def _gauss62():
    """«Изделие № 62» v2 (gauss62/: форма из Meshy по нашей gauss.py, чистые детали clean62, свои вспышки); старая — gauss_gun()"""
    import gauss62_gun; G = gauss62_gun.make(globals()); G.front_only = True; return G

GUNS = {
    'gauss': Spec(_gauss62(), '«Изделие № 62»', 'Экспериментальная гаусс-винтовка НИИ «Заря». Семь катушек разгоняют стальной сердечник: '
                  'огромная пробивная сила, но заряда хватает на 5 выстрелов, а конденсаторы долго заряжаются.', 5, ['semi'], 50, 42.0, 0.0,
                  kind='sniper', iron_zoom=1.5, aim_time=0.35, en='Product No. 62 (gauss rifle)', recipe_iron=40, recipe_logs=2, ammo='gauss_cell', shell=None,
                  sounds={'shoot': 'zone:gauss/gauss_shoot', 'shoot_3p': 'zone:gauss/gauss_shoot_3p', 'draw': 'tacz:ak74m/ak74m_draw',
                          'put_away': 'tacz:ak74m/ak74m_put_away', 'dry_fire': 'tacz:dry_fire', 'head_hit': 'tacz:head_hit', 'flesh_hit': 'tacz:flesh_hit',
                          'kill': 'tacz:kill', 'melee_push': 'tacz:melee_stock/melee_stock_01', 'melee_stock': 'tacz:melee_stock/melee_stock_02'}),
    'as_val': Spec(val(), 'АС «Вал»', 'Бесшумный автомат под 9×39. Тяжёлая пуля, тихий выстрел, 20 патронов.', 20, ['auto', 'semi'], 900, 8.5, 0.10,
                   en='AS Val', aim_time=0.22),
    'vss': Spec(ready_gun(READY['vss']) or vss(), 'ВСС «Винторез»', 'Бесшумная снайперская винтовка под 9×39. Точная и тихая, магазин на 20 патронов.', 20, ['semi'], 600, 10.5, 0.02,
                kind='sniper', iron_zoom=1.6, aim_time=0.3, en='VSS Vintorez', recipe_iron=30, recipe_logs=4),
    'lr300': Spec(ready_gun(READY['lr300']), 'LR-300 ML', 'Американская штурмовая винтовка Z-M Weapons под 5,56×45 НАТО. Лёгкая, мягкая отдача, 30 патронов.',
                  30, ['auto', 'semi'], 800, 6.5, 0.12, en='LR-300 ML', aim_time=0.2, ammo='tacz:556x45', sounds=snd('m4a1'), shell='556x45', eject=(5, 2, 0.6),
                  recipe_iron=28, recipe_logs=0),
    'sgauss': Spec(ready_gun(READY['sgauss']), 'Гаусс-винтовка «Зона»', 'Гаусс-винтовка в исполнении сталкеров: та же катушечная схема, оптический прицел. '
                   '5 выстрелов на заряд, огромная пробивная сила.', 5, ['semi'], 50, 42.0, 0.0, kind='sniper', iron_zoom=3.0, aim_time=0.4,
                   en='Gauss rifle (Zone)', recipe_iron=40, recipe_logs=2, ammo='gauss_cell', shell=None,
                   sounds={'shoot': 'zone:gauss/gauss_shoot', 'shoot_3p': 'zone:gauss/gauss_shoot_3p', 'draw': 'tacz:ak74m/ak74m_draw',
                           'put_away': 'tacz:ak74m/ak74m_put_away', 'dry_fire': 'tacz:dry_fire', 'head_hit': 'tacz:head_hit', 'flesh_hit': 'tacz:flesh_hit',
                           'kill': 'tacz:kill', 'melee_push': 'tacz:melee_stock/melee_stock_01', 'melee_stock': 'tacz:melee_stock/melee_stock_02'}),
    'pkp': Spec(ready_gun(READY['pkp']), 'ПКП «Печенег»', 'Единый пулемёт под 7,62×54R с оптикой. Лента на 100 патронов, бьёт далеко и сильно.',
                100, ['auto'], 650, 9.5, 0.18, en='PKP Pecheneg', aim_time=0.35, iron_zoom=2.5, ammo='tacz:762x54', sounds=snd('pkm', file='pkm'), shell='762x54r', eject=(-5, 2, 0.5), recipe_iron=46, recipe_logs=0),
    'bren': Spec(ready_gun(READY['bren']), 'Bren Mk1', 'Британский ручной пулемёт под .303. Магазин сверху на 30 патронов, неторопливый и точный.',
                 30, ['auto', 'semi'], 500, 9.0, 0.1, en='Bren Mk1', aim_time=0.3, ammo='tacz:762x54', sounds=snd('ak74m'), shell='303', eject=(0.3, -3, 0.4), recipe_iron=40, recipe_logs=2),
    'mg42': Spec(ready_gun(READY['mg42']), 'MG 42', 'Немецкий единый пулемёт под 7,92×57: бешеный темп огня. Лента на 50 патронов.',
                 50, ['auto'], 1200, 8.5, 0.25, en='MG 42', aim_time=0.35, ammo='tacz:792x57', sounds=snd('pkm', file='pkm'), shell='792x57', eject=(0.3, -3.5, 0.4), recipe_iron=44, recipe_logs=2),
    'm249': Spec(ready_gun(READY['m249']), 'M249 SAW', 'Американский ручной пулемёт под 5,56×45. Короб на 100 патронов, лёгкий для пулемёта.',
                 100, ['auto'], 800, 6.5, 0.2, en='M249 SAW', aim_time=0.3, ammo='tacz:556x45', sounds=snd('m249', file='m249'), shell='556x45', eject=(1.5, -3, 0.5), recipe_iron=42, recipe_logs=0),
    'groza': Spec(ready_gun(READY['groza']), 'ОЦ-14 «Гроза»', 'Компактный автомат-буллпап под 9×39 для спецподразделений. Короткий, тяжёлая пуля, 20 патронов.',
                  20, ['auto', 'semi'], 700, 8.0, 0.12, en='OTs-14 Groza', aim_time=0.2, sounds=snd('ak74m'),
                  recipe_iron=30, recipe_logs=0),
    'ak74m': Spec(ready_gun(READY['ak74m']), 'АК-74М', 'Автомат Калашникова под 5,45×39 — надёжный и неприхотливый, магазин на 30 патронов.',
                  30, ['auto', 'semi'], 650, 7.0, 0.12, en='AK-74M', ammo='tacz:545x39', sounds=snd('ak74m'), shell='545x39', recipe_iron=26, recipe_logs=0),
    'an94': Spec(ready_gun(READY['an94']), 'АН-94 «Абакан»', 'Автомат Никонова под 5,45×39: точный, с плавной отдачей, 30 патронов.',
                 30, ['auto', 'semi'], 600, 7.2, 0.1, en='AN-94 Abakan', ammo='tacz:545x39', sounds=snd('ak12', file='ak12'), shell='545x39', recipe_iron=30, recipe_logs=0),
    'rpk': Spec(ready_gun(READY['rpk']), 'РПК', 'Ручной пулемёт Калашникова под 7,62×39: длинный ствол, сошки, магазин на 40 патронов.',
                40, ['auto', 'semi'], 600, 8.0, 0.14, en='RPK', ammo='tacz:762x39', sounds=snd('rpk', file='rpk'), shell='545x39', recipe_iron=34, recipe_logs=1),
    'sg550': Spec(ready_gun(READY['sg550']), 'SIG SG 550', 'Швейцарская штурмовая винтовка под 5,56×45: очень точная, 30 патронов.',
                  30, ['auto', 'semi'], 700, 7.0, 0.08, en='SIG SG 550', ammo='tacz:556x45', sounds=snd('m4a1'), shell='556x45', recipe_iron=30, recipe_logs=0),
    'l85a1': Spec(ready_gun(READY['l85a1']), 'L85A1', 'Британская винтовка-буллпап под 5,56×45. Компактная, капризная, 30 патронов.',
                  30, ['auto', 'semi'], 700, 6.8, 0.1, en='L85A1', ammo='tacz:556x45', sounds=snd('m4a1'), shell='556x45', recipe_iron=28, recipe_logs=0),
    'm4a1': Spec(ready_gun(READY['m4a1']), 'M4A1', 'Американский карабин под 5,56×45: лёгкий, удобный, 30 патронов.',
                 30, ['auto', 'semi'], 800, 6.5, 0.1, en='M4A1', ammo='tacz:556x45', sounds=snd('m4a1'), shell='556x45', recipe_iron=28, recipe_logs=0),
    'g36': Spec(ready_gun(READY['g36']), 'HK G36', 'Немецкая винтовка под 5,56×45 из пластика: лёгкая и надёжная, 30 патронов.',
                30, ['auto', 'semi'], 750, 6.6, 0.1, en='HK G36', ammo='tacz:556x45', sounds=snd('g36k', file='g36k'), shell='556x45', recipe_iron=28, recipe_logs=0),
    'hk416': Spec(ready_gun(READY['hk416']), 'HK416', 'Немецкая винтовка под 5,56×45 с газовым поршнем: мягкая и надёжная, 30 патронов.',
                  30, ['auto', 'semi'], 850, 6.8, 0.09, en='HK416', ammo='tacz:556x45', sounds=snd('hk416d', file='hk416d'), shell='556x45', recipe_iron=30, recipe_logs=0),
    'aug': Spec(ready_gun(READY['aug']), 'Steyr AUG', 'Австрийская винтовка-буллпап под 5,56×45: короткая, с передней рукояткой, 30 патронов.',
                30, ['auto', 'semi'], 680, 6.8, 0.1, en='Steyr AUG', ammo='tacz:556x45', sounds=snd('aug', file='aug'), shell='556x45', recipe_iron=30, recipe_logs=0),
    'scarl': Spec(ready_gun(READY['scarl']), 'FN SCAR-L', 'Бельгийская винтовка под 5,56×45: модульная и точная, 30 патронов.',
                  30, ['auto', 'semi'], 625, 7.0, 0.09, en='FN SCAR-L', ammo='tacz:556x45', sounds=snd('scar_l', file='scar_l'), shell='556x45', recipe_iron=30, recipe_logs=0),
    'scarh': Spec(ready_gun(READY['scarh']), 'FN SCAR-H', 'Боевая винтовка под 7,62×51: тяжёлая пуля и ощутимая отдача, 20 патронов.',
                  20, ['auto', 'semi'], 600, 10.0, 0.08, en='FN SCAR-H', ammo='tacz:308', sounds=snd('scar_h', file='scar_h'), shell='762x51', recipe_iron=34, recipe_logs=0),
    'beretta': Spec(ready_gun(READY['beretta']), 'Beretta 92FS', 'Итальянский пистолет под 9×19: надёжный, магазин на 15 патронов.',
                    15, ['semi'], 400, 5.0, 0.05, kind='pistol', en='Beretta 92FS', ammo='tacz:9mm', sounds=snd('m9a4', file='m9a4'), shell='9x19', weight=0.9,
                    recipe_iron=12, recipe_logs=0),
    'usp': Spec(ready_gun(READY['usp']), 'HK USP', 'Немецкий пистолет под .45 ACP: мощный и надёжный, 12 патронов.',
                12, ['semi'], 380, 6.0, 0.05, kind='pistol', en='HK USP', ammo='tacz:45acp', sounds=snd('mk23', file='mk23'), shell='45acp', weight=0.8,
                recipe_iron=12, recipe_logs=0),
    'l96a1': Spec(ready_gun(READY['l96a1']), 'L96A1', 'Британская снайперская винтовка под 7,62×51: точная и тяжёлая, 10 патронов.',
                  10, ['semi'], 45, 18.0, 0.01, kind='sniper', iron_zoom=1.6, aim_time=0.35, en='L96A1', ammo='tacz:308', sounds=snd('ai_awp', file='awp'), shell='762x51', recipe_iron=36, recipe_logs=0),
    'evo3': Spec(ready_gun(READY['evo3']), 'CZ Scorpion EVO 3', 'Чешский пистолет-пулемёт под 9×19: быстрый темп, 30 патронов.',
                 30, ['auto', 'semi'], 1150, 5.0, 0.12, kind='smg', en='CZ Scorpion EVO 3', ammo='tacz:9mm', sounds=snd('hk_mp5a5', file='hk_mp5a5'), shell='9x19', recipe_iron=20, recipe_logs=0),
    'p90': Spec(ready_gun(READY['p90']), 'FN P90', 'Бельгийский пистолет-пулемёт под 5,7×28: магазин сверху на 50 патронов, бронебойная пуля.',
                50, ['auto', 'semi'], 900, 5.2, 0.12, kind='smg', en='FN P90', ammo='tacz:57x28', sounds=snd('p90', file='p90'), shell='57x28', eject=(0.3, -3, 0.4), recipe_iron=24, recipe_logs=0),
    'mp7': Spec(ready_gun(READY['mp7']), 'HK MP7', 'Немецкий пистолет-пулемёт под 4,6×30: компактный, с передней рукояткой, 40 патронов.',
                40, ['auto', 'semi'], 950, 4.6, 0.12, kind='smg', en='HK MP7A1', ammo='tacz:46x30', sounds=snd('hk_mp7a1', file='hk_mp7a1'), shell='46x30', recipe_iron=20, recipe_logs=0),
    'vector': Spec(ready_gun(READY['vector']), 'KRISS Vector', 'Американский пистолет-пулемёт под .45 ACP: огромный темп и слабая отдача, 25 патронов.',
                   25, ['auto', 'semi'], 1200, 5.5, 0.12, kind='smg', en='KRISS Vector', ammo='tacz:45acp', sounds=snd('victor45', file='vector'), shell='45acp', recipe_iron=24, recipe_logs=0),
    'mossberg': Spec(ready_gun(READY['mossberg']), 'Mossberg 500', 'Американское помповое ружьё 12 калибра: короткое и надёжное, 6 патронов.',
                     6, ['semi'], 70, 4.0, 0.2, kind='shotgun', en='Mossberg 500', ammo='tacz:12g', sounds=snd('m870', file='m870'), shell='12g', recipe_iron=20, recipe_logs=2),
    'bizon': Spec(ready_gun(READY['bizon']), 'ПП-19 «Бизон»', 'Российский пистолет-пулемёт под 9 мм со шнековым магазином на 64 патрона.',
                  64, ['auto', 'semi'], 680, 4.8, 0.14, kind='smg', en='PP-19 Bizon', ammo='tacz:9mm', sounds=snd('hk_mp5a5', file='hk_mp5a5'), shell='9x19', recipe_iron=22, recipe_logs=0),
    'vityaz': Spec(ready_gun(READY['vityaz']), 'ПП-19-01 «Витязь»', 'Российский пистолет-пулемёт под 9×19 на базе АК: надёжный, 30 патронов.',
                   30, ['auto', 'semi'], 800, 5.0, 0.12, kind='smg', en='PP-19-01 Vityaz', ammo='tacz:9mm', sounds=snd('hk_mp5a5', file='hk_mp5a5'), shell='9x19', recipe_iron=22, recipe_logs=0),
    'r870': Spec(ready_gun(READY['r870']), 'Remington 870', 'Американское помповое ружьё 12 калибра с деревянной ложей, 6 патронов.',
                 6, ['semi'], 70, 4.0, 0.2, kind='shotgun', en='Remington 870', ammo='tacz:12g', sounds=snd('m870', file='m870'), shell='12g', recipe_iron=18, recipe_logs=4),
    'saiga': Spec(ready_gun(READY['saiga']), 'Сайга-12', 'Российский самозарядный карабин 12 калибра на базе АК: магазин на 8 патронов.',
                  8, ['semi'], 300, 4.2, 0.2, kind='shotgun', en='Saiga-12', ammo='tacz:12g', sounds=snd('m1014', file='m1014'), shell='12g', recipe_iron=24, recipe_logs=0),
    'sr25': Spec(ready_gun(READY['sr25']), 'СР-25 (SR-25)', 'Американская самозарядная снайперская винтовка под 7,62×51, 20 патронов.',
                 20, ['semi'], 500, 12.0, 0.02, kind='sniper', iron_zoom=1.5, aim_time=0.3, en='SR-25', ammo='tacz:308', sounds=snd('mk14', file='mk14'), shell='762x51', recipe_iron=34, recipe_logs=0),
    'sv98': Spec(ready_gun(READY['sv98']), 'СВ-98', 'Российская снайперская винтовка под 7,62×54R: точная, магазин на 10 патронов.',
                 10, ['semi'], 45, 17.0, 0.01, kind='sniper', iron_zoom=1.6, aim_time=0.35, en='SV-98', ammo='tacz:762x54', sounds=snd('m700', file='m700'), shell='762x54r', recipe_iron=34, recipe_logs=2),
    'svd': Spec(ready_gun(READY['svd']), 'СВД', 'Снайперская винтовка Драгунова под 7,62×54R: самозарядная, 10 патронов.',
                10, ['semi'], 300, 13.0, 0.02, kind='sniper', iron_zoom=1.5, aim_time=0.3, en='SVD', ammo='tacz:762x54', sounds=snd('svd', file='svd'), shell='762x54r', recipe_iron=32, recipe_logs=2),
    'spas': Spec(ready_gun(READY['spas']), 'Franchi SPAS-12', 'Итальянское ружьё 12 калибра со складным прикладом, 8 патронов.',
                 8, ['semi'], 240, 4.0, 0.2, kind='shotgun', en='Franchi SPAS-12', ammo='tacz:12g', sounds=snd('spas_12', file='spas12'), shell='12g', recipe_iron=24, recipe_logs=0),
    'usas': Spec(ready_gun(READY['usas']), 'USAS-12', 'Автоматическое ружьё 12 калибра: очередью, магазин на 20 патронов.',
                 20, ['auto', 'semi'], 360, 4.0, 0.22, kind='shotgun', en='USAS-12', ammo='tacz:12g', sounds=snd('aa12', file='aa12'), shell='12g', recipe_iron=30, recipe_logs=0),
    'akm': Spec(ready_gun(READY['akm']), 'АКМ', 'Автомат Калашникова модернизированный под 7,62×39: надёжный, мощный, 30 патронов.',
                30, ['auto', 'semi'], 600, 8.0, 0.13, en='AKM', ammo='tacz:762x39', sounds=snd('rpk', file='rpk'), shell='545x39', recipe_iron=30, recipe_logs=1),
    'aks74u': Spec(ready_gun(READY['aks74u']), 'АКС-74У', 'Укороченный автомат Калашникова под 5,45×39: компактный, складной приклад, 30 патронов.',
                   30, ['auto', 'semi'], 700, 6.0, 0.16, en='AKS-74U', ammo='tacz:545x39', sounds=snd('ak74m', file='ak74m'), shell='545x39', recipe_iron=26, recipe_logs=1),
    'deagle': Spec(ready_gun(READY['deagle']), 'Desert Eagle', 'Израильский пистолет под .50 AE: огромная мощь, сильная отдача, 7 патронов.',
                   7, ['semi'], 240, 12.0, 0.06, kind='pistol', en='Desert Eagle', ammo='tacz:50ae', sounds=snd('mk23', file='mk23'), shell='45acp', weight=1.0,
                   recipe_iron=16, recipe_logs=0),
    'g28': Spec(ready_gun(READY['g28']), 'HK G28', 'Немецкая снайперская винтовка под 7,62×51 (армейский вариант HK417): точная, 20 патронов.',
                  20, ['semi'], 450, 11.0, 0.03, kind='sniper', iron_zoom=1.5, aim_time=0.3, en='HK G28', ammo='tacz:308', sounds=snd('mk14', file='mk14'), shell='762x51',
                  recipe_iron=34, recipe_logs=0),
    'ppsh': Spec(ready_gun(READY['ppsh']), 'ППШ-41', 'Советский пистолет-пулемёт Шпагина: огромный темп стрельбы, рожок на 35 патронов.',
                 35, ['auto', 'semi'], 1000, 5.0, 0.15, kind='smg', en='PPSh-41', ammo='tacz:9mm', sounds=snd('hk_mp5a5', file='hk_mp5a5'), shell='9x19', recipe_iron=18, recipe_logs=2),
    'rpd': Spec(ready_gun(READY['rpd']), 'РПД', 'Ручной пулемёт Дегтярёва под 7,62×39: лента в барабане на 100 патронов, сошки.',
                100, ['auto'], 700, 8.0, 0.18, en='RPD', aim_time=0.3, ammo='tacz:762x39', sounds=snd('pkm', file='pkm'), shell='545x39', recipe_iron=40, recipe_logs=2),
    'rpk16': Spec(ready_gun(READY['rpk16']), 'РПК-16', 'Современный ручной пулемёт под 5,45×39: магазин на 95 патронов, сошки.',
                  95, ['auto', 'semi'], 700, 6.5, 0.15, en='RPK-16', aim_time=0.3, ammo='tacz:545x39', sounds=snd('ak12', file='ak12'), shell='545x39', recipe_iron=40, recipe_logs=0),
}
if __name__ == '__main__':
    write_pack(sys.argv[1], GUNS)
    import json                                                     # гаусс: быстрый, почти без падения, прошивает и броню, и цели
    p = os.path.join(sys.argv[1], 'data/zone/data/guns/gauss_data.json'); d = json.load(open(p, encoding='utf-8'))
    d['bullet'].update({'speed': 600, 'gravity': 0.02, 'pierce': 4, 'knockback': 0.6, 'life': 1.5})
    d['bullet']['extra_damage'].update({'armor_ignore': 0.8, 'head_shot_multiplier': 2.5,
        'damage_adjust': [{'distance': 60, 'damage': 42.0}, {'distance': 150, 'damage': 36.0}, {'distance': 'infinite', 'damage': 30.0}]})
    d['bullet']['tracer_count_interval'] = -1                     # без следа пули (v0.06)
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('ok')
