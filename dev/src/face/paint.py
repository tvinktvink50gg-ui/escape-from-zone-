"""Рисованные лица на человеческой голове: python3 paint.py [номер …]
heads/N.bin и textures/N.jpg, N_h.png от faces.py (фото) → крупнее нос, брови, скулы, челюсть (сетка) и мазки вместо пор (картинка).
Исходники (фото и ровная сетка) — git 0d6a96e; путь к ним — SRC."""
import sys,os,struct,numpy as np,cv2; from scipy.spatial import cKDTree
R=os.path.dirname(os.path.abspath(__file__))+'/'; SRC=os.environ.get('SRC','/home/claude/w/photo/'); OB=R+'pkg/assets/stalface/heads/'; OT=R+'skins/assets/stalface/textures/'
def read(p):
    b=open(p,'rb').read(); o=0
    def g(f): nonlocal o; r=struct.unpack_from('>'+f,b,o); o+=struct.calcsize('>'+f); return r if len(r)>1 else r[0]
    m=g('i'); e=g('6f'); n=g('i'); L=[]
    for _ in range(n):
        P=[]
        for _ in range(g('i')):
            k,c=g('2i'); v=np.frombuffer(b,'>f4',c*8,o).reshape(-1,8).astype(np.float32).copy(); o+=c*32; d=g('i'); q=np.frombuffer(b,np.dtype([('i','>i4'),('d','>f4',3)]),d,o).copy(); o+=d*16; P.append([k,v,q])
        L.append(P)
    return m,e,L
def write(p,m,e,L):
    with open(p,'wb') as f:
        f.write(struct.pack('>i6fi',m,*e,len(L)))
        for P in L:
            f.write(struct.pack('>i',len(P)))
            for k,v,q in P: f.write(struct.pack('>2i',k,len(v))); f.write(v.astype('>f4').tobytes()); f.write(struct.pack('>i',len(q))); f.write(q.tobytes())
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def sculpt(e,L,gain):
    """черты крупнее: разница с разглаженной формой умножена; у глаз и на шее — как было"""
    v=[v for k,v,_ in L[0] if k==0][0]; X,ix=np.unique(np.round(v[:,:3],5),axis=0,return_inverse=True); ix=ix.ravel(); Q=ix.reshape(-1,4); E=np.vstack([Q[:,[i,(i+1)%4]] for i in range(4)]); E=E[E[:,0]!=E[:,1]]; E=np.vstack([E,E[:,::-1]]); n=len(X); deg=np.maximum(np.bincount(E[:,0],minlength=n),1)
    S=X.astype(np.float64).copy()
    for _ in range(260): A=np.stack([np.bincount(E[:,0],S[E[:,1],c],n) for c in range(3)],1)/deg[:,None]; S+=.5*(A-S)
    ey=np.array(e).reshape(2,3); d=np.min([np.linalg.norm(X-q,axis=1) for q in ey],0); h=X[:,1].max()-X[:,1].min(); w=ss(.050*h,.13*h,d); lo=X[:,1].max(); w*=ss(lo-.06*h,lo-.30*h,X[:,1]); D=(X-S)*(gain-1)*w[:,None]; D*=np.minimum(1,.035*h/np.maximum(np.linalg.norm(D,axis=1),1e-9))[:,None]
    t=cKDTree(X)
    for P in L:
        for p in P:
            if p[0] in (1,2): continue
            dd,i=t.query(p[1][:,:3],4); q=1/(dd+1e-4)**2; q/=q.sum(1,keepdims=True); p[1][:,:3]+=(D[i]*q[...,None]).sum(1)
            if p[0]==0:                                                  # нормали заново: по граням, мягко
                V=p[1][:,:3]; Y,j=np.unique(np.round(V,5),axis=0,return_inverse=True); j=j.ravel(); F=V.reshape(-1,4,3); fn=np.cross(F[:,2]-F[:,0],F[:,3]-F[:,1]); N=np.zeros((len(Y),3)); [np.add.at(N,j.reshape(-1,4)[:,c],fn) for c in range(4)]; N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12; N=N[j]; s=np.sign((N*p[1][:,5:]).sum()); p[1][:,5:]=N*s
def kuwahara(a,r):
    """мазки: в каждой точке — средний цвет самой ровной из восьми долей круга"""
    a=a.astype(np.float32); g=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY); y,x=np.mgrid[-r:r+1,-r:r+1].astype(np.float32); an=np.arctan2(y,x); w0=np.exp(-(x*x+y*y)/(2*(r*.55)**2))*(x*x+y*y<=r*r); num=0; den=0
    for k in range(8):
        d=np.abs((an-k*np.pi/4+np.pi)%(2*np.pi)-np.pi); w=w0*np.exp(-(d/.42)**2); w[r,r]=w0[r,r]*.2; w/=w.sum(); m=cv2.filter2D(a,-1,w); q=cv2.filter2D(g,-1,w); s=np.sqrt(np.maximum(cv2.filter2D(g*g,-1,w)-q*q,0)); c=1/(1+(s*1.1)**6)+1e-9; num=num+m*c[...,None]; den=den+c
    return num/den[...,None]
def paint(a,eyes):
    a=cv2.resize(a,(1024,1024),interpolation=cv2.INTER_AREA); H=1024; k=np.zeros((H,H),np.float32); k[int(.855*H):,:int(.295*H)]=1                     # глаза — отдельными квадратами внизу слева
    b=cv2.medianBlur(a,5); b=kuwahara(kuwahara(b,9),5); L=cv2.cvtColor(np.clip(b/255,0,1).astype(np.float32),cv2.COLOR_BGR2LAB); l=L[...,0]
    big=cv2.GaussianBlur(l,(0,0),34); mid=cv2.GaussianBlur(l,(0,0),5); l=big+(mid-big)*1.22+(l-mid)*1.35                                               # крупные формы чётче
    st=7.; q=(np.floor(l/st)+ss(.28,.72,l/st-np.floor(l/st)))*st; l=l*.45+q*.55; l=l*.97+5.                                                             # несколько ровных тонов
    m=l>18
    for c in (1,2): t=np.median(L[...,c][m]); L[...,c]=t+(cv2.GaussianBlur(L[...,c],(0,0),2)-t)*.72
    L[...,1]*=.86; L[...,0]=np.clip(l,0,96); b=cv2.cvtColor(L,cv2.COLOR_LAB2BGR)*255
    n=np.random.RandomState(3).rand(256,256).astype(np.float32); n=cv2.GaussianBlur(cv2.resize(n,(H,H),interpolation=cv2.INTER_CUBIC),(9,3),0); b*=(1+(n-n.mean())*.10)[...,None]                                                             # след кисти
    e=kuwahara(a,2); e=e+(e-cv2.GaussianBlur(e,(0,0),3))*.3; return np.clip(b*(1-k[...,None])+e*k[...,None],0,255).astype(np.uint8)
if __name__=='__main__':
    ids=[int(x) for x in sys.argv[1:]] or range(15)
    for i in ids:
        m,e,L=read(SRC+f'heads/{i}.bin'); sculpt(e,L,1.30); L=[[p for p in P if p[0]!=3] for P in L]; write(OB+f'{i}.bin',m,e,L); im=paint(cv2.imread(SRC+f'textures/{i}.jpg'),e); cv2.imwrite(OT+f'{i}.jpg',im,[1,90])
        h=cv2.imread(SRC+f'textures/{i}_h.png',-1); q=kuwahara(h[...,:3],3); h[...,:3]=np.clip(q*1.06,0,255); cv2.imwrite(OT+f'{i}_h.png',h); print(i,[(p[0],len(p[1])//4) for p in L[0]],flush=True)
