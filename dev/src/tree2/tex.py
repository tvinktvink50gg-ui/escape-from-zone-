import random, math
from PIL import Image, ImageDraw, ImageFilter
R=random.Random(7)

def leaf_poly(cx,cy,ang,l,w):
    pts=[]
    N=14
    for i in range(N+1):
        s=i/N; half=w*math.sin(math.pi*s)**0.8*(1.15-0.45*s)
        pts.append((half,s*l))
    for i in range(N,-1,-1):
        s=i/N; half=w*math.sin(math.pi*s)**0.8*(1.15-0.45*s)
        pts.append((-half,s*l))
    ca,sa=math.cos(ang),math.sin(ang)
    return [(cx+x*ca-y*sa, cy+x*sa+y*ca) for x,y in pts]

def cluster(S, seed, dark=False):
    r=random.Random(seed)
    im=Image.new('RGBA',(S,S),(0,0,0,0)); d=ImageDraw.Draw(im)
    c=S/2
    # веточки
    tw=[]
    for k in range(6):
        a=r.uniform(0,2*math.pi); L=r.uniform(0.30,0.46)*S
        x0,y0=c+r.uniform(-.05,.05)*S, c+r.uniform(-.05,.05)*S
        x1,y1=x0+math.cos(a)*L, y0+math.sin(a)*L
        d.line([(x0,y0),(x1,y1)],fill=(70,55,40,255),width=max(1,S//90))
        tw.append((x0,y0,x1,y1,a))
    n=r.randint(60,75)
    for i in range(n):
        x0,y0,x1,y1,a=r.choice(tw); t=r.uniform(0.2,1.0)
        px,py=x0+(x1-x0)*t, y0+(y1-y0)*t
        ang=a+r.uniform(-1.4,1.4)-math.pi/2
        l=r.uniform(0.13,0.20)*S; w=l*r.uniform(0.38,0.5)
        # чем позже — тем «выше» лист и светлее
        k=i/n; sun=r.random()<0.35
        base=(r.randint(52,80),r.randint(100,128),r.randint(28,44))
        if sun: base=(r.randint(110,150),r.randint(150,180),r.randint(50,70))
        f=0.70+0.45*k
        if dark: f*=0.8
        col=tuple(min(255,int(v*f)) for v in base)+(255,)
        d.polygon(leaf_poly(px,py,ang,l,w),fill=col)
        # прожилка
        ca,sa=math.cos(ang),math.sin(ang)
        mid=[(px,py),(px-sa*l*0.9,py+ca*l*0.9)]
        d.line(mid,fill=tuple(min(255,int(v*1.15)) for v in col[:3])+(255,),width=max(1,S//256))
    return im

def sprig(S, seed, dark=False):
    r=random.Random(seed)
    im=Image.new('RGBA',(S,S),(0,0,0,0)); d=ImageDraw.Draw(im)
    a0=r.uniform(-0.4,0.4)-math.pi/2
    x0,y0=S*0.5,S*0.95; L=S*0.85
    x1,y1=x0+math.cos(a0)*L, y0+math.sin(a0)*L
    d.line([(x0,y0),(x1,y1)],fill=(78,62,44,255),width=max(2,S//70))
    n=r.randint(12,16)
    for i in range(n):
        t=0.12+0.88*i/n
        px,py=x0+(x1-x0)*t, y0+(y1-y0)*t
        side=1 if i%2 else -1
        ang=a0+side*r.uniform(1.0,1.6)-math.pi/2
        l=r.uniform(0.26,0.33)*S*(1.05-0.3*t); w=l*r.uniform(0.55,0.68)
        sun=r.random()<0.3
        base=(r.randint(78,104),r.randint(138,164),r.randint(40,58))
        if sun: base=(r.randint(130,160),r.randint(180,205),r.randint(62,82))
        f=0.85+0.25*r.random()
        if dark: f*=0.9
        col=tuple(min(255,int(v*f)) for v in base)+(255,)
        # черешок
        ca,sa=math.cos(ang),math.sin(ang)
        bx,by=px-sa*l*0.12,py+ca*l*0.12
        d.line([(px,py),(bx,by)],fill=(80,90,40,255),width=max(1,S//160))
        d.polygon(leaf_poly(bx,by,ang,l,w),fill=col)
        d.line([(bx,by),(bx-sa*l*0.9,by+ca*l*0.9)],fill=tuple(min(255,int(v*1.18)) for v in col[:3])+(255,),width=max(1,S//200))
        # пара боковых жилок
        for k in (0.35,0.6):
            mx,my=bx-sa*l*k,by+ca*l*k
            for sd in (-1,1):
                d.line([(mx,my),(mx-sa*l*0.12+ca*w*0.6*sd,my+ca*l*0.12+sa*w*0.6*sd)],fill=tuple(min(255,int(v*1.1)) for v in col[:3])+(255,),width=1)
    return im

def leaves(path, seeds):
    S=512  # рисуем крупно и уменьшаем
    atlas=Image.new('RGBA',(S*2,S*2),(0,0,0,0))
    for i,sd in enumerate(seeds):
        atlas.alpha_composite(sprig(S,sd,dark=(i==3)),((i%2)*S,(i//2)*S))
    out=atlas.resize((256,256),Image.LANCZOS)
    px=out.load()
    for y in range(256):
        for x in range(256):
            r_,g,b,a=px[x,y]
            if a<110: px[x,y]=(r_,g,b,0)
            else:
                k=255/max(a,1); px[x,y]=(min(255,int(r_*k)),min(255,int(g*k)),min(255,int(b*k)),255)
    # фон прозрачных пикселей — цвет листвы, чтобы на мипмапах не было чёрной каймы
    bg=Image.new('RGBA',(256,256),(70,105,38,0))
    m=out.split()[3]
    res=Image.composite(out,bg,m); res.save(path)

def bark(path, seed):
    r=random.Random(seed); W,H=128,128
    im=Image.new('RGB',(W,H)); p=im.load()
    cols=[r.uniform(0,1) for _ in range(W)]
    # вертикальные трещины: несколько волнистых линий
    cr=[(r.uniform(0,W), r.uniform(1.0,2.5), r.uniform(0,6.28), r.uniform(2,5)) for _ in range(14)]
    for y in range(H):
        for x in range(W):
            v=0.55+0.15*math.sin(x*0.9+y*0.05)+0.1*r.random()
            for cx,wd,ph,amp in cr:
                xx=cx+amp*math.sin(y*2*math.pi/H*2+ph)
                dx=min(abs(x-xx),W-abs(x-xx))
                if dx<wd: v-=0.45*(1-dx/wd)
            v=max(0.15,min(1,v))
            p[x,y]=(min(255,int(128*v)),min(255,int(118*v)),min(255,int(104*v)))
    im=im.filter(ImageFilter.SMOOTH)
    im.save(path)

if __name__=='__main__':
    import sys
    leaves(sys.argv[1]+'/linden_leaves.png',[11,22,33,44])
    bark(sys.argv[1]+'/linden_bark.png',5)
