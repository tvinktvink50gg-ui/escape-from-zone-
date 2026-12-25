"""Обвес на пушке без игры: python3 tools/modview.py <пак> <лист.jpg> "ak74m grip_vert laser_red light_tube sup_ak kobra" …  — бока, три четверти спереди, вид из рук"""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
import numpy as np, cv2, packview as pv, packpatch as pp, scopekit as K
BONE = dict(grip='grip_pos', laser='laser_pos', extended_mag='extended_mag_pos', muzzle='muzzle_pos', scope='scope_pos'); AD = dict(stock='akm_rail', grip='grip_adapter', laser='laser_adapter', extended_mag='light_adapter')
def soup(pack, g, items):
    """пушка с деталями: (вершины, картинка) по каждой; чего с деталью не видно — нет"""
    geo = pp.load(pack, g); B = {b['name']: b for b in geo['minecraft:geometry'][0]['bones']}; types = {i: json.load(open(f'{pack}/data/zone/index/attachments/{i}.json'))['type'] for i in items}; hide = set(); show = set()
    if 'muzzle' in types.values(): hide.add('muzzle_default')
    if 'scope' in types.values(): hide.add('sight'); show.add('sight_folded')
    show |= {AD[t] for t in types.values() if t in AD}; T = []
    for n, b in B.items():
        m = b.get('poly_mesh')
        if not m or not m['polys'] or n in hide or n.endswith('_illuminated') or ((b.get('parent') == 'attachment_adapter' or n in ('mount', 'sight_folded')) and n not in show): continue
        X, N, V = (np.array(m[k], float) for k in ('positions', 'normals', 'uvs')); q = np.array(m['polys']); q = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); T.append(np.concatenate([X[q[..., 0]], np.stack([V[q[..., 2]][..., 0], 1 - V[q[..., 2]][..., 1]], -1), N[q[..., 1]]], 2).reshape(-1, 8))
    out = [(np.concatenate(T).astype(np.float32), cv2.imread(f'{pack}/assets/zone/textures/gun/uv/{g}.png'))]
    for i in items:
        if types[i] == 'stock': continue
        T, tex = K.soup(pack, i); b = B[BONE[types[i]]]; a = np.radians(-(b.get('rotation') or [0, 0, 0])[2]); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); T = T.copy(); T[:, :3] = T[:, :3] @ R.T + np.array(b['pivot']); T[:, 5:] = T[:, 5:] @ R.T; out.append((T, tex))
    return out
def merge(P):
    """одна картинка на всё: складываем в столбик"""
    W = max(t.shape[1] for _, t in P); H = sum(t.shape[0] for _, t in P); A = np.zeros((H, W, 3), np.uint8); y = 0; out = []
    for T, t in P: h, w = t.shape[:2]; A[y:y + h, :w] = t[..., :3]; T = T.copy(); T[:, 3] *= w / W; T[:, 4] = (T[:, 4] * h + y) / H; out.append(T); y += h
    return np.concatenate(out), A
def shots(pack, line, W=620, H=330, back=1.5):
    """перёд пушки крупно: слева, справа, спереди-слева, спереди-справа"""
    g, *it = line.split(); T, tex = merge(soup(pack, g, it)); T = T.reshape(-1, 3, 8); T = T[T[:, :, 2].min(1) < back].reshape(-1, 8); lo, hi = T[:, :3].min(0), T[:, :3].max(0); hz = min(hi[2], back); L = hz - lo[2]; c = np.array([0, (np.percentile(T[:, 1], 30) + 8.2) / 2, (lo[2] + hz) / 2]); r = []
    for d, k in (([-1, .06, .02], 1.0), ([1, .06, .02], 1.0), ([-.8, .3, -.75], .92), ([.8, -.3, -.75], .92)): d = np.array(d, float); d /= np.linalg.norm(d); im = pv.render(T, tex, c + d * L * 3.2 * k, c, 10.2, W, H, cull=0); r.append((np.clip(im / 255., 0, 1) ** .55 * 255).astype(np.uint8))
    im = np.hstack(r); cv2.putText(im, line, (8, 20), 0, .5, (0, 0, 255), 1); return im
if __name__ == '__main__': cv2.imwrite(sys.argv[2], np.vstack([shots(sys.argv[1], l) for l in sys.argv[3:]]), [1, 88])
