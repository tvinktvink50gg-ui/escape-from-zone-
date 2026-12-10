import sys;sys.path.insert(0,'/tmp')
from fit_suit import *
ymap=([-0.951,-0.27,0.60,0.951],[0.0,0.75,1.5,2.04])
sxz=([-1,0.56,0.67,1],[1.06,1.06,1.5,1.5])
W,NU,T,part,j,B=fit('/tmp/m_sold2/model.glb',0.02,0.03,ymap,sxz)
base,nrm=imgs_from(j,B)
import numpy as np
print([int((part==p).sum()) for p in range(6)])
write_glb('/tmp/m_sold2/army.glb',W,NU,T,part,[base,nrm.resize((1024,1024))])
base.save('/tmp/m_sold2/army.png',optimize=True)
