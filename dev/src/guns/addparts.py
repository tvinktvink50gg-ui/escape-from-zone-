"""Дорисовать детали к пушке готового пака тем же материалом, что и у неё самой (uplift.py): своё место на свободной части текстуры,
тени и потёртые рёбра запекаются вместе со всей пушкой. Правки пака 0.66 → 0.67:
  python3 addparts.py <пак 0.67> bizon <пак 0.64>     — колодка прицела между цевьём и крышкой, газовая трубка в окнах цевья
  python3 addparts.py <пак 0.67> akm <пак 0.65>       — планка снята с автомата и стала отдельной деталью zone:akm_rail (кронштейн с планкой над крышкой)
  python3 addparts.py <пак 0.67> mp7                  — магазин в рукоятке вместо второго, торчавшего спереди
Запускать один раз на копии."""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import numpy as np, cv2, subprocess, shutil, uplift as U, packpatch as pp, backs


# ---------- формы ----------
def ears(P):
    """треугольники многоугольника (обход против часовой)"""
    ix = list(range(len(P))); out = []; cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(ix) > 3:
        for k in range(len(ix)):
            a, b, c = ix[k - 1], ix[k], ix[(k + 1) % len(ix)]
            if cr(P[a], P[b], P[c]) <= 1e-12: continue
            if any(cr(P[a], P[b], P[q]) >= 0 and cr(P[b], P[c], P[q]) >= 0 and cr(P[c], P[a], P[q]) >= 0 for q in ix if q not in (a, b, c)): continue
            out.append((a, b, c)); ix.pop(k); break
        else: ix.pop(0)
    out.append(tuple(ix)); return out


def inset(P, d):
    P = np.array(P, float); e = np.roll(P, -1, 0) - P; e /= np.linalg.norm(e, axis=1)[:, None] + 1e-12; n = np.c_[-e[:, 1], e[:, 0]]; m = n + np.roll(n, 1, 0); m /= np.maximum((m * n).sum(1), .35)[:, None]; return P + m * d


def sorted_ccw(P): P = np.array(P, float); return P[::-1] if (np.roll(P[:, 0], -1) * P[:, 1] - P[:, 0] * np.roll(P[:, 1], -1)).sum() > 0 else P


def extr(P, z0, z1, b=.03, axis=2):
    """многоугольник (x, y) вытянуть вдоль z; b — фаска у торцов"""
    P = sorted_ccw(P); I = inset(P, b) if b else P; R = [np.c_[I, np.full(len(P), z0)]] + ([np.c_[P, np.full(len(P), z0 + b)], np.c_[P, np.full(len(P), z1 - b)]] if b else []) + [np.c_[I, np.full(len(P), z1)]]; T = []; n = len(P)
    for a, c in zip(R[:-1], R[1:]):
        for i in range(n): j = (i + 1) % n; T += [(a[i], a[j], c[j]), (a[i], c[j], c[i])]
    for a, q, r in ears(I): T += [(R[0][r], R[0][q], R[0][a]), (R[-1][a], R[-1][q], R[-1][r])]
    return np.array(T)


def tube(x, y, r, z0, z1, n=24):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); return extr(np.c_[x + r * np.cos(a), y + r * np.sin(a)], z0, z1, .02)


def knob(c, r, x0, x1, n=20, b=.03):
    """круглая головка вдоль x"""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); T = extr(np.c_[c[1] + r * np.cos(a), c[0] + r * np.sin(a)], x0, x1, b); return T[:, :, [2, 1, 0]][:, ::-1] if 0 else np.stack([T[..., 2], T[..., 1], T[..., 0]], -1)[:, ::-1]


# ---------- место на текстуре, запекание, запись ----------
def tris(b):
    pm = b['poly_mesh']; P = np.array(pm['positions'], float); q = np.array(pm['polys'])[:, :, 0]; t = np.concatenate([q[:, [0, 1, 2]], q[q[:, 3] != q[:, 2]][:, [0, 2, 3]]]); t = P[t]; a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1); return t[a > 1e-9]


def used(geo, W, H):
    m = np.zeros((H, W), np.uint8)
    for b in geo['minecraft:geometry'][0]['bones']:
        pm = b.get('poly_mesh')
        if not pm or not pm['polys']: continue
        u = np.array(pm['uvs'], float); u = np.c_[u[:, 0] * W, (1 - u[:, 1]) * H]
        for q in pm['polys']: cv2.fillConvexPoly(m, np.int32(np.round(u[[c[2] for c in q]])), 1)
    return cv2.dilate(m, np.ones((9, 9), np.uint8))


def room(m, w, h):
    """левый верхний угол свободного прямоугольника w×h"""
    s = cv2.integral(m); f = s[h:, w:] - s[:-h, w:] - s[h:, :-w] + s[:-h, :-w]; y, x = np.nonzero(f == 0)
    if not len(y): return None
    k = np.argmin(y); return int(x[k]), int(y[k])


def grow(pack, g, rows):
    """прибавить снизу картинки пустых строк под новые детали (развёртка старых деталей пересчитывается)"""
    geo = pp.load(pack, g); q = geo['minecraft:geometry'][0]; tp = f'{pack}/assets/zone/textures/gun/uv/{g}.png'; t = cv2.imread(tp, cv2.IMREAD_UNCHANGED); H = t.shape[0]; k = H / (H + rows)
    cv2.imwrite(tp, np.vstack([t, np.zeros((rows,) + t.shape[1:], t.dtype)])); q['description']['texture_height'] = q['description'].get('texture_height', H) / k
    for b in q['bones']:
        m = b.get('poly_mesh')
        if m and m['polys']: m['uvs'] = [[u, round(1 - (1 - v) * k, 6)] for u, v in m['uvs']]
    pp.save(pack, g, geo)


def inside(P, x, y):
    P = np.array(P, float); r = np.zeros(len(x), bool)
    for a, b in zip(P, np.roll(P, -1, 0)): r ^= ((a[1] > y) != (b[1] > y)) & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
    return r


def add(pack, g, groups, dens=95, small=(), hidden=None):
    """groups: [(кости, треугольники, материал, угол сглаживания)] — каждая группа попадает во все названные кости; small — номера групп, которым
    хватит половины плотности; hidden(середины граней) — старые грани внутри новой детали: на тени и рёбра не влияют"""
    import xatlas
    geo = pp.load(pack, g); B = {b['name']: b for b in geo['minecraft:geometry'][0]['bones']}; tp = f'{pack}/assets/zone/textures/gun/uv/{g}.png'; tex = cv2.imread(tp, cv2.IMREAD_UNCHANGED)[..., :3]; H, W = tex.shape[:2]
    T = np.concatenate([t for _, t, _, _ in groups]); own = np.concatenate([np.full(len(t), k) for k, (_, t, _, _) in enumerate(groups)]); n = len(T); N = np.zeros((n, 3, 3))
    for k, (_, t, _, ang) in enumerate(groups):
        p, w = np.unique(np.round(t.reshape(-1, 3), 4), axis=0, return_inverse=True); N[own == k] = U.smooth(p, None, w.ravel().reshape(-1, 3), ang)
    P, w = np.unique(np.c_[np.round(T.reshape(-1, 3), 4), np.repeat(own, 3)], axis=0, return_inverse=True); w = w.ravel().reshape(-1, 3)
    A = xatlas.Atlas(); A.add_mesh(P[:, :3].astype(np.float32), w.astype(np.uint32)); co = xatlas.ChartOptions(); co.max_iterations = 2; po = xatlas.PackOptions(); po.padding = 1; po.create_image = False; po.resolution = 0; po.texels_per_unit = 4.0; A.generate(co, po)
    vm, idx, uv = A[0]; idx = idx.reshape(-1, 3); uv = uv * [A.width, A.height] / 4.0; uv = np.where(np.isin(np.arange(len(uv)), idx[np.isin(own, small)].ravel())[:, None], uv * .5, uv); ch = U.comps_(idx, len(vm)); m = used(geo, W, H); best = None
    # разложить куски полками в прямоугольник и найти ему место; не влезает — плотность ниже
    q = uv[idx]; nc = ch.max() + 1; size = np.zeros((nc, 2)); q = q.copy()
    for c in range(nc):
        z = q[ch == c].reshape(-1, 2); z = z - z.min(0); e = z.max(0)
        if e[1] > e[0]: z = np.c_[z[:, 1], e[0] - z[:, 0]]; e = e[::-1]
        q[ch == c] = z.reshape(-1, 3, 2); size[c] = e
    while best is None:
        s = np.ceil(size * dens) + 8
        for rw in (512, 640, 800, 1024, 1300, 1600, 2000, 3000, 4000):
            if rw < s[:, 0].max() or rw > W - 4: continue
            p = U.shelves(s[:, 0], s[:, 1], rw, 100000); rh = int((p[:, 1] + s[:, 1]).max()) + 2; at = room(m, rw + 2, rh)
            if at: best = (at, p, rw, rh); break
        else: dens *= .93
    at, p, rw, rh = best; NU = (q * dens + p[ch][:, None] + 4 + np.array(at)) / [W, H]; print(g, 'новых граней', n, 'точек на единицу', round(dens), 'место', at, rw, rh)
    old = np.concatenate([np.zeros((0, 3, 3))] + [tris(b) for b in B.values() if b.get('poly_mesh') and b['poly_mesh']['polys']]); old = old[~hidden(old.mean(1))] if hidden else old; k = len(old)
    U.openness(np.zeros((3, 3)) + np.eye(3), np.zeros((3, 3)), np.zeros((3, 2)), np.zeros(1), 1)                    # собрать bake
    U.pack_in(np.concatenate([T, old]).reshape(-1, 3), np.concatenate([N, np.repeat(np.tile([[0., 1, 0]], (k, 1))[:, None], 3, 1)]).reshape(-1, 3), np.concatenate([NU, np.zeros((k, 3, 2))]), np.full(((n + k) * 3, 2), .5), np.r_[own, np.full(k, len(groups))], n + k)
    subprocess.run([U.BK, '/tmp/bk.in', '/tmp/bk.out', str(W), str(H)], check=True); R = np.fromfile('/tmp/bk.out', np.float32)[1:].reshape(-1, 17); tx = np.fromfile('/tmp/bk.out', np.int32)[1::17]
    s = R[:, 9] < len(groups); R, tx = R[s], tx[s]; U.rules = lambda g_, bone, c, L, X: np.full(len(L), bone, object); out = U.paint(g, R, tx, np.full((64, 64, 3), 60, np.uint8), W, H, [m_ for _, _, m_, _ in groups])
    x, y = at; tex[y:y + rh, x:x + rw] = out[y:y + rh, x:x + rw]; cv2.imwrite(tp, tex)
    for i, (bones, t, _, _) in enumerate(groups):
        s = own == i
        for bn in bones:
            pm = B[bn].setdefault('poly_mesh', dict(normalized_uvs=True, positions=[], normals=[], uvs=[], polys=[])); o = [len(pm[c]) for c in ('positions', 'normals', 'uvs')]; pm['positions'] += T[s].reshape(-1, 3).round(5).tolist(); pm['normals'] += N[s].reshape(-1, 3).round(4).tolist(); pm['uvs'] += np.c_[NU[s].reshape(-1, 2)[:, 0], 1 - NU[s].reshape(-1, 2)[:, 1]].round(6).tolist()
            j = np.arange(s.sum() * 3).reshape(-1, 3); e = np.stack([j + o[0], j + o[1], j + o[2]], 2); pm['polys'] += np.concatenate([e, e[:, 2:3]], 1).tolist()
    pp.save(pack, g, geo)


def base(pack, old, g):
    """модель и картинка пушки до uplift"""
    for f in (f'assets/zone/geo_models/gun/{g}_geo.json', f'assets/zone/textures/gun/uv/{g}.png'): shutil.copy(f'{old}/{f}', f'{pack}/{f}')


def paint(pack, g, room):
    """материал заново; внизу картинки остаётся room строк для новых деталей"""
    backs.run(pack, g, True); sh = U.shelves; U.shelves = lambda w, h, W, H: sh(w, h, W, H - room); U.run(pack, g); U.shelves = sh


def bizon(pack, old):
    base(pack, old, 'bizon'); paint(pack, 'bizon', 330)
    X = -.165; both = lambda h: [(X + a, y) for a, y in h] + [(X - a, y) for a, y in h[::-1]]
    front = both([(.52, 7.62), (.655, 7.75), (.66, 9.13), (.53, 9.33), (.52, 9.47), (.335, 9.72), (.30, 9.76)])           # по внутренней стенке цевья: закрывает его торец
    body = both([(.40, 7.80), (.665, 7.92), (.685, 8.00), (.685, 8.90), (.65, 9.02), (.50, 9.20), (.44, 9.33), (.41, 9.55), (.33, 9.72), (.26, 9.80)])   # сама колодка: чуть ниже цевья и крышки, как утопленная деталь
    geo = pp.load(pack, 'bizon'); pm = [b for b in geo['minecraft:geometry'][0]['bones'] if b['name'] == 'lower'][0]['poly_mesh']; P = np.array(pm['positions'], float); wide = inset(sorted_ccw(body), -.06); keep = []
    for q in pm['polys']:
        p = P[[c[0] for c in q]]
        if (p[:, 2] > -4.75).all() and (p[:, 2] < -3.7).all() and inside(wide, p[:, 0], p[:, 1]).all(): continue           # старая тонкая стойка: теперь она внутри колодки
        n = np.cross(p[1] - p[0], p[2] - p[0]); l = np.linalg.norm(n)
        if l > 1e-9 and abs(n[0] / l) > .985 and abs(p[:, 0] - X).min() > .55 and p[:, 2].max() < -4.55 and p[:, 2].min() > -12.6: pm['normals'].append((n / l).round(4).tolist()); q = [[c[0], len(pm['normals']) - 1, c[2]] for c in q]   # плоские бока цевья — без пятна у окон
        keep.append(q)
    print('граней убрано', len(pm['polys']) - len(keep)); pm['polys'] = keep; pp.save(pack, 'bizon', geo)
    add(pack, 'bizon', [(['lower'], extr(front, -4.98, -4.52, .03), 'dark', 30), (['lower'], extr(body, -4.70, -3.62, .03), 'steel', 30), (['lower'], tube(-.115, 8.83, .30, -12.15, -6.05), 'dark', 40)],
        small=(2,), hidden=lambda c: inside(body, c[:, 0], c[:, 1]) & (c[:, 2] > -5.2) & (c[:, 2] < -3.6))


def parts_of(pm):
    """номер связной детали для каждой грани"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    P = np.array(pm['positions'], float); q = np.unique(np.round(P, 3), axis=0, return_inverse=True)[1].ravel()[np.array(pm['polys'])[:, :, 0]]; e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]]]); return P, connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (q.max() + 1,) * 2), directed=False)[1][q[:, 0]]


def outer(t):
    """у чужой модели каждая грань двойная (лицо и изнанка): оставить ту, что смотрит наружу"""
    n = len(t); f = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); f /= np.linalg.norm(f, axis=1)[:, None]; v = U.openness(t.reshape(-1, 3), np.repeat(f, 3, 0), np.zeros((n * 3, 2)), np.zeros(n), n); best = {}
    for i in range(n):
        k = tuple(sorted(map(tuple, np.round(t[i], 3))))
        if k not in best or v[i] > v[best[k]]: best[k] = i
    return t[sorted(best.values())]


def bracket():
    """боковой кронштейн: «ласточкин хвост» на коробке → рама (из модели) → четыре лапы над крышкой → планка Пикатинни по оси ствола. Верх планки — RAIL"""
    sy = lambda h: [(a, y) for a, y in h] + [(-a, y) for a, y in h[::-1]]; T = []; z0, z1 = -3.75, 4.35
    T.append(extr(sy([(.38, 9.88), (.38, 9.975), (.515, 10.045), (.515, RAIL - .147)]), z0, z1, .03))                              # основание планки
    n = 17; pitch = .489; c0 = (z0 + z1) / 2 - pitch * (n - 1) / 2
    for i in range(n): c = c0 + i * pitch; T.append(extr(sy([(.515, RAIL - .16), (.515, RAIL - .125), (.39, RAIL)]), c - .115, c + .115, .012))
    for a in (-3.45, -1.15, 1.05, 3.35): T.append(extr([(.93, 9.47), (1.355, 9.47), (1.355, 9.60), (.58, 10.02), (.30, 10.02), (.30, 9.885), (.50, 9.885), (.93, 9.545)], a - .36, a + .36, .035))   # лапы
    T.append(extr([(.95, 9.44), (1.34, 9.44), (1.34, 9.57), (.95, 9.57)], z0, z1, .03))                                          # полка рамы
    T.append(extr([(.76, 7.27), (.86, 7.27), (.86, 7.38), (.985, 7.27), (.985, 8.11), (.86, 8.0), (.86, 8.11), (.76, 8.11)], -1.95, 2.95, .02))   # база на коробке
    for z in (-1.55, .5, 2.55): T.append(knob((7.69, z), .13, .95, 1.03, 16, .025))
    return np.concatenate(T)


RAIL = 10.24
def akm(pack, old):
    """старые боковая планка и лапа прицела (детали 102, 113–139 кости lower) сняты; рама остаётся только в новой съёмной детали"""
    base(pack, old, 'akm'); geo = pp.load(pack, 'akm'); bones = geo['minecraft:geometry'][0]['bones']; B = {b['name']: b for b in bones}; pm = B['lower']['poly_mesh']; P, c = parts_of(pm); Q = np.array(pm['polys']); frame = None; keep = np.ones(len(Q), bool)
    for k in np.unique(c):
        p = P[Q[c == k][:, :, 0].ravel()]; lo, hi = p.min(0), p.max(0)
        if lo[0] > .9 or (abs(lo - [.43, 8.98, -2.16]) < .02).all():
            keep[c == k] = False
            if (c == k).sum() == 992 or (c == k).sum() == 200: t = P[Q[c == k][:, :, 0]]; t = np.concatenate([t[:, [0, 1, 2]], t[:, [0, 2, 3]]]); t = t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-9]; frame = t if frame is None else np.concatenate([frame, t])
    frame = outer(frame); print('граней снято', (~keep).sum(), 'рама', len(frame)); pm['polys'] = Q[keep].tolist(); pp.save(pack, 'akm', geo)
    paint(pack, 'akm', 700)                                                         # материал заново — без тени от планки
    geo = pp.load(pack, 'akm'); bones = geo['minecraft:geometry'][0]['bones']; B = {b['name']: b for b in bones}; i = bones.index(B['mount']) + 1
    bones[i:i] = [dict(name='attachment_adapter', parent=B['mount']['parent'], pivot=[0, 9, 0]), dict(name='akm_rail', parent='attachment_adapter', pivot=[0, 9, 0])]
    B['stock_default']['name'] = 'stock_wood'                                       # планка занимает место «приклад» TACZ: иначе он прятал бы деревянный приклад
    y, z = RAIL - B['scope_pos']['pivot'][1], 1.5 - B['scope_pos']['pivot'][2]
    for n in ('scope_pos', 'refit_scope_view'): p = B[n]['pivot']; B[n]['pivot'] = [p[0], p[1] + y, p[2] + z]
    bones.insert(bones.index(B['scope_pos']) + 1, dict(name='rail_pos', parent=B['scope_pos']['parent'], pivot=[0, 9.95, 3.6])); pp.save(pack, 'akm', geo)
    add(pack, 'akm', [(['akm_rail', 'mount'], np.concatenate([bracket(), frame]), 'dark', 32)], dens=80)
    item(pack, 'akm', 'akm_rail', 'Планка на АКМ', 'Боковой кронштейн с планкой над крышкой. Ставится на АКМ, на неё — любой прицел.'); hud(pack, 'akm')


def mp7(pack):
    """у модели два магазина: длинный изогнутый стоял в рукоятке неподвижно (кость grip), а уезжал при перезарядке короткий, торчавший спереди. Короткий убран, длинный — настоящий магазин"""
    geo = pp.load(pack, 'mp7'); B = {b['name']: b for b in geo['minecraft:geometry'][0]['bones']}; B['mag_standard']['poly_mesh'] = B['grip'].pop('poly_mesh'); b = B['bullet']['poly_mesh']; b['positions'] = [[x, y + 4.2, z + 2.05] for x, y, z in b['positions']]; pp.save(pack, 'mp7', geo)


def ring(c, r0, r1, z0, z1, n=32, b=.02):
    """кольцо по оси ствола: c — (x, y), r0 — отверстие, r1 — снаружи"""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); C = np.c_[np.cos(a), np.sin(a)]; T = []
    prof = [(r1 - b, z0), (r1, z0 + b), (r1, z1 - b), (r1 - b, z1), (r0 + b, z1), (r0, z1 - b), (r0, z0 + b), (r0 + b, z0)]; P = [np.c_[c[0] + r * C[:, 0], c[1] + r * C[:, 1], np.full(n, z)] for r, z in prof]
    for A, B in zip(P, P[1:] + P[:1]):
        for i in range(n): j = (i + 1) % n; T += [(A[i], A[j], B[j]), (A[i], B[j], B[i])]
    return np.array(T)


def drum(c, r, x0, x1, n=14):
    """барабанчик с насечкой вдоль x; c — (y, z)"""
    a = np.linspace(0, 2 * np.pi, n * 2, endpoint=False); q = np.where(np.arange(n * 2) % 2, r, r * .9); T = extr(np.c_[c[1] + q * np.cos(a), c[0] + q * np.sin(a)], x0, x1, .025); return np.stack([T[..., 2], T[..., 1], T[..., 0]], -1)[:, ::-1]


def turn(pm, M, o):
    """копия сетки, повёрнутая матрицей M вокруг точки o"""
    P = (np.array(pm['positions'], float) - o) @ M.T + o; return dict(pm, positions=P.round(5).tolist(), normals=(np.array(pm['normals'], float) @ M.T).round(4).tolist(), uvs=list(pm['uvs']), polys=[[list(v) for v in q] for q in pm['polys']])


def join(*pms):
    r = dict(normalized_uvs=True, positions=[], normals=[], uvs=[], polys=[])
    for m in pms:
        o = [len(r[k]) for k in ('positions', 'normals', 'uvs')]; [r[k].extend(m[k]) for k in ('positions', 'normals', 'uvs')]; r['polys'] += [[[v[i] + o[i] for i in range(3)] for v in q] for q in m['polys']]
    return r


def scarh(pack):
    """у модели мушка была сложена, а вместо целика стояла пластина без прорези. Мушка поднята, целик новый — откидной диоптр на планке; с прицелом оба складываются (кости TACZ sight / sight_folded)"""
    geo = pp.load(pack, 'scarh'); B = {b['name']: b for b in geo['minecraft:geometry'][0]['bones']}; pm = B['lower']['poly_mesh']; P, c = parts_of(pm); Q = np.array(pm['polys']); arm, base_, junk = (np.zeros(len(Q), bool) for _ in range(3)); post = arm.copy()
    for k in np.unique(c):
        p = P[Q[c == k][:, :, 0].ravel()]; lo, hi = p.min(0), p.max(0)
        if lo[2] > 1.8 and hi[2] < 2.12 and lo[1] > 12.1: junk[c == k] = True
        if (abs(lo - [-.47, 11.42, -19.64]) < .03).all(): arm[c == k] = True
        if lo[1] > 11.8 and lo[2] < -19.1 and hi[2] < -18.7: post[c == k] = True
        if (abs(lo - [-.29, 11.5, -17.47]) < .03).all() or (abs(lo[[1, 2]] - [11.88, -17.2]) < .03).all(): base_[c == k] = True          # колодка и ось: раньше их закрывала сложенная мушка
    print('мушка', arm.sum(), post.sum(), 'колодка', base_.sum(), 'пластина', junk.sum()); H = np.array([0, 12.04, -17.04]); up = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float); down = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float); T = P[Q[:, :3, 0]]
    pin = T[post].copy(); m = pin.reshape(-1, 3).mean(0); pin = (pin - m) * [1.35, 1.35, 1] + m; front = [(t - H) @ up.T + H for t in (T[arm], pin)]; y = 14.18; pm['polys'] = Q[~(arm | post | base_ | junk)].tolist()
    pp.save(pack, 'scarh', geo); sy = lambda h: [(a, v) for a, v in h] + [(-a, v) for a, v in h[::-1]]; z = 4.2; h = 12.86
    clamp = [extr(sy([(.62, 12.02), (.64, 12.10), (.64, 12.34), (.56, 12.52), (.44, 12.56)]), z - .62, z + .62, .05)] + [np.stack([t[..., 2], t[..., 1], t[..., 0]], -1)[:, ::-1] for s_ in (-1, 1) for t in [extr([(z - .24, 12.45), (z + .24, 12.45), (z + .24, 12.88), (z + .17, 13.05), (z, 13.12), (z - .17, 13.05), (z - .24, 12.88)], min(s_ * .33, s_ * .47), max(s_ * .33, s_ * .47), .025)]]
    clamp += [knob((h, z), .10, -.52, .52, 16, .02), drum((12.3, z), .17, .62, .80), knob((12.3, z), .07, .78, .84, 10, .015)]
    side = lambda h, x0, x1, b=.025: np.stack([(t := extr(h, x0, x1, b))[..., 2], t[..., 1], t[..., 0]], -1)[:, ::-1]
    block = [side([(-17.36, 11.24), (-16.80, 11.24), (-16.80, 12.24), (-16.88, 12.33), (-17.22, 12.33), (-17.36, 12.16)], -.285, .285), side([(-17.6, 11.6), (-17.3, 11.6), (-17.3, 11.7), (-17.6, 11.7)], -.37, .37, .015), knob((12.04, -17.04), .16, -.43, .43, 16, .025), knob((12.04, -17.04), .07, -.46, .46, 6, .01)]
    leaf = [extr(sy([(.31, 12.66), (.31, 13.42), (.24, 13.60), (.17, 13.84)]), z - .10, z + .10, .025), ring((0, y), .24, .40, z - .15, z + .15), drum((13.28, z), .15, .29, .50), extr(sy([(.13, 12.95), (.13, 13.35)]), z + .05, z + .16, .02)]
    for bone, t in (('lower', clamp + block), ('sight', leaf), ('sight', front[:1]), ('sight', front[1:])): add(pack, 'scarh', [([bone], np.concatenate(t), 'dark', 32)], dens=84)      # частями: в картинке мало места подряд
    geo = pp.load(pack, 'scarh'); bones = geo['minecraft:geometry'][0]['bones']; B = {b['name']: b for b in bones}; pm = B['sight']['poly_mesh']; q = np.array(pm['polys']); f = np.array(pm['positions'])[q[:, 0, 0]][:, 2] < 0; cut = lambda m: slim(dict(pm, polys=q[m].tolist()))
    bones.insert(bones.index(B['sight']) + 1, dict(name='sight_folded', parent=B['sight']['parent'], pivot=B['sight']['pivot'], poly_mesh=join(turn(cut(f), up.T, H), turn(cut(~f), down, np.array([0, h, z])))))
    p = B['iron_view']['pivot']; B['iron_view']['pivot'] = [p[0], y, p[2]]; pp.save(pack, 'scarh', geo)


def slim(pm):
    """оставить в сетке только нужные вершины"""
    q = np.array(pm['polys']); r = dict(pm); o = np.zeros_like(q)
    for i, k in enumerate(('positions', 'normals', 'uvs')): u, w = np.unique(q[:, :, i], return_inverse=True); r[k] = [pm[k][j] for j in u]; o[:, :, i] = w.reshape(q.shape[:2])
    r['polys'] = o.tolist(); return r


def item(pack, gid, rail, name, desc):
    """съёмная планка как деталь TACZ: тип stock — свободное место у АК; кость rail внутри attachment_adapter видна, когда деталь стоит. Подпись места и правило
    «прицел — только на планку» — stalrefit Rail"""
    A, D = f'{pack}/assets/zone', f'{pack}/data/zone'
    def J(p, o): os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, 'w'), ensure_ascii=False, indent=1)
    J(f'{D}/index/attachments/{rail}.json', dict(name=f'zone.attachment.{rail}.name', tooltip=f'zone.attachment.{rail}.desc', display=f'zone:{rail}_display', data=f'zone:{rail}_data', type='stock', sort=1))
    J(f'{D}/data/attachments/{rail}_data.json', dict(weight=.25))
    J(f'{D}/recipes/attachments/{rail}.json', dict(type='tacz:gun_smith_table_crafting', result=dict(type='attachment', id=f'zone:{rail}'), materials=[dict(item=dict(tag='forge:ingots/iron'), count=8)]))
    J(f'{A}/display/attachments/{rail}_display.json', dict(slot=f'zone:attachment/slot/{rail}', adapter=rail, sounds=dict(install=f'zone:{gid}/ins', uninstall=f'zone:{gid}/out')))
    for l in ('ru_ru', 'en_us'): p = f'{A}/lang/{l}.json'; o = json.load(open(p)); o[f'zone.attachment.{rail}.name'] = name; o[f'zone.attachment.{rail}.desc'] = desc; J(p, o)
    p = f'{D}/data/guns/{gid}_data.json'; o = json.load(open(p)); o['allow_attachment_types'] = ['scope', 'laser', 'grip', 'stock']; J(p, o)
    p = f'{D}/tacz_tags/attachments/allow_attachments/{gid}.json'; o = json.load(open(p)); o += [] if f'zone:{rail}' in o else [f'zone:{rail}']; J(p, o)
    # значок 64×64: одна деталь, вид сверху-спереди, как у прицелов
    import packview as pv; geo = pp.load(pack, gid); b = [b for b in geo['minecraft:geometry'][0]['bones'] if b['name'] == rail][0]['poly_mesh']; X, N, V = (np.array(b[k], float) for k in ('positions', 'normals', 'uvs')); q = np.array(b['polys'])[:, :3]
    T = np.concatenate([X[q[..., 0]], np.stack([V[q[..., 2]][..., 0], 1 - V[q[..., 2]][..., 1]], -1), N[q[..., 1]]], 2).reshape(-1, 8).astype(np.float32); tex = cv2.imread(f'{A}/textures/gun/uv/{gid}.png'); c = (T[:, :3].min(0) + T[:, :3].max(0)) / 2; d = np.array([1, .75, -.8]); d /= np.linalg.norm(d)
    im = pv.render(T, tex, c + d * 40, c, 14, 1024, 1024, cull=-1); a = (~(im >= 250).all(2)).astype(np.float32); ys, xs = np.nonzero(a); im, a = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1], a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; k = 60 / max(a.shape); s = (round(a.shape[1] * k), round(a.shape[0] * k))
    m = cv2.resize(a, s, interpolation=cv2.INTER_AREA); rgb = cv2.resize(im * a[..., None], s, interpolation=cv2.INTER_AREA) / np.maximum(m, 1e-3)[..., None]; o = np.zeros((64, 64, 4), np.float32); y, x = (64 - s[1]) // 2, (64 - s[0]) // 2; o[y:y + s[1], x:x + s[0], :3] = np.clip((rgb - 40) * 1.9 + 70, 0, 255); o[y:y + s[1], x:x + s[0], 3] = m * 255
    al = o[..., 3]; ring = (cv2.dilate((al > 60).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (al <= 60); o[ring] = (16, 16, 18, 220); os.makedirs(f'{A}/textures/attachment/slot', exist_ok=True); cv2.imwrite(f'{A}/textures/attachment/slot/{rail}.png', o.astype(np.uint8))


def hud(pack, g):
    """белый силуэт у счётчика патронов: по новой модели, в той же рамке"""
    import packview as pv; p = f'{pack}/assets/zone/textures/gun/hud/{g}.png'; o = cv2.imread(p, -1); ys, xs = np.where(o[..., 3] > 40); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1; T, t, _ = pv.load(pack, g); c = (T[:, :3].min(0) + T[:, :3].max(0)) / 2
    m = (~(pv.render(T, t, c + [600, 0, 0], c, 5, 2048, 1024) >= 250).all(2)).astype(np.float32); Y, X = np.where(m > 0); m = cv2.resize(m[Y.min():Y.max() + 1, X.min():X.max() + 1], (int(x1 - x0), int(y1 - y0)), interpolation=cv2.INTER_AREA); n = np.zeros_like(o); n[..., :3] = np.median(o[o[..., 3] > 200][:, :3], 0); n[y0:y1, x0:x1, 3] = m * o[..., 3].max(); cv2.imwrite(p, n)


if __name__ == '__main__':
    pack, g = sys.argv[1:3]
    if g == 'akm': akm(pack, sys.argv[3])
    if g == 'mp7': mp7(pack)
    if g == 'scarh': scarh(pack)
    if g == 'bizon': bizon(pack, sys.argv[3])
