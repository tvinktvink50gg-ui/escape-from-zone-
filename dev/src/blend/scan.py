import sys,collections
sys.path.insert(0,'/root/w/blend'); sys.path.insert(0,'/root/.cache/uv/archive-v0/VakxVK3mD-0nkj0v')
import blend,anim
from backports import zstd
def raw(p):
    d=open(p,'rb').read()
    if d[:4]==b'\x28\xb5\x2f\xfd': d=zstd.decompress(d)
    o='/tmp/'+p.split('/')[-1]+'.raw'; open(o,'wb').write(d); return o
def fcurves(b):
    out=[]
    for x in b.blocks:
        if x[0]==b'DATA' and b.struct_of(x)=='FCurve':
            for i in range(x[4]):
                o=x[5]+i*b.tsize['FCurve']
                try: path=anim.cstr(b,b.get(o,'FCurve','rna_path'))
                except Exception: continue
                db=b.deref(b.get(o,'FCurve','driver'))
                e=b.get(db[5],'ChannelDriver','expression') if db else None
                out.append((path,b.get(o,'FCurve','array_index'),e,o,x))
    return out
if __name__=='__main__':
    for p in sys.argv[1:]:
        r=raw(p); b=blend.Blend(r); fc=fcurves(b)
        c=collections.Counter((f[0],'drv' if f[2] is not None else 'key') for f in fc)
        print(p.split('/')[-1], b.d[:12], dict(c))
