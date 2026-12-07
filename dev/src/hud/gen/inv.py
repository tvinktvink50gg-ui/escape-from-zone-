import numpy as np
from PIL import Image, ImageDraw, ImageFilter
S=2; W,H=300*S,206*S
rng=np.random.default_rng(3)
def nz(h,w,r):
    a=rng.normal(0,1,(h,w)); im=Image.fromarray(((a*30+128).clip(0,255)).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)); a=np.asarray(im)/255-0.5; return a/(a.std()+1e-6)*0.18
# металл
base=np.zeros((H,W,3))+np.array([78,74,66.])
base*=(1+0.25*nz(H,W,3)+0.12*nz(H,W,0.8))[...,None]
# ржавчина пятнами
rust=(nz(H,W,6)+0.6*nz(H,W,1.5))>0.12
rc=np.array([120,66,34.])*(1+0.3*nz(H,W,1))[...,None]
base[rust]=base[rust]*0.45+rc[rust]*0.55
img=Image.fromarray(base.clip(0,255).astype(np.uint8)).convert('RGBA')
d=ImageDraw.Draw(img)
# фаска рамки
for i in range(6):
    c=int(150-i*15); d.rectangle([i,i,W-1-i,H-1-i],outline=(c,c-6,c-14,255))
def recess(x0,y0,x1,y1):
    x0,y0,x1,y1=[v*S for v in (x0,y0,x1,y1)]
    sub=np.zeros((y1-y0,x1-x0,3))+np.array([34,33,30.]); sub*=(1+0.15*nz(y1-y0,x1-x0,2))[...,None]
    img.paste(Image.fromarray(sub.clip(0,255).astype(np.uint8)),(x0,y0))
    d.line([(x0,y0),(x1,y0)],fill=(18,18,16,255),width=3); d.line([(x0,y0),(x0,y1)],fill=(18,18,16,255),width=3)
    d.line([(x0,y1),(x1,y1)],fill=(120,114,100,255),width=2); d.line([(x1,y0),(x1,y1)],fill=(120,114,100,255),width=2)
recess(8,30,120,198)     # левая часть
recess(126,30,292,198)   # правая часть
# табличка заголовка
tx0,ty0,tx1,ty1=70*S,4*S,230*S,26*S
d.rectangle([tx0,ty0,tx1,ty1],fill=(46,42,36,255),outline=(150,140,120,255),width=3)
d.rectangle([tx0+5,ty0+5,tx1-5,ty1-5],outline=(90,84,72,255),width=2)
# болты
def bolt(x,y):
    d.ellipse([x-5,y-5,x+5,y+5],fill=(140,134,120,255),outline=(50,46,40,255),width=2); d.line([(x-3,y),(x+3,y)],fill=(60,56,50,255),width=2)
for (x,y) in [(12,12),(W-12,12),(12,H-12),(W-12,H-12),(tx0+10,ty0+11),(tx1-10,ty0+11),(W//2,H-10)]: bolt(x,y)
# скотч
def tape(cx,cy,ang,L=70,Wd=18):
    t=Image.new('RGBA',(L,Wd),(178,178,170,235)); td=ImageDraw.Draw(t)
    for k in range(0,L,3): td.line([(k,0),(k,Wd)],fill=(165,165,158,235))
    for k in range(0,Wd,2): td.point([(0,k),(L-1,k)],fill=(0,0,0,0))
    t=t.rotate(ang,expand=True,resample=Image.BICUBIC); img.alpha_composite(t,(cx-t.width//2,cy-t.height//2))
tape(40,22,35); tape(W-40,22,-35); tape(W//2-140,H-8,0,60,14); tape(W-60,H-14,15,50,14)
# провода
for col,off in (((170,40,30),0),((200,170,40),3),((50,110,60),6)):
    pts=[(14+off,4),(60,8+off),(120,4+off),(140,10+off)]
    d.line(pts,fill=col+(255,),width=4,joint='curve')
d.line([(W-160,H-6),(W-110,H-2),(W-70,H-7)],fill=(60,60,170,255),width=4,joint='curve')
sub=np.asarray(img).astype(float)
streak=np.zeros((H,W))
for _ in range(40):
    x=int(rng.uniform(0,W)); y=int(rng.uniform(0,H-70)); L=int(rng.uniform(15,60)); streak[y:y+L,x:x+2]+=np.linspace(0.5,0,L)[:,None]
sub[...,0]+=streak*40; sub[...,1]+=streak*5; sub[...,2]-=streak*15
img=Image.fromarray(sub.clip(0,255).astype(np.uint8),'RGBA')
img.save('../res/assets/stalhud/textures/gui/inventory.png')
print(img.size)
