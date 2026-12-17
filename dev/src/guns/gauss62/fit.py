import trimesh, numpy as np
s=trimesh.load('izd62_v2_raw.glb'); m=list(s.geometry.values())[0]
V=m.vertices; F=m.faces; uv=m.visual.uv
R=np.c_[-V[:,2],V[:,1],V[:,0]]
from scipy.spatial import cKDTree
T=np.load('gT2.npy')[...,:3]; rng=np.random.default_rng(0)
a=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); w=np.linalg.norm(a,axis=1); i=rng.choice(len(T),60000,p=w/w.sum()); b=rng.dirichlet([1,1,1],60000); Q=(T[i]*b[...,None]).sum(1); tr=cKDTree(Q)
S=np.array([48.8/1.903]*3); P=R[rng.choice(len(R),30000)]
lo=lambda X:X.min(0); c=np.array([0,(.69+10.97)/2,(-29.45+19.35)/2])-(lo(R)+R.max(0))/2*S
for k in range(60):
    X=P*S+c; d,j=tr.query(X); ok=d<np.quantile(d,.8)
    for ax in range(3):
        A=np.c_[P[ok,ax],np.ones(ok.sum())]; S[ax],c[ax]=np.linalg.lstsq(A,Q[j[ok],ax],rcond=None)[0]
    if k%20==19: print(k,S,c,np.median(d),np.quantile(d,.9))
X=R*S+c; print(X.min(0),X.max(0)); np.savez('fit.npz',V=X.astype(np.float32),F=F,uv=uv)
im=m.visual.material; im.baseColorTexture.convert('RGB').save('t_col.png'); im.normalTexture.convert('RGB').save('t_nrm.png'); im.metallicRoughnessTexture.convert('RGB').save('t_mr.png')
