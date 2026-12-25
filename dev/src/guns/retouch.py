"""Сменить манеру краски у пушек, уже раскрашенных uplift.py, не трогая развёртку и рисунок: python3 retouch.py <пак> [ид,ид]
Старая краска считается заново по тем же правилам (шум привязан к точкам модели), делится из картинки — остаётся рисунок (винты, надписи, наклейки),
и он ложится на новую: пластик без облаков, края светлеют местами, а не ровной каймой (uplift.CALM, SOFT). Запускать один раз: метка — кость paint73."""
import sys, os, json, subprocess; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import numpy as np, cv2, packpatch as pp, uplift as U
SKIP = {'as_val', 'vityaz', 'vss', 'deagle', 'vector', 'gauss', 'sgauss', 'groza', 'p90', 'nagant', 'pm', 'l85a1', 'ak74m', 'saiga'}          # свои хорошие картинки или уже новая манера
CAND = ['steel', 'dark', 'alu', 'bright', 'poly', 'rubber', 'olive', 'tan', 'tanmet', 'smoke', 'bake', 'box', 'plum', 'bakeo']
# детали, которым старые правила дали два материала пятнами: (коробка x0 y0 z0 x1 y1 z1, материал[, z раздела, материал за ним])
FORCE = dict(rpd=[((-1.3, 5.2, -13.7, 1.0, 9.8, -8.0), 'wood')], aug=[((-2.3, .6, -6.2, 2.3, 9.9, 22.1), 'olive', 'big'), ((-1.7, .7, 20.3, 1.7, 9, 22.7), 'rubber')],
             scarl=[((-.75, 8.0, -13.6, .75, 8.95, -5.3), 'dark'), ((-.75, 8.2, -13.6, .75, 9.85, -13.2), 'dark'), ((-.75, 8.2, -5.7, .75, 9.85, -5.3), 'dark'), ((-1.15, 8.9, -13.6, -.75, 9.9, -8.8), 'dark'), ((.75, 8.9, -13.6, 1.15, 9.9, -8.8), 'dark'), ((-1.1, 9.75, -13.55, 1.1, 11.45, -13.3), 'tanmet'), ((-.55, 8.85, -15.6, .55, 11.25, -13.25), 'tanmet'), ((-.5, 11.1, -14.7, .5, 13.8, -13.8), 'dark'), ((-.45, 8.9, -14.1, .45, 9.9, -12.9), 'dark'), ((-.65, 9.0, -4.4, -.55, 9.85, .6), 'dark'), ((-.65, 10.9, 3.1, .65, 12, 4.9), 'dark')],
             sg550=[((-.8, 2.1, 5.5, .8, 9.9, 17.5), 'olive', 16.55, 'rubber')])
def mesh(geo):
    V, N, T, own = [], [], [], []; k = 0
    for b in geo['minecraft:geometry'][0]['bones']:
        pm = b.get('poly_mesh')
        if not pm or not pm['polys'] or b['name'].endswith('_illuminated') or b.get('parent') == 'attachment_adapter' or b['name'] in ('mount', 'sight_folded'): continue      # съёмное не отбрасывает тень на пушку
        P, n, u = (np.array(pm[c], float) for c in ('positions', 'normals', 'uvs')); q = np.array(pm['polys']); t = np.concatenate([q[:, [0, 1, 2]], q[q[:, 3, 0] != q[:, 2, 0]][:, [0, 2, 3]]]); a = P[t[..., 0]]; ok = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) > 1e-9; t = t[ok]
        V.append(P[t[..., 0]]); N.append(n[t[..., 1]]); w = u[t[..., 2]]; T.append(np.stack([w[..., 0], 1 - w[..., 1]], -1)); own.append(np.full(len(t), k)); k += 1
    return map(np.concatenate, (V, N, T, own))
def run(pack, g):
    geo = pp.load(pack, g); bones = geo['minecraft:geometry'][0]['bones']
    if any(b['name'] == 'paint73' for b in bones): print(g, 'уже'); return
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    tp = f'{pack}/assets/zone/textures/gun/uv/{g}.png'; full = cv2.imread(tp, cv2.IMREAD_UNCHANGED); cur = full[..., :3]; H, W = cur.shape[:2]; V, N, T, own = mesh(geo); n = len(V)
    w = np.unique(np.c_[np.round(V.reshape(-1, 3), 4), np.repeat(own, 3)], axis=0, return_inverse=True)[1].ravel().reshape(-1, 3); e = np.concatenate([w[:, [0, 1]], w[:, [1, 2]]]); cid = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (w.max() + 1,) * 2), directed=False)[1][w[:, 0]]; cid = np.unique(cid, return_inverse=True)[1]; nc = cid.max() + 1
    U.openness(np.eye(3), np.zeros((3, 3)), np.zeros((3, 2)), np.zeros(1), 1); U.pack_in(V.reshape(-1, 3), N.reshape(-1, 3), T, np.full((n * 3, 2), .5), cid, n); subprocess.run([U.BK, '/tmp/bk.in', '/tmp/bk.out', str(W), str(H)], check=True)
    R = np.fromfile('/tmp/bk.out', np.float32)[1:].reshape(-1, 17); tx = np.fromfile('/tmp/bk.out', np.int32)[1::17]; c = cur.reshape(-1, 3)[tx].astype(np.float32); bone = R[:, 9].astype(int); f = (R[:, 10] > .8) & (R[:, 12] < .06); lum = np.float32([.114, .587, .299]); names = ['keep'] * nc; od = np.argsort(bone, kind='stable'); ct = np.searchsorted(bone[od], np.arange(nc + 1)); area = {}
    for i in range(nc):                                               # материал детали — по её обычному цвету
        s = od[ct[i]:ct[i + 1]]; s = s[f[s]] if f[s].sum() > 60 else s
        if len(s) < 12: continue
        m = np.median(c[s], 0); best = (9, 'keep')
        for k in CAND:
            q = U.MAT[k]['c']; q = np.float32(q) * (1.14 if g in U.SECOND and k in U.METAL else 1.0) * .95; a, b = m @ lum + 2, q @ lum + 2; d = abs(np.log(a / b)) + 6 * np.abs(m / a - q / b).max(); best = min(best, (d, k))
        if best[0] < .55: names[i] = best[1]
        area[names[i]] = area.get(names[i], 0) + ct[i + 1] - ct[i]
    keep = np.array([k == 'keep' for k in names])[bone]; r0, d0, m0 = U.rules, dict(U.DETK), set(U.MARKS); U.rules = lambda g_, bn, *_: np.full(len(_[0]), bn, object); U.DETK[g] = 0; U.MARKS.clear(); sec = g in U.SECOND; flat = np.full((64, 64, 3), 60, np.uint8); nm = ['poly' if k == 'keep' else k for k in names]
    U.SOFT[0] = False; a = U.paint(g, R, tx, flat, W, H, nm); U.SOFT[0] = True; b = U.paint(g, R, tx, flat, W, H, nm); U.rules, U.DETK, U.MARKS = r0, dict(d0), set(m0)
    a, b = a.reshape(-1, 3)[tx].astype(np.float32), b.reshape(-1, 3)[tx].astype(np.float32); k = np.clip((c + 4) / (a + 4), .45, 2.2); new = np.clip((b + 4) * k - 4, 0, 255); new[keep] = c[keep]; out = cur.copy(); out.reshape(-1, 3)[tx] = new.round().astype(np.uint8)
    for fr in FORCE.get(g, []):
        b0, b1 = np.array(fr[0][:3]), np.array(fr[0][3:]); lo = np.stack([np.minimum.reduceat(V.min(1)[np.argsort(cid, kind='stable')][:, d], np.r_[0, np.cumsum(np.bincount(cid))[:-1]]) for d in range(3)], 1); hi = np.stack([np.maximum.reduceat(V.max(1)[np.argsort(cid, kind='stable')][:, d], np.r_[0, np.cumsum(np.bincount(cid))[:-1]]) for d in range(3)], 1); sel = ((lo >= b0) & (hi <= b1)).all(1)
        if len(fr) > 2 and fr[2] == 'big': ar = np.bincount(cid, np.linalg.norm(np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]), axis=1) / 2); sel &= ar > 60; med = np.array([np.median(c[od[ct[i]:ct[i + 1]]] @ np.float32([0, 1, 0]) - c[od[ct[i]:ct[i + 1]]] @ np.float32([1, 0, 0])) if sel[i] else 0 for i in range(nc)]); sel &= med > 4
        t = sel[bone]
        if not t.any(): print('  !! нет детали', g, fr); continue
        for mt, tt in ([(fr[1], t)] if len(fr) < 4 else [(fr[1], t & (R[:, 3] < fr[2])), (fr[3], t & (R[:, 3] >= fr[2]))]):
            fl = flat.copy(); fl[:] = (26, 42, 84) if mt == 'wood' else 60; U.rules = lambda g_, bn, *_: np.full(len(_[0]), bn, object); U.DETK[g] = 0; U.MARKS.clear(); f_ = U.paint(g, R, tx, fl, W, H, [mt] * nc); U.rules, U.DETK, U.MARKS = r0, dict(d0), set(m0); out.reshape(-1, 3)[tx[tt]] = f_.reshape(-1, 3)[tx[tt]]
        print('  одним материалом', fr[1], int(sel.sum()), 'дет.')
    mk = np.zeros(H * W, np.uint8); mk[tx] = 1; mk = mk.reshape(H, W); g_ = cv2.dilate(mk, np.ones((5, 5), np.uint8)) & ~mk & 1; _, lab = cv2.distanceTransformWithLabels(1 - mk, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(mk); ix = np.zeros(lab.max() + 1, np.int64); ix[lab[ys, xs]] = ys * W + xs; y, x = np.nonzero(g_); out[y, x] = out.reshape(-1, 3)[ix[lab[y, x]]]      # поле вокруг кусков развёртки
    full = full.copy(); full[..., :3] = out; cv2.imwrite(tp, full, [cv2.IMWRITE_PNG_COMPRESSION, 4]); i = next(k for k, b_ in enumerate(bones) if b_['name'] == 'mount'); bones.insert(i + 1, dict(name='paint73', parent=bones[i]['parent'], pivot=[0, 0, 0])); pp.save(pack, g, geo)
    print(g, 'деталей', nc, {k: f'{v * 100 // len(tx)}%' for k, v in sorted(area.items(), key=lambda t: -t[1])}, 'поправка рисунка', np.round(np.percentile(k, [5, 50, 95]), 2), flush=True)
if __name__ == '__main__':
    P = sys.argv[1]; ids = sys.argv[2].split(',') if len(sys.argv) > 2 else [f[:-9] for f in sorted(os.listdir(P + '/assets/zone/geo_models/gun')) if f[:-9] not in SKIP]
    for g in ids: run(P, g)
