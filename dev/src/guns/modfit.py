"""Посадка обвеса на пушки: python3 modfit.py <пак> [ид,ид]   — один раз на пушку (сделанные пропускаются)
Дульное: штатный пламегаситель отрезается плоскостью в кость muzzle_default (TACZ прячет её под деталью), muzzle_pos — срез, ось ствола.
Рукоятка (снизу), ЛЦУ (правый бок), фонарь (левый бок): место на родной планке или на своей, привинченной к цевью; своя видна, только когда деталь стоит
(кости grip_adapter / laser_adapter / light_adapter). Фонарь занимает место «магазин» TACZ — у пушек пака оно свободно.
И в сетке, и у осей костей −x — правый бок пушки, +x — левый (TACZ зеркалит)."""
import sys, os, json, glob; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import numpy as np, cv2, packpatch as pp, addparts as ap
from scopekit import ex, screw, put, ring, socket, fix, S, AX
R = 'rail'                                                       # планка уже есть
# срез дульного (None — голый ствол до конца), y оси (None — померить), вид
MZ = dict(ak74m=(-24.1, 8.02, 'a5'), akm=(-24.35, None, 'a7'), aks74u=(-14.12, 8.2, 'a5'), an94=(-24.55, 9.0, 'a5'), aug=(-14.12, None, 'a5'), g36=(-26.12, None, 'a5'), hk416=(-23.4, None, 'a5'), l85a1=(-15.08, 8.215, 'a5'), lr300=(-23.7, 9.7, 'a5'), m249=(-29.05, 9.82, 'a5'),
          m4a1=(-22.22, 9.41, 'a5'), rpk16=(-28.05, 8.82, 'a5'), scarl=(-16.72, None, 'a5'), sg550=(-28.55, None, 'a5'), rpk=(-31.85, 8.3, 'a7'), rpd=(None, None, 'a7'), g28=(-27.35, None, 'big'), l96a1=(None, None, 'big'), pkp=(-33.65, None, 'big'), scarh=(None, None, 'big'),
          sr25=(None, None, 'big'), svd=(-35.9, None, 'big'), sv98=(-36.7, None, 'big'), bizon=(-13.5, 8.29, 'smg'), evo3=(None, 7.45, 'smg'), vityaz=(-15.3, None, 'smg'), mp7=(-8.72, None, 'smg'), p90=(-3.95, 8.06, 'smg'), vector=(-10.0, None, 'smg'), groza=(-14.6, 8.37, 'groza'),
          mossberg=(None, 8.92, '12'), r870=(None, 9.0, '12'), saiga=(-30.12, None, '12'), spas=(-30.0, None, '12'), usas=(None, None, '12'), beretta=(None, None, 'pistol'), usp=(None, None, 'pistol'), pm=(None, None, 'pistol'), tt33=(None, None, 'pistol'))
KIND = dict(a5=['fh_bird', 'fh_prong', 'comp_mil', 'dtk_ak', 'dtk_tac', 'sup_ak', 'sup_tac'], a7=['fh_prong', 'dtk_ak', 'dtk_tac', 'sup_ak', 'sup_tac'], big=['brake_762', 'sup_308'], smg=['fh_bird', 'comp_mil', 'sup_smg'], groza=['sup_ak', 'sup_tac'], pistol=['sup_pistol']); KIND['12'] = ['choke_12', 'brake_12', 'sup_12']
STOCKFH = dict(scarh='fprong', scarl='fprong', evo3='fbird', l85a1='fbird')     # у этих моделей штатного пламегасителя не было (L85A1 — был гранёный)
# рукоятка: z, планка есть?
GRIP = dict(ak74m=(-12.7, 0), akm=(-11.8, 0), aks74u=(-10.9, 0), an94=(-13.4, 0), as_val=(-6.7, 0), vss=(-6.2, 0), evo3=(-7.6, R), g28=(-12.6, R), g36=(-12.8, 0), hk416=(-12.4, R), l85a1=(-9.0, 0), l96a1=(-18.4, 0), lr300=(-15.6, 0), m249=(-9.2, 0), m4a1=(-11.2, R), rpk16=(-15.4, R),
            rpk=(-12.4, 0), saiga=(-14.0, 0), scarh=(-12.2, R), scarl=(-11.0, R), sg550=(-12.4, 0), sr25=(-12.2, 0), sv98=(-14.6, 0), svd=(-13.4, 0), usas=(-13.6, 0), vector=(-6.8, 0), vityaz=(-11.2, 0))
BIPOD = ('l96a1', 'sv98')                                        # только сошки
# бока: (z, y, вид[, z фонаря]) — 0 своя планка, R родная, число — хомут на трубе такого радиуса
SIDE = dict(ak74m=(-12.7, 8.4, 0), akm=(-12.4, 8.15, 0), aks74u=(-11.3, 8.5, 0), an94=(-14.8, 8.6, 0), as_val=(-11.4, 7.75, 'o', -13.4), vss=(-12.6, 8.42, 'o', -14.6), aug=(-10.75, 8.62, 'o', -9.6), bizon=(-6.1, 8.75, 0), evo3=(-6.9, 7.37, R), g28=(-13.0, 8.3, R), g36=(-14.4, 9.5, 0), groza=(-6.0, 8.6, 0),
            hk416=(-12.4, 8.35, 0), l85a1=(-8.6, 8.35, 0), l96a1=(-16.9, 7.7, 0), lr300=(-16.2, 9.6, 0), m249=(-14.6, 9.4, 0), m4a1=(-11.6, 9.35, R), mg42=(-10.9, 8.3, 0), mossberg=(-27.2, 7.53, 'o', -26.0), r870=(-26.0, 7.5, 0), mp7=(-3.4, 6.0, R), p90=(-2.5, 7.35, 0), pkp=(-29.6, 9.1, 'o', -28.2),
            ppsh=(-12.9, 8.7, 0), rpd=(-25.0, 7.9, 'o', -23.8), rpk16=(-17.2, 8.35, 0), rpk=(-12.4, 8.15, 0), saiga=(-14.2, 8.15, 0), scarh=(-13.4, 9.65, R), scarl=(-11.4, 9.25, R), sg550=(-15.6, 8.7, 0), spas=(-26.8, 4.55, 'o', -25.6), sr25=(-14.6, 9.2, 0), sv98=(-14.2, 7.6, 0), svd=(-16.4, 9.0, 0),
            usas=(-15.4, 9.3, 0), vector=(-6.6, 6.7, R), vityaz=(-11.6, 8.3, 0))
UNDER = dict(usp=(-1.9, R), deagle=(-2.7, R), beretta=(-1.9, 0))  # пистолеты: одно место снизу
SKIP = ('mag_standard', 'bullet', 'sight', 'sight_folded', 'mount', 'akm_rail', 'cover_open', 'stock_default', 'grip', 'muzzle_default', 'grip_adapter', 'laser_adapter', 'light_adapter')

def tris(B, skip=SKIP):
    T = [np.array(b['poly_mesh']['positions'], float)[np.array(b['poly_mesh']['polys'])[:, :3, 0]] for n, b in B.items() if n not in skip and b.get('poly_mesh') and b['poly_mesh']['polys'] and not n.endswith('_illuminated')]; return np.concatenate(T)
def cloud(T, n=13):
    u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n)); k = u + v <= 1; return (T[:, 0, None] + u[k][None, :, None] * (T[:, 1] - T[:, 0])[:, None] + v[k][None, :, None] * (T[:, 2] - T[:, 0])[:, None]).reshape(-1, 3)

def slab(L, deep):
    """отрезок планки Пикатинни длиной L мм; y = 0 — верх, ниже — основание, уходящее в цевьё на deep"""
    P = [(-7.8, 0), (7.8, 0), (10.6, -2.8), (10.6, -3.6), (7.8, -6.2), (7.8, -9.4), (-7.8, -9.4), (-7.8, -6.2), (-10.6, -3.6), (-10.6, -2.8)]; T = [ex(P[4:8] + [], -L / 2, L / 2, .5)]; n = int(L // 10); z0 = -(n - 1) * 5.0
    T += [ex([(-10.6, -3.5), (10.6, -3.5), (10.6, -3.2), (9.8, -2.9), (-9.8, -2.9), (-10.6, -3.2)], -L / 2, L / 2, .2), ex([(-7.8, -6.4), (7.8, -6.4), (10.6, -3.4), (-10.6, -3.4)], -L / 2, L / 2, .4)]
    for i in range(n): z = z0 + i * 10; T.append(ex([(-7.8, 0), (7.8, 0), (10.6, -2.8), (10.6, -3.4), (-10.6, -3.4), (-10.6, -2.8)], z - 2.4, z + 2.4, .35))
    T.append(ex([(-9.6, -9.0), (9.6, -9.0), (9.6, -9.0 - deep), (-9.6, -9.0 - deep)], -L / 2 - 3, L / 2 + 3, .8))
    for z in (-L / 2 + 5, L / 2 - 5): T += [put(t, 'y', (0, -3.4, z)) for t in socket(2.6, 1.4)]
    return T
ROT = dict(L=np.array([[0, 1., 0], [-1, 0, 0], [0, 0, 1]]), R=np.array([[0, -1., 0], [1, 0, 0], [0, 0, 1]]), D=np.diag([-1., -1, 1]))    # местное «вверх» → правый бок / левый / вниз
def turn(T, side, at): return fix(np.asarray(T) * S @ ROT[side].T + np.array(at, float))

def clip(pm, z0, inside):
    """разрезать грани плоскостью z = z0; вернуть (сзади, впереди) — inside(центры) говорит, что из переднего отрезать"""
    P, N, U = (np.array(pm[k], float) for k in ('positions', 'normals', 'uvs')); A, C = [], []
    for q in pm['polys']:
        ids = [0, 1, 2] if q[3] == q[2] else [0, 1, 2, 3]; V = [np.r_[P[q[i][0]], N[q[i][1]], U[q[i][2]]] for i in ids]
        for t in ([V[0], V[1], V[2]], [V[0], V[2], V[3]]) if len(V) == 4 else ([V[0], V[1], V[2]],):
            z = [v[2] - z0 for v in t]
            if min(z) >= -1e-4 or not inside(np.mean([v[:3] for v, d in zip(t, z) if d < 0], 0)): A.append(t); continue
            if max(z) <= 1e-4: C.append(t); continue
            for keep, out in ((1, A), (-1, C)):
                poly = []
                for i in range(3):
                    a, b, da, db = t[i], t[(i + 1) % 3], z[i] * keep, z[(i + 1) % 3] * keep
                    if da >= 0: poly.append(a)
                    if da * db < 0: poly.append(a + (b - a) * (da / (da - db)))
                for i in range(1, len(poly) - 1): out.append([poly[0], poly[i], poly[i + 1]])
    return mesh(A), mesh(C)
def mesh(T):
    T = np.array(T, float).reshape(-1, 3, 8); r = dict(normalized_uvs=True)
    if not len(T): return dict(r, positions=[], normals=[], uvs=[], polys=[])
    ix = []
    for k, s, d in (('positions', slice(0, 3), 5), ('normals', slice(3, 6), 4), ('uvs', slice(6, 8), 6)): u, w = np.unique(np.round(T[..., s].reshape(-1, s.stop - s.start), d), axis=0, return_inverse=True); r[k] = u.tolist(); ix.append(w.reshape(-1, 3))
    e = np.stack(ix, 2); r['polys'] = np.concatenate([e, e[:, 2:3]], 1).tolist(); return r

AXIS = dict(aug=0, bizon=0, l96a1=0, svd=0, sv98=0, rpd=1)          # модели стояли мимо оси (РПД — под углом 4°): 0 — сдвинуть, 1 — повернуть по стволу
def straight(pack, g):
    geo = pp.load(pack, g); bones = geo['minecraft:geometry'][0]['bones']; B = {b['name']: b for b in bones}; X = cloud(tris(B, ('mag_standard', 'bullet')), 11); e = X[:, 2].min(); mid = lambda a, b, y=None: (lambda q: (q[:, 0].min() + q[:, 0].max()) / 2)(X[(X[:, 2] > a) & (X[:, 2] < b) & ((abs(X[:, 1] - y) < .22) if y else True)]) if ((X[:, 2] > a) & (X[:, 2] < b) & ((abs(X[:, 1] - y) < .22) if y else True)).sum() > 6 else np.nan
    if AXIS[g]:
        y = 7.8; zs = np.arange(e + 3, -18, .6); xs = np.array([mid(z - .3, z + .3, y) for z in zs]); ok = ~np.isnan(xs); zs, xs = zs[ok], xs[ok]; k, c = np.polyfit(zs, xs, 1); r = abs(xs - k * zs - c) < .12; k, c = np.polyfit(zs[r], xs[r], 1)
    else: k, c = 0., mid(e, e + 1.2)
    a = np.arctan(k); M = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]]); z0 = 0.
    for b in bones:
        m = b.get('poly_mesh')
        if g in ('aug', 'l96a1') and b['name'].startswith('sight'): continue             # их прицельные уже стоят по оси
        if m and m['polys']:
            P = np.array(m['positions'], float); keep = np.zeros(len(P), bool)
            if g in ('aug', 'l96a1') and b['name'] == 'lower':
                _, k = ap.parts_of(m); q = np.array(m['polys'])[:, :, 0]
                for i in np.unique(k):
                    v = np.unique(q[k == i]); lo, hi = P[v].min(0), P[v].max(0)
                    if abs(lo[0] + hi[0]) < .06 and lo[1] > (9.9 if g == 'l96a1' else 10.4): keep[v] = True      # лапки прицельных
                print(g, 'точек лапок', keep.sum())
            P[~keep, 0] -= c; m['positions'] = (P @ M.T).round(5).tolist(); m['normals'] = (np.array(m['normals'], float) @ M.T).round(4).tolist()
    B['iron_view']['pivot'][0] = 0.0
    if g == 'rpd':                                                         # мушка ниже целика на 0,6: вытянуть основание, глаз — на линию
        m = B['lower']['poly_mesh']; m['positions'] = [[x, 8.6 + (y - 8.6) * 1.45 if z < -30.3 and y > 8.6 else y, z] for x, y, z in m['positions']]; B['iron_view']['pivot'][1] = 10.5
    print(g, 'ось: сдвиг', round(c, 2), 'поворот', round(np.degrees(a), 2)); pp.save(pack, g, geo)
def mp7(pack):
    """у модели был свой фонарь на правом боку — снят, теперь фонари ставятся на планку"""
    geo = pp.load(pack, 'mp7'); pm = {b['name']: b for b in geo['minecraft:geometry'][0]['bones']}['lower']['poly_mesh']; P, c = ap.parts_of(pm); Q = np.array(pm['polys']); keep = np.ones(len(Q), bool)
    for k in np.unique(c):
        p = P[Q[c == k][:, :, 0].ravel()]; lo, hi = p.min(0), p.max(0)
        if lo[0] < -1.4 and (hi[0] < -.9 or (lo[1] < 2.6 and lo[2] > -1.2)): keep[c == k] = False
    # планка справа была в тени фонаря — вместо неё зеркало левой
    box = lambda k: (lambda p: (p.min(0), p.max(0)))(P[Q[c == k][:, :, 0].ravel()]); M = []
    for k in np.unique(c):
        lo, hi = box(k)
        if hi[0] < -.55 and lo[1] > 5.1 and hi[1] < 6.8 and lo[2] > -6 and hi[2] < -.7: keep[c == k] = False
        if lo[0] > .55 and lo[1] > 5.1 and hi[1] < 6.8 and lo[2] > -6 and hi[2] < -.7: M += Q[c == k].tolist()
    print('mp7 снято граней', (~keep).sum(), 'зеркало', len(M)); l = ap.slim(dict(pm, polys=M)); l['positions'] = [[-x, y, z] for x, y, z in l['positions']]; l['normals'] = [[-x, y, z] for x, y, z in l['normals']]; l['polys'] = [[q[2], q[1], q[0], q[0]] if q[3] == q[2] else q[::-1] for q in l['polys']]; new = ap.join(ap.slim(dict(pm, polys=Q[keep].tolist())), l); pm.update(new); pp.save(pack, 'mp7', geo)

RAILS = dict(ak74m=(.05, .17), aks74u=(.03, .28), rpk=(.02, .755))
def akrail(pack, g):
    """боковая планка АКМ и на другие «калаши»: та же деталь zone:akm_rail, прицел — только на неё (stalrefit Rail)"""
    A = {b['name']: b for b in pp.load(pack, 'akm')['minecraft:geometry'][0]['bones']}; m = A['akm_rail']['poly_mesh']; q = np.array(m['polys'])[:, :, 0]; P = np.array(m['positions'], float); T = np.concatenate([P[q[:, [0, 1, 2]]], P[q[q[:, 3] != q[:, 2]][:, [0, 2, 3]]]]) + [RAILS[g][0], RAILS[g][1], 0]
    geo = pp.load(pack, g); bones = geo['minecraft:geometry'][0]['bones']; B = {b['name']: b for b in bones}
    if 'akm_rail' in B: return
    after(bones, 'attachment_adapter', dict(name='akm_rail', parent='attachment_adapter', pivot=[0, 9, 0])); B['stock_default']['name'] = 'stock_fixed'; y = A['scope_pos']['pivot'][1] + RAILS[g][1]; p = B['scope_pos']['pivot']; d = [0, y - p[1], 1.5 - p[2]]
    for n in ('scope_pos', 'refit_scope_view'): B[n]['pivot'] = [round(a + b, 4) for a, b in zip(B[n]['pivot'], d)]
    after(bones, 'scope_pos', dict(name='rail_pos', parent=B['scope_pos']['parent'], pivot=[0, y - .29, 3.6])); pp.save(pack, g, geo)
    area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1).sum() / 2; W = cv2.imread(f'{pack}/assets/zone/textures/gun/uv/{g}.png').shape[1]; ap.grow(pack, g, int(np.ceil(area * 80 ** 2 * 3.2 / (W * .8) / 32) * 32)); ap.add(pack, g, [(['akm_rail'], T, 'dark', 32)], dens=80)
    p = f'{pack}/data/zone/data/guns/{g}_data.json'; o = json.load(open(p)); o['allow_attachment_types'] += [] if 'stock' in o['allow_attachment_types'] else ['stock']; json.dump(o, open(p, 'w'), ensure_ascii=False, indent=1); p = f'{pack}/data/zone/tacz_tags/attachments/allow_attachments/{g}.json'; o = json.load(open(p)); json.dump(o + ([] if 'zone:akm_rail' in o else ['zone:akm_rail']), open(p, 'w'), indent=1)
    for l in ('ru_ru', 'en_us'): p = f'{pack}/assets/zone/lang/{l}.json'; o = json.load(open(p)); o['zone.attachment.akm_rail.name'] = 'Боковая планка АК'; o['zone.attachment.akm_rail.desc'] = 'Кронштейн с планкой над крышкой. Для АКМ, АК-74М, АКС-74У и РПК: без неё прицел не поставить.'; json.dump(o, open(p, 'w'), ensure_ascii=False, indent=1)


def after(bones, name, b): i = next(k for k, x in enumerate(bones) if x['name'] == name); bones.insert(i + 1, b)
def node(bones, B, name, parent, piv, rot=None):
    b = B.get(name)
    if not b: b = dict(name=name, parent=parent, pivot=piv); after(bones, 'muzzle_pos', b); B[name] = b
    b['pivot'] = [round(float(v), 4) for v in piv]
    if rot is not None: b['rotation'] = rot
    return b

def run(pack, g):
    geo = pp.load(pack, g); bones = geo['minecraft:geometry'][0]['bones']; B = {b['name']: b for b in bones}
    if 'attach_done' in B: print(g, 'уже'); return
    if g in AXIS or g == 'mp7': straight(pack, g) if g in AXIS else mp7(pack); geo = pp.load(pack, g); bones = geo['minecraft:geometry'][0]['bones']; B = {b['name']: b for b in bones}
    X = cloud(tris(B)); add = []; types = ['scope']; tags = []; par = B['muzzle_pos']['parent']
    if 'attachment_adapter' not in B: after(bones, 'mount', dict(name='attachment_adapter', parent=B['mount']['parent'], pivot=[0, 9, 0])); B = {b['name']: b for b in bones}
    if g in MZ:
        z, y, kind = MZ[g]; y0 = y or B['muzzle_pos']['pivot'][1]; near = X[(abs(X[:, 0]) < .8) & (abs(X[:, 1] - y0) < .5)]; end = near[:, 2].min(); z = end if z is None else z
        if y is None: q = X[(abs(X[:, 2] - z + .3) < .25) & (abs(X[:, 0]) < .95) & (abs(X[:, 1] - y0) < .85)] if z > end + .1 else X[(X[:, 2] < z + (.12 if kind == 'pistol' else .5)) & (abs(X[:, 0]) < .95) & (abs(X[:, 1] - y0) < .85)]; y = float(q[:, 1].min() + q[:, 1].max()) / 2
        if z > end + .1 and g != 'groza':
            back, front = clip(B['lower']['poly_mesh'], z, lambda c: np.hypot(c[0], c[1] - y) < 1.35 and c[2] < z); nf = len(front['polys'])
            if g == 'scarl': nf = 0                                       # диск на конце ствола — выбросить
            B['lower']['poly_mesh'] = back
            if nf: B['muzzle_default']['poly_mesh'] = front
        else: nf = 0
        q = X[(abs(X[:, 2] - end - .35) < .35) & (abs(X[:, 1] - y) < .8) & (abs(X[:, 0]) < 1.1)]; cx = float(q[:, 0].min() + q[:, 0].max()) / 2; cx = 0. if abs(cx) < .04 or abs(cx) > .2 else cx
        B['muzzle_pos']['pivot'] = [round(cx, 4), round(y, 4), round(z, 4)]
        if g in STOCKFH: import mods; s = getattr(mods, STOCKFH[g])()[0]; k = .92; [add.append((['muzzle_default'], np.concatenate(t) * S * k + [cx, y, z], m, 34)) for (_, m), t in s.P.items()]; end = z - 62 * S * k
        B['muzzle_flash']['pivot'] = [round(cx, 4), round(y, 4), round(float(end) - .75, 4)]; types.append('muzzle'); tags.append('#zone:muzzle_' + kind); print(g, 'дульное z', round(z, 2), 'y', round(y, 2), 'снято граней', nf, 'конец', round(float(end), 2))
    def rail(side, z, L, surf, name, z2=None):
        """surf — рассчитанная поверхность; планка на 9,4 мм выше неё"""
        lo, hi = surf; m = hi + 9.0 * S; add.append((name, side, z, m, (hi - lo) / S + 3, L)); return m
    def surface(ax, sg, a, z, w=.42, l=1.15):
        q = X[(abs(X[:, 1 - ax] - a) < w) & (abs(X[:, 2] - z) < l)]; h = q[:, ax] * sg; bins = [h[(abs(q[:, 2] - z - dz) < .3) & (abs(q[:, 1 - ax] - a - da) < .16)] for dz in (-.85, 0, .85) for da in (-.26, .26)]; m = [b.max() for b in bins if len(b)]; return min(m), max(m)
    if g in GRIP:
        z, k = GRIP[g]; lo, hi = surface(1, -1, 0, z); y = -hi if k == R else -rail('D', z, 46, (lo, hi), 'grip_adapter'); node(bones, B, 'grip_pos', par, [0, y, z]); types.append('grip'); tags += ['zone:bipod'] if g in BIPOD else ['#zone:grips', '#tacz:grip']; print(g, 'рукоятка z', z, 'y', round(y, 2), 'перепад', round(hi - lo, 2))
    if g in SIDE:
        z, y, k = SIDE[g][:3]; zl = SIDE[g][3] if len(SIDE[g]) > 3 else z
        for name, bone, side, sg, zz in (('laser_adapter', 'laser_pos', 'R', -1, z), ('light_adapter', 'extended_mag_pos', 'L', 1, zl)):
            if k == 'o':
                q = X[(abs(X[:, 2] - zz) < .5) & (abs(X[:, 0]) < 1.3) & (abs(X[:, 1] - y) < .3)]; r = float(abs(q[:, 0]).max()); m = r + 9.4 * S + .06; add.append((name, 'o', zz, m, r, y))
            else:
                lo, hi = surface(0, sg, y, zz); m = hi if k == R else rail(side, (y, zz), 46, (lo, hi), name)
            node(bones, B, bone, par, [sg * m, y, zz], [0, 0, 90 * sg]); print(g, bone, 'z', zz, 'вынос', round(m, 2), '' if k == 'o' else ('перепад', round(hi - lo, 2)))
        types += ['laser', 'extended_mag']; tags += ['#zone:lasers', '#zone:lights', '#tacz:ar_laser']
    if g in UNDER:
        z, k = UNDER[g]; lo, hi = surface(1, -1, 0, z, l=.8); y = -hi if k == R else -rail('D', z, 30, (lo, hi), 'laser_adapter'); node(bones, B, 'laser_pos', par, [0, y, z], [0, 0, 180]); types.append('laser'); tags.append('#zone:pistol_lasers'); print(g, 'подствольное z', z, 'y', round(y, 2))
    G = [a for a in add if isinstance(a[0], list)]
    for a in add:
        if isinstance(a[0], list): continue
        if a[1] == 'o':
            name, _, z, m, r, y = a; sd = 'R' if name == 'laser_adapter' else 'L'; sg = -1 if sd == 'R' else 1; c = [put(ring((r + .16) / S, (r - .05) / S, -7, 7, .8, 48), at=(0, 0, 0))]; c += [ex([(-9, -(r + .2) / S), (9, -(r + .2) / S), (9, -(r + .55) / S), (6, -(r + .7) / S), (-6, -(r + .7) / S), (-9, -(r + .55) / S)], -7, 7, .8)] + [put(t, 'x', (8.6, -(r + .42) / S, 0)) for t in socket(2.6, 1.6)]
            T = [np.asarray(t) * S + [0, y, z] for t in c] + [turn(t, sd, [sg * m, y, z]) for t in slab(34, 3)]
        else:
            name, side, at, m, deep, L = a; p = [0, -m, at] if side == 'D' else [-m if side == 'R' else m, at[0], at[1]]; T = [turn(t, side, p) for t in slab(L, min(deep, 22))]
        if name not in B: b = dict(name=name, parent='attachment_adapter', pivot=[0, 9, 0]); after(bones, 'attachment_adapter', b); B[name] = b
        G.append(([name], np.concatenate(T), 'dark', 32))
    after(bones, 'mount', dict(name='attach_done', parent=B['mount']['parent'], pivot=[0, 0, 0])); pp.save(pack, g, geo)
    if G:
        area = sum(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2 for _, t, _, _ in G); W = cv2.imread(f'{pack}/assets/zone/textures/gun/uv/{g}.png').shape[1]; ap.grow(pack, g, int(np.ceil(area * 84 ** 2 * 3.4 / (W * .8) / 32) * 32)); ap.add(pack, g, G, dens=84)
    D = f'{pack}/data/zone'; p = f'{D}/data/guns/{g}_data.json'; o = json.load(open(p)); o['allow_attachment_types'] = types + (['stock'] if 'stock' in o.get('allow_attachment_types', []) else []); json.dump(o, open(p, 'w'), ensure_ascii=False, indent=1)
    p = f'{D}/tacz_tags/attachments/allow_attachments/{g}.json'; o = [t for t in json.load(open(p)) if t not in ('#tacz:grip', '#tacz:ar_laser', '#tacz:ammo_mod_no_he')]; json.dump(o + [t for t in tags if t not in o], open(p, 'w'), indent=1)

def hands(pack, g):
    """куда переходит левая кисть, когда стоит рукоятка: lefthand_rest — где она лежит в покое, lefthand_grip — кулак на рукоятке (stalrefit LeftHandMixin). У MP7 рукоятка своя — кисть на ней всегда"""
    import pistol_anim as pa
    H = pa.Gun(pack, g).hand['left']; h, sh = np.array(H['h'], float), np.array(H['sh'], float); d = (h - sh) / np.linalg.norm(h - sh); geo = pp.load(pack, g); bones = geo['minecraft:geometry'][0]['bones']; B = {b['name']: b for b in bones}
    c = [0, 3.0, -3.55] if g == 'mp7' else np.array(B['grip_pos']['pivot']) + [.05, -2.55, 0]; t = np.array(c) + d * 1.75
    for n, v in (('lefthand_rest', h), ('lefthand_always' if g == 'mp7' else 'lefthand_grip', t)): node(bones, B, n, B['muzzle_pos']['parent'], v)
    pp.save(pack, g, geo); print(g, 'кисть', h.round(2), '->', t.round(2))

def tags(pack):
    import mods; D = f'{pack}/data/zone/tacz_tags/attachments'; w = lambda n, o: json.dump([f'zone:{x}' for x in o], open(f'{D}/{n}.json', 'w'), indent=1); A = list(mods.ALL)
    w('grips', [x for x in A if x.startswith('grip') or x == 'bipod']); w('lasers', ['laser_red', 'laser_green', 'laser_box', 'laser_combo']); w('pistol_lasers', ['laser_pistol', 'light_pistol', 'combo_pistol']); w('lights', ['light_tube', 'light_mini', 'light_old'])
    for k, v in KIND.items(): w('muzzle_' + k, v)

if __name__ == '__main__':
    P = sys.argv[1]; tags(P)
    for f in sorted(glob.glob(f'{P}/data/zone/data/guns/*_data.json')):
        g = os.path.basename(f)[:-10]
        if len(sys.argv) > 2 and g not in sys.argv[2].split(','): continue
        if g in MZ or g in GRIP or g in SIDE or g in UNDER: run(P, g)
        if g in RAILS: akrail(P, g)
        if (g in GRIP and g not in BIPOD) or g == 'mp7': hands(P, g)
