"""Снаряжение головы: формы полями расстояний → сетка → развёртка (xatlas) → краска по материалам, затенение, потёртости."""
import sys, os, json, struct; sys.path[:0]=['/home/claude/w/face','/home/claude/escape-from-zone-/dev/src/guns/tools','/home/claude/escape-from-zone-/dev/src/guns','/home/claude/escape-from-zone-/dev/src/armor']
from face import *; import packview as pv; from scipy import ndimage as ni; from skimage.measure import marching_cubes; import xatlas
CV=4.; VX=.15; LO=np.array([-16.,-9.,-17.]); HI=np.array([16.,27.,19.]); SH=np.round((HI-LO)/VX).astype(int)
_e=np.load('/home/claude/w/gear/env.npz'); ENV=_e['d'].astype(np.float32); SM={}
def env(s=0):
    """голова, сглаженная на s см (впадины глаз и рта перекрыты)"""
    if s not in SM:
        if s==0: SM[s]=ENV
        else: k=int(round(s*2/VX)); o=ENV; o=ni.distance_transform_edt(ENV>s*1.6).astype(np.float32)*-VX+0; o=(ni.distance_transform_edt(ENV<=s*1.6)*VX).astype(np.float32); o=ni.distance_transform_edt(o<=0)*0+o; q=np.where(o>s*1.6,1,0); d=ni.distance_transform_edt(q)-ni.distance_transform_edt(1-q); SM[s]=-ni.gaussian_filter((d*VX).astype(np.float32),1.6)
    return SM[s]
class G_:
    """подсетка: P — координаты, D(s) — расстояние до головы"""
    def __init__(g,lo,hi):
        g.a=np.maximum(np.floor((np.array(lo)-LO)/VX).astype(int),0); g.b=np.minimum(np.ceil((np.array(hi)-LO)/VX).astype(int),SH); ax=[LO[i]+(np.arange(g.a[i],g.b[i])+.5)*VX for i in range(3)]; g.X,g.Y,g.Z=[q.astype(np.float32) for q in np.meshgrid(*ax,indexing='ij')]; g.s=tuple(slice(g.a[i],g.b[i]) for i in range(3))
    def D(g,s=0): return env(s)[g.s]
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def smax(a,b,k): return -smin(-a,-b,k)
def nrm(v): v=np.asarray(v,float); return v/np.linalg.norm(v)
def cyl(g,a,d,L,r,rd=.12,r2=None):
    """цилиндр от a вдоль d длиной L, радиус r (к концу r2), скругление rd"""
    d=nrm(d); x,y,z=g.X-a[0],g.Y-a[1],g.Z-a[2]; t=x*d[0]+y*d[1]+z*d[2]; q=np.sqrt(np.maximum((x-t*d[0])**2+(y-t*d[1])**2+(z-t*d[2])**2,1e-9)); R=r if r2 is None else r+(r2-r)*np.clip(t/L,0,1); u,v=q-R+rd,np.abs(t-L/2)-L/2+rd; return np.minimum(np.maximum(u,v),0)+np.sqrt(np.maximum(u,0)**2+np.maximum(v,0)**2)-rd
def lat(g,a,d,prof,rd=.08):
    """точёная деталь: [(t0,t1,r)…] вдоль d"""
    d=nrm(d); o=None
    for t0,t1,r in prof: q=cyl(g,np.array(a)+d*t0,d,t1-t0,r,rd); o=q if o is None else np.minimum(o,q)
    return o
def tor(g,c,d,R,r): d=nrm(d); x,y,z=g.X-c[0],g.Y-c[1],g.Z-c[2]; t=x*d[0]+y*d[1]+z*d[2]; q=np.sqrt(np.maximum((x-t*d[0])**2+(y-t*d[1])**2+(z-t*d[2])**2,1e-9)); return np.hypot(q-R,t)-r
def box(g,c,h,rd=.2,R=None):
    p=[g.X-c[0],g.Y-c[1],g.Z-c[2]]
    if R is not None: R=np.asarray(R,float); p=[p[0]*R[i][0]+p[1]*R[i][1]+p[2]*R[i][2] for i in range(3)]
    q=[np.abs(p[i])-h[i]+rd for i in range(3)]; return np.sqrt(sum(np.maximum(v,0)**2 for v in q))+np.minimum(np.maximum(np.maximum(q[0],q[1]),q[2]),0)-rd
def ell(g,c,r): x,y,z=(g.X-c[0])/r[0],(g.Y-c[1])/r[1],(g.Z-c[2])/r[2]; k=np.sqrt(x*x+y*y+z*z); return (k-1)*min(r)
def cap(g,P,r):
    """трубка по ломаной"""
    o=None; P=[np.array(p,float) for p in P]
    for a,b in zip(P,P[1:]): e=b-a; x,y,z=g.X-a[0],g.Y-a[1],g.Z-a[2]; t=np.clip((x*e[0]+y*e[1]+z*e[2])/(e@e),0,1); q=np.sqrt((x-t*e[0])**2+(y-t*e[1])**2+(z-t*e[2])**2)-r; o=q if o is None else np.minimum(o,q)
    return o
def curve(P,n=14):
    from scipy.interpolate import CubicSpline; P=np.array(P,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; return CubicSpline(s,P)(np.linspace(0,s[-1],n))
def rx(a): a=np.radians(a); return np.array([[1,0,0],[0,np.cos(a),np.sin(a)],[0,-np.sin(a),np.cos(a)]])
def ry(a): a=np.radians(a); return np.array([[np.cos(a),0,-np.sin(a)],[0,1,0],[np.sin(a),0,np.cos(a)]])
class Item:
    def __init__(s): s.c=[]
    def add(s,mat,lo,hi,f): g=G_(lo,hi); s.c.append((mat,g.a,g.b,np.asarray(f(g),np.float32)))
    def both(s,mat,lo,hi,f):
        """деталь справа (x>0) и её отражение"""
        g=G_(lo,hi); v=np.asarray(f(g),np.float32); s.c.append((mat,g.a,g.b,v)); a,b=g.a.copy(),g.b.copy(); a[0],b[0]=SH[0]-g.b[0],SH[0]-g.a[0]; s.c.append((mat,a,b,v[::-1]))
    def field(s):
        F=np.full(tuple(SH),2.,np.float32)
        for m,a,b,v in s.c: q=F[a[0]:b[0],a[1]:b[1],a[2]:b[2]]; np.minimum(q,v,out=q)
        return F
    def mats(s,P):
        """материал точки поверхности и расстояние до следующего — для грязи в стыках"""
        n=len(s.c); d=np.full((n,len(P)),9.,np.float32); q=(P-LO)/VX-.5
        for i,(m,a,b,v) in enumerate(s.c):
            k=((q>=a)&(q<=b-1)).all(1)
            if k.any(): d[i,k]=ni.map_coordinates(v,(q[k]-a).T,order=1)
        o=np.argsort(d,0); r=np.arange(len(P)); return np.array([c[0] for c in s.c],object)[o[0]],(d[o[1],r]-d[o[0],r]) if n>1 else np.full(len(P),9.)
def mesh(F,n):
    F=np.pad(F,1,constant_values=2.); V,T,_,_=marching_cubes(F,0.); V=(V-1+.5)*VX+LO; from meshoptimizer.simplifier import lib; z,v_=ctypes.c_size_t,ctypes.c_void_p; f=lib.meshopt_simplify; f.restype=z; f.argtypes=[v_,v_,z,v_,z,z,z,ctypes.c_float,ctypes.c_uint,v_]; P=np.ascontiguousarray(V,np.float32); ix=np.ascontiguousarray(T[:,::-1].ravel(),np.uint32); d=np.zeros_like(ix); k=f(d.ctypes.data,ix.ctypes.data,len(ix),P.ctypes.data,len(P),12,n*3,.02,0,None); T=d[:k].reshape(-1,3); u,j=np.unique(T,return_inverse=True); return P[u],j.reshape(-1,3).astype(np.uint32)
def grad(F,P):
    q=((P-LO)/VX-.5).T; e=1.; o=np.stack([ni.map_coordinates(F,q+np.eye(3)[i][:,None]*e,order=1,mode='nearest')-ni.map_coordinates(F,q-np.eye(3)[i][:,None]*e,order=1,mode='nearest') for i in range(3)],1); return o/np.maximum(np.linalg.norm(o,axis=1,keepdims=True),1e-6)
# ---------------------------------------------------------------- материалы
MT=dict( # цвет, пятнистость, блеск, потёртость кромок (цвет, сила), пыль
 rubber=('#2b2c2b',.22,.22,('#55534d',.35),.35), greyrub=('#6d706a',.22,.18,('#8d8d84',.3),.45), can=('#4a5138',.25,.35,('#8a8a84',.75),.4), black=('#1e1f21',.18,.4,('#4c4d4f',.4),.25), steel=('#77797a',.3,.9,('#a5a6a6',.5),.35), dark=('#121314',.1,.3,('#333',.1),.1), strap=('#4a4636',.3,.05,('#6b6450',.25),.4), blackstrap=('#232426',.3,.05,('#44464a',.25),.35), leather=('#4b3423',.35,.25,('#7b5a3c',.4),.3), pink=('#8c5a52',.25,.05,('#a7776c',.2),.5), white=('#b9b5a8',.2,.03,('#d0ccc0',.1),.65), cloth=('#4d5038',.3,.03,('#6a6a50',.2),.4), foam=('#3a3a38',.3,.03,('#555',.1),.2), glass=('#0c1114',0,1,('#000',0),.12), paint=('#3d472a',.2,.4,('#8f908b',.9),.4), tan=('#8a7a5a',.2,.25,('#b0a07c',.5),.4), orange=('#b0561f',.2,.25,('#d08a55',.3),.45), red=('#7c201a',.2,.3,('#a55',.3),.3), wool=('#2c2e31',.45,.0,('#4a4c50',.15),.3), rubgreen=('#4d5a3c',.2,.25,('#77805f',.3),.4), rubblue=('#4a6b80',.2,.25,('#7f97a5',.3),.4))
def hx(h): h=h if len(h)==7 else '#'+''.join(c*2 for c in h[1:]); return HX(h)
HX=lambda h:np.array([int(h[i:i+2],16) for i in (5,3,1)],np.float32)
def bake(it,F,V,T,S,over={},camo=None,seed=1,extra=None):
    vm,ix,uv=xatlas.parametrize(V.astype(np.float32),T); i,b=uvr(uv[ix].reshape(-1,6).astype(np.float32),S,S); m=i>=0; w=np.hstack([1-b[m].sum(1,keepdims=True),b[m]])[:,:,None]; P=(V[vm][ix[i[m]]]*w).sum(1)
    q=((P-LO)/VX-.5).T
    for _ in range(2): f=ni.map_coordinates(F,q,order=1,mode='nearest'); P=P-grad(F,P)*np.clip(f,-.3,.3)[:,None]*.9; q=((P-LO)/VX-.5).T
    N=grad(F,P); mt,gp=it.mats(P-N*.03); bl=ni.gaussian_filter(F,3.); cv=ni.map_coordinates(bl,q,order=1,mode='nearest'); cv=np.clip(cv*CV,-1,1)          # >0 — выпуклый край
    n1,n2,n3=vn(P,.35,seed,4),vn(P,1.3,seed+3,3),vn(P,6,seed+7,2); C=np.zeros((len(P),3),np.float32); sp=np.zeros(len(P)); 
    for k in set(mt):
        j=mt==k; c,sv,g,(ec,es),du=MT[k]; c=hx(over.get(k,c)); B=np.tile(c,(j.sum(),1))
        if camo and k==camo[0]: from build import camo as cm; B=cm(P[j]*.075,camo[1],seed)*.9
        B=B*(1+(n2[j]-.5)*sv*1.6+(n3[j]-.5)*sv)[:,None]
        if k in('cloth','strap','blackstrap','wool'): B*=(.93+.14*(np.sin(P[j]@[7.,0,7.])*np.sin(P[j][:,1]*(7. if k!='wool' else 4))*.5+.5))[:,None]
        if k=='glass': v=nrm_(N[j]*[1,1,.6]); B=c+np.clip(v[:,1:2]*.5+.35,0,1)**2*np.array([92,80,66])*.75+(ss(.55,.6,np.abs(vn(P[j]*[1,.3,1],.16,5,2)))*22)[:,None]
        else: e=ss(.32,.8,cv[j]+(n2[j]-.5)*.55)*es; B=B*(1-e[:,None])+hx(ec)*e[:,None]*(.75+.5*n3[j])[:,None]
        d=np.clip((n1[j]-.5)*3.2,0,1)*du+ss(-.1,-.7,cv[j])*du*.7; d=np.clip(d,0,.8); B=B*(1-d[:,None])+HX('#5f5442')*d[:,None]*np.clip(B.mean(1,keepdims=True)/70,.45,1.25); C[j]=B; sp[j]=g*(1-d*.8)
    C*=(1-.45*ss(.16,.0,gp)*(mt!='glass'))[:,None]
    if extra: C=extra(C,P,N,mt)
    TT=V[T.astype(int)].reshape(-1,9); c0=V.mean(0); o,_=sky((TT-np.tile(c0,3)).astype(np.float32),P-c0+N*.05,N,dome(200),700,24.,.14); o=np.clip(o/np.percentile(o,96),0,1.1); k=.72; col=np.power((1-k)+k*o[:,None],np.array([1.08,1.02,.92])); C*=col; h=nrm([0,.75,.65]); s=np.clip(N@h,0,1); C+=((s**22)*sp*o*70+(s**5)*sp*o*12)[:,None]
    im=np.zeros((S*S,3),np.float32); im[m]=np.clip(C*1.12,0,255); return vm,ix,uv,spread(im.reshape(S,S,3),m.reshape(S,S)).astype(np.uint8)
def nrm_(v): return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-6)
def tomc(P):
    Q=P*.1*SC*np.array([WX,1,1])*np.array([1,-1,-1])+np.array([0,-S0/16,-.2/16]); y=Q[:,1]; r=np.hypot(P[:,0],P[:,2]); k=1-.42*ss(-.045,.05,y)*ss(11.5,7.5,r); Q[:,0]*=k; Q[:,2]=(Q[:,2]-.012)*k+.012; return Q
def soup_(F,V,T,uv,vm): p=V[vm][T]; N=grad(F,p.reshape(-1,3)); return np.hstack([p.reshape(-1,3),uv[T].reshape(-1,2),N]).astype(np.float32)
def head_soup(i=0):
    b=open((S0R if os.path.exists(S0R) else R0)+f'face/pkg/assets/stalface/heads/{i}.bin','rb').read(); o=28; n=struct.unpack('>i',b[o:o+4])[0]; o+=4; np_=struct.unpack('>i',b[o:o+4])[0]; o+=4; L_=[]
    for _ in range(np_):
        k,c=struct.unpack('>ii',b[o:o+8]); o+=8; D=np.frombuffer(b,'>f4',c*8,o).reshape(-1,8).astype(np.float32).copy(); o+=c*32; q=struct.unpack('>i',b[o:o+4])[0]; o+=4+q*16
        if k<3: D[:,4]*=1.5; L_.append(D.reshape(-1,4,8)[:,[0,1,2,0,2,3]].reshape(-1,8))
    return np.vstack(L_),cv2.imread(R0+f'face/skins/assets/stalface/textures/{i}.jpg')
R0='/home/claude/escape-from-zone-/dev/src/'; S0R='/home/claude/w/round/dev/src/'        # S0R — головы до скругления: формы лепятся по ним
def show(X,im,i=0,hd=True,W_=250,H_=300):
    """вид на голове: анфас, 3/4, бок, сзади"""
    h,ht=head_soup(i); S=1024; at=np.hstack([cv2.resize(im,(S,S)),cv2.resize(ht,(S,S))]); X=X.copy(); X[:,3]*=.5; h=h.copy(); h[:,3]=h[:,3]*.5+.5; h[:,5:]=[0,-1,0]; A=np.vstack([X,h]) if hd else X; A=A.copy(); A[:,[1,2,6,7]]*=-1; c=np.array([0,.27,.02]); return np.hstack([pv.render(A.astype(np.float32),at,c+nrm(e)*3,c,17.5,W_,H_) for e in ((0,.05,1),(.8,.1,.75),(1,.05,-.05),(-.6,.2,-1))])
