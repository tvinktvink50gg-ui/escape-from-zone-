import sys,numpy as np;sys.path.insert(0,'/tmp')
from rend import load,acc,render
from PIL import Image
j,B=load(sys.argv[1]);tex=Image.open(sys.argv[2])
PIV=[(0,0,0),(0,0,0),(-5,2,0),(5,2,0),(-1.9,12,0),(1.9,12,0)]
COL=[(220,60,60),(60,200,60),(60,60,230),(230,200,40),(200,60,220),(40,200,220)]
def build(ang,color):
    Ps=[];Ns=[];Us=[];Is=[];off=0;texs=[]
    for p in range(6):
        pr=j['meshes'][p]['primitives'][0]['attributes']
        L=acc(j,B,pr['POSITION']).astype(float);N=acc(j,B,pr['NORMAL']).astype(float);U=acc(j,B,pr['TEXCOORD_0']).copy();I=acc(j,B,j['meshes'][p]['primitives'][0]['indices'])
        if color: U=np.tile(np.array([[(p+0.5)/6,0.5]]),(len(L),1))
        a=ang[p];c,s=np.cos(a),np.sin(a);R=np.array([[1,0,0],[0,c,-s],[0,s,c]])
        L=L@R.T;N=N@R.T;px,py,pz=PIV[p]
        Ps.append(np.stack([L[:,0]+px/16,1.5-(L[:,1]+py/16),-L[:,2]],1));Ns.append(np.stack([N[:,0],-N[:,1],-N[:,2]],1));Us.append(U);Is.append(I+off);off+=len(L)
    return np.concatenate(Ps),np.concatenate(Ns),np.concatenate(Us),np.concatenate(Is)
ctex=Image.new('RGB',(6,1));[ctex.putpixel((p,0),COL[p]) for p in range(6)]
aim=[0,0,-1.5,-1.5,0,0]
o=Image.new('RGB',(1600,400))
for k,(ang,y,col) in enumerate([([0]*6,0,True),(aim,0,True),(aim,np.pi/2,False),(aim,np.pi*0.8,False)]):
    P,N,U,I=build(ang,col);o.paste(render(P,N,U,I,ctex if col else tex,y,S=400,zoom=0.95,cy=1.12),(400*k,0))
o.save(sys.argv[3])
