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
    for n,L,c0 in (('decal_text_out',['НЕ ОТКРЫ','ВАТЬ!'],(104,28,22)),('decal_text_help',['ЕСТЬ','ЖИВЫЕ'],(150,146,134)),('decal_text_dead',['ЖИВЫХ','НЕТ'],(104,28,22)),('decal_text_in',['ОНИ','ВНУТРИ'],(34,32,30))):
        sf,cc=G.ctx(512,512); cc.select_font_face('DejaVu Sans',0,1); q=rng(len(n))
        for i,l in enumerate(L):
            fs=min(190,470/max(1,len(l))*1.42); X0=256-len(l)*fs*.355
            for ch in l:
                for t in range(2): cc.save(); cc.translate(X0+q.normal(0,2.5),215+i*170+q.normal(0,8)); cc.rotate(q.normal(0,.05)); cc.scale(.92,1.06); cc.set_font_size(fs); cc.set_source_rgb(1,1,1); cc.move_to(0,0); cc.show_text(ch); cc.restore()
                X0+=fs*.71
        _,a=G.arr(sf); a=np.clip(blur(a,2.2)*1.7-.35+.18*fft(941,1.2,6,120),0,1); dr=np.zeros_like(a); 
        for _i in range(16):
            px=q.integers(60,450); col_=np.where(a[:,px]>.6)[0]
            if len(col_): L_=int(q.uniform(20,90)); y0=int(q.choice(col_)); dr[y0:y0+L_,px-2:px+2]=np.linspace(.9,.2,L_)[:dr[y0:y0+L_].shape[0],None]
        w(n,fill(col(*c0))*(1+.10*fft(942,1.4,4,100))[...,None],np.maximum(a,blur(dr,1.0))*.9,256,1)
    w('brass',S.tin(971,(150,118,62),.18,True,1)); w('wax',S.weather(fill(col(186,178,150)),972,.3,0,0)); w('shard',*G.shards(973,512,512,.0),size=128,thr=.5)
if __name__=='__main__':
    if sys.argv[1:]==['story']: story(); sys.exit()
    story()
    w('burlap',burlap((150,132,100),1)); w('burlap_olive',burlap((104,104,74),2)); w('burlap_gray',burlap((130,126,114),3)); w('sand',S.T['minecraft/sand'](5))
    w('concrete',S.concrete(11,(140,138,130),pits=.8,crk=.4)); w('aggregate',aggr(12)); w('brick',S.weather(fill(col(134,78,60))*(1+.12*fft(13,1.4,8,256)+.05*fft(14,.4,60,256))[...,None]*shade(.8*fft(15,1.2,10,200),.35)[...,None],16,.6,.1,.08)); w('mortar',S.raw(17))
    w('rust',rusty(21)); w('paint_blue',paint((66,84,98),22,.24)); w('paint_green',paint((78,88,64),23,.20)); w('paint_red',paint((112,50,40),24,.26)); w('paint_gray',paint((118,120,116),25,.28)); w('paint_yellow',paint((150,122,62),26,.28)); w('zinc',S.tin(27,(124,128,126),.42,True,1))
    w('rubber',rubber(31)); w('wood',S.planks(41,(122,100,72),rows=1,knots=9,grey=.42,gap=.01,under='raw',nojoint=True)); w('wood_dark',S.planks(42,(82,64,46),rows=1,knots=9,grey=.25,gap=.01,under='raw',nojoint=True)); w('bark',bark(43)); G.O_=O; w('endgrain',G.end_raw((136,110,76),44))
    w('cardboard',cardboard(51)); w('plastic_black',plastic((34,35,36),52)); w('plastic_blue',plastic((58,78,92),53)); w('glass_green',glassb((52,72,44),54)); w('glass_brown',glassb((84,54,30),55)); w('tin_can',S.tin(56,(132,130,122),.38,True,1)); w('label',S.weather(fill(col(142,120,84))*(1+.08*fft(57,2,2,40))[...,None],58,.7,.4,0))
    w('paper',*papers(61),thr=.5); w('leaves',*leavesp(62),thr=.5); w('grit',*gritp(63,[(118,114,106),(98,94,88),(136,130,118),(84,80,74)]),thr=.5); w('grit_brick',*gritp(64,[(128,74,56),(108,60,46),(140,132,120),(116,110,100)]),thr=.5); w('ash',*ash(65),thr=.5); w('char',S.weather(fill(col(36,33,31))*(1+.25*fft(66,1.2,8,200))[...,None]*shade(1.8*fft(67,1.4,8,120),.5)[...,None],68,.3,0,0))
    decals()
