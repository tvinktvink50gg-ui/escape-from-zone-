"""Левая рука в покое не входит в пушку: python3 handcheck.py <pack> [ids] — глубже 1 px точек (в системе костей, как в игре)"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import animview as av, handpose as hp
class _G: pass
def check(pack, gid):
    b, p, a, t, V, vs = av.load(pack, gid)
    G = _G(); G.bones = b; G.ext = {}
    skip = ('lefthand_pos', 'righthand_pos')
    X = np.vstack([v[:, :3] for k, v in p.items() if k not in skip])
    T = np.vstack([v[:, :3] for k, v in p.items() if k not in skip]).reshape(-1, 3, 3) if False else None
    return hp.arm_pen(G, av.pose_at(a['static_idle'], a['static_idle'], 0), 'left', P=X)
if __name__ == '__main__':
    pack = sys.argv[1]; d = os.path.join(pack, 'assets/zone/geo_models/gun')
    ids = sys.argv[2].split(',') if len(sys.argv) > 2 else sorted(f[:-9] for f in os.listdir(d) if f.endswith('_geo.json'))
    bad = []
    for g in ids:
        n, c = check(pack, g); print(f'{g:10s} в пушке {n:5d}  касание {c}'); bad += [g] if n > 40 else []
    print('левая рука в пушке:', ','.join(bad) or 'нет')
