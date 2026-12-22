"""Вторая анимация перезарядки АК — для пушек с обычным магазином; из «Animated AKs-74u» — Vlasov Daniil, CC BY 4.0.
Берётся уже перенесённая анимация АКС-74У (исходный glTF не нужен): python3 ak_small_anim.py <пак> [ид,ид]
Источник движений — ref/aks74u_src.json (снято с пака 0.55). Кисти привязаны к магазину и рукоятке затвора каждой пушки (HOLD).
Прежние перезарядки (ak_anim.py) остаются как *_xmag — для увеличенных магазинов, когда они появятся."""
import sys, os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import pistol_anim as pa, gltf_anim as ga, handpose, packpatch as pp
from val_anim import ch
from animview import pose_at
FL = np.diag([1., -1, 1, 1]); FL[1, 3] = 24
SPEED = 1.45
SLIDE = {'aks74u': 3.0, 'ak74m': 3.86, 'akm': 3.3, 'vityaz': 3.2, 'an94': 3.2, 'saiga': 3.86}
# время исходника: [(t, вес)] — кисть на магазине; удар по донцу; правая на рукоятке
HOLD = {'reload_tactical': [(0, 0), (.15, 0), (.42, 1), (2.5, 1), (2.6, 1), (2.8, 1), (3.08, 0), (9, 0)],
        'reload_empty': [(0, 0), (.15, 0), (.42, 1), (.78, 1), (1.0, 0), (1.05, 0), (1.27, 1), (2.8, 1), (3.08, 0), (9, 0)]}
SLAP = [(0, 0), (2.5, 0), (2.62, 1), (9, 1)]; SLAPY = [(0, 0), (2.62, -2.4), (2.72, 0.2), (2.8, -0.2), (9, -1.5)]
BOLT = [(0, 0), (3.08, 0), (3.32, 1), (3.77, 1), (4.0, 0), (9, 0)]; OUT = [(0, 1), (3.3, 1), (3.44, 0), (3.74, 0), (3.85, 1), (9, 1)]
DIP = {'reload_tactical': 1.26, 'reload_empty': 1.14}                     # старый магазин уходит за край экрана — возвращается новый
sm = lambda x: x * x * (3 - 2 * x)
def L(tab, t): return float(np.interp(t, [a for a, _ in tab], [b for _, b in tab]))

class Aks:
    def __init__(s, path=os.path.join(HERE, 'ref/aks74u_src.json')):
        d = json.load(open(path)); s.bones, s.an, s.mag = d['bones'], d['animations'], np.array(d['mag']); s.fk = handpose.FK(s.bones); s.I = s.an['static_idle']
        P = pose_at(s.I, s.I, 0); s.r0 = {a: s.fk.arm(a, P) for a in ('left', 'right')}
    def at(s, A, t):
        P = pose_at(A, s.I, t); root = P.pop('root', {}); D = FL @ s.fk.world('magazine', P) @ np.linalg.inv(s.fk.world('magazine', {})) @ FL
        return root, D, P.get('bolt', {}).get('position', [0, 0, 0])[2], {a: s.fk.arm(a, P) for a in ('left', 'right')}

def snapshot(pack, out):
    G = pa.Gun(pack, 'aks74u'); M = np.array(G.B['mag_standard']['poly_mesh']['positions']); a = G.anim['animations']
    json.dump({'bones': G.bones, 'mag': top_of(M).tolist(), 'animations': {k: a[k] for k in ('static_idle', 'reload_tactical', 'reload_empty', 'draw', 'put_away')}}, open(out, 'w'), separators=(',', ':'))

def top_of(M): return np.array([(M[:, 0].min() + M[:, 0].max()) / 2, M[:, 1].max() - 0.5, M[M[:, 1] > M[:, 1].max() - 1.5][:, 2].mean()])

def clip(G, S, name, c, speed=SPEED, hands_step=1 / 30):
    A = S.an[name]; T = A['animation_length']; rel = name.startswith('reload'); z0, z1 = name != 'draw', name != 'put_away'
    ts = sorted(set([round(float(x), 4) for x in np.arange(0, T, 1 / 20)] + [round(T, 4)])); B = {}; rr, rp, mr, mp, sl = [], [], [], [], []; K = {'left': [], 'right': []}; X = {a: G.hand[a]['x'].copy() for a in K}
    for t in ts:
        root, D, bz, arm = S.at(A, t); u = t / speed
        rr.append((u, root.get('rotation', [0, 0, 0]))); rp.append((u, root.get('position', [0, 0, 0])))
        if rel:   # магазин: тот же поворот и сдвиг, что у верха магазина АКС-74У
            R = ga._ortho(D)[:3, :3]; d = (D @ np.r_[S.mag, 1])[:3] - S.mag - [0, 11 * np.exp(-((t - DIP[name]) / 0.17) ** 2), 0]; N = np.eye(4); N[:3, :3] = R; N[:3, 3] = c['top'] + d - R @ c['top']
            r_, p_ = ga._bone_ch(N, G.bones['mag_and_bullet']['pivot']); mr.append((u, r_)); mp.append((u, p_)); sl.append((u, [0, 0, bz / 3.0 * c['slide']]))
        for a in K:
            H = G.hand[a]; h, s_, pl = arm[a]; h0, s0, p0 = S.r0[a]
            if (t == 0 and z0) or (t == ts[-1] and z1): K[a].append((u, H['pose'])); X[a] = H['x'].copy(); continue
            q = h + H['h'] - h0; w = 0.0
            if rel and a == 'left':
                w = sm(L(HOLD[name], t)); k = sm(L(SLAP, t)); p = c['hold'] * (1 - k) + (c['low'] + [0, L(SLAPY, t), 0]) * k; q = q * (1 - w) + (N @ np.r_[p, 1])[:3] * w
            if name == 'reload_empty' and a == 'right':
                w = sm(L(BOLT, t)); o = L(OUT, t); q = q * (1 - w) + (c['handle'] + [-0.7 - 1.6 * o, -0.3, 0.5 - 0.5 * o] + np.array([0, 0, bz / 3.0 * c['slide']])) * w
            if w == 0 and np.abs(h - h0).max() < 0.05 and np.abs(s_ - s0).max() < 0.2: K[a].append((u, H['pose'])); X[a] = H['x'].copy(); continue
            sh = q + (s_ - h) + (H['sh'] - H['h']) - (s0 - h0); pm = pl + H['palm'] - p0; pm /= np.linalg.norm(pm)
            pose, _, _, _, X[a] = handpose.solve(G.bones, a, q, sh, pm, X[a]); K[a].append((u, pose))
    def un(ks):
        out = []; last = None
        for t, r in ks:
            r = [v - 360 * round((v - l) / 360) for v, l in zip(r, last)] if last else list(r); out.append((t, r)); last = r
        return out
    B['root'] = {'rotation': ch(un(rr), False), 'position': ch(rp, False)}
    if rel: B['mag_and_bullet'] = {'rotation': ch(un(mr), False), 'position': ch(mp, False)}
    if name == 'reload_empty': B['bolt'] = {'position': ch(sl, False)}
    for a in K:
        r = un([(t, p['rotation']) for t, p in K[a]]); B[a + 'hand'] = {'rotation': ch(r, False), **{k: ch([(t, p[k]) for t, p in K[a]], False) for k in ('position', 'scale')}}
    return {'loop': False, 'animation_length': round(T / speed, 4), 'bones': B}

def build(pack, gid, S):
    G = pa.Gun(pack, gid); an = G.anim['animations']; M = np.array(G.B['mag_standard']['poly_mesh']['positions']); lo, hi = M.min(0), M.max(0)
    band = lambda y, h: M[np.abs(M[:, 1] - y) < h].mean(0); ym = lo[1] + (hi[1] - lo[1]) * 0.38; m = band(ym, 0.8); b = band(lo[1] + 0.3, 0.8)
    B = np.array(G.B['bolt']['poly_mesh']['positions']); hx = (hi[0] - lo[0]) / 2
    c = dict(top=top_of(M), hold=np.array([m[0] + max(0.35, hx - 0.4), ym, m[2]]), low=np.array([m[0] + 0.2, lo[1] - 0.5, b[2]]), handle=B[B[:, 0] < B[:, 0].min() + 0.6].mean(0), slide=SLIDE[gid])
    new = {n: clip(G, S, n, c) for n in ('reload_tactical', 'reload_empty')}
    if gid != 'aks74u':
        for n in new: an[n + '_xmag'] = an[n]                          # большая — от ak_anim.py
        new['draw'] = clip(G, S, 'draw', c, 1.8); new['put_away'] = clip(G, S, 'put_away', c, 1.8)
    an.update(new)
    if gid == 'aks74u':
        for n in ('reload_tactical', 'reload_empty'): an[n + '_xmag'] = an[n]
    json.dump(G.anim, open(os.path.join(pack, 'assets/zone/animations', gid + '.animation.json'), 'w'), separators=(',', ':'))
    set_times(pack, gid, {'tactical': 2.72 / SPEED, 'empty': 3.85 / SPEED}, an); print(gid, {k: v.round(1).tolist() if hasattr(v, 'round') else v for k, v in c.items()})

def set_times(pack, gid, feed, an):
    p = os.path.join(pack, 'data/zone/data/guns', gid + '_data.json'); d = json.load(open(p))
    d['reload']['feed'] = {k: round(v, 3) for k, v in feed.items()}; d['reload']['cooldown'] = {k: an['reload_' + k]['animation_length'] for k in ('tactical', 'empty')}
    json.dump(d, open(p, 'w'), ensure_ascii=False, indent=1); print('  ', d['reload']['feed'], d['reload']['cooldown'])

if __name__ == '__main__':
    if sys.argv[1] == 'snapshot': snapshot(sys.argv[2], sys.argv[3]); sys.exit()
    S = Aks()
    for g in (sys.argv[2].split(',') if len(sys.argv) > 2 else SLIDE): build(sys.argv[1], g, S)
