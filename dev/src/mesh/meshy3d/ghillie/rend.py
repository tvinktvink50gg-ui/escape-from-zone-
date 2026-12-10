import json,struct,numpy as np,io,sys
from PIL import Image
def load(fn):
    d=open(fn,'rb').read();l=struct.unpack('<I',d[12:16])[0];j=json.loads(d[20:20+l]);bo=20+l;B=d[bo+8:];return j,B
def acc(j,B,i):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];n={'VEC2':2,'VEC3':3,'SCALAR':1}[a['type']]
    dt={5126:np.float32,5125:np.uint32,5123:np.uint16}[a['componentType']]
    r=np.frombuffer(B,dt,a['count']*n,v.get('byteOffset',0)+a.get('byteOffset',0));return r.reshape(-1,n) if n>1 else r
def render(P,N,UV,I,tex,yaw,S=420,zoom=1.0,cy=1.06):
    tex=np.asarray(tex.convert('RGB')).astype(np.float32);th,tw=tex.shape[:2]
    c,s=np.cos(yaw),np.sin(yaw);R=np.array([[c,0,s],[0,1,0],[-s,0,c]])
    Q=P@R.T;NN=N@R.T
    sc=S/2.3*zoom
    X=S/2+Q[:,0]*sc;Y=S/2-(Q[:,1]-cy)*sc;Z=Q[:,2]
    img=np.full((S,S,3),40.0);zb=np.full((S,S),-1e9)
    T=I.reshape(-1,3)
    L=np.array([0.3,0.5,0.8]);L/=np.linalg.norm(L)
    import os
    CULL=int(os.environ.get('CULL','0'))
    for t in T:
        xs,ys=X[t],Y[t]
        if CULL and CULL*((xs[1]-xs[0])*(ys[2]-ys[0])-(xs[2]-xs[0])*(ys[1]-ys[0]))>0: continue
        x0,x1=int(max(0,xs.min())),int(min(S-1,xs.max()+1));y0,y1=int(max(0,ys.min())),int(min(S-1,ys.max()+1))
        if x1<x0 or y1<y0: continue
        gx,gy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
        d=(ys[1]-ys[2])*(xs[0]-xs[2])+(xs[2]-xs[1])*(ys[0]-ys[2])
        if abs(d)<1e-9: continue
        a=((ys[1]-ys[2])*(gx-xs[2])+(xs[2]-xs[1])*(gy-ys[2]))/d;b=((ys[2]-ys[0])*(gx-xs[2])+(xs[0]-xs[2])*(gy-ys[2]))/d;g=1-a-b
        m=(a>=-1e-4)&(b>=-1e-4)&(g>=-1e-4)
        if not m.any(): continue
        z=a*Z[t[0]]+b*Z[t[1]]+g*Z[t[2]]
        sub=zb[y0:y1+1,x0:x1+1];m&=z>sub
        if not m.any(): continue
        u=a*UV[t[0],0]+b*UV[t[1],0]+g*UV[t[2],0];v=a*UV[t[0],1]+b*UV[t[1],1]+g*UV[t[2],1]
        col=tex[np.clip((v*th).astype(int),0,th-1),np.clip((u*tw).astype(int),0,tw-1)]
        n=NN[t].mean(0);n/=np.linalg.norm(n)+1e-9;sh=0.55+0.45*abs(n@L)
        sub[m]=z[m];img[y0:y1+1,x0:x1+1][m]=col[m]*sh
    return Image.fromarray(np.clip(img,0,255).astype(np.uint8))
if __name__=='__main__':
    j,B=load(sys.argv[1]);pr=j['meshes'][0]['primitives'][0]['attributes']
    P=acc(j,B,pr['POSITION']);N=acc(j,B,pr['NORMAL']);UV=acc(j,B,pr['TEXCOORD_0']);I=acc(j,B,j['meshes'][0]['primitives'][0]['indices'])
    texs=[Image.open(f) for f in sys.argv[3:]]
    zoom=float(__import__('os').environ.get('ZOOM','1'));cy=float(__import__('os').environ.get('CY','1.06'))
    rows=[]
    for t in texs:
        ims=[render(P,N,UV,I,t,y,zoom=zoom,cy=cy) for y in (np.pi,np.pi*0.75,0)]
        row=Image.new('RGB',(420*3,420));[row.paste(im,(420*k,0)) for k,im in enumerate(ims)];rows.append(row)
    out=Image.new('RGB',(1260,420*len(rows)));[out.paste(r,(0,420*k)) for k,r in enumerate(rows)];out.save(sys.argv[2])
