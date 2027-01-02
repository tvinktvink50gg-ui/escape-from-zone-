"""где пусто: сверху — что стоит; светлое = далеко до укрытия"""
import os,sys,pickle,numpy as np,cv2
sys.path.insert(0,'/home/claude/gz/dev/src/map18'); sys.path.insert(0,'/home/claude/gz/dev/src/quarry')
from scipy import ndimage as ni
K=sys.argv[1]; WD='/home/claude/w/'+K; A=np.load(WD+'/A.npy'); st,be,loot,hi=pickle.load(open(WD+'/S.pkl','rb')); H,NZ,NX=A.shape
names=[n for n,p in st]
soft=np.array([n in('minecraft:air','minecraft:light') or n.startswith(('stalprops:decal','stalflora:')) and 'tree' not in n or n in('stalprops:papers','stalprops:shells','stalprops:cans','stalprops:leaves_pile') for n in names])
tree=np.array(['stalflora:tree' in n and dict(p).get('cell')=='0' for n,p in st])
road=np.array([n.startswith(('staldecor:asphalt','staldecor:dirt_road','staldecor:crushed','staldecor:pav')) or 'paving' in n for n in names])
zz,xx=np.mgrid[0:NZ,0:NX]; g=hi.astype(int)
S=lambda k:A[np.clip(g+k,0,H-1),zz,xx]
solid=~soft; c1=solid[S(1)]&~tree[S(1)]|solid[S(2)]&~tree[S(2)]&True; tall=solid[S(2)]&~np.array(['stalflora' in n for n in names])[S(2)]; trunk=tree[S(1)]|tree[S(2)]
np.savez('/tmp/gap_'+K+'.npz',low=c1,tall=tall,trunk=trunk,road=road[S(0)]|road[S(1)],hi=g)
cover=tall|trunk; d=ni.distance_transform_edt(~cover); d=np.where(cover,0,d)
im=np.zeros((NZ,NX,3),np.uint8); v=np.clip(d/22,0,1); im[...,1]=(60+120*(1-v)).astype(np.uint8); im[...,2]=(40+215*v).astype(np.uint8); im[...,0]=40; im[road[S(0)]|road[S(1)]]=(im[road[S(0)]|road[S(1)]]*.6+np.array([90,90,90])*.6).clip(0,255); im[tall]=(20,20,20); im[trunk]=(60,110,40)
if len(sys.argv)>2: x0,z0,x1,z1=map(int,sys.argv[2].split(',')); im=im[z0:z1,x0:x1]; d=d[z0:z1,x0:x1]
else:x0=z0=0
for q in range(0,im.shape[1],100): cv2.line(im,(q,0),(q,im.shape[0]),(255,255,255) if 0 else (150,150,150),1); cv2.putText(im,str(q+x0),(q+2,10),0,.35,(255,255,255),1)
for q in range(0,im.shape[0],100): cv2.line(im,(0,q),(im.shape[1],q),(150,150,150),1); cv2.putText(im,str(q+z0),(2,q+12),0,.35,(255,255,255),1)
cv2.imwrite('/tmp/gap_'+K+'.png',im); print(K,'>12 бл. до укрытия',(d>12).mean().round(3),'>20',(d>20).mean().round(3))
