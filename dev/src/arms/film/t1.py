from film import *
import sys
g,an=sys.argv[1],sys.argv[2]; ts=[float(x) for x in sys.argv[3].split(',')]; F=Film('/tmp/zg65',g,sys.argv[4] if len(sys.argv)>4 else 'olive'); R=[]
for t in ts:
    a=F.shot(an,t,640,400); i=F.info; c=(i[0]['W']+i[1]['W']*[-1,1,1])/2
    b=F.shot(an,t,640,400,eye=c+[-.55,.12,.12],look=c,fov=50); d=F.shot(an,t,640,400,eye=c+[-.12,-.5,.15],look=c,fov=50)
    for k,q in enumerate(i): r=Rt.from_matrix(q['R']); H=F.A.H0; e=Rt.from_matrix(q['R']).as_rotvec(degrees=True); cv2.putText(a,f"{'RL'[k]} wrist {np.degrees(np.arccos(np.clip((np.trace(q['R'])-1)/2,-1,1))):.0f} tw {np.degrees(q['tw']):.0f} over {q['over']*100:.0f}cm",(6,18+k*18),0,.5,(255,255,255),1,cv2.LINE_AA)
    R.append(np.hstack([a,b,d]))
cv2.imwrite('/tmp/t1.jpg',np.vstack(R),[cv2.IMWRITE_JPEG_QUALITY,88])
