import numpy as np, pickle
from PIL import Image, ImageDraw, ImageFont
A=np.load('/tmp/sub_A.npy'); st=pickle.load(open('/tmp/sub_states.pkl','rb')); YMIN=-64
def col(i):
    n=st[i][0]
    for k,c in (('air',(0,0,0)),('light',(255,240,120)),('water',(40,90,160)),('yellow',(220,180,30)),('black_con',(20,20,20)),('lamp',(255,255,180)),
                ('guardrail',(200,200,60)),('iron_bars',(150,150,160)),('trapdoor',(120,120,130)),('pipe',(90,110,120)),('tile',(200,205,200)),
                ('brick',(130,70,55)),('rebrist',(110,110,105)),('beton',(140,140,135)),('cement',(150,148,140)),('concrete_stain',(120,118,110)),
                ('ladder',(160,120,70)),('chest',(170,120,50)),('campfire',(255,120,30)),('an_',(160,255,60)),('artsspawn',(255,0,255)),
                ('matress',(120,60,60)),('barrel',(90,60,40)),('door',(100,100,110)),('stone_brick',(120,120,120)),('smooth_stone',(160,160,160)),
                ('mud',(70,60,50)),('gravel',(130,125,120)),('stone',(100,100,100)),('grass',(90,130,60)),('dirt',(110,80,55))):
        if k in n: return c
    return (200,90,200)
cm=np.array([col(i) for i in range(len(st))],np.uint8)
def plan(y, out, sc=4):
    # для каждой клетки: что на высоте y (если воздух — что на полу)
    s=A[y-YMIN]; fl=A[y-1-YMIN]
    img=np.where((s==0)[...,None], (cm[fl]*0.55).astype(np.uint8), cm[s])
    lit=np.zeros(s.shape,bool)
    for dy in range(0,6): lit|=np.vectorize(lambda i:'light'==st[i][0].split(':')[1])(A[y+dy-YMIN]) if False else False
    im=Image.fromarray(img).resize((img.shape[1]*sc,img.shape[0]*sc),Image.NEAREST); im.save(out)
def section(x, out, sc=4):
    s=A[:, :, x][::-1][  (YMAX:=160)-60-YMIN-0 if False else 0: ]
    s=A[0:60-YMIN, :, x][::-1]
    img=cm[s]; im=Image.fromarray(img).resize((img.shape[1]*sc,img.shape[0]*sc),Image.NEAREST); im.save(out)
plan(24,'/tmp/sub_L1.png'); plan(10,'/tmp/sub_L2.png'); section(76,'/tmp/sub_secX76.png',3)
