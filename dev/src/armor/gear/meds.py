"""медицина в общем стиле: значки 144×144 → icons/stalarts_med/<ид>.png"""
from lib import *; import gear as GR; D='/home/claude/w/gear/icons_med/'; os.makedirs(D,exist_ok=True)
MT.update(redp=('#8e1f1c',.12,.5,('#c06a5a',.5),.3),whitep=('#c9c7bd',.10,.45,('#e8e6dc',.3),.35),yellow=('#c99a1e',.12,.5,('#e6c867',.5),.3),olive=('#4b5236',.2,.05,('#6e7352',.3),.3),gauze=('#cfc9b6',.12,.02,('#e6e0cc',.2),.25),orangep=('#b8581a',.10,.8,('#e09a5a',.4),.2),green=('#2f6b3f',.12,.5,('#79a883',.4),.25),blue=('#234f86',.12,.6,('#7fa3cc',.4),.2),foil=('#a9adb0',.2,1.,('#dcdfe0',.4),.15),clearg=('#7d98a0',.05,1.,('#cfe0e4',.4),.05))
cross=lambda g,cx,cy,a,b:np.minimum(np.maximum(np.abs(g.X-cx)-a,np.abs(g.Y-cy)-b),np.maximum(np.abs(g.X-cx)-b,np.abs(g.Y-cy)-a))
A=((-15,-8,-15),(15,26,17))
def medkit():
    t=Item(); c=(0,8,0); t.add('redp',*A,lambda g:np.maximum(box(g,c,(11,8,4.4),1.6),-(np.maximum(np.abs(g.Z)-.18,-box(g,c,(10.6,7.6,9),1.6)-0)))); t.add('whitep',*A,lambda g:np.maximum(np.abs(g.Z-4.4)-.28,cross(g,0,7.6,4.4,1.5))); t.both('foil',*A,lambda g:box(g,(6.8,15.9,0),(1.5,.9,1.6),.25)); t.add('black',*A,lambda g:np.minimum(cap(g,curve([(-3.6,15.8,0),(-3.4,18.4,0),(3.4,18.4,0),(3.6,15.8,0)],12),.75),9)); t.both('redp',*A,lambda g:box(g,(9.6,8,3.9),(.5,6.6,.9),.3)); return t,'medkit'
def army():
    t=Item(); c=(0,7.5,0); w=lambda g:.10*np.sin(g.X*1.1+np.sin(g.Y*.9)*1.5); t.add('olive',*A,lambda g:box(g,c,(10.4,8.4,4.2),2.4)+w(g)); t.add('olive',*A,lambda g:box(g,(0,12.2,1.6),(10.8,4.6,3.8),1.8)+w(g)); t.add('redp',*A,lambda g:np.maximum(np.abs(g.Z-5.35)-.3,np.sqrt(g.X**2+(g.Y-11.8)**2)-3.4)); t.add('whitep',*A,lambda g:np.maximum(np.abs(g.Z-5.5)-.32,cross(g,0,11.8,2.3,.8))); t.both('strap',*A,lambda g:np.maximum(np.abs(box(g,c,(10.6,8.6,4.6),2.4)-.35)-.35,np.abs(g.X-6.8)-1.0)); t.both('black',*A,lambda g:box(g,(6.8,5.6,4.9),(1.7,1.3,.9),.35)); t.add('strap',*A,lambda g:cap(g,curve([(-3.4,15.6,0),(-3,18.0,0),(3,18.0,0),(3.4,15.6,0)],12),.6)); return t,'army_medkit'
def sci():
    t=Item(); c=(0,8,0); t.add('yellow',*A,lambda g:np.maximum(box(g,c,(11.4,7.8,4.6),.9),-np.maximum(np.abs(g.Z)-.2,-box(g,c,(11.0,7.4,9),.9)))); t.both('black',*A,lambda g:np.minimum(box(g,(10.6,8,0),(1.3,8.2,4.9),.5),box(g,(5.6,15.7,0),(1.4,.9,1.8),.2))); t.add('whitep',*A,lambda g:box(g,(0,8.6,4.6),(5.4,4.2,.35),.2)); t.add('blue',*A,lambda g:np.maximum(np.abs(g.Z-4.95)-.3,cross(g,0,8.6,2.9,1.0))); t.add('black',*A,lambda g:np.maximum(np.abs(g.Z-4.7)-.25,np.maximum(np.abs(g.Y-2.4)-1.0,np.abs(((g.X+g.Y)/2.4)%1-.5)*2.4-.62)+np.where(np.abs(g.X)<8.6,0,9))); t.add('black',*A,lambda g:cap(g,curve([(-3.8,15.4,0),(-3.4,18.,0),(3.4,18.,0),(3.8,15.4,0)],12),.8)); return t,'science_medkit'
def bandage():
    t=Item(); f=lambda g:np.sqrt((g.X+2.5)**2+(g.Y-9)**2); t.add('gauze',*A,lambda g:np.maximum(np.maximum(f(g)-7.4+.16*np.cos((f(g)+np.arctan2(g.Y-9,g.X+2.5)/np.pi*.4)*7.5),1.5-f(g)),np.abs(g.Z)-4.4)); t.add('gauze',*A,lambda g:np.maximum(np.maximum(np.abs(g.Y-1.75-.25*np.sin(g.X*.6))-.28,np.abs(g.Z)-4.3),np.abs(g.X-5.4)-7.6)); t.add('redp',*A,lambda g:np.maximum(np.abs(f(g)-7.55)-.22,np.abs(g.Z)-1.0)); return t,'bandage'
def antirad():
    t=Item(); a=np.array([0,-1.,0]); u=(0,1,0); t.add('orangep',*A,lambda g:lat(g,a,u,[(0,14.5,6.0),(14.2,15.4,5.2)],.5)); t.add('whitep',*A,lambda g:lat(g,a+np.array([0,15.2,0]),u,[(0,4.6,6.5)],.6)+.12*np.cos(np.arctan2(g.X,g.Z)*28)); t.add('whitep',*A,lambda g:np.maximum(np.abs(np.sqrt(g.X**2+g.Z**2)-6.0)-.22,np.abs(g.Y-6)-4.2)); R=lambda g:np.sqrt(g.X**2+(g.Y-6)**2); th=lambda g:np.abs((np.arctan2(g.X,g.Y-6)/(2*np.pi/3)+.5)%1-.5)
    t.add('black',*A,lambda g:np.maximum(np.maximum(np.abs(np.sqrt(g.X**2+g.Z**2)-6.2)-.22,-g.Z),np.minimum(R(g)-.6,np.maximum(np.maximum(R(g)-3.1,1.1-R(g)),(th(g)-.25)*4)))); return t,'antirad'
def antidote():
    t=Item(); d=nrm((.55,.83,0)); a=np.array([-6.5,-2.,0]); t.add('green',*A,lambda g:lat(g,a+d*4,d,[(0,13,2.6),(0,1.,3.0),(12,13,3.0)],.4)); t.add('foil',*A,lambda g:lat(g,a,d,[(0,4.2,1.0),(2.6,4.4,1.9)],.2)); t.add('foil',*A,lambda g:cyl(g,a-d*4.5,d,5.5,.28,.05)); t.add('clearg',*A,lambda g:np.maximum(lat(g,a+d*6.6,d,[(0,7,2.8)],.3),2.0-g.Z)); t.add('orangep',*A,lambda g:lat(g,a+d*17,d,[(0,2.2,2.0),(2.0,3.4,2.9)],.35)); t.add('whitep',*A,lambda g:np.maximum(lat(g,a+d*15,d,[(0,1.2,2.75)],.1),-g.Z)); return t,'antidote'
def psy():
    t=Item(); c=(0,8,0); t.add('blue',*A,lambda g:box(g,(-1.5,7.5,-1),(8.6,7.6,2.6),.35)); t.add('whitep',*A,lambda g:box(g,(-1.5,10.6,1.7),(8.65,2.2,.25),.1)); t.add('foil',*A,lambda g:box(g,(3.2,4.6,3.2),(8.2,5.4,.35),.2,ry(0)))
    for i in range(4):
        for j in range(2): t.add('clearg' if (i+j)%5 else 'dark',*A,lambda g,i=i,j=j:ell(g,(-2.6+i*3.9,2.2+j*4.8,3.5),(1.35,1.9,1.1)))
    return t,'psy_block'
def bolt():
    t=Item(); d=nrm((.62,.78,0)); a=np.array([-7,-2.,0]); u=nrm(np.cross(d,[0,0,1])); v=np.array([0,0,1.]); hexf=lambda g,r:np.maximum.reduce([np.abs((g.X-a[0])*n[0]+(g.Y-a[1])*n[1]+(g.Z-a[2])*n[2])-r for n in (u,u*.5+v*.866,u*.5-v*.866)]); T=lambda g:(g.X-a[0])*d[0]+(g.Y-a[1])*d[1]+(g.Z-a[2])*d[2]; t.add('steel',*A,lambda g:np.maximum(hexf(g,4.0),np.abs(T(g)-18.5)-1.7)); ph=lambda g:np.arctan2((g.X-a[0])*u[0]+(g.Y-a[1])*u[1]+(g.Z-a[2])*u[2],g.Z)/(2*np.pi)
    t.add('steel',*A,lambda g:cyl(g,a,d,18,2.3,.3)+.22*np.cos((T(g)/1.3+ph(g))*2*np.pi)*(T(g)<11)); t.add('steel',*A,lambda g:np.maximum(hexf(g,3.7),np.abs(T(g)-5.5)-1.5)); return t,'bolt'
R=[]
for f in (medkit,army,sci,bandage,antirad,antidote,psy,bolt):
    t,n=f(); F=t.field(); V,T=mesh(F,9000); vm,ix,uv,im=bake(t,F,V,T,1024); X=soup_(F,V,ix,uv,vm); X[:,:3]*=np.array([1,-1,-1])*.05; X[:,5:]*=[1,-1,-1]; x=GR.icon(X,im,e=(.42,.34,1.),fill=.88); cv2.imwrite(D+n+'.png',x); a=x[...,3:]/255.; R.append((x[...,:3]*a+22*(1-a)).astype(np.uint8))
cv2.imwrite('/tmp/meds.jpg',np.hstack(R))
import glob
G=[]
for f in sorted(glob.glob(R0+'inv/res/assets/stalinv/textures/gun/*.png'))[:12]: x=cv2.imread(f,-1); y=GR.finish(x); b=lambda q:cv2.copyMakeBorder((q[...,:3]*(q[...,3:]/255.)+22*(1-q[...,3:]/255.)).astype(np.uint8),0,max(0,110-q.shape[0]),0,max(0,300-q.shape[1]),cv2.BORDER_CONSTANT,value=(22,22,22))[:110,:300]; G.append(np.vstack([b(x),b(y)]))
cv2.imwrite('/tmp/guns.jpg',np.vstack([np.hstack(G[i:i+4]) for i in range(0,12,4)]))
