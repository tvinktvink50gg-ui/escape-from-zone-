import sys;sys.path.insert(0,'tools'); import packpatch as pp, numpy as np
W,r,yb,ytop=float(sys.argv[1]),float(sys.argv[2]),6.9,8.5
geo=pp.load('/tmp/zgp','as_val'); BN=('barrel','handguard_default')
for z0 in (-7.1,-6.1,-5.1): pp.cut_z(geo,z0,(-2,2,5.5,9.7),BN)
B=[b for b in geo['minecraft:geometry'][0]['bones'] if b['name'] in BN]
tris=[]
for b in B:
  P=np.array(b['poly_mesh']['positions'])
  for q in b['poly_mesh']['polys']:
    k=[c[0] for c in q]
    for t in ((k[0],k[1],k[2]),(k[0],k[2],k[3])):
      if len(set(t))==3: tris.append(P[list(t)])
T=np.array(tris); c=T.mean(1); T=T[(c[:,2]>-10)&(c[:,2]<-3.8)&(c[:,1]>5.3)]
A,Bv,C=T[:,0],T[:,1],T[:,2]
def outer(y,z,s):
  # ray along s*x from x=0 at (y,z): barycentric in yz
  v0=Bv[:,1:]-A[:,1:]; v1=C[:,1:]-A[:,1:]; v2=np.array([y,z])-A[:,1:]
  d=v0[:,0]*v1[:,1]-v0[:,1]*v1[:,0]; ok=abs(d)>1e-12
  u=np.where(ok,(v2[:,0]*v1[:,1]-v2[:,1]*v1[:,0])/np.where(ok,d,1),-1); w=np.where(ok,(v0[:,0]*v2[:,1]-v0[:,1]*v2[:,0])/np.where(ok,d,1),-1)
  h=ok&(u>=-1e-6)&(w>=-1e-6)&(u+w<=1+1e-6); x=A[:,0]+u*(Bv[:,0]-A[:,0])+w*(C[:,0]-A[:,0])
  x=x[h]*s; return x.max() if len(x) else None
a=0.55; n=0
for b in B:
  for p in b['poly_mesh']['positions']:
    x,y,z=p
    if not(-9.75<=z<=-4.0 and 5.5<=y<=9.6 and abs(x)>a): continue
    s=np.sign(x); o=outer(y,z,s)
    if o is None or o<=a+1e-3: continue
    o=max(o,abs(x))
    wz=np.clip(min((z+9.75)/1.2,(-4.0-z)/1.2),0,1); wz=wz*wz*(3-2*wz)
    if y<yb: Tt=o
    elif y<yb+r: Tt=W-r+np.sqrt(max(0,r*r-(yb+r-y)**2))
    elif y<=ytop: Tt=W
    else: Tt=max(o,o+(W-o)*np.clip(1-(y-ytop)/0.5,0,1))
    Tf=o+(Tt-o)*wz; p[0]=s*(a+(abs(x)-a)*(Tf-a)/(o-a)); n+=1
print(n); pp.save('/tmp/zgp','as_val',geo)
