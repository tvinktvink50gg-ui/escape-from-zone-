import numpy as np, math, sys
from PIL import Image
sys.argv=[sys.argv[0],'out']+sys.argv[1:]
import gen
def render(m, texs, W=520, H=640, yaw=30, scale=30, cy=7.0):
    img=np.zeros((H,W,3)); sky=np.linspace(0,1,H)[:,None]
    img[:]=(np.array([130,170,220])*(1-sky)+np.array([120,150,90])*sky)[:,None,:]/255
    zb=np.full((H,W),np.inf)
    ya=math.radians(yaw); ca,sa=math.cos(ya),math.sin(ya)
    L=np.array([0.4,0.8,0.3]); L/=np.linalg.norm(L)
    for mat,vs,leaf in m.f:
        T=texs[mat]; th,tw=T.shape[:2]
        P=np.array([v[0] for v in vs]); UV=np.array([v[1] for v in vs]); N=np.array(vs[0][2])
        x=(P[:,0]-0.5)*ca-(P[:,2]-0.5)*sa; z=(P[:,0]-0.5)*sa+(P[:,2]-0.5)*ca
        sx=W/2+x*scale; sy=H-20-(P[:,1])*scale*0.95; sz=z
        x0,x1=int(max(0,sx.min())),int(min(W-1,sx.max()+1)); y0,y1=int(max(0,sy.min())),int(min(H-1,sy.max()+1))
        if x1<=x0 or y1<=y0: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5)
        d=(sy[1]-sy[2])*(sx[0]-sx[2])+(sx[2]-sx[1])*(sy[0]-sy[2])
        if abs(d)<1e-9: continue
        a=((sy[1]-sy[2])*(X-sx[2])+(sx[2]-sx[1])*(Y-sy[2]))/d
        b=((sy[2]-sy[0])*(X-sx[2])+(sx[0]-sx[2])*(Y-sy[2]))/d
        c=1-a-b; ins=(a>=0)&(b>=0)&(c>=0)
        if not ins.any(): continue
        Z=a*sz[0]+b*sz[1]+c*sz[2]
        u=a*UV[0,0]+b*UV[1,0]+c*UV[2,0]; v=a*UV[0,1]+b*UV[1,1]+c*UV[2,1]
        tx=np.clip((u%1.0001)*tw,0,tw-1).astype(int) if mat=='bark' else np.clip(u*tw,0,tw-1).astype(int)
        ty=np.clip(((1-v)%1.0001)*th,0,th-1).astype(int) if mat=='bark' else np.clip((1-v)*th,0,th-1).astype(int)
        col=T[ty,tx]
        ok=ins&(col[...,3]>0.5)&(Z<zb[y0:y1+1,x0:x1+1])
        lit=0.55+0.45*max(0,float(np.dot(N,L)))
        if leaf:
            ctr_=CTR[0]; Rr=CTR[1]; Hh=CTR[2]; cpt=P.mean(0)
            dd=math.sqrt(((cpt[0]-ctr_[0])/Rr)**2+((cpt[1]-ctr_[1])/(Hh*0.4))**2+((cpt[2]-ctr_[2])/Rr)**2)
            lit*=max(0.5,min(1.0,0.45+0.6*dd+0.12*(cpt[1]-ctr_[1])/(Hh*0.4)))
        sub=img[y0:y1+1,x0:x1+1]; sub[ok]=col[ok][:,:3]*lit
        zb[y0:y1+1,x0:x1+1][ok]=Z[ok]
    a=(np.isfinite(zb)*255).astype(np.uint8)
    im=Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8)).convert('RGBA'); im.putalpha(Image.fromarray(a)); return im
texs={'bark':np.asarray(Image.open('out/linden_bark.png').convert('RGBA'))/255.,'leaves':np.asarray(Image.open('out/linden_leaves.png').convert('RGBA'))/255.}
import os
os.makedirs('out/item',exist_ok=True)
CTR=[0,0,0]
for name,seed,H,R,hb in [('linden_1',1,13.0,4.6,5.5),('linden_2',2,11.5,4.0,4.8),('linden_3',3,14.5,5.0,6.5)]:
    m,ctr,R_,H_=gen.linden(seed,H,R,hb); CTR[:]=[ctr,R_,H_]
    im=render(m,texs,scale=36,yaw=20); im=im.crop(im.getbbox())
    w,h=im.size; S=max(w,h); c=Image.new('RGBA',(S,S),(0,0,0,0)); c.alpha_composite(im,((S-w)//2,S-h))
    c=c.resize((32,32),Image.LANCZOS); px=c.load()
    for y in range(32):
        for x in range(32):
            r,g,b,a=px[x,y]; px[x,y]=(r,g,b,255 if a>100 else 0)
    c.save('out/item/tree_%s.png'%name)
