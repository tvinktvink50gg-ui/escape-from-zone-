"""Проверка граней в коробке: вывернутые (нормаль против обхода), короткие нормали, вырожденные.
python3 meshcheck.py <geo.json> x0 x1 y0 y1 z0 z1 [кости]"""
import sys, json, numpy as np
def check(geo, box, bones=None):
    r = dict(polys=0, flipped=0, shortn=0, degen=0)
    for b in geo['minecraft:geometry'][0]['bones']:
        pm = b.get('poly_mesh')
        if not pm or (bones and b['name'] not in bones): continue
        P = np.array(pm['positions']); N = np.array(pm['normals'])
        for q in pm['polys']:
            V = P[[c[0] for c in q]]; c = V.mean(0)
            if not all(box[2*i] <= c[i] <= box[2*i+1] for i in range(3)): continue
            r['polys'] += 1
            g = np.cross(V[1] - V[0], V[2] - V[0]) + np.cross(V[2] - V[0], V[3] - V[0])
            if np.linalg.norm(g) < 1e-7: r['degen'] += 1; continue
            n = N[[c[1] for c in q]]
            if (np.linalg.norm(n, axis=1) < 0.5).any(): r['shortn'] += 1
            if np.dot(g, n.sum(0)) < 0: r['flipped'] += 1
    return r
if __name__ == '__main__':
    a = sys.argv; print(check(json.load(open(a[1])), [float(v) for v in a[2:8]], a[8].split(',') if len(a) > 8 else None))

def folds(geo, ref, bone):
    """грани, развернувшиеся относительно исходника (настоящие перекруты); исходник — до правки, те же индексы полигонов — только если не резали"""
    def gn(g):
        pm = [b for b in g['minecraft:geometry'][0]['bones'] if b['name'] == bone][0]['poly_mesh']; P = np.array(pm['positions'])
        out = {}
        for q in pm['polys']:
            V = P[[c[0] for c in q]]; out[tuple(c[0] for c in q)] = np.cross(V[1] - V[0], V[2] - V[0]) + np.cross(V[2] - V[0], V[3] - V[0])
        return out
    a, b = gn(geo), gn(ref); return sum(1 for k in a if k in b and np.dot(a[k], b[k]) < 0)
