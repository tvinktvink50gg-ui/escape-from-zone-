from PIL import Image, ImageFilter
import numpy as np, json, os
SRC='/mnt/user-data/uploads/abfc76d0-image.jpg'
im=Image.open(SRC).convert('RGB'); A=np.asarray(im).astype(int)
bgc=np.array([36,35,30])
RB=[(43,217),(273,456),(505,680),(724,904),(947,1139),(1174,1366)]
def slot(c): return int(14+c*99.8)+4, min(798,int(14+(c+1)*99.8)-4)
# (ряд, колонка, id, название, тип: suit/face, класс брони)
L=[(0,0,'loner_1','Комбинезон одиночки','suit','light'),(0,1,'loner_2','Бронекостюм «Зима»','suit','heavy'),(0,2,'loner_3','Комбинезон сталкера','suit','light'),
(0,3,'loner_4','Комбинезон сталкера (лёгкий)','suit','light'),(0,4,'bandit_1','Плащ бандита','suit','light'),(0,5,'bandit_2','Кожанка бандита','suit','light'),
(0,6,'bandit_3','Спортивка с противогазом','suit','light'),(0,7,'bandit_4','Бронекуртка бандита','suit','medium'),
(1,0,'duty_1','Броня «Долга» (камуфляж)','suit','medium'),(1,1,'duty_2','Броня «Долга» (чёрная)','suit','heavy'),(1,2,'duty_3','Штурмовой костюм «Долга»','suit','heavy'),
(1,3,'duty_officer','Офицер «Долга»','face',None),(1,4,'duty_4','Броня «Долга» (цифра)','suit','medium'),(1,5,'civ_1','Гражданский','face',None),
(1,6,'civ_2','Турист в дождевике','face',None),(1,7,'heavy_1','Тяжёлый бронекостюм','suit','heavy'),
(2,0,'merc_1','Комбинезон наёмника','suit','medium'),(2,1,'merc_2','Бронекостюм наёмника','suit','heavy'),(2,2,'merc_3','Костюм наёмника (красный)','suit','medium'),
(2,3,'merc_4','Костюм наёмника (камуфляж)','suit','medium'),(2,4,'military_1','Охрана (синяя)','suit','medium'),(2,5,'military_2','Бронекостюм военного (синий)','suit','heavy'),
(2,6,'military_3','Бронекостюм военного','suit','heavy'),(2,7,'military_4','Броня военного (цифра)','suit','heavy'),
(3,0,'monolith_1','Броня «Монолита»','suit','heavy'),(3,2,'monolith_priest','Монолитовец в капюшоне','face',None),(3,3,'monolith_officer','Командир «Монолита»','face',None),
(3,4,'sci_guard_1','Охрана учёных','suit','heavy'),(3,5,'sci_guard_2','Охрана учёных (2)','suit','heavy'),(3,6,'sci_guard_3','Охрана учёных (экзо)','suit','heavy'),(3,7,'sci_guard_4','Охрана учёных (3)','suit','heavy'),
(4,3,'ssp_orange','Костюм учёного ССП (оранжевый)','suit','hazmat'),(4,4,'ssp_green','Костюм учёного ССП (зелёный)','suit','hazmat'),
(4,5,'scientist_1','Учёный','face',None),(4,6,'scientist_2','Профессор','face',None),
(5,0,'ssp_blue','Костюм ССП (голубой)','suit','hazmat'),(5,1,'ssp_grey','Костюм ССП (камуфляж)','suit','hazmat'),(5,2,'bandit_5','Плащ с капюшоном','suit','light'),
(5,3,'bandit_6','Чёрный плащ с капюшоном','suit','light'),(5,4,'loner_5','Комбинезон «Ветер»','suit','medium'),(5,5,'loner_6','Комбинезон «Заря»','suit','medium'),(5,7,'loner_7','Комбинезон «Страж»','suit','medium')]

def crop(r,c):
    y0,y1=RB[r]; x0,x1=slot(c)
    sub=A[y0:y1,x0:x1]; d=np.abs(sub-bgc).sum(-1)
    red=(sub[...,0]>140)&(sub[...,1]<85)&(sub[...,2]<85)&(sub[...,0]-sub[...,1]>80)
    from scipy.ndimage import binary_dilation, label
    red=binary_dilation(red,iterations=3)
    white=(sub.min(-1)>185)&((sub.max(-1)-sub.min(-1))<25)
    # белые разделители — тонкие вертикальные линии
    colw=white.sum(0)>sub.shape[0]*0.5
    roww=white.sum(1)>sub.shape[1]*0.5
    white[:,~colw]=False
    white[roww,:]=(sub.min(-1)>185)[roww,:]
    m=(d>40)&~red&~white
    from scipy.ndimage import binary_closing
    mc=binary_closing(m,iterations=3)
    lb,n=label(mc)
    if n>1:
        W_=m.shape[1]; cen=np.zeros(m.shape,bool); cen[:,int(W_*0.2):int(W_*0.8)]=True
        sc=[((lb==k)&cen).sum() for k in range(1,n+1)]; keep=lb==(1+int(np.argmax(sc)))
        m=m&keep
    ys,xs=np.where(m)
    # отбрасываем подписи (белый текст сверху): берём самый большой связный по вертикали кусок
    yy0,yy1,xx0,xx1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
    c_=sub[yy0:yy1,xx0:xx1].copy(); mm=m[yy0:yy1,xx0:xx1]
    return c_, mm

def rs(arr,w,h):
    return np.asarray(Image.fromarray(arr.clip(0,255).astype(np.uint8)).resize((w,h),Image.LANCZOS)).astype(float)

def fillbg(c,m):
    # фоновые пиксели заменяем ближайшим цветом фигуры (размытием), чтобы на скине не было «дыр»
    img=c.astype(float).copy(); mf=m.astype(float)
    acc=np.zeros_like(img); w=np.zeros(mf.shape)
    for r in (2,4,8,16):
        b=np.asarray(Image.fromarray((img*mf[...,None]).clip(0,255).astype(np.uint8)).filter(ImageFilter.BoxBlur(r))).astype(float)
        bw=np.asarray(Image.fromarray((mf*255).astype(np.uint8)).filter(ImageFilter.BoxBlur(r))).astype(float)/255
        sel=(w==0)&(bw>0.05)
        acc[sel]=b[sel]/bw[sel][:,None]; w[sel]=1
    out=img.copy(); out[~m]=acc[~m]; return out

def skin(c,m):
    h,w=m.shape; c=fillbg(c,m)
    # плечи: первая строка, где ширина силуэта > 75% от максимальной
    widths=m.sum(1); mx=widths.max()
    sh=next(i for i in range(h) if widths[i]>0.78*mx)
    head_end=max(int(h*0.2),min(sh,int(h*0.34)))
    leg_start=head_end+int((h-head_end)*0.47)
    # голова — по маске в своей полосе
    hm=m[:head_end]; hx=np.where(hm.any(0))[0]; hx0,hx1=hx.min(),hx.max()+1
    S=2; T=np.zeros((64*S,64*S,4))
    def put(x,y,wd,ht,arr):
        T[y*S:(y+ht)*S, x*S:(x+wd)*S,:3]=rs(arr,wd*S,ht*S); T[y*S:(y+ht)*S, x*S:(x+wd)*S,3]=255
    def avg(arr): return np.ones((4,4,3))*arr.reshape(-1,3).mean(0)
    head=c[:head_end,hx0:hx1]
    body=c[head_end:leg_start, int(w*0.22):int(w*0.78)]
    armR=c[head_end:int(head_end+(h-head_end)*0.55), :int(w*0.24)]           # правая рука игрока = слева на картинке
    armL=c[head_end:int(head_end+(h-head_end)*0.55), int(w*0.76):]
    legR=c[leg_start:, int(w*0.2):int(w*0.5)]; legL=c[leg_start:, int(w*0.5):int(w*0.8)]
    def side(arr,left): k=max(1,arr.shape[1]//3); return arr[:, :k] if left else arr[:, -k:]
    def back(arr,f=0.88): return arr[:, ::-1]*f
    hood=np.concatenate([head[:max(1,head.shape[0]//4)].reshape(-1,3), head[:, :2].reshape(-1,3), head[:, -2:].reshape(-1,3)]).mean(0)
    hb=np.ones_like(head)*hood; rng=np.random.default_rng(1); hb*= (1+0.06*rng.normal(0,1,hb.shape[:2]))[...,None]
    # голова
    put(8,8,8,8,head); put(0,8,8,8,np.concatenate([side(head,True)]*1,1)); put(16,8,8,8,side(head,False)); put(24,8,8,8,hb)
    put(8,0,8,8,hb); put(16,0,8,8,hb*0.6)
    # тело
    put(20,20,8,12,body); put(32,20,8,12,back(body)); put(16,20,4,12,side(body,True)); put(28,20,4,12,side(body,False))
    put(20,16,8,4,body[:3]); put(28,16,8,4,body[-3:]*0.7)
    # руки
    for (x,y),arr in (((40,16),armR),((32,48),armL)):
        put(x+4,y+4,4,12,arr); put(x,y+4,4,12,side(arr,True)); put(x+8,y+4,4,12,side(arr,False)); put(x+12,y+4,4,12,back(arr))
        put(x+4,y,4,4,arr[:3]); put(x+8,y,4,4,arr[-3:])
    for (x,y),arr in (((0,16),legR),((16,48),legL)):
        put(x+4,y+4,4,12,arr); put(x,y+4,4,12,side(arr,True)); put(x+8,y+4,4,12,side(arr,False)); put(x+12,y+4,4,12,back(arr))
        put(x+4,y,4,4,arr[:3]); put(x+8,y,4,4,arr[-3:]*0.4)
    T[...,:3]=255*(T[...,:3].clip(0,255)/255)**0.82
    return Image.fromarray(T.clip(0,255).astype(np.uint8),'RGBA')

os.makedirs('out/skins',exist_ok=True)
meta=[]
for r,c,i,name,kind,cls in L:
    cc,mm=crop(r,c)
    skin(cc,mm).save('out/skins/%s.png'%i)
    meta.append({'id':i,'name':name,'kind':kind,'cls':cls})
json.dump(meta,open('out/meta.json','w'),ensure_ascii=False)
print(len(meta))
