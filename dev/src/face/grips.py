"""Хваты: кисть человека на каждой пушке пака — ладонь прижата к рукояти и цевью, пальцы сгибаются до касания, и так же по кадрам всех анимаций.
python3 grips.py <распакованный Zone-Guns> [ид …] → arms/pkg/assets/stalarms/grips.bin; превью /tmp/grip_<ид>.jpg
Оси C: x вправо, y вверх, −z вперёд, метры (29,3 точки модели = 1 м)."""
import sys; import contextlib, io
with contextlib.redirect_stdout(io.StringIO()): from arm import *
import handpose as hp, glob; from scipy.ndimage import distance_transform_edt as edt, map_coordinates as mc3; from scipy.optimize import minimize; from scipy.spatial.transform import Rotation as Rt
K=29.3; Dm=np.eye(4); Dm[:3,:3]=np.diag([-1,-1,1.]); Dm[1,3]=24; RZ=np.eye(4); RZ[:3,:3]=np.diag([-1,-1,1.])
FAST='-f' in sys.argv
class Gun:
    def __init__(s,pack,g):
        A=f'{pack}/assets/zone/'; geo=json.load(open(A+f'geo_models/gun/{g}_geo.json'))['minecraft:geometry'][0]; s.id=g; s.b={b['name']:{'pivot':b['pivot'],'parent':b.get('parent')} for b in geo['bones']}; s.fk=hp.FK(s.b); s.an=json.load(open(A+f'animations/{g}.animation.json'))['animations']; s.idle=s.an['static_idle']['bones']; s.tex=lambda:cv2.imread(A+f'textures/gun/uv/{g}.png',-1)
        s.parts={}; s.W0={}
        for b in geo['bones']:
            pm=b.get('poly_mesh'); n=b['name']
            if not pm or n.endswith('_illuminated'): continue
            P=np.array(pm['positions'],float); U=np.array(pm['uvs'],float); q=[x if len(x)==4 else x+[x[-1]] for x in pm['polys']]; q=np.array(q); gk={'bolt':'bolt','mag_standard':'mag','bullet':'mag','shell_port':'bolt','cover':'cover'}.get(n,'body')
            U=U if pm.get('normalized_uvs',True) else U/[geo['description']['texture_width'],geo['description']['texture_height']]; T=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); s.parts.setdefault(gk,[]).append((n,P[T[:,:,0]]*[-1,1,1]/K,U[T[:,:,2]]*[1,-1]+[0,1]))
        s.bone={k:v[0][0] for k,v in s.parts.items()}; s.sdf={k:SDF(np.concatenate([t for _,t,_ in v])) for k,v in s.parts.items()}
    def M(s,bone,pose): return Dm@s.fk.world(bone,pose)                      # C (точки) ← кость
    def anchor(s,side,pose):
        """конец руки TACZ: место и оси (без растяжения)"""
        M=Dm@s.fk.world(side+'hand_pos',pose)@RZ; sx=-6 if side=='right' else 6; o=(M@np.array([sx,12,0,1.]))[:3]/K; R_=nrm(M[:3,:3].T).T; A_=np.eye(4); A_[:3,:3]=R_; A_[:3,3]=o; return A_
    def rel(s,k,pose):
        """смещение детали от покоя"""
        M=s.M(s.bone[k],pose)@np.linalg.inv(s.M(s.bone[k],{})); M=M.copy(); M[:3,3]/=K; return M
class SDF:
    H=.0016
    def __init__(s,T):
        h=s.H; lo=T.reshape(-1,3).min(0)-.03; hi=T.reshape(-1,3).max(0)+.03; lo[2]=max(lo[2],-.62); hi[2]=min(hi[2],.40); n=np.ceil((hi-lo)/h).astype(int)+1; s.lo=lo; e=np.stack([np.linalg.norm(T[:,a]-T[:,b],axis=1) for a,b in ((0,1),(1,2),(2,0))]).max(0); k=np.clip(np.ceil(e/h*1.1),1,400).astype(int); g=np.zeros(n,bool)
        for m in np.unique(k):
            t=T[k==m]; a,b=np.meshgrid(np.arange(m+1),np.arange(m+1),indexing='ij'); ok=a+b<=m; w=np.stack([a[ok],b[ok],m-a[ok]-b[ok]],1)/m
            for c in range(0,len(t),max(1,int(4e6/len(w)))): p=np.einsum('ij,njk->nik',w,t[c:c+max(1,int(4e6/len(w)))]).reshape(-1,3); i=np.round((p-lo)/h).astype(int); i=i[((i>=0)&(i<n)).all(1)]; g[i[:,0],i[:,1],i[:,2]]=True
        f=np.maximum.accumulate(g,0)&np.maximum.accumulate(g[::-1],0)[::-1]; s.solid=f; s.d=((edt(~f)-edt(f))*h).astype(np.float32)
    def __call__(s,P):
        q=((P-s.lo)/s.H).T; return mc3(s.d,q,order=1,mode='nearest')
# ------------------------------------------------------------------ кисть
HS=W0[:,HAND&RS].sum(1); hv=np.where(WM[:,3:].sum(1)>.6)[0]; hv=hv[(VR[hv]@H0*0+HS[hv])>.5]; HP=VR[hv]; HW=WM[hv]; HN=(normals(V0,BF)*[-1,1,-1])[hv]; FI=np.where(HW[:,4:].max(1)>.5,HW[:,4:].argmax(1)//3,-1); SEG=np.where(FI>=0,HW[:,4:].argmax(1)%3,-1); PALM=(FI<0)&(HN@PN0>.35); PF=(FI>=0)&(HN@PN0>-.2)
def fing(i,m,p,sp=None):
    """палец i: m — сгиб в костяшке, p — сгиб фаланг, 0…1"""
    if i==0: return [-.15+.75*m,(.25-.55*m) if sp is None else sp,-.15+.75*p,-.2+1.1*p]
    return [-.25+1.55*m,(.05,.0,-.03,-.07)[i-1]*(1-m) if sp is None else sp,-.30+1.85*p,-.15+1.05*p]
def fpose(q): return np.array(sum([fing(i,q[i*2],q[i*2+1]) for i in range(5)],[]))
def skin_(q,H): return posed(fpose(q),HP,HW,H)
def mir(M): S=np.diag([-1.,1,1,1]); return S@M@S
class Field:
    """все детали пушки в кадре; mirror — для левой руки мир отражён"""
    def __init__(s,G,pose,mirror,extra=None): s.G=G; s.mi=mirror; s.inv={k:np.linalg.inv(G.rel(k,pose)) for k in G.sdf}; s.ex=extra
    def __call__(s,P):
        P=P*[-1,1,1] if s.mi else P; h=np.c_[P,np.ones(len(P))]; d=np.min([f((h@s.inv[k].T)[:,:3]) for k,f in s.G.sdf.items()],0); return d if s.ex is None else np.minimum(d,s.ex(P))
def close(F,H,q,which=range(5),tol=.0022,free=.30,steps=10):
    """пальцы сгибаются, пока не упрутся: сперва весь палец, потом фаланги"""
    q=np.array(q,float)
    for i in which:
        v=np.where(FI==i)[0]; pal=v[PF[v]]
        def pen(m,p): a=np.zeros(20); a[i*4:i*4+4]=fing(i,m,p); d=F(posed(a,HP[v],HW[v],H)); return -d.min(),d
        best=None; hit=False
        for m in np.linspace(0,1,steps+1):
            z,_=pen(m,.12+.35*m)
            if z>tol: hit=True; break
            best=m
        if best is None: best=0.
        m=best; p=.12+.35*m; ok=pen(m,p)[0]<=tol; P=np.linspace(p,1,steps+1); hp_=False
        for x in P:
            if pen(m,x)[0]>tol: hp_=True; break
            p=x
        if not hit and not hp_: m,p=free,free                                       # держать нечего — расслаблен
        q[i*2],q[i*2+1]=m,p
    return q
def solve(F,H0_,q0,reg=1.,iters=2,axis=None,web=None):
    """подогнать кисть: не входить в пушку, прижать ладонь"""
    H=H0_.copy(); q=np.array(q0,float)
    for it in range(iters):
        base=H.copy(); c0=(base@np.r_[JO[3]+H0*.07+PN0*.02,1])[:3]
        def at(x): R_=np.eye(4); R_[:3,:3]=Rt.from_rotvec(x[3:6]).as_matrix(); R_[:3,3]=c0+x[:3]*.01-R_[:3,:3]@c0; return R_@base
        idx=np.where((FI<0)|(SEG==0))[0][::2]; pal=PALM[idx]
        def f(x):
            M=at(x); P=posed(fpose(q),HP[idx],HW[idx],M); d=F(P); pen=np.minimum(d+.0012,0)*1000; t=np.clip(d[pal],-.002,.03)*1000; return (pen**2).mean()*6+(np.sort(t)[:len(t)*2//3]**2).mean()*.05+reg*(.10*(x[:3]**2).sum()+5*(x[3:6]**2).sum())
        r=minimize(f,np.zeros(6),method='Powell',options=dict(maxiter=6 if FAST else 14,xtol=1e-3,ftol=1e-4)); H=at(r.x); q=close(F,H,q)
    return H,q,r.fun
def frame(h,pn,at,pt=None):
    """кисть: пальцы вдоль h, ладонь к pn, точка хвата (в кисти) в at"""
    h=nrm(np.asarray(h,float)); pn=np.asarray(pn,float); pn=nrm(pn-h*(pn@h)); B=np.stack([h,pn,np.cross(h,pn)],1)@np.stack([H0,PN0,np.cross(H0,PN0)],1).T; pt=JO[3]+H0*.074+PN0*.030 if pt is None else pt; M=np.eye(4); M[:3,:3]=B; M[:3,3]=np.asarray(at)-B@pt; return M
def contacts(F,H,q): d=F(skin_(q,H)); return sum((d[(FI==i)&(SEG==k)]<.0025).any() for i in range(1,5) for k in range(3)),(np.minimum(d,0)**2).mean()**.5*1000
def grips(G,verbose=True):
    A_r,A_l=G.anchor('right',G.idle),G.anchor('left',G.idle); out={}
    # --- правая: рукоять
    E_=A_r[:3,3]; S=G.sdf['body']; h=S.H; ty=E_[1]+1.9/K; ys=np.arange(ty-.085,ty-.012,h); cz=[];cy=[];wd=[]
    for y in ys:
        iy=int(round((y-S.lo[1])/h)); 
        if not 0<=iy<S.solid.shape[1]: continue
        col=S.solid[:,iy,:].any(0); z0=int(round((E_[2]-S.lo[2])/h)); rr=np.arange(max(0,z0-22),min(len(col),z0+40)); on=rr[col[rr]]
        if len(on)<5: continue
        k=np.split(on,np.where(np.diff(on)>2)[0]+1); k=min(k,key=lambda a:abs(a.mean()-z0)); 
        if len(k)*h>.085: continue
        cz.append(S.lo[2]+k.mean()*h); cy.append(y); wd.append(len(k)*h)
    if len(cz)>8: p=np.polyfit(cy,cz,1); lean=np.arctan(-p[0]); zc=np.polyval(p,ty-.045); width=np.median(wd)
    else: lean,zc,width=.25,E_[2],.045
    lean=np.clip(lean,-.1,.55); F=Field(G,G.idle,False); best=None
    for be in ((.35,) if FAST else (.15,.45,.75)):
        for dl in (0.,) if FAST else (0.,.2):
            l=lean+dl; up=np.array([0,np.cos(l),-np.sin(l)]); fw=np.array([0,-np.sin(l),-np.cos(l)]); r_=np.array([1.,0,0]); pn=-r_*np.cos(be)+fw*np.sin(be); hh=fw*np.cos(be)+r_*np.sin(be); H=frame(hh,pn,[0,ty-.045,zc]); H,q,c=solve(F,H,[.35,.35,.45,.45,.45,.5,.45,.5,.45,.5]); n,pe=contacts(F,H,q); web=(H@np.r_[(JO[4]+JO[7])/2,1])[1]-(ty-.012); sc=n-1.5*pe-c*.25-abs(web)*90; 
            if best is None or sc>best[0]: best=(sc,H,q,n,pe,c)
    sc,H,q,n,pe,c=best; q=np.array(q)
    # указательный — на спусковой крючок: вытянут вдоль скобы, кончик согнут до касания
    q[2:4]=close(F,H,q,which=[1],tol=.0015)[2:4]; q[2]=min(q[2],.42); q[3]=min(q[3],.45)
    out['right']=(np.linalg.inv(A_r)@H,q,n,pe)
    # --- левая: цевьё (мир отражён)
    E_=A_l[:3,3]*[-1,1,1]; pistol=G.id in PIST; ex=None
    if pistol:
        X=skin_(q,H); X=X[(FI>=0)|True]; tr=cKDTree(X); ex=lambda P:tr.query(P)[0]-.0045
    F=Field(G,G.idle,True,ex); S=G.sdf['body']; best=None; iz=int(round((E_[2]-S.lo[2])/h)); iz=np.clip(iz,3,S.solid.shape[2]-4); col=S.solid[:,:,iz-3:iz+4].any((0,2)); ys=S.lo[1]+np.where(col)[0]*h; ys=ys[np.abs(ys-E_[1])<.09]; bot=ys.min() if len(ys) else E_[1]+.02
    if not pistol: xs=S.lo[0]+np.where(S.solid[:,int(np.clip(round((bot+.018-S.lo[1])/h),0,S.solid.shape[1]-1)),iz-3:iz+4].any(1))[0]*h; hw=max(xs.max(),-xs.min()) if len(xs) else .02
    for ga in ((.5,) if FAST or pistol else (.25,.6)):
        for ro in ((.35,) if FAST else (.1,.45,.8)):
            if pistol: be=ro; l=lean; up=np.array([0,np.cos(l),-np.sin(l)]); fw=np.array([0,-np.sin(l)-.35,-np.cos(l)]); r_=np.array([1.,0,0]); H=frame(fw*np.cos(be)+r_*np.sin(be),-r_*np.cos(be)+fw*np.sin(be),[.012,ty-.062,zc-.004])
            else: hh=np.array([-np.cos(ga)*np.cos(ro),np.cos(ga)*np.sin(ro)*.6,-np.sin(ga)]); pn=np.array([-np.sin(ro),np.cos(ro),0]); H=frame(hh,pn,[hw*.35,bot+.004,E_[2]],JO[3]+H0*.074+PN0*.016)
            H,q,c=solve(F,H,[.2,.2]+[.3,.35]*4); n,pe=contacts(F,H,q); sc=n-1.5*pe-c*.25
            if best is None or sc>best[0]: best=(sc,H,q,n,pe,c)
    sc,H,q,n,pe,c=best; out['left']=(np.linalg.inv(mir(A_l))@H,q,n,pe); G.lean=lean
    if verbose: print(G.id,'наклон',round(float(np.degrees(lean)),1),'| правая касаний',out['right'][2],'вход мм',round(out['right'][3],2),'| левая',out['left'][2],round(out['left'][3],2),flush=True)
    return out
PIST={'beretta','deagle','pm','tt33','usp','nagant'}
def place(G,out,pose,side):
    A_=G.anchor(side,pose); A_=A_ if side=='right' else mir(A_); return A_@out[side][0]
def shot(G,out,pose,qs,w=560,h=420,cams=None):
    """пушка с кистями в позе: сбоку справа, слева, снизу, из глаз"""
    tx=G.tex(); tx=tx if tx.shape[2]==4 else np.dstack([tx,np.full(tx.shape[:2],255,np.uint8)]); sk=cv2.resize(cv2.imread(OA+'skin.jpg'),(1024,1024),interpolation=cv2.INTER_AREA); sk=np.dstack([sk,np.full((1024,1024),255,np.uint8)]); tw=max(1024,tx.shape[1]); th=tx.shape[0]; at=np.zeros((th+1024,tw,4),np.uint8); at[:th,:tx.shape[1]]=tx; at[th:,:1024]=sk; X=[]
    for k,v in G.parts.items():
        M=G.rel(k,pose)
        for _,T,U in v: p=(np.c_[T.reshape(-1,3),np.ones(T.size//3)]@M.T)[:,:3]; X.append(np.hstack([p*100,U.reshape(-1,2)*[tx.shape[1]/tw,th/(th+1024)],np.tile([0,1.,0],(len(p),1))]))
    t=tri(F1_); hk=W1[:,3:].sum(1)>.02
    for sd in ('right','left'):
        P=posed(fpose(qs[sd]),P1,W1,place(G,out,pose,sd)); P=P if sd=='right' else P*[-1,1,1]; N=vnorm(P,F1_)*(1 if sd=='right' else -1); q=np.hstack([P[t[:,:,0].ravel()]*100,U1[t[:,:,1].ravel()]*[1024/tw,1024/(th+1024)]+[0,th/(th+1024)],N[t[:,:,0].ravel()]]); q=q[np.repeat(hk[t[:,:,0]].all(1),3)]; X.append(q)
    X=np.vstack(X).astype(np.float32); iv=np.array(G.b['idle_view']['pivot'])*[-1,1,1]/K*100; o=[]; a,b_=place(G,out,pose,'right')[:3,3]*100,place(G,out,pose,'left')[:3,3]*[-1,1,1]*100; m=G.anchor('right',G.idle)[:3,3]*50+G.anchor('left',G.idle)[:3,3]*50
    for e,c,f in cams or ((m+[150,20,0],m,22),(m+[-150,20,0],m,22),(m+[-60,-130,0],m,22),(iv,iv+[0,-12,-100],62)): o.append(pv.render(X,at,np.asarray(e,float),np.asarray(c,float),f,w,h))
    return np.hstack(o)
if __name__=='__main__':
    a=[x for x in sys.argv[1:] if x!='-f']; pack=a[0]; ids=a[1:] or [os.path.basename(p)[:-9] for p in sorted(glob.glob(pack+'/assets/zone/geo_models/gun/*_geo.json'))]
    for g in ids: G=Gun(pack,g); o=grips(G); cv2.imwrite(f'/tmp/grip_{g}.jpg',shot(G,o,G.idle,{s:o[s][1] for s in o}))
