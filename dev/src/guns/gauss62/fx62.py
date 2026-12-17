"""Молнии «Изделия № 62»: кости с вариантами для мерцания. Координаты пушки, дуло к -z."""
import sys; sys.path[:0]=['/home/claude/tvinktvink50gg-ui/escape-from-zone-/dev/src/guns']
import numpy as np, math, cv2
from gauss_fx import Bolts, frac
AX=7.4
COILS=[(-26.0,-23.9),(-23.5,-21.1),(-20.8,-18.4),(-18.0,-15.6),(-15.2,-13.2),(-12.5,-10.1),(-9.7,-7.3)]    # 0 — у дула, 6 — у казны
def strip(W=1024,H=64):
    """полоса разряда BGRA с мягким краем: белое ядро -> голубой -> синий -> фиолетовый"""
    xs=np.arange(W); rng=np.random.default_rng(4); e=.7+.3*np.abs(np.sin(xs*2*np.pi*5/W)*np.sin(xs*2*np.pi*13/W+1))**.6; e*=.9+.1*rng.random(W)
    r=np.abs((np.arange(H)+.5)/H-.5)*2; R=np.clip(r[:,None]/e[None],0,1.2); st=[0,.16,.34,.62,1,1.21]; C=np.array([[255,255,255],[255,252,240],[255,214,150],[255,130,70],[255,80,120],[255,60,110]],float); a=[255,255,235,120,0,0]
    return np.dstack([np.interp(R,st,C[:,i]) for i in range(3)]+[np.interp(R,st,a)]).astype(np.uint8)
DEPTH=0      # 1 — игровая версия: вдвое меньше звеньев
def build(seed=62):
    rng=np.random.default_rng(seed); B=Bolts(0.02,0.98,1024,rng); b0=B.bolt; B.bolt=lambda *a,depth=5,**k:b0(*a,depth=depth-DEPTH,**k); P=lambda r,a,z:(r*math.cos(a),AX+r*math.sin(a),z)
    up=[math.pi/2,0,-math.pi/2,math.pi]
    for k,(z0,z1) in enumerate(COILS):
        for j,v in enumerate('abc'):
            b=f'arc{k}{v}_illuminated'; th=rng.uniform(0,6.28)
            for i in range(3):                                            # фарфор -> фарфор поверх обмотки
                a0=th+i*2.1+rng.uniform(-.4,.4); a1=a0+rng.uniform(-1.1,1.1); am=(a0+a1)/2
                B.bolt(b,P(1.2,a0,z0),P(1.2,a1,z1),w=rng.uniform(.09,.15),rough=.2,bulge=np.array([math.cos(am),math.sin(am),0])*rng.uniform(.2,.5),branches=2)
            a=rng.choice(up)+rng.uniform(-.5,.5); B.bolt(b,P(1.15,a,rng.choice([z0,z1])),P(1.55,round(a/(math.pi/2))*math.pi/2,rng.uniform(z0,z1)),w=.08,rough=.35,branches=1)   # на раму
            if k<6:                                                        # перескок на соседнюю катушку
                a=rng.uniform(0,6.28); B.bolt(b,P(1.2,a,z1),P(1.2,a+.5,COILS[k+1][0]),w=.11,rough=.35,bulge=np.array([math.cos(a),math.sin(a),0])*.3,branches=1)
        for i in range(3):                                                 # кольца накала вокруг обмотки
            z=z0+(z1-z0)*(i+.5)/3; a=np.linspace(0,2*math.pi,25 if not DEPTH else 17); B.ribbon(f'ring{k}_illuminated',np.array([P(1.12,q,z) for q in a]),.05,.05)
    for v in 'abc':
        for i in range(9):                                                 # корона на дуле
            a=i*6.283/9+rng.uniform(-.3,.3); L=rng.uniform(1.3,3.2); B.bolt(f'muzzlefx{v}_illuminated',P(.28,a,-28.4),P(L*.75,a+rng.uniform(-.5,.5),-28.7-L),w=.15,rough=.3,branches=2)
        for i in range(4):
            a=i*1.571+rng.uniform(-.4,.4); B.bolt(f'muzzlefx{v}_illuminated',P(1.5,a,-26.8),P(.72,a+.8,-28.2),w=.1,rough=.25,bulge=np.array([math.cos(a+.4),math.sin(a+.4),0])*.4,branches=1)
    for j in range(3):                                                     # сгусток: ядро, спираль, хвосты
        B.ribbon('boltfx_illuminated',frac((0,AX,-28.6),(0,AX,-36),rng,.02,4),.5,.06)
    for h in (0,math.pi):
        t=np.linspace(0,1,60); B.ribbon('boltfx_illuminated',np.array([P(.75*(1-.7*q),h+q*15,-29.2-6.5*q) for q in t])+rng.normal(0,.04,(60,3)),.13,.05)
    B.bolt('railfx_illuminated',(0,AX,-6.2),(0,AX,-28.8),w=.2,rough=.03,depth=6,branches=0)
    for a in up: B.bolt('railfx_illuminated',P(1.62,a,-6.2),P(1.6,a+.2,-27),w=.12,rough=.06,depth=6,branches=3)
    out={}
    for b,cs in B.ch.items(): out[b]=np.concatenate([np.c_[p,u,n][i] for p,n,u,i in cs])
    return out
FPS=30; DUR=2.2; T1=1.15
def vis(name,t):
    """пробная раскадровка: заряд катушек от казны к дулу -> разряд -> искры остывания; возвращает масштаб 0..1"""
    f=int(round(t*FPS)); n=name.split('_')[0]; h=(0)
    if n.startswith('arc'):
        k,v=int(n[3]),'abc'.index(n[4]); on=(6-k)*.15; td=T1+(6-k)*.018
        a=(on<=t<T1 and (f+k*2)%5<2+(t>.8)*2) or td<=t<td+.14 or (T1+.3<t<T1+.85 and (f*3+k*5)%11<2); return float(a and (f//1+k)%3==v)
    if n.startswith('ring'):
        k=int(n[4]); on=(6-k)*.15; return float(on+.05<=t<T1+.25+k*.05)
    if n.startswith('muzzlefx'): return float((T1+.1<=t<T1+.32 or (T1-.2<t<T1 and f%3==0)) and f%3=='abc'.index(n[-1]))
    if n=='railfx': return float(T1+.06<=t<T1+.15)
    if n=='boltfx': return float(T1+.12<=t<T1+.26)
    return 1.
if __name__=='__main__':
    b=build(); print(len(b),'костей',sum(map(len,b.values())),'треуг.')
