import numpy as np, os
from PIL import Image, ImageFilter, ImageDraw
W,H=60,160
def blur(a,r=0.7): return np.array(Image.fromarray(((a+0.5)*255).clip(0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)))/255-0.5
def noise(seed,h=H,w=W,r=0.7): return blur(np.random.default_rng(seed).normal(0,0.35,(h,w)),r)
def wood(base,seed,grain=0.22,h=H,w=W):
    rr=np.random.default_rng(seed); y,x=np.mgrid[0:h,0:w].astype(float); off=np.zeros_like(x)
    for k in range(4): off+=rr.uniform(1,4)*np.sin(y*rr.uniform(0.01,0.04)+rr.uniform(0,6.28))
    g=np.sin((x+off)*rr.uniform(0.9,1.3))*0.5+0.5; g2=np.sin((x*0.31+off*0.7)*1.7)*0.5+0.5
    v=1-grain*(0.6*g+0.4*g2)+0.12*noise(seed+1,h,w)
    return np.stack([base[i]*v for i in range(3)],-1)
def paint(base,seed,rough=0.05,h=H,w=W):
    v=1+rough*noise(seed,h,w,1.2)+0.03*noise(seed+3,h,w,0.4); return np.stack([base[i]*v for i in range(3)],-1)
def panel(img,x0,y0,x1,y1,d=1.0):
    img[y0:y1,x0:x1]*=0.94; b=2
    img[y0:y0+b,x0:x1]*=1-0.38*d; img[y0:y1,x0:x0+b]*=1-0.3*d; img[y1-b:y1,x0:x1]*=1+0.18*d; img[y0:y1,x1-b:x1]*=1+0.12*d
def frosted(img,a,x0,y0,x1,y1,col=(190,200,205),ribs=True,seed=0):
    h,w=y1-y0,x1-x0; g=paint(col,seed,0.06,h,w)
    if ribs: g*=(0.9+0.1*np.sin(np.arange(w)*1.6))[None,:,None]
    img[y0:y1,x0:x1]=g
    img[y0:y0+1,x0:x1]*=0.6; img[y0:y1,x0:x0+1]*=0.6; img[y1-1:y1,x0:x1]*=1.2
def glass_clear(img,a,x0,y0,x1,y1):
    a[y0:y1,x0:x1]=0
def border(img,k=0.75): img[:,0:1]*=k; img[:,-1:]*=k; img[0:1,:]*=k; img[-1:,:]*=k
def dot(img,x,y,c,r=1):
    for dy in range(-r,r+1):
        for dx in range(-r,r+1):
            if dx*dx+dy*dy<=r*r+0.5 and 0<=x+dx<W and 0<=y+dy<H: img[y+dy,x+dx]=c

D={}
def mk(name,face,alpha,edge,handle,frame):
    D[name]=(face,alpha,edge,handle,frame)

def std(name,base,seed,painted=False):
    img=(paint(base,seed,0.06) if painted else wood(base,seed)); a=np.ones((H,W))
    for p in [(7,8,53,62),(7,70,53,104),(7,112,53,152)]: panel(img,*p)
    if painted:
        r=np.random.default_rng(seed+5)
        for _ in range(50): x=int(r.uniform(0,W)); y=int(r.uniform(115,159)); img[y:y+2,x:x+3]*=0.85
    border(img); return img,a
f,a=std('dark',[66,44,30],1); mk('dark',f,a,wood([56,38,26],2,0.15,H,4),(196,160,72),wood([56,37,26],3,0.2,16,16))
f,a=std('walnut',[128,86,50],2); mk('walnut',f,a,wood([110,74,44],4,0.15,H,4),(196,160,72),wood([112,74,44],5,0.2,16,16))
f,a=std('white',[214,210,198],3,True); mk('white',f,a,paint([200,196,186],6,0.05,H,4),(200,200,205),paint([205,200,188],7,0.05,16,16))
# кухонная: светлый шпон, большое рифлёное стекло
img=wood([170,128,80],11,0.18); a=np.ones((H,W))
frosted(img,a,9,10,51,92,(200,205,200),True,12); panel(img,9,102,51,150); border(img)
mk('kitchen',img,a,wood([150,110,70],13,0.15,H,4),(200,200,205),wood([150,110,70],14,0.2,16,16))
# балконная: белая крашеная, прозрачное стекло с переплётом
img=paint([226,226,220],21,0.04); a=np.ones((H,W))
glass_clear(img,a,8,8,52,96); img[50:54,8:52]=np.array([226,226,220.]); a[50:54,8:52]=1   # горбылёк
panel(img,8,106,52,152); border(img)
mk('balcony',img,a,paint([215,215,210],22,0.04,H,4),(200,200,205),paint([220,220,214],23,0.04,16,16))
# санузел: голубая крашеная, маленькое матовое окошко
img=paint([168,196,206],31,0.07); a=np.ones((H,W))
frosted(img,a,18,12,42,44,(215,222,225),False,32); panel(img,8,54,52,100); panel(img,8,110,52,152); border(img)
r=np.random.default_rng(33)
for _ in range(60): x=int(r.uniform(0,W)); y=int(r.uniform(0,H)); img[y:y+1,x:x+2]*=0.9
mk('bathroom',img,a,paint([150,180,190],34,0.06,H,4),(200,200,205),paint([215,212,205],35,0.05,16,16))
# бронированная стальная: коричневая молотковая краска, два замка, глазок
img=paint([92,62,44],41,0.16); a=np.ones((H,W))
hm=noise(42,H,W,1.6); img*= (1+0.25*hm)[...,None]
img[4:6,4:56]*=1.25; img[4:156,4:6]*=1.25; img[154:156,4:56]*=0.7; img[4:156,54:56]*=0.7
for y in (58,86): dot(img,48,y,(170,170,160),2); dot(img,48,y,(60,60,60),0)
dot(img,30,40,(150,150,140),2); dot(img,30,40,(20,20,25),1)
mk('steel',img,a,paint([70,50,36],43,0.1,H,4),(60,60,62),paint([75,72,70],44,0.12,16,16))
# дерматин с гвоздиками ромбами
img=paint([52,32,24],51,0.1); a=np.ones((H,W)); img*=(1+0.18*noise(52,H,W,0.5))[...,None]
yy,xx=np.mgrid[0:H,0:W]; lines=((np.abs(((xx+yy)%24)-12)<0.7)|(np.abs(((xx-yy)%24)-12)<0.7)); img[lines]*=0.7
for y in range(0,H,12):
    for x in range(0,W,12):
        if ((x+y)//12)%2==0: dot(img,x,y,(205,170,90),1)
img[0:3,:]=np.array([190,155,80.]);img[-3:,:]=np.array([190,155,80.]);img[:,0:3]=np.array([190,155,80.]);img[:,-3:]=np.array([190,155,80.])
dot(img,30,42,(150,150,140),2); dot(img,30,42,(20,20,25),1)
img[26:32,24:36]=np.array([200,170,90.]); img[27:31,25:35]*=0.8   # табличка с номером
mk('dermatin',img,a,paint([45,28,20],53,0.1,H,4),(196,160,72),wood([90,60,40],54,0.2,16,16))
# подъездная: зелёная краска по дереву, окошко с армированным стеклом, железная накладка снизу
img=wood([62,104,70],61,0.12); a=np.ones((H,W))
r=np.random.default_rng(62)
for _ in range(25):
    x=int(r.uniform(0,W-6)); y=int(r.uniform(0,H-4)); img[y:y+3,x:x+r.integers(2,7)]=wood([110,80,55],63,0.2,3,1)[0:1,0:1]*1.0
frosted(img,a,10,12,50,50,(165,175,170),False,64)
for k in range(10,50,6): img[12:50,k]*=0.75
for k in range(12,50,6): img[k,10:50]*=0.75
img[128:156,2:58]=paint([105,105,100],65,0.15,28,56); panel(img,10,60,50,118,0.8); border(img)
mk('podezd',img,a,wood([50,85,55],66,0.12,H,4),(40,40,42),paint([60,95,65],67,0.1,16,16))
# подвальная/техническая: серый металл, ржавчина, заклёпки
img=paint([118,120,118],71,0.12); a=np.ones((H,W))
r=np.random.default_rng(72)
for _ in range(18):
    x=int(r.uniform(0,W)); y=int(r.uniform(0,H-30)); L=int(r.uniform(10,40)); w=int(r.uniform(1,3))
    img[y:y+L,x:x+w]=img[y:y+L,x:x+w]*0.5+np.array([110,60,30.])*0.5
for x in (4,55):
    for y in range(6,H,14): dot(img,x,y,(150,150,148),1)
img[78:82,:]*=0.75
mk('basement',img,a,paint([95,95,92],73,0.12,H,4),(55,55,57),paint([100,100,98],74,0.15,16,16))

os.makedirs('out2/entity',exist_ok=True); os.makedirs('out2/block',exist_ok=True); os.makedirs('out2/item',exist_ok=True)
for n,(face,alpha,edge,handle,frame) in D.items():
    sh=np.zeros((176,64,4)); sh[...,3]=255
    sh[0:H,0:W,:3]=face; sh[0:H,0:W,3]=alpha*255
    sh[0:H,60:64,:3]=edge
    sh[164:172,0:8,:3]=np.array(handle,float)*np.linspace(1.15,0.7,8)[:,None,None]
    sh[164:172,8:16,:3]=np.array([60,60,62.])
    Image.fromarray(sh.clip(0,255).astype(np.uint8),'RGBA').save('out2/entity/door_%s.png'%n)
    Image.fromarray(frame.clip(0,255).astype(np.uint8)).save('out2/block/door_frame_%s.png'%n)
    fi=np.dstack([face.clip(0,255),alpha*255]).astype(np.uint8)
    ic=Image.fromarray(fi,'RGBA').resize((11,30),Image.LANCZOS); c=Image.new('RGBA',(32,32),(0,0,0,0)); c.paste(ic,(10,1))
    c.save('out2/item/door_%s.png'%n)
print(list(D))
