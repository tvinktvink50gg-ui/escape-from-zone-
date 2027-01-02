"""python3 squeeze.py <папка assets/stalarmor> — округлить числа в сетках (место 1/4096 блока, нормаль 1/32, развёртка 1/4096): на глаз то же, jar на треть легче; картинки надетого — JPEG 80"""
import sys,glob,struct,numpy as np
for f in glob.glob(sys.argv[1]+'/gear/*.bin')+glob.glob(sys.argv[1]+'/vest/*.bin'):
    b=open(f,'rb').read(); o=8; w=[b[:8]]
    for _ in range(struct.unpack('>i',b[4:8])[0]):
        n=struct.unpack('>i',b[o:o+4])[0]; w.append(b[o:o+4]); o+=4
        for _ in range(n):
            c=struct.unpack('>2i',b[o:o+8])[1]; w.append(b[o:o+8]); o+=8; A=np.frombuffer(b,'>f4',c*8,o).reshape(-1,8).astype(np.float32); o+=c*32; q=np.array([4096]*3+[4096]*2+[32]*3,np.float32); w.append((np.round(A*q)/q+0).astype('>f4').tobytes())
    open(f,'wb').write(b''.join(w))
from PIL import Image
for f in glob.glob(sys.argv[1]+'/textures/gear/*.jpg')+glob.glob(sys.argv[1]+'/textures/vest/*.jpg'):
    import os; n=os.path.getsize(f); im=Image.open(f); im.load()
    if n>140000: im.save(f,quality=80,subsampling=2,optimize=True)
