"""Убирает блоки из мира (заменяет на воздух). python3 strip.py <out dir> <prefix,prefix> <region files...>"""
import os, struct, sys, zlib, gzip, math
sys.path.insert(0, os.path.dirname(__file__)); from shift import load, dump

def unpack(data, bits, n=4096):
    per = 64 // bits; mask = (1 << bits) - 1; out = []
    for v in data:
        v &= (1 << 64) - 1
        for k in range(per):
            if len(out) == n: break
            out.append((v >> (k * bits)) & mask)
    return out
def pack(vals, bits):
    per = 64 // bits; out = []
    for i in range(0, len(vals), per):
        v = 0
        for k, x in enumerate(vals[i:i + per]): v |= x << (k * bits)
        if v >= 1 << 63: v -= 1 << 64
        out.append(v)
    return out

def fix_section(sec, bad):
    bs = sec.get('block_states')
    if not bs: return 0
    pal = bs[1]['palette'][1][1]
    hit = [i for i, p in enumerate(pal) if p['Name'][1].startswith(bad)]
    if not hit: return 0
    n = len(pal); bits = max(4, math.ceil(math.log2(n))) if n > 1 else 0
    idx = unpack(bs[1]['data'][1], bits) if bits else [0] * 4096
    air = next((i for i, p in enumerate(pal) if p['Name'][1] == 'minecraft:air'), None)
    newpal = []; remap = {}
    for i, p in enumerate(pal):
        if i in hit: continue
        remap[i] = len(newpal); newpal.append(p)
    if air is None: air_new = len(newpal); newpal.append({'Name': (8, 'minecraft:air')})
    else: air_new = remap[air]
    for i in hit: remap[i] = air_new
    vals = [remap[v] for v in idx]; cnt = sum(1 for v in idx if v in hit)
    bs[1]['palette'] = (9, (10, newpal))
    if len(newpal) == 1: bs[1].pop('data', None)
    else:
        nb = max(4, math.ceil(math.log2(len(newpal)))); bs[1]['data'] = (12, pack(vals, nb))
    return cnt

def run(src, dst, bad):
    data = open(src, 'rb').read()
    if len(data) < 8192: return 0
    out = bytearray(8192); out[4096:8192] = data[4096:8192]; total = 0
    for idx in range(1024):
        off = struct.unpack('>I', b'\0' + data[idx*4:idx*4+3])[0]
        if off == 0: continue
        ln, comp = struct.unpack_from('>Ib', data, off*4096)
        raw = data[off*4096+5: off*4096+4+ln]
        c = load(zlib.decompress(raw) if comp == 2 else gzip.decompress(raw))
        for sec in c.get('sections', (9, (10, [])))[1][1]: total += fix_section(sec, bad)
        if 'block_entities' in c:
            et, l = c['block_entities'][1]
            c['block_entities'] = (9, (et, [b for b in l if not b.get('id', (8, ''))[1].startswith(bad)]))
        body = zlib.compress(dump(c)); blob = struct.pack('>Ib', len(body)+1, 2) + body
        blob += b'\0' * (-len(blob) % 4096); pos = len(out) // 4096
        out[idx*4:idx*4+4] = struct.pack('>I', (pos << 8) | (len(blob) // 4096)); out += blob
    if total: open(dst, 'wb').write(out)
    return total

if __name__ == '__main__':
    od, bad = sys.argv[1], tuple(sys.argv[2].split(',')); os.makedirs(od, exist_ok=True); s = 0
    for f in sys.argv[3:]:
        n = run(f, os.path.join(od, os.path.basename(f)), bad); s += n
        if n: print(os.path.basename(f), n)
    print('всего убрано блоков:', s)
