import sys,json;sys.path.insert(0,'/tmp')
from rend import load,acc
import numpy as np
from PIL import Image

from scipy import ndimage as _nd
_ext_cache={}
def row_ext(mask,bx):
    key=(id(mask),bx)
    if key in _ext_cache: return _ext_cache[key]
    X0,Y0,X1,Y1=[int(v) for v in bx];H=Y1-Y0+1
    L=np.full(H,np.nan);R=np.full(H,np.nan)
    for i in range(H):
        y=min(Y0+i,mask.shape[0]-1);r=np.where(mask[y,X0:X1+1])[0]
        if len(r)>3: L[i]=X0+r.min();R[i]=X0+r.max()
    ok=~np.isnan(L);idx=np.arange(H)
    if ok.any():
        L=np.interp(idx,idx[ok],L[ok]);R=np.interp(idx,idx[ok],R[ok])
    else: L[:]=X0;R[:]=X1
    _ext_cache[key]=(L,R,Y0,Y1);return _ext_cache[key]
def sample(img,mask,bx,u,v):
    L,R,Y0,Y1=row_ext(mask,bx)
    py=np.clip(Y0+v*(Y1-Y0),0,img.shape[0]-1)
    i=np.clip((py-Y0).astype(int),0,len(L)-1)
    px=L[i]+np.clip(u,0,1)*(R[i]-L[i])
    return img[py.astype(int),np.clip(px,0,img.shape[1]-1).astype(int)]

def bake(glb,cnt,front,fbox,back=None,bbox=None,S=1024,orig=None,side_frac=0.3,fmask=None,bmask=None):
    j,B=load(glb);pr=j['meshes'][0]['primitives'][0]
    P=acc(j,B,pr['attributes']['POSITION']).astype(float);UV=acc(j,B,pr['attributes']['TEXCOORD_0']).astype(float)
    I=acc(j,B,pr['indices']).reshape(-1,3);edges=np.cumsum([0]+cnt)
    F=np.asarray(front.convert('RGB')).astype(float);Bk=np.asarray(back.convert('RGB')).astype(float) if back is not None else None
    out=np.zeros((S,S,3));wsum=np.zeros((S,S))
    if orig is not None:
        o=np.asarray(orig.convert('RGBA').resize((S,S),Image.NEAREST));A=o[...,3]
    for p in range(len(cnt)):
        sel=[t for t in I if edges[p]<=t[0]<edges[p+1]]
        Pp=P[edges[p]:edges[p+1]];mn,mx=Pp.min(0),Pp.max(0)
        for t in sel:
            v=P[t];n=np.cross(v[1]-v[0],v[2]-v[0]);ln=np.linalg.norm(n)
            if ln<1e-12: continue
            n/=ln
            uv=UV[t]*S
            x0,y0=np.floor(uv.min(0)).astype(int);x1,y1=np.ceil(uv.max(0)).astype(int)
            x0=max(x0-1,0);y0=max(y0-1,0);x1=min(x1+1,S-1);y1=min(y1+1,S-1)
            gx,gy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
            (ax,ay),(bx,by),(cx,cy)=uv
            d=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
            if abs(d)<1e-12: continue
            l0=((by-cy)*(gx-cx)+(cx-bx)*(gy-cy))/d;l1=((cy-ay)*(gx-cx)+(ax-cx)*(gy-cy))/d;l2=1-l0-l1
            m=(l0>=-0.02)&(l1>=-0.02)&(l2>=-0.02)
            if not m.any(): continue
            X=l0*v[0,0]+l1*v[1,0]+l2*v[2,0];Y=l0*v[0,1]+l1*v[1,1]+l2*v[2,1];Z=l0*v[0,2]+l1*v[1,2]+l2*v[2,2]
            fx=(X-mn[0])/(mx[0]-mn[0]+1e-9);fy=(mx[1]-Y)/(mx[1]-mn[1]+1e-9);fz=(Z-mn[2])/(mx[2]-mn[2]+1e-9)
            ax_=np.argmax(np.abs(n))
            if ax_==2:
                if n[2]>0 or Bk is None: img,bx_=F,fbox[p]; u=fx if n[2]>0 else 1-fx
                else: img,bx_=Bk,bbox[p]; u=1-fx
                vv=fy
            elif ax_==0:
                sf=side_frac[p] if isinstance(side_frac,(list,tuple)) else side_frac
                if n[0]>0: uf=1-sf+sf*fz; ub=sf*fz
                else: uf=sf*(1-fz); ub=1-sf*fz
                cf=sample(F,fmask,fbox[p],uf,fy)
                if Bk is not None:
                    cb=sample(Bk,bmask,bbox[p],ub,fy);w=np.clip((fz-0.3)/0.4,0,1)[...,None];col=cf*w+cb*(1-w)
                else: col=cf
                sub=out[y0:y1+1,x0:x1+1];ws=wsum[y0:y1+1,x0:x1+1];sub[m]=col[m];ws[m]=1
                continue
            else:
                img,bx_=F,fbox[p];u=fx
                vv=0.06+(1-fz)*0.1 if n[1]>0 else 0.86+0.1*fz
            col=sample(img,fmask if img is F else bmask,bx_,u,vv)
            sub=out[y0:y1+1,x0:x1+1];ws=wsum[y0:y1+1,x0:x1+1]
            sub[m]=col[m];ws[m]=1
    res=np.dstack([out,(A if orig is not None else (wsum>0)*255)]).astype(np.uint8)
    return Image.fromarray(res,'RGBA')
