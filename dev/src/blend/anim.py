import struct, numpy as np
from blend import Blend

def ptrs(b, ptr, n):
    d = b.data(ptr)
    return list(struct.unpack('<%dQ' % n, d[:8 * n])) if d and n else []

def cstr(b, ptr):
    d = b.data(ptr); return d.split(b'\0')[0].decode() if d else ''

class FC:
    def __init__(self, path, idx, keys, mods): self.path, self.idx, self.keys, self.mods = path, idx, keys, mods

def read_fcurve(b, blk):
    o = blk[5]
    path = cstr(b, b.get(o, 'FCurve', 'rna_path')); idx = b.get(o, 'FCurve', 'array_index')
    n = b.get(o, 'FCurve', 'totvert'); bz = b.deref(b.get(o, 'FCurve', 'bezt'))
    keys = []
    sz = b.tsize['BezTriple']
    if bz:
        for i in range(n):
            bo = bz[5] + i * sz
            vec = b.get(bo, 'BezTriple', 'vec'); ipo = b.get(bo, 'BezTriple', 'ipo')
            keys.append((np.array(vec).reshape(3, 3)[:, :2], ipo))
    mods = []
    lb = b.get(o, 'FCurve', 'modifiers'); p = struct.unpack('<Q', b.d[lb:lb + 8])[0]; seen = set()
    while p and p not in seen:
        seen.add(p); mb = b.deref(p)
        if not mb: break
        t = b.get(mb[5], 'FModifier', 'type'); dp = b.deref(b.get(mb[5], 'FModifier', 'data'))
        md = {'type': t}
        if dp:
            st = b.struct_of(dp)
            md['struct'] = st
            for fld in b.layout.get(st, {}):
                if not fld.startswith('_'):
                    try: md[fld] = b.get(dp[5], st, fld)
                    except Exception: pass
        mods.append(md)
        p = struct.unpack('<Q', b.d[mb[5]:mb[5] + 8])[0]
    return FC(path, idx, keys, mods)

def action_curves(b, act_ptr, slot):
    cand = [x for x in b.by_ptr.get(act_ptr, []) if x[0][:2] == b'AC']
    if not cand: return []
    ab = cand[0]
    b.after = ab[5]
    o = ab[5]
    out = []
    for kd in ptrs(b, b.get(o, 'bAction', 'strip_keyframe_data_array'), b.get(o, 'bAction', 'strip_keyframe_data_array_num')):
        kb = b.deref(kd)
        for cb in ptrs(b, b.get(kb[5], 'ActionStripKeyframeData', 'channelbag_array'), b.get(kb[5], 'ActionStripKeyframeData', 'channelbag_array_num')):
            cbb = b.deref(cb); st = b.struct_of(cbb)
            if b.get(cbb[5], st, 'slot_handle') != slot: continue
            for fp in ptrs(b, b.get(cbb[5], st, 'fcurve_array'), b.get(cbb[5], st, 'fcurve_array_num')):
                out.append(read_fcurve(b, b.deref(fp)))
    return out

def bez_eval(keys, f):
    if not keys: return 0.0
    if f <= keys[0][0][1][0]: return keys[0][0][1][1]
    if f >= keys[-1][0][1][0]: return keys[-1][0][1][1]
    for i in range(len(keys) - 1):
        k0, ip = keys[i]; k1, _ = keys[i + 1]
        if k0[1][0] <= f <= k1[1][0]:
            if ip == 0: return k0[1][1]
            x0, x1 = k0[1][0], k1[1][0]
            if ip == 1 or x1 - x0 < 1e-9: return k0[1][1] + (k1[1][1] - k0[1][1]) * (f - x0) / (x1 - x0)
            P0, P1, P2, P3 = k0[1], k0[2], k1[0], k1[1]
            lo, hi = 0.0, 1.0
            for _ in range(40):
                t = (lo + hi) / 2
                x = (1 - t) ** 3 * P0[0] + 3 * (1 - t) ** 2 * t * P1[0] + 3 * (1 - t) * t * t * P2[0] + t ** 3 * P3[0]
                if x < f: lo = t
                else: hi = t
            t = (lo + hi) / 2
            return (1 - t) ** 3 * P0[1] + 3 * (1 - t) ** 2 * t * P1[1] + 3 * (1 - t) * t * t * P2[1] + t ** 3 * P3[1]
    return keys[-1][0][1][1]

def _n1(x, seed):
    i = np.floor(x); fr = x - i
    def h(k): return (np.sin(k * 127.1 + seed * 311.7) * 43758.5453) % 1.0 * 2 - 1
    u = fr * fr * (3 - 2 * fr)
    return h(i) * (1 - u) + h(i + 1) * u

def fc_eval(fc, f):
    ff = f
    for m in fc.mods:
        if m.get('struct') == 'FMod_Cycles' and fc.keys:
            a, z = fc.keys[0][0][1][0], fc.keys[-1][0][1][0]
            if z > a: ff = a + (f - a) % (z - a)
    v = bez_eval(fc.keys, ff) if fc.keys else 0.0
    for m in fc.mods:
        if m.get('struct') == 'FMod_Noise':
            size = m.get('size', 1) or 1; st = m.get('strength', 1); ph = m.get('phase', 1); off = m.get('offset', 0)
            n = sum(_n1((f - off) / size * (2 ** k) + ph * 13.1, k + hash(fc.path) % 97) / (2 ** k) for k in range(max(1, int(m.get('depth', 0)) + 1)))
            mode = m.get('modification', 0)
            if mode == 0: v += n * st * 0.5          # заменить/добавить — в Blender по умолчанию «Replace»: (noise-0.5)*strength
            elif mode == 1: v += n * st * 0.5
            elif mode == 2: v -= n * st * 0.5
            else: v *= 1 + n * st * 0.5
    return v


def object_curves(b, o):
    if not o['adt']: return []
    b.after = o['off']
    ab = b.deref(o['adt'])
    act = b.get(ab[5], 'AnimData', 'action'); slot = b.get(ab[5], 'AnimData', 'slot_handle')
    return action_curves(b, act, slot)

def scene_range(b):
    sc = [x for x in b.blocks if x[0][:2] == b'SC']
    r = b.get(sc[0][5], 'Scene', 'r')
    return b.get(r, 'RenderData', 'sfra'), b.get(r, 'RenderData', 'efra'), b.get(r, 'RenderData', 'frs_sec')


import math
def driver_curves(b, o):
    """Драйверы объекта: [(путь, индекс, выражение)]."""
    if not o['adt']: return []
    b.after = o['off']; ab = b.deref(o['adt'])
    dr = b.get(ab[5], 'AnimData', 'drivers'); p = struct.unpack('<Q', b.d[dr:dr + 8])[0]; out = []; seen = set()
    while p and p not in seen:
        seen.add(p); fb = b.deref(p)
        if not fb: break
        path = cstr(b, b.get(fb[5], 'FCurve', 'rna_path')); idx = b.get(fb[5], 'FCurve', 'array_index')
        db = b.deref(b.get(fb[5], 'FCurve', 'driver'))
        if db: out.append((path, idx, b.get(db[5], 'ChannelDriver', 'expression')))
        p = struct.unpack('<Q', b.d[fb[5]:fb[5] + 8])[0]
    return out

ENV = {k: getattr(math, k) for k in ('sin', 'cos', 'tan', 'sqrt', 'pi', 'floor', 'ceil', 'exp', 'log', 'fabs')}
ENV.update(min=min, max=max, abs=abs, pow=pow)

def channels(b, o):
    fcs = object_curves(b, o); drs = driver_curves(b, o)
    def at(f):
        loc, rot, sc = list(o['loc']), list(o['rot']), list(o['size'])
        tgt = {'location': loc, 'rotation_euler': rot, 'scale': sc}
        for fc in fcs:
            if fc.path in tgt and fc.idx < 3: tgt[fc.path][fc.idx] = fc_eval(fc, f)
        for path, idx, ex in drs:
            if path in tgt and idx < 3:
                try: tgt[path][idx] = float(eval(ex, {'__builtins__': {}}, dict(ENV, frame=f)))
                except Exception: pass
        return loc, rot, sc
    return at
