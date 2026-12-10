import sys;sys.path.insert(0,'/tmp')
from rend import load,acc
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
j,B=load('/tmp/meshy_ws2/stalker_base.glb');pr=j['meshes'][0]['primitives'][0]
UV=acc(j,B,pr['attributes']['TEXCOORD_0']);I=acc(j,B,pr['indices']).reshape(-1,3);N=acc(j,B,pr['attributes']['NORMAL'])
cnt=[26768,1536,304,304,396,396];edges=np.cumsum([0]+cnt)
part=lambda vi: int(np.searchsorted(edges,vi,side='right')-1)
S=1024
ld=lambda f:np.asarray(Image.open(f).convert('RGB').resize((S,S),Image.LANCZOS)).astype(float)
orig=Image.open('/tmp/mres/orig.png').convert('RGBA').resize((S,S),Image.NEAREST);A=np.asarray(orig)[...,3]
front_t=ld('/tmp/mres/img_ref.png');back_t=ld('/tmp/mres/img_back.png');face=ld('/tmp/mres/img0.png')
fm=np.asarray(Image.open('/tmp/mres/mask2.png').convert('L')).astype(float)/255
def rast(tris):
    m=Image.new('L',(S,S),0);d=ImageDraw.Draw(m)
    for t in tris: d.polygon([(u*S,v*S) for u,v in UV[t]],fill=255)
    return np.asarray(m.filter(ImageFilter.MaxFilter(3)))>0
out=front_t.copy()
for p in range(6):
    tr=[t for t in I if part(t[0])==p]
    nz=np.array([N[t].mean(0)[2] for t in tr])
    front=rast([t for t,z in zip(tr,nz) if z>0.3]); rest=rast([t for t,z in zip(tr,nz) if z<=0.3])&~front
    sel_f=front&(fm<0.1)
    if not rest.any() or not sel_f.any(): continue
    src=back_t[rest]; ref=front_t[sel_f]
    mo,so=src.mean(0),src.std(0)+1e-3; mt,st=ref.mean(0),ref.std(0)
    out[rest]=np.clip((src-mo)/so*st+mt,0,255)
out=out*(1-fm[...,None])+face*fm[...,None]
Image.fromarray(np.dstack([out,A]).astype(np.uint8),'RGBA').save('/tmp/mres/hybrid4.png')
