"""Мир карьера: плотный массив блоков 1024×1024×192, вещи staldecor с клетками из самого мода (Geo), запись регионов."""
import sys, os, math, struct, subprocess, random, numpy as np
D = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [D + '/../map18']
from anvil import Region, section_nbt, chunk_nbt
import nbt2; from nbt2 import L, Byte
try: from mapconf import N, NZ, H, RX, RZ, NAME                       # другая карта (zona, lager) подставляет свои размеры и место
except ImportError: N, NZ, H = 1024, 1280, 192; RX, RZ = 12, 0; NAME = 'quarry'      # регионы 12..13 × 0..2 → мир X 6144…7167, Z 0…1279
WD = '/home/claude/w/' + NAME                                             # рабочая папка карты
WX, WZ = RX * 512, RZ * 512
class Reg:
    def __init__(s): s.ids = {}; s.states = []; s.id('air')
    def id(s, name, **p):
        if isinstance(name, (int, np.integer)): name = s.states[int(name)][0]
        if ':' not in name: name = 'minecraft:' + name
        k = (name, tuple(sorted((a, str(b).lower()) for a, b in p.items())))
        if k not in s.ids: s.ids[k] = len(s.states); s.states.append(k)
        return s.ids[k]
R = Reg(); T = lambda n, **p: R.id('staldecor:' + n, **p)
DIRS = ['north', 'east', 'south', 'west']; VEC = dict(north=(0, -1), east=(1, 0), south=(0, 1), west=(-1, 0)); YAW = dict(south=0, east=90, north=180, west=270)
DRES = '/home/claude/w/decor/res'; DOBJ = '/tmp/staldecor_build/obj'
PAD = 256
class Q:
    ox = oz = 0; jb = None
    def shift(s, dx, dz): s.ox, s.oz = dx, dz; s.A = s.F[:, PAD + dz:PAD + dz + NZ, PAD + dx:PAD + dx + N]
    def __init__(s, seed=1): s.F = np.zeros((H, NZ + 2 * PAD, N + 2 * PAD), np.uint16); s.shift(0, 0); s.be = {}; s.r = random.Random(seed); s.soft = {0}; s.j = None; s.cells = {}; s.log = []; s.ent = []
    def b(s, v): return v if isinstance(v, (int, np.integer)) else R.id(v)
    def set(s, x, y, z, v, **p):
        if 0 <= x < N and 0 <= z < NZ and 0 <= y < H: s.A[y, z, x] = R.id(v, **p) if p else s.b(v)
    def get(s, x, y, z): return int(s.A[y, z, x]) if 0 <= x < N and 0 <= z < NZ and 0 <= y < H else 1
    def fill(s, x0, y0, z0, x1, y1, z1, v, **p):
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1)); sh = (y1 - y0 + 1, z1 - z0 + 1, x1 - x0 + 1)
        if isinstance(v, (list, tuple)):
            import terr; b = [s.b(q) for q in v]; zz, xx, yy = [np.arange(a, c + 1) for a, c in ((z0, z1), (x0, x1), (y0, y1))]; F = terr.n5[np.clip(zz, 0, NZ - 1)[None, :, None], np.clip(xx, 0, N - 1)[None, None, :]] * .5 + terr.n6[np.clip(yy * 7 + 40, 0, NZ - 1)[:, None, None], np.clip(xx + zz[:, None], 0, N - 1)[None]] * .5; r_ = np.argsort(np.argsort(terr._pct)) if False else None; q_ = np.quantile(F, np.linspace(0, 1, len(b) + 1)[1:-1]) if F.size > 1 else [2]; v = np.array(b, np.uint16)[np.clip(np.searchsorted(q_, F), 0, len(b) - 1)] if F.size > 1 else np.full(sh, b[0], np.uint16)
        else: v = R.id(v, **p) if p else s.b(v)
        s.A[y0:y1 + 1, z0:z1 + 1, x0:x1 + 1] = v
    def shell(s, x0, y0, z0, x1, y1, z1, v): s.fill(x0, y0, z0, x1, y1, z0, v); s.fill(x0, y0, z1, x1, y1, z1, v); s.fill(x0, y0, z0, x0, y1, z1, v); s.fill(x1, y0, z0, x1, y1, z1, v)
    def door(s, x, y, z, f, name='stalinterior:door_steel', open_=False, hinge='left'): [s.set(x, y + i, z, name, facing=f, half=h, hinge=hinge, open=open_, powered=False) for i, h in enumerate(('lower', 'upper'))]
    # ---- вещи
    def form(s, i, yaw, o, bend=0):
        k = f'{i} {yaw // 5} {o[0]} {o[1]} {o[2]}' + (f' {bend}' if bend else '')
        if k not in s.cells and not os.path.exists(f'{DRES}/assets/staldecor/mesh/{i}.dm'): print('нет вещи', i); s.cells[k] = [(0, 0, 0)]
        if k not in s.cells:
            if s.j is None: s.j = subprocess.Popen(['java', '-Xmx700M', '-cp', f'{DOBJ}:{DRES}', 'ru.tvink.staldecor.Geo'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env={**os.environ, 'JAVA_TOOL_OPTIONS': '', '_JAVA_OPTIONS': ''})
            s.j.stdin.write(k + '\n'); s.j.stdin.flush(); q = s.j.stdout.readline().strip().split('|')[1]; s.cells[k] = [tuple(int(v) for v in c.split(',')) for c in q.split(';') if c]
        return s.cells[k]
    LIGHT = {}
    def free(s, i, x, y, z, yaw=0, o=(0, 0, 0)): return all(s.get(x + a, y + b, z + c) in s.soft for a, b, c in s.form(i, yaw, o))
    def put(s, i, x, y, z, yaw=0, o=(0, 0, 0), strict=False, bend=0, own=None):
        """вещь staldecor; yaw в градусах: 0 — лицом на юг, 90 — восток, 180 — север, 270 — запад; bend — изгиб секции (Geo.Key.b), own — чужие клетки не занимать"""
        yaw = yaw if not isinstance(yaw, str) else YAW[yaw]; yaw %= 360; C = s.form(i, yaw, o, bend)
        if strict and not s.free(i, x, y, z, yaw, o): return False
        if s.get(x, y, z) not in s.soft: s.log.append((i, x + s.ox, y, z + s.oz)); return False
        if not s.LIGHT:
            import json; s.LIGHT.update({e['id']: e.get('light', 0) for e in json.load(open(DRES + '/assets/staldecor/decor.json'))}); s.LIGHT['_'] = 0
        li = s.LIGHT.get(i, 0); top = math.floor(s.top(i) + o[1] / 16 - .05) if li else None; miss = []; lit = False; kv = {'i': i, 'a': Byte(yaw // 5)}
        if any(o): kv['o'] = ('BA', bytes(v & 255 for v in o))
        if bend: kv['b'] = int(bend)
        for a, b, c in C:
            if (a, b, c) == (0, 0, 0): continue
            if own and not own((a, b, c)) or s.get(x + a, y + b, z + c) not in s.soft or not (0 <= y + b < H and 0 <= x + a < N and 0 <= z + c < NZ): miss.append((a & 0xFFFFF) << 40 | (c & 0xFFFFF) << 20 | b & 0xFFFFF); continue
            on = li and b == top; lit |= bool(on); s.A[y + b, z + c, x + a] = R.id('staldecor:decor', light=li if on else 0); s.bent(x + a, y + b, z + c, 'staldecor:decor', c=('BA', bytes(v & 255 for v in (a, b, c))), **kv)
        s.A[y, z, x] = R.id('staldecor:decor', light=li if li and not lit else 0); s.bent(x, y, z, 'staldecor:decor', **kv, **({'m': nbt2.LongArr([v - (1 << 64) if v >> 63 else v for v in miss])} if miss else {})); return True
    _top = {}
    def top(s, i):
        if i not in s._top: b = open(f'{DRES}/assets/staldecor/mesh/{i}.dm', 'rb').read()[8:]; s._top[i] = float(np.frombuffer(b, dtype=[('p', '>f4', 3), ('n', 'V8')])['p'][:, 1].max()) * 1.12
        return s._top[i]
    def bent(s, X_, Y_, Z_, id_, **kv): X_, Z_ = X_ + s.ox, Z_ + s.oz; e = s.be.setdefault((X_ >> 4, Z_ >> 4), {}); s.jb is not None and s.jb.append((X_, Y_, Z_, e.get((X_, Y_, Z_)))); e[(X_, Y_, Z_)] = dict(id=id_, x=X_ + WX, y=Y_, z=Z_ + WZ, keepPacked=Byte(0), **kv)
    def write(s, out, biome):
        os.makedirs(out, exist_ok=True); st = R.id('stone'); dp = np.full((16, 16, 16), R.id('deepslate'), np.uint16); bd = dp.copy(); bd[0] = R.id('bedrock'); regs = {}; dec = R.id('staldecor:decor', light=0)
        for cz in range(NZ // 16):
            for cx in range(N // 16):
                C = s.A[:, cz * 16:cz * 16 + 16, cx * 16:cx * 16 + 16]; b = biome(cx, cz); S = [section_nbt(-4, bd, R.states, b)] + [section_nbt(y, dp, R.states, b) for y in (-3, -2, -1)]; top = int(np.nonzero(C.reshape(H, -1).any(1))[0].max()) if C.any() else 0
                for sy in range(0, top // 16 + 1): S.append(section_nbt(sy, C[sy * 16:sy * 16 + 16], R.states, b))
                be = [v for (x, y, z), v in s.be.get((cx, cz), {}).items()]; k = ((cx >> 5) + RX, (cz >> 5) + RZ); regs.setdefault(k, Region(f'{out}/r.{k[0]}.{k[1]}.mca')).put(cx + RX * 32, cz + RZ * 32, chunk_nbt(cx + RX * 32, cz + RZ * 32, S, be))
        [r.save() for r in regs.values()]
def noise(n, s, o=4, seed=0):
    import cv2; t = np.zeros((n, n), np.float32); a = 1; q = 0; r = np.random.default_rng(seed)
    for i in range(o): k = max(2, int(n / s * 2 ** i) + 2); g = r.random((k + 3, k + 3)).astype(np.float32); c = (np.arange(n) / (s / 2 ** i) + 1).astype(np.float32); X, Y = np.meshgrid(c, c); t += a * cv2.remap(g, X, Y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT); q += a; a *= .5
    return t / q
