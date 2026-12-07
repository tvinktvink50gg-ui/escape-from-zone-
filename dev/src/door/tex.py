import random, math
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

def wood(W,H,base,seed,grain=0.18,vertical=True):
    r=np.random.default_rng(seed)
    y,x=np.mgrid[0:H,0:W].astype(float)
    a,b=(x,y) if vertical else (y,x)
    # волокна: синус с медленным шумом смещения
    off=np.zeros_like(a)
    for k in range(4):
        f=r.uniform(0.01,0.04); ph=r.uniform(0,6.28); amp=r.uniform(1,4)
        off+=amp*np.sin(b*f+ph)
    g=np.sin((a+off)*r.uniform(0.9,1.3))*0.5+0.5
    g2=np.sin((a*0.31+off*0.7)*1.7)*0.5+0.5
    n=r.normal(0,1,(H,W)); n=np.array(Image.fromarray(((n*20+128).clip(0,255)).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)))/255-0.5
    v=1-grain*(0.6*g+0.4*g2)+0.12*n
    img=np.stack([base[i]*v for i in range(3)],-1)
    return img

def door(base,frame,seed,name,painted=False):
    W,H=52,160
    img=wood(W,H,base,seed,0.10 if painted else 0.22)
    def rect_shade(x0,y0,x1,y1,k):
        img[y0:y1,x0:x1]*=k
    # филёнки: три (верх большая, середина, низ) как на скриншоте
    panels=[(7,8,45,62),(7,70,45,104),(7,112,45,152)]
    for (x0,y0,x1,y1) in panels:
        img[y0:y1,x0:x1]=img[y0:y1,x0:x1]*0.93
        b=2
        img[y0:y0+b,x0:x1]*=0.62   # тень сверху (утоплена)
        img[y0:y1,x0:x0+b]*=0.7
        img[y1-b:y1,x0:x1]*=1.18
        img[y0:y1,x1-b:x1]*=1.12
        # внутренняя подушка
        img[y0+4:y0+5,x0+4:x1-4]*=1.15; img[y1-5:y1-4,x0+4:x1-4]*=0.8
        img[y0+4:y1-4,x0+4:x0+5]*=1.1; img[y0+4:y1-4,x1-5:x1-4]*=0.85
    # рамка полотна чуть темнее по краю
    img[:,0:1]*=0.75; img[:,W-1:]*=0.75; img[0:1,:]*=0.75; img[H-1:,:]*=0.75
    if painted:  # потёртости краски у ручки и снизу
        r=np.random.default_rng(seed+5)
        for _ in range(40):
            x=int(r.uniform(0,W)); y=int(r.uniform(120,159)); img[y:y+2,x:x+3]*=0.85
    sheet=np.zeros((176,64,3)); sheet[0:H,0:W]=img
    sheet[0:160,54:58]=wood(4,160,[c*0.85 for c in base],seed+1,0.15)   # торец полотна
    brass=np.array([196,160,72.0]); sheet[164:172,0:8]=brass*np.linspace(1.15,0.7,8)[:,None,None]  # латунь
    sheet[164:172,8:16]=np.array([60,60,62.0])   # тёмный металл (петли)
    Image.fromarray(sheet.clip(0,255).astype(np.uint8)).save('out/textures/entity/door_%s.png'%name)
    fr=wood(16,16,frame,seed+9,0.2)
    Image.fromarray(fr.clip(0,255).astype(np.uint8)).save('out/textures/block/door_frame_%s.png'%name)
    # иконка предмета
    ic=Image.fromarray(img.clip(0,255).astype(np.uint8)).resize((10,30),Image.LANCZOS)
    c=Image.new('RGBA',(32,32),(0,0,0,0)); c.paste(ic,(11,1))
    d=ImageDraw.Draw(c); d.point([(13,17),(13,18)],fill=(200,165,75,255))
    c.save('out/textures/item/door_%s.png'%name)

import os
for p in ['out/textures/entity','out/textures/block','out/textures/item']: os.makedirs(p,exist_ok=True)
door([60,40,28],[52,35,25],1,'dark')
door([128,86,50],[112,74,44],2,'walnut')
door([214,210,198],[205,200,188],3,'white',painted=True)
