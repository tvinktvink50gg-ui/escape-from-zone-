"""Идейная броня: Украина 1990–2010 и Зона. Формы головных вещей (сантиметры, как items.py) и рисунки краской от руки.
Маска сварщика, шахтёрская каска, танковый шлемофон, мотошлем, ушанка, платок-вышиванка."""
from items import *; from PIL import Image,ImageDraw,ImageFont,ImageFilter
FT='/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'
MT.update(shield=('#33363a',.35,.45,('#8d8f90',.95),.45), plastor=('#c4622a',.18,.45,('#e0a070',.35),.5), tankleath=('#26241f',.35,.35,('#5c5142',.45),.3), fur=('#6d665c',1.1,.0,('#9b9184',.3),.3), feltg=('#4c4e46',.35,.0,('#6a6a5c',.2),.35), hust=('#d8d0bf',.15,.0,('#e8e2d2',.1),.35), lampg=('#d9d2b4',.1,1.,('#fff',.1),.1), shell2=('#d6d3c8',.12,.8,('#8a8880',.35),.35), dglass=('#0b120f',.05,1.,('#000',0),.1))
# ------------------------------------------------------------------ формы
def weld():
    """щиток сварщика: гнутый лист, рамка с тёмным стеклом, ручки оголовья, клёпки, сварной шов на трещине"""
    it=Item(); R=lambda g:((np.abs(g.X)/10.9)**3.4+(np.maximum(g.Z+3.+.0075*(g.Y-10)**2+.10*np.maximum(3-g.Y,0),0)/17.0)**3.4)**(1/3.4)*11-11
    out=lambda g:np.maximum(np.maximum(g.Y-20.2+.006*g.X**2,-5.2-g.Y+.030*g.X**2),-(g.Z+1.2-.42*np.abs(g.Y-11)*.6))
    win=lambda g,a,b,r=.8:(lambda u,v:np.sqrt(np.maximum(u,0)**2+np.maximum(v,0)**2)+np.minimum(np.maximum(u,v),0)-r)(np.abs(g.X)-a+r,np.abs(g.Y-11.6)-b+r)
    lo,hi=(-13,-7,-6),(13,22,17)
    it.add('shield',lo,hi,lambda g:smax(smax(np.abs(R(g)+.05*np.sin(g.X*.7+g.Y*.5)*0)-.32,out(g),.25),-win(g,5.6,2.7),.1))
    it.add('shield',lo,hi,lambda g:np.maximum(np.abs(R(g)-.05)-.5,np.abs(out(g)+.45)-.42))                                             # отогнутый край
    it.add('steel',lo,hi,lambda g:np.maximum(np.maximum(np.abs(R(g)-.55)-.85,win(g,6.9,3.9,1.)),-win(g,5.5,2.55,.5))); it.add('dglass',lo,hi,lambda g:np.maximum(np.abs(R(g)-.28)-.22,win(g,5.8,2.9)))
    for x in (-1,1):
        it.add('steel',(x*7-2.5,8,4),(x*7+2.5,15,17),lambda g,x=x:np.maximum(np.maximum(np.abs(R(g)-1.2)-.55,np.abs(g.X-x*6.4)-.55),np.abs(g.Y-11.6)-1.6))   # прижимы стекла
    pts=[(s*x,y) for s in (-1,1) for x,y in ((8.6,17.6),(9.6,5.4),(8.2,.6))]+[(0,18.7),(0,-3.6)]
    for x,y in pts: it.add('steel',(x-1.6,y-1.6,-6),(x+1.6,y+1.6,17),lambda g,x=x,y=y:np.maximum(np.abs(R(g)-.35)-.42,np.sqrt((g.X-x)**2+(g.Y-y)**2+0*g.Z)-.62+.25*np.clip(R(g),0,1)))
    crack=curve([(6.0,3.0,0),(7.2,1.4,0),(6.8,-.2,0),(7.9,-1.6,0)],16)                                                                # трещина, заваренная валиком
    it.add('bright' if 'bright' in MT else 'steel',(4,-4,3),(11,5,17),lambda g:np.maximum(np.minimum.reduce([np.sqrt((g.X-a)**2+(g.Y-b)**2)-.36 for a,b,_ in crack])+np.abs(R(g)-.42)*.5-.12,-R(g)-.2))
    strapband(it,'blackstrap',15.4,1.9,1.6,.5,.45,.2,4.); topstrap(it,'blackstrap',0,2.0,1.6,.5,.45,y=15,zf=5.)
    it.both('black',(8,9,-4),(15,19,5),lambda g:lat(g,(8.7,14.4,.4),(1,0,0),[(0,2.6,1.5),(2.2,3.5,2.05),(3.4,3.9,1.2)],.15)); it.both('steel',(8,9,-4),(16,19,5),lambda g:lat(g,(12.4,14.4,.4),(1,0,0),[(0,.45,.6)],.08)); return it
def miner():
    """шахтёрская каска: рёбра, козырёк, фонарь на скобе, провод к поясу"""
    it=Item(); c,r=(0,12.7,-.6),(10.2,12.9,12.6); rim=lambda g:(14.1-1.2*np.clip(-g.Z/11,0,1))-g.Y; d=lambda g:dome_(g,2.2,rim,c,r); rib=lambda g:.42*np.exp(-(g.X/1.5)**2)+.34*np.exp(-((np.abs(g.X)-4.6)/.8)**2)
    it.add('plastor',(-15,3,-18),(15,27,17),lambda g:smax(smax(d(g)-rib(g)*ss(14.5,17,g.Y),-(d(g)+.9),.12),rim(g),.25))
    it.add('plastor',(-15,8,-18),(15,18,19),lambda g:np.maximum(np.abs(g.Y-14.0+1.2*np.clip(-g.Z/11,0,1)+.055*np.maximum(d(g),0)**2)-.32,np.maximum(np.abs(d(g)-.8*0)-1.1-1.9*ss(5.,11.,g.Z),-d(g)-.8)))
    it.add('leather',(-11,10,-14),(11,15,12),lambda g:np.maximum(np.abs(g.D(1.8)-.7)-.35,np.abs(g.Y-12.9)-1.2))
    z0=12.2; it.add('black',(-4,15,8),(4,22,18),lambda g:np.maximum(np.maximum(d(g)-1.1,-d(g)-.3),box(g,(0,17.9,12),(1.7,2.0,5),.4)))
    a=np.array([0,18.3,z0]); f=nrm((0,.05,1)); it.add('black',(-5,13,9),(5,24,20),lambda g:lat(g,a,f,[(0,2.6,2.5),(2.2,4.0,3.05)],.3)); it.add('steel',(-5,13,9),(5,24,20),lambda g:np.maximum(lat(g,a,f,[(3.7,4.35,3.2)],.15),-cyl(g,a+f*3.9,f,3,2.6,.05))); it.add('lampg',(-5,13,9),(5,24,20),lambda g:cyl(g,a+f*3.2,f,.85,2.68,.25)); it.add('steel',(-5,13,9),(5,24,20),lambda g:np.minimum(box(g,a+f*4.3,(2.7,.16,.16),.05),box(g,a+f*4.3,(.16,2.7,.16),.05)))
    it.add('black',(0,8,-18),(6,28,15),lambda g:np.maximum(np.sqrt((g.X-2.3-.25*np.sin(g.Z*.7))**2+(d(g)-.45)**2)-.42,np.maximum(16.2-g.Y-9*(g.Z<0),9.5-g.Y))); chin(it,'blackstrap'); return it
def tanker():
    """танковый шлемофон: валики вдоль головы, большие наушники, ремень, ларингофоны"""
    it=Item(); c,r=(0,12.4,-.6),(9.7,12.0,12.0); rim=lambda g:np.where(g.Z>3.6,14.6,14.6-11.0*ss(4.2,1.2,g.Z)+1.8*ss(-4,-10,g.Z))-g.Y; d=lambda g:dome_(g,1.5,rim,c,r)
    it.add('tankleath',(-15,0,-18),(15,27,17),lambda g:smax(smax(d(g)+.04*np.sin(g.Z*1.6),-(d(g)+1.0),.12),rim(g),.3))
    for x in (0.,3.6,7.0): f=lambda g,x=x:np.maximum(smax(np.sqrt((np.abs(np.abs(g.X)-x)*1.0)**2+(np.maximum(d(g),-.4)*1.05)**2)-1.45+.10*np.cos(g.Z*1.5),(16.0 if x<5 else 15.4)-g.Y,.6),-g.Z-10.4); it.add('tankleath',(-11,13,-13),(11,28,14),f)
    it.add('tankleath',(-12,12,2),(12,19,16),lambda g:np.maximum(np.sqrt((g.Y-15.6)**2+(np.maximum(d(g),-.4))**2)-1.35+.09*np.cos(g.X*1.7),-(g.Z-3.4)))                                    # налобный валик
    it.both('tankleath',(5,2,-7),(15,16,7),lambda g:smin(lat(g,(7.4,8.6,-.6),(1,.02,0),[(0,3.2,4.3)],1.1),cap(g,[(9.2,12.6,-.6),(9.4,4.4,-.6)],1.6),1.)); it.both('black',(8,3,-6),(15,15,6),lambda g:lat(g,(10.2,8.6,-.6),(1,.02,0),[(0,1.1,2.6)],.3)); it.both('steel',(10,6,-3),(15,11,2),lambda g:lat(g,(11.2,8.6,-.6),(1,.02,0),[(0,.35,.9)],.1))
    it.add('strap',(-10,-3,-3),(10,8,11),lambda g:np.maximum(np.maximum(np.abs(g.D(.8)-.35)-.2,np.abs(g.Z-1.2-.42*np.clip(5-g.Y,0,8))-.85),np.maximum(g.Y-6.5,-.6-g.Y))); it.add('steel',(-10,-1,1),(-4,6,9),lambda g:np.maximum(np.maximum(np.abs(g.D(.8)-.6)-.25,np.abs(np.maximum(np.abs(g.Z-3.6)-1.1,np.abs(g.Y-2.8)-1.0))-.25),g.X+3))
    it.both('black',(0,-6,2),(6,2,10),lambda g:lat(g,(2.0,-2.6,6.4),(.25,-.05,1),[(0,1.5,1.25)],.25)); it.add('black',(-13,-6,-9),(-2,9,10),lambda g:cap(g,curve([(-11.2,6.0,-1.),(-10.2,1.6,-2.),(-8.0,-2.6,1.6),(-3.0,-3.0,6.6)],16),.3)); return it
def moto():
    """мотошлем 90-х: круглая скорлупа с кантом, тонированный щиток на кнопках"""
    it=Item(); c,r=(0,11.4,-.8),(11.4,13.8,13.6); S=lambda g:ell(g,c,r); face=lambda g:np.maximum(((np.abs(g.X)/8.6)**4+np.abs((g.Y-7.6)/6.6)**4)**.25*6-6,-(g.Z-2.)); low=lambda g:(1.4-2.4*ss(2,-6,g.Z)*0-.10*g.Z*0)-g.Y
    it.add('shell2',(-16,-3,-18),(16,27,17),lambda g:smax(smax(smax(S(g),-(S(g)+1.3),.15),low(g),.4),-face(g),.3)); it.add('black',(-16,-3,-18),(16,27,17),lambda g:np.maximum(np.maximum(np.abs(S(g)+.45)-.75,np.abs(smax(low(g),-face(g),.1)+.1)-.45),-9)); it.add('foam',(-13,-1,-14),(13,18,8),lambda g:np.maximum(np.maximum(S(g)+1.1,-(g.D(1.8)-.6)),np.maximum(np.maximum(low(g)-.3,g.Z-.5),-face(g)+.2)))
    vz=lambda g:np.maximum(((np.abs(g.X)/11.4)**4+np.abs((g.Y-9.4)/6.6)**4)**.25*6-6,-(g.Z-0.)); it.add('glass',(-15,0,-1),(15,18,19),lambda g:np.maximum(np.abs(ell(g,(0,10.4,-.4),(12.3,14.6,15.0)))-.2,vz(g))); it.add('black',(-15,0,-1),(15,18,19),lambda g:np.maximum(np.abs(ell(g,(0,10.4,-.4),(12.3,14.6,15.0)))-.36,np.abs(vz(g)+.2)-.3))
    it.both('steel',(9,11,-3),(15,18,6),lambda g:lat(g,(10.6,14.4,1.4),(1,.05,.1),[(0,2.0,1.5),(1.9,2.3,.9)],.15)); chin(it,'blackstrap'); return it
def ushanka():
    """ушанка: суконный верх, отвороты из меха, тесёмки узлом на макушке"""
    it=Item(); fz=lambda g:.34*np.sin(g.X*2.9+1.7*np.sin(g.Y*1.9+g.Z))*np.sin(g.Y*3.1+1.3*np.sin(g.Z*2.3))*np.sin(g.Z*2.7+g.X*.8); c,r=(0,13.6,-.6),(9.9,11.4,11.8); d=lambda g:smin(g.D(1.8)-1.6,ell(g,c,r),1.5)
    it.add('feltg',(-15,8,-18),(15,28,17),lambda g:smax(smax(d(g)-.18*np.exp(-(g.X/.35)**2),-(d(g)+1.),.12),13.6-g.Y,.3)); top=lambda g:19.4+1.3*ss(2,9,g.Z)-1.6*np.exp(-(g.X/2.)**2)*0
    it.add('fur',(-17,8,-20),(17,25,19),lambda g:smax(smax(d(g)-2.3+fz(g),-d(g)-.6,.3),np.maximum(12.6-.9*ss(3,-6,g.Z)-g.Y,g.Y-top(g))+fz(g)*.5,1.2)+0*g.X)
    it.add('blackstrap',(-7,22,-4),(7,29,4),lambda g:np.minimum(cap(g,curve([(-5.2,24.0,-.4),(-2.2,26.2,-.4),(0,25.5,-.3),(2.3,26.2,-.6),(5.2,24.,-.4)],16),.28),np.minimum(cap(g,curve([(0,25.6,-.3),(1.6,26.9,1.2),(2.6,25.8,2.2)],8),.24),cap(g,curve([(0,25.6,-.3),(-1.5,26.9,1.),(-2.8,25.7,2.)],8),.24)))); it.add('blackstrap',(-2,24,-2),(2,28,2),lambda g:ell(g,(0,25.7,-.3),(.8,.6,.7))); return it
def hustka():
    """платок на пол-лица: складки, угол на груди, узел на затылке"""
    it=Item(); fo=lambda g:.20*np.sin(g.X*.9+g.Y*1.5)*ss(0,6,g.Z)+.16*np.sin(np.abs(g.X)*1.4-g.Y*.8+1); top=lambda g:7.6-2.2*ss(3,-8,g.Z)*0+.9*np.exp(-(g.X/2.4)**2)*(g.Z>4); bot=lambda g:np.where(g.Z>-1,-3.6-3.4*np.clip(1-np.abs(g.X)/6.,0,1),-3.6+7.4*ss(-1,-7,g.Z))
    it.add('hust',(-13,-9,-17),(13,11,17),lambda g:smax(smax(np.abs(g.D(1.4)-.62+fo(g))-.30,np.maximum(g.Y-top(g),bot(g)-g.Y),.3),np.maximum(np.abs(g.X)-9.6+.25*np.maximum(4-g.Y,0),g.D(1.4)-3),.3))
    it.add('hust',(-5,0,-18),(5,9,-8),lambda g:smin(ell(g,(0,5.6,-8.3),(1.9,1.4,1.3)),np.minimum(cap(g,curve([(.4,5.4,-8.7),(1.8,3.4,-9.4),(2.6,.9,-9.0)],8),.62),cap(g,curve([(-.4,5.4,-8.7),(-1.6,3.0,-9.4),(-1.8,.4,-8.8)],8),.62)),.4)); return it
# ------------------------------------------------------------------ рисунки (PIL, BGR на выходе): белая краска с подтёками, трафарет, петриковка
S_=1024
def canvas(): return Image.new('RGBA',(S_,S_),(0,0,0,0))
def brushy(im,seed=1,drip=True,wear=.5):
    """краска кистью: неровный край, проплешины, подтёки"""
    a=np.array(im).astype(np.float32); al=a[...,3]/255; r=np.random.RandomState(seed); n=lambda s:(lambda q:(q-q.min())/(q.max()-q.min()))(cv2.GaussianBlur(r.rand(S_,S_).astype(np.float32),(0,0),s))
    if drip:
        d=al.copy()
        for x in r.randint(80,S_-80,26):
            c=np.where(al[:,x]>.6)[0]
            if len(c): y=c.max(); L=r.randint(20,110); w=r.randint(3,6); col=a[max(0,y-4),x,:3].copy(); cv2.line(a,(int(x),int(y)-4),(int(x),int(min(S_-1,y+L))),[float(v) for v in col]+[255.],w,cv2.LINE_AA)
        al=a[...,3]/255
    dx,dy=(n(7)-.5)*14,(n(7)-.5)*14; Y,X=np.mgrid[0:S_,0:S_].astype(np.float32); a=cv2.remap(a,X+dx,Y+dy,cv2.INTER_LINEAR); al=a[...,3]/255; al=al*(1-wear*ss(.56,.70,n(2.2)*.5+n(16)*.5)); al*=.93+.07*np.sin(Y*.55+6*n(30)); return np.dstack([a[...,2::-1],al])
def trefoil(d,cx,cy,R,c):
    for k in range(3): d.pieslice((cx-R,cy-R,cx+R,cy+R),k*120-120,k*120-60,fill=c)
    d.ellipse((cx-R*.30,cy-R*.30,cx+R*.30,cy+R*.30),fill=(0,0,0,0)); d.ellipse((cx-R*.2,cy-R*.2,cx+R*.2,cy+R*.2),fill=c)
def text(d,s,cx,cy,size,c,w=None):
    f=ImageFont.truetype(FT,size)
    while w and d.textlength(s,font=f)>w: size-=4; f=ImageFont.truetype(FT,size)
    d.text((cx,cy),s,font=f,fill=c,anchor='mm')
# у щитка рамка окна закрывает на листе x 250…774, y 198…500; лист 27 × 26,4 см
def skull():
    im=canvas(); d=ImageDraw.Draw(im); W=(226,224,214,255); O=(0,0,0,0); d.ellipse((150,40,874,700),fill=W); d.rounded_rectangle((270,560,754,820),90,fill=W); d.polygon([(200,560),(310,760),(330,560)],fill=W); d.polygon([(824,560),(714,760),(694,560)],fill=W)
    d.rounded_rectangle((196,250,828,540),80,fill=O); d.polygon([(512,560),(462,650),(498,664),(512,636),(526,664),(562,650)],fill=O)
    for k in range(8): x=300+k*53; d.rounded_rectangle((x,735,x+44,800),12,fill=O,outline=None); d.rounded_rectangle((x+4,738,x+40,796),12,fill=W)
    d.line((290,768,734,768),fill=O,width=9); trefoil(d,512,112,74,(28,28,30,255)); d.line([(660,70),(688,120),(664,150),(690,196)],fill=(28,28,30,255),width=8); d.line([(688,120),(730,136)],fill=(28,28,30,255),width=6); return brushy(im,3)
def flower(d,x,y,R,cols,n=9,rot=0):
    """петриковский цветок: лепестки мазком — от тёмного к светлому"""
    for ring,(k,c) in enumerate(cols):
        for i in range(n):
            a=2*np.pi*(i+.5*ring)/n+rot; q=R*k
            for t in np.linspace(.28,1,18): w=q*.21*np.sin(np.pi*min(1,t*.86+.10))**.7; px,py=x+np.cos(a)*q*t,y+np.sin(a)*q*t; m=t**1.6; cc=tuple(int(c[0][j]*(1-m)+c[1][j]*m) for j in range(3))+(255,); d.ellipse((px-w,py-w,px+w,py+w),fill=cc)
    d.ellipse((x-R*.24,y-R*.24,x+R*.24,y+R*.24),fill=(236,186,40,255))
    for i in range(10): a=2*np.pi*i/10; d.ellipse((x+np.cos(a)*R*.17-3,y+np.sin(a)*R*.17-3,x+np.cos(a)*R*.17+3,y+np.sin(a)*R*.17+3),fill=(120,50,20,255))
def leaf(d,x,y,a,L,c0=(24,96,52),c1=(150,190,70)):
    for t in np.linspace(0,1,26): w=L*.17*np.sin(np.pi*t)**.8+1; b=a+.7*(t-.5); px,py=x+np.cos(b)*L*t,y+np.sin(b)*L*t; d.ellipse((px-w,py-w,px+w,py+w),fill=tuple(int(c0[j]*(1-t)+c1[j]*t) for j in range(3))+(255,))
def petryk():
    im=canvas(); d=ImageDraw.Draw(im); R1=((150,14,22),(238,92,60)); Y1=((214,120,20),(255,222,90)); B1=((20,60,150),(120,180,240))
    for x,y,a,L in ((512,250,-2.9,300),(512,250,-.24,300),(420,180,-2.4,190),(604,180,-.75,190),(300,720,2.5,170),(724,720,.6,170),(512,900,2.8,230),(512,900,.35,230),(430,740,3.4,150),(594,740,-.25,150),(150,600,1.9,170),(874,600,1.2,170),(150,420,-1.9,150),(874,420,-1.25,150)): leaf(d,x,y,a,L)
    flower(d,512,215,150,((1.,R1),(.62,Y1)),11); flower(d,245,235,92,((1.,B1),(.6,Y1)),8,.3); flower(d,779,235,92,((1.,B1),(.6,Y1)),8,.1); flower(d,330,780,128,((1.,Y1),(.6,R1)),10); flower(d,694,780,128,((1.,Y1),(.6,R1)),10,.2); flower(d,512,690,66,((1.,B1),),8)
    r=np.random.RandomState(4)
    for x,y in ((180,340),(844,340),(512,60),(400,80),(624,80),(512,820),(480,860),(544,860),(140,760),(884,760)): 
        for k in range(5): a=-1.2+k*.6; d.line((x,y,x+30*np.cos(a),y-34*abs(np.sin(a+1.2))),fill=(120,170,70,255),width=4); d.ellipse((x+30*np.cos(a)-8,y-34*abs(np.sin(a+1.2))-8,x+30*np.cos(a)+8,y-34*abs(np.sin(a+1.2))+8),fill=(206,40,40,255))
    return brushy(im,5,False,.35)
def jaws():
    im=canvas(); d=ImageDraw.Draw(im); K=(24,22,24,255); W=(232,230,220,255); R=(158,28,26,255); mouth=[(70,690),(180,640),(340,622),(512,616),(684,622),(844,640),(954,690),(860,830),(700,930),(512,962),(324,930),(164,830)]; d.polygon(mouth,fill=K); 
    m2=[(512+(x-512)*.94,790+(y-790)*.90) for x,y in mouth]; d.polygon(m2,fill=R); d.ellipse((380,770,644,950),fill=(196,74,70,255)); d.line((512,790,512,930),fill=(140,36,34,255),width=10)
    up=lambda x:620+((x-512)/440)**2*62; dn=lambda x:950-((x-512)/440)**2*150
    for k in range(-5,6): x=512+k*76; w=40; h=86-abs(k)*5; d.polygon([(x-w,up(x-w)+4),(x+w,up(x+w)+4),(x+4,up(x)+h)],fill=W,outline=K); 
    for k in range(-4,4): x=550+k*76; w=36; h=70-abs(k)*5; d.polygon([(x-w,dn(x-w)-6),(x+w,dn(x+w)-6),(x-3,dn(x)-h)],fill=W,outline=K)
    for s in (-1,1): c=512+s*300; d.polygon([(c-s*150,300),(c+s*120,175),(c+s*130,300),(c+s*20,352),(c-s*110,348)],fill=W,outline=K); d.ellipse((c-s*10-46,228,c-s*10+46,320),fill=R); d.ellipse((c-s*10-20,254,c-s*10+20,294),fill=K); d.line((c-s*160,286,c+s*130,150),fill=K,width=20)
    return brushy(im,7,False,.4)
def danger():
    im=canvas(); d=ImageDraw.Draw(im); Y=(222,176,36,255); K=(26,25,24,255); d.rectangle((40,14,984,300),fill=Y); d.rectangle((40,560,984,1000),fill=Y)
    for k in range(-3,16): d.polygon([(k*90,1000),(k*90+45,1000),(k*90+135,905),(k*90+90,905)],fill=K); (d.polygon([(k*90,196),(k*90+45,196),(k*90+135,14),(k*90+90,14)],fill=K) if not 3<k<7 and not 4<k<6 else 0)
    text(d,"НЕ ЛІЗЬ —",470,640,120,K,720); text(d,"УБ'Є!",450,780,180,K,600); trefoil(d,512,106,80,K); d.polygon([(886,330),(822,440),(870,436),(832,540),(938,404),(886,408),(926,330)],fill=(170,26,22,255)); d.polygon([(136,330),(72,440),(120,436),(82,540),(188,404),(136,408),(176,330)],fill=(170,26,22,255)); return brushy(im,9,False,.55)
def num(s,c,sub=''):
    def f():
        im=canvas(); d=ImageDraw.Draw(im); text(d,s,512,512,520,c); 
        if sub: text(d,sub,512,860,150,c,900)
        return brushy(im,2,False,.6)
    return f
def stitch(col=((158,24,30),(30,28,32)),bg=None):
    """вышивка крестиком: ромбы и восьмиконечные звёзды полосами"""
    n=128; A=np.zeros((n,n),int)
    for y in range(n):
        for x in range(n):
            u,v=x%32-16,y%64
            if v<34: q=v-17; m=abs(u)+abs(q); A[y,x]=1 if m in(14,15,10,6,5) or (m<3) else 2 if m in(12,8) or (abs(u)==abs(q) and m<9) else 0
            elif v in(36,37,61,62): A[y,x]=1
            elif v in(39,59): A[y,x]=2 if x%2 else 0
            else: q=v-49; w=(x%16)-8; A[y,x]=2 if abs(w)==abs(q) and abs(w)<8 else 1 if (abs(w)+abs(q)) in(3,4) else 0
    k=S_//n; im=np.zeros((S_,S_,4),np.float32); yy,xx=np.mgrid[0:k,0:k]; cross=.62+.38*np.maximum(np.exp(-((xx-yy)/1.7)**2),np.exp(-((xx+yy-k+1)/1.7)**2))
    for c in (1,2): m=np.kron(A==c,np.ones((k,k)))*np.tile(cross,(n,n)); im[...,:3]=np.where(m[...,None]>im[...,3:],np.array(col[c-1][::-1],np.float32),im[...,:3]); im[...,3]=np.maximum(im[...,3],m)
    return im
def lay(C,al,rgb,k=1.): al=(al*k)[:,None]; g=C.mean(1,keepdims=True); return C*(1-al)+rgb*al*(.80+.30*np.clip(g/70,.3,1.3))
def samp(im,u,v,wrap=False):
    x,y=u*S_,v*S_; ok=(x>=0)&(x<S_-1)&(y>=0)&(y<S_-1); 
    if wrap: x,y=x%S_,y%S_; ok=np.ones(len(x),bool)
    q=cv2.remap(im.astype(np.float32),x.astype(np.float32).reshape(-1,1),y.astype(np.float32).reshape(-1,1),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)[:,0] if len(x)<32000 else np.vstack([cv2.remap(im.astype(np.float32),a.astype(np.float32).reshape(-1,1),b.astype(np.float32).reshape(-1,1),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)[:,0] for a,b in zip(np.array_split(x,len(x)//30000+1),np.array_split(y,len(y)//30000+1))]); return q[:,:3],q[:,3]*ok
def on_weld(pic):
    im=pic()
    def f(C,P,N,mt): s=np.sign(P[:,0]); X=P[:,0]+s*np.maximum(0,8.5-P[:,2])*.55*(np.abs(P[:,0])>7); c,a=samp(im,X/27+.5,(20.6-P[:,1])/26.4); k=np.isin(mt,['shield'])&(P[:,2]>0)&((N*[1,0,1]*np.stack([P[:,0]/11,P[:,0]*0,P[:,2]/14],1)).sum(1)>0); return lay(C,a*k,c,.94)
    return f
def on_front(pic,mat,cx,cy,w,both=False,back=False):
    im=pic()
    def f(C,P,N,mt):
        x=P[:,0] if not both else P[:,2]*np.sign(P[:,0])*-1; c,a=samp(im,(x-cx)/w+.5 if not back else (-x-cx)/w+.5,(cy-P[:,1])/w+.5); k=(mt==mat)&((N[:,2]>.15) if not (both or back) else (N[:,2]<-.15) if back else (np.abs(N[:,0])>.3)); return lay(C,a*k,c,.92)
    return f
def on_cloth(im,mat="hust",s=25.):
    def f(C,P,N,mt): th=np.arctan2(P[:,0],P[:,2]+1)*10.5; c,a=samp(im,th/s,P[:,1]/s+.17,True); k=(mt==mat)&(P[:,1]>-3.4); C=lay(C,a*k,c,.95); return C
    return f
def stripes(cols,mat='shell2'):
    """полосы вдоль шлема"""
    def f(C,P,N,mt):
        x=np.abs(P[:,0]); k=mt==mat; o=C.copy()
        for a,b,c in cols: j=k&(x>a)&(x<b); o=lay(o,j.astype(np.float32)*(.9+.1*vn(P,2.,3,2)),hx(c)[None,:]*np.ones((len(P),1)),.93)
        return o
    return f
def chain_(*fs):
    def f(C,P,N,mt):
        for q in fs: C=q(C,P,N,mt)
        return C
    return f
HEADS=[
 ('weld_skull','weld','helmet','Маска сварщика «Череп»',3,1.6,140,{},None),
 ('weld_petryk','weld','helmet','Маска сварщика «Петриковка»',3,1.6,140,dict(shield='#1d2a45'),None),
 ('weld_jaws','weld','helmet','Маска сварщика «Пасть»',3,1.6,140,dict(shield='#4a5236'),None),
 ('weld_danger','weld','helmet','Маска сварщика «Не лезь»',3,1.6,140,dict(shield='#3b3a38'),None),
 ('miner_orange','miner','helmet','Шахтёрская каска с фонарём',2,.8,80,{},None),
 ('miner_white','miner','helmet','Шахтёрская каска белая',2,.8,80,dict(plastor='#c9c5b6'),None),
 ('tanker','tanker','helmet','Танковый шлемофон',2,.9,90,{},None),
 ('tanker_brown','tanker','helmet','Танковый шлемофон рыжий',2,.9,90,dict(tankleath='#5a3c25'),None),
 ('moto_blue','moto','helmet','Мотошлем «Днепр»',2,1.4,100,{},None),
 ('moto_red','moto','helmet','Мотошлем «Чезет»',2,1.4,100,dict(shell2='#7d1f1b'),None),
 ('ushanka','ushanka','helmet','Ушанка',1,.3,30,{},None),
 ('ushanka_black','ushanka','helmet','Ушанка чёрная',1,.3,30,dict(fur='#2f2c2a',feltg='#25272b'),None),
 ('hustka_red','hustka','mask','Платок-вышиванка',5,.1,0,{},None),
 ('hustka_black','hustka','mask','Платок-вышиванка чёрный',5,.1,0,dict(hust='#2a2829'),None)]
PAINT={'weld_skull':lambda:on_weld(skull),'weld_petryk':lambda:on_weld(petryk),'weld_jaws':lambda:on_weld(jaws),'weld_danger':lambda:on_weld(danger),
 'miner_orange':lambda:chain_(on_front(num('17',(236,232,220,255),'ШАХТА'),'plastor',0.,17.5,7.5,both=True)),'miner_white':lambda:chain_(on_front(num('8',(160,30,26,255),'ДІЛЬНИЦЯ'),'plastor',0.,17.5,7.5,both=True)),
 'moto_blue':lambda:stripes(((0,1.5,'#23508f'),(2.0,3.4,'#dcae2c'),(3.9,4.4,'#23508f'))),'moto_red':lambda:stripes(((0,2.0,'#d8d4c8'),(2.6,3.2,'#d8d4c8'))),
 'hustka_red':lambda:on_cloth(stitch()),'hustka_black':lambda:on_cloth(stitch(((186,34,36),(214,206,190))))}
if __name__=='__main__':
    q=[np.where(p()[...,3:]>.0,p()[...,:3]*p()[...,3:]+45*(1-p()[...,3:]),45) for p in (skull,petryk,jaws,danger)]; cv2.imwrite('/tmp/decals.jpg',np.hstack([cv2.resize(x.astype(np.float32),(480,480)) for x in q]))
