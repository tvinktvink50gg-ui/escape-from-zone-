"""Как человек держит каждую пушку от третьего лица: кисти из grips.py переносятся в координаты самой пушки (точки модели от рукоятки, как в NpcPose.gunM).
python3 holds.py <распакованный Zone-Guns> → holds.bin (stalnpc и stalface): кисти (3×4 + 20 углов), приклад, дуло, линия прицела, магазин, затвор. Нужны /tmp/grips/*.pkl (grips.py)."""
import sys, json, struct, glob, os, pickle, numpy as np; R = os.path.dirname(os.path.abspath(__file__)) + '/../'; sys.path[:0] = [R + 'guns', R + 'guns/tools']
import handpose as hp
K, S = 48.9, .6; Dm = np.diag([-1., -1, 1, 1]); Dm[1, 3] = 24; RZ = np.diag([-1., -1, 1, 1]); mir = lambda M: np.diag([-1., 1, 1, 1]) @ M @ np.diag([-1., 1, 1, 1]); nrm = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
def first(v):
    if isinstance(v, (int, float)): return [v] * 3
    x = v[min(v, key=float)] if all(k.replace('.', '').replace('-', '').isdigit() for k in v) else v; return x if isinstance(x, list) else x.get('post', x.get('vector')) if isinstance(x, dict) else [x] * 3
def fpose(q):
    import grips as g; return g.fpose(q)
def main(pack):
    A = pack + '/assets/zone/'; out = []
    for p in sorted(glob.glob('/tmp/grips/*.pkl')):
        i = os.path.basename(p)[:-4]; f = A + f'geo_models/gun/{i}_geo.json'
        if not os.path.exists(f): print('нет в паке', i); continue
        geo = json.load(open(f))['minecraft:geometry'][0]; B = {b['name']: b for b in geo['bones']}; fk = hp.FK({n: {'pivot': b['pivot'], 'parent': b.get('parent')} for n, b in B.items()}); an = json.load(open(A + f'animations/{i}.animation.json'))['animations']['static_idle']['bones']; idle = {b: {k: (v if isinstance(v, list) else first(v)) for k, v in t.items()} for b, t in an.items()}
        h = np.array(B['thirdperson_hand']['pivot'], float); W = lambda b, q: Dm @ fk.world(b, q)
        body = next(b['name'] for b in geo['bones'] if b.get('poly_mesh') and not b['name'].endswith('_illuminated') and b['name'] not in ('mount', 'akm_rail', 'bolt', 'mag_standard', 'bullet', 'shell_port', 'cover')); rel = W(body, idle) @ np.linalg.inv(W(body, {})); rel[:3, 3] /= K; back = np.linalg.inv(rel)
        def anchor(side):
            M = W(side + 'hand_pos', idle) @ RZ; o = (M @ np.array([-6 if side == 'right' else 6, 12, 0, 1.]))[:3] / K; a = np.eye(4); a[:3, :3] = nrm(M[:3, :3].T).T; a[:3, 3] = o; return a
        o = pickle.load(open(p, 'rb')); Hr = back @ anchor('right') @ o['right'][0]; Hl = mir(back) @ mir(anchor('left')) @ o['left'][0]
        def loc(H, m): L = np.diag([-K * S, -K * S, K * S, 1.]); L[:3, 3] = [(h[0] if m else -h[0]) * S, h[1] * S, -h[2] * S]; return (L @ H)[:3]
        P = {}; cut = lambda q: (np.asarray(q, float) - h) * [S, -S, S]
        for b in geo['bones']:
            if b.get('poly_mesh') and not any(k in b['name'] for k in ('illuminated', 'flash', 'shell', 'bullet', 'mount', '_rail')): P[b['name']] = cut(np.array(b['poly_mesh']['positions'])[np.unique([v[0] for q in b['poly_mesh']['polys'] for v in q])])
        X = np.vstack([v for n, v in P.items() if n != 'mag_standard']); z1 = X[:, 2].max(); e = X[X[:, 2] > z1 - 1.0]; butt = (np.median(e[:, 1]), z1); mz = cut(B['muzzle_flash']['pivot'])[2] if 'muzzle_flash' in B else X[:, 2].min(); iv = cut(B['iron_view']['pivot'])
        m = P.get('mag_standard'); mag = (m.min(0) + m.max(0)) / 2 if m is not None else np.zeros(3); low = m[:, 1].max() if m is not None else 0; bo = P.get('bolt'); bolt = np.array([0, *((bo.min(0) + bo.max(0)) / 2)[1:]]) if bo is not None else np.array([0, iv[1] + 1, -2.]); 
        if bo is not None: bolt[0] = bo[:, 0][np.abs(bo[:, 0]).argmax()]
        out.append((i, loc(Hr, 0), fpose(o['right'][1]), loc(Hl, 1), fpose(o['left'][1]), [butt[0], butt[1], mz, iv[0], iv[1], iv[2], *mag, low, *bolt]))
        J3 = np.array([.488, .263, -.207, 1]); print(i.ljust(9), 'запястья', np.round(loc(Hr, 0) @ J3, 1), np.round(loc(Hl, 1) @ J3, 1), 'приклад', np.round(butt, 1), 'дуло', round(float(mz), 1), 'прицел', np.round(iv, 1), 'магазин', np.round(mag, 1), round(float(low), 1), 'затвор', np.round(bolt, 1))
    b = struct.pack('>ii', 0x53544844, len(out))
    for i, r, fr, l, fl, x in out: b += struct.pack('>H', len(i)) + i.encode() + np.concatenate([r.ravel(), fr, l.ravel(), fl, x]).astype('>f4').tobytes()
    for d in (R + 'npc/res/holds.bin', R + 'face/pkg/holds.bin'): open(d, 'wb').write(b)
    print(len(out), 'пушек,', len(b), 'байт')
if __name__ == '__main__': main(sys.argv[1])
