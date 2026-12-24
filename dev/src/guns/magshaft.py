"""Магазин с закрытой шахтой («Витязь»): python3 magshaft.py <пак> vityaz  — один раз на копии пака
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

def slerp(A, B, w):
    from scipy.spatial.transform import Rotation as R, Slerp
    return Slerp([0, 1], R.from_matrix([A, B]))(w).as_matrix()

def run(pack, gid):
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
