import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def components(n,T):
    a=np.concatenate([T[:,0],T[:,1],T[:,2]]);b=np.concatenate([T[:,1],T[:,2],T[:,0]])
    m=coo_matrix((np.ones(len(a),np.int8),(a,b)),shape=(n,n))
    return connected_components(m,directed=False)[1]
def decimate(P,UV,I,cell,uvcell,comp=None):
    T0=I.reshape(-1,3)
    if comp is None: comp=components(len(P),T0)
    kp=np.floor(P/cell).astype(np.int64);ku=np.floor(UV/uvcell).astype(np.int64)
    key=np.concatenate([kp,ku,comp[:,None].astype(np.int64)],1)
    uniq,inv,cnt=np.unique(key,axis=0,return_inverse=True,return_counts=True)
    inv=inv.ravel();n=len(uniq)
    NP=np.zeros((n,3));NU=np.zeros((n,2))
    np.add.at(NP,inv,P);np.add.at(NU,inv,UV);NP/=cnt[:,None];NU/=cnt[:,None]
    T=inv[T0]
    ok=(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2]);T=T[ok]
    s=np.sort(T,1);_,u=np.unique(s,axis=0,return_index=True);T=T[np.sort(u)]
    used=np.unique(T);remap=-np.ones(n,int);remap[used]=np.arange(len(used))
    return NP[used],NU[used],remap[T]
