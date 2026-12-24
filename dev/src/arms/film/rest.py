"""Хват в покое каждой пушки: правая — рукоять, левая — цевьё (у пистолетов — поверх правой). python3 rest.py [ид …] → /tmp/perf/<ид>.rest; лист /tmp/rest_N.jpg"""
from grasp import *; import pickle, time
PACK=os.environ.get('PACK','/tmp/zg65'); PIST={'beretta','deagle','pm','tt33','usp','nagant'}; PUMP={'mossberg','r870'}
GRIP=dict(aug=((0.055,0.098),(0.124,0.069)),l96a1=((0.055,0.082),(0.124,0.072)),mossberg=((0.120,0.118),(0.153,0.069)),nagant=((0.059,0.108),(0.130,0.082)),p90=((0.096,0.081),(0.150,0.071)),ppsh=((0.114,0.118),(0.147,0.060)),r870=((0.124,0.124),(0.150,0.082)),sv98=((0.055,0.101),(0.124,0.098)),svd=((0.068,0.135),(0.147,0.120)),spas=((-.045,.118),(.056,.085)),usp=((0.059,0.099),(0.140,0.089)),vector=((0.072,0.131),(0.140,0.098)),vss=((0.055,0.102),(0.130,0.102)))
ortho_=lambda M:(lambda M:(M.__setitem__((slice(0,3),slice(0,3)),(lambda u,_,v:u@v)(*np.linalg.svd(M[:3,:3]))),M)[1])(M.copy()); X=np.array([1.,0,0]); NOWEB={'as_val','g36','vss'}; LDZ=dict(rpd=-.10,bizon=.075); HOLE={'sv98':.35,'l96a1':.6}
class Rest:
    def __init__(s,g,wear='olive',grips=None,arm=None):
        s.F=F=Film(PACK,g,wear,grips,arm); s.G=G=F.G; s.A=F.A; fields(G); s.h=HandPts(F.A); s.C=G.cam(); s.Cl=MIR@s.C@MIR; s.pose=G.idle; s.old=F.hands(None,0,s.pose); s.o0=s.h.open(); s.Mb=G.M(G.bone['body'],s.pose)
    def gripaxis(s):
        G=s.G
        if G.id in GRIP: (y0,z0),(y1,z1)=GRIP[G.id]; a=nrm(np.array([0,y1-y0,z1-z0])); return np.array([0,y1,z1]),a
        V=[P for n,(P,U,N) in G.parts.items() if n=='grip']
        if not V: return None
        V=V[0].reshape(-1,3); V=V[np.abs(V[:,0])<.03]; c=V.mean(0); w,v=np.linalg.eigh(np.cov((V-c)[:,1:].T)); a=np.r_[0,v[:,1]*np.sign(v[0,1])]; L=(V-c)@a; return c*[0,1,1]+a*np.quantile(L,.97),a
    def right(s):
        G,A,h=s.G,s.A,s.h; setfield(G,s.pose,False); gr=Grasp(h,s.C,S0,AW_R,wrap=(2.15,.8,0)); gr.wt[0]=HOLE.get(G.id,1.); Ho=np.linalg.inv(s.C)@s.old[0][0]; ga=s.gripaxis(); T=[]; best=None; long_=G.id in('mossberg','r870','ppsh')
        up=nrm(Ho[:3,:3]@h.A0*[0,1,1])
        if ga is not None:
            top,ax=ga; lean=np.arctan2(-ax[2],ax[1]); lean=min(lean,.62 if long_ else .40); up=np.array([0,np.cos(lean),-np.sin(lean)]); fw=np.array([0,up[2],-up[1]]); M=s.Mb
            for be in (.15,.5,.85): T.append(M@frame(A,fw*np.cos(be)+X*np.sin(be),-X*np.cos(be)+fw*np.sin(be),top-up*.042+X*.004,A.J[3]+A.H0*.082+A.PN0*.030))
        if G.id in('r870','ppsh') and os.path.exists('/tmp/perf/mossberg.rest'):  # прямой приклад: как у «Моссберга», от спуска
            m=pickle.load(open('/tmp/perf/mossberg.rest','rb')); g1=s.guard((Ho@np.r_[A.J[8],1])[:3]); g0=np.array(m.get('guard',(.1127,.0165)))
            if g1 is not None: H=ortho_(m['R'][0]); H[1:3,3]+=g1-g0; T=[s.Mb@H]
        T.append(Ho); web=A.J[4]*.45+A.J[7]*.55
        g=s.guard((Ho@np.r_[A.J[8],1])[:3]) if ga is not None and not long_ and G.id not in NOWEB else None; s.g0=g
        if G.id in PIST or g is not None:                                     # вилка большого пальца — чуть выше спуска
            y0=G.b['muzzle_flash']['pivot'][1]/K; g=s.guard((M@np.r_[0,y0-.030,top[2]-.045,1])[:3]) if G.id in PIST else g; y1=y0-.026 if g is None else g[0]+(.020 if G.id=='deagle' else .016 if G.id in PIST else .014); top=top+up*(y1-top[1])/up[1]; T=[M@frame(A,fw*np.cos(be)+X*np.sin(be),-X*np.cos(be)+fw*np.sin(be),top-up*.042+X*.004,A.J[3]+A.H0*.082+A.PN0*.030) for be in (.15,.5,.85)]+[Ho]
        tw=None if ga is None or G.id in NOWEB or (g is None and G.id not in PIST) else (s.Mb@np.r_[top,1])[:3]; upw=s.Mb[:3,:3]@up; dz=(M[:3,:3]@fw) if ga is not None else None
        fww=s.Mb[:3,:3]@(fw if ga is not None else np.array([0,0,-1.])); uu=s.Mb[:3,:3]@up; turn=lambda H:3*max(0,.55-(H[:3,:3]@A.H0)@fww)**2*4+3*max(0,.72-(H[:3,:3]@h.A0)@uu)**2*6+4*max(0,.25+(H[:3,:3]@A.PN0)[0])**2*4   # пальцы вперёд, большой сверху, ладонь справа
        ex=turn if tw is None else (lambda H: turn(H)+(lambda v:.8*(max(0,abs(v@upw+.010)-.006)/.007)**2+.25*(max(0,abs(v@X)-.012)/.01)**2)((H@np.r_[web,1])[:3]-tw))
        for i,H0 in enumerate(T):
            H,q,b,d=gr.run(H0,s.o0,prior=(.016,.016,.020),it=55,seed=i,extra=ex)
            if best is None or b<best[2]: best=(H,q,b,d,i)
        H,q,b,d,i=best; q=f32(q); tg=None if tw is None else f32(tw-upw*.022-X*.024+dz*.028); G_.thumb(pp(f32(H[:3])),pp(q),.0012,None if tg is None else pp(tg),1.6,.35); s.R=(H,q.astype(float),d,i); s.up=up; s.top=top; return b,d,i
    def trigger(s):
        """указательный: на спуске — подушечка у переднего края скобы, иначе вытянут вдоль коробки"""
        H,q,d,i=s.R; G=s.G; setfield(G,s.pose,False); g=s.guard((H@np.r_[s.A.J[7],1])[:3])
        s.trig=g
        soft=lambda: (lambda a: (a.__setitem__(slice(4,8),[q[4]*.7,q[5]*.5,q[6]*.7,q[7]*.7]),a)[1])(q.copy())       # до спуска не достать: палец вдоль рукояти
        if g is None: s.R=(H,soft(),d,i); return None
        from scipy.optimize import minimize
        t=(s.Mb@np.r_[0,g,1])[:3]; hp_=s.h; v=np.where(hp_.fi==1)[0]; pad=(hp_.sg[v]==2)&hp_.pad[v]; lim=((-.45,1.3),(-.40,.40),(-.25,1.6),(-.15,.9))
        def f(x): a=q.copy(); a[4:8]=x; P=hp_.skin(H,a)[v]; D=np.zeros(len(P),np.float32); G_.sample(pp(f32(P)),len(P),pp(D)); p=P[pad].mean(0); return ((p-t)**2).sum()*4e4+(np.minimum(D[hp_.sg[v]<2]+.001,0)**2).mean()*1e6*2+.12*(np.asarray(x)**2).sum()+sum(60*(max(0,l-a_)+max(0,a_-u)) for a_,(l,u) in zip(x,lim))
        b=min((minimize(f,x0,method='Nelder-Mead',options=dict(maxiter=400,xatol=1e-3,fatol=1e-4)) for x0 in ((.1,0,.3,.2),(.5,0,.8,.4),(-.1,.1,.9,.4))),key=lambda r:r.fun); a=q.copy(); a[4:8]=np.clip(b.x,*np.array(lim).T); e=np.linalg.norm(hp_.skin(H,a)[v][pad].mean(0)-t)*1000
        if e<17: s.R=(H,a,d,i)
        else: s.R=(H,soft(),d,i)
        return e
    def guard(s,at):
        from scipy.ndimage import label
        S=s.G.sdf['body']; h=S.h; at=(np.linalg.inv(s.Mb)@np.r_[at,1])[:3]; m=(S.d<0).any(0); l,n=label(~m); best=None
        for k in range(1,n+1):
            a=(l==k).sum()*h*h*1e4
            if not 2.2<a<34: continue
            y,z=np.where(l==k); c=np.array([S.lo[1]+y.mean()*h,S.lo[2]+z.mean()*h]); d=np.linalg.norm(c-at[1:])
            if d<.085 and c[1]<at[2]+.012 and (best is None or d<best[0]): best=(d,c,S.lo[2]+z.max()*h)
        return None if best is None else np.array([best[1][0]+.002,best[1][1]*.6+best[2]*.4])
    def left(s):
        G,A,h=s.G,s.A,s.h; best=None; pt=A.J[3]+A.H0*.075+A.PN0*.030; Hl=np.linalg.inv(s.Cl)@s.old[1][0]; T=[]; pist=G.id in PIST; ex=[]
        if pist:                                                               # поверх правой: её форма — тоже преграда
            Pt,_,Nn=skin(A.m[0],s.F.A.bones(s.R[0],s.R[1],S0,[.75,-1,.35])); s.rs=SDF(Pt.reshape(-1,3,3),h=.002,pad=.02,clip=(-9,9)); ex=[(s.rs,np.eye(4))]
            R=MIR@s.R[0]@MIR
        setfield(G,s.pose,True,extra=ex); gl=Grasp(h,s.Cl,S0,AW_L,wrap=(1.5,.35,1) if pist else (1.15,.45,1)); at=(Hl@np.r_[gl.c,1])[:3]
        if G.id in LDZ:
            at[2]+=LDZ[G.id]; ys=np.arange(-.05,.25,.002); P=np.stack([ys*0,ys,ys*0+at[2]],1); d=np.zeros(len(ys),np.float32); G_.sample(pp(f32(P)),len(P),pp(d)); at[1]=ys[d<0].min(); at[0]*=.3; print('низ',at)
        if pist:
            H=s.R[0]; up=s.up; fw=np.array([0,up[2],-up[1]]); c=(H@np.r_[A.J[3]+A.H0*.085+A.PN0*.02,1])[:3]*[0,1,1]
            for be in (.25,.6): 
                for dn in (.35,.7): hh=nrm(fw*np.cos(dn)-up*np.sin(dn)); T.append(frame(A,hh*np.cos(be)+X*np.sin(be),-X*np.cos(be)+hh*np.sin(be),c+X*.016-up*.012,pt))
            pr=(.015,.015,.02)
        else:
            for ga in (.55,.95,1.3):
                for ro in (.05,.6): T.append(frame(A,np.array([-np.cos(ga)*np.cos(ro),np.cos(ga)*np.sin(ro),-np.sin(ga)]),np.array([-np.sin(ro),np.cos(ro),0]),at,pt))
            pr=(.02,.03,.045)
            if G.id=='aug':                                                   # передняя рукоятка
                P=np.concatenate([p for n,(p,_,_) in G.parts.items() if GROUP.get(n,'body')=='body']); q=P[(P[:,1]<.075)&(P[:,2]<-.12)]; c=(q.min(0)+q.max(0))/2; print('рукоятка',q.min(0).round(3),q.max(0).round(3)); at=np.array([0,c[1]+.012,c[2]]); T=[]; gl=Grasp(h,s.Cl,S0,AW_L,wrap=(2.1,.8,1))
                for be in (.2,.6,1.): T.append(frame(A,np.array([-np.sin(be)*.0-.0+X[0]*np.sin(be),0.05,-np.cos(be)]),np.array([-np.cos(be),0,-np.sin(be)]),at+[.004,0,0],A.J[3]+A.H0*.082+A.PN0*.030))
                pr=(.012,.012,.015)
        if G.id not in LDZ: T.append(Hl)
        for i,H0 in enumerate(T):
            H,q,b,d=gl.run(H0,s.o0,prior=pr,it=45,seed=i,extra=lambda H:12*max(0,.05-(H[:3,:3]@A.PN0)[1])**2*4)   # не сверху
            if best is None or b<best[2]: best=(H,q,b,d,i)
        H,q,b,d,i=best; q=f32(q); G_.thumb(pp(f32(H[:3])),pp(q),.0012,None,0.,.5); s.L=(H,q.astype(float),d,i); return b,d,i
    def save(s): os.makedirs('/tmp/perf',exist_ok=True); iv=np.linalg.inv(s.Mb); pickle.dump(dict(guard=getattr(s,'trig',None),R=(iv@s.R[0],s.R[1]),L=(MIR@iv@MIR@s.L[0],s.L[1]),up=s.up),open(f'/tmp/perf/{s.G.id}.rest','wb'))
def use(F,A,fn):
    """подменить руки в фильме: fn(anim,t,pose) → [(кисть правой в глазах, пальцы), (левой, отражённая)]"""
    F.hands=fn
    def solve(hd,info=None):
        o=[]
        for k,(h,f) in enumerate(hd):
            W=f32((h@np.r_[A.J[3],1])[:3]); inf=np.zeros(12,np.float32); G_.arm(pp(W),pp(f32(h[:3,:3])),pp(f32(S0)),pp(AW_L if k else AW_R),pp(inf)); E=inf[:3].astype(float); S2=E+nrm(S0-E)*A.LU; o.append(A.bones(h,f,S2,E-(S2+W)/2)); info.append(dict(W=W.astype(float),E=E,ex=inf[3],dv=inf[4],th=inf[5],ds=inf[6],c=inf[7]))
        return o
    F.solve=solve
def views(F,anim,t,W=420,H=300,n=4):
    hd=F.hands(anim,t,F.G.pose(anim,t)); w=[(hd[0][0]@np.r_[F.A.J[10],1])[:3],(hd[1][0]@np.r_[F.A.J[10],1])[:3]*[-1,1,1]]; a,b=w[1],w[0]; fw=F.shot(anim,t,W,H)
    return np.hstack([fw,F.shot(anim,t,W,H,eye=a+[-.40,.08,.05],look=a,fov=36),F.shot(anim,t,W,H,eye=b+[.38,.06,.10],look=b,fov=36),F.shot(anim,t,W,H,eye=b+[-.36,-.02,-.05],look=b,fov=36)][:n])
if __name__=='__main__':
    ids=[a for a in sys.argv[1:] if a[0]!='-'] or sorted(os.path.basename(p)[:-9] for p in __import__('glob').glob(PACK+'/assets/zone/geo_models/gun/*_geo.json')); gr=Grips(); arm=Arm('denim' if '-d' in sys.argv else 'telnik'); out=[]
    for g in ids:
        t=time.time(); s=Rest(g,grips=gr,arm=arm); b,d,i=s.right(); e=s.trigger(); bl,dl,il=s.left(); s.save(); print(f"{g:9s} П {b:5.1f} (вход {d[1]:.1f} мм, ладонь {d[2]:.1f}, подуш {d[3]:.1f}, рука {d[6]:.1f}, №{i}) спуск {e if e is None else round(e,1)} | Л {bl:5.1f} (вход {dl[1]:.1f}, ладонь {dl[2]:.1f}, подуш {dl[3]:.1f}, рука {dl[6]:.1f}, №{il}) {time.time()-t:.1f} с",flush=True)
        R,L=(s.C@s.R[0],s.R[1]),(s.Cl@s.L[0],s.L[1]); use(s.F,s.A,lambda an,t,pose:[R,L]); v=views(s.F,None,0); cv2.putText(v,g,(6,20),0,.6,(255,255,255),1,cv2.LINE_AA); out.append(v)
    N=8
    for k in range(0,len(out),N): cv2.imwrite(f'/tmp/rest_{os.environ.get("OUT","")}{k//N}.jpg',np.vstack(out[k:k+N]),[cv2.IMWRITE_JPEG_QUALITY,86])
