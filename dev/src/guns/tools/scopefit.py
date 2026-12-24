"""Как прицел сидит на пушке: python3 tools/scopefit.py <пак> <лист.jpg> "пушка прицел" … — сбоку и сзади-сверху, без игры"""
import sys, os, json; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + '/..']
import numpy as np, cv2, packview as pv, scopekit as K
def shot(P, g, a):
    B = {b['name']: b for b in json.load(open(f'{P}/assets/zone/geo_models/gun/{g}_geo.json'))['minecraft:geometry'][0]['bones']}; tex = cv2.imread(f'{P}/assets/zone/textures/gun/uv/{g}.png'); L = []
    for n, b in B.items():
        m = b.get('poly_mesh')
        if not m or not m['polys'] or n in ('sight', 'cover_open') or n == 'mount' and g != 'akm': continue
        X, N, V = (np.array(m[k], float) for k in ('positions', 'normals', 'uvs')); q = np.array(m['polys']); q = np.concatenate([q[:, :3], q[q[:, 3, 0] != q[:, 2, 0]][:, [0, 2, 3]]]); L.append(np.concatenate([X[q[..., 0]], np.stack([V[q[..., 2]][..., 0], 1 - V[q[..., 2]][..., 1]], -1), N[q[..., 1]]], 2).reshape(-1, 8))
    T = np.concatenate(L).astype(np.float32); S, st = K.soup(P, a); S = S.copy(); S[:, :3] += B['scope_pos']['pivot']; h1, h2 = tex.shape[0], st.shape[0]; W = max(tex.shape[1], st.shape[1]); A = np.zeros((h1 + h2, W, 3), np.uint8); A[:h1, :tex.shape[1]] = tex; A[h1:, :st.shape[1]] = st
    T[:, 3] *= tex.shape[1] / W; T[:, 4] *= h1 / (h1 + h2); S[:, 3] *= st.shape[1] / W; S[:, 4] = (S[:, 4] * h2 + h1) / (h1 + h2); X = np.concatenate([T, S]); c = np.array(B['scope_pos']['pivot']) + [0, .3, 0]; r = []
    for d, D, f in (([1, .05, .05], 42, 26), ([-.55, .5, 1], 34, 26)): d = np.array(d, float); d /= np.linalg.norm(d); im = pv.render(X, A, c + d * D, c, f, 560, 330, cull=-1); r.append((np.clip(im / 255., 0, 1) ** .6 * 255).astype(np.uint8))
    im = np.hstack(r); cv2.putText(im, g + ' + ' + a, (6, 20), 0, .6, (0, 0, 255), 2); return im
if __name__ == '__main__':
    R = [shot(sys.argv[1], *x.split()) for x in sys.argv[3:]]; R += [np.full_like(R[0], 255)] * (len(R) % 2); cv2.imwrite(sys.argv[2], np.vstack([np.hstack(R[i:i + 2]) for i in range(0, len(R), 2)]), [1, 86])
