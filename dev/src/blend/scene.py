import struct, numpy as np, math
from blend import Blend
from mesh_read import attributes, cstr

def idname(b, o, s): return b.get(b.get(o, s, 'id'), 'ID', 'name')

def listbase(b, o):
    first = struct.unpack('<Q', b.d[o:o + 8])[0]
    out = []; p = first; seen = set()
    while p and p not in seen:
        seen.add(p); blk = b.deref(p)
        if not blk: break
        out.append(blk); p = struct.unpack('<Q', b.d[blk[5]:blk[5] + 8])[0]
    return out

def material(b, blk):
    b.after = blk[5]
    mo = blk[5]; name = idname(b, mo, 'Material')
    info = dict(name=name, diffuse=(b.get(mo, 'Material', 'r'), b.get(mo, 'Material', 'g'), b.get(mo, 'Material', 'b')),
                alpha=b.get(mo, 'Material', 'a'), metallic=b.get(mo, 'Material', 'metallic'), rough=b.get(mo, 'Material', 'roughness'), nodes={})
    nt = b.get(mo, 'Material', 'nodetree'); ntb = b.deref(nt)
    if ntb:
        nodes_off = b.get(ntb[5], 'bNodeTree', 'nodes')
        for nb in listbase(b, nodes_off):
            nn = b.get(nb[5], 'bNode', 'name'); idn = b.get(nb[5], 'bNode', 'idname')
            ins = {}
            for sb in listbase(b, b.get(nb[5], 'bNode', 'inputs')):
                sn = b.get(sb[5], 'bNodeSocket', 'name'); dv = b.deref(b.get(sb[5], 'bNodeSocket', 'default_value'))
                linked = b.get(sb[5], 'bNodeSocket', 'link')
                if dv:
                    st = b.struct_of(dv)
                    if st in ('bNodeSocketValueRGBA', 'bNodeSocketValueFloat', 'bNodeSocketValueVector'):
                        ins[sn] = (b.get(dv[5], st, 'value'), bool(linked))
            info['nodes'][nn] = (idn, ins)
    return info

def objects(path):
    b = Blend(path)
    mats = {}
    for blk in b.blocks:
        if blk[0][:2] == b'MA' and b.struct_of(blk) == 'Material':
            mats[blk[2]] = material(b, blk)
    obs = {}
    for blk in b.blocks:
        if blk[0][:2] != b'OB' or b.struct_of(blk) != 'Object': continue
        o = blk[5]; b.after = o
        name = idname(b, o, 'Object')
        data = b.get(o, 'Object', 'data'); par = b.get(o, 'Object', 'parent')
        mb = b.deref(data)
        totcol = b.get(o, 'Object', 'totcol')
        obs[name] = dict(off=o, ptr=blk[2], type=b.get(o, 'Object', 'type'), data=data, parent=par,
                         loc=b.get(o, 'Object', 'loc'), rot=b.get(o, 'Object', 'rot'), size=b.get(o, 'Object', 'scale') if 'scale' in b.layout['Object'] else b.get(o, 'Object', 'size'),
                         quat=b.get(o, 'Object', 'quat'), rotmode=b.get(o, 'Object', 'rotmode'), parentinv=b.get(o, 'Object', 'parentinv'),
                         matbits=b.get(o, 'Object', 'matbits'), totcol=totcol, matp=b.get(o, 'Object', 'mat'),
                         adt=b.get(o, 'Object', 'adt'), visible=b.get(o, 'Object', 'visibility_flag') if 'visibility_flag' in b.layout['Object'] else None)
    return b, obs, mats

if __name__ == '__main__':
    import sys
    b, obs, mats = objects(sys.argv[1])
    ptr2name = {v['ptr']: k for k, v in obs.items()}
    for k, v in obs.items():
        print(k, 'type', v['type'], 'parent', ptr2name.get(v['parent']), 'loc', np.round(v['loc'], 3), 'rot', np.round(v['rot'], 2), 'size', np.round(v['size'], 2), 'adt', v['adt'] != 0, 'vis', v['visible'])
    for m in mats.values():
        print('MAT', m['name'], np.round(m['diffuse'], 2))
        for nn, (idn, ins) in m['nodes'].items():
            print('   ', nn, idn, {k: (np.round(v[0], 3) if isinstance(v[0], tuple) else round(v[0], 3), v[1]) for k, v in ins.items() if k in ('Base Color', 'Emission Color', 'Emission Strength', 'Alpha', 'Metallic', 'Roughness', 'Transmission Weight', 'Color', 'Strength', 'Color1', 'Color2', 'Fac')})
