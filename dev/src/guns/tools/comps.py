"""Связные куски (компоненты) мешей в коробке: python3 comps.py <ид> x0 x1 y0 y1 z0 z1 — кость, число вершин, границы, оси (PCA)."""
import sys;sys.path.insert(0,'/home/claude/escape-from-zone-/dev/src/guns/tools'); import packpatch as pp, numpy as np, collections
def comps(gid, box, pack='/tmp/zgp'):
  g=pp.load(pack,gid)['minecraft:geometry'][0]; out=[]
  for b in g['bones']:
    pm=b.get('poly_mesh')
    if not pm: continue
    P=np.array(pm['positions']); par=list(range(len(P)))
    def f(i):
      while par[i]!=i: par[i]=par[par[i]]; i=par[i]
      return i
    for q in pm['polys']:
      ks=[k[0] for k in q]
      for k in ks[1:]: par[f(k)]=f(ks[0])
    G=collections.defaultdict(list)
    for i in range(len(P)): G[f(i)].append(i)
    for v in G.values():
      Q=P[v]; c=(Q.min(0)+Q.max(0))/2
      if all(box[2*i]<=c[i]<=box[2*i+1] for i in range(3)):
        u,s,vt=np.linalg.svd(Q-Q.mean(0)); out.append((b['name'],len(v),Q.min(0).round(2),Q.max(0).round(2),vt.round(3),s.round(2)))
  return out
if __name__=='__main__':
  for o in comps(sys.argv[1],[float(x) for x in sys.argv[2:8]]): print(o[0],o[1],o[2],o[3],'\n axes',o[4].tolist(),o[5])
