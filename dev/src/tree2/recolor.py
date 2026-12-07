import colorsys, sys
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
def rec(name, hshift, target=None, sat=1.0, val=1.0, keep_dry=0.0):
    im=Image.open(f'{src}/{name}').convert('RGBA'); p=im.load()
    for y in range(im.height):
        for x in range(im.width):
            r,g,b,a=p[x,y]
            if a==0: continue
            h,s,v=colorsys.rgb_to_hsv(r/255,g/255,b/255)
            if s<0.12 or (v<0.35 and abs(h-0.08)<0.06 and s<0.5):  # веточки/серое не трогаем
                continue
            if target is not None:
                nh=target+(h-0.16)*0.45
            else:
                nh=h+hshift
                if keep_dry and h<0.15 and v>0.45 and ((x*7+y*13)%10)/10<keep_dry: nh=h+hshift*0.3
            nh%=1.0
            ns=min(1,s*sat); nv=min(1,v*val)
            R,G,B=colorsys.hsv_to_rgb(nh,ns,nv)
            p[x,y]=(int(R*255),int(G*255),int(B*255),a)
    im.save(f'{dst}/{name}')
import os; os.makedirs(dst,exist_ok=True)
rec('birch_leaves.png',0,target=0.25,sat=1.05,val=1.12)
rec('bush_leaves.png',0,target=0.24,sat=1.0,val=1.1)
for n in ['zone_grass_1.png','zone_grass_2.png','zone_grass_3.png','zone_tall_grass_top.png','zone_tall_grass_bottom.png']:
    rec(n,0.055,sat=1.1,val=1.18,keep_dry=0.25)
rec('pine_leaves.png',0.02,sat=1.05,val=1.12)
rec('spruce_leaves.png',0.0,sat=1.0,val=1.12)
