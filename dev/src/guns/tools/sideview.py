"""Вид сбоку с номерами кусков: python3 sideview.py <scene.gltf> <ось длины x|y|z> <ось вверх> <out.png> — номера идут в READY (px, drop, mag…)."""
import sys, numpy as np, cv2, math
import os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import gltfload, gltf_gun
path, ax_len, ax_up = sys.argv[1], sys.argv[2], sys.argv[3]
g, parts = gltfload.load(path)
ia = 'xyz'.index(ax_len); iu = 'xyz'.index(ax_up)
comps=[]
for pi,p in enumerate(parts):
    for ci,tris in enumerate(gltf_gun.components(p['P'], p['I'])):
        comps.append((pi, tris))
A=np.vstack([p['P'] for p in parts]); lo=A.min(0); hi=A.max(0); L=hi[ia]-lo[ia]; S=1500/L
H=int((hi[iu]-lo[iu])*S)+80
img=np.full((H,1600,3),235,np.uint8)
rng=np.random.default_rng(1)
cents=[]
for k,(pi,tris) in enumerate(comps):
    P=parts[pi]['P']; col=tuple(int(c) for c in rng.integers(40,200,3))
    for t in parts[pi]['I'][tris]:
        pts=np.array([[50+(P[v,ia]-lo[ia])*S, 40+(hi[iu]-P[v,iu])*S] for v in t],np.int32)
        cv2.fillConvexPoly(img,pts,col)
    V=P[np.unique(parts[pi]['I'][tris])]; c=V.mean(0); cents.append((k,c, len(tris)))
for k,c,n in cents:
    if n>=20: cv2.putText(img,str(k),(int(50+(c[ia]-lo[ia])*S),int(40+(hi[iu]-c[iu])*S)),0,0.4,(0,0,0),1)
cv2.imwrite(sys.argv[4],img); print(len(comps),'components', 'len',round(L,3),'lo',lo.round(3),'hi',hi.round(3))
