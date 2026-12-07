"""Ядро генератора карты 1800×1800 (этап 1): реестр блоков, шум, хранилище мира.
Локальные координаты 0..N-1, мировые = локальные + OFF (участок = регионы -2..1)."""
import numpy as np, random
from collections import defaultdict
N = 2048
OFF = -1024                      # мировая X/Z = локальная + OFF
CORE0, CORE1 = 124, 1924         # детальная карта 1800×1800 (мир -900..899)
YMIN, YMAX = -64, 160
FLAT = -61                       # уровень суперплоского мира снаружи

class Reg:
    def __init__(s): s.ids = {}; s.states = []; s.id('minecraft:air')
    def id(s, name, **p):
        if ':' not in name: name = 'minecraft:' + name
        k = (name, tuple(sorted((a, str(b).lower()) for a, b in p.items())))
        if k not in s.ids: s.ids[k] = len(s.states); s.states.append(k)
        return s.ids[k]
    def key(s, name, props):
        if ':' not in name: name = 'minecraft:' + name
        k = (name, tuple(props))
        if k not in s.ids: s.ids[k] = len(s.states); s.states.append(k)
        return s.ids[k]
R = Reg()
OPP = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}
AIR = 0

def noise2(seed, scale, n=N):
    rng = np.random.default_rng(seed)
    g = int(n / scale) + 3
    grid = rng.random((g, g))
    c = np.arange(n) / scale
    i = c.astype(int); f = c - i; f = f * f * (3 - 2 * f)
    a = grid[i][:, i]; b = grid[i + 1][:, i]; cc = grid[i][:, i + 1]; d = grid[i + 1][:, i + 1]
    fz = f[:, None]; fx = f[None, :]
    return (a * (1 - fz) + b * fz) * (1 - fx) + (cc * (1 - fz) + d * fz) * fx

def fbm(seed, scale, oct=4):
    t = 0; amp = 1; s = 0
    for o in range(oct):
        t += noise2(seed + o * 101, max(2, scale / (2 ** o))) * amp; s += amp; amp *= 0.5
    return t / s

def L(v): return int(v) - OFF      # мир -> локально

class World:
    def __init__(s, seed=18):
        s.r = random.Random(seed)
        s.H = np.zeros((N, N), np.float32)                         # [z,x]
        s.surf = np.full((N, N), R.id('grass_block', snowy='false'), np.int32)
        s.sub = np.full((N, N), R.id('dirt'), np.int32)
        s.cover = np.zeros((N, N), np.int32); s.cover2 = np.zeros((N, N), np.int32)
        s.water = np.full((N, N), -999, np.int16)                  # уровень воды, -999 — нет
        s.occ = np.zeros((N, N), np.uint8)    # 1 дорога 2 постройка 3 вода 4 поле 5 резерв 6 мост
        s.biome = np.zeros((N, N), np.uint8)  # 0 plains 1 forest 2 river 3 taiga 4 meadow
        s.sparse = defaultdict(dict)
        s.bes = defaultdict(list)                  # блок-сущности (таблички) по чанкам
    def setb(s, x, y, z, sid):
        if 0 <= x < N and 0 <= z < N and YMIN <= y < YMAX: s.sparse[(x >> 4, z >> 4)][(x, y, z)] = sid
    def set(s, x, y, z, name, **p): s.setb(x, y, z, R.id(name, **p))
    def get(s, x, y, z): return s.sparse.get((x >> 4, z >> 4), {}).get((x, y, z))
    def h(s, x, z): return int(round(float(s.H[z, x])))

    def place(s, w, ox, oz, base, rot=0, occ=2):
        """поставить постройку из builds (W.b) в локальные ox,oz; rot=2 — поворот на 180°"""
        xs = [k[0] for k in w.b]; zs = [k[2] for k in w.b]
        mx, Mx, mz, Mz = min(xs), max(xs), min(zs), max(zs)
        for (x, y, z), (name, props) in w.b.items():
            p = dict(props)
            if rot == 2:
                x, z = Mx - (x - mx), Mz - (z - mz)
                if 'facing' in p and p['facing'] in OPP: p['facing'] = OPP[p['facing']]
                if 'hinge' in p: pass
                sw = {}
                for a, b in (('north', 'south'), ('south', 'north'), ('east', 'west'), ('west', 'east')):
                    if a in p: sw[b] = p[a]
                for a in ('north', 'south', 'east', 'west'): p.pop(a, None)
                p.update(sw)
            x -= mx; z -= mz
            s.setb(ox + x, base + y, oz + z, R.key(name, sorted(p.items())))
        Wd, Dd = Mx - mx + 1, Mz - mz + 1
        s.occ[max(0, oz):oz + Dd, max(0, ox):ox + Wd] = occ
        s.cover[max(0, oz):oz + Dd, max(0, ox):ox + Wd] = 0; s.cover2[max(0, oz):oz + Dd, max(0, ox):ox + Wd] = 0
        return Wd, Dd
    def size_of(s, w):
        xs = [k[0] for k in w.b]; zs = [k[2] for k in w.b]
        return max(xs) - min(xs) + 1, max(zs) - min(zs) + 1

    def sign(s, x, y, z, lines, facing=None, rotation=0, wood='dark_oak', color='black', glow=False):
        """табличка: facing — настенная (north/south/east/west), иначе стоячая с rotation 0..15 (0 — текст на юг)"""
        import json
        from nbt2 import L as NL, Byte
        if facing: s.set(x, y, z, wood + '_wall_sign', facing=facing)
        else: s.set(x, y, z, wood + '_sign', rotation=rotation)
        msgs = [json.dumps({'text': t}, ensure_ascii=False) for t in (list(lines) + ['', '', '', ''])[:4]]
        txt = {'messages': NL(8, msgs), 'color': color, 'has_glowing_text': Byte(1 if glow else 0)}
        blank = {'messages': NL(8, ['{"text":""}'] * 4), 'color': 'black', 'has_glowing_text': Byte(0)}
        s.bes[(x >> 4, z >> 4)].append({'id': 'minecraft:sign', 'x': x + OFF, 'y': y, 'z': z + OFF, 'keepPacked': Byte(0),
                                        'is_waxed': Byte(1), 'front_text': txt, 'back_text': blank})
