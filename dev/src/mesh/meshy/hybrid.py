import sys;sys.path.insert(0,'/tmp')
from rend import load,acc
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
j,B=load('/tmp/meshy_ws2/stalker_base.glb');pr=j['meshes'][0]['primitives'][0]
UV=acc(j,B,pr['attributes']['TEXCOORD_0']);I=acc(j,B,pr['indices']).reshape(-1,3);P=acc(j,B,pr['attributes']['POSITION'])
HEADV=26768
orig=Image.open('/tmp/mres/orig.png').convert('RGBA');mesh=Image.open('/tmp/mres/img0.png').convert('RGB')
S=1024
base=orig.resize((S,S),Image.NEAREST);mt=np.asarray(mesh).astype(float);mh=mt.shape[0]
mask=Image.new('L',(S,S),0);dr=ImageDraw.Draw(mask)
nf=0
for t in I:
    if t.max()>=HEADV: continue
    uv=UV[t];pts=np.vstack([uv,uv.mean(0,keepdims=True)])
    cols=mt[np.clip((pts[:,1]*mh).astype(int),0,mh-1),np.clip((pts[:,0]*mh).astype(int),0,mh-1)]
    c=cols.mean(0)
    if c[0]-c[2]>18 and c[0]>70:
        dr.polygon([(u*S,v*S) for u,v in uv],fill=255);nf+=1
print('face tris',nf)
mask=mask.filter(ImageFilter.MaxFilter(3))
src=mesh.resize((S,S),Image.LANCZOS).convert('RGBA')
out=base.copy();out.paste(src,(0,0),mask)
a=np.asarray(out).copy();a[...,3]=np.asarray(base)[...,3];out=Image.fromarray(a)
out.save('/tmp/mres/hybrid.png');mask.save('/tmp/mres/mask.png')
