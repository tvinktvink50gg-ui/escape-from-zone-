import sys,numpy as np;sys.path.insert(0,'/tmp')
from cluster2 import decimate
P=np.load('/tmp/m_ghil/hP.npy');UV=np.load('/tmp/m_ghil/hUV.npy');I=np.load('/tmp/m_ghil/hI.npy').reshape(-1,3);comp=np.load('/tmp/m_ghil/comp.npy')
cy=P[I].mean(1)[:,1]; cx=P[I].mean(1)
face=(cx[:,1]>0.28)&(cx[:,1]<0.66)&(np.abs(cx[:,0])<0.17)&(cx[:,2]>0.05)
parts=[]
for m,c,u in ((face,0.008,0.006),(~face,float(sys.argv[1]),0.03)):
    NP,NU,T=decimate(P,UV,I[m].ravel(),c,u,comp);parts.append((NP,NU,T));print(m.sum(),len(T))
NP=np.concatenate([parts[0][0],parts[1][0]]);NU=np.concatenate([parts[0][1],parts[1][1]]);T=np.concatenate([parts[0][2],parts[1][2]+len(parts[0][0])])
np.savez('/tmp/m_ghil/dec.npz',P=NP,UV=NU,T=T);print('total',len(T))
