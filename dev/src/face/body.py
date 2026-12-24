"""Тело Зоны: человек MakeHuman в одежде (CC0) → пропорции персонажа игры, веса на 6 костей, кисти, закатанные рукава, запечённый свет.
python3 body.py [ид …] → pkg/assets/stalface/body/<ид>.bin, textures/body/<ид>.jpg, превью /tmp/bodies.jpg"""
import sys, json, struct; R='/home/claude/escape-from-zone-/dev/src/'; sys.path[:0]=[R+'guns/tools',R+'guns']
from face import *; import packview as pv
OUT=R+'face/pkg/assets/stalface/'; RIG=M+'rigs/'
SK=json.load(open(RIG+'default.mhskel')); WT=json.load(open(RIG+'default_weights.mhw'))['weights']; BN=SK['bones']; ORD=[]
def _o(n):
    if n in ORD or n is None: return
    _o(BN[n]['parent']); ORD.append(n)
for n in BN: _o(n)
IX={n:i for i,n in enumerate(ORD)}; W0=np.zeros((len(BV),len(ORD)),np.float32)
for n,l in WT.items():
    if l: a=np.array(l); W0[a[:,0].astype(int),IX[n]]=a[:,1]
W0/=np.maximum(W0.sum(1,keepdims=True),1e-6)
def rot(a,b):
    """поворот, переводящий направление a в b"""
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); v=np.cross(a,b); c=a@b; K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
def axis(ax,t): ax=np.asarray(ax,float); ax/=np.linalg.norm(ax); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def pose(V,curl=.25,thumb=.2):
    """руки и ноги вниз, локти и колени прямые, пальцы чуть согнуты; → матрицы костей (4×4) и суставы"""
    J=lambda n,e='head':V[SK['joints'][BN[n][e]]].mean(0); G=np.tile(np.eye(4),(len(ORD),1,1)); H={}
    def aim(n,q): H[n]=q                                         # абсолютный поворот кости
    for s,sg in (('L',1),('R',-1)):
        sh,el,wr=J('upperarm01.'+s),J('lowerarm01.'+s),J('wrist.'+s); up=rot(el-sh,np.array([sg*.05,-1,-.02])); fo=rot(wr-el,np.array([sg*.0,-1,.05]))
        for b in ('upperarm01.','upperarm02.'): aim(b+s,up)
        # кисть: ладонь к бедру, большой палец вперёд
        k=J('finger3-1.'+s)-wr; t=J('finger2-1.'+s)-J('finger5-1.'+s); A=np.stack([k/np.linalg.norm(k),np.cross(k,t)/np.linalg.norm(np.cross(k,t)),np.zeros(3)]); A[2]=np.cross(A[0],A[1]); d=np.array([0,-1,.06]); d/=np.linalg.norm(d); f=np.array([sg*-.18,0,1.]); n_=np.cross(d,f); n_/=np.linalg.norm(n_); B_=np.stack([d,n_,np.cross(d,n_)]); hd=B_.T@A
        aim('lowerarm01.'+s,fo); aim('lowerarm02.'+s,rot(np.array([0,-1.,0]),np.array([0,-1.,0]))@slerp(fo,hd@np.eye(3),.55)); aim('wrist.'+s,hd)
        pal=hd@np.cross(k,t); 
        for i in range(1,6):
            ax=hd@(J(f'finger5-1.{s}')-J(f'finger2-1.{s}')); ax=ax/np.linalg.norm(ax)*(1); acc=0
            for j in range(1,4):
                n=f'finger{i}-{j}.{s}'; d_=hd@(J(f'finger{i}-2.{s}')-J(f'finger{i}-1.{s}')); d_/=np.linalg.norm(d_); tg=d_*(.45 if i==1 else .25)+np.array([0,-1,.05])*(.55 if i==1 else .75); fx=rot(d_,tg); c=(thumb if i==1 else curl*(1+.12*i))*(1 if j<3 else .7); acc+=c; aim(n,axis(ax if i>1 else np.array([0,-1,0]),acc*(sg if i==1 else 1)*(-1 if i>1 else 1))@fx@hd)
        hp,kn,an=J('upperleg01.'+s),J('lowerleg01.'+s),J('foot.'+s); hp=J('upperleg02.'+s)
        for b in ('upperleg01.','upperleg02.'): aim(b+s,rot(kn-hp,np.array([sg*.035,-1,.0])))
        for b in ('lowerleg01.','lowerleg02.'): aim(b+s,rot(an-kn,np.array([sg*.0,-1,-.02])))
        aim('foot.'+s,np.eye(3))
    for n in ORD:
        p=BN[n]['parent']; Rp=G[IX[p]][:3,:3] if p else np.eye(3); q=H.get(n,Rp); h=J(n); o=(G[IX[p]]@np.r_[h,1])[:3] if p else h; m=np.eye(4); m[:3,:3]=q; m[:3,3]=o-q@h; G[IX[n]]=m
    return G,{n:(G[IX[n]]@np.r_[J(n),1])[:3] for n in ORD}
def slerp(A,B_,t):
    D=A.T@B_; a=np.arccos(np.clip((np.trace(D)-1)/2,-1,1)); 
    if a<1e-4: return A
    x=np.array([D[2,1]-D[1,2],D[0,2]-D[2,0],D[1,0]-D[0,1]])/(2*np.sin(a)); return A@axis(x,a*t)
def lbs(X,W,G): return np.einsum('ij,jkl,il->ik',W,G[:,:3,:],np.hstack([X,np.ones((len(X),1))]))
def cweights(p,V):
    """веса одежды — от точек тела, к которым она пристёгнута"""
    I=[];w=[];on=False
    for l in open(p):
        s=l.split()
        if not s or s[0][0]=='#': continue
        if s[0]=='verts': on=True
        elif on and s[0].lstrip('-').isdigit(): q=[int(s[0])]*3 if len(s)==1 else [int(a) for a in s[:3]]; I.append(q); w.append((1,0,0) if len(s)==1 else [max(float(a),0) for a in s[3:6]])
        elif on and s[0]=='delete_verts': break
    w=np.array(w); w/=np.maximum(w.sum(1,keepdims=True),1e-6); r=(W0[np.array(I)]*w[:,:,None]).sum(1); return r/np.maximum(r.sum(1,keepdims=True),1e-6)
# ------------------------------------------------------------------ пропорции игры: точки 1/16 блока, y вниз, перед — −z
MB=np.zeros((len(ORD),6),np.float32)                              # кость MakeHuman → кости игры: 0 голова 1 торс 2/3 правая/левая рука 4/5 правая/левая нога
for n in ORD:
    s=2 if n.endswith('.R') else 3 if n.endswith('.L') else 0; r=np.zeros(6)
    if n.startswith(('upperarm','lowerarm','wrist','metacarpal','finger')): r[s]=1
    elif n.startswith('shoulder'): r[s]=.3; r[1]=.7
    elif n.startswith('upperleg01'): r[s+2]=.55; r[1]=.45
    elif n.startswith(('upperleg','lowerleg','foot','toe')): r[s+2]=1
    else: r[1]=1
    MB[IX[n]]=r
WS=IX['wrist.L'],IX['wrist.R']; HAND=np.array([n.startswith(('wrist','metacarpal','finger')) for n in ORD]); FAR=np.array([n.startswith('finger') and n[8]!='1' for n in ORD]); TIP=np.array([n.startswith('finger') and n[8]=='3' for n in ORD]); F1=np.array([n.startswith('finger') and n[8]=='1' for n in ORD]); FORE=np.array([n.startswith('lowerarm') for n in ORD])
def tomc(X,W):
    """поза → точки игры; W — веса 163 костей"""
    w=W@MB; x,y,z=X.T; o=np.zeros_like(X)
    yb=np.interp(-y,[-7.6,-6.5,-.35,.6],[-2.1,0,11.2,12.7]); xb=x*np.interp(y,[-.5,1.2,2.6,4.4,5.8],[2.0,1.95,1.98,2.12,2.18]); zb=-(z-.22)*np.interp(y,[0,1.5,3,5],[1.95,1.92,1.98,1.92])
    o+=w[:,1:2]*np.stack([xb,yb,zb],1)
    ya=np.interp(-y,[-7.2,-5.82,-3.28,-.65,1.2],[-.9,1.5,6.6,11.2,14.6])
    for b,sg in ((2,-1),(3,1)):
        c=np.interp(y,[-.4,.65,1.2,3.3,5.2],[1.8,1.8,1.95,1.97,1.95]); o+=w[:,b:b+1]*np.stack([sg*4.9+(x-sg*2.03)*c,ya,-(z-.24)*c],1)
    yl=np.interp(-y,[-1.6,-.35,3.14,7.5,8.35],[9.3,11.2,18.6,24.35,25.8])
    for b,sg in ((4,-1),(5,1)):
        c=np.interp(y,[-8,-7,-3,0],[1.85,1.95,2.0,2.0]); o+=w[:,b:b+1]*np.stack([sg*1.98+(x-sg*1.02)*c,yl,-(z-.15)*c],1)
    return o,w
AW,AH=1024,2048; BOX=dict(cloth=(0,0,1024,1024),shoe=(2,1026,1020,764),shoe1=(2,1794,508,250),shoe2=(514,1794,506,250)); KN=((2300,1024),(480,512),(120,256)); HUV=(.35,.775,.84,.985)
# общая кожа (arm.py → human/skin.jpg): кисть, предплечье, шея; левая сторона — зеркало правой
SZ=2048; BH=(8,8,2032,1200); BF_=(8,1224,1240,816); BC=(1264,1224,776,816); HL,HH=np.array([.361408,.803171]),np.array([.554137,.988461]); AL,AH_=np.array([.009208,.111074]),np.array([.200787,.257439]); NL,NH=np.array([.255,.060]),np.array([.505,.322])
CUFF=dict(half=((8,1407.8),(107.2,1731.1)),rubber=((8,1361.7),(332,1784.5))); GH,GC=(6,6,1012,600),(6,616,1012,400)
def reg(uv,lo,hi,b): return (np.array(b[:2])+(uv-lo)/(hi-lo)*np.array(b[2:]))/SZ
def skinuv(F,left=False,neck=False):
    u=BT[F[:,:,1]].copy(); u[:,:,1]=1-u[:,:,1]
    if neck: return reg(u,NL,NH,BC)
    h=u[:,:,1].mean(1)>.79
    if left: u[:,:,0]=np.where(h[:,None],1.12441,.76106)-u[:,:,0]
    return np.where(h[:,None,None],reg(u,HL,HH,BH),reg(u,AL,AH_,BF_))
def gloveuv(u,kind):
    u=u*SZ; h=u[:,:,1].mean(1)<BH[1]+BH[3]+8; a=(u-BH[:2])/BH[2:]*GH[2:]+GH[:2]; lo,hi=map(np.array,CUFF['rubber' if kind=='rubber' else 'half']); q=(u-lo)/(hi-lo)*GC[2:]+GC[:2]; return np.where(h[:,None,None],a,q)/1024
def region(k,uv): x,y,w,h=BOX[k]; return np.stack([(x+uv[...,0]*w)/AW,(y+uv[...,1]*h)/AH],-1)
def recolor(T,Q,m,op,seed):
    """op: цвет '#…' / ('stripes',a,b,шаг) / ('camo',вид); складки остаются"""
    if op is None: return T
    g=T.mean(1); med=np.median(g[m]); L_=np.clip(g/max(med,8),.25,2.2)[:,None]
    if isinstance(op,str): c=np.atleast_2d(HX(op))
    elif op[0]=='stripes': L_=L_**.25; c=np.where((np.sin(Q[:,1]*2*np.pi/op[3])>.0)[:,None],HX(op[1]),HX(op[2]))
    elif op[0]=='plaid': k=np.where(Q[:,2]>0,1,-1); a=(np.sin(Q[:,1]*2*np.pi/op[4])>.1)*1.; b=(np.sin((np.abs(Q[:,0])*.8+Q[:,2]*.6)*2*np.pi/op[4])>.1)*1.; ln=((np.abs(np.sin(Q[:,1]*np.pi/op[4]+.9))<.09)|(np.abs(np.sin((np.abs(Q[:,0])*.8+Q[:,2]*.6)*np.pi/op[4]+.9))<.09))*1.; L_=L_**.35; m_=((a+b)/2)[:,None]; c=HX(op[1])*(1-m_)+HX(op[2])*m_; c=c*(1-.32*ln[:,None])+HX(op[3])*.32*ln[:,None]
    else: from build import camo; c=camo(Q*.16,op[1],seed)*.9
    return np.where(m[:,None],c*L_**.85,T)
HX=lambda h:np.array([int(h[i:i+2],16) for i in (5,3,1)],np.float32)
def comps(X,F):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    a=np.r_[F[:,0,0],F[:,1,0],F[:,2,0]]; b=np.r_[F[:,1,0],F[:,2,0],F[:,3,0]]; _,l=cc(coo_matrix((np.ones(len(a)),(a,b)),(len(X),)*2),False); lf=l[F[:,0,0]]; o=np.argsort(-np.bincount(lf)); r=np.zeros(l.max()+1,int); r[o]=np.arange(len(o)); return r[lf]
def make(id,S,curl,thumb=.2,geo=False):
    V=body({'macrodetails/caucasian-male-young':1,'macrodetails/universal-male-young-maxmuscle-averageweight':.45,**S.get('body',{})}); G,J=pose(V,curl,thumb); n=S['cloth']; p=A+f'clothes/male_{n}/male_{n}.mhclo'; parts=[]
    X,t,F=cloth(p,V); W=cweights(p,V); c=comps(X,F); uvc=t.copy(); uvc[:,1]=1-uvc[:,1]
    if n=='casualsuit01': u=uvc[F[:,:,1]].mean(1); c=np.where((u[:,0]>.36)&(u[:,0]<.71),1,np.where((u[:,1]<.31)&(u[:,0]<.36)|(u[:,1]<.2)&(u[:,0]>.71),9,0)); keep=c!=9; F,c=F[keep],c[keep]
    fw=W[F[:,:,0]].mean(1); cut=S.get('cut')
    Xp=lbs(X,W,G)
    if cut:
        av=(W@MB)[:,2:4].sum(1)>.5; k=~((av[F[:,:,0]]&(Xp[F[:,:,0]][:,:,1]<cut)).all(1)); F,c=F[k],c[k]; ed=av&(Xp[:,1]<cut); Xp[ed,1]=cut-.02*np.sin(Xp[ed,0]*9); z=np.where(av,ss(cut+.62,cut+.50,Xp[:,1])*.10,0); cx=np.where(X[:,0]>0,1,-1)*2.03; Xp[:,0]=cx+(Xp[:,0]-cx)*(1+z); Xp[:,2]=.22+(Xp[:,2]-.22)*(1+z)
    Q,w=tomc(Xp,W); parts.append(['cloth',Q,region('cloth',uvc),F,w,c,X])
    if n in('casualsuit04','worksuit01'):                          # футболка: рукав по руке, а не фонариком
        q_=parts[0][1]
        for sg in (-1,1):
            c_=np.array([sg*4.75,0.]); aw=w[:,3 if sg>0 else 2]; r=np.hypot(q_[:,0]-c_[0],q_[:,2]-c_[1]); lim=np.interp(q_[:,1],[-1,0,1.2,3,5.5],[1.25,1.45,1.62,1.66,1.78]); k=np.where((aw>.35)&(r>lim)&((q_[:,0]-c_[0])*sg>-.9),(lim+(r-lim)*.12)/np.maximum(r,1e-3),1); q_[:,0]=c_[0]+(q_[:,0]-c_[0])*k; q_[:,2]=c_[1]+(q_[:,2]-c_[1])*k; z=(aw>.2)&(q_[:,1]<.75); q_[z,1]=.75-(.75-q_[z,1])*.55
    kd_=S.get('kit','work'); parts[0][1]=tuck(parts[0][1],w,kd_)
    KI=[]
    for l_ in range(1 if geo else 3):
        KX,ki=kitof(S,kd_,l_); KI.append(ki)
        for sg in (1,-1):
            q=KX[:,:3]*[sg,1,1]; u=KX[:,3:5].copy(); f=np.arange(len(q)).reshape(-1,3)[:,[0,1,2] if sg>0 else [0,2,1]]; f=f[pair(np.unique(np.round(np.hstack([q,u]),4),axis=0,return_inverse=True)[1].ravel()[f])] if 0 else pairs(q,u,f); F=np.stack([f,f],-1); wk=np.zeros((len(q),6),np.float32); wk[:,5 if sg>0 else 4]=1; parts.append(['kit'+str(l_),q,region('shoe'+(str(l_) if l_ else ''),u),F,wk,np.zeros(len(F),int),q])
    # --- кожа (общая картинка): кисти, предплечья (если рукава короткие), шея у ворота; перчатки — отдельной оболочкой
    Yp=lbs(V,W0,G); fw=W0[BF[:,:,0]].mean(1); cy=Yp[BF[:,:,0]].mean(1); sm=(fw@MB); arm=sm[:,2:4].sum(1)>.5; hand=fw[:,HAND].sum(1)>.35; q=arm&(cy[:,1]<(cut+.45 if cut else S.get('arm',1.25))); neck=(~arm)&(cy[:,1]>4.6)&(cy[:,1]<6.9)&(cy[:,2]>.1)&(np.abs(cy[:,0])<1.1)
    CF=parts[0]; cz=lbs(X_,W_,G) if 0 else Xp; fr=CF[3][:,:,0]; mid=cz[fr].mean(1); from scipy.spatial import cKDTree; m=(mid[:,2]>-.2)&(mid[:,1]>3.8); t2=cKDTree(mid[m][:,:2]); d,ii=t2.query(cy[neck][:,:2],3); deep=(d[:,2]<.16)&(mid[m][ii][:,:,2].min(1)>cy[neck][:,2]+.10); neck[np.where(neck)[0][deep]]=False       # под рубашкой не рисуем
    nv=np.unique(BF[neck][:,:,0]); d,ii=t2.query(Yp[nv][:,:2],2); z=ss(.42,.18,d[:,1])*np.clip((Yp[nv][:,2]-mid[m][ii][:,:,2].min(1)+.16)/.16,0,1.6); Yp[nv,2]-=z*.15; Yp[nv,0]*=1-z*.05       # у края ворота кожа уходит под ткань
    glove=S.get('glove'); kd=None if not glove else 'rubber' if S.get('rubber') else 'full' if S.get('full') else 'half'; Vn=normals(Yp,BF); lt=fw[:,[IX[n] for n in ORD if n.endswith('.L')]].sum(1)>.5; bare=q.copy(); gl=np.zeros(len(BF),bool)
    if glove:
        wy=J['wrist.L'][1]; up_=cy[:,1]-wy; far_=fw[:,FAR].sum(1)>.5; tip=fw[:,TIP].sum(1)>.5; hm=arm&(up_<(1.15 if kd=='rubber' else .34)); gl=hm if kd!='half' else hm&~(far_&~(sm[:,2:4].sum(1)<0))
        thumb=np.array([n.startswith('finger1') for n in ORD]); th=fw[:,thumb].sum(1)>.5
        if kd=='half': gl=hm&~np.where(th,tip,far_)
        bare=q&~gl if not S.get('holes') else q
    F=BF[bare|neck]; nk=neck[bare|neck]; U=np.where(nk[:,None,None],skinuv(F,neck=True),np.where(lt[bare|neck][:,None,None],skinuv(F,True),skinuv(F))); F=F.copy(); F[:,:,1]=np.arange(len(F)*4).reshape(-1,4); Q,w=tomc(Yp,W0); parts.append(['skin',Q,U.reshape(-1,2),F,w,np.zeros(len(F),int),V])
    if glove:
        F=BF[gl]; U=np.where(lt[gl][:,None,None],skinuv(F,True),skinuv(F)); U=gloveuv(U,kd); F=F.copy(); F[:,:,1]=np.arange(len(F)*4).reshape(-1,4); g=.016+(.05*ss(.35,1.1,Yp[:,1]-wy) if kd=='rubber' else .012*ss(0,.2,Yp[:,1]-wy)); Q,w=tomc(Yp+Vn*(g[:,None] if np.ndim(g) else g),W0); parts.append(['glove',Q,U.reshape(-1,2),F,w,np.zeros(len(F),int),V])
    if S.get('puff'):                                             # костюм химзащиты: толще и глаже, складки раздуты
        k,Q,U,F,w,c,X0=parts[0]; N=normals(Q,F); n_=len(Q); from scipy.sparse import coo_matrix; e=np.vstack([F[:,[a,b],0] for a,b in((0,1),(1,2),(2,3),(3,0))]); e=np.vstack([e,e[:,::-1]]); A_m=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n_,n_)).tocsr(); dg=np.maximum(np.asarray(A_m.sum(1)),1); q=Q.copy()
        for _ in range(8): q=q*.4+(A_m@q)/dg*.6
        z=ss(23.5,20,Q[:,1])[:,None]; parts[0][1]=Q*(1-z*.75)+q*z*.75+N*(S['puff']*(.5+.5*z))
    if geo: return parts
    # --- картинка
    im=np.zeros((AH*AW,3),np.float32); mask=np.zeros(AH*AW,bool); Pt=np.zeros((AH*AW,3),np.float32); Nt=Pt.copy(); allT=[]; info=[]
    for k,Q,U,F,w,c,X0 in parts:
        T=tri(F); cc_=np.r_[c,c]; N=normals(Q,F); allT.append(Q[T[:,:,0]].reshape(-1,9))
        if k not in('cloth','shoe'): continue
        i,b=uvr(U[T[:,:,1]].reshape(-1,6),AW,AH); m=i>=0; ww=np.hstack([1-b[m].sum(1,keepdims=True),b[m]])[:,:,None]; j=i[m]; Pt[m]=(Q[T[j][:,:,0]]*ww).sum(1); nn=(N[T[j][:,:,0]]*ww).sum(1); Nt[m]=nn/np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-6); mask|=m; yy,xx=np.divmod(np.where(m)[0],AW); src=(X0[T[j][:,:,0]]*ww).sum(1); info.append((k,m,cc_[j],xx,yy,src,None))
    D=np.zeros(AH*AW,np.float32)
    for k,m,c,xx,yy,src,g in info:
        q=Pt[m]
        if k=='cloth':
            t=tex(f'outfit_male_{n}.jpg').astype(np.float32)
            if n in('casualsuit02','casualsuit04'): hsv=cv2.cvtColor((t/255).astype(np.float32),cv2.COLOR_BGR2HSV); bad=((hsv[...,0]<60)|(hsv[...,1]<.42)); H2=np.zeros(bad.shape,bool); H2[:830,:]=1; bad=cv2.dilate((bad&H2).astype(np.uint8),np.ones((9,9))); s4=cv2.resize(t,(1024,1024),interpolation=cv2.INTER_AREA).astype(np.uint8); t=cv2.inpaint(s4,cv2.resize(bad,(1024,1024),interpolation=cv2.INTER_NEAREST),7,cv2.INPAINT_TELEA).astype(np.float32)
            T=bil(t,(xx+.5)/1024,(yy+.5)/1024); 
            for z,op in enumerate(S['ops']): T=recolor(T,src,c==z,op,z+S['seed'])
        elif k=='shoe':
            t=tex('outfit_shoes01.jpg').astype(np.float32); x,y,w_,h_=BOX['shoe']; T=bil(t,(xx+.5-x)/w_,(yy+.5-y)/h_); sock=((xx-x)/w_>.82)&((yy-y)/h_<.28); L_=np.clip(T.mean(1)/np.where(sock,150,95),.3,1.8)[:,None]; T=HX(S.get('boot','#3a2f26'))*L_
        im[m]=T
    if S.get('band') or S.get('rubber') or S.get('pads'):
        for k,m,c,xx,yy,src,g in info:
            if k!='cloth': continue
            q=Pt[m]; T=im[m]
            if S.get('band'): a=(q[:,0]>3.4)&(np.abs(q[:,1]-4.9)<.62); e=np.clip(T.mean(1,keepdims=True)/max(np.median(T.mean(1)),8),.5,1.6); T=np.where(a[:,None],HX(S['band'])*e,T); a2=(q[:,0]>3.4)&(np.abs(np.abs(q[:,1]-4.9)-.62)<.07); T[a2]*=.45
            if S.get('rubber'): n=vn(q,1.1,S['seed']+5,3)[:,None]; T=T*.35+HX(S['rubber'])*(.62+.7*n)*.65; zip_=(np.abs(q[:,0])<.10)&(q[:,1]<11)&(q[:,2]<0); T[zip_]=HX('#2a2b2a')*(.7+.6*(np.sin(q[zip_][:,1:2]*22)>0)); ln=np.zeros(len(q),bool)
            if S.get('rubber'):
                for y0 in (2.0,11.4): ln|=np.abs(q[:,1]-y0)<.09
                T[ln]*=.55
            im[m]=T
    for k,m,c,xx,yy,src,g in info:
        if k=='cloth' and not S.get('puff'): im[m]*=folds(Pt[m],S)[:,None]
    # грязь и свет
    M_=mask; q=Pt[M_]; dirt=np.clip((vn(q,.32,S['seed'],4)-.47)*4,0,1)*np.interp(q[:,1],[0,14,20,24],[.18,.25,.5,.75])*(1-D[M_]*.6); C=im[M_]; C=C*(1-dirt[:,None])+HX('#6a5c48')*np.clip(C.mean(1,keepdims=True)/90,.5,1.2)*dirt[:,None]; C*=(.90+.2*vn(q,5.5,3,3))[:,None]
    Tt=np.concatenate(allT)*np.tile([1,-1,-1],3); cc0=np.tile(np.array([0,-12,0]),3); Pn=q*[1,-1,-1]; Nn=Nt[M_]*[1,-1,-1]; o,_=sky((Tt-cc0).astype(np.float32),Pn-np.array([0,-12,0]),Nn,dome(170),900,18.5,.12); o=np.clip(o/np.percentile(o,96),0,1.1); k=.62; C*=np.power((1-k)+k*o[:,None],np.array([1.08,1.02,.92]))*S.get('gain',1.12)
    pic=np.zeros((AH*AW,3),np.float32); pic[M_]=np.clip(C,0,255); pic=spread(pic.reshape(AH,AW,3),M_.reshape(AH,AW)); pic[1024:]=0; [pic.__setitem__((slice(y_,y_+h_),slice(x_,x_+w_)),cv2.resize(ki,(w_,h_),interpolation=cv2.INTER_AREA).astype(np.float32)) for ki,(x_,y_,w_,h_) in zip(KI,(BOX['shoe'],BOX['shoe1'],BOX['shoe2']))]; return parts,pic,G
def tuck(Q,w,kd):
    """штанины: заправлены в высокие берцы и напущены над ними или лежат на ботинке"""
    Q=Q.copy(); leg=w[:,4:].sum(1)>.6; top=dict(work=21.75).get(kd,19.95)
    for sg in (-1,1):
        m=leg&(Q[:,0]*sg>0); y=Q[m][:,1]; cx=sg*np.interp(y,[12,19,20,24],[1.75,2.12,2.2,2.12]); cz=np.interp(y,[12,18,20,24],[-.45,-.2,.28,.2]); k=1.+.05*ss(13.,16.5,y)
        if kd=='work': k=k+.10*np.exp(-((y-21.2)/1.3)**2); 
        else: k=k+.20*np.exp(-((y-19.0)/.85)**2); k=np.where(y>top-.25,.94-.34*ss(top-.2,top+.7,y),k)
        Q[m,0]=cx+(Q[m][:,0]-cx)*k; Q[m,2]=cz+(Q[m][:,2]-cz)*k
        if kd!='work': z=y>top+.9; j=np.where(m)[0][z]; Q[j,1]=top+.9+(Q[j,1]-top-.9)*.35
    return Q
def folds(q,S):
    """складки ткани: у щиколоток гармошкой, под коленом и в паху — косые, на сгибе локтя — поперечные; свет сверху"""
    s_=S['seed']
    def h(p):
        ax=np.abs(p[:,0]); rg=lambda f,o,sd:1-np.abs(2*vn(p*np.array(f)+o,1.,s_+sd,3)-1)
        a=ss(16.8,18.6,p[:,1])*(ax<4.4)*1.; knee=np.exp(-((p[:,1]-18.0)/1.7)**2)*ss(-.6,.6,p[:,2]+.0)*.9; hip=np.exp(-((p[:,1]-13.6)/1.7)**2)*(p[:,1]>11.6); arm=(ax>3.6)*np.exp(-((p[:,1]-6.8)/1.5)**2); up=(ax>3.6)*np.exp(-((p[:,1]-3.6)/2.2)**2)*.5; waist=(ax<4.2)*np.exp(-((p[:,1]-10.0)/1.6)**2)*.55; allp=.16*(p[:,1]>11.5)
        th=p.copy(); th[:,1]=p[:,1]+.9*ax*np.sign(p[:,2]+.01)*-1; d=1-np.abs(2*vn(th*np.array([.35,1.25,.35]),1.,s_+9,3)-1)
        return a*rg((.45,1.9,.45),3.,1)+knee*rg((.5,1.6,.5),7.,2)+hip*d*1.1+(arm+up)*rg((.6,1.5,.6),11.,3)+waist*rg((.6,1.1,.6),17.,4)+allp*rg((.4,.7,.4),23.,5)
    e=.13; g=(h(q+np.array([0,e,0]))-h(q-np.array([0,e,0])))/(2*e); gx=(h(q+np.array([e,0,0]))-h(q-np.array([e,0,0])))/(2*e); v=h(q); return np.clip(1+.62*np.tanh(g*.85)*.62+.12*np.tanh(gx)-.10*(.5-np.clip(v,0,1))*0,.55,1.4)
KITS={}
def pairs(q,u,f):
    """треугольники супа → четвёрки номеров вершин супа (по общему ребру)"""
    ix=np.unique(np.round(np.hstack([q,u]),4),axis=0,return_inverse=True)[1].ravel(); r=np.zeros(ix.max()+1,int); r[ix[f.ravel()]]=f.ravel(); return r[pair(ix[f])]
def kitof(S,kd,l):
    """берцы, карманы и наколенники в цвете этого костюма"""
    import kit; op=S['ops'][1]; op=op if op is not None else '#4a4f58'
    def pocket(P):
        X=P/np.array([1.95,1.7,1.95]); n=len(P)
        if isinstance(op,str): return np.tile(HX(op),(n,1))
        from build import camo; return camo(X*.16*[1,-1,-1],op[1],S['seed']+1)*.9
    col=S.get('boot','#2f2822'); X,im=kit.make(kd,KN[l][1],dict(boot=col,gum=S.get('boot','#232524')),pocket,S['seed'],KN[l][0]+(300 if kd=='army' and l==0 else 0)); return X,im.astype(np.uint8)
def soupmc(parts):
    """→ [n*4: место, uv, нормаль], [n*4: вес×6], [n*4: кожа]"""
    Vs=[];Ws=[];K=[]
    for k,Q,U,F,w,c,_ in parts: N=normals(Q,F); v=F[:,:,0].ravel(); Vs.append(np.hstack([Q[v],U[F[:,:,1].ravel()],N[v]])); Ws.append(w[v]); K.append(np.full(len(v),{'skin':1,'glove':2,'kit0':3,'kit1':4,'kit2':5}.get(k,0)))
    return np.vstack(Vs).astype(np.float32),np.vstack(Ws).astype(np.float32),np.concatenate(K)
S0_=dict
OUTF=dict(
 olive=S0_(kit='field',seed=1,cloth='casualsuit05',ops=['#50533c','#625c49','#38393a','#38393a'],glove='#2c2a28',holes=1,boot='#3a3027'),
 denim=S0_(kit='work',seed=2,cloth='casualsuit01',ops=['#55606b',None],cut=3.1,boot='#4a3423'),
 bandit=S0_(kit='work',seed=3,cloth='casualsuit05',ops=['#2b2a2b','#2a2c31',('stripes','#b9bcbc','#2a3550',.42),('stripes','#b9bcbc','#2a3550',.42)],glove='#231f1e',boot='#26221f'),
 worker=S0_(kit='rubber',seed=4,cloth='worksuit01',ops=['#46505c','#8b8b84'],arm=5.0,boot='#40332a'),
 sweater=S0_(kit='high',seed=5,cloth='casualsuit02',ops=['#43463c','#565040'],glove='#3b3327',holes=1,boot='#33291f'),
 brown=S0_(kit='work',seed=6,cloth='casualsuit05',ops=['#564433','#4a5058','#484a3c','#484a3c'],boot='#3d2b1d'),
 camo=S0_(kit='army',seed=7,cloth='casualsuit05',ops=[('camo','multi'),('camo','multi'),'#3f4234','#3f4234'],glove='#3a392c',boot='#2f2923'),
 plaid=S0_(kit='work',seed=8,cloth='casualsuit03',ops=[('plaid','#5c3430','#262322','#857a68',.55),'#4e5257'],cut=3.1,glove='#2b2725',boot='#3a2d22'),
 navy=S0_(kit='field',seed=9,cloth='casualsuit05',ops=['#2d3138','#2c2f35','#4c4f50','#4c4f50'],glove='#1f2023',boot='#222222'),
 telnik=S0_(kit='high',seed=10,cloth='casualsuit04',ops=['#55583f',('stripes','#b4b7b5','#2b3853',.42)],arm=5.0,glove='#2e2b25',boot='#2d261f'))
# костюмы группировок: та же форма, что у camo; geo — чья сетка
_c=lambda seed,a,b=None,**k:S0_(**{**dict(kit='army',seed=seed,cloth='casualsuit05',ops=[a,a,b or '#3a3b38',b or '#3a3b38'],glove='#26262a',boot='#262220',geo='camo'),**k})
OUTF.update(duty=_c(21,('camo','urban'),'#2a2a2c',band='#8c2a22',gain=.82,full=1),black=_c(22,'#2c2e32','#232427',full=1,boot='#1c1c1e'),snow=_c(23,('camo','snow'),'#6d716f',glove='#4a4d4c',full=1,boot='#3a3835'),digital=_c(24,('camo','digital'),'#454a36',glove='#33352a'),
 guard=_c(25,'#435060','#2f3740'),tan=_c(26,'#857452','#5c523c',glove='#4a4032',boot='#4a3826'),green=_c(27,'#4a5539','#3a4230',glove='#2f3227'),birch=_c(28,('camo','birch'),'#55573c',glove='#3a3828'),
 chem=S0_(kit='rubber',seed=30,cloth='casualsuit05',ops=['#4c573a','#4c573a','#4c573a','#4c573a'],glove='#1f2021',full=1,boot='#1c1c1c',puff=.24,rubber='#56623f'))
for _n,_col in dict(chem_orange='#c0642a',chem_green='#6d7d3a',chem_blue='#4a7c99',chem_grey='#6a6e60',chem_tan='#9a8860',chem_dark='#3f4a35').items(): OUTF[_n]={**OUTF['chem'],'ops':[_col]*4,'rubber':_col,'geo':'chem'}
def pair(D):
    """треугольники → четырёхугольники по общему ребру (вдвое меньше вершин), остаток — вырожденные"""
    D=np.asarray(D); E={}; used=np.zeros(len(D),bool); out=[]
    for k,(a,b,c) in enumerate(D):
        for e,o in (((a,b),c),((b,c),a),((c,a),b)): E.setdefault((e[0],e[1]),[]).append((k,o))
    for k,(a,b,c) in enumerate(D):
        if used[k]: continue
        used[k]=True; hit=None
        for x,y,z in ((a,b,c),(b,c,a),(c,a,b)):
            for q,o in E.get((y,x),()):
                if not used[q]: hit=(z,x,o,y); used[q]=True; break
            if hit: break
        out.append(hit or (a,b,c,c))
    return np.array(out)
def lodw(R_,n,err):
    """строки [место3 uv2 нормаль3 веса6 кожа1], тройками → не больше n треугольников; → четвёрки строк"""
    from meshoptimizer.simplifier import lib; z,v_=ctypes.c_size_t,ctypes.c_void_p; f=lib.meshopt_simplifyWithAttributes; f.restype=z; f.argtypes=[v_,v_,z,v_,z,z,v_,z,v_,z,v_,z,ctypes.c_float,ctypes.c_uint,v_]
    u,ix=np.unique(np.round(R_,4),axis=0,return_inverse=True); ix=ix.ravel().astype(np.uint32); u=np.ascontiguousarray(u,np.float32); P=np.ascontiguousarray(u[:,:3]); A_=np.ascontiguousarray(u[:,3:8]); w=np.array([9,9,.5,.5,.5],np.float32); d=np.zeros_like(ix); k=f(d.ctypes.data,ix.ctypes.data,len(ix),P.ctypes.data,len(P),12,A_.ctypes.data,20,w.ctypes.data,5,None,min(n*3,len(ix)),err,0,None); q=pair(d[:k].reshape(-1,3)); return u[q.ravel()]
def grab(P,P2):
    d={}; [d.setdefault(a[0],[]).append(a) for a in P2]; return np.vstack([soupmc([d[a[0]].pop(0)])[0][:,:3]-soupmc([a])[0][:,:3] for a in P])
def export_body(id,P,im,P2):
    if P2 is None: cv2.imwrite(OUT+f'textures/body/{id}.jpg',im.astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,86]); return
    X,W,K=soupmc(P); P2=P2+[p_ for p_ in P if p_[0] in('kit1','kit2')]; gr=(np.vstack([soupmc([a_])[0][:,:3]-soupmc([b_])[0][:,:3] for a_,b_ in zip(sorted(P2,key=lambda z:ORDP.index(z[0])),sorted(P,key=lambda z:ORDP.index(z[0])))]) if 0 else grab(P,P2))*((K==1)|(K==2))[:,None]; KQ=np.hstack([X,W,K[:,None],gr]).reshape(-1,4,18); R_=np.hstack([X,W,K[:,None],gr]).reshape(-1,4,18)[:,[0,1,2,0,2,3]].reshape(-1,18); ar=np.linalg.norm(np.cross(R_[1::3,:3]-R_[::3,:3],R_[2::3,:3]-R_[::3,:3]),axis=1)>1e-5; R_=R_.reshape(-1,3,18)[ar].reshape(-1,18); f=open(OUT+f'body/{id}.bin','wb'); f.write(struct.pack('>ii',0x53544234,3)); pr=[]
    for n,e in ((4200,.01),(1500,.04),(420,.3)):
        q=lodw(R_[R_[:,14]<.5],{4200:3000,1500:1000,420:277}[n],e); q=np.vstack([q,KQ[KQ[:,0,14]=={4200:3,1500:4,420:5}[n]].reshape(-1,18)]); ns=(R_[:,14]==1).sum()//3; ng=(R_[:,14]==2).sum()//3; bud=(2600,int(n*.32),int(n*.30))[(4200,1500,420).index(n)]; z=[lodw(R_[R_[:,14]==k],int(bud*c_/max(ns+ng,1)),(.004,.02,.3)[(4200,1500,420).index(n)]) if c_ else np.zeros((0,18),np.float32) for k,c_ in ((1,ns),(2,ng))]; f.write(struct.pack('>iii',len(q),len(z[0]),len(z[1]))); pr.append((len(q)//4,len(z[0])//4,len(z[1])//4))
        for D in [q]+z:
            w=D[:,8:14]; o=np.argsort(-w,1); b0,b1=o[:,0],o[:,1]; a,b=w[np.arange(len(w)),b0],w[np.arange(len(w)),b1]; s_=np.maximum(a+b,1e-6); V=D[:,:8].copy(); V[:,:3]/=16; f.write(np.hstack([V,b0[:,None],b1[:,None],(a/s_)[:,None],D[:,15:18]/16]).astype('>f4').tobytes())
    f.close(); cv2.imwrite(OUT+f'textures/body/{id}.jpg',im.astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,89]); print(id,pr,os.path.getsize(OUT+f'body/{id}.bin')>>10,os.path.getsize(OUT+f'textures/body/{id}.jpg')>>10)
if __name__=='__main__':
    sys.path.insert(0,R+'armor'); os.makedirs(OUT+'body',exist_ok=True); os.makedirs(OUT+'textures/body',exist_ok=True); ids=sys.argv[1:] or list(OUTF); rows=[]
    sk=cv2.imread(OUT+'human/skin.jpg'); base=np.median(sk[300:1000,400:1500].reshape(-1,3),0)
    for id in ids:
        P,im,_=make(id,OUTF[id],.35); export_body(id,P,im,None if 'geo' in OUTF[id] else make(id,OUTF[id],.92,.55,True)); S=OUTF[id]; at=np.zeros((AH+1024+512,1024,3),np.uint8); at[:AH]=im; at[AH:AH+1024]=cv2.resize(sk,(1024,1024),interpolation=cv2.INTER_AREA); gk='rubber' if S.get('rubber') else 'full' if S.get('full') else 'half'; at[AH+1024:]=np.clip(cv2.resize(cv2.imread(OUT+f'human/glove_{gk}.jpg'),(1024,512))*(np.maximum(HX(S.get('glove','#888888')),44)/125),0,255); Hh=at.shape[0]
        P=[p_ for p_ in P if p_[0] not in('kit1','kit2')]; X,W,K=soupmc(P); K[K==3]=0; X=X.copy(); X[:,4]=np.where(K==0,X[:,4]*AH,np.where(K==1,AH+X[:,4]*1024,AH+1024+X[:,4]*512))/Hh; X=X.reshape(-1,4,8)[:,[0,1,2,0,2,3]].reshape(-1,8); X[:,[1,2,6,7]]*=-1; X[:,5:]=[0,1,0]; c=np.array([0,-12.3,0]); q=[pv.render(X.astype(np.float32),at,c+np.array(e)*90/np.linalg.norm(e),c,17.5,360,520) for e in ((0,.05,1),(.8,.1,.7),(-.5,.1,-1))]; cv2.putText(q[0],id,(4,16),0,.5,(0,0,200),1); rows.append(np.hstack(q)); print(id,len(X)//3)
    if not sys.argv[1:]:                                          # оттенок кожи тела под каждое лицо
        import glob; T=[]
        for i in range(len(glob.glob(OUT+'heads/*.bin'))): t=cv2.imread(R+f'face/skins/assets/stalface/textures/{i}.jpg'); h_=t.shape[0]; t=t[int(.87*h_):int(.97*h_),int(.42*h_):int(.94*h_)].reshape(-1,3); T.append([round(float(v),3) for v in np.clip(np.median(t[t.mean(1)>30],0)/base,.4,1.25)[::-1]])
        json.dump(T,open(OUT+'tints.json','w')); print(T)
    while len(rows)%2: rows.append(rows[0]*0+255)
    cv2.imwrite('/tmp/bodies.jpg',np.vstack([np.hstack(rows[i:i+2]) for i in range(0,len(rows),2)])); cv2.imwrite('/tmp/btex.jpg',im)
