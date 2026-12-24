"""Рука от первого лица: кисть MakeHuman (CC0) с костями пальцев, кожа и перчатки в высоком разрешении, рукав каждой одежды.
python3 arm.py → arms/pkg/assets/stalarms/human/{arm.bin, sleeve_<форма>.bin, skin.jpg, glove.png, rubber.png, sleeve_<ид>.jpg}; /tmp/arm_*.jpg
Оси — как у камеры: x вправо, y вверх, −z вперёд; метры; рука правая, левая — зеркало."""
import sys; sys.path.insert(0,'/home/claude/escape-from-zone-/dev/src/armor')
from body import *; import xatlas
from scipy.spatial import cKDTree
OA=R+'face/pkg/assets/stalface/human/'; os.makedirs(OA,exist_ok=True)
SPEC={'macrodetails/caucasian-male-young':1,'macrodetails/universal-male-young-maxmuscle-averageweight':.45}
V0=body(SPEC); K3=np.array([-.1,.1,-.1]); VR=V0*K3; RS=np.array([n.endswith('.R') for n in ORD])
JN=lambda n,e='head':VR[SK['joints'][BN[n][e]]].mean(0)
NB=['up','fore','twist','hand']+[f'f{i}{j}' for i in range(1,6) for j in range(1,4)]
JO=np.array([JN('upperarm01.R'),JN('lowerarm01.R'),JN('lowerarm02.R'),JN('wrist.R')]+[JN(f'finger{i}-{j}.R') for i in range(1,6) for j in range(1,4)]); TIP_=np.array([JN(f'finger{i}-3.R','tail') for i in range(1,6)])
def bmap():
    M=np.zeros((len(ORD),19),np.float32)
    for n in ORD:
        if not n.endswith('.R'): M[IX[n],0]=1; continue
        if n.startswith(('upperarm','shoulder','clavicle')): k=0
        elif n.startswith('lowerarm01'): k=1
        elif n.startswith('lowerarm02'): k=2
        elif n.startswith('finger'): k=4+(int(n[6])-1)*3+int(n[8])-1
        elif n.startswith(('wrist','metacarpal')): k=3
        else: k=0
        M[IX[n],k]=1
    return M
BM=bmap(); nrm=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
k3=JO[4+6]; H0=nrm(JO[4+6]-JO[3]); A0=JO[4+3]-JO[4+12]; A0=nrm(A0-H0*(A0@H0)); PN0=np.cross(H0,A0); PN0*=np.sign(((TIP_[1:]-JO[[4+3,4+6,4+9,4+12]]).mean(0))@PN0)      # пальцы, к большому пальцу, ладонь
def F3(i): return JO[4+i*3:4+i*3+3]
def faxes(i):
    """оси сгиба и разведения пальца i в покое"""
    j=F3(i); t=TIP_[i]
    if i==0:
        d1=nrm(j[2]-j[0]); fl=nrm(np.cross(d1,PN0*.55+A0*-.85)); return fl,nrm(np.cross(fl,d1))
    d1=nrm(j[1]-j[0]); fl=nrm(np.cross(d1,PN0)); return fl,nrm(PN0)
AX=[faxes(i) for i in range(5)]
def qr(ax,a): c=np.cos(a);s=np.sin(a);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+s*K+(1-c)*K@K
def fk(p,H=np.eye(4)):
    """p — 20 углов: на палец (сгиб1, вбок, сгиб2, сгиб3) → матрицы 19 костей; H — кисть"""
    G=np.tile(np.eye(4),(19,1,1)); G[3]=H; G[2]=H
    for i in range(5):
        fl,sp=AX[i]; a=p[i*4:i*4+4]; M=H
        for j,q in enumerate((qr(sp,a[1])@qr(fl,a[0]),qr(fl,a[2]),qr(fl,a[3]))):
            o=JO[4+i*3+j]; T=np.eye(4); T[:3,:3]=q; T[:3,3]=o-q@o; M=M@T; G[4+i*3+j]=M
    return G
# углы «от покоя»: покой MakeHuman чуть согнут
POSE=dict(open=[-.10,.10,-.10,-.15]+sum([[-.22,s,-.28,-.12] for s in (.10,.0,-.09,-.20)],[]),
 relaxed=[.05,.0,.10,.15]+sum([[.10+.05*k,s,.16+.05*k,.10] for k,s in enumerate((.02,.0,-.02,-.04))],[]),
 fist=[.55,-.55,.55,.75]+sum([[1.12,s,1.42,.92] for s in (-.02,.0,.03,.06)],[]),
 point=[.35,-.25,.35,.45]+[-.05,.0,-.10,-.05]+sum([[1.12,s,1.40,.9] for s in (.0,.03,.06)],[]))
def _thumb():
    from scipy.optimize import minimize
    p=np.array(POSE['fist'],float); G=fk(p); w=lambda k,x:(G[k]@np.r_[x,1])[:3]; a,b=w(8,F3(1)[1]),w(8,F3(1)[2]); c,d=w(11,F3(2)[1]),w(11,F3(2)[2]); out=nrm(np.cross(b-a,A0)); out*=np.sign(out@nrm(((a+b)/2-w(3,JO[3])))+.0) or 1; q1=(a+b)/2+PN0*.0; tgt=(c+d)/2
    o=nrm((a+b)/2-w(7,F3(1)[0])*1.0); o=nrm(o-nrm(b-a)*(o@nrm(b-a))); T1=(c*.45+d*.55)+o*.016; T2=(a+b)/2+o*.018
    def f(x): q=p.copy(); q[:4]=x; g=fk(q); t=(g[6]@np.r_[TIP_[0],1])[:3]; m=(g[6]@np.r_[F3(0)[2],1])[:3]; return ((t-T1)**2).sum()*1e4+((m-T2)**2).sum()*4e3+.004*((x-[.4,-.3,.5,.6])**2).sum()
    r=minimize(f,[.5,-.4,.5,.6],method='Nelder-Mead',options=dict(maxiter=2500,xatol=1e-4,fatol=1e-7)); POSE['fist'][:4]=list(map(float,r.x)); print('большой палец',r.x.round(2),r.fun.round(4))
_thumb()
# ------------------------------------------------------------------ сетка
def cc(P,U,Wt,F):
    """одно деление Катмулла — Кларка: места, развёртка, веса; F [n,4,2]"""
    n=len(P); fp=P[F[:,:,0]].mean(1); fw=Wt[F[:,:,0]].mean(1); E={}; eid=np.zeros((len(F),4),int); EF=[]
    for f in range(len(F)):
        for k in range(4):
            a,b=F[f,k,0],F[f,(k+1)%4,0]; key=(a,b) if a<b else (b,a)
            if key not in E: E[key]=len(E); EF.append([])
            eid[f,k]=E[key]; EF[E[key]].append(f)
    ek=np.array(list(E)); em=P[ek].mean(1); ew=Wt[ek].mean(1); two=np.array([len(x)==2 for x in EF]); ep=em.copy(); f2=np.array([x if len(x)==2 else [0,0] for x in EF]); ep[two]=(em[two]*2+fp[f2[two]].sum(1))/4
    # старые вершины
    cnt=np.zeros(n); Fs=np.zeros_like(P); np.add.at(Fs,F[:,:,0].ravel(),np.repeat(fp,4,0)); np.add.at(cnt,F[:,:,0].ravel(),1); Es=np.zeros_like(P); ec=np.zeros(n); np.add.at(Es,ek.ravel(),np.repeat(em,2,0)); np.add.at(ec,ek.ravel(),1); m=np.maximum(cnt,1)[:,None]; vp=(Fs/m+2*Es/np.maximum(ec,1)[:,None]+(m-3)*P)/m
    bd=np.zeros(n,bool); bd[ek[~two].ravel()]=True; Bs=np.zeros_like(P); bc=np.zeros(n); np.add.at(Bs,ek[~two].ravel(),np.repeat(em[~two],2,0)); np.add.at(bc,ek[~two].ravel(),1); vp[bd]=(Bs[bd]/bc[bd][:,None]+P[bd])/2
    P2=np.vstack([vp,ep,fp]); W2=np.vstack([Wt,ew,fw]); ne=len(ek); uu=U[F[:,:,1]]; U2=np.zeros((len(F)*9,2)); base=np.arange(len(F))*9; U2[base[:,None]+np.arange(4)]=uu; U2[base[:,None]+4+np.arange(4)]=(uu+np.roll(uu,-1,1))/2; U2[base+8]=uu.mean(1); o=[]
    for k in range(4): o.append(np.stack([np.stack([F[:,k,0],base+k],1),np.stack([n+eid[:,k],base+4+k],1),np.stack([n+ne+np.arange(len(F)),base+8],1),np.stack([n+eid[:,(k+3)%4],base+4+(k+3)%4],1)],1))
    return P2,U2,W2,np.stack(o,1).reshape(-1,4,2)
WM=W0@BM; WM/=np.maximum(WM.sum(1,keepdims=True),1e-6); uvb=BT.copy(); uvb[:,1]=1-uvb[:,1]
rf=W0[BF[:,:,0]].mean(1); armR=(rf[:,RS&np.array([n.startswith(('upperarm','lowerarm','wrist','metacarpal','finger')) for n in ORD])].sum(1)>.6); fc=VR[BF[:,:,0]].mean(1)
# только правая рука от середины плеча; плоскость среза
el,sh,wr=JO[1],JO[0],JO[3]; du=nrm(sh-el); keep=armR&(((fc-el)@du)<.17); FA=BF[keep]
uh=uvb[FA[:,:,1]].mean(1); HAND_UV=uh[:,1]>.79                      # остров кисти (низ картинки) и острова руки (вверху)
def compact(P,F,Wt):
    k,i=np.unique(F[:,:,0],return_inverse=True); G=F.copy(); G[:,:,0]=i.reshape(F.shape[:2]); return P[k],G,Wt[k]
Ps,Fs,Ws=compact(VR,FA,WM); Us=skinuv(FA).reshape(-1,2); Fs[:,:,1]=np.arange(len(Us)).reshape(-1,4)
P1,U1,W1,F1_=cc(Ps,Us,Ws,Fs)
def vnorm(P,F):
    n=np.zeros_like(P); a=np.cross(P[F[:,2,0]]-P[F[:,0,0]],P[F[:,3,0]]-P[F[:,1,0]])
    for k in range(4): np.add.at(n,F[:,k,0],a)
    return nrm(n)
def weld(P,F):
    """нормали без швов: совпавшие точки — одна"""
    _,i=np.unique(np.round(P,6),axis=0,return_inverse=True); return i.ravel()
N1=vnorm(P1,F1_)
if (N1*(P1-P1.mean(0))).sum()<0 and 0: N1=-N1
# ------------------------------------------------------------------ координаты кожи
def coords(P):
    """ближайший палец, путь вдоль него от костяшки (м), сторона (тыл +1 … ладонь −1), бок, расстояние до оси"""
    best=np.full(len(P),9.); fi=np.full(len(P),-1); s=np.zeros(len(P)); rad=np.zeros_like(P)
    for i in range(5):
        c=np.vstack([F3(i),TIP_[i][None]]); acc=0
        for j in range(3):
            d=c[j+1]-c[j]; L_=np.linalg.norm(d); t=np.clip(((P-c[j])@d)/L_**2,0 if j else -.6,1 if j<2 else 1.4); r=P-c[j]-t[:,None]*d; q=np.linalg.norm(r,axis=1); m=q<best; best[m]=q[m]; fi[m]=i; s[m]=acc+t[m]*L_; rad[m]=r[m]; acc+=L_
    bk=np.zeros_like(P); sd=np.zeros_like(P)
    for i in range(5):
        fl,sp=AX[i]; d=nrm(F3(i)[1]-F3(i)[0]); m=fi==i; n=np.cross(d,fl) if i else np.cross(d,fl); n=n*(-np.sign(n@(PN0 if i else (PN0*.55-A0*.85)))); bk[m]=nrm(n); sd[m]=fl
    u=nrm(rad); return fi,s,(u*bk).sum(1),(u*sd).sum(1),best
JS=np.array([[0,np.linalg.norm(F3(i)[1]-F3(i)[0]),np.linalg.norm(F3(i)[1]-F3(i)[0])+np.linalg.norm(F3(i)[2]-F3(i)[1])] for i in range(5)]); LEN=np.array([JS[i,2]+np.linalg.norm(TIP_[i]-F3(i)[2]) for i in range(5)])
g1=lambda x,w:np.exp(-(x/w)**2)
def rid(P,f,s,w):
    """тонкие извилистые линии: 1 на линии"""
    return ss(w,0,np.abs(vn(P,f,s,3)-.5))
def seg(P,a,b,wob=0,s=0):
    d=b-a; t=np.clip(((P-a)@d)/(d@d),0,1); return np.linalg.norm(P-a-t[:,None]*d,axis=1)+(wob*(vn(P,120,s,2)-.5) if wob else 0),t
def texel(P,U,F,N,size):
    T=tri(F); i,b=uvr(U[T[:,:,1]].reshape(-1,6),size,size); m=i>=0; j=i[m]; w=np.hstack([1-b[m].sum(1,keepdims=True),b[m]])[:,:,None]; p=(P[T[j][:,:,0]]*w).sum(1); n=nrm((N[T[j][:,:,0]]*w).sum(1)); return m,j,w,p,n
def skin():
    m,j,w,P,N=texel(P1,U1,F1_,N1,SZ); T=tri(F1_); yy,xx=np.divmod(np.where(m)[0],SZ); print('точек',len(P)); fi,s,bk,sd,rr=coords(P); D=P*10
    # исходный снимок: только крупные пятна
    A=np.zeros((len(P),3),np.float32); src=tex('skin_middleage_caucasian_male_bare.jpg').astype(np.float32); h=(yy<BH[1]+BH[3]+6); u=np.stack([(xx+.5),(yy+.5)],1); uh_=(u-BH[:2])/BH[2:]*(HH-HL)+HL; ua=(u-BF_[:2])/BF_[2:]*(AH_-AL)+AL; q=np.where(h[:,None],uh_,ua); lo=cv2.GaussianBlur(src,(0,0),3.2); A=bil(lo,q[:,0],q[:,1]); hi=(bil(src,q[:,0],q[:,1])-A).mean(1); A=A/np.median(A[h],0)
    base=np.array([112,140,186],np.float32); g=A.mean(1,keepdims=True); A=np.where(h[:,None],g**.55*(A/g)**.6,g**.5*(A/g)**.5); C=base*A; n1,n2,n3=vn(P,35,1,4),vn(P,120,2,3),vn(P,420,3,3)
    palm=ss(.25,-.35,-(N@PN0)); pal=ss(-.15,.45,N@PN0)*(h)                         # ладонная сторона
    fing=(fi>=0)&(s>-.004)&h&(rr<.016); ft=np.where(fing,s/LEN[fi],0)
    C*=(1+(n1-.5)*.20+(n2-.5)*.12+(n3-.5)*.05)[:,None]
    C=C*(1-pal[:,None])+C*np.array([1.00,.97,1.0])*pal[:,None]*1.0; back=(1-pal)
    C*=1-back[:,None]*np.array([.06,.035,.01])                                    # загар на тыле
    # костяшки и кончики краснее
    red=np.zeros(len(P)); H_=np.zeros(len(P))                                   # H_ — рельеф (м)
    for i in range(5):
        f=fing&(fi==i); r=np.zeros(len(P))
        for k in range(3 if i else 2):
            jj=JS[i,k if i else k+1]; x=s-jj; w_=(.0085,.0062,.0048)[k]; b_=ss(.05,.65,bk)
            red+=f*g1(x-.001,w_)*b_*(.55 if k else .7)
            if k or i==0:                                                      # складки над суставом: 6 дуг
                for z in range(-3,4): 
                    amp=(1-abs(z)/4.2)*(.00022 if k<2 else .00013); off=z*w_*.30+(vn(P,260,40+i*7+z+k*3,2)-.5)*.0016+.0012*(sd*sd)*np.sign(z+.01); H_-=f*b_*amp*g1(x-off,.00030)*(.5+vn(P,300,z+9,2))
                H_+=f*b_*.00018*g1(x,w_*.9)
            pb=ss(-.05,-.6,bk); H_-=f*pb*.00020*g1(x-.0005+(vn(P,160,60+i+k,2)-.5)*.0014,.00042); H_-=f*pb*.00011*g1(x+.0021+(vn(P,160,70+i+k,2)-.5)*.0014,.00035)*(k<2)   # сгибы на ладони
        red+=f*ss(LEN[i]-.018,LEN[i],s)*.45*(bk<.35)
    # линии ладони: место в плоскости кисти
    W_=JO[3]; pu=(P-W_)@H0; pv=(P-W_)@A0; hl=np.linalg.norm(JO[10]-W_)
    def line(pts,wd,dp):
        nonlocal H_
        pts=np.array(pts)*[hl,.042]; d=np.full(len(P),9.)
        t=np.linspace(0,1,24); c=(1-t)[:,None]**2*pts[0]+2*((1-t)*t)[:,None]*pts[1]+t[:,None]**2*pts[2]
        for a,b in zip(c[:-1],c[1:]): e=b-a; k=np.clip(((pu-a[0])*e[0]+(pv-a[1])*e[1])/(e@e),0,1); d=np.minimum(d,np.hypot(pu-a[0]-k*e[0],pv-a[1]-k*e[1]))
        H_-=pal*(~fing|(s<.004))*dp*.24*(.8+.3*vn(P,90,15,2))*g1(d+(vn(P,150,5,2)-.5)*.0030,wd)
    line([(.96,.55),(.60,.42),(.10,.10)],.0006,.00055); line([(.95,.62),(.70,.35),(.52,-.75)],.0005,.00045); line([(.78,-.98),(.70,-.2),(.95,.28)],.0005,.0005); line([(.10,-.1),(.35,-.05),(.70,-.35)],.0004,.0002); line([(.02,-.6),(.03,0),(.02,.6)],.0006,.0004); line([(-.06,-.6),(-.05,0),(-.06,.6)],.0005,.00028)
    # вены и сухожилия на тыле и предплечье
    vein=np.zeros(len(P)); el_=JO[1]; fa=nrm(W_-el_); far=(P-el_)@fa; bm=back*(~fing)
    K=[JO[4+3*i] for i in range(5)]; c0=(P-W_)
    paths=[]; mid=lambda a,b,t:a*(1-t)+b*t
    b0=W_-H0*.0+A0*.006; b1=W_-A0*.012; g_=[mid(K[1],K[2],.5),mid(K[2],K[3],.5),mid(K[3],K[4],.5)]
    c1=mid(W_,g_[0],.45)+A0*.004; c2=mid(W_,g_[1],.35); paths+=[(g_[0]-H0*.006,c1),(c1,b0),(g_[1]-H0*.004,c2),(c2,c1),(g_[2]-H0*.004,mid(W_,g_[2],.4)),(mid(W_,g_[2],.4),b1),(c2,b1),(b0,W_-fa*.06+A0*.012),(b1,W_-fa*.05-A0*.004),(W_-fa*.06+A0*.012,W_-fa*.13+A0*.004),(W_-fa*.05-A0*.004,W_-fa*.13+A0*.004),(W_-fa*.13+A0*.004,W_-fa*.21+A0*.016)]
    for k,(a,b) in enumerate(paths):
        # расстояние вдоль поверхности: проекция на плоскость, перпендикулярную нормали кисти
        n_=-PN0; pp=lambda x:x-np.outer(x@n_,n_) if x.ndim>1 else x-(x@n_)*n_
        A_,B_=pp(a),pp(b); Q=pp(P); d=B_-A_; t=np.clip(((Q-A_)@d)/(d@d),0,1); sid=nrm(np.cross(d,n_)); r=np.linalg.norm(Q-A_-t[:,None]*d+sid*(((vn(P,70,80+k,2)-.5)*.022)*np.sin(np.pi*t))[:,None],axis=1); vein=np.maximum(vein,g1(r,.0021)*ss(.30,.62,vn(P,45,90+k,2)))
    vein*=bm*ss(.1,.5,-(N@PN0)); H_+=vein*.00016; C*=1-vein[:,None]*np.array([-.01,.045,.11])*.8
    for i in range(1,5): d,t=seg(P-np.outer((P-W_)@PN0,PN0),(W_+H0*.012+A0*(.006*(2.4-i)))-0*PN0,K[i]-((K[i]-W_)@PN0)*PN0); H_+=bm*g1(d,.0022)*ss(.02,.3,t)*.00015*h
    # узор кожи: мелкие ромбы на тыле, бороздки на ладони
    c_=cell(P,900,5); H_-=(.35+.65*back)*.00008*ss(.35,.85,c_)*(1-.7*pal); H_-=back*rid(P,330,21,.045)*.00008; H_-=back*rid(P,180,22,.03)*.00009
    fpv=np.sin((s*np.where(fi>=0,1,0)+sd*.004+(n2-.5)*.004)*2*np.pi/.0011); H_+=pal*fing*fpv*.000012; H_-=pal*rid(P,150,23,.03)*.00003
    # ногти
    nail=np.zeros(len(P)); edge=np.zeros(len(P)); lun=np.zeros(len(P)); tipw=np.zeros(len(P))
    for i in range(5):
        f=(fi==i)&h; L_=LEN[i]; w_=(.0072,.0058,.0061,.0057,.0048)[i]; l_=(.0125,.0105,.0112,.0105,.0088)[i]; c=L_-l_*.50+.0004; x=(s-c)/(l_*.56); lat=sd*rr/w_; e=(np.abs(x)**3.2+np.abs(lat)**3.2)**(1/3.2); on=f&(bk>.05); nail+=on*ss(1.0,.93,e); edge+=on*g1(e-1.02,.05); lun+=on*ss(1.,.93,e)*ss(-.55,-.75,x+.18*lat**2); tipw+=on*ss(1.,.93,e)*ss(.70,.80,x+.10*lat**2)
    nail=np.clip(nail,0,1); C=C*(1-nail[:,None])+np.array([132,150,204])*(1+(n2-.5)[:,None]*.10)*nail[:,None]; C=C*(1-.35*lun[:,None])+np.array([168,178,200])*.35*lun[:,None]; C=C*(1-.75*tipw[:,None])+np.array([120,142,158])*.75*tipw[:,None]; H_=H_*(1-nail)-edge*.00016+nail*.00012; C*=1-edge[:,None]*np.array([.30,.26,.20])*.45
    red=np.clip(red*(1-nail)*(.6+.8*n1),0,1); C*=1-red[:,None]*np.array([.20,.17,.02])
    # рельеф → свет: впадины темнее и краснее, бугры светлее
    im=np.zeros(SZ*SZ,np.float32); im[m]=H_; im=spread(im.reshape(SZ,SZ,1),m.reshape(SZ,SZ))[...,0]; b1_=cv2.GaussianBlur(im,(0,0),1.2); cav=(b1_-cv2.GaussianBlur(im,(0,0),7)).ravel()[m]; big=(cv2.GaussianBlur(im,(0,0),3)-cv2.GaussianBlur(im,(0,0),22)).ravel()[m]; k=np.clip(cav/.00016,-1.6,1.2)*.16+np.clip(big/.0003,-1,1)*.10; k=np.where(k<0,k*1.35,k); C*=np.power(np.clip(1+k,.5,1.3)[:,None],np.array([1.25,1.1,.78]))
    C*=(1+np.clip(hi/40,-.25,.25)*.35)[:,None]
    # грязь: в складках, под ногтями, пятнами
    dirt=np.clip(ss(-.00004,-.00022,cav)*.55*(.4+n1)+edge*.30+tipw*.30+ss(.55,.8,vn(P,55,31,4))*.20*(.5+.5*back)+ss(.62,.85,vn(P,140,32,3))*.12,0,.8); C=C*(1-dirt[:,None])+C*np.array([.50,.55,.62])*dirt[:,None]
    for k in range(7):                                                          # царапины
        rs=np.random.RandomState(50+k); a=P[rs.randint(len(P))]; d_=nrm(rs.randn(3)); d_-=d_@PN0*PN0; e,t=seg(P,a,a+nrm(d_)*rs.uniform(.008,.022),.0014,k); z=g1(e,.00035)*np.sin(np.pi*np.clip(t,.02,.98))**.5; C=C*(1-z[:,None]*.65)+np.array([66,62,132])*z[:,None]*.65
    # мягкое затенение (половина между раскрытой и расслабленной)
    T3=P1[T[:,:,0]].reshape(-1,9); c=P.mean(0); 
    G=fk(np.array(POSE['open'])*.7); X=np.einsum('ij,jkl,il->ik',W1,G[:,:3,:],np.hstack([P1,np.ones((len(P1),1))])); Nx=vnorm(X,F1_); p=(X[T[j][:,:,0]]*w).sum(1); n=nrm((Nx[T[j][:,:,0]]*w).sum(1)); D_=dome(140); D_[:,3]=1; o,_=sky((X[T[:,:,0]].reshape(-1,9)-np.tile(c,3)).astype(np.float32),p-c,n,D_,700,.30,.0016); o=np.clip(o/np.percentile(o,92),0,1); o=ss(0,1,o)*.5+o*.5; C*=np.power((.52+.48*o)[:,None],np.array([1.25,1.1,.85]))
    im=np.zeros((SZ*SZ,3),np.float32); im[m]=np.clip(C,0,255); full_=im.reshape(SZ,SZ,3); M2=m.reshape(SZ,SZ)
    # --- грудь и шея: кусок снимка в том же тоне
    x0,y0,w_,h_=BC; cu=cv2.resize(src[int(NL[1]*2048):int(NH[1]*2048),int(NL[0]*2048):int(NH[0]*2048)],(w_,h_),interpolation=cv2.INTER_CUBIC); lo=cv2.GaussianBlur(cu,(0,0),14); q=(lo/np.median(lo.reshape(-1,3),0))**.6*(1+(cu-cv2.GaussianBlur(cu,(0,0),5)).mean(2,keepdims=True)/90)*base*.96; gx,gy=np.meshgrid(np.arange(w_),np.arange(h_)); pq=np.stack([gx.ravel(),gy.ravel(),gx.ravel()*0],1)/float(w_); q*=(1+(vn(pq,6,3,4)-.5)*.16+(vn(pq,60,4,3)-.5)*.08).reshape(h_,w_,1); q*=(1-ss(.35,.05,cell(pq,95,3)).reshape(h_,w_,1)*.06); full_[y0:y0+h_,x0:x0+w_]=q; M2[y0:y0+h_,x0:x0+w_]=True
    o=spread(full_,M2); cv2.imwrite(OA+'skin.jpg',np.clip(o,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,90]); print('skin',os.path.getsize(OA+'skin.jpg')>>10); return o
# ------------------------------------------------------------------ перчатки
el_=JO[1]; FA_=nrm(JO[3]-el_); LFO=np.linalg.norm(JO[3]-el_)
def glove(kind):
    """half — без пальцев с дырками, full — кожаная, rubber — резиновая с раструбом → (P,U,W,F,картинка с альфой)"""
    holes=kind=='half'; kind='half' if kind=='half0' else kind
    fi,s,bk,sd,rr=coords(P1); far=(P1-el_)@FA_; lim=dict(half=.034,full=.034,rubber=.115)[kind]; c=lambda a:a[F1_[:,:,0]]; hand=W1[F1_[:,:,0]][:,:,3:].sum(2).mean(1)>.05
    k=c(far).mean(1)>LFO-lim
    if kind=='half':
        cut=np.array([JS[0,2]-.008]+[JS[i,1]-.006 for i in range(1,5)]); f=(fi>=0)&(s>cut[fi])&(W1[:,4:].sum(1)>.3); k&=~(c(f*1.).mean(1)>.5)
    F=F1_[k]; P,F,W=compact(P1,F,W1); fi,s,bk,sd,rr=coords(P); far=(P-el_)@FA_; N=vnorm(P,F); q=P*1.
    off=dict(half=.0011,full=.0013,rubber=.0016)[kind]*(1+.7*(vn(P,70,3,3)-.5)); strap=ss(LFO-.031,LFO-.028,far)*ss(LFO-.006,LFO-.010,far)
    if kind!='rubber': off=off+strap*.0011+ss(LFO-.026,LFO-.034,far)*.0012+(fi>0)*g1(s,.007)*ss(.2,.8,bk)*.0010
    else: off=off+ss(LFO-.01,LFO-.10,far)*.008+ss(LFO-.103,LFO-.108,far)*.0015+.0010*np.sin(far*2*np.pi/.011)*ss(LFO-.02,LFO-.04,far)*ss(LFO-.095,LFO-.07,far)*0+.0012*(vn(P,45,8,3)-.5)
    P=P+N*off[:,None]; U=gloveuv(U1[F[:,:,1]],kind); G=F.copy(); G[:,:,1]=np.arange(F.shape[0]*4).reshape(-1,4); U=U.reshape(-1,2)
    # кромка внутрь
    E={}; 
    for f in range(len(G)):
        for k_ in range(4): a,b=G[f,k_],G[f,(k_+1)%4]; E.setdefault((min(a[0],b[0]),max(a[0],b[0])),[]).append((a,b))
    bd=[v[0] for v in E.values() if len(v)==1]; ids=sorted({x[0] for a,b in bd for x in (a,b)}); mp={v:len(P)+n for n,v in enumerate(ids)}; P2=np.vstack([P,q[ids]-N[ids]*.0006]); W2=np.vstack([W,W[ids]]); rim=[[[a[0],a[1]],[mp[a[0]],a[1]],[mp[b[0]],b[1]],[b[0],b[1]]] for a,b in bd]; nr=len(rim); G2=np.vstack([G,np.array(rim)]) if rim else G
    # --- картинка
    S_=1024; m,j,w,p,n=texel(q,U,G,N,S_); T=tri(G); fi,s,bk,sd,rr=coords(p); far=(p-el_)@FA_; pal=ss(-.15,.45,n@PN0); n1,n2,n3=vn(p,40,11,4),vn(p,160,12,3),vn(p,700,13,2); H_=np.zeros(len(p)); al=np.ones(len(p)); C=np.full((len(p),3),150.); f=(fi>=0)&(s>-.004)&(rr<.018)
    strap=ss(LFO-.031,LFO-.030,far)*ss(LFO-.007,LFO-.008,far)
    if kind!='rubber':
        C*=(.80+.40*n1)[:,None]*(.88+.24*n2)[:,None]*(.92+.16*n3)[:,None]; gr=cell(p,850,6); C*=(1-.22*ss(.35,.05,gr))[:,None]; patch=pal*ss(.35,.55,pal); C*=(1-.24*patch)[:,None]; H_+=.0002*ss(.45,.55,pal)
        for z in (.0,): st=f*g1(np.abs(bk)-.0,.055); H_-=st*.00030; stitch=f*g1(np.abs(np.abs(bk)-.17),.035)*(np.sin(s*2*np.pi/.0024)>-.2); C=C*(1-stitch[:,None]*.35)+stitch[:,None]*np.array([150,170,180])*.35
        for i in range(5):
            for k_ in range(3 if i else 2): x=s-JS[i,k_ if i else k_+1]; H_-=f*(fi==i)*(.00025*sum(g1(x-o_*.0024+(n2-.5)*.003,.0007) for o_ in (-1.5,-.5,.5,1.5))*(.4+.6*ss(-.1,-.5,bk)))
        if holes:
            for i in range(1,5): d=np.hypot(s*(fi==i)+9*(fi!=i)+.001,sd*rr*1.25)+9*(bk<.2); al*=ss(.0050,.0054,d); H_+=g1(d-.0068,.0009)*.00035; C*=(1-.35*g1(d-.0056,.0006))[:,None]
        e=np.zeros(len(p))
        if kind=='half': cut=np.array([JS[0,2]-.008]+[JS[i,1]-.006 for i in range(1,5)]); e=f*ss(.0045,.0025,cut[fi]-s); C*=(1-.18*e)[:,None]; H_-=f*g1(cut[fi]-s-.0045,.0006)*.0003
        C=C*(1-strap[:,None]*.38); H_+=strap*.0004; ed=g1(far-LFO+.0305,.0007)+g1(far-LFO+.0075,.0007); H_-=ed*.0004; v=strap*((np.sin(far*2*np.pi/.0011)+np.sin((p@A0)*2*np.pi/.0011))>.6); C*=(1-.14*v)[:,None]
        wear=ss(.35,.75,bk*f*(g1(s,.010)+g1(s-JS[fi,1],.007)+.0))*.5*n1+ss(.62,.80,n1)*.22; C=C*(1-wear[:,None])+np.array([158,176,188])*wear[:,None]
    else:
        C*=(.90+.2*n1)[:,None]*(.96+.08*n2)[:,None]; hl=ss(.35,.9,-(n@PN0))*ss(.45,.7,n1); C+=hl[:,None]*46; H_+=.00020*np.sin(far*2*np.pi/.0085)*ss(LFO-.03,LFO-.04,far); H_+=ss(LFO-.105,LFO-.108,far)*.0004
    im=np.zeros(S_*S_,np.float32); im[m]=H_; M2=m.reshape(S_,S_); im=spread(im.reshape(S_,S_,1),M2)[...,0]; cav=(cv2.GaussianBlur(im,(0,0),.8)-cv2.GaussianBlur(im,(0,0),4)).ravel()[m]; k_=np.clip(cav/.00016,-1.6,1.2)*.20; C*=np.clip(1+k_,.4,1.35)[:,None]
    X=posed(np.array(POSE['open'])*.7,P2,W2); Nx=vnorm(X,G); tt=tri(G2); cc_=p.mean(0); D_=dome(140); D_[:,3]=1; pp=(X[T[j][:,:,0]]*w).sum(1); nn=nrm((Nx[T[j][:,:,0]]*w).sum(1)); o,_=sky((X[tt[:,:,0]].reshape(-1,9)-np.tile(cc_,3)).astype(np.float32),pp-cc_,nn,D_,512,.16,.0012); o=np.clip(o/np.percentile(o,92),0,1); C*=(.45+.55*o)[:,None]; d=ss(.52,.8,vn(p,60,14,4))*.35; C=C*(1-d[:,None])+C.mean(1,keepdims=True)*np.array([.62,.76,.86])*d[:,None]
    a=np.zeros((S_*S_,4),np.float32); a[m]=np.c_[np.clip(C,0,255),al*255]; a=spread(a.reshape(S_,S_,4),M2); a[...,3]=np.where(a[...,3]>127,255,0); return P2,U,W2,G2,a.astype(np.uint8)
CHEST=(.24,.05,.52,.42)
def posed(p,P,Wt,H=np.eye(4)): return np.einsum('ij,jkl,il->ik',Wt,fk(np.array(p),H)[:,:3,:],np.hstack([P,np.ones((len(P),1))]))
def view(parts,eyes,sc=8.6,w=620,h=620,c=None):
    """parts: (P,U [nv,2] в 0..1 своей картинки,F,картинка) → кадры рядом"""
    out=[]
    for e in eyes:
        X=[];ims=[];y=0
        for P,U,F,im in parts: t=tri(F); N=vnorm(P,F); q=np.hstack([P[t[:,:,0].ravel()]*100,U[t[:,:,1].ravel()],N[t[:,:,0].ravel()]]).astype(np.float32); X.append([q,y]); y+=im.shape[0]; ims.append(im)
        A_=np.vstack(ims); 
        for (q,y0),(P,U,F,im) in zip(X,parts): q[:,4]=(q[:,4]*im.shape[0]+y0)/A_.shape[0]
        q=np.vstack([a for a,_ in X]); cc_=np.asarray(c)*100 if c is not None else q[:,:3].mean(0); e=np.array(e,float); out.append(pv.render(q,A_.astype(np.uint8),(cc_+e/np.linalg.norm(e)*150).astype(np.float32),cc_.astype(np.float32),sc,w,h))
    return np.hstack(out)
# ------------------------------------------------------------------ рукава
SG={}                                                               # форма → (P,U,W,F,исходные uv, места в покое, детали)
def sgeo(id):
    S=OUTF[id]; return ('chem' if S.get('puff') else {'casualsuit01':'denim','casualsuit02':'sweater','casualsuit03':'plaid','casualsuit04':'telnik','casualsuit05':'jacket','worksuit01':'worker'}[S['cloth']])
def sleeve(id):
    g=sgeo(id)
    if g in SG: return SG[g]
    S=OUTF[id]; n=S['cloth']; p=A+f'clothes/male_{n}/male_{n}.mhclo'; X,t,F=cloth(p,V0); W=cweights(p,V0); c=comps(X,F); uv=t.copy(); uv[:,1]=1-uv[:,1]
    if n=='casualsuit01': u=uv[F[:,:,1]].mean(1); c=np.where((u[:,0]>.36)&(u[:,0]<.71),1,np.where((u[:,1]<.31)&(u[:,0]<.36)|(u[:,1]<.2)&(u[:,0]>.71),9,0))
    Y=X*K3; arm=(W@MB)[:,2]; fw=arm[F[:,:,0]].mean(1); mid=Y[F[:,:,0]].mean(1); al_=(mid-JO[1])@du; k=(fw>.55)&(al_<.185)&(c!=9)
    if S.get('cut'): k&=al_>.012                                     # закатан: только выше локтя
    F,c=F[k],c[k]; Yn=vnorm(Y,F); 
    if S.get('puff'): Y=Y+Yn*.010
    P,G,Wt=compact(Y,F,W@BM); X3,_,_=compact(X,F,W); Wt/=np.maximum(Wt.sum(1,keepdims=True),1e-6); uf=uv[F[:,:,1]].reshape(-1,2); G[:,:,1]=np.arange(len(uf)).reshape(-1,4); P,uf,Wt,G=cc(P,uf,Wt,G); X3=P/K3; c=np.repeat(c,4) if 0 else np.concatenate([c]*4)
    # своя развёртка
    T=tri(G); v,ix,uu=xatlas.parametrize(P.astype(np.float32),T[:,:,0].astype(np.uint32)); nt=len(T)//2; U2=np.zeros((len(G),4,2)); a=uu[ix]; U2[:,[0,1,2]]=a[:nt]; U2[:,3]=a[nt:][:,2]; bad=np.abs(a[:nt][:,[0,2]]-a[nt:][:,[0,1]]).max((1,2))>1e-6; print(id,g,'граней',len(G),'разрыв',bad.sum())
    SG[g]=(P,U2,Wt,G,uf,X3,c,a); return SG[g]
def sleevetex(id,S_=1024):
    S=OUTF[id]; n=S['cloth']; P,U2,Wt,G,uf,X3,c,a=sleeve(id); T=tri(G); i,b=uvr(a.reshape(-1,6),S_,S_); m=i>=0; j=i[m]; w=np.hstack([1-b[m].sum(1,keepdims=True),b[m]])[:,:,None]; N=vnorm(P,G); p=(P[T[j][:,:,0]]*w).sum(1); nn=nrm((N[T[j][:,:,0]]*w).sum(1)); su=(uf[T[j][:,:,1]]*w).sum(1); src=(X3[T[j][:,:,0]]*w).sum(1); cc_=np.r_[c,c][j]
    t=tex(f'outfit_male_{n}.jpg').astype(np.float32)
    if n in('casualsuit02','casualsuit04'): hsv=cv2.cvtColor((t/255).astype(np.float32),cv2.COLOR_BGR2HSV); bad=((hsv[...,0]<60)|(hsv[...,1]<.42)); H2=np.zeros(bad.shape,bool); H2[:830,:]=1; bad=cv2.dilate((bad&H2).astype(np.uint8),np.ones((9,9))); s4=cv2.resize(t,(1024,1024),interpolation=cv2.INTER_AREA).astype(np.uint8); t=cv2.inpaint(s4,cv2.resize(bad,(1024,1024),interpolation=cv2.INTER_NEAREST),7,cv2.INPAINT_TELEA).astype(np.float32)
    lo=cv2.GaussianBlur(t,(0,0),1.2); t=lo+(t-lo)*1.6; C=bil(t,su[:,0],su[:,1])
    for z,op in enumerate(S['ops']): C=recolor(C,src,cc_==z,op,z+S['seed'])
    if S.get('rubber'): v=vn(src,1.1,S['seed']+5,3)[:,None]; C=C*.35+HX(S['rubber'])*(.62+.7*v)*.65; C+=(ss(.55,.95,nn[:,1])*ss(.45,.7,vn(p,60,4,3)))[:,None]*26
    else:
        # переплетение ткани: нити вдоль и поперёк руки
        far=p@FA_; ang=np.arctan2((p-el_)@nrm(np.cross(FA_,PN0)),(p-el_)@PN0)*.045; w1,w2=np.sin(far*2*np.pi/.00105),np.sin(ang*2*np.pi/.00105); C*=(1+.055*np.where(w1*w2>0,w1,w2)+(vn(p,900,3,2)-.5)*.22)[:,None]; f=ss(.62,.8,vn(p*np.array([1,1,1]),55,7,4)); C=C*(1-.16*f[:,None])+np.array([125,135,140])*.16*f[:,None]
    d=np.clip((vn(p,32,S['seed'],4)-.5)*3,0,1)*.35; C=C*(1-d[:,None])+HX('#6a5c48')*np.clip(C.mean(1,keepdims=True)/90,.5,1.2)*d[:,None]
    if S.get('band'): x=(p-el_)@du; k=np.abs(x-.085)<.030; C[k]=HX(S['band'])*np.clip(C[k].mean(1,keepdims=True)/max(np.median(C[k].mean(1)),8),.5,1.6)
    D_=dome(120); D_[:,3]=.6+.4*D_[:,1]; cn=p.mean(0); T3=(P[T[:,:,0]].reshape(-1,9)-np.tile(cn,3)).astype(np.float32); o,_=sky(T3,p-cn,nn,D_,600,.32,.003); o=np.clip(o/np.percentile(o,94),0,1); C*=(.5+.5*o)[:,None]*S.get('gain',1.12)
    im=np.zeros((S_*S_,3),np.float32); im[m]=np.clip(C,0,255); return spread(im.reshape(S_,S_,3),m.reshape(S_,S_)).astype(np.uint8)
# ------------------------------------------------------------------ выгрузка
def mesh(P,Uc,F,Wt):
    """грани [n,4] с uv по углам [n,4,2] или [2n,3,2] (треугольники) → вершины без повторов и номера"""
    T=tri(F)[:,:,0]; uc=np.concatenate([Uc[:,[0,1,2]],Uc[:,[0,2,3]]]) if Uc.shape[1]==4 else Uc; N=vnorm(P,F); w=weld(P,F)
    g=np.zeros((w.max()+1,3)); np.add.at(g,w,N); N=nrm(g[w]); ok=np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]),axis=1)>1e-12; T,uc=T[ok],uc[ok]
    R_=np.hstack([P[T.ravel()],uc.reshape(-1,2),N[T.ravel()]]); key=np.round(np.hstack([R_[:,:5]*1e5]),0); _,a,ix=np.unique(key,axis=0,return_index=True,return_inverse=True); ix=ix.ravel(); V=R_[a]; W_=Wt[T.ravel()][a]
    o=np.argsort(-W_,1)[:,:4]; ww=np.take_along_axis(W_,o,1); ww/=np.maximum(ww.sum(1,keepdims=True),1e-6); q=np.round(ww*255).astype(int); q[:,0]+=255-q.sum(1); return V,o,q,ix
def put(f,V,o,q,ix): f.write(struct.pack('>ii',len(V),len(ix))); f.write(V.astype('>f4').tobytes()); f.write(np.hstack([o,q]).astype(np.uint8).tobytes()); f.write(ix.astype('>u2').tobytes()); return len(V),len(ix)//3
def export():
    f=open(OA+'arm.bin','wb'); f.write(struct.pack('>i',0x53544833)); f.write(np.vstack([JO,TIP_,H0,PN0]+[np.array(a) for a in AX]).astype('>f4').tobytes()); names=['open','relaxed','fist','point']; f.write(struct.pack('>i',len(names)))
    for n in names: f.write(np.array(POSE[n],'>f4').tobytes())
    fi,s,bk,sd,rr=coords(P1); far=(P1-el_)@FA_; c=lambda a:a[F1_[:,:,0]]; uq=U1[F1_[:,:,1]]; wr_=c(far).mean(1)>LFO-.055; fgr=c((W1[:,4:].sum(1)>.3)*1.).mean(1)>.5; hand=c(W1[:,3:].sum(1)).mean(1)>.05
    cut=np.array([JS[0,2]-.008]+[JS[i,1]-.006 for i in range(1,5)]); out=(c((s>cut[fi]-.007)*(fi>=0)*(W1[:,4:].sum(1)>.3)*1.).max(1)>.5)|(c(((fi>0)&(np.abs(s)<.011)&(bk>0))*1.).max(1)>.5); gl=c(far).mean(1)>LFO-.028
    M=[(uq,wr_),(uq,wr_&(out|~gl)),(uq,~wr_),(uq,wr_&~gl)]                    # 0 голая кисть, 1 кисть под перчаткой без пальцев, 2 предплечье, 3 запястье под полной перчаткой
    f.write(struct.pack('>i',7)); pr=[]
    for u,k in M: pr.append(put(f,*mesh(P1,u[k],F1_[k],W1)))
    for kd in ('half','full','rubber'):
        P,U,W_,F,im=glove(kd); pr.append(put(f,*mesh(P,U[F[:,:,1]],F,W_)))
        if kd=='half': b=im.copy(); cv2.imwrite(OA+'glove_holes.png',im); 
        else: cv2.imwrite(OA+f'glove_{kd}.jpg',im[...,:3],[cv2.IMWRITE_JPEG_QUALITY,90])
    P,U,W_,F,im=glove('half0'); cv2.imwrite(OA+'glove_half.jpg',im[...,:3],[cv2.IMWRITE_JPEG_QUALITY,90]); f.close(); print(pr); T={}
    for id,S in OUTF.items():
        r=sleeve(id); g=sgeo(id)
        if not os.path.exists(OA+f'sleeve_{g}.bin') or g not in done: done.add(g); f=open(OA+f'sleeve_{g}.bin','wb'); print(g,put(f,*mesh(r[0],r[7],r[3],r[2]))); f.close()
        cv2.imwrite(OA+f'sleeve_{id}.jpg',sleevetex(id),[cv2.IMWRITE_JPEG_QUALITY,86]); kd=None if not S.get('glove') else 'rubber' if S.get('rubber') else 'full' if S.get('full') else 'holes' if S.get('holes') else 'half'; T[id]=dict(sleeve=g,long=not(S.get('cut') or S.get('arm')),**(dict(glove=kd,color=[round(float(v)/125,3) for v in np.maximum(HX(S['glove']),44)[::-1]]) if kd else {}))
    json.dump(T,open(OA+'outfits.json','w'),indent=0); print(sum(os.path.getsize(OA+x) for x in os.listdir(OA))>>10,'КБ')
done=set()
def detail(S_=512):
    """мелкий рельеф, повторяется без швов: R поры кожи, G ткань, B шум"""
    rs=np.random.RandomState(3); y,x=np.mgrid[0:S_,0:S_]/S_; n=2600; q=rs.rand(n,2)
    for _ in range(3): d,i=cKDTree(q,boxsize=1).query(np.stack([y.ravel(),x.ravel()],1)); q=np.stack([np.bincount(i,((y.ravel()-q[i,0]+.5)%1-.5),n),np.bincount(i,((x.ravel()-q[i,1]+.5)%1-.5),n)],1)/np.maximum(np.bincount(i,minlength=n),1)[:,None]+q; q%=1
    d,_=cKDTree(q,boxsize=1).query(np.stack([y.ravel(),x.ravel()],1),2); e=(d[:,1]-d[:,0]).reshape(S_,S_)*n**.5; skin_=ss(0,.45,e)*.75; k=rs.rand(n)<.22; d1,_=cKDTree(q[k],boxsize=1).query(np.stack([y.ravel(),x.ravel()],1)); skin_-=ss(.32,.05,d1.reshape(S_,S_)*n**.5)*.9
    m=64; cl=(np.where(((x*m*2).astype(int)+(y*m*2).astype(int))%2==0,np.sin((x*m*2%1)*np.pi),np.sin((y*m*2%1)*np.pi)))**.6; ns=rs.rand(S_,S_); nz=sum(np.real(np.fft.ifft2(np.fft.fft2(ns)*np.exp(-((np.fft.fftfreq(S_)[:,None]**2+np.fft.fftfreq(S_)[None]**2)*(s**2)*20)))) *s**.9 for s in (1.5,4,12)); f=lambda a:np.clip((a-a.min())/(a.max()-a.min())*255,0,255); cv2.imwrite(OA+'detail.png',np.dstack([f(nz),f(cl*.8+(nz-nz.mean())/nz.std()*.06),f(skin_+(nz-nz.mean())/nz.std()*.05)]).astype(np.uint8))
if __name__=='__main__':
    HM=(JO[3]+JO[10])/2
    if 'g' in sys.argv:
        rows=[]; sk=cv2.imread(OA+'skin.jpg')
        for kd,col in (('half','#4a3f32'),('full','#2c2a28'),('rubber','#2a2c2d')):
            P,U,W_,F,im=glove(kd); cv2.imwrite(f'/tmp/gl_{kd}.png',im); t=im.copy(); t[...,:3]=np.clip(im[...,:3]*(HX(col)/120.),0,255); s4=np.dstack([sk,np.full(sk.shape[:2],255,np.uint8)]); t=cv2.copyMakeBorder(t,0,0,0,1024,cv2.BORDER_CONSTANT); U=U*[.5,1]
            for p in ('relaxed','fist'): rows.append(view([(posed(POSE[p],P1,W1),U1,F1_,s4),(posed(POSE[p],P,W_),U,F,t)],[-PN0+A0*.5-H0*.3,PN0+A0*.3,A0+H0*.2],c=HM,w=520,h=460))
        cv2.imwrite('/tmp/arm_g.jpg',np.vstack([np.hstack(rows[i:i+2]) for i in (0,2,4)])); sys.exit()
    if 'x' in sys.argv: detail(); export(); sys.exit()
    if 's' in sys.argv:
        rows=[]; sk=cv2.imread(OA+'skin.jpg'); X1=posed(POSE['relaxed'],P1,W1)
        for id in ('olive','denim','sweater','plaid','telnik','worker','chem','camo','snow'):
            im=sleevetex(id); P,U2,W_,F=sleeve(id)[:4]; F=F.copy(); F[:,:,1]=np.arange(len(F)*4).reshape(-1,4); q=view([(X1,U1,F1_,sk),(posed(POSE['relaxed'],P,W_),U2.reshape(-1,2)*[.5,1],F,cv2.copyMakeBorder(im,0,0,0,1024,cv2.BORDER_CONSTANT))],[-PN0+A0*.5-H0*.3,A0+H0*.2-PN0*.2],c=(JO[1]+JO[3]*2)/3,w=520,h=420,sc=13); cv2.putText(q,id,(6,24),0,.8,(0,0,200),2); rows.append(q)
        cv2.imwrite('/tmp/arm_s.jpg',np.vstack([np.hstack(rows[i:i+3]) for i in (0,3,6)])); sys.exit()
    print('кисть',np.linalg.norm(TIP_[2]-JO[3]),'предпл.',np.linalg.norm(JO[3]-JO[1]),'плечо',np.linalg.norm(JO[1]-JO[0]),len(P1),len(F1_)); o=skin(); HM=(JO[3]+JO[10])/2; cv2.imwrite('/tmp/arm_v.jpg',np.vstack([view([(posed(POSE[p],P1,W1),U1,F1_,o)],[-PN0+A0*.5+H0*.3,PN0+A0*.3,A0+H0*.2],c=HM) for p in ('relaxed','fist')])); cv2.imwrite('/tmp/skin.jpg',cv2.resize(o,(1100,1100),interpolation=cv2.INTER_AREA).astype(np.uint8))
