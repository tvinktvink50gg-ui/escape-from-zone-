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
WALL = [I('sbm:beton_1')] * 5 + [I('sbm:beton_2')] * 3 + [I('sbm:beton_3')] * 2 + [I('doomsday_decoration:cement')] * 2 + [I('stalinterior:concrete_stain')] * 2
FLOOR = [I('doomsday_decoration:cement_2')] * 6 + [I('sbm:beton_5')] * 2 + [I('minecraft:gravel')] + [I('minecraft:packed_mud')]
TILE = [I('stalinterior:tile_white')] * 5 + [I('stalinterior:tile_broken')] * 3 + [I('sbm:beton_1')]
BRICK = [I('minecraft:bricks')] * 5 + [I('minecraft:cracked_stone_bricks')] + [I('minecraft:mossy_stone_bricks')] + [I('minecraft:mud_bricks')] * 2
RIB = I('sbm:rebristybeton_1')
def w(x, y, z): return rnd.choice(WALL)
def f(x, y, z): return rnd.choice(FLOOR)
def t(x, y, z): return rnd.choice(TILE)
def br(x, y, z): return rnd.choice(BRICK)
WATER = I('water', level=0)
YELLOW, BLACK = I('yellow_concrete'), I('black_concrete')
IRONBARS = I('iron_bars')
CHAIN = I('chain', axis='x'), I('chain', axis='z'), I('chain', axis='y')
def light(x, y, z, lv=11): LIGHTS.append((x, y, z, lv))
def lamp(x, y, z, on=True):
    """лампа под потолком; y — потолочный блок, лампа висит на y-1"""
    put(x, y - 1, z, I('doomsday_decoration:fluorescentlamp_1', facing='north') if on else I('doomsday_decoration:fluorescentlamp_3', facing='north'))
    if on: light(x, y - 2, z, rnd.choice((10, 11, 12)))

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
            P(u, c - r, fy + hgt - 1, I('doomsday_decoration:waterpipe_1', facing='east' if hx else 'north'))
        if lamps and (u - a0) % lamps == lamps // 2:
            on = rnd.random() > dark
            xx, zz = (u, c) if hx else (c, u)
            lamp(xx, fy + hgt, zz, on)
    return


# ---------- круглый тоннель с рёбрами тюбингов (как в подземельях) ----------
PANEL = [I('doomsday_decoration:cement')] * 4 + [I('stalinterior:concrete_stain')] * 3 + [I('sbm:beton_1')] * 2 + [I('sbm:beton_3')]
def P_ST(face, half): return I('doomsday_decoration:cementstaircase', facing=face, half=half, shape='straight', waterlogged='false')
def P_SL(typ): return I('doomsday_decoration:cementsteps', type=typ, waterlogged='false')
def R_ST(face, half): return I('waxed_exposed_cut_copper_stairs', facing=face, half=half, shape='straight', waterlogged='false')
RIBB = I('waxed_exposed_cut_copper')
def R_SL(typ): return I('waxed_exposed_cut_copper_slab', type=typ, waterlogged='false')
def tube(x0, z0, x1, z1, fy, R=4, ribstep=4, channel=1, lamps=3, dark=0.35, cables=True, pipes=True, wet=0.5):
    """круглый тоннель: пол на fy-1, центр сечения fy+1; channel: +1/-1 — сторона сточного жёлоба, 0 — без"""
    hx = (x0 != x1); a0, a1 = sorted((x0, x1) if hx else (z0, z1)); c = z0 if hx else x0
    neg, pos = ('north', 'south') if hx else ('west', 'east')
    along = ('east' if hx else 'south')
    cy = fy + 1
    def XYZ(u, v, h): return (u, cy + h, c + v) if hx else (c + v, cy + h, u)
    for u in range(a0, a1 + 1):
        rib = (u - a0) % ribstep == 0
        for v in range(-R - 1, R + 2):
            for h in range(-3, R + 2):
                x, y, z = XYZ(u, v, h)
                d = math.hypot(v, h); av = abs(v); top = R - 1
                inner = av <= R - 1 and -1 <= h <= top and not (av == R - 1 and h == top)
                if inner:
                    face = neg if v < 0 else pos
                    if h == top and av <= 1: put(x, y, z, R_SL('top') if rib else P_SL('top'))        # свод — плиты
                    elif h == top and av == 2: put(x, y, z, R_ST(face, 'top') if rib else P_ST(face, 'top'))
                    elif h == top - 1 and av == R - 1: put(x, y, z, R_ST(face, 'top') if rib else P_ST(face, 'top'))
                    elif rib and av == R - 1 and h <= top - 2: put(x, y, z, R_ST(face, 'bottom') if h == -1 else RIBB)
                    else: put(x, y, z, AIR)
                elif h <= -2 and abs(v) <= R - 1:
                    if get(x, y, z) == AIR: continue
                    if h == -2: put(x, y, z, f(0, 0, 0) if rnd.random() > 0.15 else rnd.choice((I('mud'), I('coarse_dirt'), I('gravel'))))
                    else: put(x, y, z, rnd.choice(PANEL))
                elif av <= R and h <= R and not (av == R and h == R):
                    if get(x, y, z) == AIR: continue
                    put(x, y, z, RIBB if rib and rnd.random() < 0.7 else rnd.choice(PANEL))
        # сточный жёлоб вдоль одной стены
        if channel:
            v = channel * (R - 2); x, y, z = XYZ(u, v, -2)
            put(x, y, z, WATER); x2, y2, z2 = XYZ(u, v, -3); put(x2, y2, z2, I('mud'))
        # кабели (цепи) на кронштейнах и трубы-громоотводы по другой стене
        sv = -channel if channel else -1
        if cables:
            for hh in (1, 2):
                x, y, z = XYZ(u, sv * (R - 2), hh)
                if get(x, y, z) == AIR: put(x, y, z, I('chain', axis='x' if hx else 'z'))
        if pipes:
            x, y, z = XYZ(u, -sv * (R - 2), 2)
            if get(x, y, z) == AIR: put(x, y, z, I('lightning_rod', facing=along, powered='false', waterlogged='false'))
            x, y, z = XYZ(u, -sv * (R - 3), 3)
            if get(x, y, z) == AIR: put(x, y, z, I('lightning_rod', facing=along, powered='false', waterlogged='false'))
        # плесень/светящийся лишайник у пола, лужи, мусор
        if rnd.random() < wet * 0.35:
            vv = rnd.choice((-1, 1)) * (R - 2); x, y, z = XYZ(u, vv, -1)
            if get(x, y, z) == AIR:
                put(x, y, z, I('glow_lichen', down='true', up='false', north='false', south='false', east='false', west='false', waterlogged='false'))
        if rnd.random() < wet * 0.4:
            x, y, z = XYZ(u, rnd.randint(-1, 1), -1)
            if get(x, y, z) == AIR: put(x, y, z, I('moss_carpet'))
        if rnd.random() < 0.08:
            x, y, z = XYZ(u, rnd.randint(-2, 2), -1)
            if get(x, y, z) == AIR: put(x, y, z, rnd.choice((I('gravel'), I('cobblestone_slab', type='bottom', waterlogged='false'), I('zcraft_decorations:trash_bag_1', facing='north'))))
        # лампа под сводом на каждом n-м ребре
        if lamps and rib and ((u - a0) // ribstep) % lamps == 1:
            x, y, z = XYZ(u, 0, R - 2)
            if rnd.random() > dark:
                put(x, y, z, I('lantern', hanging='true', waterlogged='false')); light(x, y - 1, z, 10)
            else: put(x, y, z, I('chain', axis='y'))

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
                    if get(x0 + i, y, z) == AIR: put(x0 + i, y, z, I('waxed_exposed_cut_copper_wall' if False else 'iron_bars'))
        else:
            for x in range(x0, x1 + 1):
                if get(x, top, z0 + i) == AIR: put(x, top, z0 + i, R_SL('top'))
    # трубы под потолком вдоль длинной стороны, кабели по стене
    for k in range(n + 1):
        if along_x:
            for (zz, yy) in ((z0, top - 1), (z0 + 1, top - 1)):
                if get(x0 + k, yy, zz) == AIR: put(x0 + k, yy, zz, I('lightning_rod', facing='east', powered='false', waterlogged='false'))
            if get(x0 + k, fy + 2, z1) == AIR: put(x0 + k, fy + 2, z1, I('chain', axis='x'))
        else:
            for (xx, yy) in ((x0, top - 1), (x0 + 1, top - 1)):
                if get(xx, yy, z0 + k) == AIR: put(xx, yy, z0 + k, I('lightning_rod', facing='south', powered='false', waterlogged='false'))
            if get(x1, fy + 2, z0 + k) == AIR: put(x1, fy + 2, z0 + k, I('chain', axis='z'))
    # колонны посередине в широких залах
    if cols and min(x1 - x0, z1 - z0) >= 10:
        for i in range(4, n - 2, 8):
            cx, cz = ((x0 + i, (z0 + z1) // 2) if along_x else ((x0 + x1) // 2, z0 + i))
            if get(cx, fy, cz) == AIR:
                for y in range(fy, top + 1): put(cx, y, cz, RIBB if y in (fy, top) else rnd.choice(PANEL))
    # лужи, плесень, лишайник
    for _ in range(int((x1 - x0) * (z1 - z0) * 0.04 * wet) + 1):
        x, z = rnd.randint(x0, x1), rnd.randint(z0, z1)
        if get(x, fy, z) == AIR and get(x, fy - 1, z) != AIR: put(x, fy - 1, z, WATER)
    for _ in range(int((x1 - x0 + z1 - z0) * wet)):
        x, z = rnd.choice((x0, x1)), rnd.randint(z0, z1)
        if rnd.random() < 0.5: x, z = rnd.randint(x0, x1), rnd.choice((z0, z1))
        if get(x, fy, z) == AIR: put(x, fy, z, I('moss_carpet') if rnd.random() < 0.6 else I('glow_lichen', down='true', up='false', north='false', south='false', east='false', west='false', waterlogged='false'))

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
    opts = [I('zcraft_decorations:trash_bag_1', facing='north'), I('zcraft_decorations:cardbox_2', facing='east'),
            I('minecraft:cobblestone_slab', type='bottom', waterlogged='false'), I('minecraft:gravel'),
            I('zcraft_decorations:fallen_door_3', facing='south'), I('tarkovdayz:cardboardbox', facing='west'),
            I('minecraft:cobweb'), I('stalkercubedr:bolts', facing='north'), I('zcraft_decorations:broken_chair_2', facing='east')]
    for _ in range(n):
        x, z = rnd.randint(x0, x1), rnd.randint(z0, z1)
        if get(x, fy, z) == AIR and get(x, fy - 1, z) != AIR:
            b = rnd.choice(opts)
            if b == I('minecraft:cobweb'): put(x, fy + 2 + rnd.randrange(2), z, b) if get(x, fy + 3, z) == AIR else None
            else: put(x, fy, z, b)

# ================== ПЛАН ==================
# Вход А: будка с люком (северо-запад), шахта с лестницей на уровень 1
EX, EZ = 24, 30
room(EX - 2, EZ - 2, EX + 2, EZ + 2, SURF + 1, 4, wall=lambda *a: rnd.choice(WALL), floor=f)
fill(EX - 3, SURF + 5, EZ - 3, EX + 3, SURF + 5, EZ + 3, I('sbm:beton_2'))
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
                if y == L1 - 2: put(x, y, z, I('minecraft:mud') if rnd.random() < 0.6 else I('mossy_cobblestone'))
                elif y == L1 - 1: put(x, y, z, WATER)
                else: put(x, y, z, AIR)
            else:
                if y == L1 - 1 or y == L1 - 2: put(x, y, z, f(0, 0, 0))
                else: put(x, y, z, AIR)
    # бортик канала и ограждение
    for dx in (-2, 2):
        put(CX + dx, L1 - 1, z, I('smooth_stone'))
        if z % 24 not in (11, 12, 13): put(CX + dx, L1, z, I('doomsday_decoration:guardrail', facing='east' if dx < 0 else 'west'))
    # трубы по обеим стенам: толстые и тонкие
    put(CX - CW, L1 + 3, z, I('doomsday_decoration:waterpipe_2', facing='north'))
    put(CX + CW, L1 + 3, z, I('doomsday_decoration:waterpipe_2', facing='south'))
    put(CX + CW, L1 + 2, z, I('doomsday_decoration:waterpipe_1', facing='south'))
    if z % 10 == 5: lamp(CX + (-3 if (z // 10) % 2 else 3), L1 + 5, z, rnd.random() > 0.3)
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
for z in range(52, 73): put(93, L1 + 8, z, I('doomsday_decoration:steelpipe', facing='north'))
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
    put(PX1 - 7 + i, L1 + i, PZ1, I('iron_block') if False else I('minecraft:stone_brick_stairs', facing='east', half='bottom', shape='straight', waterlogged='false'))
    for k in range(i): put(PX1 - 7 + i, L1 + k, PZ1, I('stone_bricks'))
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

# ---------- Шестигранная шахта с винтовой лестницей (юг): уровень 2 ↔ уровень 1 ↔ выход Б ----------
HX, HZ, HR = 76, 186 - 40, 6
for y in range(L2 - 1, SURF + 6):
    for x in range(HX - HR - 1, HX + HR + 2):
        for z in range(HZ - HR - 1, HZ + HR + 2):
            dx, dz = abs(x - HX), abs(z - HZ)
            hexd = max(dx * 0.866 + dz * 0.5, dz)            # шестиугольник
            if hexd <= HR - 0.5 and y >= L2: put(x, y, z, AIR if y <= SURF + 4 else get(x, y, z))
            elif hexd <= HR + 0.7 and (y <= SURF): put(x, y, z, RIB if y % 5 == 0 else w(0, 0, 0))
    if y == L2 - 1:
        for x in range(HX - HR, HX + HR + 1):
            for z in range(HZ - HR, HZ + HR + 1): put(x, y, z, f(0, 0, 0)) if max(abs(x-HX)*0.866+abs(z-HZ)*0.5, abs(z-HZ)) <= HR else None
# винтовая лестница вокруг центрального столба
for y in range(L2, SURF + 1): put(HX, y, HZ, RIB)
ang = 0.0
for y in range(L2, SURF + 1):
    for k in range(4):                                 # 4 ступени-плиты на виток-четверть
        a = ang + k * 0.35
        for rr in (1.6, 2.6, 3.6):
            x, z = HX + round(math.cos(a) * rr), HZ + round(math.sin(a) * rr)
            put(x, y, z, I('minecraft:smooth_stone_slab', type='bottom', waterlogged='false') if k < 2 else I('smooth_stone'))
        x, z = HX + round(math.cos(a) * 4.4), HZ + round(math.sin(a) * 4.4)
        if get(x, y + 1, z) == AIR: put(x, y + 1, z, IRONBARS)
    ang += 1.4
    if y % 6 == 0: light(HX + 2, y + 2, HZ - 3, 9)
# выход Б: руины будки над шахтой
for x in range(HX - HR - 1, HX + HR + 2):
    for z in range(HZ - HR - 1, HZ + HR + 2):
        hexd = max(abs(x - HX) * 0.866 + abs(z - HZ) * 0.5, abs(z - HZ))
        if HR - 0.5 < hexd <= HR + 0.7 and rnd.random() < 0.8:
            for y in range(SURF + 1, SURF + 1 + rnd.randint(1, 4)): put(x, y, z, w(0, 0, 0))
# переход коллектор → шахта на уровне 1
tube(CX, CZ1, CX, HZ - HR, L1, lamps=2)

# ---------- Уровень 2: затопленный кирпичный тоннель «с контролёром» и схрон ----------
# от шахты на запад
tube(HX - HR, HZ, 20, HZ, L2, lamps=3, dark=0.7, wet=1.0, channel=-1)
for x in range(26, 60):
    if rnd.random() < 0.55: put(x, L2 - 1, HZ + rnd.choice((-1, 0, 1)), WATER)
# кислотные аномалии в затопленной части
for x in (34, 41, 47):
    anom(x, L2, HZ + rnd.choice((-1, 1)), 'kissel')
# кости и мусор
for _ in range(10):
    x = rnd.randint(22, 58)
    put(x, L2, HZ + rnd.choice((-1, 1)), rnd.choice((I('bone_block', axis='x'), I('stalkercubedr:bolts', facing='north'), I('zcraft_decorations:trash_bag_2', facing='east'))))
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
    put(TX0, L1 + 4, z, I('doomsday_decoration:steelpipe', facing='north'))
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
    put(CX - CW - 1, L1 + i, KZ1 + 1 + i, I('minecraft:stone_brick_stairs', facing='north', half='bottom', shape='straight', waterlogged='false'))
for y in range(L1 + 3, L1 + 6): put(CX - CW - 1, y, KZ1 + 4, AIR)
put(CX - CW - 2, L1 + 3, KZ1 + 4, AIR); put(CX - CW - 2, L1 + 4, KZ1 + 4, AIR)

# ---------- оживление комнат ----------
dress(40, EZ + 6, 47, EZ + 11, L1, 4, cols=False)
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
