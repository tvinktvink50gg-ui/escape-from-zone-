import sys; sys.path[:0]=['/home/claude/w/face']
import body as BD, numpy as np
P=BD.make('camo',BD.OUTF['camo'],.35,geo=True); V=[];N=[];W=[]
for k,Q,U,F,w,c,_ in P: n=BD.normals(Q,F); i=np.unique(F[:,:,0]); V.append(Q[i]); N.append(n[i]); W.append(w[i])
V=np.vstack(V);N=np.vstack(N);W=np.vstack(W); np.savez('/home/claude/w/gear/bodysurf.npz',V=V,N=N,W=W)
b=W.argmax(1)
for k,ys in ((1,range(0,13,2)),(3,range(0,16,2)),(5,range(12,27,2))):
    for y in ys:
        m=(b==k)&(np.abs(V[:,1]-y)<.5)
        if m.sum(): print(k,y,'x',V[m][:,0].min().round(2),V[m][:,0].max().round(2),'z',V[m][:,2].min().round(2),V[m][:,2].max().round(2))
