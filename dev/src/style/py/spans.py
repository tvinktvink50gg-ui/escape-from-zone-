import sys,os; sys.path.insert(0,os.path.dirname(__file__))
from lib import *
import lib
from statistics import NormalDist
def VARS(): return 1
OUT=os.path.dirname(os.path.abspath(__file__))+'/../res/stylepack/assets/stalstyle/textures/span/'
T={}
def tex(*names):
    def d(f): 
        for n in names: T[n]=f
        return f
    return d
# ---------- кирпич
def brickmap(rows,colsn,seed,mort=2.2,jit=.8,round_=2.5):
    r=rng(seed); H=N/rows; W=N/colsn; y,x=np.mgrid[0:N,0:N].astype(np.float32)
    x=x+1.0*fft(seed+1,2,4,60); y=y+.9*fft(seed+2,2,4,60)
    ro=np.floor(y/H).astype(int)%rows; off=(ro%2)*.5*W; xx=(x-off)%N; co=np.floor(xx/W).astype(int)%colsn; id_=ro*colsn+co
    jx=r.normal(0,jit,rows*colsn)[id_]; jy=r.normal(0,jit*.6,rows*colsn)[id_]
    dx=np.minimum((xx%W)+jx,W-(xx%W)-jx); dy=np.minimum((y%H)+jy,H-(y%H)-jy)
    q=np.minimum(dx,dy)-mort; cn=np.clip(round_-q,0,None); e=np.where((dx-mort<round_)&(dy-mort<round_),round_-np.hypot(np.clip(round_-(dx-mort),0,None),np.clip(round_-(dy-mort),0,None)),q)
    return e,id_,rows*colsn
def bricks(seed,pal,mortar,rows=16,colsn=8,dirt=.4,st=.35,moss=.15,h=1.7,ruin=.12,crk=.2):
    r=rng(seed); e,i,n=brickmap(rows,colsn,seed)
    m=sm(-.6,1.0,e+.5*fft(seed+3,1.2,20,200)); P=np.array(pal,np.float32)/255
    c=P[r.integers(0,len(P),n)][i]*(r.normal(1,.09,n)[i])[...,None]
    c=c*(1+.08*fft(seed+4,1.6,6,200)+.028*fft(seed+5,.5,50,256))[...,None]
    pits=sm(1.7,2.5,fft(seed+6,.9,24,120)); c=c*(1-.34*pits)[...,None]
    gone=(r.random(n)<ruin)[i]*sm(-.2,.6,fft(seed+8,2,3,40)); 
    mo=fill(col(*mortar))*(1+.13*fft(seed+7,.8,20,256))[...,None]
    c=mix(mo,c,m); H=m*h*(1-.9*gone)+.35*fft(seed+9,1.4,10,200)*m-.6*pits
    c=mix(c,c*.72,gone); c=c*shade(H*2.0,.34)[...,None]*cav(H,3,.16)[...,None]
    return weather(c,seed+20,dirt,st,moss,crk)*grain(seed)
@tex('minecraft/bricks')
def _(s): return bricks(s,[(126,74,58),(114,65,51),(135,85,68),(106,60,49),(121,79,65),(94,57,48)],(140,134,122))
@tex('stalhouse/brick_silicate')
def _(s): return bricks(s,[(176,172,160),(166,162,150),(184,180,170),(156,152,142)],(128,124,114),dirt=.5,st=.5,moss=.12)
# ---------- бетон, штукатурка
def concrete(s,base,board=None,rough=1.0,pits=.5,dirt=.4,st=.4,moss=.12,crk=.5,var=.07,joints=None):
    c=fill(col(*base))*(1+var*fft(s,2.6,1,60)+.035*fft(s+1,1,16,256))[...,None]
    H=rough*(.5*fft(s+2,2,4,120)+.18*fft(s+3,.5,60,256)); p=sm(1.9,2.6,fft(s+4,1.2,24,110))*pits; H=H-2.2*p; c=c*(1-.4*p)[...,None]
    if board:
        y=np.mgrid[0:N,0:N][0]; h=N/board; k=(y//h).astype(int); r=rng(s+5); c=c*(r.normal(1,.03,board)[k])[...,None]; g=np.minimum(y%h,h-y%h); H=H-1.2*np.exp(-(g/1.2)**2)
    if joints:
        y,x=np.mgrid[0:N,0:N].astype(np.float32); jw,jh=joints; W=N/jw;h=N/jh; ro=(y//h).astype(int); xx=(x+(ro%2)*W/2)%N
        g=np.minimum(np.minimum(xx%W,W-xx%W),np.minimum(y%h,h-y%h))+.6*fft(s+8,1.6,8,80); j=np.exp(-(np.clip(g-1.2,0,None)/1.8)**2); id_=ro*jw+(xx//W).astype(int); c=c*(rng(s+9).normal(1,.045,jw*jh)[id_%(jw*jh)])[...,None]
        H=H-3.2*j; c=c*(1-.38*j)[...,None]
    c=c*shade(H,.30)[...,None]
    return weather(c,s+20,dirt,st,moss,crk)*grain(s,.025)
def peel(s,top,under,amt=.35,scale=2.4,edge=2.4,H0=1.0):
    """верхний слой отвалился пятнами: under видно под top"""
    m=fft(s,scale,1.5,90); t=NormalDist().inv_cdf(1-amt)*(m.std() if VARS()==0 else 1); a=sm(t-.05,t+.05,m)     # 1 = дыра
    a2=blur(a,1.0); H=(1-a2)*edge; c=mix(top,under,a); sh=np.clip(blur(np.roll(1-a,(3,2),(0,1)),1.6)-(1-a),0,1); c=c*(1-.45*sh*a)[...,None]
    rim=np.clip(blur(a,4)-a,0,1)*(1-a); c=mix(c,c*col(190,178,150)*1.05,rim*1.2); return c*shade(H*H0,.42)[...,None],a
def plaster(s,base,u,amt,dirt=.45,st=.55,moss=.14,crk=.6):
    top=concrete(s+1,base,rough=.45,pits=.1,dirt=0,st=0,moss=0,crk=0,var=.045); c,a=peel(s+2,top,u,amt,2.9)
    return weather(c,s+30,dirt,st,moss,crk*.8)*grain(s,.02)
def raw(s): return concrete(s,(134,126,110),pits=.8,dirt=.2,st=0,moss=0,crk=0,var=.09)
def lath(s):
    y,x=np.mgrid[0:N,0:N].astype(np.float32); u=(x+y)%32; w=(x-y)%32
    a=sm(1,3,np.minimum(u,14-u)); b=sm(1,3,np.minimum(w,14-w)); wood=fill(col(112,88,62))*(1+.12*fft(s,1.5,6,200))[...,None]
    c=fill(col(74,66,54)); c=mix(c,wood*.75,b); c=mix(c,wood,a); return c*shade(a*2+b,.3)[...,None]
@tex('minecraft/white_concrete',)
def _(s): return plaster(s,(176,173,162),raw(s+3),.05)
@tex('minecraft/light_gray_concrete')
def _(s): return concrete(s,(142,140,132),board=8)
@tex('minecraft/gray_concrete')
def _(s): return concrete(s,(98,98,94),crk=.6)
@tex('minecraft/smooth_stone',)
def _(s): return concrete(s,(136,134,126),pits=.8)
@tex('minecraft/andesite')
def _(s): return concrete(s,(122,121,116),pits=1,var=.11)
@tex('minecraft/stone')
def _(s):
    a=stones(s,5,[(112,110,104),(104,102,97),(118,115,107)],(92,90,84),2.2,16,.2,.3); return a*(1+.06*fft(s+77,1.8,4,90))[...,None]
@tex('minecraft/deepslate')
def _(s): return stones(s,5,[(74,74,73),(68,68,68),(82,80,77)],(56,56,54),2.2,16,.08,.3)
@tex('minecraft/sand')
def _(s):
    H=1.2*fft(s,2.2,3,40)+.35*fft(s+1,.5,60,256); return weather(fill(col(158,142,108))*(1+.05*fft(s+2,2.4,1,40)+.05*fft(s+3,.3,80,256))[...,None]*shade(H,.3)[...,None],s+20,.35,0,.04)*grain(s,.03)
@tex('minecraft/polished_deepslate')
def _(s): return concrete(s,(78,78,76),joints=(4,4),moss=.05)
@tex('minecraft/stone_bricks')
def _(s): return concrete(s,(126,124,116),joints=(4,8),pits=.8,moss=.3)
@tex('minecraft/cracked_stone_bricks')
def _(s): return concrete(s,(118,116,108),joints=(4,8),pits=1.0,moss=.25,crk=1.0)
@tex('minecraft/red_concrete')
def _(s): return plaster(s,(116,62,54),raw(s+3),.16)
@tex('minecraft/yellow_concrete')
def _(s): return plaster(s,(158,140,92),raw(s+3),.14)
@tex('stalhouse/plaster_white')
def _(s): return plaster(s,(180,176,164),raw(s+3),.10)
@tex('stalhouse/plaster_yellow')
def _(s): return plaster(s,(166,146,96),raw(s+3),.12)
@tex('stalhouse/plaster_peel')
def _(s): return plaster(s,(172,168,156),lath(s+3),.15)
@tex('stalhouse/plaster_brick')
def _(s): return plaster(s,(172,168,156),bricks(s+3,[(130,70,54),(118,62,48),(140,82,64),(108,58,46)],(134,128,116),dirt=.1,st=0,moss=0,crk=0),.38)
# ---------- камень фундамента, щебень, асфальт, грунт
def stones(s,n,pal,mort,jw=4.0,h=5,moss=.25,dirt=.35):
    d1,d2,i=worley(n,s,.85,warp=5); e=(d2-d1); m=sm(jw*.35,jw*1.2,e+.8*fft(s+1,1.4,10,120)); r=rng(s+2)
    P=np.array(pal,np.float32)/255; c=P[r.integers(0,len(P),n*n)][i]*(r.normal(1,.10,n*n)[i])[...,None]*(1+.10*fft(s+3,1.6,6,256))[...,None]
    dome=np.sqrt(np.clip(e/(N/n),0,1)); H=m*(dome*h)+.5*fft(s+4,1.6,8,200)*m; c=mix(fill(col(*mort))*(1+.12*fft(s+5,.7,20,256))[...,None],c,m)
    return weather(c*shade(H*1.6,.30)[...,None]*cav(H,5,.09)[...,None],s+20,dirt,.2,moss)*grain(s)
@tex('minecraft/cobblestone')
def _(s): return stones(s,9,[(118,114,106),(104,100,94),(128,122,110),(110,102,90),(96,94,90)],(112,106,94),9,8)
@tex('minecraft/gravel')
def _(s):
    c=stones(s,40,[(112,108,100),(98,94,88),(124,118,108),(104,96,84),(134,130,122)],(66,60,50),2.2,4,.06,.25); return c
def asphalt(s,base=(84,83,80)):
    d1,d2,i=worley(110,s,1,warp=0); r=rng(s); c=fill(col(*base))*(1+.07*fft(s+1,2.4,1,40))[...,None]
    pr=r.random(110*110); st=(pr>.72)[i]*sm(2.0,1.2,d1); c=c*(1+st*(r.normal(.16,.16,110*110)[i]))[...,None]; H=st*.9+.25*fft(s+2,.4,60,256)
    c=c*shade(H,.3)[...,None]; k=cracks(4,s+9,1.8,14,.5); c=c*(1-.55*np.clip(k*1.3,0,1))[...,None]
    pm=sm(1.0,1.15,fft(s+12,2.6,1,20)); c=mix(c,c*.80,pm); return weather(c,s+20,.45,0,.1)*grain(s,.03)
@tex('minecraft/gray_concrete_powder')
def _(s): return asphalt(s)
# ---------- дерево
def planks(s,base,rows=16,horiz=True,var=.10,gap=1.3,knots=26,grey=.35,dirt=.35,st=.12,moss=.05,ln=2,wear=.0,under=None,nojoint=False):
    """доски вдоль x"""
    r=rng(s); y,x=np.mgrid[0:N,0:N].astype(np.float32); H=N/rows; ro=(y//H).astype(int)%rows; jo=r.integers(0,N,(rows,ln)); 
    seg=np.zeros((N,N),int); jd=np.full((N,N),1e3,np.float32)
    for k in range(ln):
        o=jo[ro,k]; d=np.abs((x-o+N/2)%N-N/2); jd=np.minimum(jd,d); 
    a=np.sort(jo,1); seg=((x>=a[ro,0]).astype(int)+(x>=a[ro,1]).astype(int))%2 if ln==2 else 0
    id_=ro*2+seg; n=rows*2; g=fft(s+1,1.1,3,256,ax=14,ay=1.0); g2=fft(s+2,1.6,1,60,ax=6,ay=1)
    sh=r.integers(0,N,n)[id_]; X=((x+sh)%N).astype(int); G=g[y.astype(int),X]; G2=g2[y.astype(int),X]
    c=fill(col(*base))*(r.normal(1,var,n)[id_])[...,None]; gr=col(128,124,114); c=mix(c,fill(gr)*(r.normal(1,var*.6,n)[id_])[...,None],np.clip(grey+r.normal(0,.12,n)[id_],0,1)*1.0)
    c=c*(1+.10*G+.08*G2)[...,None]; H_=.35*G
    for _ in range(knots):
        kx,ky=r.integers(0,N),(r.integers(0,rows)+r.uniform(.3,.7))*H; dx=(x-kx+N/2)%N-N/2; dy=(y-ky+N/2)%N-N/2; rr=r.uniform(1.8,3.6); q=np.sqrt((dx/1.5)**2+dy**2)/rr
        c=c*(1-.55*np.exp(-q**2)+.13*np.exp(-((q-1.9)/.5)**2)*-1)[...,None]
    if nojoint: jd=jd*0+99; jo=jo*0-9999
    e=np.minimum(y%H,H-y%H)+.35*fft(s+4,1.6,3,90,ax=3); gapm=np.exp(-(np.clip(e-.2,0,None)/gap)**2); jm=np.exp(-(jd/1.1)**2); q=np.maximum(gapm,jm); H_=H_-3*q+1.2*np.clip(np.minimum(e,4)/4,0,1); c=c*(1-.72*q)[...,None]
    for k in range(rows):
        for o in jo[k]:
            for sx in(-4,4):
                for fy in(.25,.75):
                    nx=(o+sx)%N; ny=(k+fy)*H; q=((x-nx)**2+(y-ny)**2); c=c*(1-.7*np.exp(-q/1.6)-.18*np.exp(-((x-nx)/1.6)**2)*np.where(y>ny,np.exp(-(y-ny)/5),0))[...,None]
    ck=(fft(s+6,.7,8,200,ax=22)>2.35)*1.0; c=c*(1-.45*blur(ck.astype(np.float32),.6))[...,None]
    c=c*shade(H_,.26)[...,None]
    return c if under=='raw' else weather(c if horiz else np.transpose(c,(1,0,2)),s+20,dirt,st,moss)*grain(s,.02)
@tex('minecraft/spruce_planks')
def _(s): return planks(s,(108,84,58))
@tex('minecraft/dark_oak_planks')
def _(s): return planks(s,(74,56,40),grey=.18)
@tex('minecraft/oak_planks')
def _(s): return planks(s,(132,106,72),grey=.3)
@tex('minecraft/birch_planks')
def _(s): return planks(s,(152,138,108),grey=.35)
@tex('stalhouse/boards')
def _(s): return planks(s,(112,90,66),horiz=False,grey=.5)
def painted(s,c0,horiz,amt=.34):
    w=planks(s,(112,92,70),grey=.55,under='raw'); w=w if horiz else np.transpose(w,(1,0,2)); lum=w.mean(2,keepdims=True)
    p=fill(col(*c0))*(.35+.65*lum/lum.mean()); return weather(peel(s+2,p,w,amt,1.9,1.2)[0],s+30,.4,.2,.05)*grain(s,.02)
@tex('stalhouse/boards_blue')
def _(s): return painted(s,(84,112,134),False)
@tex('stalhouse/boards_green')
def _(s): return painted(s,(86,112,84),False)
@tex('stalhouse/floor')
def _(s): return painted(s,(112,62,44),True,.42)
def logs(s,base,grey=.3):
    """сруб: каждое бревно = 1 блок, круглое, строганое, с трещинами; волокно вдоль y (как у текстуры бревна)"""
    r=rng(s); y,x=np.mgrid[0:N,0:N].astype(np.float32); W=N/8; k=(x//W).astype(int); t=(x%W)/W*2-1
    g=fft(s+1,1.1,3,256,ax=1,ay=14); g2=fft(s+2,1.6,1,40,ax=1,ay=6); c=fill(col(*base))*(r.normal(1,.09,8)[k])[...,None]; c=mix(c,fill(col(118,112,102)),grey)
    c=c*(1+.12*g+.09*g2)[...,None]; cy=np.sqrt(np.clip(1-(t*.97)**2,0,1)); H=.35*g
    for j in range(8):
        for q in range(3):
            x0=(j+.5+r.uniform(-.28,.28))*W; y0=r.integers(0,N); L=r.uniform(50,190); wob=x0+2.0*fft(s+60+j*3+q,2,1,14)[:,0]; yy=(y-y0)%N; a=np.sin(np.clip(yy/L,0,1)*np.pi)**.6; d=np.abs(x-wob[:,None]); ck=np.exp(-(d/(.5+1.1*a))**2)*a; c=c*(1-.8*ck)[...,None]
    for _ in range(18):
        kx=(r.integers(0,8)+r.uniform(.25,.75))*W; ky=r.integers(0,N); dy=(y-ky+N/2)%N-N/2; q=np.sqrt((x-kx)**2+(dy/1.4)**2)/r.uniform(2.5,4.5); c=c*(1-.5*np.exp(-q**2)-.14*np.exp(-((q-1.8)/.4)**2))[...,None]
    c=c*(.30+.78*cy**.75)[...,None]*shade(H,.25)[...,None]
    moss=sm(.86,1,np.abs(t))*sm(.2,1.2,fft(s+9,1.5,2,60)); c=mix(c,fill(col(108,98,66))*(1+.2*fft(s+10,.5,20,256))[...,None]*.7,moss*.7)       # пакля
    return weather(c,s+20,.3,.0,.0)*grain(s,.02)
@tex('minecraft/dark_oak_log')
def _(s): return logs(s,(86,66,48),.22)
@tex('minecraft/spruce_log')
def _(s): return logs(s,(104,82,58),.32)
@tex('minecraft/oak_log')
def _(s): return logs(s,(118,98,72),.4)
# ---------- кровля
def slate(s):
    y,x=np.mgrid[0:N,0:N].astype(np.float32); per=N/32; w=.5+.5*np.cos(x/per*2*np.pi); c=fill(col(128,128,120))*(1+.05*fft(s,2.4,1,30)+.05*fft(s+1,.8,16,256))[...,None]
    sheet=((x//(N/4)).astype(int)+3*(y//(N/2)).astype(int)); c=c*(rng(s).normal(1,.05,16)[sheet%16])[...,None]
    c=c*(.62+.45*w)[...,None]; e=(y+3*w)%(N/2); c=c*(1-.55*np.exp(-(e/2.5)**2))[...,None]; ex=(x%(N/4)); c=c*(1-.35*np.exp(-(ex/1.3)**2))[...,None]
    li=sm(1.55,2.0,fft(s+4,1.0,20,120)+.7*fft(s+5,2.2,1,12)); c=mix(c,fill(col(146,134,82)),li*.6)
    ch=peel(s+6,c,fill(col(48,44,40)),.012,1.6)[0]; return weather(ch,s+20,.5,.35,.75,.5)*grain(s,.03)
T['stalhouse/slate']=slate
def tin(s,base,rust=.35,paint=False,seams=8):
    y,x=np.mgrid[0:N,0:N].astype(np.float32); per=N/(32 if not paint else seams)
    c=fill(col(*base))*(1+.05*fft(s,2.4,1,30)+.03*fft(s+1,1,10,256,ax=1,ay=5))[...,None]
    if paint: d=np.abs((x+per/2)%per-per/2); H=3*np.exp(-(d/1.6)**2)
    else: H=2.2*np.cos(x/per*2*np.pi)
    q=(y%(N/2)); H=H-2*np.exp(-(q/1.5)**2)
    m=fft(s+3,2.1,1.5,200)+.5*fft(s+4,1,20,200,ax=1,ay=3); t=NormalDist().inv_cdf(1-rust)*1.12; a=sm(t-.35,t+.5,m)
    ru=mix(fill(col(*((92,52,32) if not paint else (70,42,30)))),fill(col(*((138,82,46) if not paint else (106,66,42)))),norm(fft(s+5,1.4,6,200)))*(1+.10*fft(s+6,.5,30,256))[...,None]
    c=mix(c,ru,a)*shade(H,.26)[...,None]; c=c*(1-.4*np.exp(-(q/1.6)**2))[...,None]
    return weather(c,s+20,.35,.5,.04,0,(96,52,28))*grain(s,.02)
@tex('stalhouse/tin')
def _(s): return tin(s,(126,128,126),.45)
@tex('stalhouse/tin_red')
def _(s): return tin(s,(112,52,42),.33,True)
@tex('minecraft/waxed_exposed_cut_copper')
def _(s): return tin(s,(96,104,92),.42,True,4)
@tex('minecraft/iron_block')
def _(s): return tin(s,(120,122,118),.3,True,4)
# ---------- интерьер
def paper(s,base,ink,kind,amt=.13):
    y,x=np.mgrid[0:N,0:N].astype(np.float32); p=N/32; a=np.zeros((N,N),np.float32)
    if kind=='stripe': a=.55*(np.abs((x%p)-p/2)<2.2)+.8*(((x+p/2)%p-p/2)**2+((y+0*x)%p-p/2)**2<4.5)
    if kind=='flower':
        P=N/16; X=(x+(y//P%2)*P/2)%P-P/2; Y=y%P-P/2; r=np.hypot(X,Y); th=np.arctan2(Y,X); a=(r<4.6+2.6*np.cos(5*th))*.9*(r>1.6)+.5*((np.abs(X+.35*Y)<.8)&(Y>6)&(Y<13))
    if kind=='rhomb': X=(x%p)-p/2; Y=(y%(p*1.5))-p*.75; q=np.abs(X)/p*2+np.abs(Y)/(p*.75); a=.7*(np.abs(q-.72)<.12)+.8*(q<.2)
    c=mix(fill(col(*base)),fill(col(*ink)),blur(a.astype(np.float32),.6)); w=x%(N/8); c=c*(1-.16*np.exp(-(w/1.0)**2))[...,None]*(1+.05*fft(s,2.4,1,20))[...,None]
    u=concrete(s+4,(150,144,130),pits=.3,dirt=.2,st=0,moss=0,crk=.5); c=peel(s+5,c,u,amt,2.0,1.6)[0]; return weather(c,s+30,.5,.45,.05,0,(94,74,40))*grain(s,.02)
@tex('stalhouse/paper1')
def _(s): return paper(s,(120,134,104),(92,108,80),'stripe')
@tex('stalhouse/paper2')
def _(s): return paper(s,(168,148,112),(134,82,60),'flower')
@tex('stalhouse/paper3')
def _(s): return paper(s,(118,130,142),(92,106,122),'rhomb')
@tex('stalhouse/white_in')
def _(s): return plaster(s,(180,178,168),raw(s+3),.045,st=.3,moss=.04)
MANY={'minecraft/white_concrete','stalhouse/plaster_white','stalhouse/plaster_yellow','stalhouse/plaster_peel','minecraft/bricks','stalhouse/slate','minecraft/gray_concrete_powder','minecraft/smooth_stone','minecraft/gray_concrete','minecraft/light_gray_concrete','stalhouse/white_in'}
SEED={n:abs(hash(n))%1 for n in T}
if __name__=='__main__':
    import zlib,time; only=sys.argv[1:]
    for n,f in T.items():
        if only and not any(o in n for o in only): continue
        for v in range(3 if n in MANY else 1):
            lib.VAR=v; t=time.time(); c=f(zlib.crc32(n.encode())%90000); p=OUT+n+('_v%d'%v if v else '')+'.png'; os.makedirs(os.path.dirname(p),exist_ok=True); save(c,p); print(n,v,'%.1fs'%(time.time()-t),np.round(c.mean((0,1))*255),flush=True)
        lib.VAR=0
