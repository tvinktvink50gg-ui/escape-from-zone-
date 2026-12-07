"""Сдвиг мира по X на целое число регионов: region/entities/poi.  python3 shift.py <src world> <dst dir> <dRegX>"""
import struct, zlib, gzip, os, sys

# ---- NBT без потерь: значения как (тип, значение) ----
def rs(b, i):
    n = struct.unpack_from('>H', b, i)[0]; return b[i+2:i+2+n].decode('utf-8', 'surrogateescape'), i+2+n
FMT = {1: '>b', 2: '>h', 3: '>i', 4: '>q', 5: '>f', 6: '>d'}
def rp(b, i, t):
    if t in FMT: f = FMT[t]; return struct.unpack_from(f, b, i)[0], i + struct.calcsize(f)
    if t == 7: n = struct.unpack_from('>i', b, i)[0]; return b[i+4:i+4+n], i+4+n
    if t == 8: return rs(b, i)
    if t == 9:
        et, n = struct.unpack_from('>bi', b, i); i += 5; out = []
        for _ in range(n): v, i = rp(b, i, et); out.append(v)
        return (et, out), i
    if t == 10:
        d = {}
        while True:
            tt = b[i]; i += 1
            if tt == 0: return d, i
            k, i = rs(b, i); v, i = rp(b, i, tt); d[k] = (tt, v)
    if t == 11: n = struct.unpack_from('>i', b, i)[0]; return list(struct.unpack_from('>%di' % n, b, i+4)), i+4+4*n
    if t == 12: n = struct.unpack_from('>i', b, i)[0]; return list(struct.unpack_from('>%dq' % n, b, i+4)), i+4+8*n
    raise ValueError(t)
def ws(s): e = s.encode('utf-8', 'surrogateescape'); return struct.pack('>H', len(e)) + e
def wp(t, v):
    if t in FMT: return struct.pack(FMT[t], v)
    if t == 7: return struct.pack('>i', len(v)) + v
    if t == 8: return ws(v)
    if t == 9: et, l = v; return struct.pack('>bi', et if l else 0, len(l)) + b''.join(wp(et, x) for x in l)
    if t == 10: return b''.join(bytes([tt]) + ws(k) + wp(tt, x) for k, (tt, x) in v.items()) + b'\0'
    if t == 11: return struct.pack('>i', len(v)) + struct.pack('>%di' % len(v), *v)
    if t == 12: return struct.pack('>i', len(v)) + struct.pack('>%dq' % len(v), *v)
def load(b): assert b[0] == 10; _, i = rs(b, 1); v, _ = rp(b, i, 10); return v
def dump(v): return b'\x0a' + ws('') + wp(10, v)

DB = 0; DC = 0; DS = 0  # DS — подъём в секциях (по 16 блоков)
def addi(c, k, d):
    if k in c: t, v = c[k]; c[k] = (t, v + d)
def shift_entity(e):
    if 'Pos' in e: t, (et, l) = e['Pos']; l[0] += DB; l[1] += DS * 16
    addi(e, 'TileY', DS * 16)
    for k in ('TileX', 'BoundX', 'HomePosX', 'APX', 'AX'): addi(e, k, DB)
    for k in ('Passengers',):
        if k in e: [shift_entity(x) for x in e[k][1][1]]
def fix_chunk(kind, c):
    if kind == 'region':
        addi(c, 'xPos', DC)
        for k in ('block_entities', 'block_ticks', 'fluid_ticks'):
            if k in c:
                for be in c[k][1][1]: addi(be, 'x', DB); addi(be, 'y', DS * 16)
        if DS:
            et, secs = c['sections'][1]; byY = {}
            for sc in secs:
                y = sc['Y'][1] + DS
                for k in ('SkyLight', 'BlockLight'): sc.pop(k, None)
                if y <= 19: sc['Y'] = (1, y); byY[y] = sc
            bio = min(byY.items())[1].get('biomes') if byY else None
            for y in range(-4, -4 + DS):   # под поднятым участком — камень
                sc = {'Y': (1, y), 'block_states': (10, {'palette': (9, (10, [{'Name': (8, 'minecraft:stone')}]))})}
                if bio: sc['biomes'] = bio
                byY[y] = sc
            c['sections'] = (9, (10, [byY[y] for y in sorted(byY)]))
            for k in ('Heightmaps', 'blending_data'): c.pop(k, None)
            if 'PostProcessing' in c: c['PostProcessing'] = (9, (9, [(0, []) for _ in range(24)]))
            c['isLightOn'] = (1, 0)
        if 'structures' in c: c['structures'] = (10, {'References': (10, {}), 'starts': (10, {})})
    elif kind == 'entities':
        if 'Position' in c: c['Position'][1][0] += DC
        if 'Entities' in c:
            for e in c['Entities'][1][1]: shift_entity(e)
    elif kind == 'poi':
        if 'Sections' in c:
            for _, (t, sec) in c['Sections'][1].items():
                if 'Records' in sec:
                    for r in sec['Records'][1][1]: r['pos'][1][0] += DB; r['pos'][1][1] += DS * 16
            if DS: c['Sections'] = (10, {str(int(k) + DS): v for k, v in c['Sections'][1].items() if int(k) + DS <= 19})
    return c

def do_region(src, dst, kind):
    data = open(src, 'rb').read()
    if len(data) < 8192: return 0
    out = bytearray(8192); out[4096:8192] = data[4096:8192]; n = 0
    for idx in range(1024):
        off, cnt = struct.unpack('>I', b'\0' + data[idx*4:idx*4+3])[0], data[idx*4+3]
        if off == 0: continue
        ln, comp = struct.unpack_from('>Ib', data, off*4096)
        raw = data[off*4096+5: off*4096+4+ln]
        nb = zlib.decompress(raw) if comp == 2 else gzip.decompress(raw)
        c = fix_chunk(kind, load(nb))
        body = zlib.compress(dump(c)); blob = struct.pack('>Ib', len(body)+1, 2) + body
        blob += b'\0' * (-len(blob) % 4096); pos = len(out) // 4096
        out[idx*4:idx*4+4] = struct.pack('>I', (pos << 8) | (len(blob) // 4096)); out += blob; n += 1
    open(dst, 'wb').write(out); return n

if __name__ == '__main__':
    src, dst, dr = sys.argv[1], sys.argv[2], int(sys.argv[3]); DS = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    DC = dr * 32; DB = DC * 16
    for kind in ('region', 'entities', 'poi'):
        sd = os.path.join(src, kind)
        if not os.path.isdir(sd): continue
        os.makedirs(os.path.join(dst, kind), exist_ok=True)
        for f in sorted(os.listdir(sd)):
            p = f.split('.'); x, z = int(p[1]), int(p[2])
            n = do_region(os.path.join(sd, f), os.path.join(dst, kind, f'r.{x+dr}.{z}.mca'), kind)
            print(kind, f, '->', f'r.{x+dr}.{z}.mca', n)
