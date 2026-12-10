import sys;sys.path.insert(0,'/tmp')
from rend import load,acc
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
j,B=load('/tmp/meshy_ws2/stalker_base.glb');pr=j['meshes'][0]['primitives'][0]
UV=acc(j,B,pr['attributes']['TEXCOORD_0']);I=acc(j,B,pr['indices']).reshape(-1,3);P=acc(j,B,pr['attributes']['POSITION']);N=acc(j,B,pr['attributes']['NORMAL'])
# part boundaries (vertex counts per original mesh)
cnt=[26768,1536,304,304,396,396];edges=np.cumsum([0]+cnt)
part=lambda vi: int(np.searchsorted(edges,vi,side='right')-1)
S=1024
orig=Image.open('/tmp/mres/orig.png').convert('RGBA').resize((S,S),Image.NEAREST);O=np.asarray(orig).astype(float)
ref=np.asarray(Image.open('/tmp/mres/img_ref.png').convert('RGB').resize((S,S),Image.LANCZOS)).astype(float)
face=np.asarray(Image.open('/tmp/mres/img0.png').convert('RGB').resize((S,S),Image.LANCZOS)).astype(float)
fm=np.asarray(Image.open('/tmp/mres/mask2.png').convert('L')).astype(float)/255
def rast(tris):
    m=Image.new('L',(S,S),0);d=ImageDraw.Draw(m)
    for t in tris: d.polygon([(u*S,v*S) for u,v in UV[t]],fill=255)
    return np.asarray(m.filter(ImageFilter.MaxFilter(3)))>0
out=ref.copy()
for p in range(6):
    tr=[t for t in I if part(t[0])==p]
    nz=np.array([N[t].mean(0)[2] for t in tr])
    front=rast([t for t,z in zip(tr,nz) if z>0.3]); back=rast([t for t,z in zip(tr,nz) if z<=0.3])&~front
    if not back.any() or not front.any(): continue
    L=(O[...,:3]@[0.3,0.59,0.11]);src=L[back]; tgt=ref[front&(fm<0.1)]
    mt=tgt.mean(0)+(10 if p==0 else 0);lt=(tgt@[0.3,0.59,0.11]);ls=lt.std()
    k=(src-src.mean())/(src.std()+1e-3)*max(ls,16)
    out[back]=np.clip(mt[None,:]+k[:,None],0,255)
    print(p,len(tr),back.sum(),mt.round())
out=out*(1-fm[...,None])+face*fm[...,None]
res=np.dstack([out,O[...,3]]).astype(np.uint8)
Image.fromarray(res,'RGBA').save('/tmp/mres/hybrid3.png')
