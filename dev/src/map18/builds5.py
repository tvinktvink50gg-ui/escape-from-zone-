"""Этап 4: военный завод (цех с кран-балкой и станками, склад, труба, вышки, контейнеры) и лагеря."""
from world import W
S = 'sbm:'; D = 'doomsday_decoration:'; Z = 'zcraft_decorations:'; T = 'tarkovdayz:'; K = 'stalkercubedr:'


def workshop(seed=1, X=56, ZL=28, HH=12):
    """производственный цех: стальной каркас, ленточное остекление, фонарь на крыше, кран-балка, станки, конвейер, ворота на +Z"""
    w = W(seed); r = w.r
    w.box(-1, -2, -1, X + 1, 0, ZL + 1, S + 'fundament'); w.box(0, 0, 0, X, 0, ZL, S + 'beton')
    for y in range(1, HH + 1):
        for x in range(X + 1):
            for z in (0, ZL):
                m = 'iron_block' if x % 8 == 0 else ('glass_pane' if 7 <= y <= 9 and not w.ch(0.18) else ('air' if 7 <= y <= 9 else w.pick('light_gray_concrete', 'light_gray_concrete', 'gray_concrete', S + 'beton_2')))
                w.set(x, y, z, m)
        for z in range(ZL + 1):
            for x in (0, X):
                m = 'iron_block' if z % 7 == 0 else ('glass_pane' if 7 <= y <= 9 and not w.ch(0.18) else w.pick('light_gray_concrete', 'gray_concrete', S + 'beton_2'))
                w.set(x, y, z, m)
    w.clear(1, 1, 1, X - 1, HH, ZL - 1)
    # колонны и подкрановые балки
    for x in range(8, X, 8):
        for z in (6, ZL - 6):
            for y in range(1, HH): w.set(x, y, z, 'iron_block')
    for x in range(1, X): w.set(x, HH - 2, 6, 'iron_block'); w.set(x, HH - 2, ZL - 6, 'iron_block')
    # кран-балка поперёк пролёта с талью и крюком
    cx = r.randint(12, X - 12)
    for z in range(6, ZL - 5): w.set(cx, HH - 1, z, 'yellow_concrete'); w.set(cx + 1, HH - 1, z, 'yellow_concrete')
    hz = r.randint(9, ZL - 9)
    for y in range(4, HH - 1): w.set(cx, y, hz, 'chain', axis='y')
    w.set(cx, 3, hz, 'anvil', facing='north'); w.set(cx, 2, hz, 'iron_bars')
    # крыша и световой фонарь
    w.box(0, HH + 1, 0, X, HH + 1, ZL, S + 'beton')
    for x in range(2, X - 1):
        for z in range(ZL // 2 - 2, ZL // 2 + 3): w.set(x, HH + 1, z, 'glass' if not w.ch(0.15) else 'air')
        w.set(x, HH + 2, ZL // 2 - 3, 'iron_bars'); w.set(x, HH + 2, ZL // 2 + 3, 'iron_bars')
    for x in range(6, X, 12): w.set(x, HH + 2, 3, D + 'exhaustfan', facing='up')
    # ворота
    for x in range(X // 2 - 3, X // 2 + 4):
        for y in range(1, 8): w.set(x, y, ZL, 'air')
    for x in range(X // 2 - 3, X // 2 + 4): w.set(x, 8, ZL, 'yellow_concrete' if x % 2 else 'black_concrete')
    for y in (1, 2): w.set(4, y, ZL, 'iron_door' if True else 'air', facing='north', half='lower' if y == 1 else 'upper', hinge='left')
    # станочные линии: токарные/фрезерные (наковальни, точила, печи), рабочие столы, шкафы
    for z in (9, ZL - 9):
        for x in range(3, X - 2, 3):
            if abs(x - X // 2) < 5: continue
            k = r.randint(0, 5)
            w.set(x, 1, z, ['anvil', 'grindstone', 'blast_furnace', 'smithing_table', 'stonecutter', K + 'workbench'][k], facing='south')
            w.set(x + 1, 1, z, S + w.pick('elektroshitoksin', 'elektroshitokzel'), facing='south') if w.ch(0.3) else None
    # конвейер вдоль цеха: рельсы на бетонной ленте + ящики на ленте
    for x in range(3, X - 2):
        w.set(x, 1, ZL // 2, 'smooth_stone'); w.set(x, 2, ZL // 2, 'rail', shape='east_west')
        if x % 5 == 0: w.set(x, 3, ZL // 2, T + w.pick('cargo', 'cargo_2', 'woodcrate', 'armycrate'), facing='south') if w.ch(0.6) else None
    # складирование, бочки, кабели, свет
    for _ in range(40):
        x, z = r.randint(2, X - 2), r.randint(2, ZL - 2)
        if w.get(x, 1, z) is None: w.set(x, 1, z, w.pick(T + 'barrel', T + 'barrel_2', D + 'oildrum', Z + 'woodenpallet', T + 'toolbox', T + 'largetoolbox', D + 'crack', T + 'metalplate'), facing='south')
    for x in range(4, X, 8):
        for z in (4, ZL // 2, ZL - 4): w.set(x, HH - 1, z, D + 'fluorescentlamp_1') if w.ch(0.7) else None
    w.set(3, 1, ZL - 2, D + 'forklift', facing='east'); w.set(X - 3, 1, 3, D + 'forklifttruck', facing='west')
    return w


def warehouse(seed=1, X=36, ZL=18, HH=8):
    """склад: стеллажи с паллетами, ящики, погрузочная рампа на +Z"""
    w = W(seed); r = w.r
    w.box(-1, -2, -1, X + 1, 0, ZL + 1, S + 'fundament'); w.box(0, 0, 0, X, 0, ZL, S + 'beton')
    for y in range(1, HH + 1):
        for x in range(X + 1): w.set(x, y, 0, S + 'beton_2'); w.set(x, y, ZL, S + 'beton_2')
        for z in range(ZL + 1): w.set(0, y, z, S + 'beton_2'); w.set(X, y, z, S + 'beton_2')
    w.clear(1, 1, 1, X - 1, HH, ZL - 1); w.box(-1, HH + 1, -1, X + 1, HH + 1, ZL + 1, S + 'shifer')
    for x0 in (6, 18, 30):                                   # трое ворот с рампой
        for x in range(x0 - 2, x0 + 3):
            for y in range(1, 5): w.set(x, y, ZL, 'air')
            w.set(x, 0, ZL + 1, S + 'beton'); w.set(x, 0, ZL + 2, S + 'beton')
        w.set(x0, 5, ZL + 1, D + 'floodlight', facing='south')
    for z in range(3, ZL - 4, 4):                            # стеллажи
        for x in range(2, X - 1):
            for y in (1, 3, 5):
                w.set(x, y, z, 'scaffolding', bottom='false', distance='0') if x % 6 == 2 else None
                w.set(x, y + 1, z, 'spruce_slab', type='bottom') if x % 6 == 2 else None
                if x % 6 != 2 and w.ch(0.7): w.set(x, y, z, w.pick(T + 'cargo', T + 'cargo_2', T + 'armycrate', T + 'weapncrate', Z + 'ammocarate_' + str(r.randint(1, 5)), T + 'woodcrate', 'barrel'), facing='south')
    for _ in range(18):
        x, z = r.randint(2, X - 2), r.randint(ZL - 4, ZL - 1)
        if w.get(x, 1, z) is None: w.set(x, 1, z, w.pick(Z + 'woodenpallet', T + 'cargo', T + 'barrel_3'), facing='south')
    w.set(X - 3, 1, ZL - 2, D + 'forklift', facing='west')
    for x in range(4, X, 8): w.set(x, HH, ZL // 2, D + 'fluorescentlamp_2')
    return w


def chimney(seed=1, h=42):
    w = W(seed)
    for y in range(0, h):
        for x in range(5):
            for z in range(5):
                edge = x in (0, 4) or z in (0, 4)
                if edge and not (x in (0, 4) and z in (0, 4) and y > h - 12): w.set(x, y, z, 'bricks' if (y // 6) % 2 or y < h - 12 else 'red_terracotta')
                elif y < 1: w.set(x, y, z, 'bricks')
    for y in range(0, h, 2): w.set(5, y, 2, 'ladder', facing='east') if y < h - 2 else None
    for y in (14, 28):
        for x in range(-1, 6): w.set(x, y, -1, 'iron_bars'); w.set(x, y, 5, 'iron_bars')
    return w


def tower(seed=1, h=9):
    """вышка охраны: опоры, площадка с мешками, прожектор, лестница"""
    w = W(seed)
    for y in range(0, h):
        for (x, z) in ((0, 0), (3, 0), (0, 3), (3, 3)): w.set(x, y, z, 'spruce_log', axis='y')
        w.set(1, y, 0, 'ladder', facing='south') if y < h else None
    w.box(0, h, 0, 3, h, 3, 'spruce_planks')
    for x in range(4):
        for z in range(4):
            if x in (0, 3) or z in (0, 3): w.set(x, h + 1, z, D + 'sandbag', facing='south')
    w.set(1, h, 0, 'spruce_trapdoor', facing='south', half='top', open='false')
    for (x, z) in ((0, 0), (3, 0), (0, 3), (3, 3)): w.set(x, h + 1, z, 'spruce_fence'); w.set(x, h + 2, z, 'spruce_fence')
    w.box(-1, h + 3, -1, 4, h + 3, 4, 'spruce_slab', type='bottom')
    w.set(2, h + 2, 3, D + 'floodlight_2', facing='south'); w.set(1, h + 1, 2, D + 'browning_m_2', facing='south')
    return w


def container(seed=1, color=None):
    """морской контейнер 7×3×3 из бетона нужного цвета, торцевые двери-решётки"""
    w = W(seed); c = color or w.pick('blue', 'red', 'green', 'orange', 'brown', 'cyan')
    for x in range(7):
        for y in range(1, 4):
            for z in range(3):
                edge = y in (1, 3) or z in (0, 2) or x in (0, 6)
                if edge: w.set(x, y, z, c + '_concrete' if x not in (0, 6) else 'iron_bars' if (y == 2 and z == 1) else c + '_terracotta')
    if w.ch(0.5):
        w.set(0, 2, 1, 'air'); w.set(1, 1, 1, T + w.pick('cargo', 'armycrate', 'weapncrate'), facing='west')
    return w


def tent(seed=1, L=7, color='green', open_side=True, inside='bed'):
    """двускатная палатка из шерсти вдоль X, вход с запада (−X)"""
    w = W(seed); r = w.r
    for x in range(L):
        w.set(x, 1, 0, color + '_wool'); w.set(x, 1, 4, color + '_wool')
        w.set(x, 2, 1, color + '_wool'); w.set(x, 2, 3, color + '_wool'); w.set(x, 3, 2, color + '_wool')
        w.set(x, 0, 1, 'spruce_planks' if inside != 'none' else 'coarse_dirt'); w.set(x, 0, 2, 'spruce_planks'); w.set(x, 0, 3, 'spruce_planks')
    for (y, zs) in ((1, (1, 2, 3)), (2, (2,))):
        for z in zs: w.set(L - 1, y, z, color + '_wool')
    if inside == 'bed':
        for x in range(1, L - 1, 2): w.set(x, 1, 1, Z + 'bunk_bed' if L > 8 else 'brown_carpet', facing='east'); w.set(x, 1, 3, 'brown_carpet')
        w.set(L - 2, 1, 2, w.pick('chest', 'barrel', T + 'ammobox'), facing='west')
    elif inside == 'lab':
        for x in range(1, L - 1): w.set(x, 1, 3, S + 'pismennystol', facing='north'); w.set(x, 2, 3, D + w.pick('microscope', 'flask', 'crt', 'petridish', 'laboratoryreport'), facing='north')
        w.set(2, 1, 1, K + 'labdetector', facing='south')
    w.set(0, 1, 2, 'air'); w.set(-1, 0, 2, 'spruce_slab', type='top') if False else None
    for (x, z) in ((-1, -1), (L, -1), (-1, 5), (L, 5)): w.set(x, 1, z, 'spruce_fence')       # колышки
    return w


def module(seed=1, L=8, color='white'):
    """сборный модуль-бытовка исследователей"""
    w = W(seed)
    w.box(0, 0, 0, L, 0, 4, 'iron_block')
    for y in (1, 2, 3):
        for x in range(L + 1): w.set(x, y, 0, color + '_concrete'); w.set(x, y, 4, color + '_concrete')
        for z in range(5): w.set(0, y, z, color + '_concrete'); w.set(L, y, z, color + '_concrete')
    w.clear(1, 1, 1, L - 1, 3, 3); w.box(0, 4, 0, L, 4, 4, 'light_gray_concrete'); w.box(1, 0, 1, L - 1, 0, 3, S + 'linolium')
    for x in (2, L - 2): w.set(x, 2, 0, 'glass_pane'); w.set(x, 2, 4, 'glass_pane')
    w.set(L // 2, 1, 4, 'iron_door', facing='north', half='lower', hinge='left'); w.set(L // 2, 2, 4, 'iron_door', facing='north', half='upper', hinge='left')
    w.set(L // 2, 0, 5, 'iron_block'); w.set(L // 2 - 1, 0, 5, 'iron_block')
    w.set(1, 1, 1, S + 'krovat', facing='south'); w.set(L - 1, 1, 1, S + 'pismennystol', facing='south'); w.set(L - 1, 2, 1, D + 'crt', facing='south')
    w.set(L - 1, 1, 3, D + 'metalcabinet', facing='west'); w.set(L // 2, 3, 2, D + 'fluorescentlamp_1')
    w.set(1, 5, 2, 'lightning_rod')
    return w


def campfire_ring(w, cx, cz, seats=True):
    w.set(cx, 1, cz, 'campfire', lit='false')
    for (dx, dz, a) in ((-2, 0, 'z'), (2, 0, 'z'), (0, -2, 'x'), (0, 2, 'x')):
        if seats: w.set(cx + dx, 1, cz + dz, 'stripped_spruce_log', axis=a)
    for (dx, dz) in ((-1, -1), (1, 1), (-1, 1), (1, -1)): w.set(cx + dx, 0, cz + dz, 'coarse_dirt')
    w.set(cx + 1, 1, cz - 1, 'cauldron') if w.ch(0.5) else None


def forest_camp(seed=1):
    """туристический лагерь: палатки, кострище, навес из брезента, поленница, генератор, ограждение из жердей"""
    w = W(seed); r = w.r
    for i, (x, z, c) in enumerate(((4, 4, 'green'), (4, 14, 'brown'), (30, 6, 'green'), (30, 18, 'gray'))):
        t = tent(seed + i, L=7, color=c)
        for (k, v) in t.b.items(): w.b[(k[0] + x, k[1], k[2] + z)] = v
    campfire_ring(w, 20, 12)
    # навес-тент на столбах над столом
    for (x, z) in ((14, 20), (22, 20), (14, 25), (22, 25)):
        for y in (1, 2, 3): w.set(x, y, z, 'spruce_fence')
    w.box(14, 4, 20, 22, 4, 25, 'green_carpet')
    for x in range(16, 21): w.set(x, 1, 22, S + 'stol', facing='south') if x % 2 == 0 else w.set(x, 1, 23, S + 'stulskolnylavka3derev', facing='north')
    # поленница, генератор с канистрами, склад припасов
    for x in range(36, 42):
        for y in (1, 2): w.set(x, y, 26, 'oak_log', axis='z')
    w.set(38, 1, 12, D + 'generator', facing='west'); w.set(39, 1, 12, D + 'oildrum'); w.set(39, 1, 13, D + 'gastank', facing='west')
    for x in range(8, 14): w.set(x, 1, 26, w.pick(T + 'woodcrate', T + 'cardboardbox', 'barrel', T + 'foodwaste'), facing='south') if w.ch(0.8) else None
    # жердяная ограда по периметру с проходом на восток
    for x in range(0, 46):
        for z in (0, 30): w.set(x, 1, z, 'spruce_fence', east='true', west='true') if w.ch(0.85) else None
    for z in range(0, 31):
        w.set(0, 1, z, 'spruce_fence', north='true', south='true') if w.ch(0.85) else None
        if not 12 <= z <= 17: w.set(45, 1, z, 'spruce_fence', north='true', south='true') if w.ch(0.85) else None
    for z in range(12, 18):
        for x in range(20, 46): w.set(x, 0, z, 'dirt_path') if z in (14, 15) and x > 23 else None
    return w


def military_camp(seed=1):
    """военный лагерь: периметр из хеско и мешков, вышки, штабной модуль, казармы-палатки, маскировочные сети, склад боеприпасов, вертолётная площадка"""
    w = W(seed); r = w.r; X, ZL = 160, 140
    for x in range(X + 1):
        for z in (0, ZL):
            if z == ZL and 45 <= x <= 56: continue                    # въезд с юга
            w.set(x, 1, z, D + 'hesco') if x % 3 else w.set(x, 1, z, D + 'sandbag', facing='south')
            w.set(x, 2, z, 'iron_bars') if x % 3 else None
    for z in range(ZL + 1):
        for x in (0, X):
            w.set(x, 1, z, D + 'hesco') if z % 3 else w.set(x, 1, z, D + 'sandbag', facing='east')
            w.set(x, 2, z, 'iron_bars') if z % 3 else None
    for (x, z) in ((2, 2), (X - 5, 2), (2, ZL - 5), (X - 5, ZL - 5), (58, ZL - 6)):
        t = tower(seed + x, h=8)
        for (k, v) in t.b.items(): w.b[(k[0] + x, k[1], k[2] + z)] = v
    # шлагбаум на въезде
    w.set(44, 1, ZL, D + 'barriergatepole', facing='east'); w.set(45, 1, ZL, D + 'barriergate', facing='east')
    for x in range(42, 59): w.set(x, 0, ZL + 1, 'gravel')
    # штаб: два модуля
    for i, x in enumerate((20, 32)):
        m = module(seed + 50 + i, L=10, color='green')
        for (k, v) in m.b.items(): w.b[(k[0] + x, k[1], k[2] + 20)] = v
    w.set(26, 1, 27, D + 'broadcaster', facing='south');
    for y in range(1, 14): w.set(30, y, 18, 'iron_bars')
    w.set(30, 14, 18, 'lightning_rod')
    # флаг
    for y in range(1, 12): w.set(50, y, 60, 'iron_bars')
    for y in (9, 10, 11): w.set(51, y, 60, 'blue_wool' if y == 9 else 'yellow_wool' if y == 10 else 'white_wool')
    # казармы — большие палатки с двухъярусными койками
    for i, z in enumerate(range(50, 120, 14)):
        for x0 in (12, 88):
            t = tent(seed + 70 + i * 3 + x0, L=12, color=w.pick('green', 'brown'))
            for (k, v) in t.b.items(): w.b[(k[0] + x0, k[1], k[2] + z)] = v
    # склад боеприпасов под маскировочной сетью
    for x in range(110, 140):
        for z in range(15, 35):
            if (x + z) % 3 == 0 and w.ch(0.6): w.set(x, 1, z, w.pick(Z + 'ammocarate_' + str(r.randint(1, 5)), T + 'weapncrate', T + 'armycrate', T + 'ammobox', Z + 'ammobox_' + str(r.randint(1, 15))), facing='south')
            if x in (110, 139) and z in (15, 34):
                for y in (1, 2, 3, 4): w.set(x, y, z, 'spruce_fence')
    for x in range(110, 140, 3):
        for z in range(15, 35, 3): w.set(x, 5, z, Z + 'camouflagenet')
    for z in range(15, 35, 4): w.set(108, 1, z, D + 'sandbag', facing='east')
    # техника и топливо
    for i, x in enumerate(range(70, 104, 8)):
        w.set(x, 1, 30, D + 'khaki_hummer_' + str(r.randint(1, 9)) if i % 2 else D + 'green_hummer_' + str(r.randint(1, 9)), facing='south')
    for x in range(70, 80): w.set(x, 1, 40, w.pick(T + 'barrel', T + 'barrel_2', D + 'oildrum', D + 'gastank'), facing='south')
    w.set(82, 1, 40, D + 'trailergenerator', facing='south'); w.set(84, 1, 40, D + 'generator', facing='south')
    # вертолётная площадка
    for x in range(120, 146):
        for z in range(95, 121):
            if (x - 133) ** 2 + (z - 108) ** 2 <= 144: w.set(x, 0, z, S + 'beton')
    for z in range(101, 116): w.set(127, 1, z, 'white_carpet'); w.set(139, 1, z, 'white_carpet')
    for x in range(127, 140): w.set(x, 1, 108, 'white_carpet')
    # дорожки и костёр
    for x in range(10, X - 10):
        for dz in (0, 1, 2): w.set(x, 0, 45 + dz, 'gravel') if w.ch(0.8) else None
    for z in range(45, ZL):
        for dx in (0, 1, 2): w.set(49 + dx, 0, z, 'gravel') if w.ch(0.8) else None
    campfire_ring(w, 70, 70)
    for (x, z) in ((40, 46), (100, 46), (60, 100)): w.set(x, 1, z, D + 'floodlight_3', facing='south')
    return w


def research_camp(seed=1):
    """исследовательский лагерь у оврагов: модули, палатка-лаборатория, мачта связи, датчики, генератор, сетчатое ограждение"""
    w = W(seed); r = w.r; X, ZL = 140, 80
    for x in range(X + 1):
        for z in (0, ZL):
            w.set(x, 1, z, D + 'wiremesh', facing='south') if w.ch(0.85) else None
    for z in range(ZL + 1):
        for x in (0, X):
            if 32 <= z <= 40: continue                                # проходы с запада и востока
            w.set(x, 1, z, D + 'wiremesh', facing='east') if w.ch(0.85) else None
    for i, (x, z, c) in enumerate(((10, 8, 'white'), (24, 8, 'white'), (38, 8, 'light_gray'), (10, 60, 'white'))):
        m = module(seed + i, L=10, color=c)
        for (k, v) in m.b.items(): w.b[(k[0] + x, k[1], k[2] + z)] = v
    for i, (x, z) in enumerate(((60, 12), (60, 50), (80, 50))):
        t = tent(seed + 20 + i, L=10, color='orange' if i else 'white', inside='lab' if i == 0 else 'bed')
        for (k, v) in t.b.items(): w.b[(k[0] + x, k[1], k[2] + z)] = v
    # мачта связи с растяжками
    for y in range(1, 22): w.set(100, y, 30, 'iron_bars')
    w.set(100, 22, 30, 'lightning_rod'); w.set(100, 18, 31, D + 'wireless', facing='south')
    for k in range(1, 8): w.set(100 + k, 21 - k * 2, 30, 'chain', axis='x') if 21 - k * 2 > 0 else None
    # датчики-треноги и метеостанция
    for (x, z) in ((90, 60), (110, 15), (125, 55), (70, 70)):
        w.set(x, 1, z, 'spruce_fence'); w.set(x, 2, z, K + 'labdetector', facing='south'); w.set(x + 1, 1, z, 'lantern', hanging='false')
    w.set(115, 1, 40, 'spruce_fence'); w.set(115, 2, 40, 'spruce_fence'); w.set(115, 3, 40, 'lightning_rod'); w.set(116, 3, 40, D + 'fan', facing='south')
    # генератор, топливо, ящики с образцами, стол для полевых заметок
    w.set(50, 1, 30, D + 'trailergenerator', facing='south'); w.set(52, 1, 30, D + 'gastank'); w.set(53, 1, 30, D + 'gastank', facing='south')
    for x in range(20, 34):
        w.set(x, 1, 30, w.pick(T + 'medbox', T + 'woodcrate', 'barrel', T + 'cardboardbox', D + 'medicalbox'), facing='south') if w.ch(0.6) else None
    w.set(40, 1, 40, S + 'stol', facing='south'); w.set(40, 2, 40, D + 'laboratoryreport'); w.set(41, 1, 40, S + 'stul', facing='west')
    campfire_ring(w, 30, 45)
    for x in range(0, X): w.set(x, 0, 36, 'dirt_path') if w.ch(0.9) else None
    w.set(72, 1, 30, D + 'floodlight_2', facing='south'); w.set(8, 1, 36, K + 'radsign', facing='west')
    return w
