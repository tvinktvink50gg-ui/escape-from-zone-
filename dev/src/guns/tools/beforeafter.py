"""Было | стало, крупно как в руках и сбоку: OLD=<пак> NEW=<пак> python3 beforeafter.py <лист.jpg> <ид …>"""
import os,sys; os.environ['RLIGHT']='1'; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); A=os.environ.get('OLD','/tmp/zg'); B=os.environ.get('NEW','/tmp/zn')
import packview as pv, numpy as np, cv2
def fp(pk,g,w=900,h=560):
    T,tex,V=pv.load(pk,g); e=np.array(V['idle_view'],float); im=pv.render(T,tex,e,e+[-4.3,-5.0,-20.],36,w*2,h*2,-1); im=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)[:,::-1].copy(); cv2.putText(im,g,(6,20),0,.6,(0,0,230),1); return im
def sd(pk,g,w=900,h=300):
    T,tex,V=pv.load(pk,g); lo,hi=T[:,:3].min(0),T[:,:3].max(0); c=(lo+hi)/2; n=hi[2]-lo[2]; e=np.array([1,.30,.25]); e/=np.linalg.norm(e); im=pv.render(T,tex,c+e*n*1.25,c,24,w*2,h*2,-1); return cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)[:,::-1]
R=[]
for g in sys.argv[2:]: R.append(np.hstack([np.vstack([fp(A,g),sd(A,g)]),np.vstack([fp(B,g),sd(B,g)])]))
cv2.imwrite(sys.argv[1],np.vstack(R),[cv2.IMWRITE_JPEG_QUALITY,88])
