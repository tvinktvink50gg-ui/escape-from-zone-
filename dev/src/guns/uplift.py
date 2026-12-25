"""Дотянуть слабую пушку готового пака до уровня «Вала» без исходников: python3 uplift.py <пак> <ид,ид>   (один раз на копии)
1) новая развёртка xatlas (pip install xatlas) — у каждой грани своё место в атласе; 2) сглаженные нормали; 3) tools/bake.c: тени в щелях,
крупные тени, острые рёбра, объёмный шум; 4) материалы по старому цвету (RULE) + рисунок старой текстуры (надписи, винты)."""
import sys, os, json, subprocess; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import numpy as np, cv2, packpatch as pp
BK = '/tmp/bake'
# материал: цвет BGR; шум крупный/мелкий/зерно/вдоль; ребро: цвет, сила, порог; пыль; рисунок старой текстуры (степень); тень
def M(c, big=.22, mid=.18, gr=.05, st=.0, ec=(112, 111, 114), es=.8, et=.42, dust=.12, det=.55, ao=1.0): return dict(c=c, big=big, mid=mid, gr=gr, st=st, ec=ec, es=es, et=et, dust=dust, det=det, ao=ao)
MAT = dict(
    steel=M((54, 52, 52), st=.16, es=.95, et=.36),                       # воронёная сталь
    dark=M((43, 42, 43), st=.10, es=.75, et=.42),
    alu=M((66, 66, 68), big=.16, st=.10, ec=(140, 139, 140), es=.85),     # анодированный алюминий
    bright=M((104, 104, 107), big=.2, st=.24, ec=(150, 150, 152), es=.6),
    poly=M((41, 41, 42), big=.16, mid=.14, gr=.13, ec=(78, 78, 80), es=.40, et=.5, dust=.2),   # чёрный пластик: зерно, рёбра светлее, без металла
    rubber=M((31, 31, 32), big=.12, mid=.1, gr=.10, ec=(56, 56, 57), es=.3, dust=.25),
    olive=M((54, 68, 64), big=.2, mid=.18, gr=.10, ec=(84, 106, 102), es=.45, et=.48, dust=.2),
    green=M((53, 71, 65), big=.2, mid=.2, gr=.10, ec=(84, 102, 97), es=.45, et=.48, dust=.2),
    tan=M((88, 109, 123), big=.16, mid=.14, gr=.08, ec=(112, 134, 148), es=.45, dust=.2),
    tanmet=M((80, 98, 110), big=.18, mid=.16, st=.08, ec=(120, 122, 126), es=.8, et=.40),       # песочная краска по металлу: рёбра до металла
    smoke=M((62, 76, 84), big=.14, mid=.12, gr=.04, ec=(110, 124, 132), es=.4, det=.9, dust=.15),  # дымчатый прозрачный магазин
    bake=M((32, 48, 82), big=.3, mid=.25, gr=.04, ec=(60, 84, 124), es=.5, dust=.1),
    box=M((62, 74, 70), big=.24, mid=.22, gr=.04, ec=(104, 108, 108), es=.8, et=.40, dust=.18),   # крашеный короб
    check=M((40, 39, 40), big=.16, mid=.14, gr=.08, ec=(84, 84, 87), es=.45, et=.48, dust=.25),   # щёчки с насечкой ромбом
    bakeo=M((26, 55, 117), big=.26, mid=.22, gr=.04, st=.16, ec=(70, 104, 158), es=.42, et=.5, dust=.14, det=.35),   # рыжий бакелит: разводы вдоль магазина
    plum=M((30, 32, 58), big=.22, mid=.2, gr=.05, st=.08, ec=(62, 66, 98), es=.45, et=.48, dust=.14, det=.35),       # сливовый пластик
    wood=M(None, big=.16, mid=.10, gr=.05, ec=None, es=.55, et=.46, dust=.10, det=.45),                              # дерево: цвет — от старой картинки, волокна вдоль ствола
    old=M(None, big=.10, mid=.08, gr=.03, ec=None, es=.45, et=.5, dust=.08, det=0),                                  # старая картинка хороша (камуфляж, дерево): только тени и рёбра
    keep=None)


def smooth(P, N0, tris, ang=38):
    """нормали: грани, сходящиеся под углом меньше ang, сглаживаются; острые остаются острыми"""
    key = np.round(P, 3); _, w = np.unique(key, axis=0, return_inverse=True); w = w.ravel()[tris]; a, b, c = P[tris[:, 0]], P[tris[:, 1]], P[tris[:, 2]]
    fn = np.cross(b - a, c - a); ar = np.linalg.norm(fn, axis=1); fu = fn / np.maximum(ar, 1e-12)[:, None]; cs = np.cos(np.radians(ang)); out = np.zeros((len(tris), 3, 3)); near = {}
    for i in range(len(tris)):
        for j in range(3): near.setdefault(int(w[i, j]), []).append(i)
    near = {k: np.array(v) for k, v in near.items()}
    for i in range(len(tris)):
        for j in range(3):
            q = near[int(w[i, j])]; k = q[fu[q] @ fu[i] > cs]; s = (fn[k]).sum(0) if len(k) else fu[i]; l = np.linalg.norm(s); out[i, j] = s / l if l > 1e-9 else (fu[i] if ar[i] > 1e-12 else (0, 1, 0))
    return out


def rules(g, bone, c, L, X):
    """по старому (размытому) цвету точки → номер материала. c — BGR, L — яркость"""
    n = len(L); r = np.full(n, 'poly', object); red = c[:, 2] - c[:, 0]; gre = c[:, 1] - c[:, 0]
    if g == 'beretta': r[:] = {'mag_standard': 'dark', 'bolt': 'steel', 'grip': 'check', 'bullet': 'keep'}.get(bone, 'steel')
    if g == 'beretta' and bone == 'lower': r[(np.abs(X[:, 0]) > .565) & (X[:, 1] < 5.75) & (X[:, 2] > 2.4)] = 'check'
    if g == 'sg550':
        r[:] = {'mag_standard': 'smoke', 'grip': 'olive', 'stock_default': 'olive'}.get(bone, 'steel')
        if bone == 'lower': r[(gre > 8)] = 'olive'
        if bone == 'stock_default': r[(gre <= 5) & (L < 40)] = 'rubber'
    if g == 'l85a1':
        r[:] = {'mag_standard': 'dark', 'grip': 'green', 'stock_default': 'green', 'bolt': 'bright'}.get(bone, 'steel'); r[(gre > 9) & (L > 45)] = 'green'
    if g == 'm249':
        r[:] = {'mag_standard': 'box', 'grip': 'poly', 'stock_default': 'poly', 'cover': 'steel', 'bolt': 'steel'}.get(bone, 'steel')
        if bone == 'bullet': r[:] = 'keep'
    if g == 'evo3':
        r[:] = {'mag_standard': 'smoke', 'grip': 'poly', 'stock_default': 'poly', 'bolt': 'dark'}.get(bone, 'poly'); r[red > 45] = 'keep'
    if g == 'g28':
        r[:] = {'mag_standard': 'dark', 'bolt': 'dark'}.get(bone, 'alu'); r[(red > 16) & (L > 40)] = 'tan' if bone in ('stock_default', 'grip', 'mag_standard') else 'tanmet'
        if bone in ('stock_default', 'grip'): r[(red <= 16) | (L <= 40)] = 'poly'
    if g == 'g36':
        r[:] = {'mag_standard': 'dark', 'bolt': 'steel'}.get(bone, 'poly'); r[(L > 48)] = 'steel' if bone == 'lower' else r[(L > 48)][:1][0] if (L > 48).any() else 'poly'; r[red > 45] = 'keep'
    if g == 'lr300':
        r[:] = {'mag_standard': 'bright', 'grip': 'poly', 'stock_default': 'steel', 'bolt': 'steel'}.get(bone, 'alu'); r[(L < 46) & (bone == 'lower')] = 'steel'; r[(gre > 5) & (bone == 'lower') & (L > 40)] = 'poly'
    if g == 'usas':
        r[:] = {'mag_standard': 'dark', 'grip': 'poly', 'stock_default': 'poly'}.get(bone, 'steel'); r[(bone == 'lower') & (L > 62)] = 'alu'
    if g == 'usp': r[:] = {'mag_standard': 'dark', 'bolt': 'steel', 'bullet': 'keep'}.get(bone, 'poly')
    if g == 'aug':
        r[:] = {'mag_standard': 'poly', 'bolt': 'steel', 'bullet': 'keep'}.get(bone, 'steel'); r[(c[:, 0] - c[:, 2] > 8) & (L > 28)] = 'olive'; r[(c[:, 0] - c[:, 2] <= 8) & (X[:, 1] < 6.5) & (bone != 'mag_standard')] = 'olive'
    if g == 'mp7': r[:] = {'mag_standard': 'dark', 'bolt': 'steel', 'bullet': 'keep'}.get(bone, 'poly'); r[(L > 52) & (bone == 'lower')] = 'dark'
    if g == 'sv98': r[:] = {'mag_standard': 'dark', 'bolt': 'bright', 'stock_default': 'rubber'}.get(bone, 'steel'); r[gre > 7] = 'olive'
    if g == 'mossberg': r[:] = 'poly'; r[L > 50] = 'alu'; r[(L > 50) & (X[:, 2] < -7)] = 'steel'
    if g == 'tt33': r[:] = 'steel'; r[(L < 30)] = 'poly'; r[bone == 'mag_standard'] = 'dark'
    if g == 'sr25': r[:] = 'dark'; r[L > 58] = 'alu'; r[(gre > 6) & (L > 45)] = 'olive'; r[bone == 'mag_standard'] = 'dark'
    if g == 'bizon': r[:] = {'mag_standard': 'poly', 'grip': 'poly', 'handguard_default': 'poly'}.get(bone, 'steel')
    # вторая волна (0.66)
    AK = {'mag_standard': 'poly', 'grip': 'poly', 'stock_default': 'poly', 'bolt': 'alu'}
    if g == 'rpk': r[:] = {**AK, 'mag_standard': 'bakeo', 'grip': 'plum', 'stock_default': 'steel'}.get(bone, 'steel'); r[(red > 24) & (bone == 'lower')] = 'wood'
    if g == 'ak74m': r[:] = {**AK, 'mag_standard': 'bakeo'}.get(bone, 'steel'); r[(L > 50) & (bone == 'lower') & (X[:, 2] < -4) & (X[:, 2] > -17)] = 'poly'
    if g == 'aks74u': r[:] = {**AK, 'mag_standard': 'bake', 'grip': 'plum', 'stock_default': 'steel'}.get(bone, 'steel'); r[(red > 16) & (bone == 'lower')] = 'wood'
    if g == 'akm': r[:] = {**AK, 'mag_standard': 'dark', 'grip': 'plum', 'stock_default': 'old'}.get(bone, 'steel'); r[(red > 26) & (bone == 'lower')] = 'old'
    if g == 'an94': r[:] = {**AK, 'mag_standard': 'bake'}.get(bone, 'dark'); r[(bone == 'lower') & (X[:, 2] < -5) & (X[:, 2] > -17)] = 'poly'
    if g == 'rpk16': r[:] = AK.get(bone, 'steel')
    if g == 'saiga': r[:] = AK.get(bone, 'steel')
    if g == 'rpd': r[:] = {'mag_standard': 'box', 'stock_default': 'wood', 'grip': 'wood', 'bolt': 'alu'}.get(bone, 'steel'); r[(red > 24) & (bone == 'lower')] = 'wood'; r[(red < 14) & (bone == 'stock_default')] = 'steel'
    if g == 'pkp': r[:] = {'mag_standard': 'box', 'stock_default': 'wood', 'grip': 'plum', 'bolt': 'alu'}.get(bone, 'steel'); r[(red < 10) & (bone == 'stock_default')] = 'steel'
    if g == 'svd': r[:] = {'mag_standard': 'dark', 'stock_default': 'wood', 'bolt': 'alu'}.get(bone, 'steel'); r[(red > 14) & (bone == 'lower')] = 'wood'; r[(red < 8) & (bone == 'stock_default')] = 'steel'
    if g == 'mg42': r[:] = {'mag_standard': 'box', 'stock_default': 'old', 'grip': 'old', 'bolt': 'alu'}.get(bone, 'steel')
    if g == 'ppsh': r[:] = {'mag_standard': 'dark', 'bolt': 'alu'}.get(bone, 'steel'); r[red > 22] = 'old'
    if g == 'm4a1': r[:] = {**AK, 'mag_standard': 'alu', 'bolt': 'dark'}.get(bone, 'dark'); r[(bone == 'lower') & (X[:, 2] < -7.5) & (X[:, 2] > -17.5) & (X[:, 1] < 8.6)] = 'poly'
    if g == 'hk416': r[:] = {**AK, 'mag_standard': 'alu', 'bolt': 'dark'}.get(bone, 'dark')
    if g == 'scarh': r[:] = {**AK, 'mag_standard': 'dark', 'stock_default': 'old', 'bolt': 'dark'}.get(bone, 'old'); r[(L < 27)] = 'dark' if bone == 'lower' else 'rubber' if bone == 'stock_default' else r[:1][0]
    if g == 'scarl': r[:] = {'mag_standard': 'tan', 'grip': 'tan', 'stock_default': 'tan', 'bolt': 'dark'}.get(bone, 'tanmet'); r[(L < 52)] = 'dark' if bone == 'lower' else 'rubber'
    if g == 'groza': r[:] = {'mag_standard': 'dark', 'grip': 'plum', 'stock_default': 'rubber', 'bolt': 'alu'}.get(bone, 'steel'); r[(red > 40) & (bone == 'lower')] = 'bakeo'
    if g == 'l96a1': r[:] = {'mag_standard': 'dark', 'stock_default': 'rubber', 'bolt': 'alu'}.get(bone, 'steel'); r[((gre > 7) | (gre > 3) & (L > 34)) & (L > 30) & (bone == 'lower')] = 'olive'
    if g == 'spas': r[:] = {'grip': 'poly', 'bolt': 'poly', 'mag_standard': 'keep', 'shell_port': 'keep'}.get(bone, 'steel'); r[(red > 24)] = 'keep'
    if g == 'r870': r[:] = {'stock_default': 'poly', 'bolt': 'poly', 'mag_standard': 'keep', 'shell_port': 'keep'}.get(bone, 'steel')
    if bone == 'bullet': r[:] = 'keep'
    return r


SECOND = set('rpk ak74m aks74u akm an94 rpk16 saiga rpd pkp svd mg42 ppsh m4a1 hk416 scarh scarl groza l96a1 spas r870'.split())      # вторая волна
MARKS = {'hk416', 'm4a1', 'scarh', 'l96a1', 'spas', 'saiga', 'rpk16'}                                 # у остальных пёстрые точки старой картинки не нужны
DETK = dict(rpk=0, rpk16=.4, rpd=.35, an94=.5, svd=.3, scarl=.35, akm=.6, mg42=.55, groza=.7)           # сколько брать от рисунка старой картинки
SMALL = {'beretta', 'usp', 'tt33'}
WHOLE = {'g28', 'lr300', 'g36', 'usas', 'sv98', 'mossberg', 'sr25', 'tt33', 'rpk', 'ak74m', 'aks74u', 'an94', 'rpk16', 'saiga', 'pkp', 'svd', 'm4a1', 'hk416', 'groza', 'spas', 'r870', 'mg42', 'ppsh'}                # каждая деталь одного материала


def run(pack, g, S=None):
    import xatlas
    geo = pp.load(pack, g); tp = f'{pack}/assets/zone/textures/gun/uv/{g}.png'; old = cv2.imread(tp, cv2.IMREAD_UNCHANGED)[..., :3]; B = [b for b in geo['minecraft:geometry'][0]['bones'] if b.get('poly_mesh') and b['poly_mesh']['polys']]
    V, Nn, U0, T, own = [], [], [], [], []; nv = 0
    for bi, b in enumerate(B):
        pm = b['poly_mesh']; P = np.array(pm['positions'], float); U = np.array(pm['uvs'], float); q = np.array(pm['polys']); t = [q[:, [0, 1, 2]]]; k = (q[:, 3, 0] != q[:, 2, 0]); t.append(q[k][:, [0, 2, 3]]); t = np.concatenate(t)
        a = P[t[:, :, 0]]; ar = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1); t = t[ar > 1e-9]; N = smooth(P, None, t[:, :, 0])
        T.append((t, N)); own.append(np.full(len(t), bi)); V.append(P[t[:, :, 0]].reshape(-1, 3)); Nn.append(N.reshape(-1, 3)); U0.append(np.c_[U[t[:, :, 2]].reshape(-1, 2)[:, 0], 1 - U[t[:, :, 2]].reshape(-1, 2)[:, 1]])
    V, Nn, U0, own = map(np.concatenate, (V, Nn, U0, own)); n = len(own)
    _, w = np.unique(np.c_[np.round(V, 4), np.round(np.repeat(own, 3), 0)], axis=0, return_index=True, return_inverse=True)[1:]; w = w.ravel(); uv_ = np.zeros((w.max() + 1, 3), np.float32); uv_[w] = V
    # деталь = связный кусок геометрии внутри кости: материал выбирается на деталь целиком, а не по точкам
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e = w.reshape(-1, 3); e = np.concatenate([e[:, [0, 1]], e[:, [1, 2]]]); cid = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (w.max() + 1,) * 2), directed=False)[1][w.reshape(-1, 3)[:, 0]]; cid = np.unique(cid, return_inverse=True)[1]; cb = np.zeros(cid.max() + 1, int); cb[cid] = own
    # двойные грани (лицо+изнанка на одних точках): развёртка одна на обе, рисуется по той, что смотрит наружу
    vis = openness(V, Nn, U0, own, n); f = w.reshape(-1, 3); _, first, inv = np.unique(np.sort(f, 1), axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); o = np.lexsort((-vis, inv)); lead = np.zeros(len(first), int); fst = np.r_[True, inv[o][1:] != inv[o][:-1]]; lead[inv[o][fst]] = o[fst]
    full = (V, Nn, U0, own, n); K = lead; f = f[K]; sel = (K[:, None] * 3 + np.arange(3)).ravel(); V, Nn, U0, own = V[sel], Nn[sel], U0[sel], own[K]; n = len(K); used, w = np.unique(f, return_inverse=True); w = w.ravel(); uv_ = uv_[used]
    W, H = (2048, 2048) if g in SMALL else (2048, 4096); A = xatlas.Atlas(); A.add_mesh(uv_, w.reshape(-1, 3).astype(np.uint32))
    co = xatlas.ChartOptions(); co.max_iterations = 1; po = xatlas.PackOptions(); po.padding = 1; po.create_image = False; po.resolution = 0; po.texels_per_unit = 4.0; A.generate(co, po)
    vm, idx, uv = A[0]; idx = idx.reshape(-1, 3); assert len(idx) == n; uv = uv * [A.width, A.height] / 4.0                       # единицы модели
    ch = comps_(idx, len(vm)); NU = pack_(uv, idx, ch, W, H, V, Nn, U0, own, n, vis[K]); print(g, 'граней', n, 'кусков', ch.max() + 1, 'точек на единицу', round(DENS[0], 1))
    I = pack_in(V, Nn, NU, U0, cid[K], n)
    subprocess.run([BK, '/tmp/bk.in', '/tmp/bk.out', str(W), str(H)], check=True); R = np.fromfile('/tmp/bk.out', np.float32)[1:].reshape(-1, 17); tx = R[:, 0].view(np.int32) if 0 else np.fromfile('/tmp/bk.out', np.int32)[1::17]
    fw = np.unique(np.c_[np.round(full[0], 4), np.round(np.repeat(full[3], 3), 0)], axis=0, return_inverse=True)[1].ravel().reshape(-1, 3); lw = fw[K[inv]]; m_ = (fw[:, :, None] == lw[:, None, :]).argmax(2); NU = np.take_along_axis(NU[inv], m_[:, :, None], 1); own = full[3]
    out = paint(g, R, tx, old, W, H, [B[k]['name'] for k in cb]); cv2.imwrite(tp, out)
    # геометрия: новые uv и нормали
    for bi, b in enumerate(B):
        t, N = T[bi]; u = NU[own == bi].reshape(-1, 2); uu, ui = np.unique(np.round(np.c_[u[:, 0], 1 - u[:, 1]], 6), axis=0, return_inverse=True); nu, ni = np.unique(np.round(N.reshape(-1, 3), 4), axis=0, return_inverse=True); ui = ui.ravel().reshape(-1, 3); ni = ni.ravel().reshape(-1, 3)
        pm = b['poly_mesh']; pm['uvs'] = uu.tolist(); pm['normals'] = nu.tolist(); q = np.stack([t[:, :, 0], ni, ui], 2); pm['polys'] = np.concatenate([q, q[:, 2:3]], 1).tolist()
    pp.save(pack, g, geo)


DENS = [0]
SOFT = [True]                                         # 0.73: край детали светлеет не ровной каймой, а местами — как у «Вала»; пластик без облаков
CALM = dict(olive=dict(big=.07, mid=.08, gr=.15, es=.55, et=.44), green=dict(big=.07, mid=.08, gr=.15, es=.55, et=.44), tan=dict(big=.07, mid=.08, gr=.12), tanmet=dict(big=.08, mid=.09, gr=.10), alu=dict(big=.08, mid=.09, gr=.08, st=.14), poly=dict(big=.08, mid=.09, gr=.15), box=dict(big=.12, mid=.12, gr=.07), smoke=dict(big=.08, mid=.08))


def pack_in(V, Nn, NU, U0, own, n):
    I = np.concatenate([V.reshape(n, 9), Nn.reshape(n, 9), NU.reshape(n, 6), U0.reshape(n, 6), own[:, None]], 1).astype(np.float32)
    with open('/tmp/bk.in', 'wb') as f: f.write(np.int32(n).tobytes()); f.write(I.tobytes())
    return I


def comps_(idx, nv):                                 # куски развёртки: грани с общими вершинами
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e = np.concatenate([idx[:, [0, 1]], idx[:, [1, 2]]]); _, l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (nv, nv)), directed=False); _, r = np.unique(l[idx[:, 0]], return_inverse=True); return r.ravel()


def shelves(w, h, W, H):                             # полки по высоте; возвращает места или None
    o = np.argsort(-h, kind='stable'); x = y = 0; sh = 0; P = np.zeros((len(w), 2))
    for k in o:
        if x + w[k] > W: y += sh; x = 0; sh = 0
        if sh == 0: sh = h[k]
        if y + h[k] > H or w[k] > W: return None
        P[k] = x, y; x += w[k]
    return P


def pack_(uv, idx, ch, W, H, V, Nn, U0, own, n, vis, pad=3):
    T = uv[idx]; nc = ch.max() + 1; R = []; T = T.copy()
    for c in range(nc) if nc < 1 else []: pass
    order = np.argsort(ch, kind='stable'); cut = np.r_[0, np.flatnonzero(np.diff(ch[order])) + 1, n]; size = np.zeros((nc, 2))
    for c in range(nc):                              # повернуть кусок длинной стороной вдоль x — полки плотнее
        k = order[cut[c]:cut[c + 1]]; q = T[k].reshape(-1, 2); best = None
        for a in np.radians(np.arange(0, 90, 6)):
            r = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); z = q @ r.T; e = np.ptp(z, axis=0)
            if best is None or e[0] * e[1] < best[0] * .985: best = (e[0] * e[1], z, e)
        z, e = best[1], best[2]; z = z - z.min(0)
        if e[1] > e[0]: z = np.c_[z[:, 1], e[0] - z[:, 0]]; e = e[::-1]
        T[k] = z.reshape(-1, 3, 2); size[c] = e
    def fit(sc):
        lo, hi, r = 1., 400., None
        for _ in range(18):
            m = (lo * hi) ** .5; w, h = np.ceil(size[:, 0] * sc * m) + pad * 2, np.ceil(size[:, 1] * sc * m) + pad * 2; p = shelves(w, h, W, H)
            if p is None: hi = m
            else: lo = m; r = (p, m)
        p, m = r; DENS[0] = m; return (T * (sc[ch] * m)[:, None, None] + p[ch][:, None] + pad) / [W, H]
    a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) if 0 else np.abs((T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 2, 0] - T[:, 0, 0]) * (T[:, 1, 1] - T[:, 0, 1])) + 1e-9
    v = np.bincount(ch, a * vis, nc) / np.bincount(ch, a, nc); return fit(np.where(v < .02, .25, np.clip(.45 + v * 2.2, .45, 1.0)))


def openness(V, Nn, U0, own, n):
    if not os.path.exists(BK) or os.path.getmtime(BK) < os.path.getmtime(HERE + '/tools/bake.c'): subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-o', BK, HERE + '/tools/bake.c', '-lm'], check=True, stderr=subprocess.DEVNULL)
    pack_in(V, Nn, np.zeros((n, 3, 2)), U0, own, n); subprocess.run([BK, '/tmp/bk.in', '/tmp/bk.vis', '0', '0'], check=True); return np.fromfile('/tmp/bk.vis', np.float32)


def grid(tx, v, W, H): a = np.zeros((H * W,) + v.shape[1:], np.float32); a[tx] = v; return a.reshape((H, W) + v.shape[1:])


METAL = {'steel', 'dark', 'alu', 'bright', 'tanmet', 'box'}


def scratches(X, n1, n2):
    """редкие тонкие царапины в разные стороны: полосы в объёме, от каждой виден короткий кусок"""
    z = np.zeros(len(X), np.float32)
    for k, (a, b, fr, w) in enumerate((((.2, .8, .55), (.1, -.55, .8), 5.0, .030), ((.3, -.6, .74), (0, .78, .62), 4.0, .024), ((.15, .97, .18), (0, -.18, .98), 7.0, .034), ((.2, .35, .92), (0, .93, -.36), 3.2, .020))):
        u = (X @ np.float32(a)) * fr + n1 * 1.3 + k * 3.7; c = np.floor(u); h = np.modf(np.abs(np.sin(c * 127.1 + k * 311.7) * 43758.5453))[0]; al = (X @ np.float32(b)) * (.22 + .3 * h) + h * 31; seg = np.modf(np.abs(al))[0]
        z = np.maximum(z, np.clip(1 - np.abs(u - c - .5) / w, 0, 1) * (h < .42) * np.clip(1 - np.abs(seg - .12) / .11, 0, 1) * (.34 + .5 * h))
    return z * np.clip(n2 * 1.6 - .2, .15, 1)


def paint(g, R, tx, old, W, H, names):
    h, w = old.shape[:2]; m = len(tx); ou = R[:, 7:9]; mx, my = (ou[:, 0] % 1.0) * w - .5, (ou[:, 1] % 1.0) * h - .5
    def samp(im): return np.concatenate([cv2.remap(im, mx[i:i + 30000, None].astype(np.float32), my[i:i + 30000, None].astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[:, 0] for i in range(0, m, 30000)])
    o = samp(old).astype(np.float32); K = np.float32([.114, .587, .299]); L = o @ K; mk = grid(tx, np.ones(m, np.float32), W, H)
    def soft(v, s):
        a, b = cv2.GaussianBlur(grid(tx, v, W, H), (0, 0), s), cv2.GaussianBlur(mk, (0, 0), s); return (a / (np.maximum(b, 1e-3)[..., None] if a.ndim == 3 else np.maximum(b, 1e-3))).reshape((H * W,) + v.shape[1:])[tx]
    ob = soft(o, 5.0); Lb = np.maximum(soft(L, 12.0), 4.0); d = np.clip((L + 3) / (Lb + 3), .3, 4.0) if g != 'mp7' else np.clip((o[:, 2] + 3) / (soft(o[:, 2], 12.0) + 3), .3, 1.6)
    ao1, ao2, ed = soft(R[:, 10], 1.1), soft(R[:, 11], 2.0), soft(R[:, 12], .9); n1, n2, n3, st = R[:, 13], R[:, 14], R[:, 15], R[:, 16]; ny = R[:, 5]; bone = R[:, 9].astype(int); res = np.zeros((m, 3), np.float32)
    # граница материалов без «пикселей»: правила по размытому цвету
    od = np.argsort(bone, kind='stable'); ct = np.searchsorted(bone[od], np.arange(len(names) + 1))
    for bi, bn in enumerate(names):
        s = od[ct[bi]:ct[bi + 1]]
        if not len(s): continue
        if g in WHOLE: ob[s] = np.median(ob[s[::max(1, len(s) // 4000)]], 0)
        r = rules(g, bn, ob[s], ob[s] @ K, R[s, 1:4])
        if g not in SECOND or g in MARKS:
            sat = o[s].max(1) - o[s].min(1); r[((sat > 95) & ~((g == 'mp7') & (o[s, 0] > o[s, 2] + 20))) | ((ob[s] @ K < 70) & (L[s] > 165))] = 'keep'            # метки прицела, красный «огонь», белые надписи
        for mt in set(r.tolist()):
            j = s[r == mt]
            if mt == 'keep': res[j] = o[j] * (np.clip(ao1[j], .3, 1) ** .8)[:, None]; continue
            q = dict(MAT[mt]); q.update(CALM.get(mt, {}) if SOFT[0] else {}); q['det'] *= DETK.get(g, 1.0); base = q['c']
            if g in SECOND and mt in METAL: q['big'] *= .5; q['mid'] *= .6; q['gr'] += .045; q['st'] *= 1.25; base = tuple(v * 1.14 for v in base)                    # меньше облаков, больше зерна и штрихов — чётче
            if base is None:
                if mt == 'old': base = o[j]
                else:
                    base = np.median(ob[j], 0); base = base * np.clip(62 / max(base @ K, 1), .7, 1.5); y_ = R[j, 2] * 1.7 + R[j, 1] * 1.1 + (n1[j] - .5) * 5 + (st[j] - .5) * 1.3; ring = np.abs((y_ * 1.35) % 1 * 2 - 1) ** 1.6; fine = np.abs((y_ * 7.3 + st[j] * 4) % 1 * 2 - 1)
                    base = base[None] * (1 + .34 * (ring - .45) + .12 * (fine - .5) + .42 * (st[j] - .5))[:, None] * (1 + np.float32([-.10, -.02, .05])[None] * (ring - .4)[:, None])
                q['ec'] = np.clip(np.median(base.reshape(-1, 3), 0) * 1.55 + 14, 0, 190)
            else: base = np.float32(base)[None]
            f = (1 + q['big'] * (n1[j] - .5) * 2) * (1 + q['mid'] * (n2[j] - .5) * 2) * (1 + q['gr'] * (n3[j] - .5) * 2.4) * (1 + q['st'] * (st[j] - .5) * 2.2)
            if mt == 'check':                                                                                                                                         # насечка: пирамидки, у края щёчки гладко
                a_, b_ = (R[j, 2] + R[j, 3] * 1.0) * 4.6, (R[j, 2] - R[j, 3] * 1.0) * 4.6; t = np.minimum(np.abs(a_ % 1 - .5), np.abs(b_ % 1 - .5)) * 2; fl = np.clip((np.abs(R[j, 4]) - .8) * 8, 0, 1) * np.clip((ao1[j] - .8) * 8, 0, 1) * np.clip((.06 - ed[j]) * 40, 0, 1); f = f * (1 - fl + fl * (.55 + .75 * np.clip((1 - t) * 1.0, 0, 1)))
            sh = (.30 + .70 * np.clip(ao1[j], 0, 1) ** 1.15) * (.62 + .38 * np.clip(ao2[j] * 1.25, 0, 1)); sh = 1 - q['ao'] * (1 - sh); lit = 1.0 + .10 * ny[j]                    # сверху чуть светлее, снизу темнее
            c = base * (f * sh * lit * d[j] ** q['det'])[:, None]
            c = c * (1 + np.float32([-.02, 0, .03])[None] * ((n1[j] - .5) * 2)[:, None])                                                                                     # тёплые/холодные пятна
            k = np.clip((1 - ao1[j]) * 2.0 - .25, 0, 1) * .5 + np.clip((n1[j] * .6 + n2[j] * .5 - .62) * 3, 0, 1) * np.clip(.4 + .6 * ny[j], 0, 1); k = np.clip(k, 0, 1) * q['dust']; c = c * (1 - k[:, None]) + np.float32([50, 60, 68]) * k[:, None]
            ed_ = ed[j] * (1.4 if g in SECOND and mt in METAL else 1.0); e = np.clip((ed_ - .10) * 5.5, 0, 1) * np.clip((n2[j] * .75 + n3[j] * .25 - q['et'] + .06) * 6, 0, 1) * q['es']; e2 = np.clip((ed_ - .06) * 4, 0, 1) * ((.38 if g in SECOND and mt in METAL else .22) if not SOFT[0] else np.clip(.06 + .42 * (n2[j] * .8 + n1[j] * .4 - .32), .03, .34)); c = c * (1 + e2)[:, None]; c = c * (1 - e[:, None]) + np.float32(q['ec']) * e[:, None]
            if q['st'] or mt in ('steel', 'alu', 'dark', 'tanmet', 'box'):                                                                                                    # мелкие царапины-сколы
                z = np.clip((st[j] - .74) * 9, 0, 1) * np.clip((n2[j] - .55) * 6, 0, 1) * .35; c = c * (1 - z[:, None]) + np.float32(q['ec']) * z[:, None]
            if g in SECOND and mt in METAL: z = scratches(R[j, 1:4], n1[j], n2[j]) * np.clip(ao1[j] * 1.6 - .8, 0, 1); c = c * (1 - z[:, None]) + np.float32(q['ec'])[None] * z[:, None]
            res[j] = c
    out = np.zeros((H * W, 3), np.float32); out[tx] = res; out = out.reshape(H, W, 3); mk8 = (mk > 0).astype(np.uint8)
    _, lab = cv2.distanceTransformWithLabels(1 - mk8, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(mk8); ix = np.zeros(lab.max() + 1, np.int64); ix[lab[ys, xs]] = ys * W + xs; out = out.reshape(-1, 3)[ix[lab]].reshape(H, W, 3)
    return np.clip(out, 0, 255).round().astype(np.uint8)


if __name__ == '__main__':
    for g in sys.argv[2].split(','): run(sys.argv[1], g)
