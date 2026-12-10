"""АС «Вал» и ВСС «Винторез»: свои модели (bedrock geo), текстуры, данные TACZ.
Кости названы как у автоматов TACZ, чтобы работали стандартные анимации (tacz:ak74m).
python3 build_guns.py <папка пака>"""
import json, math, os, sys, zipfile
import numpy as np, cv2

OUT = sys.argv[1]; NS = 'zone'
TW = 256
rng = np.random.default_rng(3)

# ================= текстура-атлас 256×256 =================
def noise(sig, seed, shape=(TW, TW)):
    w = np.random.default_rng(seed).random(shape).astype(np.float32); t = cv2.GaussianBlur(w, (0, 0), sig)
    return (t - t.min()) / (np.ptp(t) + 1e-6)
ATL = np.zeros((TW, TW, 4), np.float32); ATL[..., 3] = 255
REG = {}
def region(name, x0, y0, x1, y1, base, var, kind):
    h, w = y1 - y0, x1 - x0
    n = noise(2, hash(name) % 999, (h, w)) * .6 + noise(8, hash(name) % 997 + 1, (h, w)) * .4
    img = np.array(base, np.float32)[None, None] * (1 + (n[..., None] - .5) * var)
    if kind == 'steel':                                    # потёртости: светлые царапины и ржавые точки
        for _ in range(w * h // 180):
            x, y = rng.integers(w), rng.integers(h); L = rng.integers(2, 9); a = rng.uniform(-.4, .4)
            cv2.line(img, (int(x), int(y)), (int(x + math.cos(a) * L), int(y + math.sin(a) * L)), tuple(float(c) for c in np.array(base) * 1.9), 1)
        rust = noise(3, 77, (h, w)) > .8; img[rust] = img[rust] * .6 + np.array([70, 42, 26]) * .4
    if kind == 'poly':
        wear = noise(4, 55, (h, w)) > .76; img[wear] = img[wear] * 1.35
    if kind == 'wood':                                     # волокна вдоль длинной стороны
        g = (np.sin(np.arange(w)[None, :] * .55 + noise(6, 12, (h, w)) * 9) * .5 + .5)
        img = img * (.82 + .3 * g[..., None]); dents = noise(2, 88, (h, w)) > .82; img[dents] *= .7
    if kind == 'brass':
        img = img * (.9 + .25 * noise(3, 9, (h, w))[..., None])
    ATL[y0:y1, x0:x1, :3] = np.clip(img, 0, 255); REG[name] = (x0, y0, x1, y1)
region('poly',  0,   0, 128,  64, (34, 35, 33), .35, 'poly')     # чёрный пластик (цевьё «Вала», рукоять, магазин)
region('steel', 0,  64, 128, 128, (44, 46, 45), .40, 'steel')    # воронёная сталь, потёртая
region('wood', 128,  0, 256,  64, (92, 54, 30), .30, 'wood')     # лакированное дерево ВСС
region('tube', 128, 64, 256, 128, (52, 53, 50), .30, 'steel')    # трубки приклада
region('brass', 0, 128,  64, 160, (176, 132, 62), .20, 'brass')
region('rubber', 64, 128, 128, 160, (24, 24, 24), .25, 'poly')
region('sup',  128, 128, 256, 192, (40, 42, 44), .35, 'steel')   # глушитель (чуть синеватый от нагрева)
s = REG['sup']; g = np.linspace(0, 1, s[2] - s[0])[None, :, None]
ATL[s[1]:s[3], s[0]:s[2], :3] = ATL[s[1]:s[3], s[0]:s[2], :3] * (1 - g * .25) + np.array([60, 48, 58]) * g * .25
region('wood2', 0, 192, 128, 256, (70, 40, 22), .30, 'wood')
# прорези цевья «Вала»
p = REG['poly']
for x in range(p[0] + 8, p[0] + 120, 10): ATL[p[1] + 20:p[1] + 44, x:x + 4, :3] *= .35

PX = 6.0  # пикселей текстуры на единицу модели
def uvface(mat, a, b, k):
    x0, y0, x1, y1 = REG[mat]; w, h = min(x1 - x0 - 1, max(1, a * PX)), min(y1 - y0 - 1, max(1, b * PX))
    r = np.random.default_rng(k)
    return {'uv': [float(x0 + r.integers(0, max(1, x1 - x0 - w))), float(y0 + r.integers(0, max(1, y1 - y0 - h)))], 'uv_size': [round(w, 2), round(h, 2)]}

# ================= геометрия =================
class Gun:
    def __init__(s): s.bones = {}; s.order = []; s.k = 0
    def bone(s, name, parent=None, pivot=(0, 0, 0)):
        if name not in s.bones:
            s.bones[name] = {'name': name, 'pivot': list(pivot), 'cubes': []}
            if parent: s.bones[name]['parent'] = parent
            s.order.append(name)
        return s.bones[name]
    def box(s, bone, a, b, mat, rot=None, piv=None):
        x0, y0, z0 = a; x1, y1, z1 = b; sx, sy, sz = x1 - x0, y1 - y0, z1 - z0; s.k += 1
        c = {'origin': [round(x0, 4), round(y0, 4), round(z0, 4)], 'size': [round(sx, 4), round(sy, 4), round(sz, 4)],
             'uv': {'north': uvface(mat, sx, sy, s.k), 'south': uvface(mat, sx, sy, s.k + 1), 'east': uvface(mat, sz, sy, s.k + 2),
                    'west': uvface(mat, sz, sy, s.k + 3), 'up': uvface(mat, sx, sz, s.k + 4), 'down': uvface(mat, sx, sz, s.k + 5)}}
        if rot: c['rotation'] = list(rot); c['pivot'] = list(piv)
        s.bones[bone]['cubes'].append(c)
    def rbox(s, bone, a, b, mat, rot, piv):
        s.box(bone, a, b, mat, rot, piv)
    def cyl(s, bone, axis, c, r, l0, l1, mat, n=16):
        """цилиндр: n=8 или 16 граней; r — до грани; axis 'z' / 'x'; c — центр в двух других осях"""
        t = r * math.tan(math.pi / n); steps = [0, 45] if n == 8 else [0, 22.5, 45, 67.5]
        for ang in steps:
            for (hu, hv) in ((r, t), (t, r)):
                if axis == 'z':
                    cx, cy = c; a, b = (cx - hu, cy - hv, l0), (cx + hu, cy + hv, l1); rot = [0, 0, ang]; piv = [cx, cy, (l0 + l1) / 2]
                else:
                    cy, cz = c; a, b = (l0, cy - hu, cz - hv), (l1, cy + hu, cz + hv); rot = [ang, 0, 0]; piv = [(l0 + l1) / 2, cy, cz]
                s.box(bone, a, b, mat, rot if ang else None, piv if ang else None)
    def rprism(s, bone, axis, u0, u1, v0, v1, l0, l1, mat, cr):
        """скруглённый брусок вдоль оси (z или y): сечение u×v (z: u=x,v=y; y: u=x,v=z), радиус скругления cr (по 8-гранной дуге)"""
        cr = min(cr, (u1 - u0) / 2 - 1e-3, (v1 - v0) / 2 - 1e-3)
        def B(uu0, uu1, vv0, vv1, rot=None, piv=None):
            if axis == 'z': s.box(bone, (uu0, vv0, l0), (uu1, vv1, l1), mat, rot, piv)
            else: s.box(bone, (uu0, l0, vv0), (uu1, l1, vv1), mat, rot, piv)
        B(u0, u1, v0 + cr, v1 - cr); B(u0 + cr, u1 - cr, v0, v1)
        if cr < 0.02: return
        t = cr * math.tan(math.pi / 8)
        for pu, pv in ((u0 + cr, v0 + cr), (u1 - cr, v0 + cr), (u0 + cr, v1 - cr), (u1 - cr, v1 - cr)):
            for (hu, hv) in ((cr, t), (t, cr)):
                if axis == 'z': B(pu - hu, pu + hu, pv - hv, pv + hv, [0, 0, 45], [pu, pv, (l0 + l1) / 2])
                else: B(pu - hu, pu + hu, pv - hv, pv + hv, [0, 45, 0], [pu, (l0 + l1) / 2, pv])
    def geo(s):
        return {'format_version': '1.12.0', 'minecraft:geometry': [{
            'description': {'identifier': 'geometry.unknown', 'texture_width': TW, 'texture_height': TW,
                            'visible_bounds_width': 4, 'visible_bounds_height': 3, 'visible_bounds_offset': [0, 0.5, 0]},
            'bones': [{k: v for k, v in s.bones[n].items() if k != 'cubes' or v} for n in s.order]}]}

def skeleton(G, body):
    """иерархия костей как у автоматов TACZ (имена нужны анимациям)"""
    G.bone('root', None, (0, 7.3, 2.3)); G.bone('ak74_default', 'root', (0, 7.3, 2.3))
    G.bone('mag_and_lefthand', 'ak74_default', (0, 3.4, -3.5)); G.bone('mag_and_bullet', 'mag_and_lefthand', (0, 3.4, -3.5))
    G.bone('magazine', 'mag_and_bullet', (0, 3.4, -3.5)); G.bone('bullet_in_mag', 'magazine', (0, 6.9, -3.2))
    G.bone('mag_standard', 'magazine', (0, 4, -3.8)); G.bone('bullet', 'mag_and_bullet', (0, 6.9, -3.2))
    G.bone('lefthand', 'mag_and_lefthand', (-6, 19, 0)); G.bone('lefthand_pos', 'lefthand', (0, 8, 0))
    G.bone('gun_and_righthand', 'ak74_default', (0, 7.3, 2.3)); G.bone(body, 'gun_and_righthand', (0, 7.3, 2.3))
    for n, pv in (('barrel', (0, 8.5, -6)), ('handguard_default', (0, 8.5, -9)), ('gun_body', (0, 0, -6)), ('lower', (0, 7, 0)),
                  ('selector', (0.95, 8.5, 0)), ('bolt', (1, 9, -4)), ('mag_release', (0, 5.8, -1.6)), ('stock_default', (0, 7.6, 5.7)),
                  ('muzzle_default', (0, 8.5, -24)), ('mount', (0, 9, 0)), ('sight', (0, 0, -6)), ('cover', (0, 9, 0)), ('grip', (0, 5, 3))):
        G.bone(n, body, pv)
    G.bone('lower', 'gun_body'); G.bone('cover', 'sight'); G.bone('grip', 'sight')
    G.bone('bullet_in_barrel', 'bolt', (0, 8.6, -6.6))
    G.bone('positioning2', body, (0, 7, -1.4))
    for n, pv in (('muzzle_flash', (0, 8.5, -25)), ('muzzle_pos', (0, 8.5, -24.2)), ('laser_pos', (-1.3, 8.5, -14)), ('scope_pos', (0, 10.7, 1.9)),
                  ('stock_pos', (0, 7.7, 8)), ('grip_pos', (0, 7.2, -12)), ('shell', (-0.2, 8.9, -4))):
        G.bone(n, 'positioning2', pv)
    G.bone('additional_magazine', body, (0, 3.4, -3.5)); G.bone('constraint', body, (0, 7.75, -3))
    G.bone('righthand', 'gun_and_righthand', (6, 19, 0)); G.bone('righthand_pos', 'righthand', (0, 8, 0))
    G.bone('camera', None, (3.3, 12.6, 11.5)); G.bone('views', None, (0, 0, 0))
    for n, pv in (('idle_view', (3.3, 12, 11.5)), ('iron_view', (0, 10.82, 9.5)), ('refit_view', (25.5, 9, -7)), ('refit_muzzle_view', (12, 9, -33)),
                  ('refit_stock_view', (12, 7, 10)), ('refit_scope_view', (10, 12, 9)), ('refit_extended_mag_view', (8.5, 1.3, 0.8)),
                  ('refit_grip_view', (11, 6, -11)), ('refit_laser_view', (-7, 6.5, -21))):
        G.bone(n, 'views', pv)
    for hand, x0 in (('lefthand_pos', -8), ('righthand_pos', 4)):     # место руки игрока (как у оружия TACZ)
        G.bones[hand]['cubes'].append({'origin': [x0, 8, -2], 'size': [4, 12, 4], 'uv': {
            'north': {'uv': [0, 0], 'uv_size': [4, 12]}, 'east': {'uv': [4, 0], 'uv_size': [4, 12]}, 'south': {'uv': [8, 0], 'uv_size': [4, 12]},
            'west': {'uv': [0, 12], 'uv_size': [4, 12]}, 'up': {'uv': [16, 13], 'uv_size': [4, 4]}, 'down': {'uv': [16, 21], 'uv_size': [4, -4]}}})
    G.bone('positioning', None, (0, 0, 0))
    for n, pv in (('fixed', (1.35, 6.8, 0.98)), ('ground', (0, -4, -2)), ('thirdperson_hand', (0, 6.76, 2.24))): G.bone(n, 'positioning', pv)

def receiver(G, grip_mat):
    rp = G.rprism
    rp('cover', 'z', -0.9, 0.9, 8.0, 10.15, -5.6, 5.4, 'steel', 0.6)              # крышка ствольной коробки, скруглённый верх
    rp('cover', 'z', -0.92, 0.92, 8.6, 8.75, -5.0, 5.0, 'steel', 0.05)              # рёбра штамповки
    rp('cover', 'z', -0.55, 0.55, 9.9, 10.75, -5.75, -4.35, 'steel', 0.25)          # колодка целика
    rp('cover', 'z', -0.5, -0.1, 10.7, 11.05, -5.6, -4.5, 'steel', 0.08)            # целик с прорезью
    rp('cover', 'z', 0.1, 0.5, 10.7, 11.05, -5.6, -4.5, 'steel', 0.08)
    rp('lower', 'z', -0.96, 0.96, 6.55, 8.1, -6.3, 5.8, 'steel', 0.3)               # нижняя часть коробки
    rp('lower', 'z', -0.86, 0.86, 5.7, 6.6, -5.0, -1.8, 'steel', 0.2)               # горловина магазина
    G.cyl('lower', 'x', (5.0, 1.0), 0.13, -0.2, 0.2, 'steel', 8)                    # спусковая скоба: петля
    G.box('lower', (-0.2, 4.87, -0.6), (0.2, 5.13, 1.1), 'steel')
    G.box('lower', (-0.2, 5.0, -0.7), (0.2, 6.6, -0.45), 'steel')
    G.cyl('lower', 'x', (5.0, -0.57), 0.13, -0.2, 0.2, 'steel', 8)
    rp('lower', 'y', -0.13, 0.13, 0.25, 0.55, 5.5, 6.6, 'steel', 0.1)               # спуск
    rp('lower', 'y', -0.13, 0.13, 0.4, 0.7, 5.25, 5.6, 'steel', 0.1)
    for i in range(14):                                                             # пистолетная рукоять: плавный наклон назад
        y1 = 6.6 - i * 0.34; y0 = y1 - 0.36; dz = i * 0.1; bulge = 0.08 * math.sin(i / 13 * math.pi)
        rp('grip', 'y', -0.66 - bulge, 0.66 + bulge, 2.05 + dz, 3.95 + dz + bulge, y0, y1, grip_mat, 0.5)
    rp('grip', 'y', -0.72, 0.72, 3.25, 5.55, 1.7, 1.95, grip_mat, 0.55)             # затыльник рукояти
    rp('selector', 'z', 0.95, 1.07, 8.2, 8.75, -4.7, 1.4, 'steel', 0.2)            # переводчик
    rp('selector', 'z', 0.95, 1.12, 7.9, 8.45, 0.6, 1.6, 'steel', 0.15)
    rp('bolt', 'z', 0.9, 1.25, 8.8, 9.3, -4.6, -3.4, 'steel', 0.15)                 # рукоятка затвора с шариком
    G.cyl('bolt', 'x', (9.05, -4.0), 0.3, 1.2, 1.75, 'steel', 8)
    rp('mag_release', 'y', -0.2, 0.2, -1.85, -1.4, 5.5, 6.0, 'steel', 0.1)
    for b in ('bullet_in_mag', 'bullet', 'bullet_in_barrel'):                      # патроны
        z = -6.6 if b == 'bullet_in_barrel' else -4.0; y = 8.52 if b == 'bullet_in_barrel' else 6.97
        G.cyl(b, 'z', (0, y), 0.22, z, z + 1.6, 'brass', 8); G.cyl(b, 'z', (0, y), 0.18, z + 1.6, z + 2.3, 'steel', 8)

def suppressor(G, hg_mat, hg_len, vss_hg=False):
    G.cyl('barrel', 'z', (0, 8.5), 1.0, -23.5, -6.6, 'sup')                         # корпус глушителя
    G.cyl('barrel', 'z', (0, 8.5), 0.92, -23.85, -23.5, 'steel')                    # передняя крышка с фаской
    G.cyl('barrel', 'z', (0, 8.5), 0.78, -24.0, -23.85, 'steel')
    G.cyl('barrel', 'z', (0, 8.5), 0.32, -24.03, -23.95, 'rubber', 8)               # дульное отверстие
    for z in (-19.0, -9.0): G.cyl('barrel', 'z', (0, 8.5), 1.06, z - 0.25, z + 0.25, 'steel')   # хомуты
    G.cyl('barrel', 'z', (0, 8.5), 1.1, -21.7, -20.6, 'steel')                      # основание мушки
    rp = G.rprism
    rp('barrel', 'z', -0.45, 0.45, 9.3, 9.85, -21.6, -20.7, 'steel', 0.2)
    rp('barrel', 'z', -0.08, 0.08, 9.8, 10.82, -21.25, -21.05, 'steel', 0.03)      # мушка
    for sx in (-1, 1): rp('barrel', 'z', sx * 0.45 - 0.06, sx * 0.45 + 0.06, 9.8, 10.95, -21.5, -20.8, 'steel', 0.03)   # намушник
    G.cyl('barrel', 'z', (0, 8.5), 1.18, -6.75, -6.15, 'steel')                     # гайка крепления
    if vss_hg:                                                                      # ВСС: деревянное цевьё, овальное
        rp('handguard_default', 'z', -1.22, 1.22, 7.05, 9.85, -6.6 - hg_len, -6.6, hg_mat, 0.75)
        rp('handguard_default', 'z', -1.05, 1.05, 7.2, 9.7, -6.6 - hg_len - 0.3, -6.6 - hg_len, 'steel', 0.6)
        for z in range(int(hg_len) - 1):                                            # насечка под пальцы
            for sx in (-1, 1): G.box('handguard_default', (sx * 1.215 - 0.01, 7.7, -8.0 - z), (sx * 1.215 + 0.01, 8.9, -7.75 - z), 'wood2')
    else:                                                                           # «Вал»: пластиковое цевьё с прорезями
        G.cyl('handguard_default', 'z', (0, 8.5), 1.36, -6.6 - hg_len, -6.6, hg_mat)
        G.cyl('handguard_default', 'z', (0, 8.5), 1.2, -6.6 - hg_len - 0.35, -6.6 - hg_len, hg_mat)
        for i in range(5):
            z0 = -8.0 - i * 1.15
            for sx in (-1, 1): G.box('handguard_default', (sx * 1.36 - 0.02, 8.05, z0 - 0.7), (sx * 1.36 + 0.02, 8.95, z0), 'rubber')
            G.box('handguard_default', (-0.25, 9.84, z0 - 0.7), (0.25, 9.88, z0), 'rubber')

def mag(G, rounds):
    n = 14 if rounds >= 20 else 6; hs = 0.32
    for i in range(n):
        y1 = 6.4 - i * hs; y0 = y1 - hs - 0.02; dz = -0.012 * i * i * (0.32 / hs) ** 2 * (hs / 0.5) ** 2   # плавный изгиб
        G.rprism('mag_standard', 'y', -0.55, 0.55, -4.75 + dz, -1.9 + dz * 0.6, y0, y1, 'poly', 0.28)
    G.rprism('mag_standard', 'y', -0.58, 0.58, -4.3, -2.3, 6.4 - n * hs * 0.85, 6.3, 'poly', 0.12)   # продольное ребро
    yb = 6.4 - n * hs; dz = -0.012 * n * n * (hs / 0.5) ** 2
    G.rprism('mag_standard', 'y', -0.65, 0.65, -4.95 + dz, -1.75 + dz * 0.6, yb - 0.3, yb + 0.02, 'steel', 0.25)   # крышка

def val():
    G = Gun(); skeleton(G, 'ak74m'); receiver(G, 'poly'); suppressor(G, 'poly', 6.8); mag(G, 20)
    rp = G.rprism
    # складной скелетный приклад: верхняя трубка, наклонная нижняя, затыльник
    rp('stock_default', 'z', -0.85, 0.85, 6.3, 9.3, 5.7, 6.9, 'steel', 0.4)          # узел складывания
    G.cyl('stock_default', 'x', (7.0, 6.3), 0.32, -0.95, 0.95, 'steel', 8)           # ось шарнира
    G.cyl('stock_default', 'z', (0, 8.6), 0.3, 6.9, 15.95, 'tube', 8)
    n = 16
    for i in range(n):
        z0 = 6.9 + i * (9.05 / n); y = 6.4 - i * (2.1 / n)
        G.cyl('stock_default', 'z', (0, y), 0.3, z0, z0 + 9.05 / n + 0.05, 'tube', 8)
    rp('stock_default', 'y', -0.72, 0.72, 15.8, 16.8, 3.8, 9.25, 'steel', 0.35)      # затыльник
    rp('stock_default', 'y', -0.78, 0.78, 16.75, 17.25, 3.7, 9.35, 'rubber', 0.3)
    return G

def vss():
    G = Gun(); skeleton(G, 'ak74m'); receiver(G, 'wood'); suppressor(G, 'wood', 8.2, True); mag(G, 10)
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
def _R(rot):
    rx, ry, rz = [math.radians(v) for v in rot]
    X = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Y = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Z = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    return Z @ Y @ X
FACES = {'west': ([0, 2, 3, 1], (-1, 0, 0)), 'east': ([4, 5, 7, 6], (1, 0, 0)), 'down': ([0, 1, 5, 4], (0, -1, 0)), 'up': ([2, 6, 7, 3], (0, 1, 0)),
         'north': ([0, 4, 6, 2], (0, 0, -1)), 'south': ([1, 3, 7, 5], (0, 0, 1))}
def render(G, scale, w, h, silhouette=False, yaw=0.0, pitch=0.0, cz=-3.5, cy=7.0):
    """орто-рендер: вид справа (с +X), дуло влево; yaw/pitch — поворот камеры"""
    V = _R([pitch, 0, 0]) @ _R([0, -90 + yaw, 0])
    L = np.array([0.35, 0.8, 0.5]); L /= np.linalg.norm(L)
    polys = []
    for n in G.order:
        if n.endswith('_pos') or n in ('bullet', 'bullet_in_mag', 'bullet_in_barrel'): continue
        for c in G.bones[n]['cubes']:
            o = np.array(c['origin'], float); sz = np.array(c['size'], float)
            P = np.array([[o[0] + sz[0] * i, o[1] + sz[1] * j, o[2] + sz[2] * k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
            Rm = np.eye(3)
            if 'rotation' in c: pv = np.array(c['pivot'], float); Rm = _R(c['rotation']); P = (P - pv) @ Rm.T + pv
            P = (P - np.array([0, cy, cz])) @ V.T
            for f, (ix, nrm) in FACES.items():
                nv = V @ (Rm @ np.array(nrm, float))
                if nv[2] <= 1e-6: continue
                u, v = c['uv'][f]['uv']; col = ATL[min(TW - 1, int(v) + 1), min(TW - 1, int(u) + 1), :3]
                sh = 0.45 + 0.75 * max(0.0, float((Rm @ np.array(nrm, float)) @ L))
                col = (235, 235, 235) if silhouette else tuple(float(min(255, q * sh * 1.25)) for q in col[::-1])
                pts = np.array([[w / 2 + P[i][0] * scale, h / 2 - P[i][1] * scale] for i in ix])
                polys.append((P[ix][:, 2].mean(), pts, col))
    polys.sort(key=lambda t: t[0])
    img = np.zeros((h * 4, w * 4, 4), np.uint8)
    for _, pts, col in polys:
        cv2.fillConvexPoly(img, np.round(pts * 4).astype(np.int32), (*[int(q) for q in col], 255), cv2.LINE_AA)
    return cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)

def write_pack():
    A = os.path.join(OUT, 'assets', NS); D = os.path.join(OUT, 'data', NS)
    for d in ('display/guns', 'display/ammo', 'geo_models/gun', 'textures/gun/uv', 'textures/gun/hud', 'textures/gun/slot', 'textures/ammo/slot', 'lang'):
        os.makedirs(os.path.join(A, d), exist_ok=True)
    for d in ('index/guns', 'index/ammo', 'data/guns', 'recipes/gun', 'recipes/ammo'): os.makedirs(os.path.join(D, d), exist_ok=True)
    J = lambda p, o: open(p, 'w', encoding='utf-8').write(json.dumps(o, ensure_ascii=False, indent=1))
    J(os.path.join(OUT, 'gunpack.meta.json'), {'namespace': NS, 'name': NS})
    J(os.path.join(A, 'gunpack_info.json'), {'name': 'zone.pack.name', 'version': '1.0.0', 'desc': 'zone.pack.desc', 'authors': ['Escape from Zone'], 'date': '2026-12-11'})
    tex = cv2.cvtColor(np.clip(ATL, 0, 255).astype(np.uint8), cv2.COLOR_RGBA2BGRA)
    guns = {'as_val': (val(), 'АС «Вал»', 'Бесшумный автомат под 9×39. Тяжёлая пуля, тихий выстрел, 20 патронов.', 20, ['auto', 'semi'], 900, 8.5, 0.10),
            'vss': (vss(), 'ВСС «Винторез»', 'Бесшумная снайперская винтовка под 9×39. Точная, тихая, 10 патронов.', 10, ['semi'], 600, 10.5, 0.02)}
    lang = {'zone.pack.name': 'Оружие Зоны', 'zone.pack.desc': 'Собственное оружие сборки Escape from Zone',
            'zone.ammo.9x39.name': 'Патрон 9×39 СП-6'}
    for gid, (G, nm, desc, rounds, modes, rpm, dmg, aimacc) in guns.items():
        J(os.path.join(A, 'geo_models/gun', gid + '_geo.json'), G.geo())
        cv2.imwrite(os.path.join(A, 'textures/gun/uv', gid + '.png'), tex)
        cv2.imwrite(os.path.join(A, 'textures/gun/slot', gid + '.png'), render(G, 1.45, 64, 32))
        cv2.imwrite(os.path.join(A, 'textures/gun/hud', gid + '.png'), render(G, 2.9, 128, 64, True))
        J(os.path.join(A, 'display/guns', gid + '_display.json'), {
            'model': f'{NS}:gun/{gid}_geo', 'texture': f'{NS}:gun/uv/{gid}', 'hud': f'{NS}:gun/hud/{gid}', 'slot': f'{NS}:gun/slot/{gid}',
            'animation': 'tacz:ak74m', 'state_machine': 'tacz:ak47_state_machine', 'use_default_animation': 'rifle',
            'third_person_animation': 'default', 'player_animator_3rd': 'tacz:rifle_default.player_animation', 'show_crosshair': False,
            'transform': {'scale': {'thirdperson': [0.6, 0.6, 0.6], 'ground': [0.6, 0.6, 0.6], 'fixed': [1.2, 1.2, 1.2]}},
            'iron_zoom': 1.33 if gid == 'as_val' else 1.6, 'model_fov': 60, 'zoom_model_fov': 40,
            'shell': {'initial_velocity': [5, 2, 1], 'random_velocity': [1, 1, 0.25], 'acceleration': [0.0, -10, 0.0], 'angular_velocity': [360, -1200, 90], 'living_time': 1.0},
            'ammo': {'tracer_color': '#FFDDAA', 'enable_bullet_hole': True},
            'sounds': {'shoot': 'tacz:ak74m/ak74m_silence', 'shoot_3p': 'tacz:ak74m/ak74m_silence_3p', 'silence': 'tacz:ak74m/ak74m_silence',
                       'silence_3p': 'tacz:ak74m/ak74m_silence_3p', 'draw': 'tacz:ak74m/ak74m_draw', 'put_away': 'tacz:ak74m/ak74m_put_away',
                       'dry_fire': 'tacz:dry_fire', 'fire_select': 'tacz:fire_select', 'head_hit': 'tacz:head_hit', 'flesh_hit': 'tacz:flesh_hit', 'kill': 'tacz:kill',
                       'melee_push': 'tacz:melee_stock/melee_stock_01', 'melee_stock': 'tacz:melee_stock/melee_stock_02'},
            'offhand_show': {'pos': [3, 20, 3.5], 'rotate': [0, 0, 60], 'scale': [0.5, 0.5, 0.5]},
            'hotbar_show': {'0': {'pos': [-3, 20, 3], 'rotate': [-180, 0, 120], 'scale': [0.5, 0.5, 0.5]}}})
        J(os.path.join(D, 'index/guns', gid + '.json'), {'name': f'zone.gun.{gid}.name', 'display': f'{NS}:{gid}_display', 'data': f'{NS}:{gid}_data',
                                                         'tooltip': f'zone.gun.{gid}.desc', 'type': 'sniper' if gid == 'vss' else 'rifle', 'sort': 10})
        J(os.path.join(D, 'data/guns', gid + '_data.json'), {
            'allow_ammo_unload': True, 'ammo': f'{NS}:9x39', 'ammo_amount': rounds, 'bolt': 'closed_bolt', 'rpm': rpm,
            'bullet': {'life': 0.8, 'bullet_amount': 1, 'damage': dmg, 'tracer_count_interval': 0,
                       'extra_damage': {'armor_ignore': 0.35, 'head_shot_multiplier': 2.0,
                                        'damage_adjust': [{'distance': 25, 'damage': dmg}, {'distance': 60, 'damage': dmg * 0.75}, {'distance': 'infinite', 'damage': dmg * 0.5}]},
                       'speed': 190, 'gravity': 0.22, 'knockback': 0, 'friction': 0.02, 'ignite': False, 'pierce': 1},
            'fire_sound': {'fire_multiplier': 0.25, 'silence_multiplier': 0.25},
            'reload': {'type': 'magazine', 'infinite': False, 'feed': {'empty': 2.6, 'tactical': 1.17}, 'cooldown': {'empty': 3.1, 'tactical': 2.3}},
            'draw_time': 0.5, 'put_away_time': 0.4, 'aim_time': 0.22 if gid == 'as_val' else 0.3, 'sprint_time': 0.2, 'weight': 2.6,
            'movement_speed': {'base': 0.0, 'aim': -0.15, 'reload': -0.1}, 'fire_mode': modes, 'crawl_recoil_multiplier': 0.5,
            'recoil': {'pitch': [{'time': 0, 'value': [0.32, 0.32]}, {'time': 0.1, 'value': [0.32, 0.32]}, {'time': 0.45, 'value': [-0.12, -0.12]}, {'time': 0.6, 'value': [0, 0]}],
                       'yaw': [{'time': 0, 'value': [-0.12, 0.1]}, {'time': 0.35, 'value': [0, 0]}]},
            'inaccuracy': {'stand': 3.5, 'move': 4.5, 'sneak': 2.0, 'lie': 1.2, 'aim': aimacc},
            'melee': {'distance': 1, 'cooldown': 0.7, 'default': {'animation_type': 'melee_stock', 'distance': 1, 'range_angle': 40, 'cooldown': 0, 'damage': 1, 'knockback': 0.5, 'prep': 0.1}},
            'allow_attachment_types': ['scope', 'laser']})
        J(os.path.join(D, 'recipes/gun', gid + '.json'), {'type': 'tacz:gun_smith_table_crafting', 'result': {'type': 'gun', 'id': f'{NS}:{gid}'},
            'materials': [{'item': {'tag': 'forge:ingots/iron'}, 'count': 30 if gid == 'vss' else 26}, {'item': {'tag': 'minecraft:logs'}, 'count': 4 if gid == 'vss' else 1},
                          {'item': {'tag': 'forge:gems/lapis'}, 'count': 6}]})
        lang[f'zone.gun.{gid}.name'] = nm; lang[f'zone.gun.{gid}.desc'] = desc
    # патрон 9×39: модель и гильза — стандартные из TACZ (по ссылке), значок свой
    J(os.path.join(D, 'index/ammo', '9x39.json'), {'name': 'zone.ammo.9x39.name', 'display': f'{NS}:9x39_display', 'stack_size': 60, 'sort': 3})
    J(os.path.join(A, 'display/ammo', '9x39_display.json'), {'model': 'tacz:ammo/762x39', 'texture': 'tacz:ammo/uv/762x39', 'slot': f'{NS}:ammo/slot/9x39',
        'shell': {'model': 'tacz:shell/762x39_shell', 'texture': 'tacz:shell/762x39_shell'}, 'tracer_color': '#FFDDAA',
        'transform': {'scale': {'thirdperson': [0.9, 0.9, 0.9], 'ground': [0.9, 0.9, 0.9], 'fixed': [1.25, 1.25, 1.25]}}})
    ic = np.zeros((16, 16, 4), np.uint8)
    cv2.rectangle(ic, (5, 7), (10, 14), (60, 130, 180, 255), -1); cv2.rectangle(ic, (6, 2), (9, 6), (60, 70, 80, 255), -1); cv2.rectangle(ic, (6, 7), (7, 13), (110, 180, 220, 255), -1)
    cv2.imwrite(os.path.join(A, 'textures/ammo/slot', '9x39.png'), ic)
    J(os.path.join(D, 'recipes/ammo', '9x39.json'), {'type': 'tacz:gun_smith_table_crafting', 'result': {'type': 'ammo', 'id': f'{NS}:9x39', 'count': 30},
        'materials': [{'item': {'tag': 'forge:ingots/copper'}, 'count': 14}, {'item': {'tag': 'forge:gunpowder'}, 'count': 3}, {'item': {'tag': 'forge:ingots/iron'}, 'count': 2}]})
    J(os.path.join(A, 'lang', 'ru_ru.json'), lang)
    en = dict(lang); en.update({'zone.gun.as_val.name': 'AS Val', 'zone.gun.vss.name': 'VSS Vintorez', 'zone.ammo.9x39.name': '9x39 SP-6'})
    J(os.path.join(A, 'lang', 'en_us.json'), en)
    # превью
    rows = [np.concatenate([render(guns[g][0], 9.5, 440, 190), render(guns[g][0], 9.5, 440, 190, yaw=35, pitch=18)], 1) for g in ('as_val', 'vss')]
    prev = np.concatenate(rows, 0); prev[..., :3][prev[..., 3] == 0] = 200
    cv2.imwrite('/tmp/guns_prev.png', prev)
    cv2.imwrite('/tmp/guns_atlas.png', tex)

write_pack(); print('ok')
