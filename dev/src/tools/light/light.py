"""light.py <папка region> <файл света .gz> — кладёт в готовую карту свет и карты высот, посчитанные игрой (lt/Light.java), чтобы их не считать у каждого игрока при первом пролёте. Крайний ряд чанков пропускается: там свет зависит от соседей."""
import sys, gzip, struct, zlib, glob, os, io
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../map18'))
import nbt2; from nbt2 import Byte, LongArr
reg, f = sys.argv[1:3]; b = gzip.open(f).read(); i = 0; D = {}
while i < len(b):
    x, z, n = struct.unpack('>iiB', b[i:i + 9]); i += 9; H = {}; S = {}
    for _ in range(n): k = struct.unpack('>H', b[i:i + 2])[0]; name = b[i + 2:i + 2 + k].decode(); i += 2 + k; m = struct.unpack('>i', b[i:i + 4])[0]; H[name] = LongArr(struct.unpack('>%dq' % m, b[i + 4:i + 4 + 8 * m])); i += 4 + 8 * m
    for y in range(-5, 21):
        t = b[i]; i += 1
        for q, name in ((1, 'BlockLight'), (2, 'SkyLight')):
            if t & q: S.setdefault(y, {})[name] = ('BA', b[i:i + 2048]); i += 2048
    D[(x, z)] = (H, S)
X = [k[0] for k in D]; Z = [k[1] for k in D]; x0, x1, z0, z1 = min(X), max(X), min(Z), max(Z); done = bad = 0; s0 = s1 = 0
def top(H, x, z):      # высота из упакованной карты высот: 9 бит, 7 чисел в long
    k = z * 16 + x; return (H[k // 7] >> (k % 7 * 9) & 511) - 64
for p in sorted(glob.glob(reg + '/r.*.mca')):
    a = open(p, 'rb').read(); rx, rz = map(int, os.path.basename(p).split('.')[1:3]); loc = bytearray(4096); ts = bytearray(a[4096:8192]); body = []; sec = 2; s0 += len(a)
    for k in range(1024):
        o = struct.unpack('>I', a[4 * k:4 * k + 4])[0]
        if not o: continue
        o = (o >> 8) * 4096; n = struct.unpack('>I', a[o:o + 4])[0]; data = a[o + 5:o + 4 + n]; cx, cz = rx * 32 + k % 32, rz * 32 + k // 32
        if (cx, cz) in D and x0 < cx < x1 and z0 < cz < z1:
            c = nbt2.loads(zlib.decompress(data)); assert (c['xPos'], c['zPos']) == (cx, cz); H, S = D[(cx, cz)]; by = {int(s['Y']): s for s in c['sections']}
            # сверка: карта в мире — та же, что здесь
            t = top(H['WORLD_SURFACE'], 8, 8); q = by.get((t - 1) >> 4); ok = False
            if q: P = q['block_states']['palette']; j = ((t - 1 & 15) * 256 + 8 * 16 + 8); bits = max(4, (len(P) - 1).bit_length()); per = 64 // bits; ok = P[(q['block_states']['data'][j // per] >> (j % per * bits)) & ((1 << bits) - 1) if len(P) > 1 else 0]['Name'] != 'minecraft:air'
            bad += not ok
            for s in c['sections']: s.pop('BlockLight', None); s.pop('SkyLight', None)
            for y, v in S.items():
                if y in by: by[y].update(v)
                else: c['sections'].append({'Y': Byte(y), **v})
            c['sections'].sort(key=lambda s: int(s['Y'])); c['Heightmaps'] = H; c['isLightOn'] = Byte(1); data = zlib.compress(nbt2.dumps(c), 6); done += 1
        blob = struct.pack('>IB', len(data) + 1, 2) + data; blob += b'\0' * (-len(blob) % 4096); n = len(blob) // 4096; loc[4 * k:4 * k + 4] = struct.pack('>I', sec << 8 | n); body.append(blob); sec += n
    out = bytes(loc) + bytes(ts) + b''.join(body); s1 += len(out); open(p + '.tmp', 'wb').write(out); os.replace(p + '.tmp', p)
print(f'свет: чанков {done}, не сошлось {bad}, {s0 / 1e6:.1f} → {s1 / 1e6:.1f} МБ')
assert bad < done * .01, 'свет снят не с этой карты'
