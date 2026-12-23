"""Увести магазин из корпуса при перезарядке: python3 tools/magfix.py <пак> <ид,ид>   (кадры ищет magclip)
Два случая: магазин входит в шахту криво — прижать к оси шахты; магазин (обычно старый, в той же руке) проходит сквозь пушку — отвести в сторону. Кисть идёт вместе с магазином."""
import sys, os, json, itertools, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import animview as av, magclip as mc
from handpose import FK
FPS = 30
def fix(pack, gid, names=('reload_tactical', 'reload_empty', 'inspect'), lim=.05):
    bones, polys, _, tex, V, vs = av.load(pack, gid); fp = os.path.join(pack, 'assets/zone/animations', gid + '.animation.json'); J = json.load(open(fp)); an = J['animations']; idle = an['static_idle']; seen = {}
    M0 = np.unique(polys['mag_standard'][:, :3].round(2), axis=0); M0 = M0[np.linspace(0, len(M0) - 1, min(500, len(M0))).astype(int)]; S = mc.solid(polys, [n for n in polys if n not in ('mag_standard', 'bullet', 'additional_magazine')]); C0 = M0.mean(0)
    for a in names:
        if a not in an: continue
        A = an[a]; L = A['animation_length']; T = np.unique(np.r_[np.arange(0, L, 1 / FPS), L]); note = []; tot = {}
        for bn, ch in (('mag_standard', 'mag_and_bullet'), ('additional_magazine', 'additional_magazine')):
            if ch not in A['bones']: continue
            Q = []; 
            for t in T:
                pose = av.pose_at(A, idle, t); fk = FK(bones)
                if av.hidden(fk, bn, pose): Q.append(None); continue
                B = fk.world('lower', pose) @ np.linalg.inv(fk.world('lower', {})); D = np.linalg.inv(B) @ fk.world(bn, pose) @ np.linalg.inv(fk.world(bn, {})); p = (np.c_[M0[:, 0], 24 - M0[:, 1], M0[:, 2], np.ones(len(M0))] @ D.T)[:, :3]; p[:, 1] = 24 - p[:, 1]
                Q.append((p, np.degrees(np.arccos(np.clip((np.trace(D[:3, :3]) - 1) / 2, -1, 1))), p.mean(0) - C0))
            pen = lambda q, d: float(mc.inside(S, q[0] + d).mean()); W = np.zeros((len(T), 3)); bad = np.zeros(len(T), bool); ax = np.zeros(len(T), bool)
            for i, q in enumerate(Q):
                if q is None or not (q[1] > 14 or abs(q[2][0]) > .3): continue
                if pen(q, 0) <= lim: continue
                if q[1] < 14 and abs(q[2][0]) < .9: ax[i] = True; W[i] = [-q[2][0], 0, 0]
                else: bad[i] = True
            for i in np.nonzero(ax)[0]:                                     # соседние кадры на той же прямой — тоже на ось, иначе рывок
                for k in range(max(0, i - 6), min(len(T), i + 7)):
                    if Q[k] is not None and Q[k][1] < 14 and abs(Q[k][2][0]) < .9 and not bad[k] and not np.abs(W[k]).any(): W[k] = [-Q[k][2][0], 0, 0]
            i = 0
            while i < len(T):                                               # подряд идущие кадры — одно направление
                if not bad[i]: i += 1; continue
                j = i
                while j < len(T) and (bad[j] or (j + 3 < len(T) and bad[j:j + 4].any())): j += 1
                best = None
                for d in itertools.product((1, .6, 0), (0, -.5, -1), (0, -.7, .7)):
                    d = np.array(d, float); n = np.linalg.norm(d)
                    if n == 0: continue
                    d /= n; m = []
                    for k in range(i, j):
                        s = 0
                        while Q[k] is not None and s < 6 and pen(Q[k], d * s) > .015: s += .2
                        m.append(s)
                    c = max(m) * (1 + .25 * (d[0] < .5))
                    if best is None or c < best[0]: best = (c, d, m)
                env = np.array(best[2]); W[i:j] = best[1] * (env.max() * .5 + env * .5)[:, None]; note.append('%.2f–%.2f отвести %.1f %s' % (T[i], T[j - 1], env.max(), best[1].round(1))); i = j
            if ax.any(): note.append('%s прижать к оси %d кадр.' % (bn[:3], ax.sum()))
            if not (bad.any() or ax.any()): continue
            seat = np.array([q is None or (q[1] < 3 and np.abs(q[2]).max() < .12) for q in Q])          # в шахте — не трогать
            X = W.copy(); r = 5
            for i in range(len(T)):                                          # плавный подход и уход
                K = range(max(0, i - r), min(len(T), i + r + 1)); w = [(abs(k - i), k) for k in K if np.abs(W[k]).any()]
                if not np.abs(W[i]).any() and w: d_, k = min(w); X[i] = W[k] * (1 - d_ / (r + 1)) ** 1.0
            X = np.array([np.mean(X[max(0, i - 1):i + 2], 0) if not (ax[max(0, i - 6):i + 7].any() and not bad[i] and np.abs(W[i]).any()) else X[i] for i in range(len(T))]); X[seat] = 0; tot[ch] = X
        if not tot: print(gid, a, 'чисто'); continue
        H = np.zeros((len(T), 3))
        for X in tot.values(): H = np.where(np.linalg.norm(X, axis=1)[:, None] > np.linalg.norm(H, axis=1)[:, None], X, H)
        tot['lefthand'] = H
        for ch, X in tot.items():
            if ch not in A['bones']: continue
            c = A['bones'][ch].setdefault('position', [0, 0, 0]); K = sorted(set(T.round(4)) | ({round(float(k), 4) for k in c} if isinstance(c, dict) else set())); 
            f = lambda t: av.chan(c, t) + SGN * [np.interp(t, T, X[:, k]) for k in range(3)]
            A['bones'][ch]['position'] = {'%.4f' % t: np.round(f(t), 4).tolist() for t in K}
        for x in list(an):
            if x == a + '_xmag' or (a == 'inspect' and x.startswith('inspect') and x != a): an[x] = A
        print(gid, a, '; '.join(note))
    json.dump(J, open(fp, 'w'), separators=(',', ':'))
def sign(pack, gid):
    bones, polys, an, *_ = av.load(pack, gid); s = []
    for k in range(3):
        p = [0, 0, 0]; p[k] = 1.0; fk = FK(bones); D = fk.world('mag_standard', {'mag_and_bullet': {'position': p}}) @ np.linalg.inv(fk.world('mag_standard', {})); v = D[:3, 3] * [1, -1, 1]; s.append(v[k])
    return np.array(s)
if __name__ == '__main__':
    for g in sys.argv[2].split(','): SGN = sign(sys.argv[1], g); fix(sys.argv[1], g)
