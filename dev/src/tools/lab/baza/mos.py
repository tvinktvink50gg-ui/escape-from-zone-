import cv2,sys,numpy as np
L=sys.argv[2:]; R=[]
for n in L:
    im=cv2.imread(f'/tmp/lab/{n}.png'); im=np.zeros((720,1280,3),np.uint8) if im is None else im; im=cv2.resize(im,(960,540),interpolation=cv2.INTER_AREA); cv2.putText(im,n,(8,26),0,.8,(0,255,255),2); R.append(im)
if len(R)%2: R.append(np.zeros_like(R[0]))
cv2.imwrite(sys.argv[1],np.concatenate([np.concatenate(R[i:i+2],1) for i in range(0,len(R),2)]),[1,86])
