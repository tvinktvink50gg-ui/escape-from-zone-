import json,os,sys
from PIL import Image,ImageDraw
from builds import *
A=os.path.expanduser('~/w/build/x/assets'); cubes=json.load(open(os.path.expanduser('~/w/build/names/sbm_cubes.json')))
VAN={'iron_bars':(110,110,110),'glass_pane':(170,210,230),'smooth_stone_slab':(160,160,160),'stone_brick_stairs':(120,120,120),'spruce_log':(80,60,40),'dark_oak_log':(60,45,30),'spruce_planks':(110,80,50),'dark_oak_planks':(70,50,30),'dark_oak_stairs':(60,40,25),'cobblestone':(120,120,120),'bricks':(150,70,60),'water':(50,80,200),'iron_block':(200,200,200),'red_concrete':(150,30,30),'white_concrete':(220,220,220)}
cache={}
def col(n):
    if n in cache: return cache[n]
    ns,b=n.split(':'); c=None
    if ns=='sbm' and b in cubes:
        im=Image.open(os.path.join(A,cubes[b][0])).convert('RGB').resize((1,1),Image.BOX); c=im.getpixel((0,0))
    elif ns=='minecraft': c=VAN.get(b,(140,120,90))
    else: c=(220,60,200)  # декор модов
    cache[n]=c; return c
def render(w,path,cut=None):
    B={k:v[0] for k,v in w.b.items() if v[0]!='minecraft:air'}
    xs=[k[0] for k in B];ys=[k[1] for k in B];zs=[k[2] for k in B]
    S=8; W_=(max(xs)-min(xs)+1); H_=(max(ys)-min(ys)+1); Dz=max(zs)-min(zs)+1
    im=Image.new('RGB',(W_*S+Dz*S+20,H_*S+Dz*S+20),(25,25,30)); d=ImageDraw.Draw(im)
    # фасад (юг)
    front={}
    for (x,y,z),n in B.items():
        if (x,y) not in front or z>front[(x,y)][0]: front[(x,y)]=(z,n)
    for (x,y),(z,n) in front.items():
        X=(x-min(xs))*S; Y=(max(ys)-y)*S; d.rectangle([X,Y,X+S-1,Y+S-1],fill=col(n))
    # план этажа
    y0=cut if cut is not None else 1
    ox=W_*S+10
    for (x,y,z),n in B.items():
        if y==y0: X=ox+(x-min(xs))*S; Y=(z-min(zs))*S; d.rectangle([X,Y,X+S-1,Y+S-1],fill=col(n))
    im.save(path)
render(panel(3,5,False),'p_panel.png',1); render(izba(2),'p_izba.png',1); render(panel(7,4,True),'p_ruin.png',4); render(shop(4),'p_shop.png',1)
ims=[Image.open(f) for f in ['p_panel.png','p_ruin.png','p_izba.png','p_shop.png']]
Wt=sum(i.width for i in ims)+30; Ht=max(i.height for i in ims)
o=Image.new('RGB',(Wt,Ht),(10,10,10)); x=0
for i in ims: o.paste(i,(x,0)); x+=i.width+10
o.save('preview.png'); print(o.size)
