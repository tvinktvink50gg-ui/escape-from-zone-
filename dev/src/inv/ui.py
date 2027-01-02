"""Картинки окна инвентаря: рамки, ячейки, подложки предметов, значки. python3 ui.py → res/assets/stalinv/textures/ui/*.png  (4 точки на единицу окна)"""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFilter
D=os.path.dirname(os.path.abspath(__file__))+'/res/assets/stalinv/textures/ui/'; S=4; rng=np.random.default_rng(7)
def save(n,a): Image.fromarray(np.clip(a,0,255).astype(np.uint8),'RGBA').save(D+n+'.png',optimize=True)
def grid(w,h): y,x=np.mgrid[0:h,0:w]; return x+.5,y+.5
def cut(w,h,c):
    """расстояние до края прямоугольника со срезанными углами: левый верхний и правый нижний; >0 внутри"""
    x,y=grid(w,h); d=np.minimum.reduce([x,y,w-x,h-y]); r=2**.5; return np.minimum.reduce([d,(x+y-c)/r,(w-x+h-y-c)/r])
def noise(w,h,s=1.):
    a=rng.normal(0,1,(h,w)); b=np.asarray(Image.fromarray((rng.random((h//8+2,w//8+2))*255).astype(np.uint8)).resize((w,h),3),float)/255-.5; return a*s+b*6*s
def put(base,col,a): a=a[...,None]; base[...,:3]=base[...,:3]*(1-a)+np.array(col,float)*a; base[...,3]=np.maximum(base[...,3],a[...,0]*255); return base
def line(d,at,w=1.): return np.clip(1-np.abs(d-at)/w,0,1)
def panel(n,W,H,c,top,bot,al,edge,hi,tick):
    w,h=W*S,H*S; x,y=grid(w,h); d=cut(w,h,c*S); o=np.zeros((h,w,4)); t=(y/h)[...,None]; o[...,:3]=np.array(top)*(1-t)+np.array(bot)*t; o[...,:3]+=noise(w,h,.9)[...,None]; o[...,3]=np.clip(d,0,1)*al
    sh=np.exp(-np.clip(d,0,None)/(5*S))*.35; o[...,:3]*=(1-sh)[...,None]                                             # тень к краям
    put(o,edge,line(d,1.6,1.5)*.95); m=line(d,4.2,1.1)*.16; put(o,(255,255,255),m)
    if tick:                                                                                                        # светлые уголки
        k=np.minimum(x+y,(w-x)+(h-y))<(c+7)*S; put(o,hi,line(d,1.8,1.7)*k)
    o[...,3]*=d>0; save(n,o)
panel('panel',48,48,6,(27,31,33),(16,19,20),232,(66,74,77),(214,166,84),True)
panel('slot',28,28,3,(20,23,24),(11,13,14),240,(62,69,72),(122,130,132),True)
panel('button',24,16,3,(44,49,51),(29,33,35),245,(84,92,95),(214,166,84),False)
panel('bar',48,24,0,(22,25,27),(13,15,16),240,(52,58,61),(0,0,0),False)
# клетка сетки: чуть утоплена
w=24*S; x,y=grid(w,w); d=np.minimum.reduce([x,y,w-x,w-y]); o=np.zeros((w,w,4)); o[...,:3]=np.array((15,17,18))+noise(w,w,.7)[...,None]; o[...,:3]+=(np.clip((x+y)/(2*w),0,1)*7-2)[...,None]; o[...,3]=255; o[...,:3]*=(1-.5*np.exp(-np.minimum(x,y)/5))[...,None]
e=np.clip(1.5-d,0,1); o[...,:3]=o[...,:3]*(1-e[...,None])+np.array((44,50,52))*e[...,None]; save('cell',o)
# подложка предмета: белая, красится; свет слева сверху, светлая грань
w,h=24*S,24*S; x,y=grid(w,h); d=np.minimum.reduce([x,y,w-x,h-y]); l=.62+.38*np.clip(1-(x+y)/(w+h)*1.15,0,1); l*=1-.22*np.exp(-d/9); g=line(d,2.2,1.3); l=np.maximum(l,g*(.95-.35*(x+y)/(w+h))); o=np.zeros((h,w,4)); o[...,:3]=(l*255)[...,None]; o[...,3]=np.clip(d-.6,0,1)*255; save('tile',o)
# свечение рамки (красится), внутрь
w=28*S; d=cut(w,w,3*S); o=np.zeros((w,w,4)); o[...,:3]=255; o[...,3]=np.clip(np.exp(-np.clip(d,0,None)/(3.2*S))*150+line(d,1.8,1.8)*235,0,255)*(d>0); save('glow',o)
w=24*S; x,y=grid(w,w); d=np.minimum.reduce([x,y,w-x,w-y]); o=np.zeros((w,w,4)); o[...,:3]=255; o[...,3]=np.clip(np.exp(-d/(2.6*S))*110+line(d,1.6,1.6)*235,0,255); save('hover',o)
# пустой участок: косая штриховка
w=16*S; x,y=grid(w,w); k=((x+y)%(w/2))/(w/2); o=np.zeros((w,w,4)); o[...,:3]=255; o[...,3]=np.clip(1-np.abs(k-.5)*2/.22,0,1)*26; save('hatch',o)
# тьма к краям экрана
w,h=320,180; x,y=grid(w,h); r=np.hypot((x/w-.5)*1.15,(y/h-.5)*1.05)*2; o=np.zeros((h,w,4)); o[...,:3]=(6,8,9); o[...,3]=150+95*np.clip((r-.35)/.95,0,1)**1.4+rng.random((h,w))*3; save('back',o)
# луч прожектора за персонажем
w,h=138*2,150*2; x,y=grid(w,h); u=(x/w-.5); t=y/h; b=np.exp(-(u/(.10+.34*t))**2*2.2)*(.75-.45*t); fl=np.exp(-((u/.40)**2+((t-.93)/.055)**2)*1.3); o=np.zeros((h,w,4)); o[...,0]=222;o[...,1]=214;o[...,2]=190; o[...,3]=np.clip(b*58+fl*60,0,255); save('spot',o)
# значки: рисуем крупно и ужимаем
def icon(n,f):
    k=256; im=Image.new('L',(k,k),0); f(ImageDraw.Draw(im)); a=np.asarray(im.resize((64,64),Image.LANCZOS),float); o=np.zeros((64,64,4)); o[...,:3]=255; o[...,3]=a; save(n,o)
def kg(d): d.ellipse((92,22,164,94),outline=255,width=20); d.polygon([(66,92),(190,92),(226,230),(30,230)],fill=255)
def sort(d):
    for i,(a,b) in enumerate([(30,226),(30,170),(30,114)]): d.rectangle((a,56+i*58,b,56+i*58+30),fill=255)
def ruler(d):
    d.rectangle((24,92,232,164),outline=255,width=16)
    for i in range(5): d.rectangle((58+i*34,92,66+i*34,92+(40 if i%2 else 28)),fill=255)
def cash(d): d.rounded_rectangle((20,72,236,184),14,outline=255,width=16); d.ellipse((98,98,158,158),fill=255); d.rectangle((44,118,62,138),fill=255); d.rectangle((194,118,212,138),fill=255)
def pocket(d): d.polygon([(40,46),(216,46),(216,176),(176,216),(80,216),(40,176)],outline=255,width=16); d.polygon([(40,46),(216,46),(216,96),(128,128),(40,96)],fill=255)
def rig(d):
    d.rectangle((60,20,84,92),fill=255); d.rectangle((172,20,196,92),fill=255); d.rectangle((24,92,232,112),fill=255)
    for i in range(3): d.rounded_rectangle((26+i*72,126,82+i*72,226),8,fill=255)
def bag(d): d.arc((92,8,164,76),180,360,fill=255,width=16); d.rounded_rectangle((52,40,204,232),34,fill=255); d.rectangle((70,128,186,138),fill=0); d.rounded_rectangle((82,150,174,214),12,outline=0,width=10); d.rectangle((22,100,44,214),fill=255); d.rectangle((212,100,234,214),fill=255)
def pouch(d): d.arc((70,20,186,150),180,360,fill=255,width=16); d.rounded_rectangle((36,84,220,222),20,fill=255); d.line((36,140,220,140),fill=0,width=10); d.rectangle((112,126,144,164),fill=0)
def skull(d): d.ellipse((48,24,208,176),fill=255); d.rectangle((88,150,168,216),fill=255); d.ellipse((78,82,120,128),fill=0); d.ellipse((136,82,178,128),fill=0); [d.rectangle((a,186,a+8,218),fill=0) for a in (106,124,142)]
def person(d): d.ellipse((88,22,168,102),fill=255); d.rounded_rectangle((52,118,204,250),50,fill=255)
def bolt(d): d.polygon([(150,14),(62,146),(120,146),(100,242),(196,102),(136,102)],fill=255)
def gun(d): d.polygon([(14,92),(240,92),(240,120),(150,124),(146,150),(112,150),(100,210),(58,210),(74,136),(14,130)],fill=255)
def atom(d): d.ellipse((100,100,156,156),fill=255); d.ellipse((20,86,236,170),outline=255,width=12); d.ellipse((86,20,170,236),outline=255,width=12)
def box(d): d.rectangle((26,84,230,214),outline=255,width=16); d.rectangle((16,44,240,92),fill=255); d.rectangle((108,110,148,136),fill=255)
def hand(d): d.rounded_rectangle((26,60,230,196),16,outline=255,width=16); [d.rectangle((58+i*56,84,86+i*56,172),fill=255) for i in range(3)]
for f in (kg,sort,ruler,cash,pocket,rig,bag,pouch,skull,person,bolt,gun,atom,box,hand): icon('i_'+f.__name__,f)
