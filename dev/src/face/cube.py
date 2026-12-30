"""Скруглённая кубическая голова с чертами живого лица: берёт готовые heads/N.bin (faces.py) и натягивает их на скруглённый куб 8×8×8 точек.
python3 cube.py [номер …] → pkg/assets/stalface/cube/N.bin; лист /tmp/cube.jpg. Развёртка, картинки, глаза, веки и борода — те же."""
import sys, struct, glob, os, numpy as np, cv2; R=os.path.dirname(os.path.abspath(__file__))+'/../'; sys.path[:0]=[R+'guns/tools',R+'guns']
import packview as pv
S=pv.__file__; IN=R+'face/pkg/assets/stalface/heads/'; OUT=R+'face/pkg/assets/stalface/cube/'; TX=R+'face/skins/assets/stalface/textures/'
nrm=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9); ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def read(p):
    d=open(p,'rb').read(); o=4; eye=np.frombuffer(d,'>f4',6,o).reshape(2,3).astype(float); o+=24; n,=struct.unpack_from('>i',d,o); o+=4; L=[]
    for _ in range(n):
        m,=struct.unpack_from('>i',d,o); o+=4; P=[]
        for _ in range(m):
            k,c=struct.unpack_from('>ii',d,o); o+=8; v=np.frombuffer(d,'>f4',c*8,o).reshape(c,8).astype(float).copy(); o+=c*32; b,=struct.unpack_from('>i',d,o); o+=4; q=np.frombuffer(d,np.dtype([('i','>i4'),('d','>f4',3)]),b,o); o+=b*16; P.append((k,v,q['i'].astype(int),q['d'].astype(float)))
        L.append(P)
    assert o==len(d); return eye,L
def tidy(v): v=v.copy(); v[:,:3]=np.round(v[:,:3]*8192)/8192; v[:,3:5]=np.round(v[:,3:5]*8192)/8192; v[:,5:8]=np.round(v[:,5:8]*64)/64; return v      # лишние знаки прочь: файл жмётся вдвое лучше
def write(p,eye,L):
    f=open(p,'wb'); f.write(struct.pack('>i',0x53544631)+eye.astype('>f4').tobytes()+struct.pack('>i',len(L)))
    for P in L:
        f.write(struct.pack('>i',len(P)))
        for k,v,bi,bd in P: q=np.zeros(len(bi),np.dtype([('i','>i4'),('d','>f4',3)])); q['i']=bi; q['d']=bd; f.write(struct.pack('>ii',k,len(v))+tidy(v).astype('>f4').tobytes()+struct.pack('>i',len(bi))+q.tobytes())
U=1/16                                                                        # точка модели в блоках; y вниз, лицо к −z, низ головы y=0
HALF=np.array([4.0,4.05,4.0]); CEN=np.array([0,-4.0,0.]); POW=5.0             # куб в точках и насколько он «квадратный»
FX,FY,FK=1.34,-4.15,1.08                                                      # черты на передней грани: ширина, середина, высота
HC=np.array([0,-4.25,-.35]); HR=np.array([3.15,4.75,4.0])
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator as Pc
AROUND=Pc([0,15,30,45,57,69,82,96,120,150,180],[0,.27,.52,.765,.965,1.27,1.68,2.14,2.65,3.35,4])       # угол вокруг головы → место на квадрате: 0 — нос, 1 — угол, 3 — задний угол, 4 — затылок
UP=Pc([-90,-75,-60,-50,-38,-20,0,20,38,50,60,75,90],[-2,-1.66,-1.27,-1.0,-.80,-.45,-.025,.42,.78,.97,1.22,1.62,2])     # широта → место по высоте: ±1 — рёбра, ±2 — макушка и низ
taper=lambda y:1-.075*ss(-3.4,-.3,y)                                          # к подбородку чуть уже
class Cube:
    def __init__(s,V):
        """V — кожа головы, точки модели: гладкая основа без черт — чтобы черты отделить и посадить на куб"""
        q=(V-HC)/HR; r=np.linalg.norm(q,axis=1); u=q/r[:,None]; s.sk=(cKDTree(u),np.minimum(r,1.3)); m=(u[:,1]<.62)&(r<1.35); u,r=u[m],r[m]; g=2600; i=np.arange(g)+.5; z=1-2*i/g; p=i*2.399963; D=np.stack([np.sqrt(1-z*z)*np.cos(p),z,np.sqrt(1-z*z)*np.sin(p)],1); t=cKDTree(u); d,k=t.query(D,12); r0=np.median(r[k],1); T=cKDTree(D); o=np.zeros(g); W=np.zeros(g)
        for a in range(g): n=T.query_ball_point(D[a],.95); w=np.exp(-(np.linalg.norm(D[n]-D[a],axis=1)/.38)**2); o[a]=(w*np.minimum(r0[n],1.12)).sum()/w.sum()
        s.D,s.T,s.o=D,T,o
    def base(s,u): d,k=s.T.query(u,6); w=np.exp(-(d/.05)**2)+1e-9; return (s.o[k]*w).sum(1)/w.sum(1)
    def over(s,P):
        """вещь поверх головы: место на кубе — от направления, высота над кожей — настоящая"""
        q=(P-HC)/HR; r=np.linalg.norm(q,axis=1); u=q/r[:,None]; d,k=s.sk[0].query(u,40); w=np.exp(-(d/.10)**2)+1e-9; rs=(s.sk[1][k]*w).sum(1)/w.sum(1); d=np.maximum(ss(.35,.7,-u[:,2])*ss(.9,.6,np.abs(u[:,1])),0); rs=s.skin(u)*d+rs*(1-d); h=(r-rs)*np.linalg.norm(u*HR,axis=1); o=s.raw(HC+u*np.minimum(rs,1.25)[:,None]*HR,.5); c=(o-CEN)/HALF; n=nrm(np.sign(c)*np.abs(c)**(POW-1)+c*.35); o=o+n*(h*1.12+.10)[:,None]; o[:,1]=np.where(o[:,1]>.2,.2+(o[:,1]-.2)*.3,o[:,1]); return o
    def raw(s,P,card=False):
        q=(P-HC)/HR; r=np.maximum(np.linalg.norm(q,axis=1),1e-6); u=q/r[:,None]; b=s.base(u); P=P.copy(); P[:,1]-=.23*np.exp(-((np.abs(P[:,0])-1.0)/.42)**2-((P[:,1]+1.8)/.5)**2)*ss(-1.5,-2.5,P[:,2]); x,y,z=P.T     # уголки рта чуть выше: лица были унылые
        t=q+np.c_[x*0,ss(-2.1,-.1,y)*ss(-1.6,.6,z)*(1.0 if card else 2.4),x*0]; t=t/np.linalg.norm(t,axis=1,keepdims=True); u0,u=u,t                                     # шея уходит под низ куба
        fr=ss(.45,.85,-u[:,2]); sx=np.clip(x/HR[0],-.98,.98); sy=np.clip((y-HC[1])/HR[1],-.98,.98)                                                            # спереди — по самим координатам, чтобы нос и губы не сужались
        a=np.arctan2(u[:,0],-u[:,2])*(1-fr)+np.arcsin(np.clip(sx/np.sqrt(1-np.minimum(sy**2,.9)),-.98,.98))*fr; f=np.arcsin(np.clip(u[:,1],-1,1))*(1-fr)+np.arcsin(sy)*fr
        t=AROUND(np.abs(np.degrees(a))); g=np.sign(a+1e-12); hx=np.where(t<1,t,np.where(t<3,1,4-t))*g; hz=np.where(t<1,-1,np.where(t<3,t-2,1)); w=UP(np.degrees(f)); k=np.clip(2-np.abs(w),0,1)      # по кругу и снизу вверх — монотонно, без складок
        v=np.c_[hx*k,np.clip(w,-1,1),hz*k]; v=v/(np.abs(v)**POW).sum(1,keepdims=True)**(1/POW)
        face=ss(3.0,1.9,np.abs(x))*ss(-7.0,-5.9,y)*ss(-.35,-1.1,y)*ss(.1,.5,-u[:,2]); ear=ss(2.7,3.0,np.abs(x))*ss(-1.1,-.4,z)*ss(2.4,1.8,z)*ss(-1.9,-2.5,y)*ss(-6.2,-5.6,y); m=.10+.90*np.maximum(face,ear*.75)
        if card: rs=s.skin(u0); rel=np.clip(rs/b-1,-.3,.42)*m+np.clip((r-rs)/b,.022,.15)*(.7+.3*m)
        else: rel=np.clip(r/b-1,-.30,.42)*m*(1-ss(.55,.85,u[:,1])*(1-face)); rel=np.where(rel<0,rel*(1-.85*ss(1.5,2.4,np.abs(x))*ss(-5.0,-5.7,y)),rel)     # виски без ям
        n=nrm(np.sign(v)*np.abs(v)**(POW-1)); n=nrm(n*.8+nrm(v)*.2); o=CEN+v*HALF+n*(rel*4.0)[:,None]; o[:,0]*=taper(o[:,1]); return o
    def skin(s,u): d,k=s.sk[0].query(u,4); return s.sk[1][k].max(1)
    def eyes(s,E):
        s.E=E; s.ec=[]; s.es=[]
        for e in E:
            f=e+[0,0,-.72]; h=.35; x=(s.raw((f+[h,0,0])[None])-s.raw((f-[h,0,0])[None]))[0]/(2*h); y=(s.raw((f+[0,h,0])[None])-s.raw((f-[0,h,0])[None]))[0]/(2*h); k=float((np.linalg.norm(x)+np.linalg.norm(y))/2); s.es.append(k); s.ec.append(s.raw(f[None])[0]+np.array([0,0,.72*k]))
        return np.array(s.ec)
    def __call__(s,P,card=False):
        o=s.raw(P,card)
        for e,c,k in zip(s.E,s.ec,s.es): d=np.linalg.norm((P-e)*[.85,1,1],axis=1); w=(1-ss(.95,2.0,d))[:,None]; o=o*(1-w)+(c+(P-e)*k)*w
        return o
def feature(P):
    """где черты лица и уши (1) — их не сглаживаем; остальное — ровная поверхность куба"""
    x,y,z=np.abs(P[:,0]),P[:,1],P[:,2]; f=ss(2.35,1.75,x)*ss(-6.5,-5.9,y)*ss(-.5,-1.0,y)*ss(-1.6,-2.3,z); e=ss(2.75,2.95,x)*ss(-1.0,-.5,z)*ss(2.4,2.0,z)*ss(-2.2,-2.6,y)*ss(-6.1,-5.7,y); return np.maximum(f,e)
def smooth(V,P,it=14):
    """V — готовые вершины четырёхугольников, P — где они были на голове"""
    k,i0,w=np.unique(np.round(P*500).astype(int),axis=0,return_index=True,return_inverse=True); w=w.ravel(); Q=w.reshape(-1,4); a=np.vstack([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]); a=np.vstack([a,a[:,::-1]]); a=np.unique(a[a[:,0]!=a[:,1]],axis=0); N=len(k); d=np.bincount(a[:,0],minlength=N).clip(1); X=V[i0].copy(); X[:,0]/=taper(X[:,1]); m=(1-feature(P[i0]))[:,None]*.6
    for _ in range(it): S=np.stack([np.bincount(a[:,0],X[a[:,1],c],N) for c in range(3)],1)/d[:,None]; X+=(S-X)*m; c=(X-CEN)/HALF; c/=(np.abs(c)**POW).sum(1,keepdims=True)**(1/POW); X+=(CEN+c*HALF-X)*m/.6      # разгладить и вернуть на куб
    X[:,0]*=taper(X[:,1]); return X[w]
def normals(V):
    n=len(V)//4; a,b,c,d=V[0::4],V[1::4],V[2::4],V[3::4]; f=np.cross(c-a,d-b); w=np.unique(np.round(V*400).astype(int),axis=0,return_inverse=True)[1].ravel(); N=np.zeros((w.max()+1,3)); np.add.at(N,w,np.repeat(f,4,0)); return nrm(N[w])
def make(i):
    eye,L=read(IN+f'{i}.bin'); C=Cube(L[0][0][1][:,:3]*16); ec=C.eyes(eye*16); out=[]
    for l in L:
        Q=[]; H=[v[:,:3]*16 for k,v,_,_ in l if k==4]; H=np.vstack([h.reshape(-1,4,3).mean(1) for h in H]+H) if H else None
        for k,v,bi,bd in l:
            v=v.copy(); P=v[:,:3]*16
            if k in(1,2): e=k-1; N=C.ec[e]+(P-C.E[e])*C.es[e]
            else:
                N=N0=C(P,k>=3)
                if k==0: N=smooth(N,P)
                if k==0 and H is not None: c=cKDTree(H).query_ball_point(P,.9,return_length=True); w=ss(.12,.75,c/np.percentile(c[c>0],85)); N=N+(CEN-N)*(w*.06)[:,None]             # под волосами кожа глубже — не просвечивает
                if len(bi): bd=(C(P[bi]+bd*16,k>=3)-N0[bi])/16
                sg=np.sign((normals(P)*v[:,5:8]).sum()); v[:,5:8]=normals(N)*sg if k==0 else v[:,5:8]
            v[:,:3]=N/16; Q.append((k,v,bi,bd))
        out.append(Q)
    os.makedirs(OUT,exist_ok=True); write(OUT+f'{i}.bin',ec/16,out); return out
GEAR=R+'armor/pkg/assets/stalarmor/gear/'
def gear():
    """маски и шлемы «Брони Зоны» (сделаны на обычную голову) — на куб: тот же ход, что у кожи, а толщина над кожей остаётся своей"""
    _,L=read(IN+'0.bin'); V=L[0][0][1][:,:3]*16; C=Cube(V); os.makedirs(GEAR+'cube',exist_ok=True)
    for g in 'gp5 baff resp pano pmk fast steel heavy ratnik'.split():
        d=open(GEAR+g+'.bin','rb').read(); m,l=struct.unpack_from('>ii',d,0); o=8; f=open(GEAR+f'cube/{g}.bin','wb'); f.write(struct.pack('>ii',m,l))
        for _ in range(l):
            n,=struct.unpack_from('>i',d,o); o+=4; f.write(struct.pack('>i',n))
            for _ in range(n):
                b,c=struct.unpack_from('>ii',d,o); o+=8; v=np.frombuffer(d,'>f4',c*8,o).reshape(-1,8).astype(float).copy(); o+=c*32; P=v[:,:3]*16; e=.04; N=C.over(P); q=v[:,5:8]; a=nrm(np.cross(q,np.where(np.abs(q[:,1:2])<.9,[[0,1.,0]],[[1.,0,0]]))); t=np.cross(q,a); v[:,:3]=N/16
                n2=nrm(np.cross(C.over(P+a*e)-N,C.over(P+t*e)-N)); v[:,5:8]=n2; f.write(struct.pack('>ii',b,c)+tidy(v).astype('>f4').tobytes())
        f.close()
VEST=R+'armor/pkg/assets/stalarmor/vest/'; HA=np.array([3.72,2.72]); HB=np.array([4.42,2.70])            # полуширина и полуглубина груди: у человека и у коробочного тела под броником
def chest(P):
    """броник с человеческой груди — на прямоугольную: сечение растянуто до скруглённого прямоугольника, толщина своя, плечи ниже"""
    q=P[:,[0,2]]/HA; r=np.maximum(np.linalg.norm(q,axis=1),1e-6); d=q/r[:,None]; k=5.; v=d/(np.abs(d)**k).sum(1,keepdims=True)**(1/k); n=nrm(np.sign(v)*np.abs(v)**(k-1)/HB); h=(r-1)*np.linalg.norm(d*HA,axis=1); o=v*HB*np.minimum(r,1)[:,None]+n*np.maximum(h,0)[:,None]*1.05
    y=P[:,1]; y=np.where(y<1,1-(1-y)*.80,np.where(y>9.5,9.5+(y-9.5)*1.0,y)); return np.c_[o[:,0],y,o[:,1]]
def pad(P,s):
    """наплечник на коробочную руку; s=+1 правая (кость 2), −1 левая"""
    x=P[:,0]*s; return np.c_[((x+.3)*1.36-1.02)*s,(P[:,1]+2.1)*1.12-2.55,P[:,2]*1.16]
def vests():
    for p in glob.glob(VEST+'*.bin'):
        g=os.path.basename(p)
        if g.startswith('box_'): continue
        d=open(p,'rb').read(); m,l=struct.unpack_from('>ii',d,0); o=8; f=open(VEST+'box_'+g,'wb'); f.write(struct.pack('>ii',m,l))
        for _ in range(l):
            n,=struct.unpack_from('>i',d,o); o+=4; f.write(struct.pack('>i',n))
            for _ in range(n):
                b,c=struct.unpack_from('>ii',d,o); o+=8; v=np.frombuffer(d,'>f4',c*8,o).reshape(-1,8).astype(float).copy(); o+=c*32; F=chest if b==1 else (lambda P,b=b:pad(P,1 if b==2 else -1)); P=v[:,:3]*16; e=.04; N=F(P); q=v[:,5:8]; a=nrm(np.cross(q,np.where(np.abs(q[:,1:2])<.9,[[0,1.,0]],[[1.,0,0]]))); t=np.cross(q,a); v[:,:3]=N/16
                v[:,5:8]=nrm(np.cross(F(P+a*e)-N,F(P+t*e)-N)); f.write(struct.pack('>ii',b,c)+tidy(v).astype('>f4').tobytes())
        f.close()
def atlas(i): a=cv2.imread(TX+f'{i}.jpg'); h=cv2.imread(TX+f'{i}_h.png',-1); a=cv2.resize(a,(1024,1024)); h=cv2.resize(h,(1024,512)); return np.vstack([np.dstack([a,np.full((1024,1024),255,np.uint8)]),h])
def shot(l,at,e,w=330,h=360,fov=26):
    X=np.vstack([np.c_[v[:,:3]*[1,-1,-1]*16,v[:,3:5],v[:,5:8]*[1,-1,-1]].reshape(-1,4,8)[:,[0,1,2,0,2,3]].reshape(-1,8) for k,v,_,_ in sorted(l,key=lambda p:p[0]) if k!=3]).astype(np.float32); c=np.array([0,4.1,0]); return pv.render(X,at,c+nrm(np.array(e,float))*24,c,fov,w,h)
if __name__=='__main__' and sys.argv[1:]==['gear']: gear(); vests(); import toon; toon.gear()          # и сразу на рисованную голову
elif __name__=='__main__':
    ids=[int(a) for a in sys.argv[1:]] or range(15); R_=[]
    for i in ids: o=make(i); at=atlas(i); R_.append(np.hstack([shot(o[0],at,e) for e in ((0,0,1),(.7,.12,.8),(1,.05,.05))]))
    while len(R_)%3: R_.append(R_[0]*0)
    cv2.imwrite('/tmp/cube.jpg',np.vstack([np.hstack(R_[j:j+3]) for j in range(0,len(R_),3)]),[cv2.IMWRITE_JPEG_QUALITY,88])
