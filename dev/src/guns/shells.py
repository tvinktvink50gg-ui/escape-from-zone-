"""Свои гильзы по калибрам: восьмигранное сечение из двух кубиков (второй повёрнут на 45° вокруг оси), длина вдоль z.
Размеры — реальные (мм) × K, как у гильз TACZ (5,56 мм ≈ 1,5 единицы). Цвета: латунь, лакированная сталь (зелёная/серая),
капсюль, тёмное дуло. Пишется в assets/<ns>/geo_models/shell/<id>.json и textures/shell/<id>.png."""
import os, json, math
import numpy as np, cv2

K = 0.034
# id: (длина, Ø фланца, Ø у донца, Ø у ската, начало ската, Ø дульца, фланцевая?, материал)
CAL = {
    '9x39':    (38.7, 11.35, 11.35, 11.0, 29.0, 10.1, False, 'steel_green'),     # СП-5/СП-6: короткая, почти без ската, лакированная сталь
    '762x54r': (53.7, 14.4, 12.37, 11.6, 41.0, 8.5, True, 'steel_green'),       # 7,62×54R ПКП: с фланцем, лакированная сталь
    '556x45':  (44.7, 9.6, 9.6, 9.0, 36.5, 6.4, False, 'brass'),                # 5,56×45: латунь, длинный скат
    '792x57':  (57.0, 11.95, 11.95, 11.1, 47.0, 8.9, False, 'brass_dark'),       # 7,92×57 Маузер: латунь потемнее
    '303':     (56.4, 13.7, 11.6, 10.6, 44.0, 8.6, True, 'brass'),               # .303 British: с фланцем, латунь
    '545x39':  (39.8, 10.0, 10.0, 9.2, 30.5, 6.3, False, 'steel_green'),       # 5,45×39: лакированная сталь, узкое дульце
    '762x51':  (51.2, 11.9, 11.9, 11.5, 39.6, 8.8, False, 'brass'),            # 7,62×51 НАТО: латунь
    '9x19':    (19.2, 9.96, 9.96, 9.8, 18.2, 9.65, False, 'brass'),            # 9×19: короткая латунь почти без ската
    '57x28':   (28.9, 7.95, 7.95, 7.6, 21.0, 5.7, False, 'brass'),            # 5,7×28 (P90): тонкая длинная латунь
    '46x30':   (30.5, 8.0, 8.0, 7.7, 23.0, 5.3, False, 'brass'),             # 4,6×30 (MP7)
    '12g':     (70.0, 22.5, 20.5, 20.5, 69.0, 20.5, True, 'red12'),          # 12 калибр: красная пластиковая гильза с латунным донцем
    '762x25':  (24.7, 9.9, 9.7, 9.4, 17.6, 8.5, False, 'brass'),               # 7,62×25 ТТ
    '45acp':   (22.8, 12.0, 12.0, 12.0, 21.8, 12.0, False, 'brass'),           # .45 ACP: толстая короткая латунь
}
PAL = {'brass': (88, 170, 214), 'brass_d': (50, 120, 168), 'brass_dark': (60, 130, 175), 'brass_dark_d': (38, 90, 128),
       'steel_green': (70, 98, 92), 'steel_green_d': (46, 66, 62), 'primer': (60, 110, 190), 'red12': (40, 40, 165), 'red12_d': (88, 170, 214), 'mouth': (25, 25, 25)}
ORDER = list(PAL)                                         # пиксель палитры: x = номер цвета, y = 0

def _uv(col):
    i = ORDER.index(col); f = {'uv': [i * 2, 0], 'uv_size': [1, 1]}
    return {k: f for k in ('north', 'south', 'east', 'west', 'up', 'down')}

def _seg(cubes, z0, z1, d, col):
    """восьмигранник диаметром d от z0 до z1"""
    s = d * 0.924
    for rot in (0, 45):
        c = {'origin': [-s / 2, -s / 2, z0], 'size': [s, s, z1 - z0], 'uv': _uv(col)}
        if rot: c['rotation'] = [0, 0, 45]; c['pivot'] = [0, 0, 0]
        cubes.append(c)

def geo(cid):
    L, rim, base, sh_d, sh_z, neck, rimmed, mat = CAL[cid]
    S = lambda mm: mm * K
    z0 = -S(L) / 2; Z = lambda mm: z0 + S(mm)
    cubes = []
    _seg(cubes, Z(0), Z(1.5), S(rim), mat + '_d')                              # фланец / донце
    if mat == 'red12': _seg(cubes, Z(1.5), Z(10), S(base * 1.01), 'red12_d')   # латунная головка дробовой гильзы
    if not rimmed: _seg(cubes, Z(1.5), Z(3.2), S(base * 0.84), mat + '_d')     # проточка под экстрактор
    _seg(cubes, Z(1.5 if rimmed else 3.2), Z(sh_z * 0.55), S(base), mat)       # корпус с лёгким сужением
    _seg(cubes, Z(sh_z * 0.55), Z(sh_z), S((base + sh_d) / 2), mat)
    n = 3                                                                        # скат ступеньками
    for i in range(n):
        a, b = sh_z + (L - sh_z) * 0.35 * i / n, sh_z + (L - sh_z) * 0.35 * (i + 1) / n
        _seg(cubes, Z(a), Z(b), S(sh_d + (neck - sh_d) * (i + 0.5) / n), mat)
    _seg(cubes, Z(sh_z + (L - sh_z) * 0.35), Z(L), S(neck), mat)               # дульце
    p = S(4.5) * 0.9                                                             # капсюль на донце
    cubes.append({'origin': [-p / 2, -p / 2, Z(0) - 0.01], 'size': [p, p, 0.012], 'uv': _uv('primer')})
    m = S(neck) * 0.62                                                           # дуло изнутри тёмное
    cubes.append({'origin': [-m / 2, -m / 2, Z(L) - 0.005], 'size': [m, m, 0.012], 'uv': _uv('mouth')})
    return {'format_version': '1.12.0', 'minecraft:geometry': [{
        'description': {'identifier': 'geometry.zone_shell_' + cid, 'texture_width': 32, 'texture_height': 2,
                        'visible_bounds_width': 3, 'visible_bounds_height': 2, 'visible_bounds_offset': [0, 0.5, 0]},
        'bones': [{'name': 'shell', 'pivot': [0, 0, 0], 'cubes': cubes}]}]}

def texture():
    img = np.zeros((2, 32, 4), np.uint8)
    for i, k in enumerate(ORDER):
        img[:, i * 2:i * 2 + 2, :3] = PAL[k]; img[:, i * 2:i * 2 + 2, 3] = 255
    return img

def write(assets_ns_dir):
    """assets_ns_dir — …/assets/<ns>"""
    g = os.path.join(assets_ns_dir, 'geo_models', 'shell'); t = os.path.join(assets_ns_dir, 'textures', 'shell')
    os.makedirs(g, exist_ok=True); os.makedirs(t, exist_ok=True)
    tex = texture()
    for cid in CAL:
        json.dump(geo(cid), open(os.path.join(g, cid + '_shell.json'), 'w'))
        cv2.imwrite(os.path.join(t, cid + '_shell.png'), tex)
