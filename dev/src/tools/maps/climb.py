# можно ли запрыгнуть на экскаватор: gcc -O3 -shared -fPIC -o /tmp/climb/c.so climb.c; python3 climb.py
import numpy as np,pickle,sys,math,ctypes
sys.path[:0]=['/home/claude/gz/dev/src/map18']
A=np.load('/home/claude/w/quarry/A.npy',mmap_mode='r'); st,be,loot,hi=pickle.load(open('/home/claude/w/quarry/S.pkl','rb')); W='/home/claude/w/decor/res/assets/staldecor/mesh/'
E=[(x,y,z,v) for e in be.values() for (x,y,z),v in e.items() if v.get('i')=='excavator' and 'c' not in v][0]; ex,ey,ez,v=E; a=math.radians(int(getattr(v['a'],'v',v['a']))*5); o=[q-256 if q>127 else q for q in v['o'][1]] if 'o' in v else [0,0,0]
X0,X1,Z0,Z1,Y0,Y1=ex-70,ex+70,ez-70,ez+70,ey-1,ey+46; Q=4
solid=np.array([not (n in('minecraft:air','minecraft:light','minecraft:water') or n.startswith(('stalflora','stalprops:decal')) or n=='staldecor:decor' or 'rails' in n) for n,p in st]); dec=np.array([n=='staldecor:decor' for n,p in st])
B=np.array(A[Y0:Y1,Z0:Z1,X0:X1]); S=solid[B]; mine=np.zeros_like(S)
for e in be.values():
    for (x,y,z),w in e.items():
        if w.get('i') and w['i']!='excavator' and X0<=x<X1 and Z0<=z<Z1 and Y0<=y<Y1 and dec[B[y-Y0,z-Z0,x-X0]]: S[y-Y0,z-Z0,x-X0]=True      # прочие вещи — сплошные клетки
O=np.repeat(np.repeat(np.repeat(S,Q,0),Q,1),Q,2)
b=open(W+'excavator.dm','rb').read()[8:]; P=np.frombuffer(b,dtype=[('p','>f4',3),('n','V8')])['p'].astype(float).reshape(-1,3,3)*1.12
c,s=math.cos(a),math.sin(a); R=np.stack([P[...,0]*c+P[...,2]*s+ex+.5+o[0]/16,P[...,1]+ey+o[1]/16,-P[...,0]*s+P[...,2]*c+ez+.5+o[2]/16],-1); pts=[]
for t in R:
    u,w=t[1]-t[0],t[2]-t[0]; n=max(1,int(max(np.linalg.norm(u),np.linalg.norm(w),np.linalg.norm(w-u))/.12)); i,j=np.meshgrid(np.arange(n+1),np.arange(n+1)); m=i+j<=n; pts.append(t[0]+u*(i[m]/n)[:,None]+w*(j[m]/n)[:,None])
p=np.concatenate(pts); i=np.floor((p-[X0,Y0,Z0])*Q+1e-6).astype(int); ok=((i>=0)&(i<[O.shape[2],O.shape[0],O.shape[1]])).all(1); i=i[ok]; O[i[:,1],i[:,2],i[:,0]]=True; O=O.astype(np.uint8)
L=ctypes.CDLL('/tmp/climb/c.so'); L.climb.restype=ctypes.c_long; ny,nz,nx=O.shape; r=np.full(O.shape,-1,np.int8); seeds=[]
for x,z in [(X0+3,Z0+3),(X1-4,Z0+3),(X0+3,Z1-4),(X1-4,Z1-4),(ex,Z0+3),(ex,Z1-4),(X0+3,ez),(X1-4,ez),(ex-25,ez),(ex+25,ez),(ex,ez+25),(ex,ez-25)]:
    y=(int(hi[z,x])+1-Y0)*Q; y=min(max(y,0),ny-9); seeds+=[(x-X0)*Q,y,(z-Z0)*Q]
sd=(ctypes.c_int*len(seeds))(*seeds); print('состояний',L.climb(O.ctypes.data_as(ctypes.c_void_p),nx,ny,nz,sd,len(seeds)//3,r.ctypes.data_as(ctypes.c_void_p)))
ys,zs,xs=np.nonzero(r==16); near=(abs(xs/Q+X0-ex)<9)&(abs(zs/Q+Z0-ez)<9); print('выше земли у машины, блоков:',ys[near].max()/Q-1); own=np.zeros(O.shape,bool); own[i[:,1],i[:,2],i[:,0]]=True; on=own[np.maximum(ys-1,0),zs,xs]|own[np.maximum(ys-1,0),zs,np.minimum(xs+1,nx-1)]
h=ys[on]/Q-1; print('стоя на машине, выше всего:',h.max() if len(h) else None); d=5.2*1.12; k=np.nonzero(on)[0]; top=k[ys[on]/Q-1>d-.6]; print('на палубе или выше:',len(top),[(round(xs[q]/Q+X0),round(ys[q]/Q-1,1),round(zs[q]/Q+Z0)) for q in top[::max(1,len(top)//6)]])
print('дошли до земли на высотах:',{h:int(((ys//Q-1)==h).sum()) for h in range(0,45,5)}); m=np.abs(ys/Q-1-0)>8; print('доля верхней поверхности карты, где побывали:',round(np.mean([(r[:, z*Q:z*Q+Q, x*Q:x*Q+Q]==16).any() for x in range(2,138,7) for z in range(2,138,7)]),2))
