"""П90: корпус был залит ровным серым — материалы по деталям (чёрный полимер, анодированная коробка, сталь, дымчатый магазин с патронами).
Рисунок исходной текстуры (швы, царапины, тени) сохраняется и усиливается, ровная заливка заменяется.  python3 p90_tex.py <пак>  (один раз, по исходному атласу)"""
import sys, os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools')]
import numpy as np, cv2, packpatch as pp

def comps(p):
    P = np.array(p['positions'], float); par = {}
    def f(x):
        while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
        return x
    key = [tuple(np.round(v, 3)) for v in P]
    for q in p['polys']:
        for k in q[1:]: par[f(key[k[0]])] = f(key[q[0][0]])
    C = {}
    for i, q in enumerate(p['polys']): C.setdefault(f(key[q[0][0]]), []).append(i)
    return P, list(C.values())

def kind(bone, n, lo, hi):
    if bone == 'mag_standard': return {1740: 'mag', 228: 'mag', 20: 'mag', 552: 'dark'}.get(n)            # 1536 — модели патронов, не трогать
    return {3548: 'poly', 2168: 'alu', 1836: 'rail', 1304: 'steel', 274: 'steel', 272: 'poly', 232: 'poly'}.get(n)

def noise(p, s, seed):
    """плавный шум по координатам детали — без швов на границах развёртки"""
    r = np.random.default_rng(seed); o = np.zeros(p.shape[0], np.float32); a = 0
    for k in range(4):
        G = r.random((32, 32, 32)).astype(np.float32); q = p * s * 2 ** k + r.random(3) * 32; i = np.floor(q).astype(int); t = q - i; t = t * t * (3 - 2 * t); v = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2]); v = v + w * G[(i[:, 0] + dx) % 32, (i[:, 1] + dy) % 32, (i[:, 2] + dz) % 32]
        o += v * .5 ** k; a += .5 ** k
    return o / a

MAT = {  # цвет BGR, сила крупных теней, сила мелкого рисунка, потолок светлого, зерно
    'poly': ((37, 36, 36), 1.1, 1.5, 1.35, .075), 'alu': ((50, 48, 47), 1.0, 1.7, 1.45, .03), 'rail': ((41, 40, 40), 1.0, 1.7, 1.5, .03),
    'steel': ((66, 65, 66), .8, 1.7, 1.6, .035), 'dark': ((27, 27, 28), .6, 1.2, 1.3, .03)}

def smoke(p, n, x):
    """дымчатый пластик, сквозь него видны патроны 5,7×28, лежащие поперёк (1 единица = 20,7 мм)"""
    pitch = .385; y, z = p[:, 1], p[:, 2]; c = np.tile(np.float32([24, 30, 36]), (len(p), 1)); show = np.zeros(len(p), np.float32)
    brass = np.float32([70, 134, 176]); copper = np.float32([58, 88, 142])
    up = np.abs(n[:, 1]) > .6; side = np.abs(n[:, 0]) > .6; inz = (z > -1.75) & (z < 9.1)
    # сверху: гильзы рядами
    t = ((z / pitch) % 1 - .5) * 2; body = np.sqrt(np.clip(1 - t * t, 0, 1)); case = p[:, 0] < .35; r = np.where(case, 1, .8); vis = up & inz & (np.abs(p[:, 0] + .1) < .88) & (np.abs(t) < r)
    col = np.where(case[:, None], brass, copper) * (.35 + .75 * body[:, None]); c[vis] = c[vis] * .6 + col[vis] * .34
    # сбоку: донца (слева) и пули (справа) в два ряда со сдвигом
    for k, y0 in enumerate((9.62, 9.2)):
        t = ((z / pitch + .5 * k) % 1 - .5) * pitch; d = np.hypot(t, y - y0); R = .175; vis = side & inz & (d < R); left = p[:, 0] > 0
        sh = np.where(d > R * .82, .55, np.where((d < R * .36) & (d > R * .28), .45, 1.0)) * (1 - .35 * (y0 - y) / R); tip = np.clip(1.15 - d / R, 0, 1)
        col = np.where(left[:, None], brass * sh[:, None], copper * tip[:, None] * 1.1); c[vis] = c[vis] * .6 + col[vis] * .34
    return c

def model(geo):
    """целик со стойки на прикладе — на заднюю часть планки (линия прицеливания та же), наклейка-карта с приклада убрана"""
    for b in geo['minecraft:geometry'][0]['bones']:
        if b['name'] == 'iron_view': b['pivot'][2] = VIEW_Z
        pm = b.get('poly_mesh')
        if not pm or b['name'] != 'lower': continue
        P, CC = comps(pm); drop = set(); pos = pm['positions']
        for ii in CC:
            vi = sorted({k[0] for i in ii for k in pm['polys'][i]}); v = P[vi]; lo, hi = v.min(0), v.max(0)
            if len(ii) == 16 and lo[2] > 14.8: drop |= set(ii)
            if lo[2] > 11.5 and hi[2] < 12.5 and lo[1] > 9.7 and len(ii) in (96, 24):
                for i in vi:
                    x, y, z = P[i]; pos[i] = [x, y + 2.62 if y < 10.3 else (y if y > 13.1 else 12.7), z - 11.98 + REAR_Z]
        pm['polys'] = [q for i, q in enumerate(pm['polys']) if i not in drop]
    return geo

REAR_Z, VIEW_Z = 3.5, 9.0

def run(pack):
    geo = model(pp.load(pack, 'p90')); pp.save(pack, 'p90', geo); tp = os.path.join(pack, 'assets/zone/textures/gun/uv/p90.png'); im = cv2.imread(tp, cv2.IMREAD_UNCHANGED); H, W = im.shape[:2]
    src = im[..., :3].astype(np.float32); L = src @ np.float32([.114, .587, .299]); out = src.copy(); done = np.zeros((H, W), np.uint8)
    for b in geo['minecraft:geometry'][0]['bones']:
        pm = b.get('poly_mesh')
        if not pm: continue
        P, CC = comps(pm); N = np.array(pm['normals'], float); U = np.array(pm['uvs'], float) * [W, -H] + [0, H]
        for ii in CC:
            v = np.array([P[k[0]] for i in ii for k in pm['polys'][i]]); m = kind(b['name'], len(ii), v.min(0), v.max(0))
            if not m: continue
            Q = np.zeros((H, W, 6), np.float32); M = np.zeros((H, W), np.uint8)
            for i in ii:                                                          # координата и нормаль для каждой точки атласа
                q = pm['polys'][i]; T = [(0, 1, 2)] + ([(0, 2, 3)] if len(q) > 3 and q[3] != q[2] else [])
                for t in T:
                    u = np.array([U[q[j][2]] for j in t]); a = np.array([np.r_[P[q[j][0]], N[q[j][1]]] for j in t]); x0, y0 = np.maximum(np.floor(u.min(0)).astype(int) - 1, 0); x1, y1 = np.minimum(np.ceil(u.max(0)).astype(int) + 2, [W, H])
                    X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); D = (u[1, 0] - u[0, 0]) * (u[2, 1] - u[0, 1]) - (u[2, 0] - u[0, 0]) * (u[1, 1] - u[0, 1])
                    if abs(D) < 1e-6: continue
                    w1 = ((X - u[0, 0]) * (u[2, 1] - u[0, 1]) - (u[2, 0] - u[0, 0]) * (Y - u[0, 1])) / D; w2 = ((u[1, 0] - u[0, 0]) * (Y - u[0, 1]) - (X - u[0, 0]) * (u[1, 1] - u[0, 1])) / D; e = .02 + 1.5 / max(4, np.sqrt(abs(D)))
                    k = (w1 > -e) & (w2 > -e) & (w1 + w2 < 1 + e); val = a[0] + w1[..., None] * (a[1] - a[0]) + w2[..., None] * (a[2] - a[0]); s = Q[y0:y1, x0:x1]; s[k] = val[k]; M[y0:y1, x0:x1][k] = 1
            j = M > 0; p, n = Q[j][:, :3], Q[j][:, 3:]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6); w = M.astype(np.float32)
            bl = lambda a, s: cv2.GaussianBlur(a * w, (0, 0), s) / np.maximum(cv2.GaussianBlur(w, (0, 0), s), 1e-3)
            Bg = bl(L, 14); med = np.median(L[j]); d = (L / np.maximum(Bg, 4))[j]; ao = (Bg[j] / med); rg = np.random.default_rng(len(ii)); f1 = noise(p, 1.1, 1); f2 = noise(p, 4., 2)
            if m == 'mag': col = smoke(p, n, None) * (np.clip(d, .5, 1.3) ** 1.6)[:, None] * (.9 + .25 * f1)[:, None]
            else:
                c, ka, kd, top, gr = MAT[m]; g = rg.standard_normal((H, W)).astype(np.float32); g = cv2.GaussianBlur(g, (0, 0), .75)[j] * 2.4
                k = np.clip(ao, .25, 1.35) ** ka * np.clip(d, .35, top) ** kd * (.86 + .30 * f1) * (1 + gr * g); col = np.float32(c) * k[:, None]
                dust = np.clip((f2 * .6 + f1 * .6 - .60) * 3.2, 0, 1) * (.35 + .65 * np.clip(n[:, 1], 0, 1)) * (.16 if m == 'poly' else .14); col = col * (1 - dust[:, None]) + np.float32([54, 60, 64]) * dust[:, None]   # пыль сверху и пятнами
                if m in ('alu', 'rail', 'steel'):                                  # воронение стёрлось на старых царапинах и рёбрах — неярко
                    e = np.clip((d - 1.06) * 5, 0, 1) * np.clip((f2 - .42) * 5, 0, 1); col = col * (1 - .5 * e[:, None]) + np.float32([96, 95, 97]) * (.5 * e[:, None])
            out[j] = col; done |= M
    # поля вокруг развёртки — цветом ближайшей детали
    _, lab = cv2.distanceTransformWithLabels(1 - done, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(done); idx = np.zeros(lab.max() + 1, np.int64); idx[lab[ys, xs]] = ys * W + xs
    import dewhite; near = cv2.distanceTransform(1 - done, cv2.DIST_L2, 5); keep = dewhite.used(pack, 'p90', (W, H)) & (done == 0); f = (done == 0) & (near < 9) & ~keep; out[f] = out.reshape(-1, 3)[idx[lab[f]]]
    g = out @ np.float32([.114, .587, .299]); hot = (g > 105) & ((out.max(2) - out.min(2)) < .22 * g); out[hot] *= (62 / g[hot] * (g[hot] / 180) ** .5)[:, None]   # белые бирки и пряжка — тёмный металл
    out[0:8, 950:967] = (30, 29, 29)                                              # прицелы: одна точка атласа — чёрный металл
    im = im.copy(); im[..., :3] = np.clip(out, 0, 255).round().astype(np.uint8); cv2.imwrite(tp, im); print('п90: текстура', int(done.sum()), 'точек')

if __name__ == '__main__': run(sys.argv[1])
