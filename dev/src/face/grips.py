"""Хваты: кисть человека на каждой пушке пака — ладонь прижата к рукояти и цевью, пальцы сгибаются до касания, и так же по кадрам всех анимаций.
python3 grips.py <распакованный Zone-Guns> [ид …] → arms/pkg/assets/stalarms/grips.bin; превью /tmp/grip_<ид>.jpg
Оси C: x вправо, y вверх, −z вперёд, метры (48,9 точки модели = 1 м)."""
import sys; import contextlib, io
with contextlib.redirect_stdout(io.StringIO()): from arm import *
import handpose as hp, glob; from scipy.ndimage import distance_transform_edt as edt, map_coordinates as mc3; from scipy.optimize import minimize; from scipy.spatial.transform import Rotation as Rt
CL=ctypes.CDLL('/tmp/sdf.so'); CL.samp.argtypes=[fp,I,I,I,fp,c_,fp,fp,I,fp]
K=48.9; Dm=np.eye(4); Dm[:3,:3]=np.diag([-1,-1,1.]); Dm[1,3]=24; RZ=np.eye(4); RZ[:3,:3]=np.diag([-1,-1,1.])
FAST='-f' in sys.argv
def first(v):
    if isinstance(v,(int,float)): return [v]*3
    x=v[min(v,key=float)] if all(k.replace('.','').replace('-','').isdigit() for k in v) else v; return x if isinstance(x,list) else x.get('post',x.get('vector')) if isinstance(x,dict) else [x]*3
class Gun:
    def __init__(s,pack,g):
        A=f'{pack}/assets/zone/'; geo=json.load(open(A+f'geo_models/gun/{g}_geo.json'))['minecraft:geometry'][0]; s.id=g; s.b={b['name']:{'pivot':b['pivot'],'parent':b.get('parent')} for b in geo['bones']}; s.fk=hp.FK(s.b); s.an=json.load(open(A+f'animations/{g}.animation.json'))['animations']; s.idle={b:{k:(v if isinstance(v,list) else first(v)) for k,v in t.items()} for b,t in s.an['static_idle']['bones'].items()}; s.tex=lambda:cv2.imread(A+f'textures/gun/uv/{g}.png',-1)
        s.parts={}; s.W0={}
        for b in geo['bones']:
            pm=b.get('poly_mesh'); n=b['name']
            if not pm or n.endswith('_illuminated') or n in ('mount','akm_rail'): continue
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
        return s.at(P,np.eye(4),np.full(len(P),9.,np.float32))
    def at(s,P,M,out): CL.samp(s.d,*s.d.shape,f32(s.lo),s.H,f32(M[:3].ravel()),f32(P),len(P),out); return out
# ------------------------------------------------------------------ кисть
HS=W0[:,HAND&RS].sum(1); hv=np.where(WM[:,3:].sum(1)>.6)[0]; hv=hv[(VR[hv]@H0*0+HS[hv])>.5]; HP=VR[hv]; HW=WM[hv]; HN=(normals(V0,BF)*[-1,1,-1])[hv]; FI=np.where(HW[:,4:].max(1)>.5,HW[:,4:].argmax(1)//3,-1); SEG=np.where(FI>=0,HW[:,4:].argmax(1)%3,-1); PALM=(FI<0)&(HN@PN0>.35); PF=(FI>=0)&(HN@PN0>-.2)
def _par():
    d=lambda i:(lambda v:np.arctan2(v@A0,v@H0))(F3(i)[1]-F3(i)[0]); z=d(2); o=[]
    for i in range(5): g=1 if (np.cross(PN0,H0)@A0)>0 else -1; o.append((z-d(i))*g)
    return o
SP=_par()
def fing(i,m,p,sp=None):
    """палец i: m — сгиб в костяшке, p — сгиб фаланг, 0…1"""
    if i==0: return [-.15+.75*m,(.25-.55*m) if sp is None else sp,-.15+.75*p,-.2+1.1*p]
    return [-.25+1.55*m,SP[i]*min(1,.45+m*1.3) if sp is None else sp,-.30+1.85*p,-.15+1.05*p]
def fpose(q): q=np.asarray(q,float); a=np.r_[q[10:14] if len(q)>10 else fing(0,q[0],q[1]),np.array(sum([fing(i,q[i*2],q[i*2+1]) for i in range(1,5)],[]))]; a[4:8]=q[14:18] if len(q)>14 else a[4:8]; return a
def skin_(q,H): return posed(fpose(q),HP,HW,H)
def mir(M): S=np.diag([-1.,1,1,1]); return S@M@S
class Field:
    """все детали пушки в кадре; mirror — для левой руки мир отражён"""
    def __init__(s,G,pose,mirror,extra=None): s.G=G; s.mi=mirror; s.inv={k:np.linalg.inv(m) for k in G.sdf for m in [G.rel(k,pose)] if abs(np.linalg.det(m[:3,:3]))>.2}; s.ex=extra
    def __call__(s,P):
        P=P*[-1,1,1] if s.mi else P; P=f32(P); d=np.full(len(P),9.,np.float32)
        for k,m in s.inv.items(): s.G.sdf[k].at(P,m,d)
        return d if s.ex is None else np.minimum(d,s.ex(P))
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
TV=np.where(FI==0)[0]; PAD=(SEG[TV]==2)&((HN[TV]@(PN0*.6-A0*.6))>.1)
def thumb(F,H,side,tgt=None,lim=((-.7,1.0),(-1.0,1.0),(-.35,1.0),(-.35,1.25))):
    """side(P) > 0 — допустимая сторона, tgt — желаемое место кончика"""
    def f(x):
        a=np.zeros(20); a[:4]=x; P=posed(a,HP[TV],HW[TV],H); d=F(P); pad=P[PAD].mean(0); return (np.minimum(d+.0005,0)**2).mean()*1e6*6+np.abs(d[PAD]).mean()*400+max(0,-side(pad))*600+(0 if tgt is None else np.linalg.norm(pad-tgt)*90)+.8*(np.asarray(x)**2).sum()+sum(50*(max(0,l-v)+max(0,v-u)) for v,(l,u) in zip(x,lim))
    best=None
    for s0 in ((0,0,0,0),(-.4,.6,.2,.2),(.4,-.6,.3,.3),(-.4,-.6,.2,.3),(.5,.5,.2,.2)):
        r=minimize(f,s0,method='Powell',options=dict(maxiter=5,xtol=1e-3,ftol=1e-4)); best=r if best is None or r.fun<best.fun else best
    r=minimize(f,best.x,method='Nelder-Mead',options=dict(maxiter=300,xatol=1e-3,fatol=1e-4)); return np.clip(r.x,*np.array(lim).T),r.fun
def guard(G,at):
    """просвет спусковой скобы на виде сбоку: середина (y,z) или None"""
    from scipy.ndimage import label
    S=G.sdf['body']; h=S.H; m=S.solid.any(0); l,n=label(~m); best=None
    for k in range(1,n+1):
        a=(l==k).sum()*h*h*1e4
        if not 2.2<a<34: continue
        y,z=np.where(l==k); c=np.array([S.lo[1]+y.mean()*h,S.lo[2]+z.mean()*h]); d=np.linalg.norm(c-at)
        if d<.075 and (best is None or d<best[0]): best=(d,c,S.lo[2]+z.max()*h)
    return None if best is None else np.array([best[1][0]+.002,best[1][1]*.6+best[2]*.4])
IV=np.where(FI==1)[0]; IPAD=(SEG[IV]==2)&((HN[IV]@PN0)>.2)
def trigger(F,H,q,tg):
    """указательный — подушечкой на спуске"""
    t3=np.array([.001,*tg]); lim=((-.35,1.3),(-.35,.35),(-.3,1.6),(-.15,.9))
    def f(x): a=np.zeros(20); a[4:8]=x; P=posed(a,HP[IV],HW[IV],H); d=F(P); pad=P[IPAD].mean(0); return ((pad-t3)**2).sum()*4e4+(np.minimum(d[SEG[IV]<2]+.001,0)**2).mean()*1e6*2+.15*(np.asarray(x)**2).sum()+sum(60*(max(0,l-v)+max(0,v-u)) for v,(l,u) in zip(x,lim))
    b=min((minimize(f,x0,method='Nelder-Mead',options=dict(maxiter=500,xatol=1e-3,fatol=1e-4)) for x0 in ((.1,0,.3,.2),(.5,0,.8,.4),(-.1,.1,.9,.4))),key=lambda r:r.fun); a=np.zeros(20); a[4:8]=b.x; P=posed(a,HP[IV],HW[IV],H); return np.clip(b.x,*np.array(lim).T),np.linalg.norm(P[IPAD].mean(0)-t3)*1000
def solve(F,H0_,q0,reg=1.,iters=2,axis=None,right=False):
    """подогнать кисть: не входить в пушку, прижать ладонь"""
    H=H0_.copy(); q=np.array(q0,float)
    for it in range(iters):
        base=H.copy(); c0=(base@np.r_[JO[3]+H0*.07+PN0*.02,1])[:3]
        def at(x): R_=np.eye(4); R_[:3,:3]=Rt.from_rotvec(x[3:6]).as_matrix(); R_[:3,3]=c0+x[:3]*.01-R_[:3,:3]@c0; return R_@base
        idx=np.where((FI<0)|((SEG==0)&(FI>0)))[0][::2]; pal=PALM[idx]
        def f(x):
            M=at(x); P=posed(fpose(q),HP[idx],HW[idx],M); d=F(P); pen=np.minimum(d+.0012,0)*1000; t=np.clip(d[pal],-.002,.03)*1000; return (pen**2).mean()*6+(np.sort(t)[:len(t)*2//3]**2).mean()*.05+(0 if axis is None else 1.2*(x[:3]@axis)**2)+(3e4*max(0,.007-P[pal][:,0].mean())**2 if right else 0)+reg*(.06*(x[:3]**2).sum()+5*(x[3:6]**2).sum())
        r=minimize(f,np.zeros(6),method='Powell',options=dict(maxiter=6 if FAST else 14,xtol=1e-3,ftol=1e-4)); H=at(r.x); q=close(F,H,q,which=range(1,5))
    return H,q,r.fun
def frame(h,pn,at,pt=None):
    """кисть: пальцы вдоль h, ладонь к pn, точка хвата (в кисти) в at"""
    h=nrm(np.asarray(h,float)); pn=np.asarray(pn,float); pn=nrm(pn-h*(pn@h)); B=np.stack([h,pn,np.cross(h,pn)],1)@np.stack([H0,PN0,np.cross(H0,PN0)],1).T; pt=JO[3]+H0*.082+PN0*.028 if pt is None else pt; M=np.eye(4); M[:3,:3]=B; M[:3,3]=np.asarray(at)-B@pt; return M
def contacts(F,H,q): d=F(skin_(q,H)); d[FI==0]=np.maximum(d[FI==0],0) if len(q)<=10 else d[FI==0]; return sum((d[(FI==i)&(SEG==k)]<.0025).any() for i in range(1,5) for k in range(3)),(np.minimum(d,0)**2).mean()**.5*1000
def gripaxis(G,E):
    """верх рукояти, направление вдоль неё вверх (y,z), глубина"""
    V=[t for v in G.parts.values() for n,t,_ in v if n=='grip']
    if G.id in GRIP: (y0,z0),(y1,z1),d=GRIP[G.id]; a=nrm(np.array([y1-y0,z1-z0])); return np.array([0,y1,z1]),a,d
    if V:
        V=V[0]; A_=np.linalg.norm(np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]),axis=1); c=V.mean(1)[:,1:]; k=np.abs(V.mean(1)[:,0])<.03; A_,c=A_[k],c[k]; m=np.average(c,0,A_); C_=np.cov((c-m).T,aweights=A_); w,v=np.linalg.eigh(C_); a=v[:,1]*np.sign(v[0,1]); p=(c-m)@a; L_=np.quantile(p,.97); t=m+a*L_; return np.array([0,*t]),a,np.ptp((c-m)@v[:,0])
    raise SystemExit(f'{G.id}: нет рукояти, задать в GRIP')
# где по длине левая рука (z), если анимация держит её не там
# рукоять внутри кольца: пальцы согнуты сразу, снаружи им не зайти
BENT={'evo3','m249','scarh','as_val','mg42','sgauss','gauss'}                # просвет скобы не находится — палец просто согнут
LOOP=dict(aug=(.72,.62),vector=(.75,.62),p90=(.72,.62))
DZ=dict(groza=.085,mp7=.05,evo3=.045,vector=.03,l85a1=.02)
LZ=dict(mossberg=-.23,r870=-.236,spas=-.36)
# рукоять, если она не отдельной деталью: (y,z) низа, (y,z) верха, глубина
GRIP=dict(aug=((0.055,0.098),(0.124,0.069),.05),l96a1=((0.055,0.082),(0.124,0.072),.05),mossberg=((0.120,0.118),(0.153,0.069),.05),nagant=((0.059,0.108),(0.130,0.082),.04),p90=((0.096,0.081),(0.150,0.071),.045),ppsh=((0.114,0.118),(0.147,0.060),.05),r870=((0.124,0.124),(0.150,0.082),.05),sv98=((0.055,0.101),(0.124,0.098),.045),svd=((0.068,0.135),(0.147,0.120),.045),spas=((-.045,.118),(.056,.085),.045),usp=((0.059,0.099),(0.140,0.089),.05),vector=((0.072,0.131),(0.140,0.098),.045),vss=((0.055,0.102),(0.130,0.102),.045))
def addtrigger(G,F,H,q,ty,zc,up):
    fw=np.array([0,-up[1],up[2]]) if 0 else np.array([0,up[2],-up[1]]); at=(np.array([0,ty,zc])-up*.012+fw*.045)[1:]; tg=None if G.id in BENT else guard(G,at)
    if tg is None: return np.r_[q[:14],fing(1,.40,.52)],None
    x,e=trigger(F,H,q,tg); print('  спуск',G.id,tg.round(3),'не достаёт мм',round(e,1)); return np.r_[q[:14],x if e<16 else fing(1,.40,.52)],e
def grips(G,verbose=True):
    A_r,A_l=G.anchor('right',G.idle),G.anchor('left',G.idle); out={}
    # --- правая: рукоять
    S=G.sdf['body']; h=S.H; top,ax_,depth=gripaxis(G,A_r[:3,3]); up=nrm(np.array([0,ax_[0],ax_[1]])); lean=np.arctan2(-up[2],up[1]); lean=min(lean,.52 if G.id in('mossberg','r870','ppsh') else .33); up=np.array([0,np.cos(lean),-np.sin(lean)]); ty,zc=top[1],top[2]
    if G.id in PIST: y0=G.b['muzzle_flash']['pivot'][1]/K; tg=guard(G,np.array([y0-.030,zc-.045])); y1=y0-.026 if tg is None else tg[0]+(.020 if G.id=='deagle' else .016); zc+=(y1-ty)*up[2]/up[1]; ty=y1
    F=Field(G,G.idle,False); best=None
    for be in ((.5,) if FAST else (.35,.7)):
        for dl in (0.,) if FAST else (0.,.013):
            l=lean; up=np.array([0,np.cos(l),-np.sin(l)]); fw=np.array([0,-np.sin(l),-np.cos(l)]); r_=np.array([1.,0,0]); pn=-r_*np.cos(be)+fw*np.sin(be); hh=fw*np.cos(be)+r_*np.sin(be); H=frame(hh,pn,np.array([0,ty,zc])-up*.050+fw*dl); H,q,c=solve(F,H,[.35,.35,.45,.45,.45,.5,.45,.5,.45,.5],axis=up,right=True); n,pe=contacts(F,H,q); web=((H@np.r_[(JO[4]+JO[7])/2,1])[:3]-np.array([0,ty,zc]))@up+.022; fl=sum(q[4:10]); sc=n+2.6*fl-1.2*pe-c*.25-abs(web)*90; 
            if best is None or sc>best[0]: best=(sc,H,q,n,pe,c); bb=(be,dl,round(fl,2))
    sc,H,q,n,pe,c=best; q=np.array(q)
    # указательный — на спусковой крючок: вытянут вдоль скобы, кончик согнут до касания
    q[2:4]=close(F,H,q,which=[1],tol=.0015)[2:4]; q[2]=min(q[2],.42); q[3]=min(q[3],.45)
    if G.id in LOOP: q[4:10]=list(LOOP[G.id])*3; q[2:4]=(.42,.55)
    t,tc=thumb(F,H,lambda P:min(-P[0]-.008,(np.array([0,ty,zc])-P)@up-.002),np.array([-.016,ty,zc])+up*-.016+np.array([0,-np.sin(lean),-np.cos(lean)])*.022); q=np.r_[q,t]; q,tr=addtrigger(G,F,H,q,ty,zc,up)
    out['right']=(np.linalg.inv(A_r)@H,q,n,pe)
    # --- левая: цевьё (мир отражён)
    E_=A_l[:3,3]*[-1,1,1]; z_=E_[2]; E_[2]=LZ.get(G.id,E_[2]+DZ.get(G.id,0)); pistol=G.id in PIST; ex=None
    if pistol:
        X=skin_(q,H); X=X[(FI>=0)|True]; tr=cKDTree(X); ex=lambda P:tr.query(P)[0]-.0045
    F=Field(G,G.idle,True,ex); S=G.sdf['body']; best=None; iz=int(round((E_[2]-S.lo[2])/h)); iz=np.clip(iz,3,S.solid.shape[2]-4); col=S.solid[:,:,iz-3:iz+4].any((0,2)); ys=S.lo[1]+np.where(col)[0]*h; ys=ys[np.abs(ys-E_[1])<.09]; bot=ys.min() if len(ys) else E_[1]+.02
    if not pistol: xs=S.lo[0]+np.where(S.solid[:,int(np.clip(round((bot+.018-S.lo[1])/h),0,S.solid.shape[1]-1)),iz-3:iz+4].any(1))[0]*h; hw=max(xs.max(),-xs.min()) if len(xs) else .02
    for ga in ((.5,) if FAST or pistol else (.25,.6)):
        for ro in ((.35,) if FAST else (.1,.45,.8)):
            if pistol: be=ro; l=lean; up=np.array([0,np.cos(l),-np.sin(l)]); fw=np.array([0,-np.sin(l)-.35,-np.cos(l)]); r_=np.array([1.,0,0]); H=frame(fw*np.cos(be)+r_*np.sin(be),-r_*np.cos(be)+fw*np.sin(be),np.array([.012,ty,zc-.004])-np.array([0,np.cos(lean),-np.sin(lean)])*.062)
            else: hh=np.array([-np.cos(ga)*np.cos(ro),np.cos(ga)*np.sin(ro)*.6,-np.sin(ga)]); pn=np.array([-np.sin(ro),np.cos(ro),0]); H=frame(hh,pn,[hw*.35,bot+.004,E_[2]],JO[3]+H0*.074+PN0*.016)
            H,q,c=solve(F,H,[.2,.2]+[.3,.35]*4); n,pe=contacts(F,H,q); sc=n-1.5*pe-c*.25
            if best is None or sc>best[0]: best=(sc,H,q,n,pe,c)
    sc,H,q,n,pe,c=best
    if pistol: t,_=thumb(F,H,lambda P:-P[0]-.004)
    else: t,_=thumb(F,H,lambda P:P[0]-hw*.6,np.array([hw+.006,bot+.020,H[2,3]*0+(H@np.r_[F3(1)[0],1])[2]-.015]))
    q=np.r_[q,t]; out['shift']=mir(A_l)[:3,:3].T@np.array([0,0,E_[2]-z_]); out['left']=(np.linalg.inv(mir(A_l))@H,q,n,pe); G.lean=lean
    if verbose: print(G.id,bb,'наклон',round(float(np.degrees(lean)),1),'| правая касаний',out['right'][2],'вход мм',round(out['right'][3],2),'| левая',out['left'][2],round(out['left'][3],2),flush=True)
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
    t=tri(F1_); hk=W1[:,3:].sum(1)>.35
    for sd in ('right','left'):
        P=posed(fpose(qs[sd]),P1,W1,place(G,out,pose,sd)); P=P if sd=='right' else P*[-1,1,1]; N=vnorm(P,F1_)*(1 if sd=='right' else -1); q=np.hstack([P[t[:,:,0].ravel()]*100,U1[t[:,:,1].ravel()]*[1024/tw,1024/(th+1024)]+[0,th/(th+1024)],N[t[:,:,0].ravel()]]); q=q[np.repeat(hk[t[:,:,0]].all(1),3)]; X.append(q)
    X=np.vstack(X).astype(np.float32); iv=np.array(G.b['idle_view']['pivot'])*[-1,1,1]/K*100; o=[]; a,b_=place(G,out,pose,'right')[:3,3]*100,place(G,out,pose,'left')[:3,3]*[-1,1,1]*100; m=G.anchor('right',G.idle)[:3,3]*50+G.anchor('left',G.idle)[:3,3]*50
    for e,c,f in cams or ((m+[150,20,0],m,22),(m+[-150,20,0],m,22),(m+[-60,-130,0],m,22),(iv,iv+[0,-12,-100],62)): o.append(pv.render(X,at,np.asarray(e,float),np.asarray(c,float),f,w,h))
    return np.hstack(o)
if __name__=='__main__':
    a=[x for x in sys.argv[1:] if x[0]!='-']; pack=a[0]; ids=a[1:] or [os.path.basename(p)[:-9] for p in sorted(glob.glob(pack+'/assets/zone/geo_models/gun/*_geo.json'))]
    import pickle; os.makedirs('/tmp/grips',exist_ok=True)
    for g in ids:
        G=Gun(pack,g); p=f'/tmp/grips/{g}.pkl'
        if '-t' in sys.argv and os.path.exists(p) and np.arctan2(-gripaxis(G,None)[1][1],gripaxis(G,None)[1][0])<.33 and g not in DZ and g not in LZ and g not in PIST and g not in LOOP and g!='spas':        # только спуск
            o=pickle.load(open(p,'rb')); top,ax_,_=gripaxis(G,None); up=nrm(np.array([0,*ax_])); ty,zc=top[1],top[2]
            H=G.anchor('right',G.idle)@o['right'][0]; q,_=addtrigger(G,Field(G,G.idle,False),H,o['right'][1],ty,zc,up); o['right']=(o['right'][0],q)+tuple(o['right'][2:]); o['shift']=np.zeros(3)
        else: o=grips(G)
        pickle.dump(o,open(p,'wb')); cv2.imwrite(f'/tmp/grips/{g}.jpg',shot(G,o,G.idle,{s:o[s][1] for s in ('right','left')}))
