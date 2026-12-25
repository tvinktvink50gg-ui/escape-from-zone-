"""Вернуть на место детали, которые старый перенос опустил ради линии прицела: python3 unsink.py <пак> <ид>  (пушки из onegun_cfg.py, исходник в ref/).
Каждый кусок исходника ставится в координаты пушки, его точки ищутся в паке на месте «исходник + сдвиг» и поднимаются обратно."""
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
from scipy.spatial import cKDTree
import packpatch as pp
def shifts(gid):
    """(куски исходника в координатах пака, {кусок: на сколько был опущен})"""
    sys.argv = ['onegun', '/tmp/none', gid]; import onegun as o, gltfload, gltf_gun; R = {}; s = o.Z.settle; o.Z.OLD_SINK = True
    def st(cfg, raw, xf, r): q = s(cfg, raw, xf, r); R.update(q=q, xf=xf); return q
    o.Z.settle = st; G, _, _ = o.make(gid); path = os.path.abspath(os.path.join(o.Z.REF, o.ONE[gid]['dir'], 'scene.gltf')); _, parts = gltfload.load(path)
    return [R['xf'](p['P'][np.unique(p['I'][t])]) * [-1, 1, 1] for p in parts for t in gltf_gun.components(p['P'], p['I'])], R['q']
def run(pack, gid):
    C, S = shifts(gid); geo = pp.load(pack, gid); B = [b for b in geo['minecraft:geometry'][0]['bones'] if b.get('poly_mesh') and b['poly_mesh']['polys']]; A = np.concatenate([np.c_[c + [0, S.get(i, 0.), 0], np.full(len(c), i)] for i, c in enumerate(C)]); tr = cKDTree(A[:, :3]); n = 0
    for b in B:
        pm = b['poly_mesh']; P = np.array(pm['positions'], float); d, k = tr.query(P); own = A[k, 3].astype(int); up = np.array([-S.get(i, 0.) for i in own]); ok = d < 2e-3; print(b['name'], 'точек', len(P), 'узнано', int(ok.sum()), 'поднять', int((ok & (up > 0)).sum())); P[ok, 1] += up[ok]; n += (ok & (up > 0)).sum(); pm['positions'] = P.round(5).tolist()
    pp.save(pack, gid, geo); return S
if __name__ == '__main__': run(sys.argv[1], sys.argv[2])
