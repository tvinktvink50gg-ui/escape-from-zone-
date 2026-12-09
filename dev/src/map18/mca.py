"""Правка готовых регионов на месте: чтение/запись блоков, высоты, блок-сущности."""
import os, struct, zlib, gzip, math, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from shift import load, dump

MINY = -64

def _unpack(data, bits, n=4096):
    a = np.array(data, dtype=np.int64).view(np.uint64)
    per = 64 // bits; mask = np.uint64((1 << bits) - 1)
    out = np.empty((len(a), per), dtype=np.uint64)
    for k in range(per): out[:, k] = (a >> np.uint64(k * bits)) & mask
    return out.reshape(-1)[:n].astype(np.int32)

def _pack(vals, bits):
    per = 64 // bits; n = len(vals); m = -(-n // per)
    v = np.zeros(m * per, dtype=np.uint64); v[:n] = vals
    v = v.reshape(m, per); out = np.zeros(m, dtype=np.uint64)
    for k in range(per): out |= v[:, k] << np.uint64(k * bits)
    return out.view(np.int64).tolist()

def skey(p):
    n = p['Name'][1]; pr = p.get('Properties')
    if not pr: return n
    return n + '[' + ','.join('%s=%s' % (k, v[1]) for k, v in sorted(pr[1].items())) + ']'

def mkpal(key):
    if '[' not in key: return {'Name': (8, key)}
    n, rest = key[:-1].split('[', 1)
    return {'Name': (8, n), 'Properties': (10, {k: (8, v) for k, v in (s.split('=') for s in rest.split(','))})}

class Sec:
    def __init__(s, nbt):
        s.nbt = nbt; bs = nbt['block_states'][1]
        s.pal = [skey(p) for p in bs['palette'][1][1]]
        n = len(s.pal)
        if n == 1: s.idx = np.zeros(4096, np.int32)
        else: s.idx = _unpack(bs['data'][1], max(4, math.ceil(math.log2(n))))
        s.dirty = False
    def get(s, x, y, z): return s.pal[s.idx[(y << 8) | (z << 4) | x]]
    def set(s, x, y, z, key):
        try: i = s.pal.index(key)
        except ValueError: i = len(s.pal); s.pal.append(key)
        s.idx[(y << 8) | (z << 4) | x] = i; s.dirty = True
    def save(s):
        if not s.dirty: return
        used = sorted(set(s.idx.tolist())); remap = np.zeros(len(s.pal), np.int32)
        for j, i in enumerate(used): remap[i] = j
        pal = [s.pal[i] for i in used]; idx = remap[s.idx]
        bs = s.nbt['block_states'][1]
        bs['palette'] = (9, (10, [mkpal(k) for k in pal]))
        if len(pal) == 1: bs.pop('data', None)
        else: bs['data'] = (12, _pack(idx, max(4, math.ceil(math.log2(len(pal))))))

class Chunk:
    def __init__(s, nbt):
        s.nbt = nbt; s.secs = {}; s.dirty = False
        for sec in nbt.get('sections', (9, (10, [])))[1][1]:
            if 'block_states' in sec: s.secs[sec['Y'][1]] = sec
        s.cache = {}
        hm = nbt.get('Heightmaps', (10, {}))[1].get('MOTION_BLOCKING_NO_LEAVES')
        s.hm = _unpack(hm[1], 9, 256) if hm else None
    def sec(s, sy):
        if sy not in s.cache:
            if sy not in s.secs: return None
            s.cache[sy] = Sec(s.secs[sy])
        return s.cache[sy]
    def get(s, x, y, z):
        c = s.sec(y >> 4); return c.get(x & 15, y & 15, z & 15) if c else 'minecraft:air'
    def set(s, x, y, z, key):
        c = s.sec(y >> 4)
        if c: c.set(x & 15, y & 15, z & 15, key); s.dirty = True
    def top(s, x, z):
        if s.hm is not None: return int(s.hm[(z & 15) * 16 + (x & 15)]) - 1 + MINY
        for sy in sorted(s.secs, reverse=True):
            c = s.sec(sy)
            if c.pal == ['minecraft:air']: continue
            for y in range(15, -1, -1):
                b = c.get(x & 15, y, z & 15)
                if b != 'minecraft:air' and 'leaves' not in b: return sy * 16 + y
        return None
    def add_be(s, be):
        t, l = s.nbt.get('block_entities', (9, (10, [])))[1]
        l = [b for b in l if not (b['x'][1] == be['x'][1] and b['y'][1] == be['y'][1] and b['z'][1] == be['z'][1])]
        l.append(be); s.nbt['block_entities'] = (9, (10, l)); s.dirty = True
    def save(s):
        for c in s.cache.values(): c.save()

class Region:
    def __init__(s, path):
        s.path = path; s.data = open(path, 'rb').read(); s.ch = {}
    def chunk(s, i):
        if i not in s.ch:
            d = s.data; off = struct.unpack('>I', b'\0' + d[i*4:i*4+3])[0]
            if off == 0 or len(d) < 8192: s.ch[i] = None
            else:
                ln, comp = struct.unpack_from('>Ib', d, off*4096); raw = d[off*4096+5: off*4096+4+ln]
                s.ch[i] = Chunk(load(zlib.decompress(raw) if comp == 2 else gzip.decompress(raw)))
        return s.ch[i]
    def write(s, dst):
        d = s.data; out = bytearray(8192); out[4096:8192] = d[4096:8192]
        for i in range(1024):
            c = s.ch.get(i); off = struct.unpack('>I', b'\0' + d[i*4:i*4+3])[0]
            if off == 0: continue
            if c is not None and c.dirty:
                c.save(); body = zlib.compress(dump(c.nbt)); blob = struct.pack('>Ib', len(body)+1, 2) + body
                blob += b'\0' * (-len(blob) % 4096)
            else:
                cnt = d[i*4+3]; blob = d[off*4096: (off+cnt)*4096]
            pos = len(out) // 4096
            out[i*4:i*4+4] = struct.pack('>I', (pos << 8) | (len(blob) // 4096)); out += blob
        open(dst, 'wb').write(out)

class World:
    def __init__(s, rdir):
        s.rdir = rdir; s.reg = {}
    def region(s, rx, rz):
        k = (rx, rz)
        if k not in s.reg:
            p = os.path.join(s.rdir, 'r.%d.%d.mca' % k)
            s.reg[k] = Region(p) if os.path.exists(p) and os.path.getsize(p) >= 8192 else None
        return s.reg[k]
    def chunk(s, x, z):
        r = s.region(x >> 9, z >> 9)
        return r.chunk(((z >> 4) & 31) * 32 + ((x >> 4) & 31)) if r else None
    def get(s, x, y, z):
        c = s.chunk(x, z); return c.get(x, y, z) if c else None
    def set(s, x, y, z, key):
        c = s.chunk(x, z)
        if c: c.set(x, y, z, key)
        return c is not None
    def top(s, x, z):
        c = s.chunk(x, z); return c.top(x, z) if c else None
    def write(s, odir):
        os.makedirs(odir, exist_ok=True); n = 0
        for k, r in s.reg.items():
            if r and any(c is not None and c.dirty for c in r.ch.values()):
                r.write(os.path.join(odir, os.path.basename(r.path))); n += 1
        return n
