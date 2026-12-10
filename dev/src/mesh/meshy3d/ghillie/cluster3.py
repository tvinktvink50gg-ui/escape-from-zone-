import numpy as np
def decimate(P,UV,I,cell,comp):
    T0=I.reshape(-1,3)
    kp=np.floor(P/cell).astype(np.int64)
    _,pid,pc=np.unique(kp,axis=0,return_inverse=True,return_counts=True);pid=pid.ravel()
    PM=np.zeros((len(pc),3));np.add.at(PM,pid,P);PM/=pc[:,None]
    key=np.stack([pid,comp.astype(np.int64)],1)
    _,vid,vc=np.unique(key,axis=0,return_inverse=True,return_counts=True);vid=vid.ravel()
    NU=np.zeros((len(vc),2));np.add.at(NU,vid,UV);NU/=vc[:,None]
    vp=np.zeros(len(vc),np.int64);vp[vid]=pid
    NP=PM[vp]
    T=vid[T0]
    ok=(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2]);T=T[ok]
    # drop triangles collapsed in position (different islands same pos cluster)
    pt=vp[T];ok=(pt[:,0]!=pt[:,1])&(pt[:,1]!=pt[:,2])&(pt[:,0]!=pt[:,2]);T=T[ok]
    s=np.sort(T,1);_,u=np.unique(s,axis=0,return_index=True);T=T[np.sort(u)]
    used=np.unique(T);remap=-np.ones(len(vc),int);remap[used]=np.arange(len(used))
    return NP[used],NU[used],remap[T]
