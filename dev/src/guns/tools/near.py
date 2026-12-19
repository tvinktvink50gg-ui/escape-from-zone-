"""Куски возле магазина (лента, патроны): python3 near.py <ид> [запас px] — номер, рамка в px sideview, бок (мм), треугольники, роль"""
import sys, os, numpy as np
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, D); os.chdir(D)
import gltfload, gltf_gun
src = open('zone_guns.py').read(); i = src.index('\nGUNS = {'); g = {'__name__': 'zgn', '__file__': os.path.abspath('zone_guns.py')}
exec(compile(src[:i], 'zone_guns.py', 'exec'), g)
gid = sys.argv[1]; pad = float(sys.argv[2]) if len(sys.argv) > 2 else 120; cfg = g['READY'][gid]
path = os.path.join(g['REF'], cfg['dir'], 'scene.gltf'); _, parts = gltfload.load(path)
ia, iu = 'xyz'.index(cfg['fwd'][1]), 'xyz'.index(cfg['up'][1]); iz = 3 - ia - iu
comps = [(pi, t) for pi, p in enumerate(parts) for t in gltf_gun.components(p['P'], p['I'])]
A = np.vstack([p['P'] for p in parts]); lo, hi = A.min(0), A.max(0); S = 1500 / (hi[ia] - lo[ia])
box = []
for k, (pi, t) in enumerate(comps):
    P = parts[pi]['P'][np.unique(parts[pi]['I'][t])]; a, b = P.min(0), P.max(0)
    box.append((50 + (a[ia] - lo[ia]) * S, 50 + (b[ia] - lo[ia]) * S, 40 + (hi[iu] - b[iu]) * S, 40 + (hi[iu] - a[iu]) * S, a[iz] * 1000, b[iz] * 1000, len(t)))
mx = [r for r in cfg.get('px', []) if r[0] == 'mag']
ids = list(cfg.get('mag', [])) + [k for k, bb in enumerate(box) for r in mx if r[1] <= (bb[0] + bb[1]) / 2 <= r[3] and r[2] <= (bb[2] + bb[3]) / 2 <= r[4]]
ids = [k for k in ids if k < len(box)]
if not ids: print('нет магазина'); sys.exit()
X0 = min(box[k][0] for k in ids) - pad; X1 = max(box[k][1] for k in ids) + pad; Y0 = min(box[k][2] for k in ids) - pad
role = {k: r for r in ('mag', 'drop', 'grip', 'stock', 'front', 'rear', 'barrel', 'cover') for k in cfg.get(r, [])}
for k, bb in enumerate(box):
    if bb[1] > X0 and bb[0] < X1 and bb[3] > Y0 and (bb[1] - bb[0]) < 3 * (X1 - X0):
        print(k, 'x %d-%d y %d-%d бок %.1f..%.1f' % bb[:6], bb[6], 'МАГ' if k in ids else role.get(k, ''))
