import sys; sys.path[:0]=['/home/claude/work','/home/claude/tvinktvink50gg-ui/escape-from-zone-/dev/src/guns']
import pickle,numpy as np,cv2,fx62
p=pickle.load(open('parts.pkl','rb')); A=cv2.imread('atlas.png',-1); 
z=(A[...,:3].max(2)<4).astype(np.uint8); d,l=cv2.distanceTransformWithLabels(z,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.where(z==0); lut=np.zeros((l.max()+1,2),int); lut[l[ys,xs]]=np.c_[ys,xs]; f=(z>0)&(d<24); q=lut[l[f]]; A[f,:3]=A[q[:,0],q[:,1],:3]   # поля вокруг кусков развёртки
s=fx62.strip(); s[...,3]=np.where(s[...,3]>90,255,0); A[2980:3044,5120:6144]=s
fx62.DEPTH=1; F=fx62.build(); F.pop('boltfx_illuminated',None)   # летящий сгусток убран
for k,v in F.items(): v=v.copy(); v[...,3]=5120/6144+(v[...,3]%1)/6; v[...,4]=(2980+v[...,4]*64)/3072; p[k]=v
o={}
for k,T in p.items():
    u,i=np.unique(np.round(T.reshape(-1,8),5),axis=0,return_inverse=True); i=i.reshape(-1,3); o[k+'|V']=u.astype(np.float32); o[k+'|I']=i.astype(np.int32)
np.savez_compressed('kit/gauss62/gauss62.npz',**o); cv2.imwrite('kit/gauss62/gauss62_atlas.png',A)
