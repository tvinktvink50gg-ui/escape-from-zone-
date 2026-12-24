"""Магазин на миг задевает корпус сбоку: python3 tools/magpush.py <пак> <ид> — отвести его влево вместе с кистью ровно настолько, чтобы прошёл рядом"""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import animview as av, magclip as mc
from handpose import FK
def run(pack, gid):
    bones, polys, an, *_ = av.load(pack, gid); f = os.path.join(pack, 'assets/zone/animations', gid + '.animation.json'); J = json.load(open(f)); I = an['static_idle']; seen = set()
    M = np.unique(polys['mag_standard'][:, :3].round(2), axis=0); M = M[np.linspace(0, len(M) - 1, min(700, len(M))).astype(int)]; S = mc.solid(polys, [n for n in polys if n not in ('mag_standard', 'bullet', 'additional_magazine')])
    for name in ('reload_tactical', 'reload_empty', 'reload_tactical_xmag', 'reload_empty_xmag'):
        if name not in J['animations']: continue
        A = J['animations'][name]; T = A['animation_length']; ts = np.arange(0, T, 1 / 60); fk = FK(bones)
        for n, bone in (('mag_standard', 'mag_and_bullet'), ('additional_magazine', 'additional_magazine')):
            px = np.zeros(len(ts)); K = [None] * len(ts); H = lambda p, d: float(mc.inside(S, p + [d, 0, 0], .02).mean())
            if bone not in A['bones'] or 'position' not in A['bones'][bone]: continue
            for i, t in enumerate(ts):
                P = av.pose_at(A, I, t)
                if n == 'additional_magazine' and n not in P or av.hidden(fk, n, P): continue
                D = np.linalg.inv(fk.world('lower', P) @ np.linalg.inv(fk.world('lower', {}))) @ fk.world(n, P) @ np.linalg.inv(fk.world(n, {})); p = (np.c_[M[:, 0], 24 - M[:, 1], M[:, 2], np.ones(len(M))] @ D.T)[:, :3]; p[:, 1] = 24 - p[:, 1]; K[i] = p
                if abs(p.mean(0)[0] - M.mean(0)[0]) < .3: continue
                while H(p, px[i]) > .003 and px[i] < 2: px[i] += .1
                if H(p, px[i]) > .003 or any(H(p, d) > H(p, 0) + .04 for d in np.arange(.1, px[i], .1)): px[i] = 0          # отвести некуда: он ещё в шахте
            if px.max() == 0: continue
            w = np.array([px[np.abs(ts - t) < .05].max() for t in ts]); w = np.array([np.average(w, weights=np.exp(-((ts - t) / .04) ** 2)) for t in ts]); 
            for i, p in enumerate(K):                                    # в шахте не сдвигать
                while p is not None and w[i] > .02 and H(p, w[i]) > H(p, 0) + .004: w[i] = max(0, w[i] - .05)
            w = np.array([w[np.abs(ts - t) < .025].min() for t in ts]); w = np.array([np.average(w, weights=np.exp(-((ts - t) / .015) ** 2)) for t in ts]); print(gid, name, bone, 'отвести до %.1f' % w.max(), 'на %.2f с' % ts[w.argmax()])
            for b in (bone, 'lefthand'):
                c = A['bones'][b]['position']
                for k in c: v = c[k] if isinstance(c[k], list) else c[k].get('post', c[k].get('vector')); v[0] = round(v[0] + float(np.interp(float(k), ts, w)), 4)
    json.dump(J, open(f, 'w'), separators=(',', ':'))
if __name__ == '__main__': run(sys.argv[1], sys.argv[2])
