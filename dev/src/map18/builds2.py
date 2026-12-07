import sys, os
sys.path.insert(0, os.path.expanduser('~/w/build/gen'))
from world import W, OPP
S = 'sbm:'; D = 'doomsday_decoration:'; Z = 'zcraft_decorations:'; T = 'tarkovdayz:'

def gable(w, x0, x1, z0, z1, y0, mat='dark_oak', overhang=1):
    """двускатная крыша вдоль x"""
    for i in range(0, 20):
        y = y0 + i; za = z0 - overhang + i; zb = z1 + overhang - i
        if za > zb: break
        for x in range(x0 - overhang, x1 + overhang + 1):
            if za == zb: w.set(x, y, za, mat + '_planks')
            else:
                w.set(x, y, za, mat + '_stairs', facing='south'); w.set(x, y, zb, mat + '_stairs', facing='north')
        for z in range(za + 1, zb):
            for x in (x0, x1):
                if z0 <= z <= z1: w.set(x, y, z, mat + '_planks')

def dk(seed=1):
    """Дом культуры: кирпич, колонный портик, зал со сценой и рядами стульев."""
    w = W(seed); X, ZL = 30, 22
    w.box(-2, -3, -2, X + 2, 0, ZL + 6, S + 'fundament')
    wall = S + 'kirpichpeschany'
    for y in range(1, 10):
        for x in range(X + 1): w.set(x, y, 0, wall); w.set(x, y, ZL, wall)
        for z in range(ZL + 1): w.set(0, y, z, wall); w.set(X, y, z, wall)
    w.box(1, 0, 1, X - 1, 0, ZL - 1, S + 'parket')
    w.clear(1, 1, 1, X - 1, 9, ZL - 1)
    w.box(0, 10, 0, X, 10, ZL, S + 'beton_2')
    for x in range(X + 1): w.set(x, 11, 0, S + 'belayastukaturka'); w.set(x, 11, ZL, S + 'belayastukaturka')
    for z in range(ZL + 1): w.set(0, 11, z, S + 'belayastukaturka'); w.set(X, 11, z, S + 'belayastukaturka')
    # высокие окна
    for x in range(3, X - 1, 4):
        for y in range(2, 8):
            w.set(x, y, 0, 'glass_pane' if not w.ch(0.15) else 'air'); w.set(x, y, ZL, 'glass_pane' if not w.ch(0.15) else 'air')
    for z in range(3, ZL - 1, 4):
        for y in range(2, 8): w.set(0, y, z, 'glass_pane'); w.set(X, y, z, 'glass_pane')
    # портик с колоннами и лестницей
    w.box(4, 0, ZL + 1, X - 4, 0, ZL + 4, 'smooth_stone')
    for i in range(3): w.box(4, -i, ZL + 5 + i, X - 4, -i, ZL + 5 + i, 'stone_brick_stairs', facing='north')
    for x in range(5, X - 3, 4):
        for y in range(1, 9): w.set(x, y, ZL + 3, 'quartz_pillar', axis='y')
    w.box(4, 9, ZL + 1, X - 4, 9, ZL + 4, 'smooth_quartz'); w.box(4, 10, ZL + 1, X - 4, 10, ZL + 4, 'smooth_quartz_slab', type='bottom')
    for x in range(6, X - 5): w.set(x, 9, ZL + 5, 'red_concrete' if x % 2 else 'white_concrete')
    for dx in (13, 14, 15, 16, 17):
        w.set(dx, 1, ZL, 'air'); w.set(dx, 2, ZL, 'air'); w.set(dx, 3, ZL, 'air')
    # сцена и ряды стульев
    w.box(2, 1, 1, X - 2, 2, 5, 'dark_oak_planks'); w.box(2, 3, 1, X - 2, 3, 1, 'red_wool')
    for x in range(2, X - 1): w.set(x, 3, 5, 'dark_oak_slab', type='bottom')
    for z in range(8, ZL - 3, 2):
        for x in list(range(3, 13)) + list(range(18, X - 2)):
            if not w.ch(0.12): w.set(x, 1, z, S + w.pick('stul', 'stul_2', 'stulkorich'), facing='north')
            elif w.ch(0.5): w.set(x, 1, z, S + 'musor', facing='north')
    for x in (8, 15, 22):
        w.set(x, 9, 12, S + 'lustraoff')
    w.set(15, 3, 3, S + 'kover_1', facing='south')
    return w

def water_tower(seed=1):
    w = W(seed)
    for y in range(0, 18):
        for x in range(5):
            for z in range(5):
                if x in (0, 4) or z in (0, 4): w.set(x, y, z, S + 'krasniykirpich')
    w.set(2, 1, 4, 'iron_door', facing='south', half='lower'); w.set(2, 2, 4, 'iron_door', facing='south', half='upper')
    for y in range(1, 17): w.set(2, y, 1, 'ladder', facing='south')
    for x in range(-2, 7):
        for z in range(-2, 7):
            for y in (18, 23):
                w.set(x, y, z, 'iron_block' if y == 18 else 'smooth_stone_slab', type='bottom') if y == 23 else w.set(x, y, z, 'iron_block')
            if x in (-2, 6) or z in (-2, 6):
                for y in range(19, 23): w.set(x, y, z, 'iron_block' if not w.ch(0.08) else 'iron_bars')
    w.set(2, 24, 2, 'lightning_rod')
    return w

def monument(seed=1):
    """обелиск со звездой на площади"""
    w = W(seed)
    w.box(0, 0, 0, 6, 0, 6, 'polished_andesite'); w.box(1, 1, 1, 5, 1, 5, 'polished_andesite')
    w.box(2, 2, 2, 4, 3, 4, 'polished_granite')
    for y in range(4, 14): w.set(3, y, 3, 'smooth_stone')
    for (dx, dz) in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        pass
    w.set(3, 14, 3, 'red_concrete'); w.set(2, 14, 3, 'red_concrete'); w.set(4, 14, 3, 'red_concrete'); w.set(3, 15, 3, 'red_concrete')
    w.set(3, 4, 6, 'red_wool'); w.set(3, 2, 5, D + 'parkbenches', facing='south') if False else None
    for (x, z) in ((0, 0), (6, 0), (0, 6), (6, 6)): w.set(x, 1, z, 'red_carpet')
    return w

def barn(seed=1, L=40):
    """коровник: кирпичный низ, деревянный верх, длинная двускатная крыша"""
    w = W(seed); X, ZL = L, 12
    w.box(0, -2, 0, X, 0, ZL, 'cobblestone')
    for y in range(1, 6):
        for x in range(X + 1):
            m = S + 'krasniykirpich' if y <= 3 else 'spruce_planks'
            w.set(x, y, 0, m); w.set(x, y, ZL, m)
        for z in range(ZL + 1):
            m = S + 'krasniykirpich' if y <= 3 else 'spruce_planks'
            w.set(0, y, z, m); w.set(X, y, z, m)
    w.clear(1, 1, 1, X - 1, 5, ZL - 1)
    w.box(1, 0, 1, X - 1, 0, ZL - 1, 'coarse_dirt')
    for x in range(1, X): w.set(x, 0, ZL // 2, 'stone_bricks')
    for x in range(2, X - 1, 3):
        w.set(x, 3, 0, 'iron_bars' if not w.ch(0.3) else 'air'); w.set(x, 3, ZL, 'iron_bars' if not w.ch(0.3) else 'air')
        for z in (1, ZL - 1):
            w.set(x, 1, z + (1 if z == 1 else -1), 'spruce_fence')
            if w.ch(0.4): w.set(x, 1, z, w.pick('hay_block', 'composter', S + 'musor', 'bone_block'), axis='y', facing='north')
    for z in (5, 6, 7): w.set(0, 1, z, 'air'); w.set(0, 2, z, 'air'); w.set(0, 3, z, 'air'); w.set(X, 1, z, 'air'); w.set(X, 2, z, 'air')
    gable(w, 0, X, 0, ZL, 6, 'spruce')
    for _ in range(int(X * 0.8)):
        x = w.r.randint(1, X - 1); z = w.r.randint(0, ZL)
        for y in range(6, 14):
            if w.get(x, y, z) and 'spruce' in w.get(x, y, z) and w.ch(0.25): w.set(x, y, z, 'air')
    return w

def silo(seed=1, h=16):
    w = W(seed); r = 4
    for y in range(0, h):
        for x in range(-r, r + 1):
            for z in range(-r, r + 1):
                d = (x * x + z * z) ** 0.5
                if r - 0.6 <= d <= r + 0.4: w.set(x + r, y, z + r, S + 'beton' if y % 4 else S + 'beton_2')
    for x in range(-r, r + 1):
        for z in range(-r, r + 1):
            if x * x + z * z <= r * r: w.set(x + r, h, z + r, 'iron_block' if (x + z) % 2 else 'light_gray_concrete')
    for y in range(0, h): w.set(r, y, 2 * r + 1, 'ladder', facing='south')
    return w

def shed(seed=1, L=18):
    """навес для техники"""
    w = W(seed); X, ZL = L, 9
    w.box(0, 0, 0, X, 0, ZL, 'gravel')
    for x in range(0, X + 1, 6):
        for z in (0, ZL):
            for y in range(1, 6): w.set(x, y, z, 'iron_bars')
    w.box(-1, 6, -1, X + 1, 6, ZL + 1, S + 'shifer')
    for x in range(X + 1):
        for y in range(1, 6): w.set(x, y, 0, 'iron_block' if y < 4 else 'iron_bars')
    for _ in range(10):
        x = w.r.randint(1, X - 1); z = w.r.randint(1, ZL - 1)
        w.set(x, 1, z, w.pick(S + 'pokrishka', T + 'barrel', D + 'barrel', 'anvil', 'hay_block', S + 'musor'), facing='south')
    if w.ch(0.8): w.set(X // 2, 1, ZL // 2, D + w.pick('blackpickuptruck', 'bluepickuptruck', 'brownpickuptruck'), facing='south')
    return w

def hut(seed=1):
    """охотничья избушка"""
    w = W(seed); X, ZL = 6, 6
    w.box(0, 0, 0, X, 0, ZL, 'spruce_planks')
    for y in (1, 2, 3):
        for x in range(X + 1): w.set(x, y, 0, 'spruce_log', axis='x'); w.set(x, y, ZL, 'spruce_log', axis='x')
        for z in range(ZL + 1): w.set(0, y, z, 'spruce_log', axis='z'); w.set(X, y, z, 'spruce_log', axis='z')
    w.clear(1, 1, 1, X - 1, 3, ZL - 1)
    w.set(3, 1, ZL, 'spruce_door', facing='north', half='lower', hinge='left'); w.set(3, 2, ZL, 'spruce_door', facing='north', half='upper', hinge='left')
    w.set(0, 2, 3, 'glass_pane'); w.set(X, 2, 3, 'glass_pane')
    gable(w, 0, X, 0, ZL, 4, 'spruce')
    w.set(1, 1, 1, S + 'krovat', facing='south'); w.set(5, 1, 1, 'barrel', facing='up'); w.set(5, 1, 3, S + 'stol', facing='west')
    w.set(4, 1, 3, S + 'stul', facing='east'); w.set(1, 1, 4, 'furnace', facing='east'); w.set(3, 3, 3, 'lantern', hanging='true')
    w.set(2, 1, 4, S + 'kovernapolny_2', facing='north'); w.set(5, 1, 5, 'cobweb')
    return w

def pier(seed=1, L=14):
    w = W(seed)
    for z in range(L):
        for x in range(3): w.set(x, 0, z, 'spruce_planks' if not w.ch(0.08) else 'air')
        if z % 4 == 0:
            for x in (0, 2):
                for y in range(-4, 0): w.set(x, y, z, 'spruce_log', axis='y')
    w.set(0, 1, L - 1, 'spruce_fence'); w.set(2, 1, L - 1, 'spruce_fence'); w.set(1, 1, L - 2, 'barrel', facing='up')
    return w

def camp(seed=1):
    w = W(seed)
    w.set(3, 1, 3, 'campfire', lit='false')
    for (x, z, a) in ((1, 3, 'z'), (5, 3, 'z'), (3, 1, 'x'), (3, 5, 'x')): w.set(x, 1, z, 'stripped_spruce_log', axis=a)
    w.set(6, 1, 1, Z + 'trash_bag_1', facing='south'); w.set(0, 1, 5, T + 'barrel', facing='south')
    return w

def nii_main(seed=1, floors=4):
    """корпус НИИ: белая штукатурка, ленточные окна, коридор, лаборатории, лестница вниз в бункер"""
    w = W(seed); X, ZL, H = 44, 20, 4
    top = floors * H + 1
    w.box(-1, -3, -1, X + 1, 0, ZL + 1, S + 'fundament')
    for f in range(floors):
        y = f * H + 1
        if f: w.box(0, y - 1, 0, X, y - 1, ZL, S + 'beton_2')
        for x in range(X + 1):
            for z in (0, ZL):
                for dy in range(H):
                    w.set(x, y + dy, z, S + ('belayastukaturka' if dy != H - 1 else 'beton'))
        for z in range(ZL + 1):
            for x in (0, X):
                for dy in range(H): w.set(x, y + dy, z, S + ('belayastukaturka' if dy != H - 1 else 'beton'))
        w.box(1, y - 1, 1, X - 1, y - 1, ZL - 1, S + w.pick('linolium', 'linolium_2', 'belayaplitka4'))
        w.clear(1, y, 1, X - 1, y + H - 2, ZL - 1)
        # ленточные окна
        for x in range(2, X - 1):
            if x % 6 == 0: continue
            for z in (0, ZL):
                w.set(x, y + 1, z, 'air' if w.ch(0.12) else 'glass_pane')
                w.set(x, y + 2, z, 'air' if w.ch(0.08) else 'glass_pane')
        # коридор посередине, кабинеты по сторонам
        cz = ZL // 2
        for x in range(1, X):
            for dy in range(H - 1):
                w.set(x, y + dy, cz - 2, S + 'belayastukaturka'); w.set(x, y + dy, cz + 2, S + 'belayastukaturka')
        for x in range(1, X):
            if x % 8 == 0:
                for z in list(range(1, cz - 2)) + list(range(cz + 3, ZL)):
                    for dy in range(H - 1): w.set(x, y + dy, z, S + 'belayastukaturka')
        for x in range(4, X, 8):
            for zz in (cz - 2, cz + 2):
                w.set(x, y, zz, 'iron_door' if w.ch(0.6) else 'air', facing='south' if zz > cz else 'north', half='lower', open='true')
                w.set(x, y + 1, zz, 'iron_door' if w.get(x, y, zz) == 'minecraft:iron_door' else 'air', facing='south' if zz > cz else 'north', half='upper', open='true')
        for x in range(3, X - 1, 6): w.set(x, y + H - 2, cz, S + 'lampa1podezdon1')
        # лаборатории
        for x0 in range(1, X - 7, 8):
            for (z0, z1, f2) in ((1, cz - 3, 'south'), (cz + 3, ZL - 1, 'north')):
                kind = w.r.randint(0, 3)
                for x in range(x0 + 1, x0 + 7):
                    if kind == 0:   # лабораторные столы
                        w.set(x, y, z0, S + 'pismennystol', facing='south'); w.set(x, y + 1, z0, w.pick('brewing_stand', 'flower_pot', 'air', S + 'nastolnayalampa_1vkl'))
                        if x % 2: w.set(x, y, z0 + 2, S + 'stul', facing='north')
                    elif kind == 1:  # шкафы с документами
                        w.set(x, y, z1, S + w.pick('kniznyshkaf_1golub_1', 'kniznyskaf_1laksvetl_1'), facing='north')
                        if w.ch(0.3): w.set(x, y, z0 + 1, 'white_carpet')
                    elif kind == 2:  # приборы
                        w.set(x, y, z0, S + w.pick('elektroshit1', 'elektroshit2', 'elektroshitoksin'), facing='south')
                        w.set(x, y + 1, z0, S + 'televizor', facing='south') if w.ch(0.4) else None
                    else:           # разгром
                        if w.ch(0.5): w.set(x, y, w.r.randint(z0, z1), w.pick(S + 'musor', 'cobweb', Z + 'trash_bag_1', S + 'stul'), facing='north')
    # лестничная клетка (восток) и спуск в бункер
    for f in range(floors - 1):
        y = f * H + 1
        for i in range(H):
            w.set(X - 3, y + i, 2 + i, 'stone_brick_stairs', facing='south'); w.set(X - 2, y + i, 2 + i, 'stone_brick_stairs', facing='south')
            for k in (1, 2, 3):
                if y + i + k < y + H + 2: w.set(X - 3, y + i + k, 2 + i, 'air'); w.set(X - 2, y + i + k, 2 + i, 'air')
    # шахта вниз (на запад): люк и лестница до бункера
    for y in range(-30, 1):
        w.set(2, y, 2, 'air'); w.set(2, y, 3, 'ladder', facing='north') if y < 1 else None
        for (a, b) in ((1, 1), (2, 1), (3, 1), (1, 2), (3, 2), (1, 3), (2, 4), (3, 3), (1, 4), (3, 4)):
            if y < 0: w.set(a, y, b, S + 'beton')
    w.set(2, 1, 2, 'iron_trapdoor', facing='south', half='top', open='true')
    w.set(2, 0, 3, 'ladder', facing='north')
    # крыша
    w.box(0, top - 1, 0, X, top - 1, ZL, S + 'beton')
    for x in range(X + 1): w.set(x, top, 0, S + 'belayastukaturka'); w.set(x, top, ZL, S + 'belayastukaturka')
    for z in range(ZL + 1): w.set(0, top, z, S + 'belayastukaturka'); w.set(X, top, z, S + 'belayastukaturka')
    for y in range(top, top + 10): w.set(8, y, 6, 'iron_bars'); w.set(36, y, 14, 'iron_bars')
    w.set(8, top + 10, 6, 'lightning_rod'); w.set(36, top + 10, 14, 'lightning_rod')
    w.box(18, top, 8, 24, top + 2, 12, 'iron_block'); w.box(19, top + 3, 9, 23, top + 3, 11, 'iron_bars')
    # вход
    for x in (21, 22, 23): w.set(x, 1, ZL, 'air'); w.set(x, 2, ZL, 'air')
    w.set(22, 1, ZL, S + 'vhodnayadverzakrr', facing='south')
    w.box(19, 4, ZL + 1, 25, 4, ZL + 3, 'smooth_stone_slab', type='bottom')
    for x in range(17, 28): w.set(x, 3, ZL, 'blue_concrete' if x % 3 else 'white_concrete')
    return w

def lab(seed=1):
    """подземная лаборатория: сетка коридоров, лаборатории, камеры, серверная, генераторная, затопленный и обрушенный участки.
       Точка (2,_,2) — низ шахты из корпуса НИИ."""
    w = W(seed); r = w.r
    X, ZL, H = 70, 60, 5
    w.box(-1, -1, -1, X + 1, H + 1, ZL + 1, S + 'beton')
    w.clear(0, 0, 0, X, H, ZL)   # будет заново разбито стенами
    w.box(0, 0, 0, X, H, ZL, S + 'beton_2')
    def room(x0, z0, x1, z1, kind):
        w.clear(x0, 1, z0, x1, H - 1, z1)
        w.box(x0, 0, z0, x1, 0, z1, S + w.pick('belayaplitka4', 'linolium_2', 'beton'))
        for x in range(x0 + 2, x1 - 1, 4):
            for z in range(z0 + 2, z1 - 1, 4): w.set(x, H, z, 'sea_lantern' if not w.ch(0.35) else S + 'beton_3_293')
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if x in (x0, x1) or z in (z0, z1): pass
        if kind == 'lab':
            for x in range(x0 + 1, x1):
                w.set(x, 1, z0, S + 'pismennystol', facing='south'); w.set(x, 2, z0, w.pick('brewing_stand', 'air', 'flower_pot', S + 'nastolnayalampa_2vkl'))
                w.set(x, 1, z1, S + w.pick('kniznyshkaf_1golub_1', 'elektroshit1'), facing='north')
            for x in range(x0 + 2, x1 - 1, 3): w.set(x, 1, (z0 + z1) // 2, 'white_concrete'); w.set(x, 2, (z0 + z1) // 2, w.pick('glass', 'tinted_glass', 'air'))
        elif kind == 'cells':
            for x in range(x0 + 1, x1, 4):
                for z in range(z0 + 1, z1):
                    for y in (1, 2, 3):
                        w.set(x, y, z, 'iron_bars' if not (z == (z0 + z1) // 2 and w.ch(0.4)) else 'air')
                w.set(x + 2, 1, z0 + 1, w.pick('bone_block', S + 'musor', 'cobweb'), axis='y', facing='south')
        elif kind == 'servers':
            for x in range(x0 + 1, x1, 2):
                for z in range(z0 + 1, z1 - 1):
                    for y in (1, 2):
                        w.set(x, y, z, S + w.pick('elektroshit1', 'elektroshit2', 'elektroshit3', 'elektroshitoksin'), facing='east')
        elif kind == 'generator':
            for x in range(x0 + 2, x1 - 1, 4):
                w.box(x, 1, z0 + 2, x + 1, 3, z1 - 2, 'iron_block'); w.set(x, 4, (z0 + z1) // 2, 'lightning_rod')
            for z in range(z0 + 1, z1): w.set(x0 + 1, 1, z, w.pick('chain', D + 'barrel', T + 'barrel'), axis='y', facing='east')
        elif kind == 'storage':
            for x in range(x0 + 1, x1):
                for z in range(z0 + 1, z1):
                    if (x + z) % 3 == 0 and w.ch(0.7): w.set(x, 1, z, w.pick(Z + 'ammobox_%d' % r.randint(1, 15), 'barrel', D + 'barrel', T + 'barrel'), facing='south')
        elif kind == 'flooded':
            for x in range(x0, x1 + 1):
                for z in range(z0, z1 + 1): w.set(x, 1, z, 'water', level=0)
            for _ in range(6): w.set(r.randint(x0, x1), 2, r.randint(z0, z1), 'cobweb')
        elif kind == 'collapse':
            for x in range(x0, x1 + 1):
                for z in range(z0, z1 + 1):
                    hh = r.randint(1, H - 1) if w.ch(0.6) else 0
                    for y in range(1, hh + 1): w.set(x, y, z, w.pick('gravel', 'cobblestone', S + 'beton', 'andesite'))
        elif kind == 'office':
            for x in range(x0 + 2, x1 - 1, 3):
                w.set(x, 1, z0 + 2, S + 'pismennystol', facing='south'); w.set(x, 1, z0 + 3, S + 'stul', facing='north')
                w.set(x, 2, z0 + 2, S + 'televizor', facing='south') if w.ch(0.5) else None
            w.set(x1 - 1, 1, z1 - 1, S + 'krovat', facing='north')
        for _ in range(4): w.set(r.randint(x0, x1), 1, r.randint(z0, z1), w.pick('cobweb', S + 'musor', Z + 'trash_bag_2', 'air'), facing='north') if kind not in ('flooded',) else None
    # коридоры
    for z in (2, 30, 56):
        w.clear(1, 1, z - 1, X - 1, 3, z + 1); w.box(1, 0, z - 1, X - 1, 0, z + 1, S + 'beton')
        for x in range(3, X, 6): w.set(x, 4, z, S + 'lampa1podezdon1') if not w.ch(0.3) else None
    for x in (2, 35, 68):
        w.clear(x - 1, 1, 1, x + 1, 3, ZL - 1); w.box(x - 1, 0, 1, x + 1, 0, ZL - 1, S + 'beton')
        for z in range(3, ZL, 6): w.set(x, 4, z, S + 'lampa1podezdon1') if not w.ch(0.3) else None
    kinds = ['lab', 'cells', 'servers', 'generator', 'storage', 'flooded', 'lab', 'office', 'collapse', 'cells', 'lab', 'storage']
    rooms = [(5, 5, 31, 26), (39, 5, 65, 26), (5, 34, 31, 52), (39, 34, 65, 52)]
    i = 0
    for (x0, z0, x1, z1) in rooms:
        mx = (x0 + x1) // 2
        for (a, b) in ((x0, mx - 1), (mx + 1, x1)):
            k = kinds[i % len(kinds)]; i += 1
            room(a, z0, b, z1, k)
            # двери в коридор
            dz = z0 - 1 if z0 > 30 or z0 < 10 else z1 + 1
            for dzz in (z0 - 1, z1 + 1):
                if 1 <= dzz <= ZL - 1:
                    cx = (a + b) // 2
                    w.set(cx, 1, dzz, 'iron_door', facing='south', half='lower', open='true'); w.set(cx, 2, dzz, 'iron_door', facing='south', half='upper', open='true')
                    for dz2 in (dzz - 1, dzz + 1):
                        pass
    # гермодверь у шахты и пост охраны
    w.box(1, 1, 1, 3, 3, 3, 'air')
    w.set(4, 1, 2, 'iron_block'); w.set(4, 3, 2, 'iron_block')
    w.set(6, 1, 1, S + 'stol', facing='south'); w.set(6, 1, 3, S + 'elektroshitotkritiy', facing='north')
    return w
