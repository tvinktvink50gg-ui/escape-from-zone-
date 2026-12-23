"""значки костюмов: как они выглядят на человеке (одежда + броник + встроенный шлем + навесное) → icons/<мод>/<ид>.png"""
from vests import *; from vests import whole as _w; sys.path.insert(0,R0+'armor/gear'); HD=.68
def vb(p,f=0):
    b=open(p,'rb').read(); o=8; L_=[]; n=struct.unpack('>i',b[o:o+4])[0]; o+=4
    for _ in range(n): k,c=struct.unpack('>ii',b[o:o+8]); o+=8; L_.append((k,np.frombuffer(b,'>f4',c*8,o).reshape(-1,8).astype(np.float32).copy())); o+=c*32
    return L_
R_={0:(0,0,0),1:(0,0,0),2:(-4.2,1.7,0),3:(4.2,1.7,0),4:(-1.95,11.2,0),5:(1.95,11.2,0)}
CAMO={'duty','black','snow','digital','guard','tan','green','birch'}
def body_(w): g='chem' if w.startswith('chem') else 'camo' if w in CAMO else w; b=open(R0+f'face/pkg/assets/stalface/body/{g}.bin','rb').read(); m,n,c,s=struct.unpack('>iiii',b[:16]); A=np.frombuffer(b,'>f4',(c+(s if w.startswith('chem') or w in('duty','black','snow') else 0))*14,16).reshape(-1,4,14).astype(np.float32); return A[:,[0,1,2,0,2,3]].reshape(-1,14)[:,:8].copy(),cv2.imread(R0+f'face/pkg/assets/stalface/textures/body/{w}.jpg')
SHAPE={**{a:b for a,b,*_ in GR.L_},**{f'exo_{c}':'exoframe' for c in 'gbsr'},'tanks':'tanks','tanks_g':'tanks',**{f'pack_{c}':'pack' for c in('olive','brown','black','digital')},'chemtop':'chemtop'}; VG={a:g for a,g,*_ in VV}; TX=O_=R0+'armor/pkg/assets/stalarmor/'
def suit(o):
    P=[body_(o['wear'])]
    def gear_(id,tint=None):
        im=cv2.imread(TX+f'textures/gear/{id}.jpg'); 
        if tint: im=np.clip(im.astype(np.float32)*np.minimum(HX(tint)*1.25,255)/255,0,255).astype(np.uint8)
        for k,x in vb(TX+f'gear/{SHAPE[id]}.bin'): x[:,:3]=x[:,:3]*(HD if k==0 else 1)+np.array(R_[k])/16+(np.array([0,.006,0]) if k==0 else 0); P.append((x,im))
    if 'tint' in o: gear_('chemtop',o['tint'])
    if 'vest' in o: im=cv2.imread(TX+f"textures/vest/{o['vest']}.jpg"); P+=[(np.hstack([x[:,:3]+np.array(R_[k])/16,x[:,3:]]).astype(np.float32),im) for k,x in vb(TX+f"vest/{VG[o['vest']]}.bin")]
    if 'back' in o: gear_(o['back'])
    if 'own' in o: gear_(o['own'])
    ims=[]; X=[]                                                       # общий атлас рядом
    for x,im in P:
        k=[i for i,q in enumerate(ims) if q is im]; i=k[0] if k else len(ims); 
        if not k: ims.append(im)
        x=x.copy(); x[:,3]+=i; X.append(x)
    n=len(ims); at=np.hstack([cv2.resize(q,(768,1024),interpolation=cv2.INTER_AREA) for q in ims]); X=np.vstack(X); X[:,3]/=n; return X.astype(np.float32),at
if __name__=='__main__':
    lk=json.load(open(R0+'armor/pkg/stalarmor_looks.json')); D='/home/claude/w/gear/icons/'; os.makedirs(D,exist_ok=True); r=[]
    for id,o in lk.items():
        if ':' in id or (sys.argv[1:] and id not in sys.argv[1:]): continue
        X,at=suit(o); x=GR.icon(X,at,S=160,e=(.55,.12,1.),fill=.97); cv2.imwrite(D+id+'.png',x); a=x[...,3:]/255.; r.append((x[...,:3]*a+22*(1-a)).astype(np.uint8))
    while len(r)%17: r.append(r[0]*0+22)
    cv2.imwrite('/tmp/suits.jpg',np.vstack([np.hstack(r[i:i+17]) for i in range(0,len(r),17)])); print(len(lk))
