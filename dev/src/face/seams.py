"""Швы на затылке и у шеи: за краем развёртки картинка кожи была светлее — в игре по шву шла светлая полоска.
Край кусков продолжается наружу своим же цветом, полоска шеи подгоняется под цвет затылка. python3 seams.py (после faces.py; повторный запуск не вредит)"""
from cube import *; from scipy import ndimage as ni
def run(i):
    p=TX+f'{i}.jpg'; t=cv2.imread(p); H,W=t.shape[:2]; _,L=read(IN+f'{i}.bin'); m=np.zeros((H,W),np.uint8); s=16
    for k,v,_,_ in L[0]:
        if k==0:
            q=v[:,3:5].reshape(-1,4,2).copy(); q[...,1]*=1.5
            for f in q: cv2.fillPoly(m,[np.round((f*[W,H]-.5)*s).astype(np.int32)],255,cv2.LINE_8,4)
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)); n,lab=cv2.connectedComponents(m); a=np.bincount(lab.ravel()); a[0]=0; head=lab==a.argmax(); y0=int(.862*H); neck=(m>0)&~head; neck[:y0-8]=False
    edge=head&~cv2.erode(head.astype(np.uint8),np.ones((41,41),np.uint8)).astype(bool); yy,xx=np.mgrid[:H,:W]; nape=edge&(yy>.60*H)&((xx<.15*W)|(xx>.85*W)); o=t.astype(np.float32)
    if neck.any() and nape.any(): r=np.clip(np.median(t[nape],0)/np.maximum(np.median(t[neck],0),1),.45,1.1); w=cv2.GaussianBlur(cv2.dilate(neck.astype(np.uint8),np.ones((25,25),np.uint8)).astype(np.float32),(0,0),4)[...,None]; o*=1+(r-1)*w
    ins=cv2.erode(m,np.ones((9,9),np.uint8))>0; far=cv2.erode(m,np.ones((61,61),np.uint8))>0; ins&=far|(xx>.09*W)&(xx<.91*W)|(yy>.655*H); d,ix=ni.distance_transform_edt(~ins,return_indices=True); eyes=(yy>.855*H)&(xx<.30*W); k=(~ins)&(d<70)&~eyes; b=cv2.GaussianBlur(o,(0,0),1.2); o[k]=b[ix[0][k],ix[1][k]]
    cv2.imwrite(p,np.clip(o,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,92,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
if __name__=='__main__':
    for i in range(15): run(i)
