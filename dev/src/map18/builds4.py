"""Этап 3: комплекс НИИ — КПП, лабораторный корпус (архив, серверная, лаборатории), вентшахты,
подземная лаборатория с шлюзами, техническим тоннелем-лестницей и следами экспериментов."""
from world import W
import builds2
S = 'sbm:'; D = 'doomsday_decoration:'; Z = 'zcraft_decorations:'; T = 'tarkovdayz:'; K = 'stalkercubedr:'


def kpp(seed=1, gap=9):
    """будка охраны слева, шлагбаум через проезд шириной gap, турникет, прожектор; въезд по +Z"""
    w = W(seed)
    # будка 5×5
    w.box(0, 0, 0, 4, 0, 4, S + 'beton')
    for y in (1, 2, 3):
        for x in range(5): w.set(x, y, 0, S + 'beton_2'); w.set(x, y, 4, S + 'beton_2')
        for z in range(5): w.set(0, y, z, S + 'beton_2'); w.set(4, y, z, S + 'beton_2')
    w.clear(1, 1, 1, 3, 3, 3)
    for z in (1, 2, 3): w.set(4, 2, z, 'glass_pane')                     # окно на проезд
    for x in (1, 3): w.set(x, 2, 4, 'glass_pane')
    w.set(2, 1, 4, 'iron_door', facing='north', half='lower', hinge='left'); w.set(2, 2, 4, 'iron_door', facing='north', half='upper', hinge='left')
    w.box(-1, 4, -1, 5, 4, 5, 'smooth_stone_slab', type='bottom')
    w.set(3, 1, 2, S + 'stol', facing='east'); w.set(3, 2, 2, D + 'monitor', facing='west'); w.set(2, 1, 2, D + 'office_chair', facing='east')
    w.set(1, 1, 1, D + 'lockers', facing='south'); w.set(1, 1, 3, S + 'elektroshitoksin', facing='east'); w.set(2, 3, 2, D + 'fluorescentlamp_1')
    w.set(4, 4, 0, D + 'floodlight', facing='south'); w.set(0, 4, 4, D + 'spotlight', facing='south')
    # шлагбаум
    w.set(5, 0, 2, S + 'beton'); w.set(5, 1, 2, D + 'barriergatepole', facing='east')
    for x in range(6, 5 + gap): w.set(x, 1, 2, D + 'barriergate', facing='east') if x == 6 else None
    w.set(5 + gap, 1, 2, D + 'warningpost', facing='west')
    # «лежачие полицейские» и разметка стоп-линии
    for x in range(5, 5 + gap): w.set(x, 1, 6, 'yellow_carpet' if x % 2 else 'black_carpet')
    # пешеходный турникет справа
    for z in (1, 3): w.set(6 + gap, 1, z, 'iron_bars'); w.set(6 + gap, 2, z, 'iron_bars')
    w.set(6 + gap, 1, 2, D + 'isolationcolumn')
    for x in range(-2, 0): w.set(x, 1, 5, D + 'sandbag', facing='south')
    w.set(-1, 1, 2, D + 'hesco') ; w.set(-1, 2, 2, D + 'hesco')
    return w


def lab_block(seed=1):
    """двухэтажный лабораторный корпус 32×16: 1 эт. — архив и серверная, 2 эт. — химлаборатории; вход на +Z"""
    w = W(seed); r = w.r; X, ZL, HH = 32, 16, 4
    w.box(-1, -2, -1, X + 1, 0, ZL + 1, S + 'fundament')
    for f in range(2):
        y = 1 + f * HH
        for dy in range(HH):
            m = S + ('beton_2' if dy == HH - 1 else 'belykirpich')
            for x in range(X + 1): w.set(x, y + dy, 0, m); w.set(x, y + dy, ZL, m)
            for z in range(ZL + 1): w.set(0, y + dy, z, m); w.set(X, y + dy, z, m)
        w.box(1, y - 1, 1, X - 1, y - 1, ZL - 1, S + w.pick('linolium', 'belayaplitka4'))
        w.clear(1, y, 1, X - 1, y + HH - 2, ZL - 1)
        for x in range(2, X - 1):
            if x % 5 == 0: continue
            for z in (0, ZL): w.set(x, y + 1, z, 'glass_pane' if not w.ch(0.1) else 'air')
        # коридор вдоль Z посередине
        for z in range(1, ZL):
            for dy in range(HH - 1): w.set(15, y + dy, z, S + 'belayastukaturka'); w.set(18, y + dy, z, S + 'belayastukaturka')
        for zz in (4, 11):
            for xx in (15, 18): w.set(xx, y, zz, 'air'); w.set(xx, y + 1, zz, 'air')
        for z in range(2, ZL - 1, 4): w.set(16, y + HH - 2, z, D + 'fluorescentlamp_1')
    w.box(0, 1 + 2 * HH - 1, 0, X, 1 + 2 * HH - 1, ZL, S + 'beton')
    # вход и лестница
    w.set(16, 1, ZL, 'iron_door', facing='north', half='lower', hinge='left'); w.set(16, 2, ZL, 'iron_door', facing='north', half='upper', hinge='left')
    w.set(17, 1, ZL, 'iron_door', facing='north', half='lower', hinge='right'); w.set(17, 2, ZL, 'iron_door', facing='north', half='upper', hinge='right')
    w.box(14, 4, ZL + 1, 19, 4, ZL + 3, 'smooth_stone_slab', type='bottom')
    for i in range(HH):
        w.set(16, 1 + i, 2 + i, 'stone_brick_stairs', facing='south'); w.set(17, 1 + i, 2 + i, 'stone_brick_stairs', facing='south')
        for k in (1, 2, 3): w.set(16, 1 + i + k, 2 + i, 'air'); w.set(17, 1 + i + k, 2 + i, 'air')
    # 1 этаж: архив (запад)
    for x in range(2, 14, 2):
        for z in range(2, ZL - 1):
            if z in (4, 11): continue
            w.set(x, 1, z, S + w.pick('kniznyshkaf_1golub_1', 'kniznyskaf_1laksvetl_1') if x % 4 else D + w.pick('metalcabinet', 'metalcabinet_2', 'officedrawers_1'), facing='east')
            w.set(x, 2, z, D + w.pick('folder_1', 'folder_2', 'bookpile', 'laboratoryreport', 'bookpile_2')) if w.ch(0.4) else None
    for _ in range(14): w.set(r.randint(1, 14), 1, r.randint(1, ZL - 1), D + w.pick('newspaper', 'laboratoryreport', 'folder_1')) if True else None
    # 1 этаж: серверная (восток) — стойки, кондиционеры, кабельные лотки под потолком
    for x in range(20, X - 1, 3):
        for z in range(2, ZL - 1):
            if z in (4, 11): continue
            w.set(x, 1, z, D + w.pick('theserver', 'host', 'host_2'), facing='east'); w.set(x, 2, z, D + w.pick('theserver', 'host'), facing='east')
        for z in range(1, ZL): w.set(x, 3, z, 'chain', axis='z')
    for z in (2, 8, 14): w.set(X - 1, 2, z, D + 'aircondition', facing='west')
    w.set(19, 1, 1, D + 'fire_extinguisher', facing='south'); w.set(X - 1, 1, ZL - 1, D + 'insulationcabinet', facing='west')
    # 2 этаж: химлаборатории — вытяжные шкафы, микроскопы, центрифуга, термостат, шкафчики с костюмами
    y = 1 + HH
    for x in range(2, 14):
        w.set(x, y, 1, S + 'pismennystol', facing='south')
        w.set(x, y + 1, 1, D + w.pick('microscope', 'flask', 'glassware', 'petridish', 'emptytesttuberack', 'beaker', 'measuringbottle'), facing='south')
    for x in range(2, 14, 3):                                     # вытяжные шкафы
        w.set(x, y, ZL - 1, 'iron_block'); w.set(x, y + 1, ZL - 1, 'glass'); w.set(x, y + 2, ZL - 1, D + 'exhaustfan', facing='north')
    for x in range(20, X - 1):
        w.set(x, y, 1, S + 'pismennystol', facing='south'); w.set(x, y + 1, 1, D + w.pick('centrifuge', 'constanttemperatureincubator', 'microscope', 'crt', 'flask'), facing='south')
    for z in range(6, 11): w.set(X - 1, y, z, D + w.pick('lockers', 'lockers_2', 'chemicalprotectiveclothing', 'chemicalprotectiveclothing_2'), facing='west')
    for (x, z) in ((5, 8), (9, 8), (24, 8), (28, 8)): w.set(x, y, z, 'white_concrete'); w.set(x, y + 1, z, D + w.pick('microscope', 'flask', 'glassware'), facing='south')
    for _ in range(10): w.set(r.randint(1, X - 1), y, r.randint(2, ZL - 2), D + w.pick('glassshards', 'glassshards_2', 'laboratoryreport', 'crack'))
    # крыша: вытяжки и кондиционеры
    top = 1 + 2 * HH
    for x in (4, 12, 22, 28): w.set(x, top, 4, D + 'exhaustfan', facing='up'); w.set(x, top, 12, D + w.pick('airconditioning', 'centralairconditioning'), facing='south')
    for x in range(X + 1): w.set(x, top, 0, S + 'belayastukaturka'); w.set(x, top, ZL, S + 'belayastukaturka')
    for z in range(ZL + 1): w.set(0, top, z, S + 'belayastukaturka'); w.set(X, top, z, S + 'belayastukaturka')
    for x in range(3, 30): w.set(x, 4, ZL + 1, 'blue_concrete' if x % 4 else 'white_concrete') if 12 <= x <= 21 else None
    return w


def vent(seed=1):
    """оголовок вентшахты: бетонная тумба с решётками и вентилятором"""
    w = W(seed)
    w.box(0, 0, 0, 3, 0, 3, S + 'beton')
    for y in (1, 2, 3):
        for x in range(4):
            for z in range(4):
                if x in (0, 3) or z in (0, 3): w.set(x, y, z, S + 'beton_2' if y < 3 else 'iron_bars')
    w.box(0, 4, 0, 3, 4, 3, S + 'beton'); w.set(1, 4, 1, D + 'exhaustfan', facing='up'); w.set(2, 4, 2, D + 'exhaustfan', facing='up')
    w.set(1, 2, 3, D + 'ventilationopening', facing='south'); w.set(1, 1, 4, D + 'warningpost', facing='south')
    return w


def lab2(seed=1, depth=31):
    """подземная лаборатория builds2.lab + шлюзы, трубы, кабели, капсулы, следы экспериментов,
       технический тоннель-лестница на восток до поверхности (павильон на высоте depth) и стволы вентиляции."""
    w = builds2.lab(seed); r = w.r
    X, ZL, H = 70, 60, 5
    # --- трубы и кабели вдоль коридоров под потолком
    for z in (2, 30, 56):
        for x in range(1, X):
            w.set(x, 4, z - 1, D + ('waterpipe_1' if x % 9 else 'twaterpipe_1'), facing='east') if w.get(x, 4, z - 1) in (None, 'minecraft:air') or True else None
            w.set(x, 4, z + 1, 'chain', axis='x') if x % 2 else w.set(x, 4, z + 1, D + 'ventilationduct', facing='east')
    for x in (2, 35, 68):
        for z in range(1, ZL):
            if z in (1, 2, 3, 29, 30, 31, 55, 56, 57): continue
            w.set(x - 1, 4, z, D + 'waterpipe_2', facing='north'); w.set(x + 1, 4, z, 'chain', axis='z')
    # --- шлюз у шахты из корпуса: две гермодвери, камера обеззараживания, табло
    for z in (1, 2, 3):
        for y in (1, 2, 3): w.set(5, y, z, S + 'beton_2'); w.set(9, y, z, S + 'beton_2')
    for xx in (5, 9):
        w.set(xx, 1, 2, 'iron_door', facing='east', half='lower', hinge='left'); w.set(xx, 2, 2, 'iron_door', facing='east', half='upper', hinge='left')
    w.set(7, 3, 2, D + 'fluorescentlamp_2'); w.set(6, 1, 1, D + 'chemicalprotectiveclothing', facing='south'); w.set(8, 1, 3, D + 'lockers', facing='north')
    w.set(7, 4, 2, 'water_cauldron', level='2') if False else w.set(7, 3, 1, D + 'alert_block')
    # --- капсулы-контейнеры в лабораториях: стекло, светящееся ядро, разбитые
    for (cx, cz) in ((12, 15), (20, 15), (46, 15), (54, 15), (12, 44), (54, 44)):
        broken = w.ch(0.35)
        w.set(cx, 1, cz, 'iron_block')
        for y in (2, 3):
            for (dx, dz) in ((-1, 0), (1, 0), (0, -1), (0, 1)): w.set(cx + dx, y, cz + dz, 'air' if broken and w.ch(0.6) else 'light_blue_stained_glass')
            w.set(cx, y, cz, 'water' if not broken else 'air', level='0') if y == 2 else w.set(cx, y, cz, 'sea_lantern' if not broken else 'air')
        w.set(cx, 4, cz, 'iron_block'); w.set(cx, 4, cz + 1, 'chain', axis='y')
        if broken:
            for _ in range(5): w.set(cx + r.randint(-3, 3), 1, cz + r.randint(-3, 3), D + w.pick('glassshards', 'glassshards_2', 'glassshards_3', 'blood', 'blood_2'))
    w.set(33, 1, 44, K + 'labcontainer', facing='south'); w.set(37, 1, 44, K + 'barocamera', facing='south'); w.set(35, 1, 20, K + 'labdetector', facing='south')
    # --- следы экспериментов: кровь, трещины, гильзы-дыры, обгоревший угол, мешок с телом
    for _ in range(45):
        x, z = r.randint(1, X - 1), r.randint(1, ZL - 1)
        if w.get(x, 1, z) in (None, 'minecraft:air') and w.get(x, 0, z) not in (None, 'minecraft:air'):
            w.set(x, 1, z, D + w.pick('blood', 'blood_2', 'blood_3', 'blood_4', 'crack', 'glassshards', 'laboratoryreport', 'bullethole'), facing='north')
    for x in range(60, 66):
        for z in range(40, 46):
            w.set(x, 0, z, w.pick('blackstone', 'basalt', 'soul_soil', 'coal_block'), axis='y'); w.set(x, H, z, 'blackstone') if w.ch(0.5) else None
    w.set(62, 1, 42, D + 'bodybag', facing='east'); w.set(64, 1, 44, T + 'medwaste', facing='south')
    # --- генераторная: дизели doomsday
    for z in (36, 40, 44): w.set(48, 1, z, D + w.pick('generator', 'fixedgenerator'), facing='west')
    # --- аварийное освещение в коридорах
    for z in (2, 30, 56):
        for x in range(6, X, 12): w.set(x, 3, z - 1, 'redstone_lamp', lit='true') if w.ch(0.5) else w.set(x, 4, z, D + 'fluorescentlamp_3')
    # --- технический тоннель: от восточного коридора (x=X, z=30) лестницей вверх на восток
    for i in range(depth):
        x = X + 1 + i; y = 1 + i
        for z in (29, 30, 31):
            w.set(x, y - 1, z, S + 'beton')
            w.set(x, y, z, 'stone_brick_stairs' if z != 30 or True else 'air', facing='east')
            for k in (1, 2, 3, 4): w.set(x, y + k, z, 'air')
        for z in (28, 32):
            for k in range(-1, 5): w.set(x, y + k, z, S + 'beton_2')
        for k in range(5): w.set(x, y + 5, 29 + k % 3, S + 'beton_2')
        if i % 6 == 3: w.set(x, y + 4, 30, D + 'fluorescentlamp_1')
        if i % 4 == 0: w.set(x, y + 1, 28, D + 'waterpipe_1', facing='east')
    w.set(X, 1, 30, 'iron_door', facing='east', half='lower', hinge='left'); w.set(X, 2, 30, 'iron_door', facing='east', half='upper', hinge='left')
    # павильон наверху (пол на высоте depth)
    px = X + depth + 1
    w.box(px, depth, 26, px + 7, depth, 34, S + 'beton')
    for y in range(depth + 1, depth + 5):
        for x in range(px, px + 8): w.set(x, y, 26, S + 'beton_2'); w.set(x, y, 34, S + 'beton_2')
        for z in range(26, 35): w.set(px + 7, y, z, S + 'beton_2')
    w.clear(px, depth + 1, 27, px + 6, depth + 4, 33)
    for z in range(26, 35): w.set(px - 1, depth + 5, z, S + 'beton')
    w.box(px - 1, depth + 5, 26, px + 7, depth + 5, 34, S + 'beton')
    w.set(px + 7, depth + 1, 30, 'iron_door', facing='west', half='lower', hinge='left'); w.set(px + 7, depth + 2, 30, 'iron_door', facing='west', half='upper', hinge='left')
    w.set(px + 7, depth + 3, 30, K + 'radsign', facing='east'); w.set(px + 8, depth + 1, 32, D + 'warningpost', facing='east'); w.set(px + 3, depth + 4, 30, D + 'fluorescentlamp_1')
    w.set(px + 1, depth + 1, 33, D + 'chemicalprotectiveclothing', facing='north'); w.set(px + 1, depth + 1, 27, S + 'elektroshitoksin', facing='south')
    # стволы вентиляции до поверхности (оголовки ставятся отдельно)
    for (vx, vz) in ((55, 40), (60, 10), (22, 45), (50, 52)):
        for y in range(H, depth + 1):
            for (dx, dz) in ((0, 0), (1, 0), (0, 1), (1, 1)): w.set(vx + dx, y, vz + dz, 'air')
            for dx in (-1, 2):
                for dz in range(-1, 3): w.set(vx + dx, y, vz + dz, S + 'beton')
            for dz in (-1, 2):
                for dx in range(-1, 3): w.set(vx + dx, y, vz + dz, S + 'beton')
            if y % 4 == 0: w.set(vx, y, vz, 'iron_bars'); w.set(vx + 1, y, vz + 1, 'iron_bars')
    return w
