import sys,numpy as np;sys.path.insert(0,'/tmp')
from fit_suit import write_glb
from rend import load,acc
from scipy import ndimage
from PIL import Image
AW,AH=2048,2560
PIV=[(0,0,0),(0,0,0),(-5,2,0),(5,2,0),(-1.9,12,0),(1.9,12,0)]
def l2w(L,p):
    px,py,pz=PIV[p];return np.stack([L[:,0]+px/16,1.5-(L[:,1]+py/16),-L[:,2]],1)
# --- ghillie shell
d=np.load('/tmp/m_ghil/dec.npz');GP,GU,GT=d['P'],d['UV'],d['T']
keep=np.ones(len(GT),bool);fc=GP[GT].mean(1)
fuv=GU[GT].mean(1);_gt=np.asarray(Image.open('/tmp/m_ghil/tex.png').convert('RGB'));_S=_gt.shape[0]
_col=_gt[np.clip((fuv[:,1]*_S).astype(int),0,_S-1),np.clip((fuv[:,0]*_S).astype(int),0,_S-1)].astype(int)
_skin=(_col[:,0]>120)&(_col[:,0]-_col[:,2]>35)&(_col[:,0]>_col[:,1]+12)
_dark=_col.sum(1)<150
_head=(fc[:,1]>0.28)&(np.abs(fc[:,0])<0.2)&(fc[:,2]>0.1)
_rm=_head&(_skin|(_dark&(np.abs(fc[:,0])<0.15))|((np.abs(fc[:,0])<0.165)&(fc[:,2]<0.275)&(fc[:,1]<0.72)))
keep=~_rm
GT=GT[keep]
C=GP[GT].mean(1);gpart=np.full(len(GT),1)
gpart[C[:,1]>0.30]=0
arm=(np.abs(C[:,0])>0.20)&(C[:,1]>-0.36)&(C[:,1]<=0.30)
gpart[arm&(C[:,0]<0)]=2;gpart[arm&(C[:,0]>0)]=3
leg=(C[:,1]<-0.30)&~arm;gpart[leg&(C[:,0]<0)]=4;gpart[leg&(C[:,0]>=0)]=5
GW=np.empty_like(GP)
GW[:,1]=np.interp(GP[:,1],[-0.952,-0.30,0.30,0.95],[0.0,0.75,1.5,2.25])
s=np.interp(GP[:,1],[-1,0.25,0.40,1],[1.08,1.08,1.15,1.15]);GW[:,0]=GP[:,0]*s;GW[:,2]=GP[:,2]*s
GU2=GU.copy();GU2[:,1]=GU[:,1]*2048/AH
Ws=[GW];Us=[GU2];Ts=[GT];Ps=[gpart];off=len(GW)
# --- inner body from base Steve (parts 1..5), shrunk, camo-tinted texture
j,B=load('/tmp/jr/assets/stalzone/models/gltf/suits/base.glb')
shrink=float(sys.argv[1]) if len(sys.argv)>1 else 0.9
for p in range(1,6):
    pr=j['meshes'][p]['primitives'][0]
    L=acc(j,B,pr['attributes']['POSITION']).astype(float);U=acc(j,B,pr['attributes']['TEXCOORD_0']).astype(float);I=acc(j,B,pr['indices']).reshape(-1,3)
    W=l2w(L,p);c=(W.min(0)+W.max(0))/2
    W[:,0]=c[0]+(W[:,0]-c[0])*shrink;W[:,2]=c[2]+(W[:,2]-c[2])*shrink
    U2=np.stack([U[:,0]*512/AW,(2048+U[:,1]*512)/AH],1)
    Ws.append(W);Us.append(U2);Ts.append(I+off);Ps.append(np.full(len(I),p));off+=len(W)
# --- Steve head (face) inside the hood
pr=j['meshes'][0]['primitives'][0]
L=acc(j,B,pr['attributes']['POSITION']).astype(float);U=acc(j,B,pr['attributes']['TEXCOORD_0']).astype(float);I=acc(j,B,pr['indices']).reshape(-1,3)
W=l2w(L,0);Cc=W[I].mean(1)
r=np.sqrt((Cc[:,0]/0.25)**2+((Cc[:,2]-0.02)/0.25)**2)
tc=U[I].mean(1);_o=np.asarray(Image.open('/tmp/mres/orig.png').convert('RGB')).astype(int)
_c=_o[np.clip((tc[:,1]*512).astype(int),0,511),np.clip((tc[:,0]*512).astype(int),0,511)]
sk=(_c[:,0]>120)&(_c[:,0]-_c[:,2]>30)
feat=(np.abs(Cc[:,0])<0.2)&(Cc[:,1]>1.6)&(Cc[:,1]<1.97)&(Cc[:,2]>0.2)
I=I[(r<1.27)&(Cc[:,1]>1.49)&(sk|feat)]
used=np.unique(I);rm=-np.ones(len(W),int);rm[used]=np.arange(len(used));I=rm[I];W=W[used];U=U[used]
HS=(0.78,0.80,0.70)
W[:,0]*=HS[0];W[:,1]=1.484+(W[:,1]-1.484)*HS[1]+0.01
zc=0.02;W[:,2]=zc+(W[:,2]-zc)*HS[2];W[:,2]+=0.226-W[:,2].max()
U2=np.stack([(1536+U[:,0]*512)/AW,(2048+U[:,1]*512)/AH],1)
Ws.append(W);Us.append(U2);Ts.append(I+off);Ps.append(np.full(len(I),0));off+=len(W)
print('head',len(I),W.min(0).round(3),W.max(0).round(3))
# --- neck cape (body part), double-sided
n=32;rows=5
th=np.linspace(0,2*np.pi,n+1)
V=[];UVc=[]
for r in range(rows):
    t=r/(rows-1)
    for a in th:
        front=(1+np.cos(a))/2   # 1 at front (+z)
        ytop=1.63-0.17*front; ybot=1.37+0.04*front
        y=ytop+(ybot-ytop)*t
        rx=0.30+(0.37-0.30)*t; rz=0.235+(0.255-0.235)*t
        V.append((rx*np.sin(a),y,rz*np.cos(a)));UVc.append(((512+a/(2*np.pi)*1024)/AW,(2048+4+t*500)/AH))
V=np.array(V);UVc=np.array(UVc)
F=[]
for r in range(rows-1):
    for k in range(n):
        a=r*(n+1)+k;b=a+1;c2=a+(n+1);d2=c2+1
        F.append((a,c2,b));F.append((b,c2,d2))
F=np.array(F)
for side in (0,1):
    FF=F if side==0 else F[:,::-1]
    Ws.append(V.copy());Us.append(UVc.copy());Ts.append(FF+off);Ps.append(np.full(len(FF),1));off+=len(V)
W=np.concatenate(Ws);U=np.concatenate(Us);T=np.concatenate(Ts);part=np.concatenate(Ps)
# --- atlas
atlas=Image.new('RGB',(AW,AH),(70,72,55))
gt=Image.open('/tmp/m_ghil/tex.png').convert('RGB').resize((2048,2048),Image.LANCZOS)
from PIL import ImageDraw
mk=Image.new('L',(2048,2048),0);dr=ImageDraw.Draw(mk)
for t in GU[GT]*2048: dr.polygon([tuple(p) for p in t],fill=255)
mk=np.asarray(mk.filter(__import__('PIL.ImageFilter',fromlist=['x']).MinFilter(3)))>0
ga=np.asarray(gt).astype(float);ix=ndimage.distance_transform_edt(~mk,return_distances=False,return_indices=True)
gt=Image.fromarray(ga[ix[0],ix[1]].astype(np.uint8))
atlas.paste(gt,(0,0))
base=np.asarray(Image.open('/tmp/mres/orig.png').convert('RGB')).astype(float)
r,g,b=base[...,0],base[...,1],base[...,2]
skin=(r>130)&(r-b>40)&(r>g+10)
lum=(0.3*r+0.59*g+0.11*b)/255
dark=np.array([48,52,36.]);light=np.array([128,122,86.])
tint=dark+(light-dark)*np.clip(lum*1.6,0,1)[...,None]
rng=np.random.default_rng(1);noise=ndimage.gaussian_filter(rng.normal(0,1,lum.shape),2)*14
tint+=noise[...,None]*np.array([1,1.1,0.6])
out=np.where(skin[...,None],base,tint)
atlas.paste(Image.fromarray(out.clip(0,255).astype(np.uint8)).resize((512,512),Image.NEAREST),(0,2048))
bk=np.asarray(Image.open('/tmp/mres/ghil_back_big.png').convert('RGB')).astype(float)[470:760,430:970]
hole=np.abs(bk-np.array([40,40,40])).sum(2)<25
idx=ndimage.distance_transform_edt(hole,return_distances=False,return_indices=True)
bk=bk[idx[0],idx[1]]
atlas.paste(Image.fromarray(bk.astype(np.uint8)).resize((1024,512),Image.LANCZOS),(512,2048))
atlas.paste(Image.open('/tmp/mres/orig.png').convert('RGB'),(1536,2048))
atlas=atlas.convert('RGBA')
print([int((part==p).sum()) for p in range(6)],len(T))
nrm=Image.new('RGB',(4,4),(128,128,255))
write_glb('/tmp/m_ghil/ghillie.glb',W,U,T,part,[atlas.resize((1024,1280),Image.LANCZOS)])
atlas.save('/tmp/m_ghil/ghillie.png',optimize=True)
