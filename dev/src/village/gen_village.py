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

# ------------------------------------------------------------------ ХАТЫ (блоки stalhouse: тонкие стены, шифер 45°)
SH = 'stalhouse:'
HATA = os.environ.get('NO_HATA') != '1'   # NO_HATA=1 — без хат (когда мода stalhouse нет в сборке)
OUT_DIR = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}
CCW = {'north': 'west', 'west': 'south', 'south': 'east', 'east': 'north'}
OPP = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}

def gable_roof(g, x0, z0, L, W, axis, y0, mat, gable=True, skip=None):
    """двускатная крыша 45° над прямоугольником L (вдоль конька) × W; axis 'x' — конёк вдоль x, 'z' — вдоль z.
    y0 — верх стен (первый ряд ската ставится на y0 за стеной). Не трогает уже занятые клетки крыши."""
    W -= W % 2; rf = SH + 'roof_' + mat; top = y0 + W // 2
    def put(u, k, side, end):
        if axis == 'x': x, z = x0 + u, (z0 + k - 1 if side == 0 else z0 + W - k); f = 'south' if side == 0 else 'north'
        else: z, x = z0 + u, (x0 + k - 1 if side == 0 else x0 + W - k); f = 'east' if side == 0 else 'west'
        y = y0 + k
        if g.get(x, y, z) not in (None, 'minecraft:air'): return
        g.set(x, y, z, rf, facing=f, end=end)
    for k in range(W // 2 + 1):
        for u in range(-1, L + 1):
            for side in (0, 1):
                end = 0
                if gable and k > 0 and u in (0, L - 1):
                    first = u == 0                                         # начало оси: запад (x) или север (z)
                    if axis == 'x': end = (2 if first else 1) if side == 0 else (1 if first else 2)
                    else: end = (1 if first else 2) if side == 0 else (2 if first else 1)
                put(u, k, side, end)
    for j in range(W // 2 - 1):                                              # фронтоны из досок
        for v in range(j + 1, W - 1 - j):
            for u, f in ((0, 'west' if axis == 'x' else 'north'), (L - 1, 'east' if axis == 'x' else 'south')):
                if not gable: continue
                x, z = (x0 + u, z0 + v) if axis == 'x' else (x0 + v, z0 + u)
                if g.get(x, y0 + 1 + j, z) in (None, 'minecraft:air'):
                    g.set(x, y0 + 1 + j, z, SH + 'part_boards', facing=f, corner='false', ceil='false')
    for u in range(-1, L + 1):                                               # конёк
        if axis == 'x': g.set(x0 + u, top + 1, z0 + W // 2 - 1, SH + 'ridge_' + mat, facing='north')
        else: g.set(x0 + W // 2, top + 1, z0 + u, SH + 'ridge_' + mat, facing='east')
    return top

def low_roof(g, x0, z0, L, W, axis, y0, mat, join=False):
    """двускатная крыша 27° (как в жизни): два блока ската на блок высоты, свес 40 см сидит в самих моделях, лишних клеток снаружи нет.
    y0 — верх стен; join — начало (u = 0) врезается в скат другой крыши. Возвращает клетку конька."""
    W -= W % 2; rf = SH + 'roof_' + mat + '_low'; n = W // 2; ax = axis == 'x'; free = lambda *p: g.get(*p) in (None, 'minecraft:air')
    for k in range(n):
        row = ('ridge_high' if k % 2 else 'ridge_low') if k == n - 1 else 'eave' if k == 0 else 'high' if k % 2 else 'low'; y = y0 + 1 + k // 2
        for u in range(-1 if join and k >= 2 else 0, L):
            for side in (0, 1):
                v = k if side == 0 else W - 1 - k; x, z = (x0 + u, z0 + v) if ax else (x0 + v, z0 + u); f = ('south' if side == 0 else 'north') if ax else ('east' if side == 0 else 'west'); a, b = u == 0 and not join, u == L - 1
                first = (2 if side == 0 else 1) if ax else (1 if side == 0 else 2); end = (first if a else 0) + ((3 - first) if b else 0)
                if free(x, y, z): g.set(x, y, z, rf, facing=f, row=row, end=end, pipe='false')
                for yy in range(y0 + 1, y):                                       # фронтон под скатом
                    if (a or b) and free(x, yy, z): g.set(x, yy, z, SH + 'part_boards', facing=(('west' if a else 'east') if ax else ('north' if a else 'south')), corner='false', ceil='false')
    return y0 + 1 + (n - 1) // 2

LOOKS = {   # внешний вид: стены, рамы, крыша, двери
    'white':    dict(outer=['white'] * 6 + ['peel'], frame='_blue', roof='slate', door='spruce_door'),
    'yellow':   dict(outer=['yellow'] * 6 + ['peel'], frame='', roof='tin', door='dark_oak_door'),
    'blue':     dict(outer=['blue'], frame='', roof='slate', door='spruce_door'),
    'green':    dict(outer=['green'], frame='', roof='red', door='spruce_door'),
    'redbrick': dict(outer=['redbrick'], frame='_green', roof='tin', door='dark_oak_door'),
    'silicate': dict(outer=['silicate'], frame='_blue', roof='red', door='spruce_door'),
}
ROOM_IN = {'сени': 'white', 'веранда': 'white', 'кухня': 'paint', 'горница': 'paper1', 'спальня': 'paper2', 'детская': 'paper3',
           'кладовка': 'white', 'хлев': 'boards', 'терраса': 'white', 'магазин': 'paint', 'подсобка': 'white', 'кабинет': 'paper3',
           'коридор': 'paint', 'парилка': 'boards', 'предбанник': 'boards', 'чердак': 'boards'}
LOOKS.update({
    'office':  dict(outer=['silicate'], frame='', roof='slate', door='iron_door'),
    'shop':    dict(outer=['yellow'], frame='_green', roof='tin', door='dark_oak_door'),
    'banya':   dict(outer=['green'], frame='', roof='tin', door='spruce_door'),
})

def plan(kind, r):
    """форма и комнаты. Возвращает dict: vols — участки крыш [(x0,z0,L,W,axis)], rooms — комнаты 1-го этажа {клетка: имя},
    up — комнаты 2-го этажа или None, doors — наружные двери [(x,z,наружу)], ver — клетки остеклённой веранды,
    stairs — (x,z) начала лестницы на 2-й этаж/чердак (идёт на восток), attic — жилой чердак, canopy — навес над первой дверью"""
    P = dict(gap=set(), vols=[], rooms={}, up=None, doors=[], ver=set(), stairs=None, attic=False, canopy=False, nofloor=set())
    rooms = P['rooms']
    def rect(x0, x1, z0, z1, nm, m=None):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1): (rooms if m is None else m)[(x, z)] = nm
    if kind == 'classic':                      # три комнаты в ряд: сени → кухня → горница
        L, W = 13, 8; P['vols'].append((0, 0, L, W, 'x'))
        rect(0, 2, 0, W - 1, 'сени'); rect(3, 6, 0, W - 1, 'кухня'); rect(7, L - 1, 0, W - 1, 'горница')
        P['doors'] = [(1, 0, 'north')]; P['canopy'] = True
    elif kind == 'veranda':                    # застеклённая веранда по фасаду, за ней кухня, горница, спальня
        L, W = 13, 10; P['vols'].append((0, 0, L, W, 'x'))
        rect(0, L - 1, 0, 2, 'веранда'); P['ver'] = {(x, z) for x in range(L) for z in range(3)}
        rect(0, 4, 3, W - 1, 'кухня'); rect(5, 8, 3, W - 1, 'горница'); rect(9, L - 1, 3, W - 1, 'спальня')
        P['doors'] = [(0, 1, 'west')]
    elif kind == 'lshape':                     # Г-образная: дом вдоль улицы + пристройка (сени и кухня) назад
        L, W = 12, 8; P['vols'] += [(0, 0, L, W, 'x'), (L - 6, W - 1, 8, 6, 'z')]
        rect(0, 5, 0, W - 1, 'горница'); rect(6, L - 1, 0, W - 1, 'спальня')
        rect(L - 6, L - 1, W, W + 3, 'кухня'); rect(L - 6, L - 1, W + 4, W + 6, 'сени')
        P['doors'] = [(L - 1, W + 5, 'east')]
    elif kind == 'four':                       # кирпичный пятистенок: четыре комнаты
        L, W = 11, 10; P['vols'].append((0, 0, L, W, 'x'))
        rect(0, 5, 0, 4, 'кухня'); rect(6, L - 1, 0, 4, 'горница'); rect(0, 5, 5, W - 1, 'спальня'); rect(6, L - 1, 5, W - 1, 'детская')
        P['doors'] = [(2, 0, 'north')]; P['canopy'] = True
    elif kind == 'small':                      # маленькая хатка в две комнаты
        L, W = 8, 6; P['vols'].append((0, 0, L, W, 'x'))
        rect(0, 3, 0, W - 1, 'кухня'); rect(4, L - 1, 0, W - 1, 'горница')
        P['doors'] = [(1, 0, 'north')]; P['canopy'] = True
    elif kind == 'long':                       # дом и хлев под одной крышей
        L, W = 17, 8; P['vols'].append((0, 0, L, W, 'x'))
        rect(0, 2, 0, W - 1, 'сени'); rect(3, 6, 0, W - 1, 'кухня'); rect(7, 10, 0, W - 1, 'горница'); rect(11, L - 1, 0, W - 1, 'хлев')
        P['doors'] = [(1, 0, 'north'), (14, 0, 'north')]; P['canopy'] = True
    elif kind == 'twostory':                   # двухэтажный: внизу сени, кухня, горница; наверху две спальни и детская
        L, W = 11, 8; P['vols'].append((0, 0, L, W, 'x'))
        rect(0, 3, 0, W - 1, 'сени'); rect(4, 7, 0, W - 1, 'кухня'); rect(8, L - 1, 0, W - 1, 'горница')
        up = {}; rect(0, 3, 0, W - 1, 'коридор', up); rect(4, 7, 0, W - 1, 'спальня', up); rect(8, L - 1, 0, 3, 'детская', up); rect(8, L - 1, 4, W - 1, 'кабинет', up)
        P['up'] = up; P['stairs'] = (0, W - 2); P['doors'] = [(1, 0, 'north')]; P['canopy'] = True
    elif kind == 'attic':                      # дом с жилым чердаком (мансардой): окна во фронтонах, лестница наверх
        L, W = 12, 10; P['vols'].append((0, 0, L, W, 'x'))
        rect(0, 2, 0, W - 1, 'сени'); rect(3, 7, 0, W - 1, 'кухня'); rect(8, L - 1, 0, W - 1, 'горница')
        P['attic'] = True; P['stairs'] = (0, W // 2 - 1); P['doors'] = [(1, 0, 'north')]; P['canopy'] = True
    elif kind == 'dacha':                      # дачный домик с открытой террасой под общей крышей
        L, W = 10, 8; P['vols'].append((0, 0, L, W, 'x'))
        rect(0, L - 1, 0, 2, 'терраса'); rect(0, 4, 3, W - 1, 'кухня'); rect(5, L - 1, 3, W - 1, 'спальня')
        P['doors'] = [(3, 3, 'north')]; P['gap'] = {(5, 0)}
    elif kind == 'duplex':                     # дом на две семьи: две половины зеркально, два входа
        L, W = 16, 8; P['vols'].append((0, 0, L, W, 'x'))
        rect(0, 2, 0, W - 1, 'сени'); rect(3, 7, 0, 3, 'кухня'); rect(3, 7, 4, W - 1, 'горница')
        rect(8, 12, 0, 3, 'кухня '); rect(8, 12, 4, W - 1, 'спальня'); rect(13, L - 1, 0, W - 1, 'сени ')
        P['doors'] = [(1, 0, 'north'), (14, 0, 'north')]; P['canopy'] = True
    elif kind == 'shop':                       # сельмаг: торговый зал с большими окнами, подсобка
        L, W = 12, 8; P['vols'].append((0, 0, L, W, 'x'))
        rect(0, L - 1, 0, 4, 'магазин'); rect(0, 7, 5, W - 1, 'подсобка'); rect(8, L - 1, 5, W - 1, 'кабинет')
        P['ver'] = {(x, 0) for x in range(L)}; P['doors'] = [(5, 0, 'north'), (0, 6, 'west')]; P['canopy'] = True
    elif kind == 'office':                     # контора колхоза: коридор посередине, кабинеты по сторонам
        L, W = 18, 10; P['vols'].append((0, 0, L, W, 'x'))
        rect(0, L - 1, 4, 5, 'коридор')
        for i, x0 in enumerate(range(0, L, 6)):
            rect(x0, x0 + 5, 0, 3, 'кабинет' + ' ' * i); rect(x0, x0 + 5, 6, W - 1, ('кабинет' if i != 1 else 'кладовка') + ' ' * (i + 3))
        P['doors'] = [(0, 4, 'west'), (L - 1, 5, 'east')]
    else:                                      # 'banya': предбанник и парилка с печкой-каменкой
        L, W = 7, 6; P['vols'].append((0, 0, L, W, 'x'))
        rect(0, 2, 0, W - 1, 'предбанник'); rect(3, L - 1, 0, W - 1, 'парилка')
        P['doors'] = [(1, 0, 'north')]
    return P

def base(nm): return nm.strip()

def hata(seed, kind='classic', ruin=0.0, look='white'):
    """дом с отличающейся формой, комнатами и видом. Фасад (z=0) к улице."""
    r = random.Random(seed); g = G(); LK = LOOKS[look]; H = 3
    P = plan(kind, r); vols, rooms, doors, ver = P['vols'], P['rooms'], P['doors'], P['ver']
    floors = [rooms] + ([P['up']] if P['up'] else [])
    NF = len(floors); TOP = NF * H
    inner = {}                                                               # обои по комнатам — у каждого дома свои
    for m in floors:
        for nm in set(m.values()):
            bs = ROOM_IN[base(nm)]
            inner[nm] = r.choice(['paper1', 'paper2', 'paper3']) if bs.startswith('paper') else bs
    F = set(rooms)
    def outer():
        o = r.choice(LK['outer']); k = r.random()
        if ruin < .5: return LK['outer'][0]                                  # осыпь клетками — только у развалин: на целой стене она смотрелась заплатками
        if ruin and o in ('white', 'yellow') and k < ruin * .6: return 'peel' if k < ruin * .4 else 'brick'
        return o
    def wall_name(nm, y):
        i = inner[nm]
        if i == 'boards': i = 'white'
        if i == 'paint' and (y - 1) % H: i = 'white'
        return f'wall_{outer()}_{i}'
    def wkind(fr=None):
        k = r.random(); fr = LK['frame'] if fr is None else fr
        w = 'glass' if k > 0.25 + ruin * 0.6 else ('broken' if k > 0.08 + ruin * 0.3 else 'boarded')
        return SH + 'window_' + w + fr
    terr = {c for c in F if base(rooms[c]) == 'терраса'}
    for (x, z) in F:                                                         # пол, воздух
        g.set(x, 0, z, 'coarse_dirt' if base(rooms[(x, z)]) == 'хлев' else SH + ('deck' if (x, z) in terr else 'boards'))
        for y in range(1, TOP + 1): g.air(x, y, z)
    def exposed(x, z): return [f for f, (dx, dz) in OUT_DIR.items() if (x + dx, z + dz) not in F or (x, z) not in terr and (x + dx, z + dz) in terr]      # терраса для дома — улица
    door_cells = {(d[0], d[1]) for d in doors}
    win = {}
    for fl, rm in enumerate(floors):                                         # наружные стены, окна
        y0 = fl * H
        for (x, z) in F:
            ex = exposed(x, z)
            if not ex: continue
            if len(ex) == 2 and CCW[ex[0]] in ex: f, cor = ex[0], True
            elif len(ex) == 2 and CCW[ex[1]] in ex: f, cor = ex[1], True
            else: f, cor = ex[0], False
            nm = rm[(x, z)]; b_ = base(nm)
            if (x, z) in terr:                                               # терраса: перила и столбы вместо стен
                if fl == 0:
                    V, gap = SH + 'veranda' + LK['frame'], P['gap']; post = cor or f == 'north' and x and ((x, z) in gap or (x - 1, z) in gap or x % 3 == 0 and not any((x + d, z) in gap for d in (-1, 1, 2)) or (x - 3, z) in gap)
                    if (x, z) not in gap: g.set(x, 1, z, V + '_rail', facing=f, corner=cor, post=post)
                    elif post: g.set(x, 1, z, V + '_post', facing=f, foot=True)
                    if post: g.set(x, 2, z, V + '_post', facing=f, foot=False)
                    g.set(x, 3, z, V + '_beam', facing=f, corner=cor, post=post, ceil=True)
                continue
            for y in range(y0 + 1, y0 + H + 1):
                if fl == 0 and (x, z) in door_cells and y in (1, 2): continue
                name = SH + wall_name(nm, y)
                if y == y0 + 2 and not cor and b_ not in ('хлев', 'кладовка', 'парилка'):
                    if (x, z) in ver and fl == 0: name = wkind('_blue' if look in ('white', 'blue') else LK['frame'])
                    elif (x + z) % 3 == 0 and b_ not in ('сени',): name = wkind()
                g.set(x, y, z, name, facing=f, corner=str(cor).lower(), ceil=str(y == y0 + H and b_ != 'хлев').lower())
                if 'window' in name: win[(fl, x, z)] = f
    for (dx, dz, dout) in doors:
        dr = LK['door']
        g.set(dx, 1, dz, dr, facing=OPP[dout], half='lower', hinge='left', open='false')
        g.set(dx, 2, dz, dr, facing=OPP[dout], half='upper', hinge='left', open='false')
        if ruin > 0.6: g.set(dx, 1, dz, 'air'); g.set(dx, 2, dz, 'air')
    # перегородки между комнатами, по проёму на каждую пару; у наружных стен — заходят в их клетку (ext), щелей нет
    DWC = set(); bad_ = 0
    for fl, rm in enumerate(floors):
        y0 = fl * H; pairs = {}; edges_ = {}
        for (x, z) in sorted(F):
            for f, (ddx, ddz) in (('east', (1, 0)), ('south', (0, 1))):
                n = (x + ddx, z + ddz)
                if n in F and rm[n] != rm[(x, z)] and not {n, (x, z)} & terr: pairs.setdefault(frozenset((rm[n], rm[(x, z)])), []).append(((x, z), n, f))
        skip = {(e[0], e[2]) for l in pairs.values() for e in l if exposed(*e[0]) and exposed(*e[1])}; along = lambda e, k: ((e[0][0] + k * (e[2] == 'south'), e[0][1] + k * (e[2] == 'east')), e[2])
        used = {}; walls_ = {}; dws = []                                     # клетка → {сторона: (обои, заход, где стоит)}
        for key, edges in pairs.items():
            mid = [e for e in edges if (e[0], e[2]) not in skip]; blind = kind == 'duplex' and len({nm.endswith(' ') or nm == 'спальня' for nm in key}) == 2      # между половинами дома на две семьи — глухая стена
            good = [e for e in mid if not exposed(*e[0]) and not exposed(*e[1]) and not {along(e, 1), along(e, -1)} & skip] or [e for e in mid if not {along(e, 1), along(e, -1)} & skip] or mid
            dw = None if blind or not good else good[len(good) // 2]
            if dw: DWC.update(dw[:2]); dws.append(dw)
            for e in mid:
                a_, b_, f = e; n1, n2 = rm[a_], rm[b_]; i = inner[n1] if inner[n1] != 'boards' else inner[n2]; opts = [(c, d) for c, d in ((a_, f), (b_, OPP[f])) if not exposed(*c)]; ends = [d for k, d in ((-1, 'north' if f == 'east' else 'west'), (1, 'south' if f == 'east' else 'east')) if along(e, k) in skip]
                def cost(o):
                    c, d = o; u = used.get(c, {}); q = 0
                    if d in u: return 9
                    if u: k = next(iter(u)); q = 9 if len(u) > 1 or OPP[k] == d else 1 + 5 * bool((ends if CCW[k] == d else u[k][1]))        # угловая стенка заходить в соседнюю клетку не умеет
                    return q
                c, d = min(opts, key=cost); bad_ += cost((c, d)) > 5; used.setdefault(c, {})[d] = (i, ends, e == dw)
        for (x, z), u in used.items():
            for y in range(y0 + 1, y0 + H + 1):
                v = {d: t for d, t in u.items() if not (t[2] and y - y0 < 3)}
                if not v: continue
                d = next((d for d in v if CCW[d] in v), None) or next(iter(v)); i, ends, _ = v[d]; part = SH + 'part_' + (i if not (i == 'paint' and (y - 1) % H) else 'white')
                g.set(x, y, z, part, facing=d, corner=CCW[d] in v, ext=(CCW[d] in ends) + 2 * (OPP[CCW[d]] in ends), ceil=y == y0 + H and base(rm[(x, z)]) != 'хлев')
        for a_, b_, f in dws:
            if r.random() < 0.4 and ruin < 0.5:                              # иногда межкомнатная дверь
                for cell, face in ((a_, f), (b_, OPP[f])):
                    if not exposed(*cell) and set(used.get(cell, {})) <= {face}:
                        [g.set(cell[0], y0 + k, cell[1], 'spruce_door', facing=OPP[face], half=h_, hinge='right', open='true') for k, h_ in ((1, 'lower'), (2, 'upper'))]; break
    if bad_: print('перегородка не встала:', kind, bad_)
    # потолки/перекрытия
    for fl in range(NF):
        for (x, z) in F:
            yy = fl * H + H
            if base(floors[fl][(x, z)]) not in ('хлев',) and g.get(x, yy, z) in (None, 'minecraft:air'): g.set(x, yy, z, SH + ('ceiling_boards' if (x, z) in terr else 'ceiling'))
    # крыши
    tops = [low_roof(g, x0, z0, L, W, ax, TOP, LK['roof'], i > 0) for i, (x0, z0, L, W, ax) in enumerate(vols)]
    for (x0, z0, L, W, ax) in vols:                                          # чердак: воздух
        for x in range(x0, x0 + (L if ax == 'x' else W)):
            for z in range(z0, z0 + (W if ax == 'x' else L)):
                for y in range(TOP + 1, TOP + W // 4 + 2): g.air(x, y, z)
    # лестница: 3 ступени на восток, проём в перекрытии, перила наверху
    if P['stairs']:
        sx, sz = P['stairs']
        for i in range(H):
            g.set(sx + 1 + i, 1 + i, sz, 'spruce_stairs', facing='east', half='bottom', shape='straight')
            for y in range(2 + i, 2 + i + 2):
                if g.get(sx + 1 + i, y, sz) and 'stairs' not in g.get(sx + 1 + i, y, sz): g.b[(sx + 1 + i, y, sz)] = ('minecraft:air', ())
        g.set(sx + 1 + H, H, sz, SH + 'ceiling') if g.get(sx + 1 + H, H, sz) is None else None
        for x in range(sx + 1, sx + H + 1):
            if (x, sz - 1) in F and g.get(x, H + 1, sz - 1) in (None, 'minecraft:air'): g.set(x, H + 1, sz - 1, SH + 'veranda' + LK['frame'] + '_rail', facing='south', corner=False, post=x == sx + 1 or x == sx + H)
    if P['attic']:                                                           # жилой чердак: окна во фронтонах, кровать, сундук
        W_ = vols[0][3]
        for x, f in ((0, 'west'), (vols[0][2] - 1, 'east')):
            for z in (W_ // 2 - 1, W_ // 2):
                g.set(x, TOP + 2, z, SH + 'window_glass' + LK['frame'], facing=f, corner='false', ceil='false')
        Lx = vols[0][2]
        P['loft'] = (1, W_ // 2 - 2, Lx - 2, W_ // 2 + 1, TOP + 1)                                  # где на чердаке можно ходить
    # печь на кухне (и каменка в бане): белёная, плита, труба сквозь крышу
    def stove(nm, mat):
        kit = sorted(c for c in F if base(rooms[c]) == nm)
        cands = [(x, z) for (x, z) in kit if all((x + a, z + b) in F and base(rooms[(x + a, z + b)]) == nm and not exposed(x + a, z + b) and 'part_' not in (g.get(x + a, 1, z + b) or '') and 'part_' not in (g.get(x + a, 3, z + b) or '') for a in (0, 1) for b in (0, 1))]
        cands = [c for c in cands if not any(abs(c[0] + a - e) + abs(c[1] + b - h) <= 1 for a in (0, 1) for b in (0, 1) for e, h in DWC)] or cands                  # печь не загораживает проём
        if not cands: print('печь негде поставить', kind); return
        px, pz = cands[len(cands) // 2]
        for a_ in (0, 1):
            for b_ in (0, 1):
                for y in (1, 2): g.set(px + a_, y, pz + b_, mat)
        g.set(px, 1, pz, 'furnace', facing='north', lit='false')
        cx, cz = px + 1, pz + 1; ys = [y for y in range(TOP + 1, max(tops) + 1) if (g.get(cx, y, cz) or '').startswith(SH + 'roof')]; yr = ys[0] if ys else TOP + 1; last = max(yr + 1, max(tops) + 1)      # труба 40×40 см, на полметра выше конька
        for y in range(H, last + 1):
            if y == yr and ys: n_, p_ = g.b[(cx, y, cz)]; g.b[(cx, y, cz)] = (n_, tuple(sorted({**dict(p_), 'pipe': 'true'}.items()))); continue
            g.set(cx, y, cz, SH + 'chimney', top=str(y == last).lower(), ceil=str(y % H == 0 and y <= TOP).lower())
    if kind == 'banya': stove('парилка', 'cobblestone')
    elif kind not in ('shop', 'office'): stove('кухня', 'calcite')
    # мебель по комнатам: у стен, лицом в комнату
    def spots(nm, rm, y):
        out = []
        for (x, z) in F:
            if rm[(x, z)] != nm or g.get(x, y, z) not in (None, 'minecraft:air') or (x, z) in door_cells: continue
            if P['stairs'] and z == P['stairs'][1] and P['stairs'][0] <= x <= P['stairs'][0] + H + 1: continue
            for f, (ddx, ddz) in OUT_DIR.items():
                n = (x + ddx, z + ddz)
                if n not in F or rm.get(n) != nm: out.append((x, z, OPP[f])); break
        r.shuffle(out); return out
    FURN = {
        'сени': ['tarkovdayz:barrel', 'stalkercubedr:bucket', 'zcraft_decorations:woodcarate_1', 'sbm:tumba'],
        'веранда': ['sbm:stol', 'sbm:stul', 'sbm:stul_2', 'stalkercubedr:bucket', 'zcraft_decorations:woodcarate_1'],
        'терраса': ['sbm:stol', 'sbm:stul', 'sbm:stul_2', 'tarkovdayz:barrel'],
        'кухня': ['sbm:stol', 'sbm:stul', 'sbm:stul_2', 'sbm:holodilnik', r.choice(['sbm:plita', 'sbm:gazovayaplita']), 'sbm:rakovina', 'sbm:tumba'],
        'горница': [r.choice(['sbm:divan', 'sbm:divangolub', 'sbm:divanzelen']), r.choice(['sbm:televizor', 'doomsday_decoration:oldtv']), 'sbm:servant',
                    r.choice(['sbm:kreslo', 'sbm:kreslozelen']), 'sbm:stol', 'sbm:stul'],
        'спальня': ['sbm:krovat', r.choice(['sbm:krovat', 'sbm:krovat1']), 'sbm:shkaf', 'sbm:tumba'],
        'детская': ['sbm:krovat1', 'sbm:shkaf', 'stalkercubedr:guitarblock', 'sbm:stol', 'sbm:stul'],
        'кабинет': ['sbm:stol', 'sbm:stul', 'sbm:shkaf', 'sbm:tumba', 'stalkercubedr:radioblock', 'sbm:kreslo'],
        'коридор': ['sbm:tumba', 'sbm:stul', 'zcraft_decorations:woodcarate_1'],
        'кладовка': ['zcraft_decorations:woodcarate_1', 'tarkovdayz:barrel', 'stalkercubedr:barrel_1', 'zcraft_decorations:woodcarate_1'],
        'хлев': ['hay_block', 'hay_block', 'tarkovdayz:barrel', 'composter'],
        'магазин': ['sbm:tumba', 'sbm:tumba', 'sbm:tumba', 'sbm:polka1', 'sbm:polka1', 'sbm:polka1', 'sbm:holodilnik', 'zcraft_decorations:woodcarate_1'],
        'подсобка': ['zcraft_decorations:woodcarate_1', 'zcraft_decorations:woodcarate_1', 'tarkovdayz:barrel', 'stalkercubedr:barrel_1', 'sbm:shkaf'],
        'предбанник': ['sbm:stul', 'sbm:stul', 'stalkercubedr:bucket', 'sbm:tumba'],
        'парилка': ['stalkercubedr:bucket', 'tarkovdayz:barrel'],
    }
    for fl, rm in enumerate(floors):
        for nm in set(rm.values()):
            b_ = base(nm)
            for it, (x, z, f) in zip(FURN[b_], spots(nm, rm, fl * H + 1)):
                y = fl * H + 1
                if it in ('hay_block', 'composter'): g.set(x, y, z, it, **({'axis': 'y'} if it == 'hay_block' else {}))
                else: g.set(x, y, z, it, facing=f)
            cs = [c for c in F if rm[c] == nm]
            if b_ in ('горница', 'спальня', 'детская', 'кабинет') and cs:
                cx = sorted(c[0] for c in cs)[len(cs) // 2]; cz = sorted(c[1] for c in cs)[len(cs) // 2]
                if g.get(cx, fl * H + 1, cz) in (None, 'minecraft:air'): g.set(cx, fl * H + 1, cz, r.choice(['sbm:kovernapolny_3', 'sbm:kovernapolny_5']), facing='north')
            if b_ == 'парилка':                                              # полки-лавки вдоль задней стены
                for (x, z) in cs:
                    if z == max(c[1] for c in cs) - 1 and g.get(x, 1, z) in (None, 'minecraft:air'): g.set(x, 1, z, 'spruce_slab', type='top')
    for (fl, x, z), f in win.items():                                        # занавески
        if base(floors[fl][(x, z)]) in ('горница', 'спальня', 'детская', 'кухня', 'кабинет') and r.random() < .75:
            ddx, ddz = OUT_DIR[f]; n = (x - ddx, z - ddz)
            if n in F and g.get(n[0], fl * H + 2, n[1]) in (None, 'minecraft:air'):
                g.set(n[0], fl * H + 2, n[1], 'zcraft_decorations:curtain_' + str(r.choice((2, 3, 5))), facing=OPP[f])
    # крыльцо с навесом над первой дверью
    if P['canopy'] and doors[0][2] == 'north':
        dx = doors[0][0]
        g.set(dx, 0, -1, SH + 'deck'); g.set(dx, 3, -1, SH + 'roof_' + LK['roof'] + '_low', facing='south', row='canopy', end=3, pipe='false')      # козырёк 1,4×1,3 м на подкосах
    # разруха: мусор, обвал потолка и крыши
    for fl in range(NF):
        for (x, z) in F:
            if (x, z) in terr: continue
            if g.get(x, fl * H + 1, z) in (None, 'minecraft:air') and r.random() < 0.12 + ruin * 0.5:
                g.set(x, fl * H + 1, z, SH + ('debris_plaster' if r.random() < .6 else 'debris_paper'))
    if ruin > 0.3:
        cx, cz = r.choice(sorted(F))
        for (x, z) in list(F):
            d = math.hypot(x - cx, z - cz)
            if d < 1.2 + ruin * 2.5 and r.random() < 0.85:
                for fl in range(NF):
                    if g.get(x, fl * H + H, z) == SH + 'ceiling': g.set(x, fl * H + H, z, SH + 'ceiling_torn')
                for y in range(TOP, max(tops) + 2):
                    nm_ = g.get(x, y, z) or ''
                    if nm_.startswith(SH + 'roof') and nm_.endswith('_low') and d < 0.8 + ruin * 2.2 and dict(g.b[(x, y, z)][1]).get('pipe') != 'true': g.b[(x, y, z)] = (SH + 'roof_bare_low', g.b[(x, y, z)][1])      # кровля провалилась, стропила остались
                if g.get(x, 1, z) in (None, 'minecraft:air'): g.set(x, 1, z, SH + 'debris_plaster')
    g.plan = P; return g

# ------------------------------------------------------------------ МНОГОЭТАЖКИ из панелей SBM
PANELS = {   # (низ/середина этажа: левый, средний, правый), (верхний ряд этажа со швом: левый, средний, правый)
    'blue':  (('sbm:sinyayapanelvertikall', 'sbm:sinyayapanel', 'sbm:sinyayapanelvertikalr'),
              ('sbm:sinyayapanelkrestl', 'sbm:sinyayapanelgorizontal_2', 'sbm:sinyayapanelkrestr')),
    'green': (('sbm:zelenayapanelvertikallevo', 'sbm:zelenayapanel', 'sbm:zelenayapanelvertikalpravo'),
              ('sbm:zelenayapanelkrestlevo', 'sbm:zelenayapanelgorizontal', 'sbm:zelenayapanelkrestpravo')),
}
def panelka(seed, color='blue', floors=5, L=24, D=12, entrances=(7, 16), win='sbm:oknotemnoe', balconies=True, ruin=0.2):
    """панельный дом: фасад из панелей 3×3 со швами, окна 1×2 в каждой панели, балконы, подъезды с лестницами,
    плоская крыша с парапетом и будкой выхода. Фасад (z=0) к улице, пол первого этажа на уровне земли (y=0)."""
    r = random.Random(seed); g = G(); FH = 3; top = floors * FH; low, hi = PANELS[color]
    def facade(x, z, y, u, out):
        """клетка фасада: u — позиция вдоль стены (для шва), y — высота"""
        row = (y - 1) % FH; col = u % 3; blk = (hi if row == FH - 1 else low)[col]
        if y == 1: blk = 'sbm:beton'                                            # цоколь
        g.set(x, y, z, blk)
    walls = []                                                                  # (x, z, u, наружу)
    for x in range(L): walls += [(x, 0, x, 'north'), (x, D - 1, L - 1 - x, 'south')]
    for z in range(1, D - 1): walls += [(0, z, D - 1 - z, 'west'), (L - 1, z, z, 'east')]
    holes = set()
    for (x, z, u, out) in walls:
        for y in range(1, top + 1): facade(x, z, y, u, out)
    # перекрытия, воздух внутри
    for x in range(1, L - 1):
        for z in range(1, D - 1):
            for f in range(floors + 1): g.set(x, f * FH, z, 'sbm:beton' if f < floors else 'smooth_stone')
            for f in range(floors):
                for y in (f * FH + 1, f * FH + 2): g.air(x, y, z)
    for x in range(L):
        for z in range(D): g.set(x, 0, z, 'sbm:beton')
    # окна: середина каждой панели, начиная со 2-го ряда этажа; над окном — продолжение модели
    def put_win(x, z, y, out):
        if g.get(x, y, z) is None: return
        k = r.random()
        if k < ruin * .25: g.set(x, y, z, 'air'); g.set(x, y + 1, z, 'air'); return          # выбитое окно
        g.set(x, y, z, win, facing=out); g.set(x, y + 1, z, 'air')
    ent = set(entrances)
    for (x, z, u, out) in walls:
        if u % 3 != 1 or x in (0, L - 1) and z in (0, D - 1): continue
        for f in range(floors):
            y = f * FH + 2
            if out == 'north' and x in ent:                                     # окно лестничной клетки — между этажами
                if f < floors - 1: put_win(x, z, y + 1, out)
                continue
            if out in ('west', 'east') and r.random() < .5: continue            # в торцах окон меньше
            put_win(x, z, y, out)
    # балконы на заднем фасаде: плита, ограждение, иногда застеклены
    if balconies:
        for px in range(1, L // 3 - 1):
            if r.random() < .25: continue
            cx = px * 3 + 1
            for f in range(1, floors):
                y = f * FH
                for x in (cx - 1, cx, cx + 1):
                    g.set(x, y, D, 'smooth_stone_slab', type='top')
                    g.set(x, y + 1, D, 'sbm:balkon_1m', facing='north')
                for side in (cx - 1, cx + 1):                                   # боковые стойки
                    g.set(side, y + 1, D, 'sbm:balkon_1m', facing='north')
                g.set(cx, y + 1, D - 1, 'air'); g.set(cx, y + 2, D - 1, 'air')    # балконная дверь — проём
                if r.random() < .3:
                    for x in (cx - 1, cx, cx + 1): g.set(x, y + 2, D, 'glass_pane', east='true', west='true')
    # подъезды: дверь, козырёк, лестница зигзагом
    for ex in entrances:
        g.set(ex, 1, 0, 'iron_door', facing='south', half='lower', hinge='left', open='false')
        g.set(ex, 2, 0, 'iron_door', facing='south', half='upper', hinge='left', open='false')
        if ruin > .5: g.set(ex, 1, 0, 'air'); g.set(ex, 2, 0, 'air')
        for x in (ex - 1, ex, ex + 1): g.set(x, 3, -1, 'smooth_stone_slab', type='bottom'); g.set(x, 0, -1, 'sbm:beton')
        g.set(ex - 1, 0, -2, 'stone_brick_stairs', facing='south'); g.set(ex, 0, -2, 'stone_brick_stairs', facing='south'); g.set(ex + 1, 0, -2, 'stone_brick_stairs', facing='south')
        sx = ex - 1
        for x in range(sx, sx + 3):                                             # стены лестничной клетки
            for f in range(floors):
                for y in (f * FH + 1, f * FH + 2): g.air(x, y, 1); g.air(x, y, 2); g.air(x, y, 3)
        for z in range(1, 5):
            for f in range(floors):
                for y in (f * FH + 1, f * FH + 2):
                    for x in (sx - 1, sx + 3):
                        if not (z == 4 and y == f * FH + 1 or z == 4 and y == f * FH + 2): g.set(x, y, z, 'white_concrete')
        for f in range(floors):
            base = f * FH; lane = sx if f % 2 == 0 else sx + 2
            steps = [(1, 'south'), (2, 'south'), (3, 'south')] if f % 2 == 0 else [(3, 'north'), (2, 'north'), (1, 'north')]
            for i, (z, fc) in enumerate(steps):
                g.set(lane, base + 1 + i, z, 'stone_brick_stairs', facing=fc)
                g.set(lane, base + 2 + i, z, 'air') if base + 2 + i < (f + 1) * FH else None
            for (z, _) in steps[1:]: g.set(lane, base + FH, z, 'air')           # проём в перекрытии над лестницей
            g.set(lane, base + FH, steps[-1][0], 'stone_brick_stairs', facing=steps[-1][1])
    # квартиры: перегородки из белого бетона с проёмами, батареи, немного мебели и мусора
    for f in range(floors):
        base = f * FH
        for px in range(1, L // 3):
            x = px * 3
            if any(abs(x - e) <= 2 for e in entrances): continue
            for z in range(1, D - 1):
                if z in (D // 2, D // 2 + 1): continue
                for y in (base + 1, base + 2): g.set(x, y, z, 'white_concrete')
        for x in range(1, L - 1):
            if any(abs(x - e) <= 2 for e in entrances): continue
            for z in (D // 2 - 1,):
                if x % 3 in (1,): continue
                for y in (base + 1, base + 2): g.set(x, y, z, 'white_concrete')
        for x in range(2, L - 2):
            for z in range(2, D - 2):
                if g.get(x, base + 1, z) not in (None, 'minecraft:air') or any(abs(x - e) <= 2 for e in entrances) and z <= 4: continue
                k = r.random()
                if k < .04: g.set(x, base + 1, z, r.choice(['sbm:krovat', 'sbm:shkaf', 'sbm:stol', 'sbm:divan', 'sbm:holodilnik', 'sbm:tumba']), facing=r.choice(list(OUT_DIR)))
                elif k < .04 + .12 + ruin * .3: g.set(x, base + 1, z, SH + r.choice(['debris_plaster', 'debris_paper']))
        for (x, z, u, out) in walls:                                            # батареи под окнами
            if u % 3 == 1 and not (out == 'north' and x in ent) and 0 < x < L - 1 and 0 < z < D - 1 or False: pass
    # крыша: парапет, будки выхода над лестницами, антенны, вентшахты
    for (x, z, u, out) in walls: g.set(x, top + 1, z, 'sbm:beton')
    for ex in entrances:
        for x in range(ex - 2, ex + 3):
            for z in range(1, 6):
                for y in (top + 1, top + 2, top + 3):
                    if x in (ex - 2, ex + 2) or z in (1, 5): g.set(x, y, z, 'sbm:beton')
                g.set(x, top + 4, z, 'smooth_stone_slab', type='bottom')
        g.set(ex, top + 1, 5, 'iron_door', facing='north', half='lower', hinge='left', open='false')
        g.set(ex, top + 2, 5, 'iron_door', facing='north', half='upper', hinge='left', open='false')
    for i in range(3):
        ax = r.randint(2, L - 3); az = r.randint(7, D - 2)
        for y in range(top + 1, top + 5): g.set(ax, y, az, 'iron_bars')
        g.set(ax - 1, top + 4, az, 'iron_bars'); g.set(ax + 1, top + 4, az, 'iron_bars')
    # разруха: обвал угла, плющ, выбитые панели
    if ruin > .4:
        cx = r.choice((1, L - 2)); cz = r.choice((1, D - 2)); R = 2 + ruin * 4
        for (x, y, z) in list(g.b):
            if math.hypot(x - cx, z - cz) + max(0, top - y) * .35 < R and r.random() < .9: g.b[(x, y, z)] = ('minecraft:air', ())
        for _ in range(int(40 * ruin)):
            x = r.randint(cx - 4, cx + 4); z = r.randint(cz - 4, cz + 4)
            if 0 <= x < L and 0 <= z < D: g.set(x, 1, z, r.choice(['sbm:beton', 'gravel', 'cobblestone', SH + 'debris_plaster']))
    for (x, z, u, out) in walls:
        if r.random() < .08 + ruin * .2:
            ddx, ddz = OUT_DIR[out]
            for y in range(1, r.randint(4, 3 + top // 2)):
                if g.get(x + ddx, y, z + ddz) in (None, 'minecraft:air'): g.set(x + ddx, y, z + ddz, 'vine', **{OPP[out]: 'true'})
    return g

# ------------------------------------------------------------------ ХОЗПОСТРОЙКИ
def shed(seed, w=5, d=4, roof='slate'):
    """сарай: тёс, двускатная крыша, широкий проём; внутри пусто — обставляет генератор карты"""
    g = G(); g.fill(0, 0, 0, w - 1, 0, d - 1, 'coarse_dirt')
    for y in (1, 2):
        for x in range(w):
            for z in range(d):
                ex = [f for f, (a, b) in OUT_DIR.items() if not (0 <= x + a < w and 0 <= z + b < d)]
                if not ex or z == 0 and x in (1, 2): g.air(x, y, z); continue
                f, cor = (ex[0], False) if len(ex) == 1 else (ex[0], True) if CCW[ex[0]] in ex else (ex[1], True); g.set(x, y, z, SH + 'part_boards', facing=f, corner=str(cor).lower(), ceil='false')
    low_roof(g, 0, 0, w, d, 'x', 2, roof); return g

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
    if HATA and r.random() < 0.75: h = hata(house_seed, r.choice(('classic', 'veranda', 'lshape', 'four', 'small', 'long', 'twostory', 'attic', 'dacha', 'duplex')), ruin, r.choice(['white', 'yellow', 'blue', 'green', 'redbrick', 'silicate']))
    else: h = izba(house_seed, w, d, style, ruin)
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
        cat['stalvillage:' + name] = {'name': title, 'cat': 'Зона: Припять' if name.startswith('pr_') else 'Зона: многоэтажки' if name.startswith('panel') else 'Деревня Зоны', 'yoff': yoff, **({'desc': desc} if desc else {})}
        print(name, size)
    n = 0
    for st, title in (('log', 'Изба бревенчатая'), ('dark', 'Изба тёмная'), ('hata', 'Хата белёная')):
        for ruin, rt in ((0.0, ''), (0.5, ' (полуразрушенная)'), (0.9, ' (развалины)')):
            n += 1
            add(f'izba_{st}_{int(ruin * 10)}', izba(1000 + n, 9, 11, st, ruin), title + rt, 0)
    add('izba_small', izba(77, 7, 9, 'log', 0.2), 'Изба малая', 0)
    HATAS = {'hata_classic': ('classic', 0.0, 'white', 'Хата: сени, кухня, горница'),
             'hata_classic_r': ('classic', 0.6, 'yellow', 'Хата жёлтая (полуразрушенная)'),
             'hata_veranda': ('veranda', 0.1, 'blue', 'Дом с застеклённой верандой'),
             'hata_veranda_r': ('veranda', 0.7, 'white', 'Дом с верандой (развалины)'),
             'hata_lshape': ('lshape', 0.0, 'green', 'Г-образный дом с пристройкой'),
             'hata_lshape_r': ('lshape', 0.5, 'silicate', 'Г-образный дом из белого кирпича (заброшен)'),
             'hata_four': ('four', 0.2, 'redbrick', 'Кирпичный пятистенок, 4 комнаты'),
             'hata_four_r': ('four', 0.85, 'redbrick', 'Кирпичный пятистенок (развалины)'),
             'hata_small': ('small', 0.3, 'green', 'Маленькая хатка'),
             'hata_long': ('long', 0.2, 'white', 'Длинный дом с хлевом'),
             'hata_twostory': ('twostory', 0.1, 'redbrick', 'Двухэтажный кирпичный дом'),
             'hata_twostory_r': ('twostory', 0.6, 'silicate', 'Двухэтажный дом из белого кирпича (заброшен)'),
             'hata_attic': ('attic', 0.1, 'blue', 'Дом с жилым чердаком (мансардой)'),
             'hata_dacha': ('dacha', 0.2, 'green', 'Дачный домик с открытой террасой'),
             'hata_duplex': ('duplex', 0.3, 'yellow', 'Дом на две семьи, два входа'),
             'hata_shop': ('shop', 0.3, 'shop', 'Сельмаг: торговый зал и подсобка'),
             'hata_office': ('office', 0.4, 'office', 'Контора колхоза: коридор и кабинеты'),
             'hata_banya': ('banya', 0.2, 'banya', 'Баня: предбанник и парилка')}
    for nm, (kind, ru, look, title) in (HATAS.items() if HATA else []):
        add(nm, hata(sum(map(ord, nm)) * 7, kind, ru, look), title, 0)
    if HATA:
        add('panel_blue', panelka(31, 'blue', 5, ruin=.25), 'Хрущёвка из синих панелей, 5 этажей', 0)
        add('panel_green', panelka(32, 'green', 4, 21, 12, (6, 14), 'sbm:okno_2', True, .15), 'Панельный дом из зелёных панелей, 4 этажа', 0)
        add('panel_green_r', panelka(33, 'green', 5, 24, 12, (7, 16), 'sbm:oknotemnoe', True, .8), 'Зелёная панелька (полуразрушена)', 0)
    if HATA:
        import pripyat
        for nm, (fn, title) in pripyat.BUILDINGS.items(): add(nm, fn(), title, 0)
    add('shed', shed(5), 'Сарай', 0)
    add('outhouse', outhouse(), 'Туалет во дворе', 0)
    add('well', well(), 'Колодец', 0)
    add('village_8', village(11, 4), 'Деревня (8 дворов)', 2, 'Улица, дворы с избами, сараями, огородами, колодец, столбы')
    add('village_4', village(23, 2), 'Хутор (4 двора)', 2)
    os.makedirs(os.path.join(out, 'data', 'stalbuilder'), exist_ok=True)
    json.dump(cat, open(os.path.join(out, 'data', 'stalbuilder', 'stalbuilder_catalog.json'), 'w'), ensure_ascii=False, indent=1)
