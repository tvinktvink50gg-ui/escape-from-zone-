"""Фильм от первого лица без игры: пушка пака, анимация, руки человека — тем же счётом, что stalarms (Human.gun) и stalface (Arm.draw).
python3 film.py <пак> <ид> <анимация,…> [кадров] [одежда] → /tmp/film_<ид>.jpg; mp4 — film.py … -v
Оси: x вправо, y вверх, −z вперёд, метры (48,9 точки модели = 1 м); камера — idle_view."""
import sys, os, json, ctypes, numpy as np, cv2, struct, functools
H_=os.path.dirname(os.path.abspath(__file__)); D=os.path.dirname(os.path.dirname(H_)); sys.path[:0]=[D+'/guns']
import handpose as hp; from scipy.spatial.transform import Rotation as Rt, Slerp
if not os.path.exists('/tmp/film.so') or os.path.getmtime('/tmp/film.so')<os.path.getmtime(H_+'/film.c'): assert os.system(f'gcc -O3 -march=native -ffast-math -shared -fPIC -o /tmp/film.so {H_}/film.c -lm')==0
CL=ctypes.CDLL('/tmp/film.so'); fp=np.ctypeslib.ndpointer(np.float32,flags='C'); up=np.ctypeslib.ndpointer(np.uint8,flags='C'); ip=np.ctypeslib.ndpointer(np.int32,flags='C'); I=ctypes.c_int; CL.draw.argtypes=[fp,I,up,I,I,fp,fp,ip,I,I,ctypes.c_float,fp,I]
K=48.9; HU=D+'/face/pkg/assets/stalface/human/'; nrm=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def T4(t): M=np.eye(4); M[:3,3]=t; return M
def R4(R): M=np.eye(4); M[:3,:3]=R; return M
def keys(v):
    if isinstance(v,(list,int,float)): return [0.],[v if isinstance(v,list) else [v]*3]
    t=sorted(v,key=float); g=lambda x:x if isinstance(x,list) else (x.get('post',x.get('pre',x.get('vector'))) if isinstance(x,dict) else [x]*3); g2=lambda x:g(x) if isinstance(g(x),list) else g(x)['vector']; return [float(k) for k in t],[g2(v[k]) for k in t]
class Track:
    def __init__(s,tr):
        s.p=s.r=s.s=None
        if 'position' in tr: t,v=keys(tr['position']); s.p=(t,np.array(v,float))
        if 'scale' in tr: t,v=keys(tr['scale']); s.s=(t,np.array(v,float))
        if 'rotation' in tr: t,v=keys(tr['rotation']); s.r=(t,Rt.from_matrix(np.array([hp._R(*np.radians(a)) for a in v]))); s.sl=Slerp(t,s.r[1]) if len(t)>1 else None
    def at(s,t):
        f=lambda q,d:d if q is None else np.array([np.interp(t,q[0],q[1][:,k]) for k in range(3)]); R_=np.eye(3) if s.r is None else (s.r[1][0] if s.sl is None else s.sl(np.clip(t,s.r[0][0],s.r[0][-1]))).as_matrix(); return f(s.p,np.zeros(3)),R_,f(s.s,np.ones(3))
class FKR(hp.FK):
    def part(s,n,pose):
        b=s.b[n]; p=np.array(b['pivot'],float)
        if b.get('parent'): pp=np.array(s.b[b['parent']]['pivot'],float); pos=np.array([p[0]-pp[0],pp[1]-p[1],p[2]-pp[2]])
        else: pos=np.array([p[0],24-p[1],p[2]])
        M=np.eye(4); M[:3,3]=pos
        if n in pose: o,R_,S=pose[n]; M[:3,3]+=[o[0],-o[1],o[2]]; M[:3,:3]=R_@np.diag(S)
        return M
Dm=np.eye(4); Dm[:3,:3]=np.diag([-1,-1,1.]); Dm[1,3]=24; RZ=np.eye(4); RZ[:3,:3]=np.diag([-1,-1,1.]); KM=np.diag([1/K,1/K,1/K,1.])
def rgba(p,flag=cv2.IMREAD_UNCHANGED):
    a=cv2.imread(p,flag); a=a if a.shape[2]==4 else np.dstack([a,np.full(a.shape[:2],255,np.uint8)]); return np.ascontiguousarray(a)
class Gun:
    def __init__(s,pack,g):
        A=f'{pack}/assets/zone/'; geo=json.load(open(A+f'geo_models/gun/{g}_geo.json'))['minecraft:geometry'][0]; s.id=g; s.b={b['name']:{'pivot':b['pivot'],'parent':b.get('parent')} for b in geo['bones']}; s.fk=FKR(s.b); s.an=json.load(open(A+f'animations/{g}.animation.json'))['animations']; s.idle={b:Track(t).at(0) for b,t in s.an['static_idle']['bones'].items()}; s.tex=rgba(A+f'textures/gun/uv/{g}.png'); s.parts={}; s.tr={}
        iv=next(b for b in geo['bones'] if b['name']=='idle_view'); s.eye=np.array(iv['pivot'])*[-1,1,1]/K; s.roll=np.radians(np.array(iv.get('rotation') or [0,0,0],float)); s.mfov=json.load(open(A+f'display/guns/{g}_display.json')).get('model_fov',60)
        for b in geo['bones']:
            pm=b.get('poly_mesh'); n=b['name']
            if not pm or n.endswith('_illuminated') or n.startswith(('lefthand','righthand')): continue
            P,N,U=(np.array(pm[k],float) for k in ('positions','normals','uvs')); q=np.array([x if len(x)==4 else x+[x[-1]] for x in pm['polys']]); U=U if pm.get('normalized_uvs',True) else U/[geo['description']['texture_width'],geo['description']['texture_height']]; T=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]).reshape(-1,3)
            s.parts[n]=(P[T[:,0]]*[-1,1,1]/K,U[T[:,2]]*[1,-1]+[0,1],N[T[:,1]]*[-1,1,1])
    def pose(s,anim,t):
        if anim is None: return s.idle
        tr=s.tr.get(anim)
        if tr is None: tr=s.tr[anim]={b:Track(x) for b,x in s.an[anim].get('bones',{}).items()}
        return {**s.idle,**{b:x.at(t) for b,x in tr.items()}}
    def M(s,bone,pose):
        """метры C ← метры C покоя без анимации (модель стоит как в файле)"""
        A=Dm@s.fk.world(bone,pose)@np.linalg.inv(Dm@s.fk.world(bone,{})); A=A.copy(); A[:3,3]/=K; return A
    def anchor(s,side,pose):
        M=Dm@s.fk.world(side+'hand_pos',pose)@RZ; sx=-6 if side=='right' else 6; o=(M@np.array([sx,12,0,1.]))[:3]/K; A=np.eye(4); A[:3,:3]=nrm(M[:3,:3].T).T; A[:3,3]=o; return A
    def cam(s):
        """глаза ← модель"""
        return R4(Rt.from_euler('z',s.roll[2]).as_matrix())@T4(-s.eye)
# ------------------------------------------------------------ рука (arm.bin)
def mesh(d,o):
    n,k=struct.unpack_from('>ii',d,o); o+=8; v=np.frombuffer(d,'>f4',n*8,o).reshape(n,8).astype(np.float32); o+=n*32; b=np.frombuffer(d,'u1',n*8,o).reshape(n,8); o+=n*8; ix=np.frombuffer(d,'>u2',k,o).astype(int); o+=k*2; W=np.zeros((n,19),np.float32); np.add.at(W,(np.arange(n)[:,None],b[:,:4]),b[:,4:]/255.); return (v[:,:3],v[:,3:5],v[:,5:8],W,ix),o
class Arm:
    def __init__(s,wear='olive',hu=HU):
        d=open(hu+'arm.bin','rb').read(); f=lambda n,o:np.frombuffer(d,'>f4',n,o).astype(float); s.J=f(72,4).reshape(24,3); s.H0,s.PN0=f(3,292),f(3,304); s.AX=f(30,316).reshape(5,2,3); o=436; n,=struct.unpack_from('>i',d,o); o+=4; s.POSE=f(n*20,o).reshape(n,20); o+=n*80; m,=struct.unpack_from('>i',d,o); o+=4; s.m=[]
        for _ in range(m): q,o=mesh(d,o); s.m.append(q)
        s.LU=np.linalg.norm(s.J[1]-s.J[0]); s.LF=np.linalg.norm(s.J[3]-s.J[1]); s.fit=json.load(open(hu+'outfits.json')); s.hu=hu; s.dress(wear)
    def dress(s,w):
        t=s.fit[w]; s.w=w; s.kind=t.get('glove'); s.long=t['long']; s.col=t.get('color',[1,1,1]); s.skin=rgba(s.hu+'skin.jpg'); s.slv,_=mesh(open(s.hu+f"sleeve_{t['sleeve']}.bin",'rb').read(),0); s.st=rgba(s.hu+f'sleeve_{w}.jpg'); s.gt=None if s.kind is None else rgba(s.hu+f'glove_{s.kind}'+('.png' if s.kind=='holes' else '.jpg'))
    def basis(s,x,y): a=nrm(np.asarray(x,float)); b=nrm(y-a*(y@a)); return np.stack([a,b,np.cross(a,b)],1)
    def bones(s,hand,f,sh,pole,info=None):
        """hand — матрица кисти (метры), f — 20 углов, sh — плечо, pole — локоть; всё для правой"""
        J=s.J; W=(hand@np.r_[J[3],1])[:3]; S=np.array(sh,float); d=W-S; L=np.linalg.norm(d); mx=(s.LU+s.LF)*.985; d=d/L
        if L>mx: S=W-d*mx; L=mx
        L=max(L,abs(s.LU-s.LF)+.02); a=(s.LU**2-s.LF**2+L*L)/(2*L); h=np.sqrt(max(0,s.LU**2-a*a)); pp=np.asarray(pole,float); pp=nrm(pp-d*(pp@d)); E=S+d*a+pp*h; u0,f0=J[1]-J[0],J[3]-J[1]; n0=np.cross(u0,f0); u1,f1=E-S,W-E; n1=np.cross(u1,f1); n1=n1 if n1@n1>1e-9 else np.cross(d,pp)*-1
        RU=s.basis(u1,n1)@s.basis(u0,n0).T; RF=s.basis(f1,n1)@s.basis(f0,n0).T; RH=hand[:3,:3]; ax=nrm(f1); q=Rt.from_matrix(RH@RF.T).as_quat(); q=q if q[3]>=0 else -q; tw=2*np.arctan2(q[:3]@ax,q[3]); tw=tw-2*np.pi if tw>np.pi else tw; B=np.tile(np.eye(4),(19,1,1)); aj=lambda R,j,at:T4(at)@R4(R)@T4(-j); rv=lambda k:Rt.from_rotvec(ax*tw*k).as_matrix()
        B[0]=aj(RU,J[1],E); B[1]=aj(rv(.14)@RF,J[1],E); B[2]=aj(rv(.62)@RF,J[1],E); B[3]=hand
        for i in range(5):
            fl,sp=s.AX[i]; a=f[i*4:i*4+4]; M=hand
            for j,r in enumerate((Rt.from_rotvec(sp*a[1])*Rt.from_rotvec(fl*a[0]),Rt.from_rotvec(fl*a[2]),Rt.from_rotvec(fl*a[3]))): o=J[4+i*3+j]; M=M@T4(o)@R4(r.as_matrix())@T4(-o); B[4+i*3+j]=M
        if info is not None: info.update(S=S,E=E,W=W,tw=tw,over=np.linalg.norm(S-sh),R=(rv(1)@RF).T@RH)
        return B
    def layers(s):
        full=s.kind in('full','rubber'); o=[]; g=.045
        if not s.long: o.append((s.m[2],s.skin,(.97,.97,.97),g))
        o.append((s.m[0] if s.kind is None else s.m[3] if full else s.m[1],s.skin,(.97,.97,.97),g))
        if s.kind: o.append((s.m[6] if s.kind=='rubber' else s.m[5] if full else s.m[4],s.gt,s.col[::-1],.07 if s.kind=='rubber' else .015))
        o.append((s.slv,s.st,(1,1,1),0.)); return o
def skin(m,B):
    P,U,N,W,ix=m; M=np.einsum('ij,jkl->ikl',W,B); p=np.einsum('ikl,il->ik',M[:,:3,:3],P)+M[:,:3,3]; n=np.einsum('ikl,il->ik',M[:,:3,:3],N); return p[ix],U[ix],n[ix]
class Grips:
    def __init__(s,path=D+'/arms/pkg/assets/stalarms/grips.bin'):
        d=open(path,'rb').read(); o=4; n,=struct.unpack_from('>i',d,o); o+=4; s.g={}
        def utf():
            nonlocal o; k,=struct.unpack_from('>H',d,o); o+=2+k; return d[o-k:o].decode()
        for _ in range(n):
            g=utf(); sd=[]
            for k in range(2): v=np.frombuffer(d,'>f4',35,o).astype(float); o+=140; M=np.eye(4); M[:3]=v[:12].reshape(3,4); sd.append((M,v[12:32],v[32:]))
            c,=struct.unpack_from('>i',d,o); o+=4; an={}
            for _ in range(c): nm=utf(); fps,fr=struct.unpack_from('>fi',d,o); o+=8; b=np.frombuffer(d,np.int8,fr*44,o).reshape(fr,2,22)/127.; o+=fr*44; an[nm]=(fps,b[:,:,:20]*2.2,b[:,:,20:]*[.06,1])
            s.g[g]=(sd,an)
S0=np.array([.225,-.275,.10])                                                 # плечи относительно глаз, взгляд прямо
MIR=np.diag([-1.,1,1,1])
class Film:
    def __init__(s,pack,g,wear='olive',grips=None,arm=None): s.G=Gun(pack,g); s.A=arm or Arm(wear); s.gr=(grips or Grips()).g.get(g); s.WR=[np.zeros(3),np.array([1.,0,0])]
    def hands(s,anim,t,pose):
        """матрицы кистей в глазах (левая — отражённая) и пальцы"""
        sd,an=s.gr; out=[]; C=s.G.cam()
        for k,side in enumerate(('right','left')):
            M,q,sh=sd[k]; f=q; push=(0,0)
            if anim in an:
                fps,Q,P=an[anim]; x=np.clip(t*fps,0,len(Q)-1.001); i=int(x); w=x-i; f=Q[i,k]*(1-w)+Q[i+1,k]*w; push=P[i,k]*(1-w)+P[i+1,k]*w
            A=C@s.G.anchor(side,pose); A=A if k==0 else MIR@A@MIR; out.append((A@T4(-sh*push[1])@M@T4(s.A.PN0*push[0]),np.array(f)))
        return out
    def solve(s,hd,info=None):
        s.WR=[(h@np.r_[s.A.J[3],1])[:3]*([-1,1,1] if k else [1,1,1]) for k,(h,_) in enumerate(hd)]; near=np.clip((.24-np.linalg.norm(s.WR[0]-s.WR[1]))/.10,0,1); o=[]
        for k,(h,f) in enumerate(hd):
            pole=np.array([.75,-1,.35]) if k==0 else np.array([.45,-1,.05])*(1-near)+np.array([.8,-1,.25])*near; i={}; o.append(s.A.bones(h,f,S0,pole,i)); 
            if info is not None: info.append(i)
        return o
    def items(s,anim,t):
        G=s.G; pose=G.pose(anim,t); C=G.cam(); L=[]; pr=dict(G.parts)
        if 'additional_magazine' in pose and 'mag_standard' in pr: pr['additional_magazine']=pr['mag_standard']
        for n,(P,U,N) in pr.items():
            if n=='additional_magazine': 
                W=Dm@G.fk.world(n,pose); s_=np.abs(np.linalg.det(W[:3,:3])); W0=Dm@G.fk.world('mag_standard',{}); A=W@np.linalg.inv(W0); A=A.copy(); A[:3,3]/=K
            else: A=G.M(n,pose); s_=np.abs(np.linalg.det(A[:3,:3]))
            if s_<1e-6: continue
            A=C@A; L.append((P@A[:3,:3].T+A[:3,3],U,N@A[:3,:3].T,G.tex,(1,1,1),.0,1))
        hd=s.hands(anim,t,pose); info=[]; B=s.solve(hd,info); s.info=info
        for k in range(2):
            for m,tx,tint,gl in s.A.layers():
                p,u,n=skin(m,B[k]); p,n=(p*[-1,1,1],n*[-1,1,1]) if k else (p,n); L.append((p,u,n,tx,tint,gl,2+k))
        return L
    def shot(s,anim,t,W=800,H=450,ss=2,fov=60,eye=None,look=None,bg=(70,64,60)):
        w,h=W*ss,H*ss; col=np.empty((h,w,3),np.float32); col[:]=bg; dep=np.zeros((h,w),np.float32); idb=np.zeros((h,w),np.int32); f=h/2/np.tan(np.radians(fov)/2); V=np.eye(4)
        if eye is not None: z=-nrm(np.asarray(look,float)-eye); x=nrm(np.cross([0,1,0],z)); V[:3,:3]=np.stack([x,np.cross(z,x),z]); V[:3,3]=-V[:3,:3]@np.asarray(eye,float)
        for p,u,n,tx,tint,gl,i in s.items(anim,t):
            q=np.empty((len(p),9),np.float32); q[:,:3]=p@V[:3,:3].T+V[:3,3]; q[:,3:5]=u; q[:,5:8]=n@V[:3,:3].T; q[:,8]=1; CL.draw(np.ascontiguousarray(q),len(q)//3,tx,tx.shape[1],tx.shape[0],col,dep,idb,w,h,f,np.array([*tint,gl,0,0,0],np.float32),i)
        s.ids=idb; return cv2.resize(np.clip(col,0,255),(W,H),interpolation=cv2.INTER_AREA).astype(np.uint8)
def sheet(F,anim,n=12,cols=4,**k):
    L=F.G.an[anim].get('animation_length',.05) if anim else 0; o=[]
    for i in range(n): t=L*i/max(1,n-1); im=F.shot(anim,t,**k); cv2.putText(im,f'{F.G.id} {anim} {t:.2f}',(6,16),0,.45,(255,255,255),1,cv2.LINE_AA); o.append(im)
    while len(o)%cols: o.append(np.zeros_like(o[0]))
    return np.vstack([np.hstack(o[i:i+cols]) for i in range(0,len(o),cols)])
if __name__=='__main__':
    a=[x for x in sys.argv[1:] if x[0]!='-']; F=Film(a[0],a[1],a[4] if len(a)>4 else 'olive')
    if '-v' in sys.argv:
        for an in a[2].split(','):
            L=F.G.an[an]['animation_length']; vw=cv2.VideoWriter(f'/tmp/film_{a[1]}_{an}.mp4',cv2.VideoWriter_fourcc(*'mp4v'),30,(800,450)); [vw.write(F.shot(an,i/30)) for i in range(int(L*30)+1)]; vw.release()
    else: cv2.imwrite(f'/tmp/film_{a[1]}.jpg',np.vstack([sheet(F,an if an!='idle' else None,int(a[3]) if len(a)>3 else 12,W=480,H=270) for an in a[2].split(',')]),[cv2.IMWRITE_JPEG_QUALITY,88])
