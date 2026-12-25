import os,sys,json,struct; sys.path.insert(0,'/home/claude/gz/dev/src/decor'); os.environ.setdefault('DRES','/tmp/ic')
import numpy as np, cv2, math
import pack; from rescale import SCALE
G=os.environ.get('SRC','/home/claude/w/decor/res/assets/staldecor')
def load(n):
    b=open(f'{G}/mesh/{n}.dm','rb').read(); k=struct.unpack('>i',b[4:8])[0]; r=np.frombuffer(b[8:],dtype=[('p','>f4',3),('n','i1',3),('b','u1'),('t','>u2',2)]); P=r['p'].astype(float).reshape(k,3,3); N=r['n'].astype(float).reshape(k,3,3)/127; f=lambda q: np.stack([q[...,0],-q[...,2],q[...,1]],-1); return f(P),f(N),r['t'].astype(float).reshape(k,3,2)/65535
pack.load=load
class O:
    def __getattr__(s,a): return None
_im=cv2.imread
def imread(p,*a):
    if p.startswith(pack.OUT): p=f'{G}/textures/block/'+os.path.basename(p).replace('.jpg','.png')
    return _im(p,*a)
pack.cv2.imread=imread
NM=[l for l in sys.argv[1].split(',')] if len(sys.argv)>1 and sys.argv[1] else [e['id'] for e in json.load(open(G+'/decor.json'))]; out=sys.argv[2] if len(sys.argv)>2 else '/tmp/ic'; sz=int(sys.argv[3]) if len(sys.argv)>3 else 232; nc=int(sys.argv[4]) if len(sys.argv)>4 else 10
L=[]
for n in NM:
    pack.icon(n,sz,2 if sz<400 else 1); a=_im(f'/tmp/ic/textures/item/{n}.png',-1); c=(a[...,:3]*(a[...,3:]/255.)+np.array([88,84,80])*(1-a[...,3:]/255.)).astype(np.uint8); cv2.rectangle(c,(0,0),(7*len(n)+4,13),(0,0,0),-1); cv2.putText(c,n,(2,10),0,.36,(255,255,255),1); L.append(c)
m=nc*8
for j in range(0,len(L),m):
    Q=L[j:j+m]; Q+=[Q[0]*0]*(-len(Q)%nc); cv2.imwrite(f'{out}{j//m}.jpg',np.concatenate([np.concatenate(Q[i:i+nc],1) for i in range(0,len(Q),nc)]),[1,88])
