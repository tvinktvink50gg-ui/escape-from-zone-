"""Персонаж в скруглённых кубах: торс, руки, ноги, ботинки и (мягче) голова — бруски со скруглёнными рёбрами, одежда и лицо остаются подробными.
python3 block.py [лист.jpg] → body/*.bin, heads/*.bin, броня и навесное (armor vest/*.bin, gear/*.bin), human/paw_*.jpg. Кисть вблизи ставит Arm.third.
Каждая часть — поле смещений (Field): где была средняя поверхность одежды и где должна быть грань бруска; броня двигается тем же полем, поэтому посадка не меняется.
Исходные сетки — git 2f2627d, папка SRC; после body.py / paint.py / vests.py / gear.py / bodygear.py класть туда новые и запускать заново, потом armor/gear/suits.py."""
import struct,glob,numpy as np,cv2,os,sys; from scipy import ndimage as ni
D=os.path.dirname(os.path.abspath(__file__)); S0=os.environ.get('SRC','/home/claude/w/round/dev/src/'); FB='face/pkg/assets/stalface/body/'; FH='face/pkg/assets/stalface/heads/'; AV='armor/pkg/assets/stalarmor/'; OUT=D+'/../'
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); NT=64
def sq(dx,dz,hx,hz,p): r=np.hypot(dx,dz)+1e-9; return ((np.abs(dx)/r/hx)**p+(np.abs(dz)/r/hz)**p)**(-1/p)          # до грани скруглённого прямоугольника в этом направлении
class Field:
    """часть тела: c0(y) — середина как есть (x,z), c1(y) — куда поставить, half(y) — полуразмеры, k(y) — сила"""
    def __init__(s,ys,c0,c1,half,p,k): s.ys,s.c0,s.c1,s.half,s.p,s.k=ys,c0,c1,half,p,k; s.G=None
    def polar(s,P): cx,cz=s.c0(P[:,1]); dx,dz=P[:,0]-cx,P[:,2]-cz; return dx,dz,np.hypot(dx,dz)+1e-6,np.arctan2(dz,dx)
    def measure(s,P):
        dx,dz,r,a=s.polar(P); st=s.ys[1]-s.ys[0]; G=np.full((len(s.ys),NT),np.nan); ia=((a+np.pi)/(2*np.pi)*NT).astype(int)%NT; iy=np.round((P[:,1]-s.ys[0])/st).astype(int); g=(iy>=0)&(iy<len(s.ys))
        for y in range(len(s.ys)):
            for t in range(NT):
                m=g&(iy==y)&(ia==t)
                if m.sum()>0: G[y,t]=np.percentile(r[m],75)
        w=(~np.isnan(G)).astype(float); v=np.nan_to_num(G); o=np.zeros_like(v); d=0
        for sg in (1.,2.,4.,9.): a_=ni.gaussian_filter(v*w,(sg,sg*1.2),mode=('nearest','wrap')); b_=ni.gaussian_filter(w,(sg,sg*1.2),mode=('nearest','wrap')); q=np.clip(b_*6,0,1)*(1-d); o+=q*a_/np.maximum(b_,1e-9); d=d+q
        s.G=o/np.maximum(d,1e-9); return s
    def __call__(s,P,extra=0,rel=1.):
        dx,dz,r,a=s.polar(P); y=P[:,1]; R=ni.map_coordinates(s.G,[np.clip((y-s.ys[0])/(s.ys[1]-s.ys[0]),0,len(s.ys)-1),(a+np.pi)/(2*np.pi)*NT-.5],order=1,mode='grid-wrap'); hx,hz=s.half(y); T=sq(dx,dz,hx+extra,hz+extra,s.p); cx,cz=s.c1(y)
        n=np.maximum(T+(r-R)*rel,np.minimum(r,.3*T)); k=s.k(y); q=np.stack([cx+dx/r*n,y,cz+dz/r*n],1); return P+(q-P)*k[:,None]
one=lambda v:(lambda y:0*y+v)
def fields():
    A=lambda y:(np.where(y<4,-4.5,-4.5-.045*(y-4)),0*y+.06)
    arm=Field(np.arange(-.5,12.6,.5),A,lambda y:(0*y-4.86,0*y+.05),lambda y:(0*y+1.36,0*y+1.42),5.5,lambda y:ss(-.4,1.2,y))
    tor=Field(np.arange(-.5,13.1,.5),lambda y:(0*y,0*y-.1),lambda y:(0*y,0*y-.05),lambda y:(0*y+3.62,0*y+2.42),5.,lambda y:ss(-1.0,.9,y)*ss(14.5,12.6,y))
    lz=lambda y:-.05-.95*ss(22.6,24.2,y)
    leg=Field(np.arange(11.,25.1,.5),lambda y:(0*y-1.98,lz(y)),lambda y:(0*y-1.86,lz(y)),lambda y:(1.74+.02*ss(19,21,y),1.86+.62*ss(22.8,24.2,y)),5.,lambda y:ss(11.2,13.4,y))
    return arm,tor,leg
class Top:
    """плечи: покатая линия поднимается в ровную со скруглённым краем"""
    def fit(s,P):
        ax=np.abs(P[:,0]); s.x=np.arange(0,6.6,.3); q=np.array([np.percentile(P[(np.abs(ax-x)<.3)][:,1],1.5) if (np.abs(ax-x)<.3).sum()>8 else np.nan for x in s.x]); g=~np.isnan(q); s.t=ni.gaussian_filter1d(np.interp(s.x,s.x[g],q[g]),1.2); return s
    def __call__(s,P):
        ax=np.abs(P[:,0]); t=np.interp(ax,s.x,s.t); e=np.clip((ax-5.45)/.85,0,1); g=-.30+.17*(ax-2)+.75*(1-np.sqrt(1-e*e)); d=(g-t)*ss(1.9,3.4,ax); f=ss(5.0,.0,P[:,1]-t); Q=P.copy(); Q[:,1]+=np.clip(d,-1.8,.9)*f; return Q
class HeadF:
    """голова чуть квадратнее: шар → мягкий кубик; лицо, уши и волосы едут вместе с поверхностью, у глаз — без искажений, шея прежняя"""
    C=np.array([0,-4.3,-.35]); H=np.array([3.62,4.84,4.10]); K=.52
    def fit(s,P,eyes):
        d=P-s.C; r=np.linalg.norm(d,axis=1); a=np.arctan2(d[:,2],d[:,0]); b=np.arcsin(d[:,1]/r); g=np.full((24,48),np.nan); ia=((a+np.pi)/(2*np.pi)*48).astype(int)%48; ib=np.clip(((b/np.pi+.5)*24).astype(int),0,23)
        for i in range(24):
            for j in range(48):
                m=(ia==j)&(ib==i)
                if m.any(): g[i,j]=np.median(r[m])
        w=(~np.isnan(g)).astype(float); s.G=ni.gaussian_filter(np.nan_to_num(g)*w,(1.6,2.4),mode=('nearest','wrap'))/np.maximum(ni.gaussian_filter(w,(1.6,2.4),mode=('nearest','wrap')),1e-9); s.E=np.array(eyes); s.De=s.raw(s.E)-s.E; return s
    def raw(s,P):
        d=P-s.C; r=np.linalg.norm(d,axis=1)+1e-9; u=d/r[:,None]; a=np.arctan2(u[:,2],u[:,0]); b=np.arcsin(np.clip(u[:,1],-1,1)); R=ni.map_coordinates(s.G,[np.clip((b/np.pi+.5)*24-.5,0,23),(a+np.pi)/(2*np.pi)*48-.5],order=1,mode='grid-wrap'); T=((np.abs(u)/s.H)**4.2).sum(1)**(-1/4.2); k=s.K*ss(.6,-1.2,P[:,1]); return P+u*((T-R)*k*ss(.4,2.4,r))[:,None]
    def __call__(s,P):
        Q=s.raw(P)-P
        for e,D_ in zip(s.E,s.De): w=ss(1.55,.75,np.linalg.norm((P-e)*[1,1.1,.45],axis=1))[:,None]; Q=Q*(1-w)+D_*w
        return P+Q
def move(V,N,f,w):
    """сдвинуть точки полем f с весом w, нормали — по производной"""
    m=w>.02
    if not m.any(): return np.zeros_like(V),N
    A=V[m]; W=f(A); e=.04; J=np.stack([(f(A+d)-f(A-d))/(2*e) for d in np.eye(3)*e],2); J=J*w[m][:,None,None]+np.eye(3)*(1-w[m])[:,None,None]; q=np.einsum('nji,nj->ni',np.linalg.pinv(J),N[m]); q/=np.linalg.norm(q,axis=1,keepdims=True)+1e-9; o=np.zeros_like(V); o[m]=(W-A)*w[m][:,None]; N=N.copy(); N[m]=q; return o,N
def mirror(f): F=np.array([-1.,1,1]); return lambda P:f(P*F)*F
def brick(c,h,r,n):
    """скруглённый брусок: центр, полуразмеры, радиус → четвёрки вершин: место, нормаль"""
    c,h=np.array(c,float),np.array(h,float); g=np.linspace(-1,1,n+1); g=np.sign(g)*np.abs(g)**.7; o=[]
    for a in range(3):
        for s in (-1,1):
            for i in range(n):
                for j in range(n):
                    q=[]
                    for u,v in ((i,j),(i+1,j),(i+1,j+1),(i,j+1)): p=np.zeros(3); p[a]=s; p[(a+1)%3]=g[u]; p[(a+2)%3]=g[v]; p*=h; k=np.clip(p,-(h-r),h-r); d=p-k; d/=np.linalg.norm(d)+1e-9; q.append(np.r_[c+k+d*r,d])
                    o+=q if s>0 else q[::-1]
    return np.array(o,np.float32)
def hand(A,rows):
    q=A.reshape(-1,4,14); m=((q[:,:,8]>=2)&(q[:,:,8]<=3)&(q[:,:,1]*16>=10.7)).all(1); uv=np.median(q[m].reshape(-1,14)[:,3:5],0) if m.any() else np.array([.5,.5]); o=[]
    for b in (2,3):
        for c,h,r,n in rows: k=brick((c[0]*(1 if b==2 else -1),c[1],c[2]),h,r,n); Z=np.zeros((len(k),14),np.float32); Z[:,:3]=k[:,:3]/16; Z[:,3:5]=uv+(k[:,[2,1]]-[c[2],c[1]])*.003; Z[:,5:8]=k[:,3:]; Z[:,8]=Z[:,9]=b; Z[:,10]=1; o.append(Z)
    return q[~m].reshape(-1,14),np.vstack(o) if o else np.zeros((0,14),np.float32)
limb=lambda A,b:np.where(A[:,8]==b,A[:,10],0)+np.where(A[:,9]==b,1-A[:,10],0)
def parse(f):
    b=open(f,'rb').read(); o=8; L=[]
    for l in range(3):
        n=struct.unpack('>3i',b[o:o+12]); o+=12; P=[]
        for c in n: P.append(np.frombuffer(b,'>f4',c*14,o).reshape(-1,14).astype(np.float32).copy()); o+=c*56
        L.append(P)
    return b[:8],L
def fit(A,base=None):
    """поля по одежде A; где одежды нет (голые руки) — по base"""
    V=A[:,:3]*16; F=fields()
    for f,bs in zip(F,((2,3),(1,),(4,5))):
        P=np.vstack([V[limb(A,b)>.55]*([-1,1,1] if b in(3,5) else [1,1,1]) for b in bs]); f.measure(P)
    Q=V.copy(); O=apply(V,A[:,5:8],A,F,None)[0]; T=Top().fit(O[(limb(A,0)<.3)]); return F,T
def apply(V,N,A,F,T,extra=0,only=None):
    arm,tor,leg=F; O=np.zeros_like(V); n0=N; NN=np.zeros_like(N); tot=0
    for b,f in ((1,tor),(2,arm),(3,mirror(lambda P:arm(P,extra))),(4,leg),(5,mirror(lambda P:leg(P,min(extra,0)*.3)))):
        g=f if b in(3,5) else (lambda P,f=f,b=b:f(P,extra if b==2 else min(extra,0)*.3)); w=limb(A,b) if only is None else np.full(len(V),float(only==b)); o,n=move(V,n0,g,(w>.02)*1.); O+=o*w[:,None]; NN+=n*w[:,None]; tot=tot+w
    NN+=n0*(1-tot)[:,None]; NN/=np.linalg.norm(NN,axis=1,keepdims=True)+1e-9; V=V+O
    if T is not None:
        w=np.ones(len(V)) if only is not None else 1-limb(A,0); o,NN=move(V,NN,T,w); V=V+o
    return V,NN
def body(f,CF):
    head,L=parse(f); g=os.path.basename(f)[:-4]; w=head; A=L[0][0]; F,T=fit(A); sk=L[0][1]; bare=len(sk)>0 and limb(sk,2)[(sk[:,1]*16>7.5)&(sk[:,1]*16<9.5)].sum()>30
    if bare: S=sk[(limb(sk,2)+limb(sk,3))>.55]; P=S[:,:3]*16*np.where(limb(S,3)[:,None]>.5,[[-1,1,1]],[[1,1,1]]); fs=fields()[0].measure(P)
    for l,P in enumerate(L):
        k=(5,3,2)[l]; full=g=='chem'; s_=[((-4.86,12.62,.05),(1.13,1.60,1.18),.50,k)]; gl=[((-4.86,12.62,.05),(1.22,1.66,1.28),.52,k)] if full else [((-4.86,11.95,.05),(1.20,1.0,1.26),.46,k)]
        a,b=hand(P[1],[] if full else s_); c,d=hand(P[2],gl) if len(P[2]) else (P[2],P[2]); R=[]
        for i,(X,H_) in enumerate(((P[0],None),(a,b),(c,d))):
            if len(X):
                FF=(fs,)+F[1:] if i==1 and bare else F; v,n=apply(X[:,:3]*16,X[:,5:8],X,FF,T,-.22 if i==1 else 0); X[:,:3]=v/16; X[:,5:8]=n
            R.append(X if H_ is None else np.vstack([X,H_]))
        w+=struct.pack('>3i',*[len(x) for x in R])+b''.join(x.astype('>f4').tobytes() for x in R)
    open(OUT+FB+g+'.bin','wb').write(w); return R
REST={0:(0,0,0),1:(0,0,0),2:(-4.2,1.7,0),3:(4.2,1.7,0),4:(-1.95,11.2,0),5:(1.95,11.2,0)}
def gear(f,F,T,HF):
    b=open(f,'rb').read(); o=8; w=b[:8]
    for _ in range(struct.unpack('>i',b[4:8])[0]):
        n=struct.unpack('>i',b[o:o+4])[0]; o+=4; w+=struct.pack('>i',n)
        for _ in range(n):
            bn,c=struct.unpack('>2i',b[o:o+8]); o+=8; A=np.frombuffer(b,'>f4',c*8,o).reshape(-1,8).astype(np.float32).copy(); o+=c*32
            if c: V=A[:,:3]*16+REST[bn]; v,nn=apply(V,A[:,5:8],None,F,T,only=bn) if bn else (lambda q:(V+q[0],q[1]))(move(V,A[:,5:8],HF,np.ones(len(V)))); A[:,:3]=(v-REST[bn])/16; A[:,5:8]=nn
            w+=struct.pack('>2i',bn,c)+A.astype('>f4').tobytes()
    open(OUT+os.path.relpath(f,S0),'wb').write(w)
def heads(save=True):
    import paint as pt; X=[]; E=[]
    for i in range(15):
        m,e,L=pt.read(S0+FH+f'{i}.bin'); X+=[p[1][:,:3]*16 for p in L[0] if p[0]==0]; E.append(np.array(e).reshape(2,3)*16)
    g=HeadF().fit(np.vstack(X),np.mean(E,0))
    for i in range(15 if save else 0):
        m,e,L=pt.read(S0+FH+f'{i}.bin'); h=HeadF(); h.G=g.G; h.E=np.array(e).reshape(2,3)*16; h.De=h.raw(h.E)-h.E
        for P in L:
            for p in P:
                V=p[1][:,:3]*16
                if p[0] in(1,2): V=V+h.De[p[0]-1]
                else: o,n=move(V,p[1][:,5:8],h,np.ones(len(V))); V=V+o; p[1][:,5:8]=n
                p[1][:,:3]=V/16
        pt.write(OUT+FH+f'{i}.bin',m,((h.E+h.De)/16).ravel().tolist(),L)
    return g
def tiles():
    r=np.random.RandomState(1); y,x=np.mgrid[0:128,0:128]/127.; f=lambda s:cv2.GaussianBlur(r.rand(128,128).astype(np.float32),(0,0),s); nn=lambda a:(a-a.mean())/a.std()
    a=202+nn(f(9))*6+nn(f(2.5))*3-20*np.clip((y-.7)/.3,0,1)**1.5; c=np.dstack([a*.97,a*.985,a]); [cv2.line(c,(int(128*k),66),(int(128*k),127),(150,156,166),3,cv2.LINE_AA) for k in (.25,.5,.75)]; cv2.imwrite(OUT+'face/pkg/assets/stalface/human/paw_skin.jpg',np.clip(cv2.GaussianBlur(c,(0,0),1.2),0,255).astype(np.uint8),[1,90])
    a=196+nn(f(6))*9+nn(f(1.2))*7; c=np.dstack([a,a,a]).copy(); cv2.rectangle(c,(16,44),(112,94),(168,168,168),2,cv2.LINE_AA); [cv2.line(c,(k,47),(k,91),(176,176,176),2) for k in (40,64,88)]; [cv2.line(c,(k,12),(k+4,12),(235,235,235),1) for k in range(4,124,8)]; c[:7]*=.75; cv2.imwrite(OUT+'face/pkg/assets/stalface/human/paw_glove.jpg',np.clip(c,0,255).astype(np.uint8),[1,90])
if __name__=='__main__':
    F,T=fit(parse(S0+FB+'camo.bin')[1][0][0])
    only=sys.argv[2:] if len(sys.argv)>1 and sys.argv[1]=='gear' else None                      # block.py gear <форма…> — только новое снаряжение
    if not only: [body(f,F) for f in sorted(glob.glob(S0+FB+'*.bin'))]
    H=heads(only is None); print('плечи',T.t.round(2))
    for f in sorted(glob.glob(S0+AV+'vest/*.bin')+glob.glob(S0+AV+'gear/*.bin')):
        if not only or os.path.basename(f)[:-4] in only: gear(f,F,T,H)
    if not only: tiles()
