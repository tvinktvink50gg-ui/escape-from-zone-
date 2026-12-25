import sys,os; PR=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,PR+'/../style/py')      # краски и шумы общие со stalstyle
from lib import *; import spans as S, singles_ as G, cairocffi as cairo, math, os
O=PR+'/res/assets/stalprops/textures/block/'; os.makedirs(O,exist_ok=True)
def w(n,c,a=None,size=256,k=.80,thr=None): G.out(O+n+'.png',c,a,size,k,thr)
def burlap(base,s):
    y,x=np.mgrid[0:N,0:N].astype(np.float32); p=N/64; wx=.5+.5*np.cos(x/p*2*np.pi); wy=.5+.5*np.cos(y/p*2*np.pi); ck=((x//(p/1)).astype(int)+(y//(p/1)).astype(int))%2
    H=np.where(ck,wx,wy)*1.6+.5*fft(s,1.2,20,256); c=fill(col(*base))*(1+.05*fft(s+1,2.4,1,30)+.05*fft(s+2,.9,20,256,ax=1,ay=.2)+.05*fft(s+3,.9,20,256,ax=.2,ay=1))[...,None]
    c=c*shade(H,.38)[...,None]; return weather(c,s+20,.75,.25,.10,0)*grain(s,.03)
def paint(base,s,rust=.30): return S.tin(s,base,rust,True,1)
def rusty(s):
    c=mix(fill(col(74,46,32)),fill(col(126,78,46)),norm(fft(s,1.8,2,200)))*(1+.10*fft(s+1,.5,30,256))[...,None]; H=.7*fft(s+2,1.4,8,200); return weather(c*shade(H,.35)[...,None],s+9,.5,.3,0)*grain(s,.04)
def rubber(s):
    c=fill(col(44,43,41))*(1+.10*fft(s,2,1,40)+.06*fft(s+1,.6,30,256))[...,None]; return weather(c*shade(.5*fft(s+2,1.2,10,200),.3)[...,None],s+5,.8,.1,.03,0,(120,108,86))*grain(s,.03)
def aggr(s):  # скол бетона: щебень в растворе
    d1,d2,i=worley(34,s,1); r=rng(s); st=(r.random(34*34)>.45)[i]*sm(5.6,4.2,d1); c=fill(col(128,122,110))*(1+.08*fft(s+1,1.2,6,256))[...,None]; P=np.array([(104,98,90),(140,132,120),(92,90,88),(126,110,94)],np.float32)/255; c=mix(c,P[r.integers(0,4,34*34)][i],st); H=st*2.2+1.0*fft(s+2,1.6,6,160); return c*shade(H,.4)[...,None]*grain(s)
def cardboard(s):
    y=np.mgrid[0:N,0:N][0].astype(np.float32); c=fill(col(142,114,80))*(1+.05*fft(s,2.4,1,30)+.022*np.cos(y/N*2*np.pi*64))[...,None]; return weather(c*shade(.35*fft(s+1,2,4,60),.3)[...,None],s+3,.6,.35,.03)*grain(s,.02)
def plastic(base,s):
    H=2.6*np.abs(fft(s,2.6,3,60))+1.1*np.abs(fft(s+1,2.0,10,120)); c=fill(col(*base)); sp=np.clip(shade(H,1.4)-1.12,0,1); return weather(c*shade(H,.55)[...,None]+sp[...,None]*.22,s+4,.5,0,0)
def glassb(base,s):
    c=fill(col(*base))*(1+.12*fft(s,2.4,1,20))[...,None]; x=np.mgrid[0:N,0:N][1]; hl=np.exp(-((x%256-60)/9.)**2)*.30+np.exp(-((x%256-170)/22.)**2)*.10; return weather(c+hl[...,None],s+3,.7,.1,.05)
def papers(s):
    sf,c=G.ctx(512,512); r=rng(s); 
    for i in range(9):
        c.save(); c.translate(r.uniform(90,420),r.uniform(90,420)); c.rotate(r.uniform(0,6.28)); W_,H_=r.uniform(100,150),r.uniform(130,190); v=r.uniform(.56,.72); c.rectangle(-W_/2,-H_/2,W_,H_); c.set_source_rgb(v,v*.965,v*.86); c.fill(); c.set_source_rgba(.16,.15,.14,.75)
        c.rectangle(-W_/2+8,-H_/2+8,W_*.8,H_*.07); c.fill()
        for q in range(2):
            for l in range(int(H_/9)-6):
                y=-H_/2+34+l*8; c.rectangle(-W_/2+8+q*W_*.47,y,W_*.40*r.uniform(.6,1),2.6); c.fill()
        if r.random()<.6: c.set_source_rgba(.3,.29,.27,.9); c.rectangle(0,-10,W_*.4,H_*.28); c.fill()
        c.restore()
    co,a=G.arr(sf); tear=sm(-1.6,-1.2,fft(s+2,1.6,4,60)); return weather(co*shade(1.2*fft(s+3,2.2,2,40),.3)[...,None],s+5,.8,.3,.05),a*tear
def leavesp(s):
    sf,c=G.ctx(512,512); r=rng(s); P=[(104,72,40),(122,88,48),(88,62,38),(134,104,58),(96,86,46),(74,54,36)]
    for i in range(760):
        d=i/760; q=r.normal(0,.21,2); x,y=256+q[0]*512,256+q[1]*512; L=r.uniform(24,40); cc=np.array(P[r.integers(6)])/255*(.55+.5*d)*r.uniform(.85,1.1); c.save(); c.translate(x,y); c.rotate(r.uniform(0,6.28))
        for sd,m in((-1,.86),(1,1.08)): c.set_source_rgb(*np.clip(cc*m,0,1)); c.move_to(0,0); c.curve_to(L*.3,sd*L*.34,L*.7,sd*L*.3,L,0); c.close_path(); c.fill()
        c.restore()
    return G.arr(sf)
def gritp(s,pal,n=900,big=9):
    sf,c=G.ctx(512,512); r=rng(s)
    for i in range(n):
        q=r.normal(0,.19,2); x,y=256+q[0]*512,256+q[1]*512; z=r.uniform(1.4,big)*(1-.5*min(1,np.hypot(*q)/.4)); cc=np.array(pal[r.integers(len(pal))])/255*r.uniform(.7,1.12); k=r.integers(4,7); a0=r.uniform(0,6.28)
        for off,m in((1.6,.45),(0,1)):
            c.set_source_rgb(*np.clip(cc*m,0,1)); 
            for j in range(k): a=a0+j/k*6.28; c.line_to(x+off+math.cos(a)*z*(.7+.5*((j*7+i)%3)/2),y+off+math.sin(a)*z*(.7+.5*((j*5+i)%3)/2))
            c.close_path(); c.fill()
    return G.arr(sf)
def bark(s):
    H=3.2*np.abs(fft(s,1.7,5,70,ax=1,ay=4)); c=fill(col(84,72,58))*(.62+.26*H/ (H.mean()+1e-6)*.7)[...,None]; return weather(c*shade(H,.45)[...,None],s+3,.4,0,.35)*grain(s)
def ash(s):
    r=np.hypot(*(np.mgrid[0:N,0:N]-N/2+.5))/N; a=sm(.46,.30,r+.05*fft(s,1.8,2,40)); c=mix(fill(col(46,44,42)),fill(col(128,124,116)),sm(-.2,1.4,fft(s+1,1.6,4,120))); return c*shade(.8*fft(s+2,1,10,200),.4)[...,None],a
# наклейки на стены/пол: мягкая альфа
def decals():
    y,x=np.mgrid[0:N,0:N].astype(np.float32); ed=np.minimum(np.minimum(x,N-x),np.minimum(y,N-y)); f=sm(4,90,ed+26*fft(9,1.8,2,30))
    s1=streak(700,1.6,260); a=np.clip(s1*1.1+.45*norm(fft(701,2,2,60))*np.exp(-y/90),0,1)*sm(2,60,np.minimum(x,N-x)+16*fft(702,1.6,2,30))*sm(0,120,N-y)*sm(0,70,y+22*fft(703,1.6,2,40)); w('decal_leak',fill(col(52,42,32)),np.clip(a,0,.78),256,.9)
    k=np.maximum(cracks(3,711,5.5,30,None),.8*cracks(5,712,3.2,18,None)*sm(-.2,.8,fft(713,2,2,12))); r=np.hypot(x-256,y-256)/256; w('decal_crack',fill(col(34,32,30)),np.clip(k*2.2,0,1)*sm(.95,.45,r+.10*fft(714,2,2,20))*.92,256,.9)
    m=sm(.05,.75,fft(721,1.9,2,120)+1.2-1.9*r); c=fill(col(58,62,38))*(1+.24*fft(722,.7,20,256))[...,None]; w('decal_moss',c*shade(1.8*fft(723,1,14,200),.4)[...,None],m*.94,256,.7)
    H=np.zeros((N,N),np.float32); al=H.copy(); C=fill(col(120,116,106)); rg=rng(731)
    for i in range(15):
        px,py=rg.normal(256,92,2); rr=rg.uniform(9,17); d=np.hypot(x-px,y-py)+2.4*fft(732+i,1.4,4,60); al=np.maximum(al,sm(rr*2.0,rr*1.55,d)); C=mix(C,fill(col(26,25,24)),sm(rr*.62,rr*.42,d)); H+=-4*sm(rr*1.9,rr*.5,d)
        for q in range(3): a0=rg.uniform(0,6.28); L=rg.uniform(20,60); t=np.clip(((x-px)*math.cos(a0)+(y-py)*math.sin(a0)),0,L); dd=np.hypot(x-px-t*math.cos(a0),y-py-t*math.sin(a0))+1.0*fft(790+q,1.4,6,60); kk=sm(1.6,.5,dd)*(t<L)*(1-t/L); al=np.maximum(al,kk); C=mix(C,fill(col(36,34,32)),kk)
    w('decal_bullets',C*shade(H,.5)[...,None],al,256,.9)
    w('decal_soot',fill(col(22,21,20)),np.clip(sm(1.05,.1,np.hypot((x-256)/220,(y-300)/300)+.16*fft(741,2,1,30))*.92,0,.92),256,.9)
    w('decal_oil',fill(col(20,19,18))*(1+.1*fft(752,2,2,40))[...,None],sm(.98,.80,r+.16*fft(751,2.2,2,20))*.88,256,.9)
    w('decal_mud',fill(col(82,68,50))*(1+.12*fft(762,1.4,4,200))[...,None]*shade(1.2*fft(763,1.4,8,160),.4)[...,None],sm(.98,.55,r+.20*fft(761,2,2,40))*.9,256,.9)
def story():
    y,x=np.mgrid[0:N,0:N].astype(np.float32); B=col(66,20,16); r=rng(900)
    # брызги, лужа, волок, когти
    d=np.hypot(x-256,y-210)/256; a=sm(.62,.30,d+.30*fft(901,1.9,2,40)); 
    for i in range(90): an,q=r.uniform(0,6.28),r.uniform(.25,.95)*230; px,py=256+np.cos(an)*q,210+np.sin(an)*q; a=np.maximum(a,sm(1.15,.8,np.hypot(x-px,(y-py))/r.uniform(2,9)))
    s=np.clip(streak(903,.8,170),0,1)*sm(150,200,y)*sm(230,120,np.abs(x-256)); a=np.maximum(a,s*.9); w('decal_blood',fill(B)*(1+.16*fft(904,1.6,3,80))[...,None],a*.86,256,1)
    a=sm(.80,.66,np.hypot(x-256,y-256)/256+.24*fft(911,2.4,1,14)); w('decal_blood_pool',fill(col(52,17,14))*(1+.14*fft(912,1.8,2,60))[...,None],a*.88,256,1)
    c=(np.abs(y-256+22*np.sin(x/N*2*np.pi)))/N; a=sm(.17,.09,c+.035*fft(921,1.4,2,60,ax=8))*sm(-1.5,.2,fft(922,1.4,4,200,ax=14)); w('decal_blood_drag',fill(B)*.95,a*.72,256,1)
    H=np.zeros((N,N),np.float32); al=H.copy()
    for g,(cx,cy,sl) in enumerate(((190,250,.30),(330,300,-.22))):
        for k in range(4):
            t=(y-(cy-150-(k%3)*12))/r.uniform(250,320); xx=cx+(k-1.5)*34+sl*(y-cy)+5*np.sin(y/38+k); ww=7.5*np.sin(np.clip(t,0,1)*np.pi)**.6+.01; q=np.where((t>0)&(t<1),np.abs(x-xx)/ww,9)+.12*fft(930+k+g*7,1,20,200); al=np.maximum(al,sm(1.35,.95,q)); H-=5*sm(1.1,.2,q)
    w('decal_claws',fill(col(70,62,52))*shade(H,.7)[...,None],al*.95,256,.8)
    # надписи краской
    for n,L,c0 in (('decal_text_out',['НЕ','ОТКРЫВАТЬ!'],(104,28,22)),('decal_text_help',['ЕСТЬ','ЖИВЫЕ'],(150,146,134)),('decal_text_dead',['ЖИВЫХ','НЕТ'],(104,28,22)),('decal_text_in',['ОНИ','ВНУТРИ'],(34,32,30))):
        sf,cc=G.ctx(512,512); cc.select_font_face('DejaVu Sans',0,1); q=rng(len(n))
        for i,l in enumerate(L):
            fs=min(190,470/max(1,len(l))*1.42); X0=256-len(l)*fs*.355; sq=fs if len(l)>8 else 0
            for ch in l:
                for t in range(1 if len(l)>8 else 2): cc.save(); cc.translate(X0+q.normal(0,2.5),215+i*170+q.normal(0,8)-(30 if len(l)>8 else 0)); cc.rotate(q.normal(0,.05)); cc.scale(.92,1.06); cc.set_font_size(fs); cc.set_source_rgb(1,1,1); cc.move_to(0,0); cc.show_text(ch); cc.restore()
                X0+=fs*.71
        _,a=G.arr(sf); a=np.clip(blur(a,2.2)*1.7-.35+.18*fft(941,1.2,6,120),0,1); dr=np.zeros_like(a); 
        for _i in range(16):
            px=q.integers(60,450); col_=np.where(a[:,px]>.6)[0]
            if len(col_): L_=int(q.uniform(20,90)); y0=int(q.choice(col_)); dr[y0:y0+L_,px-2:px+2]=np.linspace(.9,.2,L_)[:dr[y0:y0+L_].shape[0],None]
        w(n,fill(col(*c0))*(1+.10*fft(942,1.4,4,100))[...,None],np.maximum(a,blur(dr,1.0))*.9,256,1)
    w('brass',S.tin(971,(150,118,62),.18,True,1)); w('wax',S.weather(fill(col(186,178,150)),972,.3,0,0)); w('shard',*G.shards(973,512,512,.0),size=128,thr=.5)
def ironp(s):
    """чугун и старое железо: поры, царапины, рыжина в углублениях"""
    H=1.3*fft(s,1.2,12,200)-3*sm(1.7,2.3,fft(s+1,.9,24,140)); c=fill(col(66,64,60))*(1+.08*fft(s+2,2,1,40)+.05*fft(s+3,.4,40,256))[...,None]; sc=(fft(s+4,.7,6,220,ax=1,ay=16)>2.2)*1.+(fft(s+5,.7,6,220,ax=14,ay=1)>2.35)*1.; c=c*(1+.55*blur(sc.astype(np.float32),.6))[...,None]; c=mix(c,fill(col(104,68,46)),sm(.9,1.7,fft(s+6,1.7,2,120))*.6); return weather(c*shade(H,.4)[...,None],s+9,.4,.1,0)*grain(s,.03)
def leatherp(s):
    """кожа: сетка заломов, потёртые бугры"""
    d1,d2,i=worley(46,s,1,warp=3); e=d2-d1; H=2.2*sm(0,4.5,e); c=fill(col(98,68,47))*(1+.07*fft(s+1,2,1,40))[...,None]; k=np.clip(cracks(5,s+2,1.6,9,.4)*1.3,0,1); c=c*(1-.35*sm(1.6,.3,e))[...,None]*(1-.5*k)[...,None]; wr=sm(.6,1.6,fft(s+3,2.1,1,30)); c=mix(c,c*1.35+.02,wr*.7); return weather(c*shade(H-2*k,.36)[...,None],s+9,.5,.1,.03)*grain(s,.02)
def jarp(s,kind,liq):
    """банка на просвет: огурцы, помидоры или варенье, рассол, блик стекла"""
    sf,cc=G.ctx(512,512); r=rng(s); cc.set_source_rgb(*[v/255 for v in liq]); cc.paint()
    for k in range({'g':46,'r':54,'d':90}[kind]):
        X_,Y_=r.uniform(0,512),r.uniform(0,512); v=.6+.5*k/90+r.uniform(-.12,.12); a_=r.normal(0,.35) if kind=='g' else 0; W_,L_=dict(g=(24,62),r=(40,40),d=(15,15))[kind]; W_*=r.uniform(.8,1.15); L_*=r.uniform(.8,1.15); b_=dict(g=(98,112,52),r=(158,58,34),d=(84,38,40))[kind]
        for ox in (-512,0,512):
            for oy in (-512,0,512):
                if not(-90<X_+ox<602 and -90<Y_+oy<602): continue
                cc.save(); cc.translate(X_+ox,Y_+oy); cc.rotate(a_); cc.scale(W_,L_); g=cairo.RadialGradient(-.35,-.35,.1,0,0,1.05); [g.add_color_stop_rgb(t,*[min(1,q/255*v*m) for q in b_]) for t,m in((0,1.45),(.45,1.0),(1,.42))]; cc.set_source(g); cc.arc(0,0,1,0,6.3); cc.fill(); cc.restore()
                if kind=='g': [ (cc.set_source_rgba(.16,.2,.08,.5),cc.arc(X_+ox+float(r.uniform(-.6,.6))*W_,Y_+oy+float(r.uniform(-.8,.8))*L_,2.4,0,6.3),cc.fill()) for _ in range(9)]
    co,_=G.arr(sf); co=np.asarray(co,np.float32); co=co/255 if co.max()>2 else co; x=np.mgrid[0:N,0:N][1]/N; hl=.26*np.exp(-((x-.27)/.035)**2)+.10*np.exp(-((x-.70)/.02)**2); return S.weather(np.clip(co+hl[...,None],0,1),s+3,.35,.1,0)*grain(s,.015)
def home():
    """быт: эмаль, ткани, половик, занавеска, фото, часы, календарь, книги, плакаты, банки"""
    y,x=np.mgrid[0:N,0:N].astype(np.float32); w('enamel',paint((184,182,170),131,.17)); w('cloth_red',burlap((112,54,46),132)); w('cloth_blue',burlap((70,82,98),133)); w('cloth_white',burlap((168,164,148),134)); w('straw',burlap((146,124,76),135)*(1+.16*np.sin(y/N*2*np.pi*22))[...,None]); w('iron',ironp(136)); w('leather',leatherp(137))
    b=burlap((150,146,132),138); q=np.zeros((N,N,3),np.float32)+1; C=[(120,52,44),(168,160,136),(66,78,92),(150,120,70),(84,92,64),(168,160,136),(46,44,42)]; r=rng(139); k=0
    while k<N: h=int(r.integers(9,30)); q[k:k+h]=col(*C[int(r.integers(len(C)))])/col(150,146,132); k+=h
    w('rug',b*q); st=(np.sin(x/N*2*np.pi*14)>.55)[...,None]; w('mattress',np.where(st,burlap((92,100,116),140),burlap((158,150,132),141))*(1-.38*sm(.55,1.3,fft(142,2.2,2,24)))[...,None])
    d=np.zeros((N,N),np.float32); r=rng(143)
    for cx in range(8):
        for cy in range(8): X_,Y_=(cx+.5+.5*(cy%2))*64%N,(cy+.5)*64; dd=np.hypot((x-X_+N/2)%N-N/2,y-Y_); d=np.maximum(d,np.where(dd<9,1,0)+np.where(np.abs(dd-15)<3.4,.6,0))
    tear=sm(.0,.12,(1-y/N)-.10-.16*norm(fft(144,1.6,3,40))[256:257].repeat(N,0)); hole=sm(-1.75,-1.45,fft(145,1.7,3,30)); w('curtain',burlap((166,158,136),146)*(1-.32*d[...,None]*np.array([.4,1,1.1]))*(1-.25*(.5+.5*np.cos(x/N*2*np.pi*7)))[...,None],tear*hole,thr=.5)
    def draw(n,f,base=(172,164,142),k_=1,wear=.34):
        sf,cc=G.ctx(512,512); cc.set_source_rgb(*[v/255 for v in base]); cc.paint(); f(cc); co,a=G.arr(sf); co=np.asarray(co,np.float32); co=co/255 if co.max()>2 else co; w(n,np.clip(co*(1+.10*fft(150+len(n),1.4,4,120))[...,None]*(1-wear*sm(.8,1.9,fft(151+len(n),2,1.5,30)))[...,None],0,1))
    def txt(cc,t,X_,Y_,s_,c=(.12,.11,.10),bold=1): cc.select_font_face('DejaVu Sans Condensed',0,bold); cc.set_font_size(s_); e=cc.text_extents(t); s_*=min(1,430/max(1,e[2])); cc.set_font_size(s_); e=cc.text_extents(t); cc.set_source_rgb(*c); cc.move_to(X_-e[2]/2-e[0],Y_); cc.show_text(t)
    def ph(cc):                                                               # четыре карточки: пара, мужчина, женщина с ребёнком, солдат — лица размыты временем
        def person(X_,Y_,k,hair,coat,hat=0,long_=0):
            def blob(px,py,rx,ry,c,hl=1.25,dk=.6,a=1): cc.save(); cc.translate(X_+px*k,Y_+py*k); cc.scale(rx*k,ry*k); g=cairo.RadialGradient(-.3,-.35,.05,0,0,1); [g.add_color_stop_rgba(t,*[min(1,v*m) for v in c],a) for t,m in((0,hl),(.55,1),(1,dk))]; cc.set_source(g); cc.arc(0,0,1,0,6.3); cc.fill(); cc.restore()
            sk=(.62,.54,.43); long_ and blob(0,8,35,52,hair,1.3,.6); blob(0,112,64,62,coat,1.25,.55); blob(0,44,13,24,sk,1,.6); cc.set_source_rgb(*[v*1.7 for v in coat]); cc.move_to(X_-15*k,Y_+54*k); cc.line_to(X_,Y_+84*k); cc.line_to(X_+15*k,Y_+54*k); cc.close_path(); cc.fill(); blob(0,6,26,34,sk,1.28,.66); blob(0,-22,29,18,hair,1.4,.6); blob(-25,0,6,20,hair,1,.8); blob(25,0,6,20,hair,1,.8)
            [blob(s_*10,3,5.5,3.4,(.20,.16,.12),1,1,.85) for s_ in(-1,1)]; [blob(s_*10,-4,8,1.7,(.24,.19,.14),1,1,.7) for s_ in(-1,1)]; blob(2.5,13,3.2,7,(.42,.35,.27),1.3,.9,.45); blob(0,24,8,2.3,(.36,.24,.20),1,1,.85); blob(0,30,10,3,(.45,.38,.30),1,1,.4)
            if hat: cc.set_source_rgb(.20,.19,.15); cc.move_to(X_-34*k,Y_-16*k); cc.curve_to(X_-36*k,Y_-52*k,X_+36*k,Y_-52*k,X_+34*k,Y_-16*k); cc.close_path(); cc.fill(); cc.set_source_rgb(.12,.11,.09); cc.rectangle(X_-34*k,Y_-22*k,68*k,8*k); cc.fill(); blob(0,-30,5,5,(.5,.4,.28))
        for i in range(4):
            X_,Y_=(i%2)*256,(i//2)*256; cc.save(); cc.rectangle(X_+10,Y_+10,236,236); cc.set_source_rgb(.74,.70,.60); cc.fill(); cc.rectangle(X_+20,Y_+20,216,216); cc.clip(); g=cairo.RadialGradient(X_+128,Y_+110,20,X_+128,Y_+128,170); g.add_color_stop_rgb(0,.60,.55,.45); g.add_color_stop_rgb(1,.30,.27,.21); cc.set_source(g); cc.paint()
            if i==0: person(X_+84,Y_+112,.86,(.16,.13,.10),(.20,.18,.15)); person(X_+172,Y_+122,.80,(.24,.18,.12),(.42,.38,.31),0,1)
            elif i==1: person(X_+128,Y_+108,1.05,(.17,.14,.11),(.24,.22,.18))
            elif i==2: person(X_+110,Y_+104,.92,(.20,.15,.11),(.36,.31,.25),0,1); person(X_+182,Y_+166,.58,(.34,.27,.18),(.50,.46,.38))
            else: person(X_+128,Y_+116,1.0,(.16,.13,.10),(.27,.27,.20),1)
            cc.restore()
    draw('photo',ph,(92,82,66))
    def clock(cc):
        cc.set_source_rgb(.30,.20,.12); cc.paint(); cc.set_source_rgb(.72,.68,.56); cc.arc(256,256,216,0,6.3); cc.fill()
        for i in range(12): a=i*math.pi/6-math.pi/2+math.pi/6; txt(cc,str(i+1),256+172*math.cos(a),256+172*math.sin(a)+20,56)
        for a,L,wd in((-2.5,104,15),(1.9,158,10)): cc.set_line_width(wd); cc.set_source_rgb(.1,.09,.08); cc.move_to(256,256); cc.line_to(256+L*math.cos(a),256+L*math.sin(a)); cc.stroke()
    draw('clock',clock)
    def cal(cc): cc.set_source_rgb(.45,.14,.11); cc.rectangle(0,0,512,96); cc.fill(); txt(cc,'1986',256,74,72,(.8,.76,.66)); txt(cc,'26',256,350,260,(.42,.12,.10)); txt(cc,'АПРЕЛЬ',256,424,70); txt(cc,'СУББОТА',256,484,46)
    draw('calendar',cal)
    def books(cc):
        r=rng(161); X_=0
        while X_<512: b_=float(r.uniform(22,54)); c=[(.40,.17,.13),(.20,.26,.33),(.25,.30,.19),(.50,.42,.28),(.17,.15,.14),(.46,.34,.18)][int(r.integers(6))]; cc.set_source_rgb(*c); cc.rectangle(X_,0,b_-2,512); cc.fill(); cc.set_source_rgb(*[min(1,v*1.9) for v in c]); [(cc.rectangle(X_+5,h_,b_-12,9),cc.fill()) for h_ in(70,96,390)]; X_+=b_
    draw('books',books,(30,26,22),wear=.2)
    for n,L_,c,bg in(('poster_1',('СОБЛЮДАЙ','ТЕХНИКУ','БЕЗОПАС-','НОСТИ!'),(.45,.12,.09),(170,160,134)),('poster_2',('УХОДЯ,','ГАСИ','СВЕТ!'),(.13,.20,.28),(168,162,140)),('poster_3',('ХЛЕБ —','ВСЕМУ','ГОЛОВА'),(.42,.30,.10),(172,162,132))):
        def f(cc,L_=L_,c=c,n=n):
            cc.set_source_rgb(*c); cc.rectangle(0,0,512,512); cc.set_line_width(34); cc.stroke(); cc.rectangle(0,330 if len(L_)==3 else 392,512,190); cc.fill(); [txt(cc,t,256,96+i*(82 if len(L_)==4 else 94),min(84,430/max(6,len(t))*1.55),c) for i,t in enumerate(L_)]
            cc.set_source_rgb(.72,.67,.55)
            L1,D1,F1=(.76,.71,.59),tuple(v*.55 for v in c),(.62,.50,.38)
            def el(px,py,rx,ry,q,a0=0,a1=6.3): cc.new_path(); cc.save(); cc.translate(px,py); cc.scale(rx,ry); cc.arc(0,0,1,a0,a1); cc.restore(); cc.set_source_rgb(*q); cc.fill()
            def poly(P,q): cc.new_path(); cc.move_to(*P[0]); [cc.line_to(*p) for p in P[1:]]; cc.close_path(); cc.set_source_rgb(*q); cc.fill()
            if n=='poster_1':                                                 # рабочий в каске и ладонь «стой»
                poly([(70,512),(84,478),(136,462),(196,462),(250,480),(264,512)],D1); poly([(146,440),(188,440),(184,474),(150,474)],F1); el(167,440,30,36,F1); el(152,438,3.5,4,(.12,.1,.08)); el(180,438,3.5,4,(.12,.1,.08)); poly([(154,458),(180,458),(178,461),(156,461)],(.3,.16,.12)); el(167,424,42,34,L1,math.pi,0); cc.rectangle(118,421,98,8); cc.set_source_rgb(*L1); cc.fill(); cc.rectangle(161,391,12,30); cc.set_source_rgb(*c); cc.fill()
                poly([(322,512),(318,470),(330,452),(372,452),(384,470),(380,512)],F1); [poly([(326+k*15,456),(326+k*15,408-(k in(1,2))*10),(338+k*15,408-(k in(1,2))*10),(338+k*15,456)],F1) for k in range(4)]; poly([(326,486),(298,454),(308,444),(334,462)],F1); [(cc.set_source_rgb(*D1),cc.set_line_width(2.5),cc.move_to(339.5+k*15,456),cc.line_to(339.5+k*15,416),cc.stroke()) for k in range(3)]
            elif n=='poster_2':                                               # лампа с лучами, рука и выключатель
                [(cc.set_source_rgb(*L1),cc.set_line_width(7),cc.move_to(170+math.cos(a_)*74,418+math.sin(a_)*66),cc.line_to(170+math.cos(a_)*(104 if j%2 else 92),418+math.sin(a_)*(94 if j%2 else 82)),cc.stroke()) for j,a_ in enumerate(np.linspace(-3.0,-.14,9))]; el(170,420,48,50,(.86,.78,.52)); poly([(140,452),(200,452),(190,478),(150,478)],(.86,.78,.52)); [cc.rectangle(150,480+j*8,40,5) for j in range(4)]; cc.set_source_rgb(.45,.42,.36); cc.fill(); cc.set_source_rgb(.55,.30,.10); cc.set_line_width(3); cc.move_to(156,476); cc.line_to(152,424); [cc.line_to(158+j*8,414 if j%2 else 428) for j in range(4)]; cc.line_to(188,424); cc.line_to(184,476); cc.stroke()
                cc.rectangle(330,372,86,110); cc.set_source_rgb(*L1); cc.fill(); cc.rectangle(354,398,38,58); cc.set_source_rgb(*D1); cc.fill(); cc.rectangle(358,430,30,22); cc.set_source_rgb(*L1); cc.fill(); poly([(512,512),(512,440),(440,430),(396,440),(388,450),(400,458),(440,456),(424,480),(440,512)],F1)
            else:                                                             # каравай и колосья
                el(256,512,150,104,(.46,.28,.12),math.pi,0); el(250,508,134,88,(.62,.40,.18),math.pi,0); [(cc.set_source_rgb(.80,.62,.34),cc.set_line_width(9),cc.move_to(190+j*46,446-(j==1)*12-(j==2)*6),cc.line_to(214+j*46,496),cc.stroke()) for j in range(4)]
                for sg_ in(-1,1):
                    for j in range(3):
                        cc.save(); cc.translate(256+sg_*(168+j*34),512); cc.rotate(sg_*(.05+j*.14)); cc.set_source_rgb(*L1); cc.set_line_width(4); cc.move_to(0,0); cc.line_to(0,-128+j*12); cc.stroke()
                        for t in range(7):
                            for q_ in(-1,1): cc.save(); cc.translate(q_*7,-62+j*10-t*11); cc.rotate(q_*.5); cc.scale(5,11); cc.arc(0,0,1,0,6.3); cc.restore(); cc.fill()
                        cc.restore()
        draw(n,f,bg)
    def sg(cc): cc.set_source_rgb(.12,.12,.12); cc.set_line_width(16); cc.rectangle(14,150,484,212); cc.stroke(); txt(cc,'ГЛИНИЩЕ',256,284,98)
    draw('sign_village',sg,(176,174,164))
    w('china',np.clip(S.weather(fill(col(206,204,192)),180,.16,.03,0),0,1)); y2=(y/N)
    w('china_blue',np.clip(np.where((np.abs(y2-.16)<.05)[...,None]|((np.hypot((x%64)-32,(y%128)-84)<13)[...,None]),col(52,74,112),col(204,202,190))*(1+.05*fft(181,1.4,4,100))[...,None],0,1))
    def cork(cc):
        r=rng(182); [ (cc.save(),cc.translate(float(r.uniform(60,450)),float(r.uniform(60,450))),cc.rotate(float(r.normal(0,.12))),cc.set_source_rgb(*[v*float(r.uniform(.8,1)) for v in (.80,.76,.64)]),cc.rectangle(-46,-60,92,120),cc.fill(),cc.set_source_rgb(.3,.28,.25),[(cc.rectangle(-36,-44+k*15,72*float(r.uniform(.5,1)),4),cc.fill()) for k in range(6)],cc.set_source_rgb(.55,.12,.1),cc.arc(0,-54,5,0,6.3),cc.fill(),cc.restore()) for _ in range(13)]
    draw('notice',cork,(126,96,62))
    def bp(cc):
        cc.set_source_rgb(.62,.70,.76); cc.set_line_width(3)
        for r_ in((40,40,430,430),(80,90,170,120),(80,260,120,150),(300,90,130,200),(250,330,190,80)): cc.rectangle(*r_); cc.stroke()
        for a,b,c_ in((365,190,44),(140,150,30),(345,370,24)): cc.arc(a,b,c_,0,6.3); cc.stroke()
        [ (cc.move_to(60+k*38,455),cc.line_to(60+k*38,468),cc.stroke()) for k in range(11)]
    draw('drawing',bp,(46,66,92))
    def jr(cc): cc.set_source_rgb(.45,.5,.6); cc.set_line_width(2); [(cc.move_to(20,50+k*22),cc.line_to(492,50+k*22),cc.stroke()) for k in range(20)]; r=rng(183); cc.set_source_rgb(.14,.16,.32); cc.set_line_width(4); [ [ (cc.move_to(30+j*52,46+k*22),cc.curve_to(40+j*52,30+k*22,52+j*52,56+k*22,68+j*52,42+k*22),cc.stroke()) for j in range(int(r.integers(4,9)))] for k in range(13)]; cc.set_source_rgb(.25,.2,.18); cc.rectangle(252,0,8,512); cc.fill()
    draw('journal',jr,(186,180,158),wear=.2)
    def sc(cc): cc.set_source_rgb(.10,.42,.22); cc.set_line_width(3); [(cc.move_to(k*64,0),cc.line_to(k*64,512),cc.stroke(),cc.move_to(0,k*64),cc.line_to(512,k*64),cc.stroke()) for k in range(9)]; cc.set_source_rgb(.45,1,.6); cc.set_line_width(12); [cc.line_to(t*5.12,256-130*math.sin(t*.19)*math.exp(-t*.012)) for t in range(101)]; cc.stroke()
    draw('scope',sc,(16,34,24),wear=0)
    def dl(cc): cc.set_source_rgb(.62,.6,.54); cc.arc(256,256,200,0,6.3); cc.fill(); [ (cc.set_source_rgb(.08,.08,.08),cc.arc(256+140*math.cos(a),256+140*math.sin(a),30,0,6.3),cc.fill()) for a in [i*.52-1.2 for i in range(10)]]; cc.set_source_rgb(.2,.2,.2); cc.arc(256,256,70,0,6.3); cc.fill()
    draw('dial',dl,(24,24,26),wear=.1)
    w('jar_green',jarp(170,'g',(66,72,34))); w('jar_red',jarp(171,'r',(88,34,20))); w('jar_dark',jarp(172,'d',(44,22,24)))
if __name__=='__main__':
    if sys.argv[1:]==['story']: story(); sys.exit()
    if sys.argv[1:]==['home']: home(); sys.exit()
    story(); home()
    w('burlap',burlap((150,132,100),1)); w('burlap_olive',burlap((104,104,74),2)); w('burlap_gray',burlap((130,126,114),3)); w('sand',S.T['minecraft/sand'](5))
    w('concrete',S.concrete(11,(140,138,130),pits=.8,crk=.4)); w('aggregate',aggr(12)); w('brick',S.weather(fill(col(134,78,60))*(1+.12*fft(13,1.4,8,256)+.05*fft(14,.4,60,256))[...,None]*shade(.8*fft(15,1.2,10,200),.35)[...,None],16,.6,.1,.08)); w('mortar',S.raw(17))
    w('rust',rusty(21)); w('paint_blue',paint((66,84,98),22,.24)); w('paint_green',paint((78,88,64),23,.20)); w('paint_red',paint((112,50,40),24,.26)); w('paint_gray',paint((118,120,116),25,.28)); w('paint_yellow',paint((150,122,62),26,.28)); w('zinc',S.tin(27,(124,128,126),.42,True,1))
    w('rubber',rubber(31)); w('wood',S.planks(41,(122,100,72),rows=1,knots=9,grey=.42,gap=.01,under='raw',nojoint=True)); w('wood_dark',S.planks(42,(82,64,46),rows=1,knots=9,grey=.25,gap=.01,under='raw',nojoint=True)); w('bark',bark(43)); G.O_=O; w('endgrain',G.end_raw((136,110,76),44))
    w('cardboard',cardboard(51)); w('plastic_black',plastic((34,35,36),52)); w('plastic_blue',plastic((58,78,92),53)); w('glass_green',glassb((52,72,44),54)); w('glass_brown',glassb((84,54,30),55)); w('tin_can',S.tin(56,(132,130,122),.38,True,1)); w('label',S.weather(fill(col(142,120,84))*(1+.08*fft(57,2,2,40))[...,None],58,.7,.4,0))
    w('paper',*papers(61),thr=.5); w('leaves',*leavesp(62),thr=.5); w('grit',*gritp(63,[(118,114,106),(98,94,88),(136,130,118),(84,80,74)]),thr=.5); w('grit_brick',*gritp(64,[(128,74,56),(108,60,46),(140,132,120),(116,110,100)]),thr=.5); w('ash',*ash(65),thr=.5); w('char',S.weather(fill(col(36,33,31))*(1+.25*fft(66,1.2,8,200))[...,None]*shade(1.8*fft(67,1.4,8,120),.5)[...,None],68,.3,0,0))
    decals()
