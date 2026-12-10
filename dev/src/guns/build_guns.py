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
    def tube(s, bone, cy, r, z0, z1, mat, cx=0.0):
        """восьмигранная труба вдоль Z"""
        s.box(bone, (cx - r, cy - r * .42, z0), (cx + r, cy + r * .42, z1), mat)
        s.box(bone, (cx - r * .42, cy - r, z0), (cx + r * .42, cy + r, z1), mat)
        s.box(bone, (cx - r * .72, cy - r * .72, z0 + .001), (cx + r * .72, cy + r * .72, z1 - .001), mat)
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
    G.box('cover', (-0.9, 8.05, -5.6), (0.9, 10.25, 5.8), 'steel')                 # ствольная коробка
    G.box('cover', (-0.7, 10.25, -5.4), (0.7, 10.5, 5.6), 'steel')
    G.box('lower', (-0.95, 6.6, -6.2), (0.95, 8.05, 5.8), 'steel')
    G.box('lower', (-0.85, 5.6, -4.9), (0.85, 6.6, -1.8), 'steel')                 # горловина магазина
    G.box('lower', (-0.25, 4.85, -0.7), (0.25, 5.05, 2.3), 'steel')                # спусковая скоба
    G.box('lower', (-0.25, 5.05, -0.7), (0.25, 6.6, -0.5), 'steel')
    G.box('lower', (-0.15, 5.4, 0.3), (0.15, 6.6, 0.55), 'steel')                  # спуск
    for i in range(5):                                                             # пистолетная рукоять, отклонена назад
        y1 = 6.6 - i * 0.95; y0 = y1 - 0.95; dz = i * 0.3
        G.box('grip', (-0.68, y0, 2.0 + dz), (0.68, y1, 3.9 + dz), grip_mat)
    G.box('grip', (-0.72, 1.7, 3.1), (0.72, 1.95, 5.3), grip_mat)
    G.box('selector', (0.95, 8.25, -4.6), (1.08, 8.7, 1.6), 'steel')               # переводчик
    G.box('bolt', (0.9, 8.85, -4.4), (1.7, 9.3, -3.6), 'steel')                     # рукоятка затвора
    G.box('cover', (-0.6, 10.25, -5.7), (0.6, 10.95, -4.5), 'steel')               # прицел (целик)
    G.box('cover', (-0.6, 10.95, -5.7), (-0.12, 11.05, -4.5), 'steel'); G.box('cover', (0.12, 10.95, -5.7), (0.6, 11.05, -4.5), 'steel')
    G.box('mag_release', (-0.2, 5.6, -1.8), (0.2, 6.0, -1.4), 'steel')
    for b in ('bullet_in_mag', 'bullet', 'bullet_in_barrel'):                      # патроны
        z = -6.6 if b == 'bullet_in_barrel' else -4.0
        G.box(b, (-0.22, 6.75 if b != 'bullet_in_barrel' else 8.3, z), (0.22, 7.2 if b != 'bullet_in_barrel' else 8.75, z + 2.2), 'brass')

def suppressor(G, hg_mat, hg_len):
    G.tube('barrel', 8.5, 1.05, -23.6, -6.3, 'sup')
    G.tube('barrel', 8.5, 0.95, -24.0, -23.6, 'steel')
    G.tube('barrel', 8.5, 1.2, -6.7, -6.2, 'steel')
    G.box('barrel', (-0.5, 9.45, -21.5), (0.5, 10.05, -20.9), 'steel')              # мушка
    G.box('barrel', (-0.08, 10.05, -21.3), (0.08, 10.82, -21.1), 'steel')
    for sx in (-1, 1): G.box('barrel', (sx * 0.45 - 0.05, 10.05, -21.4), (sx * 0.45 + 0.05, 10.9, -21.0), 'steel')
    G.tube('handguard_default', 8.5, 1.38, -6.6 - hg_len, -6.6, hg_mat)            # цевьё

def mag(G, rounds):
    n = 4 if rounds >= 20 else 2
    for i in range(n):
        y1 = 6.4 - i * 1.15; y0 = y1 - 1.15; dz = -i * 0.3
        G.box('mag_standard', (-0.55, y0, -4.7 + dz), (0.55, y1, -1.9 + dz), 'poly')
        G.box('mag_standard', (-0.6, y0 + 0.4, -4.75 + dz), (0.6, y0 + 0.6, -1.85 + dz), 'poly')   # ребро
    yb = 6.4 - n * 1.15
    G.box('mag_standard', (-0.66, yb - 0.3, -4.9 - (n - 1) * 0.3), (0.66, yb, -1.7 - (n - 1) * 0.3), 'poly')

def val():
    G = Gun(); skeleton(G, 'ak74m'); receiver(G, 'poly'); suppressor(G, 'poly', 6.8); mag(G, 20)
    # складной скелетный приклад: верхняя трубка, наклонная нижняя, затыльник
    G.box('stock_default', (-0.85, 6.4, 5.8), (0.85, 9.2, 6.7), 'steel')
    G.box('stock_default', (-0.25, 8.35, 6.7), (0.25, 8.85, 15.9), 'tube')
    for i in range(6):
        z0 = 6.7 + i * 1.55; y = 6.3 - i * 0.36
        G.box('stock_default', (-0.25, y - 0.5, z0), (0.25, y, z0 + 1.6), 'tube')
    G.box('stock_default', (-0.7, 3.9, 15.9), (0.7, 9.1, 16.8), 'steel')
    G.box('stock_default', (-0.75, 3.8, 16.8), (0.75, 9.2, 17.2), 'rubber')
    return G

def vss():
    G = Gun(); skeleton(G, 'ak74m'); receiver(G, 'wood'); suppressor(G, 'wood', 7.6); mag(G, 10)
    # деревянный приклад с проёмом под большой палец
    G.box('stock_default', (-0.8, 7.5, 5.8), (0.8, 9.15, 16.9), 'wood2')               # гребень
    G.box('stock_default', (-0.8, 3.6, 10.6), (0.8, 7.5, 16.9), 'wood2')               # пятка
    G.box('stock_default', (-0.8, 3.0, 13.2), (0.8, 3.6, 16.9), 'wood2')
    G.box('stock_default', (-0.75, 5.2, 5.8), (0.75, 7.5, 7.2), 'wood2')               # перемычка у рукояти
    G.box('stock_default', (-0.85, 2.9, 16.9), (0.85, 9.2, 17.3), 'rubber')
    G.box('stock_default', (-0.85, 9.15, 7.5), (0.85, 9.6, 13.0), 'wood')              # щека
    return G

# ================= иконки =================
def render(G, scale, w, h, silhouette=False):
    img = np.zeros((h, w, 4), np.uint8)
    cubes = [(c, b) for n in G.order for b in [G.bones[n]] for c in b['cubes'] if not n.endswith('_pos')]
    cubes.sort(key=lambda t: t[0]['origin'][0])
    for c, b in cubes:
        (x0, y0, z0), (sx, sy, sz) = c['origin'], c['size']
        u, v = c['uv']['west']['uv']; col = ATL[int(v) + 1, int(u) + 1, :3]
        col = (240, 240, 240) if silhouette else tuple(int(min(255, q * 1.5)) for q in col[::-1])
        p0 = (int(w / 2 + (z0 + 3.5) * scale), int(h - (y0 - 1) * scale)); p1 = (int(w / 2 + (z0 + sz + 3.5) * scale), int(h - (y0 + sy - 1) * scale))
        cv2.rectangle(img, (min(p0[0], p1[0]), min(p0[1], p1[1])), (max(p0[0], p1[0]), max(p0[1], p1[1])), (*col, 255), -1)
    return cv2.flip(img, 1)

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
        cv2.imwrite(os.path.join(A, 'textures/gun/slot', gid + '.png'), render(G, 2.2, 64, 32))
        cv2.imwrite(os.path.join(A, 'textures/gun/hud', gid + '.png'), render(G, 4.4, 128, 64, True))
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
    prev = np.concatenate([render(guns['as_val'][0], 9, 420, 170), render(guns['vss'][0], 9, 420, 170)], 1)
    cv2.imwrite('/tmp/guns_prev.png', prev)
    cv2.imwrite('/tmp/guns_atlas.png', tex)

write_pack(); print('ok')
