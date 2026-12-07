import numpy as np, math, random
from collections import defaultdict
N = 1500
YMIN, YMAX = -64, 160
OPP = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}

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
AIR = 0

def noise2(seed, scale, n=N):
    """гладкий value-noise 0..1"""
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
        t += noise2(seed + o * 101, scale / (2 ** o)) * amp; s += amp; amp *= 0.5
    return t / s

class World:
    def __init__(s, seed=7):
        s.r = random.Random(seed)
        h = 64 + (fbm(seed, 260) - 0.5) * 16 + (fbm(seed + 9, 70, 3) - 0.5) * 5
        s.H = h.astype(np.float32)                      # [z,x]
        s.surf = np.full((N, N), R.id('grass_block', snowy='false'), np.int32)
        s.sub = np.full((N, N), R.id('dirt'), np.int32)
        s.cover = np.zeros((N, N), np.int32)            # растение сверху
        s.cover2 = np.zeros((N, N), np.int32)           # верхняя половина высокого растения
        s.water = np.zeros((N, N), np.int16)            # уровень воды (0 — нет)
        s.occ = np.zeros((N, N), np.uint8)              # 1 дорога 2 постройка 3 вода 4 поле 5 площадь
        s.biome = np.zeros((N, N), np.uint8)            # 0 plains 1 forest 2 river
        s.sparse = defaultdict(dict)                    # (cx,cz) -> {(x,y,z): id}
    # ---------------------------------------------------------------- блоки
    def setb(s, x, y, z, sid):
        if 0 <= x < N and 0 <= z < N and YMIN <= y < YMAX:
            s.sparse[(x >> 4, z >> 4)][(x, y, z)] = sid
    def set(s, x, y, z, name, **p): s.setb(x, y, z, R.id(name, **p))
    def get(s, x, y, z):
        return s.sparse.get((x >> 4, z >> 4), {}).get((x, y, z))
    def h(s, x, z): return int(round(s.H[z, x]))
    # ---------------------------------------------------------------- рельеф
    def flatten(s, x0, z0, x1, z1, y, margin=6, occ=None):
        x0 = max(0, x0); z0 = max(0, z0); x1 = min(N - 1, x1); z1 = min(N - 1, z1)
        X0, Z0, X1, Z1 = max(0, x0 - margin), max(0, z0 - margin), min(N - 1, x1 + margin), min(N - 1, z1 + margin)
        zz, xx = np.mgrid[Z0:Z1 + 1, X0:X1 + 1]
        dx = np.maximum(0, np.maximum(x0 - xx, xx - x1)); dz = np.maximum(0, np.maximum(z0 - zz, zz - z1))
        d = np.sqrt(dx * dx + dz * dz)
        t = np.clip(1 - d / max(1, margin), 0, 1); t = t * t * (3 - 2 * t)
        s.H[Z0:Z1 + 1, X0:X1 + 1] = s.H[Z0:Z1 + 1, X0:X1 + 1] * (1 - t) + y * t
        if occ: s.occ[z0:z1 + 1, x0:x1 + 1] = occ
    def place(s, w, ox, oz, base, rot=0, occ=2, clear_cover=True):
        """поставить постройку (World из builds) с поворотом rot (0 или 2 = 180°)"""
        xs = [k[0] for k in w.b]; zs = [k[2] for k in w.b]
        mx, Mx, mz, Mz = min(xs), max(xs), min(zs), max(zs)
        for (x, y, z), (name, props) in w.b.items():
            p = dict(props)
            if rot == 2:
                x, z = Mx - (x - mx), Mz - (z - mz)
                for k in ('facing',):
                    if k in p and p[k] in OPP: p[k] = OPP[p[k]]
                for k, v in list(p.items()):
                    if k in ('north', 'south', 'east', 'west'): pass
                if 'north' in p or 'south' in p:
                    n_, s_ = p.get('north'), p.get('south'); e_, w_ = p.get('east'), p.get('west')
                    if n_ is not None or s_ is not None:
                        if s_ is not None: p['north'] = s_
                        else: p.pop('north', None)
                        if n_ is not None: p['south'] = n_
                        else: p.pop('south', None)
                    if e_ is not None or w_ is not None:
                        if w_ is not None: p['east'] = w_
                        else: p.pop('east', None)
                        if e_ is not None: p['west'] = e_
                        else: p.pop('west', None)
                x -= mx; z -= mz
            else:
                x -= mx; z -= mz
            wx, wz = ox + x, oz + z
            s.setb(wx, base + y, wz, R.key(name, sorted(p.items())))
        W_, D_ = Mx - mx + 1, Mz - mz + 1
        s.occ[max(0,oz):oz + D_, max(0,ox):ox + W_] = occ
        if clear_cover: s.cover[max(0,oz):oz + D_, max(0,ox):ox + W_] = 0; s.cover2[max(0,oz):oz + D_, max(0,ox):ox + W_] = 0
        return W_, D_
    def size_of(s, w):
        xs = [k[0] for k in w.b]; zs = [k[2] for k in w.b]
        return max(xs) - min(xs) + 1, max(zs) - min(zs) + 1
