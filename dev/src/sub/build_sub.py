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

S = 192; H = YMAX - YMIN; SURF = 40
L1, L2 = 24, 10                      # полы уровней
rnd = random.Random(7)
A = np.zeros((H, S, S), np.int32)    # [y, z, x]
BES = {}                             # (cx,cz) -> [be]
LIGHTS = []

def I(n, **p): return R.id(n, **p)
def Y(y): return y - YMIN
def put(x, y, z, b):
    if 0 <= x < S and 0 <= z < S and YMIN <= y < YMAX: A[Y(y), z, x] = b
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

# ================== ПЛАН ==================
# Вход А: будка с люком (северо-запад), шахта с лестницей на уровень 1
EX, EZ = 24, 30
room(EX - 2, EZ - 2, EX + 2, EZ + 2, SURF + 1, 4, wall=lambda *a: rnd.choice(WALL), floor=f)
fill(EX - 3, SURF + 5, EZ - 3, EX + 3, SURF + 5, EZ + 3, I('stalunder:concrete_2'))
for y in range(SURF + 1, SURF + 3): put(EX + 3, y, EZ, AIR)
put(EX + 3, SURF + 1, EZ, I('iron_door', facing='west', half='lower', hinge='left', open='true', powered='false'))
put(EX + 3, SURF + 2, EZ, I('iron_door', facing='west', half='upper', hinge='left', open='true', powered='false'))
put(EX + 4, SURF + 3, EZ - 1, I('stalkercubedr:radiationsign_2', facing='east'))
light(EX, SURF + 3, EZ, 8)
# шахта 2×2 с лестницей
for y in range(L1, SURF + 1):
    for dx in (-1, 0, 1, 2):
        for dz in (-1, 0, 1, 2):
            edge = dx in (-1, 2) or dz in (-1, 2)
            put(EX + dx, y, EZ + dz, w(0, 0, 0) if edge else AIR)
    put(EX, y, EZ, I('ladder', facing='east', waterlogged='false'))
put(EX, SURF + 1, EZ, I('stalkercubedr:hatch', facing='north'))
put(EX + 1, SURF + 1, EZ + 1, I('minecraft:air'))
for y in range(L1 + 4, SURF, 9): light(EX + 1, y, EZ + 1, 7)

# Уровень 1: служебный коридор от шахты на восток к коллектору
tube(EX, EZ, 71, EZ, L1)
for y in range(L1, L1 + 4):
    for dz in (0, 1): put(EX + dz * 0, y, EZ + 1, AIR)
put(EX, L1, EZ, I('ladder', facing='east', waterlogged='false'))
# боковая кладовка
room(40, EZ + 6, 47, EZ + 11, L1, 4, band=t)
for x in range(41, 46, 2): put(x, L1, EZ + 11, I('doomsday_decoration:lockers', facing='north'))
put(40, L1, EZ + 6, I('doomsday_decoration:electricbox', facing='south'))
put(47, L1 + 1, EZ + 11, I('sbm:elektroshit1', facing='north'))
for zz in range(EZ + 3, EZ + 6):
    put(44, L1, zz, AIR); put(44, L1 + 1, zz, AIR)
lamp(43, L1 + 4, EZ + 8, True)
chest(46, L1, EZ + 7, 'west')
debris(40, EZ + 6, 47, EZ + 11, L1, 6)

# ---------- Коллектор: главная галерея с каналом, с севера на юг ----------
CX = 76; CZ0, CZ1 = 14, 136; CW = 4        # ось X=76, половина ширины
for z in range(CZ0, CZ1 + 1):
    for dx in range(-CW - 1, CW + 2):
        x = CX + dx
        prof = 6 if abs(dx) <= 2 else (5 if abs(dx) <= 3 else 4)   # свод
        for y in range(L1 - 3, L1 + 8):
            if abs(dx) == CW + 1 or y == L1 - 3 or y > L1 + prof:
                if y <= L1 + prof + 1: put(x, y, z, RIB if (z % 6 == 0 and y > L1 + 2) else w(0, 0, 0))
            elif abs(dx) <= 1:                                   # канал шириной 3
                if y == L1 - 2: put(x, y, z, I('minecraft:mud') if rnd.random() < 0.6 else I('stalunder:floor'))
                elif y == L1 - 1: put(x, y, z, WATER)
                else: put(x, y, z, AIR)
            else:
                if y == L1 - 1 or y == L1 - 2: put(x, y, z, f(0, 0, 0))
                else: put(x, y, z, AIR)
    # бортик канала и ограждение
    for dx in (-2, 2):
        put(CX + dx, L1 - 1, z, I('stalunder:concrete'))
        if z % 24 not in (11, 12, 13): put(CX + dx, L1, z, I('doomsday_decoration:guardrail', facing='east' if dx < 0 else 'west'))
    # трубы по обеим стенам: толстые и тонкие
    put(CX - CW, L1 + 4, z, I('stalunder:pipe', axis='z'))
    put(CX + CW, L1 + 4, z, I('stalunder:pipe', axis='z'))
    put(CX + CW, L1 + 3, z, I('stalunder:pipe', axis='z'))
    put(CX - CW, L1 + 1, z, I('stalunder:cable', facing='east'))
    if z % 12 == 6 and rnd.random() > 0.25: put(CX + CW, L1 + 2, z, I('stalunder:lamp', facing='west'))
    # мостики через канал
    if z % 24 == 12:
        for dx in (-1, 0, 1): put(CX + dx, L1 - 1, z, I('minecraft:iron_trapdoor', facing='north', half='top', open='false', powered='false', waterlogged='true'))
    # сток из стены
    if z % 18 == 9:
        put(CX - CW - 1, L1, z, IRONBARS); put(CX - CW - 1, L1 - 1, z, AIR)
debris(CX - 3, CZ0, CX + 3, CZ1, L1, 60)
# подключить служебный коридор
for y in range(L1, L1 + 4):
    for dz in (-1, 0, 1): put(CX - CW - 1, y, EZ + dz, AIR)

# ---------- Насосный зал с жёлтыми баками и галереей (восток коллектора) ----------
PX0, PZ0, PX1, PZ1 = 88, 52, 112, 72; PH = 11
room(PX0, PZ0, PX1, PZ1, L1, PH, band=t)
for y in range(L1, L1 + 4):
    for z in range(60, 63): put(CX + CW + 1, y, z, AIR)
tube(CX + CW + 1, 61, PX0 - 1, 61, L1, lamps=0)
def tank(cx, cz, r=3, h=7):
    for y in range(L1, L1 + h):
        for x in range(cx - r, cx + r + 1):
            for z in range(cz - r, cz + r + 1):
                d = math.hypot(x - cx, z - cz)
                if d <= r + 0.3: put(x, y, z, BLACK if y in (L1 + 1, L1 + h - 2) and d > r - 0.8 else YELLOW)
    for x in range(cx - 1, cx + 2):
        for z in range(cz - 1, cz + 2): put(x, L1 + h, z, I('yellow_terracotta'))
tank(93, 57); tank(93, 67)
# труба поверх баков (по ней можно пройти к тайнику)
for z in range(52, 73): put(93, L1 + 8, z, I('stalunder:pipe', axis='z'))
# галерея по восточной и северной стене на высоте 5
GY = L1 + 5
for z in range(PZ0, PZ1 + 1):
    for x in (PX1 - 1, PX1):
        put(x, GY - 1, z, I('iron_trapdoor', facing='west', half='top', open='false', powered='false', waterlogged='false'))
    put(PX1 - 2, GY, z, IRONBARS)
for x in range(97, PX1 + 1):
    for z in (PZ0, PZ0 + 1):
        put(x, GY - 1, z, I('iron_trapdoor', facing='south', half='top', open='false', powered='false', waterlogged='false'))
    put(x, GY, PZ0 + 2, IRONBARS)
for z in range(PZ0 + 3, PZ1 + 1): put(PX1 - 2, GY, z, IRONBARS)
# лестница вдоль южной стены на галерею
for i in range(5):
    put(PX1 - 7 + i, L1 + i, PZ1, I('iron_block') if False else I('stalunder:concrete_stairs', facing='east', half='bottom', shape='straight', waterlogged='false'))
    for k in range(i): put(PX1 - 7 + i, L1 + k, PZ1, I('stalunder:concrete'))
# от галереи — мостик к трубе
for x in range(94, 97): put(x, GY - 1, PZ0, I('iron_trapdoor', facing='south', half='top', open='false', powered='false', waterlogged='false'))
# тайник на втором баке: ящик и мешок
chest(93, L1 + 8, 66, 'north', 'minecraft:chests/simple_dungeon') if False else None
put(92, L1 + 8, 67, I('tarkovdayz:woodcrate', facing='east'))
chest(94, L1 + 8, 67, 'west', 'minecraft:chests/simple_dungeon')
# оборудование зала
for x, z, b in ((100, 70, 'doomsday_decoration:generator'), (104, 70, 'doomsday_decoration:gastank'), (108, 66, 'doomsday_decoration:oiltank'),
                (110, 58, 'doomsday_decoration:electricbox'), (100, 55, 'zcraft_decorations:controlltable_2')):
    put(x, L1, z, I(b, facing='north'))
for x in range(PX0 + 3, PX1, 6):
    lamp(x, L1 + PH, 62, rnd.random() > 0.2)
for x in range(PX0 + 2, PX1 - 2, 4):
    for y in range(L1 + 1, L1 + PH): put(x, y, PZ0 - 1 + 0, get(x, y, PZ0 - 1))
debris(PX0, PZ0, PX1 - 3, PZ1, L1, 18)

# ---------- Лестничная клетка (юг): уровень 2 ↔ уровень 1 ↔ выход Б; двухмаршевая, с площадками ----------
HX, HZ = 76, 146
ZN = HZ - 1                                   # северные площадки z ZN..ZN+2, марши ZN+3..ZN+11, южные площадки до ZN+14
WX0, WX1, WZ0, WZ1 = HX - 4, HX + 4, ZN - 1, ZN + 15
for y in range(L2 - 1, SURF + 5):
    for x in range(WX0, WX1 + 1):
        for z in range(WZ0, WZ1 + 1):
            edge = x in (WX0, WX1) or z in (WZ0, WZ1) or y in (L2 - 1, SURF + 4)
            put(x, y, z, (I('stalunder:concrete_damp') if y < L2 + 2 else w(0, 0, 0)) if edge else AIR)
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
WL, EL = range(HX - 3, HX), range(HX + 1, HX + 4)
stairs_run(WL, ZN + 3, 1, L2, 7, 'south'); landing(ZN + 10, ZN + 14, L2 + 7)
stairs_run(EL, ZN + 9, -1, L2 + 7, 7, 'north'); landing(ZN, ZN + 2, L1)
stairs_run(WL, ZN + 3, 1, L1, 8, 'south'); landing(ZN + 11, ZN + 14, L1 + 8)
stairs_run(EL, ZN + 10, -1, L1 + 8, 8, 'north'); landing(ZN, ZN + 2, L1 + 16)
for x in range(HX - 3, HX + 4):                                # пол внизу
    for z in range(ZN, ZN + 15): put(x, L2 - 1, z, I('stalunder:floor'))
for s_, zz in ((L2, ZN), (L1, ZN), (L1 + 16, ZN), (L2 + 7, ZN + 14), (L1 + 8, ZN + 14)):
    put(HX - 3 if zz == ZN else HX + 3, s_ + 2, zz, I('stalunder:lamp', facing='east' if zz == ZN else 'west'))
# двери: с уровня 1 (север, из тоннеля), с уровня 2 (запад), выход наверх (север, восточная половина)
for x in (HX - 1, HX, HX + 1):
    for y in range(L1, L1 + 3): put(x, y, WZ0, AIR)
for z in (ZN, ZN + 1, ZN + 2):
    for y in range(L2, L2 + 3): put(WX0, y, z, AIR)
put(HX + 2, SURF, WZ0, I('stalunder:concrete_stairs', facing='north', half='bottom', shape='straight', waterlogged='false'))
for y in (SURF + 1, SURF + 2): put(HX + 2, y, WZ0, AIR)
for y in range(L1, L1 + 3): put(HX - 1, y, WZ0 - 0, AIR)
# будка над выходом — старая, частично разрушенная
for x in range(WX0, WX1 + 1):
    for z in range(WZ0, WZ1 + 1):
        if (x in (WX0, WX1) or z in (WZ0, WZ1)) and rnd.random() < 0.12:
            for y in range(SURF + 2 + rnd.randint(0, 1), SURF + 5): put(x, y, z, AIR)
tube(CX, CZ1, CX, WZ0 - 1, L1, lamps=2)

# ---------- Уровень 2: затопленный кирпичный тоннель «с контролёром» и схрон ----------
# от шахты на запад
tube(WX0 - 1, HZ, 20, HZ, L2, lamps=3, dark=0.7, wet=1.0, channel=-1, rubble=1)
for x in range(26, 60):
    if rnd.random() < 0.55: put(x, L2 - 1, HZ + rnd.choice((-1, 0, 1)), WATER)
# кислотные аномалии в затопленной части
for x in (34, 41, 47):
    anom(x, L2, HZ + rnd.choice((-1, 1)), 'kissel')
# кости и мусор
for _ in range(10):
    x = rnd.randint(22, 58)
    put(x, L2, HZ + rnd.choice((-1, 1)), rnd.choice((I('bone_block', axis='x'), I('zcraft_decorations:trash_bag_2', facing='east'))))
# схрон: за вентиляционным лазом из конца тоннеля
SX0, SZ0, SX1, SZ1 = 8, HZ - 15, 16, HZ - 9
room(SX0, SZ0, SX1, SZ1, L2, 4, wall=w, band=t)
for z in range(SZ1 + 1, HZ - 3):
    put(18, L2, z, AIR); put(18, L2 + 1, z, I('doomsday_decoration:ventilationduct', axis='z'))
for z in range(SZ1 + 1, HZ - 3): put(18, L2 - 1, z, I('iron_block'))
put(18, L2, HZ - 4, AIR); put(18, L2, HZ - 3, AIR); put(18, L2, SZ1 + 1, I('iron_trapdoor', facing='north', half='bottom', open='true', powered='false', waterlogged='false'))
for x in range(17, 19):
    for y in (L2,): put(x, y, SZ1 + 1, AIR)
put(SX1 + 1, L2, SZ1, AIR); put(SX1 + 1, L2 + 1, SZ1, AIR)
for x in range(SX1 + 1, 19): put(x, L2, SZ1 + 1, AIR); put(x, L2 + 1, SZ1 + 1, w(0, 0, 0))
put(SX0, L2, SZ0, I('zcraft_decorations:bunk_bed', facing='east'))
put(SX0 + 3, L2, SZ0, I('zcraft_decorations:folding_table', facing='south'))
put(SX0 + 3, L2 + 1, SZ0, I('stalkercubedr:radioblock', facing='south'))
put(SX0 + 5, L2, SZ0, I('doomsday_decoration:lockers', facing='south'))
put(SX1, L2, SZ1, I('zcraft_decorations:weaponboxbig_1', facing='west'))
put(SX1, L2, SZ0 + 2, I('stalkercubedr:matress', facing='west'))
put(SX0, L2 + 2, SZ0 + 3, I('stalkercubedr:mapblock', facing='east'))
chest(SX1, L2, SZ0, 'west', 'minecraft:chests/simple_dungeon')
lamp(SX0 + 4, L2 + 4, SZ0 + 3, True)

# ---------- Лагерь бандитов на развилке коллектора ----------
BZ = 110
room(CX + CW + 2, BZ - 6, CX + CW + 14, BZ + 6, L1, 5, band=t)
for y in range(L1, L1 + 4):
    for z in range(BZ - 1, BZ + 2): put(CX + CW + 1, y, z, AIR)
put(CX + 11, L1, BZ, I('campfire', facing='north', lit='true', signal_fire='false', waterlogged='false')); be(CX + 11, L1, BZ, {'id': 'minecraft:campfire'})
for (dx, dz) in ((-3, -3), (3, -4), (-4, 3), (3, 4)):
    put(CX + 11 + dx, L1, BZ + dz, I('stalkercubedr:matress', facing='north'))
for (dx, dz) in ((7, -5), (7, 5), (-2, 5)):
    put(CX + 11 + dx, L1, BZ + dz, I('tarkovdayz:barrel', facing='west'))
put(CX + 17, L1, BZ, I('tarkovdayz:woodcrate', facing='west')); chest(CX + 17, L1, BZ + 1, 'west')
put(CX + 18, L1 + 2, BZ - 2, I('stalkercubedr:anarchy', facing='west'))
put(CX + 18, L1 + 2, BZ + 3, I('stalkercubedr:anarchdecal', facing='west'))
light(CX + 11, L1 + 2, BZ, 13)
debris(CX + 7, BZ - 5, CX + 18, BZ + 5, L1, 12)

# ---------- Электрическая аномалия в северном тупике коллектора ----------
for z in (18, 22): anom(CX + rnd.choice((-3, 3)), L1, z, 'electra')


# ---------- Западная ветка: кирпичный тоннель к трансформаторной ----------
WZ = 92
for y in range(L1, L1 + 4):
    for z in range(WZ - 1, WZ + 2): put(CX - CW - 1, y, z, AIR)
tube(CX - CW - 1, WZ, 36, WZ, L1, dark=0.5)
TX0, TZ0, TX1, TZ1 = 22, WZ - 7, 35, WZ + 7
room(TX0, TZ0, TX1, TZ1, L1, 6, band=t)
for i, x in enumerate(range(TX0 + 2, TX1 - 1, 4)):
    put(x, L1, TZ0, I('doomsday_decoration:generator', facing='south'))
    put(x, L1, TZ1, I('doomsday_decoration:electricbox', facing='north'))
    put(x, L1 + 2, TZ0, I('stalkercubedr:voltagesign', facing='south'))
for z in range(TZ0 + 1, TZ1):
    put(TX0, L1 + 4, z, I('stalunder:pipe', axis='z'))
anom(28, L1, WZ - 2, 'electra'); anom(30, L1, WZ + 3, 'electra')
lamp(26, L1 + 6, WZ, False); lamp(32, L1 + 6, WZ, True)
debris(TX0, TZ0, TX1, TZ1, L1, 10)

# ---------- Пультовая над коллектором (окна на галерею) ----------
KZ0, KZ1 = 56, 66
room(CX - CW - 8, KZ0, CX - CW - 2, KZ1, L1 + 3, 4, band=t)
for z in range(KZ0 + 1, KZ1): put(CX - CW - 1, L1 + 4, z, IRONBARS)
for z in (KZ0 + 2, KZ0 + 5, KZ0 + 8): put(CX - CW - 6, L1 + 3, z, I('zcraft_decorations:controlltable_1', facing='east'))
put(CX - CW - 8, L1 + 3, KZ1, I('doomsday_decoration:lockers', facing='east'))
put(CX - CW - 8, L1 + 5, KZ0 + 4, I('stalkercubedr:oldposter', facing='east'))
chest(CX - CW - 8, L1 + 3, KZ0, 'east')
lamp(CX - CW - 5, L1 + 7, (KZ0 + KZ1) // 2, True)
# лестница в пультовую из коллектора
for i in range(3):
    put(CX - CW - 1, L1 + i, KZ1 + 1 + i, AIR)
    for y in range(L1 + i + 1, L1 + i + 4): put(CX - CW - 1, y, KZ1 + 1 + i, AIR)
    put(CX - CW - 1, L1 + i, KZ1 + 1 + i, I('stalunder:concrete_stairs', facing='north', half='bottom', shape='straight', waterlogged='false'))
for y in range(L1 + 3, L1 + 6): put(CX - CW - 1, y, KZ1 + 4, AIR)
put(CX - CW - 2, L1 + 3, KZ1 + 4, AIR); put(CX - CW - 2, L1 + 4, KZ1 + 4, AIR)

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

COMPLEX_X = 150; KC0, KC1 = 22, 140
corridor(PX1 + 1, 61, COMPLEX_X, 61, L1)                          # из насосного зала на восток
corridor(COMPLEX_X, KC0, COMPLEX_X, KC1, L1)                      # главный коридор комплекса
doorway(PX1 + 1, 61, L1, False, 'door')
KINDS = ['storage', 'lockers', 'office', 'generator', 'barracks', 'medbay', 'pumps', 'collapsed', 'storage', 'office']
for side in ('w', 'e'):
    z = KC0 + 1
    while z < KC1 - 6:
        ln = rnd.randint(7, 15); dp = rnd.randint(8, 18) if side == 'e' else rnd.randint(8, 16)
        z1 = min(z + ln - 1, KC1 - 2)
        if side == 'w':
            rx1 = COMPLEX_X - 3; rx0 = rx1 - dp + 1
            if 56 <= z1 and z <= 66: z = 68; continue                 # не задеть коридор из насосной
        else:
            rx0 = COMPLEX_X + 3; rx1 = min(rx0 + dp - 1, S - 4)
        kind = rnd.choice(KINDS); hgt = 4 if kind not in ('pumps', 'generator') else 6
        room(rx0, z, rx1, z1, L1, hgt, band=t)
        dz_ = (z + z1) // 2
        dxw = COMPLEX_X - 2 if side == 'w' else COMPLEX_X + 2
        doorway(dxw, dz_, L1, False, rnd.choice(('door', 'open', 'open')))
        dress(rx0, z, rx1, z1, L1, hgt, cols=(kind in ('storage', 'barracks')))
        furnish(kind, rx0, z, rx1, z1, L1, 'e' if side == 'w' else 'w', (rx1 if side == 'w' else rx0, dz_))
        lamp((rx0 + rx1) // 2, L1 + hgt, (z + z1) // 2, rnd.random() > 0.2)
        z = z1 + 2

# ---------- оживление комнат ----------
dress(40, EZ + 6, 47, EZ + 11, L1, 4, cols=False)
furnish('storage', 40, EZ + 6, 47, EZ + 11, L1, 'n', (44, EZ + 6))
dress(97, PZ0 + 3, PX1 - 3, PZ1 - 1, L1, PH, cols=False, wet=0.8)
dress(CX + CW + 2, BZ - 6, CX + CW + 14, BZ + 6, L1, 5)
dress(TX0, TZ0, TX1, TZ1, L1, 6)
dress(CX - CW - 8, KZ0, CX - CW - 2, KZ1, L1 + 3, 4, cols=False, wet=0.2)
dress(SX0, SZ0, SX1, SZ1, L2, 4, cols=False, wet=0.3)

# ---------- свет (невидимые блоки света в воздухе) ----------
for x, y, z, lv in LIGHTS:
    if get(x, y, z) == AIR: put(x, y, z, I('light', level=str(lv), waterlogged='false'))

# ================== ЗАПИСЬ ==================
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
            k = (cx >> 5, cz >> 5)
            if k not in regs: regs[k] = Region(os.path.join(rd, 'r.%d.%d.mca' % k))
            regs[k].put(cx, cz, chunk_nbt(cx, cz, secs, BES.get((cx, cz))))
    for r in regs.values(): r.save()

def level(world, src):
    d = nbt2.loads(gzip.decompress(open(src, 'rb').read())); D = d['Data']
    D.pop('Player', None)
    D['LevelName'] = 'Подземка — тест'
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
