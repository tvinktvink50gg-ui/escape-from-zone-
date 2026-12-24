import sys,os; sys.path.insert(0,os.path.dirname(__file__))
from lib import *; import spans as S, cairocffi as cairo, math, json
peel=S.peel
A=os.path.dirname(os.path.abspath(__file__))+'/../res/stylepack/assets/'; MC=A+'minecraft/textures/block/'; FL=A+'stalflora/textures/block/'
def out(p,c,a=None,size=128,k=.80,thr=None):
    """c,a — квадрат/прямоугольник float; ужать до size по ширине"""
    h,w=c.shape[:2]; H=int(h*size/w)
    if a is not None:
        P=cv2.resize(c*a[...,None],(size,H),interpolation=cv2.INTER_AREA); q=cv2.resize(a.astype(np.float32),(size,H),interpolation=cv2.INTER_AREA)
        mean=(c*a[...,None]).sum((0,1))/max(a.sum(),1e-6); c=np.where(q[...,None]>.02,P/np.maximum(q[...,None],1e-3),mean)
        if thr: q=np.clip((q-thr)*6+.5,0,1)
        save(np.clip(c,0,1),p,q,k)
    else: save(np.clip(cv2.resize(c.astype(np.float32),(size,H),interpolation=cv2.INTER_AREA),0,1),p,None,k)
def rect(m,x0,y0,x1,y1,v): m[int(y0):int(y1),int(x0):int(x1)]=v
def relief(c,H,k=.4): return c*shade(H,k)[...,None]
# ---------- двери (512×1024 рисуем как две половины)
def door(name,wood,kind,s,color=None):
    a=S.planks(s,wood,grey=.35,under='raw'); b=S.planks(s+7,wood,grey=.35,under='raw'); W=np.concatenate([np.transpose(a,(1,0,2)),np.transpose(b,(1,0,2))]); 
    if kind=='steel': 
        t=S.tin(s,wood,.22,True,1); t2=S.tin(s+3,wood,.30,True,1); W=np.concatenate([t,t2])
    H=np.zeros((1024,512),np.float32); al=np.ones((1024,512),np.float32)
    if color is not None:
        p=fill(col(*color))*(1+.05*fft(s+50,2,1,60)+.03*fft(s+51,1,10,200,ax=1,ay=8))[...,None]; p2=p[::-1]
        W=np.concatenate([peel(s+2,p,W[:512],.10,2.7,1.4)[0],peel(s+3,p2,W[512:],.24,2.7,1.4)[0]])
    def panel(x0,y0,x1,y1,d=18):
        m=np.zeros_like(H); rect(m,x0,y0,x1,y1,1); m=blur(m,5); H[:]-=m*d
    if kind=='boards':
        for y in(130,820): rect(H,14,y,498,y+78,0); m=np.zeros_like(H); rect(m,14,y,498,y+78,1); H+=blur(m,1.5)*7; W[y:y+78,14:498]=np.roll(S.planks(s+9,wood,grey=.4,under='raw'),37,0)[60:138,14:498]*.92
    if kind=='panel':
        for r in((70,70,235,400),(277,70,442,400),(70,560,235,930),(277,560,442,930)): panel(*r); panel(r[0]+26,r[1]+26,r[2]-26,r[3]-26,-14)
    if kind=='glass':
        for r in((70,70,235,250),(277,70,442,250),(70,290,235,470),(277,290,442,470)): 
            panel(r[0]-10,r[1]-10,r[2]+10,r[3]+10,14); g,ga=shards(s+r[0]+r[1],r[2]-r[0],r[3]-r[1],.35); W[r[1]:r[3],r[0]:r[2]]=g; al[r[1]:r[3],r[0]:r[2]]=ga
        for r in((70,560,442,930),): panel(*r); panel(r[0]+30,r[1]+30,r[2]-30,r[3]-30,-14)
    if kind=='steel':
        for r in((46,60,466,470),(46,540,466,960)): panel(*r,d=10)
        for y in range(60,1000,94):
            for x in(22,490): q=np.hypot(*(np.mgrid[0:1024,0:512]-np.array([y,x])[:,None,None])); H+=5*np.exp(-(q/5)**2)
    # петли, ручка
    y,x=np.mgrid[0:1024,0:512].astype(np.float32); 
    hinge=((x<120)&(np.abs(y-168)<13)|(x<120)&(np.abs(y-860)<13)) if kind=='boards' else (x<20)&((np.abs(y-168)<34)|(np.abs(y-860)<34))
    lock=(np.abs(x-452)<17)&(np.abs(y-560)<52); knob=np.hypot(x-452,y-545)<15; handle=(np.abs(y-545)<8)&(x>400)&(x<466)
    met=hinge|lock; W=np.where(met[...,None],np.concatenate([S.tin(s+5,(70,68,64),.5,True,1)]*2)*.8,W); H+=blur(met.astype(np.float32),1.3)*5; hh=blur((handle if kind!='boards' else knob).astype(np.float32),1.6); W=W*(1-hh[...,None])+col(116,112,104)*hh[...,None]; H+=hh*9
    H-=8*blur(((x<5)|(x>507)|(y<5)|(y>1019)).astype(np.float32),2); W=W*shade(H,.40)[...,None]*cav(H,6,.05)[...,None]
    W=np.concatenate([weather(W[:512],s+31,.35,.4,.03),weather(W[512:],s+33,.6,.35,.10)]); g=np.clip((y-700)/324,0,1)[...,None]; W=W*(1-.35*g*norm(np.concatenate([fft(s+40,2,1,40)]*2))[...,None])
    out(MC+name+'_door_top.png',W[:512],al[:512]); out(MC+name+'_door_bottom.png',W[512:],al[512:])
def shards(s,w,h,keep=.3,crackn=9):
    """выбитое стекло: по краям рамы острые осколки, середина пустая"""
    r=rng(s); y,x=np.mgrid[0:h,0:w].astype(np.float32); cx,cy=w*r.uniform(.35,.65),h*r.uniform(.35,.6); th=np.arctan2((y-cy)/h,(x-cx)/w); n=13; a=np.sort(r.uniform(-np.pi,np.pi,n)); v=r.uniform(.45,1.05,n); v[r.random(n)<keep]*=.35
    # радиус пустоты по углу — ломаная
    A_=np.concatenate([a-2*np.pi,a,a+2*np.pi]); V=np.tile(v,3); R=np.interp(th,A_,V); d=np.maximum(np.abs(x-cx)/(np.where(x>cx,w-cx,cx)),np.abs(y-cy)/(np.where(y>cy,h-cy,cy))); al=(d>R).astype(np.float32)
    e=np.minimum(np.minimum(x,w-x),np.minimum(y,h-y)); al=np.maximum(al,(e<2.5))
    g=cv2.resize(norm(fft(s,2.2,1,60)),(w,h)); g2=cv2.resize(fft(s+1,.6,20,200),(w,h)); c=(col(96,106,102)*(1+.18*(g-.5)+.04*g2)[...,None]); ref=np.clip(np.sin((x*.8+y)/w*5+s)*2-1.1,0,1)[...,None]; c=c+ref*.10; dirt=np.exp(-e/(.16*min(w,h)))*(.5+.6*g); c=c*(1-.55*np.clip(dirt,0,1))[...,None]+col(70,62,46)*(.30*np.clip(dirt,0,1))[...,None]
    edge=np.clip(al-cv2.erode(al,np.ones((3,3))),0,1); c=c+edge[...,None]*.22; return np.clip(c,0,1),al
def glassy():
    c,a=shards(5,512,512,.25); out(MC+'glass.png',c,a,128,.8,.5)
    B='white light_gray gray black brown green red blue cyan light_blue lime orange yellow purple magenta pink'.split(); T={'white':(140,146,142),'light_gray':(112,118,114),'gray':(62,68,66),'black':(30,32,32),'brown':(78,60,42),'green':(66,84,58)}
    g=norm(fft(77,2.4,1,60)); y,x=np.mgrid[0:N,0:N]; st=streak(78,.6,150)
    for b in B[:6]:
        c=fill(col(*T[b]))*(1+.25*(g-.5)-.35*st)[...,None]; al=np.clip(.50+.25*g+.3*st,0,.95); save(cv2.resize(c,(128,128),interpolation=cv2.INTER_AREA),MC+b+'_stained_glass.png',cv2.resize(al,(128,128),interpolation=cv2.INTER_AREA))
        p=np.zeros((128,128,3),np.float32)+col(70,70,66); save(p,MC+b+'_stained_glass_pane_top.png',(np.abs(np.mgrid[0:128,0:128][1]-63.5)<8)*1.0)
    p=np.zeros((128,128,3),np.float32)+col(84,92,88); save(p,MC+'glass_pane_top.png',(np.abs(np.mgrid[0:128,0:128][1]-63.5)<8)*1.0)
    # плитка осколков для окон других модов
    c,a=shards(11,512,512,.2); os.makedirs(A+'../../stylemaps',exist_ok=True); out(A+'../../stylemaps/shards.png',c,a,256,.8,.5)
# ---------- торцы брёвен
def endgrain(name,base,s,bark=(58,48,38)):
    y,x=np.mgrid[0:N,0:N].astype(np.float32)-N/2+.5; r=np.hypot(x,y); th=np.arctan2(y,x); w=6*fft(s,2,1,6); rr=r+w+4*np.sin(3*th+s); g=np.cos(rr/6.2+1.5*np.sin(rr/31))
    c=fill(col(*base))*(1+.11*g+.06*fft(s+1,1.2,10,200))[...,None]; H=.8*g; rg=rng(s+2)
    for _ in range(9):
        a=rg.uniform(-np.pi,np.pi); L=rg.uniform(90,235); d=np.abs(np.angle(np.exp(1j*(th-a-.10*np.sin(r/26+a*3)))))*r; k=np.exp(-(d/(.8+3.2*r/N))**2)*(r<L)*sm(4,26,r); c=c*(1-.78*k)[...,None]
    sq=np.maximum(np.abs(x),np.abs(y)); ed=sm(226,246,np.maximum(sq,r*.80)+2*fft(s+4,1.5,4,60)); c=mix(c,fill(col(*bark))*(1+.2*fft(s+5,1,20,200))[...,None],ed); c=c*(1-.45*sm(.45,1.0,sq/(N/2)))[...,None]
    c=mix(c,fill(col(118,114,104)),.30); out(MC+name+'.png',weather(relief(c,H,.2),s+9,.45,0,.12)*grain(s))
# ---------- ставни, люки
def shutter(name,base,s,paint=None):
    w=np.transpose(S.planks(s,base,grey=.4,under='raw'),(1,0,2)); 
    if paint: w=peel(s+2,fill(col(*paint))*(1+.05*fft(s+50,2,1,60)+.03*fft(s+51,1,10,200,ax=1,ay=8))[...,None],w,.16,2.6,1.4)[0]
    H=np.zeros((N,N),np.float32)
    for r in((60,60,452,236),(60,276,452,452)): m=np.zeros((N,N),np.float32); rect(m,*r,1); H-=blur(m,5)*20; m=np.zeros((N,N),np.float32); rect(m,r[0]+34,r[1]+34,r[2]-34,r[3]-34,1); H+=blur(m,6)*18
    b=np.zeros((N,N),np.float32); rect(b,5,5,507,507,1); H+=blur(b,4)*14; out(MC+name+'.png',weather(relief(w,H,.42)*cav(H,6,.05)[...,None],s+20,.4,.4,.06)*grain(s))
def ironbars():
    y,x=np.mgrid[0:N,0:N].astype(np.float32); a=np.zeros((N,N)); H=np.zeros((N,N),np.float32); 
    for cx in(64,192,320,448): d=np.abs(x-cx-2*fft(8,2.5,1,4)[:, :1]); a=np.maximum(a,d<15); H=np.maximum(H,np.sqrt(np.clip(1-(d/15)**2,0,1))*14)
    for cy in(70,442): d=np.abs(y-cy); a=np.maximum(a,d<17); H=np.maximum(H,(d<17)*15)
    c=S.tin(31,(84,82,78),.55,True,1); out(MC+'iron_bars.png',relief(c,H,.45),a.astype(np.float32),128,.8,.5)
# ---------- растения
def ctx(w,h): s=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h); return s,cairo.Context(s)
def arr(s): b=np.frombuffer(bytes(s.get_data()),np.uint8).reshape(s.get_height(),s.get_width(),4).astype(np.float32)/255; a=b[...,3]; return np.where(a[...,None]>0,b[...,2::-1]/np.maximum(a[...,None],1e-3),0),a
def blade(c,x0,y0,x1,y1,bx,by,w,col0,col1,mid=True):
    """травинка: изогнутый клин, низ темнее, половина светлее"""
    n=14; P=[]
    for i in range(n+1):
        t=i/n; px=(1-t)**2*x0+2*t*(1-t)*bx+t*t*x1; py=(1-t)**2*y0+2*t*(1-t)*by+t*t*y1; P.append((px,py))
    for i in range(n):
        t=i/n; (ax,ay),(qx,qy)=P[i],P[i+1]; dx,dy=qx-ax,qy-ay; L=math.hypot(dx,dy)+1e-6; nx,ny=-dy/L,dx/L; w0=w*(1-t)**.65; w1=w*(1-(i+1)/n)**.65 if i<n-1 else .4
        k=[col0[j]+(col1[j]-col0[j])*t for j in range(3)]
        for sd,m in((-1,.84),(1,1.12)) if mid else((0,1),):
            c.set_source_rgb(*[min(1,v*m) for v in k])
            if sd==0: c.move_to(ax-nx*w0,ay-ny*w0); c.line_to(qx-nx*w1,qy-ny*w1); c.line_to(qx+nx*w1,qy+ny*w1); c.line_to(ax+nx*w0,ay+ny*w0)
            else: c.move_to(ax,ay); c.line_to(ax+sd*nx*w0,ay+sd*ny*w0); c.line_to(qx+sd*nx*w1,qy+sd*ny*w1); c.line_to(qx,qy)
            c.close_path(); c.fill_preserve(); c.set_line_width(.5); c.stroke()
GR=[(82,90,48),(94,100,54),(104,104,58),(74,84,46),(116,110,64)]; DR=[(148,132,86),(134,116,72),(160,146,102),(122,102,64)]
def rc(r,P,v=.10): c=np.array(P[r.integers(len(P))],float)/255*r.normal(1,v); return tuple(np.clip(c,0,1))
def field(w,h,s,n,hmin,hmax,dry=.3,bw=(4,8),lean=.35,center=None,pal=GR,seed_heads=0,dark=.42):
    sf,c=ctx(w,h); r=rng(s); I=[]
    for i in range(n):
        x=r.uniform(.03,.97)*w if center is None else w/2+r.normal(0,center)*w; H=r.uniform(hmin,hmax)*h*(1-.35*abs(x/w-.5)); I.append((H,x))
    I.sort(reverse=True)
    for j,(H,x) in enumerate(I):
        d=j/len(I); c0=rc(r,DR if r.random()<dry else pal); k=.72+.44*d; tip=tuple(min(1,v*k) for v in c0); bot=tuple(v*dark*k for v in c0); dirx=(x/w-.5)*1.2 if center else r.normal(0,1); x1=np.clip(x+dirx*lean*H*(1.0 if center is None else 1.5),3,w-3); y1=h-H
        blade(c,x,h+2,x1,y1,x+(x1-x)*.15,h-H*.72,r.uniform(*bw),bot,tip)
        if r.random()<seed_heads:
            for t in range(9): yy=y1+t*5; xx=x1-(x1-x)*.03*t; c.set_source_rgb(*[min(1,v*(1.05-.03*t)) for v in rc(r,DR)]); c.save(); c.translate(xx+(-1)**t*2.6,yy); c.rotate((-1)**t*.5); c.scale(2.6,5.4); c.arc(0,0,1,0,7); c.restore(); c.fill()
    return arr(sf)
def plants():
    for i,(n,a,b,d) in enumerate([(60,.42,.98,.22),(54,.35,.90,.38),(64,.40,.95,.12)],1): out(FL+f'zone_grass_{i}.png',*field(512,512,200+i,n,a,b,d,(6,11),.22),size=128,k=.92,thr=.42)
    c,a=field(512,1024,220,46,.55,.97,.35,(7,12),.16,seed_heads=.5); out(FL+'zone_tall_grass_top.png',c[:512],a[:512],k=.92,thr=.42); out(FL+'zone_tall_grass_bottom.png',c[512:],a[512:],k=.92,thr=.42)
    out(FL+'dry_grass.png',*field(512,512,231,46,.35,.92,1.0,(5,9),.3,seed_heads=.45,dark=.6),k=.92,thr=.42)
    out(FL+'sedge.png',*field(512,512,241,70,.55,1.02,.18,(6,11),.55,center=.09,pal=[(66,80,46),(78,88,48),(88,94,54)]),k=.92,thr=.42)
    # бурьян: стебель, ветки, зонтики
    sf,c=ctx(512,512); r=rng(251)
    for q in range(6):
        x=60+q*78+r.normal(0,12); H=r.uniform(300,480); cc=rc(r,[(112,86,58),(98,76,52),(126,100,66)]); blade(c,x,514,x+r.normal(0,26),512-H,x+r.normal(0,14),512-H*.5,5.5,tuple(v*.6 for v in cc),cc)
        for k in range(8):
            t=r.uniform(.3,.98); y=512-H*t; sd=(-1)**k; L=r.uniform(28,70)*(1.15-t*.6); xx=x+(0)*t; ex,ey=xx+sd*L,y-L*r.uniform(.5,1.1); blade(c,xx,y,ex,ey,xx+sd*L*.4,y-L*.2,2.6,tuple(v*.8 for v in cc),cc)
            for m in range(9): a=r.uniform(0,6.28); d=r.uniform(0,13); c.set_source_rgb(*[min(1,v*r.uniform(.75,1.2)) for v in cc]); c.arc(ex+math.cos(a)*d,ey+math.sin(a)*d*.55,r.uniform(2,4.4),0,7); c.fill()
        for k in range(5): y=512-H*r.uniform(.08,.55); sd=(-1)**k; blade(c,x,y,x+sd*r.uniform(26,50),y+r.uniform(-4,26),x+sd*20,y-16,6,tuple(v*.55 for v in cc),tuple(v*.85 for v in cc))
    out(FL+'weeds.png',*arr(sf),k=.92,thr=.42)
    def fern(p,s,pal,k=.92,gray=False):
        sf,c=ctx(512,512); r=rng(s)
        for q in range(9):
            an=(q-4)*.30+r.normal(0,.06); L=r.uniform(330,470); cc=rc(r,pal); x0,y0=256,512; bx,by=256+math.sin(an)*L*.35,512-L*.75; ex,ey=np.clip(256+math.sin(an)*L*1.15,12,500),512-math.cos(an)*L*.82+30*abs(an)
            for i in range(26):
                t=.12+.88*i/26; px=(1-t)**2*x0+2*t*(1-t)*bx+t*t*ex; py=(1-t)**2*y0+2*t*(1-t)*by+t*t*ey; tx=2*(1-t)*(bx-x0)+2*t*(ex-bx); ty=2*(1-t)*(by-y0)+2*t*(ey-by); a=math.atan2(ty,tx); l=66*math.sin(math.pi*min(1,t*1.02))**.7*(1-.35*t)+6
                for sd in(-1,1): b=a+sd*1.05; kk=(.55+.5*t)*(1.08 if sd>0 else .86); blade(c,px,py,px+math.cos(b)*l,py+math.sin(b)*l,px+math.cos(b)*l*.5,py+math.sin(b)*l*.5-3,5.2,tuple(v*kk*.7 for v in cc),tuple(min(1,v*kk*1.1) for v in cc),False)
            blade(c,x0,y0,ex,ey,bx,by,3,tuple(v*.5 for v in cc),tuple(v*.8 for v in cc))
        co,a=arr(sf); out(p,co if not gray else np.repeat(co.mean(2,keepdims=True)*1.0,3,2),a,k=k,thr=.42)
    fern(FL+'fern.png',261,[(84,92,48),(98,100,54),(120,104,60)]); G=[(168,168,168),(190,190,190),(150,150,150)]; fern(MC+'fern.png',262,G,1,True)
    c,a=field(512,1024,271,20,.7,.98,.5,(12,18),.07,pal=[(108,108,62),(122,112,66)],seed_heads=0); sf,cx=ctx(512,1024); r=rng(272)
    for x in(110,236,372,452): cx.set_source_rgb(.30,.20,.13); y=r.uniform(70,240); cx.save(); cx.translate(x,y); cx.scale(13,54); cx.arc(0,0,1,0,7); cx.restore(); cx.fill(); cx.set_line_width(6); cx.set_source_rgb(.42,.38,.22); cx.move_to(x,y-80); cx.line_to(x,1024); cx.stroke()
    c2,a2=arr(sf); c=np.where(a[...,None]>.5,c,c2); a=np.maximum(a,a2); out(FL+'reeds_top.png',c[:512],a[:512],k=.92,thr=.42); out(FL+'reeds_bottom.png',c[512:],a[512:],k=.92,thr=.42)
    gp=[(150,150,150),(172,172,172),(196,196,196)]
    def g(p,*a,**k): c,al=field(*a,**k); out(p,np.repeat(c.mean(2,keepdims=True),3,2),al,k=1,thr=.42)
    g(MC+'grass.png',512,512,281,56,.35,.88,0,(6,11),.25,pal=gp,dark=.5); c,a=field(512,1024,283,48,.5,.96,0,(7,12),.18,pal=gp,dark=.4); c=np.repeat(c.mean(2,keepdims=True),3,2); out(MC+'tall_grass_top.png',c[:512],a[:512],k=1,thr=.42); out(MC+'tall_grass_bottom.png',c[512:],a[512:],k=1,thr=.42)
def foliage():
    """листва деревьев stalflora: одна яркость и приглушённая зелень у всех пород (исходники — в DECO/fl)"""
    src=os.environ.get("DECO","/home/claude/deco/x")+'/fl/assets/stalflora/textures/block/'; os.makedirs(FL,exist_ok=True)
    for n,t in dict(birch=(61,69,42),bush=(60,66,41),linden=(56,66,43),pine=(51,63,42),spruce=(47,58,44)).items():
        i=cv2.imread(src+n+'_leaves.png',-1).astype(np.float32); a=i[...,3]>100; c=i[...,2::-1]; L=c@np.array([.299,.587,.114],np.float32); m=L[a].mean(); t=np.array(t,np.float32); br=c[...,0]>c[...,1]*1.02      # br — веточки
        k=np.clip(L/m,.25,2.2)**.62; o=t*k[...,None]*(1+.20*(c/np.maximum(L,1)[...,None]-c[a].mean(0)/m)); o=np.where(br[...,None],c*.8,o); i[...,2::-1]=np.clip(o,0,255); cv2.imwrite(FL+n+'_leaves.png',i.astype(np.uint8))
def leaves():
    def leaf(c,x,y,a,L,w,cc,kind):
        c.save(); c.translate(x,y); c.rotate(a)
        if kind=='needle':
            for i in range(11):
                for sd in(-1,1): t=i/11; blade(c,t*L,0,t*L+11,sd*13*(1-.4*t),t*L+6,sd*5,1.7,tuple(v*.8 for v in cc),cc,False)
        else:
            for sd,m in((-1,.86),(1,1.1)): c.set_source_rgb(*[min(1,v*m) for v in cc]); c.move_to(0,0); c.curve_to(L*.25,sd*w,L*.7,sd*w*.9,L,0); c.close_path(); c.fill()
            c.set_source_rgb(*[v*.72 for v in cc]); c.set_line_width(1.2); c.move_to(-6,0); c.line_to(L*.9,0); c.stroke()
        c.restore()
    for n,kind,cnt,L in(('oak','l',420,44),('birch','l',560,34),('dark_oak','l',420,44),('jungle','l',420,46),('acacia','l',480,34),('spruce','needle',150,70)):
        sf,c=ctx(512,512); r=rng(len(n)*7+cnt)
        for i in range(cnt):
            d=i/cnt; v=(.34+.52*d)*r.uniform(.8,1.12); x,y=r.uniform(0,512,2); a=r.uniform(0,6.28); w=r.uniform(.24,.34)*L; LL=L*r.uniform(.7,1.2)
            for ox in(-512,0,512):
                for oy in(-512,0,512):
                    if -70<x+ox<582 and -70<y+oy<582: leaf(c,x+ox,y+oy,a,LL,w,(v,v,v),kind)
        co,a=arr(sf); co=co*(np.array([1.0,.80,.80]) if n in('birch','spruce') else np.array([1.0,.95,.95]))*(.92 if n=='spruce' else 1); hole=sm(-1.25,-.9,fft(cnt,1.3,5,40)); out(MC+n+'_leaves.png',co,a*hole,k=1,thr=.45)
    # лоза
    sf,c=ctx(512,512); r=rng(91)
    for q in range(5):
        x=50+q*104+r.normal(0,14); px=x
        for y in range(-20,540,13):
            nx=x+22*math.sin(y/512*2*math.pi+q*1.7); c.set_source_rgb(.30,.27,.22); c.set_line_width(3); c.move_to(px,y-13); c.line_to(nx,y); c.stroke(); px=nx
            if r.random()<.72: v=r.uniform(.5,.95); leaf(c,nx,y,r.uniform(.3,2.8),r.uniform(30,50),r.uniform(12,19),(v,v,v),'l')
    co,a=arr(sf); out(MC+'vine.png',co,a,k=1,thr=.45)
    c=fill(col(74,78,48))*(1+.20*fft(95,.7,20,256)+.12*fft(96,2,2,30))[...,None]; out(MC+'moss_block.png',relief(c,2.2*fft(97,.9,14,200),.4),k=.9)
def ground():
    # луг: тёмная почва, прибитая сухая трава и мох
    def straw(s,n,pal,L=(16,46),w=(1.2,2.4)):
        sf,c=ctx(512,512); r=rng(s)
        for i in range(n):
            x,y=r.uniform(0,512,2); a=r.uniform(0,6.28); l=r.uniform(*L); d=.45+.6*i/n; cc=tuple(np.clip(np.array(pal[r.integers(len(pal))])/255*d*r.uniform(.8,1.15),0,1)); bx,by=r.normal(0,l*.22,2)
            for ox in(-512,0,512):
                for oy in(-512,0,512):
                    if -60<x+ox<572 and -60<y+oy<572: c.set_source_rgb(*cc); c.set_line_width(r.uniform(*w) if 0 else 1.7); c.move_to(x+ox,y+oy); c.curve_to(x+ox+math.cos(a)*l*.3+bx,y+oy+math.sin(a)*l*.3+by,x+ox+math.cos(a)*l*.7+bx,y+oy+math.sin(a)*l*.7+by,x+ox+math.cos(a)*l,y+oy+math.sin(a)*l); c.stroke()
        return arr(sf)
    def soil(s,base): H=1.5*fft(s,1.6,4,120)+.5*fft(s+1,.6,60,256); return fill(col(*base))*(1+.12*fft(s+2,2.2,1,40)+.07*fft(s+3,.6,40,256))[...,None]*shade(H,.36)[...,None]
    P=[(116,108,62),(98,98,54),(132,118,76),(84,88,48),(108,92,58)]
    a=soil(801,(64,58,42)); m=sm(-.6,1.2,fft(805,2.2,1,30)); a=mix(a,fill(col(70,76,42))*(1+.2*fft(806,.6,20,256))[...,None],m*.75); c,al=straw(807,2600,P); a=mix(a,c,al); save(weather(a,811,.35,0,0)*shade(.6*al+.2*fft(812,1,8,200),.25)[...,None],FL+'ground_meadow.png',None,.78)
    a=soil(821,(60,50,38)); c,al=straw(822,1900,[(96,70,44),(112,84,54),(78,58,38),(124,98,64)],(8,26)); a=mix(a,c,al); sf,cx=ctx(512,512); r=rng(823); PL=[(104,72,40),(122,88,48),(88,62,38),(134,104,58),(92,84,46)]
    for i in range(300):
        x,y=r.uniform(0,512,2); L=r.uniform(13,24); an=r.uniform(0,6.28); cc=np.array(PL[r.integers(5)])/255*(.6+.5*i/300)
        for ox in(-512,0,512):
            for oy in(-512,0,512):
                if -30<x+ox<542 and -30<y+oy<542:
                    cx.save(); cx.translate(x+ox,y+oy); cx.rotate(an)
                    for sd,mm in((-1,.84),(1,1.08)): cx.set_source_rgb(*np.clip(cc*mm,0,1)); cx.move_to(0,0); cx.curve_to(L*.3,sd*L*.34,L*.7,sd*L*.3,L,0); cx.close_path(); cx.fill()
                    cx.restore()
    c,al2=arr(sf); a=mix(a,c,al2); save(weather(a,831,.4,0,.25)*shade(.8*al2+.4*al,.25)[...,None],FL+'ground_forest.png',None,.92)
    d1,d2,i=worley(60,841,1); r=rng(842); st=(r.random(3600)>.80)[i]*sm(3.9,2.6,d1); a=soil(843,(98,84,64)); a=mix(a,fill(col(122,114,100))*(r.normal(1,.14,3600)[i])[...,None],st); save(weather(a*shade(2.0*st,.32)[...,None],851,.6,0,.08),FL+'ground_road.png',None,.92)
def grassmap():
    for n in('grass','foliage'):
        m=cv2.imread(f'{os.environ.get("DECO","/home/claude/deco/x")}/mc/assets/minecraft/textures/colormap/{n}.png')[...,:3].astype(np.float32)/255; L=m.mean(2,keepdims=True); t=np.array([58,108,112],np.float32)/255/ (np.array([58,108,112]).mean()/255); c=(L*.72*t)*.75+m*.25*.75; os.makedirs(A+'minecraft/textures/colormap',exist_ok=True); cv2.imwrite(A+f'minecraft/textures/colormap/{n}.png',(np.clip(c,0,1)*255).astype(np.uint8))
def models():
    d=A+'minecraft/models/block/'; os.makedirs(d,exist_ok=True)
    for n in('oak','birch','dark_oak','jungle','acacia','spruce'):
        F=lambda:{"uv":[0,0,16,16],"texture":"#all","tintindex":0}
        el=[{"from":[0,0,0],"to":[16,16,16],"faces":{k:{"uv":[0,0,16,16],"texture":"#all","tintindex":0,"cullface":k} for k in('north','south','east','west','up','down')}}]
        for ang in(45,-45): el.append({"from":[-3.5,-3,8],"to":[19.5,19,8],"shade":False,"rotation":{"origin":[8,8,8],"axis":"y","angle":ang},"faces":{"north":F(),"south":F()}})
        for ang in(22.5,-22.5): el.append({"from":[-3,8,-3],"to":[19,8,19],"shade":False,"rotation":{"origin":[8,8,8],"axis":"x","angle":ang},"faces":{"up":F(),"down":F()}})
        json.dump({"parent":"block/block","render_type":"minecraft:cutout_mipped","textures":{"all":f"minecraft:block/{n}_leaves","particle":f"minecraft:block/{n}_leaves"},"elements":el},open(d+n+'_leaves.json','w'))
W=sys.argv[1:] or ['doors','glass','ends','shut','bars','plants','leaves','foliage','map','models']
if 'doors' in W:
    door('spruce',(96,74,52),'boards',11); door('oak',(120,98,70),'glass',12,(118,122,108)); door('dark_oak',(84,60,44),'panel',13,(86,50,38)); door('birch',(150,132,100),'panel',14,(168,164,150)); door('iron',(98,102,100),'steel',15)
if 'glass' in W: glassy()
if 'ends' in W:
    for n,b,s in(('dark_oak_log_top',(116,88,60),21),('spruce_log_top',(132,104,72),22),('oak_log_top',(146,118,82),23),('birch_log_top',(160,138,100),24),('stripped_spruce_log_top',(134,106,74),25),('stripped_oak_log_top',(146,118,82),26),('stripped_dark_oak_log_top',(112,84,58),27)): endgrain(n,b,s)
if 'shut' in W:
    shutter('birch_trapdoor',(140,118,88),41,(150,158,150)); shutter('spruce_trapdoor',(108,84,58),42); shutter('oak_trapdoor',(128,102,70),43,(92,108,112)); shutter('dark_oak_trapdoor',(80,60,44),44)
if 'bars' in W: ironbars()
if 'plants' in W: plants()
if 'leaves' in W: leaves()
if 'foliage' in W: foliage()
if 'map' in W: grassmap()
if 'ground' in W or len(sys.argv)<2: ground()
if 'models' in W: models()
