"""Броники Зоны: свои модели из ткани, строп, брезента, кожи и стали — одним набором с масками и шлемами.
python3 vests.py [ид …] → vest/<основа>.bin, textures/vest/<ид>.jpg, textures/item/<ид>.png. Единицы u = 1/5 точки (как bodygear)."""
import lib, numpy as np, os; K=5.
lib.CV=1.5; lib.VX=.36; lib.LO=np.array([-37.,-76.,-37.]); lib.HI=np.array([37.,12.,37.]); lib.SH=np.round((lib.HI-lib.LO)/lib.VX).astype(int); lib.SH[0]+=lib.SH[0]%2; lib.LO[0]=-lib.SH[0]*lib.VX/2; lib.SM.clear()
import gear as GR; from lib import *; from scipy.spatial import cKDTree; VX,LO,HI,SH=lib.VX,lib.LO,lib.HI,lib.SH
def bodyenv(arm):
    f=f'/home/claude/w/gear/venv{int(arm)}.npy'
    if os.path.exists(f): return np.load(f)
    b=np.load('/home/claude/w/gear/bodysurf.npz'); w=b['W'][:,2:4].sum(1); m=w>.35 if arm else w<.6; V=b['V'][m]*K*[1,-1,-1]; N=b['N'][m]*[1,-1,-1]; t=cKDTree(V); ax=[LO[i]+(np.arange(SH[i])+.5)*VX for i in range(3)]; P=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3).astype(np.float32); d=np.empty(len(P),np.float32)
    for a in range(0,len(P),400000): q=P[a:a+400000]; r,i=t.query(q,3); s=((q[:,None]-V[i])*N[i]).sum(2).mean(1); d[a:a+400000]=np.where(s<0,-r[:,0],r[:,0])
    d=d.reshape(tuple(SH)); d=(d+d[::-1])/2; d=ni.gaussian_filter(d,5. if not arm else 4.); np.save(f,d); return d
ENVS=bodyenv(False),bodyenv(True); _x=np.abs(LO[0]+(np.arange(SH[0])+.5)*VX)[:,None,None]; ENVS=(ENVS[0]+(.9*ss(13,18.5,_x)).astype(np.float32),ENVS[1]); lib.ENV=ENVS[0]; lib.env=lambda s=0:lib.ENV
def arm(on): lib.ENV=ENVS[int(on)]
MT.update(cord=('#4a4e38',.10,.04,('#6d6e58',.30),.30), web=('#434631',.10,.05,('#66674f',.3),.28), canvas=('#6a6548',.22,.02,('#8a8465',.4),.42), velcro=('#2e3026',.12,.0,('#444',.1),.3), plastic=('#1f2122',.08,.45,('#4a4c4e',.35),.2), ply=('#55594a',.2,.32,('#9a9b96',.8),.4), hide=('#4b3322',.32,.28,('#80603f',.55),.3), rust=('#6c4630',.55,.25,('#a08c78',.55),.35), sign=('#b08a2a',.25,.4,('#8a7a6a',.7),.4), bright=('#8b8d8c',.2,1.,('#b8b8b6',.4),.2), under=('#2a2b27',.1,.02,('#444',.1),.2), pad=('#33352c',.12,.03,('#4c4e42',.2),.25), mag=('#2a2b2d',.1,.55,('#6b6d70',.6),.2))
FAB={'cord','web','canvas','velcro','under','pad'}
def rr(x,y,cx,cy,hx,hy,r): a,b=np.abs(x-cx)-hx+r,np.abs(y-cy)-hy+r; return np.sqrt(np.maximum(a,0)**2+np.maximum(b,0)**2)+np.minimum(np.maximum(a,b),0)-r
class V_(Item):
    def __init__(s): super().__init__(); s.seam=[]
    def put(s,mat,lo,hi,f,reg=None,both=False,molle=None):
        """f — форма; reg(g) — расстояние до края выкройки (кант и строчка); molle=(y0,y1) — ряды строп"""
        n=len(s.c); (s.both if both else s.add)(mat,lo,hi,f)
        for i in range(n,len(s.c)): s.seam.append((None if reg is None else np.asarray(reg(G_(lo,hi)),np.float32)[::-1 if i>n else 1],molle))
    def lay(s,mat,reg,o0,o1,lo,hi,both=False,k=.45,seam=True,molle=None):
        """слой ткани по телу: от o0 до o1 над одеждой, выкройка reg"""
        s.put(mat,lo,hi,lambda g:smax(smax(g.D()-o1,o0-g.D(),.25),reg(g),k),reg if seam else None,both,molle)
F_=lambda g:-(g.Z-0.)*1.          # только перёд
B_=lambda g:g.Z-0.
def pouch(t,mat,cx,cy,hx,hy,o,h,front=True,flap=True,both=False,strap='web',clip='plastic',mag=False):
    zs=(lambda g:2-g.Z) if front else (lambda g:g.Z+2); zl=(0,37) if front else (-37,0); lo,hi=(cx-hx-2,cy-hy-3,zl[0]),(cx+hx+2,cy+hy+4,zl[1]); R=lambda g:rr(g.X,g.Y,cx,cy,hx,hy,.9)
    if both: lo=(max(lo[0],0),)+lo[1:]
    t.put(mat,lo,hi,lambda g:np.maximum(smax(smax(g.D()-o-h-.25*np.cos((g.Y-cy)/hy*1.3),o-.8-g.D(),.2),R(g),1.0),zs(g)),R,both)
    if mag: t.put('mag',lo,hi,lambda g:np.maximum(smax(np.abs(g.D()-o-h*.52)-h*.36,rr(g.X,g.Y,cx,cy+hy+.6,hx*.8,1.6,.4),.25),zs(g)),None,both)
    if flap: q=lambda g:rr(g.X,g.Y,cx,cy+hy*.55,hx+.25,hy*.5,.7); t.put(mat,lo,hi,lambda g:np.maximum(smax(smax(g.D()-o-h-.75,o+h*.35-g.D(),.2),q(g),.7),zs(g)),q,both)
    if strap: t.put(strap,lo,hi,lambda g:np.maximum(smax(smax(g.D()-o-h-1.05,o+h*.4-g.D(),.15),rr(g.X,g.Y,cx,cy+hy*.25,min(1.0,hx*.35),hy*.8,.2),.2),zs(g)),None,both)
    if clip: t.put(clip,lo,hi,lambda g:np.maximum(smax(smax(g.D()-o-h-1.5,o+h*.4-g.D(),.15),rr(g.X,g.Y,cx,cy-hy*.18,min(1.35,hx*.5),1.0,.3),.25),zs(g)),None,both)
def straps(t,mat,x,w,o0,o1,yf,yb,pad=None):
    """лямки через плечо; pad — мягкая накладка сверху"""
    q=lambda g:np.maximum(np.abs(g.X-x)-w,np.where(g.Z>0,yf-g.Y,yb-g.Y)); t.lay(mat,q,o0,o1,(max(x-w-2,0),min(yf,yb)-2,-24),(x+w+2,12,30),True)
    if pad: p=lambda g:np.maximum(np.abs(g.X-x)-w-.7,np.abs(np.where(g.Z>0,g.Y+7,g.Y+6))-9+0*g.X); t.lay(pad,lambda g:np.maximum(p(g),-13.-g.Y),o0+.3,o1+.9,(max(x-w-3,0),-18,-24),(x+w+3,12,30),True)
def sapi(w,y0,y1,cut=5.5,top=.62):
    """плита со срезанными верхними углами"""
    return lambda g:np.maximum(rr(g.X,g.Y,0,(y0+y1)/2,w,(y1-y0)/2,1.4),(np.abs(g.X)-w*top)*.72+(g.Y-y1)*.70+0*g.Z)
def band(t,mat,y0,y1,o0,o1,xin=8.5,molle=None):
    """пояс по бокам от передней плиты до задней"""
    q=lambda g:np.maximum(np.abs(g.Y-(y0+y1)/2)-(y1-y0)/2,xin-np.abs(g.X)); t.lay(mat,q,o0,o1,(-27,y0-2,-24),(27,y1+2,28),molle=molle)
def carrier(t=None,collar=False):
    t=t or V_(); f=sapi(12.2,-45,-9.5); b=sapi(12.4,-45,-8.5)
    t.lay('under',lambda g:np.maximum(f(g)+.6,F_(g)),.2,1.2,(-15,-48,0),(15,-6,30),seam=False); t.lay('cord',lambda g:np.maximum(f(g),F_(g)),.9,3.1,(-15,-48,0),(15,-6,34),k=1.1,molle=(-30,-16)); t.lay('cord',lambda g:np.maximum(b(g),B_(g)),.4,3.0,(-15,-48,-34),(15,-5,0),k=1.1,molle=(-42,-15))
    straps(t,'cord',8.6,2.5,.4,1.5,-15,-15,'pad'); band(t,'cord',-44,-30,.4,1.5,molle=(-43,-31))
    t.put('velcro',(-10,-18,0),(10,-9,34),lambda g:np.maximum(smax(smax(g.D()-3.45,2.4-g.D(),.15),rr(g.X,g.Y,0,-14.2,6.2,2.2,.4),.2),F_(g)))
    for x in (-8.,0.,8.): pouch(t,'cord',x,-37.4,3.5,6.4,3.0,3.0,mag=x!=8.)
    pouch(t,'cord',-5.6,-24.2,3.6,3.4,3.0,1.7); 
    t.put('cord',(14,-50,-14),(28,-20,14),lambda g:smax(smax(g.D()-4.6,.9-g.D(),.2),rr(g.Z,g.Y,1.5,-34,3.3,7.0,.9),.9),lambda g:rr(g.Z,g.Y,1.5,-34,3.3,7.0,.9)); t.put('plastic',(14,-42,-8),(30,-12,10),lambda g:np.minimum(box(g,(21.6,-25.,1.5),(1.5,6.,2.4),.6),cyl(g,(21.6,-20,.2),(0,1,0),2.4,.7,.2))); t.add('plastic',(14,-26,-8),(34,2,12),lambda g:cap(g,[(21.4,-20,1.8),(21.,-4,2.4)],.42)); t.seam.append((None,None))
    t.put('web',(-7,-15,-32),(7,0,-4),lambda g:np.maximum(smax(np.abs(g.D()-2.2)-.75,np.abs(rr(g.X,g.Y,0,-8.6,3.3,3.4,2.2))-.75,.35),B_(g))); t.put('plastic',(4,-20,0),(14,-9,34),lambda g:np.maximum(smax(np.abs(g.D()-2.6)-1.2,rr(g.X,g.Y,8.6,-13.6,2.9,1.2,.4),.3),F_(g)),None,True)
    if collar: neck(t,'cord',4.6)
    return t
def neck(t,mat,h,r=10.4,th=1.5):
    e=lambda g:np.sqrt(g.X**2+((g.Z+1.2)*1.02)**2)-r-.12*(g.Y+4); t.put(mat,(-19,-13,-20),(19,8,18),lambda g:smax(smax(np.abs(e(g))-th/2,np.maximum(g.Y-(1.0+.28*h-(g.Z-0)*.16),-9.-g.Y+.0*g.X),.6),-(g.D()+.4),.3),lambda g:g.Y-(1.0+.28*h-(g.Z)*.16)); 
def kora():
    t=V_(); q=lambda s:lambda g:np.maximum(np.maximum(-50-g.Y,np.where(g.Y>-20,np.abs(g.X)-13.2+ .0*g.Y+ np.clip(g.Y+20,0,9)*.05,np.abs(g.X)-17.5+np.clip(g.Y+20,-6,0)*-0-((-20-g.Y).clip(0,6))*.55)),s*g.Z)
    nk=lambda g:-(np.sqrt((g.X/7.6)**2+((g.Y-1.)/(9.5 if 1 else 6))**2)-1)*6.5; t.lay('cord',lambda g:np.maximum(q(-1)(g),nk(g)),.3,2.0,(-23,-52,-1),(23,8,32),k=.8); t.lay('cord',lambda g:np.maximum(q(1)(g),nk(g)+np.where(g.Y>-9,0,-9)),.3,1.9,(-23,-52,-30),(23,8,1),k=.8)
    sh=lambda g:np.maximum(np.abs(g.X-9.2)-3.9,-10-g.Y); t.lay('cord',sh,.5,2.0,(4,-12,-24),(15,10,26),True,k=.6); t.lay('velcro',lambda g:np.maximum(rr(g.X,g.Y,9.2,-7.5,3.2,2.6,.3),F_(g)),1.6,2.5,(4,-13,0),(15,0,30),True,k=.2,seam=False)
    for y in (-26,-42): t.lay('web',lambda g,y=y:np.maximum(np.abs(g.Y-y)-2.1,8.6-np.abs(g.X)-(g.Z<0)*3),1.4,2.7,(-25,y-4,-24),(25,y+4,28)); t.put('velcro',(5,y-4,0),(13,y+4,32),lambda g,y=y:np.maximum(smax(smax(g.D()-3.0,1.4-g.D(),.15),rr(g.X,g.Y,9.4,y,2.6,2.6,.4),.2),F_(g)),None,True)
    t.put('cord',(-6,-26,0),(8,-12,32),lambda g:np.maximum(smax(smax(g.D()-2.7,1.4-g.D(),.15),rr(g.X,g.Y,5.6,-19,3.8,3.8,.4),.3),F_(g)),lambda g:rr(g.X,g.Y,5.6,-19,3.8,3.8,.4)); return t
def scrap():
    t=V_(); q=lambda s:lambda g:np.maximum(np.maximum(-52-g.Y+1.6*np.sin(g.X*.5),np.abs(g.X)-np.where(g.Y>-18,13.4,18.5)+0*g.X),s*g.Z); nk=lambda g:-(np.sqrt((g.X/7.4)**2+((g.Y-1.)/9.)**2)-1)*6.5
    t.lay('hide',lambda g:np.maximum(q(-1)(g),nk(g)),.3,1.5,(-23,-55,-1),(23,8,32),k=.6); t.lay('hide',lambda g:np.maximum(q(1)(g),nk(g)+np.where(g.Y>-7,0,-9)),.3,1.5,(-23,-55,-30),(23,8,1),k=.6); straps(t,'hide',9.4,3.2,.4,1.7,-9,-9)
    def plate_(m,x,y,hx,hy,a,z,o=1.3,h=1.1):
        c,s=np.cos(np.radians(a)),np.sin(np.radians(a)); u=lambda g:((g.X-x)*c+(g.Y-y)*s,-(g.X-x)*s+(g.Y-y)*c); lo,hi=(x-hx-4,y-hy-4,-1 if z is F_ else -34),(x+hx+4,y+hy+4,36 if z is F_ else 1)
        t.put(m,lo,hi,lambda g:np.maximum(smax(smax(g.D()-o-h,o-.5-g.D(),.1),rr(*u(g),0,0,hx,hy,.5),.18),z(g)))
        for i in (-1,1):
            for j in (-1,1): px,py=x+i*(hx-1.2)*c-j*(hy-1.2)*s,y+i*(hx-1.2)*s+j*(hy-1.2)*c; t.put('bright',(px-2,py-2,lo[2]),(px+2,py+2,hi[2]),lambda g,px=px,py=py:np.maximum(smax(g.D()-o-h-.5,np.sqrt((g.X-px)**2+(g.Y-py)**2)-.62,.35),z(g)))
    plate_('rust',-1.,-20,8.6,7.4,3,F_); plate_('ply',-7.6,-35.5,5.4,6.2,-6,F_); plate_('sign',5.8,-36,6.6,6.8,5,F_,1.5); plate_('rust',11.6,-22,2.6,5.6,-8,F_,1.1); plate_('rust',0,-20,9.5,8.5,-3,B_); plate_('ply',-5,-38,7.0,6.4,4,B_); plate_('rust',8.4,-38,4.8,7.,-5,B_)
    for y in (-28.6,-45.5): t.lay('hide',lambda g,y=y:np.abs(g.Y-y+.25*np.sin(g.X*.4))-1.35,2.2,3.2,(-28,y-3,-28),(28,y+3,32)); t.put('bright',(1,y-3,4),(9,y+3,36),lambda g,y=y:np.maximum(smax(np.abs(g.D()-3.4)-.4,np.abs(rr(g.X,g.Y,4.6,y,1.6,1.9,.3))-.4,.1),F_(g)))
    import math
    pts=curve([(-12.5,-8.,11.),(-7.,-13.,17.2),(0.,-15.4,18.6),(7.,-13.,17.2),(12.5,-8.,11.)],23)
    for i in range(len(pts)-1): a,b_=pts[i],pts[i+1]; m=(a+b_)/2; d=nrm(b_-a); n=nrm(np.cross(d,[0,0,1])) if i%2 else nrm(np.array([0,0,1.])-d*d[2]); t.put('bright',m-2,m+2,lambda g,m=m,n=n,d=d:(lambda x,y,z:(lambda al:(lambda px,py,pz:(lambda q,w:np.hypot(np.sqrt(np.maximum(px**2+py**2+pz**2-w**2,1e-6))-.62,w)-.24)(0,px*n[0]+py*n[1]+pz*n[2]))(x-al*d[0],y-al*d[1],z-al*d[2]))(np.clip(x*d[0]+y*d[1]+z*d[2],-.45,.45)))(g.X-m[0],g.Y-m[1],g.Z-m[2]))
    return t
# ------------------------------------------------------------------ новый набор: чистые бронежилеты (без подсумков) и отдельные разгрузки
def plate(t=None,collar=False):
    """плитник без подсумков: стропы под крепления, широкий пояс, ручка для эвакуации"""
    t=t or V_(); f=sapi(12.2,-45,-9.5); b=sapi(12.4,-45,-8.5)
    t.lay('under',lambda g:np.maximum(f(g)+.6,F_(g)),.2,1.2,(-15,-48,0),(15,-6,30),seam=False); t.lay('cord',lambda g:np.maximum(f(g),F_(g)),.9,3.3,(-15,-48,0),(15,-6,34),k=1.2,molle=(-41,-20)); t.lay('cord',lambda g:np.maximum(b(g),B_(g)),.4,3.1,(-15,-48,-34),(15,-5,0),k=1.2,molle=(-42,-15))
    straps(t,'cord',8.6,2.5,.4,1.5,-15,-15,'pad'); band(t,'cord',-44,-28,.4,1.9,molle=(-43,-29))
    t.put('velcro',(-10,-18,0),(10,-9,34),lambda g:np.maximum(smax(smax(g.D()-3.65,2.4-g.D(),.15),rr(g.X,g.Y,0,-14.2,6.2,2.2,.4),.2),F_(g)))
    t.lay('cord',lambda g:np.maximum(rr(g.X,g.Y,0,-43.2,9.6,2.6,.9),F_(g)),2.6,4.1,(-12,-48,0),(12,-39,36),k=.5)                                   # клапан пояса
    t.put('web',(-7,-15,-32),(7,0,-4),lambda g:np.maximum(smax(np.abs(g.D()-2.2)-.75,np.abs(rr(g.X,g.Y,0,-8.6,3.3,3.4,2.2))-.75,.35),B_(g))); t.put('plastic',(4,-20,0),(14,-9,34),lambda g:np.maximum(smax(np.abs(g.D()-2.6)-1.2,rr(g.X,g.Y,8.6,-13.6,2.9,1.2,.4),.3),F_(g)),None,True)
    if collar: neck(t,'cord',4.6)
    return t
def slim():
    """лёгкий плитник: короткие плиты, по бокам две стропы с пряжками"""
    t=V_(); f=sapi(11.2,-39.5,-10.5); b=sapi(11.4,-39.5,-9.5); t.lay('cord',lambda g:np.maximum(f(g),F_(g)),.3,2.7,(-14,-43,0),(14,-7,34),k=1.0,molle=(-38,-17)); t.lay('cord',lambda g:np.maximum(b(g),B_(g)),.3,2.6,(-14,-43,-34),(14,-6,0),k=1.0,molle=(-38,-15)); straps(t,'cord',7.8,2.2,.3,1.3,-14,-13,'pad')
    for y in (-27.,-35.): t.lay('web',lambda g,y=y:np.maximum(np.abs(g.Y-y)-1.5,9.6-np.abs(g.X)),.3,1.5,(-26,y-3,-26),(26,y+3,30)); t.put('plastic',(11,y-3,2),(26,y+3,26),lambda g,y=y:smax(smax(g.D()-2.4,.6-g.D(),.15),rr(g.Z,g.Y,9.,y,2.3,1.75,.4),.25),None,True)
    t.put('velcro',(-8,-18,0),(8,-10,34),lambda g:np.maximum(smax(smax(g.D()-3.0,2.-g.D(),.15),rr(g.X,g.Y,0,-14.4,5.0,1.8,.4),.2),F_(g))); return t
def storm():
    t=plate(collar=True); t.lay('cord',lambda g:np.maximum(np.maximum(rr(g.X,g.Y,0,-54,8.6,10.,2.8)+np.clip(-54-g.Y,0,12)*.16,F_(g)),2.5-g.Z),1.,3.2,(-12,-68,0),(12,-42,30),k=1.1,molle=(-61,-49)); return {1:t,3:guards('cord')}
def harness(t,m,x,yf,yb,pad='pad'):
    """лямки: спереди от панели, на спине сходятся крестом"""
    straps(t,m,x,2.1,.3,1.3,yf,-15,pad)
    for s in (-1,1): t.lay(m,lambda g,s=s:np.maximum(np.maximum(np.abs(g.X*s+(g.Y-(yb-15)/2)*(2*x/(-15-yb)))-1.7,B_(g)),np.abs(g.Y-(yb-15)/2)-(-15-yb)/2-1.2),.3,1.25+.25*(s>0),(-x-4,yb-3,-26),(x+4,-11,0))
def rig_belt():
    """«Ремень»: пояс и лямки, четыре подсумка"""
    t=V_(); t.lay('canvas',lambda g:np.maximum(np.abs(g.Y+44)-3.0,0*g.X-9),.3,1.6,(-27,-49,-27),(27,-39,30)); t.lay('web',lambda g:np.abs(g.Y+44)-1.3,1.2,2.1,(-27,-47,-27),(27,-41,30)); t.put('bright',(-4,-48,0),(4,-40,34),lambda g:np.maximum(smax(np.abs(g.D()-2.6)-.5,np.abs(rr(g.X,g.Y,0,-44,2.4,2.2,.4))-.55,.15),F_(g)))
    for x in (-12.6,-6.6): pouch(t,'canvas',x,-41.6,2.75,6.6,1.6,3.0)
    pouch(t,'canvas',11.0,-41.8,4.2,6.0,1.6,3.0); pouch(t,'canvas',-9.4,-41.4,4.4,5.6,1.6,3.0,front=False); pouch(t,'canvas',7.0,-41.4,6.2,6.0,1.6,3.6,front=False)
    straps(t,'web',8.6,1.9,.3,1.2,-41,-20,'pad'); t.lay('web',lambda g:np.maximum(np.maximum(np.abs(g.Y+21)-1.6,np.abs(g.X)-10.4),B_(g)),.3,1.35,(-13,-25,-26),(13,-17,0))
    for s in (-1,1): t.lay('web',lambda g,s=s:np.maximum(np.maximum(np.abs(g.X*s-7.)-1.5,B_(g)),np.abs(g.Y+32)-11.),.3,1.2,(-11,-45,-26),(11,-19,0))
    return t
def rig_chest():
    """«Лифчик»: брезентовая панель на груди, три больших подсумка под рожки и гранатные по краям"""
    t=V_(); q=lambda g:np.maximum(rr(g.X,g.Y,0,-27.5,17.,9.6,2.),-(g.Z-1)); t.lay('canvas',q,.3,1.5,(-23,-40,0),(23,-15,32)); 
    for x in (-7.7,0,7.7): pouch(t,'canvas',x,-28.2,3.55,8.6,1.3,3.7); 
    for x in (-13.6,13.6):
        for y in (-23.4,-32.4): pouch(t,'canvas',x,y,2.05,3.9,1.3,2.9,strap=None,clip='bright')
    t.lay('web',lambda g:np.maximum(np.abs(g.Y+33)-1.5,g.Z-3),.3,1.3,(-27,-37,-27),(27,-29,4)); t.put('plastic',(-4,-37,-32),(4,-29,-2),lambda g:np.maximum(smax(smax(g.D()-2.1,.5-g.D(),.15),rr(g.X,g.Y,0,-33,2.6,1.8,.4),.25),B_(g)))
    harness(t,'web',8.8,-19,-31); return t
def rig_mod():
    """«Рейд»: современная разгрузка — открытые магазины, планшетка, рация, боковые сумки, рамка на спине"""
    t=V_(); f=lambda g:np.maximum(rr(g.X,g.Y,0,-30.5,15.2,13.2,2.4)+np.clip(g.Y+26,0,9)*.22,-(g.Z-1)); t.lay('cord',f,.3,1.7,(-20,-47,0),(20,-14,32),molle=(-43,-18))
    for x in (-9.9,-3.3,3.3,9.9): pouch(t,'cord',x,-37.,2.95,6.2,1.5,2.9,flap=False,mag=True,strap=None,clip=None); t.lay('web',lambda g,x=x:np.maximum(rr(g.X,g.Y,x,-35.2,2.95,.65,.2),F_(g)),3.6,4.8,(x-5,-39,0),(x+5,-32,36),k=.2,seam=False)
    pouch(t,'cord',-4.6,-23.,4.6,4.0,1.5,1.9,strap=None,clip=None); t.put('velcro',(-10,-28,0),(1,-18,34),lambda g:np.maximum(smax(smax(g.D()-4.35,3.-g.D(),.15),rr(g.X,g.Y,-4.6,-24.,3.4,1.5,.3),.2),F_(g))); pouch(t,'cord',4.2,-23.4,2.5,3.6,1.5,2.4)
    t.put('plastic',(7,-31,2),(15,-13,32),lambda g:np.maximum(smax(smax(g.D()-4.2,1.3-g.D(),.3),rr(g.X,g.Y,10.2,-22.4,1.9,5.2,.6),.5),F_(g))); t.add('plastic',(6,-20,2),(18,8,32),lambda g:cap(g,[(11.0,-17.,17.4),(11.8,-3.,15.8)],.42)); t.seam.append((None,None))
    t.put('cord',(14,-46,-14),(30,-22,14),lambda g:smax(smax(g.D()-4.6,.6-g.D(),.2),rr(g.Z,g.Y,1.,-35,4.4,6.6,1.),1.1),lambda g:rr(g.Z,g.Y,1.,-35,4.4,6.6,1.),True); t.put('web',(14,-46,-12),(30,-22,14),lambda g:smax(smax(g.D()-5.1,1.6-g.D(),.2),rr(g.Z,g.Y,1.,-35,.8,6.9,.2),.2),None,True)
    t.lay('cord',lambda g:np.maximum(np.abs(g.Y+36)-3.4,g.Z-2),.3,1.4,(-27,-42,-27),(27,-30,4),molle=(-39,-33)); harness(t,'cord',8.8,-20,-33); return t
def guards(mat,n=1,w=2.4):
    """наплечники: слои внахлёст, кость левой руки (правая — отражение)"""
    arm(1); a=V_()
    for i in range(n): y=-6.5-i*6.4; q=lambda g,y=y:np.maximum(np.maximum(np.abs(g.Y-y)-(8.6 if n==1 else 4.6),18.2+.35*np.abs(g.Y+7)-g.X),-99); a.lay(mat,q,.7+.0*i,w+.9-.35*i,(14,y-14,-20),(37,8,20),k=1.0)
    a.lay('web',lambda g:np.maximum(np.abs(g.Y+(16 if n==1 else 20))-1.2,17-g.X*0-99),.4,1.3,(13,-26,-18),(36,-12,18)); arm(0); return a
def assault(full=True):
    t=carrier(collar=True); q=lambda g:np.maximum(rr(g.X,g.Y,0,-53,8.4-.0*g.Y,9.5,2.6),F_(g)); band(t,'cord',-47,-26,1.2,2.6,molle=(-46,-27))
    pouch(t,'cord',5.6,-24.2,3.2,3.4,3.0,2.0); 
    if not full: return {1:t}
    t.lay('cord',lambda g:np.maximum(np.maximum(rr(g.X,g.Y,0,-54,8.6,10.,2.8)+np.clip(-54-g.Y,0,12)*.16,F_(g)),2.5-g.Z),1.,3.2,(-12,-68,0),(12,-42,30),k=1.1,molle=(-60,-49)); return {1:t,3:guards('cord')}
def sapper(full=True):
    t=V_(); f=sapi(13.4,-34,-7.5,top=.7); t.lay('under',lambda g:np.maximum(np.abs(g.X)-18.5,-50-g.Y+0*g.X)+np.where(g.Y>-12,(np.abs(g.X)-11).clip(0),0),.2,1.3,(-24,-52,-26),(24,-4,28),seam=False)
    t.lay('ply',lambda g:np.maximum(f(g),F_(g)),1.,5.0,(-17,-37,0),(17,-4,36),k=1.6,seam=False); t.lay('ply',lambda g:np.maximum(sapi(13.4,-36,-7)(g),B_(g)),1.,4.6,(-17,-39,-36),(17,-3,0),k=1.6,seam=False); t.lay('cord',lambda g:np.maximum(f(g)+3.2,F_(g)),4.6,5.5,(-17,-37,0),(17,-4,36),k=.4,molle=(-31,-14))
    for i in range(3): y=-37.5-i*5.6; t.lay('ply',lambda g,y=y,i=i:np.maximum(np.maximum(np.abs(g.Y-y)-3.5,np.abs(g.X)-13.2+i*1.0),F_(g)),1.2,4.6-.3*i,(-17,y-6,0),(17,y+6,36),k=1.0,seam=False); t.lay('ply',lambda g,y=y,i=i:np.maximum(np.maximum(np.abs(g.Y-y)-3.5,np.abs(g.X)-12.6),B_(g)),1.0,4.2-.3*i,(-17,y-6,-36),(17,y+6,0),k=1.0,seam=False)
    band(t,'cord',-46,-24,.9,3.0,molle=(-45,-25)); straps(t,'cord',9.0,3.2,.5,2.2,-13,-13,'pad'); neck(t,'cord',10.,11.2,3.0); neck(t,'ply',7.,12.6,1.6)
    for y in (-28,-41): t.lay('web',lambda g,y=y:np.maximum(np.abs(g.Y-y)-1.3,12.2-np.abs(g.X)),2.6,3.8,(-29,y-3,-28),(29,y+3,32)); t.put('plastic',(11,y-3,0),(26,y+3,28),lambda g,y=y:smax(smax(g.D()-4.5,2.6-g.D(),.15),rr(g.Z,g.Y,8.,y,2.0,1.9,.4),.25),None,True)
    if not full: return {1:t}
    for i in range(3): y=-55.-i*4.6; t.lay('ply',lambda g,y=y,i=i:np.maximum(np.maximum(np.abs(g.Y-y)-3.2,np.abs(g.X)-8.8+i*1.3),F_(g)),1.2,4.0-.3*i,(-12,y-5,0),(12,y+5,32),k=.9,seam=False)
    return {1:t,3:guards('ply',3,3.4)}
# ---------------------------------------------------------------- краска: ткань, строчка, стропы
_bake=lib.bake
def cloth_extra(al,seams,col):
    def f(C,P,N,mt):
        fab=np.isin(mt,list(FAB)); q=(P-LO)/VX-.5; d=np.full((len(al.c),len(P)),9.,np.float32)
        for i,(m,a,b,v) in enumerate(al.c):
            k=((q>=a)&(q<=b-1)).all(1)
            if k.any(): d[i,k]=ni.map_coordinates(v,(q[k]-a).T,order=1)
        w=np.argmin(d,0); s=np.where(np.abs(N[:,2])>np.abs(N[:,0]),P[:,0],P[:,2]); y=P[:,1]
        th=np.where(np.floor(s*2.6)%2==np.floor(y*2.6)%2,1.,0.); C*=np.where(fab,.90+.12*th+.14*(vn(P,3.1,9,2)-.3),1.)[:,None]          # плетение
        rb=np.isin(mt,['web']); C*=np.where(rb,.86+.24*np.abs(np.sin(y*4.5)),1.)[:,None]; vel=mt=='velcro'; C*=np.where(vel,.72+.6*vn(P,7.,4,1),1.)[:,None]
        for i,(sg,ml) in enumerate(seams):
            j=np.where(w==i)[0]
            if not len(j): continue
            a,b=al.c[i][1],al.c[i][2]
            if sg is not None:
                e=ni.map_coordinates(sg,(q[j]-a).T,order=1,mode='nearest'); tape=ss(-1.25,-1.05,e); C[j]*=(1-.24*tape)[:,None]; edge=np.exp(-((e+1.15)/.13)**2); C[j]*=(1-.45*edge)[:,None]
                st=np.exp(-((e+1.75)/.11)**2)+np.exp(-((e+.55)/.11)**2); dash=(np.sin((s[j]+y[j]*.9)*7.)>-.25); C[j]=C[j]*(1-.5*(st*dash)[:,None])+np.clip(C[j]*1.7+16,0,255)*.5*(st*dash)[:,None]
            if ml is not None:
                y0,y1=ml; r=(y[j]-y0)/5.0; on=(y[j]>y0)&(y[j]<y1); fr=r%1; row=(fr>.12)&(fr<.60)&on; ed=np.exp(-((fr-.12)/.05)**2)+np.exp(-((fr-.60)/.05)**2); sh=np.where(on,ed,0); C[j]*=(1-.55*sh)[:,None]; hi=np.where(row,1.13+.12*np.abs(np.sin(y[j]*5)),np.where(on,.88,1.)); C[j]*=hi[:,None]
                bar=np.abs(((s[j]/4.3)%1)-.5); tk=np.exp(-((bar-.5)/.045)**2)*row; C[j]*=(1-.42*tk)[:,None]
        # складки ткани
        fo=vn(P*[.35,1.,.35],.42,31,3); C*=np.where(fab,1+(fo-.5)*.30,1.)[:,None]; return C
    return f
OD='#4f5339'
KH,COY,BLK='#5a5b3e','#836b49','#2d2f32'
VV=[ # ид, основа, название, класс (0 — разгрузка, −1 — только в составе костюма), кг, прочность, цвета, рисунок ткани
 ('kora_black','kora','Бронежилет «Кора»',2,3.2,120,dict(cord='#2b2c2f',web='#232427',velcro='#1c1d1f'),None),
 ('slim_olive','slim','Бронежилет «Щит»',3,5.4,150,dict(cord='#565a3e'),None),
 ('slim_black','slim','Бронежилет «Щит» чёрный',3,5.4,150,dict(cord=BLK,web='#26272a',pad='#222325',velcro='#1d1e20'),None),
 ('plate_olive','plate','Бронежилет «Страж»',4,7.5,180,dict(cord='#545940'),None),
 ('plate_black','plate','Бронежилет «Страж» чёрный',4,7.5,180,dict(cord=BLK,web='#26272a',pad='#222325',velcro='#1d1e20'),None),
 ('plate_multi','plate','Бронежилет «Страж» лес',4,7.5,185,dict(web='#6c6446',pad='#5a5238',velcro='#5a5238'),('cord','multi')),
 ('storm_green','storm','Бронежилет «Рубеж»',5,12.5,250,dict(cord='#4d5640',web='#3e4632'),None),
 ('storm_black','storm','Бронежилет «Рубеж» чёрный',5,12.5,250,dict(cord='#303236',web='#26282b',pad='#222325',velcro='#1d1e20'),None),
 ('stone_olive','sapper','Броня «Глыба»',6,21.0,360,dict(ply='#4b5038',cord='#3f422e'),None),
 ('stone_black','sapper','Броня «Глыба» чёрная',6,21.0,360,dict(ply='#303236',cord='#26272a',web='#1f2022',pad='#1f2022'),None),
 ('belt_olive','rig_belt','Разгрузка «Ремень»',0,1.4,4,dict(canvas=KH,web='#474a31'),None),
 ('chest_khaki','rig_chest','Разгрузка «Лифчик»',0,1.9,8,dict(canvas='#77704e',web='#5a5439',pad='#4f4a33'),None),
 ('chest_black','rig_chest','Разгрузка «Лифчик» чёрная',0,1.9,8,dict(canvas='#34363a',web='#26272a',pad='#1f2022'),None),
 ('mod_coyote','rig_mod','Разгрузка «Рейд»',0,2.6,12,dict(cord=COY,web='#6b5638',pad='#54452f',velcro='#5e4c33'),None),
 ('mod_black','rig_mod','Разгрузка «Рейд» чёрная',0,2.6,12,dict(cord=BLK,web='#26272a',pad='#222325',velcro='#1d1e20'),None),
 ('mod_multi','rig_mod','Разгрузка «Рейд» лес',0,2.6,12,dict(web='#6c6446',pad='#5a5238',velcro='#5a5238'),('cord','multi')),
 ('scrap_rust','scrap','',-1,0,0,{},None), ('scrap_dark','scrap','',-1,0,0,dict(hide='#2c2523',rust='#46413c',sign='#7a2f22'),None),
 ('carrier_olive','carrier','',-1,0,0,dict(cord='#545940'),None),
 ('assault_tan','assault_l','',-1,0,0,dict(cord='#85775a',web='#6e6146',pad='#574c36',velcro='#5e523a'),None),
 ('assault_green','assault','',-1,0,0,dict(cord='#4d5640',web='#3e4632'),None),
 ('assault_digital','assault','',-1,0,0,dict(web='#4a4f36'),('cord','digital')),
 ('assault_black','assault','',-1,0,0,dict(cord='#303236',web='#26282b',pad='#222325',velcro='#1d1e20'),None),
 ('assault_snow','assault','',-1,0,0,dict(web='#9a9d99',pad='#7d807d',velcro='#6f726f'),('cord','snow')),
 ('sapper_lite','sapper_l','',-1,0,0,dict(ply='#5b5e47',cord='#4a4c38'),None),
 ('sapper_grey','sapper','',-1,0,0,dict(ply='#6b7072',cord='#4a4e51',web='#3a3d40',pad='#33363a'),None)]
GEO=dict(kora=kora,slim=slim,plate=plate,storm=storm,rig_belt=rig_belt,rig_chest=rig_chest,rig_mod=rig_mod,scrap=scrap,carrier=carrier,assault=lambda:assault(True),assault_l=lambda:assault(False),sapper=lambda:sapper(True),sapper_l=lambda:sapper(False))
import ideav; GEO.update(ideav.forms(sys.modules[__name__])); VV+=ideav.VESTS
REST={1:(0,0,0),2:(-4.2,1.7,0),3:(4.2,1.7,0)}
def fit(X,Wd): return X
def make(geo,vars_,S=1024,n=(7000,700)):
    B=GEO[geo](); B=B if isinstance(B,dict) else {1:B}; al=Item(); sm=[]; Vs=[];Ts=[];bn=[];o=0
    for b,it in B.items():
        assert len(it.seam)==len(it.c),(geo,b,len(it.seam),len(it.c)); F=it.field(); V,T=mesh(F,n[b>1]); Vs.append(V);Ts.append(T+o);bn+=[b]*len(T);o+=len(V); al.c+=it.c; sm+=it.seam
    V=np.vstack(Vs);T=np.vstack(Ts).astype(np.uint32);bn=np.array(bn);F=al.field(); out={}
    for id,col,cm in vars_: vm,ix,uv,im=_bake(al,F,V,T,S,col,cm,extra=ideav.chain_(cloth_extra(al,sm,col),*([ideav.PAINTV[id]()] if id in ideav.PAINTV else []))); out[id]=im
    X=soup_(F,V,ix,uv,vm); X[:,:3]*=np.array([1,-1,-1])/K; X[:,5:]*=[1,-1,-1]; parts=[]; f=np.repeat(bn,3)
    for b in B:
        x=X[f==b]; q=[(b,x)]
        if b==3: y=x.copy(); y[:,0]*=-1; y[:,5]*=-1; q.append((2,y.reshape(-1,3,8)[:,[0,2,1]].reshape(-1,8)))
        for k,z in q: z=z.copy(); z[:,:3]=(z[:,:3]-REST[k])/16; parts.append((k,z.astype(np.float32)))
    return parts,out
OVER=dict(o=(3.4,1.9,1.7),x=(5.2,3.7,2.9))                             # разгрузка поверх броника (o) и поверх «Глыбы» (x): насколько отодвинуть спереди-сзади, по бокам, на плечах
def over(P,k):
    """та же разгрузка, надетая поверх броника: точки отодвинуты от тела по нормали одежды"""
    fb,sd,sh=OVER[k]; D=ni.gaussian_filter(ENVS[0],4.); G=np.gradient(D,VX); out=[]
    for b,x in P:
        x=x.copy(); u=x[:,:3]*16*K*[1,-1,-1]; q=((u-LO)/VX-.5).T; n=np.stack([ni.map_coordinates(g,q,order=1,mode='nearest') for g in G],1); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-6
        t=np.where(n[:,1]>.55,1,ss(.25,.55,n[:,1])*(u[:,1]>-16)); a=ss(.45,.8,np.abs(n[:,2])); d=(fb*a+sd*(1-a))*(1-t)+sh*t; x[:,:3]=(u+n*d[:,None])*[1,-1,-1]/K/16; out.append((b,x.astype(np.float32)))
    return out
def whole(P): return np.vstack([np.hstack([x[:,:3]+np.array(REST[b])/16,x[:,3:]]) for b,x in P]).astype(np.float32)
if __name__=='__main__':
    O=GR.OUT; ids=sys.argv[1:]; rows=[]; bodies=['green','duty','camo','guard','navy','snow']
    def bod(id):
        b=open(lib.S0R+'face/pkg/assets/stalface/body/camo.bin','rb').read(); n=sum(struct.unpack('>iiiii',b[:20])[2:]); return np.frombuffer(b,'>f4',n*14,20).reshape(-1,14)[:,:8].astype(np.float32),cv2.imread(R0+f'face/skins/assets/stalface/textures/body/{id}.jpg' if os.path.exists(R0+f'face/skins/assets/stalface/textures/body/{id}.jpg') else R0+f'face/pkg/assets/stalface/textures/body/{id}.jpg')
    OW,GR.OUT=GR.OUT,GR.OUT
    for geo in GEO:
        v=[(a,c,cm) for a,g,_,_,_,_,c,cm in VV if g==geo and (not ids or a in ids or geo in ids)]
        if not v: continue
        P,ims=make(geo,v); w=GR.write('../vest/'+geo,P); print(geo,w,flush=True); [GR.write(f'../vest/{geo}_{k}',over(P,k)) for k in OVER if geo.startswith('rig_')]
        for id,im in ims.items():
            if os.path.exists(O+f'textures/vest/{id}.png'): os.remove(O+f'textures/vest/{id}.png')
            cv2.imwrite(O+f'textures/vest/{id}.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,88]); A=whole(P); (cv2.imwrite(O+f'textures/item/{id}.png',GR.icon(A,im)),GR.item_json(id)) if next(q[3] for q in VV if q[0]==id)>=0 else 0
            h,bt=bod(bodies[len(rows)%6]); h[:,3]=h[:,3]*.5+.5; a=A.copy(); a[:,3]*=.5; at=np.hstack([cv2.resize(im,(1024,1536)),cv2.resize(bt,(1024,1536))]); Z=np.vstack([a,h]).astype(np.float32); Z[:,[1,2,6,7]]*=-1; Z[:,5:]=[0,1,0]; c=np.array([0,-.42,0]); q=np.hstack([pv.render(Z,at,c+nrm(e)*5,c,13.5,330,330) for e in ((0,.05,1),(.8,.12,.75),(-.5,.1,-1))]); cv2.putText(q,id,(5,18),0,.6,(0,0,200),2); rows.append(q)
    while len(rows)%2: rows.append(rows[0]*0+255)
    cv2.imwrite('/tmp/vests.jpg',np.vstack([np.hstack(rows[i:i+2]) for i in range(0,len(rows),2)]))
    if 1: json.dump([dict(id=a,geo=g,name=n,cls=c,kg=kg,hp=hp) for a,g,n,c,kg,hp,_,_ in VV],open(R0+'armor/pkg/stalarmor_vests.json','w'),ensure_ascii=False,indent=0)
