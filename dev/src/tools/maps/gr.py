import cv2,numpy as np,sys
cv2.setNumThreads(1); n=sys.argv[2:]; a=[cv2.resize(cv2.imread(f'/tmp/lab/{i}.png'),(960,540),interpolation=cv2.INTER_AREA) for i in n]
if len(a)%2: a.append(a[0]*0)
cv2.imwrite(sys.argv[1],np.vstack([np.hstack(a[i:i+2]) for i in range(0,len(a),2)]))
