from lib import *
EY=(3.05,11.4)
neckcut=lambda g,o,r=8.6: smax(o,np.sqrt(g.X**2+np.where(g.Z>-1,(g.Z+1.)*.72,g.Z+1.)**2)-r-1.6*np.clip(g.Y-1.5,0,9),1.2)
def strapband(it,mat,y0,h,s=1.4,off=.35,th=.35,tilt=0,front=6.,lo=-17):
    """ремень вокруг головы: полоса на высоте y0 (у висков), наклон tilt; спереди обрывается у z=front"""
    it.add(mat,(-11,y0-8,lo),(11,y0+8,front+1),lambda g:np.maximum(np.maximum(np.abs(g.D(s)-off)-th/2,np.abs(g.Y-y0-tilt*(g.Z-front)*.1)-h/2),g.Z-front))
def topstrap(it,mat,x0,w,s=1.4,off=.35,th=.35,y=12.,zf=9.,zb=-12): it.both(mat,(0,y,-17),(11,26,zf+1),lambda g:np.maximum(np.maximum(np.maximum(np.abs(g.D(s)-off)-th/2,np.abs(g.X-x0)-w/2),y-g.Y),g.Z-zf))
def lens(it,x,y,z,d,r,ring='steel',fr=.45,dep=1.1,glass='glass'):
    d=nrm(d); c=np.array([x,y,z]); lo,hi=c-r-2.2,c+r+2.2
    f1=lambda g:np.minimum(np.maximum(cyl(g,c-d*dep,d,dep+.35,r+fr,.12),-cyl(g,c-d*.05,d,3,r-.05,.05)),1e9)
    it.both(ring,lo,hi,f1); it.both(glass,lo,hi,lambda g:np.maximum(cyl(g,c-d*.5,d,.62,r+.02,.05),np.sqrt((g.X-(c-d*r*2.6)[0])**2+(g.Y-(c-d*r*2.6)[1])**2+(g.Z-(c-d*r*2.6)[2])**2)-r*2.6-.12))
def can(it,a,d,r,L,mat='can',lid='steel',lo=None,hi=None):
    """фильтрующая коробка: рёбра жёсткости, горловина, донце с отверстиями"""
    d=nrm(d); a=np.array(a,float); lo=np.minimum(a,a+d*(L+1.6))-r-1; hi=np.maximum(a,a+d*(L+1.6))+r+1; n=[(0,L,r)]+[(q,q+.45,r+.16) for q in (.25,L*.33,L*.66,L-.7)]
    it.add(mat,lo,hi,lambda g:lat(g,a+d*1.1,d,n,.12)); it.add(lid,lo,hi,lambda g:lat(g,a-d*.6,d,[(0,1.9,r*.46),(.7,1.2,r*.54)],.08)); it.add('dark',lo,hi,lambda g:cyl(g,a+d*(1.1+L-.02),d,.10,r*.62,.03))
def gp5():
    """ГП-5: резиновый шлем-маска целиком на голову, круглые очки, коробка снизу"""
    it=Item(); it.mat='greyrub'
    def body(g):
        D=g.D(1.8); o=D-.42; n=box(g,(0,9.6,10.),(1.1,3.2,2.4),1.0,rx(-14)); o=smin(o,n,1.6)                                      # обтекатели от носа к очкам
        for s in (-1,1): o=smin(o,cap(g,[(s*1.0,8.2,11.6),(s*3.0,9.0,10.2),(s*5.4,9.6,7.4)],.45),1.0); o=smin(o,cyl(g,(s*3.35,11.5,7.4),(s*.20,0,1),2.6,3.15,.4),.9)
        o=smin(o,cyl(g,(0,3.9,7.2),(0,-.35,1),4.0,3.0,.5),1.8)
        for s in (-1,1): o=smax(o,-cyl(g,(s*3.35+s*.2*2.6,11.5,10.0),(s*.20,0,1),8,2.75,.1),.2)
        o=neckcut(g,o); return smax(o,-g.Y-3.4-.10*g.Z,.4)
    it.add('greyrub',(-13,-6,-17),(13,27,17),body); lens(it,3.35,11.5,10.35,(.20,0,1),2.55,'steel',.42)
    a=np.array([0,3.2,10.4]); d=nrm((0,-.62,.8)); it.add('black',(-4,-3,7),(4,8,17),lambda g:lat(g,a,d,[(-1.5,1.4,2.5),(.2,.7,2.75)],.15)); can(it,a+d*1.6,d,4.6,5.6); it.add('steel',(-3,-1,6),(3,8,14),lambda g:cyl(g,(0,5.2,10.6),(0,.15,1),1.2,1.35,.15)); it.add('dark',(-3,-1,6),(3,8,14),lambda g:cyl(g,(0,5.2,11.75),(0,.15,1),.12,.9,.03)); return it
def pmk():
    """ПМК: чёрная лицевая маска, крупные скруглённые стёкла, коробка слева, затылочные ремни"""
    it=Item()
    d=nrm((.42,.02,1)); c=np.array([4.0,11.5,9.4]); R=np.stack([nrm(np.cross([0,1,0],d)),nrm(np.cross(d,nrm(np.cross([0,1,0],d)))),d])
    def face(g):
        D=g.D(1.4); o=np.abs(D-.42)-.34; e=np.maximum(np.abs(g.X)/8.6,0)**2.4+np.abs((g.Y-8.0)/9.8)**2.6-1; o=smin(o,smax(D-.75,box(g,(0,6.6,9.5),(2.4,4.6,4.),1.2),1.),1.3); o=smin(o,cyl(g,(0,4.0,7.),(0,-.2,1),4.4,2.7,.5),1.4); o=smax(o,e*3.6,.5); q=lambda s:(lambda u,v,w:np.maximum(((np.abs(u)/3.3)**2.7+(np.abs(v)/2.7)**2.7)**(1/2.7)*2.7-2.7,-.4-w))(*[(s*g.X-c[0])*R[i][0]+(g.Y-c[1])*R[i][1]+(g.Z-c[2])*R[i][2] for i in range(3)]); o=np.maximum(o,-np.minimum(q(1),q(-1))); return smax(o,-(g.Z-.8+.10*(8-g.Y)),.4)
    it.add('rubber',(-11,-4,-3),(11,20,16),face)
    it.add('rubber',(-11,-4,-3),(11,20,16),lambda g:np.maximum(np.abs(g.D(1.4)-.62)-.45,np.abs((np.abs(g.X)/8.6)**2.4+np.abs((g.Y-8.0)/9.8)**2.6-.93)*3.4-.38+np.maximum(0,2.-g.Z)*.6))   # валик по краю
    el=lambda g,rx_,ry_,z0,z1,rd=.15:(lambda u,v,w:np.maximum((((np.abs(u)/rx_)**2.7+(np.abs(v)/ry_)**2.7)**(1/2.7)-1)*min(rx_,ry_),np.maximum(z0-w,w-z1)))(*[(g.X-c[0])*R[i][0]+(g.Y-c[1])*R[i][1]+(g.Z-c[2])*R[i][2] for i in range(3)])
    it.both('black',(-1,6,3),(11,17,15),lambda g:np.maximum(np.maximum(el(g,3.65,3.05,-2.2,.55),-el(g,3.1,2.5,-.05,3)),.12-g.X)); it.both('glass',(-1,6,3),(11,17,15),lambda g:np.maximum(el(g,3.14,2.54,-.6,.16),.2-g.X))
    a=np.array([0,3.9,10.8]); d2=nrm((0,-.2,1)); it.add('black',(-4,-1,8),(4,9,16),lambda g:np.minimum(lat(g,a,d2,[(-1,1.0,2.45),(.9,1.35,2.2)],.15),box(g,(0,3.9,12.2),(1.7,.25,.35),.1))); it.add('dark',(-4,-1,8),(4,9,16),lambda g:np.minimum(cyl(g,a+d2*1.32,d2,.1,1.75,.03),99))
    can(it,(-5.4,3.2,8.0),(-.82,-.25,.5),3.9,2.6,'black','black'); it.add('black',(1,-1,3),(11,8,13),lambda g:lat(g,(4.9,3.3,7.6),(.82,-.2,.5),[(0,1.9,2.2),(1.5,2.1,1.9)],.15))
    for y,t in ((12.6,.6),(5.6,-.5)): strapband(it,'blackstrap',y,1.5,tilt=t,front=1.8)
    topstrap(it,'blackstrap',2.6,1.4,zf=6.,y=14.5); it.add('blackstrap',(-4,8,-17),(4,17,-4),lambda g:np.maximum(np.abs(g.D(1.4)-.5)-.3,box(g,(0,11.5,-11),(3.,2.6,5),.6))); return it
def pano():
    """маска с цельным широким стеклом и двумя фильтрами по бокам"""
    it=Item()
    def face(g):
        D=g.D(1.4); o=np.abs(D-.45)-.36; e=(np.abs(g.X)/8.7)**2.6+np.abs((g.Y-8.2)/9.9)**2.8-1; o=smin(o,smax(D-1.1,box(g,(0,5.2,9.5),(3.,4.2,5.),1.6),1.2),1.4); o=smax(o,e*3.6,.5); return smax(o,-(g.Z-.8+.08*(8-g.Y)),.4)
    it.add('rubber',(-11,-4,-3),(11,20,17),face); V=lambda g:np.sqrt((g.X/1.02)**2+((g.Z-1.2)*1.0)**2)-9.9+.018*(g.Y-11.6)**2; e=lambda g,k:(np.abs(g.X/(7.3*k))**3+np.abs((g.Y-11.7+.9*np.exp(-(g.X/1.5)**2)*(g.Y<11.7)*-1)/(3.35*k))**3)**(1/3)-1
    it.add('black',(-10,6,0),(10,18,15),lambda g:np.maximum(np.maximum(np.maximum(V(g)-.42,-V(g)-1.6),e(g,1.09)*3.2),np.maximum(-e(g,.96)*3.2,-(g.Z-2))-0)); it.add('glass',(-10,6,0),(10,18,15),lambda g:np.maximum(np.maximum(np.maximum(V(g)-.12,-V(g)-.6),e(g,.98)*3.2),-(g.Z-2)))
    it.add('black',(-4,0,8),(4,9,18),lambda g:np.minimum(box(g,(0,4.5,13.6),(1.7,2.1,1.),.5,rx(-10)),box(g,(0,4.5,14.5),(1.2,.18,.25),.08)))
    for s in (1,): it.both('black',(1,-2,4),(12,9,16),lambda g:lat(g,(4.2,3.6,9.4),(.8,-.16,.58),[(0,1.4,2.2),(1.3,2.0,2.9)],.15)); it.both('can',(1,-3,4),(14,10,18),lambda g:lat(g,(5.6,3.3,10.4),(.8,-.16,.58),[(0,2.2,3.35),(.3,.7,3.5),(1.5,1.9,3.5)],.2)); it.both('dark',(1,-3,4),(14,10,18),lambda g:cyl(g,np.array([5.6,3.3,10.4])+nrm((.8,-.16,.58))*2.18,(.8,-.16,.58),.1,2.5,.03))
    for y,t in ((12.8,.5),(5.8,-.5)): strapband(it,'strap',y,1.5,tilt=t,front=1.8)
    topstrap(it,'strap',2.6,1.4,zf=6.,y=14.5); it.add('strap',(-4,8,-17),(4,17,-4),lambda g:np.maximum(np.abs(g.D(1.4)-.5)-.3,box(g,(0,11.5,-11),(3.,2.6,5),.6))); return it
def resp():
    """респиратор: резиновая полумаска, два круглых фильтра, ремни"""
    it=Item(); it.add('rubber',(-9,-3,2),(9,12,16),lambda g:smax(smax(smin(np.abs(g.D(.8)-.4)-.35,smax(g.D(.8)-1.5,box(g,(0,4.4,10),(2.4,3.4,4.),1.4),1.2),1.2),((np.abs(g.X)/5.4)**2.3+np.abs((g.Y-3.9)/(5.2-.0*g.Y))**2.3-1)*2.4,.5),-(g.Z-4.6),.4))
    it.both('black',(0,-2,5),(11,9,16),lambda g:lat(g,(2.7,3.7,10.4),(.72,-.12,.68),[(0,1.6,1.9),(1.2,1.9,2.6)],.12)); it.both('pink',(0,-2,5),(11,9,17),lambda g:lat(g,(3.7,3.5,11.4),(.72,-.12,.68),[(.2,1.7,2.95),(.7,1.0,3.05)],.35)); it.both('black',(0,-2,5),(11,9,17),lambda g:np.maximum(lat(g,(3.7,3.5,11.4),(.72,-.12,.68),[(1.4,1.85,3.05)],.1),-cyl(g,np.array([3.7,3.5,11.4]),(.72,-.12,.68),6,2.45,.05)))
    it.add('black',(-3,-1,8),(3,8,16),lambda g:lat(g,(0,3.5,11.4),(0,-.3,1),[(0,1.5,1.6),(1.3,1.7,1.35)],.15)); it.add('dark',(-3,-1,8),(3,8,16),lambda g:cyl(g,np.array([0,3.5,11.4])+nrm((0,-.3,1))*1.68,(0,-.3,1),.1,1.0,.02))
    strapband(it,'blackstrap',9.4,1.1,.8,.2,.3,-1.5,5.5); strapband(it,'blackstrap',2.6,1.1,.8,.2,.3,-.6,5.5); return it
def baff():
    """балаклава: вязаная ткань, прорезь для глаз"""
    it=Item(); it.add('wool',(-13,-8,-17),(13,27,16),lambda g:(lambda D:np.maximum(np.maximum(np.abs(D-.14+.05*np.sin(g.Y*2.2+np.sin(g.X*.8)))-.28,-(((np.abs(g.X)/6.0)**3+np.abs((g.Y-11.2)/2.1)**3)**(1/3)-1)*2.0*(g.Z>2)-(g.Z<=2)*9),np.maximum(-g.Y-5.,neckcut(g,g.Y*0-9,8.2))))(g.D(.8))); return it
# ---------------------------------------------------------------- шлемы
def dome_(g,off,rim,c=(0,12.5,-.6),r=(9.6,12.2,11.6),k=.5):
    """купол каски: по сглаженной голове с запасом off, но круглее; rim(g) — нижний край"""
    o=smin(g.D(1.8)-off,ell(g,c,r),1.5); return o
def shellh(it,mat,off,rim,th=.95,c=(0,12.5,-.6),r=(9.6,12.2,11.6)): it.add(mat,(-14,3,-17),(14,27,16),lambda g:smax(smax(dome_(g,off,rim,c,r),-(dome_(g,off,rim,c,r)+th),.12),rim(g),.25))
def chin(it,mat='strap',off=.28):
    """подбородочный ремень"""
    for z0,z1,y1 in ((3.8,1.2,14.),(-2.2,-.6,14.)): it.both(mat,(0,-1,-8),(10,16,11),lambda g:np.maximum(np.maximum(np.abs(g.D(.8)-off)-.16,np.abs(g.Z-(z0+(z1-z0)*np.clip((8-g.Y)/6,0,1)+np.clip((3.5-g.Y)/3.5,0,1)*3.0))-.6),np.maximum(g.Y-y1,1.2-g.Y)))
    it.add(mat,(-8,-3,0),(8,4,11),lambda g:np.maximum(np.maximum(np.abs(g.D(.8)-off)-.18,np.abs(g.Z-4.8-.5*(g.Y-1.2))-.75),np.maximum(g.Y-2.2,-.4-g.Y)))
def steel():
    """стальная каска: гладкая, с ободом"""
    it=Item(); rim=lambda g:(12.6-1.6*np.clip(-g.Z/11,0,1)-.9*np.exp(-(g.X/9)**6)*0+.9*np.clip(g.Z/11,-1,1)*(g.Z>0))-g.Y; shellh(it,'paint',2.0,rim); it.add('paint',(-14,8,-17),(14,16,16),lambda g:np.maximum(np.abs(dome_(g,2.0,rim)+.05)-.34,np.abs(rim(g)+.2)-.3))
    it.both('steel',(5,12,-9),(14,19,9),lambda g:np.minimum(np.maximum(dome_(g,2.0,rim)-.12,((g.Y-15.3)**2+(g.Z-3.6)**2)**.5-.42),np.maximum(dome_(g,2.0,rim)-.12,((g.Y-15.3)**2+(g.Z+4.6)**2)**.5-.42))); it.add('leather',(-11,9,-14),(11,15,12),lambda g:np.maximum(np.abs(g.D(1.8)-.7)-.3,np.abs(g.Y-12.9)-1.3)); chin(it,'leather'); return it
def ratnik():
    """армейский шлем в тканевом чехле: рельсы, площадка, ремни"""
    it=Item(); rim=lambda g:np.where(g.Z>4,13.6,13.6-4.6*ss(4.,.5,g.Z)+1.0*ss(-5,-11,g.Z))-g.Y; c,r=(0,12.6,-.7),(9.9,12.2,12.2); it.add('cloth',(-14,3,-17),(14,27,16),lambda g:(lambda d:smax(smax(d+.05*np.sin(g.X*1.7+2*np.sin(g.Y*.6))*np.sin(g.Z*1.3),-(d+1.),.12),rim(g),.3))(dome_(g,2.1,rim,c,r)))
    d=lambda g:dome_(g,2.1,rim,c,r); it.add('strap',(-14,3,-17),(14,27,16),lambda g:np.maximum(np.maximum(d(g)-.22,-d(g)-.3),np.minimum(np.abs(np.abs(g.X)-3.4)-.45+(g.Y<14.5)*9,np.maximum(np.abs(g.Y-15.4+.1*g.Z)-.45,-9)))); it.add('black',(-4,14,6),(4,22,16),lambda g:np.minimum(np.maximum(d(g)-.75,box(g,(0,17.2,11),(1.7,1.9,4),.4)),np.maximum(d(g)-1.0,box(g,(0,16.6,12),(.9,1.0,4),.25))))
    it.both('black',(6,8,-10),(15,17,8),lambda g:np.maximum(np.maximum(d(g)-.75,-d(g)-.2),box(g,(10,12.6,-1.8),(6,.85,5.2),.3,rx(8)))); it.both('dark',(6,8,-10),(15,17,8),lambda g:np.maximum(np.maximum(d(g)-.82,-d(g)-.2),box(g,(10,12.6,-1.8),(6,.22,4.7),.1,rx(8)))); it.add('foam',(-11,9,-14),(11,16,12),lambda g:np.maximum(np.abs(g.D(1.8)-.8)-.45,np.abs(g.Y-14.2)-1.2+.0)); chin(it); return it
def fast():
    """лёгкий шлем с открытыми ушами, наушники"""
    it=Item(); rim=lambda g:np.where(g.Z>3.5,14.0,14.0+1.4*ss(3.5,1.5,g.Z)-4.2*ss(-4.2,-7.6,g.Z))-g.Y; c,r=(0,12.6,-.8),(9.4,12.,12.); d=lambda g:dome_(g,1.75,rim,c,r); shellh(it,'tan',1.75,rim,.95,c,r)
    it.both('black',(5,11,-11),(14,20,9),lambda g:np.maximum(np.maximum(d(g)-.55,-d(g)-.1),box(g,(10,16.4,-1.6),(6,.7,5.6),.25,rx(9)))); it.both('dark',(5,11,-11),(14,20,9),lambda g:np.maximum(np.maximum(d(g)-.62,-d(g)-.1),box(g,(10,16.4,-1.6),(6,.2,5.1),.1,rx(9)))); it.add('black',(-4,14,6),(4,23,16),lambda g:np.minimum(np.maximum(d(g)-.6,box(g,(0,18.,11),(1.6,2.1,4),.4)),np.maximum(d(g)-.9,box(g,(0,17.4,12),(.85,1.1,4),.25)))); it.add('blackstrap',(-14,14,-14),(14,27,9),lambda g:np.maximum(np.maximum(d(g)-.16,-d(g)-.2),np.minimum(box(g,(0,24,-1),(3.6,6,2.2),.4),box(g,(0,21,-10),(2.4,2.6,6),.4))))
    it.both('can',(4,3,-7),(15,16,7),lambda g:smin(box(g,(8.9,9.5,-.4),(1.7,3.9,2.9),1.2),box(g,(10.3,9.5,-.4),(1.,2.9,2.),.7),.5)); it.both('foam',(4,3,-7),(12,16,7),lambda g:box(g,(7.4,9.5,-.4),(1.3,4.1,3.1),1.1)); it.both('black',(5,9,-6),(14,20,6),lambda g:cap(g,curve([(10.2,12.5,-.4),(10.7,14.4,-.6),(10.1,16.6,-.9)],6),.32)); it.add('black',(3,0,0),(12,9,13),lambda g:np.minimum(cap(g,curve([(9.6,7.2,1.4),(8.6,4.2,5.6),(5.4,3.2,9.2),(2.6,3.4,11.2)]),.18),ell(g,(2.6,3.4,11.3),(.95,.6,.6)))); it.add('foam',(-11,9,-14),(11,18,12),lambda g:np.maximum(np.abs(g.D(1.8)-.7)-.4,np.abs(g.Y-15.4)-1.)); chin(it,'blackstrap'); return it
def heavy():
    """тяжёлый штурмовой шлем с опущенным забралом и смотровым стеклом"""
    it=Item(); c,r=(0,12.3,-.6),(10.4,12.4,12.2); rim=lambda g:(5.4+7.6*ss(1.,6.,g.Z))-g.Y; d=lambda g:dome_(g,2.6,rim,c,r); shellh(it,'paint',2.6,rim,1.1,c,r); F_=lambda g:smin(g.D(1.8)-3.0,ell(g,(0,9.6,1.),(10.6,13.,12.6)),2.)
    it.add('paint',(-15,-2,0),(15,22,17),lambda g:smax(smax(smax(F_(g),-(F_(g)+1.),.12),-(g.Z-2.6),.3),smax(np.abs(g.Y-8.4)-8.6,-((np.abs(g.X/6.4)**4+np.abs((g.Y-11.6)/1.9)**4)**.25-1)*1.9,.2),.25)); it.add('glass',(-9,8,4),(9,15,17),lambda g:np.maximum(np.abs(F_(g)+.38)-.2,(np.abs(g.X/6.6)**4+np.abs((g.Y-11.6)/2.1)**4)**.25*2-2)); it.add('steel',(-9,7,4),(9,16,17),lambda g:np.maximum(np.abs(F_(g))-.3,np.abs((np.abs(g.X/6.9)**4+np.abs((g.Y-11.6)/2.35)**4)**.25*2.3-2.3)-.32))
    it.both('steel',(8,9,-3),(16,18,6),lambda g:lat(g,(10.4,13.6,2.2),(1,0,0),[(0,1.6,1.9),(1.4,2.0,1.0)],.15)); it.add('dark',(-5,1,6),(5,7,17),lambda g:np.maximum(np.abs(F_(g)-.02)-.12,np.minimum.reduce([np.maximum(np.abs(g.X-x)-.32,np.abs(g.Y-4.)-1.3)*1. for x in (-3.2,-1.6,0,1.6,3.2)]))); it.add('foam',(-11,3,-14),(11,9,3),lambda g:np.maximum(np.abs(g.D(1.8)-1.1)-.7,np.abs(g.Y-6.0)-1.2)); it.add('leather',(-11,-3,-14),(11,7,5),lambda g:neckcut(g,np.maximum(np.abs(g.D(1.8)-.6)-.45,np.maximum(np.abs(g.Y-3.6)-3.8,g.Z-3)),9.4)); return it
# ---------------------------------------------------------------- встроенные (не снимаются)
def sphere():
    """шлем научного костюма: купол с панорамным стеклом, кольцо на вороте, фонари, шланги"""
    it=Item(); S=lambda g:ell(g,(0,10.6,.2),(12.4,14.2,13.2)); vis=lambda g:((np.abs(g.X)/9.2)**3+np.abs((g.Y-10.6)/6.6)**3)**(1/3)-1
    it.add('orange',(-15,-7,-16),(15,26.9,16),lambda g:smax(smax(S(g),-(S(g)+.7),.1),smax(-g.Y-3.4,np.where(g.Z>0,-vis(g)*5,-9),.2),.2)); it.add('glass',(-12,2,0),(12,19,17),lambda g:np.maximum(np.maximum(np.abs(S(g)+.35)-.22,vis(g)*6-.35),-g.Z)); it.add('black',(-13,1,0),(13,20,17),lambda g:np.maximum(np.maximum(np.abs(S(g)-.05)-.42,np.abs(vis(g)*6)-.55),-g.Z-.0))
    it.add('black',(-13,-8,-14),(13,4,14),lambda g:np.maximum(np.sqrt(g.X**2+(g.Z+.3)**2)-9.4+.25*np.sin(g.Y*3.5),np.abs(g.Y+2.)-4.2)); it.add('steel',(-15,-9,-16),(15,0,16),lambda g:np.maximum(np.abs(np.sqrt(g.X**2+(g.Z-.0)**2)-10.6)-1.0,np.abs(g.Y+4.0)-.95)); it.add('black',(-15,-9,-16),(15,0,16),lambda g:np.maximum(np.abs(np.sqrt(g.X**2+(g.Z-.0)**2)-10.9)-1.0,np.abs(g.Y+4.0)-.35)); it.both('black',(8,12,0),(16,22,14),lambda g:lat(g,(10.6,17.4,3.6),(.12,.05,1),[(0,3.6,1.5),(3.,3.9,1.75)],.2)); it.both('white',(8,12,0),(16,22,14),lambda g:cyl(g,(10.6+.12*3.8,17.6,7.4),(.12,.05,1),.25,1.35,.05)); it.add('black',(-6,-5,8),(6,3,17),lambda g:np.minimum(box(g,(0,-.6,12.4),(3.4,1.7,1.2),.4),lat(g,(0,-.6,13.),(0,0,1),[(0,1.0,1.1)],.1))); it.both('steel',(0,-5,8),(6,3,17),lambda g:cyl(g,(2.3,-.6,13.2),(0,0,1),.6,.75,.1)); return it
def seva():
    """капюшон-шлем с зеркальным стеклом и дыхательной коробкой"""
    it=Item(); H_=lambda g:smin(g.D(1.8)-1.5,ell(g,(0,11.2,-.3),(9.6,13.2,11.4)),2.5); vis=lambda g:((np.abs(g.X)/7.0)**3.2+np.abs((g.Y-11.)/(4.6))**3.2)**(1/3.2)-1
    it.add('rubber',(-14,-8,-17),(14,27,17),lambda g:smax(H_(g)+.06*np.sin(g.Y*.9+np.sin(g.X*.5)*2)*(g.Z<3),neckcut(g,-g.Y-5.5,9.),.4)); it.add('black',(-11,3,0),(11,18,17),lambda g:np.maximum(np.maximum(H_(g)-.75,vis(g)*5-.75),-g.Z+3)); it.add('glass',(-11,3,0),(11,18,17),lambda g:np.maximum(np.maximum(H_(g)-.98,vis(g)*5),-g.Z+3))
    it.add('black',(-6,-4,6),(6,7,17),lambda g:smin(box(g,(0,2.6,11.4),(3.3,2.5,2.2),.9),box(g,(0,2.6,13.3),(1.8,1.6,1.),.4),.4)); it.both('can',(1,-4,5),(12,8,17),lambda g:lat(g,(3.6,2.2,11.6),(.75,-.25,.6),[(0,2.6,2.3),(.5,.9,2.45),(1.7,2.1,2.45)],.18)); it.both('dark',(1,-4,5),(12,8,17),lambda g:cyl(g,np.array([3.6,2.2,11.6])+nrm((.75,-.25,.6))*2.6,(.75,-.25,.6),.08,1.7,.02)); it.add('strap',(-14,-3,-17),(14,2,17),lambda g:np.maximum(np.abs(neckcut(g,H_(g),9.)-.1)-.35,np.abs(g.Y+2.6)-.8)); return it
def exo():
    """закрытый шлем экзоскелета: стальной купол, два стекла, фильтры, шланги к ранцу"""
    it=Item(); H_=lambda g:smin(g.D(1.8)-2.2,ell(g,(0,11.6,-.4),(10.2,13.,12.0)),2.)
    it.add('paint',(-15,-4,-17),(15,27,17),lambda g:smax(smax(H_(g),smin(9-g.Y*0-99,99+g.X*0,1),.1),(7.4+6.2*ss(4,8,g.Z))-g.Y,.35)); it.add('paint',(-15,10,-16),(15,27,16),lambda g:np.maximum(np.maximum(H_(g)-.5,-H_(g)-.2),np.minimum(np.abs(g.X)-1.6,np.abs(g.Y-15.2+.05*g.Z)-.8)))
    it.add('black',(-13,-5,-16),(13,16,17),lambda g:smax(neckcut(g,H_(g)+.75,8.8),-g.Y-4.4,.4)); it.add('paint',(-12,-3,2),(12,14,18),lambda g:smax(smax(H_(g)-.15,smax(((np.abs(g.X)/7.4)**3+np.abs((g.Y-7.4)/6.6)**3)**(1/3)*6-6,-(g.Z-4),.3),.3),-np.minimum(((g.X-3.7)**2+(g.Y-11.2)**2)**.5,((g.X+3.7)**2+(g.Y-11.2)**2)**.5)+2.5,.2)); lens(it,3.7,11.2,12.0,(.22,0,1),2.1,'steel',.5,1.8)
    a=np.array([0,4.2,12.2]); d=nrm((0,-.18,1)); it.add('black',(-4,0,9),(4,9,18),lambda g:lat(g,a,d,[(-1,1.6,2.4),(1.2,1.9,1.9)],.2)); it.add('dark',(-4,0,9),(4,9,18),lambda g:cyl(g,a+d*1.88,d,.1,1.4,.03)); it.both('can',(3,-2,3),(14,9,16),lambda g:lat(g,(5.4,4.2,9.6),(.86,-.1,.42),[(0,3.2,2.5),(.5,1.0,2.7),(2.2,2.7,2.7)],.2)); it.both('black',(3,-9,-17),(14,7,12),lambda g:(lambda p:cap(g,p,1.0)+.12*np.sin((g.Z+g.Y)*3.2))(curve([(8.2,3.6,8.4),(9.8,.6,5.),(9.6,-2.6,-2.),(7.4,-4.6,-9.),(6.4,-5.4,-13.)],16))); it.both('steel',(7,7,-4),(16,17,6),lambda g:lat(g,(9.9,12.2,1.),(1,0,0),[(0,1.7,1.9),(1.3,1.9,1.1)],.15)); return it
