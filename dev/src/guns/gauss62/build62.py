import sys; sys.path[:0]=['/home/claude/tvinktvink50gg-ui/escape-from-zone-/dev/src/guns','/home/claude/work']
import numpy as np, cv2, math, ctypes, mk, view, pickle
from ortho import ortho
from lk import norms
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union
import mapbox_earcut as earcut
AX=7.4; SY=10.62; S=4096; fp=lambda a:a.ctypes.data_as(ctypes.c_void_p)
d=np.load('low.npz'); P,I,W=d['P'],d['I'],d['W'].copy(); W[...,1]=1-W[...,1]; N=norms(P,I)
# нормали с исходной подробной модели: без гранёных пятен
from scipy.spatial import cKDTree
hd=np.load('fit.npz'); hV,hF=hd['V'].astype(float),hd['F']; hw,hi=np.unique(np.round(hV,5),axis=0,return_inverse=True); hi=hi.ravel(); hf=np.cross(hV[hF[:,1]]-hV[hF[:,0]],hV[hF[:,2]]-hV[hF[:,0]]); hn=np.zeros_like(hw)
for q in range(3): np.add.at(hn,hi[hF[:,q]],hf)
hn/=np.linalg.norm(hn,axis=1,keepdims=True)+1e-12
fn=np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]); fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-12; dk,jk=cKDTree(hw).query(P,k=48)
for q in range(3):
    nn=hn[jk[I[:,q]]]; w=(np.einsum('ijk,ik->ij',nn,fn)>.62)*np.exp(-(dk[I[:,q]]/.12)**2); m=(nn*w[...,None]).sum(1); L=np.linalg.norm(m,axis=1); g=(w.sum(1)>.5)&(L>1e-6); N[g,q]=m[g]/L[g][:,None]
T=np.concatenate([P[I],W,N],2)
# ---------- карта текселей (по исходной плотной сетке точнее не нужно)
U=T.astype(np.float32).copy(); U[...,3:5]*=S; U=np.ascontiguousarray(U); M7=np.zeros((S,S,7),np.float32)
ctypes.CDLL('./uvr.so').uvr(fp(U),len(U),fp(M7),S); pos,nrm,ok=M7[...,:3],M7[...,3:6],M7[...,6]>0
tex=cv2.imread('t_col.png'); n=cv2.imread('t_nrm.png').astype(np.float32)/127.5-1
X,Y,Z=pos[...,0],pos[...,1],pos[...,2]; R=np.hypot(X,Y-AX)
# ---------- износ: белёсые «стежки» -> голый металл
coil=(Z<-7)&(Z>-26.1)&(R<1.36); gauge=(X<-.9)&(Z>-4.1)&(Z<-1)&(Y>5.9)&(Y<8.9); mag=(Y<4.4)&(Z<-.7)&(Z>-4.8)
med=cv2.medianBlur(tex,7); hsv=cv2.cvtColor(med,cv2.COLOR_BGR2HSV).astype(np.float32)
t=tex.astype(np.float32); keep=coil|gauge
# краска и сталь рисуются заново: чистая краска + чёткие сколы вместо «стежков» Meshy
def nz2(sig,seed):
    r=np.random.default_rng(seed); k=max(8,int(S/sig)); a=cv2.resize(r.normal(0,1,(k,k)).astype(np.float32),(S,S),interpolation=cv2.INTER_CUBIC); return a/a.std()
def B_(a,q): return cv2.resize(cv2.GaussianBlur(cv2.resize(a,(S//4,S//4),interpolation=cv2.INTER_AREA),(0,0),q/4),(S,S),interpolation=cv2.INTER_LINEAR) if q>=8 else cv2.GaussianBlur(a,(0,0),q)
mf=med.astype(np.float32); v=mf.max(2); hh,ss,vv=hsv[...,0],hsv[...,1],hsv[...,2]; rub=((ss<45)&(vv<62))|((ss<70)&(hh>110)&(vv<95))
brass=(hh>10)&(hh<30)&(ss>70)&(vv>95); dark=((Y<5.7)&(Z>2.85)&(Z<7.3)&(np.abs(X)<.9))|((Z>18.75)&(Y>3))|((Y>8.75)&(Z>9.6)&(Z<17.2))
paint=ok&~keep&~brass&~dark&((hh>14)|(ss<60)|(vv<60)); pm=B_(paint.astype(np.float32),2)
wr=np.clip((v-104)/46,0,1)*(ss<80)*paint; w0=B_(wr.astype(np.float32),4.5); edge_n=nz2(7,1)*.075+nz2(2.6,2)*.05
wm=1/(1+np.exp(-np.clip((w0-.46+edge_n)/.018,-30,30)))                             # край скола резкий
pw=(paint&(v<100)).astype(np.float32); nrmz=B_(pw,22)+1e-3; base=np.dstack([B_(mf[...,c]*pw,22)/nrmz for c in range(3)]); few=np.clip(nrmz*6,0,1)[...,None]; base=base*few+np.array([50,62,58],np.float32)*(1-few)
gr=np.minimum(mf.mean(2),base.mean(2)*1.05+6); cav=np.clip(gr/np.maximum(base.mean(2),1),.42,1.04); cav=np.where(wr>.25,1,cav).astype(np.float32); cav=B_(cav,1.3)
grain=1+nz2(1.5,3)*.028+nz2(5,4)*.022+nz2(60,5)*.035; pc=base*(cav*grain)[...,None]
scr=np.zeros((S,S),np.float32); r_=np.random.default_rng(9)                               # тонкие царапины
for _ in range(5200):
    x,y=r_.integers(0,S,2); a=r_.uniform(0,np.pi); l=r_.uniform(10,70); cv2.line(scr,(int(x),int(y)),(int(x+l*np.cos(a)),int(y+l*np.sin(a))),float(r_.uniform(.25,.8)),1,cv2.LINE_AA)
scr*=np.clip(nz2(260,6)*.6+.35,0,1); pc=pc*(1-scr[...,None]*.6)+np.array([112,117,116],np.float32)*scr[...,None]*.6
st=np.array([104,108,108],np.float32)*(1+nz2(1.4,7)*.05+nz2(9,8)*.07+nz2(40,10)*.08)[...,None]*B_(np.clip(mf.mean(2)/150,.72,1.05).astype(np.float32),3)[...,None]
rim=np.clip(1-np.abs(w0-.40+edge_n)/.05,0,1)*(1-wm); pc=pc*(1-rim[...,None]*.55)+np.array([26,32,40],np.float32)*rim[...,None]*.55        # тёмная кромка грунта у скола
rust=np.clip(nz2(70,11)*.5-.35,0,1)*np.clip(nz2(6,12)*.5+.5,0,1)*wm*.55; st=st*(1-rust[...,None])+np.array([34,60,98],np.float32)*rust[...,None]
new=pc*(1-wm[...,None])+st*wm[...,None]
oth=np.clip(tex.astype(np.float32)+(tex.astype(np.float32)-cv2.GaussianBlur(tex,(0,0),2.2).astype(np.float32))*.55,0,255)*(1+nz2(1.6,13)*.02)[...,None]  # остальное — лёгкая резкость
t=oth*(1-pm[...,None])+new*pm[...,None]; t=np.where(keep[...,None],np.clip(oth,0,255),t).astype(np.float32)
nm=cv2.medianBlur(cv2.imread('t_nrm.png'),5).astype(np.float32)/127.5-1; n=n*(1-pm[...,None])+cv2.GaussianBlur(nm,(0,0),2)*pm[...,None]
mz=(Z<-28.6)&ok; t[mz]=cv2.GaussianBlur(cv2.medianBlur(tex,15),(0,0),5).astype(np.float32)[mz]*.75
# кабели: правый — тёмно-красный, левый — чёрный
H=cv2.cvtColor(tex,cv2.COLOR_BGR2HSV); cab=ok&(Z<-4)&(Z>-12.9)&(np.abs(X)>np.where(Z>-6.6,1.19,.75))&(R>1.3)&((H[...,0]<12)|(H[...,0]>160))&(H[...,1]>48)
cab=cv2.morphologyEx(cab.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((9,9)))>0
g=t.mean(2); L=ok&~cab&(Z<-3.9)&(Z>-6.7)&(np.abs(X)<=1.21)&((H[...,0]<12)|(H[...,0]>160))&(H[...,1]>60); t[L]=(g[...,None]*np.array([.8,.88,.86]))[L]
L=(cab&(X>0)); t[L]=np.stack([g*.36,g*.34,g*1.25],-1)[L]; L=(cab&(X<0)); t[L]=np.stack([g*.34,g*.33,g*.33],-1)[L]
# ---------- старые надписи: правка в проекции сбоку
tx=lambda a:cv2.cvtColor(np.clip(a,0,255).astype(np.uint8),cv2.COLOR_BGR2BGRA)
rast=view.L; K=110; 
def project(side,rects,lo=0,fill=None):
    z0,z1,y0,y1=-8,9,.5,11; im=ortho(T,tx(t),side,z0,z1,y0,y1,K)
    m=np.zeros(im.shape[:2],np.uint8); px=lambda z:(z1-z)*K if side>0 else (z-z0)*K; py=lambda y:(y1-y)*K
    for za,zb,ya,yb in rects: a=sorted((px(za),px(zb))); m[int(py(yb)):int(py(ya)),int(a[0]):int(a[1])]=255
    e=cv2.inpaint(im,m,9,cv2.INPAINT_TELEA); hi=im.astype(np.float32)-cv2.GaussianBlur(im,(0,0),6)
    rng=np.random.default_rng(5); no=cv2.GaussianBlur(rng.normal(0,1,m.shape).astype(np.float32),(0,0),1.5)*9+cv2.GaussianBlur(rng.normal(0,1,m.shape).astype(np.float32),(0,0),14)*28
    e=e.astype(np.float32)+no[...,None]; sel=ok&(nrm[...,0]*side>.5)&(X*side>.55)
    u=px(Z).astype(np.float32); w=py(Y).astype(np.float32); mm=cv2.remap(m,u,w,cv2.INTER_LINEAR,borderValue=0); a=cv2.remap(cv2.GaussianBlur(m,(0,0),5),u,w,cv2.INTER_LINEAR,borderValue=0).astype(np.float32)/255; a=np.clip(a*2,0,1)*sel
    t[:]=t*(1-a[...,None])+cv2.remap(e,u,w,cv2.INTER_LINEAR)*a[...,None]
project(+1,[(2.36,.25,6.62,7.17),(-1.0,-2.5,6.5,6.95),(-1.5,-3.25,2.4,3.95),(-1.8,-3.2,1.45,2.0)])
project(-1,[(.35,1.7,6.4,7.1),(-3.9,-2.15,2.4,3.95),(-3.85,-1.6,1.65,2.12)])
cl=ok&(Z<-4.95)&(Z>-6.2)&(np.abs(X)>1.27)&(Y>6.5)&(Y<7.35); rr=.8+.2*np.cos(Z*22); t[cl]=(np.array([104,110,112])*rr[...,None])[cl]
# свет из карты нормалей, как у остальных пушек
t*=((.66+.34*np.clip(n[...,0],0,1))*(1+.10*n[...,1]))[...,None]*1.06
rd=cv2.dilate((ok&(Z>-7.1)&(Z<-3)&((H[...,0]<14)|(H[...,0]>155))&(H[...,1]>55)).astype(np.uint8),np.ones((7,7)))>0; t[rd&ok]=(np.clip(t.mean(2),22,90)[...,None]*np.array([.86,.95,.93]))[rd&ok]   # следы старых кабелей
# копоть вокруг разбитого прибора
q=np.hypot((Z+2.2)/1.5,(Y-7.2)/1.35); so=ok&(X<-.85)&(Z>-4.6)&(Z<0); nn=cv2.GaussianBlur(np.random.default_rng(8).normal(0,1,(S,S)).astype(np.float32),(0,0),9)*18
k=np.clip(1.25-q+nn*.25,0,1)*.72; t[so]*=(1-k[so])[:,None]; dl=so&(X>-1.25)&(X<-1.04)&(np.hypot((Z+2.5)/1.15,(Y-7.4)/1.0)<1); t[dl]=t[dl]*.25
hz=mk.hazard_sign(256)
for dc in (mk.text_decal('ИЗД. 62',(2.25,6.5),.62,1,(38,44,48)),mk.text_decal('№ 0017',(-1.15,6.5),.42,1,(38,44,48)),mk.image_decal(hz,(-1.62,2.42),1.5,1),mk.text_decal('30 кВ',(-1.72,1.48),.5,1,(205,208,205)),
           mk.text_decal('НИИ «ЗАРЯ»',(-.62,6.4),.33,-1,(38,44,48)),mk.image_decal(hz,(-3.8,2.42),1.5,-1),mk.text_decal('НЕ ВСКРЫВАТЬ',(-3.78,1.72),.265,-1,(205,208,205))):
    t=dc(pos,np.where(ok[...,None],nrm,0),t)
t=(np.clip(t,0,255)/255)**1.16*255*1.04; t=np.clip(t,0,255).astype(np.uint8); cabm=cab|cl
# ---------- нарезка
def clip(T,ax,c,s=1):
    """оставить s*(x[ax]-c)>=0; вернуть (внутри, снаружи, отрезки)"""
    D=s*(T[...,ax]-c); D=np.where(np.abs(D)<1e-6,1e-6,D); pos_=D>0; n=pos_.sum(1); A=[T[n==3]]; B=[T[n==0]]; seg=[]
    for tr,dd,pp in zip(T[(n>0)&(n<3)],D[(n>0)&(n<3)],pos_[(n>0)&(n<3)]):
        i=[j for j in range(3) if pp[j]!=(pp.sum()==2)][0]; j,k=(i+1)%3,(i+2)%3
        q=lambda a,b:tr[a]+(tr[b]-tr[a])*(dd[a]/(dd[a]-dd[b])) if a<b else tr[b]+(tr[a]-tr[b])*(dd[b]/(dd[b]-dd[a]))
        p1,p2=q(i,j),q(i,k); one=np.array([[tr[i],p1,p2]]); two=np.array([[p1,tr[j],tr[k]],[p1,tr[k],p2]])
        (A if pp[i] else B).append(one); (B if pp[i] else A).append(two); seg.append((p1[:3],p2[:3]))
    return np.concatenate(A),np.concatenate(B),seg
CAPUV=None
def cap(seg,ax,c,s):
    """крышка среза; s — знак наружной нормали; текстура — сталь с отдельной заплатки (uv метим −1, заполним после атласа)"""
    o=[a for a in range(3) if a!=ax]; ls=[LineString([np.round(a[o],4),np.round(b[o],4)]) for a,b in seg if np.linalg.norm(np.round(a[o],4)-np.round(b[o],4))>0]
    pol=list(polygonize(unary_union(ls))); ou=[]
    full=[Polygon(p.exterior) for p in pol]
    for p in pol:
        if p.area<1e-4: continue
        r=p.representative_point(); dep=sum(q.contains(r) for q in full if q.area>=p.area-1e-9)
        if dep%2==0: continue
        rings=[np.array(p.exterior.coords)[:-1]]+[np.array(h.coords)[:-1] for h in p.interiors]
        V=np.vstack(rings); tri=earcut.triangulate_float64(V,np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1,3)
        Q=np.zeros((len(tri),3,8)); Q[...,o[0]]=V[tri][...,0]; Q[...,o[1]]=V[tri][...,1]; Q[...,ax]=c; Q[...,5+ax]=s
        Q[...,3]=-1-(V[tri][...,0]%1000)*0; Q[...,4]=0
        f=np.cross(Q[:,1,:3]-Q[:,0,:3],Q[:,2,:3]-Q[:,0,:3])[:,ax]*s<0; Q[f]=Q[f][:,::-1]; ou.append(Q)
    return np.concatenate(ou) if ou else np.zeros((0,3,8))
def split(T,box,planes):
    """box(центры)->участвуют; planes [(ax,c,s)]: часть = пересечение полупространств; с обеих сторон крышки"""
    c=T[...,:3]; near=box(c); rest=[T[~near]]; cur=T[near]; caps=[]; rc=[]
    for ax,v,s in planes:
        cur,outp,seg=clip(cur,ax,v,s); rest.append(outp); 
        if seg: caps.append(cap(seg,ax,v,-s)); rc.append(cap(seg,ax,v,s))
    return np.concatenate([cur]+caps),np.concatenate(rest+rc)
allv=lambda f:(lambda c:f(c).any(1))
B={}
B['stock_default'],T=split(T,allv(lambda c:c[...,2]>8.3),[(2,8.48,1)])
B['mag_standard'],T=split(T,allv(lambda c:(c[...,1]<4.8)&(c[...,2]<-.55)&(c[...,2]>-5.2)),[(1,4.66,-1)])
B['grip'],T=split(T,allv(lambda c:(c[...,1]<5.8)&(c[...,2]>2.9)&(c[...,2]<8)),[(1,5.62,-1),(2,3.22,1)])
B['bolt'],T=split(T,lambda c:((c[...,0]>.9)&(c[...,2]<-.95)&(c[...,2]>-3.3)&(c[...,1]>7.95)&(c[...,1]<8.5)).any(1),[(0,1.06,1)])
B['selector'],T=split(T,lambda c:((c[...,0]>.9)&(c[...,2]<5.1)&(c[...,2]>4.0)&(c[...,1]>7.2)&(c[...,1]<7.75)).any(1),[(0,1.05,1)])
_,T=split(T,allv(lambda c:(c[...,1]>9.1)&(c[...,2]>5.9)&(c[...,2]<7.1)),[(1,9.2,1)])
_,T=split(T,allv(lambda c:(c[...,1]>9.0)&(c[...,2]>-25.95)&(c[...,2]<-24.1)),[(1,9.06,1)])
B['cover'],T=split(T,allv(lambda c:(c[...,1]>8.4)&(c[...,2]>-5.6)&(c[...,2]<8.5)),[(1,8.6,1),(2,-5.5,1)])
HG,T=split(T,allv(lambda c:(c[...,1]<5.8)&(c[...,2]<-11.6)&(c[...,2]>-24.8)),[(1,5.6,-1),(2,-11.75,-1)])
c=T[...,:3].mean(1); uc=np.clip((T[...,3:5].mean(1)*S).astype(int),0,S-1); cb=cabm[uc[:,1],uc[:,0]]&(np.hypot(c[:,0],c[:,1]-AX)>1.4)&(T[:,0,3]>-.5)&(np.abs(c[:,0])>.95)&(c[:,2]<-4)
B['handguard_default']=np.concatenate([HG,T[cb]]); T=T[~cb]; c=c[~cb]
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as CC
_,vi=np.unique(np.round(T[...,:3].reshape(-1,3),3),axis=0,return_inverse=True); vi=vi.reshape(-1,3); g_=coo_matrix((np.ones(len(vi)*2),(np.r_[vi[:,0],vi[:,1]],np.r_[vi[:,1],vi[:,2]])),shape=(vi.max()+1,)*2); _,lb=CC(g_,False); lt=lb[vi[:,0]]; sm=(np.bincount(lt)[lt]<90)&(c[:,2]<-4)&(c[:,2]>-25)
B['handguard_default']=np.concatenate([B['handguard_default'],T[sm]]); T=T[~sm]; c=c[~sm]; B['barrel']=T[c[:,2]<-5.6]; B['lower']=T[c[:,2]>=-5.6]
# ---------- свои точные детали (mk)
M=mk.Model(); b=0.03
for s in (1,-1):                                                    # мушка с ушками, целик с прорезью
    mk.tube(M,'cover','steel',.2,*sorted((s*.5,s*.72)),'x',(0,9.48,6.5),n=18,bevel=.04)
    mk.plate(M,'cover','steel',[(6.2,9.35),(6.8,9.35),(6.65,10.2),(6.35,10.2)],*sorted((s*.36,s*.5)),'x',fillet=.06,bevel=b,steps=2)
mk.plate(M,'cover','steel',[(6.0,9.12),(7.0,9.12),(6.9,9.4),(6.1,9.4)],-.5,.5,'x',fillet=.06,bevel=.05,steps=2)
mk.plate(M,'cover','steel',[(-.46,9.35),(.46,9.35),(.46,SY),(.15,SY),(.13,SY-.36),(-.13,SY-.36),(-.15,SY),(-.46,SY)],6.42,6.58,'z',bevel=.02,steps=1)
# верх аккумулятора: горловина, контакты, изоляторы; шахта в коробке
mk.plate(M,'mag_standard','steel',[(-4.4,4.6),(-1.0,4.6),(-1.0,5.35),(-4.4,5.35)],-.62,.62,'x',fillet=.08,bevel=.05)
mk.box(M,'mag_standard','poly',-.45,.45,5.3,5.42,-4.1,-1.3,r=.04)
for z in (-3.7,-2.7,-1.7): mk.lathe(M,'mag_standard','brass',[(0,0),(.2,0),(.2,.1),(.12,.16),(0,.16)],'y',(0,5.4,z),n=14)
import clean62; clean62.build(M)
# огоньки заряда на конденсаторах и свечение в канале
for s in (1,-1):
    for i in range(5):
        z=-21.2+i*1.72; mk.plate(M,'handguard_default','steel',[(z-.36,4.82),(z+.36,4.82),(z+.36,5.12),(z-.36,5.12)],*sorted((s*1.40,s*1.52)),'x',bevel=.03,steps=1)
        GLOWQ=mk.plate(M,'handguard_default','glow',[(z-.26,4.9),(z+.26,4.9),(z+.26,5.04),(z-.26,5.04)],*sorted((s*1.50,s*1.545)),'x',bevel=0.0,steps=1)
# два тонких жёлтых провода от коробки к батареям, между красным и чёрным
mk.MATS['cable_y']=dict(base=(22,150,205),var=8,wear=0.15,metal=(70,170,210),grime=0.6)
for s,dy,dz in ((1,0,0),(-1,0,0)):
    mk.sweep(M,'handguard_default','cable_y',[(s*.4,5.22,-4.75),(s*.4,5.15,-5.5),(s*.36,4.86+dy,-7.2+dz),(s*.3,4.68+dy,-9.0+dz),(s*.27,4.76,-10.8),(s*.245,4.95,-12.1),(s*.245,5.0,-13.0)],.1,n=10,steps=6)
    mk.lathe(M,'handguard_default','brass',[(0,-5.28),(.15,-5.28),(.17,-5.2),(.17,-4.9),(0,-4.9)],'z',(s*.4,5.18,0),n=12)
    mk.lathe(M,'handguard_default','bare',[(0,-12.55),(.15,-12.55),(.16,-12.45),(.16,-12.2),(.13,-12.1),(0,-12.1)],'z',(s*.245,4.965,0),n=12)
yw=np.vstack([q['P'] for q in M.parts if q['mat']=='cable_y']); yw=yw[np.abs(yw[:,2]+9.0)<.12]; yc=(yw[:,1].min()+yw[:,1].max())/2; xw=np.abs(yw[:,0]).max(); print('держатель: центр',yc.round(3),'провода по y',[(yw[yw[:,0]*s>0][:,1].min().round(3),yw[yw[:,0]*s>0][:,1].max().round(3)) for s in (1,-1)])
mk.box(M,'handguard_default','poly',-xw-.08,xw+.08,yc-.18,yc+.18,-9.12,-8.88,r=.05)            # держатель: провода ровно по центру
# разбитый прибор: погнутая стрелка, торчащие оборванные проводки
mk.sweep(M,'lower','cable',[(-1.2,6.95,-2.5),(-1.24,7.2,-2.95),(-1.3,7.22,-3.2),(-1.52,7.42,-3.42)],.03,n=6,steps=4)
mk.sweep(M,'lower','cable_r',[(-1.12,7.45,-1.95),(-1.3,7.55,-1.9),(-1.48,7.38,-1.8),(-1.55,7.15,-1.86)],.04,n=6,steps=4)
mk.sweep(M,'lower','copper',[(-1.12,7.3,-2.1),(-1.34,7.25,-2.12),(-1.5,7.4,-2.2)],.028,n=6,steps=4)
DC=[mk.text_decal('ИЗД. 62',(2.2,6.6),.62,1,(34,40,44)),mk.text_decal('№ 0017',(-1.1,6.6),.42,1,(34,40,44)),mk.text_decal('НИИ «ЗАРЯ»',(-.5,6.42),.34,-1,(34,40,44))]
clean62.density(M); mt,DD=mk.bake(M,3072,decals=DC); print('плотность коробки',round(DD))
B={k:v for k,v in B.items() if k in('stock_default','mag_standard','grip')}
# мушка и целик вдвое меньше; линия прицеливания SY2 общая
SY2=9.91
for p in M.parts:
    q=p['P']; front=False and q[:,1].min()>8.95 and q[:,2].min()>-26.2 and q[:,2].max()<-24.1
    if not(front or (p['bone']=='cover' and q[:,2].min()>5.9)): continue
    b0,zc=(9.0,-25.05) if front else (9.2,6.5); q=q.copy(); q[:,0]*=.5; q[:,2]=zc+(q[:,2]-zc)*.5; q[:,1]=b0+(q[:,1]-b0)*(SY2-b0)/(SY-b0); p['P']=q
# ---------- общий атлас 4096x3072: Meshy 3072, справа 1024: mk + заплатка стали + разряды
A=np.zeros((3072,6144,4),np.uint8); A[...,3]=255; A[:,:3072,:3]=cv2.resize(t,(3072,3072),interpolation=cv2.INTER_AREA); hh_=np.where(mt.reshape(3072,-1).max(1)>0)[0].max(); print('строк',hh_); assert hh_<2232; A[:2240,3072:,:3]=mt[:2240]
rng=np.random.default_rng(1); no=sum(cv2.resize(rng.normal(0,1,(k,k)).astype(np.float32),(1024,1024),interpolation=cv2.INTER_CUBIC)*a for k,a in ((8,9),(40,5),(300,4)))
A[2240:3072,3072:4096,:3]=np.clip(np.array([50,54,54])+no[:832,:,None],0,255)
out={}
for k,Tb in B.items():
    Tb=Tb.copy(); cp=Tb[...,3]<-.5; u=Tb[...,3]*.5; v=Tb[...,4].copy()
    a=Tb[...,5:8]; q=np.where(np.abs(a[...,0])>.5,Tb[...,1],Tb[...,0]); w=np.where(np.abs(a[...,2])>.5,Tb[...,1],Tb[...,2])
    u=np.where(cp,(3092+((q-q.min())*88 if q.size else 0))/6144+(0),u); v=np.where(cp,(2262+((w-w.min())*88 if w.size else 0)%780)/3072,v); Tb[...,3]=u; Tb[...,4]=v; out[k]=[Tb]
for p in M.parts:
    x=np.c_[p['P'],.5+p['UV'][:,0]*.5,p['UV'][:,1],p['N']][p['I']]; nm=p['bone']+('_glow_illuminated' if p['mat']=='glow' else ''); out.setdefault(nm,[]).append(x)
# циферблат (свой рисунок, диск в глубине) и осколки стекла по ободу; картинки — в свободном углу атласа
import dial62; A[2262:3062,4110:4910,:3]=dial62.dial(800); A[2262:2662,4925:5105,:3]=dial62.glass(400,180)
uvd=lambda a,b:((4110+a*800)/6144,(2262+b*800)/3072); cz,cy,rz,ry=-2.45,7.35,1.02,1.02; an=np.linspace(0,2*np.pi,49)
ring=[(-1.225,cy+ry*np.sin(a),cz+rz*np.cos(a))+uvd(.5+.5*np.cos(a),.5-.5*np.sin(a))+(-1,0,0) for a in an]; ce=(-1.225,cy,cz)+uvd(.5,.5)+(-1,0,0)
out['lower'].append(np.array([[ce,ring[i],ring[i+1]] for i in range(48)],float))
rg=np.random.default_rng(12); sh=[]; a=-.35
while a<np.pi+.35:                                                      # осколки: клинья от обода к центру, часть выпала
    da=rg.uniform(.1,.3); Lk=0 if rg.random()<.16 else rg.uniform(.18,.62)*(1.25 if 1.9<a<3 else .8)
    if Lk:
        am=a+da*rg.uniform(.2,.8); x=-1.37+rg.uniform(-.03,.03); pt=lambda q,k:(cy+ry*k*np.sin(q),cz+rz*k*np.cos(q)); o=[pt(a,1.03),pt(a+da,1.03),pt(am,1-Lk)]
        u0=rg.uniform(0,.6); uv=[((4929+u0*170)/6144,2266/3072),((4929+(u0+.35)*170)/6144,2266/3072),((4929+(u0+.2)*170)/6144,(2266+Lk*380)/3072)]
        F_=[(x,)+o[i]+uv[i]+(-.96,.2,.2) for i in range(3)]; K_=[(x+.035,)+o[i]+uv[i]+(1,0,0) for i in range(3)]; sh+=[F_,K_[::-1]]
        for i in range(3):
            j=(i+1)%3; e=lambda p:(p[0],p[1],p[2],4927/6144,2264/3072,-.5,.8,.2); sh+=[[e(F_[i]),e(K_[i]),e(F_[j])],[e(F_[j]),e(K_[i]),e(K_[j])]]
    a+=da
out['lower'].append(np.array(sh,float))
out={k:np.concatenate(v) for k,v in out.items()}
out={k:v[np.linalg.norm(np.cross(v[:,1,:3]-v[:,0,:3],v[:,2,:3]-v[:,0,:3]),axis=1)>1e-9] for k,v in out.items()}
for k,v in out.items(): print(k,len(v),v[...,:3].reshape(-1,3).min(0).round(2),v[...,:3].reshape(-1,3).max(0).round(2))
print('итого',sum(map(len,out.values()))); pickle.dump(out,open('parts.pkl','wb')); cv2.imwrite('atlas.png',A)
