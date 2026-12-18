import os
"""Чтение glTF (json + bin) в numpy: детали в мировых координатах покоя."""
import json, os, numpy as np
CT = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def qmat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def load(path):
    d = os.path.dirname(path); g = json.load(open(path))
    bins = [open(os.path.join(d, b['uri']), 'rb').read() for b in g['buffers']]
    def acc(i):
        a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]
        dt = np.dtype(CT[a['componentType']]); n = NC[a['type']]
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', 0) or dt.itemsize * n
        raw = np.frombuffer(bins[bv['buffer']], np.uint8, count=st * (a['count'] - 1) + dt.itemsize * n, offset=off)
        if st == dt.itemsize * n: return np.frombuffer(raw.tobytes(), dt).reshape(a['count'], n).astype(np.float64 if dt == np.float32 else np.int64)
        out = np.empty((a['count'], n), dt)
        for k in range(a['count']): out[k] = np.frombuffer(raw[k * st:k * st + dt.itemsize * n].tobytes(), dt)
        return out.astype(np.float64 if dt == np.float32 else np.int64)
    def local(n):
        if 'matrix' in n: return np.array(n['matrix']).reshape(4, 4).T
        M = np.eye(4); S = np.diag(n.get('scale', [1, 1, 1]))
        M[:3, :3] = qmat(n.get('rotation', [0, 0, 0, 1])) @ S; M[:3, 3] = n.get('translation', [0, 0, 0]); return M
    parts = []; names = {}
    def walk(i, M, chain):
        n = g['nodes'][i]; W = M @ local(n); nm = n.get('name', str(i))
        if 'mesh' in n:
            for p in g['meshes'][n['mesh']]['primitives']:
                at = p['attributes']; P = acc(at['POSITION']); N = acc(at['NORMAL']) if 'NORMAL' in at else np.zeros_like(P)
                U = acc(at['TEXCOORD_0']) if 'TEXCOORD_0' in at else np.zeros((len(P), 2))
                I = acc(p['indices']).reshape(-1, 3) if 'indices' in p else np.arange(len(P)).reshape(-1, 3)
                Pw = P @ W[:3, :3].T + W[:3, 3]; Nm = np.linalg.inv(W[:3, :3]).T; Nw = N @ Nm.T
                Nw /= np.linalg.norm(Nw, axis=1, keepdims=True) + 1e-12
                parts.append({'name': nm, 'chain': chain + [nm], 'mat': g['materials'][p['material']]['name'], 'P': Pw, 'N': Nw, 'UV': U, 'I': I})
        for c in n.get('children', []): walk(c, W, chain + [nm])
    for r in g['scenes'][g.get('scene', 0)]['nodes']: walk(r, np.eye(4), [])
    ed = EDITS.get(os.path.abspath(path))
    if ed: _edit(parts, ed)
    return g, parts

EDITS = {}   # путь → [(куски, ось_вдоль, ось_вверх, шарнир (вдоль, вверх), угол°)] — поднять сложенные целик/мушку и т. п.

def _edit(parts, ed):
    import gltf_gun
    k = 0; comp = []
    for p in parts:
        for t in gltf_gun.components(p['P'], p['I']): comp.append((p, np.unique(p['I'][t]))); k += 1
    for ids, ia, iu, (ha, hu), ang in ed:
        c, s_ = np.cos(np.radians(ang)), np.sin(np.radians(ang))
        for i in ids:
            p, v = comp[i]
            for key in ('P', 'N'):
                X = p[key][v].copy(); o = (ha, hu) if key == 'P' else (0, 0)
                a, u = X[:, ia] - o[0], X[:, iu] - o[1]
                X[:, ia] = o[0] + a * c - u * s_; X[:, iu] = o[1] + a * s_ + u * c
                p[key] = p[key].copy(); p[key][v] = X
