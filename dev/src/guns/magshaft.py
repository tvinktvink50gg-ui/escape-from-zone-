"""Магазин не сквозь пушку: python3 magshaft.py <пак> vityaz|aks74u|saiga|l85a1|an94|ak74m|l96a1|usp|pkp|svd|bizon  — один раз, на анимации до правки. «Витязь» — закрытая шахта, АК — rock()
Движения взяты у АКС-74У: там магазин качают вперёд, и у пушки с шахтой он проходил сквозь её стенки. Здесь магазин выходит вниз по своей дуге,
пока верх не выйдет из шахты, и только потом уходит по прежнему пути; вставляется так же снизу. Левая кисть идёт вместе с ним."""
import sys, os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import pistol_anim as pa, gltf_anim as ga, handpose
from val_anim import ch
from animview import pose_at
from ak_small_anim import FL, HOLD, SPEED, L, sm
# время: вниз по шахте (начало, конец), вернулись на прежний путь; с прежнего пути (начало), под шахтой, ход вверх (время, глубина)
CFG = {'vityaz': dict(depth=3.7, y0=6.0, times={
    'reload_tactical': dict(a=.667, b=.83, c=1.0, d=1.30, e=1.55, up=[(1.55, 3.7), (1.633, 2.5), (1.667, 1.94), (1.70, .75), (1.733, 0)]),
    'reload_empty': dict(a=.70, b=.865, c=1.03, d=1.36, e=1.615, up=[(1.615, 3.7), (1.70, 2.45), (1.733, 1.9), (1.767, .72), (1.80, 0)])})}

# АК: магазин откидывается вперёд на переднем зацепе (tilt °), выходит вдоль своей оси (depth), вставляется так же; рядом с коробкой не задевает её (push)
AK_T = dict(a=.25, r=.37, b=.47, c=.64, d=1.27, e=1.53, u=1.655, f=1.77); CFG.update({g: dict(rock=True, tilt=24, depth=d, times={'reload_tactical': AK_T, 'reload_empty': dict(AK_T, c=.62)}) for g, d in (('aks74u', 2.05), ('saiga', 1.85))})

def slerp(A, B, w):
    from scipy.spatial.transform import Rotation as R, Slerp
    return Slerp([0, 1], R.from_matrix([A, B]))(w).as_matrix()

def rock(pack, gid):
    import magclip as mc, animview as av
    C = CFG[gid]; G = pa.Gun(pack, gid); an = G.anim['animations']; I = an['static_idle']; fk = handpose.FK(G.bones); M = np.array(G.B['mag_standard']['poly_mesh']['positions']); top = M[M[:, 1] > M[:, 1].max() - .8]; F = np.array([0, top[:, 1].max() - .15, top[:, 2].min()]); mid = np.r_[M.mean(0), 1]
    polys = av.load(pack, gid)[1]; S = mc.solid(polys, [n for n in polys if n not in ('mag_standard', 'bullet', 'additional_magazine')]); q = np.unique(M.round(2), axis=0); q = np.c_[q[np.linspace(0, len(q) - 1, min(900, len(q))).astype(int)], np.ones(min(900, len(q)))]; hit = lambda E: float(mc.inside(S, (q @ E.T)[:, :3], .02).mean())
    print(gid, 'зацеп', F.round(2))
    def Z(a, d):
        a = np.radians(a); c, n = np.cos(a), np.sin(a); R = np.array([[1, 0, 0], [0, c, -n], [0, n, c]]); E = np.eye(4); E[:3, :3] = R if (R @ [0, -1, 0])[2] < 0 else R.T; E[:3, 3] = F - E[:3, :3] @ F + E[:3, :3] @ [0, -d, 0]; return E
    for name, W in C['times'].items():
        A = an[name]; T = A['animation_length']; mb = A['bones']['mag_and_bullet']; lt = [float(k) for k in A['bones']['lefthand']['rotation']]; ts = sorted(set(np.round(np.r_[np.arange(0, T, 1 / 60), T, lt, list(W.values())], 4)))
        def world(t): P = pose_at(A, I, t); P.pop('root', None); P['mag_and_bullet'] = {k: v for k, v in P['mag_and_bullet'].items() if k != 'scale'}; return P, FL @ fk.world('magazine', P) @ np.linalg.inv(fk.world('magazine', {})) @ FL
        up = lambda a, b, t: sm(np.clip((t - a) / (b - a), 0, 1))
        def new(t, N):
            if t <= W['a'] or t >= W['f']: return np.eye(4)
            if t <= W['b']: return Z(C['tilt'] * up(W['a'], W['r'], t), C['depth'] * up(W['r'] - .04, W['b'], t))
            if t >= W['e']: return Z(C['tilt'] * (1 - up(W['u'], W['f'], t)), C['depth'] * (1 - up(W['e'], W['u'], t)))
            if W['c'] < t < W['d']: return N
            w = up(W['b'], W['c'], t) if t <= W['c'] else 1 - up(W['d'], W['e'], t); K = Z(C['tilt'], C['depth'] + 1.2 * np.sin(np.pi * w)); O = np.eye(4); O[:3, :3] = slerp(K[:3, :3], N[:3, :3], w); p = (1 - w) * (K @ mid)[:3] + w * (N @ mid)[:3]; O[:3, 3] = p - O[:3, :3] @ mid[:3]; return O
        X = {t: world(t) for t in ts}; E = {t: new(t, X[t][1]) for t in ts}; free = [W['b'] < t < W['e'] for t in ts]; px = np.zeros(len(ts))
        for i, t in enumerate(ts):                                       # сколько отвести влево, чтобы не задеть коробку
            while free[i] and px[i] < 4 and hit(E[t] + np.array([[0, 0, 0, px[i]]] + [[0] * 4] * 3)) > .002: px[i] += .1
        tt = np.array(ts); px = np.array([px[np.abs(tt - t) < .06].max() for t in ts]); px = np.array([np.average(px, weights=np.exp(-((tt - t) / .035) ** 2)) for t in ts]) * np.array([min(1, max(0, min((t - W['b']) / .05, (W['e'] - t) / .05))) for t in ts])
        for t, d in zip(ts, px): E[t] = E[t] + np.array([[0, 0, 0, d]] + [[0] * 4] * 3)
        print(' ', name, 'отвести до %.1f' % px.max(), 'касание по кадрам до %.1f%%' % (100 * max(hit(E[t]) for t, f in zip(ts, free) if f)))
        x = G.hand['left']['x'].copy(); hand = []
        for t in sorted(set(lt) | {t for t in ts if W['a'] - .1 < t < W['f'] + .1}):
            P, N = X[t]; D = E[t] @ np.linalg.inv(N); w = sm(L(HOLD[name], t * SPEED)); h, s, pl = fk.arm('left', P)
            if np.abs(D - np.eye(4)).max() * w < 2e-3: hand.append((t, {k: P['lefthand'][k] for k in ('rotation', 'position', 'scale')})); continue
            q_ = h * (1 - w) + (D @ np.r_[h, 1])[:3] * w; pm = pl * (1 - w) + D[:3, :3] @ pl * w; pm /= np.linalg.norm(pm); pose, _, _, _, x = handpose.solve(G.bones, 'left', q_, s + (q_ - h) * .4, pm, x); hand.append((t, pose))
        def un(ks):
            out = []; last = None
            for t, r in ks: r = [v - 360 * round((v - l) / 360) for v, l in zip(r, last)] if last else list(r); out.append((t, r)); last = r
            return out
        B = [(t, *ga._bone_ch(E[t], G.bones['mag_and_bullet']['pivot'])) for t in ts]; mb['rotation'], mb['position'] = ch(un([(t, r) for t, r, _ in B]), False), ch([(t, p) for t, _, p in B], False); A['bones']['lefthand'] = {'rotation': ch(un([(t, p['rotation']) for t, p in hand]), False), **{k: ch([(t, p[k]) for t, p in hand], False) for k in ('position', 'scale')}}
    json.dump(G.anim, open(os.path.join(pack, 'assets/zone/animations', gid + '.animation.json'), 'w'), separators=(',', ':'))

# путь по точкам: время → (x, y, z середины магазина от места, поворот °); поворот берётся прежний, уменьшенный
WAY = {'l85a1': {'reload_tactical+': [(.633, 0, 0, 0), (.65, .16, 0, 0), (.667, .24, 0, 0), (.683, 0, 0, 0)], 'reload_empty': [(.567, 0, 0, 0, 0), (.6, 0, -.5, 0, 0), (.633, 0, -1.3, -.05, 1), (.667, 0, -2.4, -.15, 2), (.70, 0, -3.4, -.4, 4), (.733, .35, -4.2, -1.1, 7), (.767, 1.4, -4.6, -2.2, 13), (.8, 2.25, -4.75, -3.1, 22),
    (1.333, 4.46, -5.54, -3.65, 39), (1.367, 2.9, -4.95, -2.5, 25), (1.4, 1.25, -4.4, -1.3, 13), (1.433, .25, -3.7, -.5, 5), (1.467, 0, -2.3, -.15, 2), (1.5, 0, -.9, 0, 1), (1.533, 0, 0, 0, 0)]}}
# 0.70: ещё шесть пушек. Ключ «имя:additional_magazine» — старый магазин отдельной костью, «имя+» — добавка (dx, dy, dz) к прежнему пути; k — ход вдоль оси шахты
WAY['an94'] = {'reload_tactical:additional_magazine': [(.867, 0, 0, 0, 0), (.9, 0, -.8, -.3, 5), (.933, 0, -1.75, -1.0, 14), (.967, .3, -2.0, -2.0, 23), (1.0, .4, -2.0, -2.3, 25), (1.033, .1, -2.3, -1.9, 22)],
    'reload_tactical': [(1.067, .9, -1.8, -1.3, 21), (1.1, .3, -1.8, -1.3, 19), (1.133, .05, -1.75, -1.3, 18), (1.2, 0, -1.7, -1.1, 14), (1.3, 0, -1.6, -.75, 9), (1.4, 0, -1.5, -.5, 6), (1.467, 0, -1.3, -.3, 4), (1.5, 0, -.55, -.1, 1), (1.533, 0, 0, 0, 0)]}
WAY['ak74m'] = {'reload_tactical:additional_magazine': [(1.0, 0, 0, 0, 0), (1.033, 0, -.5, -.7, 10), (1.067, 0, -1.5, -2.6, 33), (1.1, 0, -.9, -4.4, 55), (1.133, .2, 0, -7.1, 78)], 'reload_empty:additional_magazine': [(.967, 0, 0, 0, 0), (1.0, 0, -.5, -.7, 10), (1.033, 0, -1.5, -2.6, 33), (1.067, 0, -1.0, -4.3, 53), (1.1, .1, -.2, -6.1, 70)]}
_o = [(0, 0, 0, 0, 0), (.033, 0, -.4, 0, 0), (.067, 0, -1.1, -.05, 1), (.1, 0, -1.9, -.1, 2), (.133, 0, -2.65, -.15, 4), (.167, .15, -3.15, -.3, 7), (.2, .8, -3.5, -.45, 11), (.233, 1.45, -3.85, -.45, 14)]
_i = [(0, 3.7, -4.7, 4.0, 19), (.033, 2.9, -4.0, 1.8, 20), (.067, 2.1, -3.6, .4, 17), (.1, 1.2, -3.3, 0, 11), (.133, .45, -3.05, 0, 6), (.167, .05, -2.75, 0, 3), (.2, 0, -2.0, 0, 1), (.233, 0, -.9, 0, 0), (.267, 0, 0, 0, 0)]
_at = lambda t, w: [(round(t + a, 4), *b) for a, *b in w]
WAY['l96a1'] = {'reload_tactical': _at(.467, _o) + [(.733, 1.8, -4.1, -.45, 15), (.767, 1.8, -4.4, -.4, 16)] + _at(1.633, _i), 'reload_empty': _at(1.033, _o) + [(1.3, 2.0, -5.0, -.15, 16)] + _at(2.033, _i)}
_u = [(0, 4.5, -5.0, -.1, 27), (.033, 3.3, -5.4, 0, 22), (.067, 2.1, -5.7, .2, 16), (.1, 1.0, -5.75, .4, 10), (.133, .3, -5.4, .6, 5), (.167, 0, -4.4, 'k', 2), (.2, 0, -3.1, 'k', 0), (.233, 0, -1.8, 'k', 0), (.267, 0, -.7, 'k', 0), (.3, 0, 0, 0, 0)]
WAY['usp'] = {'reload_tactical': [(.4, 0, 0, 0, 0), (.433, 0, -1.2, 'k', 0), (.467, 0, -3.2, 'k', 0), (.5, 0, -6.0, 'k', 3), (.533, 0, -9.9, -.2, 7)] + _at(1.233, _u), 'reload_empty': [(.4, 0, 0, 0, 0), (.433, 0, -1.2, 'k', 0), (.467, 0, -3.2, 'k', 0), (.5, 0, -5.9, 'k', 3), (.533, 0, -9.8, -.2, 7)] + _at(1.233, _u)}
_po = [(0, 0, 0, 0, 0), (.033, .05, -.8, -.05, 0), (.067, 1.0, -1.5, .1, 1), (.1, 3.4, -2.0, .6, 6)]; _pi = [(0, 6.2, -3.6, 2.4, 10), (.033, 4.5, -2.7, 1.5, 6), (.067, 2.8, -2.0, .7, 3), (.1, 1.2, -1.55, .2, 1), (.133, .2, -1.2, 0, 0), (.167, 0, -.5, 0, 0), (.2, 0, 0, 0, 0)]
WAY['pkp'] = {'reload_tactical': _at(1.233, _po) + [(1.367, 6.0, -2.6, 1.5, 13)] + _at(2.033, _pi), 'reload_empty': _at(2.0, _po) + [(2.133, 6.1, -2.6, 1.4, 12)] + _at(2.733, _pi)}
_s = [(0, 2.9, -1.0, 0), (.1, 3.2, -1.4, 0), (.167, 2.6, -1.4, 0), (.2, 1.7, -1.0, 0), (.233, .8, -.6, 0), (.267, .2, -.3, 0), (.3, 0, 0, 0)]
WAY['svd'] = {'reload_tactical+': _at(1.333, _s), 'reload_empty+': _at(1.4, _s)}
WAY['bizon'] = {'reload_tactical': [(1.633, 2.0, -3.0, -2.9, 18), (1.667, .7, -1.8, -1.8, 15), (1.7, .05, -1.2, -1.0, 9), (1.733, 0, -.5, -.35, 3), (1.767, 0, 0, 0, 0)], 'reload_empty': [(1.367, 2.6, -3.7, -3.4, 25), (1.4, 1.1, -2.2, -2.0, 14), (1.433, .15, -1.35, -1.1, 9), (1.467, 0, -.5, -.35, 3), (1.5, 0, 0, 0, 0)]}
_v = [(0, 0, 0, 0), (.035, 1.6, 0, 0), (.067, 2.6, -.2, 0), (.1, 2.5, -.3, 0), (.133, 1.7, -.2, 0), (.167, .6, 0, 0), (.2, 0, 0, 0)]
WAY['vityaz'] = {'reload_tactical+': _at(1.3, _v), 'reload_empty+': _at(1.367, _v)}              # после основной правки: python3 magshaft.py <пак> vityaz way — новый магазин мимо рукоятки
def way(pack, gid):
    G = pa.Gun(pack, gid); an = G.anim['animations']; I = an['static_idle']; fk = handpose.FK(G.bones); M = np.array(G.B['mag_standard']['poly_mesh']['positions']); c = M.mean(0); d = M - c; ax = np.linalg.svd(d[:, 1:], full_matrices=False)[2][0]; ax = ax * np.sign(ax[0]); kz = ax[1] / ax[0]
    same = {n: [m for m in an if m != n and an[m] == an[n]] for n in {k.split(':')[0].rstrip('+') for k in WAY[gid]}}
    for key, W in WAY[gid].items():
        name, _, bone = key.partition(':'); add = name.endswith('+'); name = name.rstrip('+'); bone = bone or 'mag_and_bullet'; wn = 'magazine' if bone == 'mag_and_bullet' else bone; A = an[name]; mb = A['bones'][bone]; W = [tuple(kz * w[2] if v == 'k' else v for v in w) for w in W]; Wt = np.array([w if len(w) == 5 else (*w, 0) for w in W], float)
        ts = sorted({float(k) for ch_ in ('rotation', 'position') for k in mb[ch_]} | set(Wt[:, 0]) | {float(k) for k in A['bones']['lefthand']['rotation']}); segs = np.split(np.arange(len(Wt)), np.where(np.diff(Wt[:, 0]) >= .3)[0] + 1); seg = lambda t: next((i for i, q in enumerate(segs) if Wt[q[0], 0] <= t <= Wt[q[-1], 0]), None)
        def world(t): P = pose_at(A, I, t); P.pop('root', None); P[bone] = {k: v for k, v in P[bone].items() if k != 'scale'}; return P, FL @ fk.world(wn, P) @ np.linalg.inv(fk.world(wn, {})) @ FL
        X = {t: world(t) for t in ts}; E = {}; ang = {t: np.degrees(np.arccos(np.clip((np.trace(X[t][1][:3, :3]) - 1) / 2, -1, 1))) for t in ts}
        for t in ts:
            N = X[t][1]
            if seg(t) is None: E[t] = N; continue
            x, y, z, a = (np.interp(t, Wt[:, 0], Wt[:, i]) for i in (1, 2, 3, 4))
            if add: E[t] = N.copy(); E[t][:3, 3] += [x, y, z]; continue
            r = min((q for q in ts if ang[q] > 6), key=lambda q: abs(q - t)) if ang[t] <= 6 else t; O = np.eye(4); O[:3, :3] = slerp(np.eye(3), X[r][1][:3, :3], min(1, a / ang[r])) if a > .05 else np.eye(3); O[:3, 3] = c + [x, y, z] - O[:3, :3] @ c; E[t] = O
        if bone == 'mag_and_bullet':
            grip = lambda t: (np.linalg.inv(X[t][1]) @ np.r_[fk.arm('left', X[t][0])[0], 1])[:3]; g0 = [np.median([grip(t) for t in ts if seg(t) == i], 0) for i in range(len(segs))]; x = G.hand['left']['x'].copy(); hand = []
            for t in ts:
                P, N = X[t]; D = E[t] @ np.linalg.inv(N); w = 0 if seg(t) is None else float(np.clip(1.6 - np.linalg.norm(grip(t) - g0[seg(t)]) / 2, 0, 1)); h, s, pl = fk.arm('left', P)
                if np.abs(D - np.eye(4)).max() * w < 2e-3: hand.append((t, {k: P['lefthand'][k] for k in ('rotation', 'position', 'scale')})); continue
                q = h * (1 - w) + (D @ np.r_[h, 1])[:3] * w; pm = pl * (1 - w) + D[:3, :3] @ pl * w; pm /= np.linalg.norm(pm); pose, _, _, _, x = handpose.solve(G.bones, 'left', q, s + (q - h) * .5, pm, x); hand.append((t, pose))
        def un(ks):
            out = []; last = None
            for t, r in ks: r = [v - 360 * round((v - l) / 360) for v, l in zip(r, last)] if last else list(r); out.append((t, r)); last = r
            return out
        B = [(t, *ga._bone_ch(E[t], G.bones[bone]['pivot'])) for t in ts]; mb['rotation'], mb['position'] = ch(un([(t, r) for t, r, _ in B]), False), ch([(t, p) for t, _, p in B], False)
        if bone == 'mag_and_bullet': A['bones']['lefthand'] = {'rotation': ch(un([(t, p['rotation']) for t, p in hand]), False), **{k: ch([(t, p[k]) for t, p in hand], False) for k in ('position', 'scale')}}
    for n, l in same.items():
        for m in l: an[m] = an[n]
    json.dump(G.anim, open(os.path.join(pack, 'assets/zone/animations', gid + '.animation.json'), 'w'), separators=(',', ':'))

def drop(pack, gid):
    """у АК-74М и АН-94 выбитый магазин на один кадр прыгал в приклад (место стоянки) — пусть падает дальше, пока не исчезнет"""
    f = os.path.join(pack, 'assets/zone/animations', gid + '.animation.json'); J = json.load(open(f))
    for n, A in J['animations'].items():
        b = A['bones'].get('additional_magazine')
        if not n.startswith('reload') or not b or not isinstance(b.get('scale'), dict): continue
        ks = sorted(b['position'], key=float); on = [float(k) for k in b['scale'] if b['scale'][k][0] > .5]; j = next((i for i in range(1, len(ks)) if on and on[0] < float(ks[i]) <= on[-1] + .01 and b['position'][ks[i]][2] - b['position'][ks[i - 1]][2] > 15), None)
        if j is None: continue
        t0, p0 = float(ks[j - 1]), b['position'][ks[j - 1]]
        for k in ks[j:]: d = min(float(k) - t0, .16); b['position'][k] = [p0[0], round(p0[1] - 175 * d - 400 * d * d, 4), round(p0[2] - 45 * d, 4)]
        r0 = b['rotation'][ks[j - 1]]
        for k in b['rotation']:
            if float(k) > t0: b['rotation'][k] = r0
        b['scale'] = {**{k: v for k, v in b['scale'].items() if float(k) < on[-1] - 1e-6}, '%.4f' % (t0 + .15): [1.0, 1.0, 1.0], '%.4f' % (t0 + .152): [0.0, 0.0, 0.0]}; print(gid, n, 'падает с', t0)
    json.dump(J, open(f, 'w'), separators=(',', ':'))

def run(pack, gid):
    if gid in WAY and (gid not in CFG or 'way' in sys.argv): way(pack, gid); return drop(pack, gid)
    if CFG[gid].get('rock'): return rock(pack, gid)
    C = CFG[gid]; G = pa.Gun(pack, gid); an = G.anim['animations']; I = an['static_idle']; fk = handpose.FK(G.bones); M = np.array(G.B['mag_standard']['poly_mesh']['positions'])
    # дуга магазина: окружность через середину сечений
    ys = np.linspace(M[:, 1].min() + 1.2, M[:, 1].max() - .8, 12); mid = np.array([[(s[:, 2].min() + s[:, 2].max()) / 2, y] for y in ys for s in [M[np.abs(M[:, 1] - y) < .7]] if len(s)]); q = np.c_[2 * mid, np.ones(len(mid))]; cz, cy, k = np.linalg.lstsq(q, (mid ** 2).sum(1), rcond=None)[0]; R = np.sqrt(k + cz * cz + cy * cy)
    print(gid, 'центр дуги z %.1f y %.1f радиус %.1f' % (cz, cy, R)); sg = None
    def arc(s):
        N = np.eye(4); a = s / R
        def rot(a): c, n = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -n], [0, n, c]])
        p = np.array([0, C['y0'], np.interp(C['y0'], mid[:, 1], mid[:, 0])]); o = np.array([0, cy, cz]); r = rot(a) if ((rot(.01) @ (p - o)) - (p - o))[1] < 0 else rot(-a); N[:3, :3] = r; N[:3, 3] = o - r @ o; return N
    for name, W in C['times'].items():
        A = an[name]; T = A['animation_length']; old = {}; mb = A['bones']['mag_and_bullet']; ts = sorted(set(np.round(np.r_[np.arange(0, T, 1 / 60), T, [W[k] for k in 'abcde'], [t for t, _ in W['up']]], 4)))
        def world(t): P = pose_at(A, I, t); P.pop('root', None); P['mag_and_bullet'] = {k: v for k, v in P['mag_and_bullet'].items() if k != 'scale'}; return P, FL @ fk.world('magazine', P) @ np.linalg.inv(fk.world('magazine', {})) @ FL
        def new(t, N):
            if t <= W['a'] or t >= W['up'][-1][0]: return arc(0) if W['a'] - .1 < t < W['a'] or t >= W['up'][-1][0] and t < W['up'][-1][0] + .3 else N
            if t < W['b']: return arc(C['depth'] * ((t - W['a']) / (W['b'] - W['a'])) ** 1.5)
            if t < W['c']: w = sm((t - W['b']) / (W['c'] - W['b'])); Z = arc(C['depth'] + 2.2 * np.sin(np.pi * min(1, w)) ** 1.0 + 9 * w * (1 - w))
            elif t >= W['e']: return arc(L(W['up'], t))
            elif t > W['d']: w = 1 - sm((t - W['d']) / (W['e'] - W['d'])); Z = arc(C['depth'] + 12 * w * (1 - w))
            else: return N
            O = np.eye(4); O[:3, :3] = slerp(Z[:3, :3], N[:3, :3], w); c0 = np.r_[M.mean(0), 1]; p = (1 - w) * (Z @ c0)[:3] + w * (N @ c0)[:3]; p[1] -= (10 if t > W['d'] else 1) * w * (1 - w); O[:3, 3] = p - O[:3, :3] @ c0[:3]; return O
        r_, p_, hand = [], [], []; x = G.hand['left']['x'].copy(); lt = sorted(float(k) for k in A['bones']['lefthand']['rotation'])
        for t in ts:
            P, N = world(t); Z = new(t, N); r, p = ga._bone_ch(Z, G.bones['mag_and_bullet']['pivot']); r_.append((t, r)); p_.append((t, p))
        for t in sorted(set(lt) | {t for t in ts if W['a'] - .05 <= t <= W['c'] + .05 or W['d'] - .05 <= t <= W['up'][-1][0] + .05}):
            P, N = world(t); E = new(t, N) @ np.linalg.inv(N); w = sm(L(HOLD[name], t * SPEED)); h, s, pl = fk.arm('left', P)
            if np.abs(E - np.eye(4)).max() * w < 2e-3: hand.append((t, {k: P['lefthand'][k] for k in ('rotation', 'position', 'scale')})); continue
            q = h * (1 - w) + (E @ np.r_[h, 1])[:3] * w; pm = pl * (1 - w) + E[:3, :3] @ pl * w; pm /= np.linalg.norm(pm); pose, _, _, _, x = handpose.solve(G.bones, 'left', q, s + q - h, pm, x); hand.append((t, pose))
        def un(ks):
            out = []; last = None
            for t, r in ks: r = [v - 360 * round((v - l) / 360) for v, l in zip(r, last)] if last else list(r); out.append((t, r)); last = r
            return out
        mb['rotation'], mb['position'] = ch(un(r_), False), ch(p_, False); A['bones']['lefthand'] = {'rotation': ch(un([(t, p['rotation']) for t, p in hand]), False), **{k: ch([(t, p[k]) for t, p in hand], False) for k in ('position', 'scale')}}
    json.dump(G.anim, open(os.path.join(pack, 'assets/zone/animations', gid + '.animation.json'), 'w'), separators=(',', ':'))

if __name__ == '__main__': run(sys.argv[1], sys.argv[2])
