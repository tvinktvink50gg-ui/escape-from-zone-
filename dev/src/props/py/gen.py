from mesh import *; import json,os,sys
PR=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RES=PR+'/res/assets/stalprops/'; 
for d in('models/block','models/item','models/obj','blockstates','lang'): os.makedirs(RES+d,exist_ok=True)
P={}    # id -> dict(name, f(seed)->Mesh, n вариантов, boxes, snd, mode, tile)
def prop(id,name,boxes=((0,0,0,16,16,16),),n=1,snd='stone',mode='free',tile=None,rt='solid',tab=0,hard=1.5,light=0,**k):
    def d(f): P[id]=dict(id=id,name=name,f=f,n=n,boxes=boxes,snd=snd,mode=mode,tile=tile,rt=rt,hard=hard,light=light,**k); return f
    return d
rn=np.random.default_rng
# ============ мешки с песком
def bag(seed,L=8.7,W=6.4,H=3.5,mat='burlap',sag=0,seg=9,rings=8,fill=1.0):
    r=rn(seed); t=np.linspace(-1,1,rings); a=np.arange(seg)/seg*2*np.pi; G=np.zeros((seg,rings,3)); w=W/2*r.uniform(.94,1.06); h=H/2*r.uniform(.95,1.08); ph=r.uniform(0,6.28,6); bend=r.normal(0,.35)
    for j,tt in enumerate(t):
        k=max(0,1-abs(tt)**3.4)**(1/2.6); e=abs(tt)>.985; ww=w*(k*.93+.07) if not e else w*.80; hh=h*(k*.94+.06) if not e else h*.13
        for i,q in enumerate(a):
            c,s=np.cos(q),np.sin(q); x=np.sign(c)*abs(c)**.72; y=np.sign(s)*abs(s)**(.80 if s>0 else .50); lump=1+.045*np.sin(3*tt*3+q*2+ph[0])+.04*np.sin(5*tt+3*q+ph[1])
            G[i,j]=(tt*L/2*(1-.03*abs(np.sin(q*2+ph[2]))),y*hh*lump-sag*tt*tt,x*ww*lump+bend*tt*tt)
    m=Mesh(); UV=np.zeros((seg+1,rings,2)); u0,v0=r.random(2); UV[...,0]=u0+t[None]*L/2/D; UV[...,1]=v0+np.linspace(0,(W+H)*2/D*.9,seg+1)[:,None]; m.grid(G,UV,mat,True,False)
    if np.mean([f[1][0]@(f[0][0]-0) for f in m.f])<0:
        for f in m.f: f[1]=-f[1]; f[0]=f[0][::-1]; f[1]=f[1][::-1]; f[2]=f[2][::-1]
    for j,s_ in((0,-1),(rings-1,1)):       # зашитый край
        q=[G[i,j] for i in range(seg)]; c=np.mean(q,0); 
        for i in range(0,seg,3): p=[c,q[i],q[(i+1)%seg],q[(i+2)%seg],q[(i+3)%seg]]; pp=[p[0],p[1],p[3],p[4]]; n=np.cross(pp[1]-pp[0],pp[2]-pp[0]); pp=pp if n[0]*s_>0 else pp[::-1]; m.add(pp,[(u0,v0)]*4,mat)
    return m
MATS=['burlap','burlap','burlap_gray','burlap','burlap_olive']
def bmat(r): return MATS[r.integers(len(MATS))]
def put(m,o,x,y,z,ry=0,rx=0,rz=0): m+=o.tr(euler(rx,ry,rz),(x,y,z))
LH=3.2
def wall(m,seed,layers,slots=((4,12),(0,8)),z=8,deep=6.6):
    r=rn(seed)
    for l in range(layers):
        for x in slots[l%2]: put(m,bag(r.integers(1e9),mat=bmat(r),sag=r.uniform(0,.12),W=deep),x+r.normal(0,.12),l*LH+1.62,z+r.normal(0,.22),r.normal(0,2.2),0,r.normal(0,.8))
SB=(0,0,4.5,16,16,11.5)
@prop('sandbag_wall','Мешки с песком: стена',(SB,),3,'sand','axis',(16,-16))
def _(s): m=Mesh(); wall(m,s,5); return m
@prop('sandbag_half','Мешки с песком: низкая стенка',((0,0,4.5,16,9.6,11.5),),3,'sand','axis',(16,-16))
def _(s): m=Mesh(); wall(m,s,3); return m
def cornr(s,layers):
    m=Mesh(); r=rn(s)
    for l in range(layers):
        y=l*LH+1.62; A=[(4+4.2,8,0),(8,12.6,90)] if l%2==0 else [(12.4,8,0),(8,7.8,90),(8,16,90)]; A=[(8.6,8,0),(8,14.8,90)] if l%2==0 else [(8,8.6,90),(14.8,8,0)]
        for x,z,a in A+([(16.4,8,0)] if l%2==0 else [(8,16.4,90)]): put(m,bag(r.integers(1e9),mat=bmat(r),W=6.6,L=8.2),x+r.normal(0,.1),y,z+r.normal(0,.1),a+r.normal(0,2))
    return m
@prop('sandbag_corner','Мешки с песком: угол',((4.5,0,4.5,16,16,11.5),(4.5,0,11.5,11.5,16,16)),2,'sand','axis')
def _(s): return cornr(s,5)
@prop('sandbag_corner_half','Мешки с песком: низкий угол',((4.5,0,4.5,16,9.6,11.5),(4.5,0,11.5,11.5,9.6,16)),2,'sand','axis')
def _(s): return cornr(s,3)
@prop('sandbag_end','Мешки с песком: край стены',((0,0,4.5,14,5,11.5),(0,5,4.5,8,12,11.5)),2,'sand','axis')
def _(s):
    m=Mesh(); r=rn(s)
    for l,X in enumerate([(4,11.8),(0,7.8),(4,),(0,),(-.5,)]):
        for x in X: put(m,bag(r.integers(1e9),mat=bmat(r),W=6.6),x+r.normal(0,.12),l*LH+1.62,8+r.normal(0,.2),r.normal(0,3))
    return m
def arc(s,layers):
    m=Mesh(); r=rn(s)
    for l in range(layers):
        A=[22.5,67.5] if l%2==0 else [2,45,88]
        for a in A: t=math.radians(a); put(m,bag(r.integers(1e9),mat=bmat(r),W=6.2,L=7.3 if l%2 else 7.6),16-8*math.sin(t) if 0 else 8*math.cos(t),l*LH+1.62,8*math.sin(t),90-a+0+r.normal(0,2)) if 0 else put(m,bag(r.integers(1e9),mat=bmat(r),W=6.2,L=7.4),8*math.cos(t),l*LH+1.62,8*math.sin(t),90-a+r.normal(0,2))
    return m
@prop('sandbag_arc','Мешки с песком: дуга (4 штуки = круглое гнездо)',((0,0,4,7,16,11),(4,0,0,11,16,7)),2,'sand','axis')
def _(s): return arc(s,5)
@prop('sandbag_arc_half','Мешки с песком: низкая дуга',((0,0,4,7,9.6,11),(4,0,0,11,9.6,7)),2,'sand','axis')
def _(s): return arc(s,3)
@prop('sandbag_loophole','Мешки с песком: бойница',((0,0,4.5,16,6.4,11.5),(0,6.4,4.5,4.5,12.8,11.5),(11.5,6.4,4.5,16,12.8,11.5),(0,12.8,4.5,16,16,11.5)),1,'sand','axis',(16,-16))
def _(s):
    m=Mesh(); r=rn(s)
    for l,X in enumerate([(4,12),(0,8,16),(0,16),(0,16),(4,12)]):
        for x in X:
            if l in(2,3): put(m,bag(r.integers(1e9),mat=bmat(r),W=8,L=6.6),1.8 if x==0 else 14.2,l*LH+1.62,8,90+r.normal(0,2))
            else: put(m,bag(r.integers(1e9),mat=bmat(r),W=6.6),x if 0<x<16 else (0.2 if x==0 else 15.8),l*LH+1.62,8+r.normal(0,.2),r.normal(0,2))
    m+=box(14,.7,5.6,'wood',.12,seed=s).tr(None,(8,12.75,8)); return m
@prop('sandbag_pile','Мешки с песком: куча',((1,0,1,15,6,15),(3,6,3,13,9,13)),2,'sand')
def _(s):
    m=Mesh(); r=rn(s)
    for x,z,a in((3.6,4.5,20),(11.6,4,-15),(4.6,11.6,80),(12.2,11.2,55),(8,8,-40)): put(m,bag(r.integers(1e9),mat=bmat(r)),x,1.62,z,a+r.normal(0,12))
    for x,z,a in((6,6.4,60),(10.4,9.4,-20),(6,11.4,10)): put(m,bag(r.integers(1e9),mat=bmat(r),sag=.4),x,4.6,z,a+r.normal(0,12),r.normal(0,5),r.normal(0,7))
    put(m,bag(r.integers(1e9),mat=bmat(r),sag=.5),8.2,7.4,8.4,r.uniform(0,180),6,-7); m+=plane(17,17,'grit',.05).tr(None,(8,0,8)); return m
@prop('sandbag_one','Мешок с песком',((3.5,0,4.8,12.5,3.4,11.2),),3,'sand')
def _(s): m=Mesh(); r=rn(s); put(m,bag(s,mat=['burlap','burlap_olive','burlap_gray'][s%3]),8,1.62,8); return m
@prop('sandbag_two','Два мешка внахлёст',((2,0,3,14,5,13),),2,'sand')
def _(s): m=Mesh(); r=rn(s); put(m,bag(s,mat='burlap'),6.6,1.62,6.2,r.normal(0,14)); put(m,bag(s+9,mat='burlap_gray',sag=.5),9.6,3.3,9.4,r.normal(30,14),16,4); return m
def mound(R_,H,mat,seed,n=12,rough=.35,sq=2.2):
    r=rn(seed); ph=r.uniform(0,6.28,8); m=Mesh(); a=np.linspace(0,2*np.pi,2*n,endpoint=False); t=np.linspace(0,1,n//2+1); G=np.zeros((2*n,len(t),3))
    for i,q in enumerate(a):
        for j,k in enumerate(t): rr=R_*k*(1+.10*np.sin(2*q+ph[0])+.07*np.sin(3*q+ph[1])+.05*np.sin(5*q+ph[2])); h=H*(1-k**sq)+(rough*np.sin(4*k*3+q*3+ph[3])*np.sin(q*5+ph[4]+k*4) if 0<k<1 else 0); G[i,j]=(np.cos(q)*rr,max(-.05,h) if k<1 else -.1,np.sin(q)*rr)
    UV=np.zeros((2*n+1,len(t),2)); 
    for i in range(2*n+1): UV[i,:,0]=G[i%(2*n),:,0]/D+.5; UV[i,:,1]=G[i%(2*n),:,2]/D+.5
    m.grid(G,UV,mat,True,False)
    if m.f[0][1][0][1]<0:
        for f in m.f: f[0]=f[0][::-1]; f[1]=-f[1][::-1]; f[2]=f[2][::-1]
    return m
@prop('sandbag_torn','Порванный мешок',((2,0,3,14,3.4,13),),2,'sand')
def _(s):
    m=Mesh(); r=rn(s); put(m,bag(s,mat='burlap',H=2.5),5.8,1.15,8,r.normal(0,8),0,-4); m+=mound(5.2,1.7,'sand',s).tr(None,(11.4,0,8.6)); m+=mound(2.6,.8,'sand',s+4).tr(None,(6.6,0,11.6)); return m
@prop('sand_heap','Куча песка',((1,0,1,15,5,15),(4,5,4,12,8.5,12)),2,'sand')
def _(s): return mound(8.4,9,'sand',s,14,.3,1.5).tr(None,(8,0,8))
# ============ обломки
def scatter(m,r,n,make,R_=7,y=0,hfun=None):
    for i in range(n): a=r.uniform(0,6.28); d=R_*r.uniform(0,1)**.6; x,z=math.cos(a)*d,math.sin(a)*d; o=make(r); lo,_=o.bounds(); o.tr(None,(x+8,y+(hfun(x,z) if hfun else 0)-lo[1]-.12,z+8)); m+=o
def cchunk(lo,hi,mats=('concrete','aggregate','mortar')): return lambda r: chunk(r.uniform(lo,hi,3)*np.array([1,.75,1]),int(r.integers(1e9)),mats[r.integers(len(mats))],int(r.integers(9,14))).tr(euler(r.uniform(-25,25),r.uniform(0,360),r.uniform(-25,25)))
def rebar(m,r,n,c,L=(5,11),rad=.17,up=.6):
    for i in range(n):
        a=r.uniform(0,6.28); el=r.uniform(up-.4,up+.6); d=np.array([math.cos(a)*math.cos(el),math.sin(el),math.sin(a)*math.cos(el)]); LL=r.uniform(*L); b=r.normal(0,1.6,3); p=[np.array(c)+d*LL*t+b*t*t for t in np.linspace(0,1,6)]; p=[np.array([q[0],max(q[1],.2),q[2]]) for q in p]; m+=tube(p,rad,'rust',5,True)
@prop('rubble_small','Бетонные обломки: россыпь',((2,0,2,14,1.5,14),),3,'gravel',nocol=True)
def _(s): m=Mesh(); r=rn(s); scatter(m,r,16,cchunk(.7,2.6),7); scatter(m,r,3,cchunk(2.2,3.8),4); m+=plane(18,18,'grit',.05).tr(None,(8,0,8)); return m
@prop('rubble_pile','Бетонные обломки: куча',((1,0,1,15,4.5,15),(4,4.5,4,12,7,12)),3,'stone')
def _(s):
    m=mound(7.4,4.6,'aggregate',s,12,.5,1.6).tr(None,(8,0,8)); r=rn(s); hf=lambda x,z:max(0,4.6*(1-(math.hypot(x,z)/7.4)**1.6))-.5; scatter(m,r,20,cchunk(1.4,3.6),7,0,hf); scatter(m,r,4,cchunk(3.4,6),4,0,hf); rebar(m,r,3,(8,4,8)); m+=plane(21,21,'grit',.05).tr(None,(8,0,8)); return m
@prop('rubble_big','Завал: плиты и арматура',((0,0,0,16,8,16),(3,8,3,13,13,13)),2,'stone',hard=3)
def _(s):
    m=mound(9,8.5,'aggregate',s,12,.7,1.5).tr(None,(8,0,8)); r=rn(s); hf=lambda x,z:max(0,8.5*(1-(math.hypot(x,z)/9)**1.5))-.7
    for q in range(3): put(m,box(r.uniform(7,11),1.9,r.uniform(5,8),'concrete',.35,int(r.integers(1e9)),.35),8+r.normal(0,3),5.4+q*2.0,8+r.normal(0,3),r.uniform(0,360),r.uniform(-34,34),r.uniform(-30,30))
    scatter(m,r,18,cchunk(1.5,4.2),8.4,0,hf); rebar(m,r,6,(8,7,8),(6,12)); m+=plane(26,26,'grit',.05).tr(None,(8,0,8)); return m
@prop('slab_broken','Обломок плиты с арматурой',((1,0,2,15,5,14),(6,5,3,15,9,13)),2,'stone',hard=3)
def _(s):
    m=Mesh(); r=rn(s); put(m,box(14,2.1,9.6,'concrete',.35,s,.4),8,4.2,8,0,0,26); 
    for z in np.linspace(4.4,11.6,5): x1,y1=14.2,7.3; p=[(x1,y1,z)]; d=np.array([1,.45,0]); 
    for z in np.linspace(4.2,11.8,5): L=r.uniform(2.5,5.5); b=r.normal(0,1.2,3); p=[np.array([13.6,6.9,z])+np.array([.9,.42,0])*L*t+b*t*t for t in np.linspace(0,1,5)]; m+=tube(p,.18,'rust',5,True)
    put(m,box(4,2,5,'concrete',.35,s+3,.4),3,1,4,40); scatter(m,r,10,cchunk(.8,2.6),7); m+=plane(20,20,'grit',.05).tr(None,(8,0,8)); return m
def brk(r,br=1.0,bv=.13): return box(4*br,1.05,1.95,'brick',bv,int(r.integers(1e9)),.05)
@prop('bricks_scatter','Кирпичи: россыпь',((2,0,2,14,1.6,14),),3,'stone',nocol=True)
def _(s):
    m=Mesh(); r=rn(s)
    for i in range(13): a=r.uniform(0,6.28); d=6.6*r.random()**.6; f=r.random(); put(m,brk(r,1 if f<.6 else r.uniform(.35,.7)),8+math.cos(a)*d,.55 if f<.8 else .95,8+math.sin(a)*d,r.uniform(0,180),90 if f>=.8 else r.normal(0,4))
    scatter(m,r,8,cchunk(.5,1.4,('brick','mortar')),7); m+=plane(18,18,'grit_brick',.05).tr(None,(8,0,8)); return m
@prop('bricks_pile','Кирпичи: куча',((1,0,1,15,4,15),(4,4,4,12,6,12)),2,'stone')
def _(s):
    m=mound(6.8,3.6,'mortar',s,10,.4,1.6).tr(None,(8,0,8)); r=rn(s)
    for i in range(34): a=r.uniform(0,6.28); d=6.8*r.random()**.55; h=max(0,3.6*(1-(d/6.8)**1.6)); put(m,brk(r,1 if r.random()<.7 else .55),8+math.cos(a)*d,h+.45,8+math.sin(a)*d,r.uniform(0,180),r.normal(0,24),r.normal(0,24))
    m+=plane(20,20,'grit_brick',.05).tr(None,(8,0,8)); return m
def pallet(s,y=0,miss=.0):
    m=Mesh(); r=rn(s)
    for z in np.linspace(2.0,14,5)if 0 else (2.2,5.1,8,10.9,13.8):
        if r.random()<miss: continue
        put(m,box(15.4,.42,2.0,'wood',.07,int(r.integers(1e9))),8+r.normal(0,.1),y+2.2,z,r.normal(0,.6))
    for x in(1.4,8,14.6): put(m,box(1.5,1.3,13.4,'wood',.08,int(r.integers(1e9))),x,y+1.25,8); put(m,box(1.7,.4,13.6,'wood_dark',.06,int(r.integers(1e9))),x,y+.3,8)
    return m
@prop('brick_stack','Поддон с кирпичом',((1,0,1,15,12,15),),2,'stone')
def _(s):
    m=pallet(s); r=rn(s)
    for l in range(8):
        for i in range(3):
            for j in range(6):
                if l>=5 and r.random()<(.25+.25*(l-5)) or l==7 and i==2: continue
                x,z=3.7+i*4.2,2.9+j*2.05; 
                put(m,brk(r,1,0),x+r.normal(0,.07),2.95+l*1.09,z+r.normal(0,.05),r.normal(0,1.2)) if l%2==0 else put(m,brk(r,1,0),2.9+j*2.05,2.95+l*1.09,3.8+i*4.2,90+r.normal(0,1.2))
    return m
@prop('rebar_bunch','Арматура',((0,0,4,16,2,12),),1,'metal')
def _(s):
    m=Mesh(); r=rn(s)
    for i in range(15): z0,z1=8+r.normal(0,1.6),8+r.normal(0,2.6); L=r.uniform(8,11.5); y=.25+max(0,1.3-abs(z0-8)*.6)*r.random(); m+=tube([(8-L+t*2*L,y+.25*math.sin(t*5+i),z0+(z1-z0)*t+.5*math.sin(t*4+i)) for t in np.linspace(0,1,6)],.2,'rust',5,True)
    return m
# ============ бетон
def extr(prof,x0,x1,mat,bev=0,ends=True,seed=0):
    """профиль (y,z) вдоль x"""
    m=Mesh(); n=len(prof); L=np.concatenate([[0],np.cumsum([math.dist(prof[i],prof[(i+1)%n]) for i in range(n)])]); c=np.mean(prof,0)
    for i in range(n):
        a,b=prof[i],prof[(i+1)%n]; q=[(x0,*a),(x1,*a),(x1,*b),(x0,*b)]; q=np.array(q,float); nn=np.cross(q[1]-q[0],q[2]-q[0]); 
        u=[(x0/D,L[i]/D),(x1/D,L[i]/D),(x1/D,L[i+1]/D),(x0/D,L[i+1]/D)]
        if nn[1:]@(np.mean([a,b],0)-c)<0: q=q[::-1]; u=u[::-1]
        m.add(q,u,mat)
    if ends:
        for x,s_ in((x0,-1),(x1,1)):
            P=np.array([(x,*p) for p in prof],float); tri=[]
            from scipy.spatial import ConvexHull
            for i in range(1,n-1): p=P[[0,i,i+1]]; nn=np.cross(p[1]-p[0],p[2]-p[0]); p=p if nn[0]*s_>0 else p[::-1]; m.add(p,p[:,[2,1]]/D,mat)
    return m
JP=[(0,3.4),(1.4,3.2),(5.2,5.6),(13.4,6.7),(13.8,7.1),(13.8,8.9),(13.4,9.3),(5.2,10.4),(1.4,12.8),(0,12.6)]
@prop('barrier','Бетонный отбойник',((0,0,3.2,16,5,12.8),(0,5,5.8,16,13.8,10.2)),1,'stone','axis',(16,-16),hard=4)
def _(s): m=extr(JP,.12,15.88,'concrete'); r=rn(s); scatter(m,r,4,cchunk(.5,1.3),6); return m
@prop('barrier_end','Бетонный отбойник: разбитый край',((0,0,3.2,13,5,12.8),(0,5,5.8,10,13.8,10.2)),1,'stone','axis',(-16,),hard=4)
def _(s):
    m=extr(JP,.12,9.2,'concrete'); r=rn(s); m+=extr([(0,3.6),(1.4,3.4),(5.2,5.8),(9,6.4),(9,9.6),(5.2,10.2),(1.4,12.6),(0,12.4)],9.2,12.2,'aggregate')
    for z in(6.8,9.2):
        for y in(4,8,12): m+=tube([np.array([9,y,z])+np.array([5,1.2,0])*t+r.normal(0,1.2,3)*t*t for t in np.linspace(0,1,5)],.19,'rust',5,True)
    scatter(m,r,9,cchunk(.8,2.8),7); m+=plane(18,18,'grit',.05).tr(None,(11,0,8)); return m
@prop('fbs_block','Фундаментный блок ФБС',((0,0,4,16,9.6,12),),2,'stone','axis',hard=4)
def _(s):
    m=box(15.7,9.5,7.8,'concrete',.35,s,.12).tr(None,(8,4.75,8)); r=rn(s)
    for x in(4,12): m+=tube([(x,9.3,7),(x,10.6,7.2),(x,10.9,8),(x,10.6,8.8),(x,9.3,9)],.22,'rust',5)
    scatter(m,r,4,cchunk(.5,1.5),7); return m
@prop('curb','Бордюр',((0,0,6,16,4,10),),2,'stone','axis',(16,-16))
def _(s): return box(15.8,4,2.8,'concrete',.4,s,.12).tr(None,(8,2,8))
@prop('concrete_ring','Бетонное кольцо (колодец)',((0,0,0,16,9,2),(0,0,14,16,9,16),(0,0,2,2,9,14),(14,0,2,16,9,14)),1,'stone',hard=4)
def _(s): m=lathe([(6.7,.0),(6.7,8.6),(7.0,9),(7.8,9),(8,8.7),(8,0)],24,'concrete',u=3).tr(None,(8,0,8)); return fixn(m)
@prop('concrete_pipe','Бетонная труба',((0,0,0,16,16,16),),1,'stone','axis',(16,-16),hard=4)
def _(s): m=lathe([(6.5,-7.9),(6.5,7.9),(8,7.9),(8,-7.9),(6.5,-7.9)],24,'concrete',u=3,smooth=False); fixn(m); return m.tr(R('z',90),(8,8,8))
@prop('dragon_tooth','Противотанковый надолб',((1.5,0,1.5,14.5,8,14.5),(4,8,4,12,14,12)),1,'stone',hard=5)
def _(s):
    m=Mesh(); a=[(1.2,1.2),(14.8,1.2),(14.8,14.8),(1.2,14.8)]; b=[(5,5),(11,5),(11,11),(5,11)]
    for i in range(4): p=[(a[i][0],0,a[i][1]),(a[(i+1)%4][0],0,a[(i+1)%4][1]),(b[(i+1)%4][0],13.6,b[(i+1)%4][1]),(b[i][0],13.6,b[i][1])][::-1]; m.add(p,[(0.25,0),(.75,0),(1,.9),(0,.9)],'concrete')
    m.add([(b[k][0],13.6,b[k][1]) for k in(3,2,1,0)],[(0,0),(.4,0),(.4,.4),(0,.4)],'concrete'); r=rn(s); m+=tube([(8,13.4,7),(8,15,7.1),(8,15.4,8),(8,15,8.9),(8,13.4,9)],.24,'rust',5); scatter(m,r,5,cchunk(.5,1.5),8); return m
@prop('hedgehog','Противотанковый ёж',((2,0,2,14,13,14),),1,'metal',hard=4)
def _(s):
    m=Mesh()
    for M in(euler(0,0,45),euler(0,120,45),euler(0,240,45)):
        o=Mesh(); L=20
        for y,z,h,w in((0,0,.55,3.0),(1.3,-1.3,2.6,.5)): o+=box(L,h,w,'rust',.08,s+int(y*10)).tr(None,(0,y,z))
        m+=o.tr(M)
    lo,_=m.bounds(); m.tr(None,(8,-lo[1]-.3,8)); return m
def fixn(m):
    """нормали наружу по обходу"""
    for f in m.f:
        n=np.cross(f[0][1]-f[0][0],f[0][2]-f[0][0]); 
        if n@f[1].mean(0)<0: f[1]=-f[1]
    return m
# ============ дерево
@prop('pallet','Поддон',((.3,0,1,15.7,2.5,15),),2,'wood')
def _(s): return pallet(s)
@prop('pallet_stack','Поддоны стопкой',((.3,0,1,15.7,10,15),),2,'wood')
def _(s): m=Mesh(); r=rn(s); [put(m,pallet(s+i,0,.1 if i else 0).tr(None,(-8,0,-8)),8+r.normal(0,.3),i*2.42,8+r.normal(0,.3),r.normal(0,3)) for i in range(4)]; return m
@prop('pallet_lean','Поддон у стены',((.3,0,0,15.7,14.5,6),),1,'wood','axis')
def _(s): m=pallet(s,0,.15).tr(None,(-8,-1.2,-8)); m.tr(euler(72,0,0)); lo,hi=m.bounds(); return m.tr(None,(8,-lo[1],-lo[2]+.1))
@prop('pallet_broken','Сломанный поддон',((.3,0,1,15.7,2,15),),2,'wood',nocol=True)
def _(s):
    m=Mesh(); r=rn(s)
    for i in range(6): put(m,box(r.uniform(6,14),.42,2.0,'wood',.07,int(r.integers(1e9))),8+r.normal(0,2),.3+.34*i,8+r.normal(0,3),r.normal(0,26),r.normal(0,3),r.normal(0,4))
    for i in range(2): put(m,box(1.5,1.3,12,'wood',.08,int(r.integers(1e9))),4+8*i,.65,8,r.normal(0,16))
    return m
@prop('planks_stack','Доски стопкой',((0,0,3,16,6.6,13),),2,'wood','axis')
def _(s):
    m=Mesh(); r=rn(s)
    for x in(3,13): put(m,box(1.2,1.2,10,'wood_dark',.1,s+int(x)),x,.6,8)
    for l in range(5):
        for j in range(4):
            if l==4 and r.random()<.45: continue
            put(m,box(r.uniform(15.5,19),.95,2.25,'wood' if r.random()<.7 else 'wood_dark',.08,int(r.integers(1e9))),8+r.normal(0,.7),1.7+l*1.02,4.5+j*2.35,r.normal(0,.7))
    return m
@prop('planks_mess','Доски россыпью',((1,0,1,15,1.6,15),),3,'wood',nocol=True)
def _(s):
    m=Mesh(); r=rn(s)
    for i in range(7):
        L=r.uniform(6,16); o=box(L,.6,2.1,'wood' if r.random()<.6 else 'wood_dark',.08,int(r.integers(1e9)))
        put(m,o,8+r.normal(0,1.8),.32+.36*i*r.uniform(.6,1),8+r.normal(0,2.8),r.uniform(0,180),r.normal(0,3),r.normal(0,3))
    m+=plane(16,16,'grit',.05).tr(None,(8,0,8)); return m
def crate(s,broken=False,S_=13.4,H=12.4):
    m=Mesh(); r=rn(s); h=S_/2
    for sd in range(4):
        o=Mesh()
        for k in range(5):
            if broken and r.random()<.35: continue
            o+=box(S_-.5,2.25,.5,'wood',.06,int(r.integers(1e9))).tr(euler(0,0,r.normal(0,3 if broken else .25)),(0,1.35+k*2.42,h-.35))
        for x in(-h+1,h-1): o+=box(1.9,H,.55,'wood_dark',.08,int(r.integers(1e9))).tr(None,(x,H/2,h+.12))
        if not broken: o+=box(math.hypot(S_-4,H-1),1.6,.45,'wood_dark',.07,int(r.integers(1e9))).tr(euler(0,0,41),(0,H/2,h+.05))
        m+=o.tr(R('y',90*sd))
    m+=box(S_-.8,.5,S_-.8,'wood',.05,s).tr(None,(0,.4,0))
    if not broken:
        for k in range(5): m+=box(S_+.4,.5,2.5,'wood',.06,int(r.integers(1e9))).tr(euler(0,r.normal(0,.3)),(0,H+.15,-h+1.4+k*2.62))
    return m
@prop('crate','Деревянный ящик',((1,0,1,15,12.6,15),),2,'wood')
def _(s): return crate(s).tr(None,(8,0,8))
@prop('crate_broken','Разбитый ящик',((1,0,1,15,11,15),),2,'wood')
def _(s):
    m=crate(s,True).tr(None,(8,0,8)); r=rn(s)
    for i in range(3): put(m,box(9,.5,2.2,'wood',.06,int(r.integers(1e9))),8+r.normal(0,4),1.0+.4*i,8+r.normal(0,4),r.uniform(0,180),r.normal(0,7),r.normal(0,7))
    return m
def reel(s):
    m=Mesh(); prof=[(1.2,-5)]; 
    for y,sg in((-5,1),(4.0,1)): m+=fixn(lathe([(1.0,y),(8.4,y),(8.4,y+1),(1.0,y+1),(1.0,y)],22,'wood',mats=['wood','wood_dark','wood','wood_dark'],u=3))
    pr=[]; y=-4; 
    while y<3.9: pr+=[(5.1,y),(5.6,y+.33),(5.1,y+.66)]; y+=.80
    m+=fixn(lathe(pr,18,'rubber',u=2)); return m
@prop('cable_reel','Катушка кабеля (лежит столом)',((0,0,0,16,10,16),),1,'wood')
def _(s): return reel(s).tr(None,(8,5,8))
@prop('cable_reel_up','Катушка кабеля (стоит)',((0,0,3,16,16,13),),1,'wood')
def _(s): return reel(s).tr(R('x',90),(8,8.4,8))
@prop('log_seat','Бревно-лавка',((0,0,5,16,6,11),),2,'wood')
def _(s):
    r=rn(s); L=9.6; m=tube([(8-L+2*L*t,3.0+.12*math.sin(t*6),8+.2*math.sin(t*4+1)) for t in np.linspace(0,1,7)],3.1,'bark',12)
    for x,sg in((8-L,-1),(8+L,1)): d=disc(3.1,0,12,'endgrain',True,.5); d.tr(R('z',-90 if sg>0 else 90),(x,3.0+(0 if sg<0 else .12*math.sin(6)),8+.2*math.sin(1 if sg<0 else 5))); m+=d
    return m
@prop('campfire_out','Потухший костёр',((1.5,0,1.5,14.5,2.4,14.5),),2,'stone',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); m+=plane(13,13,'ash',.07).tr(None,(8,0,8))
    for i in range(11): a=i/11*6.28+r.normal(0,.08); o=chunk(r.uniform(2,3.2,3)*np.array([1,.8,1]),int(r.integers(1e9)),['concrete','aggregate','mortar'][i%3],14); lo,_=o.bounds(); m+=o.tr(R('y',r.uniform(0,360)),(8+math.cos(a)*5.9,-lo[1]-.25,8+math.sin(a)*5.9))
    for i in range(6): a=r.uniform(0,6.28); m+=tube([(8+math.cos(a)*(4.6*(1-t)-.6*t),.5+2.0*t,8+math.sin(a)*(4.6*(1-t)-.6*t)) for t in(0,.5,1)],r.uniform(.45,.7),'char',6,True)
    return m
# ============ железо
BP=[(0,14.0),(4.5,14.0),(4.55,14.4),(4.85,14.4),(4.9,14.0),(4.75,13.6),(4.75,10.0),(5.0,9.75),(5.0,9.35),(4.75,9.1),(4.75,5.3),(5.0,5.05),(5.0,4.65),(4.75,4.4),(4.75,.7),(4.9,.4),(4.8,0),(4.4,.05)]
def barrel(s,mat,dent=.25,lid=True):
    r=rn(s); ph=r.uniform(0,6.28,4)
    def nz(G): 
        a=np.arctan2(G[...,2],G[...,0]); k=1-dent*.16*np.clip(np.sin(a+ph[0])-.55,0,1)*np.exp(-((G[...,1]-7-3*np.sin(ph[1]))/2.6)**2)*2; G[...,0]*=k; G[...,2]*=k; return G
    p=BP if lid else [(4.4,.6),(4.4,14.0)]+BP[2:]
    m=fixn(lathe(p,20,mat,u=2,noise=nz)); 
    if lid: m+=fixn(lathe([(0,14.5),(.75,14.5),(.8,14.0)],8,'rust')).tr(None,(2.9,0,0))
    else: m+=disc(4.45,.6,20,mat)
    return m
for i,(mt,nm) in enumerate((('rust','ржавая'),('paint_blue','синяя'),('paint_green','зелёная'),('paint_red','красная'))):
    prop('barrel_'+mt.split('_')[-1],'Бочка '+nm,((3,0,3,13,14.4,13),),2,'metal')(lambda s,mt=mt: barrel(s,mt,1.2).tr(None,(8,0,8)))
@prop('barrel_lying','Бочка лежит',((0,0,3,16,10,13),),2,'metal')
def _(s): return barrel(s,['paint_blue','rust'][s%2],1.4).tr(None,(0,-7,0)).tr(euler(0,0,90),(8,4.95,8))
@prop('barrel_fire','Бочка-печка',((3,0,3,13,14.4,13),),1,'metal')
def _(s): m=barrel(s,'rust',.8,False); r=rn(s); m+=mound(4.3,2.2,'char',s,8).tr(None,(0,8,0)); [put(m,box(r.uniform(6,10),1,1.3,'char',.1,int(r.integers(1e9))),r.normal(0,1),11.6,r.normal(0,1),r.uniform(0,360),0,r.uniform(35,60)) for _ in range(4)]; return m.tr(None,(8,0,8))
@prop('jerrycan','Канистра',((4.6,0,6.6,11.4,8.4,9.4),),1,'metal')
def _(s):
    m=box(6.4,6.9,2.6,'paint_green',.5,s).tr(None,(8,3.5,8))
    for sg in(-1,1):
        for a in(43,-43): m+=box(6.2,.55,.3,'paint_green',.1,s).tr(euler(0,0,a),(8,3.6,8+sg*1.35))
    for z in(-.75,0,.75): m+=tube([(9.6,6.8,8+z),(9.5,8.0,8+z),(7.4,8.0,8+z),(7.2,6.8,8+z)],.24,'paint_green',5)
    m+=tube([(5.6,6.6,8),(5.0,8.2,8)],[.8,.8],'paint_green',8,True); return m
CP=[(0,17.2),(.7,17.2),(.75,16),(1.2,15.7),(2.2,14.9),(2.6,13.6),(2.6,.9),(2.4,.2),(2.0,0),(0,0)]
@prop('gas_cylinder','Газовый баллон',((5,0,5,11,16,11),),1,'metal')
def _(s): m=fixn(lathe([(r_,y*.93) for r_,y in CP],14,'paint_red',u=1)); m+=fixn(lathe([(1.4,14.4),(1.4,16.6),(1.25,16.6),(1.25,14.4)],10,'rust')); return m.tr(None,(8,0,8))
@prop('gas_cylinder_lying','Газовый баллон лежит',((0,0,5,16,5.4,11),),1,'metal')
def _(s): m=fixn(lathe([(r_,y*.93-8) for r_,y in CP],14,'paint_red',u=1)); m+=fixn(lathe([(1.4,6.4),(1.4,8.6),(1.25,8.6),(1.25,6.4)],10,'rust')); return m.tr(euler(0,0,90),(8,2.55,8))
def bucket(s): m=lathe([(2.0,0),(2.9,5.2),(3.1,5.2),(3.05,5.0),(2.15,-.0)],14,'zinc'); fixn(m); m+=disc(2.0,.15,14,'rust'); m+=tube([(3*math.cos(t),5.0-1.9*math.sin(t)*.9,3.1*math.sin(t)*.95) for t in np.linspace(0,math.pi,9)],.12,'rust',4); return m
@prop('bucket','Ведро',((4.8,0,4.8,11.2,5.4,11.2),),1,'metal')
def _(s): return bucket(s).tr(None,(8,.05,8))
@prop('bucket_lying','Ведро опрокинутое',((4,0,4.8,12,6,11.2),),1,'metal')
def _(s): return bucket(s).tr(None,(0,-2.6,0)).tr(euler(0,0,78),(8,2.95,8))
def csheet(L,W,seed,mat='zinc',bend=1.0,nw=16):
    r=rn(seed); n=2*nw; X=np.linspace(-W/2,W/2,n+1); Z=np.linspace(-L/2,L/2,7); P_=np.zeros((n+1,7,3)); ph=r.uniform(0,6.28,3)
    for i,x in enumerate(X):
        for j,z in enumerate(Z): P_[i,j]=(x,.36*(-1)**i+bend*(.9*math.sin(z*.28+ph[0])*math.sin(x*.2+ph[1])+ .02*z*z*.8),z)
    UV=np.zeros((n+1,7,2)); UV[...,0]=X[:,None]/D; UV[...,1]=Z[None]/D; m=Mesh(); m.grid(P_,UV,mat,False,True); b=m.copy(); 
    for f in b.f: f[0]=f[0][::-1]-np.array([0,.05,0]); f[1]=-f[1][::-1]; f[2]=f[2][::-1]
    m+=b; return m
@prop('tin_sheet','Лист профнастила на земле',((0,0,0,16,1.6,16),),2,'metal',nocol=True)
def _(s): m=csheet(17,15,s); m2=csheet(14,12,s+5,'rust').tr(euler(3,35,2),(2,1.0,-1)); m+=m2; lo,_=m.bounds(); return m.tr(None,(8,-lo[1]-.25,8))
@prop('tin_lean','Лист профнастила у стены',((0,0,0,16,16,5),),2,'metal','axis')
def _(s): m=csheet(17,15,s,'zinc' if s%2 else 'rust',.35).tr(euler(-76,0,0)); lo,_=m.bounds(); return m.tr(None,(8,-lo[1]-.2,-lo[2]+.15))
@prop('pipes','Трубы стопкой',((0,0,2,16,8,14),),1,'metal','axis')
def _(s):
    m=Mesh(); r=rn(s)
    for z,y in((3.6,2),(8,2),(12.4,2),(5.8,5.6),(10.2,5.6)):
        L=r.uniform(8.3,9.8); x=8+r.normal(0,.6); o=lathe([(1.75,-L),(1.75,L),(2.05,L),(2.05,-L),(1.75,-L)],12,'rust',smooth=False); fixn(o); m+=o.tr(R('z',90),(x,y+.05,z))
    return m
@prop('manhole_open','Открытый люк',((0,0,0,16,1,16),),1,'metal',nocol=True)
def _(s):
    m=fixn(lathe([(5.2,-.0),(5.2,.7),(6.2,.7),(6.6,0)],22,'rust',u=2)).tr(None,(6.6,0,6.6)); m+=disc(5.25,.08,22,'char').tr(None,(6.6,0,6.6)); lid=fixn(lathe([(0,.55),(2.2,.55),(2.3,.72),(3.2,.72),(3.3,.55),(5.0,.55),(5.1,.25),(5.1,-.3),(0,-.3)],22,'rust',u=2)); m+=lid.tr(euler(7,20,-6),(11.2,1.35,11.2)); return m
@prop('barbed_coil','Колючая проволока (спираль)',((0,0,2,16,11,14),),1,'metal','axis',(16,-16),nocol=True,hurt=True)
def _(s):
    m=Mesh(); r=rn(s); T=4; n=T*18; p=[(i/n*16,6.2+5.9*math.sin(i/n*T*6.283),8+5.9*math.cos(i/n*T*6.283)) for i in range(n+1)]; m+=tube(p,.20,"zinc",4)
    for i in range(1,n,2):
        c=np.array(p[i]); d=np.array(p[i+1])-c; d/=np.linalg.norm(d); a=np.cross(d,[0,1,.3]); a/=np.linalg.norm(a); b=np.cross(d,a)
        for v in(a+b,a-b): v=v/np.linalg.norm(v)*1.05; w_=d*.17; m.add([c-v,c-v*0-w_,c+v,c+w_],[(0,0),(.05,0),(.05,.05),(0,.05)],'zinc'); m.add([c-v,c+w_,c+v,c-w_],[(0,0),(.05,0),(.05,.05),(0,.05)],'zinc')
    return m
# ============ резина, мусор
def tyre(s,seg=22):
    pr=[]; Rr,rw,wd=5.4,2.9,2.05
    prof=[(3.05,-1.55),(3.3,-1.95),(4.4,-2.15),(5.5,-1.95),(6.0,-1.5),(6.2,-1.35),(6.2,1.35),(6.0,1.5),(5.5,1.95),(4.4,2.15),(3.3,1.95),(3.05,1.55),(3.5,0.9),(4.6,0.2),(4.6,-.2),(3.5,-.9),(3.05,-1.55)]
    def nz(G):
        for i in range(G.shape[0]):
            if i%2: 
                for j in(5,6): G[i,j,[0,2]]*=.955
        return G
    return fixn(lathe(prof,seg,'rubber',u=3,noise=nz))
@prop('tyre','Покрышка',((2,0,2,14,4.2,14),),1,'wool')
def _(s): return tyre(s).tr(None,(8,2.1,8))
@prop('tyre_stack','Покрышки стопкой',((2,0,2,14,16,14),),2,'wool')
def _(s): m=Mesh(); r=rn(s); [put(m,tyre(s),8+r.normal(0,.45),2.1+i*4.05,8+r.normal(0,.45),r.uniform(0,90),r.normal(0,1.2)) for i in range(4)]; return m
@prop('tyre_lean','Покрышка у стены',((2,0,0,14,12.4,6),),1,'wool','axis')
def _(s): m=tyre(s).tr(euler(76,0,0)); lo,_=m.bounds(); return m.tr(None,(8,-lo[1],-lo[2]+.1))
@prop('tyre_half','Покрышка вкопанная',((2,0,6,14,6.5,10),),1,'wool',mode='axis')
def _(s): return tyre(s).tr(euler(90,0,0),(8,.3,8))
@prop('tyre_mess','Покрышки в куче',((1,0,1,15,8,15),),2,'wool')
def _(s): m=Mesh(); r=rn(s); put(m,tyre(s),6,2.1,6.4,0); put(m,tyre(s),11,4.4,9.6,30,-24,18); put(m,tyre(s,18),4.6,5.8,10.6,0,20,-14); return m
def sack(s,mat,sz=(6.4,6.6,5.8)):
    r=rn(s); ph=r.uniform(0,6.28,8); t=np.linspace(0,1,8); seg=11; G=np.zeros((seg,8,3)); a=np.arange(seg)/seg*2*np.pi; pr=[.55,.95,1.0,.93,.74,.42,.13,.24]; yy=[0,.10,.30,.52,.70,.82,.89,1.0]
    for i,q in enumerate(a):
        for j in range(8): k=pr[j]*(1+.10*math.sin(3*q+ph[j])+.07*math.sin(5*q+ph[(j+3)%8])); G[i,j]=(math.cos(q)*k*sz[0]/2,yy[j]*sz[1],math.sin(q)*k*sz[2]/2)
    UV=np.zeros((seg+1,8,2)); UV[...,0]=np.linspace(0,1,seg+1)[:,None]; UV[...,1]=np.array(yy)[None]*.6; m=Mesh(); m.grid(G,UV,mat,True,True); return fixn(m)
@prop('trash_bags','Мешки с мусором',((1,0,1,15,6,15),),3,'wool')
def _(s):
    m=Mesh(); r=rn(s); put(m,sack(s,'plastic_black'),5,-.1,6,r.uniform(0,360),r.normal(0,7),r.normal(0,7)); put(m,sack(s+1,'plastic_black' if s%2 else 'plastic_blue',(5.8,5.6,6.2)),11.2,-.1,8.4,r.uniform(0,360),12,-8); put(m,sack(s+2,'plastic_black',(5.4,5,5.2)),6.6,-.1,11.8,r.uniform(0,360),-10,8); m+=plane(14,14,'paper',.06).tr(R('y',r.uniform(0,360)),(8,0,8)); return m
def bottle(mat): return fixn(lathe([(0,.02),(.72,.02),(.80,.2),(.80,2.9),(.62,3.5),(.30,4.0),(.27,4.9),(.33,4.95),(.33,5.15),(0,5.15)],8,mat,mats=[mat]*3+[mat]*6))
def can(): return fixn(lathe([(0,.02),(.95,.02),(1.0,.1),(1.0,.35),(1.0,1.9),(1.0,2.2),(.92,2.25),(.9,1.6),(0,1.6)],10,'tin_can',mats=['tin_can']*3+['label']+['tin_can']*4))
@prop('bottles','Бутылки',((3,0,3,13,5,13),),3,'glass',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); pts=[]
    while len(pts)<7:
        q=r.uniform(2.5,13.5,2)
        if all(math.dist(q,p)>2.6 for p in pts): pts.append(q)
    for i,(x,z) in enumerate(pts):
        b=bottle('glass_green' if i%2 else 'glass_brown')
        if i<4: put(m,b,x,0,z,r.uniform(0,360))
        else: b.tr(None,(0,-2.5,0)); put(m,b,x,.82,z,r.uniform(0,360),90)
    return m
@prop('cans','Консервные банки',((3,0,3,13,2.4,13),),3,'metal',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); pts=[]
    while len(pts)<7:
        q=r.uniform(2.5,13.5,2)
        if all(math.dist(q,p)>2.5 for p in pts): pts.append(q)
    for i,(x,z) in enumerate(pts): c=can(); put(m,c,x,0,z,r.uniform(0,360)) if i<3 else put(m,c.tr(None,(0,-1.1,0)),x,1.0,z,r.uniform(0,360),90)
    return m
@prop('papers','Газеты и бумаги',((1,0,1,15,.5,15),),3,'wool',nocol=True)
def _(s): m=Mesh(); r=rn(s); [m.__iadd__(plane(12,12,'paper',.06+.07*i,n=3,h=lambda x,z:.12*np.sin(x*.7+i)*np.sin(z*.6)+.12).tr(R('y',r.uniform(0,360)),(8+r.normal(0,1.6),0,8+r.normal(0,1.6)))) for i in range(3)]; return m
def cbox(s,sx,sy,sz,op=True):
    m=Mesh(); t=.22
    for a,w,d in((0,sx,sz),(90,sz,sx),(180,sx,sz),(270,sz,sx)): m+=box(w,sy,t,'cardboard',.03,s+a).tr(None,(0,sy/2,d/2)).tr(R('y',a)); m+=box(w,sz*.42 if 0 else 2.6,t,'cardboard',.03,s+a).tr(None,(0,1.3,0)).tr(R('x',62 if a%180 else 74)).tr(None,(0,sy,d/2)).tr(R('y',a))
    m+=box(sx,t,sz,'cardboard',.03,s).tr(None,(0,.2,0)); return m
@prop('cardboard','Картонные коробки',((1,0,1,15,6,15),),2,'wool')
def _(s): m=Mesh(); r=rn(s); put(m,cbox(s,7,5.4,5.6),5.4,0,6,14); put(m,cbox(s+3,5.4,4.4,5),11.4,2.6,11,40,90); put(m,box(9,.3,7,'cardboard',.03,s),10,.25,4.4,-24); return m
@prop('leaves_pile','Опавшие листья',((0,0,0,16,1,16),),3,'grass',nocol=True)
def _(s): m=Mesh(); r=rn(s); [m.__iadd__(plane(19-3.5*i,19-3.5*i,'leaves',.07+.30*i,n=4,h=lambda x,z:(1.0*i*.5+.15)*np.exp(-(x*x+z*z)/36)+.12*np.sin(x+i)*np.sin(z)).tr(R('y',r.uniform(0,360)),(8,0,8))) for i in range(4)]; return m
@prop('trash_pile','Куча мусора',((1,0,1,15,4,15),),3,'wool')
def _(s):
    m=mound(6.6,2.6,'char',s,9,.3).tr(None,(8,0,8)); r=rn(s); hf=lambda x,z:max(0,2.6*(1-(math.hypot(x,z)/6.6)**2.2)); 
    put(m,sack(s,'plastic_black',(5.4,5,5)),6,1.2,6.6,r.uniform(0,360),18,10); scatter(m,r,4,lambda q:can().tr(euler(q.uniform(0,360),q.uniform(0,360),0)),6,0,hf); scatter(m,r,4,lambda q:bottle('glass_green' if q.random()<.5 else 'glass_brown').tr(euler(90+q.normal(0,14),q.uniform(0,360),0)),6,0,hf); scatter(m,r,4,lambda q:box(q.uniform(3,7),.25,q.uniform(3,5),'cardboard',.03,int(q.integers(1e9))).tr(euler(q.normal(0,14),q.uniform(0,360),q.normal(0,14))),5,0,hf); scatter(m,r,3,cchunk(1,2.4),6,0,hf); scatter(m,r,3,lambda q:box(q.uniform(5,9),.5,1.6,'wood',.06,int(q.integers(1e9))).tr(euler(q.normal(0,12),q.uniform(0,360),q.normal(0,14))),5,0,hf)
    m+=plane(15,15,'paper',.07).tr(R('y',r.uniform(0,360)),(8,0,8)); m+=plane(19,19,'grit',.05).tr(None,(8,0,8)); return m
@prop('cable_floor','Кабель на полу',((0,0,4,16,.8,12),),1,'wool','axis',nocol=True)
def _(s): m=Mesh(); [m.__iadd__(tube([(x,.42+.05*i,8+(i-1)*1.3+1.5*math.sin(x/16*6.283+i*.0)*(.6+.3*i)) for x in np.linspace(0,16,11)],.4-.06*i,['rubber','char','rubber'][i],6)) for i in range(3)]; return m
@prop('cable_coil','Моток кабеля',((2,0,2,14,2.4,14),),1,'wool')
def _(s): r=rn(s); p=[((5.0+.5*math.sin(t*1.7)+.4*math.sin(t*.37))*math.cos(t)+8,.45+.18*(t/6.283)+.2*math.sin(t*2.3),(5.0+.5*math.sin(t*1.3+1)+.4*math.sin(t*.41))*math.sin(t)+8) for t in np.linspace(0,6.283*6,96)]; return tube(p,.42,'rubber',5,True)
# ============ наклейки
def decal(mat,wall):
    def f(s):
        m=Mesh()
        if wall: m.add([(16,0,.12),(0,0,.12),(0,16,.12),(16,16,.12)][::-1] if 0 else [(0,0,.12),(16,0,.12),(16,16,.12),(0,16,.12)],[(0,1),(1,1),(1,0),(0,0)],mat)
        else: m+=plane(16,16,mat,.10).tr(None,(8,0,8))
        return m
    return f
for i,(id_,nm,w_) in enumerate((('decal_leak','Подтёки на стене',1),('decal_crack','Трещины на стене',1),('decal_moss','Мох на стене',1),('decal_bullets','Следы пуль на стене',1),('decal_soot','Копоть на стене',1),('decal_oil','Пятно масла на полу',0),('decal_mud','Грязь на полу',0),('decal_soot_floor','Горелое пятно на полу',0),('decal_moss_floor','Мох на полу',0),('decal_crack_floor','Трещины на полу',0))):
    prop(id_,nm,((0,0,0,16,16,.6),) if w_ else ((0,0,0,16,.6,16),),1,'grass','axis' if w_ else 'free',rt='translucent',hard=.2,nocol=True,decal=True)(decal(id_.replace('_floor',''),w_))
# ============ заколоченные дома, следы, сцепка
def nailed(m,r,rows,W=17,z=.75,th=.55,wd=2.5):
    for i,(y,a) in enumerate(rows): put(m,box(W+r.uniform(-1.5,2),wd*r.uniform(.85,1.12),th,'wood' if r.random()<.65 else 'wood_dark',.12,int(r.integers(1e9))),8+r.normal(0,.7),y,z+.45*(i%2),0,0,a+r.normal(0,1.6))
@prop('boards_window','Доски на окне',((0,0,0,16,16,2),),4,'wood','axis',nocol=True)
def _(s): m=Mesh(); r=rn(s); nailed(m,r,[(3,2),(7,-5),(11,3),(14,-2)] if s%2 else [(2.6,-3),(6.5,6),(10.4,-2),(13.8,4)]); (put(m,box(20,2.3,.5,'wood_dark',.12,s),8,8,1.75,0,0,38 if s%3 else -36)); return m
@prop('boards_door','Дверь заколочена досками',((0,0,0,16,16,2),),2,'wood','axis')
def _(s): m=Mesh(); r=rn(s); nailed(m,r,[(4,-6),(10,5),(16,-3),(22,7),(28,-4)],20); put(m,box(30,2.4,.55,'wood_dark',.12,s),8,15,1.9,0,0,58); return m
@prop('barricade','Баррикада у двери: упоры и доски',((0,0,0,16,16,5),),2,'wood','axis')
def _(s):
    m=Mesh(); r=rn(s); nailed(m,r,[(6,3),(13,-4),(20,3),(26,-2)],21,.6)
    for x in(3.5,12.5): put(m,box(1.7,25,1.5,'wood_dark',.14,int(r.integers(1e9))),x,10.2,6.4,0,-30)
    put(m,box(15,1.6,1.6,'wood',.14,s),8,.8,12.4,r.normal(0,4)); return m
@prop('boards_torn','Выломанные доски',((0,0,0,16,16,2),),3,'wood','axis',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); put(m,box(6,2.4,.55,'wood',.12,s),2.0,13.4,.8,0,0,-24); put(m,box(5,2.4,.55,'wood_dark',.12,s+1),14.2,9.8,.8,0,0,38); put(m,box(7,2.4,.55,'wood',.12,s+2),2.6,4.2,1.0,0,0,-52)
    for i in range(3): put(m,box(r.uniform(6,13),.55,2.3,'wood' if i else 'wood_dark',.12,int(r.integers(1e9))),8+r.normal(0,3),.35+.45*i,9+r.normal(0,2),r.uniform(0,180),r.normal(0,3),r.normal(0,5))
    return m
@prop('shells','Стреляные гильзы',((2,0,2,14,.4,14),),3,'metal',nocol=True)
def _(s):
    m=Mesh(); r=rn(s)
    for i in range(26): a=r.uniform(0,6.28); d=6.6*r.random()**.6; L=.95; t=r.uniform(0,6.28); x,z=8+math.cos(a)*d,8+math.sin(a)*d; m+=tube([(x-math.cos(t)*L/2,.17,z-math.sin(t)*L/2),(x+math.cos(t)*L/2,.17,z+math.sin(t)*L/2)],.17,'brass',5,True)
    return m
@prop('candles','Огарки свечей',((4,0,4,12,3,12),),2,'wool',nocol=True)
def _(s):
    m=Mesh(); r=rn(s)
    for x,z,h in((6.4,7,2.4),(9.4,6.4,1.2),(8.2,9.6,3.1),(10.6,9.4,.7)): m+=fixn(lathe([(0,.0),(1.25,.0),(.9,.28),(.5,.4),(.5,h),(.42,h+.1),(0,h-.05)],9,'wax')).tr(None,(x,0,z)); m+=tube([(x,h,z),(x+.08,h+.45,z)],.05,'char',4)
    return m
@prop('glass_floor','Битое стекло на полу',((1,0,1,15,.4,15),),2,'glass',nocol=True)
def _(s):
    m=Mesh(); r=rn(s)
    for i in range(24): a=r.uniform(0,6.28); d=7*r.random()**.6; k=r.uniform(.5,1.6); q=[r.uniform(0,6.28)]; q=sorted(r.uniform(0,6.28,3)); m.add([(8+math.cos(a)*d+math.cos(t)*k,.08+.1*r.random(),8+math.sin(a)*d+math.sin(t)*k) for t in q][::-1],[(.2,.05),(.3,.05),(.25,.12)],'glass_green')
    return m
@prop('coupler','Автосцепка СА-3 (между вагонами)',((0,5,5,16,13,11),),1,'metal','axis',hard=4)
def _(s):
    m=Mesh(); c=-0.0; Y=9.8      # сцепка на границе клеток: центр в x=0
    for sg in(-1,1):
        o=Mesh(); o+=box(11,2.5,2.4,'rust',.25,s).tr(None,(9.6,0,0)); o+=box(3.4,4.4,5.6,'rust',.45,s+1).tr(None,(3.6,0,0)); o+=box(3.6,4.0,1.9,'rust',.4,s+2).tr(euler(0,16,0),(1.0,0,1.9)); o+=box(2.4,3.6,1.5,'rust',.4,s+3).tr(euler(0,-22,0),(1.6,0,-2.1)); o+=box(1.3,6.0,.9,'rust',.2,s+4).tr(None,(5.4,-1.0,0)); o+=box(1.6,5.6,6.4,'paint_gray',.25,s+5).tr(None,(12.6,-.4,0))
        for k in range(5): o+=box(.7,.7,.45,'rust',.1,s+k).tr(None,(6.2,-3.2-k*.72,1.7+(k%2)*.12))
        o+=tube([(13,3.6,5.6),(8.8,3.4,5.7),(6.0,2.8,4.2),(5.4,-.4,2.6)],.28,'paint_yellow',5); m+=o.tr(R('y',0 if sg>0 else 180))
    for zz,sg in((-3.4,1),(3.4,-1)): m+=tube([(-13+t*26,-.5-5.4*math.sin(t*math.pi)**.8,zz+.6*sg*math.sin(t*6.28)) for t in np.linspace(0,1,13)],.55,'rubber',7); m+=box(2.2,1.5,1.5,'tin_can',.2,s).tr(None,(0,-5.8,zz)); [m.__iadd__(tube([(x,-.6,zz),(x*1.0,1.2,zz)],.4,'paint_red',6,True)) for x in(-12.6,12.6)]
    return m.tr(None,(8,Y,8))   # одна свободная клетка между вагонами
# ============ останки
def skull(r):
    m=Mesh(); a=np.linspace(-1.35,1.57,8); m+=lathe([(max(.02,2.05*math.cos(t)),2.0*math.sin(t)) for t in a],14,'wax',noise=lambda G:G*np.array([1.18,1,.92])); m+=box(1.7,1.5,2.0,'wax',.45,1).tr(None,(1.75,-1.25,0)); m+=box(1.3,.55,1.7,'wax',.2,2).tr(euler(0,0,-12),(1.9,-2.35,0))
    for z in(-.72,.72): m+=box(.5,.85,.85,'char',.3,3).tr(None,(2.18,-.12,z))
    m+=box(.4,.55,.38,'char',.12,4).tr(None,(2.5,-.95,0)); m+=box(.25,.16,1.35,'char',.05,5).tr(None,(2.62,-1.78,0)); return m.tr(np.diag([.84,.84,.84]))
def limb(pts,r,mat,sq=.72,seg=9):
    m=tube(pts,r,mat,seg,True); lo=min(p[1] for p in pts); return m.tr(np.diag([1,sq,1]),(0,0,0))
def shoe(seed): m=box(4.3,1.5,1.7,'rubber',.4,seed).tr(None,(1.1,.8,0)); m+=box(1.9,2.6,1.7,'rubber',.4,seed+1).tr(None,(-.35,1.9,0)); return m
def hand(r,p,a):
    m=Mesh()
    for i in range(4): t=math.radians(a+(i-1.5)*16); m+=tube([(p[0],.45,p[2]),(p[0]+1.1*math.cos(t),.55,p[2]+1.1*math.sin(t)),(p[0]+2.0*math.cos(t),.22,p[2]+2.0*math.sin(t))],.17,'wax',4)
    return m
@prop('remains','Останки человека',((0,0,3,16,3,13),),3,'wool','free',hard=1,nocol=True)
def _(s):
    m=Mesh(); r=rn(s); k=s%3; cl=['burlap_olive','burlap_gray','burlap'][k]; pt=['burlap_gray','burlap_olive','char'][k]
    m+=lathe([(.1,-5.6),(2.5,-5.0),(2.7,-2),(3.0,1.5),(3.3,4.2),(2.2,5.6),(1.0,6.1)],12,cl,noise=lambda G:G+np.random.default_rng(s).normal(0,.13,G.shape)).tr(R('z',-90)@np.eye(3)).tr(np.diag([1,.62,1.1]),(9.5,1.75,8))
    m+=limb([(4.6,1.9,6.7),(1.2,3.2+k,5.6),(-1.5,1.6,5.2),(-5.4,1.2,5.6)],[1.6,1.35,1.2,1.0],pt); m+=limb([(4.6,1.9,9.3),(1.4,1.9,10.6),(-1.6,1.5,11.4),(-5.0,1.2,10.2+k)],[1.6,1.35,1.2,1.0],pt)
    m+=shoe(s).tr(euler(0,180,78),(-5.7,1.0,5.6)); m+=shoe(s+3).tr(euler(0,165,20),(-5.6,.1,10.2+k))
    m+=limb([(14.2,1.9,5.4),(12.2,1.6,3.2),(12.8+k,1.2,.6)],[1.15,.95,.8],cl); m+=hand(r,(12.9+k,0,0.2),-80); m+=limb([(14.2,1.9,10.6),(16.6,1.4,12.6),(19.0,1.1,11.6-k)],[1.15,.95,.8],cl); m+=hand(r,(19.3,0,11.5-k),-20)
    m+=tube([(15.0,1.3,8),(17.0,1.2,8)],.55,'wax',6); m+=skull(r).tr(euler([70,-60,20][k],r.uniform(-25,25),0),(19.2,2.0,8+r.normal(0,.4)))
    for i in range(4): m+=tube([(11.2+i*.9,2.6,6.9),(11.2+i*.9,3.15,8),(11.2+i*.9,2.6,9.1)],.2,'wax',4)
    return m
@prop('remains_sitting','Останки: сидит у стены',((2,0,0,14,14,8),),2,'wool','axis',hard=1,nocol=True)
def _(s):
    m=Mesh(); r=rn(s); k=s%2; cl=['burlap_gray','burlap_olive'][k]; pt=['burlap_olive','burlap'][k]
    m+=lathe([(.1,-.2),(2.7,.2),(2.6,3),(3.1,7),(2.3,8.6),(1.0,9.3)],12,cl,noise=lambda G:G+np.random.default_rng(s).normal(0,.12,G.shape)).tr(np.diag([1.1,1,.66])).tr(euler(-10,0,0),(8,.6,3.6))
    m+=limb([(6.6,1.9,4.4),(5.4,1.9,9.2),(5.0,1.6,13.4),(4.6,1.3,17.4)],[1.6,1.4,1.2,1.0],pt); m+=limb([(9.4,1.9,4.4),(10.6,8.8,8.2),(10.9,5.4,10.6),(11.2,1.6,12.4)],[1.6,1.35,1.2,1.0],pt,1.0)
    m+=shoe(s).tr(euler(0,-90,70),(4.6,.8,17.6)); m+=shoe(s+3).tr(euler(0,-80,0),(11.3,0,12.6))
    m+=limb([(4.9,8.4,3.4),(3.0,5.4,4.0),(2.6,1.4,6.0)],[1.15,.95,.8],cl,1.0); m+=hand(r,(2.6,0,6.4),80); m+=limb([(11.1,8.4,3.4),(12.8,5.2,4.6),(10.2,3.6,7.2)],[1.15,.95,.8],cl,1.0)
    m+=tube([(8,9.4,2.6),(8,11.2,3.0)],.55,'wax',6); m+=skull(r).tr(euler(0,-90,0)).tr(euler(34,0,[18,-22][k]),(8+[.5,-.7][k],11.9,4.0)); return m
@prop('body_tarp','Тело под брезентом',((0,0,2,16,6,14),),2,'wool','free',hard=1,nocol=True)
def _(s):
    r=rn(s); n=26; X=np.linspace(-9,21,n+1); Z=np.linspace(-7,7,15); q=np.random.default_rng(s); P=np.zeros((n+1,15,3)); P[...,0]=X[:,None]+8-6; P[...,2]=Z[None]+8+q.normal(0,.35,(n+1,15)); f=np.interp(X,[-9,-7.5,-5,0,6,11,13.5,17,19,21],[.0,2.9,2.4,2.1,3.3,3.4,2.2,3.2,2.6,0]); w=np.interp(X,[-9,-6,0,8,14,17,21],[2.6,3.0,3.4,4.4,2.4,2.5,2.2]); P[...,1]=.25+f[:,None]*np.clip(1-(np.abs(Z)[None]/w[:,None])**2.4,0,1)+np.abs(q.normal(0,.16,(n+1,15)))*(np.abs(Z)[None]<6.5)
    U=np.stack(np.broadcast_arrays(X[:,None]/16,Z[None]/16),-1).astype(float); m=Mesh(); m.grid(P,U,['burlap_olive','plastic_blue'][s%2],False,True)
    for z in(6.6,9.6): m+=shoe(s+int(z)).tr(euler(0,180,82),(-6.6,.9,z))
    m+=chunk((2.6,1.5,2.2),s,'brick').tr(None,(16,.7,2.6)); m+=chunk((2.2,1.6,2.6),s+1,'concrete').tr(None,(4,.8,13.6)); return m
for id_,nm,mt,w_ in (('decal_blood','Засохшая кровь на стене','decal_blood',1),('decal_blood_floor','Засохшая лужа крови','decal_blood_pool',0),('decal_blood_drag','Кровавый след (волокли)','decal_blood_drag',0),('decal_claws','Следы когтей на стене','decal_claws',1),('decal_text_out','Надпись «Не открывать!»','decal_text_out',1),('decal_text_help','Надпись «Есть живые»','decal_text_help',1),('decal_text_dead','Надпись «Живых нет»','decal_text_dead',1),('decal_text_in','Надпись «Они внутри»','decal_text_in',1)):
    prop(id_,nm,((0,0,0,16,16,.6),) if w_ else ((0,0,0,16,.6,16),),1,'grass','axis' if w_ or 'drag' in id_ else 'free',rt='translucent',hard=.2,nocol=True,decal=True)(decal(mt,w_))
# ============ быт и двор: размеры настоящие, 1 м = 17,9 точки
def bx(m,sx,sy,sz,mat,x,y,z,ry=0,rx=0,rz=0,bev=.15,seed=0): m+=box(sx,sy,sz,mat,bev,seed+int(abs(x*7+y*13+z*29))).tr(euler(rx,ry,rz),(x,y,z)); return m
def card(m,P,mat,uv=((0,1),(1,1),(1,0),(0,0)),two=False): m.add(P,uv,mat); two and m.add(P[::-1],uv[::-1],mat); return m
def pot(mat,r_=2.6,h=3.2,lid=True):
    m=fixn(lathe([(0,0),(r_*.94,0),(r_,.3),(r_,h),(r_+.25,h+.1),(r_-.05,h+.15)]+([(r_-.2,h+.35),(.5,h+.8),(.5,h+1.15),(.02,h+1.3)] if lid else [(r_-.25,h),(r_-.25,.5),(.02,.5)]),14,mat)); [m.__iadd__(tube([(sg*(r_-.1),h*.72,-.7),(sg*(r_+.75),h*.8,-.5),(sg*(r_+.75),h*.8,.5),(sg*(r_-.1),h*.72,.7)],.18,mat,5)) for sg in(-1,1)]; return m
def kettle(mat): m=fixn(lathe([(0,0),(2.5,0),(2.7,.4),(2.3,2.2),(1.2,3.0),(.5,3.2),(.45,3.6),(.02,3.7)],14,mat)); m+=tube([(2.2,1.2,0),(3.6,2.2,0),(4.1,3.3,0)],[.5,.34,.26],mat,7); m+=tube([(-1.6,2.8,0),(-1.2,5.0,0),(1.2,5.0,0),(1.6,2.8,0)],.18,mat,5); return m
def plate(r_=2.1,mat='enamel'): return fixn(lathe([(0,.12),(r_*.6,.12),(r_,.45),(r_,.55),(r_*.62,.24),(.02,.22)],14,mat))
def mug(mat='enamel'): m=fixn(lathe([(0,0),(.85,0),(.9,1.7),(.78,1.7),(.74,.3),(.02,.3)],10,mat)); m+=tube([(.85,1.4,0),(1.45,1.2,0),(1.4,.6,0),(.85,.4,0)],.11,mat,4); return m
def jar(k,h=4.2,r_=1.45): m=lathe([(0,.05),(r_*.95,.05),(r_,.5),(r_,h*.74),(r_*.72,h*.88),(r_*.72,h*.93)],12,['jar_green','jar_red','jar_dark'][k%3]); m+=lathe([(r_*.78,h*.93),(r_*.78,h),(.02,h+.05)],12,'tin_can'); return fixn(m)
def heap(mat,s,R_=6,H=3.2,sq=1.7): return mound(R_,H,mat,s,14,.55,sq)
def legs4(m,w,d,h,mat='wood',th=1.1): [bx(m,th,h,th,mat,8+a*(w/2-th),h/2,8+b*(d/2-th)) for a in(-1,1) for b in(-1,1)]; return m
def chair_(s,miss=False):
    m=Mesh(); r=rn(s)
    for i,(a,b) in enumerate(((-1,1),(1,1),(-1,-1),(1,-1))):
        if miss and i==0: continue
        h=16.2 if b<0 else 7.6; bx(m,.95,h,.95,'wood_dark',a*3.1,h/2,b*3.0)
    bx(m,7.4,.7,7.2,'wood_dark',0,8,0); [bx(m,6.2,1.5,.5,'wood_dark',0,y,-3.0) for y in(12,15.2)]; [bx(m,.5,.6,6,'wood_dark',a*3.1,4,0) for a in(-1,1)]; return m
@prop('table_laid','Стол накрытый, брошенный обед',((0,0,2,16,13.6,14),),3,'wood',hard=1.5)
def _(s):
    m=Mesh(); r=rn(s); legs4(m,17,12,12.6); bx(m,17.6,.8,12.6,'wood',8,12.9,8); c=['cloth_white','cloth_blue','cloth_red'][s%3]; Y=13.38
    card(m,[(-.9,Y,14.5),(16.9,Y,14.5),(16.9,Y,1.5),(-.9,Y,1.5)],c); L=3.2
    for a,b in(((-.95,14.5),(16.95,14.5)),((16.95,14.5),(16.95,1.5)),((16.95,1.5),(-.95,1.5)),((-.95,1.5),(-.95,14.5))): card(m,[(a[0],Y-L+r.uniform(-.8,.8),a[1]),(b[0],Y-L+r.uniform(-.8,.8),b[1]),(b[0],Y,b[1]),(a[0],Y,a[1])],c,((0,.2),(1,.2),(1,0),(0,0)),True)
    for i in range(2+s%2): put(m,plate(),3.6+i*4.6,Y,10.2-(i%2)*5); put(m,mug(['enamel','tin_can'][i%2]),5.8+i*4,Y,6.2+(i%2)*3.4,r.uniform(0,360))
    put(m,pot('enamel' if s%2 else 'iron',2.2,2.6),13,Y,8.2); bt=fixn(lathe([(0,0),(.85,0),(.9,.3),(.9,3.0),(.34,4.0),(.34,5.0),(.02,5.05)],10,'glass_green')); put(m,bt,8.2,Y+(.9 if s%3==1 else 0),4.0,30,0,90 if s%3==1 else 0); bx(m,2.4,1.2,1.5,'cardboard',10.4,Y+.6,11.6,24,bev=.5); return m
@prop('table_over','Опрокинутый стол',((1,0,1,15,12,15),),2,'wood')
def _(s): m=Mesh(); legs4(m,17,12,12.6); bx(m,17.6,.8,12.6,'wood',8,12.9,8); m.f=m.f if s%2 else m.f; m.tr(None,(-8,-13.3,-8)).tr(euler([-90,-128][s%2],0,0)); lo,hi=m.bounds(); m.tr(None,(8,-lo[1],8-(lo[2]+hi[2])/2)); r=rn(s); put(m,plate(),2,0,14.5,0,0,8); scatter(m,r,6,cchunk(.4,1.1,('enamel',)),7); return m
@prop('chair_over','Сломанный стул',((2,0,2,14,7,14),),3,'wood',nocol=True)
def _(s): m=chair_(s,s%3!=0); m.tr(euler([90,90,-78][s%3],[0,40,10][s%3],[0,0,14][s%3])); lo,hi=m.bounds(); m.tr(None,(8,-lo[1],8-(lo[2]+hi[2])/2)); s%3 and bx(m,.95,7.4,.95,'wood_dark',13.4,.5,4,30,0,90); return m
@prop('suitcase','Чемодан',((2,0,3,14,9,13),),3,'wool')
def _(s):
    m=Mesh(); r=rn(s); k=s%3
    if k<2:
        o=Mesh(); bx(o,12.5,8.6,3.6,'leather',0,4.3,0,bev=.5); [bx(o,.5,8.8,3.8,'cardboard',a*3.6,4.3,0) for a in(-1,1)]; [bx(o,.9,.8,.4,'tin_can',a*2.6,7.6,1.9) for a in(-1,1)]; o+=tube([(-1.5,8.6,0),(-1.2,9.6,0),(1.2,9.6,0),(1.5,8.6,0)],.25,'leather',5); m+=o.tr(euler(0,r.uniform(-14,14),0),(8,0,8)) if k==0 else o.tr(euler(-90,0,0)).tr(euler(0,20,0),(8,1.9,12))
    else:
        bx(m,12.5,2.4,8.6,'leather',8,1.2,8,bev=.4); bx(m,12.5,8.2,1.6,'leather',8,5.6,3.0,0,-14,bev=.4); put(m,heap('cloth_white',s,5,1.7),7,2.2,8.4); put(m,heap('cloth_red',s+3,3.2,1.5),10,2.4,9); put(m,heap('cloth_blue',s+5,3.4,.8),14.5,0,14.6); bx(m,2.4,.3,3.2,'photo',3.6,3.2,10.4,30)
    return m
@prop('basket','Корзина',((3,0,3,13,8,13),),2,'wood')
def _(s):
    m=fixn(lathe([(0,.1),(3.8,.1),(4.6,1.4),(5.1,5.0),(5.5,5.3),(4.8,5.3),(4.3,1.4),(.02,1.0)],16,'straw')).tr(None,(8,0,8)); m+=tube([(2.8,5.1,8),(4,9.4,8),(8,11.2,8),(12,9.4,8),(13.2,5.1,8)],.45,'straw',6); r=rn(s)
    for i in range(13): a=r.uniform(0,6.28); d=3.6*r.random()**.5; m+=chunk((2.0,1.6,1.7),s*50+i,['bark','cloth_red'][s%2],16).tr(euler(0,r.uniform(0,360),0),(8+math.cos(a)*d,3.7+r.uniform(0,1.2),8+math.sin(a)*d))
    return m
@prop('jars','Банки с соленьями',((2,0,2,14,5,14),),4,'glass',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); pts=[]
    while len(pts)<6:
        q=r.uniform(3,13,2)
        if all(np.hypot(*(q-p))>3.3 for p in pts): pts.append(q)
    for i,(x,z) in enumerate(pts): h=r.choice([3.0,4.2,5.4]); o=jar(int(r.integers(3)),h,1.1+h*.09); m+=(o.tr(euler(90,r.uniform(0,360),0),(x,1.55,z)) if i==5 else o.tr(None,(x,0,z)))
    return m
@prop('pots','Кастрюли и чайник',((2,0,2,14,6,14),),3,'metal',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); k=s%3; put(m,pot(['enamel','iron','tin_can'][k],3.2,4.2,k!=2),5.2,0,6); put(m,kettle(['iron','enamel','enamel'][k]),11.4,0,9.6,r.uniform(0,360)); put(m,mug(),5.2,0,12.4); o=fixn(lathe([(0,0),(2.6,0),(3.0,.8),(2.8,.8),(2.5,.25),(.02,.25)],14,'iron')); o+=tube([(2.8,.6,0),(7,1.1,0)],.3,'iron',5); put(m,o,10.6,0,3.6,200+r.uniform(-20,20)); return m
@prop('books','Книги и журналы',((2,0,2,14,4,14),),3,'wool',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); y=0
    for i in range(5+s%3): h=r.uniform(.45,1.0); c=['cloth_red','cloth_blue','leather','paint_green','cardboard'][int(r.integers(5))]; a=r.uniform(-24,24); o=Mesh(); bx(o,4.6,h,6.4,c,0,h/2,0,bev=.08); bx(o,4.3,h*.72,6.2,'paper' if 0 else 'cloth_white',.28,h/2,0,bev=.02); m+=o.tr(euler(0,a,0),(5.6+r.normal(0,.3),y,6.4)); y+=h
    for x,z,a in((11.8,9,40),(9.8,13,-20)): o=Mesh(); [o.__iadd__(box(4.4,.5,6.2,'cloth_white',.1,2).tr(euler(0,0,sg*9),(sg*2.2,.5,0))) for sg in(-1,1)]; bx(o,9.0,.14,6.5,['cloth_red','cloth_blue'][s%2],0,.1,0); m+=o.tr(euler(0,a+r.uniform(-20,20),0),(x,0,z))
    return m
@prop('lamp_kerosene','Керосиновая лампа',((5,0,5,11,8,11),),2,'metal',nocol=True)
def _(s): m=fixn(lathe([(0,0),(2.0,0),(2.1,.4),(1.9,1.8),(1.1,2.3),(1.1,2.8)],14,['tin_can','paint_green'][s%2])); m+=fixn(lathe([(1.0,2.8),(1.75,4.0),(1.6,5.4),(.9,6.4),(.7,6.4)],12,'glass_brown')); m+=fixn(lathe([(1.0,6.3),(1.0,7.0),(.02,7.5)],12,'tin_can')); [m.__iadd__(tube([(a*1.7,1.8,0),(a*2.2,4,0),(a*1.1,6.9,0)],.13,'tin_can',4)) for a in(-1,1)]; m+=tube([(-1.8,5,0),(-1.6,8.6,0),(1.6,8.6,0),(1.8,5,0)],.09,'tin_can',4); return m.tr(None,(8,0,8))
@prop('mattress','Матрас на полу',((0,0,1,16,2.6,15),),3,'wool',nocol=True)
def _(s):
    r=rn(s); n=15; X=np.linspace(-9,24.6,n); Z=np.linspace(1,15,8); P=np.zeros((n,8,3)); P[...,0]=X[:,None]; P[...,2]=Z[None]; e=np.minimum(np.minimum(X-X[0],X[-1]-X)[:,None],np.minimum(Z-Z[0],Z[-1]-Z)[None]); P[...,1]=np.where(e<.1,.05,2.2+.35*np.sin(X*.5)[:,None]*np.cos(Z*.7)[None]+r.normal(0,.08,(n,8))); U=np.zeros((n,8,2)); U[...,0]=np.linspace(0,1,8)[None]; U[...,1]=np.linspace(0,1,n)[:,None]; m=Mesh(); m.grid(P,U,'mattress',False,True)
    bx(m,6.2,1.9,10.5,'cloth_white',20.6,3.0,8,r.uniform(-14,14),bev=.8); k=s%3
    if k: o=heap(['cloth_blue','burlap_olive'][k-1],s,8.6,1.7,3.0); m+=o.tr(np.diag([1.1,1,.82]),(2.5 if k==1 else 6,1.7,8.6))
    return m
@prop('clothes','Ворох одежды',((2,0,2,14,3,14),),3,'wool',nocol=True)
def _(s): m=Mesh(); r=rn(s); C=['cloth_blue','cloth_red','cloth_white','burlap_olive','burlap_gray']; [put(m,heap(C[(s+i)%5],s*9+i,r.uniform(3.2,5.4),r.uniform(1.2,2.8),2.2),8+r.normal(0,2.3),-.1,8+r.normal(0,2.3)) for i in range(4)]; return m
@prop('boots_pair','Обувь у порога',((3,0,4,13,6,12),),3,'wool',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); c=['rubber','burlap_gray','leather'][s%3]; h=[6.2,5.6,2.4][s%3]
    for x,a in((5.6,-6),(10.4,14)): o=Mesh(); bx(o,1.9,1.5,4.8,c,0,.75,.9,bev=.5); o+=lathe([(1.05,.8),(1.0,h*.6),(1.25,h),(1.05,h),(.02,h-1)],10,c).tr(None,(0,0,-.6)); m+=o.tr(euler(0,a+r.uniform(-8,8),0),(x,0,8)) if not (x>8 and s%3==0) else o.tr(euler(90,70,0),(11,1.1,9))
    return fixn(m) if 0 else m
@prop('rug_runner','Половик (кладётся дорожкой)',((0,0,2,16,.4,14),),1,'wool','axis',hard=.3,nocol=True)
def _(s): m=Mesh(); n=8; P=np.zeros((n+1,3,3)); X=np.linspace(0,16,n+1); P[...,0]=X[:,None]; P[...,2]=np.array([2.4,8,13.6])[None]; P[...,1]=(.16+.12*np.sin(X*2*np.pi/16*2))[:,None]; U=np.zeros((n+1,3,2)); U[...,1]=(X/16)[:,None]; U[...,0]=np.array([0,.5,1])[None]; m.grid(P,U,'rug',False,True); return m
@prop('wheelbarrow','Тачка',((1,0,3,15,11,13),),2,'metal')
def _(s):
    m=Mesh(); T=[(-7,9.6,-4.6),(5.2,9.6,-4.6),(5.2,9.6,4.6),(-7,9.6,4.6)]; B=[(-4.6,5,-3),(2.6,5,-3),(2.6,5,3),(-4.6,5,3)]; c=['zinc','paint_green'][s%2]
    for i in range(4): a,b=i,(i+1)%4; card(m,[B[a],B[b],T[b],T[a]],c,two=True)
    card(m,B[::-1],c,two=True); [m.__iadd__(tube([(9.2,2.7,a*.7),(3,4.8,a*2.6),(-6,5.6,a*3.4),(-13.4,8.0,a*4.2)],.42,'rust',6)) for a in(-1,1)]; [m.__iadd__(tube([(-5.6,5.6,a*3.2),(-7.4,.3,a*3.6)],.4,'rust',5)) for a in(-1,1)]; w=lathe([(2.7,-.7),(2.7,.7),(1.9,.55),(1.9,-.55),(2.7,-.7)],16,'rubber',smooth=False); fixn(w); m+=w.tr(R('x',90),(9.2,2.7,0)); m+=tube([(9.2,2.7,-1),(9.2,2.7,1)],1.0,'rust',8,True); s%2 and put(m,heap('sand',s,4.2,1.8),-1,5.6,0); return m.tr(R('y',0),(9.4,0,8))
@prop('tub','Корыто',((0,0,3,16,5.6,13),),2,'metal')
def _(s):
    m=Mesh(); a=np.arange(18)/18*2*np.pi; pr=[(6.4,.1,3.4),(7.6,1.2,4.0),(8.6,5.2,4.9),(9.2,5.5,5.4),(8.3,5.2,4.6),(7.2,1.3,3.7),(.1,1.0,.1)]; G=np.zeros((18,len(pr),3))
    for j,(rx,y,rz) in enumerate(pr): q=np.sign(np.cos(a))*np.abs(np.cos(a))**.6,np.sign(np.sin(a))*np.abs(np.sin(a))**.6; G[:,j]=np.stack([q[0]*rx,np.full(18,y),q[1]*rz],1)
    UV=np.zeros((19,len(pr),2)); UV[...,0]=np.linspace(0,1,19)[:,None]; UV[...,1]=np.linspace(0,1,len(pr))[None]; m.grid(G,UV,'zinc',True,True); [m.__iadd__(tube([(b*8.6,4.4,-1.4),(b*10,4.0,-1),(b*10,4.0,1),(b*8.6,4.4,1.4)],.24,'zinc',5)) for b in(-1,1)]; s%2 and put(m,heap('cloth_white',s,5.6,2.4),0,1.4,0); return m.tr(None,(8,0,8))
@prop('scarecrow','Пугало',((3,0,5,13,16,11),),2,'wood','free',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); bx(m,1.1,31,1.1,'wood_dark',8,15.5,8); bx(m,20,1.0,1.0,'wood_dark',8,23.2,8.6,0,0,r.uniform(-4,4)); c=['burlap_gray','burlap_olive'][s%2]
    m+=lathe([(3.4,10.5),(3.0,16),(2.6,21),(3.2,23.6),(1.0,24.6)],10,c,noise=lambda G:G+np.random.default_rng(s).normal(0,.22,G.shape)).tr(np.diag([1.1,1,.66]),(8,0,8.4)); m+=lathe([(3.2,10.5),(2.8,16),(2.4,21)],10,c).tr(np.diag([1.08,1,.62]),(8,0,8.4)) if 0 else Mesh()
    for a in(-1,1): m+=tube([(8+a*2,23.2,8.6),(8+a*6,22.6,8.6),(8+a*9,21.4,8.7)],[1.7,1.4,1.5],c,8); [m.__iadd__(tube([(8+a*9,21.2,8.7),(8+a*(10.2+r.uniform(0,1.4)),19.6+r.uniform(-1.4,1.2),8.7+r.uniform(-1,1))],.12,'straw',3)) for _ in range(6)]
    m+=lathe([(.02,-2.3),(1.6,-1.9),(2.2,0),(1.7,1.8),(.02,2.2)],12,'burlap').tr(None,(8,27.4,8.4)); m+=lathe([(4.2,.0),(4.1,.35),(2.2,.6),(1.9,2.7),(.02,3.0)],14,'straw').tr(euler(8,0,-9),(8,28.4,8.4)); [bx(m,.7,.7,.3,'char',8+a*.85,27.8,10.6) for a in(-1,1)]; return fixn(m) if 0 else m
@prop('beehive','Улей',((2,0,2,14,16,14),),3,'wood')
def _(s):
    m=Mesh(); c=['paint_blue','paint_yellow','enamel'][s%3]; legs4(m,10,9,3.2); bx(m,10.4,5.4,9.6,c,8,5.9,8,bev=.2); bx(m,10.4,4.6,9.6,c,8,10.9,8,bev=.2); bx(m,10.8,.4,10,'wood',8,8.6,8); bx(m,12.4,.9,11.6,'zinc',8,13.8,8,0,4); bx(m,4.2,.5,.3,'char',8,3.9,12.9); bx(m,6.4,.4,2.4,'wood',8,3.3,13.6,0,10); bx(m,2.6,2.2,1.8,'brick',9.4,15.2,7,20); return m
def cross(m,x,z,h,mat='wood_dark',t=0): o=Mesh(); bx(o,1.8,h,1.5,mat,0,h/2,0); bx(o,13.5,1.7,1.3,mat,0,h*.72,.1); bx(o,6.6,1.4,1.3,mat,0,h*.88,.1); bx(o,7.4,1.4,1.2,mat,0,h*.44,.1,0,0,-22); m+=o.tr(euler(t*.4,0,t),(x,0,z)); return m
@prop('grave','Могила с крестом',((2,0,1,14,4,16),),3,'gravel','axis')
def _(s):
    m=Mesh(); r=rn(s); k=s%3; m+=mound(8,3.2,['sand','aggregate','bark'][k],s,16,.5,2.4).tr(np.diag([.62,1,1.35]),(8,-.1,10.5)); cross(m,8,.6,[35,31,36][k],['wood_dark','wood','wood_dark'][k],[0,11,-5][k])
    if k==0: bx(m,4.4,3.0,.3,'photo',8,12.4,1.4) if 0 else bx(m,3.6,2.8,.25,'enamel',8,17.6,1.6)
    if k==1: put(m,fixn(lathe([(0,0),(.8,0),(.9,2.2),(.7,2.2),(.6,.3),(.02,.3)],8,'glass_brown')),11,2.0,6)
    if k==2: put(m,fixn(lathe([(3.4,.0),(3.4,.4),(1.9,.6),(1.8,1.9),(.02,2.1)],12,'burlap_olive')),8,34.6,.7,0,-6,8)
    return m
@prop('chop_block','Колода с топором',((3,0,3,13,8,13),),2,'wood')
def _(s):
    m=lathe([(5.0,0),(4.6,1.2),(4.4,7.4),(.02,7.4)],14,None,['bark','bark','endgrain']).tr(None,(8,0,8)); r=rn(s); o=Mesh(); bx(o,1.0,10.5,.9,'wood',0,5.2,0); bx(o,4.2,2.2,.7,'iron',1.2,.7,0); m+=o.tr(euler(0,0,-38 if s%2 else 34)).tr(euler(0,30,0),(8,7.8,8))
    for i in range(7): a=r.uniform(0,6.28); m+=box(r.uniform(2,5),.8,1.1,'wood',.15,s*9+i).tr(euler(0,r.uniform(0,360),r.uniform(-8,8)),(8+math.cos(a)*7,.45,8+math.sin(a)*7))
    return m
@prop('tyre_bed','Клумба из покрышки',((1,0,1,15,4.6,15),),2,'wool')
def _(s): m=P['tyre']['f'](s); m+=mound(4.8,3.6,'sand',s,12,.3,2.4).tr(None,(8,0,8)); m+=plane(15,15,'leaves',3.4).tr(None,(8,0,8)); r=rn(s); [m.__iadd__(tube([(8+r.normal(0,1.6),2.6,8+r.normal(0,1.6)),(8+r.normal(0,2.4),6+r.uniform(0,4),8+r.normal(0,2.4))],.14,'straw',3)) for _ in range(14)]; return m
def shelf(m,ys,w=15): [bx(m,w,.6,4.2,'wood_dark',8,y,2.2) for y in ys]; [bx(m,.7,max(ys)-min(ys)+3.4,4.0,'wood_dark',8+a*(w/2-.4),(max(ys)+min(ys))/2+1.0,2.1) for a in(-1,1)]; return m
@prop('shelf_jars','Полка с банками',((0,2,0,16,14,4.6),),3,'wood','axis')
def _(s):
    m=Mesh(); r=rn(s); shelf(m,(3,9.4))
    for y in(3.3,9.7):
        x=1.9
        while x<14.4: h=r.choice([2.8,3.8,4.8]); (put(m,jar(int(r.integers(3)),h,1.0+h*.08),x,y,2.4+r.normal(0,.2)) if r.random()<.78 else None); x+=2.9
    return m
@prop('shelf_books','Полка с книгами',((0,2,0,16,14,4.6),),2,'wood','axis')
def _(s):
    m=Mesh(); r=rn(s); shelf(m,(3,9.4))
    for y,(a,b) in((3.3,(1.2,10.4 if s%2 else 14.8)),(9.7,(1.2,14.8 if s%2 else 8.6))): o=Mesh(); h=4.6; card(o,[(a,y,3.9),(b,y,3.9),(b,y+h,3.9),(a,y+h,3.9)],'books',((0,1),((b-a)/16,1),((b-a)/16,.2),(0,.2))); card(o,[(a,y+h,3.9),(b,y+h,3.9),(b,y+h,.4),(a,y+h,.4)],'cloth_white'); card(o,[(b,y,3.9),(b,y,.4),(b,y+h,.4),(b,y+h,3.9)],'cloth_red'); card(o,[(a,y,.4),(a,y,3.9),(a,y+h,3.9),(a,y+h,.4)],'cloth_blue'); m+=o
    put(m,mug(),13.2 if s%2 else 12,3.3 if s%2 else 9.7,2.4); return m
@prop('shelf_dishes','Полка с посудой',((0,2,0,16,14,4.6),),2,'wood','axis')
def _(s):
    m=Mesh(); r=rn(s); shelf(m,(3,9.4)); [m.__iadd__(plate(1.9).tr(euler(78,0,0),(2.8+i*3.4,5.2,1.5))) for i in range(4) if r.random()<.85]; [put(m,mug(['enamel','tin_can'][i%2]),2.4+i*2.6,9.7,2.4,r.uniform(0,360)) for i in range(3)]; put(m,pot(['enamel','iron'][s%2],1.8,2.4),12.4,9.7,2.3); return m
@prop('clock_wall','Часы-ходики',((4,1,0,12,15,3),),1,'wood','axis',nocol=True)
def _(s):
    m=Mesh(); bx(m,6.4,6.6,2.0,'wood_dark',8,11,1.1); bx(m,7.4,.8,2.4,'wood_dark',8,14.5,1.2); card(m,[(5.2,8.2,2.15),(10.8,8.2,2.15),(10.8,13.8,2.15),(5.2,13.8,2.15)],'clock'); m+=tube([(6.6,8,1.2),(6.6,2.2,1.2)],.08,'brass',4); m+=tube([(9.4,8,1.2),(9.4,4.6,1.2)],.08,'brass',4); [m.__iadd__(lathe([(.02,0),(.6,.2),(.6,2.0),(.02,2.3)],8,'brass').tr(None,(x,y,1.2))) for x,y in((6.6,.6),(9.4,3.0))]; m+=tube([(8,8,.8),(8,4.0,.8)],.1,'brass',4); m+=lathe([(.02,0),(1.1,.1),(1.1,.35),(.02,.45)],10,'brass').tr(euler(90,0,0),(8,3.8,.6)); return m
def frame_(m,x,y,w,h,uv,rz=0,mat='photo',fr='wood_dark'): o=Mesh(); [bx(o,w+1,.5,.5,fr,0,a*h/2,.35) for a in(-1,1)]; [bx(o,.5,h+1,.5,fr,a*w/2,0,.35) for a in(-1,1)]; u0,v0,u1,v1=uv; card(o,[(-w/2,-h/2,.28),(w/2,-h/2,.28),(w/2,h/2,.28),(-w/2,h/2,.28)],mat,((u0,v1),(u1,v1),(u1,v0),(u0,v0))); m+=o.tr(R('z',rz),(x,y,0)); return m
@prop('photos_wall','Семейные фотографии',((1,3,0,15,14,1),),2,'wood','axis',nocol=True)
def _(s): m=Mesh(); Q=[(0,0,.5,.5),(.5,0,1,.5),(0,.5,.5,1),(.5,.5,1,1)]; [frame_(m,x,y,w,h,Q[(i+s)%4],a) for i,(x,y,w,h,a) in enumerate(((4.4,9.6,4.6,5.6,0),(10.8,11,4.2,4.2,-3),(10.6,5.4,3.6,4.2,17 if s%2 else 0)))]; return m
@prop('calendar_wall','Отрывной календарь',((5,4,0,11,13,1),),1,'wool','axis',nocol=True)
def _(s): m=Mesh(); bx(m,6.4,8.4,.3,'cardboard',8,8.6,.2); bx(m,5.0,6.2,.7,'cloth_white',8,7.8,.6,bev=.05); card(m,[(5.6,4.8,.98),(10.4,4.8,.98),(10.4,10.8,.98),(5.6,10.8,.98)],'calendar'); return m
@prop('mirror_wall','Разбитое зеркало',((3,1,0,13,15,1),),1,'glass','axis',nocol=True)
def _(s): m=Mesh(); frame_(m,8,8,8,12,(0,0,.6,1),0,'glass_floor_m' if 0 else 'tin_can'); [m.__iadd__(tube([(8.6,9,.4),(8.6+math.cos(a)*5*k,9+math.sin(a)*5.4*k,.4)],.07,'char',3)) for a,k in((.3,.7),(1.4,1),(2.4,.9),(3.6,.9),(4.6,1),(5.5,.7))]; bx(m,3.0,3.6,.2,'wood_dark',9.6,4.4,.36,0,0,30); return m
@prop('curtain','Занавеска на окно',((0,0,0,16,16,2),),3,'wool','axis',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); m+=tube([(-1.5,18.4,1.2),(17.5,18.4,1.2)],.3,'wood_dark',6,True)
    for a,b in(((-1,6.6),(9.6,17)),((-1,8.6),),((8.6,17),(1.0,5.2)))[s%3]:
        n=18; X=np.linspace(a,b,n+1); P=np.zeros((n+1,3,3)); Y=[18.4,9.2,-.6]
        for j in range(3): P[:,j,0]=X+(0 if j==0 else .3*np.sin(j)); P[:,j,1]=Y[j]; P[:,j,2]=1.2+(.55+.25*j)*np.sin(np.linspace(0,(b-a)*1.5,n+1)+s)
        U=np.zeros((n+1,3,2)); U[...,0]=np.linspace(0,(b-a)/16,n+1)[:,None]; U[...,1]=np.array([.02,.5,.99])[None]; m.grid(P,U,'curtain',False,False); m.grid(P,U,'curtain',False,True)
    return m
@prop('radiator','Батарея чугунная',((0,1,0,16,12,3.4),),1,'metal','axis')
def _(s): m=Mesh(); [bx(m,1.55,9.4,2.5,'enamel',1.6+i*1.83,6.4,1.7,bev=.55,seed=i) for i in range(8)]; m+=tube([(-.2,2.6,1.7),(16.2,2.6,1.7)],.55,'enamel',7); m+=tube([(-.2,10.4,1.7),(15,10.4,1.7)],.5,'enamel',7); [bx(m,.5,.8,1.8,'iron',x,1.2,.9) for x in(3,13)]; return m
@prop('mailbox','Почтовый ящик',((4,3,0,12,13,3),),2,'metal','axis',nocol=True)
def _(s): m=Mesh(); c=['paint_blue','paint_green'][s%2]; bx(m,6.6,7.6,2.4,c,8,7.6,1.3); bx(m,7.2,.6,3.0,c,8,11.6,1.6,0,14); bx(m,4.4,.4,.2,'char',8,9.6,2.55); [bx(m,.5,.5,.2,'char',6.4+i*1.6,5.6,2.55) for i in range(3)]; s%2 or bx(m,3.6,.2,2.6,'cloth_white',8.4,10.2,2.9,10,-34); return m
@prop('tools_lean','Лопата, грабли и вилы у стены',((1,0,0,15,16,5),),2,'wood','axis',nocol=True)
def _(s):
    m=Mesh()
    def one(x,k,a):
        o=Mesh(); m_='wood' ; o+=tube([(0,.0,0),(0,24,0)],.42,m_,7,True)
        if k==0: bx(o,3.6,4.6,.35,'iron',0,-2.2,0,bev=.1); bx(o,2.6,.8,.7,'wood',0,24,0)
        elif k==1: bx(o,6.4,.6,.6,'iron',0,.2,0); [bx(o,.32,.3,1.9,'iron',-2.8+i*.94,-.2,1.0) for i in range(7)]
        else: [o.__iadd__(tube([(q*.3,.4,0),(q*1.1,-1.4,.1),(q*1.1,-4.8,.5)],.16,'iron',4)) for q in(-1.2,-.4,.4,1.2)]
        o.tr(None,(0,{0:4.6,1:.6,2:4.8}[k],0)); m.__iadd__(o.tr(euler(-9.5,0,a),(x,.1,5.0)))
    one(3.6,0,3); one(8,1 if s%2 else 2,-2); one(12.4,2 if s%2 else 0,-5); return m
@prop('bicycle','Ржавый велосипед',((0,0,4,16,14,12),),2,'metal','axis')
def _(s):
    m=Mesh(); c=['paint_green','paint_blue'][s%2]; W=[(-1.4,6.1),(18.4,6.1)]
    for x,y in W:
        t=np.linspace(0,2*np.pi,25); m+=tube([(x+5.7*math.cos(a),y+5.7*math.sin(a),0) for a in t],.36,'rubber',6); [m.__iadd__(tube([(x,y,0),(x+5.5*math.cos(a),y+5.5*math.sin(a),0)],.06,'rust',3)) for a in np.linspace(0,2*np.pi,10,endpoint=False)]; m+=tube([(x,y,-.7),(x,y,.7)],.5,'rust',7,True)
    F=dict(b=(7.4,5.2,0),st=(5.0,14.0,0),h=(14.6,14.6,0),h2=(15.2,12.2,0)); tb=lambda a,b,r_=.36,c_=c: m.__iadd__(tube([a,b],r_,c_,7,True))
    tb(F['b'],F['st']); tb(F['b'],F['h2']); tb((5.2,13.2,0),F['h']); tb((-1.4,6.1,0),F['b'],.26); tb((-1.4,6.1,0),F['st'],.24); tb(F['h'],F['h2'],.45); tb(F['h2'],(18.4,6.1,0),.3); tb(F['h'],(14.0,17.0,0),.28,'rust'); m+=tube([(12.4,17.4,-5),(14.0,17.2,-2),(14.0,17.2,2),(12.4,17.4,5)],.3,'rust',6); bx(m,4.4,1.1,2.4,'leather',4.4,15.2,0,0,0,4,bev=.5); m+=lathe([(1.7,-.15),(1.7,.15),(.02,.15)],14,'rust').tr(R('x',90),(7.4,5.2,.8)); tb((7.4,5.2,1.1),(9.6,2.8,1.4),.2,'rust'); bx(m,1.4,.4,1.6,'rubber',9.6,2.7,2.2)
    return m.tr(R('x',9 if s%2 else 0)).tr(R('y',0),(0,.15,7.2))
@prop('ladder_lean','Лестница приставная',((1,0,0,15,16,6),),1,'wood','axis',nocol=True)
def _(s): m=Mesh(); [bx(m,.95,40,.95,'wood',a*3.6,20,0) for a in(-1,1)]; [bx(m,7.4,.8,.7,'wood',0,3+i*4.9,0,0,0,(5 if i==3 else 0)) for i in range(8) if i!=5]; return m.tr(euler(-10,0,0),(8,.1,7.4))
@prop('outhouse','Уборная во дворе',((0,0,0,16,32,16),),2,'wood','axis')
def _(s):
    m=Mesh(); r=rn(s); W_=17.2
    for sd in range(4):
        o=Mesh()
        for i in range(7):
            x=-W_/2+W_/14+i*W_/7; h=33.5-(0 if sd in(0,) else 0)
            if sd==2 and 1<=i<=5: continue
            bx(o,W_/7-.12,h,.8,'wood' if r.random()<.7 else 'wood_dark',x,h/2,W_/2-.4,0,0,r.normal(0,.2),bev=.08,seed=i+sd*9)
        m+=o.tr(R('y',[180,90,0,270][sd]))
    d=Mesh()                                                                         # дверь приоткрыта
    for i in range(4): bx(d,2.9,30,.7,'wood_dark',1.5+i*3.02,16,0,bev=.08,seed=i+40)
    [bx(d,11.4,2.0,.6,'wood',6,y,.6) for y in(6,25)]; bx(d,2.2,2.2,.3,'char',6,27.6,.42,0,0,45); bx(d,.5,1.8,.8,'iron',10.8,16,.8); m+=d.tr(euler(0,-34 if s%2 else -9,0),(-6.0,.4,W_/2-.4)); bx(m,15.4,2.0,.8,'wood',0,32.6,W_/2-.4)
    bx(m,14.6,7.6,6.6,'wood',0,3.8,-4.6); m+=lathe([(2.0,0),(.02,0)],12,'char').tr(None,(0,7.7,-4.4)); n=9; X=np.linspace(-10.4,10.4,2*n+1); G=np.zeros((2*n+1,2,3))
    for j,(z,y) in enumerate(((-11.2,33.2),(11.6,37.4))): G[:,j]=np.stack([X,y+.4*np.cos(np.arange(2*n+1)*np.pi),np.full(2*n+1,z)],1)
    U=np.zeros((2*n+1,2,2)); U[...,0]=np.linspace(0,1,2*n+1)[:,None]; U[:,1,1]=1; m.grid(G,U,['zinc','rust'][s%2],False,True); m.grid(G-[0,.3,0],U,'rust',False,False); return m.tr(None,(8,0,8))
@prop('broom','Веник и совок',((4,0,0,12,14,4),),1,'wood','axis',nocol=True)
def _(s): m=Mesh(); o=tube([(0,6,0),(0,17,0)],.4,'wood',6,True); o+=lathe([(.02,6.8),(.7,6.6),(1.1,5.4),(2.6,.2),(.02,.2)],10,'straw').tr(np.diag([1,1,.5])); m+=o.tr(euler(-8,0,8),(6,0,3)); bx(m,4,.3,4,'zinc',12,.6,3.4,20,8); return m
for i_,(id_,nm) in enumerate((('poster_1','Плакат «Техника безопасности»'),('poster_2','Плакат «Уходя, гаси свет»'),('poster_3','Плакат «Хлеб — всему голова»'))):
    prop(id_,nm,((2,1,0,14,15.4,.6),),1,'wool','axis',hard=.2,nocol=True)(lambda s,t=id_: card(Mesh(),[(2.4,1.6,.14),(13.8,1.2,.2),(13.6,15.6,.14),(2.2,15.4,.12)],t))
@prop('crate_bottles','Ящик со стеклотарой',((1,0,2,15,7,14),),2,'wood')
def _(s):
    m=Mesh(); r=rn(s); [bx(m,13.4,1.7,.5,'wood',8,y,8+a*4.9) for a in(-1,1) for y in(1.2,3.4)]; [bx(m,.5,1.7,10,'wood',8+a*6.6,y,8) for a in(-1,1) for y in(1.2,3.4)]; bx(m,13.2,.4,9.8,'wood_dark',8,.3,8); b_=lambda c: fixn(lathe([(0,.4),(1.05,.4),(1.1,.8),(1.1,3.8),(.42,5.0),(.42,6.2),(.02,6.2)],9,c))
    [put(m,b_(['glass_green','glass_brown'][int(r.integers(2))]),3.4+i*3.06,.2,4.9+j*3.1) for i in range(4) for j in range(3) if r.random()<.75]; return m
@prop('stroller','Детская коляска',((1,0,3,15,13,13),),2,'metal')
def _(s):
    m=Mesh(); c=['cloth_blue','cloth_red'][s%2]; n=12; t=np.linspace(np.pi,2*np.pi,n); G=np.zeros((n,2,3))
    for j,z in enumerate((-4,4)): G[:,j]=np.stack([6.6*np.cos(t),10.6+5.2*np.sin(t),np.full(n,z)],1)
    U=np.zeros((n,2,2)); U[...,0]=np.linspace(0,1,n)[:,None]; U[:,1,1]=.5; m.grid(G,U,c,False,True); m.grid(G,U,c,False,False)
    for z,fl in((-4,0),(4,1)): 
        for a,b in zip(range(n-1),range(1,n)): q=[(0,10.6,z),tuple(G[a,0,:2])+(z,),tuple(G[b,0,:2])+(z,)]; m.add(q,[(.5,.3),(.4,.6),(.6,.6)],c); m.add(q[::-1],[(.5,.3),(.4,.6),(.6,.6)],c)
    t=np.linspace(np.pi*.5,np.pi,7); H=np.zeros((7,2,3))
    for j,z in enumerate((-4.2,4.2)): H[:,j]=np.stack([6.8*np.cos(t),10.6+6.4*np.sin(t),np.full(7,z)],1)
    U=np.zeros((7,2,2)); U[...,0]=np.linspace(0,.6,7)[:,None]; U[:,1,1]=.5; m.grid(H,U,c,False,True); m.grid(H,U,c,False,False); [m.__iadd__(tube([tuple(p) for p in H[:,j]],.22,'tin_can',4)) for j in(0,1)]
    for x in(-5,5):
        for z in(-4.6,4.6): a=np.linspace(0,2*np.pi,15); m+=tube([(x+2.5*math.cos(q),2.7+2.5*math.sin(q),z) for q in a],.24,'rubber',5); [m.__iadd__(tube([(x,2.7,z),(x+2.4*math.cos(q),2.7+2.4*math.sin(q),z)],.07,'tin_can',3)) for q in np.linspace(0,6.28,6,endpoint=False)]
        m+=tube([(x,2.7,-4.6),(x,2.7,4.6)],.2,'rust',5)
    [m.__iadd__(tube([(-5,2.7,z),(0,5.6,z),(5,2.7,z)],.2,'rust',5)) for z in(-3.6,3.6)]; [m.__iadd__(tube([(5.6,8.4,z),(9.4,15.6,z)],.24,'tin_can',5)) for z in(-3.8,3.8)]; m+=tube([(9.4,15.6,-3.8),(9.4,15.6,3.8)],.34,'tin_can',6); m+=heap('cloth_white',s,3.6,1.4).tr(None,(1,8,0)); return m.tr(None,(7.4,.1,8))
@prop('toys','Детские игрушки',((3,0,3,13,4,13),),2,'wood',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); m+=lathe([(.02+2.1*math.cos(a),2.1+2.1*math.sin(a)) for a in np.linspace(-1.57,1.57,9)],16,None,['cloth_red']*3+['cloth_white']*2+['cloth_blue']*3).tr(R('z',24),(5.6,.2,5.4)); [bx(m,1.7,1.7,1.7,['paint_yellow','paint_blue','paint_red','paint_green'][i%4],10.4+r.normal(0,1.6),.85,6.4+r.normal(0,1.8),r.uniform(0,90)) for i in range(5)]
    o=Mesh(); bx(o,2.0,2.6,1.2,'cloth_red',0,1.5,0,bev=.4); o+=lathe([(.02,-1.1),(.9,-.6),(1.1,.2),(.7,.9),(.02,1.1)],10,'wax').tr(None,(0,3.9,0)); [o.__iadd__(tube([(a*.9,2.4,0),(a*2.0,1.4,.4)],.32,'wax',5,True)) for a in(-1,1)]; [o.__iadd__(tube([(a*.5,.4,0),(a*.7,-1.8,.3)],.36,'wax',5,True)) for a in(-1,1)]; m+=o.tr(euler(-84,0,0)).tr(euler(0,40+s*30,0),(6.4,.8,11.6)); return m
@prop('potato_sacks','Мешки с картошкой',((1,0,2,15,11,14),),2,'sand')
def _(s):
    m=Mesh(); r=rn(s)
    for i,(x,z) in enumerate(((4.6,6),(11.4,7),(7.6,11.4))[:2+s%2]): m+=lathe([(.02,0),(3.4,.1),(3.9,2.4),(3.5,7.2),(2.1,9.2),(1.0,9.9),(1.9,11.2),(.02,10.6)],12,['burlap','burlap_gray','burlap'][i],noise=lambda G: G+np.random.default_rng(s+i).normal(0,.16,G.shape)).tr(euler(r.uniform(-6,6),r.uniform(0,360),r.uniform(-6,6)),(x,0,z))
    [m.__iadd__(chunk((1.7,1.3,1.4),s*7+i,'bark',14).tr(None,(8+r.normal(0,3.4),.6,14.2+r.normal(0,1)))) for i in range(6)]; return m
@prop('sign_village','Знак «Глинище»',((0,0,6,16,16,10),),1,'metal','axis',nocol=True)
def _(s):
    m=Mesh(); [bx(m,1.2,36,1.2,'concrete',x,18,8) for x in(-3,19)]; bx(m,27,9.4,.5,'tin_can',8,30,8.9); card(m,[(-5.3,25.4,9.22),(21.3,25.4,9.22),(21.3,34.6,9.22),(-5.3,34.6,9.22)],'sign_village',((0,.74),(1,.74),(1,.26),(0,.26))); return m
@prop('clothesline','Бельё на верёвке',((0,0,7,16,16,9),),2,'wool','axis',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); [bx(m,1.2,30,1.2,'wood_dark',x,15,8) for x in(-14.6,30.6)]; t=np.linspace(0,1,13); m+=tube([(-14.6+45.2*k,29.4-2.6*math.sin(k*math.pi),8) for k in t],.12,'straw',4)
    for x,w,h,c in((-8,9,13,'cloth_white'),(3,6.4,9,['cloth_blue','cloth_red'][s%2]),(12.6,10,14,'cloth_white'),(24,5,8,'burlap_olive')):
        n=8; X=np.linspace(x-w/2,x+w/2,n); P=np.zeros((n,3,3)); y=29.3-2.6*math.sin((x+14.6)/45.2*math.pi)
        for j in range(3): P[:,j,0]=X+.5*j*r.normal(0,.3); P[:,j,1]=y-h*j/2+(r.uniform(-1.6,.6,n) if j==2 else 0); P[:,j,2]=8+.5*j*np.sin(np.linspace(0,5,n)+x)
        U=np.zeros((n,3,2)); U[...,0]=np.linspace(0,min(1,w/16),n)[:,None]; U[...,1]=np.array([0,.4,.8])[None]; m.grid(P,U,c,False,False); m.grid(P,U,c,False,True)
    return m
# ============ рабочие места и сервизы: ставятся на столы (точная установка), размеры настоящие
def hang(m,k,x,y,z,rz=0):
    """инструмент на щите"""
    o=Mesh()
    if k==0: bx(o,.7,6.4,.6,'wood',0,-2.6,0); bx(o,3.2,1.2,1.1,'iron',0,.8,0)                                   # молоток
    elif k==1: bx(o,6.6,1.6,.16,'tin_can',-1.6,0,0,0,0,5,bev=.02); bx(o,2.0,2.6,.7,'wood',2.6,.2,0,bev=.3)      # ножовка
    elif k==2: bx(o,.9,5.2,.35,'iron',0,0,0); o+=lathe([(1.0,-.18),(1.0,.18),(.5,.18),(.5,-.18),(1.0,-.18)],8,'iron',smooth=False).tr(R('x',90),(0,3.0,0)); bx(o,1.7,1.2,.4,'iron',0,-3.0,0)   # ключ
    elif k==3: [o.__iadd__(tube([(a*.3,1.2,0),(a*.9,-2.4,0)],.3,'paint_red',5,True)) for a in(-1,1)]; bx(o,.9,1.8,.45,'iron',0,2.0,0)                   # клещи
    else: o+=tube([(0,-.6,0),(0,2.6,0)],.16,'iron',5,True); o+=tube([(0,-3.0,0),(0,-.6,0)],.45,['paint_yellow','paint_red'][int(x)%2],7,True)             # отвёртка
    m+=o.tr(R('z',rz),(x,y,z)); return m
@prop('shelf_tools','Щит с инструментом',((0,1,0,16,15,2),),3,'wood','axis')
def _(s):
    m=Mesh(); r=rn(s); bx(m,15.4,12.6,.6,['wood_dark','paint_green','wood'][s%3],8,8.4,.4); Q=[(2.4,12.2),(6.0,11.6),(10.8,12.4),(14,12),(2.8,5.6),(6.4,5.0),(9.4,5.6),(13.0,5.2)]; K=[0,2,1,4,3,2,4,0]; r.shuffle(K)
    for (x,y),k in zip(Q,K):
        if r.random()<.82: hang(m,int(k),x if k!=1 else max(4.4,min(11.6,x)),y,1.1,r.normal(0,3))
        else: bx(m,.25,.25,.9,'iron',x,y+1.6,1.0)
    return m
@prop('shelf_folders','Полка с папками',((0,2,0,16,14,4.8),),3,'wood','axis')
def _(s):
    m=Mesh(); r=rn(s); shelf(m,(3,9.4)); C=['cardboard','paint_blue','leather','paint_green','cloth_red']
    for y in(3.3,9.7):
        x=1.2; e=r.uniform(9,14.8)
        while x<e: t=r.uniform(.8,1.5); a=0 if r.random()<.86 else -16; h=r.uniform(4.3,5.2); bx(m,t,h,3.5,C[int(r.integers(5))],x+t/2,y+h/2,2.3,0,0,a,bev=.08); a or bx(m,t*.6,1.2,.06,'cloth_white',x+t/2,y+h*.62,4.08,bev=.01); x+=t+(.9 if a else .07)
    return m
@prop('shelf_service','Полка с сервизом',((0,2,0,16,14,4.8),),2,'wood','axis')
def _(s):
    m=Mesh(); r=rn(s); c=['china_blue','china'][s%2]; shelf(m,(3,9.4)); [m.__iadd__(plate(2.0,c).tr(euler(80,0,0),(3.0+i*3.3,5.3,1.3))) for i in range(4)]; put(m,teapot(c),12.4,9.7,2.4,200); [put(m,cup(c),2.2+i*2.5,9.7,2.5,r.uniform(0,360)) for i in range(3) if r.random()<.9]; [put(m,cup(c),3.2+i*3.3,3.3,3.4,r.uniform(0,360)) for i in range(3) if r.random()<.6]; return m
@prop('shelf_meds','Полка с лекарствами',((0,2,0,16,14,4.6),),2,'wood','axis')
def _(s):
    m=Mesh(); r=rn(s); shelf(m,(3,9.4))
    for y in(3.3,9.7):
        x=1.8
        while x<14.4:
            if r.random()<.62: h=r.uniform(1.8,3.6); q=r.uniform(.55,.95); m+=fixn(lathe([(0,0),(q,0),(q,h*.72),(q*.5,h*.84),(q*.5,h),(.02,h)],9,['glass_brown','china','glass_green'][int(r.integers(3))])).tr(None,(x,y,2.4+r.normal(0,.5))); x+=q*2+.35
            else: b_=r.uniform(1.4,2.6); bx(m,b_,r.uniform(1.0,2.2),1.8,['cloth_white','cardboard','paint_red'][int(r.integers(3))],x+b_/2-.6,y+.8,2.4,bev=.04); x+=b_+.3
    return m
@prop('shelf_empty','Полка пустая, перекошенная',((0,2,0,16,12,4.4),),2,'wood','axis')
def _(s): m=Mesh(); r=rn(s); bx(m,15,.6,4.2,'wood_dark',8,8 if s%2 else 7,2.2,0,0,-9 if s%2 else 0); [bx(m,.6,3.0,3.4,'iron',x,6.2,1.8,bev=.05) for x in(2.4,13.6)]; put(m,jar(2,3.4),3.4,8.9 if s%2 else 7.3,2.4); s%2==0 and bx(m,3.4,.6,2.6,'leather',10,7.7,2.4,14,bev=.06); return m
@prop('key_board','Ключница',((3,4,0,13,13,1.4),),1,'wood','axis',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); bx(m,10,8.4,.5,'wood_dark',8,8.4,.3); bx(m,9.4,1.2,.1,'cloth_white',8,11.6,.6,bev=.02)
    for i in range(5):
        for j in range(2):
            x,y=4.4+i*1.8,10.0-j*3.2; bx(m,.2,.2,.7,'iron',x,y,.8,bev=.02)
            if r.random()<.6: o=lathe([(.42,-.05),(.42,.05),(.26,.05),(.26,-.05),(.42,-.05)],8,'brass',smooth=False).tr(R('x',90),(x,y-.5,.8)); m+=o; bx(m,.16,1.3,.1,'brass',x,y-1.5,.8,0,0,r.normal(0,8),bev=.01); bx(m,.9,1.2,.1,['paint_red','cloth_white'][int(r.integers(2))],x+.3,y-2.0,.95,0,0,r.normal(0,14),bev=.01)
    return m
@prop('notice_board','Доска объявлений',((0,2,0,16,15,1),),1,'wood','axis',nocol=True)
def _(s): m=Mesh(); frame_(m,8,8.6,15,11.4,(0,0,1,.76),0,'notice'); return m
def cup(mat='china'): m=fixn(lathe([(0,.35),(.7,.35),(.75,.5),(1.05,1.7),(.95,1.7),(.6,.6),(.02,.6)],11,mat)); m+=tube([(1.0,1.45,0),(1.5,1.3,0),(1.35,.75,0),(.85,.7,0)],.1,mat,4); m+=fixn(lathe([(0,0),(1.0,0),(1.6,.32),(1.6,.4),(.9,.16),(.02,.16)],12,mat)); return m
def teapot(mat='china'): m=fixn(lathe([(0,0),(1.3,0),(2.1,.9),(2.2,1.9),(1.5,2.9),(.9,3.1),(.9,3.3),(.35,3.5),(.35,3.9),(.02,4.0)],14,mat)); m+=tube([(1.9,1.2,0),(3.0,1.9,0),(3.5,3.0,0)],[.45,.3,.24],mat,7); m+=tube([(-1.8,2.5,0),(-3.2,2.5,0),(-3.2,1.1,0),(-2.0,.9,0)],.2,mat,5); return m
@prop('tea_set','Чайный сервиз',((3,0,3,13,4.4,13),),3,'glass',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); c=['china_blue','china','china_blue'][s%3]; m+=fixn(lathe([(0,.1),(5.2,.1),(5.7,.6),(5.7,.75),(5.1,.3),(.02,.3)],20,'tin_can')).tr(None,(8,0,8)); put(m,teapot(c),7.4,.3,6.6,r.uniform(0,360)); [put(m,cup(c),8+3.7*math.cos(a),.3,8.6+3.3*math.sin(a),r.uniform(0,360)) for a in(.1,1.2,2.4,3.4)[:3+s%2]]; put(m,fixn(lathe([(0,0),(.9,0),(1.3,1.0),(1.1,1.9),(.4,2.1),(.02,2.4)],10,c)),10.6,.3,5.6); return m
@prop('dinner_set','Столовый сервиз',((3,0,3,13,5,13),),2,'glass',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); c=['china','china_blue'][s%2]
    for i in range(6): m+=plate(2.3,c).tr(euler(r.normal(0,1.2),r.uniform(0,360),0),(5.4+r.normal(0,.12),i*.42,6))
    [m.__iadd__(plate(1.7,c).tr(None,(11,i*.4,5.6))) for i in range(4)]; o=fixn(lathe([(0,0),(1.6,0),(2.9,1.4),(3.0,2.6),(2.7,2.6),(2.4,1.5),(.02,.6)],16,c)); put(m,o,9.6,0,10.6); [m.__iadd__(tube([(x,.16,9.0),(x+.3,.2,12.6)],.14,'tin_can',4)) for x in(3.4,4.2,5.0,5.8)]; return m
@prop('samovar','Самовар',((5,0,5,11,9,11),),1,'metal',nocol=True)
def _(s): m=fixn(lathe([(0,0),(1.9,0),(1.9,.5),(1.1,1.0),(1.2,1.5),(2.5,2.6),(2.8,5.0),(2.6,6.0),(1.2,6.4),(1.2,7.6),(1.7,7.8),(1.7,8.0),(.02,8.0)],16,'brass')); [m.__iadd__(tube([(a*2.7,4.6,0),(a*3.5,5.0,0),(a*3.5,3.6,0),(a*2.6,3.4,0)],.2,'wood_dark',5)) for a in(-1,1)]; m+=tube([(0,2.6,2.4),(0,2.5,3.8),(0,1.9,3.9)],.24,'brass',6); bx(m,.2,.9,.5,'brass',0,3.0,3.3,bev=.03); put(m,teapot('china_blue').tr(None,(0,0,0)),0,8.0,0,40); m.tr(np.eye(3)*.86); return m.tr(None,(8,0,8))
@prop('phone','Телефон',((5,0,5,11,3,11),),3,'wool',nocol=True)
def _(s):
    m=Mesh(); c=['plastic_black','paint_red','paint_green'][s%3]; bx(m,3.6,1.1,3.4,c,8,.6,8,bev=.3); bx(m,3.0,1.0,2.0,c,8,1.4,7.5,0,14,bev=.3); m+=lathe([(1.25,0),(1.25,.16),(.02,.16)],14,c).tr(euler(24,0,0),(8,1.55,8.7)); card(m,[(7.0,1.42,9.55),(9.0,1.42,9.55),(9.0,2.25,7.75),(7.0,2.25,7.75)],'dial'); o=tube([(-1.9,0,0),(1.9,0,0)],.32,'plastic_black',7,True); [o.__iadd__(lathe([(.62,-.5),(.68,.1),(.4,.35),(.02,.35)],9,'plastic_black').tr(None,(a*1.9,-.1,0))) for a in(-1,1)]
    m+=o.tr(euler(0,0,0),(8,2.3,6.7)) if s%2==0 else o.tr(euler(170,38,0),(11.6,.6,9.6)); m+=tube([(6.2,.6,7),(4.8,.2,8.4),(5.6,.2,10),(8 if s%2==0 else 10.4,.2,10.6)],.12,'plastic_black',4); return m
@prop('typewriter','Печатная машинка',((3,0,3,13,5,13),),2,'metal',nocol=True)
def _(s):
    m=Mesh(); c=['paint_gray','paint_green'][s%2]; bx(m,6.2,1.6,6.0,c,8,.9,8,bev=.4); bx(m,6.0,1.5,2.8,c,8,2.2,6.2,bev=.4); m+=tube([(3.6,3.3,5.4),(12.4,3.3,5.4)],.55,'rubber',9,True); [m.__iadd__(lathe([(.6,-.2),(.6,.2),(.02,.2)],8,'plastic_black').tr(R('z',90),(x,3.3,5.4))) for x in(3.4,12.6)]
    for j in range(4):
        for i in range(9): m+=lathe([(.24,0),(.24,.16),(.02,.16)],6,'plastic_black').tr(None,(5.5+i*.62+(j%2)*.3,1.75+.22*(3-j),8.5+j*.72))
    card(m,[(5.8,3.4,5.2),(10.2,3.4,5.2),(10.4,8.0,4.0),(5.9,8.0,4.0)],'journal',((0,.9),(.48,.9),(.48,.1),(0,.1)),True); return m
@prop('desk_lamp','Настольная лампа',((5,0,5,11,8,11),),2,'metal',nocol=True)
def _(s): c=['paint_green','plastic_black'][s%2]; m=fixn(lathe([(0,0),(1.9,0),(1.9,.35),(1.5,.6),(.02,.7)],14,c)); m+=tube([(0,.5,-.8),(0,4.0,-1.7),(0,6.6,-.6),(0,7.0,.8)],.2,'tin_can',6); m+=fixn(lathe([(.5,1.5),(.9,1.3),(2.0,0),(1.85,0),(.8,1.1),(.02,1.2)],14,c)).tr(euler(24,0,0),(0,5.6,1.2)); m+=lathe([(.02,-.7),(.55,-.4),(.5,.3),(.02,.6)],9,'china').tr(None,(0,5.9,1.3)); return m.tr(None,(8,0,8))
@prop('folders_stack','Стопка папок и бумаг',((4,0,4,12,4,12),),3,'wool',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); y=0; C=['cardboard','paint_blue','leather','cloth_red','paint_green']
    for i in range(4+s%3): h=r.uniform(.35,.95); a=r.uniform(-14,14); o=Mesh(); bx(o,4.0,h,5.6,C[int(r.integers(5))],0,h/2,0,bev=.05); bx(o,3.8,h*.6,5.4,'cloth_white',.22,h/2,.05,bev=.01); m+=o.tr(euler(0,a,0),(8,y,8)); y+=h
    card(m,[(9.4,.08,12.4),(13.0,.08,11.0),(11.2,.08,6.2),(7.6,.08,7.6)],'journal',((0,1),(.48,1),(.48,0),(0,0))); return m
@prop('abacus','Счёты',((3,0,5,13,2,11),),1,'wood',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); [bx(m,8.6,.8,.5,'wood_dark',8,.5,8+a*2.4) for a in(-1,1)]; [bx(m,.5,.8,5.3,'wood_dark',8+a*4.2,.5,8) for a in(-1,1)]
    for j in range(7):
        z=6.1+j*.64; m+=tube([(3.9,.6,z),(12.1,.6,z)],.06,'tin_can',3); k=int(r.integers(0,9)); [m.__iadd__(lathe([(.12,-.2),(.3,0),(.12,.2)],5,'wood' if i not in(4,5) else 'plastic_black').tr(R('z',90),((4.2+i*.44) if i<k else (11.8-(9-i)*.44),.6,z))) for i in range(10)]
    return m
@prop('journal','Журнал смены',((4,0,5,12,1,11),),2,'wool',nocol=True)
def _(s): m=Mesh(); bx(m,8.4,.2,5.8,['cloth_red','leather'][s%2],8,.1,8,bev=.02); n=8; X=np.linspace(-4,4,2*n+1); P=np.zeros((2*n+1,2,3)); P[...,0]=X[:,None]+8; P[...,1]=(.22+.42*np.abs(np.sin(X/4*np.pi*.92))**.8)[:,None]; P[...,2]=np.array([5.3,10.7])[None]; U=np.zeros((2*n+1,2,2)); U[...,0]=np.linspace(0,1,2*n+1)[:,None]; U[:,1,1]=1; m.grid(P,U,'journal',False,True); m+=tube([(9.4,.75,6.6),(11.8,.7,9.2)],.13,['paint_blue','plastic_black'][s%2],5,True); return m
@prop('glass_holder','Стакан в подстаканнике',((6,0,6,10,3,10),),2,'glass',nocol=True)
def _(s): m=fixn(lathe([(0,0),(.95,0),(1.0,.2),(.85,.4),(.9,1.6),(.8,1.6),(.75,.4),(.02,.4)],12,'brass' if s%2 else 'tin_can')); m+=tube([(.9,1.4,0),(1.5,1.3,0),(1.4,.6,0),(.9,.5,0)],.11,'brass' if s%2 else 'tin_can',4); m+=fixn(lathe([(.74,.4),(.78,2.3),(.7,2.3),(.68,1.7),(.02,1.7)],12,'glass_brown')); m+=tube([(.2,.6,0),(-.6,3.0,.2)],.08,'tin_can',4); return m.tr(None,(8,0,8))
@prop('ashtray','Пепельница с окурками',((6,0,6,10,1,10),),2,'glass',nocol=True)
def _(s): m=fixn(lathe([(0,0),(1.1,0),(1.6,.7),(1.4,.7),(1.0,.25),(.02,.25)],12,['glass_green','china'][s%2])); r=rn(s); [m.__iadd__(tube([(r.normal(0,.5),.4,r.normal(0,.5)),(r.normal(0,1.2),.75,r.normal(0,1.2))],.13,'china' if i%2 else 'cardboard',4,True)) for i in range(6)]; m+=lathe([(.9,0),(.02,.35)],8,'ash').tr(None,(0,.2,0)) if 0 else Mesh(); return m.tr(None,(8,0,8))
@prop('microscope','Микроскоп',((5,0,5,11,7,11),),1,'metal',nocol=True)
def _(s): m=Mesh(); bx(m,3.0,.6,4.2,'plastic_black',0,.3,0,bev=.2); bx(m,.9,4.6,1.1,'plastic_black',0,2.9,-1.5,0,-8,bev=.3); bx(m,2.8,.3,2.8,'iron',0,2.0,.5,bev=.05); o=lathe([(.45,-1.6),(.6,-1.0),(.6,1.8),(.45,2.0),(.45,3.0),(.02,3.0)],10,'tin_can'); m+=fixn(o).tr(euler(-22,0,0),(0,4.6,-.2)); m+=lathe([(.7,-.25),(.7,.25),(.02,.25)],10,'brass').tr(R('z',90),(1.0,2.6,-1.5)); m+=lathe([(.6,-.1),(.6,.1),(.02,.1)],10,'glass_floor' if 0 else 'tin_can').tr(euler(50,0,0),(0,.9,1.0)); return m.tr(None,(8,0,8))
@prop('flasks','Колбы и пробирки',((4,0,4,12,5,12),),3,'glass',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); K=['jar_green','glass_brown','jar_red','glass_green']; m+=fixn(lathe([(0,0),(1.7,0),(1.9,.3),(.55,2.6),(.5,3.6),(.65,3.7),(.02,3.7)],12,K[s%4])).tr(None,(5.8,0,6.4)); m+=fixn(lathe([(0,0),(.9,.1),(1.4,.9),(1.2,1.9),(.45,2.5),(.4,3.8),(.02,3.8)],12,K[(s+1)%4])).tr(None,(9.4,0,6)); bx(m,5.4,.3,1.4,'wood',8.4,.2,10); bx(m,5.4,.3,1.4,'wood',8.4,1.7,10); [bx(m,.3,1.9,1.4,'wood',x,1,10) for x in(5.8,11)]
    [m.__iadd__(fixn(lathe([(.02,.3),(.25,.4),(.26,3.0),(.02,3.0)],7,K[int(r.integers(4))])).tr(None,(6.6+i*.9,0,10))) for i in range(5) if r.random()<.8]; card(m,[(10.6,.06,9.4),(13,.06,9),(12.6,.06,5.6),(10.4,.06,6)],'journal',((0,1),(.48,1),(.48,0),(0,0))); return m
@prop('vise','Тиски',((4,0,4,12,4.4,12),),1,'metal',nocol=True)
def _(s): m=Mesh(); bx(m,3.2,.5,3.4,'iron',8,.25,7.4,bev=.1); bx(m,2.2,2.6,2.6,'paint_blue',8,1.7,7,bev=.3); bx(m,3.8,1.6,.9,'iron',8,3.2,8.2,bev=.1); bx(m,3.8,1.6,.9,'iron',8,3.2,9.8,bev=.1); bx(m,1.4,1.2,4.6,'paint_blue',8,2.0,9.6,bev=.2); m+=tube([(8,2.0,11.8),(8,2.0,13.2)],.4,'tin_can',7,True); m+=tube([(6.0,2.4,13),(10,1.6,13)],.16,'tin_can',5,True); return m
@prop('tools_set','Инструмент на верстаке',((3,0,3,13,2,13),),4,'metal',nocol=True)
def _(s):
    m=Mesh(); r=rn(s)
    for i,k in enumerate(r.permutation(5)[:4]): o=Mesh(); hang(o,int(k),0,0,0); m+=o.tr(R('x',90)).tr(euler(0,r.uniform(-40,40)+(90 if i%2 else 0),0),(4.6+(i%2)*6.4,.6,4.8+(i//2)*6))
    for i in range(7): m+=lathe([(.4,0),(.4,.3),(.02,.3)],6,['iron','brass'][i%2],smooth=False).tr(None,(8+r.normal(0,2.6),0,8+r.normal(0,2.6)))
    return m
@prop('soldering','Паяльник и плата',((3,0,4,13,3,12),),2,'metal',nocol=True)
def _(s):
    m=Mesh(); r=rn(s); bx(m,5.6,.25,4.2,'paint_green',7,.3,7.4,12,bev=.03); [bx(m,r.uniform(.4,1.3),r.uniform(.3,1.0),r.uniform(.4,1.1),['plastic_black','brass','paint_red','tin_can'][int(r.integers(4))],7+r.uniform(-2.2,2.2),.8,7.4+r.uniform(-1.6,1.6),12,bev=.05) for _ in range(11)]; bx(m,1.6,.4,1.8,'iron',11.6,.2,10); m+=tube([(11.8,1.2,10.6),(11.4,1.5,7.6)],.13,'tin_can',5,True); m+=tube([(11.4,1.5,7.6),(11.0,1.9,4.6)],.42,'wood',7,True); m+=tube([(11,1.9,4.6),(10,.3,3.4),(7,.2,3.0),(3.4,.2,4)],.12,'plastic_black',4); m+=lathe([(.8,0),(.8,.6),(.02,.6)],10,'tin_can').tr(None,(4.6,0,11)); return m
@prop('oscilloscope','Осциллограф',((3,0,2,13,7,14),),2,'metal',nocol=True)
def _(s): m=Mesh(); bx(m,6.4,6.4,8.4,['paint_gray','paint_green'][s%2],8,3.5,8,bev=.25); card(m,[(5.3,3.6,12.26),(8.7,3.6,12.26),(8.7,6.3,12.26),(5.3,6.3,12.26)],'scope'); [m.__iadd__(lathe([(.42,0),(.36,.45),(.02,.45)],9,'plastic_black').tr(R('x',90),(9.4+(i%2)*1.2,5.8-(i//2)*1.3,12.2))) for i in range(6)]; [m.__iadd__(lathe([(.28,0),(.28,.4),(.02,.4)],8,'brass').tr(R('x',90),(5.8+i*1.1,1.7,12.2))) for i in range(3)]; m+=tube([(6.9,1.7,12.6),(7.4,.6,14),(10,.2,14.4),(13,.2,12.6)],.12,'rubber',4); m+=tube([(5.4,6.9,7),(5.4,7.7,7),(10.6,7.7,7),(10.6,6.9,7)],.2,'plastic_black',5); return m
@prop('radio_set','Рация полевая',((3,0,4,13,8,12),),2,'metal',nocol=True)
def _(s): m=Mesh(); c=['paint_green','paint_gray'][s%2]; bx(m,7.6,5.4,4.6,c,8,2.9,7.4,bev=.25); card(m,[(4.8,3.4,9.74),(7.4,3.4,9.74),(7.4,5.0,9.74),(4.8,5.0,9.74)],'dial',((.1,.3),(.9,.3),(.9,.7),(.1,.7))); [m.__iadd__(lathe([(.55,0),(.48,.5),(.02,.5)],10,'plastic_black').tr(R('x',90),(8.6+i*1.6,4.2,9.7))) for i in range(2)]; [bx(m,.3,1.2-.1*i,.1,'char',5.2+i*.6,1.7,9.74,bev=.01) for i in range(5)]; m+=tube([(11.2,5.4,6),(11.3,15.6,5.6)],.12,'tin_can',4); o=tube([(-1.6,0,0),(1.6,0,0)],.34,'plastic_black',7,True); [bx(o,1.1,.9,1.1,'plastic_black',a*1.7,-.3,0,bev=.3) for a in(-1,1)]; m+=o.tr(euler(0,24,0),(8,1.0,12.0)); m+=tube([(9.6,1,12.4),(11.4,.2,12.6),(12.2,.6,10.4),(11.6,1.4,9.4)],.12,'plastic_black',4); return m
@prop('helmet_work','Каска и рукавицы',((4,0,4,12,4,12),),3,'wool',nocol=True)
def _(s): m=fixn(lathe([(2.9,0),(2.3,.15),(2.25,1.2),(1.7,2.2),(.8,2.7),(.02,2.8)],16,['paint_yellow','paint_red','china'][s%3])).tr(np.diag([.92,1,1.1]),(7.4,0,7)); bx(m,2.0,.25,1.8,['paint_yellow','paint_red','china'][s%3],7.4,.2,10.2,bev=.08); [bx(m,1.7,.6,3.2,'burlap_gray',11+i*.5,.35+i*.5,9.6,30+i*40,bev=.25) for i in range(2)]; return m
@prop('lunch','Обед рабочего: термос, хлеб, газета',((4,0,4,12,5,12),),2,'metal',nocol=True)
def _(s): m=Mesh(); r=rn(s); card(m,[(4.2,.06,11.8),(11.6,.06,12.2),(12,.06,5.4),(4.6,.06,5)],'paper'); card(m,[(4.2,.05,11.8),(11.6,.05,12.2),(12,.05,5.4),(4.6,.05,5)],'cloth_white'); m+=fixn(lathe([(0,0),(1.0,0),(1.05,.3),(1.05,3.6),(.7,4.0),(.75,4.1),(.75,5.0),(.02,5.0)],12,['paint_red','paint_blue'][s%2])).tr(None,(5.8,0,6.4)); bx(m,3.0,1.5,2.0,'cardboard',9,.8,9.6,26,bev=.6); bx(m,2.0,.5,1.9,'cardboard',6.4,.3,10.2,-12,bev=.2); m+=fixn(lathe([(0,0),(1.1,0),(1.1,.8),(1.0,.85),(.02,.85)],12,'tin_can')).tr(None,(10.2,0,6.6)); put(m,mug(),7.8,0,7.8,r.uniform(0,360)); return m
@prop('drawings','Чертежи',((2,0,3,14,2,13),),2,'wool',nocol=True)
def _(s): m=Mesh(); r=rn(s); card(m,[(2,.08,13),(13.6,.08,12.4),(13.2,.08,4),(1.6,.08,4.6)],'drawing'); card(m,[(4.4,.16,12),(13.8,.16,13.2),(14.6,.16,7),(5.2,.16,5.8)],'drawing',((1,0),(1,1),(0,1),(0,0))) if s%2 else None; [m.__iadd__(tube([(2.4,.6+i*.1,3+i*1.1),(13.4,.6+i*.1,2.2+i*1.2)],.55,'cloth_white' if i else 'drawing',9,True)) for i in range(2)]; bx(m,7,.12,.8,'wood',8,.24,8.4,-14,bev=.02); m+=tube([(9.6,.3,10.4),(12.0,.3,10.9)],.13,'paint_red',5,True); return m
# ------------------------------------------------------------------
WALL={'shelf_tools','shelf_folders','shelf_service','shelf_meds','shelf_empty','key_board','notice_board','shelf_jars','shelf_books','shelf_dishes','clock_wall','photos_wall','calendar_wall','mirror_wall','curtain','radiator','mailbox','tools_lean','ladder_lean','broom','poster_1','poster_2','poster_3','remains_sitting','boards_window','boards_door','barricade','boards_torn','decal_leak','decal_crack','decal_moss','decal_bullets','decal_soot','decal_blood','decal_claws','decal_text_out','decal_text_help','decal_text_dead','decal_text_in'}   # у тонкой стены (stalhouse) — вдвинуть на 13/16
def main(only=None):
    import time; T0=time.time(); mats=sorted(f[:-4] for f in os.listdir(RES+'textures/block')); open(RES+'models/obj/m.mtl','w').write(''.join(f'newmtl {m}\nmap_Kd stalprops:block/{m}\n' for m in mats)); tot=0; reg=[]
    lang={'itemGroup.stalprops':'Зона: 3D-мелочи','itemGroup.stalprops.best':'Зона: отборный декор','item.stalprops.scatter_brush':'Кисть мусора'}; json.dump({'parent':'minecraft:item/handheld','textures':{'layer0':'stalprops:item/scatter_brush'}},open(RES+'models/item/scatter_brush.json','w'))
    for i,(id_,p) in enumerate(P.items()):
        lang['block.stalprops.'+id_]=p['name']; reg.append(p)
        if only and not any(o in id_ for o in only): continue
        V={}; q=[]
        for v in range(p['n']):
            m=p['f'](1000+i*37+v*7); lo,hi=m.bounds(); tl=[(t,0,0) for t in p['tile']] if p['tile'] else None
            c=bake(m,tile=tl) if not p.get('decal') else [np.ones(len(f[0])) for f in m.f]
            q.append(obj(m,c,RES+f'models/obj/{id_}_{v}.obj','m.mtl'))
            for a in range(5 if p['id'] in WALL else 4):
                j={"loader":"forge:obj","model":f"stalprops:models/obj/{id_}_{v}.obj","automatic_culling":False,"shade_quads":False,"emissive_ambient":False,"ambientocclusion":False,"render_type":"minecraft:"+{'solid':'cutout_mipped','translucent':'translucent'}[p['rt']],"textures":{"particle":"stalprops:block/"+m.f[0][3]}}
                if a==4: j["transform"]={"translation":[0,0,-.8125]}
                elif a: j["transform"]={"rotation":[0,-22.5*a,0],"origin":"center"}
                if a==0:
                    s=max((hi-lo).max()/16,.35); k=.68/s; cc=(lo+hi)/2-8; g=[30,225,0]; Mv=R('x',30)@R('y',225); t=-(Mv@cc)*k
                    fp=(lambda rot,sc,ty:{"rotation":rot,"translation":[0,ty,0],"scale":[sc]*3}); j["display"]={"gui":{"rotation":g,"translation":[round(float(x),2) for x in np.clip(t,-60,60)],"scale":[round(k,3)]*3},"ground":fp([0,0,0],.4,2),"fixed":fp([0,180,0],.6,0),"thirdperson_righthand":fp([75,45,0],.36,2.5),"firstperson_righthand":fp([0,45,0],.38,2),"firstperson_lefthand":fp([0,225,0],.38,2)}; j["gui_light"]="side"
                json.dump(j,open(RES+f'models/block/{id_}_{v}_{a}.json','w'))
        vs={f'rot={r}':[{"model":f"stalprops:block/{id_}_{v}_{r%4}",**({"y":90*(r//4)} if r//4 else {})} for v in range(p['n'])] for r in range(16)}
        if id_ in WALL: vs={k+f',inset={b}':([{**e,"model":e["model"][:-1]+'4'} for e in l] if b=='true' and int(k[4:])%4==0 else l) for k,l in vs.items() for b in('false','true')}
        json.dump({"variants":vs},open(RES+f'blockstates/{id_}.json','w')); json.dump({"parent":f"stalprops:block/{id_}_0_0"},open(RES+f'models/item/{id_}.json','w')); print(id_,q,end='; ',flush=True); tot+=sum(q)
    json.dump(lang,open(RES+'lang/ru_ru.json','w'),ensure_ascii=False,indent=1); json.dump(lang,open(RES+'lang/en_us.json','w'),ensure_ascii=False,indent=1)
    json.dump({'variants':{'':{'model':'stalprops:block/free'}}},open(RES+'blockstates/free.json','w')); json.dump({'textures':{'particle':'stalprops:block/wood'}},open(RES+'models/block/free.json','w'))
    with open(PR+'/res/props.txt','w') as f:
        for p in reg: f.write('|'.join([p['id'],p['snd'],p['mode'],str(p['hard']),'1' if p.get('nocol') else '0','1' if p.get('hurt') else '0',';'.join(','.join(f'{x:g}' for x in b) for b in p['boxes']),'1' if p['id'] in WALL else '0',str(p['n'])])+'\n')
    print('\n',len(P),'предметов, граней',tot,'%.0fс'%(time.time()-T0))
main(sys.argv[1:])
