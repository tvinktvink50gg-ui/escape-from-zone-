import os
"""Оружие Зоны: АС «Вал» и ВСС «Винторез».  python3 zone_guns.py <папка пака>"""
import sys, math
import numpy as np, cv2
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
    'rsbase':  [(606, 306), (606, 299), (615, 296), (652, 294), (656, 300), (656, 306)],
    'fspost':  [(889, 307), (889, 293), (892, 290), (895, 293), (895, 307)],
    'hinge':   [(270, 322), (323, 320), (323, 360), (270, 360)],
    'latch':   [(158, 331), (190, 331), (190, 340), (178, 372), (168, 372), (160, 345)],
    'butt':    [(51, 343), (55, 335), (68, 335), (70, 345), (69, 425), (65, 432), (54, 432), (50, 425)],
}
V_UPTUBE = [(272, 334), (60, 341)]
V_LOWTUBE = [(272, 352), (250, 355.5), (200, 377), (150, 400), (110, 417.5), (90, 421.5), (60, 424)]
V_BORE = 323.5; V_SUP = (602, 905, 17.5)          # ось, глушитель: от, до, радиус (px)

def val_decal(sc=3):
    """рисованная текстура «Вала» в координатах фото (×sc): сталь, полимер, рёбра магазина, окно, потёртости по краям"""
    W, H = 959 * sc, 640 * sc
    rng = np.random.default_rng(7)
    img = np.zeros((H, W, 3), np.float32)
    def poly(name, col, pts=None):
        p = np.round(np.array(pts or VAL[name], float) * sc * 4).astype(np.int32)
        cv2.fillPoly(img, [p], col, cv2.LINE_AA, shift=2)
    steel, poly_c, black = (54, 55, 58), (42, 42, 44), (30, 30, 32)
    img[:] = steel
    for n in ('hguard', 'grip', 'mag'): poly(n, poly_c)
    sup = (np.array([V_SUP[0], V_BORE - V_SUP[2] - 6, V_SUP[1] + 4, V_BORE + V_SUP[2] + 6]) * sc).astype(int)
    img[sup[1]:sup[3], sup[0]:sup[2]] = (50, 51, 54)
    # шум: мелкая «пупырка» полимера и зерно стали
    nz = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32); nz = cv2.resize(nz, (W, H))
    fine = rng.normal(0, 1, (H, W)).astype(np.float32)
    img += (nz * 2.2 + fine * 2.6)[:, :, None]
    # глушитель: продольные потёртости, светлый поясок
    for _ in range(140):
        x = rng.uniform(V_SUP[0] + 20, V_SUP[1] - 5); y = V_BORE + rng.uniform(-V_SUP[2], V_SUP[2]) * 0.9; L = rng.uniform(4, 30)
        c = rng.uniform(8, 26)
        cv2.line(img, (int(x * sc), int(y * sc)), (int((x + L) * sc), int((y + rng.uniform(-1, 1)) * sc)), (44 + c, 45 + c, 48 + c), 1, cv2.LINE_AA)
    img[sup[1]:sup[3], int(684 * sc):int(698 * sc)] += 16
    img[sup[1]:sup[3], int(602 * sc):int(612 * sc)] -= 6
    # ствольная коробка: канавка, окно с крышкой, заклёпки, стык крышки
    L = lambda a, b, c, t=1: cv2.line(img, (int(a[0] * sc), int(a[1] * sc)), (int(b[0] * sc), int(b[1] * sc)), c, max(1, int(t * sc)), cv2.LINE_AA)
    L((320, 326), (500, 326), black, 1.2)
    L((332, 300), (500, 300), (52, 53, 56), 0.6)
    cv2.rectangle(img, (int(430 * sc), int(303 * sc)), (int(500 * sc), int(324 * sc)), black, -1)
    cv2.rectangle(img, (int(433 * sc), int(305 * sc)), (int(497 * sc), int(322 * sc)), (38, 38, 41), -1)
    for (x, y) in ((338, 312), (372, 312), (406, 340), (482, 343), (300, 340)):
        cv2.circle(img, (int(x * sc), int(y * sc)), int(2.2 * sc), (58, 59, 62), -1, cv2.LINE_AA)
        cv2.circle(img, (int(x * sc), int(y * sc)), int(1.2 * sc), (36, 36, 39), -1, cv2.LINE_AA)
    L((372, 326), (372, 349), black, 0.6); L((428, 326), (428, 349), black, 0.6)
    # цевьё: стык с коробкой и нижняя кромка
    L((500, 293), (500, 360), black, 1.0); L((503, 352), (600, 338), (29, 29, 31), 0.8)
    # рукоять: насечка (точки) и выемка под палец
    for _ in range(2600):
        x, y = rng.uniform(306, 374), rng.uniform(352, 444)
        if cv2.pointPolygonTest(np.array(VAL['grip'], np.float32), (x, y), True) > 2:
            img[int(y * sc), int(x * sc)] += rng.choice([-9, 9])
    # магазин: поперечные рёбра по изгибу, кромка, номер-пятно
    rear, front = VAL['mag'][:8], VAL['mag'][10:][::-1]
    def along(pts, t):
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(pts, float), axis=0), axis=1))]; s_ = t * d[-1]
        i = min(np.searchsorted(d, s_) - 1, len(pts) - 2); i = max(i, 0); f = (s_ - d[i]) / max(d[i + 1] - d[i], 1e-9)
        return np.array(pts[i], float) * (1 - f) + np.array(pts[i + 1], float) * f
    for k in range(1, 12):
        t = 0.06 + k * 0.078
        a, c = along(rear, t), along(front, t); a2, c2 = a + (c - a) * 0.16, a + (c - a) * 0.84
        L(a2, c2, (24, 24, 26), 1.3); L(a2 + (0, 1.6), c2 + (0, 1.6), (44, 44, 47), 0.6)
    L(along(front, 0.02) - (3, 0), along(front, 0.97) - (3, 0), (40, 40, 43), 0.7)
    # приклад: трубки чернёные с бликом сверху
    for pts in ([V_UPTUBE[0], V_UPTUBE[1]], V_LOWTUBE):
        for i in range(len(pts) - 1): L(pts[i], pts[i + 1], (29, 29, 31), 11); L(np.array(pts[i]) - (0, 3), np.array(pts[i + 1]) - (0, 3), (50, 50, 54), 1.5)
    poly('hinge', steel); poly('latch', (40, 40, 43)); poly('butt', black)
    # потёртость краёв: светлее у силуэта
    m = np.zeros((H, W), np.uint8)
    for n in ('cover', 'lower', 'grip', 'mag', 'hguard', 'butt'):
        cv2.fillPoly(m, [np.round(np.array(VAL[n], float) * sc).astype(np.int32)], 255)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 3)
    edge = np.clip(1 - d / (2.5 * sc), 0, 1) * (m > 0) * (0.5 + 0.5 * (nz > 0.6))
    img += (edge * 22)[:, :, None]
    img = np.clip(img, 0, 255).astype(np.uint8)
    return img[270 * sc:550 * sc, 40 * sc:920 * sc]

def val():
    """АС «Вал» по фото сбоку (контуры VAL). Кости — как у АК-74М (анимации tacz:ak74m)."""
    K = VK; Z, Y = VZ, VY
    zy = lambda pts: [(Z(x), Y(y)) for x, y in pts]
    SY = Y(290.3)                                     # линия прицеливания: прорезь целика и вершина мушки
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
    for sx in (-1, 1): pf('barrel', zy([(604, 300), (604, 287.5), (611, 287.5), (611, 300)]), sx * 0.2 - 0.1, sx * 0.2 + 0.1, 'steel', 0.03, 0)
    pf('barrel', zy([(604, 300), (604, 291), (611, 291), (611, 300)]), -0.12, 0.12, 'steel', 0.02, 0)
    pf('barrel', zy([(638, 296), (638, 291), (650, 291), (650, 296)]), -0.36, 0.36, 'steel', 0.05, 0)
    # мушка: хомут, стойка, намушник (кольцо сбоку)
    cy('barrel', 'z', (0, AX), (r + 1.5) * K, Z(902), Z(880), 'steel', 28)
    pf('barrel', zy(VAL['fspost']), -0.07, 0.07, 'steel', 0.03, 0)
    for sx in (-1, 1):
        ring = [(892 + 8 * math.cos(a), 297 - 8 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
        pf('barrel', zy(ring), sx * 0.3 - 0.06, sx * 0.3 + 0.06, 'steel', 0.03, 0)
    # приклад
    pf('stock_default', zy(VAL['hinge']), -0.55, 0.55, 'steel', 0.18, 0)
    loop = [(279, 321), (299, 321), (301, 350), (281, 352)]
    for i in range(4): seg('stock_default', 'sling%d' % i, loop[i], loop[(i + 1) % 4], 0.05, 'steel', 8)
    seg('stock_default', 'tube_up', V_UPTUBE[0], V_UPTUBE[1], 6 * K, 'tube')
    for i in range(len(V_LOWTUBE) - 1): seg('stock_default', 'tube_low%d' % i, V_LOWTUBE[i], V_LOWTUBE[i + 1], 6 * K, 'tube')
    pf('stock_default', zy(VAL['latch']), -0.16, 0.16, 'steel', 0.05)
    pf('stock_default', zy(VAL['butt']), -0.5, 0.5, 'steel', 0.2)
    pf('stock_default', zy([(50, 345), (54, 345), (54, 425), (50, 425)]), -0.52, 0.52, 'rubber', 0.15)
    sc = 3
    G.photo = {'array': val_decal(sc), 'proj': lambda z, y: ((350 + (4.0 - z) / K - 40) * sc, (349 - (y - 6.5) / K - 270) * sc), 'bg_areas': []}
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
GUNS = {
    'as_val': Spec(val(), 'АС «Вал»', 'Бесшумный автомат под 9×39. Тяжёлая пуля, тихий выстрел, 20 патронов.', 20, ['auto', 'semi'], 900, 8.5, 0.10,
                   en='AS Val', aim_time=0.22),
    'vss': Spec(vss(), 'ВСС «Винторез»', 'Бесшумная снайперская винтовка под 9×39. Точная и тихая, магазин на 20 патронов.', 20, ['semi'], 600, 10.5, 0.02,
                kind='sniper', iron_zoom=1.6, aim_time=0.3, en='VSS Vintorez', recipe_iron=30, recipe_logs=4),
}
if __name__ == '__main__':
    write_pack(sys.argv[1], GUNS); print('ok')
