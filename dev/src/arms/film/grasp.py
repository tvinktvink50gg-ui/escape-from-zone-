"""Хваты и игра рук: ладонь и пальцы на рукояти, цевье, магазине, затворе — по полю расстояний самой пушки, с удобным запястьем и локтем.
Поля пушек — /tmp/sdfc/<ид>.npz. См. perform.py (игра по кадрам) и film.py (посмотреть)."""
from film import *; from scipy.ndimage import distance_transform_edt as edt
if not os.path.exists('/tmp/grasp.so') or os.path.getmtime('/tmp/grasp.so')<os.path.getmtime(H_+'/grasp.c'): assert os.system(f'gcc -O3 -march=native -ffast-math -shared -fPIC -o /tmp/grasp.so {H_}/grasp.c -lm')==0
G_=ctypes.CDLL('/tmp/grasp.so'); vp=ctypes.c_void_p; F_=ctypes.c_float; f32=lambda a:np.ascontiguousarray(a,np.float32)
G_.grasp.argtypes=[vp]*7; G_.grasp.restype=F_; G_.thumb.argtypes=[vp,vp,F_,vp,F_,F_]; G_.thumb.restype=F_; G_.arm.argtypes=[vp]*5; G_.arm.restype=F_; G_.field.argtypes=[I,vp,I,I,I,vp,F_,vp]; G_.closef.argtypes=[vp,vp,F_,I,vp]; G_.skin.argtypes=[vp]*3; G_.sample.argtypes=[vp,I,vp]
G_.init.argtypes=[I]+[vp]*14
pp=lambda a:a.ctypes.data_as(vp)                                         # держит массив, пока идёт вызов
GROUP={'bolt':'bolt','mag_standard':'mag','bullet':'mag','shell_port':'bolt','cover':'cover'}
class SDF:
    def __init__(s,T,h=.0016,pad=.03,clip=(-.62,.40)):
        lo=T.reshape(-1,3).min(0)-pad; hi=T.reshape(-1,3).max(0)+pad; lo[2]=max(lo[2],clip[0]); hi[2]=min(hi[2],clip[1]); n=np.ceil((hi-lo)/h).astype(int)+1; e=np.stack([np.linalg.norm(T[:,a]-T[:,b],axis=1) for a,b in ((0,1),(1,2),(2,0))]).max(0); k=np.clip(np.ceil(e/h*1.1),1,400).astype(int); g=np.zeros(n,bool)
        for m in np.unique(k):
            t=T[k==m]; a,b=np.meshgrid(np.arange(m+1),np.arange(m+1),indexing='ij'); ok=a+b<=m; w=np.stack([a[ok],b[ok],m-a[ok]-b[ok]],1)/m; st=max(1,int(4e6/len(w)))
            for c in range(0,len(t),st): p=np.einsum('ij,njk->nik',w,t[c:c+st]).reshape(-1,3); i=np.round((p-lo)/h).astype(int); i=i[((i>=0)&(i<n)).all(1)]; g[i[:,0],i[:,1],i[:,2]]=True
        f=np.maximum.accumulate(g,0)&np.maximum.accumulate(g[::-1],0)[::-1]; s.lo=f32(lo); s.h=h; s.d=((edt(~f)-edt(f))*h).astype(np.float32); s.solid=f
def fields(G):
    p=f'/tmp/sdfc/{G.id}.npz'; os.makedirs('/tmp/sdfc',exist_ok=True); grp={}
    for n,(P,U,N) in G.parts.items(): grp.setdefault(GROUP.get(n,'body'),[]).append((n,P.reshape(-1,3,3)))
    G.bone={k:v[0][0] for k,v in grp.items()}; key=str([(k,sum(len(t) for _,t in v)) for k,v in grp.items()]); G.sdf={}
    if os.path.exists(p):
        z=np.load(p,allow_pickle=True)
        if str(z['key'])==key:
            for k in grp: s=SDF.__new__(SDF); s.d=z[k+'_d']; s.lo=z[k+'_lo']; s.h=.0016; G.sdf[k]=s
            return
    for k,v in grp.items(): G.sdf[k]=SDF(np.concatenate([t for _,t in v]))
    np.savez(p,key=key,**{k+'_d':s.d for k,s in G.sdf.items()},**{k+'_lo':s.lo for k,s in G.sdf.items()})
# ---- кисть
class HandPts:
    def __init__(s,A):
        P,U,N,W,ix=A.m[0]; q=np.unique(np.round(P/.0032).astype(int),axis=0,return_index=True)[1]; q=q[W[q,3:].sum(1)>.6]; P,N,W=P[q].astype(float),nrm(N[q].astype(float)),W[q]; W=W*np.r_[np.zeros(3),np.ones(16)]; W/=W.sum(1,keepdims=True); o=np.argsort(-W,1)[:,:2]; w=np.take_along_axis(W,o,1); w/=w.sum(1,keepdims=True); d=W[:,4:].sum(1)>.5; k=W[:,4:].argmax(1); s.fi=np.where(d,k//3,-1); s.sg=np.where(d,k%3,-1); s.P,s.N=P,N; A0=A.J[4+3]-A.J[4+12]; A0=nrm(A0-A.H0*(A0@A.H0)); s.A0=A0; s.A=A
        s.palm=(s.fi<0)&(N@A.PN0>.35)&((P-A.J[3])@A.H0>.012); tp=nrm(A.PN0*.55-A0*.85); s.pad=((s.fi>0)&(N@A.PN0>.25))|((s.fi==0)&(N@tp>.35)); a=[f32(P),f32(N),o[:,0].astype(np.int32),o[:,1].astype(np.int32),f32(w[:,0]),s.fi.astype(np.int32),s.sg.astype(np.int32),s.palm.astype(np.uint8),s.pad.astype(np.uint8),f32(A.J),f32(A.AX),f32(A.H0),f32(A.PN0),f32(A0)]
        a=[np.ascontiguousarray(x) for x in a]; G_.init(len(P),*map(pp,a)); s.n=len(P); s.SP=s.par()
    def par(s):
        """сведение пальцев, чтобы согнутые шли рядом"""
        A=s.A; d=lambda i:(lambda v:np.arctan2(v@s.A0,v@A.H0))(A.J[4+i*3+1]-A.J[4+i*3]); g=1 if (np.cross(A.PN0,A.H0)@s.A0)>0 else -1; return [0]+[(d(2)-d(i))*g for i in range(1,5)]
    def open(s,m=-.12,p=.10,sp=1.): return np.concatenate([[0,0,.05,.05]]+[[m,s.SP[i]*sp,p,p*.6] for i in range(1,5)])
    def skin(s,H,q): o=np.zeros((s.n,3),np.float32); G_.skin(pp(f32(H[:3])),pp(f32(q)),pp(o)); return o
def setfield(G,pose,mirror,extra=(),skip=(),only=None):
    """поле всех деталей в кадре (мир — модель в метрах); extra — (SDF, матрица)"""
    k=0; G.keep=[]
    for n,s in G.sdf.items():
        if n in skip or (only and n not in only): continue
        M=G.M(G.bone[n],pose)
        if abs(np.linalg.det(M[:3,:3]))<.2: continue
        iv=f32(np.linalg.inv(M)[:3]); G.keep+=[iv]; G_.field(k,pp(s.d),*s.d.shape,pp(s.lo),s.h,pp(iv)); k+=1
    for s,M in extra: iv=f32(np.linalg.inv(M)[:3]); G.keep+=[iv]; G_.field(k,pp(s.d),*s.d.shape,pp(s.lo),s.h,pp(iv)); k+=1
    G_.fieldn(k,int(mirror))
def cma(f,x0,s0,pop=16,it=50,seed=0,tol=1e-3):
    rs=np.random.RandomState(seed); n=len(x0); m=np.array(x0,float); C=np.eye(n); s=1.; s0=np.asarray(s0,float); mu=pop//2; w=np.log(mu+.5)-np.log(np.arange(1,mu+1)); w/=w.sum(); me=1/(w**2).sum(); cs=(me+2)/(n+me+5); ds=1+cs+2*max(0,np.sqrt((me-1)/(n+1))-1); cc=(4+me/n)/(n+4+2*me/n); c1=2/((n+1.3)**2+me); cm=min(1-c1,2*(me-2+1/me)/((n+2)**2+me)); pc=np.zeros(n); ps=np.zeros(n); ch=np.sqrt(n)*(1-1/(4*n)+1/(21*n*n)); best=(f(m*s0),m*s0)
    for g in range(it):
        D,B=np.linalg.eigh(C); D=np.sqrt(np.maximum(D,1e-12)); Z=rs.randn(pop,n); Y=Z*D@B.T; X=m+s*Y; v=np.array([f(x*s0) for x in X]); o=np.argsort(v)
        if v[o[0]]<best[0]: best=(v[o[0]],X[o[0]]*s0)
        y=w@Y[o[:mu]]; m=m+s*y; ps=(1-cs)*ps+np.sqrt(cs*(2-cs)*me)*(B@((B.T@y)/D)); h=np.linalg.norm(ps)/np.sqrt(1-(1-cs)**(2*g+2))<(1.4+2/(n+1))*ch; pc=(1-cc)*pc+h*np.sqrt(cc*(2-cc)*me)*y; C=(1-c1-cm)*C+c1*(np.outer(pc,pc)+(1-h)*cc*(2-cc)*C)+cm*(Y[o[:mu]].T*w)@Y[o[:mu]]; s*=np.exp(cs/ds*(np.linalg.norm(ps)/ch-1))
        if s*D.max()<tol: break
    return best
AW_R=f32([.12,.8,.5,.6,.04]); AW_L=f32([.08,1.,.6,.5,.01])                  # плечо: насколько свободно, запястье, скрутка, локоть, см даром
class Grasp:
    """подбор кисти: H0 — начальная матрица (мир руки: для левой отражён), c — точка кисти, вокруг которой крутим"""
    def __init__(s,HPt,V,S,aw,wt=(1.,.35,.55,.55,.25,.0012,30,.5),wrap=(1.0,.35,1)): s.h=HPt; s.V=f32(V[:3]); s.S=f32(S); s.aw=f32(aw); s.wt=f32([*wt,*wrap]); s.det=np.zeros(20,np.float32); A=HPt.A; s.c=A.J[3]+A.H0*.075+A.PN0*.025
    def mat(s,H0,x): M=np.eye(4); R=Rt.from_rotvec(x[3:6]).as_matrix(); c=(H0@np.r_[s.c,1])[:3]; M[:3,:3]=R; M[:3,3]=c+x[:3]-R@c; return M@H0
    def ev(s,H,q0,det=False): q=f32(q0).copy(); h=f32(H[:3]); c=G_.grasp(pp(h),pp(q),pp(s.wt),pp(s.V),pp(s.S),pp(s.aw),pp(s.det)); return c,q
    def run(s,H0,q0,prior=(.02,.02,.02),ang=.5,it=45,pop=16,extra=None,seed=0,sig=(.010,.012,.010,.22,.22,.22),R=np.eye(3)):
        pr=np.asarray(prior,float)
        def f(x):
            H=s.mat(H0,x); c,_=s.ev(H,q0); t=R.T@x[:3]; c+=((t/pr)**2).sum()*.35+(x[3:6]**2).sum()/ang**2*.35
            return c+(extra(H) if extra else 0)
        b,x=cma(f,np.zeros(6),np.array(sig),pop,it,seed); H=s.mat(H0,x); _,q=s.ev(H,q0); return H,q.astype(float),b,s.det.copy()
def frame(A,h,pn,at,pt):
    """кисть: пальцы вдоль h, ладонь к pn, точка кисти pt — в at"""
    B=A.basis(h,np.asarray(pn,float))@A.basis(A.H0,A.PN0).T; M=np.eye(4); M[:3,:3]=B; M[:3,3]=np.asarray(at)-B@pt; return M
