import sys,numpy as np;sys.path.insert(0,'/tmp')
P=np.load('/tmp/m_ghil/hP.npy');UV=np.load('/tmp/m_ghil/hUV.npy');I=np.load('/tmp/m_ghil/hI.npy').reshape(-1,3);comp=np.load('/tmp/m_ghil/comp.npy')
cell=float(sys.argv[1])
fv=(P[:,1]>0.27)&(P[:,1]<0.67)&(np.abs(P[:,0])<0.18)&(P[:,2]>0.04)
kp=np.where(fv[:,None],np.floor(P/0.008),np.floor(P/cell)).astype(np.int64)
kp=np.concatenate([kp,fv[:,None].astype(np.int64)],1)
_,pid,pc=np.unique(kp,axis=0,return_inverse=True,return_counts=True);pid=pid.ravel()
PM=np.zeros((len(pc),3));np.add.at(PM,pid,P);PM/=pc[:,None]
key=np.stack([pid,comp.astype(np.int64)],1)
_,vid,vc=np.unique(key,axis=0,return_inverse=True,return_counts=True);vid=vid.ravel()
NU=np.zeros((len(vc),2));np.add.at(NU,vid,UV);NU/=vc[:,None]
vp=np.zeros(len(vc),np.int64);vp[vid]=pid
T=vid[I];pt=vp[T]
ok=(pt[:,0]!=pt[:,1])&(pt[:,1]!=pt[:,2])&(pt[:,0]!=pt[:,2]);T=T[ok]
s=np.sort(T,1);_,u=np.unique(s,axis=0,return_index=True);T=T[np.sort(u)]
used=np.unique(T);rm=-np.ones(len(vc),int);rm[used]=np.arange(len(used))
np.savez('/tmp/m_ghil/dec.npz',P=PM[vp][used],UV=NU[used],T=rm[T]);print('total',len(T),len(used))
