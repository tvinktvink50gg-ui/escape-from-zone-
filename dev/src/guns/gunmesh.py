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
import numpy as np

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
            (cylinder if p['type'] == 'cyl' else rprism)(m, p, REG)
        b.pop('cubes', None)
        if m.Q: b['poly_mesh'] = m.json(); total += len(m.Q)
    for b in bones:
        for c in b.get('cubes', []): c.pop('_prim', None)
    return geo, total
