import sys, numpy as np, time
t=time.time()
import gen
from core import R, N
from PIL import Image
W=gen.W
img=np.zeros((N,N,3),np.uint8)
h=W.H
base=np.clip((h-55)*6,0,255).astype(np.uint8)
img[...,1]=100+base//3; img[...,0]=60+base//4; img[...,2]=40
img[gen.forest]=(30,80,30)
img[W.occ==1]=(90,90,90); img[W.occ==2]=(200,120,60); img[W.occ==4]=(180,170,60); img[W.occ==5]=(220,220,220)
img[W.water>0]=(40,80,200)
img[gen.treeocc & (W.occ==0)]=(20,60,20)
for (cx,cz),d in W.sparse.items(): pass
Image.fromarray(img).resize((1000,1000),Image.NEAREST).save('/root/w/map/preview.png')
print('time',time.time()-t, 'sparse chunks',len(W.sparse), 'blocks', sum(len(v) for v in W.sparse.values()))
