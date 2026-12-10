import sys;sys.path.insert(0,'/tmp')
from proj import bake
from PIL import Image
cnt=[3524,1964,272,256,420,420]
fbox=[(358,45,538,232),(300,250,595,672),(250,258,332,722),(566,258,648,722),(312,668,452,1172),(450,668,596,1172)]
bbox=[(360,45,537,232),(300,250,598,668),(566,258,650,722),(248,258,332,722),(450,668,596,1172),(312,668,452,1172)]
import numpy as np
fm=np.asarray(Image.open('/tmp/mres/army_gen_f.png.mask.png'))>0
bm=np.asarray(Image.open('/tmp/mres/army_genb_f.png.mask.png'))>0
img=bake('/tmp/meshy_ws2/army_merged.glb',cnt,Image.open('/tmp/mres/army_gen_f.png'),fbox,back=Image.open('/tmp/mres/army_genb_f.png'),bbox=bbox,orig=Image.open('/tmp/jx/assets/stalzone/textures/suit/army.png'),side_frac=[0.5,0.35,1.0,1.0,0.5,0.5],fmask=fm,bmask=bm)
img.save('/tmp/mres/army_proj.png')
