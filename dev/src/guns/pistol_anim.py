"""Анимации пистолетов из CC BY-моделей (движения оружия, магазина и кистей), руки — наши.
Работает по собранному паку (исходники самих пистолетов не нужны):
  python3 pistol_anim.py <пак> <animated_pistol/scene.gltf> <fps_pistol_animations/scene.gltf> [ид,ид]
Источники: «animated pistol» — DJMaesen (Beretta, Desert Eagle, доставание/убирание у всех), «FPS pistol animations» — Cransh (USP).
Система: «опорная» — мир исходника в позе покоя, оружие неподвижно; S переводит её в кости пушки (z вперёд → −z)."""
import sys, os, json, copy, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import gltf_anim as ga, handpose, packpatch as pp
from val_anim import ch
F = np.diag([1.0, 1.0, -1.0]); Z3 = [0, 0, 0]

class Src:
    """gun — узел корпуса, slide, mag; wrist/elbow {'left','right'}; fps — для перевода кадров; idle — (клип, t);
    anchor — низ магазина в мире покоя (он ляжет на низ рукояти пушки); level — выровнять ствол (модель держат с наклоном)"""
    def __init__(s, path, gun, slide, mag, wrist, elbow, idle, anchor, k):
        s.path = path; s.r = r = ga.Rig(path); n = r.name; s.gun, s.slide, s.mag = n[gun], n[slide], n[mag]; s.k = k
        s.wrist = {a: n[b] for a, b in wrist.items()}; s.elbow = {a: n[b] for a, b in elbow.items()}
        kids = {}
        for c, p in r.parent.items(): kids.setdefault(p, []).append(c)
        def desc(i): return [x for c in kids.get(i, []) for x in [c] + desc(c)]
        s.fing = {a: [i for i in desc(b) if '_end' not in r.N[i].get('name', '')] for a, b in s.wrist.items()}
        s.idle = idle; s.W0 = r.world(*idle); s.G0 = s.W0[s.gun]; s.a = np.array(anchor, float); s.R = np.eye(3)
    def level(s, clip, t_back):
        """ось ствола — по ходу затвора между покоем и t_back, «верх» — ось шахты без боковой составляющей"""
        W = s.r.world(clip, t_back); D = s.G0 @ np.linalg.inv(W[s.gun]) @ W[s.slide]
        f = s.W0[s.slide][:3, 3] - D[:3, 3]; f /= np.linalg.norm(f); u = s.G0[:3, 1] / np.linalg.norm(s.G0[:3, 1])
        u = u - f * (u @ f); u /= np.linalg.norm(u); s.R = np.array([np.cross(u, f), u, f]); return s
    def frame(s, clip, t):
        W = s.r.world(clip, t); Q = s.G0 @ np.linalg.inv(W[s.gun])                # мир → опорная (оружие неподвижно)
        o = {'Rroot': ga._ortho(W[s.gun] @ np.linalg.inv(s.G0))[:3, :3], 'da': (W[s.gun] @ np.linalg.inv(s.G0) @ np.r_[s.a, 1])[:3] - s.a}
        for nm, j in (('slide', s.slide), ('mag', s.mag)): o[nm] = ga._ortho(Q @ W[j] @ np.linalg.inv(s.W0[j]))
        for side in ('left', 'right'):
            P = lambda i: (Q @ W[i])[:3, 3]
            w = P(s.wrist[side]); o[side] = (np.mean([P(i) for i in s.fing[side]] + [w], 0), w - P(s.elbow[side]),
                                            ga._ortho(Q @ W[s.wrist[side]])[:3, :3])
        return o

class Gun:
    def __init__(s, pack, gid):
        s.gid = gid; s.geo = pp.load(pack, gid); g = s.geo['minecraft:geometry'][0]; s.B = {b['name']: b for b in g['bones']}
        s.bones = {b['name']: {'pivot': b.get('pivot', Z3), 'parent': b.get('parent')} for b in g['bones']}
        s.anim = json.load(open(os.path.join(pack, 'assets/zone/animations', gid + '.animation.json')))
        idle = s.anim['animations']['static_idle']['bones']; fk = handpose.FK(s.bones); s.hand = {}
        for side in ('left', 'right'):
            p = idle[side + 'hand']; h, sh, palm = fk.arm(side, {side + 'hand': p})
            s.hand[side] = dict(pose=p, h=h, sh=sh, palm=palm, x=np.array(list(p['rotation']) + list(p['position']) + [p['scale'][1]], float))

def rot_between(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = a @ b
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c + 1e-9)

def port(G, S, clip, t0, t1, O, speed=1.0, slide=0.0, slide_k=None, mag=False, kr=None, hands=True, z0=True, z1=True, step=0.05, tilt=0.0, lead=0.0, fade=4.0, rot_k=1.0, away=None):
    """кусок клипа [t0,t1] → анимация. O — низ рукояти пушки (кости); slide — ход затвора пушки, px (0 — не двигать);
    kr — px на метр для движения оружия целиком; tilt — доп. наклон шахты магазина, °; lead — время входа из позы покоя;
    away — {'left'/'right': сдвиг кисти вдали от покоя} (кисть у магазина / рукоятки затвора), без ключа 'right' правая всегда на рукояти"""
    k = S.k; kr = k * 0.55 if kr is None else kr; back = t1 < t0; L = abs(t1 - t0) / speed + lead
    M = F @ S.R; S4 = np.eye(4); S4[:3, :3] = k * M; S4[:3, 3] = O - k * M @ S.a; Si = np.linalg.inv(S4)
    ct, st = np.cos(np.radians(tilt)), np.sin(np.radians(tilt)); X = np.eye(4); X[:3, :3] = [[1, 0, 0], [0, ct, -st], [0, st, ct]]; X[:3, 3] = O - X[:3, :3] @ O
    src = lambda t: t0 + (max(t - lead, 0)) * speed * (-1 if back else 1)
    def at(t): return S.frame(clip, src(t))
    f0 = S.frame(*S.idle); ts = [0.0] + [round(float(x), 4) for x in np.arange(lead or 1 / 30, L - 1e-3, 1 / 30)] + [round(L, 4)]
    if lead: ts = [t for t in ts if t == 0 or t >= lead - 1e-6]
    rest = lambda t: (t == 0 and z0) or (abs(t - ts[-1]) < 1e-6 and z1)
    B = {}; rr, rp, sl, mr, mp = [], [], [], [], []
    full = max(np.linalg.norm(S.frame(c, tt)['slide'][:3, 3] - f0['slide'][:3, 3]) for c, tt in S.full)
    for t in ts:
        if rest(t): rr.append((t, Z3)); rp.append((t, Z3))
        f = None if rest(t) and not (slide or mag) else at(t)
        if not rest(t):
            D = np.eye(4); R = F @ f['Rroot'] @ F
            if rot_k != 1: a_ = ga._euler(R); R = None; rr.append((t, [v * rot_k for v in a_])); D = None
            else:
                D[:3, :3] = R; D[:3, 3] = O - R @ O + kr * F @ f['da']; r_, p_ = ga._bone_ch(D, G.bones['root']['pivot']); rr.append((t, r_)); rp.append((t, p_))
            if D is None: rp.append((t, (kr * F @ f['da']).tolist()))
        if slide:
            d = np.linalg.norm(f['slide'][:3, 3] - f0['slide'][:3, 3]) / full
            sl.append((t, [0, 0, slide * d * (1 if slide_k is None else slide_k)]))
        if mag:
            if rest(t): mr.append((t, Z3)); mp.append((t, Z3)); continue
            D = X @ ga._ortho(S4 @ f['mag'] @ Si) @ np.linalg.inv(X); r_, p_ = ga._bone_ch(D, G.bones['mag_and_bullet']['pivot']); mr.append((t, r_)); mp.append((t, p_))
    def unwrap(ks):
        out = []; last = None
        for t, r in ks:
            r = list(r)
            if last: r = [v - 360 * round((v - l) / 360) for v, l in zip(r, last)]
            out.append((t, r)); last = r
        return out
    B['root'] = {'rotation': ch(unwrap(rr), False), 'position': ch(rp, False)}
    if slide: B['bolt'] = {'position': ch(sl, False)}
    if mag: B['mag_and_bullet'] = {'rotation': ch(unwrap(mr), False), 'position': ch(mp, False)}
    if hands:
        hs = [t for i, t in enumerate(ts) if i % max(1, round(step * 30)) == 0 or t == ts[-1]]
        for side in ('left', 'right'):
            H = G.hand[side]; T = lambda p: (S4 @ np.r_[p, 1])[:3]; b0 = T(f0[side][0]); off = H['h'] - b0; keys = []; x = H['x']
            if os.environ.get('GUNDBG'): print(G.gid, side, 'кисть наша', H['h'].round(2), 'исходника', b0.round(2))
            for t in hs:
                if rest(t): keys.append((t, H['pose'])); x = H['x'].copy(); continue
                f = at(t); p, dr, Rw = f[side]; q = T(p); d = np.linalg.norm(q - b0)
                aw = (away or {}).get(side); w = 1.0 if side == 'right' and aw is None else float(np.clip(1 - d / fade, 0, 1)); w = w * w * (3 - 2 * w)
                hpos = q + off * w + (0 if aw is None else np.asarray(aw, float) * (1 - w))
                Rd = rot_between(M @ f0[side][1], M @ dr); arm = Rd @ (H['sh'] - H['h'])
                Rr = M @ Rw @ f0[side][2].T @ M.T
                if side == 'right' and aw is None: hpos = H['h']
                if d < 0.12 and np.degrees(np.arccos(np.clip((np.trace(Rd) - 1) / 2, -1, 1))) < 1.5: keys.append((t, H['pose'])); x = H['x'].copy(); continue
                pose, fit, h_, s_, x = handpose.solve(G.bones, side, hpos, hpos + arm, Rr @ H['palm'], x); keys.append((t, pose))
            last = None; ks = []
            for t, p in keys:
                p = copy.deepcopy(p)
                if last: p['rotation'] = [v - 360 * round((v - l) / 360) for v, l in zip(p['rotation'], last)]
                last = p['rotation']; ks.append((t, p))
            B[side + 'hand'] = {c: ch([(t, p[c]) for t, p in ks], False) for c in ('rotation', 'position', 'scale')}
            G.hand[side]['x'] = H['x']
    else:
        pass
    return {'loop': False, 'animation_length': round(L, 4), 'bones': B}

def then(A, C, ta):
    """A до момента ta, затем C (обе начинают и кончают в покое)"""
    import anim_gen
    out = {'loop': False, 'animation_length': round(ta + C['animation_length'], 4), 'bones': {}}
    for b in set(A['bones']) | set(C['bones']):
        out['bones'][b] = {}
        for c in set(A['bones'].get(b, {})) | set(C['bones'].get(b, {})):
            d = {}
            for k, v in A['bones'].get(b, {}).get(c, {}).items():
                if float(k) < ta - 1e-6: d[k] = v
            for k, v in C['bones'].get(b, {}).get(c, {}).items(): d['%.4f' % (float(k) + ta)] = v
            out['bones'][b][c] = d
    return out

def sources(dj, cr):
    A = Src(dj, 'pistol', 'slide', 'mag', {'left': 'L_wrist_03', 'right': 'R_wrist_028'}, {'left': 'L_elbow_01', 'right': 'R_elbow_026'}, ('allanimations', 0.0), (0, -0.03, 0.155), 42.4)
    A.full = [('allanimations', 1.0)]
    C = Src(cr, 'PBody_058', 'Rif_059', 'Pmag_061', {'left': 'Hand_L_016', 'right': 'Hand_R_038'}, {'left': 'Forearm_L_04', 'right': 'Forearm_R_010'}, ('FPS_Pistol_Idle', 0.0), (0, 0, 0), 40.0)
    C.full = [('FPS_Pistol_Reload_full', 0.5)]; C.level('FPS_Pistol_Reload_full', 0.5); C.a = C.R.T @ np.array([-0.107, -0.061, 0.352])
    return A, C

# ---------- детали, которых у пушек не было ----------
def ext_atlas(G, pack, img, size=1024):
    """дописать картинку снизу атласа (все uv пушки пересчитаны); → функция uv картинки (v вниз) → uv атласа (v вверх)"""
    p = os.path.join(pack, 'assets/zone/textures/gun/uv', G.gid + '.png'); a = cv2.imread(p, cv2.IMREAD_UNCHANGED); h, w = a.shape[:2]
    im = cv2.resize(img[..., :3], (size, size), interpolation=cv2.INTER_AREA); st = np.zeros((size, w, a.shape[2]), np.uint8)
    if a.shape[2] == 4: st[..., 3] = 255
    st[:, :size, :3] = im; cv2.imwrite(p, np.vstack([a, st])); H = h + size; k = h / H
    for b in G.B.values():
        if b.get('poly_mesh'): b['poly_mesh']['uvs'] = [[u, 1 - (1 - v) * k] for u, v in b['poly_mesh']['uvs']]
    d = G.geo['minecraft:geometry'][0]['description']
    if 'texture_height' in d: d['texture_height'] = d['texture_height'] * H / h
    return lambda uv: np.c_[uv[:, 0] * size / w, 1 - (h + uv[:, 1] * size) / H]

def mesh_of(G, bone):
    pm = G.B[bone].setdefault('poly_mesh', {'normalized_uvs': True, 'positions': [], 'normals': [], 'uvs': [], 'polys': []}); return pm

def add_tris(G, bone, P, N, U, idx):
    """треугольники (система костей) в кость, двусторонне; обход — по нормалям, как у остальных мешей"""
    pm = mesh_of(G, bone); o, no, uo = len(pm['positions']), len(pm['normals']), len(pm['uvs']); n = len(P)
    N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
    pm['positions'] += P.round(5).tolist(); pm['normals'] += N.round(4).tolist() + (-N).round(4).tolist(); pm['uvs'] += U.round(6).tolist()
    for t in idx:
        g = np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]])
        if g @ N[t].sum(0) < 0: t = t[::-1]
        a, b, c = [[int(o + i), int(no + i), int(uo + i)] for i in t]; A, B_, C_ = [[int(o + i), int(no + n + i), int(uo + i)] for i in t]
        pm['polys'] += [[a, b, c, c], [A, C_, B_, B_]]

def dj_mag(G, pack, S, O, sy=1.0, tilt=0.0, sx=1.0):
    """магазин из «animated pistol» — в mag_standard, патроны в нём — в bullet (у пустого пистолета спрятаны, см. build)"""
    import srcview as sv
    g = S.r.g; mat = 0; tex = cv2.imread(os.path.join(os.path.dirname(S.path), 'textures/beretta_baseColor.png')); f = ext_atlas(G, pack, tex)
    ct, st = np.cos(np.radians(tilt)), np.sin(np.radians(tilt)); X = np.array([[1, 0, 0], [0, ct, -st], [0, st, ct]])
    names = {'mag_beretta_0', 'shell_beretta_0', 'bullet_2_2_beretta_0', 'shell_1_2_beretta_0', 'bullet_beretta_0'}
    for d in sv.prims(S.r):
        if S.r.N[d['node']]['name'] not in names: continue
        W = S.W0[d['node']]; P = d['P'] @ W[:3, :3].T + W[:3, 3]; N = d['N'] @ np.linalg.inv(W[:3, :3])
        P = ((P - S.a) * S.k) @ F * [sx, sy, 1]; add_tris(G, 'mag_standard' if S.r.N[d['node']]['name'].startswith('mag') else 'bullet', P @ X.T + O, N @ F @ X.T, f(d['U'] % 1.0), d['idx'].reshape(-1, 3))

def move_polys(G, a, b, sel):
    """грани кости a, для которых sel(центр, цвет?) — в кость b"""
    pa, pb = G.B[a]['poly_mesh'], mesh_of(G, b); P = np.array(pa['positions']); o, no, uo = len(pb['positions']), len(pb['normals']), len(pb['uvs'])
    C = np.array([P[[c[0] for c in q]].mean(0) for q in pa['polys']]); m = sel(C, pa); keep = []; mp, mn, mu = {}, {}, {}; n = 0
    def r(d, src, dst, i):
        if i not in d: d[i] = len(dst); dst.append(list(src[i]))
        return d[i]
    for q, y in zip(pa['polys'], m):
        if not y: keep.append(q); continue
        pb['polys'].append([[r(mp, pa['positions'], pb['positions'], c[0]), r(mn, pa['normals'], pb['normals'], c[1]), r(mu, pa['uvs'], pb['uvs'], c[2])] for c in q]); n += 1
    pa['polys'] = keep; return n

def comp_sel(G, bone, boxes):
    """грани связных кусков, чьи границы совпали с одной из коробок (мин, макс) ±0.03"""
    pm = G.B[bone]['poly_mesh']; P = np.array(pm['positions']); par = list(range(len(P)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for q in pm['polys']:
        for c in q[1:]: par[f(c[0])] = f(q[0][0])
    root = np.array([f(q[0][0]) for q in pm['polys']]); vr = np.array([f(i) for i in range(len(P))]); ok = set()
    for r_ in set(root):
        Q = P[vr == r_]
        if any(np.abs(Q.min(0) - lo).max() < 0.03 and np.abs(Q.max(0) - hi).max() < 0.03 for lo, hi in boxes): ok.add(r_)
    return lambda C, _: np.array([r_ in ok for r_ in root])

def tex_lum(G, pack, bone):
    tex = cv2.imread(os.path.join(pack, 'assets/zone/textures/gun/uv', G.gid + '.png'))[..., :3].mean(2); h, w = tex.shape; pm = G.B[bone]['poly_mesh']; U = np.array(pm['uvs'])
    c = np.array([U[[k[2] for k in q]].mean(0) for q in pm['polys']]); return tex[np.clip(((1 - c[:, 1]) * h).astype(int), 0, h - 1), np.clip((c[:, 0] * w).astype(int), 0, w - 1)]

def box(G, bone, lo, hi, uv):
    lo, hi = np.array(lo, float), np.array(hi, float)
    for ax in range(3):
        for sg in (0, 1):
            a, b = [i for i in range(3) if i != ax]; P = []
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)): p = lo.copy(); p[ax] = (lo, hi)[sg][ax]; p[a] = (lo, hi)[u][a]; p[b] = (lo, hi)[v][b]; P.append(p)
            n = np.zeros(3); n[ax] = 2 * sg - 1; add_tris(G, bone, np.array(P), np.repeat(n[None], 4, 0), np.repeat(np.array(uv, float)[None], 4, 0), np.array([[0, 1, 2], [0, 2, 3]]))

def dark_uv(G, pack):
    """точка атласа со спокойным тёмным металлом (для заглушек)"""
    tex = cv2.imread(os.path.join(pack, 'assets/zone/textures/gun/uv', G.gid + '.png'))[..., :3].astype(np.float32); h, w = tex.shape[:2]
    pm = G.B['lower']['poly_mesh']; U = np.array(pm['uvs']); c = np.array([U[[k[2] for k in q]].mean(0) for q in pm['polys'][::7]])
    px = tex[np.clip(((1 - c[:, 1]) * h).astype(int), 0, h - 1), np.clip((c[:, 0] * w).astype(int), 0, w - 1)]; l = px.mean(1); return c[np.argmin(np.abs(l - np.percentile(l, 40)))]

def prep(G, pack, A):
    """разделить/достроить подвижные части"""
    if G.gid == 'beretta':
        n = move_polys(G, 'lower', 'mag_standard', comp_sel(G, 'lower', [((-0.44, 0.97, 4.12), (0.44, 0.98, 5.63))]))
        dj_mag(G, pack, A, np.array([0, 0.62, 4.7]), sx=0.95); print('beretta: заглушка шахты → магазин', n)
    if G.gid == 'deagle':   # ствол у «Орла» неподвижен: он был в затворе
        print('deagle: ствол → корпус', move_polys(G, 'bolt', 'lower', comp_sel(G, 'bolt', [((-0.87, 6.55, -5.77), (0.71, 8.65, 1.95)), ((-0.03, 7.74, 1.04), (0.17, 7.94, 1.13))])))
    if G.gid == 'usp':
        duv = dark_uv(G, pack); pp.cut_z(G.geo, 7.17, (-2, 2, 0, 10), ('lower',), ax=1); pp.cut_z(G.geo, 2.43, (-2, 2, 0, 4), ('lower',), ax=1)
        lum = tex_lum(G, pack, 'lower')
        def slide(C, pm):
            P = np.array(pm['positions']); key = {}; K = [[key.setdefault(tuple(np.round(P[c[0]], 3)), len(key)) for c in q] for q in pm['polys']]
            V = [P[[c[0] for c in q]] for q in pm['polys']]                     # курок: всё узкое сзади, что связано с выступающим за кожух
            nar = np.array([np.abs(v[:, 0] + 0.03).max() < 0.17 and v[:, 2].min() > 5.45 and v[:, 1].min() > 7.1 and v[:, 1].max() < 8.05 for v in V])
            ham = np.array([(v[:, 2] - 6.02 + (v[:, 1] - 7.17) * 0.34).max() > 0.06 for v in V]) & (C[:, 1] > 7.17); known = set(x for q, h_ in zip(K, ham) if h_ for x in q)
            for _ in range(12):
                add = np.array([n_ and not h_ and any(x in known for x in q) for q, n_, h_ in zip(K, nar, ham)])
                if not add.any(): break
                ham |= add; known |= set(x for q, a_ in zip(K, add) if a_ for x in q)
            bar = (np.hypot(C[:, 0] + 0.03, C[:, 1] - 7.71) < 0.345) & (C[:, 2] < 4.0)
            port = (lum > 110) & (C[:, 2] > 0.35) & (C[:, 2] < 2.25) & ((C[:, 0] < -0.3) | (C[:, 1] > 8.1)) & (C[:, 1] > 7.3)
            return (C[:, 1] > 7.17) & ~ham & ~bar & ~port
        n = move_polys(G, 'lower', 'bolt', slide)
        pm = G.B['lower']['poly_mesh']; P = pm['positions']; done = set(); l2 = tex_lum(G, pack, 'lower'); C2 = np.array([np.mean([P[k[0]] for k in q], 0) for q in pm['polys']])
        tube = np.nonzero((np.hypot(C2[:, 0] + 0.03, C2[:, 1] - 7.71) < 0.32) & (l2 > 100) & (l2 < 165) & (C2[:, 2] < 0))[0]; steel = pm['polys'][tube[len(tube) // 2]][0][2]      # патронник чуть глубже кожуха — не мерцает, когда затвор сдвинут
        for q in pm['polys']:
            c = np.mean([P[k[0]] for k in q], 0)
            if c[1] > 7.3 and 0.3 < c[2] < 2.3 and np.hypot(c[0] + 0.03, c[1] - 7.71) > 0.345:
                for k in q:
                    k[2] = steel                                               # был белый — сталь, как у ствола
                    if k[0] not in done: done.add(k[0]); P[k[0]] = [-0.03 + (P[k[0]][0] + 0.03) * 0.9, 7.7 + (P[k[0]][1] - 7.7) * 0.93, P[k[0]][2]]
        m = move_polys(G, 'lower', 'mag_standard', lambda C, _: (C[:, 1] < 2.43) & (C[:, 2] > 3.62) & (C[:, 2] < 5.8))
        box(G, 'lower', (-0.5, 6.95, -2.95), (0.5, 7.12, 2.7), duv)                 # верх рамки под затвором
        dj_mag(G, pack, A, np.array([0, 2.3, 4.72]), sy=0.82); print('usp: затвор', n, 'донце магазина', m)

CFG = {'beretta': dict(O=(0, 0.7, 4.7), slide=2.15, swap=0.55), 'usp': dict(O=(0, 2.25, 4.72), slide=2.0, swap=0.78), 'deagle': dict(O=(-0.08, 1.5, 4.3), slide=2.2, k=45.0, swap=0.6)}

def build(pack, gid, A, C):
    G = Gun(pack, gid); c = CFG[gid]; O = np.array(c['O'], float); prep(G, pack, A); an = G.anim['animations']; al = 'allanimations'; fr = 1 / 30
    A.k = c.get('k', 42.4); sl = c['slide']
    if gid == 'usp':
        tac = port(G, C, 'FPS_Pistol_Reload_easy', 0, 1.317, O, speed=0.72, mag=True); emp = port(G, C, 'FPS_Pistol_Reload_full', 0, 1.65, O, speed=0.72, slide=sl, mag=True)
        feed = {'tactical': 1.1 / 0.72, 'empty': 1.34 / 0.72}
    else:
        v = 0.9 if gid == 'deagle' else 1.0                                       # «Орёл» тяжелее — чуть медленнее
        tac = port(G, A, al, 12 * fr, 82 * fr, O, speed=v, mag=True); emp = port(G, A, al, 95 * fr, 175 * fr, O, speed=v, slide=sl, mag=True)
        feed = {'tactical': (51 - 12) * fr / v, 'empty': (152 - 95) * fr / v}
    an['draw'] = port(G, A, al, 187 * fr, 176 * fr, O, speed=0.75, z0=False, kr=A.k * 0.9); an['put_away'] = port(G, A, al, 176 * fr, 187 * fr, O, speed=0.95, z1=False, kr=A.k * 0.9)
    an['shoot'] = port(G, A, al, 0, 11 * fr, O, speed=1.7, slide=sl, hands=False, kr=A.k * 0.22)
    press = port(G, A, al, 196 * fr, 234 * fr, O, speed=0.85, slide=sl, slide_k=0.45, lead=0.4)      # проверка патронника
    old = an['inspect']; an['inspect_empty'] = old; an['inspect'] = then(old, press, 4.35)
    an['static_bolt_caught'] = {'loop': True, 'animation_length': 0.0417, 'bones': {'bolt': {'position': [0, 0, sl]}, 'bullet': {'scale': [0, 0, 0]}}}
    emp['bones']['bullet'] = {'scale': ch([(0, Z3), (c['swap'] - 0.01, Z3), (c['swap'], [1, 1, 1]), (emp['animation_length'], [1, 1, 1])], False)}   # новый магазин (за кадром) — с патронами
    an['reload_tactical'] = tac; an['reload_empty'] = emp
    for n in ('reload_tactical', 'reload_empty', 'inspect', 'inspect_empty'): an[n + '_xmag'] = an[n]
    pp.save(pack, gid, G.geo); json.dump(G.anim, open(os.path.join(pack, 'assets/zone/animations', gid + '.animation.json'), 'w'), separators=(',', ':'))
    p = os.path.join(pack, 'data/zone/data/guns', gid + '_data.json'); d = json.load(open(p))
    d['reload']['feed'] = {k: round(v, 3) for k, v in feed.items()}; d['reload']['cooldown'] = {'tactical': tac['animation_length'], 'empty': emp['animation_length']}
    json.dump(d, open(p, 'w'), ensure_ascii=False, indent=1); print(gid, d['reload'])

if __name__ == '__main__':
    pack, dj, cr = sys.argv[1:4]; A, C = sources(dj, cr)
    for gid in (sys.argv[4].split(',') if len(sys.argv) > 4 else ('beretta', 'usp', 'deagle')): build(pack, gid, A, C)
