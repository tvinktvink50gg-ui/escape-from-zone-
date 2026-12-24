"""Навесное на тело: экзоскелет, баллоны, рюкзак. python3 bodygear.py → gear/{exoframe,tanks,pack}.bin, textures/gear/<ид>.jpg
Единицы u = 1/5 точки (x вправо, y вверх, z вперёд); кости: 1 торс, 2/3 правая/левая рука, 4/5 ноги (ниже колена/локтя сетка гнётся вместе с суставом)."""
import lib; from scipy.spatial import cKDTree; K=5.
lib.CV=.85; lib.VX=.5; lib.LO=np_LO=__import__('numpy').array([-45.,-135.,-42.]); lib.HI=lib.np.array([45.,12.,36.]); lib.SH=lib.np.round((lib.HI-lib.LO)/lib.VX).astype(int); lib.SM.clear()
import gear as GR; from lib import *; VX,LO,HI,SH=lib.VX,lib.LO,lib.HI,lib.SH
import os.path
def bodyenv(arm=False):
    f=f'/home/claude/w/gear/bodyenv{int(arm)}.npy'
    if os.path.exists(f): return np.load(f)
    b=np.load('/home/claude/w/gear/bodysurf.npz'); w=b['W'][:,2:4].sum(1); m=w>.35 if arm else w<.6; V=b['V'][m]*K*[1,-1,-1]; N=b['N'][m]*[1,-1,-1]; t=cKDTree(V); ax=[LO[i]+(np.arange(SH[i])+.5)*VX for i in range(3)]; P=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3).astype(np.float32); d=np.empty(len(P),np.float32)
    for a in range(0,len(P),400000): q=P[a:a+400000]; r,i=t.query(q,3); s=((q[:,None]-V[i])*N[i]).sum(2).mean(1); d[a:a+400000]=np.where(s<0,-r[:,0],r[:,0])
    d=ni.gaussian_filter(d.reshape(tuple(SH)),2.); np.save(f,d); return d
ENVS=bodyenv(),bodyenv(True); lib.ENV=ENVS[0]; lib.env=lambda s=0:lib.ENV
def arm(on): lib.ENV=ENVS[int(on)]
Y=lambda px:-px*K
def exoframe():
    B={1:Item(),3:Item(),5:Item()}; t=B[1]
    # --- поясной обод, ранец-двигатель, спинной хребет, лямки
    t.add('steel',(-28,-64,-26),(28,-46,26),lambda g:np.maximum(np.abs(g.D()-1.0)-.9,np.abs(g.Y+54)-3.0)); t.add('paint',(-28,-64,-26),(28,-46,26),lambda g:np.maximum(np.abs(g.D()-1.9)-.7,np.maximum(np.abs(g.Y+54)-1.6,7-np.abs(g.X)))); t.add('black',(-9,-62,8),(9,-46,30),lambda g:smax(g.D()-3.4,box(g,(0,-54,16),(5.5,3.6,12),1.),.4))
    bz=-15.5; t.add('paint',(-18,-48,-40),(18,2,-10),lambda g:box(g,(0,-24,bz-8),(11.5,17.5,6.0),2.2)); t.add('black',(-18,-48,-44),(18,2,-10),lambda g:np.maximum(box(g,(0,-22,bz-13.6),(8.2,11.5,1.6),.8),-np.where(np.abs(((g.Y+22)/2.6+.5)%1-.5)<.22,box(g,(0,-22,bz-15.4),(6.8,9.6,1.2),.2),9))); t.both('can',(6,-46,-40),(20,0,-10),lambda g:lat(g,(14.2,-40,bz-8.5),(0,1,0),[(0,28,3.3),(2,3.2,3.7),(13,14.2,3.7),(24.5,25.7,3.7),(28,30,1.6)],.4)); t.both('steel',(5,-50,-42),(12,-36,-14),lambda g:lat(g,(8.6,-39.6,bz-14.2),(0,0,-1),[(0,1.6,1.7),(1.4,2.1,1.0)],.2)); t.add('red',(-3,-44,-42),(3,-34,-26),lambda g:cyl(g,(0,-38.6,bz-13.5),(0,0,-1),1.7,1.7,.3))
    t.add('steel',(-6,-60,-30),(6,4,-8),lambda g:np.minimum(box(g,(0,-28,-16.5),(2.2,28,1.6),.6),np.minimum.reduce([box(g,(0,y,-17.),(4.2,1.3,2.2),.5) for y in (-50,-42,-4)])))
    t.both('strap',(3,-46,-24),(24,6,24),lambda g:np.maximum(np.maximum(np.abs(g.D()-.7)-.6,np.abs(g.X-10.8+.06*(g.Y+20)*(g.Z>0))-2.2),np.where(g.Z>0,-g.Y-30,-g.Y-26))); t.both('steel',(3,-34,8),(20,-22,24),lambda g:np.maximum(np.abs(g.D()-1.4)-.7,box(g,(11.3,-28,16),(3.0,1.7,8),.5))); t.add('strap',(-14,-34,6),(14,-22,24),lambda g:np.maximum(np.abs(g.D()-.6)-.5,np.maximum(np.abs(g.Y+28)-1.3,np.abs(g.X)-11.5)))
    t.both('steel',(6,-10,-30),(28,8,2),lambda g:np.minimum(cap(g,curve([(2,-6,-18),(12,-1.5,-16.5),(21,-4.5,-10),(25.5,-8.5,-3)],8),1.25),box(g,(12,-1.8,-16.8),(2.2,1.8,1.6),.5)))
    # шарниры бедра — на торсе
    t.both('paint',(17,-64,-8),(28,-48,8),lambda g:lat(g,(18.5,-56.,0),(1,0,0),[(0,3.4,4.0),(2.6,4.4,2.6)],.4))
    # --- нога (левая, x>0); правая — отражение
    l=B[5]; hx,kx=21.8,19.9; ky=Y(18.6); ay=Y(24.4)
    l.add('steel',(15,-96,-6),(28,-54,7),lambda g:np.minimum(cap(g,[(hx,-57,0),(hx-.3,-76,0)],1.75),cap(g,[(hx-.3,-74,0),(kx+.6,ky,0)],1.1))); l.add('paint',(15,-80,-6),(28,-60,7),lambda g:lat(g,(hx,-60,0),(-.03,-1,0),[(0,13,2.35),(0,1.2,2.8),(12,13.2,2.8)],.3)); l.add('strap',(-2,-88,-16),(26,-66,14),lambda g:np.maximum(np.abs(g.D()-.7)-.65,np.maximum(np.abs(g.Y+80)-1.9,1.2-g.X))); l.add('paint',(4,-86,-12),(26,-72,14),lambda g:np.maximum(np.maximum(np.abs(g.D()-1.6)-.8,np.abs(g.Y+79)-3.6),14-g.X))
    l.add('paint',(14,-102,-8),(28,-84,8),lambda g:lat(g,(kx-1.9,ky,0),(1,0,0),[(0,3.6,4.2),(3.0,4.8,2.7)],.4)); l.add('steel',(14,-102,-8),(30,-84,8),lambda g:cyl(g,(kx+2.7,ky,0),(1,0,0),.8,1.2,.2)); l.add('paint',(1,-102,0),(20,-84,20),lambda g:np.maximum(np.maximum(np.abs(g.D()-1.7)-1.0,((g.X-10.2)/5.6)**2+((g.Y-ky-1)/6.4)**2-1),1.-g.Z)); l.add('strap',(1,-98,-12),(20,-88,16),lambda g:np.maximum(np.abs(g.D()-.6)-.5,np.abs(g.Y-ky)-1.2))
    l.add('steel',(13,-134,-7),(26,-90,7),lambda g:np.minimum(cap(g,[(kx,ky,0),(17.4,ay+3,-.5)],1.2),lat(g,(16.4,ay+2,-.5),(1,0,0),[(0,2.8,2.7),(2.4,3.4,1.5)],.3))); l.add('paint',(2,-120,-12),(24,-100,13),lambda g:np.maximum(np.maximum(np.abs(g.D()-1.3)-.8,np.abs(g.Y+110)-4.6),9.5-g.X)); l.add('strap',(2,-116,-12),(24,-104,13),lambda g:np.maximum(np.abs(g.D()-.6)-.5,np.abs(np.abs(g.Y+110)-2.4)-1.0)); l.add('steel',(2,-134,-9),(22,-118,16),lambda g:np.minimum(cap(g,[(17.6,ay+2,-.5),(16.6,-128.6,1.5)],1.0),np.maximum(box(g,(10.3,-129.6,3.0),(6.6,1.0,7.4),.4),-np.minimum.reduce([box(g,(10.3,-129.6,z),(4.2,3,.8),.2) for z in (-1.5,1.6,4.7,7.8)]))))
    # --- рука
    arm(1); a=B[3]; sx,ex=31.2,31.2; ey=Y(6.6); wy=Y(12.0)
    a.add('paint',(16,-22,-12),(36,2,13),lambda g:smax(smax(np.abs(g.D()-2.0)-.95,np.abs(g.Y+9)-7.2,.6),19.5+.35*(g.Y+9)-g.X,.6)); a.add('paint',(24,-16,-7),(38,0,7),lambda g:lat(g,(28.4,-8.5,0),(1,0,0),[(0,3.4,3.6),(2.8,4.6,2.2)],.4)); a.add('steel',(25,-40,-6),(38,-6,7),lambda g:np.minimum(cap(g,[(sx+.6,-9,0),(ex+.6,ey,0)],1.1),cap(g,[(sx+.6,-12,0),(ex+.6,-24,0)],1.6))); a.add('strap',(14,-32,-12),(36,-20,12),lambda g:np.maximum(np.abs(g.D()-.6)-.5,np.abs(g.Y+25)-1.5))
    a.add('paint',(24,-42,-8),(38,-26,8),lambda g:lat(g,(28.8,ey,0),(1,0,0),[(0,3.2,3.5),(2.6,4.2,2.2)],.4)); a.add('steel',(24,-64,-6),(38,-30,7),lambda g:cap(g,[(ex+.6,ey,0),(ex-.2,wy+3,.2)],1.05)); a.add('paint',(16,-60,-10),(36,-40,11),lambda g:np.maximum(np.maximum(np.abs(g.D()-1.3)-.8,np.abs(g.Y+48)-5.2),24-g.X)); a.add('strap',(14,-60,-12),(36,-38,12),lambda g:np.maximum(np.abs(g.D()-.6)-.5,np.abs(np.abs(g.Y+48)-3.4)-1.0)); arm(0); return B
def tanks():
    t=Item(); bz=-15.; t.both('white',(0,-54,-40),(18,4,-10),lambda g:smin(lat(g,(6.6,-46,bz-7),(0,1,0),[(0,33,5.6)],2.4),cyl(g,(6.6,-13,bz-7),(0,1,0),3.4,2.2,.4),1.)); t.both('steel',(0,-16,-34),(18,4,-14),lambda g:np.minimum(lat(g,(6.6,-10,bz-7),(0,1,0),[(0,4,1.5),(3.2,5.2,2.1)],.3),cap(g,[(6.6,-6.8,bz-7),(0,-6.8,bz-7)],.9))); t.add('black',(-16,-50,-40),(16,-8,-8),lambda g:np.minimum(box(g,(0,-28,bz-.6),(11.5,18,1.4),.6),np.minimum.reduce([np.abs(np.minimum(np.sqrt((np.abs(g.X)-6.6)**2+(g.Z-bz+7)**2)-6.1,9))*.0+np.maximum(np.abs(np.sqrt((np.abs(g.X)-6.6)**2+(g.Z-bz+7)**2)-5.9)-.5,np.abs(g.Y-y)-1.1) for y in (-38,-21)])))
    t.add('black',(-26,-16,-34),(26,10,20),lambda g:cap(g,curve([(0,-6.8,bz-7),(12,-1,bz-6),(19,1.5,-6),(16,-2,8),(8,-9,16.5),(3,-14,18)],18),1.2)+.12*np.sin((g.X+g.Z)*1.6)); t.add('paint',(-10,-32,8),(10,-10,26),lambda g:smax(g.D()-3.6,box(g,(1,-19,16),(6.4,5.6,12),1.2),.5)); t.add('glass',(-10,-32,8),(10,-10,28),lambda g:np.maximum(g.D()-3.9,cyl(g,(3.4,-17,8),(0,0,1),18,2.0,.1))); t.add('red',(-10,-32,8),(10,-10,28),lambda g:np.maximum(g.D()-4.1,cyl(g,(-2.8,-17,8),(0,0,1),18,1.0,.1)))
    t.both('strap',(3,-46,-24),(24,6,24),lambda g:np.maximum(np.maximum(np.abs(g.D()-.7)-.6,np.abs(g.X-10.8)-1.9),np.where(g.Z>0,-g.Y-34,-g.Y-20))); t.add('strap',(-28,-60,-26),(28,-46,26),lambda g:np.maximum(np.abs(g.D()-.7)-.6,np.abs(g.Y+53)-1.7)); return {1:t}
def pack():
    t=Item(); bz=-11.9; w=lambda g:.35*np.sin(g.Y*.55+np.sin(g.X*.4)*1.4)
    t.add('cloth',(-20,-54,-42),(20,6,-9),lambda g:smin(box(g,(0,-27,bz-7.5),(12.2,20,7.2),4.2)+w(g),box(g,(0,-12,bz-7),(12.4,8,7.4),4.5)+w(g),2.)); t.add('cloth',(-20,-54,-46),(20,-14,-12),lambda g:box(g,(0,-34,bz-15),(8.6,8.6,3.4),2.4)+w(g)*.6); t.both('cloth',(8,-54,-36),(22,-18,-10),lambda g:box(g,(13.6,-36,bz-6.8),(3.2,8.4,4.6),2.2)+w(g)*.6)
    t.both('strap',(2,-52,-46),(12,4,-14),lambda g:np.minimum(box(g,(6.2,-14.5,bz-14.6),(1.1,9.5,.8),.3),box(g,(6.2,-31,bz-18.3),(1.1,7.5,.8),.3))); t.both('steel',(3,-30,-46),(10,-18,-20),lambda g:box(g,(6.2,-23.2,bz-15.6),(1.7,1.2,1.),.3)); t.both('strap',(3,-46,-24),(24,6,24),lambda g:np.maximum(np.maximum(np.abs(g.D()-.8)-.7,np.abs(g.X-11.2)-2.1),np.where(g.Z>0,-g.Y-32,-g.Y-20)))
    t.add('wool',(-22,-60,-36),(22,-46,-12),lambda g:cyl(g,(-15,-53.4,bz-6.5),(1,0,0),30,4.2,1.)+.2*np.sin(g.X*1.2)); t.both('strap',(4,-62,-36),(12,-44,-10),lambda g:np.maximum(np.abs(np.sqrt((g.Y+53.4)**2+(g.Z-bz+6.5)**2)-4.3)-.5,np.abs(g.X-7.5)-1.)); return {1:t}
def chemtop():
    """герметичная застёжка и ворот костюма химзащиты, манжеты"""
    t=Item(); t.add('white',(-14,-60,0),(14,6,28),lambda g:smax(smax(np.abs(g.D()-.5)-.6,np.abs(g.X)-6.2-2.2*ss(-22,-4,g.Y),.6),-(g.Z-1.),.5)); t.add('black',(-6,-58,4),(6,0,28),lambda g:np.maximum(np.maximum(np.abs(g.D()-1.2)-.35,np.abs(g.X-4.2)-.6),-(g.Z-3.)))
    t.add('white',(-18,-14,-18),(18,8,18),lambda g:(lambda q:smax(np.maximum(q-11.6-.10*(-g.Y),-(q-9.4)),np.abs(g.Y+3)-6.4,.8))(np.sqrt(g.X**2+(g.Z+.6)**2)))
    arm(1); a=Item(); a.add('black',(12,-66,-14),(38,-54,14),lambda g:np.maximum(np.maximum(np.abs(g.D()-.5)-.6,np.abs(g.Y+59.5)-2.6),19.4-g.X)); arm(0); return {1:t,3:a}
REST={1:(0,0,0),2:(-4.2,1.7,0),3:(4.2,1.7,0),4:(-1.95,11.2,0),5:(1.95,11.2,0)}
def build(name,B,n,vars_,S=1024):
    # общая сетка: части по костям, левые отражаются вправо
    al=Item(); Vs=[];Ts=[];bn=[];o=0
    for b,it in B.items(): F=it.field(); V,T=mesh(F,n[b]); Vs.append(V);Ts.append(T+o);bn+= [b]*len(T);o+=len(V); al.c+=it.c
    V=np.vstack(Vs);T=np.vstack(Ts).astype(np.uint32);bn=np.array(bn); F=al.field(); r=None; pics={}
    for id,col,cm in vars_:
        vm,ix,uv,im=bake(al,F,V,T,S,col,cm); cv2.imwrite(GR.OUT+f'textures/gear/{id}.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,87]); pics[id]=im
    # xatlas сохраняет порядок граней
    X=soup_(F,V,ix,uv,vm); X[:,:3]*=np.array([1,-1,-1])/K; X[:,5:]*=[1,-1,-1]; parts=[]; f=np.repeat(bn,3)
    for b in B:
        x=X[f==b]; q=[(b,x)]
        if b in(3,5): y=x.copy(); y[:,0]*=-1; y[:,5]*=-1; q.append((b-1,y.reshape(-1,3,8)[:,[0,2,1]].reshape(-1,8)))
        for k,z in q: z=z.copy(); z[:,:3]=(z[:,:3]-REST[k])/16; parts.append((k,z.astype(np.float32)))
    print(name,GR.write(name,parts)); return parts,pics
if __name__=='__main__':
    import subprocess; sys.path.insert(0,'/tmp'); rows=[]
    def bod(id):
        b=open(R0+f'face/pkg/assets/stalface/body/{id}.bin','rb').read(); m,n,c,s=struct.unpack('>iiii',b[:16]); A=np.frombuffer(b,'>f4',(c+s)*14,16).reshape(-1,4,14).astype(np.float32); return A[:,[0,1,2,0,2,3]].reshape(-1,14)[:,:8].copy(),cv2.imread(R0+f'face/pkg/assets/stalface/textures/body/{id}.jpg')
    J=dict(exoframe=(exoframe,{1:3200,3:1100,5:1500},[('exo_g',{},None),('exo_b',dict(paint='#26282b',can='#33363a'),None),('exo_s',dict(paint='#4d5862',can='#4a4f55'),None),('exo_r',dict(paint='#6b4a34',can='#4b4a40',steel='#6a5a4c'),None)]),
     chemtop=(chemtop,{1:1100,3:260},[('chemtop',dict(white='#d8d8d2'),None)]),
     tanks=(tanks,{1:2600},[('tanks',{},None),('tanks_g',dict(white='#5d6a44'),None)]), pack=(pack,{1:2400},[('pack_olive',{},None),('pack_brown',dict(cloth='#5a4a36',strap='#3a2d20'),None),('pack_black',dict(cloth='#2b2c2f',strap='#1d1e20',wool='#3d4035'),None),('pack_digital',{},('cloth','digital'))]))
    for k in sys.argv[1:] or J:
        f,n,v=J[k]; P,pics=build(k,f(),n,v); A=np.vstack([np.hstack([x[:,:3]+np.array(REST[b])/16,x[:,3:]]) for b,x in P]); B_,bt=bod('camo')
        for id in list(pics)[:2]:
            h=B_.copy(); h[:,3]=h[:,3]*.5+.5; a=A.copy(); a[:,3]*=.5; at=np.hstack([cv2.resize(pics[id],(1024,1536)),cv2.resize(bt,(1024,1536))]); Z=np.vstack([a,h]).astype(np.float32); Z[:,[1,2,6,7]]*=-1; Z[:,5:]=[0,1,0]; c=np.array([0,-.78,0]); rows.append(np.hstack([pv.render(Z,at,c+nrm(e)*6,c,17.5,300,470) for e in ((0,.05,1),(.8,.1,.7),(1,.05,-.1),(-.5,.1,-1))]))
    cv2.imwrite('/tmp/bgear.jpg',np.vstack(rows))
