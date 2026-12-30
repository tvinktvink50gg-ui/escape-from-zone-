"""силуэты пустых ячеек одежды → inv/res/assets/stalinv/textures/slot (светлые, окно красит само)"""
import cv2,os,numpy as np; R='/home/claude/gz/dev/src/'; I=R+'armor/pkg/assets/stalarmor/textures/item/'; O=R+'inv/res/assets/stalinv/textures/slot/'; os.makedirs(O,exist_ok=True)
def sil(x,p):
    a=x[...,3].astype(np.float32)/255; a=np.clip((a-.5)*2+.5,0,1)*(x[...,:3].max(2)>16); g=x[...,:3].astype(np.float32).mean(2); ys,xs=np.where(a>.5); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1; n=max(y1-y0,x1-x0); q=np.zeros((n,n,2),np.float32); v=a[y0:y1,x0:x1]; w=g[y0:y1,x0:x1]; lo,hi=np.percentile(w[v>.5],(5,92)); w=np.clip((w-lo)/(hi-lo+1),0,1); b,c=(n-v.shape[0])//2,(n-v.shape[1])//2; q[b:b+v.shape[0],c:c+v.shape[1],0]=v; q[b:b+v.shape[0],c:c+v.shape[1],1]=w
    q=cv2.resize(q,(60,60),interpolation=cv2.INTER_AREA); o=np.zeros((64,64,4),np.uint8); c=115+140*q[...,1]; o[2:62,2:62,:3]=c[...,None]; o[2:62,2:62,3]=q[...,0]*255; cv2.imwrite(O+p+'.png',o)
for k,f in dict(helmet='steel',mask='pmk',vest='plate_olive',rig='chest_khaki').items(): sil(cv2.imread(I+f+'.png',-1),k)
sil(cv2.imread('/home/claude/w/gear/icons/loner_5.png',-1),'suit')
g=np.zeros((256,256,4),np.uint8); W=(200,200,200,255); cv2.ellipse(g,(120,150),(62,80),0,0,360,W,-1,cv2.LINE_AA); cv2.rectangle(g,(98,44),(142,82),(150,150,150,255),-1); cv2.ellipse(g,(170,60),(26,26),0,0,360,(230,230,230,255),9,cv2.LINE_AA); cv2.line(g,(120,40),(196,120),(240,240,240,255),14,cv2.LINE_AA)
for y in (120,150,180): cv2.line(g,(62,y),(178,y),(110,110,110,255),6,cv2.LINE_AA)
for x in (100,140): cv2.line(g,(x,82),(x,224),(110,110,110,255),6,cv2.LINE_AA)
sil(g,'grenade'); r=[cv2.imread(O+k+'.png',-1) for k in 'helmet mask suit vest rig grenade'.split()]; cv2.imwrite('/tmp/a.jpg',cv2.resize(np.hstack([(x[...,:3]*(x[...,3:]/255.)+18*(1-x[...,3:]/255.)).astype(np.uint8) for x in r]),None,fx=3,fy=3,interpolation=0))
