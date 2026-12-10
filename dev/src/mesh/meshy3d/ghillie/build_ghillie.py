import sys,numpy as np;sys.path.insert(0,'/tmp')
from fit_suit import write_glb
from PIL import Image
c=float(sys.argv[1]) if len(sys.argv)>1 else 0.025
d=np.load('/tmp/m_ghil/dec.npz');NP,NU,T=d['P'],d['UV'],d['T']
C=NP[T].mean(1)
part=np.full(len(T),1)
part[C[:,1]>0.30]=0
arm=(np.abs(C[:,0])>0.20)&(C[:,1]>-0.36)&(C[:,1]<=0.30)
part[arm&(C[:,0]<0)]=2;part[arm&(C[:,0]>0)]=3
leg=(C[:,1]<-0.30)&~arm
part[leg&(C[:,0]<0)]=4;part[leg&(C[:,0]>=0)]=5
W=np.empty_like(NP)
W[:,1]=np.interp(NP[:,1],[-0.952,-0.30,0.30,0.95],[0.0,0.75,1.5,2.25])
s=np.interp(NP[:,1],[-1,0.25,0.40,1],[1.08,1.08,1.15,1.15])
W[:,0]=NP[:,0]*s;W[:,2]=NP[:,2]*s
print([int((part==p).sum()) for p in range(6)],W.min(0),W.max(0))
tex=Image.open('/tmp/m_ghil/tex.png').convert('RGBA')
tex2=tex.resize((2048,2048),Image.LANCZOS)
nrm=Image.open('/tmp/m_ghil/nrm.png').resize((1024,1024),Image.LANCZOS)
write_glb('/tmp/m_ghil/ghillie.glb',W,NU,T,part,[tex.resize((1024,1024),Image.LANCZOS),nrm.resize((512,512),Image.LANCZOS)])
tex2.save('/tmp/m_ghil/ghillie.png',optimize=True)
