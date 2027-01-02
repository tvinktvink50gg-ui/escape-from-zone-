import zipfile,io,os
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
G='/home/claude/cli/gameb/mods/'
def go(j,lim,div):
    src=os.path.realpath(G+j); a=zipfile.ZipFile(src); p='/tmp/slim/'+j; b=zipfile.ZipFile(p,'w',zipfile.ZIP_STORED); n=0
    for i in a.infolist():
        d=a.read(i)
        if i.filename.endswith('.png') and '/textures/' in i.filename and i.filename+'.mcmeta' not in a.NameToInfo:
            m=Image.open(io.BytesIO(d)); w,h=m.size
            if max(w,h)>lim and w%div==0 and h%div==0: m=m.convert('RGBA').resize((w//div,h//div),Image.BOX); o=io.BytesIO(); m.save(o,'PNG',compress_level=1); d=o.getvalue(); n+=1
        b.writestr(i.filename,d)
    b.close(); os.remove(G+j); os.symlink(p,G+j); print(j,n)
import sys
for j,l,d in (('staldecor-1.0.0.jar',128,2),('stalstyle-1.0.0.jar',256,2),('stalarts-1.20.1-1.3.0.jar',64,4),('stalkercubedreborn_1.0.9_fix_forge.jar',64,4),('stalloot-1.0.0.jar',128,2),('stalcases-1.20.1-1.0.2.jar',128,4),('stalmil-1.0.0.jar',512,2),('stalzone-1.20.1-1.0.0.jar',512,4)):
    if len(sys.argv)<2 or j.startswith(tuple(sys.argv[1:])): go(j,l,d)
