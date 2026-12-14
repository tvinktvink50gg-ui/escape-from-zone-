"""Сглаженные модели пушек для TACZ через tacz-mesh-loader (поле "poly_mesh" в костях geo-модели).

Каждый кубик gunkit превращается в брусок со скруглёнными рёбрами (фаска в 2 шага, сглаженные нормали — под
светом выглядит округлым, но без «пластилина»), а цилиндры, собранные gunkit из повёрнутых брусков, — в настоящие
цилиндры с фаской на торцах. Текстура та же (атлас gunkit): каждая грань бруска берёт свой участок uv.
Кости, анимации, точки рук — без изменений, так что анимации TACZ работают как раньше.

    meshify(geo_json, prims) → geo_json с poly_mesh вместо cubes
Настройки: BEVEL — доля толщины под скругление, MAXB — предел скругления (единицы модели).
Соглашения координат/UV (FLIP_X, FLIP_V) — проверены в игре через stalcam.
"""
import math
import numpy as np, cv2

BEVEL = 0.18      # скругление = 18% меньшей стороны бруска
MAXB = 0.22       # но не больше 0.22 ед. (≈ 1/5 «пикселя» модели в 1 ед.)
MINB = 0.035      # мельче — без скругления (6 граней)
FLIP_X = False    # зеркалить x (если в игре модель окажется отражённой)
FLIP_V = True     # переворачивать v текстуры
CYL_N = 24        # граней у цилиндра
TW = 1024


def R_cube(rot):
    """поворот кубика так, как его рисует TACZ (см. gunkit._R(tacz=True))"""
    rx, ry, rz = [math.radians(v) for v in rot]
    rx, rz = -rx, -rz
    X = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Y = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Z = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    return Z @ Y @ X


class Mesh:
    def __init__(s): s.P, s.N, s.UV, s.Q = [], [], [], []
    def quad(s, ps, ns, uvs):
        base = len(s.P)
        s.P += [list(map(float, p)) for p in ps]; s.N += [list(map(float, n)) for n in ns]; s.UV += [list(map(float, u)) for u in uvs]
        s.Q.append([base, base + 1, base + 2, base + 3])
    def json(s):
        P = np.array(s.P); N = np.array(s.N); UV = np.array(s.UV)
        if FLIP_X: P[:, 0] *= -1; N[:, 0] *= -1
        if FLIP_V: UV[:, 1] = 1 - UV[:, 1]
        # слить одинаковые позиции/нормали/uv — файл меньше
        def uniq(A, nd):
            keys = {}; out = []; idx = []
            for row in np.round(A, nd):
                k = tuple(row)
                if k not in keys: keys[k] = len(out); out.append(list(row))
                idx.append(keys[k])
            return out, idx
        pos, ip = uniq(P, 4); nor, inn = uniq(N, 3); uvs, iu = uniq(UV, 5)
        polys = []
        for q in s.Q:
            poly = [[ip[i], inn[i], iu[i]] for i in q]
            if FLIP_X: poly = poly[::-1]
            polys.append(poly)
        return {'normalized_uvs': True, 'positions': pos, 'normals': nor, 'uvs': uvs, 'polys': polys}


def face_uv(c, face):
    f = c['uv'][face]; u, v = f['uv']; w, h = f['uv_size']
    return u / TW, v / TW, w / TW, h / TW


# ---- брусок со скруглёнными рёбрами -----------------------------------------------------------------------
FACE_AX = {  # грань: (ось нормали, знак, оси параметров s,t)
    'east': (0, 1, 2, 1), 'west': (0, -1, 2, 1), 'up': (1, 1, 0, 2), 'down': (1, -1, 0, 2), 'south': (2, 1, 0, 1), 'north': (2, -1, 0, 1)}


def rounded_box(m, c):
    o = np.array(c['origin'], float); sz = np.array(c['size'], float)
    lo, hi = o, o + sz
    b = min(MAXB, BEVEL * max(1e-6, sz.min()))
    if b < MINB: b = 0.0
    inner_lo, inner_hi = lo + b, hi - b
    R = R_cube(c['rotation']) if 'rotation' in c else None
    piv = np.array(c.get('pivot', [0, 0, 0]), float)
    for face, (ax, sg, sa, ta) in FACE_AX.items():
        if face not in c['uv']: continue
        u0, v0, du, dv = face_uv(c, face)
        def grid(a):
            L, H = lo[a], hi[a]
            return [L, L + b * 0.5, L + b, H - b, H - b * 0.5, H] if b > 0 else [L, H]
        gs, gt = grid(sa), grid(ta)
        pts = {}
        for i, sv in enumerate(gs):
            for j, tv in enumerate(gt):
                p = np.zeros(3); p[ax] = hi[ax] if sg > 0 else lo[ax]; p[sa] = sv; p[ta] = tv
                if b > 0:
                    q = np.clip(p, inner_lo, inner_hi); d = p - q; n = np.linalg.norm(d)
                    dn = d / n if n > 1e-9 else np.eye(3)[ax] * sg
                    p2 = q + dn * b
                else:
                    p2 = p; dn = np.eye(3)[ax] * sg
                # uv: проекция на грань (0..1 по габариту бруска)
                fs = (sv - lo[sa]) / max(1e-9, hi[sa] - lo[sa]); ft = (tv - lo[ta]) / max(1e-9, hi[ta] - lo[ta])
                if face in ('north', 'east', 'south', 'west'): ft = 1 - ft                 # v сверху вниз
                if face in ('north', 'east'): fs = 1 - fs
                uv = (u0 + fs * du, v0 + ft * dv)
                if R is not None: p2 = R @ (p2 - piv) + piv; dn = R @ dn
                pts[i, j] = (p2, dn, uv)
        for i in range(len(gs) - 1):
            for j in range(len(gt) - 1):
                ids = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                # обход против часовой, глядя снаружи
                nrm = np.eye(3)[ax] * sg
                pa, pb, pc = pts[ids[0]][0], pts[ids[1]][0], pts[ids[2]][0]
                cr = np.cross(pb - pa, pc - pa)
                if R is not None: nrm = R @ nrm
                if np.dot(cr, nrm) < 0: ids = ids[::-1]
                m.quad([pts[k][0] for k in ids], [pts[k][1] for k in ids], [pts[k][2] for k in ids])


# ---- цилиндр ---------------------------------------------------------------------------------------------
def cylinder(m, pr, REG):
    axis, (c0, c1), r, l0, l1, mat = pr['axis'], pr['c'], pr['r'], pr['l0'], pr['l1'], pr['mat']
    x0, y0, x1, y1 = REG[mat]
    ch = min(r * 0.25, 0.12, (l1 - l0) * 0.2)
    def P(ang, rr, l):
        a, bb = rr * math.cos(ang), rr * math.sin(ang)
        return np.array([c0 + a, c1 + bb, l]) if axis == 'z' else np.array([l, c0 + a, c1 + bb])
    def Nv(ang, nl):
        a, bb = math.cos(ang), math.sin(ang)
        v = np.array([a, bb, nl]) if axis == 'z' else np.array([nl, a, bb])
        return v / np.linalg.norm(v)
    # профиль: (радиус, позиция вдоль, нормаль вдоль)
    prof = [(0.0, l0, -1), (r - ch, l0, -1), (r, l0 + ch, 0), (r, l1 - ch, 0), (r - ch, l1, 1), (0.0, l1, 1)]
    n = CYL_N
    for k in range(len(prof) - 1):
        (ra, la, na), (rb, lb, nb) = prof[k], prof[k + 1]
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            ps = [P(a0, ra, la), P(a1, ra, la), P(a1, rb, lb), P(a0, rb, lb)]
            nn = [Nv(a0, na * 0.7 if ra < r else na), Nv(a1, na * 0.7 if ra < r else na), Nv(a1, nb * 0.7 if rb < r else nb), Nv(a0, nb * 0.7 if rb < r else nb)]
            if na == nb == -1 or na == nb == 1:                                   # торец — плоский
                fl = np.array([0, 0, na]) if axis == 'z' else np.array([na, 0, 0]); nn = [fl] * 4
            uu = [(x0 + (x1 - x0) * i / n) / TW, (x0 + (x1 - x0) * (i + 1) / n) / TW]
            vv = [(y0 + (y1 - y0) * k / 5) / TW, (y0 + (y1 - y0) * (k + 1) / 5) / TW]
            uvs = [(uu[0], vv[0]), (uu[1], vv[0]), (uu[1], vv[1]), (uu[0], vv[1])]
            cr = np.cross(ps[1] - ps[0], ps[2] - ps[0])
            if np.linalg.norm(cr) < 1e-12: cr = np.cross(ps[2] - ps[0], ps[3] - ps[0])
            if np.dot(cr, nn[0] + nn[2]) < 0: ps, nn, uvs = ps[::-1], nn[::-1], uvs[::-1]
            m.quad(ps, nn, uvs)


# ---- скруглённая призма (rprism) ------------------------------------------------------------------------
def rprism(m, pr, REG):
    axis, u0, u1, v0, v1, l0, l1, mat, cr = (pr[k] for k in ('axis', 'u0', 'u1', 'v0', 'v1', 'l0', 'l1', 'mat', 'cr'))
    x0, y0, x1, y1 = REG[mat]
    cr = max(0.0, min(cr, (u1 - u0) / 2 - 1e-3, (v1 - v0) / 2 - 1e-3))
    # контур сечения
    pts = []
    for (cu, cv, a0) in ((u1 - cr, v1 - cr, 0), (u0 + cr, v1 - cr, 90), (u0 + cr, v0 + cr, 180), (u1 - cr, v0 + cr, 270)):
        for k in range(5):
            a = math.radians(a0 + 90 * k / 4)
            pts.append((cu + cr * math.cos(a), cv + cr * math.sin(a), math.cos(a), math.sin(a)))
    def P(u, v, l): return np.array([u, v, l]) if axis == 'z' else np.array([u, l, v])
    def Nv(nu, nv, nl): v = np.array([nu, nv, nl]) if axis == 'z' else np.array([nu, nl, nv]); return v / max(1e-9, np.linalg.norm(v))
    L = len(pts)
    for i in range(L):
        a, b = pts[i], pts[(i + 1) % L]
        ps = [P(a[0], a[1], l0), P(b[0], b[1], l0), P(b[0], b[1], l1), P(a[0], a[1], l1)]
        nn = [Nv(a[2], a[3], 0), Nv(b[2], b[3], 0), Nv(b[2], b[3], 0), Nv(a[2], a[3], 0)]
        uu = [(x0 + (x1 - x0) * i / L) / TW, (x0 + (x1 - x0) * (i + 1) / L) / TW]
        uvs = [(uu[0], y0 / TW), (uu[1], y0 / TW), (uu[1], y1 / TW), (uu[0], y1 / TW)]
        cr_ = np.cross(ps[1] - ps[0], ps[2] - ps[0])
        if np.dot(cr_, nn[0]) < 0: ps, nn, uvs = ps[::-1], nn[::-1], uvs[::-1]
        m.quad(ps, nn, uvs)
    # торцы (веером, квадами из центра)
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    for l, sg in ((l0, -1), (l1, 1)):
        for i in range(L):
            a, b = pts[i], pts[(i + 1) % L]
            ps = [P(cu, cv, l), P(a[0], a[1], l), P(b[0], b[1], l), P(b[0], b[1], l)]
            nn = [Nv(0, 0, sg)] * 4
            uvs = [((x0 + x1) / 2 / TW, (y0 + y1) / 2 / TW)] * 4
            cr_ = np.cross(ps[1] - ps[0], ps[2] - ps[0])
            if np.dot(cr_, nn[0]) < 0: ps, nn, uvs = ps[::-1], nn[::-1], uvs[::-1]
            m.quad(ps, nn, uvs)


def _earclip(P):
    """треугольники многоугольника (ушная обрезка); P — (n,2), обход против часовой"""
    idx = list(range(len(P))); tris = []
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1; n = len(idx); found = False
        for i in range(n):
            ia, ib, ic = idx[i - 1], idx[i], idx[(i + 1) % n]
            a, b, c = P[ia], P[ib], P[ic]
            if cross(a, b, c) <= 1e-12: continue
            ok = True
            for j in idx:
                if j in (ia, ib, ic): continue
                p = P[j]
                if cross(a, b, p) >= 0 and cross(b, c, p) >= 0 and cross(c, a, p) >= 0: ok = False; break
            if ok: tris.append((ia, ib, ic)); idx.pop(i); found = True; break
        if not found: tris.append((idx[-1], idx[0], idx[1])); idx.pop(0)
    if len(idx) == 3: tris.append(tuple(idx))
    return tris

def prof(m, pr, REG):
    """контур (z,y), выдавленный по x, со скруглёнными краями"""
    P = np.array(pr['pts'], float); x0, x1, b = pr['x0'], pr['x1'], pr['b']
    rx0, ry0, rx1, ry1 = REG[pr['mat']]; uv = ((rx0 + rx1) / 2 / TW, (ry0 + ry1) / 2 / TW)
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    if area < 0: P = P[::-1]
    b = max(0.0, min(b, (x1 - x0) / 2 - 1e-3))
    n = len(P); E = np.roll(P, -1, 0) - P; En = np.stack([E[:, 1], -E[:, 0]], 1); En /= np.linalg.norm(En, axis=1, keepdims=True) + 1e-12
    Vn = En + np.roll(En, 1, 0); Vn /= np.linalg.norm(Vn, axis=1, keepdims=True) + 1e-12
    mit = 1 / np.clip(np.sum(Vn * En, 1), 0.5, 1)                  # длина «митры» для отступа внутрь
    K = 4; rings = []                                              # кольца скругления: φ 0..90°
    for side in (1, -1):
        rs = []
        for k in range(K + 1):
            f = math.pi / 2 * k / K; ins = b * (1 - math.cos(f))
            xv = (x1 - b + b * math.sin(f)) if side > 0 else (x0 + b - b * math.sin(f))
            Q = P - Vn * (ins * mit)[:, None]
            nor = np.c_[np.full(n, side * math.sin(f)), Vn[:, 1] * math.cos(f), Vn[:, 0] * math.cos(f)]
            rs.append((np.c_[np.full(n, xv), Q[:, 1], Q[:, 0]], nor))
        rings.append(rs)
    def put(ps, nn):
        ps = [np.array(p) for p in ps]; nn = [np.array(q) / max(1e-9, np.linalg.norm(q)) for q in nn]
        cr = np.cross(ps[1] - ps[0], ps[2] - ps[0])
        if np.linalg.norm(cr) < 1e-12: cr = np.cross(ps[2] - ps[0], ps[3] - ps[0])
        if np.dot(cr, nn[0] + nn[2]) < 0: ps, nn = ps[::-1], nn[::-1]
        m.quad(ps, nn, [uv] * 4)
    def band(A, B):
        (pa, na), (pb, nb_) = A, B
        for i in range(n):
            j = (i + 1) % n
            put([pa[i], pa[j], pb[j], pb[i]], [na[i], na[j], nb_[j], nb_[i]])
    band(rings[0][0], rings[1][0])                                 # боковая стенка
    for s_ in (0, 1):
        for k in range(K): band(rings[s_][k], rings[s_][k + 1])
        pc, _ = rings[s_][K]; side = 1 if s_ == 0 else -1
        for (a, b_, c) in _earclip(P):
            put([pc[a], pc[b_], pc[c], pc[c]], [(side, 0, 0)] * 4)


KEEP_CUBES = ('lefthand_pos', 'righthand_pos')   # места рук — служебные кубики, не трогаем


def meshify(geo, prims, REG):
    """geo — словарь gunkit.Gun.geo(); prims — {кость: [примитивы]} (цилиндры/призмы, их кубики помечены _prim)"""
    bones = geo['minecraft:geometry'][0]['bones']
    total = 0
    for b in bones:
        if b['name'] in KEEP_CUBES: continue
        cubes = b.get('cubes', [])
        pr = prims.get(b['name'], [])
        if not cubes and not pr: continue
        m = Mesh()
        for c in cubes:
            if c.get('_prim'): continue
            rounded_box(m, c)
        for p in pr:
            {'cyl': cylinder, 'rprism': rprism, 'prof': prof}[p['type']](m, p, REG)
        b.pop('cubes', None)
        if m.Q: b['poly_mesh'] = m.json(); total += len(m.Q)
    for b in bones:
        for c in b.get('cubes', []): c.pop('_prim', None)
    return geo, total


# ---------------------------------------------------------------- текстура с фотографии
def _bone_mats(bones):
    by = {b['name']: b for b in bones}
    def M(name):
        T = np.eye(4); chain = []
        while name: chain.append(name); name = by[name].get('parent')
        for n in reversed(chain):
            b = by[n]
            if b.get('rotation'):
                p = np.array(b['pivot'], float); R = R_cube(b['rotation']); A = np.eye(4); A[:3, :3] = R; A[:3, 3] = p - R @ p; T = T @ A
        return T
    return {b['name']: M(b['name']) for b in bones}

def photo_texture(geo, ph, atlas_bgra, TS=2048, PY=1100, INSET=6):
    """Наложить фото оружия сбоку (проекция вдоль оси x) на poly_mesh.
    ph: {'img': путь, 'crop': (y0, y1, x0, x1), 'proj': f(z, y) -> (px, py) в пикселях вырезки,
         'bg_areas': [(y0, y1, x0, x1), ...] — где на фото внутри силуэта может проглядывать фон}.
    Бока (|nx| большая) получают фото как есть, верх/низ/торцы — край фото, сдвинутый внутрь на INSET px.
    Возвращает (geo, текстура BGRA TS×TS): атлас — в левом верхнем углу, фото — с строки PY."""
    y0, y1, x0, x1 = ph.get('crop', (0, 0, 0, 0))
    photo = ph['array'] if 'array' in ph else cv2.imread(ph['img'])[y0:y1, x0:x1]
    H, W = photo.shape[:2]
    bones = geo['minecraft:geometry'][0]['bones']; mats = _bone_mats(bones)
    # силуэт модели на фото
    sil = np.zeros((H, W), np.uint8)
    for b in bones:
        pm = b.get('poly_mesh')
        if not pm: continue
        M = mats[b['name']]; P = np.array(pm['positions']) @ M[:3, :3].T + M[:3, 3]
        XY = np.array([ph['proj'](z, y) for z, y in zip(P[:, 2], P[:, 1])])
        for poly in pm['polys']:
            cv2.fillConvexPoly(sil, np.round(XY[[a[0] for a in poly]] * 4).astype(np.int32), 255, shift=2)
    # фон (асфальт: светлый и пёстрый) там, где он может попасть внутрь силуэта
    v = cv2.cvtColor(photo, cv2.COLOR_BGR2HSV)[:, :, 2].astype(np.float32)
    vb = cv2.blur(v, (7, 7)); sd = np.sqrt(np.maximum(cv2.blur(v * v, (7, 7)) - vb * vb, 0))
    area = np.zeros((H, W), bool)
    for (a, b_, c, d) in ph.get('bg_areas', []): area[a:b_, c:d] = True
    area |= (sil > 0) & (cv2.erode(sil, np.ones((9, 9), np.uint8)) == 0)
    gun = ((sil > 0) & ~((vb > 105) & (sd > 14) & area)).astype(np.uint8) * 255
    gun = cv2.morphologyEx(gun, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    # всё, что не оружие, — цветом ближайшего пикселя оружия (края не цепляют асфальт)
    _, lab = cv2.distanceTransformWithLabels((gun == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(gun == 0)  # метки нулевых пикселей (оружия) → координаты
    zy, zx = np.nonzero(gun); idx = np.zeros(lab.max() + 1, np.int64)
    zl = lab[zy, zx]; idx[zl] = np.arange(len(zy))
    fill = photo.copy(); bgm = gun == 0
    k = idx[lab[bgm]]; fill[bgm] = photo[zy[k], zx[k]]
    s = TS / W
    tex = np.zeros((TS, TS, 4), np.uint8); tex[:atlas_bgra.shape[0], :atlas_bgra.shape[1]] = atlas_bgra
    ph_s = cv2.resize(fill, (TS, int(round(H * s))), interpolation=cv2.INTER_AREA)
    tex[PY:PY + ph_s.shape[0], :, :3] = ph_s[:TS - PY]; tex[PY:PY + ph_s.shape[0], :, 3] = 255
    sa = atlas_bgra.shape[1] / TS
    for b in bones:
        pm = b.get('poly_mesh')
        if not pm: continue
        M = mats[b['name']]; P = np.array(pm['positions']) @ M[:3, :3].T + M[:3, 3]
        N = np.array(pm['normals']) @ M[:3, :3].T; UV = np.array(pm['uvs'])
        new_uv = {}; polys = []
        def uid(u):
            k = (round(u[0], 5), round(u[1], 5))
            if k not in new_uv: new_uv[k] = len(new_uv)
            return new_uv[k]
        for poly in pm['polys']:
            n = N[[a[1] for a in poly]].mean(0); n /= (np.linalg.norm(n) + 1e-9)
            out = []
            for (pi, ni, ui) in poly:
                if abs(n[0]) > 0.45:
                    px, py = ph['proj'](P[pi, 2], P[pi, 1])
                else:                                                     # верх/низ/торцы: «разворачиваем» внутрь силуэта,
                    d = 0.15 + 0.5 * max(0.0, 1.0 - abs(P[pi, 0]))         # чем ближе к середине по x, тем глубже
                    px, py = ph['proj'](P[pi, 2] - n[2] * d, P[pi, 1] - n[1] * d)
                u = (np.clip(px, 0, W - 1) * s / TS, 1 - (PY + np.clip(py, 0, H - 1) * s) / TS)
                out.append([pi, ni, uid(u)])
            polys.append(out)
        pm['uvs'] = [list(k) for k in new_uv]; pm['polys'] = polys
    return geo, tex
