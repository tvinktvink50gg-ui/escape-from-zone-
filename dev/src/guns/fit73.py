"""Правки 0.73: python3 fit73.py <пак 0.73> aks74u <пак 0.65> <пак 0.71>  — один раз.
АКС-74У: детали, утопленные старым переносом (кронштейн крышки, целик, накладка), подняты на место; линию прицела держит мушка — она выше на 0,37"""
import sys, os, shutil, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import packpatch as pp
BN = lambda geo: {b['name']: b for b in geo['minecraft:geometry'][0]['bones']}
def skeleton(pack, old, g, keep=()):
    """кости и их места — из пака old, сетки — из pack"""
    new = BN(pp.load(pack, g)); geo = pp.load(old, g)
    for b in geo['minecraft:geometry'][0]['bones']:
        b.pop('poly_mesh', None)
        if new.get(b['name'], {}).get('poly_mesh'): b['poly_mesh'] = new[b['name']]['poly_mesh']
    pp.save(pack, g, geo); return geo
def aks74u(pack, p65, p71):
    import addparts as ap, unsink, uplift as U, fit69
    ap.base(pack, p65, 'aks74u'); unsink.run(pack, 'aks74u'); geo = pp.load(pack, 'aks74u'); pm = BN(geo)['lower']['poly_mesh']; P = np.array(pm['positions'], float)
    s = (P[:, 2] < -13.1) & (P[:, 1] > 9.93); P[s, 1] += .37 * np.clip((P[s, 1] - 9.93) / .3, 0, 1)
    n = (abs(P[:, 0]) < .045) & (abs(P[:, 2] + 2.458) < .08); a = n & (abs(P[:, 1] - 10.808) < .004); P[a, 1] = 10.70; P[a, 0] *= 2.1; a = n & (abs(P[:, 1] - 10.846) < .004); P[a, 1] = 10.80; P[a, 0] *= 1.6; P[n & (abs(P[:, 1] - 10.877) < .004), 0] *= 1.6          # прорезь целика шире и глубже
    pm['positions'] = P.round(5).tolist(); pp.save(pack, 'aks74u', geo); print('мушка: точек', s.sum())
    ap.paint(pack, 'aks74u', 0); fit69.aks74u(pack); skeleton(pack, p71, 'aks74u'); geo = pp.load(pack, 'aks74u'); BN(geo)['iron_view']['pivot'][1] = 10.87; pp.save(pack, 'aks74u', geo)

# ---------- L85A1: угловатая модель → скруглённая, своё дуло, затвор за окнами, одна краска на материал ----------
def tris_of(pm, sel=None):
    P = np.array(pm['positions'], float); q = np.array(pm['polys'])[:, :, 0]; q = q if sel is None else q[sel]; T = np.concatenate([P[q[:, [0, 1, 2]]], P[q[q[:, 3] != q[:, 2]][:, [0, 2, 3]]]]); return T[np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-9]
def rounded(T, r, h=.03, lim=.015, err=.008, keep=.07, frac=.6):
    """скруглить; чего в новой сетке не оказалось (тонкие пластины) — вернуть из исходной"""
    import rounder as ro; from scipy.spatial import cKDTree
    S = ro.shell(T, lim); R = ro.soft(S, r, h, err); rng = np.random.default_rng(1)
    def pts(X, n):
        a = np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1); k = rng.choice(len(X), n, p=a / a.sum()); u, v = rng.random((2, n)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]; return X[k, 0] + (X[k, 1] - X[k, 0]) * u[:, None] + (X[k, 2] - X[k, 0]) * v[:, None], k
    p, _ = pts(R, 80000); tr = cKDTree(p); q, k = pts(S, 60000); d, _ = tr.query(q, workers=-1); far = np.bincount(k, d > (keep or 9), len(S)) / np.maximum(np.bincount(k, minlength=len(S)), 1); lost = S[far > frac] if keep else S[:0]; print('  кусок', len(S), '->', len(R), 'возвращено', len(lost)); return np.concatenate([R, lost]) if len(lost) else R
def flat(parts, mats):
    """[(треугольники, материал)] → poly_mesh, где развёртка — номер материала (клетка 8×8 картинки 64×64)"""
    pos, uv, pol = [], [], []; k = 0
    for i, (T, m) in enumerate(parts):
        T = np.asarray(T, float) + [7e-4 * (i % 9), 3e-4 * (i // 9), 0]; j = mats.index(m); pos.append(T.reshape(-1, 3)); uv.append([(j % 8 + .5) / 8, 1 - (j // 8 + .5) / 8]); a = np.arange(len(T) * 3).reshape(-1, 3) + k; k += len(T) * 3; pol += [[[int(x), 0, i], [int(y), 0, i], [int(z), 0, i], [int(z), 0, i]] for x, y, z in a]
    return dict(normalized_uvs=True, positions=np.concatenate(pos).round(5).tolist(), normals=[[0, 1, 0]], uvs=uv, polys=pol)
def repaint(pack, g, mats, room=0, decal=None):
    """краска по номерам материалов из flat()"""
    import uplift as U, cv2
    im = np.zeros((64, 64, 3), np.uint8)
    for j in range(len(mats)): im[j // 8 * 8:j // 8 * 8 + 8, j % 8 * 8:j % 8 * 8 + 8] = 8 + j * 12
    cv2.imwrite(f'{pack}/assets/zone/textures/gun/uv/{g}.png', im); U.SECOND.add(g); U.WHOLE.add(g); U.DETK[g] = 0; U.MARKS.discard(g); U.rules = lambda g_, b, c, L, X: np.array(mats, object)[np.clip(np.round((c[:, 0] - 8) / 12).astype(int), 0, len(mats) - 1)]; sh, pt = U.shelves, U.paint
    def paint(g_, R, tx, old, W, H, names): out = pt(g_, R, tx, old, W, H, names); return decal(out, R, tx, W, H) if decal else out
    import backs; backs.run(pack, g, True); U.shelves = lambda w, h, W, H: sh(w, h, W, H - room); U.paint = paint; U.run(pack, g); U.shelves, U.paint = sh, pt
def stamp(items, dens=60):
    """надписи и точки сварки: (сторона ±1, z, y, высота, текст) | (сторона, z, y, r) — проекция на бок пушки; в игре модель зеркальна по x"""
    import cv2
    def f(out, R, tx, W, H):
        o = out.reshape(-1, 3).astype(np.float32); x, y, z, nx = R[:, 1], R[:, 2], R[:, 3], R[:, 4]
        for it in items:
            sd, z0, y0 = it[:3]; s = (nx * sd > .8) & (x * sd > 0)
            if len(it) == 4:
                r = np.hypot(z - z0, y - y0) / it[3]; k = s & (r < 1.25); q = r[k]; o[tx[k]] *= (1 + .16 * np.exp(-(q / .5) ** 2) - .42 * np.exp(-((q - .95) / .16) ** 2))[:, None]; continue
            hgt, txt = it[3:5]; font = cv2.FONT_HERSHEY_SIMPLEX; (w, h_), b = cv2.getTextSize(txt, font, 2, 5); im = np.zeros((h_ + b + 16, w + 16), np.uint8); cv2.putText(im, txt, (8, h_ + 8), font, 2, 255, 5, cv2.LINE_AA); k_ = h_ / hgt
            u = (z - z0) * k_ * (-1 if sd > 0 else 1); u = im.shape[1] / 2 - u; v = im.shape[0] / 2 - (y - y0) * k_; k = s & (u > 0) & (u < im.shape[1] - 1) & (v > 0) & (v < im.shape[0] - 1)
            a = cv2.remap(cv2.GaussianBlur(im, (0, 0), 1.2), u[k].astype(np.float32)[:, None], v[k].astype(np.float32)[:, None], cv2.INTER_LINEAR)[:, 0] / 255.; o[tx[k]] = o[tx[k]] * (1 - .55 * a)[:, None]; print('  надпись', txt, int(k.sum()))
        return np.clip(o, 0, 255).astype(np.uint8).reshape(H, W, 3)
    return f
def l85a1(pack, p64, p71):
    import addparts as ap, fit69, scopekit as sk, cv2; from scipy.spatial import cKDTree
    ap.base(pack, p64, 'l85a1'); fit69.l85a1(pack); geo = pp.load(pack, 'l85a1'); B = BN(geo); tex = cv2.imread(f'{p64}/assets/zone/textures/gun/uv/l85a1.png'); mats = ['dark', 'green', 'steel', 'bright', 'poly', 'rubber']; S = 1 / 20.5
    def green(pm):                                                     # цвет старой краски в точке: где был зелёный пластик
        P = np.array(pm['positions'], float); U = np.array(pm['uvs'], float); q = np.array(pm['polys'])[:, :3]; c = P[q[..., 0]].mean(1); u = U[q[..., 2]].mean(1); px = tex[np.clip(((1 - u[:, 1]) * tex.shape[0]).astype(int), 0, tex.shape[0] - 1), np.clip((u[:, 0] * tex.shape[1]).astype(int), 0, tex.shape[1] - 1)].astype(int); return cKDTree(c), (px[:, 1] - px[:, 0] > 9) & (px.max(1) > 45)
    out = {}
    for n, b in B.items():
        pm = b.get('poly_mesh')
        if not pm or not pm['polys']: continue
        P, k = ap.parts_of(pm); tr, gr = green(pm); L = []
        for i in np.unique(k):
            s = k == i; T = tris_of(pm, s); lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0); e = hi - lo; big = e.max() > .5
            if n == 'lower' and hi[2] < -13.3 and lo[2] < -17: continue                          # гранёный пламегаситель — вместо него свой
            iD = lambda z0, y0: abs(lo[2] - z0) < .15 and abs(lo[1] - y0) < .15
            if n == 'grip': T = rounded(T, .10)
            elif n == 'stock_default': T = rounded(T, .07)
            elif n == 'lower' and iD(-10.59, 6.2): T = rounded(T, .06, keep=0)                    # цевьё
            elif n == 'lower' and iD(-5.98, 8.36):                                                    # накладка: пластик скруглить, стальные петли — как были
                g = gr[tr.query(T.mean(1))[1]]; L += [(rounded(T[g], .045, keep=0), 'green'), (T[~g], 'steel')]; continue
            elif n == 'lower' and iD(4.07, 9.62): T = rounded(T, .028, .02, err=.005, keep=.045, frac=.3)      # ручка с целиком
            elif n == 'lower' and iD(-6.95, 10.0): T = rounded(T, .028, .02, err=.004)            # мушка
            j = tr.query(T.mean(1))[1]; g = gr[j]
            if n == 'mag_standard': g[:] = False
            if n == 'lower' and (e.max() < 3 or hi[0] < -.8) and lo[2] > 0: g[:] = False             # крышка окна и рычажки — металл, а не пластик
            if n == 'lower': c = T.mean(1); g = g & ((c[:, 2] < 1.2) | (c[:, 1] > 8.25))
            if n == 'bolt': L.append((rounded(T, .03, .02), 'bright')); continue
            for v, m in ((True, 'green'), (False, 'dark' if n in ('mag_standard',) else 'steel')):
                if (g == v).any(): L.append((T[g == v], m))
        out[n] = L
    y = 8.215; tube = lambda *a, **q: np.asarray(sk.lathe(*a, **q)); R = lambda pr: tube([(z, r) for z, r in pr], 40) + [0, y, 0]
    out['lower'] += [(R([(-9.0, 0), (-9.0, .40), (-13.55, .40), (-13.60, .44), (-15.08, .44), (-15.08, 0)]), 'steel'), (R([(-11.55, .3), (-11.55, .47), (-11.60, .52), (-12.05, .52), (-12.10, .47), (-12.10, .3)]), 'steel'), (R([(-13.35, .3), (-13.35, .50), (-13.40, .55), (-13.72, .55), (-13.77, .50), (-13.77, .3)]), 'steel'),
                     (R([(-7.2, 0), (-7.2, .27), (.9, .27), (.9, 0)]) + [0, 1.02, 0], 'steel')]                      # газовый цилиндр под накладкой
    out['lower'].append((np.asarray(ap.extr([(-.62, 8.12), (.62, 8.12), (.62, 9.2), (.45, 9.42), (-.45, 9.42), (-.62, 9.2)], .4, 19.2, .04)), 'dark'))       # затворная рама и направляющие: окна больше не сквозные
    for n, L in out.items(): B[n]['poly_mesh'] = flat(L, mats)
    pp.save(pack, 'l85a1', geo); weld = [(sd, z, 7.52, .07) for sd in (1, -1) for z in np.arange(1.6, 9.2, .95)]
    repaint(pack, 'l85a1', mats, decal=stamp(weld + [(1, 4.6, 8.62, .26, 'L85A1  5.56 mm'), (1, 4.6, 8.24, .19, 'UE 86 A 041726')])); skeleton(pack, p71, 'l85a1')

# ---------- АК-74М и «Сайга»: исходников нет, опущенное найдено по соосности (ствол — с кольцами, ось рычага — с меткой на колодке) ----------
def grab(pm, *box):
    """номера точек кусков, целиком лежащих в коробках (x0, y0, z0, x1, y1, z1)"""
    import addparts as ap
    P, k = ap.parts_of(pm); q = np.array(pm['polys'])[:, :, 0]; out = []
    for i in np.unique(k):
        v = np.unique(q[k == i]); lo, hi = P[v].min(0), P[v].max(0)
        if any((lo >= np.array(b[:3])).all() and (hi <= np.array(b[3:])).all() for b in box): out.append(v)
    return out
def raise_(pack, g, moves):
    """[(подъём, коробка, коробка…)]"""
    geo = pp.load(pack, g); pm = BN(geo)['lower']['poly_mesh']; P = np.array(pm['positions'], float); D = np.zeros(len(P))
    for dy, *box in moves:
        for b in box:
            v = grab(pm, b); assert v, (g, b); D[np.concatenate(v)] = dy
    P[:, 1] += D; pm['positions'] = P.round(5).tolist(); print(g, 'поднято точек', int((D > 0).sum())); pp.save(pack, g, geo)
E_ = lambda *b, e=.02: tuple(v - e for v in b[:3]) + tuple(v + e for v in b[3:])
def ak74m(pack, p65, p71):
    """ствол, поршень и колодка прицела с планкой были ниже на 0,63 (13 мм), газовая трубка — на 0,19, накладка — на 0,1"""
    import addparts as ap; ap.base(pack, p65, 'ak74m')
    raise_(pack, 'ak74m', [(.63, E_(-.41, 6.98, -24.27, .41, 7.8, -5.98), E_(-.31, 8.3, -16.65, .31, 8.93, -6.81), E_(-.74, 9.37, -6.09, .74, 9.77, -5.71), E_(-.58, 6.39, -9.08, .58, 9.82, -5.89), E_(-.54, 9.55, -8.06, .54, 9.83, -5.51), E_(-.5, 9.62, -8.02, .5, 9.73, -7.91)),
                           (.19, E_(-.47, 8.56, -17.43, .47, 9.49, -14.85)), (.10, E_(-.68, 8.44, -15.23, .68, 9.77, -14.34), E_(-.68, 8.49, -9.44, .68, 9.81, -9.09), E_(-.68, 8.44, -14.56, .68, 9.81, -9.2))])
    geo = pp.load(pack, 'ak74m'); pm = BN(geo)['lower']['poly_mesh']; P = np.array(pm['positions']); v = np.concatenate(grab(pm, E_(-.88, 6.47, -10.9, .88, 6.79, -6.83))); P[v, 2] = np.maximum(P[v, 2], -8.5); pm['positions'] = P.tolist(); pp.save(pack, 'ak74m', geo)      # две пластины торчали из-под цевья
    ap.paint(pack, 'ak74m', 0); skeleton(pack, p71, 'ak74m'); geo = pp.load(pack, 'ak74m'); BN(geo)['iron_view']['pivot'][1] = 10.46; pp.save(pack, 'ak74m', geo)
def saiga(pack, p65, p71):
    """колодка прицела и хомутик были ниже планки на 0,42 (9 мм)"""
    import addparts as ap; ap.base(pack, p65, 'saiga')
    raise_(pack, 'saiga', [(.42, E_(-.7, 9.04, -10.72, .7, 11.14, -6.11), E_(-.7, 10.66, -7.41, .7, 11.16, -6.9), E_(-.8, 10.72, -7.34, -.69, 11.1, -6.96), E_(.7, 10.72, -7.34, .81, 11.1, -6.96))])
    ap.paint(pack, 'saiga', 0); skeleton(pack, p71, 'saiga'); geo = pp.load(pack, 'saiga'); BN(geo)['iron_view']['pivot'][1] = 11.56; pp.save(pack, 'saiga', geo)
def an94(pack):
    """у модели не было целика: поворотный диоптр на коробке, как у настоящего АН-94"""
    import addparts as ap, cv2; from scopekit import S, ring, cyl, box, side, put, screw, ex, pi2
    geo = pp.load(pack, 'an94'); B = BN(geo); y = B['iron_view']['pivot'][1]; T = tris_of(B['lower']['poly_mesh']); q = T.reshape(-1, 3); z = 4.35; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); top = max(t[:, 1].max() for t in T if t[:, 2].min() < z + .3 and t[:, 2].max() > z - .3 and abs(t[:, 0]).min() < .25); h = (y - top) / S; print('верх коробки', round(top, 2), 'линия выше на', round(h, 1), 'мм')
    r = 10.2; a = np.arange(5) * pi2 / 5 + np.pi / 2; c = h - 6.4                       # звезда из пяти отверстий: верхнее — на линии прицела
    parts = [side([(-9, -5), (9, -5), (9, 1.6), (6.5, 3.4), (-6.5, 3.4), (-9, 1.6)], -9.5, 9.5, .8)]
    for x in (-8.2, 5.4): parts.append(side([(-4.6, 2.6), (4.6, 2.6), (3.4, c + 2.6), (1.6, c + 4), (-1.6, c + 4), (-3.4, c + 2.6)], x, x + 2.8, .5)) if 0 else None
    parts.append(ex([(-7.5, 2.5), (7.5, 2.5), (4.4, c - 1), (-4.4, c - 1)], -1.4, 1.4, .5)); parts.append(cyl(4.2, -2.6, 2.6, .5, 26) + [0, c, 0]); parts += [np.asarray(t) + [0, c, 2.4] for t in screw(2.8, 1.5)]
    for k in a: p = [6.4 * np.cos(k), c + 6.4 * np.sin(k), 0]; parts.append(ring(3.7, 1.9, -1.5, 1.5, .45, 26) + p)
    G = np.concatenate([np.asarray(t) for t in parts if t is not None]) * S + [0, top, z]; area = np.linalg.norm(np.cross(G[:, 1] - G[:, 0], G[:, 2] - G[:, 0]), axis=1).sum() / 2; W = cv2.imread(f'{pack}/assets/zone/textures/gun/uv/an94.png').shape[1]; ap.grow(pack, 'an94', int(np.ceil(area * 80 ** 2 * 3.0 / (W * .8) / 32) * 32)); ap.add(pack, 'an94', [(['lower'], G, 'dark', 34)], dens=80)
def vityaz(pack):
    """после снятой нижней планки снизу цевья остались осколки и плоская чёрная пластина, правая петля ремня — рваная: свой гладкий низ с рёбрами, петля — зеркало левой"""
    import addparts as ap, cv2
    geo = pp.load(pack, 'vityaz'); pm = BN(geo)['lower']['poly_mesh']; P, k = ap.parts_of(pm); Q = pm['polys']; q = np.array(Q)[:, :, 0]; keep = np.ones(len(Q), bool); box = lambda i: (lambda v: (v.min(0), v.max(0)))(P[np.unique(q[k == i])]); loop = None
    for i in np.unique(k):
        lo, hi = box(i)
        if lo[1] > 7.2 and hi[1] < 7.4 and hi[2] - lo[2] > 6 and hi[0] - lo[0] > 1.4: keep[k == i] = False                         # плоская пластина
        if abs(lo[2] + 12.65) < .05 and hi[2] > -5.4: keep[(k == i) & (P[q][..., 1].min(1) < 7.33)] = False                        # осколки
        if lo[2] > -13.2 and hi[2] < -12.6 and lo[1] > 7.3 and hi[0] - lo[0] > 1.5:
            if (k == i).sum() < 150: keep[k == i] = False
            else: loop = i
    L = [Q[j] for j in np.flatnonzero(k == loop)]; o = len(pm['positions']); on = len(pm['normals']); pm['positions'] += [[-x, y, z] for x, y, z in pm['positions']]; pm['normals'] += [[-x, y, z] for x, y, z in pm['normals']]; mir = [[[a[0] + o, a[1] + on, a[2]] for a in ([p[2], p[1], p[0], p[0]] if p[3] == p[2] else p[::-1])] for p in L]
    pm['polys'] = [p for p, t in zip(Q, keep) if t] + mir; print('витязь: снято', int((~keep).sum()), 'петля', len(mir)); pp.save(pack, 'vityaz', geo)
    G = [ap.extr([(-.80, 7.52), (-.80, 7.37), (-.60, 7.10), (.60, 7.10), (.80, 7.37), (.80, 7.52)], -12.6, -5.28, .05)] + [ap.extr([(-.52, 7.14), (-.46, 7.035), (.46, 7.035), (.52, 7.14)], z, z + .22, .04) for z in np.arange(-12.1, -6.0, .52)]; G = np.concatenate([np.asarray(t) for t in G])
    area = np.linalg.norm(np.cross(G[:, 1] - G[:, 0], G[:, 2] - G[:, 0]), axis=1).sum() / 2; W = cv2.imread(f'{pack}/assets/zone/textures/gun/uv/vityaz.png').shape[1]; ap.grow(pack, 'vityaz', int(np.ceil(area * 80 ** 2 * 1.6 / (W * .8) / 32) * 32)); ap.add(pack, 'vityaz', [(['lower'], G, 'poly', 34)], dens=80)
def rail_up(pack, g='aks74u', dy=.57):
    """планка АКС-74У — над целиком, который встал на место"""
    geo = pp.load(pack, g); B = BN(geo); m = B['akm_rail']['poly_mesh']; m['positions'] = [[x, round(y + dy, 5), z] for x, y, z in m['positions']]
    for n in ('scope_pos', 'refit_scope_view', 'rail_pos'): B[n]['pivot'][1] = round(B[n]['pivot'][1] + dy, 4)
    pp.save(pack, g, geo); print('планка выше на', dy)
# ---------- линия прицела у остальных: глаз ровно за вершиной мушки и через целик (числа — /tmp/prof: высоты по оси) ----------
# пушка: (высота глаза или None, [(x, z0, z1, y0, y1, dy)] — точки выше y1 сдвигаются на dy, между y0 и y1 — плавно; y1 = None — сжать y0…верх к y0…dy)
SIGHT = dict(evo3=(10.07, []), lr300=(13.73, []), mp7=(9.78, []), pm=(8.52, []), usas=(13.71, []), usp=(8.40, []), sr25=(12.63, []), m4a1=(12.38, []),
             rpd=(None, [(.1, -31.7, -30.6, 10.28, None, 10.56)]), vityaz=(None, [(.07, -14.7, -14.1, 10.0, None, 10.43)]), bizon=(None, [(.07, -13.5, -12.6, 9.8, None, 10.21)]),
             scarl=(None, [(.06, -14.7, -13.7, 12.95, None, 13.14), (.5, 4.0, 5.1, 12.5, 12.8, .15)]), rpk16=(None, [(.5, 3.0, 3.45, 11.60, 11.75, .33)]), sv98=(9.76, [(.6, -36.9, -35.2, 9.50, 10.04, -.55)]),
             tt33=(8.50, [(.2, -3.4, -2.6, 8.23, 8.38, .13)]), vss=(9.70, [(.07, -22.7, -22.1, 9.0, 9.58, .12)]), nagant=(8.60, [(.25, -5.3, -4.3, 8.3, 8.53, .07)]), spas=(7.27, [(.3, -29.9, -28.9, 6.75, 7.17, .10)]))
def sights(pack):
    for g, (eye, mv) in SIGHT.items():
        geo = pp.load(pack, g); bones = geo['minecraft:geometry'][0]['bones']; B = BN(geo); n = 0
        if 'line73' in B: continue
        for b in bones:
            pm = b.get('poly_mesh')
            if not pm or not pm['polys'] or b.get('parent') == 'attachment_adapter': continue
            P = np.array(pm['positions'], float); x0 = B['iron_view']['pivot'][0]
            for x, z0, z1, y0, y1, dy in mv:
                s = (abs(P[:, 0] - x0) < x) & (P[:, 2] > z0) & (P[:, 2] < z1) & (P[:, 1] > y0)
                if not s.any(): continue
                if y1 is None: t = P[s, 1].max(); P[s, 1] = y0 + (P[s, 1] - y0) * (dy - y0) / (t - y0)
                else: P[s, 1] += dy * np.clip((P[s, 1] - y0) / (y1 - y0), 0, 1)
                n += int(s.sum())
            pm['positions'] = P.round(5).tolist()
        if eye: B['iron_view']['pivot'][1] = eye
        bones.insert(bones.index(B['mount']) + 1, dict(name='line73', parent=B['mount']['parent'], pivot=[0, 0, 0])); pp.save(pack, g, geo); print(g, 'глаз', eye, 'точек', n)
# ---------- сквозные щели между деталями (находит tools/slits.py): тёмная вставка изнутри, уже соседних деталей ----------
PLUG = dict(aks74u=[-12.7], rpk=[2.4, 1.8], saiga=[-17.], evo3=[2.9], l96a1=[16.6], rpk16=[2.4], scarl=[2.8, -5.2], g28=[17.7], groza=[15.5, 18.3], usas=[-2.4, -2.3], vityaz=[-1.3], vss=[5.9, 5.8], m249=[-15.7], aug=[-6.9], sgauss=[7.1],
            scarh=[1.8, 7.3], bizon=[-13.3], hk416=[-4.7, -4.8], l85a1=[])
PLUGX = dict(l85a1=[(-.3, .3, 8.5, 8.92, -6.1, .5)])            # заданные вручную: под верхней накладкой видно насквозь по всей длине
def plugs(pack, only=None):
    import slits, cv2
    for g, want in PLUG.items():
        if only and g not in only: continue
        geo = pp.load(pack, g); bones = geo['minecraft:geometry'][0]['bones']; B = BN(geo)
        if 'plug73' in B: continue
        tex = cv2.imread(f'{pack}/assets/zone/textures/gun/uv/{g}.png')[..., :3].astype(int).max(2); H, W = tex.shape; best = None; Q = []; own = []
        for k, b in enumerate(bones):
            pm = b.get('poly_mesh')
            if not pm or not pm['polys'] or b.get('parent') == 'attachment_adapter' or b['name'] in ('sight_folded',): continue
            P = np.array(pm['positions'], float); q = np.array(pm['polys'])[:, :, 0]; Q.append(P[q]); own += [k] * len(q); u = np.array(pm['uvs'], float); c = u[np.array(pm['polys'])[:, :, 2]].mean(1); n = np.linalg.norm(np.cross(P[q][:, 1] - P[q][:, 0], P[q][:, 2] - P[q][:, 0]), axis=1)
            t = tex[np.clip(((1 - c[:, 1]) * H).astype(int), 0, H - 1), np.clip((c[:, 0] * W).astype(int), 0, W - 1)]; ok = (n > .02) & (t > 9); j = np.where(ok, t, 999).argmin()
            if ok.any() and (best is None or t[j] < best[0]): best = (t[j], c[j])
        Q = np.concatenate(Q); own = np.array(own); lo, hi = Q.min(1), Q.max(1); bx = list(PLUGX.get(g, [])); host = []
        for z0, z1, y0, y1 in slits.run(pack, g):
            if not any(abs(z0 - w) < .06 for w in want): continue
            e = .07; s = (lo[:, 2] < z1 + e) & (hi[:, 2] > z0 - e) & (lo[:, 1] < y1 + e) & (hi[:, 1] > y0 - e); along = z1 - z0 > y1 - y0
            A = s & ((lo[:, 1] >= (y0 + y1) / 2 - .02) if along else (lo[:, 2] >= (z0 + z1) / 2 - .02)); C = s & ((hi[:, 1] <= (y0 + y1) / 2 + .02) if along else (hi[:, 2] <= (z0 + z1) / 2 + .02))
            X = [(lo[m, 0].min(), hi[m, 0].max()) for m in (A, C) if m.any()]; a, b_ = max(x[0] for x in X), min(x[1] for x in X); c, w = (a + b_) / 2, max((b_ - a) / 2 * .72, .03)
            ez, ey = (-.02, .06) if along else (.06, -.02); bx.append((c - w, c + w, y0 - ey, y1 + ey, z0 - ez, z1 + ez)); host += [bones[k]['name'] for k in own[s]]
        pos, pol = [], []
        for x0, x1, y0, y1, z0, z1 in bx:
            k = len(pos); pos += [[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]; pol += [[[k + i, 0, 0] for i in f] for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
        r = 'lower' if 'lower' in B else 'body' if 'body' in B else max(set(host), key=host.count)
        bones.insert(bones.index(B[r]) + 1, dict(name='plug73', parent=B[r].get('parent'), pivot=B[r]['pivot'], **({'rotation': B[r]['rotation']} if 'rotation' in B[r] else {}), poly_mesh=dict(normalized_uvs=True, positions=np.round(pos, 5).tolist(), normals=[[0, 1, 0]], uvs=[[round(float(v), 6) for v in best[1]]], polys=pol)))
        pp.save(pack, g, geo); print(g, 'вставок', len(bx), 'в', r, 'тон', int(best[0]), 'осталось', [tuple(map(float, x)) for x in slits.run(pack, g) if any(abs(x[0] - w) < .06 for w in want)], 'ширина', [round(float(b[1] - b[0]), 2) for b in bx])
if __name__ == '__main__': globals()[sys.argv[2]](sys.argv[1], *sys.argv[3:])
