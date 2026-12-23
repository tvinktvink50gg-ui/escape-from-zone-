"""общая «болванка» головы: объединение 15 лиц в сантиметрах (x вправо, y вверх от подбородка, z вперёд) → поле расстояний"""
import sys; sys.path[:0]=['/home/claude/w/face','/home/claude/escape-from-zone-/dev/src/guns/tools','/home/claude/escape-from-zone-/dev/src/guns']
from faces import *; from scipy import ndimage as ni
VX=.15; LO=np.array([-16.,-9.,-17.]); HI=np.array([16.,27.,19.]); SH=tuple(np.round((HI-LO)/VX).astype(int))
def occ(P,T):
    """заполнить объём внутри сетки: лучи вдоль z, чётность пересечений (устойчиво — голоса трёх осей)"""
    r=np.zeros(SH,np.uint8)
    for ax in (0,1,2):
        a,b=[i for i in range(3) if i!=ax]; g=np.zeros(tuple(np.array(SH)+[(1 if i==ax else 0) for i in range(3)]),np.int8); q=P[T]
        for t in q:
            A=(t[:,[a,b]]-LO[[a,b]])/VX-.5; lo=np.maximum(np.ceil(A.min(0)-1e-6).astype(int),0); hi=np.minimum(np.floor(A.max(0)+1e-6).astype(int),[SH[a]-1,SH[b]-1])
            if (hi<lo).any(): continue
            X,Y=np.mgrid[lo[0]:hi[0]+1,lo[1]:hi[1]+1]; (x0,y0),(x1,y1),(x2,y2)=A; d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
            if abs(d)<1e-9: continue
            w1=((X-x0)*(y2-y0)-(x2-x0)*(Y-y0))/d; w2=((x1-x0)*(Y-y0)-(X-x0)*(y1-y0))/d; k=(w1>=0)&(w2>=0)&(w1+w2<1); 
            if not k.any(): continue
            z=(t[0,ax]+w1[k]*(t[1,ax]-t[0,ax])+w2[k]*(t[2,ax]-t[0,ax])-LO[ax])/VX; z=np.clip(np.round(z).astype(int),0,SH[ax]); I=[None]*3; I[a]=X[k]; I[b]=Y[k]; I[ax]=z; np.add.at(g,tuple(I),1)
        c=np.cumsum(g,ax)&1; r+=np.take(c,range(SH[ax]),ax).astype(np.uint8)
    return r>=2
if __name__=='__main__':
    U=np.zeros(SH,bool); info=[]
    for i,S in enumerate(F):
        V=body(S['body']); K=marks_(V) if 0 else None
        class H: pass
        h=H(); fi,ni_=faces(V); h.V=V; h.F=BF[np.r_[fi,ni_]]; h.nh=len(fi); K=marks(h,V); c=np.array([0,K['chin'][1]-.08,K['ear'][2]+.02]); P=(V-c)*10
        T=tri(BF)[:,:,0]; k=(P[T][:,:,1].min(1)>-14)&(np.abs(P[T][:,:,0]).max(1)<22); o=occ(P,T[k]); U|=o; info.append([list(np.round((K[n]-c)*10,2)) for n in ('nose','mouth','el','er','ear','chin')]); print(i,o.sum(),info[-1],flush=True)
    U=ni.binary_closing(np.pad(U,12),iterations=9)[12:-12,12:-12,12:-12]; U=ni.binary_fill_holes(U)
    d=(ni.distance_transform_edt(~U)-ni.distance_transform_edt(U))*VX; d=ni.gaussian_filter(d.astype(np.float32),2.2); np.savez_compressed('/home/claude/w/gear/env.npz',d=d.astype(np.float16),info=np.array(info)); print(np.array(info).mean(0))
