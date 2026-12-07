import struct, numpy as np
from blend import Blend

def cstr(b, ptr):
    d = b.data(ptr); return d.split(b'\0')[0].decode() if d else None

def attributes(b, mo):
    so = b.get(mo, 'Mesh', 'attribute_storage')
    ptr = b.get(so, 'AttributeStorage', 'dna_attributes'); n = b.get(so, 'AttributeStorage', 'dna_attributes_num')
    blk = b.deref(ptr); out = {}
    if not blk: return out
    sz = b.tsize['Attribute']
    for i in range(n):
        ao = blk[5] + i * sz
        name = cstr(b, b.get(ao, 'Attribute', 'name'))
        dt = b.get(ao, 'Attribute', 'data_type'); dom = b.get(ao, 'Attribute', 'domain'); st = b.get(ao, 'Attribute', 'storage_type')
        dp = b.get(ao, 'Attribute', 'data'); db = b.deref(dp)
        raw = None; cnt = None
        if db:
            if st == 0:
                arr = b.get(db[5], 'AttributeArray', 'data'); cnt = b.get(db[5], 'AttributeArray', 'size'); raw = b.data(arr)
            else:
                raw = b.data(b.get(db[5], 'AttributeSingle', 'data'))
        out[name] = (dt, dom, st, cnt, raw)
    return out

def meshes(path):
    b = Blend(path)
    res = {}
    for blk in b.blocks:
        if b.struct_of(blk) != 'Mesh' or blk[0][:2] != b'ME': continue
        mo = blk[5]; b.after = mo
        name = b.get(b.get(mo, 'Mesh', 'id'), 'ID', 'name')
        nv, nf, nl = b.get(mo, 'Mesh', 'totvert'), b.get(mo, 'Mesh', 'totpoly'), b.get(mo, 'Mesh', 'totloop')
        offs = b.data(b.get(mo, 'Mesh', 'poly_offset_indices'))
        at = attributes(b, mo)
        res[name] = dict(nv=nv, nf=nf, nl=nl, offs=np.frombuffer(offs, '<i4')[:nf + 1] if offs else None, attrs=at, ptr=blk[2],
                         mats=[b.get(mo, 'Mesh', 'mat', 0)], totcol=b.get(mo, 'Mesh', 'totcol'), matptr=b.get(mo, 'Mesh', 'mat'))
    return b, res

if __name__ == '__main__':
    import sys
    b, ms = meshes(sys.argv[1])
    for k, m in list(ms.items())[:6]:
        print(k, m['nv'], m['nf'], m['nl'], {a: (v[0], v[1], v[2], v[3], len(v[4]) if v[4] else None) for a, v in m['attrs'].items()})
    print(len(ms))
