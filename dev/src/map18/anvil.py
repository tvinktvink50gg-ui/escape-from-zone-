import struct, zlib, os, time
import numpy as np
from nbt2 import dumps, L, Byte, Long, LongArr

class Region:
    def __init__(s, path): s.path = path; s.chunks = {}
    def put(s, cx, cz, nbt_bytes):
        s.chunks[(cx & 31, cz & 31)] = zlib.compress(nbt_bytes, 6)
    def save(s):
        loc = bytearray(4096); ts = bytearray(4096); body = bytearray(); sector = 2
        now = int(time.time())
        for (x, z), data in sorted(s.chunks.items()):
            blob = struct.pack('>IB', len(data) + 1, 2) + data
            pad = (-len(blob)) % 4096; blob += b'\0' * pad
            n = len(blob) // 4096
            i = 4 * (x + z * 32)
            loc[i:i+4] = struct.pack('>I', (sector << 8) | n)
            ts[i:i+4] = struct.pack('>I', now)
            body += blob; sector += n
        with open(s.path, 'wb') as f: f.write(loc + ts + body)

def pack(indices, bits):
    """упаковка индексов палитры в long[] (формат 1.16+: без переноса между long)"""
    per = 64 // bits
    n = len(indices); m = (n + per - 1) // per
    arr = np.zeros(m * per, dtype=np.uint64); arr[:n] = indices.astype(np.uint64)
    arr = arr.reshape(m, per)
    shifts = (np.arange(per, dtype=np.uint64) * np.uint64(bits))
    longs = np.bitwise_or.reduce(arr << shifts, axis=1)
    return LongArr(longs.view(np.int64).tolist())

def section_nbt(y, ids, states, biome):
    """ids: (16,16,16) [y,z,x] индексы глобального реестра"""
    flat = ids.reshape(-1)
    uniq, inv = np.unique(flat, return_inverse=True)
    pal = L(10)
    for u in uniq:
        name, props = states[u]
        e = {'Name': name}
        if props: e['Properties'] = {k: v for k, v in props}
        pal.append(e)
    bs = {'palette': pal}
    if len(uniq) > 1:
        bits = max(4, int(np.ceil(np.log2(len(uniq)))))
        bs['data'] = pack(inv, bits)
    return {'Y': Byte(y), 'block_states': bs, 'biomes': {'palette': L(8, [biome])}}

def chunk_nbt(cx, cz, sections, bes=None):
    return dumps({'DataVersion': 3465, 'xPos': cx, 'zPos': cz, 'yPos': -4, 'Status': 'minecraft:full',
                  'LastUpdate': Long(0), 'InhabitedTime': Long(0), 'isLightOn': Byte(0),
                  'sections': L(10, sections), 'block_entities': L(10, bes or []), 'block_ticks': L(10), 'fluid_ticks': L(10),
                  'structures': {'References': {}, 'starts': {}}, 'PostProcessing': L(9, [L(2) for _ in range(24)])})
