import cv2,sys,numpy as np
n,t0,t1,k=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]); v=cv2.VideoCapture(f'/tmp/lab/{n}.mp4'); O=[]
F=[]
while True:
    r,f=v.read()
    if not r: break
    F.append(f)
for t in np.linspace(t0,t1,k):
    f=cv2.resize(F[min(len(F)-1,int(t*20))],(480,270),interpolation=cv2.INTER_AREA); cv2.putText(f,f'{t:.2f}',(6,20),0,.6,(255,255,255),2); O.append(f)
while len(O)%4: O.append(O[0]*0)
print(len(F)); cv2.imwrite(f'/tmp/{n}.jpg',np.vstack([np.hstack(O[i:i+4]) for i in range(0,len(O),4)]),[1,85])
