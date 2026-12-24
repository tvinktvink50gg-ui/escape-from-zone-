import numpy as np, math
from scipy.spatial import ConvexHull
def R(ax,deg):
    a=math.radians(deg); c,s=math.cos(a),math.sin(a); return np.array({'x':[[1,0,0],[0,c,-s],[0,s,c]],'y':[[c,0,s],[0,1,0],[-s,0,c]],'z':[[c,-s,0],[s,c,0],[0,0,1]]}[ax],float)
def euler(x=0,y=0,z=0): return R('y',y)@R('x',x)@R('z',z)
class Mesh:
    """грани: список (P[n,3], N[n,3], UV[n,2], мат); единицы — пиксели блока (16 = блок), пол y=0, центр 8,8"""
    def __init__(s): s.f=[]
    def add(s,P,uv,mat,N=None):
        P=np.asarray(P,float); 
        if N is None:
            n=np.zeros(3)
            for i in range(len(P)): n+=np.cross(P[i]-P[0],P[(i+1)%len(P)]-P[0])
            n/=np.linalg.norm(n)+1e-12; N=np.repeat(n[None],len(P),0)
        s.f.append([P,np.asarray(N,float),np.asarray(uv,float),mat])
    def tr(s,M=None,t=(0,0,0),k=1.0):
        for f in s.f:
            f[0]=f[0]*k
            if M is not None: f[0]=f[0]@M.T; f[1]=f[1]@M.T
            f[0]=f[0]+np.array(t,float)
        return s
    def __iadd__(s,o): s.f+=[[a.copy(),b.copy(),c.copy(),m] for a,b,c,m in o.f]; return s
    def copy(s): m=Mesh(); m+=s; return m
    def bounds(s): P=np.concatenate([f[0] for f in s.f]); return P.min(0),P.max(0)
    def grid(s,P,UV,mat,closeu=False,flip=False,smooth=True):
        """P[i,j,3] сетка квадов с гладкими нормалями"""
        P=np.asarray(P,float); a,b=P.shape[:2]; nu=a if closeu else a-1
        N=np.zeros_like(P)
        for i in range(nu):
            for j in range(b-1):
                q=[(i,j),((i+1)%a,j),((i+1)%a,j+1),(i,j+1)]; n=np.cross(P[q[2]]-P[q[0]],P[q[3]]-P[q[1]]); 
                for k in q: N[k]+=n
        N/=np.linalg.norm(N,axis=-1,keepdims=True)+1e-9
        if flip: N=-N
        for i in range(nu):
            for j in range(b-1):
                q=[(i,j),((i+1)%a,j),((i+1)%a,j+1),(i,j+1)]; uq=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
                if flip: q=q[::-1]; uq=uq[::-1]
                A=[P[k] for k in q]; U=[UV[k] for k in uq]
                keep=[k for k in range(4) if np.linalg.norm(A[k]-A[k-1])>1e-4]
                if len(keep)<3: continue
                s.add([A[k] for k in keep],[U[k] for k in keep],mat,[N[q[k]] for k in keep] if smooth else None)
D=16.0       # пикселей блока на одну плитку материала
def box(sx,sy,sz,mat,bev=.25,seed=0,rough=0,uv0=None,top=None,scale=1.0):
    """скруглённая коробка с центром в нуле"""
    m=Mesh(); h=np.array([sx,sy,sz])/2; b=min(bev,*(h*.45)); r=np.random.default_rng(seed); u0=r.random(2) if uv0 is None else np.array(uv0)
    V={}
    def v(i,j,k,ax):  # угол (знаки) со сдвигом фаски по двум осям, кроме ax
        sg=np.array([i,j,k],float); p=sg*h
        for a in range(3):
            if a!=ax: p[a]-=sg[a]*b
        key=(i,j,k,ax)
        if key not in V: V[key]=p+(r.normal(0,rough,3) if rough else 0)
        return V[key]
    def face(P,ax,mt):
        P=np.array(P); o=[a for a in range(3) if a!=ax]; long=o[0] if (P[:,o[0]].max()-P[:,o[0]].min())>=(P[:,o[1]].max()-P[:,o[1]].min()) else o[1]; oth=[a for a in o if a!=long][0]
        m.add(P,np.stack([P[:,long]/D*scale+u0[0]+.31*ax,P[:,oth]/D*scale+u0[1]+.17*ax],1),mt)
    for ax in range(3):
        for sg in(-1,1):
            o=[a for a in range(3) if a!=ax]; C=[(-1,-1),(1,-1),(1,1),(-1,1)]; P=[]
            for c in C: q=[0,0,0]; q[ax]=sg; q[o[0]],q[o[1]]=c; P.append(v(*q,ax))
            n=np.cross(P[1]-P[0],P[2]-P[0]); 
            if n[ax]*sg<0: P=P[::-1]
            face(P,ax,top if (top and ax==1 and sg==1) else mat)
    if b>=.1:
        for ax in range(3):       # рёбра вдоль ax
            o=[a for a in range(3) if a!=ax]
            for s1 in(-1,1):
                for s2 in(-1,1):
                    q0=[0,0,0]; q0[o[0]],q0[o[1]]=s1,s2; q1=q0.copy(); q0[ax]=-1; q1[ax]=1
                    P=[v(*q0,o[0]),v(*q1,o[0]),v(*q1,o[1]),v(*q0,o[1])]; n=np.cross(P[1]-P[0],P[2]-P[0]); out=np.zeros(3); out[o[0]],out[o[1]]=s1,s2
                    if n@out<0: P=P[::-1]
                    P=np.array(P); m.add(P,np.stack([P[:,ax]/D+u0[0],P[:,o[0]]/D+u0[1]],1),mat)
        for i in(-1,1):
            for j in(-1,1):
                for k in(-1,1):
                    P=[v(i,j,k,0),v(i,j,k,1),v(i,j,k,2)]; n=np.cross(P[1]-P[0],P[2]-P[0]); 
                    if n@np.array([i,j,k])<0: P=P[::-1]
                    P=np.array(P); m.add(P,P[:,:2]/D+u0,mat)
    return m
def lathe(prof,seg,mat,mats=None,u=1.0,smooth=True,noise=None,cap=True):
    """вращение профиля [(r,y),...] вокруг y; mats — материал на отрезок"""
    m=Mesh(); prof=np.array(prof,float); L=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(prof,axis=0).T))]); a=np.arange(seg)/seg*2*np.pi; n=len(prof)
    ar=sum(prof[i][0]*prof[(i+1)%n][1]-prof[(i+1)%n][0]*prof[i][1] for i in range(n)); fl=ar>0
    G=np.zeros((seg,n,3)); G[...,0]=np.cos(a)[:,None]*prof[:,0]; G[...,2]=np.sin(a)[:,None]*prof[:,0]; G[...,1]=prof[:,1]
    if noise is not None: G=noise(G)
    UV=np.zeros((seg+1,n,2)); UV[...,0]=np.linspace(0,u,seg+1)[:,None]; UV[...,1]=-L/D
    if mats is None and smooth: m.grid(G,UV,mat,True,fl); return m
    k=0
    for j in range(n-1): m.grid(G[:,j:j+2],UV[:,j:j+2],(mats[j] if mats else mat),True,fl)
    return m
def disc(r,y,seg,mat,up=True,uvs=None,cx=0,cz=0):
    m=Mesh(); a=np.arange(seg)/seg*2*np.pi; P=np.stack([np.cos(a)*r+cx,np.full(seg,y),np.sin(a)*r+cz],1); U=np.stack([np.cos(a),np.sin(a)],1)*(uvs or r/D)+.5
    k=seg//2-1; idx=[(i,i+1,seg-2-i,seg-1-i) if i+1<seg-2-i else None for i in range(seg//2)]
    # веер из квадов: пары рядов
    for i in range(seg//2-1):
        q=[i,i+1,seg-2-i,seg-1-i] if i>0 else [0,1,seg-2,seg-1]
        q=[i%seg,(i+1)%seg,(seg-2-i)%seg,(seg-1-i)%seg]; q=list(dict.fromkeys(q))
        if len(q)<3: continue
        if up: q=q[::-1]
        m.add(P[q],U[q],mat,[[0,1 if up else -1,0]]*len(q))
    return m
def tube(path,r,mat,seg=6,capped=False,u=1.0):
    P=np.array(path,float); n=len(P); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; up=np.array([0,1,0.]) if abs(T[0][1])<.9 else np.array([1.,0,0]); G=np.zeros((seg,n,3)); rr=np.full(n,r) if np.isscalar(r) else np.array(r); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))])
    x=np.cross(up,T[0]); x/=np.linalg.norm(x)
    for i in range(n):
        x=x-T[i]*(x@T[i]); x/=np.linalg.norm(x)+1e-9; y=np.cross(T[i],x)
        for k in range(seg): a=k/seg*2*np.pi; G[k,i]=P[i]+rr[i]*(math.cos(a)*x+math.sin(a)*y)
    UV=np.zeros((seg+1,n,2)); UV[...,0]=np.linspace(0,u*max(.12,2*math.pi*np.max(rr)/D),seg+1)[:,None]; UV[...,1]=L/D; m=Mesh(); m.grid(G,UV,mat,True,False)
    if capped:
        for e,s_ in((0,-1),(n-1,1)):
            q=[G[k,e] for k in range(seg)]; q=q if s_>0 else q[::-1]
            for i in range(1,seg-1,2): p=[q[0],q[i],q[i+1]]+([q[i+2]] if i+2<seg else []); m.add(p,[(0.5+(a-P[e])[0]/D,0.5+(a-P[e])[2]/D+(a-P[e])[1]/D) for a in p],mat)
    return m
def chunk(size,seed,mat,n=13,flat=1.0):
    """обломок: выпуклая оболочка случайных точек; почти копланарные треугольники остаются гранями"""
    r=np.random.default_rng(seed); p=r.uniform(-1,1,(n,3)); p/=np.max(np.abs(p),axis=1,keepdims=True)**.75; p*=np.array(size)/2*np.array([1,flat,1]); h=ConvexHull(p); m=Mesh(); u0=r.random(2)
    for s,e in zip(h.simplices,h.equations):
        P=p[s]; 
        if np.cross(P[1]-P[0],P[2]-P[0])@e[:3]<0: P=P[::-1]
        ax=np.argmax(np.abs(e[:3])); o=[a for a in range(3) if a!=ax]; m.add(P,P[:,o]/D*1.4+u0,mat)
    return m
def plane(w,d,mat,y=.06,uv=(0,0,1,1),n=1,h=None):
    """лист на земле (вырез по альфе)"""
    m=Mesh(); X=np.linspace(-w/2,w/2,n+1); Z=np.linspace(-d/2,d/2,n+1); P=np.zeros((n+1,n+1,3)); P[...,0]=X[:,None]; P[...,2]=Z[None]; P[...,1]=y if h is None else h(P[...,0],P[...,2])+y
    U=np.zeros((n+1,n+1,2)); U[...,0]=np.linspace(uv[0],uv[2],n+1)[:,None]; U[...,1]=np.linspace(uv[1],uv[3],n+1)[None]; m.grid(P,U,mat,False,True); return m
# ------------------------------------------------------------------ запекание света
def AO():
    """луч-трассировка затенения на C; собирается сама при первом запуске"""
    import os,subprocess; d=os.path.dirname(os.path.abspath(__file__)); o='/tmp/stalprops_ao.so'
    if not os.path.exists(o) or os.path.getmtime(o)<os.path.getmtime(d+'/ao.c'): subprocess.run(['gcc','-O3','-march=native','-ffast-math','-shared','-fPIC',d+'/ao.c','-o',o,'-lm'],check=True)
    return o
def bake(m,rays=96,tile=None,ground=True,sky=1.0,bounce=.34,gamma=.80,seed=3):
    """цвет вершин: сколько неба видит точка (мягкая тень между мешками, под досками, у земли)"""
    T=[]
    src=[(0,0,0)]+([(t*1.0,0,0) if len(np.shape(t))==0 else t for t in tile] if tile else [])
    for off in src:
        for P,_,_,mt in m.f:
            if mt in NOAO: continue
            for i in range(1,len(P)-1): T.append((P[0]+off,P[i]+off,P[i+1]+off))
    T=np.array(T) if T else np.zeros((0,3,3)); a=T[:,0]; e1=T[:,1]-a; e2=T[:,2]-a
    key={}; V=[]; NN=[]
    for P,N,_,_ in m.f:
        for p,n in zip(P,N):
            k=tuple(np.round(p,3))+tuple(np.round(n,1))
            if k not in key: key[k]=len(V); V.append(p); NN.append(n)
    V=np.array(V); NN=np.array(NN); r=np.random.default_rng(seed); i=np.arange(rays)+.5; ph=np.arccos(1-2*i/rays); th=np.pi*(1+5**.5)*i; S=np.stack([np.cos(th)*np.sin(ph),np.cos(ph),np.sin(th)*np.sin(ph)],1)
    import ctypes; F=lambda q:np.ascontiguousarray(q,np.float32); fp=ctypes.POINTER(ctypes.c_float); pt=lambda q:q.ctypes.data_as(fp)
    B=F([sky*(.55+.45*max(0,d[1])) if d[1]>0 else bounce for d in S]); TT=F(np.concatenate([a,e1,e2],1)) if len(T) else np.zeros((0,9),np.float32); vv,nn,ss=F(V),F(NN),F(S); LW=np.zeros(len(V),np.float32)
    ctypes.CDLL(AO()).ao(len(V),pt(vv),pt(nn),len(T),pt(TT),len(S),pt(ss),pt(B),pt(LW))
    top=(sky*.88); val=np.clip(LW/top,0,1)**gamma; lo_=.42 if tile else .22; val=lo_+(1-lo_)*val
    return [np.array([val[key[tuple(np.round(p,3))+tuple(np.round(n,1))]] for p,n in zip(P,N)]) for P,N,_,_ in m.f]
NOAO={'grit','grit_brick','leaves','paper','oil','ash'}
def obj(m,col,path,mtl):
    """формат Forge OBJ: v vt vn vc, грани 4 индекса"""
    o=[f'mtllib {mtl}']; V={};T={};N={};C={}; F=[]
    def ix(d,k,pre):
        if k not in d: d[k]=len(d)+1; o.append(pre+' '+' '.join(f'{x:g}' for x in k))
        return d[k]
    for (P,Nn,U,mt),c in zip(m.f,col):
        q=[]; U=np.array(U); lo=U.min(0); U=U-np.floor(lo); hi=U.max(0); lo=U.min(0)
        for a in(0,1):
            if hi[a]>1: U[:,a]=U[:,a]-(hi[a]-1) if hi[a]-lo[a]<=1 else (U[:,a]-lo[a])/(hi[a]-lo[a])
        for p,n,u,cc in zip(P,Nn,U,c): q.append('/'.join(map(str,(ix(V,tuple(np.round(p/16,4)),'v'),ix(T,tuple(np.round((u[0],u[1]),4)),'vt'),ix(N,tuple(np.round(n,2)),'vn'),ix(C,(round(cc,2),)*3+(1,),'vc')))))
        F.append((mt,q))
    cur=None
    for mt,q in sorted(F,key=lambda x:x[0]):
        if mt!=cur: o.append('usemtl '+mt); cur=mt
        o.append('f '+' '.join(q))
    open(path,'w').write('\n'.join(o)+'\n'); return len(F)
