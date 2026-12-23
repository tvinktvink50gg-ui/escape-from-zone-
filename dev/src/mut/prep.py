from view import *; from scipy.cluster.vq import kmeans2
Q=['wolf','deer','blind_dog','chimera','flesh','boar','rat','snork','pseudogiant']
YAW=dict(chimera=-81.,pseudogiant=-32.,rat=-3.)
def straight(k):
    P,T,N,I,im=load(k); y0=P[:,1].min(); low=P[P[:,1]<y0+.07][:,[0,2]]; n=4 if k in Q else 2; best=None
    for s in range(12):
        c,l=kmeans2(low,n,seed=s,minit='++'); d=((low-c[l])**2).sum()
        if best is None or d<best[0]: best=(d,c)
    c=best[1]
    if n==4:
        # пары: перебор разбиения на перёд/зад с почти параллельными поперечинами
        o=None
        for i in range(1,4):
            a=[0,i]; b=[j for j in range(4) if j not in a]
            for f,h in ((a,b),(b,a)):
                ax=c[f].mean(0)-c[h].mean(0); L=np.linalg.norm(ax); ax/=L; w=abs(np.dot(c[f][0]-c[f][1],ax))+abs(np.dot(c[h][0]-c[h][1],ax))
                if ax[1]<.4: continue
                sc=w-.2*L
                if o is None or sc<o[0]: o=(sc,ax,c[f],c[h])
        ax=o[1]
    else: d=c[0]-c[1]; ax=np.array([-d[1],d[0]]); ax/=np.linalg.norm(ax); ax=ax if ax[1]>0 else -ax; ax=np.array([0,1.]) if k!='tushkan'  else ax
    ax=ax if k not in YAW else np.array([np.sin(np.radians(YAW[k])),np.cos(np.radians(YAW[k]))])
    a=np.arctan2(ax[0],ax[1]); R=np.array([[np.cos(a),0,-np.sin(a)],[0,1,0],[np.sin(a),0,np.cos(a)]]); P=P@R.T; N=N@R.T; m=c@R[[0,2]][:,[0,2]].T; P[:,0]-=m[:,0].mean(); P[:,2]-=m[:,1].mean(); P[:,1]-=y0
    m-= m.mean(0); print(k,'yaw',round(float(np.degrees(a)),1),'feet',m.round(2).tolist(),P.min(0).round(2),P.max(0).round(2)); return P,T,N,I,im
if __name__=='__main__':
    for k in sys.argv[1:]:
        P,T,N,I,im=straight(k); s=1.9/max(np.ptp(P[:,1]),np.ptp(P[:,2]),np.ptp(P[:,0])); P2=P.copy(); P2[:,1]-=.95
        S=grid(ortho(P2,T,N,I,im,'side')); f=grid(ortho(P2,T,N,I,im,'front')); cv2.putText(S,k,(280,600),0,.6,(255,0,0),2); cv2.imwrite(f'/tmp/v_{k}.png',np.hstack([S,f]))
