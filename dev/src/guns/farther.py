"""Пушка дальше от глаз: python3 farther.py <пак> <ид> <y глаз> <z глаз>  — переставляет idle_view и заново решает обе руки во всех анимациях:
кисти остаются на своих местах пушки, плечи — у камеры (рукава дотягиваются). Можно запускать повторно."""
import sys, os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import pistol_anim as pa, handpose, packpatch as pp
from val_anim import ch
from animview import pose_at
FL = np.diag([1., -1, 1, 1]); FL[1, 3] = 24

def run(pack, gid, y, z):
    G = pa.Gun(pack, gid); fk = handpose.FK(G.bones); an = G.anim['animations']; I = an['static_idle']; old = json.loads(json.dumps(I)); v = G.B['idle_view']; D = np.array([0, y - v['pivot'][1], z - v['pivot'][2]]); v['pivot'] = [v['pivot'][0], y, z]; done = {}
    rest = {}
    for side in ('left', 'right'):
        H = G.hand[side]; p, _, h, s, x = handpose.solve(G.bones, side, H['h'], H['sh'] + D, H['palm'], H['x'] + np.r_[0, 0, 0, 0, 0, 0, 0]); rest[side] = (p, x); I['bones'][side + 'hand'] = p; print(gid, side, 'кисть', h.round(2), 'плечо', s.round(2), 'рукав', p['scale'][1])
    for name, A in an.items():
        if name == 'static_idle': continue
        if id(A) in done or json.dumps(A['bones'].get('lefthand')) + json.dumps(A['bones'].get('righthand')) in done: k = json.dumps(A['bones'].get('lefthand')) + json.dumps(A['bones'].get('righthand')); A['bones'].update(done[k]); continue
        key = json.dumps(A['bones'].get('lefthand')) + json.dumps(A['bones'].get('righthand')); new = {}; B0 = dict(A['bones'])
        for side in ('left', 'right'):
            n = side + 'hand'
            if n not in B0: continue
            ts = sorted({float(t) for c in B0[n].values() if isinstance(c, dict) for t in c}); x = rest[side][1].copy(); out = []; last = None
            for t in ts:
                P = pose_at({**A, 'bones': B0}, old, t); R = np.eye(4)
                if 'root' in P: R = FL @ fk.world('root', {'root': P['root']}) @ np.linalg.inv(fk.world('root', {})) @ FL
                P.pop('root', None); h, s, pl = fk.arm(side, P)
                same = np.abs(h - G.hand[side]['h']).max() < .03 and np.abs(pl - G.hand[side]['palm']).max() < .02 and np.abs(R - np.eye(4)).max() < 1e-3
                if same: p, x = rest[side]; x = x.copy()
                else: d = np.linalg.inv(R[:3, :3]) @ D; p, _, _, _, x = handpose.solve(G.bones, side, h, s + d, pl, x)
                p = {k: [float(q) for q in w] for k, w in p.items()}
                if last: p['rotation'] = [a - 360 * round((a - b) / 360) for a, b in zip(p['rotation'], last)]
                last = p['rotation']; out.append((t, p))
            new[n] = {k: ch([(t, p[k]) for t, p in out], False) for k in ('rotation', 'position', 'scale')}
        A['bones'].update(new); done[key] = new
    json.dump(G.anim, open(os.path.join(pack, 'assets/zone/animations', gid + '.animation.json'), 'w'), separators=(',', ':')); pp.save(pack, gid, G.geo)

if __name__ == '__main__': run(sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]))
