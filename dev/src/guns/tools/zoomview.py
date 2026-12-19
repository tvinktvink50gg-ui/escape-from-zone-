"""Крупный вид части модели с номерами кусков: python3 zoomview.py <scene.gltf> <ось длины> <ось вверх> <x0> <x1> <out.png> [ось вбок]
x0..x1 — в пикселях обычного sideview (1500 px на длину); рисует сбоку и сверху, номера у каждого куска."""
import sys, numpy as np, cv2
import os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import gltfload, gltf_gun
path, al, au, x0, x1, out = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
ia, iu = 'xyz'.index(al), 'xyz'.index(au); iz = 3 - ia - iu
g, parts = gltfload.load(path)
comps = [(pi, t) for pi, p in enumerate(parts) for t in gltf_gun.components(p['P'], p['I'])]
A = np.vstack([p['P'] for p in parts]); lo, hi = A.min(0), A.max(0); S = 1500 / (hi[ia] - lo[ia])
a0, a1 = lo[ia] + (x0 - 50) / S, lo[ia] + (x1 - 50) / S; Z = 1400 / (a1 - a0)
def view(iv, sgn):
    sel = [(k, pi, t) for k, (pi, t) in enumerate(comps) if (parts[pi]['P'][np.unique(parts[pi]['I'][t]), ia].max() > a0 and parts[pi]['P'][np.unique(parts[pi]['I'][t]), ia].min() < a1)]
    vs = np.vstack([parts[pi]['P'][np.unique(parts[pi]['I'][t])] for _, pi, t in sel]); v0, v1 = vs[:, iv].min(), vs[:, iv].max()
    H = int((v1 - v0) * Z) + 60; img = np.full((H, 1500, 3), 235, np.uint8); rng = np.random.default_rng(3); labs = []
    order = sorted(sel, key=lambda s: sgn * parts[s[1]]['P'][np.unique(parts[s[1]]['I'][s[2]]), 3 - ia - iv].mean())
    for k, pi, t in order:
        P = parts[pi]['P']; col = tuple(int(c) for c in rng.integers(40, 220, 3))
        for tri in parts[pi]['I'][t]:
            cv2.fillConvexPoly(img, np.array([[50 + (P[v, ia] - a0) * Z, 30 + (v1 - P[v, iv]) * Z] for v in tri], np.int32), col)
        c = P[np.unique(parts[pi]['I'][t])].mean(0); labs.append((k, c))
    for k, c in labs: cv2.putText(img, str(k), (int(50 + (c[ia] - a0) * Z), int(30 + (v1 - c[iv]) * Z)), 0, 0.45, (0, 0, 0), 1)
    return img
cv2.imwrite(out, np.vstack([view(iu, 1), np.full((8, 1500, 3), 0, np.uint8), view(iz, 1), np.full((8, 1500, 3), 0, np.uint8), view(iz, -1)]))
