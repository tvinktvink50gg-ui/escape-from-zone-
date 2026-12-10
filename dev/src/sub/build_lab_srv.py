"""Подземка в духе подземелий НИИ (оригинальная планировка) — тестовый мир.
Мир 192×192 (12×12 чанков), поверхность y=40. Уровень 1: пол y=24, уровень 2: пол y=10.
python3 build_sub.py <папка_мира>"""
import os, sys, random, math, gzip, shutil
import numpy as np
sys.path.insert(0, os.path.expanduser('~/w/map18'))
from core import R, YMIN, YMAX
from anvil import Region, section_nbt, chunk_nbt
import nbt2
from nbt2 import L, Byte, Long

S = 192; H = YMAX - YMIN; SURF = 64
L1, L2 = 48, 34                      # полы уровней
rnd = random.Random(7)
A = np.zeros((H, S, S), np.int32)    # [y, z, x]
INROOM = np.zeros((S, S), bool)
BES = {}                             # (cx,cz) -> [be]
LIGHTS = []

def I(n, **p): return R.id(n, **p)
def Y(y): return y - YMIN
LINK = [False]
def put(x, y, z, b):
    if 0 <= x < S and 0 <= z < S and YMIN <= y < YMAX:
        if LINK[0] and L1 - 1 <= y <= L1 + 12 and INROOM[z, x]: return      # проходы не трогают внутренность комнат
        A[Y(y), z, x] = b
def get(x, y, z): return A[Y(y), z, x]
def fill(x0, y0, z0, x1, y1, z1, b):
    xa, xb = sorted((x0, x1)); ya, yb = sorted((y0, y1)); za, zb = sorted((z0, z1))
    if callable(b):
        for y in range(ya, yb + 1):
            for z in range(za, zb + 1):
                for x in range(xa, xb + 1): put(x, y, z, b(x, y, z))
    else: A[Y(ya):Y(yb) + 1, za:zb + 1, xa:xb + 1] = b
def be(x, y, z, d):
    d = dict(d); d.update({'x': x, 'y': y, 'z': z, 'keepPacked': Byte(0)})
    BES.setdefault((x >> 4, z >> 4), []).append(d)

AIR = I('air')
# ---------- материалы ----------
WALL = [I('stalunder:concrete')] * 3 + [I('stalunder:concrete_2')] * 2
FLOOR = [I('stalunder:floor')] * 5 + [I('stalunder:concrete_2')]
TILE = [I('stalunder:concrete_damp')]
BRICK = [I('stalunder:brick')]
RIB = I('stalunder:rib')
def w(x, y, z): return rnd.choice(WALL)
def f(x, y, z): return rnd.choice(FLOOR)
def t(x, y, z): return rnd.choice(TILE)
def br(x, y, z): return rnd.choice(BRICK)
WATER = I('water', level=0)
YELLOW, BLACK = I('yellow_concrete'), I('black_concrete')
IRONBARS = I('iron_bars')
CHAIN = I('chain', axis='x'), I('chain', axis='z'), I('chain', axis='y')
def light(x, y, z, lv=11): LIGHTS.append((x, y, z, lv))
OPPD = {(1, 0): 'west', (-1, 0): 'east', (0, 1): 'north', (0, -1): 'south'}
def lamp(x, y, z, on=True):
    """бра на ближайшей стене; y — потолок над точкой, лампа на 2 ниже потолка"""
    if not on: return
    ly = y - 2
    best = None
    for (dx, dz), face in OPPD.items():
        for k in range(1, 10):
            if get(x + dx * k, ly, z + dz * k) != AIR:
                if best is None or k < best[0]: best = (k, x + dx * (k - 1), z + dz * (k - 1), face)
                break
    if best and get(best[1], ly, best[2]) == AIR: put(best[1], ly, best[2], I('stalunder:lamp', facing=best[3]))

# ---------- земля ----------
for y in range(YMIN, SURF + 1):
    A[Y(y)] = I('bedrock') if y == YMIN else I('deepslate') if y < 0 else I('dirt') if y > SURF - 4 and y < SURF else I('grass_block', snowy='false') if y == SURF else I('stone')
# каменные «жилы» вокруг тоннелей — чтобы при прорубании не видеть однородный камень
for _ in range(300):
    x, y, z = rnd.randrange(S), rnd.randrange(0, SURF - 4), rnd.randrange(S)
    A[Y(y), z, x] = rnd.choice((I('andesite'), I('tuff'), I('gravel'), I('clay')))

# ---------- примитивы ----------
def tunnel(x0, z0, x1, z1, fy, wid, hgt, wall=w, floor=f, ceil=w, band=None, pipes=True, lamps=8, dark=0.25):
    """прямой коридор по X или Z; (x0,z0)-(x1,z1) — ось; wid нечётная"""
    hx = (x0 != x1); r = wid // 2
    a0, a1 = sorted((x0, x1) if hx else (z0, z1)); c = z0 if hx else x0
    def P(u, v, y, b):
        if hx: put(u, y, v, b)
        else: put(v, y, u, b)
    for u in range(a0, a1 + 1):
        for v in range(c - r - 1, c + r + 2):
            side = v in (c - r - 1, c + r + 1)
            for y in range(fy - 1, fy + hgt + 1):
                if side or y == fy - 1 or y == fy + hgt:
                    cur = get(u if hx else v, y, v if hx else u)
                    if cur in (AIR,): continue          # не замуровывать уже прорубленное
                    if y == fy - 1: P(u, v, y, floor(0, 0, 0))
                    elif y == fy + hgt: P(u, v, y, ceil(0, 0, 0))
                    else: P(u, v, y, band(0, 0, 0) if (band and y <= fy + 1) else wall(0, 0, 0))
                else: P(u, v, y, AIR)
        # трубы вдоль одной стены на высоте 3
        if pipes and hgt >= 4:
            P(u, c - r, fy + hgt - 1, I('stalunder:pipe', axis='x' if hx else 'z'))
        if lamps and (u - a0) % lamps == lamps // 2:
            on = rnd.random() > dark
            xx, zz = (u, c) if hx else (c, u)
            lamp(xx, fy + hgt, zz, on)
    return


# ---------- круглый тоннель с рёбрами тюбингов (как в подземельях) ----------
PANEL = [I('stalunder:concrete')] * 3 + [I('stalunder:concrete_2')] * 2
def P_ST(face, half): return I('stalunder:concrete_stairs', facing=face, half=half, shape='straight', waterlogged='false')
def P_SL(typ): return I('stalunder:concrete_slab', type=typ, waterlogged='false')
def P_ARC(face): return I('stalunder:concrete_arc', facing=face)
def R_ARC(face): return I('stalunder:rib_arc', facing=face)
def R_ST(face, half): return I('stalunder:rib_stairs', facing=face, half=half, shape='straight', waterlogged='false')
RIBB = I('stalunder:rib')
def R_SL(typ): return I('stalunder:rib_slab', type=typ, waterlogged='false')
def tube(x0, z0, x1, z1, fy, R=5, ribstep=4, channel=1, lamps=3, dark=0.35, cables=True, pipes=True, wet=0.5, rubble=0):
    """круглый тоннель R=5 (ширина 9): свод из цепочки скруглений; пол на fy-1, центр сечения fy+1"""
    hx = (x0 != x1); a0, a1 = sorted((x0, x1) if hx else (z0, z1)); c = z0 if hx else x0
    neg, pos = ('north', 'south') if hx else ('west', 'east')
    cy = fy + 1; top = R - 1
    ARCS = {(top, 2), (top - 1, 3), (top - 2, 4)}           # (h, |v|) — дуга свода
    SHELL_IN = {(top, 3), (top, 4), (top - 1, 4)}           # углы за дугой — бетон
    def XYZ(u, v, h): return (u, cy + h, c + v) if hx else (c + v, cy + h, u)
    for u in range(a0, a1 + 1):
        rib = (u - a0) % ribstep == 0
        for v in range(-R - 1, R + 2):
            for h in range(-3, R + 2):
                x, y, z = XYZ(u, v, h); av = abs(v)
                inner = av <= R - 1 and -1 <= h <= top and (h, av) not in SHELL_IN
                if inner:
                    face = neg if v < 0 else pos
                    if h == top and av <= 1: put(x, y, z, R_SL('top') if rib else P_SL('top'))
                    elif (h, av) in ARCS: put(x, y, z, R_ARC(face) if rib else P_ARC(face))
                    elif rib and av == R - 1 and h <= 1: put(x, y, z, R_ST(face, 'bottom') if h == -1 else RIBB)
                    else: put(x, y, z, AIR)
                elif h <= -2 and av <= R - 1:
                    if get(x, y, z) == AIR: continue
                    put(x, y, z, f(0, 0, 0) if h == -2 else rnd.choice(PANEL))
                elif av <= R and h <= R:
                    if get(x, y, z) == AIR: continue
                    put(x, y, z, RIBB if rib else (I('stalunder:concrete_damp') if h <= 0 else rnd.choice(PANEL)))
        if channel:
            x, y, z = XYZ(u, channel * (R - 2), -2); put(x, y, z, WATER)
            x, y, z = XYZ(u, channel * (R - 2), -3); put(x, y, z, I('mud'))
        sv = -channel if channel else -1
        if cables:                                           # кабели идут сквозь рёбра
            x, y, z = XYZ(u, sv * (R - 1), 1); put(x, y, z, I('stalunder:cable', facing=pos if sv < 0 else neg))
            if (u - a0) % 16 == 10:                          # распределительная коробка над кабелем
                x, y, z = XYZ(u, sv * (R - 1), 2)
                if get(x, y, z) == AIR: put(x, y, z, I('doomsday_decoration:electricbox', facing=pos if sv < 0 else neg))
        if lamps and not rib and (u - a0) % (ribstep * lamps) == 2 and rnd.random() > dark:
            x, y, z = XYZ(u, -sv * (R - 1), 1)
            if get(x, y, z) == AIR: put(x, y, z, I('stalunder:lamp', facing=pos if -sv < 0 else neg))
        if pipes:                                            # две трубы следуют изгибу свода
            for vv, hh in ((R - 2, 2), (R - 3, 3)):
                x, y, z = XYZ(u, -sv * vv, hh)
                if get(x, y, z) == AIR: put(x, y, z, I('stalunder:pipe', axis='x' if hx else 'z'))
    # завал: куча обломков у одной стены в середине тоннеля
    for k in range(rubble):
        um = rnd.randint(a0 + 4, a1 - 4); side = rnd.choice((-1, 1))
        for du in range(-3, 4):
            for dv in range(0, 4):
                hgt = 2 - abs(du) // 2 - dv // 2
                for hh in range(-1, -1 + max(0, hgt)):
                    x, y, z = XYZ(um + du, side * (R - 1 - dv), hh)
                    if get(x, y, z) == AIR: put(x, y, z, rnd.choice((I('stalunder:concrete'), I('gravel'), I('stalunder:concrete_2'), I('cobblestone'))))
                x, y, z = XYZ(um + du, side * (R - 1 - dv), -1 + max(0, hgt))
                if get(x, y, z) == AIR and hgt >= 0 and rnd.random() < .5: put(x, y, z, I('stalunder:concrete_slab', type='bottom', waterlogged='false'))

def room(x0, z0, x1, z1, fy, hgt, wall=w, floor=f, band=None):
    for x in range(x0 - 1, x1 + 2):
        for z in range(z0 - 1, z1 + 2):
            for y in range(fy - 1, fy + hgt + 1):
                inside = x0 <= x <= x1 and z0 <= z <= z1 and fy <= y < fy + hgt
                if inside: put(x, y, z, AIR); continue
                if get(x, y, z) == AIR: continue
                if y == fy - 1: put(x, y, z, floor(x, y, z))
                elif band and y <= fy + 1: put(x, y, z, band(x, y, z))
                else: put(x, y, z, wall(x, y, z))


def dress(x0, z0, x1, z1, fy, hgt, cols=True, wet=0.5):
    """оживить комнату: рёбра-балки на потолке, колонны, трубы и кабели вдоль стен, лужи, плесень"""
    along_x = (x1 - x0) >= (z1 - z0)
    top = fy + hgt - 1
    n = (x1 - x0) if along_x else (z1 - z0)
    for i in range(0, n + 1, 4):                      # балки поперёк длинной стороны
        if along_x:
            for z in range(z0, z1 + 1):
                if get(x0 + i, top, z) == AIR: put(x0 + i, top, z, R_SL('top'))
            for z in (z0, z1):
                for y in range(fy, top):
                    if get(x0 + i, y, z) == AIR: put(x0 + i, y, z, RIBB)
        else:
            for x in range(x0, x1 + 1):
                if get(x, top, z0 + i) == AIR: put(x, top, z0 + i, R_SL('top'))
    # трубы под потолком вдоль длинной стороны, кабели по стене
    for k in range(n + 1):
        if along_x:
            for (zz, yy) in ((z0, top - 1), (z0 + 1, top - 1)):
                if get(x0 + k, yy, zz) == AIR: put(x0 + k, yy, zz, I('stalunder:pipe', axis='x'))
            if get(x0 + k, fy + 2, z1) == AIR: put(x0 + k, fy + 2, z1, I('stalunder:cable', facing='north'))
        else:
            for (xx, yy) in ((x0, top - 1), (x0 + 1, top - 1)):
                if get(xx, yy, z0 + k) == AIR: put(xx, yy, z0 + k, I('stalunder:pipe', axis='z'))
            if get(x1, fy + 2, z0 + k) == AIR: put(x1, fy + 2, z0 + k, I('stalunder:cable', facing='west'))
    # колонны посередине в широких залах
    if cols and min(x1 - x0, z1 - z0) >= 10:
        for i in range(4, n - 2, 8):
            cx, cz = ((x0 + i, (z0 + z1) // 2) if along_x else ((x0 + x1) // 2, z0 + i))
            if get(cx, fy, cz) == AIR:
                for y in range(fy, top + 1): put(cx, y, cz, RIBB if y in (fy, top) else rnd.choice(PANEL))

def door(x, y, z, axis_x, kind='doomsday_decoration:damageddoor_21'):
    put(x, y, z, AIR); put(x, y + 1, z, AIR)
    put(x, y, z, I('iron_door', facing='east' if axis_x else 'south', half='lower', hinge='left', open='true', powered='false'))
    put(x, y + 1, z, I('iron_door', facing='east' if axis_x else 'south', half='upper', hinge='left', open='true', powered='false'))

def anom(x, y, z, a):
    put(x, y, z, I('stalarts:anomaly_' + a)); be(x, y, z, {'id': 'stalarts:anomaly'})

def chest(x, y, z, facing, table='minecraft:chests/abandoned_mineshaft'):
    put(x, y, z, I('chest', facing=facing, type='single', waterlogged='false'))
    be(x, y, z, {'id': 'minecraft:chest', 'LootTable': table, 'LootTableSeed': Long(rnd.randrange(1 << 40))})

def debris(x0, z0, x1, z1, fy, n):
    return
    opts = [I('zcraft_decorations:trash_bag_1', facing='north'), I('zcraft_decorations:cardbox_2', facing='east'),
            I('stalunder:floor_slab', type='bottom', waterlogged='false'),
            I('zcraft_decorations:fallen_door_3', facing='south'), I('tarkovdayz:cardboardbox', facing='west'),
I('zcraft_decorations:broken_chair_2', facing='east')]
    for _ in range(n):
        x, z = rnd.randint(x0, x1), rnd.randint(z0, z1)
        if get(x, fy, z) == AIR and get(x, fy - 1, z) != AIR:
            b = rnd.choice(opts)
            put(x, fy, z, b)

# ================== КОМПЛЕКС НИИ: служебный коридор и комнаты разных размеров ==================
def corridor(x0, z0, x1, z1, fy, hgt=4):
    """прямоугольный служебный коридор шириной 3: рёбра-рамы каждые 6, трубы под потолком, кабель, бра"""
    hx = x0 != x1; a0, a1 = sorted((x0, x1) if hx else (z0, z1)); c = z0 if hx else x0
    neg, pos = ('north', 'south') if hx else ('west', 'east')
    def XYZ(u, v, y): return (u, y, c + v) if hx else (c + v, y, u)
    for u in range(a0, a1 + 1):
        frame = (u - a0) % 6 == 0
        for v in range(-2, 3):
            for y in range(fy - 1, fy + hgt + 1):
                x, yy, z = XYZ(u, v, y); wallv = abs(v) == 2; floor = y == fy - 1; ceil = y == fy + hgt
                if wallv or floor or ceil:
                    if get(x, yy, z) == AIR: continue
                    if floor: put(x, yy, z, f(0, 0, 0))
                    elif frame: put(x, yy, z, RIBB)
                    elif wallv and y <= fy + 1: put(x, yy, z, I('stalunder:concrete_damp'))
                    else: put(x, yy, z, w(0, 0, 0))
                else: put(x, yy, z, AIR)
        if frame:                                            # рама: ребро под потолком
            for v in (-1, 0, 1):
                x, yy, z = XYZ(u, v, fy + hgt - 1); put(x, yy, z, R_SL('top'))
        else:
            for v in (-1, 0):
                x, yy, z = XYZ(u, v, fy + hgt - 1); put(x, yy, z, I('stalunder:pipe', axis='x' if hx else 'z'))
        x, yy, z = XYZ(u, 1, fy + 1); put(x, yy, z, I('stalunder:cable', facing=neg))
        if (u - a0) % 10 == 5:
            x, yy, z = XYZ(u, -1, fy + 2); put(x, yy, z, I('stalunder:lamp', facing=pos))

def doorway(x, z, fy, along_x, kind):
    """проём в стене на (x,z): along_x — стена идёт вдоль X (проём смотрит на север/юг)"""
    for y in range(fy, fy + 3): put(x, y, z, AIR)
    if along_x:
        for y in range(fy, fy + 3): put(x - 1, y, z, RIBB); put(x + 1, y, z, RIBB)
        put(x, fy + 3, z, RIBB)
    else:
        for y in range(fy, fy + 3): put(x, y, z - 1, RIBB); put(x, y, z + 1, RIBB)
        put(x, fy + 3, z, RIBB)
    if kind == 'door':
        f_ = 'south' if along_x else 'east'
        put(x, fy, z, I('iron_door', facing=f_, half='lower', hinge='left', open='true', powered='false'))
        put(x, fy + 1, z, I('iron_door', facing=f_, half='upper', hinge='left', open='true', powered='false'))

def wall_cells(x0, z0, x1, z1, side):
    """клетки пола вдоль стены комнаты; side: 'n','s','w','e'; возвращает (x,z,facing от стены)"""
    if side == 'n': return [(x, z0, 'south') for x in range(x0, x1 + 1)]
    if side == 's': return [(x, z1, 'north') for x in range(x0, x1 + 1)]
    if side == 'w': return [(x0, z, 'east') for z in range(z0, z1 + 1)]
    return [(x1, z, 'west') for z in range(z0, z1 + 1)]

def furnish(kind, x0, z0, x1, z1, fy, door_side, door_xz):
    """логичная расстановка по типу комнаты; не загораживаем проход у двери"""
    dx, dz = door_xz
    def free(x, z): return get(x, fy, z) == AIR and abs(x - dx) + abs(z - dz) > 2
    sides = [s_ for s_ in 'nswe' if s_ != door_side]
    far = {'n': 's', 's': 'n', 'w': 'e', 'e': 'w'}[door_side]
    side_walls = [s_ for s_ in sides if s_ != far]
    def row(side, blocks, step=1, skip_ends=1):
        cells = wall_cells(x0, z0, x1, z1, side)[skip_ends:len(wall_cells(x0, z0, x1, z1, side)) - skip_ends]
        for i, (x, z, fc) in enumerate(cells[::step]):
            if free(x, z): put(x, fy, z, I(rnd.choice(blocks), facing=fc))
    def wall_item(side, block, y_off=1, at=0.5):
        cells = wall_cells(x0, z0, x1, z1, side); x, z, fc = cells[int(len(cells) * at)]
        if get(x, fy + y_off, z) == AIR: put(x, fy + y_off, z, I(block, facing=fc))
    if kind == 'storage':
        CR = ['tarkovdayz:woodcrate', 'zcraft_decorations:cardbox_1', 'zcraft_decorations:cardbox_3', 'zcraft_decorations:military_box_1',
              'tarkovdayz:armycrate', 'zcraft_decorations:ammobox_2']
        row(far, CR); row(side_walls[0], CR, 1)
        for x, z, fc in wall_cells(x0, z0, x1, z1, far)[1:-1:3]:
            if get(x, fy + 1, z) == AIR and get(x, fy, z) != AIR: put(x, fy + 1, z, I('zcraft_decorations:cardbox_2', facing=fc))
        chest(*(lambda c: (c[0], fy, c[1], c[2]))(wall_cells(x0, z0, x1, z1, side_walls[-1])[1]))
    elif kind == 'lockers':
        row(far, ['doomsday_decoration:lockers', 'doomsday_decoration:lockers_2'], 1)
        mid = [(x, (z0 + z1) // 2) for x in range(x0 + 2, x1 - 1)] if (x1 - x0) > (z1 - z0) else [((x0 + x1) // 2, z) for z in range(z0 + 2, z1 - 1)]
        for x, z in mid:
            if free(x, z): put(x, fy, z, I('stalunder:concrete_slab', type='bottom', waterlogged='false'))     # скамья
    elif kind == 'office':
        row(far, ['zcraft_decorations:controlltable_1', 'zcraft_decorations:controlltable_3', 'zcraft_decorations:filebox_1'], 2)
        cx_, cz_ = (x0 + x1) // 2, (z0 + z1) // 2
        if free(cx_, cz_):
            put(cx_, fy, cz_, I('zcraft_decorations:folding_table', facing='south'))
            if get(cx_, fy + 1, cz_) == AIR: put(cx_, fy + 1, cz_, I('stalkercubedr:radioblock', facing='south'))
            for (ax, az, fc) in ((cx_, cz_ - 1, 'south'), (cx_, cz_ + 1, 'north')):
                if free(ax, az): put(ax, fy, az, I('zcraft_decorations:folding_chair_1', facing=fc))
        wall_item(side_walls[0], 'stalkercubedr:mapblock', 1)
    elif kind == 'generator':
        row(far, ['doomsday_decoration:generator'], 2)
        row(side_walls[0], ['doomsday_decoration:electricbox'], 3)
        wall_item(door_side if False else side_walls[-1], 'stalkercubedr:voltagesign', 2, 0.3)
        for x, z, fc in wall_cells(x0, z0, x1, z1, far):
            if get(x, fy + 3, z) == AIR: put(x, fy + 3, z, I('stalunder:cable', facing=fc))
    elif kind == 'barracks':
        row(far, ['zcraft_decorations:bunk_bed'], 2); row(side_walls[0], ['zcraft_decorations:bunk_bed'], 2)
        if side_walls[1:]: row(side_walls[1], ['doomsday_decoration:lockers'], 2)
    elif kind == 'medbay':
        row(far, ['doomsday_decoration:medical_bed'], 3)
        wall_item(side_walls[0], 'doomsday_decoration:medicalbox', 1)
        row(side_walls[-1], ['zcraft_decorations:cerlocker_1'], 3)
    elif kind == 'pumps':
        for x, z, fc in wall_cells(x0, z0, x1, z1, far)[1:-1:3]:
            if free(x, z):
                put(x, fy, z, I(rnd.choice(('doomsday_decoration:oiltank', 'doomsday_decoration:gastank')), facing=fc))
        for x, z, fc in wall_cells(x0, z0, x1, z1, side_walls[0])[1:-1:2]:          # стояки до потолка
            for y in range(fy, fy + 6):
                if get(x, y, z) == AIR: put(x, y, z, I('stalunder:pipe', axis='y'))
    elif kind == 'collapsed':
        # обрушение угла: конус обломков от дальней стены
        cxr, czr = rnd.choice(((x0, z0), (x1, z0), (x0, z1), (x1, z1)))
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                d = math.hypot(x - cxr, z - czr); hgt = int(4.5 - d * 0.9)
                for y in range(fy, fy + max(0, hgt)): put(x, y, z, rnd.choice((I('stalunder:concrete'), I('stalunder:concrete_2'), I('gravel'), I('cobblestone'))))
                if 0 <= hgt and d < 6 and rnd.random() < .5 and get(x, fy + max(0, hgt), z) == AIR:
                    put(x, fy + max(0, hgt), z, I('stalunder:concrete_slab', type='bottom', waterlogged='false'))
        for y in range(fy + 4, fy + 7):                     # пролом в потолке над завалом
            if get(cxr, y, czr) != AIR: put(cxr, y, czr, AIR)

def stairs_run(xs, z0, step, y0, n, face):
    for i in range(n):
        z = z0 + i * step; y = y0 + i
        for x in xs:
            put(x, y, z, I('stalunder:concrete_stairs', facing=face, half='bottom', shape='straight', waterlogged='false'))
            put(x, y - 1, z, I('stalunder:concrete'))
        put(HX, y + 1, z, IRONBARS)                           # перила над пролётом
def landing(z0, z1, s):
    for x in range(HX - 3, HX + 4):
        for z in range(z0, z1 + 1): put(x, s - 1, z, I('stalunder:floor')); put(x, s - 2, z, I('stalunder:concrete'))
def tank(cx, cz, r=3, h=7):
    for y in range(L1, L1 + h):
        for x in range(cx - r, cx + r + 1):
            for z in range(cz - r, cz + r + 1):
                d = math.hypot(x - cx, z - cz)
                if d <= r + 0.3: put(x, y, z, BLACK if y in (L1 + 1, L1 + h - 2) and d > r - 0.8 else YELLOW)
    for x in range(cx - 1, cx + 2):
        for z in range(cz - 1, cz + 2): put(x, L1 + h, z, I('yellow_terracotta'))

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
# ---------- свет (невидимые блоки света в воздухе) ----------
for x, y, z, lv in LIGHTS:
    if get(x, y, z) == AIR: put(x, y, z, I('light', level=str(lv), waterlogged='false'))

# ================== ЗАПИСЬ ==================
OXW, OZW = 1536, 0
def write(world):
    rd = os.path.join(world, 'region'); os.makedirs(rd, exist_ok=True)
    for d in ('entities', 'poi'): os.makedirs(os.path.join(world, d), exist_ok=True)
    states = R.states; regs = {}
    for cz in range(S // 16):
        for cx in range(S // 16):
            secs = []
            for sy in range(YMIN // 16, YMAX // 16):
                blk = A[Y(sy * 16):Y(sy * 16) + 16, cz * 16:cz * 16 + 16, cx * 16:cx * 16 + 16]
                secs.append(section_nbt(sy, blk, states, 'minecraft:plains'))
            ax, az = cx + OXW // 16, cz + OZW // 16
            bes = [dict(b, x=b['x'] + OXW, z=b['z'] + OZW) for b in BES.get((cx, cz), [])]
            k = (ax >> 5, az >> 5)
            if k not in regs: regs[k] = Region(os.path.join(rd, 'r.%d.%d.mca' % k))
            regs[k].put(ax, az, chunk_nbt(ax, az, secs, bes))
    for r in regs.values(): r.save()

def level(world, src):
    d = nbt2.loads(gzip.decompress(open(src, 'rb').read())); D = d['Data']
    D.pop('Player', None)
    D['LevelName'] = 'Подземка v3'
    D['SpawnX'], D['SpawnY'], D['SpawnZ'] = EX + 3, SURF + 1, EZ + 4
    D['GameType'] = 1; D['allowCommands'] = Byte(1)
    D['WorldGenSettings']['dimensions']['minecraft:overworld']['generator'] = {
        'type': 'minecraft:flat',
        'settings': {'biome': 'minecraft:plains', 'features': Byte(0), 'lakes': Byte(0), 'structure_overrides': L(8, []),
                     'layers': L(10, [{'block': 'minecraft:bedrock', 'height': 1}, {'block': 'minecraft:deepslate', 'height': 63},
                                      {'block': 'minecraft:stone', 'height': 37}, {'block': 'minecraft:dirt', 'height': 3},
                                      {'block': 'minecraft:grass_block', 'height': 1}])}}
    open(os.path.join(world, 'level.dat'), 'wb').write(gzip.compress(nbt2.dumps(d)))

if __name__ == '__main__':
    out = sys.argv[1]
    if os.path.exists(out): shutil.rmtree(out)
    os.makedirs(out)
    write(out); level(out, sys.argv[2])
    np.save('/tmp/sub_A.npy', A)
    import pickle; pickle.dump(R.states, open('/tmp/sub_states.pkl', 'wb'))
    print('ok', len(R.states), 'состояний')
