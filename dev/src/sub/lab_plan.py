
# ================== ПЛАН v3: комплекс из комнат, связанных разными проходами ==================
def mark(x0, z0, x1, z1): INROOM[z0:z1 + 1, x0:x1 + 1] = True


def narrow(x0, z0, x1, z1, fy):
    """узкий кирпичный ход 2×3"""
    hx = x0 != x1; a0, a1 = sorted((x0, x1) if hx else (z0, z1)); c = z0 if hx else x0
    for u in range(a0, a1 + 1):
        for v in range(-1, 3):
            for y in range(fy - 1, fy + 4):
                x, z = (u, c + v) if hx else (c + v, u)
                if INROOM[z, x] and fy == L1: continue
                edge = v in (-1, 2) or y in (fy - 1, fy + 3)
                if edge:
                    if get(x, y, z) != AIR: put(x, y, z, f(0, 0, 0) if y == fy - 1 else rnd.choice(BRICK))
                else: put(x, y, z, AIR)
        if (u - a0) % 9 == 4:
            x, z = (u, c) if hx else (c, u)
            if not INROOM[z, x]: put(x, fy + 2, z, I('stalunder:lamp', facing='south' if hx else 'east'))

def hall(x0, z0, x1, z1, fy):
    """широкий проход 5×5 с колоннами-тюбингами по краям"""
    hx = x0 != x1; a0, a1 = sorted((x0, x1) if hx else (z0, z1)); c = z0 if hx else x0
    for u in range(a0, a1 + 1):
        col = (u - a0) % 6 == 3
        for v in range(-3, 4):
            for y in range(fy - 1, fy + 6):
                x, z = (u, c + v) if hx else (c + v, u)
                edge = abs(v) == 3 or y in (fy - 1, fy + 5)
                if edge:
                    if get(x, y, z) != AIR:
                        put(x, y, z, f(0, 0, 0) if y == fy - 1 else (I('stalunder:concrete_damp') if y <= fy + 1 else w(0, 0, 0)))
                elif col and abs(v) == 2 and not INROOM[z, x]: put(x, y, z, RIBB if y in (fy, fy + 4) else rnd.choice(PANEL))
                else: put(x, y, z, AIR)
        x, z = (u, c - 2) if hx else (c - 2, u)
        if not col and not INROOM[z, x]: put(x, fy + 4, z, I('stalunder:pipe', axis='x' if hx else 'z'))
        if (u - a0) % 12 == 9:
            x, z = (u, c + 2) if hx else (c + 2, u)
            if not INROOM[z, x]: put(x, fy + 2, z, I('stalunder:lamp', facing='north' if hx else 'west'))

def link(a, b, style, fy=L1):
    """L-образная связь двух точек выбранным типом прохода"""
    (ax, az), (bx, bz) = a, b
    mid = (bx, az) if rnd.random() < .5 else (ax, bz)
    fn = {'service': corridor, 'narrow': narrow, 'hall': hall, 'tube': lambda *q: tube(*q, lamps=3)}[style]
    LINK[0] = True
    for (p, q) in ((a, mid), (mid, b)):
        if p == q: continue
        if p[0] == q[0] or p[1] == q[1]: fn(p[0], p[1], q[0], q[1], fy)
    LINK[0] = False

ROOMS = []      # (name, x0, z0, x1, z1, kind, hgt)
def add_room(name, x0, z0, x1, z1, kind, hgt=4, fy=L1):
    room(x0, z0, x1, z1, fy, hgt, band=t); mark(x0, z0, x1, z1)
    ROOMS.append((name, x0, z0, x1, z1, kind, hgt))

# ---- выход А: будка с люком, шахта с лестницей в комнату-шлюз ----
EX, EZ = 17, 17
add_room('A', 13, 13, 21, 21, 'lockers')
room(EX - 2, EZ - 2, EX + 2, EZ + 2, SURF + 1, 4, floor=f)
fill(EX - 3, SURF + 5, EZ - 3, EX + 3, SURF + 5, EZ + 3, I('stalunder:concrete_2'))
for y in (SURF + 1, SURF + 2): put(EX + 3, y, EZ, AIR)
put(EX + 3, SURF + 1, EZ, I('iron_door', facing='west', half='lower', hinge='left', open='true', powered='false'))
put(EX + 3, SURF + 2, EZ, I('iron_door', facing='west', half='upper', hinge='left', open='true', powered='false'))
put(EX + 4, SURF + 3, EZ - 1, I('stalkercubedr:radiationsign_2', facing='east'))
for y in range(L1 + 4, SURF + 1):
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1): put(EX + dx, y, EZ + dz, w(0, 0, 0) if (dx or dz) else AIR)
for y in range(L1, SURF + 1): put(EX, y, EZ, I('ladder', facing='south', waterlogged='false'))
for y in range(L1, SURF + 1): put(EX, y, EZ - 1, rnd.choice(WALL))
put(EX, SURF + 1, EZ, I('stalkercubedr:hatch', facing='north'))
light(EX + 1, SURF + 3, EZ + 1, 7)

# ---- выход Б: лестничная клетка (уровень 2 ↔ 1 ↔ поверхность), юго-восток ----
HX, HZ = 150, 168
ZN = HZ - 1
WX0, WX1, WZ0, WZ1 = HX - 4, HX + 4, ZN - 1, ZN + 15
for y in range(L2 - 1, SURF + 5):
    for x in range(WX0, WX1 + 1):
        for z in range(WZ0, WZ1 + 1):
            edge = x in (WX0, WX1) or z in (WZ0, WZ1) or y in (L2 - 1, SURF + 4)
            put(x, y, z, (I('stalunder:concrete_damp') if y < L2 + 2 else w(0, 0, 0)) if edge else AIR)
mark(WX0 + 1, WZ0 + 1, WX1 - 1, WZ1 - 1)
WL, EL = range(HX - 3, HX), range(HX + 1, HX + 4)
stairs_run(WL, ZN + 3, 1, L2, 7, 'south'); landing(ZN + 10, ZN + 14, L2 + 7)
stairs_run(EL, ZN + 9, -1, L2 + 7, 7, 'north'); landing(ZN, ZN + 2, L1)
stairs_run(WL, ZN + 3, 1, L1, 8, 'south'); landing(ZN + 11, ZN + 14, L1 + 8)
stairs_run(EL, ZN + 10, -1, L1 + 8, 8, 'north'); landing(ZN, ZN + 2, L1 + 16)
for x in range(HX - 3, HX + 4):
    for z in range(ZN, ZN + 15): put(x, L2 - 1, z, I('stalunder:floor'))
for s_, zz in ((L2, ZN), (L1, ZN), (L1 + 16, ZN), (L2 + 7, ZN + 14), (L1 + 8, ZN + 14)):
    put(HX - 3 if zz == ZN else HX + 3, s_ + 2, zz, I('stalunder:lamp', facing='east' if zz == ZN else 'west'))
for x in (HX - 1, HX, HX + 1):
    for y in range(L1, L1 + 3): put(x, y, WZ0, AIR)
for z in (ZN, ZN + 1, ZN + 2):
    for y in range(L2, L2 + 3): put(WX0, y, z, AIR)
put(HX + 2, SURF, WZ0, I('stalunder:concrete_stairs', facing='north', half='bottom', shape='straight', waterlogged='false'))
for y in (SURF + 1, SURF + 2): put(HX + 2, y, WZ0, AIR)
for x in range(WX0, WX1 + 1):
    for z in range(WZ0, WZ1 + 1):
        if (x in (WX0, WX1) or z in (WZ0, WZ1)) and rnd.random() < 0.12:
            for y in range(SURF + 2 + rnd.randint(0, 1), SURF + 5): put(x, y, z, AIR)
STAIR_DOOR = (HX, WZ0)

# ---- коллектор с каналом (короткий, с севера на юг) ----
CX, CZ0, CZ1, CW = 104, 18, 84, 4
for z in range(CZ0, CZ1 + 1):
    for dx in range(-CW - 1, CW + 2):
        x = CX + dx; prof = 6 if abs(dx) <= 2 else (5 if abs(dx) <= 3 else 4)
        for y in range(L1 - 3, L1 + 8):
            if abs(dx) == CW + 1 or y == L1 - 3 or y > L1 + prof:
                if y <= L1 + prof + 1: put(x, y, z, RIB if (z % 6 == 0 and y > L1 + 2) else w(0, 0, 0))
            elif abs(dx) <= 1:
                put(x, y, z, I('mud') if y == L1 - 2 else WATER if y == L1 - 1 else AIR)
            else: put(x, y, z, f(0, 0, 0) if y < L1 else AIR)
    for dx in (-2, 2):
        put(CX + dx, L1 - 1, z, I('stalunder:concrete'))
        if z % 24 not in (11, 12, 13): put(CX + dx, L1, z, I('doomsday_decoration:guardrail', facing='east' if dx < 0 else 'west'))
    put(CX - CW, L1 + 4, z, I('stalunder:pipe', axis='z')); put(CX + CW, L1 + 4, z, I('stalunder:pipe', axis='z'))
    put(CX + CW, L1 + 3, z, I('stalunder:pipe', axis='z')); put(CX - CW, L1 + 1, z, I('stalunder:cable', facing='east'))
    if z % 12 == 6: put(CX + CW, L1 + 2, z, I('stalunder:lamp', facing='west'))
    if z % 24 == 12:
        for dx in (-1, 0, 1): put(CX + dx, L1 - 1, z, I('minecraft:iron_trapdoor', facing='north', half='top', open='false', powered='false', waterlogged='true'))
mark(CX - CW, CZ0, CX + CW, CZ1)
ROOMS.append(('collector', CX - CW, CZ0, CX + CW, CZ1, 'none', 6))
for z in (22, 27): anom(CX + rnd.choice((-3, 3)), L1, z, 'electra')

# ---- насосный зал с баками и галереей ----
PX0, PZ0, PX1, PZ1, PH = 58, 64, 82, 84, 11
add_room('pump', PX0, PZ0, PX1, PZ1, 'none', PH)
tank(63, 69); tank(63, 79)
for z in range(PZ0, PZ1 + 1): put(63, L1 + 8, z, I('stalunder:pipe', axis='z'))
GY = L1 + 5
for z in range(PZ0, PZ1 + 1):
    for x in (PX1 - 1, PX1): put(x, GY - 1, z, I('iron_trapdoor', facing='west', half='top', open='false', powered='false', waterlogged='false'))
    put(PX1 - 2, GY, z, IRONBARS)
for i in range(5):
    put(PX1 - 7 + i, L1 + i, PZ1, I('stalunder:concrete_stairs', facing='east', half='bottom', shape='straight', waterlogged='false'))
    for k in range(i): put(PX1 - 7 + i, L1 + k, PZ1, I('stalunder:concrete'))
put(PX1 - 2, GY - 1, PZ1, I('iron_trapdoor', facing='west', half='top', open='false', powered='false', waterlogged='false'))
put(62, L1 + 8, 79, I('tarkovdayz:woodcrate', facing='east')); chest(64, L1 + 8, 79, 'west', 'minecraft:chests/simple_dungeon')
for x, z, b in ((72, 82, 'doomsday_decoration:generator'), (76, 82, 'doomsday_decoration:gastank'), (80, 70, 'doomsday_decoration:electricbox')):
    put(x, L1, z, I(b, facing='north'))
dress(68, PZ0, PX1 - 3, PZ1, L1, PH, cols=False)
lamp(72, L1 + PH, 74)

# ---- хранилище за гермодверью (северо-восток) ----
VX0, VZ0, VX1, VZ1 = 160, 14, 172, 24
add_room('vault', VX0, VZ0, VX1, VZ1, 'storage', 5)
add_room('vault_lock', 150, 15, 157, 23, 'none', 5)            # тамбур
for z in range(18, 21):
    for y in range(L1, L1 + 3):
        put(158, y, z, I('stalunder:germodoor', part=str((z - 18) + 3 * (y - L1)), open='false', axis='z'))
    put(158, L1 + 3, z, RIBB)
for y in range(L1, L1 + 4): put(158, y, 17, RIBB); put(158, y, 21, RIBB)
for z in range(18, 21):
    for y in range(L1, L1 + 3): put(159, y, z, AIR)
put(158, L1 + 3, 17, RIBB); put(156, L1 + 3, 16, I('stalkercubedr:radiationsign_2', facing='south'))
put(157, L1 + 1, 22, I('doomsday_decoration:electricbox', facing='west'))
for x in range(VX0 + 1, VX1, 3):
    put(x, L1, VZ0, I('zcraft_decorations:weaponboxbig_1', facing='south'))
    put(x, L1, VZ1, I('zcraft_decorations:military_box_1', facing='north'))
chest(VX1, L1, (VZ0 + VZ1) // 2, 'west', 'minecraft:chests/simple_dungeon')
chest(VX1, L1, (VZ0 + VZ1) // 2 + 1, 'west', 'minecraft:chests/abandoned_mineshaft')
lamp((VX0 + VX1) // 2, L1 + 5, (VZ0 + VZ1) // 2)
lamp(153, L1 + 5, 19)

# ---- обрушенная комната с проломом пола на уровень 2 ----
BX0, BZ0, BX1, BZ1 = 38, 116, 52, 128
add_room('broken', BX0, BZ0, BX1, BZ1, 'none', 5)
HXc, HZc = 45, 122
# полость уровня 2 под комнатой
room(34, 110, 58, 134, L2, L1 - L2 - 1, wall=br, floor=f, band=None)
for x in range(BX0, BX1 + 1):
    for z in range(BZ0, BZ1 + 1):
        d = math.hypot((x - HXc) * 1.0, (z - HZc) * 1.25) + rnd.uniform(-.6, .6)
        if d < 3.2:
            for y in range(L1 - 3, L1): put(x, y, z, AIR)          # дыра сквозь перекрытие
        elif d < 4.4 and rnd.random() < .6:
            put(x, L1 - 1, z, I('stalunder:floor_slab', type='bottom', waterlogged='false'))   # обломанный край
# горка обломков под проломом — по ней спуск/подъём
for x in range(34, 59):
    for z in range(110, 135):
        d = math.hypot(x - HXc, z - HZc); top = int(L1 - 2 - d * 0.9)
        for y in range(L2, max(L2, top + 1)):
            put(x, y, z, rnd.choice((I('stalunder:concrete'), I('stalunder:concrete_2'), I('gravel'), I('cobblestone'))))
        if top >= L2 and rnd.random() < .5 and get(x, top + 1, z) == AIR:
            put(x, top + 1, z, I('stalunder:concrete_slab', type='bottom', waterlogged='false'))
for x, z in ((BX0, BZ0), (BX1, BZ1)): put(x, L1, z, I('zcraft_decorations:fallen_door_3', facing='south'))
lamp(BX0 + 2, L1 + 5, BZ0 + 2, True)
# ограждение у края пролома (кто-то пытался перекрыть)
for x in range(HXc - 4, HXc + 5, 2):
    if get(x, L1, HZc - 5) == AIR: put(x, L1, HZc - 5, I('doomsday_decoration:guardrail', facing='south'))

# ---- лагерь бандитов ----
add_room('camp', 118, 96, 131, 107, 'none', 5)
cx_, cz_ = 124, 101
put(cx_, L1, cz_, I('campfire', facing='north', lit='true', signal_fire='false', waterlogged='false')); be(cx_, L1, cz_, {'id': 'minecraft:campfire'})
for (dx, dz) in ((-4, -4), (5, -4), (-5, 4), (5, 4)): put(118 if dx < 0 else 131, L1, cz_ + dz, I('stalkercubedr:matress', facing='east' if dx < 0 else 'west'))
for x in (120, 122): put(x, L1, 107, I('tarkovdayz:barrel', facing='north'))
put(129, L1, 96, I('tarkovdayz:woodcrate', facing='south')); chest(130, L1, 96, 'south')
put(131, L1 + 2, 100, I('stalkercubedr:anarchy', facing='west'))
light(cx_, L1 + 2, cz_, 13)

# ---- обычные комнаты разных размеров ----
KINDS = ['storage', 'storage', 'lockers', 'office', 'office', 'generator', 'barracks', 'medbay', 'pumps', 'collapsed']
def overlaps(x0, z0, x1, z1, m=4):
    return INROOM[max(0, z0 - m):z1 + m + 1, max(0, x0 - m):x1 + m + 1].any()
placed = 0; tries = 0
while placed < 14 and tries < 3000:
    tries += 1
    wd, ln = rnd.randint(6, 16), rnd.randint(6, 14)
    x0, z0 = rnd.randint(8, S - wd - 10), rnd.randint(8, S - ln - 10)
    if overlaps(x0, z0, x0 + wd, z0 + ln) or (x0 < 64 and z0 + ln > 106 and x0 + wd > 30 and z0 < 140): continue
    kind = KINDS[placed % len(KINDS)]; hgt = 6 if kind in ('pumps', 'generator') else 4
    add_room('r%d' % placed, x0, z0, x0 + wd, z0 + ln, kind, hgt); placed += 1

# ---- связи: минимальное остовное дерево + несколько петель, разные типы проходов ----
def center(r): return ((r[1] + r[3]) // 2, (r[2] + r[4]) // 2)
nodes = [r for r in ROOMS if r[0] not in ('vault',)] + [('stairB', STAIR_DOOR[0], STAIR_DOOR[1], STAIR_DOOR[0], STAIR_DOOR[1], 'none', 4)]
pts = [center(r) for r in nodes]
inT = {0}; edges = []
while len(inT) < len(pts):
    best = min(((math.dist(pts[i], pts[j]), i, j) for i in inT for j in range(len(pts)) if j not in inT))
    edges.append((best[1], best[2])); inT.add(best[2])
extra = sorted(((math.dist(pts[i], pts[j]), i, j) for i in range(len(pts)) for j in range(i + 1, len(pts))
                if (i, j) not in edges and (j, i) not in edges))[:4]
edges += [(i, j) for _, i, j in extra]
for i, j in edges:
    L_ = math.dist(pts[i], pts[j])
    style = rnd.choice(('service', 'service', 'narrow', 'hall', 'tube') if L_ > 30 else ('service', 'narrow', 'narrow'))
    link(pts[i], pts[j], style)
link(center([r for r in ROOMS if r[0] == 'vault_lock'][0]), center([r for r in ROOMS if r[0] == 'collector'][0]), 'service')

# ---- наполнение комнат после прорубки проходов ----
for (name, x0, z0, x1, z1, kind, hgt) in ROOMS:
    if kind == 'none': continue
    dress(x0, z0, x1, z1, L1, hgt, cols=kind in ('storage', 'barracks'))
    cx2, cz2 = (x0 + x1) // 2, (z0 + z1) // 2
    # дверь — ищем проём в стенах, сторона с проёмом не загромождается
    side, dxz = 'n', (cx2, z0)
    for sd, cells in (('n', [(x, z0 - 1) for x in range(x0, x1 + 1)]), ('s', [(x, z1 + 1) for x in range(x0, x1 + 1)]),
                      ('w', [(x0 - 1, z) for z in range(z0, z1 + 1)]), ('e', [(x1 + 1, z) for z in range(z0, z1 + 1)])):
        op = [c for c in cells if get(c[0], L1, c[1]) == AIR]
        if op: side, dxz = sd, op[len(op) // 2]; break
    furnish(kind, x0, z0, x1, z1, L1, side, dxz)
    lamp(cx2, L1 + hgt, cz2, rnd.random() > 0.15)

# ================== УРОВЕНЬ 2 ==================
# от полости под проломом — кирпичная труба на юг и на восток к лестничной клетке (по пути кисель)
tube(46, 135, 46, ZN + 1, L2, lamps=3, dark=0.6, channel=-1)
tube(46, ZN + 1, WX0 - 1, ZN + 1, L2, lamps=3, dark=0.5, channel=1, rubble=1)
for x in (70, 84, 97): anom(x, L2, ZN + 1 + rnd.choice((-2, 2)), 'kissel')
# схрон к западу от полости, узкий лаз
SX0, SZ0, SX1, SZ1 = 18, 116, 27, 124
room(SX0, SZ0, SX1, SZ1, L2, 4, band=t)
narrow(28, 120, 33, 120, L2)
put(SX0, L2, SZ0, I('zcraft_decorations:bunk_bed', facing='east'))
put(SX0 + 3, L2, SZ0, I('zcraft_decorations:folding_table', facing='south')); put(SX0 + 3, L2 + 1, SZ0, I('stalkercubedr:radioblock', facing='south'))
put(SX0 + 5, L2, SZ0, I('doomsday_decoration:lockers', facing='south'))
put(SX1, L2, SZ1, I('zcraft_decorations:weaponboxbig_1', facing='west'))
put(SX0, L2 + 2, SZ0 + 4, I('stalkercubedr:mapblock', facing='east'))
chest(SX1, L2, SZ0, 'west', 'minecraft:chests/simple_dungeon')
lamp(SX0 + 4, L2 + 4, SZ0 + 4)
# тайный выход: за решёткой вентиляции в северной стене схрона — лаз и лестница наверх под люк в кустах
VX, VZ = 22, SZ0 - 1
put(VX, L2, VZ, I('iron_trapdoor', facing='south', half='bottom', open='true', powered='false', waterlogged='false'))
for z in range(VZ - 6, VZ):
    put(VX, L2, z, AIR); put(VX, L2 - 1, z, I('iron_block'))
for y in range(L2, SURF):
    put(VX, y, VZ - 7, I('ladder', facing='south', waterlogged='false'))
    for dx, dz in ((-1, 0), (1, 0), (0, -1)): put(VX + dx, y, VZ - 7 + dz, rnd.choice(WALL))
put(VX, SURF, VZ - 7, I('spruce_trapdoor', facing='south', half='top', open='false', powered='false', waterlogged='false'))
for dx in (-1, 0, 1):
    for dz in (-1, 0, 1):
        if dx or dz: put(VX + dx, SURF + 1, VZ - 7 + dz, I('oak_leaves', distance='1', persistent='true', waterlogged='false'))
put(VX + 1, SURF + 2, VZ - 7, I('oak_leaves', distance='1', persistent='true', waterlogged='false'))
