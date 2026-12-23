import json,struct,sys,numpy as np,cv2; sys.path[:0]=['/home/claude/escape-from-zone-/dev/src/guns/tools','/home/claude/escape-from-zone-/dev/src/guns']
import packview as pv
def glb(f):
    b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); B=b[28+n:]; A=j['accessors']; V=j['bufferViews']; p=j['meshes'][0]['primitives'][0]; assert len(j['meshes'])==1
    def g(i):
        a=A[i]; v=V[a['bufferView']]; k={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]; t={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); return np.frombuffer(B,t,a['count']*k,o).reshape(-1,k)
    P,T,N,I=g(p['attributes']['POSITION']),g(p['attributes']['TEXCOORD_0']),g(p['attributes']['NORMAL']),g(p['indices']).reshape(-1,3).astype(int); v=V[j['images'][0]['bufferView']]; im=cv2.imdecode(np.frombuffer(B,np.uint8,v['byteLength'],v.get('byteOffset',0)),1); return P.astype(float),T.astype(float),N.astype(float),I,im
F={'blind_dog':'blind_dog_2','flesh':'flesh_2'}
def boar():
    R='/tmp/sm/assets/stalmut/'; b=open(R+'mesh/boar.mesh','rb').read(); n=struct.unpack('>i',b[4:8])[0]; o=8; A=[]
    for i in range(n):
        l=struct.unpack('>H',b[o:o+2])[0]; o+=2+l; c=struct.unpack('>i',b[o:o+4])[0]; o+=4; A.append(np.frombuffer(b,'>f4',c*44,o).astype(float).reshape(c,4,11)[:,:3]); o+=c*176
    A=np.concatenate(A).reshape(-1,11); P=A[:,:3]*[-1,1,-1]; N=A[:,3:6]*[-1,1,-1]; k=1.9/np.ptp(P[:,2]); P=P*k; return P,A[:,6:8].copy(),N,np.arange(len(A)).reshape(-1,3),cv2.imread(R+'textures/entity/boar.png',1)
def load(k): return glb(f'/home/claude/w/mut/v2/{k}.glb')
def ortho(P,T,N,I,im,ax,W=620,S=300):   # ax: 'front' смотрим на -z, 'side' смотрим из +x
    X=np.c_[P[I.ravel()],T[I.ravel()],N[I.ravel()]].astype(np.float32); c=np.zeros(3); D=60; e=c+np.array([0,0,D] if ax=='front' else [D,0,0] if ax=='side' else [0,D,.01]); fov=2*np.degrees(np.arctan(1.05/D)); return pv.render(X,cv2.cvtColor(cv2.resize(im,(1024,1024),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2BGRA),e,c,fov,W,W)
def grid(S):
    W=S.shape[0]; S=S.copy()
    for i in range(-10,11):
        p=int(W/2+i*.1/1.05*W/2); c=(0,0,255) if i%5==0 else (190,190,190); cv2.line(S,(p,0),(p,W),c,1); cv2.line(S,(0,p),(W,p),c,1)
        if i%2==0: cv2.putText(S,f'{i/10:.1f}',(p+1,10),0,.33,(200,0,0),1); cv2.putText(S,f'{-i/10:.1f}',(1,p-1),0,.33,(200,0,0),1)
    return S
if __name__=='__main__':
    for k in sys.argv[1:]:
        P,T,N,I,im=load(k); print(k,len(P),len(I),P.min(0).round(2),P.max(0).round(2),im.shape); s=grid(ortho(P,T,N,I,im,'side')); f=grid(ortho(P,T,N,I,im,'front')); cv2.putText(s,k+' side(+x)',(200,600),0,.6,(255,0,0),2); cv2.imwrite(f'/tmp/v_{k}.png',np.hstack([s,f]))
