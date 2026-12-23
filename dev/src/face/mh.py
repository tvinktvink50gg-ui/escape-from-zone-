"""MakeHuman (CC0): тело + цели + навесное (глаза, брови, ресницы, волосы)"""
import numpy as np, os, functools
M='/home/claude/w/face/makehuman/makehuman/data/'; A='/home/claude/w/face/mha/base/'
def obj(p,groups=None):
    V=[];T=[];F=[];g=''
    for l in open(p):
        s=l.split()
        if not s: continue
        if s[0]=='v': V.append(tuple(map(float,s[1:4])))
        elif s[0]=='vt': T.append(tuple(map(float,s[1:3])))
        elif s[0]=='g': g=s[1]
        elif s[0]=='f' and (groups is None or g in groups):
            q=[tuple(int(x)-1 if x else 0 for x in w.split('/')[:2]) for w in s[1:]]
            F.append(q if len(q)==4 else q+[q[-1]])
    return np.array(V),np.array(T),np.array(F)
@functools.lru_cache(None)
def target(n):
    I=[];D=[]
    for l in open(M+'targets/'+n+'.target'):
        s=l.split()
        if len(s)==4 and s[0][0]!='#': I.append(int(s[0])); D.append(tuple(map(float,s[1:])))
    return np.array(I),np.array(D)
BV,BT,BF=obj(M+'3dobjs/base.obj',('body',))
def body(t):
    V=BV.copy()
    for n,w in t.items():
        i,d=target(n)
        if len(i): V[i]+=d*w
    return V
def cloth(p,V):
    """mhclo → вершины по телу"""
    d=os.path.dirname(p); R=[]; sc=[None]*3; ob=None; on=False
    for l in open(p):
        s=l.split()
        if not s or s[0][0]=='#': continue
        if s[0]=='obj_file': ob=s[1]
        elif s[0] in('x_scale','y_scale','z_scale'): a,b=int(s[1]),int(s[2]); k='xyz'.index(s[0][0]); sc[k]=abs(V[a,k]-V[b,k])/float(s[3])
        elif s[0]=='verts': on=True
        elif on and (s[0].lstrip('-').isdigit()):
            if len(s)==1: i=int(s[0]); R.append((i,i,i,1,0,0,0,0,0))
            else: R.append(tuple(map(int,s[:3]))+tuple(map(float,s[3:9])))
        elif on and s[0]=='delete_verts': break
    R=np.array(R); I=R[:,:3].astype(int); W=R[:,3:6]; D=R[:,6:9]*np.array([x or 1 for x in sc]); X=(V[I]*W[:,:,None]).sum(1)+D
    _,T,F=obj(os.path.join(d,ob)); return X,T,F
def normals(V,F):
    n=np.zeros_like(V); a=np.cross(V[F[:,2,0]]-V[F[:,0,0]],V[F[:,3,0]]-V[F[:,1,0]])
    for k in range(4): np.add.at(n,F[:,k,0],a)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
def soup(V,T,F,N=None):
    """→ [n*3,8] pos uv normal для packview"""
    N=normals(V,F) if N is None else N; t=np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]]).reshape(-1,2)
    u=T[t[:,1]].copy(); u[:,1]=1-u[:,1]; return np.hstack([V[t[:,0]],u,N[t[:,0]]]).astype(np.float32)
