import numpy as np, cv2
from scipy.spatial import cKDTree
N=512
def rng(s): return np.random.default_rng(s)
def norm(a): return np.clip((a+3.0)/6.0,0,1)
def std(a): a=a-a.mean(); return a/(a.std()+1e-9)
VAR=0
def edgew():
    """1 у краёв, 0 внутри: варианты полотна совпадают по кромке и стыкуются друг с другом"""
    q=np.minimum(np.arange(N),N-1-np.arange(N)).astype(np.float32); d=np.minimum(q[:,None],q[None]); return 1-sm(26,96,d)
def fft(seed,beta=2.0,lo=1,hi=256,ax=1.0,ay=1.0,n=N,w=None):
    a=fft0(seed,beta,lo,hi,ax,ay,n,w)
    if VAR==0 or n!=N or (w and w!=N): return a
    e=edgew(); return a*e+np.sqrt(np.clip(1-e*e,0,1))*fft0(seed+7919*VAR,beta,lo,hi,ax,ay,n,w)
def fft0(seed,beta=2.0,lo=1,hi=256,ax=1.0,ay=1.0,n=N,w=None):
    """бесшовный шум: спектр 1/f^beta, полоса lo..hi циклов на картинку; ax/ay — растяжение"""
    w=w or n; f=np.fft.rfft2(rng(seed).standard_normal((n,w)))
    fy=np.fft.fftfreq(n)[:,None]*n*ay; fx=np.fft.rfftfreq(w)[None]*w*ax
    r=np.sqrt(fx*fx+fy*fy); m=np.where((r>=lo)&(r<=hi),1/np.maximum(r,1e-6)**(beta/2),0)
    return std(np.fft.irfft2(f*m,s=(n,w))).astype(np.float32)
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def blur(a,s):
    k=int(s*3)+1; p=np.pad(a,((k,k),(k,k))+((0,0),)*(a.ndim-2),mode='wrap').astype(np.float32)
    return cv2.GaussianBlur(p,(0,0),s)[k:-k,k:-k]
def shade(h,k=1.0,lx=-.6,ly=-.8):
    """подсветка рельефа (свет сверху-слева), h в пикселях высоты"""
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*.5; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*.5
    return 1+k*(-(dx*-lx+dy*-ly))/np.sqrt(1+dx*dx+dy*dy)
def cav(h,s,k): return np.clip(1+k*(h-blur(h,s)),.35,1.25)
def worley(n,seed,jit=1.0,size=N,k=2,warp=0):
    """n×n клеток; вернуть d1,d2,id"""
    r=rng(seed); g=(np.stack(np.meshgrid(np.arange(n),np.arange(n)),-1).reshape(-1,2)+.5+jit*(r.random((n*n,2))-.5))*size/n
    P=np.concatenate([g+np.array([i,j])*size for i in(-1,0,1) for j in(-1,0,1)]); ID=np.tile(np.arange(n*n),9)
    y,x=np.mgrid[0:size,0:size].astype(np.float32)
    if warp: x=x+warp*fft(seed+91,2.2,2,40,n=size); y=y+warp*fft(seed+92,2.2,2,40,n=size)
    d,i=cKDTree(P).query(np.stack([x,y],-1).reshape(-1,2),k=k)
    return d[:,0].reshape(size,size),d[:,1].reshape(size,size),ID[i[:,0]].reshape(size,size)
def cracks(n,seed,w=1.1,warp=9,keep=.35):
    d1,d2,_=worley(n,seed,1.0,warp=warp); e=d2-d1
    m=sm(keep-.5,keep+.5,fft(seed+5,2.5,1,8)*-1+.2) if keep is not None else 1
    return np.clip(1-e/(w*np.clip(1+.5*fft(seed+6,1.5,3,40),.25,2.2)),0,1)*m
def col(*c): return np.array(c,np.float32)/255
def mix(a,b,t): return a+(b-a)*(t[...,None] if np.ndim(t)==2 and np.ndim(a)==3 or np.ndim(t)==2 else t)
def fill(c): return np.ones((N,N,3),np.float32)*c
def streak(seed,dens=.5,ln=70):
    a=streak0(seed,dens,ln)
    if VAR==0: return a
    e=edgew(); return np.maximum(a*e,streak0(seed+7919*VAR,dens,ln)*(1-e))
def streak0(seed,dens=.5,ln=70):
    """подтёки вниз от случайных точек"""
    r=rng(seed); s=np.zeros((N,N),np.float32)
    for _ in range(int(60*dens)):
        x,y=r.integers(0,N,2); L=int(r.uniform(.4,1.6)*ln); w=r.uniform(1.2,7); a=r.uniform(.25,1); xx=x+np.cumsum(r.normal(0,.13,L))
        for i in range(L):
            t=i/L; ww=w*(1-.35*t); c=int(xx[i]); X=np.arange(c-int(ww*2)-1,c+int(ww*2)+2)
            s[(y+i)%N,X%N]=np.maximum(s[(y+i)%N,X%N],a*(1-t)**.8*min(1,i/3)*np.exp(-((X-xx[i])/ww)**2))
    return s
def grime(seed): return norm(fft(seed,2.6,1,60))
def grain(seed,a=.03): return (1+a*fft(seed,.6,20,256)+a*.6*fft(seed+1,0,60,256))[...,None]
def weather(c,seed,dirt=.35,st=.4,moss=.0,crk=.0,tint=(70,62,48)):
    """общий слой износа: грязь пятнами, подтёки, мох, трещины — один и тот же почерк для всех материалов"""
    g=sm(.45,.95,grime(seed)); c=mix(c,c*col(150,140,120)*1.05,g*dirt)
    s=streak(seed+1,st); c=mix(c,c*.45+col(*tint)*.12,s*.75*min(1,st*2))
    if moss: 
        m=sm(.62,.8,grime(seed+2)+.08*fft(seed+3,1,20,200)); t=fill(col(72,80,44))*(1+.22*fft(seed+4,.8,20,256))[...,None]; c=mix(c,t,m*moss)
    if crk: 
        k=cracks(5,seed+7); c=c*(1-.7*crk*np.clip(k*1.4,0,1))[...,None]; c=c*(1+.12*crk*np.roll(np.clip(k*1.4,0,1),(1,1),(0,1)))[...,None]
    return c
def zone(c,k=.80):
    """общая цветокоррекция Зоны: меньше насыщенность, чуть зелёно-серый тон, мягкие света"""
    L=(c*np.array([.3,.59,.11],np.float32)).sum(-1,keepdims=True); c=L+(c-L)*k; c=c*np.array([1.0,1.0,.965],np.float32); return np.where(c>.72,.72+(c-.72)*.6,c)
def save(c,p,a=None,k=.80):
    c=zone(c,k)
    x=np.clip(c*255+rng(1).uniform(-.5,.5,c.shape),0,255).astype(np.uint8)
    if a is not None: x=np.dstack([x,np.clip(a*255,0,255).astype(np.uint8)]); x=cv2.cvtColor(x,cv2.COLOR_RGBA2BGRA)
    else:
        x=x[...,::-1]
        if '/span/' in p: open(p,'wb').write(cv2.imencode('.jpg',x,[cv2.IMWRITE_JPEG_QUALITY,90])[1].tobytes()); return      # JPEG под именем .png: игра читает, а весит втрое меньше
    cv2.imwrite(p,x,[cv2.IMWRITE_PNG_COMPRESSION,6])
