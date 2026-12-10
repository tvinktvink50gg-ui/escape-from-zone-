import numpy as np
from PIL import Image
from scipy import ndimage
def fill(path,out,thr=18):
    a=np.asarray(Image.open(path).convert('RGB')).astype(float)
    bg=np.median(np.concatenate([a[:30].reshape(-1,3),a[:,:30].reshape(-1,3)]),0)
    m=np.abs(a-bg).max(2)>thr
    m=ndimage.binary_closing(m,iterations=3)
    lab,n=ndimage.label(m);sz=ndimage.sum(m,lab,range(1,n+1));m=lab==(np.argmax(sz)+1)
    m=ndimage.binary_fill_holes(m);m=ndimage.binary_erosion(m,iterations=2)
    idx=ndimage.distance_transform_edt(~m,return_distances=False,return_indices=True)
    b=a[idx[0],idx[1]]
    Image.fromarray(b.astype(np.uint8)).save(out);Image.fromarray((m*255).astype(np.uint8)).save(out+'.mask.png');return m
