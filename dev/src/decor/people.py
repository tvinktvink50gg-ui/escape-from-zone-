"""Люди: трупы и статуи — слепки персонажа игры (cast.py), поэтому от живых не отличаются ни ростом, ни формой, ни одеждой. python3 people.py [ид …]"""
import town, zona; from town import *; from props import D
import cast; from scipy.spatial import cKDTree
PPL = 'Люди'; _B = set(D); SOUP = {}
def rel(a): return np.linalg.norm(a, axis=-1)
def load(key, scene):
    if key not in SOUP: SOUP.update(cast.cast({key: scene}))
    return SOUP[key]
def visible(P, n=40):
    """что видно снаружи: маска и куда смотрит грань (у обуви нормали вывернуты — решают лучи); соседи видимых тоже остаются, чтобы не было щелей"""
    import trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector; m = trimesh.Trimesh(P.reshape(-1, 3), np.arange(len(P) * 3).reshape(-1, 3), process=False); ray = RayMeshIntersector(m); D_ = nrmv(np.random.default_rng(2).normal(size=(n, 3))); F = nrmv(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])); vis = np.zeros((2, len(P)), int)
    for w in ((.34, .33, .33), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7)):
        for s_ in (0, 1):
            g = F * (1 - 2 * s_); c = (P * np.array(w)[None, :, None]).sum(1) + g * .002
            for d in D_: k = np.nonzero(g @ d > .15)[0]; vis[s_, k[~ray.intersects_any(c[k], np.repeat(d[None], len(k), 0))]] += 1
    k = vis.max(0) > 1; _, ix = np.unique(np.round(P.reshape(-1, 3), 3), axis=0, return_inverse=True); ix = ix.reshape(-1, 3)
    for _ in range(2): v = np.zeros(ix.max() + 1, bool); v[ix[k]] = True; k = k | (v[ix].sum(1) >= 2)
    return k, vis[1] > vis[0]
def skin_(X, tris, vx=.0125):
    """одна сплошная кожа по облаку точек: клетки → заливка снаружи → гладкая поверхность → упростить. Щелей и изнанок не бывает"""
    import bpy; from bk import _me; from skimage.measure import marching_cubes; lo = X.min(0) - 6 * vx; n = np.ceil((X.max(0) + 6 * vx - lo) / vx).astype(int); O = np.zeros(n, bool); i = ((X - lo) / vx).astype(int); O[i[:, 0], i[:, 1], i[:, 2]] = True; st = ni.generate_binary_structure(3, 1); D_ = ni.binary_dilation(O, st, 2); L, _ = ni.label(~D_); S = ni.binary_erosion(L != L[0, 0, 0], st, 2) | O; f = ni.distance_transform_edt(S) - ni.distance_transform_edt(~S); f = ni.gaussian_filter(f, .75); v, q, _, _ = marching_cubes(f, .15); v = v * vx + lo + vx / 2
    a = v[q]; c = (np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]) * (a.mean(1) - v.mean(0))).sum(); q = q if c > 0 else q[:, ::-1]; o = _me(v, q, 'slim'); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, tris / len(q)); m.use_collapse_triangulate = True; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); V_ = A([q_.co[:] for q_ in e.vertices]); F = A([list(q_.vertices) for q_ in e.loop_triangles]); bpy.data.objects.remove(o); return V_, F
def near(tree, C, P, N, k=4): d, i = tree.query(np.concatenate([P, N * .03], 1), k=k, workers=-1); w = 1 / (d + 1e-4) ** 2; w /= w.sum(1, keepdims=True); return (C[i] * w[..., None]).sum(1).astype(np.float32)
def figure(o, key, scene, tris=3200, mat=None, t=(0, 0, 0), az=0, tilt=(0, 0), floor=.0, clip=True, M=None, tone=(.86, .9), dead=True, name=None):
    """поставить слепок: t — место, az — поворот, floor — насколько утопить в пол; mat(цвет, q) — перекрасить (бронза, уголь)"""
    s = load(key, scene); k, fl = visible(s['P']); P = s['P'].copy(); P[fl] = P[fl][:, ::-1]; U0 = s['U'].copy(); U0[fl] = U0[fl][:, ::-1]; P = P[k]; nn = nrmv(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])); sp = dict(s, P=P, N=np.repeat(nn[:, None], 3, 1), U=U0[k], T=s['T'][k], C=s['C'][k]); X, NN, C, T = cast.sample(sp); nm = s['names']; skin = np.isin(T, [i for i, q in enumerate(nm) if '/skins/' in q or 'skin' in os.path.basename(q)])
    if dead: g = C.mean(1, keepdims=True); C = np.where(skin[:, None], (g + (C - g) * .45) * A([.93, .97, 1.0], np.float32) * .86, C * .86)
    V_, F = skin_(X, tris); r = (R(tilt[0], tilt[1], 0) @ R(0, 0, az)) if M is None else M; V_ = V_ @ r.T; X = X @ r.T; NN = NN @ r.T; z = np.percentile(V_[:, 2], 2) if clip else 0; V_ = V_ - [0, 0, z + floor]; X = X - [0, 0, z + floor]
    if clip: V_[:, 2] = np.maximum(V_[:, 2], .004)
    for m_, t_ in reversed(o.M): V_ = V_ @ m_.T + t_; X = X @ m_.T + t_; NN = NN @ m_.T
    if isinstance(mat, tuple):                                            # рана в груди: часть одежды ближе к голове
        hd = np.isin(T, [i for i, q in enumerate(nm) if '/skins/' in q or 'stalarmor/textures/gear' in q]); bd = X[np.isin(T, [i for i, q in enumerate(nm) if 'textures/body/' in q])]; c0 = X[hd].mean(0); d = rel(bd - c0); mat = worn(mat[0], mat[1], tuple(bd[d < np.percentile(d, 22)].mean(0) + [0, -.05 if 'root=' in scene else 0, .08] + A(t, float)), mat[2], mat[3])
    V_ = V_ + A(t, float); X = X + A(t, float); tree = cKDTree(np.concatenate([X, NN * .03], 1)); base = near
    def f(q): c = base(tree, C, q.P, q.N); return mat(c, q) if mat else c
    n = name or f'fig{len(o.p)}'; o.kw.setdefault('mats', {})[n] = f; o.p.append(dict(m=n, v=V_, f=[list(a) for a in F], sm=50, k=None, grp=None)); return X
# ---------------------------------------------------------------- краска
def worn(blood=.5, mud=.6, spot=None, r=.22, seed=0):
    """убитый: кровь у раны, грязь снизу и пятнами, пыль сверху"""
    def f(c, q):
        n, n2, h = noise(q.P + seed, 7, 3), noise(q.P + seed * 2 + 5, 26, 3), fine(q, 3, 2); k = c * (.90 + .2 * (h - .5))[:, None]
        if spot is not None and blood: d = rel(q.P - A(spot)) / r; w = ss(1.0, .55, d + (n - .5) * 1.1 + (n2 - .5) * .4) * min(1, blood * 1.5); k = mix(k, k * .35 + col('2c0b09') * (.6 + .6 * n2)[:, None], w * .85); d2 = ss(.62, .68, n2 * .6 + h * .4) * ss(2.6, .8, d); k = mix(k, col('2e0d0a'), d2 * .6 * blood)
        g = ss(.40, .66, n * .6 + n2 * .4) * .5 + ss(.16, .0, q.P[:, 2] - q.z0) * .6; k = mix(k, DIRT * (.9 + .5 * h)[:, None], np.clip(g * mud, 0, .85)); k = mix(k, DUST * (.8 + .3 * h)[:, None], ss(.35, .9, q.N[:, 2]) * ss(.45, .62, n2) * .45 * mud); return k * (.62 + .38 * q.cav)[:, None]
    return f
def char(c, q): n, n2, h = noise(q.P, 9, 3), noise(q.P, 40, 2), fine(q, 2.6, 2); k = col('15130f') * (.7 + .9 * h)[:, None]; k = mix(k, col('4b4640') * (.7 + .6 * h)[:, None], ss(.56, .70, n * .6 + n2 * .4) * .8); k = mix(k, col('3a1a10'), ss(.68, .74, n2) * .6); return k * (.55 + .45 * q.cav)[:, None]
def relief(c, a=.55): y = c @ A([.3, .59, .11], np.float32); return (1 + a * np.clip((y - np.median(y)) / (np.median(y) + .12), -.8, .9))
def bronze(c, q): n, n2, h = noise(q.P, 6, 3), noise(q.P * [1, 1, .12], 30, 2), fine(q, 3, 2); k = col('4a3a26') * (relief(c) * (.85 + .3 * h))[:, None]; k = mix(k, col('5f7f6c') * (.7 + .5 * h)[:, None], np.clip(ss(.50, .68, n * .5 + n2 * .5) * .75 + (1 - q.cav) * .6, 0, .9)); k = k * (1 + q.edge * .7)[:, None]; return k * (.62 + .38 * q.cav)[:, None]
def plaster(c, q): n, n2, h = noise(q.P, 5, 3), noise(q.P * [1, 1, .1], 26, 2), fine(q, 3, 2); k = col('b9b6aa') * (relief(c, .22) * (.9 + .2 * h))[:, None]; ch = ss(.66, .70, n * .6 + noise(q.P, 22, 2) * .4); k = mix(k, col('7c7468') * (.8 + .4 * h)[:, None], ch * .9); k = mix(k, k * col('6a6a5c') * 1.6, ss(.55, .8, n2) * np.clip(1 - abs(q.N[:, 2]), 0, 1) * .7); k = mix(k, col('5b6142') * (.7 + .5 * h)[:, None], ss(.6, .75, n) * ss(.1, .9, q.N[:, 2]) * .6); return k * (.60 + .40 * q.cav)[:, None]
# ---------------------------------------------------------------- ткань поверх тела
def drape(o, mat, X, pad=.07, step=.05, droop=.55, low=.012, th=.0, sag=1.6, box=None, seed=1, fold=.012):
    """накинуть полотно: высота — верх тела, сглаженный; края лежат на полу"""
    x0, x1, y0, y1 = box or (X[:, 0].min() - pad, X[:, 0].max() + pad, X[:, 1].min() - pad, X[:, 1].max() + pad); nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1; H_ = np.zeros((ny, nx)); ix, iy = ((X[:, 0] - x0) / step).round().astype(int), ((X[:, 1] - y0) / step).round().astype(int); k = (ix >= 0) & (iy >= 0) & (ix < nx) & (iy < ny); np.maximum.at(H_, (iy[k], ix[k]), X[k, 2]); H0 = H_.copy()
    H_ = ni.maximum_filter(H_, 3); G_ = H_.copy()
    for _ in range(10): G_ = np.maximum(ni.gaussian_filter(G_, sag), H_ + .006)
    G_ = G_ * droop + np.maximum(ni.gaussian_filter(G_, .8), H_ + .006) * (1 - droop); r = np.random.default_rng(seed); e = np.minimum.reduce(np.meshgrid(np.minimum(np.arange(nx), np.arange(nx)[::-1]), np.minimum(np.arange(ny), np.arange(ny)[::-1]))); G_ = np.where(e == 0, low, np.maximum(G_, low) + np.abs(ni.gaussian_filter(r.normal(size=G_.shape), 1.1)) * fold * 2.2); gx, gy = np.meshgrid(x0 + np.arange(nx) * step, y0 + np.arange(ny) * step); j = ni.gaussian_filter(r.normal(size=(2, ny, nx)), (0, 1.5, 1.5)) * step * 1.6; v = np.stack([gx + j[0], gy + j[1], G_], -1).reshape(-1, 3); f = [[a * nx + b, a * nx + b + 1, (a + 1) * nx + b + 1, (a + 1) * nx + b] for a in range(ny - 1) for b in range(nx - 1)]; o.add(mat, v, f, 70); return G_
def paws(key, o=None, t=(0, 0, 0), az=0, scale=1):
    """где кисти слепка: (правая, левая) — середины, в координатах вещи"""
    s = SOUP[key]; k = np.isin(s['T'], [i for i, q in enumerate(s['names']) if 'paw' in os.path.basename(q)]); P = s['P'][k].reshape(-1, 3); a = s['a_'] if 'a_' in s else None; c = P[P[:, 0] < np.median(P[:, 0])], P[P[:, 0] >= np.median(P[:, 0])]; return [(q.mean(0) * scale) @ R(0, 0, az).T + A(t, float) for q in c]
CLOTH = fabric('4d5440', s=150, dirt=.9); BAGM = flat('15171a', .25, 26, .55, .35); SHEET = fabric('a9a594', s=190, dirt=.9); LIME = flat('b9b7ac', .2, 9, .3)
def stain(base, c='2f1310', s=3.1, a=.60):
    def f(q): n = noise(q.P + 3, s, 3) * .75 + noise(q.P, 19, 2) * .25; k = base(q); return mix(k, col(c) * (.7 + .6 * fine(q, 3, 2))[:, None], ss(a + .03, a + .09, n) * .72)
    return f
def body(ru, scene, tris=3800, tex=512, wall=False, **kw):
    """труп-вещь: имя берётся из таблицы ниже"""
    def f(o): figure(o, o.name, scene, tris, **kw)
    return dict(f=f, ru=ru, cat=PPL, tex=tex, light=0, soft=True, mats={})
D.update(
    body_olive=body('Убитый, навзничь', 'wear=olive face=2 die=1 seed=1', mat=(.7, .6, .18, 1)),
    body_worker=body('Убитый рабочий, ничком', 'wear=worker face=7 helmet=miner_white die=1 seed=0', mat=(.6, .7, .20, 2)),
    body_soldier=body('Убитый солдат', 'wear=digital face=4 vest=assault_digital helmet=ratnik die=1 seed=9', 4400, mat=(.7, .6, .22, 3)),
    body_mask=body('Убитый в противогазе', 'wear=navy face=5 mask=gp5 die=1 seed=10', mat=(.45, .7, .18, 4)),
    body_chem=body('Убитый в химзащите, ничком', 'wear=chem_orange face=6 own=sphere_orange die=1 seed=8', 3600, mat=(.5, .7, .2, 5)),
    body_wall=body('Убитый, сидит у стены', 'wear=brown face=9 root=0,11.0,1.6,-9,0,4 head=24,16,8 arm0=-14,0,13,24 arm1=-22,0,-15,40 leg0=-82,9,0,9,30 leg1=-96,-12,0,48,20', mat=(.75, .55, .2, 6)),
    body_wall2=body('Убитый солдат, сидит у стены', 'wear=birch face=11 vest=stone_olive helmet=steel root=0,11.0,1.6,-6,0,-5 head=26,-20,-6 arm0=-26,0,8,52 arm1=-12,0,-18,16 leg0=-84,12,0,6,30 leg1=-84,-10,0,10,30', 3800, mat=(.7, .55, .2, 7)))
@deco('Тело под брезентом', PPL, 512, soft=True, cl=stain(CLOTH, a=.63))
def body_cover(o): X = figure(o, 'cov', 'wear=denim face=3 root=0,22.5,-3,-90,0,0 arm0=0,0,10,6 arm1=0,0,-10,6 leg0=0,8,4,2,30 leg1=0,-10,-5,4,30', 2600, mat=worn(0, .7)); drape(o, 'cl', X, box=(X[:, 0].min() - .16, X[:, 0].max() + .16, X[:, 1].min() + .34, X[:, 1].max() + .14), droop=.35)
@deco('Мешок для тела', PPL, 512, soft=True, bg=BAGM, zp=metal('8b8a84', .1, .4))
def body_bag(o):
    n = 26; L = np.linspace(-1.0, 1.0, n); w = np.interp(L, [-1, -.94, -.7, -.35, 0, .45, .72, .95, 1], [.10, .20, .25, .27, .30, .30, .21, .19, .08]); h = np.interp(L, [-1, -.94, -.8, -.5, 0, .45, .66, .8, .95, 1], [.03, .17, .19, .17, .22, .25, .17, .20, .15, .03]); r = rnd(4); M = 18; rings = []
    for i, y in enumerate(L):
        a = np.linspace(0, 2 * np.pi, M, endpoint=False); wr = .012 * np.sin(y * 31 + a * 2) + .009 * r.normal(size=M); x = np.sign(np.cos(a)) * abs(np.cos(a)) ** .75 * (w[i] + wr); z = np.maximum(0, h[i] * .5 + np.sign(np.sin(a)) * abs(np.sin(a)) ** .8 * (h[i] * .5 + wr)); rings.append([(x[j], y, z[j] + .004) for j in range(M)])
    o.loft('bg', rings, sm=60); o.tube('zp', [(.015 * math.sin(y * 9), y, np.interp(y, L, h) + .012) for y in np.linspace(-.9, .9, 22)], .007, 5); [o.tube('bg', [(s * .24, y - .09, .10), (s * .33, y - .05, .07), (s * .33, y + .05, .07), (s * .24, y + .09, .10)], .014, 5) for s in (-1, 1) for y in (-.55, .45)]; o.sheet('signw', [(.06, -.62, .225), (.17, -.62, .215), (.17, -.52, .215), (.06, -.52, .225)], .004)
def roll(o, mat, rope, seed=1, L_=1.0, at=(0, 0, 0), az=0):
    """тело, завёрнутое в простыню и перевязанное"""
    with o.at(at, R(0, 0, az)):
        n = 24; L = np.linspace(-L_, L_, n); u = L / L_; w = np.interp(u, [-1, -.95, -.8, -.4, .1, .5, .68, .82, .96, 1], [.05, .11, .13, .17, .21, .24, .14, .13, .10, .04]); h = np.interp(u, [-1, -.95, -.85, -.4, .1, .5, .68, .82, .96, 1], [.06, .20, .22, .19, .22, .25, .17, .22, .16, .06]); r = rnd(seed); M = 16; rings = []
        for y in (-.62, -.2, .28, .66): w = w * (1 - .16 * np.exp(-((u - y) / .05) ** 2)); h = h * (1 - .14 * np.exp(-((u - y) / .05) ** 2))
        for i, y in enumerate(L): a = np.linspace(0, 2 * np.pi, M, endpoint=False); wr = .010 * np.sin(y * 23 + a * 3) + .008 * r.normal(size=M); rings.append([(np.cos(a[j]) * (w[i] + wr[j]), y, max(0, h[i] * .5 + np.sin(a[j]) * (h[i] * .5 + wr[j])) + .004) for j in range(M)])
        o.loft(mat, rings, sm=60)
        for y in (-.62, -.2, .28, .66): a = np.linspace(-.35, np.pi + .35, 13); ww, hh = np.interp(y, u, w) + .008, np.interp(y, u, h); o.tube(rope, [(math.cos(q) * ww, y * L_ + .01 * math.sin(q * 5), max(.01, hh * .5 + math.sin(q) * (hh * .5 + .008))) for q in a], .011, 5)
@deco('Тело, завёрнутое в простыню', PPL, 512, soft=True, sh=stain(SHEET, a=.64), rp=fabric('6d5f43', dirt=.6))
def body_wrap(o): roll(o, 'sh', 'rp', 1)
@deco('Тела в простынях, штабель', PPL, 512, soft=True, sh=stain(SHEET, a=.64), rp=fabric('6d5f43', dirt=.6))
def body_stack(o): [roll(o, 'sh', 'rp', k + 2, .97, (x, y, z), a) for k, (x, y, z, a) in enumerate(((-.5, 0, 0, 2), (0, .03, 0, 182), (.49, -.02, 0, -2), (-.24, .05, .22, 184), (.26, -.04, .22, 3)))]
@deco('Носилки с телом', PPL, 512, soft=True, sh=stain(SHEET, a=.62), cv=fabric('5b5b43', dirt=.7), wd=wood('7d6242', 1, 0))
def body_litter(o):
    [o.cyl('wd', (s * .28, -1.18, .15), (s * .28, 1.18, .15), .022, 8) for s in (-1, 1)]; o.sheet('cv', [(-.28, -.95, .15), (.28, -.95, .15), (.28, .95, .15), (-.28, .95, .15)], .012); [o.tube('steel', [(s * .28, y, .15), (s * .28, y, .01), (s * .2, y, .01)], .012, 5) for s in (-1, 1) for y in (-.8, .8)]; o.cyl('steel', (-.28, -.8, .12), (.28, -.8, .12), .01, 5); o.cyl('steel', (-.28, .8, .12), (.28, .8, .12), .01, 5)
    X = figure(o, 'lit', 'wear=sweater face=8 root=0,22.5,-3,-90,0,0 arm0=0,0,5,4 arm1=0,0,-5,4 leg0=0,4,1,2,20 leg1=0,-4,-1,2,20', 2000, mat=worn(0, .4), t=(0, 0, .16)); drape(o, 'sh', np.concatenate([X, [[-.3, -.5, .17], [.3, .5, .17]]]), box=(-.43, .43, X[:, 1].min() + .18, X[:, 1].max() + .10), low=.13, droop=.25, step=.045)
@deco('Обгоревший труп', PPL, 512, soft=True)
def body_burnt(o): figure(o, 'brn', 'wear=denim face=3 root=0,21.5,-3,-84,0,6 head=-12,20,0 arm0=-78,0,26,96 arm1=-64,0,-30,104 leg0=-34,10,4,58 leg1=-46,-12,-6,76', 2800, mat=char, dead=False)
ASH = flat('3b3835', .3, 12, .2)
@deco('Погребальный костёр, потухший', PPL, 1024, soft=False, bl=lambda q: char(None, q), ash=ASH, tr_=lambda q: char(None, q) * .8)
def pyre(o):
    r = rnd(3); n = 30; rings = [[(math.cos(a) * rr * (1 + .08 * math.sin(a * 3 + 1)), math.sin(a) * rr * .85 * (1 + .07 * math.sin(a * 4)), z + .012 * math.sin(a * 7 + rr * 9)) for a in np.linspace(0, 2 * np.pi, n, endpoint=False)] for rr, z in ((1.95, .005), (1.7, .05), (1.25, .10), (.7, .14), (.1, .16))]; o.loft('ash', rings, sm=70)
    for lay in range(3):
        for k in range(5): a = (-.95 + k * .47) + r.normal(0, .05); z = .14 + lay * .17; L = 1.15 - .1 * lay; j = r.normal(0, .07); p, q_ = ((a, -L * .8 + j, z), (a + r.normal(0, .09), L * .8 + j, z + r.normal(0, .03))) if lay % 2 else ((-L + j, a * .72, z), (L + j, a * .72 + r.normal(0, .08), z + r.normal(0, .03))); o.cyl('bl', p, q_, .075 + .02 * r.random(), 7, r2=.055)
    [figure(o, 'brn', SC_BRN, 1700, mat=char, dead=False, t=(x, y, z), az=a, name=f'b{i}', clip=False, tilt=(tx, ty)) for i, (x, y, z, a, tx, ty) in enumerate(((-.55, .05, .60, 8, 0, 0), (.05, -.1, .62, 187, 0, 4), (.62, .1, .58, -6, 0, -5)))]
    [o.lathe('tr_', (x, y, z), (.1 * k, .1, 1), [(-.09, .18), (-.1, .26), (-.06, .31), (.06, .31), (.1, .26), (.09, .18)], 14, caps=False) for k, (x, y, z) in enumerate(((1.35, .75, .14), (-1.42, -.62, .14)))]
    for k in range(9): a = r.uniform(0, 6.28); d = r.uniform(1.2, 1.85); o.cyl('bl', (math.cos(a) * d, math.sin(a) * d * .8, .09), (math.cos(a) * d + r.normal(0, .25), math.sin(a) * d * .8 + r.normal(0, .25), .10 + .1 * r.random()), .035, 6)
SC_BRN = 'wear=denim face=3 root=0,21.5,-3,-84,0,6 head=-12,20,0 arm0=-78,0,26,96 arm1=-64,0,-30,104 leg0=-34,10,4,58 leg1=-46,-12,-6,76'
@deco('Тележка с телами', PPL, 1024, sh=stain(SHEET, a=.63), rp=fabric('6d5f43', dirt=.6), wd=wood('6f573a', 1, .14))
def body_cart(o):
    o.box('wd', (0, 0, .62), (1.25, 2.3, .05)); [o.box('wd', (s * .62, 0, .74), (.04, 2.3, .2)) for s in (-1, 1)]; o.box('wd', (0, 1.14, .74), (1.25, .04, .2)); [o.cyl('wd', (s * .5, -1.1, .6), (s * .42, -2.2, .78), .03, 7) for s in (-1, 1)]; o.cyl('steel', (-.8, .15, .48), (.8, .15, .48), .025, 7)
    for s in (-1, 1): o.lathe('rust', (s * .76 - .03, .15, .48), (1, 0, 0), [(0, .40), (0, .47), (.06, .47), (.06, .40), (0, .40)], 20, caps=False); [o.cyl('rust', (s * .76, .15, .48), (s * .76, .15 + math.cos(a) * .42, .48 + math.sin(a) * .42), .012, 5) for a in np.arange(8) * math.pi / 4]; o.cyl('rust', (s * .76 - .05, .15, .48), (s * .76 + .05, .15, .48), .05, 9)
    roll(o, 'sh', 'rp', 5, .97, (-.29, .02, .65), 2); roll(o, 'sh', 'rp', 6, .95, (.28, -.02, .65), 183); roll(o, 'sh', 'rp', 7, .93, (.0, .05, .85), 4)
# ---------------------------------------------------------------- статуи
@deco('Памятник горнякам', 'Посёлок', 1024)
def monument(o):
    [o.box('panelc', (0, 0, .1 + i * .2), (3.4 - i * .5, 3.4 - i * .5, .2)) for i in range(3)]; o.loft('conc', [[(-w, -w, z), (w, -w, z), (w, w, z), (-w, w, z)] for w, z in ((.72, .6), (.62, 2.0))]); o.box('conc', (0, 0, 2.05), (1.4, 1.4, .1)); o.decal(text('ГОРНЯКАМ', 96, (.7, .58, .32)), (0, -.68, 1.45), (.46, 0, 0), (0, 0, .085), .12); o.decal(text('ГЛИНИЩА', 96, (.7, .58, .32)), (0, -.68, 1.2), (.4, 0, 0), (0, 0, .085), .12)
    o.kw.setdefault('mats', {})['brz'] = lambda q: bronze(np.full((len(q.P), 3), .4, np.float32), q); s = 1.28; o.M.append((np.eye(3) * s, A([0, 0, 2.1]))); figure(o, 'mon', 'wear=worker face=10 helmet=miner_orange root=0,1.6,0,0,0,0 head=-6,14,0 arm0=-164,0,-8,14 arm1=-34,0,-10,74 leg0=-12,0,4,6 leg1=16,0,-4,10', 4200, mat=bronze, dead=False)
    h0, h1 = paws('mon'); o.cyl('brz', h0 + [0, .0, -.50], h0 + [0, 0, .42], .022, 8); o.tube('brz', [h0 + A(p) for p in ((0, -.40, .30), (0, -.2, .41), (0, 0, .44), (0, .2, .41), (0, .40, .30))], .027, 7); o.lathe('brz', h1 + [0, -.0, -.30], (0, 0, 1), [(0, .06), (.04, .075), (.16, .07), (.21, .045), (.23, 0)], 10); o.tube('brz', [h1 + A(p) for p in ((-.06, 0, -.08), (-.05, 0, .02), (.05, 0, .02), (.06, 0, -.08))], .008, 5); o.M.pop()
@deco('Пионер с горном', 'Пионерлагерь', 1024, pl=lambda q: plaster(np.full((len(q.P), 3), .6, np.float32), q))
def pioneer(o):
    [o.box('panelc', (0, 0, .12 + i * .24), (1.5 - i * .25, 1.5 - i * .25, .24)) for i in range(2)]; o.box('panelc', (0, 0, .95), (.8, .8, .95)); s = .86; o.M.append((np.eye(3) * s, A([0, 0, 1.425]))); figure(o, 'pio', 'wear=sweater face=1 root=0,1.6,0,-4,0,0 head=-16,0,0 arm0=-100,-30,0,60 arm1=-10,0,-26,86 leg0=-6,0,3,2 leg1=6,0,-3,2', 3800, mat=plaster, dead=False); h0, _ = paws('pio'); o.M.pop(); h = h0 * s + A([0, 0, 1.425]); m = A([0, -.16, h[2] + .02]); d = nrm(A([0, -1, .42])); o.lathe('pl', m, d, [(0, .016), (.05, .012), (.45, .018), (.55, .034), (.66, .11)], 12, caps=False); o.box('clothr', (0, -.125 * s - .03, 1.425 + 1.34 * s), (.12, .025, .15))
@deco('Памятник воинам', 'Военное', 1024)
def statue_soldier(o):
    o.box('panelc', (0, 0, .12), (3.2, 3.2, .24)); o.box('conc', (0, 0, .34), (2.4, 2.4, .2)); o.loft('conc', [[(-w, -w, z), (w, -w, z), (w, w, z), (-w, w, z)] for w, z in ((.78, .44), (.66, 1.75))]); o.box('conc', (0, 0, 1.8), (1.5, 1.5, .1)); o.decal(text('ВОИНАМ', 96, (.7, .58, .32)), (0, -.73, 1.3), (.42, 0, 0), (0, 0, .085), .12); o.decal(text('ЗАЩИТНИКАМ', 96, (.7, .58, .32)), (0, -.75, 1.05), (.52, 0, 0), (0, 0, .075), .12)
    o.kw.setdefault('mats', {})['brz'] = lambda q: bronze(np.full((len(q.P), 3), .4, np.float32), q); s = 1.28; o.M.append((np.eye(3) * s, A([0, 0, 1.85]))); figure(o, 'sol', 'wear=birch face=4 helmet=steel root=0,1.5,0,2,0,0 head=-4,-12,0 arm0=-26,0,6,92 arm1=-50,25,-15,80 leg0=-16,0,5,8 leg1=18,0,-5,12', 4200, mat=bronze, dead=False); h0, h1 = paws('sol'); d = nrm(h1 - h0); a = h0 - d * .34; b = h1 + d * .36; u = nrm(np.cross(d, [0, -1, 0])); u = u if u[2] > 0 else -u
    o.cyl('brz', h0 - d * .05, h1 + d * .12, .03, 8); o.cyl('brz', h1 + d * .10, b, .022, 8); o.tube('brz', [h0 - d * .02, a + u * -.02, a - u * .08], .03, 6); c = h0 + d * .22 - u * .06; o.cyl('brz', c + [0, -.035, 0], c + [0, .035, 0], .075, 12); o.M.pop()
@deco('Памятник учёному', 'Наука', 1024)
def statue_science(o):
    o.box('panelc', (0, 0, .1), (2.6, 2.6, .2)); o.loft('conc', [[(math.cos(a) * w, math.sin(a) * w, z) for a in np.arange(8) * math.pi / 4 + math.pi / 8] for w, z in ((.78, .2), (.66, 1.55), (.74, 1.55), (.74, 1.65))], sm=20); o.decal(text('НАУКЕ', 96, (.7, .58, .32)), (0, -.66, 1.1), (.34, 0, 0), (0, 0, .085), .16); o.kw.setdefault('mats', {})['brz'] = lambda q: bronze(np.full((len(q.P), 3), .4, np.float32), q); s = 1.2
    o.M.append((np.eye(3) * s, A([0, 0, 1.65]))); figure(o, 'sci', 'wear=brown face=13 root=0,1.6,0,0,0,0 head=-10,10,0 arm0=-8,0,8,16 arm1=-128,0,-6,26 leg0=-4,0,4,2 leg1=8,0,-4,4', 4200, mat=bronze, dead=False); _, h1 = paws('sci'); c = h1 + A([0, 0, .28]); o.ball('brz', c, .06, 10, 6); [o.tube('brz', [c + R(0, 0, k * 60) @ R(64, 0, 0) @ A([math.cos(a) * .23, math.sin(a) * .23, 0]) for a in np.linspace(0, 2 * np.pi, 21)], .010, 5, caps=False) for k in range(3)]; o.M.pop()
NEW = [k for k in D if k not in _B] + ['monument', 'pioneer']
if __name__ == '__main__':
    import traceback
    for n in sys.argv[1:] or dict.fromkeys(NEW):
        d = D[n]; o = Obj(n, d['tex'], d['ru'], mats=dict(d['mats']))
        try: d['f'](o); finish(o, spp=12)
        except Exception as e: print('ОШИБКА', n, repr(e), [(q.name, q.lineno) for q in traceback.extract_tb(e.__traceback__)][-3:])
