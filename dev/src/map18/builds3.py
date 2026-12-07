"""Этап 2: дома деревни, ларёк, хозмаг, дворовые мелочи. Все постройки «смотрят» на +Z (дверь/калитка к улице)."""
from world import W, OPP
from builds import furnish_room
S = 'sbm:'; D = 'doomsday_decoration:'; Z = 'zcraft_decorations:'; T = 'tarkovdayz:'


def roof(w, x0, x1, z0, z1, y0, mat, over=1, gable_mat=None):
    """двускатная крыша, конёк вдоль X; фронтоны заполняются gable_mat"""
    gm = gable_mat or mat + '_planks'
    for i in range(30):
        y = y0 + i; za = z0 - over + i; zb = z1 + over - i
        if za > zb: break
        for x in range(x0 - over, x1 + over + 1):
            if za == zb: w.set(x, y, za, mat + '_slab', type='bottom')
            else: w.set(x, y, za, mat + '_stairs', facing='south'); w.set(x, y, zb, mat + '_stairs', facing='north')
        for z in range(za + 1, zb):
            if z0 <= z <= z1:
                w.set(x0, y, z, gm); w.set(x1, y, z, gm)


def fence_yard(w, x0, z0, x1, z1, gate_x, kind='wood', p=0.9):
    r = w.r
    for x in range(x0, x1 + 1):
        for z in (z0, z1):
            if z == z1 and gate_x <= x <= gate_x + 1: continue
            if w.ch(p): w.set(x, 1, z, Z + 'woodenfence_' + str(r.randint(1, 4)) if kind == 'wood' else S + 'metal_zabor', facing='south' if z == z1 else 'north')
    for z in range(z0 + 1, z1):
        for x in (x0, x1):
            if w.ch(p): w.set(x, 1, z, Z + 'woodenfence_' + str(r.randint(1, 4)) if kind == 'wood' else S + 'metal_zabor', facing='east' if x == x0 else 'west')


def window(w, x, y, z, f, broken=False, shutters=True):
    w.set(x, y, z, 'air' if broken and w.ch(0.5) else 'glass_pane')
    ox, oz = {'south': (0, 1), 'north': (0, -1), 'east': (1, 0), 'west': (-1, 0)}[f]
    w.set(x + ox, y - 1, z + oz, 'spruce_trapdoor', facing=f, half='top')          # подоконник
    w.set(x + ox, y + 1, z + oz, 'spruce_trapdoor', facing=f, half='bottom', open='false') if False else None


def yard_bits(w, x0, z0, x1, z1):
    """поленница, бельевая верёвка, бочка, лавочка у калитки, грядки"""
    r = w.r
    # поленница у забора
    for x in range(x0 + 1, x0 + 4):
        for y in (1, 2): w.set(x, y, z0 + 1, 'spruce_log', axis='z') if w.ch(0.85) else None
    w.set(x0 + 1, 3, z0 + 1, 'spruce_slab', type='bottom'); w.set(x0 + 2, 3, z0 + 1, 'spruce_slab', type='bottom'); w.set(x0 + 3, 3, z0 + 1, 'spruce_slab', type='bottom')
    # грядки
    for x in range(x1 - 5, x1):
        for z in range(z0 + 2, z0 + 6):
            if z % 2 == 0:
                w.set(x, 0, z, 'farmland', moisture='2')
                if w.ch(0.8): w.set(x, 1, z, w.pick('potatoes', 'carrots', 'beetroots'), age=str(r.randint(2, 3)))
            else: w.set(x, 0, z, 'dirt_path')
    w.set(x1 - 1, 1, z0 + 7, 'barrel', facing='up'); w.set(x1 - 2, 1, z0 + 7, 'composter')


# ---------------------------------------------------------------- 1. частный кирпичный коттедж
def cottage(seed=1):
    w = W(seed); r = w.r
    x0, z0, x1, z1 = 3, 4, 13, 12
    brick = S + w.pick('krasniykirpich', 'kirpichpeschany', 'belykirpich')
    w.box(x0 - 1, -2, z0 - 1, x1 + 1, 0, z1 + 1, S + 'fundament')
    for y in range(1, 5):
        for x in range(x0, x1 + 1): w.set(x, y, z0, brick); w.set(x, y, z1, brick)
        for z in range(z0, z1 + 1): w.set(x0, y, z, brick); w.set(x1, y, z, brick)
    w.clear(x0 + 1, 1, z0 + 1, x1 - 1, 4, z1 - 1)
    w.box(x0 + 1, 0, z0 + 1, x1 - 1, 0, z1 - 1, S + 'parket')
    # внутренняя стена: кухня | комната
    for y in range(1, 5):
        for z in range(z0 + 1, z1): w.set(x0 + 5, y, z, S + 'belayastukaturka')
    w.set(x0 + 5, 1, z1 - 2, 'air'); w.set(x0 + 5, 2, z1 - 2, 'air')
    w.box(x0, 5, z0, x1, 5, z1, 'spruce_planks')
    roof(w, x0, x1, z0, z1, 5, w.pick('dark_oak', 'spruce'), over=1, gable_mat=brick)
    # окна по два на стену, над окнами — перемычка
    for x in (x0 + 2, x0 + 3, x1 - 3, x1 - 2):
        for z, f in ((z1, 'south'), (z0, 'north')):
            for y in (2, 3): w.set(x, y, z, 'glass_pane')
            w.set(x, 1, z + (1 if f == 'south' else -1), 'stone_brick_slab', type='top') if x in (x0 + 2, x1 - 3) else None
    for z in (z0 + 3, z1 - 3):
        for y in (2, 3): w.set(x0, y, z, 'glass_pane'); w.set(x1, y, z, 'glass_pane')
    # крыльцо с навесом и ступенями
    dx = x0 + 7
    w.set(dx, 1, z1, 'spruce_door', facing='north', half='lower', hinge='left'); w.set(dx, 2, z1, 'spruce_door', facing='north', half='upper', hinge='left')
    w.box(dx - 2, 0, z1 + 1, dx + 2, 0, z1 + 3, 'smooth_stone')
    for x in range(dx - 2, dx + 3): w.set(x, 0, z1 + 4, 'stone_brick_stairs', facing='north')
    for x in (dx - 2, dx + 2):
        for y in (1, 2, 3): w.set(x, y, z1 + 3, 'spruce_fence')
    w.box(dx - 3, 4, z1 + 1, dx + 3, 4, z1 + 3, 'dark_oak_slab', type='bottom')
    w.set(dx + 1, 3, z1 + 1, 'lantern', hanging='true'); w.set(dx - 1, 1, z1 + 2, S + 'stulskolnylavka3derev', facing='south')
    # труба
    w.box(x0 + 2, 5, z0 + 2, x0 + 2, 10, z0 + 2, 'bricks')
    # интерьер
    furnish_room(w, x0 + 1, z0 + 1, x0 + 4, z1 - 1, 1, 'east', 'kitchen')
    furnish_room(w, x0 + 6, z0 + 1, x1 - 1, z0 + 4, 1, 'south', 'living')
    furnish_room(w, x0 + 6, z0 + 5, x1 - 1, z1 - 2, 1, 'north', 'bed')
    w.set(x0 + 9, 4, z0 + 5, S + 'lustraoff')
    # двор: металлический забор, ворота, гараж-навес, машина, грядки
    fence_yard(w, 0, 0, 17, 18, 9, kind='metal', p=0.95)
    w.box(14, 0, 3, 16, 0, 9, S + 'beton')
    for y in (1, 2, 3):
        for z in range(3, 10): w.set(16, y, z, S + 'beton_2')
    w.box(14, 4, 3, 16, 4, 9, S + 'shifer')
    w.set(15, 1, 6, D + w.pick('blackpickuptruck', 'bluepickuptruck', 'brownpickuptruck'), facing='south') if w.ch(0.5) else w.set(15, 1, 5, S + 'pokrishka', facing='south')
    for x in range(dx - 1, dx + 2):
        for z in range(z1 + 5, 18): w.set(x, 0, z, 'gravel')
    yard_bits(w, 0, 0, 17, 18)
    w.set(9, 1, 18, 'air'); w.set(11, 1, 18, S + 'pochtovyyashik', facing='south')
    return w


# ---------------------------------------------------------------- 2. дача: мансарда, веранда, теплица, туалет
def dacha(seed=1):
    w = W(seed); r = w.r
    x0, z0, x1, z1 = 3, 5, 10, 11
    wood = w.pick('birch', 'spruce', 'oak')
    w.box(x0, 0, z0, x1, 0, z1, wood + '_planks')
    for (x, z) in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)): w.set(x, -1, z, 'cobblestone')
    for y in range(1, 4):
        for x in range(x0, x1 + 1): w.set(x, y, z0, wood + '_planks'); w.set(x, y, z1, wood + '_planks')
        for z in range(z0, z1 + 1): w.set(x0, y, z, wood + '_planks'); w.set(x1, y, z, wood + '_planks')
    for y in range(1, 4):
        for (x, z) in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)): w.set(x, y, z, 'stripped_' + wood + '_log', axis='y')
    w.clear(x0 + 1, 1, z0 + 1, x1 - 1, 3, z1 - 1)
    roof(w, x0, x1, z0, z1, 4, 'dark_oak' if wood != 'spruce' else 'spruce', over=1)
    for z in (z0 + 2, z1 - 2):
        w.set(x0, 2, z, 'glass_pane'); w.set(x1, 2, z, 'glass_pane')
    w.set(x0 + (x1 - x0) // 2, 6, z0 + 1, 'glass_pane') if False else None
    # мансардное окно во фронтоне
    w.set(x0, 6, (z0 + z1) // 2, 'glass_pane'); w.set(x1, 6, (z0 + z1) // 2, 'glass_pane')
    # открытая веранда
    w.box(x0, 0, z1 + 1, x1, 0, z1 + 3, wood + '_planks')
    for x in range(x0, x1 + 1):
        if x in (x0, x1):
            for y in (1, 2, 3): w.set(x, y, z1 + 3, wood + '_fence')
        else: w.set(x, 1, z1 + 3, wood + '_fence') if x != x0 + 3 else None
    w.box(x0, 4, z1 + 1, x1, 4, z1 + 3, wood + '_slab', type='bottom')
    w.set(x0 + 3, 1, z1, wood + '_door', facing='north', half='lower', hinge='left'); w.set(x0 + 3, 2, z1, wood + '_door', facing='north', half='upper', hinge='left')
    w.set(x0 + 5, 1, z1 + 2, S + 'stol', facing='south'); w.set(x0 + 6, 1, z1 + 2, S + 'stul', facing='west'); w.set(x0 + 5, 2, z1 + 2, 'flower_pot')
    w.set(x0 + 1, 1, z0 + 1, S + 'krovat', facing='south'); w.set(x1 - 1, 1, z0 + 1, 'chest', facing='south')
    w.set(x1 - 1, 1, z1 - 1, S + 'holodilnik', facing='west'); w.set(x0 + 1, 1, z1 - 1, S + 'gazovayaplita', facing='east')
    # теплица из стекла
    gx0, gz0 = 12, 2
    for x in range(gx0, gx0 + 5):
        for z in range(gz0, gz0 + 8):
            edge = x in (gx0, gx0 + 4) or z in (gz0, gz0 + 7)
            if edge:
                for y in (1, 2): w.set(x, y, z, 'glass' if not w.ch(0.12) else 'air')
            else:
                w.set(x, 0, z, 'farmland', moisture='5'); w.set(x, 1, z, w.pick('wheat', 'carrots', 'potatoes'), age='5')
        w.set(x, 3, gz0 + 3, 'glass'); w.set(x, 3, gz0 + 4, 'glass')
    w.set(gx0 + 2, 1, gz0 + 7, 'air'); w.set(gx0 + 2, 2, gz0 + 7, 'air')
    # туалет-скворечник
    for y in (1, 2):
        w.set(0, y, 1, 'spruce_planks'); w.set(1, y, 1, 'spruce_planks'); w.set(0, y, 2, 'spruce_planks')
    w.set(1, 1, 2, 'spruce_door', facing='west', half='lower', hinge='left'); w.set(1, 2, 2, 'spruce_door', facing='west', half='upper', hinge='left')
    w.box(0, 3, 1, 1, 3, 2, 'spruce_slab', type='bottom')
    fence_yard(w, -1, 0, 17, 17, 6, kind='wood', p=0.88)
    for z in range(z1 + 4, 17): w.set(6, 0, z, 'dirt_path'); w.set(7, 0, z, 'dirt_path')
    # бочка для дождевой воды, мангал, лавка
    w.set(x1 + 1, 1, z0, 'cauldron'); w.set(2, 1, 14, 'campfire', lit='false'); w.set(3, 1, 14, S + 'stulskolnylavka3derev', facing='west')
    return w


# ---------------------------------------------------------------- 3. домик лесника: сруб, сени, будка, поленница, вышка-флюгер
def forester(seed=1):
    w = W(seed); r = w.r
    x0, z0, x1, z1 = 2, 3, 11, 10
    w.box(x0, -1, z0, x1, 0, z1, 'cobblestone')
    for y in range(1, 5):
        for x in range(x0, x1 + 1): w.set(x, y, z0, 'spruce_log', axis='x'); w.set(x, y, z1, 'spruce_log', axis='x')
        for z in range(z0, z1 + 1): w.set(x0, y, z, 'spruce_log', axis='z'); w.set(x1, y, z, 'spruce_log', axis='z')
    w.clear(x0 + 1, 1, z0 + 1, x1 - 1, 4, z1 - 1); w.box(x0 + 1, 0, z0 + 1, x1 - 1, 0, z1 - 1, 'spruce_planks')
    roof(w, x0, x1, z0, z1, 5, 'spruce', over=1)
    for (x, z) in ((x0 + 3, z1), (x1 - 2, z1), (x0, z0 + 3), (x1, z0 + 4), (x0 + 5, z0)): w.set(x, 2, z, 'glass_pane'); w.set(x, 3, z, 'glass_pane')
    # сени-пристройка
    w.box(x0 + 5, 0, z1 + 1, x0 + 8, 0, z1 + 3, 'spruce_planks')
    for y in (1, 2, 3):
        for z in range(z1 + 1, z1 + 4): w.set(x0 + 5, y, z, 'spruce_planks'); w.set(x0 + 8, y, z, 'spruce_planks')
        w.set(x0 + 6, y, z1 + 3, 'spruce_planks'); w.set(x0 + 7, y, z1 + 3, 'spruce_planks')
    w.set(x0 + 6, 1, z1 + 3, 'spruce_door', facing='north', half='lower', hinge='left'); w.set(x0 + 6, 2, z1 + 3, 'spruce_door', facing='north', half='upper', hinge='left')
    w.set(x0 + 6, 1, z1, 'air'); w.set(x0 + 6, 2, z1, 'air')
    w.box(x0 + 4, 4, z1 + 1, x0 + 9, 4, z1 + 4, 'spruce_slab', type='bottom')
    # внутри: печь, стол с картой, оружейная стойка, рация
    w.box(x1 - 3, 1, z0 + 1, x1 - 1, 2, z0 + 2, 'bricks'); w.set(x1 - 2, 1, z0 + 3, 'furnace', facing='south')
    w.box(x1 - 2, 3, z0 + 1, x1 - 2, 10, z0 + 1, 'bricks')
    w.set(x0 + 1, 1, z0 + 1, S + 'krovat', facing='south'); w.set(x0 + 3, 1, z0 + 1, S + 'stol', facing='south'); w.set(x0 + 3, 2, z0 + 1, 'cartography_table') if False else None
    w.set(x0 + 3, 1, z0 + 2, S + 'stul', facing='north'); w.set(x0 + 1, 1, z1 - 1, 'chest', facing='east'); w.set(x0 + 2, 1, z1 - 1, 'barrel', facing='up')
    w.set(x0 + 4, 4, (z0 + z1) // 2, 'lantern', hanging='true'); w.set(x0 + 2, 1, z0 + 4, S + 'kovernapolny_3', facing='north')
    # двор: собачья будка, поленница с навесом, колода для колки, бочки
    w.box(13, 0, 4, 14, 0, 5, 'spruce_planks'); w.set(13, 1, 4, 'spruce_planks'); w.set(14, 1, 4, 'spruce_planks'); w.set(13, 1, 5, 'spruce_planks')
    w.set(13, 2, 4, 'spruce_slab', type='bottom'); w.set(14, 2, 4, 'spruce_slab', type='bottom'); w.set(13, 2, 5, 'spruce_slab', type='bottom'); w.set(14, 2, 5, 'spruce_slab', type='bottom')
    for z in range(3, 11):
        for y in (1, 2, 3): w.set(16, y, z, 'oak_log', axis='x') if w.ch(0.9) else None
    for z in range(3, 11): w.set(16, 4, z, 'spruce_slab', type='bottom'); w.set(15, 4, z, 'spruce_slab', type='bottom')
    w.set(14, 1, 8, 'stripped_oak_log', axis='y'); w.set(13, 1, 9, T + 'barrel', facing='south')
    fence_yard(w, 0, 0, 18, 18, 8, kind='wood', p=0.8)
    for z in range(z1 + 4, 18): w.set(8, 0, z, 'dirt_path'); w.set(9, 0, z, 'dirt_path')
    return w


# ---------------------------------------------------------------- 4. хозтовары: другой сельмаг
def hardware(seed=1):
    w = W(seed); r = w.r
    X, ZL = 12, 9
    w.box(0, -2, 0, X, 0, ZL, S + 'fundament'); w.box(1, 0, 1, X - 1, 0, ZL - 1, S + 'beton')
    wall = S + w.pick('belykirpich', 'kirpichzolty')
    for y in range(1, 5):
        for x in range(X + 1): w.set(x, y, 0, wall); w.set(x, y, ZL, wall)
        for z in range(ZL + 1): w.set(0, y, z, wall); w.set(X, y, z, wall)
    w.clear(1, 1, 1, X - 1, 4, ZL - 1)
    w.box(-1, 5, -1, X + 1, 5, ZL + 1, S + 'shifer')
    for x in (2, 3, 9, 10):
        for y in (1, 2, 3): w.set(x, y, ZL, 'glass_pane')
    w.set(6, 1, ZL, 'iron_door', facing='north', half='lower', hinge='left'); w.set(6, 2, ZL, 'iron_door', facing='north', half='upper', hinge='left')
    for x in range(2, 11): w.set(x, 4, ZL + 1, 'orange_concrete' if x % 2 else 'gray_concrete')       # вывеска «Хозтовары»
    # стеллажи с товаром
    for x in range(1, X):
        w.set(x, 1, 1, S + w.pick('polka1', 'polka12', 'polka21')) ; w.set(x, 2, 1, w.pick('chain', 'lantern', 'flower_pot', 'air'))
    for z in range(2, ZL - 2):
        w.set(1, 1, z, w.pick('anvil', 'barrel', 'cauldron', 'grindstone'), facing='east')
        w.set(X - 1, 1, z, w.pick('barrel', T + 'barrel', 'composter'), facing='west')
    for x in range(4, 9): w.set(x, 1, 5, 'smooth_stone_slab', type='top')          # прилавок
    w.set(8, 1, 4, S + 'stul', facing='south')
    w.set(X + 1, 1, ZL - 1, S + 'musornykonteyner', facing='west'); w.set(-1, 1, ZL - 1, 'barrel', facing='up')
    return w


# ---------------------------------------------------------------- 5. придорожный ларёк
def kiosk(seed=1):
    w = W(seed)
    w.box(0, 0, 0, 5, 0, 3, S + 'beton')
    for y in (1, 2, 3):
        for x in range(0, 6): w.set(x, y, 0, 'light_blue_terracotta')
        for z in range(0, 4): w.set(0, y, z, 'light_blue_terracotta'); w.set(5, y, z, 'light_blue_terracotta')
    for x in range(1, 5):
        w.set(x, 1, 3, 'smooth_stone_slab', type='top')                       # прилавок-окно
        w.set(x, 2, 3, 'glass_pane'); w.set(x, 3, 3, 'light_blue_terracotta')
    w.box(-1, 4, -1, 6, 4, 5, 'white_concrete')
    for x in range(-1, 7): w.set(x, 4, 5, 'red_wool' if x % 2 else 'white_wool')           # полосатый козырёк
    w.set(1, 1, 1, S + 'holodilnik', facing='south'); w.set(3, 1, 1, S + 'polka1', facing='south'); w.set(4, 1, 1, 'barrel', facing='up')
    w.set(6, 1, 4, D + 'barrel', facing='south'); w.set(-1, 1, 4, S + 'musornykonteyner_2', facing='south')
    for (x, z) in ((7, 3), (7, 4)): w.set(x, 1, z, Z + 'ammobox_' + str(w.r.randint(1, 15)), facing='south')
    return w
