"""mk — набор для своих моделей оружия высокой детализации (без Blender).
Примитивы строят треугольники и сразу «развёртку» (карты): у каждой карты есть функция, которая по точке
развёртки даёт мировую точку, нормаль и расстояние до края. Карты раскладываются в атлас, атлас рисуется
процедурными материалами по мировым координатам (шум, потёртости кромок, грязь в низинах, царапины, надписи).
Результат — куски (P, N, UV, I) по костям, как у gltf_gun: gunkit кладёт их в poly_mesh."""
import math, numpy as np, cv2

# ------------------------------------------------------------------ сетка + карты
class Model:
    def __init__(s): s.parts = []          # (bone, mat, P, N, I, charts)
    def add(s, bone, mat, P, N, I, charts):
        s.parts.append({'bone': bone, 'mat': mat, 'P': np.asarray(P, float), 'N': np.asarray(N, float), 'I': np.asarray(I, int),
                        'charts': charts})

class Chart:
    """w, h — размер в единицах модели; uv — локальные координаты вершин (в единицах) для каждой вершины части;
    vidx — какие вершины части принадлежат карте; f(u, v) -> (pos[...,3], nrm[...,3], edge[...]) для сетки точек"""
    def __init__(s, w, h, vidx, uv, f, mat=None):
        s.w, s.h, s.vidx, s.uv, s.f, s.mat = max(w, 1e-3), max(h, 1e-3), np.asarray(vidx), np.asarray(uv, float), f, mat

def _nz(v): n = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.maximum(n, 1e-12)

# оси: точка задаётся как (a, b, c) в «локальной» системе примитива, ось вращения/выдавливания — c
AX = {'z': (0, 1, 2), 'x': (2, 1, 0), 'y': (0, 2, 1)}   # local (a,b,c) -> индексы мировых x,y,z
def _to_world(L, axis, ctr):
    ia, ib, ic = AX[axis]; W = np.zeros(L.shape)
    W[..., ia] = L[..., 0]; W[..., ib] = L[..., 1]; W[..., ic] = L[..., 2]
    return W + np.asarray(ctr, float)
def _vec_world(L, axis):
    return _to_world(L, axis, (0, 0, 0))

# ------------------------------------------------------------------ вращение профиля (цилиндры, кольца, ступенчатые детали)
def lathe(M, bone, mat, prof, axis='z', ctr=(0, 0, 0), n=32, a0=0.0, a1=2 * math.pi, closed=None):
    """prof — [(r, t)] по оси; ctr — точка оси (её координата вдоль оси прибавляется к t)"""
    prof = np.asarray(prof, float); m = len(prof)
    full = abs(a1 - a0 - 2 * math.pi) < 1e-6
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]; Lp = seg[-1]
    rmax = prof[:, 0].max()
    na = n + (0 if full else 1)
    angs = a0 + (a1 - a0) * np.arange(n + 1) / n
    # нормаль профиля (в плоскости r,t): перпендикуляр к касательной, наружу
    tg = np.gradient(prof, axis=0); nr = np.c_[tg[:, 1], -tg[:, 0]]; nr = _nz(nr)
    if (nr[:, 0] * (prof[:, 0] - prof[:, 0].mean())).sum() < 0 and prof[:, 0].min() > 1e-3: pass
    if np.mean(nr[:, 0]) < 0: nr = -nr
    P = []; N = []; UV = []
    for j, a in enumerate(angs):
        c, s_ = math.cos(a), math.sin(a)
        for i in range(m):
            r, t = prof[i]
            P.append([r * c, r * s_, t]); N.append([nr[i, 0] * c, nr[i, 0] * s_, nr[i, 1]]); UV.append([seg[i], (a - a0) * rmax])
    P = _to_world(np.array(P), axis, ctr); N = _nz(_vec_world(np.array(N), axis))
    I = []
    for j in range(n):
        for i in range(m - 1):
            a, b, c_, d = j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i
            I += [(a, b, c_), (a, c_, d)]
    I = _orient(P, N, np.array(I))
    def f(u, v, prof=prof, seg=seg):
        r = np.interp(u, seg, prof[:, 0]); t = np.interp(u, seg, prof[:, 1])
        nx = np.interp(u, seg, nr[:, 0]); ny = np.interp(u, seg, nr[:, 1])
        a = a0 + v / max(rmax, 1e-6)
        L = np.stack([r * np.cos(a), r * np.sin(a), t], -1); Ln = np.stack([nx * np.cos(a), nx * np.sin(a), ny], -1)
        # край: у торцов профиля и у резких изгибов профиля (кромки)
        sharp = _profile_edges(prof)
        e = np.full(u.shape, 9.0)
        for k in sharp: e = np.minimum(e, np.abs(u - seg[k]))
        if not full: e = np.minimum(e, np.minimum(v, (a1 - a0) * rmax - v))
        return _to_world(L, axis, ctr), _nz(_vec_world(Ln, axis)), e
    ch = Chart(Lp, (a1 - a0) * rmax, np.arange(len(P)), np.array(UV), f)
    M.add(bone, mat, P, N, I, [ch])

def _profile_edges(prof):
    out = [0, len(prof) - 1]
    for i in range(1, len(prof) - 1):
        d1 = prof[i] - prof[i - 1]; d2 = prof[i + 1] - prof[i]
        if np.linalg.norm(d1) < 1e-9 or np.linalg.norm(d2) < 1e-9: continue
        if np.dot(d1, d2) / np.linalg.norm(d1) / np.linalg.norm(d2) < 0.8: out.append(i)
    return out

def tube(M, bone, mat, r, t0, t1, axis='z', ctr=(0, 0, 0), n=32, bevel=0.05, ri=None):
    """цилиндр с фасками; ri — внутренний радиус (труба)"""
    b = min(bevel, r * 0.4, (t1 - t0) * 0.3)
    if ri is None:
        prof = [(0, t0), (r - b, t0), (r, t0 + b), (r, t1 - b), (r - b, t1), (0, t1)]
    else:
        prof = [(ri, t0), (r - b, t0), (r, t0 + b), (r, t1 - b), (r - b, t1), (ri, t1)]
    lathe(M, bone, mat, prof, axis, ctr, n)

def ring(M, bone, mat, R, r, t, axis='z', ctr=(0, 0, 0), n=32, m=10):
    """тор (обмотка, кольцо)"""
    prof = [(R + r * math.cos(a), t + r * math.sin(a)) for a in np.linspace(-math.pi, math.pi, m + 1)]
    lathe(M, bone, mat, prof, axis, ctr, n)

# ------------------------------------------------------------------ выдавливание контура со скруглёнными кромками
def _fillet(poly, r, k=4):
    """скруглить углы многоугольника радиусом r"""
    P = np.asarray(poly, float); out = []
    n = len(P)
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        u1, u2 = _nz(a - b), _nz(c - b)
        ang = math.acos(np.clip(np.dot(u1, u2), -1, 1))
        if r <= 0 or ang > math.pi - 0.05: out.append(b); continue
        d = min(r / math.tan(ang / 2), np.linalg.norm(a - b) * 0.45, np.linalg.norm(c - b) * 0.45)
        p1, p2 = b + u1 * d, b + u2 * d
        for t in np.linspace(0, 1, k + 1):           # квадратичная Безье — достаточно гладко
            out.append((1 - t) ** 2 * p1 + 2 * (1 - t) * t * b + t * t * p2)
    return np.array(out)

def _earclip(P):
    idx = list(range(len(P))); tris = []
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    g = 0
    while len(idx) > 3 and g < 100000:
        g += 1; n = len(idx); ok = False
        for i in range(n):
            ia, ib, ic = idx[i - 1], idx[i], idx[(i + 1) % n]
            A, B, C = P[ia], P[ib], P[ic]
            if cr(A, B, C) <= 1e-12: continue
            if any(cr(A, B, P[j]) >= 0 and cr(B, C, P[j]) >= 0 and cr(C, A, P[j]) >= 0 for j in idx if j not in (ia, ib, ic)): continue
            tris.append((ia, ib, ic)); idx.pop(i); ok = True; break
        if not ok: tris.append((idx[-1], idx[0], idx[1])); idx.pop(0)
    if len(idx) == 3: tris.append(tuple(idx))
    return tris

def plate(M, bone, mat, poly, c0, c1, axis='x', fillet=0.0, bevel=0.08, steps=3):
    """контур poly в плоскости (a, b) выдавлен по оси c от c0 до c1. axis='x': poly в (z, y); 'y': (x, z); 'z': (x, y)"""
    perm = {'x': (2, 1, 0), 'y': (0, 2, 1), 'z': (0, 1, 2)}[axis]
    Q = _fillet(poly, fillet) if fillet > 0 else np.asarray(poly, float)
    area = 0.5 * np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1])
    if area < 0: Q = Q[::-1]
    b = max(0.0, min(bevel, (c1 - c0) * 0.45))
    n = len(Q); E = np.roll(Q, -1, 0) - Q; En = _nz(np.c_[E[:, 1], -E[:, 0]])
    Vn = _nz(En + np.roll(En, 1, 0)); mit = 1 / np.clip((Vn * En).sum(1), 0.5, 1)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([Q, Q[:1]]), axis=0), axis=1))]; per = seg[-1]
    def W(a, bb, c):
        X = np.zeros(np.broadcast(a, bb, c).shape + (3,))
        X[..., perm[0]] = a; X[..., perm[1]] = bb; X[..., perm[2]] = c; return X
    # кольца стенки: от кромки c1 (через фаску) к c0
    rings = []
    K = steps
    for k in range(K + 1):           # верхняя фаска: φ от 90° (на крышке) до 0° (на стенке)
        f = math.pi / 2 * (1 - k / K); rings.append((b * (1 - math.cos(f)), c1 - b + b * math.sin(f), math.sin(f), math.cos(f)))
    for k in range(K + 1):
        f = math.pi / 2 * k / K; rings.append((b * (1 - math.cos(f)), c0 + b - b * math.sin(f), -math.sin(f), math.cos(f)))
    vs = [0.0]
    for i in range(1, len(rings)):
        vs.append(vs[-1] + math.hypot(rings[i][0] - rings[i - 1][0], rings[i][1] - rings[i - 1][1]))
    Hw = vs[-1]
    P = []; N = []; UV = []
    for (ins, c, nc, nw), v in zip(rings, vs):
        Qi = Q - Vn * (ins * mit)[:, None]
        for i in range(n + 1):
            j = i % n
            P.append(W(Qi[j, 0], Qi[j, 1], c)); N.append(W(Vn[j, 0] * nw, Vn[j, 1] * nw, nc)); UV.append([seg[i], v])
    P = np.array(P); N = _nz(np.array(N)); nw_ = n + 1
    I = []
    for r in range(len(rings) - 1):
        for i in range(n):
            a, b_, c_, d = r * nw_ + i, r * nw_ + i + 1, (r + 1) * nw_ + i + 1, (r + 1) * nw_ + i
            I += [(a, b_, c_), (a, c_, d)]
    def f_wall(u, v):
        x = np.interp(u, seg, np.r_[Q[:, 0], Q[0, 0]]); y = np.interp(u, seg, np.r_[Q[:, 1], Q[0, 1]])
        nx = np.interp(u, seg, np.r_[Vn[:, 0], Vn[0, 0]]); ny = np.interp(u, seg, np.r_[Vn[:, 1], Vn[0, 1]])
        ins = np.interp(v, vs, [r[0] for r in rings]); c = np.interp(v, vs, [r[1] for r in rings])
        nc = np.interp(v, vs, [r[2] for r in rings]); nw = np.interp(v, vs, [r[3] for r in rings])
        pos = W(x - nx * ins, y - ny * ins, c); nrm = _nz(W(nx * nw, ny * nw, nc))
        e = np.minimum(np.abs(v - vs[K]), np.abs(v - vs[K + 1]))           # кромки — места фасок
        cor = np.full(u.shape, 9.0)
        for k in range(n):
            d1, d2 = En[k - 1], En[k]
            if np.dot(d1, d2) < 0.85: cor = np.minimum(cor, np.abs(u - seg[k]))
        return pos, nrm, np.minimum(e, cor)
    charts = [Chart(per, Hw, np.arange(len(P)), np.array(UV), f_wall)]
    lo, hi = Q.min(0), Q.max(0)
    for side, c, sg in ((0, c1, 1), (1, c0, -1)):
        Qi = Q - Vn * (b * mit)[:, None]; base = len(P)
        cap = [W(q[0], q[1], c) for q in Qi]; P = np.vstack([P, cap]); N = np.vstack([N, [W(0, 0, sg)] * n])
        uv = (Qi - lo); UV = None
        tris = _earclip(Qi)
        I += [(base + a, base + b_, base + c_) for a, b_, c_ in tris]
        def f_cap(u, v, c=c, sg=sg, Qi=Qi):
            pos = W(lo[0] + u, lo[1] + v, np.full(u.shape, c)); nrm = np.broadcast_to(W(0, 0, sg), pos.shape).copy()
            return pos, nrm, None          # край считаем по растру контура
        ch = Chart(hi[0] - lo[0], hi[1] - lo[1], np.arange(base, base + n), uv, f_cap); ch.poly = Q - lo
        charts.append(ch)
    I = _orient(P, N, np.array(I))
    M.add(bone, mat, P, N, I, charts)

def box(M, bone, mat, x0, x1, y0, y1, z0, z1, r=0.06, axis='x'):
    """брусок со скруглёнными кромками"""
    if axis == 'x': plate(M, bone, mat, [(z0, y0), (z1, y0), (z1, y1), (z0, y1)], x0, x1, 'x', fillet=r, bevel=r)
    elif axis == 'y': plate(M, bone, mat, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1, 'y', fillet=r, bevel=r)
    else: plate(M, bone, mat, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, 'z', fillet=r, bevel=r)

# ------------------------------------------------------------------ трубка по кривой (кабели, трубки)
def sweep(M, bone, mat, path, r, n=12, steps=None):
    Pp = np.asarray(path, float)
    if steps:                             # сгладить Катмулл-Ромом
        Q = np.vstack([Pp[0] * 2 - Pp[1], Pp, Pp[-1] * 2 - Pp[-2]]); out = []
        for i in range(1, len(Q) - 2):
            for t in np.linspace(0, 1, steps, endpoint=False):
                p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
                out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
        out.append(Pp[-1]); Pp = np.array(out)
    T = _nz(np.gradient(Pp, axis=0))
    up = np.array([0, 1, 0.]) if abs(T[0, 1]) < 0.9 else np.array([1, 0, 0.])
    B1 = []; B2 = []; u = _nz(np.cross(T[0], up))
    for t in T:                            # перенос рамки
        u = _nz(u - t * np.dot(u, t)); B1.append(u); B2.append(np.cross(t, u))
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pp, axis=0), axis=1))]
    P = []; N = []; UV = []
    for i, p in enumerate(Pp):
        for j in range(n + 1):
            a = 2 * math.pi * j / n; d = B1[i] * math.cos(a) + B2[i] * math.sin(a)
            P.append(p + d * r); N.append(d); UV.append([seg[i], a * r])
    I = []
    for i in range(len(Pp) - 1):
        for j in range(n):
            a, b, c, d = i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j
            I += [(a, b, c), (a, c, d)]
    P = np.array(P); N = np.array(N)
    B1 = np.array(B1); B2 = np.array(B2)
    def f(u, v):
        x = np.stack([np.interp(u, seg, Pp[:, k]) for k in range(3)], -1)
        b1 = _nz(np.stack([np.interp(u, seg, B1[:, k]) for k in range(3)], -1)); b2 = _nz(np.stack([np.interp(u, seg, B2[:, k]) for k in range(3)], -1))
        a = (v / r)[..., None]; d = b1 * np.cos(a) + b2 * np.sin(a)
        return x + d * r, d, np.minimum(u, seg[-1] - u)
    M.add(bone, mat, P, N, _orient(P, N, np.array(I)), [Chart(seg[-1], 2 * math.pi * r, np.arange(len(P)), np.array(UV), f)])

def _orient(P, N, I):
    """повернуть треугольники лицом по нормалям"""
    a, b, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]
    cr = np.cross(b - a, c - a); flip = (cr * (N[I[:, 0]] + N[I[:, 1]] + N[I[:, 2]])).sum(1) < 0
    I = I.copy(); I[flip] = I[flip][:, ::-1]; return I

# ------------------------------------------------------------------ шум
def _hash3(ix, iy, iz, seed):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791) ^ (seed * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177; h = h ^ (h >> 16)
    return (h & 0xFFFF).astype(np.float32) / 65535.0
def vnoise(p, freq, seed=0):
    q = p * freq; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * _hash3(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
    return out
def fbm(p, freq, oct=4, seed=0):
    s = 0; a = 0.5; t = 0
    for k in range(oct): s = s + a * vnoise(p, freq * 2 ** k, seed + k); t += a; a *= 0.5
    return s / t

# ------------------------------------------------------------------ материалы
MATS = {   # base (BGR), шум, потёртость до металла, металл под краской (BGR)
    'paint':   dict(base=(52, 56, 50), var=10, wear=0.9, metal=(150, 150, 152), grime=1.0),      # оливково-серая армейская краска
    'paint2':  dict(base=(40, 46, 52), var=8, wear=0.9, metal=(150, 150, 152), grime=1.0),       # тёмная краска
    'steel':   dict(base=(78, 78, 80), var=12, wear=0.5, metal=(165, 165, 168), grime=0.8),      # воронёная сталь
    'bare':    dict(base=(128, 128, 132), var=16, wear=0.2, metal=(185, 185, 190), grime=0.6),   # светлый металл
    'poly':    dict(base=(34, 34, 36), var=6, wear=0.4, metal=(70, 70, 72), grime=0.6, stipple=1),
    'rubber':  dict(base=(26, 26, 27), var=4, wear=0.0, metal=(40, 40, 40), grime=0.4),
    'copper':  dict(base=(60, 105, 175), var=14, wear=0.3, metal=(110, 170, 225), grime=0.7, wind=1),  # медная обмотка
    'brass':   dict(base=(60, 140, 170), var=10, wear=0.3, metal=(120, 190, 215), grime=0.6),
    'glass':   dict(base=(70, 50, 35), var=6, wear=0.0, metal=(90, 70, 50), grime=0.0),
    'glow':    dict(base=(255, 230, 120), var=6, wear=0.0, metal=(255, 240, 160), grime=0.0),    # светящиеся ячейки (голубые)
    'ceramic': dict(base=(200, 208, 212), var=10, wear=0.0, metal=(200, 208, 212), grime=0.9),   # изоляторы
    'cable':   dict(base=(30, 30, 32), var=5, wear=0.2, metal=(60, 60, 62), grime=0.5),
    'cable_r': dict(base=(30, 40, 120), var=6, wear=0.2, metal=(60, 70, 150), grime=0.5),
    'wood':    dict(base=(40, 70, 105), var=14, wear=0.4, metal=(70, 105, 140), grime=0.8, grain=1),
}

def shade(mat, pos, nrm, edge, rng):
    m = MATS[mat]; H = pos.shape[:-1]
    col = np.broadcast_to(np.array(m['base'], np.float32), H + (3,)).astype(np.float32).copy()
    n1 = fbm(pos, 0.35, 4, 1) - 0.5; n2 = fbm(pos, 2.5, 3, 2) - 0.5
    col += (n1 * m['var'] * 2 + n2 * m['var'])[..., None]
    if m.get('stipple'): col += ((vnoise(pos, 22, 9) - 0.5) * 14)[..., None]
    if m.get('wind'):                                         # витки проволоки вдоль оси z
        w = np.sin(pos[..., 2] * 2 * math.pi * 9.0); col *= (0.82 + 0.18 * (w * 0.5 + 0.5))[..., None]
    if m.get('grain'):
        g = np.sin((pos[..., 2] * 1.3 + fbm(pos, 0.8, 3, 7) * 6) * 9); col *= (0.85 + 0.15 * g)[..., None]
    # царапины: тонкие штрихи двух направлений пятнами, до металла
    if m['wear'] > 0.25:
        p2 = pos * 9.0; nz = fbm(pos, 1.1, 2, 11)
        s1 = np.abs(np.sin(p2[..., 0] * 1.7 + p2[..., 2] * 3.1 + p2[..., 1] * 0.7 + nz * 9))
        s2 = np.abs(np.sin(p2[..., 2] * 2.3 - p2[..., 1] * 2.9 + nz * 7 + 1.3))
        sc = (np.clip((0.035 - s1) / 0.035, 0, 1) + np.clip((0.03 - s2) / 0.03, 0, 1)) * np.clip((fbm(pos, 0.9, 3, 12) - 0.55) * 5, 0, 1)
        sc = np.clip(sc, 0, 1) * m['wear'] * 0.75
        col = col * (1 - sc[..., None]) + np.array(m['metal'], np.float32) * sc[..., None]
    # потёртость кромок до металла
    if edge is not None and m['wear'] > 0:
        e = np.clip(1 - edge / 0.09, 0, 1) * np.clip((fbm(pos, 3.0, 3, 4) - 0.35) * 3, 0, 1) * m['wear']
        col = col * (1 - e[..., None]) + np.array(m['metal'], np.float32) * e[..., None]
    # сколы краски вдали от кромок
    if m['wear'] >= 0.8:
        ch = np.clip((fbm(pos, 1.6, 4, 5) - 0.68) * 8, 0, 1)
        col = col * (1 - ch[..., None]) + np.array(m['metal'], np.float32) * 0.8 * ch[..., None]
    # грязь: снизу и в низинах
    g = np.clip(-nrm[..., 1], 0, 1) * 0.25 + np.clip((fbm(pos, 0.6, 3, 6) - 0.55) * 2, 0, 1) * 0.3
    col *= (1 - g * m['grime'])[..., None]
    if edge is not None: col *= (0.88 + 0.12 * np.clip(edge / 0.05, 0, 1))[..., None]   # тонкая тень у кромки
    return col

# ------------------------------------------------------------------ раскладка и рисование атласа
def bake(M, S=2048, pad=3, decals=()):
    charts = [(pi, ci) for pi, p in enumerate(M.parts) for ci in range(len(p['charts']))]
    area = sum(M.parts[pi]['charts'][ci].w * M.parts[pi]['charts'][ci].h for pi, ci in charts)
    D = math.sqrt(S * S * 0.62 / area)
    while True:                                                   # полки
        order = sorted(charts, key=lambda k: -M.parts[k[0]]['charts'][k[1]].h)
        x = y = rowh = 0; place = {}; ok = True
        for k in order:
            c = M.parts[k[0]]['charts'][k[1]]
            w, h = int(math.ceil(c.w * D)) + 2 * pad, int(math.ceil(c.h * D)) + 2 * pad
            if w > S: D *= 0.95; ok = False; break
            if x + w > S: x = 0; y += rowh; rowh = 0
            place[k] = (x, y, w, h); x += w; rowh = max(rowh, h)
        if ok and y + rowh <= S: break
        D *= 0.95
    tex = np.zeros((S, S, 3), np.float32); rng = np.random.default_rng(3)
    for (pi, ci), (x0, y0, w, h) in place.items():
        p = M.parts[pi]; c = p['charts'][ci]
        # UV вершин
        UV = np.zeros((len(p['P']), 2)) if 'UV' not in p else p['UV']
        UV[c.vidx, 0] = (x0 + pad + c.uv[:, 0] * D) / S; UV[c.vidx, 1] = (y0 + pad + c.uv[:, 1] * D) / S
        p['UV'] = UV
        # рисование: сетка точек карты (с полями)
        uu, vv = np.meshgrid((np.arange(w) - pad + 0.5) / D, (np.arange(h) - pad + 0.5) / D)
        uu = np.clip(uu, 0, c.w); vv = np.clip(vv, 0, c.h)
        pos, nrm, edge = c.f(uu, vv)
        if edge is None:                                           # торец: расстояние до контура
            m = np.zeros((h, w), np.uint8)
            cv2.fillPoly(m, [np.round((c.poly * D + pad) * 4).astype(np.int32)], 255, shift=2)
            edge = cv2.distanceTransform(m, cv2.DIST_L2, 3) / D
        col = shade(c.mat or p['mat'], pos, nrm, edge, rng)
        for dcl in decals: col = dcl(pos, nrm, col)
        tex[y0:y0 + h, x0:x0 + w] = col
    return np.clip(tex, 0, 255).astype(np.uint8), D

def chunks(M):
    """{кость: [(P, N, UV, I)]} — UV снизу вверх как ждёт gltf_gun.poly_mesh (он сам переворачивает v)"""
    out = {}
    for p in M.parts:
        out.setdefault(p['bone'], []).append((p['P'], p['N'], p['UV'], p['I']))
    return out

def text_decal(text, at, size, axis_side=+1, col=(200, 200, 200), plane='x'):
    """надпись на боку (+x или −x): at=(z, y) левый нижний угол, size — высота букв в единицах"""
    from PIL import Image, ImageDraw, ImageFont
    fnt = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf', 52)
    im = Image.new('L', (64 * max(1, len(text)), 64), 0); ImageDraw.Draw(im).text((2, 2), text, fill=255, font=fnt)
    img = np.array(im)
    xs = np.nonzero(img.max(0))[0]; img = img[:, :xs.max() + 4] if len(xs) else img
    k = size / 50.0; Wd = img.shape[1] * k
    def f(pos, nrm, colr):
        sel = (nrm[..., 0] * axis_side > 0.7)
        z = pos[..., 2]; y = pos[..., 1]
        u = (at[0] - z) / Wd if axis_side > 0 else (z - at[0]) / Wd
        v = 1 - (y - at[1]) / (64 * k)
        ins = sel & (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
        if ins.any():
            iu = np.clip((u[ins] * img.shape[1]).astype(int), 0, img.shape[1] - 1); iv = np.clip((v[ins] * 64).astype(int), 0, 63)
            a = (img[iv, iu] / 255.0)[:, None]
            colr[ins] = colr[ins] * (1 - a * 0.85) + np.array(col, np.float32) * a * 0.85
        return colr
    return f


def image_decal(img, at, size, axis_side=+1, opacity=0.95):
    """картинка BGRA на боку (+x/−x): at=(z, y) левый нижний угол, size — высота в единицах"""
    img = img.astype(np.float32); h, w = img.shape[:2]; k = size / h; Wd = w * k
    def f(pos, nrm, colr):
        sel = (nrm[..., 0] * axis_side > 0.7); z = pos[..., 2]; y = pos[..., 1]
        u = (at[0] - z) / Wd if axis_side > 0 else (z - at[0]) / Wd
        v = 1 - (y - at[1]) / size
        ins = sel & (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
        if ins.any():
            iu = np.clip((u[ins] * w).astype(int), 0, w - 1); iv = np.clip((v[ins] * h).astype(int), 0, h - 1)
            px = img[iv, iu]; a = (px[:, 3:] / 255.0) * opacity
            colr[ins] = colr[ins] * (1 - a) + px[:, :3] * a
        return colr
    return f

def hazard_sign(px=128):
    """знак «Опасность поражения электрическим током»: жёлтый треугольник, чёрная кайма и молния (BGRA)"""
    from PIL import Image, ImageDraw
    im = Image.new('RGBA', (px, px), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    tri = [(px * 0.5, px * 0.06), (px * 0.96, px * 0.9), (px * 0.04, px * 0.9)]
    d.polygon(tri, fill=(20, 20, 20, 255))
    m = px * 0.085; tri2 = [(px * 0.5, px * 0.06 + m * 1.9), (px * 0.96 - m * 1.6, px * 0.9 - m), (px * 0.04 + m * 1.6, px * 0.9 - m)]
    d.polygon(tri2, fill=(245, 200, 30, 255))
    bolt = [(0.56, 0.30), (0.40, 0.60), (0.50, 0.60), (0.42, 0.82), (0.62, 0.50), (0.52, 0.50), (0.60, 0.30)]
    d.polygon([(x * px, y * px) for x, y in bolt], fill=(20, 20, 20, 255))
    a = np.array(im); return np.dstack([a[:, :, 2], a[:, :, 1], a[:, :, 0], a[:, :, 3]])

def lightning(M, bone, mat, a, b, r=0.035, seg=10, jit=0.25, seed=0, n=6):
    """ломаная «молния» от точки a к b"""
    rng = np.random.default_rng(seed); a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = np.linalg.norm(d); t = d / L
    o1 = np.cross(t, [0, 1, 0]) if abs(t[1]) < 0.9 else np.cross(t, [1, 0, 0]); o1 /= np.linalg.norm(o1); o2 = np.cross(t, o1)
    pts = [a]
    for i in range(1, seg):
        k = i / seg; j = jit * math.sin(math.pi * k)
        pts.append(a + d * k + o1 * rng.uniform(-j, j) + o2 * rng.uniform(-j, j))
    pts.append(b); sweep(M, bone, mat, pts, r, n=n)
