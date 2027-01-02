import zipfile,io,sys
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
U='/mnt/user-data/uploads/1.20.1-neoforge/minecraft/mods/'
def go(j,lim,div,out):
    a=zipfile.ZipFile(U+j); b=zipfile.ZipFile(out+j,'w',zipfile.ZIP_STORED); n=0
    for i in a.infolist():
        d=a.read(i)
        if i.filename.endswith('.png') and '/textures/' in i.filename and i.filename+'.mcmeta' not in a.NameToInfo:
            m=Image.open(io.BytesIO(d)); w,h=m.size
            if max(w,h)>lim and w%div==0 and h%div==0:
                m=m.convert('RGBA'); m=m.resize((w//div,h//div),Image.BOX); o=io.BytesIO(); m.save(o,'PNG',compress_level=1); d=o.getvalue(); n+=1
        b.writestr(i.filename,d)
    b.close(); print(j,n)
o=sys.argv[1]
go('staldecor-1.0.0.jar',128,4,o); go('stalstyle-1.0.0.jar',256,2,o); go('stalarts-1.20.1-1.3.0.jar',128,4,o) if 0 else None
