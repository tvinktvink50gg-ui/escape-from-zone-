"""Перекрас одноцветных пушек без новых моделей: python3 retex.py <пак> [an94,sg550,sv98]  (один раз). Образец — p90_tex.py: рисунок старой текстуры остаётся, заливка меняется на материал с крупными пятнами, зерном, пылью и стёртыми рёбрами."""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import numpy as np, cv2, packpatch as pp, p90_tex as pt
# цвет BGR, крупные тени, мелкий рисунок, потолок, зерно, пыль, стёртость, след литья/гравировки
MAT = {'poly': ((38, 38, 39), 1.0, 1.5, 1.35, .07, .15, 0), 'steel': ((52, 50, 50), .9, 1.7, 1.6, .03, .10, .5), 'dark': ((40, 39, 40), .9, 1.6, 1.5, .03, .10, .4), 'park': ((60, 59, 60), .9, 1.6, 1.5, .05, .08, .35),
       'olive': ((40, 56, 50), 1.0, 1.5, 1.35, .06, .18, .12), 'bake': ((30, 44, 74), 1.0, 1.5, 1.4, .03, .08, .15), 'rubber': ((30, 30, 31), 1.0, 1.4, 1.3, .06, .15, 0)}
def an94(b, n, lo, hi, c):
    if b == 'mag_standard': return 'bake'
    if b in ('grip', 'stock_default') or (n == 6640) or n == 1300: return 'poly'
    return 'dark' if n in (3416, 1992) else 'steel'
def sv98(b, n, lo, hi, c):
    if n in (2460, 232): return 'olive'
    if b == 'stock_default': return 'rubber'
    return 'dark' if n in (1080, 312) else 'steel'
RULE = {'an94': an94, 'sv98': sv98}
TONE = {'sg550': [((8, 53, 63), (40, 54, 50)), ((39, 54, 77), (34, 42, 56))]}         # атлас из общих плиток: меняется только тон плитки

def paint(pack, gid):
    geo = pp.load(pack, gid); tp = os.path.join(pack, 'assets/zone/textures/gun/uv', gid + '.png'); im = cv2.imread(tp, cv2.IMREAD_UNCHANGED); H, W = im.shape[:2]; src = im[..., :3].astype(np.float32); L = src @ np.float32([.114, .587, .299]); out = src.copy(); done = np.zeros((H, W), np.uint8)
    for b in geo['minecraft:geometry'][0]['bones']:
        pm = b.get('poly_mesh')
        if not pm or not pm['polys']: continue
        P, CC = pt.comps(pm); N = np.array(pm['normals'], float); U = np.array(pm['uvs'], float) * [W, -H] + [0, H]
        for ii in CC:
            v = np.array([P[k[0]] for i in ii for k in pm['polys'][i]]); m = RULE[gid](b['name'], len(ii), v.min(0), v.max(0), None); Q = np.zeros((H, W, 6), np.float32); M = np.zeros((H, W), np.uint8)
            for i in ii:
                q = pm['polys'][i]
                for t in [(0, 1, 2)] + ([(0, 2, 3)] if len(q) > 3 and q[3] != q[2] else []):
                    u = np.array([U[q[j][2]] for j in t]); a = np.array([np.r_[P[q[j][0]], N[q[j][1]]] for j in t]); x0, y0 = np.maximum(np.floor(u.min(0)).astype(int) - 1, 0); x1, y1 = np.minimum(np.ceil(u.max(0)).astype(int) + 2, [W, H]); D = (u[1, 0] - u[0, 0]) * (u[2, 1] - u[0, 1]) - (u[2, 0] - u[0, 0]) * (u[1, 1] - u[0, 1])
                    if abs(D) < 1e-6 or x1 <= x0 or y1 <= y0: continue
                    X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); w1 = ((X - u[0, 0]) * (u[2, 1] - u[0, 1]) - (u[2, 0] - u[0, 0]) * (Y - u[0, 1])) / D; w2 = ((u[1, 0] - u[0, 0]) * (Y - u[0, 1]) - (X - u[0, 0]) * (u[1, 1] - u[0, 1])) / D; e = .02 + 1.5 / max(4, np.sqrt(abs(D)))
                    k = (w1 > -e) & (w2 > -e) & (w1 + w2 < 1 + e); val = a[0] + w1[..., None] * (a[1] - a[0]) + w2[..., None] * (a[2] - a[0]); s = Q[y0:y1, x0:x1]; s[k] = val[k]; M[y0:y1, x0:x1][k] = 1
            j = M > 0
            if j.sum() < 4: continue
            p, nn = Q[j][:, :3], Q[j][:, 3:]; w = M.astype(np.float32); Bg = cv2.GaussianBlur(L * w, (0, 0), 14) / np.maximum(cv2.GaussianBlur(w, (0, 0), 14), 1e-3); d = (L / np.maximum(Bg, 4))[j]; ao = Bg[j] / np.median(L[j]); f1, f2 = pt.noise(p, 1.0, 1), pt.noise(p, 4., 2)
            c, ka, kd, top, gr, du, we = MAT[m]; g = np.random.default_rng(len(ii)).standard_normal((H, W)).astype(np.float32); g = cv2.GaussianBlur(g, (0, 0), .75)[j] * 2.4
            col = np.float32(c) * (np.clip(ao, .25, 1.35) ** ka * np.clip(d, .35, top) ** kd * (.82 + .38 * f1) * (1 + gr * g))[:, None]
            dust = np.clip((f2 * .6 + f1 * .6 - .6) * 3.2, 0, 1) * (.35 + .65 * np.clip(nn[:, 1], 0, 1)) * du; col = col * (1 - dust[:, None]) + np.float32([54, 62, 68]) * dust[:, None]
            e = np.clip((d - 1.05) * 5, 0, 1) * np.clip((f2 - .40) * 5, 0, 1) * we; col = col * (1 - e[:, None]) + np.float32([98, 97, 99]) * e[:, None]; out[j] = col; done |= M
    _, lab = cv2.distanceTransformWithLabels(1 - done, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(done); idx = np.zeros(lab.max() + 1, np.int64); idx[lab[ys, xs]] = ys * W + xs; near = cv2.distanceTransform(1 - done, cv2.DIST_L2, 5); f = (done == 0) & (near < 9); out[f] = out.reshape(-1, 3)[idx[lab[f]]]
    im[..., :3] = np.clip(out, 0, 255).round().astype(np.uint8); cv2.imwrite(tp, im); print(gid, 'перекрашено точек', int(done.sum()))

def tone(pack, gid):
    tp = os.path.join(pack, 'assets/zone/textures/gun/uv', gid + '.png'); im = cv2.imread(tp, cv2.IMREAD_UNCHANGED); a = im[..., :3].astype(np.float32); L = a @ np.float32([.114, .587, .299]) + 1; hue = a / L[..., None]
    for s, t in TONE[gid]:
        s, t = np.float32(s), np.float32(t); hs = s / (s @ np.float32([.114, .587, .299])); w = np.clip(1.6 - np.linalg.norm(hue - hs, axis=2) * 3.2, 0, 1) * (L > 18); k = L / (s @ np.float32([.114, .587, .299])); H, W = L.shape
        n = np.random.default_rng(5).standard_normal((H, W)).astype(np.float32); n = cv2.GaussianBlur(n, (0, 0), .8) * .13 + cv2.GaussianBlur(n, (0, 0), 22) * 3.0; a = a * (1 - w[..., None]) + t * (np.clip(k, .4, 1.5) ** 1.3 * (1 + n))[..., None] * w[..., None]
    im[..., :3] = np.clip(a, 0, 255).astype(np.uint8); cv2.imwrite(tp, im); print(gid, 'тон')

if __name__ == '__main__':
    for g in (sys.argv[2].split(',') if len(sys.argv) > 2 else ('an94', 'sg550', 'sv98')): (tone if g in TONE else paint)(sys.argv[1], g)
