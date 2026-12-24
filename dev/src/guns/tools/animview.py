"""Анимации пушки из готового пака — кадрами, как от первого лица, с руками (коробки рук TACZ).
python3 animview.py <пак> <ид> [анимация[,анимация]] [кадров] → /tmp/av_<ид>_<анимация>.jpg
Камера — idle_view (от бедра), геометрия двигается костями по каналам анимации (как TACZ), руки — по FK.
Тут видно: что уходит с магазином, что остаётся торчать, где рука проходит сквозь цевьё/коробку."""
import sys, os, json, math, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import packview as pv
from handpose import FK, _R, _M

def chan(c, t):
    if isinstance(c, list): return np.array(c, float)
    ks = sorted((float(k), np.array(v['post'] if isinstance(v, dict) else v, float)) for k, v in c.items())
    if t <= ks[0][0]: return ks[0][1]
    for (t0, a), (t1, b) in zip(ks, ks[1:]):
        if t <= t1: return a + (b - a) * (t - t0) / max(t1 - t0, 1e-9)
    return ks[-1][1]

def pose_at(A, idle, t):
    P = {}
    for src, tt in ((idle, 0.0), (A, t)):
        for b, chs in src['bones'].items():
            P[b] = {k: chan(v, tt).tolist() for k, v in chs.items()}
    return P

def load(pack, gid):
    Ad = os.path.join(pack, 'assets/zone')
    geo = json.load(open(os.path.join(Ad, 'geo_models/gun', f'{gid}_geo.json')))['minecraft:geometry'][0]
    anims = json.load(open(os.path.join(Ad, 'animations', f'{gid}.animation.json')))['animations']
    tex = cv2.imread(os.path.join(Ad, 'textures/gun/uv', f'{gid}.png'), cv2.IMREAD_UNCHANGED)[..., :3]
    H, W = tex.shape[:2]; sw = np.zeros((64, W, 3), np.uint8); sw[:, :W // 2] = (70, 95, 140); sw[:, W // 2:] = (60, 75, 60)   # кожа (BGR), рукав
    tex = np.vstack([tex, sw]); vs = H / (H + 64)
    bones = {b['name']: {'pivot': b.get('pivot', [0, 0, 0]), 'parent': b.get('parent')} for b in geo['bones']}
    polys = {}
    for b in geo['bones']:
        pm = b.get('poly_mesh')
        if not pm or pv.extra(b) or b['name'].endswith('_illuminated') or b['name'].startswith(('lefthand', 'righthand')): continue
        P = np.array(pm['positions'], float); N = np.array(pm['normals'], float); U = np.array(pm['uvs'], float)
        T = []
        for q in pm['polys']:
            q = np.array(q)
            for tri in ((0, 1, 2), (0, 2, 3)): T.append([np.r_[P[q[i, 0]], U[q[i, 2]], N[q[i, 1]]] for i in tri])
        T = np.array(T, np.float32).reshape(-1, 8); T[:, 4] = (1 - T[:, 4]) * vs; polys[b['name']] = T
    views = {b['name']: np.array(b['pivot'], float) for b in geo['bones'] if b.get('parent') == 'views'}
    return bones, polys, anims, tex, views, vs

def hidden(fk, n, pose):
    m = n
    while m:
        s = pose.get(m, {}).get('scale')
        if s is not None and max(abs(v) for v in s) < 1e-3: return True
        m = fk.b[m].get('parent')
    return False

def items(polys, pose):
    """кости с геометрией + копия магазина на additional_magazine, если анимация её двигает (как в TACZ)"""
    L = list(polys.items())
    if 'additional_magazine' in pose and 'mag_standard' in polys: L.append(('additional_magazine', polys['mag_standard']))
    return L

def frame(bones, polys, pose, tex, eye, vs, W=480, H=300, fov=62, target=None):
    fk = FK(bones); out = []
    for n, T in items(polys, pose):
        if hidden(fk, n, pose): continue
        M = fk.world(n, pose) @ np.linalg.inv(fk.world(n, {}))
        X = T.copy(); p = np.c_[X[:, 0], 24 - X[:, 1], X[:, 2], np.ones(len(X))] @ M.T
        X[:, 0], X[:, 1], X[:, 2] = p[:, 0], 24 - p[:, 1], p[:, 2]; out.append(X)
    for side, u in (('left', 0.25), ('right', 0.25)):                 # руки: коробка 4×12×4 TACZ + кисть
        if side + 'hand_pos' not in bones: continue
        M = fk.world(side + 'hand_pos', pose) @ _M(_R(0, 0, math.pi), np.zeros(3)); sx = -1 if side == 'right' else 1
        for (c, s, uu) in (((sx * 6, 5, 0), (4, 10, 4), 0.75), ((sx * 6, 11.2, 0), (3.6, 2.6, 3.4), 0.25)):
            V = []
            for ax in range(3):
                for sg in (-1, 1):
                    a_, b_ = [k for k in range(3) if k != ax]; q = []
                    for da, db in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        pt = np.array(c, float); pt[ax] += sg * s[ax] / 2; pt[a_] += da * s[a_] / 2; pt[b_] += db * s[b_] / 2
                        w = M @ np.r_[pt, 1]; q.append([w[0], 24 - w[1], w[2]])
                    for tri in ((0, 1, 2), (0, 2, 3)):
                        for i in tri: V.append(q[i] + [uu, vs + (1 - vs) / 2] + [0, 1, 0])
            out.append(np.array(V, np.float32))
    T = np.vstack(out)
    return pv.render(T, tex, eye, eye + [0, 0, -100] if target is None else target, fov, W, H)[:, ::-1].copy()   # TACZ рисует зеркально по x

def strip(pack, gid, names=None, n=8, view='fp'):
    """view: fp — от глаз; side — крупно слева-сверху (крышка, лента, кисть на цевье)"""
    bones, polys, anims, tex, V, vs = load(pack, gid)
    idle = anims['static_idle']; eye = V['idle_view'] + [0, 0.5, 2.0]; tg = None; fov = 62
    if view == 'side':
        P = np.vstack(list(polys.values()))[:, :3]; c = (P.min(0) + P.max(0)) / 2; c[2] = c[2] * 0.6 + P[:, 2].max() * 0.1
        eye = c + [24, 14, 14]; tg = c + [0, -2, -4]; fov = 55
    res = []
    for a in (names or ['reload_empty', 'reload_tactical', 'draw', 'inspect']):
        if a not in anims: continue
        A = anims[a]; L = A['animation_length']; fr = []
        for t in np.linspace(0, L, n):
            im = frame(bones, polys, pose_at(A, idle, t), tex, eye, vs, fov=fov, target=tg)
            cv2.putText(im, f'{a} {t:.2f}', (5, 18), 0, 0.5, (0, 0, 255), 1); fr.append(im)
        img = np.vstack([np.hstack(fr[i:i + 4]) for i in range(0, len(fr), 4)])
        out = f'/tmp/av_{gid}_{a}{"" if view == "fp" else "_" + view}.jpg'; cv2.imwrite(out, img, [cv2.IMWRITE_JPEG_QUALITY, 80]); res.append(out)
    return res

if __name__ == '__main__':
    print(strip(sys.argv[1], sys.argv[2], sys.argv[3].split(',') if len(sys.argv) > 3 else None, int(sys.argv[4]) if len(sys.argv) > 4 else 8))

def hand_clip(pack, gid, anim='static_idle', t=0.0):
    """сколько вершин пушки внутри кисти (левая, правая) в позе покоя — рука «в текстуре»"""
    bones, polys, anims, tex, V, vs = load(pack, gid)
    pose = pose_at(anims[anim], anims['static_idle'], t); fk = FK(bones)
    P = []
    for n, T in polys.items():
        if hidden(fk, n, pose): continue
        M = fk.world(n, pose) @ np.linalg.inv(fk.world(n, {}))
        p = np.c_[T[:, 0], 24 - T[:, 1], T[:, 2], np.ones(len(T))] @ M.T; P.append(p[:, :3])
    P = np.unique(np.vstack(P).round(3), axis=0); res = {}
    for side in ('left', 'right'):
        M = fk.world(side + 'hand_pos', pose) @ _M(_R(0, 0, math.pi), np.zeros(3)); sx = -1 if side == 'right' else 1
        q = (np.c_[P, np.ones(len(P))] @ np.linalg.inv(M).T)[:, :3] - [sx * 6, 11.0, 0]
        inside = (np.abs(q[:, 0]) < 1.5) & (np.abs(q[:, 1]) < 1.6) & (np.abs(q[:, 2]) < 1.4)      # кисть без кожи-зазора
        res[side] = int(inside.sum())
    return res

def sides(pack, gid, anim='static_idle', t=0.0, out=None):
    """пушка с руками сбоку (слева — где левая кисть) и снизу — видно, где кисть входит в цевьё"""
    bones, polys, anims, tex, V, vs = load(pack, gid); pose = pose_at(anims[anim], anims['static_idle'], t)
    fk = FK(bones); allp = np.vstack(list(polys.values()))[:, :3]; c = (allp.min(0) + allp.max(0)) / 2; L = np.ptp(allp, 0).max()
    ims = []
    for e in ((L * 1.1, 0, 0), (0.01, -L * 1.0, 0), (L * 0.6, -L * 0.5, -L * 0.4)):
        eye = c + np.array(e)
        X = frame.__wrapped__(bones, polys, pose, tex, eye, vs, c) if hasattr(frame, '__wrapped__') else None
        ims.append(_frame_at(bones, polys, pose, tex, eye, c, vs))
    img = np.hstack(ims); cv2.imwrite(out or f'/tmp/hs_{gid}.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 80]); return out or f'/tmp/hs_{gid}.jpg'

def _frame_at(bones, polys, pose, tex, eye, target, vs, W=480, H=300, fov=45):
    global pv
    r = pv.render
    try:
        pv.render = lambda T, tx, e, tg, f, w, h: r(T, tx, eye, target, fov, W, H)
        return frame(bones, polys, pose, tex, eye, vs, W, H, fov)[:, ::-1].copy()
    finally:
        pv.render = r
