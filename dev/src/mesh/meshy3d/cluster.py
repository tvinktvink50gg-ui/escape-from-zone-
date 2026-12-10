import sys,numpy as np;sys.path.insert(0,'/tmp')
from rend import load,acc
def decimate(P,UV,I,cell,uvcell):
    kp=np.floor(P/cell).astype(np.int64);ku=np.floor(UV/uvcell).astype(np.int64)
    key=np.concatenate([kp,ku],1)
    uniq,inv,cnt=np.unique(key,axis=0,return_inverse=True,return_counts=True)
    inv=inv.ravel();n=len(uniq)
    NP=np.zeros((n,3));NU=np.zeros((n,2))
    np.add.at(NP,inv,P);np.add.at(NU,inv,UV);NP/=cnt[:,None];NU/=cnt[:,None]
    T=inv[I.reshape(-1,3)]
    ok=(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])
    T=T[ok]
    # dedupe
    s=np.sort(T,1);_,u=np.unique(s,axis=0,return_index=True);T=T[np.sort(u)]
    used=np.unique(T);remap=-np.ones(n,int);remap[used]=np.arange(len(used))
    return NP[used],NU[used],remap[T]
if __name__=='__main__':
    j,B=load('/tmp/m_sold2/model.glb');pr=j['meshes'][0]['primitives'][0]
    P=acc(j,B,pr['attributes']['POSITION']).astype(float);UV=acc(j,B,pr['attributes']['TEXCOORD_0']).astype(float);I=acc(j,B,pr['indices'])
    for c in (0.006,0.009,0.012):
        NP,NU,T=decimate(P,UV,I,c,c*1.0)
        print(c,len(NP),len(T))
