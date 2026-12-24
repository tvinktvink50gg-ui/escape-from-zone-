"""Игра рук по кадрам: что и когда держит каждая рука — из движения деталей пушки, хваты — из grasp, между ними — плавный перенос с раскрытием пальцев.
python3 perform.py [ид …] → /tmp/perf/<ид>.play; -s — листы /tmp/play_<ид>.jpg. Нужны /tmp/perf/<ид>.rest (rest.py)."""
from rest import *
FPS=30; PUMP={'mossberg','r870'}
ease=lambda t:(lambda t:t*t*t*(10+t*(-15+6*t)))(np.clip(t,0,1)); sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def blend(A,B,w):
    M=np.eye(4); M[:3,3]=A[:3,3]*(1-w)+B[:3,3]*w; q=Slerp([0,1],Rt.from_matrix(np.array([A[:3,:3],B[:3,:3]]))); M[:3,:3]=q(w).as_matrix(); return M
def ortho(M): M=M.copy(); u,_,v=np.linalg.svd(M[:3,:3]); M[:3,:3]=u@np.diag([1,1,np.linalg.det(u@v)])@v; return M
def clusters(m,gap=2):
    i=np.where(m)[0]
    if not len(i): return []
    c=np.split(i,np.where(np.diff(i)>gap)[0]+1); return [(a[0],a[-1]) for a in c]
class Perf(Rest):
    def __init__(s,g,**k):
        super().__init__(g,**k); r=pickle.load(open(f'/tmp/perf/{g}.rest','rb')); s.up=r['up']; s.RR=[ortho(r['R'][0]),ortho(r['L'][0])]; s.RQ=[r['R'][1],r['L'][1]]; s.iMb=np.linalg.inv(s.Mb); G=s.G; s.h0=s.h.open(); s.cen={}
        for k in G.sdf: P=np.concatenate([p for n,(p,_,_) in G.parts.items() if GROUP.get(n,'body')==k]); s.cen[k]=(P.min(0)+P.max(0))/2
        full={b:(q[0],q[1],np.ones(3)) for b,q in s.pose.items()}; s.M0={k:s.iMb@G.M(G.bone[k],s.pose if abs(np.linalg.det(G.M(G.bone[k],s.pose)[:3,:3]))>.2 else full) for k in G.sdf}; s.Mk=lambda k:s.Mb@s.M0[k]; s.hid={k for k in G.sdf if abs(np.linalg.det(G.M(G.bone[k],s.pose)[:3,:3]))<.2}; s.gr_={}; A=s.A; s.pc=A.J[3]+A.H0*.075+A.PN0*.025; Pt,_,_=skin(A.m[0],A.bones(s.Mb@s.RR[0],s.RQ[0],S0,[.75,-1,.35])); s.rs=SDF(Pt.reshape(-1,3,3),h=.0025,pad=.02,clip=(-9,9)); s.raw=G.pose; s.wrp={}; s.show={}; s.chain='reload_loop' in G.an; G.pose=s.pose2
    # ---- правки самой анимации: затвор тянут, а не телепортируют; пушка приподнята и повёрнута к глазам, удары отдаются
    def pose2(s,an,t):
        p=s.raw(an,t)
        if an is None: return p
        w=s.wrp.get(an)
        if w and 'bolt' in s.G.tr[an]: p={**p,'bolt':s.G.tr[an]['bolt'].at(s.warp(w,t))}
        if an in s.show: p={**p,'root':s.root(p.get('root'),s.present(an,t))}
        return p
    def warp(s,w,t):
        for a,b,d in w:
            if b-d<=t<=b: return a+(b-a)*(lambda u:u*u*(3-2*u)*.75+u*.25)((t-(b-d))/d)
        return t
    def root(s,q,P):
        b=np.array(s.G.b['root']['pivot'],float); o,R_,S=q if q is not None else (np.zeros(3),np.eye(3),np.ones(3)); M=np.eye(4); M[:3,:3]=R_; pos=np.array([b[0],24-b[1],b[2]]); M[:3,3]=pos+np.array([o[0],-o[1],o[2]]); Pk=P.copy(); Pk[:3,3]*=K; N=np.linalg.inv(Dm)@Pk@Dm@M; d=N[:3,3]-pos; return np.array([d[0],-d[1],d[2]]),N[:3,:3],S
    def present(s,an,t):
        q=s.show[an]; k=q['keys']; j=next((j for j in range(1,len(k)) if t<k[j][0]),len(k)); A_=k[j-1]; B_=k[j] if j<len(k) else A_; u=0 if B_ is A_ else np.clip((t-A_[0])/max(1e-6,min(B_[0]-A_[0],9)),0,1); u=u*u*(3-2*u); sh=A_[1]*(1-u)+B_[1]*u; ro=A_[2]*(1-u)+B_[2]*u
        for te,ds,dr in q['hits']:
            if t>te: x=t-te; a=np.exp(-x/.075)*np.sin(x*2*np.pi*5.2); sh=sh+np.array(ds)*a; ro=ro+np.array(dr)*a
        pv=q['piv']; Pe=T4(pv+sh)@R4(Rt.from_euler('xyz',ro).as_matrix())@T4(-pv); return np.linalg.inv(s.C)@Pe@s.C
    def direct(s,an):
        """затвор рывком → плавно; когда и как показать пушку"""
        s.wrp.pop(an,None); s.show.pop(an,None)
        if an not in s.G.an: return
        G=s.G; g_=G.id; L=G.an[an]['animation_length']; s.raw(an,0)
        if 'bolt' in G.sdf and 'bolt' in G.tr[an] and an not in('shoot','draw','put_away'):
            T=np.arange(0,L,1/120); X=[]; 
            for t in T: p=s.raw(an,t); X.append((np.linalg.inv(G.M(G.bone['body'],p))@G.M(G.bone['bolt'],p)@np.r_[s.cen['bolt'],1])[:3])
            X=np.array(X); o=np.linalg.norm(X-(s.M0['bolt']@np.r_[s.cen['bolt'],1])[:3],axis=1); w=[]
            for a,b in clusters(np.r_[0,np.abs(np.diff(o))]*120>.05,3):
                a=max(0,a-1); k=a+int(np.argmax(o[a:b+1])); 
                if o[k]-o[a]<.012 or k<=a: continue
                f=a+int(np.argmax(o[a:k+1]>=o[k]*.97)); 
                if (f-a)/120<.10: w.append((T[a],T[f],.15))
            if w: s.wrp[an]=w
        if s.chain:                                                           # ружьё: вступление → патроны по одному → конец
            Z=np.zeros(3); M=(np.array([-.020,.045,-.03]),np.array([.10,.06,-.55])); pv=(s.C@np.r_[s.cen['body']*[0,1,0]+[0,0,-.12],1])[:3]
            if an in('reload_intro','reload_intro_empty'): s.show[an]=dict(keys=[(0,Z,Z),(min(.42,L),*M)],hits=[],piv=pv)
            elif an in('reload_loop','reload_loop_2'): s.show[an]=dict(keys=[(0,*M)],hits=[],piv=pv)
            elif an=='reload_end': s.show[an]=dict(keys=[(0,*M),(L,Z,Z)],hits=[],piv=pv)
            return
        if an=='bolt':
            if g_ in('sv98','l96a1'): Z=np.zeros(3); M=(np.array([-.030,-.012,-.075]),np.array([.02,.06,.26])); s.show[an]=dict(keys=[(0,Z,Z),(.16,*M),(L-.26,*M),(L,Z,Z)],hits=[],piv=(s.C@np.r_[s.cen['body']*[0,1,0]+[0,0,-.05],1])[:3])
            return
        D=s.scan(an); C=s.contacts(an,D)
        if not an.startswith('reload') or not C: return
        t0=max(0,min(c[1] for c in C)/FPS-.30); t1=max(c[2] for c in C)/FPS+.02; hits=[]
        for i,a,b,k,w in C:
            if k=='mag' and D['off']['mag'][min(D['n']-1,b)]<.004 and D['vis']['mag'][min(D['n']-1,b)]: te=next(f for f in range(b,-1,-1) if D['off']['mag'][f]>.004)/FPS; hits.append((te,(0,.010,.004),(.030,0,.02)))
            if w in('hook','slide'): hits.append((b/FPS,(0,-.002,-.012),(-.022,0,.0))); hits.append((a/FPS+.06,(.0,.0,.012),(.012,0,-.02)))
        g=G.id; Z=np.zeros(3); v=lambda *a:np.array(a,float); M=(v(-.030,.034,-.02),v(.09,.10,-.36))
        if g in PIST: M=(v(-.020,.045,.0),v(.16,.05,-.30))
        if g in('mossberg','r870','spas'): M=(v(-.020,.045,-.03),v(.10,.06,-.55))
        if g in('pkp','mg42','m249','rpd'): M=(v(-.02,.02,-.02),v(.04,.05,-.08))
        if g=='p90': M=(v(-.02,.0,-.04),v(-.14,.0,.20))
        x=s.handle('bolt')[0][0] if any(c[4]=='hook' for c in C) else 0; Bl=(v(-.030,.030,-.02),v(.06,.06,.34)) if x>.008 else (v(-.025,.030,-.02),v(.05,.02,-.24)); Br=(v(-.03,.0,-.06),v(.03,.05,.24))   # рукоятка справа — показать правый бок
        if g in PIST: Bl=(v(-.030,.045,-.01),v(.08,.10,.22))
        ks=[(t0,Z,Z)]; last=None
        for i,a,b,k,w in sorted(C,key=lambda c:c[1]):
            q=M if k=='mag' else Bl if i==1 else Br if w!='press' else M; ta,tb=a/FPS,b/FPS
            if last is not None and q is last: ks[-1]=(tb,*q); continue
            ks+=[(max(ks[-1][0]+.05,ta-.02 if k!='mag' else min(ta,t0+.36)),*q),(max(tb,ta+.05),*q)]; last=q
        ks.append((min(G.an[an]['animation_length'],ks[-1][0]+.44),Z,Z)); s.show[an]=dict(keys=ks,hits=hits,piv=(s.C@np.r_[s.cen['mag' if 'mag' in s.cen else 'body'],1])[:3])
    # ---- разбор анимации
    def scan(s,an):
        G=s.G; L=G.an[an]['animation_length']; n=int(np.ceil(L*FPS-1e-6))+1; T=np.minimum(np.arange(n)/FPS,L); D=dict(n=n,T=T,L=L,Mb=[],part={k:[] for k in G.sdf},vis={k:[] for k in G.sdf},pa=np.zeros((2,n,3)))
        for f,t in enumerate(T):
            pose=G.pose(an,t); Mb=G.M(G.bone['body'],pose); D['Mb'].append(ortho(Mb)); iv=np.linalg.inv(Mb); hd=s.F0hands(an,t,pose)
            for k in G.sdf: M=G.M(G.bone[k],pose); v=abs(np.linalg.det(M[:3,:3]))>.2; D['vis'][k].append(v); D['part'][k].append(iv@M if v else np.eye(4))
            for i,(h,_) in enumerate(hd): p=(np.linalg.inv(s.C if i==0 else s.Cl)@h@np.r_[s.pc,1])[:3]*([1,1,1] if i==0 else [-1,1,1]); D['pa'][i,f]=(iv@np.r_[p,1])[:3]
        for k in G.sdf: D['part'][k]=np.array(D['part'][k]); D['vis'][k]=np.array(D['vis'][k])
        c={k:np.einsum('fij,j->fi',D['part'][k],np.r_[s.cen[k],1])[:,:3] for k in G.sdf}; D['c']=c; D['off']={k:np.where(D['vis'][k],np.linalg.norm(c[k]-(s.M0[k]@np.r_[s.cen[k],1])[:3],axis=1)+np.array([np.linalg.norm(Rt.from_matrix(ortho(m@np.linalg.inv(s.M0[k]))[:3,:3]).as_rotvec())*.05 for m in D['part'][k]]),9.) for k in G.sdf}; return D
    def near(s,D,k,i,f):
        """расстояние ладони TACZ до детали в кадре f (м)"""
        p=(np.linalg.inv(D['part'][k][f])@np.r_[D['pa'][i,f],1])[:3]; S=s.G.sdf[k]; iv=f32(np.eye(4)[:3]); G_.field(0,pp(S.d),*S.d.shape,pp(S.lo),S.h,pp(iv)); G_.fieldn(1,0); o=np.zeros(1,np.float32); G_.sample(pp(f32(p)),1,pp(o)); return float(o[0])
    def contacts(s,an,D):
        """[(рука, кадр от, кадр до, деталь, вид)]"""
        n=D['n']; C=[]; dev=np.linalg.norm(D['pa']-D['pa'][:,:1],axis=2); r0=np.array([(s.RR[0]@np.r_[s.pc,1])[:3],(s.RR[1]@np.r_[s.pc,1])[:3]*[-1,1,1]]); busy=np.zeros((2,n),bool)
        if 'mag' in s.G.sdf and an not in('shoot','draw','put_away','switch_auto') :
            off,v,c=D['off']['mag'],D['vis']['mag'],D['c']['mag']; mv=(off>.003)&v; jump=np.r_[False,np.linalg.norm(np.diff(c,axis=0),axis=1)>.085]|np.r_[False,v[1:]!=v[:-1]]; a=None; seg=[]
            for f in range(n+1):
                on=f<n and mv[f]
                if on and (a is None): a=f
                elif a is not None and (not on or jump[f]): seg.append((a,f-1)); a=f if on else None
            for a,b in seg:
                if b-a<1: continue
                q=np.linspace(a,b,min(6,b-a+1)).astype(int); d=[np.mean([s.near(D,'mag',i,f) for f in q]) for i in (0,1)]; i=int(np.argmin(d)); i=1 if i==0 and dev[0,a:b+1].max()<.04 else i
                if d[i]>(.30 if s.G.id=='bizon' else .075): continue
                s0='mag' not in s.hid and a>0 and v[a-1] and off[a-1]<=.003; e0=b<n-1 and v[b+1] and off[b+1]<=.003 and not jump[b+1]; C.append([i,a-(2 if s0 else 0),b+(2 if e0 else 0),'mag','shell' if 'mag' in s.hid else 'mag']); busy[i,max(0,C[-1][1]):C[-1][2]+1]=1
        for k in ('bolt','cover'):
            if k not in s.G.sdf or an in('shoot','draw','put_away'): continue
            if s.G.id=='nagant': continue
            if k=='bolt' and s.G.id in PUMP:
                if an.startswith('reload'):
                    for a,b in clusters((np.r_[0,np.abs(np.diff(D['off'][k]))]*FPS>.04),4): C.append([1,a-3,b+2,'bolt','rest']); busy[1,max(0,a-3):b+3]=1
                continue
            off=D['off'][k]; v=np.r_[0,np.abs(np.diff(off))]*FPS; 
            for a,b in clusters((v>.04)&(off<8),2 if k=='bolt' else 1):
                o=off[max(0,a-1):b+1]; 
                if np.ptp(o)<.006: continue
                pk=max(0,a-1)+int(np.argmax(o)); 
                if off[pk]<off[max(0,a-1)]+.008:                              # сорвался сам: левая жмёт задержку
                    hk=[c for c in C if c[4]=='hook']
                    if hk and k=='bolt':
                        if an=='bolt' or s.G.id in('sv98','l96a1'): hk[-1][2]=b+1; busy[hk[-1][0],hk[-1][1]:b+2]=1
                        continue
                    if k=='bolt' and s.G.id not in PIST and an.startswith('reload') and dev[1,max(0,a-2):a+2].min()>.05 and not busy[1,max(0,a-3):a+2].any(): C.append([1,a-3,a+1,'body','catch']); busy[1,max(0,a-3):a+2]=1
                    continue
                d=[np.mean([s.near(D,k,i,f) for f in range(a,pk+1)])+(1 if busy[i,a:pk+1].any() else 0)-min(.10,dev[i,a:pk+1].mean()) for i in (0,1)]; i=int(np.argmin(d))
                if dev[i,max(0,a-1):pk+1].mean()<.02: continue
                back=np.diff(off[pk:b+1]).min()*FPS if b>pk else 0; manual=an=='bolt' or s.G.id in('sv98','l96a1') or k=='cover'; e=b+1 if manual or back>-.9 else min(b,pk+max(0,int(np.argmax(np.diff(off[pk:b+1])*FPS<-.5))))
                C.append([i,a-3,e,k,('slide' if s.G.id in PIST else 'hook') if k=='bolt' else 'press']); busy[i,max(0,a-3):e+1]=1
        if an.startswith('reload') or an=='bolt':                              # рука уходила по делу, а деталь у модели не отделена
            for i in (0,):
                for a,b in clusters((dev[i]>.09)&~busy[i],2):
                    if b-a<5 or any(c[0]==i for c in C): continue
                    v=np.linalg.norm(np.gradient(D['pa'][i],axis=0),axis=1)*FPS; f=a+int(np.argmin(v[a:b+1]+(dev[i,a:b+1]<.10)*9)); C.append([i,max(0,f-1),min(n-1,f+2),'body',f'free{f}'])
        C=[[i,max(0,a),min(n-1,b),k,w] for i,a,b,k,w in sorted(C,key=lambda x:x[1])]; o=[]
        for c in C:                                                           # наложения одной руки
            p=[x for x in o if x[0]==c[0]]
            if p and c[1]<=p[-1][2]+1:
                if p[-1][3]==c[3]: p[-1][2]=max(p[-1][2],c[2]); continue
                m=(c[1]+p[-1][2])//2; p[-1][2]=m-2; c[1]=m+2
            if c[2]>c[1]: o.append(c)
        return o
    # ---- хваты деталей (в осях детали, когда она на месте; для левой — отражены)
    def grip(s,i,k,kind,V):
        key=(i,k,kind)
        if key in s.gr_: return s.gr_[key]
        if kind.startswith('free'):
            f=int(kind[4:]); D=s.D; hd=s.F0hands(s.an,D['T'][f],s.G.pose(s.an,D['T'][f])); mi=i==1; X=np.linalg.inv((s.Cl if mi else s.C)@self_m(D['Mb'][f],mi))@hd[i][0]; q=np.concatenate([[.1,.2,.2,.2],[.55,s.h.SP[1]*.6,1.05,.45],[.60,0,1.10,.5],[.85,s.h.SP[3]*.8,1.3,.6],[.95,s.h.SP[4]*.8,1.35,.6]]); return ortho(X),q
        fn=getattr(s,'g_'+kind); r=fn(i,k,V); s.gr_[key]=r; return r
    def g_catch(s,i,k,V):
        """задержка затвора: большой палец левой на левый бок коробки над магазином"""
        c=s.cen['mag'] if 'mag' in s.cen else np.array([0,.1,0]); P=np.concatenate([p for n,(p,_,_) in s.G.parts.items() if GROUP.get(n,'body')=='mag']); y=P[:,1].max()+.012; z=c[2]+.012; setfield(s.G,s.pose,True); xs=np.arange(.07,0,-.001); Q=f32(np.stack([xs,xs*0+y,xs*0+z],1)); d=np.zeros(len(xs),np.float32); G_.sample(pp(Q),len(xs),pp(d)); x=xs[np.argmax(d<.001)] if (d<.001).any() else .02
        q=np.concatenate([[.15,.1,.1,.15],[.35,s.h.SP[1]*.8,.55,.3],[.45,0,.65,.35],[.5,s.h.SP[3]*.8,.7,.35],[.55,s.h.SP[4]*.8,.75,.4]]); return s.g_point(i,k,V,np.array([x+.002,y,z]),q,[0],[((-.2,.35,-.9),(-.6,.75,.1)),((-.3,.1,-.95),(-.3,.95,0)),((0,.7,-.7),(-1,.1,.1))],'задержка')
    def g_shell(s,i,k,V):
        """патрон: щепотью"""
        mi=i==1; c=(s.Mk(k)@np.r_[s.cen[k],1])[:3]*[-1 if mi else 1,1,1]; q=np.concatenate([[.35,-.35,.30,.25],[.55,s.h.SP[1]*.8,.55,.25],[.60,0,.60,.25],[.75,s.h.SP[3]*.9,.85,.4],[.85,s.h.SP[4]*.9,.95,.45]]); return s.g_point(i,k,V,c,q,[0,1,2],[((-.3,.35,-.9),(-.25,.9,.3)),((-.6,.5,-.6),(-.2,.75,.6)),((-.1,.75,-.65),(-.5,.6,.6)),((-.7,.1,-.7),(0,1,.1))],'патрон',seg=2)
    def g_mag(s,i,k,V):
        """V — глаза ← корпус пушки в покое (мир руки)"""
        G,A=s.G,s.A; mi=i==1; P=np.concatenate([p for n,(p,_,_) in G.parts.items() if GROUP.get(n,'body')=='mag']); lo,hi=P.min(0),P.max(0); sz=hi-lo; c=(lo+hi)/2; small=sz.max()<.075; inv={'mag':np.linalg.inv(G.M(G.bone['mag'],s.pose))}
        pist=G.id in PIST; c=np.array([c[0],lo[1]+.012,c[2]]) if pist else c-[0,sz[1]*(.20 if not small else 0),0]; c=c*[-1 if mi else 1,1,1]; setfield(G,s.pose,mi,extra=[(s.rs,np.eye(4))] if mi else ()); pt=A.J[3]+A.H0*.078+A.PN0*.030; aw=AW_L if mi else AW_R; g=Grasp(s.h,V,S0,aw,wrap=(1.5,.45,1) if not small else (.9,.2,1)); hx,hz=sz[0]/2,sz[2]/2; T=[]; n_=lambda *a:nrm(np.array(a,float))
        T.append(frame(A,n_(-.15,.45,-.85),n_(-1,0,.1),c+[hx,0,0],pt)); T.append(frame(A,n_(-.65,.35,-.65),n_(-.7,0,.7),c+[hx*.7,0,-hz*.7],pt)); T.append(frame(A,n_(-.35,.2,-.9),n_(-.25,.95,.1),[c[0],lo[1],c[2]],pt)); T.append(frame(A,n_(-.2,.9,-.35),n_(-.9,-.1,.3),c+[hx,-.01,0],pt)); T.append(frame(A,n_(-.9,.2,-.3),n_(-.3,.1,.95),c+[0,0,-hz],pt)); best=None
        if pist: g=Grasp(s.h,V,S0,aw,wrap=(.9,.3,1)); T=[frame(A,n_(-.35,.25,-.9),n_(-.2,.97,.2),[c[0],lo[1],c[2]],pt),frame(A,n_(-.6,.55,-.55),n_(-.45,.8,.35),[c[0],lo[1],c[2]],pt),frame(A,n_(-.15,.1,-1),n_(-.1,1,.1),[c[0],lo[1],c[2]],pt)]   # пистолет: донце в ладони
        for j,H0 in enumerate(T):
            H,q,b,d=g.run(H0,s.h0,prior=(.012,.012,.015) if pist else (.03,.035,.03),ang=.45 if pist else .7,it=45,seed=j)
            if best is None or b<best[2]: best=(H,q,b,d,j)
        H,q,b,d,j=best; q=f32(q); G_.thumb(pp(f32(H[:3])),pp(q),.0012,None,0.,.4); s.log(f"{G.id} магазин {'ЛП'[1-i]}: {b:.1f} вход {d[1]:.1f} ладонь {d[2]:.1f} подуш {d[3]:.1f} рука {d[6]:.1f} №{j}"); m=np.linalg.inv(self_m(s.Mk('mag'),mi)); return ortho(m@H),q.astype(float)
    def g_point(s,i,k,V,tgt,q,fingers,Ts,name,seg=2,pull=None):
        """точка подушечек пальцев — в tgt, форма пальцев задана"""
        G,A=s.G,s.A; mi=i==1; setfield(G,s.pose,mi); h=s.h; aw=f32(AW_L if mi else AW_R); q=f32(q); sel=np.isin(h.fi,fingers)&(h.sg>=seg-1)&h.pad; best=None; P0=h.skin(np.eye(4),q); c=P0[sel].mean(0); D=np.zeros(h.n,np.float32); inf=np.zeros(12,np.float32); V=np.asarray(V)
        for j,(hh,pn) in enumerate(Ts):
            H0=frame(A,nrm(np.array(hh,float)),nrm(np.array(pn,float)),tgt,c)
            def mat(x): M=np.eye(4); R=Rt.from_rotvec(x[3:6]).as_matrix(); M[:3,:3]=R; M[:3,3]=tgt+x[:3]-R@tgt; return M@H0
            def f(x):
                H=mat(x); P=(np.c_[P0,np.ones(len(P0))]@H.T)[:,:3]; G_.sample(pp(f32(P)),h.n,pp(D)); pen=(np.minimum(D+.001,0)**2).mean()*1e6; E=V@H; W=f32((E@np.r_[A.J[3],1])[:3]); ca=G_.arm(pp(W),pp(f32(E[:3,:3])),pp(f32(S0)),pp(aw),pp(inf)); return pen*3+(x[:3]@x[:3])*1e4*.6+(x[3:6]@x[3:6])*.8+ca*.6+np.clip(D[sel],0,.03).mean()*300
            b,x=cma(f,np.zeros(6),[.006]*3+[.3]*3,14,40,j)
            if best is None or b<best[0]: best=(b,mat(x),j)
        s.log(f"{G.id} {name} {'ЛП'[1-i]}: {best[0]:.1f} №{best[2]}"); m=np.linalg.inv(self_m(s.Mk(k),mi)); return ortho(m@best[1]),q.astype(float)
    def handle(s,k):
        """рукоятка: то, что дальше всего торчит из корпуса"""
        G=s.G; P=np.concatenate([p for n,(p,_,_) in G.parts.items() if GROUP.get(n,'body')==k]); M=s.Mk(k); P=P@M[:3,:3].T+M[:3,3]; setfield(G,s.pose,False,only=['body']); d=np.zeros(len(P),np.float32); G_.sample(pp(f32(P)),len(P),pp(d)); m=d>max(d.max()*.6,d.max()-.012); return P[m].mean(0),float(d.max()),P[m]
    def g_hook(s,i,k,V):
        p,d,Q=s.handle(k); mi=i==1; sg=-1 if mi else 1; p=p*[sg,1,1]; tgt=p+[0,0,-.007]; q=np.concatenate([[.1,.2,.2,.2],[.55,s.h.SP[1]*.6,1.05,.45],[.60,0,1.10,.5],[.85,s.h.SP[3]*.8,1.3,.6],[.95,s.h.SP[4]*.8,1.35,.6]]); same=p[0]>-.004   # рукоятка со стороны руки
        T=[((-1,.1,-.25),(-.25,-.1,1)),((-.75,.55,-.35),(0,.2,1)),((-.8,-.5,-.2),(-.1,-.35,.9)),((-.4,.85,-.3),(-.1,.3,.95))] if same else [((-.85,-.5,.1),(0,-.3,.95)),((-.8,.55,.1),(0,.35,.95)),((-.95,-.1,-.3),(-.2,.2,.95))]
        return s.g_point(i,k,V,tgt,q,[1,2],T,f'затвор (торчит {d*1000:.0f} мм, {"своя" if same else "чужая"} сторона)',seg=1)
    def g_press(s,i,k,V):
        G=s.G; P=np.concatenate([p for n,(p,_,_) in G.parts.items() if GROUP.get(n,'body')==k]); M=s.Mk(k); P=P@M[:3,:3].T+M[:3,3]; m=(P[:,2]>np.quantile(P[:,2],.80))&(P[:,1]>np.quantile(P[:,1],.6)); p=P[m].mean(0); p[1]=P[m][:,1].max(); mi=i==1; p=p*[-1 if mi else 1,1,1]; q=np.concatenate([[.1,.3,.1,.1]]+[[.30,s.h.SP[j]*.9,.45,.2] for j in range(1,5)]); return s.g_point(i,k,V,p+[0,.004,0],q,[1,2,3],[((-.7,-.15,-.7),(0,-1,.1)),((-.35,-.2,-.9),(-.2,-.95,.2)),((-.95,-.1,-.2),(0,-1,0))],'крышка')
    def g_slide(s,i,k,V):
        """кожух пистолета: сверху, за насечку сзади — ладонь сверху, пальцы справа, большой слева"""
        G,A=s.G,s.A; mi=i==1; P=np.concatenate([p for n,(p,_,_) in G.parts.items() if GROUP.get(n,'body')==k]); M=s.Mk(k); P=P@M[:3,:3].T+M[:3,3]; lo,hi=P.min(0),P.max(0); c=np.array([0,hi[1]-.004,hi[2]-.028]); setfield(G,s.pose,mi,extra=[(s.rs,np.eye(4))] if mi else ()); g=Grasp(s.h,V,S0,AW_L if mi else AW_R,wrap=(1.1,.4,1)); n_=lambda *a:nrm(np.array(a,float)); pt=A.J[3]+A.H0*.088+A.PN0*.026; best=None
        for j,(h,pn) in enumerate(((n_(-.95,-.05,-.3),n_(0,-1,.05)),(n_(-.7,.1,-.7),n_(-.2,-1,0)),(n_(-.8,-.45,-.3),n_(-.5,-.85,.1)))):
            H,q,b,d=g.run(frame(A,h,pn,c,pt),s.h0,prior=(.012,.01,.012),ang=.5,it=45,seed=j)
            if best is None or b<best[2]: best=(H,q,b,d,j)
        H,q,b,d,j=best; q=f32(q); G_.thumb(pp(f32(H[:3])),pp(q),.0012,None,0.,.4); s.log(f"{G.id} кожух {'ЛП'[1-i]}: {b:.1f} вход {d[1]:.1f} подуш {d[3]:.1f} рука {d[6]:.1f} №{j}"); return ortho(np.linalg.inv(self_m(M,mi))@H),q.astype(float)
    def log(s,t): s.lines=getattr(s,'lines',[])+[t]; print('   ',t,flush=True)
    # ---- игра
    def play(s,an):
        s.an=an; s.direct(an); D=s.scan(an); n=D['n']; C=s.contacts(an,D); s.D,s.CT=D,C; H=np.zeros((n,2,4,4)); Q=np.zeros((n,2,20)); W=np.zeros((n,2))
        for i in (0,1):
            mi=i==1; me=lambda M:MIR@M@MIR if mi else M; body=[me(D['Mb'][f]) for f in range(n)]; rest=('bolt' if s.G.id in PUMP and mi else 'body')
            def pose(part,X,f):
                """кисть, прикреплённая к детали, в кадре f (мир модели, руки)"""
                return body[f]@(np.eye(4) if part=='body' else me(D['part'][part][f]) if D['vis'][part][f] else me(s.M0[part]))@X
            r0=s.RR[i] if rest=='body' else np.linalg.inv(me(s.M0[rest]))@s.RR[i]; S=[[0,0,rest,r0,s.RQ[i],'rest']]
            for c in C:
                if c[0]!=i: continue
                if c[4]=='rest': S.append([c[1],c[2],rest,r0,s.RQ[i],'rest']); continue
                fr=min(n-1,c[2]); V=(s.Cl if mi else s.C)@body[fr]@me(s.iMb); X,q=s.grip(i,c[3],c[4],V); S.append([c[1],c[2],c[3],X,q,c[4]])
            S.append([n-1,n-1,rest,r0,s.RQ[i],'rest'])
            if s.chain and i==s.feeder() and an.startswith('reload_'):         # между частями рука у подсумка
                P0=s.pouch(i)
                if an in('reload_loop','reload_loop_2','reload_end'): S[0]=[0,0,'body',*P0,'rest']
                if an!='reload_end': S[-1]=[n-1,n-1,'body',*P0,'rest']
            if len(S)==2 and S[0][3] is S[1][3]: S=[[0,n-1,*S[0][2:]]]
            else:                                                             # из покоя уходит как можно позже, но не быстрее, чем может рука
                need=lambda a,b,fa,fb:np.clip(np.linalg.norm((pose(a[2],a[3],fa)@np.r_[s.pc,1])[:3]-(pose(b[2],b[3],fb)@np.r_[s.pc,1])[:3])/1.05+.10,.16,.55)*FPS
                if S[0][5]!='rest' or not (s.chain and i==s.feeder()) or an in('reload_intro','reload_intro_empty') or 1: S[0][1]=max(0,int(S[1][0]-need(S[0],S[1],0,S[1][0]))); S[-1][0]=min(n-1,int(np.ceil(S[-2][1]+need(S[-2],S[-1],S[-2][1],n-1))))
            for a,b in zip(S,S[1:]+[None]):
                for f in range(a[0],a[1]+1): H[f,i]=pose(a[2],a[3],f); Q[f,i]=a[4]; W[f,i]=1
                if b is None: break
                t0,t1=a[1],b[0]; m=max(1,t1-t0); pa,pb=pose(a[2],a[3],t0),pose(b[2],b[3],t1); dist=np.linalg.norm((pa-pb)[:3,3]); oa,ob=s.openq(a[4],a[5]),s.openq(b[4],b[5]); rel=np.array(s.A.POSE[1])+np.concatenate([[.10,0,.10,.10]]+[[.14+.03*j,0,.22+.03*j,.12] for j in range(4)]); 
                for f in range(t0+1,t1):
                    u=(f-t0)/m; w=ease(u); A_=pose(a[2],a[3],f); B_=pose(b[2],b[3],f); M=blend(ortho(A_),ortho(B_),w); bow=np.sin(np.pi*w)*min(.035,dist*.16); M[:3,3]+=np.array([.70,-.72,.10])*bow; H[f,i]=M   # дугой наружу-вниз, мимо пушки
                    dt=m/FPS; e1=min(.45,.11/dt); e2=max(.55,1-.13/dt)
                    for j in range(5): st=.018*j/dt; x=oa*1.; g1=sm(0,e1,u-st*.5); g2=sm(e2,1,u+.04-st*.5); mid=rel*(1-sm(.35,.8,u))+ob*sm(.35,.8,u) if m>8 else ob*sm(.2,.8,u)+oa*(1-sm(.2,.8,u)); z=slice(j*4,j*4+4); v=a[4][z]*(1-g1)+oa[z]*g1; k=sm(e1*.7,min(.6,e1*2.2),u); v=v*(1-k)+mid[z]*k; Q[f,i][z]=v*(1-g2)+b[4][z]*g2
            s.S=getattr(s,'S',{}); s.S[(an,i)]=S
            s.avoid(an,D,i,H,Q,W)
        return H,Q,W
    def feeder(s): return 0 if s.G.id=='spas' else 1
    def pouch(s,i):
        if not hasattr(s,'_p'):
            G=s.G; s.direct('reload_loop'); mi=i==1; Mb=ortho(G.M(G.bone['body'],G.pose('reload_loop',0))); s._p=(ortho(np.linalg.inv((s.Cl if mi else s.C)@self_m(Mb,mi))@frame(s.A,nrm(np.array([-.25,-.55,-.80])),nrm(np.array([-.85,-.1,.35])),np.array([.13,-.40,-.20]),s.pc)),np.concatenate([[.35,-.35,.30,.25],[.55,s.h.SP[1]*.8,.55,.25],[.60,0,.60,.25],[.75,s.h.SP[3]*.9,.85,.4],[.85,s.h.SP[4]*.9,.95,.45]]))
        return s._p
    def openq(s,q,kind):
        """пальцы чуть раскрыты перед захватом и после него"""
        o=np.array(q,float).reshape(5,4).copy(); k=.45; o[1:,0]=o[1:,0]*(1-k)-.10; o[1:,2]=o[1:,2]*(1-k*.8); o[1:,3]=o[1:,3]*(1-k); o[0]=o[0]*.45+np.array([-.10,.12,0,0]); return o.ravel()
    def avoid(s,an,D,i,H,Q,W):
        """перенос не сквозь пушку: точки кисти внутри деталей выталкивают её наружу, сдвиг плавный по времени"""
        n=len(H); mi=i==1; sh=np.zeros((n,3)); G=s.G; h=s.h
        for f in range(n):
            if W[f,i]: continue
            setfield(G,G.pose(an,D['T'][f]),mi,extra=[(s.rs,D['Mb'][f]@s.iMb)] if mi else ()); d0=np.zeros(h.n,np.float32); x=np.zeros(3)
            for _ in range(4):
                P=h.skin(H[f,i],Q[f,i])+f32(x); G_.sample(pp(f32(P)),h.n,pp(d0)); m=d0<-.003
                if m.sum()<4: break
                e=.004; g=np.zeros((m.sum(),3)); Pm=P[m]; a=np.zeros(len(Pm),np.float32); b=a.copy()
                for c in range(3): dv=np.zeros(3); dv[c]=e; G_.sample(pp(f32(Pm+dv)),len(Pm),pp(a)); G_.sample(pp(f32(Pm-dv)),len(Pm),pp(b)); g[:,c]=(a-b)/(2*e)
                g=g.mean(0)+np.array([.35,-.35,0]); g[1]=min(g[1],.15); g=nrm(g); x=x+g*min(.02,float(-d0.min())*.9)
            sh[f]=x
        if np.abs(sh).max()>1e-4:
            for a,b in clusters(W[:,i]<.5,0):
                q=sh[max(0,a-1):b+2].copy(); 
                for _ in range(6): q[1:-1]=np.maximum(np.abs(q[1:-1]),np.abs(q[:-2]*.25+q[1:-1]*.5+q[2:]*.25))*np.sign(q[:-2]*.25+q[1:-1]*.5+q[2:]*.25) if _<2 else q[:-2]*.25+q[1:-1]*.5+q[2:]*.25
                sh[a:b+1]=q[1 if a>0 else 0:][:b-a+1]
            for f in range(n): H[f,i][:3,3]+=sh[f]
    def F0hands(s,an,t,pose): return Film.hands(s.F,an,t,pose)
    def bind(s,R):
        """фильм с новой игрой: R — {анимация: (H,Q,W)}"""
        def fn(an,t,pose):
            o=[]
            if an not in R:
                Mb=ortho(s.G.M(s.G.bone['body'],pose)); return [(s.C@Mb@s.RR[0],s.RQ[0]),(s.Cl@MIR@Mb@MIR@s.RR[1],s.RQ[1])]
            H,Q,W=R[an]; x=np.clip(t*FPS,0,len(H)-1); a=int(min(x,len(H)-2)) if len(H)>1 else 0; w=x-a; b=min(a+1,len(H)-1)
            for i in (0,1): o.append(((s.C if i==0 else s.Cl)@(blend(ortho(H[a,i]),ortho(H[b,i]),w) if w>1e-3 else H[a,i]),Q[a,i]*(1-w)+Q[b,i]*w))
            return o
        use(s.F,s.A,fn)
def self_m(M,mi): return MIR@M@MIR if mi else M
def unique(G):
    """анимации без повторов: {первая: [все имена с теми же костями]}"""
    o={}; k={}
    for an,a in G.an.items():
        if an.startswith('static') or not a.get('bones'): continue
        key=json.dumps(a['bones'],sort_keys=True); 
        if key in k: o[k[key]].append(an)
        else: k[key]=an; o[an]=[an]
    return o
if __name__=='__main__':
    ids=[a for a in sys.argv[1:] if a[0]!='-'] or sorted(os.path.basename(p)[:-5] for p in __import__('glob').glob('/tmp/perf/*.rest')); gr=Grips(); arm=Arm('telnik'); want=next((a[3:].split(',') for a in sys.argv if a.startswith('-a=')),None)
    for g in ids:
        t=time.time(); s=Perf(g,grips=gr,arm=arm); R={}; U=unique(s.G)
        for an in want or list(U):
            if an not in s.G.an: continue
            R[an]=s.play(an); print(g,an,[('П' if c[0]==0 else 'Л',round(float(c[1])/FPS,2),round(float(c[2])/FPS,2),c[3],c[4]) for c in s.CT],flush=True)
        s.bind(R)
        if not want: pickle.dump((s.gr_,R,s.show,s.wrp,U),open(f'/tmp/perf/{g}.play','wb'))
        print(g,'готово',round(time.time()-t,1),'с',flush=True); out=[]
        for an in R:
            if not want and not (an.startswith('reload') or an=='bolt'): continue
            L=s.G.an[an]['animation_length']; m=int(next((a[3:] for a in sys.argv if a.startswith('-n=')),10)); im=[s.F.shot(an,L*(j+.5)/m,384,216) for j in range(m)]; [cv2.putText(x,f'{g} {an} {L*(j+.5)/m:.2f}',(5,14),0,.4,(255,255,255),1,cv2.LINE_AA) for j,x in enumerate(im)]; out+=[np.hstack(im[j:j+5]) for j in range(0,m,5)]
        cv2.imwrite(f'/tmp/play_{g}.jpg',np.vstack(out),[cv2.IMWRITE_JPEG_QUALITY,84])
