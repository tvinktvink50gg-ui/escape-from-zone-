import sys,numpy as np;sys.path.insert(0,'/tmp')
from rend import load,acc,render
from PIL import Image
j,B=load(sys.argv[1]);tex=Image.open(sys.argv[2])
PIV=[(0,0,0),(0,0,0),(-5,2,0),(5,2,0),(-1.9,12,0),(1.9,12,0)]
def build(ang):
    Ps=[];Ns=[];Us=[];Is=[];off=0
    for p in range(6):
        pr=j['meshes'][p]['primitives'][0]['attributes']
        L=acc(j,B,pr['POSITION']).astype(float);N=acc(j,B,pr['NORMAL']).astype(float);U=acc(j,B,pr['TEXCOORD_0']);I=acc(j,B,j['meshes'][p]['primitives'][0]['indices'])
        a=ang[p];c,s=np.cos(a),np.sin(a);R=np.array([[1,0,0],[0,c,-s],[0,s,c]])
        L=L@R.T;N=N@R.T;px,py,pz=PIV[p]
        Ps.append(np.stack([L[:,0]+px/16,1.5-(L[:,1]+py/16),-L[:,2]],1));Ns.append(np.stack([N[:,0],-N[:,1],-N[:,2]],1));Us.append(U);Is.append(I+off);off+=len(L)
    return np.concatenate(Ps),np.concatenate(Ns),np.concatenate(Us),np.concatenate(Is)
o=Image.new('RGB',(1600,400))
for k,(ang,y) in enumerate([([0]*6,0),([0]*6,np.pi),([0.3,0,-0.7,0.7,0.6,-0.6],0),([0.3,0,-0.7,0.7,0.6,-0.6],np.pi/2*0.8)]):
    P,N,U,I=build(ang);o.paste(render(P,N,U,I,tex,y,S=400,zoom=0.95,cy=1.12),(400*k,0))
o.save(sys.argv[3])
