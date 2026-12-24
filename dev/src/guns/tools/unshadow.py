"""Запечённая тень от снятой детали (планка, прицел): чёрная полоса на открытом месте. Тёмное место берёт рисунок с соседнего чистого места той же детали.
python3 unshadow.py <пак> <ид> x0 x1 y0 y1 z0 z1 [порог=.62] — коробка в единицах модели, где искать (верх крышки). Один раз на копии пака."""
import sys, os, numpy as np, cv2; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import packpatch as pp
from scipy.spatial import cKDTree
def run(pack, g, box, th=.62):
    tp = f'{pack}/assets/zone/textures/gun/uv/{g}.png'; im = cv2.imread(tp, cv2.IMREAD_UNCHANGED); H, W = im.shape[:2]; geo = pp.load(pack, g); own = np.zeros((H, W, 3), np.float32); nm = np.zeros((H, W, 3), np.float32); m = np.zeros((H, W), np.uint8)
    for b in geo['minecraft:geometry'][0]['bones']:
        pm = b.get('poly_mesh')
        if not pm: continue
        P = np.array(pm['positions'], float); N = np.array(pm['normals'], float); U = np.array(pm['uvs'], float)
        for q in pm['polys']:
            q = np.array(q)
            for t in ((0, 1, 2), (0, 2, 3)):
                p = P[q[list(t), 0]]; c = p.mean(0)
                if not all(box[2 * i] - 1 <= c[i] <= box[2 * i + 1] + 1 for i in range(3)): continue
                u = np.c_[U[q[list(t), 2], 0] * W, (1 - U[q[list(t), 2], 1]) * H]; d = (u[1, 0] - u[0, 0]) * (u[2, 1] - u[0, 1]) - (u[2, 0] - u[0, 0]) * (u[1, 1] - u[0, 1])
                if abs(d) < 1e-6: continue
                x0, y0 = np.floor(u.min(0)).astype(int) - 1; x1, y1 = np.ceil(u.max(0)).astype(int) + 1; X, Y = np.meshgrid(np.arange(max(x0, 0), min(x1, W)), np.arange(max(y0, 0), min(y1, H)))
                if not X.size: continue
                w1 = ((X + .5 - u[0, 0]) * (u[2, 1] - u[0, 1]) - (u[2, 0] - u[0, 0]) * (Y + .5 - u[0, 1])) / d; w2 = ((u[1, 0] - u[0, 0]) * (Y + .5 - u[0, 1]) - (X + .5 - u[0, 0]) * (u[1, 1] - u[0, 1])) / d; k = (w1 > -.04) & (w2 > -.04) & (w1 + w2 < 1.04)
                own[Y[k], X[k]] = (p[0] + w1[k][:, None] * (p[1] - p[0]) + w2[k][:, None] * (p[2] - p[0])); n = N[q[list(t), 1]]; nm[Y[k], X[k]] = n[0] + w1[k][:, None] * (n[1] - n[0]) + w2[k][:, None] * (n[2] - n[0]); m[Y[k], X[k]] = 1
    ys, xs = np.nonzero(m); X = own[ys, xs]; n = nm[ys, xs]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); inb = np.all([(X[:, i] >= box[2 * i]) & (X[:, i] <= box[2 * i + 1]) for i in range(3)], 0)
    G = cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32); L = (cv2.GaussianBlur(G * m, (0, 0), W / 500) / np.maximum(cv2.GaussianBlur(m.astype(np.float32), (0, 0), W / 500), .05))[ys, xs]
    ref = np.percentile(L[inb], 80); k = np.clip((ref * (th + .22) - L) / (ref * .30), 0, 1) * inb; k = k * k * (3 - 2 * k); bad = k > .01; good = inb & (L > ref * .80) & (L < ref * 1.2); print(g, 'чисто', round(float(ref), 1), 'тёмных точек', int(bad.sum()), 'чистых', int(good.sum()))
    # цвет — плавно от чистых соседей той же детали (широкое среднее), мелкий рисунок — своё зерно и тонкие штрихи вдоль ствола той же силы, что вокруг
    B = cv2.GaussianBlur(im[..., :3], (0, 0), W / 800).astype(np.float32); rng = np.random.default_rng(3); gi = np.flatnonzero(good); gi = rng.permutation(gi)[:20000]; f = np.array([1.0, .5, .55]); d, j = cKDTree(X[gi] * f).query(X[bad] * f, 220, workers=2)
    w = 1 / (d + .25) ** 2; lo = (B[ys[gi[j]], xs[gi[j]]] * w[..., None]).sum(1) / w.sum(1)[:, None]; sd = float(np.std((im[..., :3].astype(np.float32) - B)[ys[gi], xs[gi]].mean(1))); V = X[bad]
    def vn(p):
        c = np.floor(p).astype(np.int64); r = p - c; r = r * r * (3 - 2 * r); o = np.zeros(len(p))
        for a in range(8): q = [(a >> i) & 1 for i in range(3)]; h = np.modf(np.abs(np.sin((c + q) @ np.array([127.1, 311.7, 74.7])) * 43758.5453))[0]; o += h * np.prod([r[:, i] if q[i] else 1 - r[:, i] for i in range(3)], 0)
        return o
    hp = (vn(V * 42) - .5) * 1.6 + (vn(V * [30, 30, 1.6]) - .5) * 1.8 + (vn(V * [2.2, 2.2, 1.1]) - .5) * 2.4; new = np.clip(lo + (hp * sd * 1.3)[:, None], 0, 255)
    o = im.astype(np.float32); kk = k[bad][:, None]; o[ys[bad], xs[bad], :3] = o[ys[bad], xs[bad], :3] * (1 - kk) + new * kk; cv2.imwrite(tp, np.clip(o, 0, 255).round().astype(np.uint8))
if __name__ == '__main__': run(sys.argv[1], sys.argv[2], [float(v) for v in sys.argv[3:9]], float(sys.argv[9]) if len(sys.argv) > 9 else .62)
