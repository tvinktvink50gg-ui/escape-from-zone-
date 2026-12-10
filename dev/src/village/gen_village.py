"""Генератор заброшенной деревни Зоны → шаблоны построек для «Планшета строителя» (stalbuilder).
python3 gen_village.py <папка-мода>   — пишет data/stalvillage/structures/*.nbt и data/stalbuilder/stalbuilder_catalog.json
Всё строится по смыслу: дом лицом к улице с крыльцом, печь с трубой, сени, двор с сараем и туалетом в глубине, огород за домом,
колодец у дороги, столбы вдоль улицы. Часть домов — разрушенные варианты."""
import os, sys, gzip, json, random, math
sys.path.insert(0, os.path.expanduser('~/w/map18'))
import nbt2
from nbt2 import L, Byte

class G:
    """воксельная сетка постройки"""
    def __init__(s): s.b = {}; s.be = {}
    def set(s, x, y, z, name, **p):
        if ':' not in name: name = 'minecraft:' + name
        s.b[(x, y, z)] = (name, tuple(sorted((k, str(v).lower()) for k, v in p.items())))
    def get(s, x, y, z): return s.b.get((x, y, z), (None,))[0]
    def air(s, x, y, z):
        if (x, y, z) not in s.b: s.set(x, y, z, 'air')
    def fill(s, x0, y0, z0, x1, y1, z1, name, **p):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1): s.set(x, y, z, name, **p)
    def bbox(s):
        xs = [k[0] for k in s.b]; zs = [k[2] for k in s.b]
        return min(xs), min(zs), max(xs), max(zs)
    def paste(s, o, dx, dy, dz, rot=0):
        """вставить сетку o, повернув на rot×90° по часовой; левый-верхний угол её габарита ложится в (dx, dz)"""
        mnx, mnz, mxx, mxz = o.bbox(); W, D = mxx - mnx + 1, mxz - mnz + 1
        for (x, y, z), (n, p) in o.b.items():
            X, Z = _rot(x - mnx, z - mnz, rot, W, D); s.b[(X + dx, y + dy, Z + dz)] = (n, _rotp(p, rot))
        for (x, y, z), d in o.be.items():
            X, Z = _rot(x - mnx, z - mnz, rot, W, D); s.be[(X + dx, y + dy, Z + dz)] = d
        return (W, D) if rot % 2 == 0 else (D, W)
    def save(s, path):
        xs = [k[0] for k in s.b]; ys = [k[1] for k in s.b]; zs = [k[2] for k in s.b]
        mx, my, mz = min(xs), min(ys), min(zs)
        pal, idx, blocks = [], {}, []
        for (x, y, z), st in sorted(s.b.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0])):
            if st not in idx:
                idx[st] = len(pal); e = {'Name': st[0]}
                if st[1]: e['Properties'] = {k: v for k, v in st[1]}
                pal.append(e)
            bl = {'pos': L(3, [x - mx, y - my, z - mz]), 'state': idx[st]}
            if (x, y, z) in s.be: bl['nbt'] = s.be[(x, y, z)]
            blocks.append(bl)
        d = {'DataVersion': 3465, 'size': L(3, [max(xs) - mx + 1, max(ys) - my + 1, max(zs) - mz + 1]),
             'palette': L(10, pal), 'blocks': L(10, blocks), 'entities': L(10, [])}
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'wb').write(gzip.compress(nbt2.dumps(d)))
        return [max(xs) - mx + 1, max(ys) - my + 1, max(zs) - mz + 1]

DIRS = ['north', 'east', 'south', 'west']
def _rot(x, z, r, W, D):
    for _ in range(r): x, z, W, D = D - 1 - z, x, D, W
    return x, z
def _rotp(p, r):
    if not r or not p: return p
    out = []
    for k, v in p:
        if k in ('facing',) and v in DIRS: v = DIRS[(DIRS.index(v) + r) % 4]
        elif k == 'axis' and v in ('x', 'z') and r % 2: v = 'z' if v == 'x' else 'x'
        elif k in ('north', 'east', 'south', 'west'):
            k = DIRS[(DIRS.index(k) + r) % 4]
        elif k == 'hinge' and False: pass
        out.append((k, v))
    return tuple(sorted(out))

# ------------------------------------------------------------------ ИЗБА
STYLES = {
    'log':  dict(log='spruce_log', plank='spruce_planks', roof='dark_oak', trim='birch'),
    'dark': dict(log='dark_oak_log', plank='dark_oak_planks', roof='spruce', trim='birch'),
    'hata': dict(log='stripped_spruce_log', plank='spruce_planks', roof='dark_oak', trim='spruce', wall='calcite'),
}
def izba(seed, w=9, d=11, style='log', ruin=0.0):
    """изба: фасад (z=0) с крыльцом смотрит на улицу (север), конёк вдоль z, печь с трубой, сени и горница"""
    r = random.Random(seed); S = STYLES[style]; g = G()
    F = 1                                    # y пола (блок пола), земля — y=0
    H = 4                                    # стены: F+1..F+4
    # фундамент и пол
    g.fill(0, 0, 0, w - 1, 0, d - 1, 'cobblestone')
    g.fill(1, F, 1, w - 2, F, d - 2, S['plank'])
    for x in range(w):
        for z in (0, d - 1): g.set(x, F, z, 'cobblestone')
    for z in range(d):
        for x in (0, w - 1): g.set(x, F, z, 'cobblestone')
    # стены: венцы брёвен, на углах торцы выступают через ряд
    for k, y in enumerate(range(F + 1, F + H + 1)):
        for x in range(w):
            for z in (0, d - 1):
                g.set(x, y, z, S.get('wall') or S['log'], **({} if S.get('wall') else {'axis': 'x'}))
        for z in range(1, d - 1):
            for x in (0, w - 1):
                g.set(x, y, z, S.get('wall') or S['log'], **({} if S.get('wall') else {'axis': 'z'}))
        for cx in (0, w - 1):
            for cz in (0, d - 1):
                g.set(cx, y, cz, S['log'], axis='x' if k % 2 else 'z')
                if not S.get('wall'):
                    if k % 2: g.set(cx + (-1 if cx == 0 else 1), y, cz, S['log'], axis='x')
                    else: g.set(cx, y, cz + (-1 if cz == 0 else 1), S['log'], axis='z')
        if S.get('wall'):                                         # хата: белёные стены в деревянном каркасе
            for x in (0, w - 1):
                for z in range(0, d, 3): g.set(x, y, z, S['log'], axis='y')
            for z in (0, d - 1):
                for x in range(0, w, 4): g.set(x, y, z, S['log'], axis='y')
    # потолок
    g.fill(1, F + H, 1, w - 2, F + H, d - 2, S['plank'])
    # окна со ставнями: два на боковых стенах, одно на фасаде
    def window(x, z, face, wide=1):
        for y in (F + 2, F + 3):
            for i in range(wide):
                xx, zz = (x + i, z) if face in ('north', 'south') else (x, z + i)
                broken = r.random() < 0.25 + ruin * 0.6
                g.set(xx, y, zz, 'air' if broken and r.random() < 0.5 else ('gray_stained_glass_pane' if broken else 'glass_pane'),
                      **({} if broken and r.random() < 0.5 else {}))
        # наличник снизу и ставни по бокам
        out = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}[face]
        for i in range(wide):
            xx, zz = (x + i, z) if face in ('north', 'south') else (x, z + i)
            g.set(xx + out[0], F + 1, zz + out[1], S['trim'] + '_slab', type='top')
        side = [(x - 1, z), (x + wide, z)] if face in ('north', 'south') else [(x, z - 1), (x, z + wide)]
        for (sx, sz) in side:
            if r.random() < 0.8 - ruin * 0.5:
                for y in (F + 2, F + 3):
                    g.set(sx + out[0], y, sz + out[1], S['trim'] + '_trapdoor', facing=face, half='bottom', open='true')
    window(w // 2 - 1, 0, 'north', 2) if w >= 9 else window(w // 2, 0, 'north')
    for z0 in (2, d - 4):
        window(0, z0, 'west', 2); window(w - 1, z0, 'east', 2)
    # дверь сбоку фасада (в сени), крыльцо с навесом
    dx = 1 if w <= 7 else 2
    if ruin < 0.6:
        g.set(dx, F + 1, 0, S['plank'].replace('_planks', '_door'), facing='south', half='lower', hinge='left', open='false')
        g.set(dx, F + 2, 0, S['plank'].replace('_planks', '_door'), facing='south', half='upper', hinge='left', open='false')
    else:
        g.set(dx, F + 1, 0, 'air'); g.set(dx, F + 2, 0, 'air')
    g.fill(dx - 1, F, -2, dx + 1, F, -1, S['plank'])
    for x in (dx - 1, dx, dx + 1): g.set(x, F, -3, S['plank'].replace('_planks', '_stairs'), facing='south', half='bottom')
    for x in (dx - 1, dx + 1):
        for y in (F + 1, F + 2, F + 3): g.set(x, y, -2, S['plank'].replace('_planks', '_fence'))
    for x in range(dx - 1, dx + 2):
        for z in (-2, -1): g.set(x, F + 4, z, S['roof'] + '_slab', type='bottom')
    # двускатная крыша, конёк вдоль z, свес 1
    y = F + H + 1; i = 0
    while True:
        xl, xr = i - 1, w - i
        if xl > xr: break
        for z in range(-1, d + 1):
            if xl == xr: g.set(xl, y, z, S['roof'] + '_slab', type='bottom')
            elif xr - xl == 1:
                g.set(xl, y, z, S['roof'] + '_stairs', facing='east', half='bottom')
                g.set(xr, y, z, S['roof'] + '_stairs', facing='west', half='bottom')
            else:
                g.set(xl, y, z, S['roof'] + '_stairs', facing='east', half='bottom')
                g.set(xr, y, z, S['roof'] + '_stairs', facing='west', half='bottom')
        # фронтоны — доски, в переднем слуховое окно
        for z in (0, d - 1):
            for x in range(xl + 1, xr):
                g.set(x, y, z, S['plank'])
        if xr - xl > 2 and i == 1: g.set(w // 2, y, 0, 'glass_pane')
        y += 1; i += 1
    roof_top = y
    # сени (z 1..3) и горница; перегородка с проёмом
    pz = 4
    for x in range(1, w - 1):
        for yy in range(F + 1, F + H): g.set(x, yy, pz, S['plank'])
    g.set(w // 2, F + 1, pz, 'air'); g.set(w // 2, F + 2, pz, 'air')
    # печь: белёная, в углу горницы у перегородки, топкой в комнату; труба сквозь крышу
    px, pzz = w // 2 - 1, pz + 1                 # печь посередине — труба выходит у конька
    for xx in (px, px + 1):
        for zz in (pzz, pzz + 1):
            for yy in (F + 1, F + 2): g.set(xx, yy, zz, 'calcite')
    g.set(px, F + 1, pzz + 1, 'furnace', facing='south', lit='false')
    for yy in range(F + 3, roof_top + 1): g.set(px + 1, yy, pzz, 'bricks')
    # мебель горницы
    def put_in(x, z, name, face):
        if g.get(x, F + 1, z) in (None, 'minecraft:air'): g.set(x, F + 1, z, name, facing=face)
    put_in(1, d - 2, 'sbm:krovat', 'east')
    put_in(1, pz + 2, 'sbm:shkaf', 'east')
    put_in(w - 3, d - 2, 'sbm:stol', 'south'); put_in(w - 4, d - 2, 'sbm:stul', 'east'); put_in(w - 3, d - 3, 'sbm:stul_2', 'north')
    put_in(w - 2, pz + 2, 'doomsday_decoration:oldtv', 'west')
    g.set(w // 2, F + 1, d - 3, 'sbm:kovernapolny_3', facing='north') if g.get(w // 2, F + 1, d - 3) is None else None
    if g.get(1, F + 2, d - 4) is None: g.set(1, F + 2, d - 4, 'sbm:kover_2', facing='east')
    for (x, z, f) in ((w - 2, 3, 'west'), (1, 3, 'east')):
        if g.get(x, F + 3, z) is None: g.set(x, F + 3, z, 'zcraft_decorations:curtain_' + str(r.choice((2, 3, 5))), facing=f)
    # сени: бочка, ведро, полка с банками
    put_in(w - 2, 1, 'tarkovdayz:barrel', 'west'); put_in(w - 2, 2, 'stalkercubedr:bucket', 'west')
    # разруха: дыры в крыше, обвал угла стены, мусор и вьюнок
    if ruin:
        keys = [k for k, v in g.b.items() if '_stairs' in v[0] and k[1] > F + H]
        for k in r.sample(keys, int(len(keys) * ruin * 0.45)): del g.b[k]
        cx, cz = r.choice(((0, d - 1), (w - 1, d - 1)))
        for x in range(w):
            for z in range(d):
                for yy in range(F + 2, F + H + 1):
                    if math.hypot(x - cx, z - cz) + (yy - F) * 0.7 < 2.2 + ruin * 3 and r.random() < 0.85:
                        g.b.pop((x, yy, z), None)
        for _ in range(int(6 * ruin) + 2):
            x, z = r.randint(1, w - 2), r.randint(pz + 1, d - 2)
            if g.get(x, F + 1, z) is None: g.set(x, F + 1, z, 'sbm:musor')
        for (x, z, face) in ((-1, r.randint(1, d - 2), 'east'), (w, r.randint(1, d - 2), 'west')):
            for yy in range(F + 1, F + 4):
                if g.get(x, yy, z) is None: g.set(x, yy, z, 'vine', **{face: 'true'})
    # воздух внутри (чтобы при установке не осталось травы и земли в комнатах)
    for x in range(1, w - 1):
        for z in range(1, d - 1):
            for yy in range(F + 1, F + H): g.air(x, yy, z)
    for x in range(-1, w + 1):
        for z in range(-3, d + 1):
            for yy in range(F + 1, roof_top + 3): g.air(x, yy, z)
    return g

# ------------------------------------------------------------------ ХОЗПОСТРОЙКИ
def shed(seed, w=6, d=5):
    """сарай: дощатый, односкатная крыша, широкий проём, внутри дрова, сено, бочка"""
    r = random.Random(seed); g = G()
    g.fill(0, 0, 0, w - 1, 0, d - 1, 'coarse_dirt')
    for y in (1, 2, 3):
        for x in range(w):
            for z in (0, d - 1): g.set(x, y, z, 'spruce_planks')
        for z in range(d):
            for x in (0, w - 1): g.set(x, y, z, 'spruce_planks')
    for x in range(w): g.set(x, 4, d - 1, 'spruce_planks')
    for x in (0, w - 1): g.set(x, 4, d - 2, 'spruce_planks')
    for z in range(-1, d + 1):
        for x in range(-1, w + 1):
            yy = 4 if z < d // 2 else 5
            g.set(x, yy, z, 'spruce_slab', type='top' if yy == 4 else 'bottom')
    for x in (2, 3):
        for y in (1, 2): g.set(x, y, 0, 'air')
    g.set(1, 1, d - 2, 'hay_block', axis='y'); g.set(1, 2, d - 2, 'hay_block', axis='x')
    for z in range(1, d - 1): g.set(w - 2, 1, z, 'oak_log', axis='x'); g.set(w - 2, 2, z, 'oak_log', axis='x') if z % 2 else None
    g.set(1, 1, 1, 'tarkovdayz:barrel', facing='east')
    for x in range(1, w - 1):
        for z in range(1, d - 1):
            for y in (1, 2, 3): g.air(x, y, z)
    return g

def outhouse():
    g = G()
    g.fill(0, 0, 0, 1, 0, 1, 'coarse_dirt')
    for y in (1, 2):
        g.set(0, y, 1, 'spruce_planks'); g.set(1, y, 1, 'spruce_planks')
    for y in (1, 2): g.set(0, y, 0, 'spruce_fence'); g.set(1, y, 0, 'spruce_fence')
    g.set(0, 1, 0, 'spruce_door', facing='south', half='lower', hinge='left', open='false')
    g.set(0, 2, 0, 'spruce_door', facing='south', half='upper', hinge='left', open='false')
    g.set(1, 1, 0, 'spruce_planks'); g.set(1, 2, 0, 'spruce_planks')
    g.fill(0, 3, -1, 1, 3, 1, 'spruce_slab', type='bottom')
    return g

def well():
    """колодец с двускатным навесом и воротом"""
    g = G()
    g.fill(-1, 0, -1, 1, 0, 1, 'cobblestone'); g.set(0, 0, 0, 'water', level=0)
    g.fill(-1, -3, -1, 1, -1, 1, 'cobblestone'); g.fill(0, -3, 0, 0, -1, 0, 'water', level=0)
    for x in (-1, 1):
        for y in (1, 2, 3): g.set(x, y, 0, 'spruce_log', axis='y')
    for x in (-1, 0, 1):
        g.set(x, 1, -1, 'cobblestone_wall'); g.set(x, 1, 1, 'cobblestone_wall')
    g.set(-1, 1, 0, 'spruce_log', axis='y'); g.set(1, 1, 0, 'spruce_log', axis='y')
    g.set(0, 3, 0, 'spruce_fence'); g.set(0, 2, 0, 'chain', axis='y')
    for z in (-1, 0, 1):
        g.set(-1, 4, z, 'spruce_stairs', facing='east', half='bottom'); g.set(1, 4, z, 'spruce_stairs', facing='west', half='bottom')
        g.set(0, 4, z, 'spruce_slab', type='bottom')
    return g

def pole(g, x, z, y0):
    for y in range(y0, y0 + 8): g.set(x, y, z, 'spruce_log', axis='y')
    g.set(x - 1, y0 + 7, z, 'spruce_fence'); g.set(x + 1, y0 + 7, z, 'spruce_fence')

def tree(g, r, x, z, y0, kind='oak'):
    h = r.randint(4, 6)
    for y in range(y0, y0 + h): g.set(x, y, z, kind + '_log', axis='y')
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            for dy in range(h - 2, h + 1):
                if abs(dx) + abs(dz) + max(0, dy - h + 1) * 2 <= 3 and r.random() < 0.85 and (dx or dz or dy >= h):
                    if g.get(x + dx, y0 + dy, z + dz) in (None, 'minecraft:air'):
                        g.set(x + dx, y0 + dy, z + dz, kind + '_leaves', persistent='true', distance=1)

# ------------------------------------------------------------------ ДЕРЕВНЯ
FENCES = ['zcraft_decorations:woodenfence_' + str(i) for i in (1, 2, 3, 4)]
def yard(g, r, x0, z0, pw, pd, north_street, house_seed, style, ruin, GY):
    """двор: забор с калиткой к улице, дом у улицы, сарай и туалет в глубине, огород, яблоня"""
    zs, ze, step = (z0, z0 + pd - 1, 1) if north_street else (z0 + pd - 1, z0, -1)
    # забор по периметру (местами завален)
    for x in range(x0, x0 + pw):
        for z in (zs, ze):
            if r.random() < 0.88 - ruin * 0.3 and not (z == zs and x0 + 3 <= x <= x0 + 4):
                g.set(x, GY + 1, z, r.choice(FENCES), facing='north' if z == zs else 'south')
    for z in range(min(zs, ze), max(zs, ze) + 1):
        for x in (x0, x0 + pw - 1):
            if r.random() < 0.88 - ruin * 0.3: g.set(x, GY + 1, z, r.choice(FENCES), facing='west' if x == x0 else 'east')
    # тропинка от калитки к крыльцу
    # дом фасадом (крыльцом) к улице: стена фасада в 4 клетках от забора
    w, d = (9, 11) if r.random() < 0.5 else (7, 9)
    h = izba(house_seed, w, d, style, ruin)
    W_, D_ = (lambda bb: (bb[2] - bb[0] + 1, bb[3] - bb[1] + 1))(h.bbox())
    if north_street:
        hz0 = zs + 1; g.paste(h, x0 + 1, GY, hz0); hzf, hzb = hz0 + 3, hz0 + D_ - 1
    else:
        hz1 = zs - 1; g.paste(h, x0 + 1, GY, hz1 - D_ + 1, rot=2); hzf, hzb = hz1 - 3, hz1 - D_ + 1
    # сарай и туалет в глубине двора
    sd = shed(house_seed + 1); bb = sd.bbox(); sD = bb[3] - bb[1] + 1
    if north_street: g.paste(sd, x0 + pw - 8, GY, ze - 1 - sD + 1)
    else: g.paste(sd, x0 + pw - 8, GY, ze + 1, rot=2)
    ob = outhouse()
    if north_street: g.paste(ob, x0 + 2, GY, ze - 4)
    else: g.paste(ob, x0 + 2, GY, ze + 2, rot=2)
    # огород за домом
    za, zb = (hzb + 2, ze - 6) if north_street else (ze + 6, hzb - 2)
    back = ze - step * 7
    for x in range(x0 + 2, x0 + pw - 9):
        for z in range(min(za, zb), max(za, zb) + 1):
            if (x - x0) % 2 == 0: g.set(x, GY, z, 'coarse_dirt'); g.set(x, GY + 1, z, r.choice(('dead_bush', 'air', 'air', 'grass')))
            else: g.set(x, GY + 1, z, r.choice(('grass', 'grass', 'fern', 'air')))
    # яблоня, поленница у сарая
    tree(g, r, x0 + pw - 3, (za + zb) // 2, GY + 1, r.choice(('oak', 'birch')))
    for z in range(3):
        g.set(x0 + pw - 9, GY + 1, back + step * z, 'oak_log', axis='x'); g.set(x0 + pw - 9, GY + 2, back + step * z, 'oak_log', axis='x')

def village(seed, n_per_side=4, pw=18, pd=24):
    r = random.Random(seed); g = G()
    GY = 2                                   # верхний слой земли
    W = n_per_side * pw; SZ = 5; D = pd * 2 + SZ
    for x in range(W):
        for z in range(D):
            g.set(x, 0, z, 'dirt'); g.set(x, 1, z, 'dirt'); g.set(x, GY, z, 'grass_block', snowy='false')
            for y in range(GY + 1, GY + 12): g.air(x, y, z)
    # улица: колея, обочины из гравия и щебня
    for x in range(W):
        for z in range(pd, pd + SZ):
            t = z - pd
            g.set(x, GY, z, 'dirt_path' if t in (1, 3) else ('coarse_dirt' if t == 2 else r.choice(('gravel', 'coarse_dirt', 'grass_block'))))
    styles = ['log', 'log', 'dark', 'hata']
    ruins = [0.0, 0.0, 0.25, 0.5, 0.8] + [0.0] * 3
    r.shuffle(ruins)
    k = 0
    for side in (0, 1):
        for i in range(n_per_side):
            x0 = i * pw
            if side == 0: yard(g, r, x0, pd - 1 + 1 - pd, pw, pd, False, seed * 100 + k, r.choice(styles), ruins[k % len(ruins)], GY)
            else: yard(g, r, x0, pd + SZ, pw, pd, True, seed * 100 + k, r.choice(styles), ruins[k % len(ruins)], GY)
            k += 1
    # столбы вдоль улицы с проводами, колодец, брошенная машина
    for x in range(4, W, 14):
        pole(g, x, pd, GY + 1)
    for x in range(4, W - 14, 14):
        for xx in range(x + 1, x + 14): g.set(xx, GY + 7, pd, 'chain', axis='x')
    g.paste(well(), W // 2 + 7, GY, pd + SZ - 3)
    g.set(W // 3, GY + 1, pd + 2, 'doomsday_decoration:discardgreycar_2', facing='east')
    return g

# ------------------------------------------------------------------ ВЫВОД
if __name__ == '__main__':
    out = sys.argv[1]; sd = os.path.join(out, 'data', 'stalvillage', 'structures')
    cat = {}
    def add(name, g, title, yoff, desc=''):
        miny = min(k[1] for k in g.b)
        size = g.save(os.path.join(sd, name + '.nbt'))
        yoff = -(yoff - miny) - 1                                  # yoff тут — y верхнего слоя земли в сетке
        cat['stalvillage:' + name] = {'name': title, 'cat': 'Деревня Зоны', 'yoff': yoff, **({'desc': desc} if desc else {})}
        print(name, size)
    n = 0
    for st, title in (('log', 'Изба бревенчатая'), ('dark', 'Изба тёмная'), ('hata', 'Хата белёная')):
        for ruin, rt in ((0.0, ''), (0.5, ' (полуразрушенная)'), (0.9, ' (развалины)')):
            n += 1
            add(f'izba_{st}_{int(ruin * 10)}', izba(1000 + n, 9, 11, st, ruin), title + rt, 0)
    add('izba_small', izba(77, 7, 9, 'log', 0.2), 'Изба малая', 0)
    add('shed', shed(5), 'Сарай', 0)
    add('outhouse', outhouse(), 'Туалет во дворе', 0)
    add('well', well(), 'Колодец', 0)
    add('village_8', village(11, 4), 'Деревня (8 дворов)', 2, 'Улица, дворы с избами, сараями, огородами, колодец, столбы')
    add('village_4', village(23, 2), 'Хутор (4 двора)', 2)
    os.makedirs(os.path.join(out, 'data', 'stalbuilder'), exist_ok=True)
    json.dump(cat, open(os.path.join(out, 'data', 'stalbuilder', 'stalbuilder_catalog.json'), 'w'), ensure_ascii=False, indent=1)
