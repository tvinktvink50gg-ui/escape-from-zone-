"""Броня Зоны: модели Meshy (7 основ) → посадка на торс персонажа, рукава на кости рук, уровни детализации, окраски, значки.
python3 build.py [ид …] → res/assets/stalarmor/{vest/<основа>.bin, textures/vest/<ид>.png, textures/item/<ид>.png}"""
import sys, os, json, struct, numpy as np, cv2
D = os.path.dirname(os.path.abspath(__file__)); G = os.environ.get('ARMOR_GLB', '/home/claude/w/armor'); sys.path[:0] = [D + '/../guns/tools', D + '/../guns', '/home/claude/w/face']
import packview as pv
OUT = D + '/pkg/assets/stalarmor'
def glb(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); B = b[28 + n:]
    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); c = dict(SCALAR=1, VEC2=2, VEC3=3)[a['type']]; return np.frombuffer(B, {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']], a['count'] * c, o).reshape(-1, c)
    pr = g['meshes'][0]['primitives'][0]; A = pr['attributes']; v = g['bufferViews'][g['images'][0]['bufferView']]; t = cv2.imdecode(np.frombuffer(B, np.uint8, v['byteLength'], v.get('byteOffset', 0)), 1)
    return acc(A['POSITION']).astype(float), acc(A['TEXCOORD_0']).astype(float), acc(pr['indices']).ravel().astype(int).reshape(-1, 3), t
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
HX, HZ = 4.5, 2.5                                              # полуразмеры торса в костюме, точки (1/16 блока)
# посадка: ax/az — внутренний полуразмер основы, zc — середина по глубине, top — внутренний верх плеч, bot — низ, h — длина в точках; box — насколько «квадратить» сечение; cut — рукава
B = dict(
    kora=dict(ax=.60, az=.44, zc=.0, top=.84, bot=-.93, h=10.9, box=1),
    carrier=dict(ax=.60, az=.31, zc=-.11, top=.85, bot=-.72, h=10.4, box=.35),
    rig=dict(ax=.52, az=.42, zc=.0, top=.81, bot=-.92, h=10.9, box=1),
    old=dict(ax=.62, az=.38, zc=-.09, top=.84, bot=-.93, h=11.0, box=1),
    scrap=dict(ax=.47, az=.33, zc=-.06, top=.70, bot=-.93, h=11.4, box=1),
    assault=dict(ax=.42, az=.30, zc=-.09, top=.68, bot=-.41, h=11.2, box=.9, arm=dict(sx=.43, sy=.66, ang=27, r=.155, pad=1.06)),
    sapper=dict(ax=.39, az=.28, zc=-.05, top=.66, bot=-.33, h=11.2, box=.9, arm=dict(sx=.44, sy=.62, ang=9, r=.15, pad=1.08)))
def arms(k, P, F):
    """рукав: грани снаружи линии проймы; → маска граней (0 торс, 1 правая рука, 2 левая)"""
    a = B[k].get('arm'); m = np.zeros(len(F), int)
    if not a: return m
    c = P[F].mean(1); x, y = np.abs(c[:, 0]), c[:, 1]; edge = np.where(y > .30, .405, .455) if k == 'assault' else np.where(y > .36, .405, np.where(y > -.02, .43, .425)); lo = .17 if k == 'assault' else -.45
    on = (x > edge) & (y > lo) & (y < .72); return np.where(on, np.where(c[:, 0] < 0, 1, 2), 0)
def fit(k, P, F, side):
    b = B[k]; Q = np.zeros_like(P); px = HX / b['ax']; pz = HZ / b['az']; py = b['h'] / (b['top'] - b['bot'])
    # --- торс
    u, v = P[:, 0] / b['ax'], (P[:, 2] - b['zc']) / b['az']; r2 = np.hypot(u, v); r4 = (u ** 4 + v ** 4) ** .25; f = 1 + (r2 / np.maximum(r4, 1e-6) - 1) * b['box']; low = ss(b['bot'] + .1, b['bot'] - .1, P[:, 1]); f = f * (1 - low) + low
    x, z = u * f * HX, -v * f * HZ; y = (b['top'] - P[:, 1]) * py - .9
    ax = np.abs(x); x = np.sign(x) * np.where(ax > HX + .25, HX + .25 + (ax - HX - .25) * (.32 if k == 'rig' else .5), ax)   # подсумки по бокам — не в руку
    y = np.where((ax > 2.) & (y < -1.0), -1.0 + (y + 1.0) * .35, y)               # лямки не торчат над плечами
    T = np.stack([x, y, z], 1)
    inn = (np.abs(x) < HX) & (np.abs(z) < HZ) & (y > .0) & (y < 11.5); dx, dz = HX - np.abs(x), HZ - np.abs(z); fr = np.minimum(dx, dz * 1.6); T[:, 0] = np.where(inn & (dx < dz * 1.6), np.sign(x) * (HX + .03), T[:, 0]); T[:, 2] = np.where(inn & (dx >= dz * 1.6), np.where(z >= 0, 1, -1) * (HZ + .03), T[:, 2])
    # --- рукава: ось рукава → ось руки
    a = b.get('arm'); R = {}
    if a:
        for s, sg in ((1, -1), (2, 1)):
            t = np.radians(a['ang']); q = P * np.array([sg, 1, 1]) - [a['sx'] + .05, a['sy'], b['zc'] + .02]; X = q[:, 0] * np.cos(t) + q[:, 1] * np.sin(t); Y = -q[:, 0] * np.sin(t) + q[:, 1] * np.cos(t); n = a['r']; u, v = (X - .02) / n, q[:, 2] / n / 1.05; r2 = np.hypot(u, v); r4 = (u ** 4 + v ** 4) ** .25; f = r2 / np.maximum(r4, 1e-6); hw = 2.45 * a['pad']; U, V = u * f * hw, v * f * hw
            ins = (np.abs(U) < 2.32) & (np.abs(V) < 2.32); d = np.maximum(np.abs(U), np.abs(V)); k_ = np.where(ins, 2.35 / np.maximum(d, .2), 1); U, V = U * k_, V * k_; U = np.where(U < -2.4, -2.4 + (U + 2.4) * .3, U)      # к торсу — тоньше
            R[s] = np.stack([sg * (U + 1.0), -Y * py * 1.0 - 2.35, -V], 1)              # кость руки: середина куба x=±1, верх y=−2
    return T, R
def norms(V, F):
    _, w = np.unique(np.round(V, 3), axis=0, return_inverse=True); w = w.ravel(); n = np.zeros((w.max() + 1, 3)); c = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for j in range(3): np.add.at(n, w[F[:, j]], c)
    n = n[w]; return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
def base(k):
    """→ [(кость, вершины треугольников [n*3, pos uv normal])]"""
    P, U, F, t = glb(f'{G}/{k}.glb'); side = arms(k, P, F); T, R = fit(k, P, F, side); out = []
    for s in (0, 1, 2):
        f = F[side == s]
        if not len(f): continue
        V = T if s == 0 else R[s]; f = f[:, [0, 2, 1]] if 0 else f; N = norms(V, f); out.append(({0: 1, 1: 2, 2: 3}[s], np.hstack([V[f].reshape(-1, 3), U[f].reshape(-1, 2), N[f].reshape(-1, 3)]).astype(np.float32)))
    return out, t
def lod(X, frac, err):
    from meshoptimizer.simplifier import lib; import ctypes; z, v_ = ctypes.c_size_t, ctypes.c_void_p; f = lib.meshopt_simplifyWithAttributes; f.restype = z; f.argtypes = [v_, v_, z, v_, z, z, v_, z, v_, z, v_, z, ctypes.c_float, ctypes.c_uint, v_]
    u, ix = np.unique(np.round(X, 4), axis=0, return_inverse=True); ix = ix.ravel().astype(np.uint32); u = np.ascontiguousarray(u, np.float32); P = np.ascontiguousarray(u[:, :3]); A = np.ascontiguousarray(u[:, 3:]); w = np.array([1.5, 1.5, .12, .12, .12], np.float32); d = np.zeros_like(ix); n = f(d.ctypes.data, ix.ctypes.data, len(ix), P.ctypes.data, len(P), 12, A.ctypes.data, 20, w.ctypes.data, 5, None, int(len(ix) * frac) // 3 * 3, err, 0, None); return u[d[:n]]
# ------------------------------------------------------------------ посадка на фигуру человека (stalface Body)
_SURF = {}
def surf():
    """поверхность одежды человека: торс и плечо в точках костей; самая толстая куртка"""
    if _SURF: return _SURF
    import body as BD; from scipy.spatial import cKDTree
    P = BD.make('olive', BD.OUTF['olive'], .35, geo=True); V, N, W_ = [], [], []
    for k, Q, U_, F, w, c, _ in P:
        if k != 'cloth': continue
        n = BD.normals(Q, F); i = np.unique(F[:, :, 0]); V.append(Q[i]); N.append(n[i]); W_.append(w[i])
    V, N, W_ = np.vstack(V), np.vstack(N), np.vstack(W_); t = (W_[:, 1] > .35) & (V[:, 1] < 13); a = W_[:, 2] > .5
    N[:] *= np.where(((V - [0, 6, 0]) * N * [1, 0, 1]).sum(1)[t].mean() < 0, -1, 1)
    _SURF.update(t=(V[t], N[t], cKDTree(V[t])), a=(V[a] - [-4.2, 1.7, 0], N[a], cKDTree(V[a] - [-4.2, 1.7, 0]))); return _SURF
def hug(X, S, gap, it=5):
    """вытолкнуть вещь наружу поверхности: соседние точки двигаются вместе, толщина и складки сохраняются"""
    from scipy.spatial import cKDTree; X = X.copy()
    for k in range(it):
        d, i = S[2].query(X, 5); w = 1 / (d + .05) ** 2; w /= w.sum(1, keepdims=True); p = (S[0][i] * w[..., None]).sum(1); n = (S[1][i] * w[..., None]).sum(1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6); sd = ((X - p) * n).sum(1); need = np.clip(gap - sd, 0, 3.2)
        r = 1.5 - k * .22; t = cKDTree(X); _, j = t.query(X, 40, distance_upper_bound=r); ok = j < len(X); j = np.where(ok, j, 0); e = need[j] * ok; m = e.max(1); D_ = (n[j] * (e ** 3)[..., None]).sum(1); D_ /= np.maximum(np.linalg.norm(D_, axis=1, keepdims=True), 1e-9); X += D_ * m[:, None] * (.9 if k < it - 1 else 1.)
    return X
def human_fit(k):
    P, U, F, t = glb(f'{G}/{k}.glb'); b = B[k]; side = arms(k, P, F); S = surf(); V = S['t'][0]; at = lambda y0, y1, m=None: V[(V[:, 1] > y0) & (V[:, 1] < y1)]
    c = at(3, 6); hx = np.percentile(np.abs(c[np.abs(c[:, 2]) < .8][:, 0]), 60); zf, zb = np.percentile(c[:, 2], 3), np.percentile(c[:, 2], 97); sh = at(-2, 3); ys = np.percentile(sh[(np.abs(sh[:, 0]) > 1.9) & (np.abs(sh[:, 0]) < 3.)][:, 1], 12)
    hz = (zb - zf) / 2; sx = hx * .93 / b['ax']; sz = hz * .92 / b['az']; sy = b['h'] * .87 / (b['top'] - b['bot']); T = np.stack([P[:, 0] * sx, (b['top'] - P[:, 1]) * sy + ys - .1, -(P[:, 2] - b['zc']) * sz + (zf + zb) / 2], 1); lim = hx + 1.5; ax = np.abs(T[:, 0]); T[:, 0] = np.sign(T[:, 0]) * np.where(ax > lim, lim + (ax - lim) * .45, ax)
    use = np.zeros(len(P), bool); use[F[side == 0]] = True; low = T[:, 1] < 10.6; m = use & low; T[m] = hug(T[m], S['t'], .16); out = []
    f = F[side == 0]; N = norms(T, f); out.append((1, np.hstack([T[f].reshape(-1, 3), U[f].reshape(-1, 2), N[f].reshape(-1, 3)]).astype(np.float32)))
    a = b.get('arm')
    if a:
        A = S['a'][0]; r = np.percentile(np.hypot(A[(A[:, 1] > 1) & (A[:, 1] < 4)][:, 0] + .7, A[(A[:, 1] > 1) & (A[:, 1] < 4)][:, 2]), 70)
        for s_, sg in ((1, -1), (2, 1)):
            th = np.radians(a['ang']); q = P * np.array([sg, 1, 1]) - [a['sx'] + .05, a['sy'], b['zc'] + .02]; X = q[:, 0] * np.cos(th) + q[:, 1] * np.sin(th); Y = -q[:, 0] * np.sin(th) + q[:, 1] * np.cos(th); R = np.stack([-(.7 + X / a['r'] * r * .95), -Y * sy - 1.7, -q[:, 2] / a['r'] * r * .95], 1); u = np.zeros(len(P), bool); u[F[side == s_]] = True; R[u] = hug(R[u], S['a'], .12, 4); R[:, 0] *= -sg; f = F[side == s_]; N = norms(R, f); out.append((s_ + 1, np.hstack([R[f].reshape(-1, 3), U[f].reshape(-1, 2), N[f].reshape(-1, 3)]).astype(np.float32)))
    return out
def write(name, ms):
    with open(f'{OUT}/vest/{name}.bin', 'wb') as f:
        f.write(struct.pack('>ii', 0x53544156, 3)); pr = []
        for fr, er in ((.62, .004), (.2, .03), (.06, .2)):
            L = [(b, lod(x, fr, er)) for b, x in ms]; f.write(struct.pack('>i', len(L))); pr.append(sum(len(x) // 3 for _, x in L))
            for b, x in L: x = x.copy(); x[:, :3] /= 16; f.write(struct.pack('>ii', b, len(x))); f.write(x.astype('>f4').tobytes())
        print(name, pr)
def humans():
    for k in B:
        ms = human_fit(k); write(k + '_h', ms)
        if k in ('assault', 'sapper'): write(k + '_l_h', [(b, x.reshape(-1, 3, 8)[x.reshape(-1, 3, 8)[:, :, 1].max(1) < 10.6].reshape(-1, 8)) for b, x in ms if b == 1])
# ------------------------------------------------------------------ окраски
from face import uvr, vn, cell                                    # раскладка → точки, шум в объёме
H = lambda h: np.array([int(h[i:i + 2], 16) for i in (5, 3, 1)], np.float32)
def texpos(k, S=800):
    P, U, F, t = glb(f'{G}/{k}.glb'); i, b = uvr((U[F] % 1).reshape(-1, 6), S, S); m = i >= 0; w = np.hstack([1 - b[m].sum(1, keepdims=True), b[m]])[:, :, None]; Q = np.zeros((S * S, 3), np.float32); Q[m] = (P[F[i[m]]] * w).sum(1); return Q, m, cv2.resize(t, (S, S), interpolation=cv2.INTER_AREA).astype(np.float32)
def camo(Q, kind, seed=1):
    """рисунок ткани по объёму вещи: без швов на развёртке"""
    if kind == 'digital': q = np.floor(Q * 26) / 26; n, n2 = vn(q, 3.2, seed, 3), vn(q, 5.1, seed + 9, 3); c = [H('#5f6648'), H('#3b442f'), H('#7d7c5c'), H('#23261d')]
    elif kind == 'birch': n, n2 = vn(np.floor(Q * 20) / 20, 6., seed, 2), vn(Q, 2., seed + 9, 2); c = [H('#6b6a44'), H('#a09a62'), H('#8b8852'), H('#6b6a44')]
    elif kind == 'multi': n, n2 = vn(Q * [1, 1.9, 1], 3.6, seed, 4), vn(Q * [1, 2.2, 1], 5.2, seed + 9, 4); c = [H('#77714f'), H('#545b3b'), H('#8f8263'), H('#3f3426')]
    elif kind == 'snow': n, n2 = vn(np.floor(Q * 24) / 24, 3.4, seed, 3), vn(Q, 5.5, seed + 9, 3); c = [H('#b9bdbb'), H('#8d9594'), H('#cfd1cd'), H('#5c625f')]
    else: n, n2 = vn(np.floor(Q * 24) / 24, 3.4, seed, 3), vn(Q, 5.5, seed + 9, 3); c = [H('#5d6163'), H('#3d4144'), H('#7b7f80'), H('#25282a')]          # город
    o = np.tile(c[0], (len(Q), 1)); o[n > .56] = c[1]; o[n < .43] = c[2]; o[n2 > .64] = c[3]; return o
def paint(k, Q, t, col=None, pat=None, keep=0., gain=1., dust=.25, part=None, seed=1):
    """col — новый цвет ткани, pat — камуфляж; складки, швы и грязь остаются от основы"""
    S = t.shape[0]; T = t.reshape(-1, 3); g = T.mean(1); m0 = np.median(g[g > 6]); L = np.clip(g / m0, .12, 2.6)[:, None]
    if part is not None: w = part.ravel()[:, None].astype(np.float32); L = np.clip(g / max(np.median(g[part.ravel() > .5]), 1), .12, 2.4)[:, None]
    else: w = 1.
    if col is not None or pat is not None:
        c = np.atleast_2d(camo(Q, pat, seed) if pat else H(col)); c = (c.mean(1, keepdims=True) * .32 + c * .68) * (.80 if pat == 'snow' else .86); hi = np.clip(L - 1.25, 0, 1) * 26; n = c * L ** .9 + hi; n = n * (1 - keep) + T * keep; T = T * (1 - w) + n * w
    n = vn(Q, 4, 31 + seed, 4); d = np.clip((n - .48) * 4, 0, 1) * dust * np.clip(1.15 - (Q[:, 1] + .95) / 1.9, .25, 1); T = T * (1 - d[:, None]) + H('#6d5f49') * np.clip(L, .4, 1.3) * d[:, None]
    return np.clip(T * gain, 0, 255).reshape(S, S, 3)
def sign2(Q, t, r): z = sign(Q, t); a = np.clip(np.abs(z - t).max(2, keepdims=True) / 3, 0, 1); return r * (1 - a) + z * .85 * a
def sign(Q, t):
    """жёлтый знак на «Кустаре»: вместо надписи — чёрно-жёлтые полосы"""
    h = cv2.cvtColor((t / 255).astype(np.float32), cv2.COLOR_BGR2HSV); y = ((h[..., 0] > 30) & (h[..., 0] < 52) & (h[..., 1] > .55) & (h[..., 2] > .42)).astype(np.uint8); q = Q.reshape(t.shape); box = (q[..., 2] > .2) & (q[..., 0] > -.16) & (q[..., 0] < .36) & (q[..., 1] > -.24) & (q[..., 1] < .42); y &= box.astype(np.uint8); z = cv2.morphologyEx(y, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))) & box.astype(np.uint8); z = cv2.erode(z, np.ones((3, 3), np.uint8)); s = np.sin((q[..., 0] + q[..., 1]) * 26) > 0; n = vn(Q, 14, 5, 4).reshape(z.shape); lit = cv2.GaussianBlur(t.mean(2), (0, 0), 6); base = np.where(s[..., None], H('#c39a2c'), H('#26231f')) * (.75 + .5 * n)[..., None]; rust = np.clip((vn(Q, 7, 8, 4).reshape(z.shape) - .52) * 6, 0, .85)[..., None]; base = base * (1 - rust) + H('#6b3a20') * rust; a = cv2.GaussianBlur(z.astype(np.float32), (0, 0), 1)[..., None]; return t * (1 - a) + base * a
OD = '#5a5d42'
V = [  # ид, основа, облегчён, название, класс, кг, прочность, окраска
    ('kora_black', 'kora', 0, 'Бронежилет «Кора»', 2, 3.2, 120, {}),
    ('kora_navy', 'kora', 0, 'Бронежилет «Кора» охранный', 2, 3.2, 120, dict(col='#2f3c52')),
    ('kora_grey', 'kora', 0, 'Бронежилет «Кора» серый', 2, 3.2, 120, dict(col='#686a66')),
    ('rig_coyote', 'rig', 0, 'Разгрузка с плитой «Ремень»', 2, 3.6, 110, dict(gain=.95)),
    ('rig_olive', 'rig', 0, 'Разгрузка с плитой «Ремень» олива', 2, 3.6, 110, dict(col='#5c6041')),
    ('rig_black', 'rig', 0, 'Разгрузка с плитой «Ремень» чёрная', 2, 3.6, 110, dict(col='#34363a')),
    ('old_khaki', 'old', 0, 'Бронежилет «Черепаха»', 3, 6.4, 150, {}),
    ('old_birch', 'old', 0, 'Бронежилет «Черепаха» берёзка', 3, 6.4, 150, dict(pat='birch')),
    ('old_red', 'old', 0, 'Бронежилет «Черепаха» чёрно-красный', 3, 6.4, 165, dict(col='#38302f')),
    ('scrap_rust', 'scrap', 0, 'Бронежилет «Кустарь»', 2, 7.0, 130, {}),
    ('scrap_green', 'scrap', 0, 'Бронежилет «Кустарь» зелёный', 2, 7.0, 130, dict(col='#535a42', keep=.55)),
    ('scrap_dark', 'scrap', 0, 'Бронежилет «Кустарь» чёрный', 2, 7.0, 135, dict(col='#3a3634', keep=.35)),
    ('carrier_olive', 'carrier', 0, 'Бронежилет «Страж»', 4, 7.5, 180, dict(gain=1.1)),
    ('carrier_coyote', 'carrier', 0, 'Бронежилет «Страж» песок', 4, 7.5, 180, dict(col='#8d7553')),
    ('carrier_black', 'carrier', 0, 'Бронежилет «Страж» чёрный', 4, 7.5, 180, dict(col='#333539')),
    ('carrier_multi', 'carrier', 0, 'Бронежилет «Страж» лес', 4, 7.5, 185, dict(pat='multi')),
    ('carrier_navy', 'carrier', 0, 'Бронежилет «Страж» наёмника', 4, 7.5, 185, dict(col='#36435a')),
    ('carrier_snow', 'carrier', 0, 'Бронежилет «Страж» зимний', 4, 7.5, 185, dict(pat='snow')),
    ('assault_tan', 'assault', 1, 'Бронежилет «Рубеж-Л»', 4, 9.0, 200, dict(col='#85775a')),
    ('assault_green', 'assault', 0, 'Бронежилет «Рубеж»', 5, 12.5, 250, dict(gain=1.1)),
    ('assault_digital', 'assault', 0, 'Бронежилет «Рубеж» цифра', 5, 12.5, 250, dict(pat='digital')),
    ('assault_black', 'assault', 0, 'Бронежилет «Рубеж» спецназ', 5, 12.5, 260, dict(col='#35373b')),
    ('assault_snow', 'assault', 0, 'Бронежилет «Рубеж» зимний', 5, 12.5, 250, dict(pat='snow')),
    ('sapper_lite', 'sapper', 1, 'Бронежилет «Глыба-Л»', 5, 14.0, 280, dict(col='#5b5e47', gain=1.05)),
    ('sapper_olive', 'sapper', 0, 'Броня «Глыба»', 6, 21.0, 360, dict(col='#4f5239', gain=1.05)),
    ('sapper_black', 'sapper', 0, 'Броня «Глыба» чёрная', 6, 21.0, 360, dict(col='#3a3c40')),
    ('sapper_grey', 'sapper', 0, 'Броня «Глыба» серая', 6, 21.0, 380, dict(pat='urban')),
]
def lite(ms): return [(b, x.reshape(-1, 3, 8)[x.reshape(-1, 3, 8)[:, :, 1].max(1) < 11.3].reshape(-1, 8)) for b, x in ms if b == 1]
PIV = {1: (0, 0, 0), 2: (-5, 2, 0), 3: (5, 2, 0)}
def icon(ms, t, S=144):
    A = np.vstack([np.hstack([x[:, :3] + PIV[b], x[:, 3:]]) for b, x in ms]).astype(np.float32); A[:, :3] /= 16; A[:, 3:5] %= 1.; A[:, 1:3] *= -1; A[:, 6:8] *= -1; lo, hi = A[:, :3].min(0), A[:, :3].max(0); c = (lo + hi) / 2; e = np.array([.5, .16, 1.]); e /= np.linalg.norm(e); R = max(hi[1] - lo[1], (hi[0] - lo[0]) * .95 + .1) * 1.04; f = 2 * np.degrees(np.arctan(R / 2 / 6)); q = pv.render(A, np.clip(t * 1.12, 0, 254).astype(np.uint8), c + e * 6, c, f, S * 4, S * 4); bg = (q > 252).all(2).astype(np.uint8); m = np.zeros((S * 4 + 2, S * 4 + 2), np.uint8); fl = bg.copy(); cv2.copyMakeBorder(fl, 0, 0, 0, 0, 0); a = 1 - bg; q = cv2.GaussianBlur(q, (0, 0), .8) * a[..., None]; al = cv2.resize(a.astype(np.float32), (S, S), interpolation=cv2.INTER_AREA); o = cv2.resize(q.astype(np.float32), (S, S), interpolation=cv2.INTER_AREA) / np.maximum(al, .02)[..., None]; return np.dstack([np.clip(o, 0, 255), al * 255]).astype(np.uint8)
def main(ids):
    for d in ('vest', 'textures/vest', 'textures/item', 'models/item', 'lang'): os.makedirs(f'{OUT}/{d}', exist_ok=True)
    G_ = {}; X_ = {}; sheet = []
    for k in B: ms, _ = base(k); G_[k] = ms; X_[k] = texpos(k)
    for k in ('assault', 'sapper'): G_[k + '_l'] = lite(G_[k])
    for k, ms in G_.items():
        with open(f'{OUT}/vest/{k}.bin', 'wb') as f:
            f.write(struct.pack('>ii', 0x53544156, 3))
            for l, (fr, er) in enumerate(((.62, .004), (.2, .03), (.06, .2))):
                L = [(b, lod(x, fr, er)) for b, x in ms]; f.write(struct.pack('>i', len(L)))
                for b, x in L: x = x.copy(); x[:, :3] /= 16; f.write(struct.pack('>ii', b, len(x))); f.write(x.astype('>f4').tobytes())
                print(k, l, sum(len(x) // 3 for _, x in L), end='; ')
        print()
    for id, k, lt, name, c, kg, hp, p in V:
        if ids and id not in ids: continue
        Q, m, t = X_[k]; r = paint(k, Q, t, **p); r = sign2(Q, t, r) if k == 'scrap' else r
        if id == 'old_red':                                       # красные нашивки и ремни
            g = Q.reshape(r.shape); a = ((np.abs(g[..., 1] - .18) < .035) | (np.abs(g[..., 1] + .52) < .03))[..., None]; r = np.where(a, H('#7a2420') * np.clip(t.mean(2, keepdims=True) / 80, .4, 1.5), r)
        r = np.clip(r, 0, 255).astype(np.uint8); ok, e = cv2.imencode('.png', r); from PIL import Image; Image.fromarray(r[..., ::-1]).quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG).save(f'{OUT}/textures/vest/{id}.png')
        ic = icon(G_[k + '_l'] if lt else G_[k], r); cv2.imwrite(f'{OUT}/textures/item/{id}.png', ic); al = ic[..., 3:] / 255.; sheet.append((ic[..., :3] * al + 60 * (1 - al)).astype(np.uint8)); open(f'{OUT}/models/item/{id}.json', 'w').write(json.dumps(dict(parent='item/generated', textures=dict(layer0=f'stalarmor:item/{id}'))))
    while len(sheet) % 9: sheet.append(sheet[0] * 0 + 60)
    cv2.imwrite('/tmp/vests.jpg', np.vstack([np.hstack(sheet[i:i + 9]) for i in range(0, len(sheet), 9)]))
    if not ids: json.dump([dict(id=a, geo=b + ('_l' if l else ''), name=n, cls=c, kg=kg, hp=hp) for a, b, l, n, c, kg, hp, _ in V], open(D + '/pkg/stalarmor_vests.json', 'w'), ensure_ascii=False, indent=0); json.dump({**{f'item.stalarmor.{a}': n for a, _, _, n, *_ in V}}, open(f'{OUT}/lang/ru_ru.json', 'w'), ensure_ascii=False, indent=0)
def parts():
    """значки частей: чехол каждого броника, плиты 2–6 класса, ремни; модели с выбором картинки по NBT; глубина костюмов"""
    I = f'{OUT}/textures/item/'; M = f'{OUT}/models/item/'; ov = []
    for n, (id, *_) in enumerate(V):
        ic = cv2.imread(I + id + '.png', -1); s = cv2.resize(ic, (122, 122), interpolation=cv2.INTER_AREA); o = np.zeros_like(ic); o[18:140, 11:133] = s; c = o[..., :3].astype(float); g = c.mean(2, keepdims=True); o[..., :3] = np.clip((g * .45 + c * .55) * .72, 0, 255); cv2.imwrite(f'{I}shell_{id}.png', o); open(f'{M}shell_{id}.json', 'w').write(json.dumps(dict(parent='item/generated', textures=dict(layer0=f'stalarmor:item/shell_{id}')))); ov.append(dict(predicate={'stalarmor:n': n / 100}, model=f'stalarmor:item/shell_{id}'))
    open(M + 'part_shell.json', 'w').write(json.dumps(dict(parent='item/generated', textures=dict(layer0='stalarmor:item/shell_' + V[0][0]), overrides=ov))); ov = []
    from PIL import Image, ImageDraw, ImageFont; ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 150)
    for c in range(2, 7):                                          # плита: выгнутая, со срезанными углами
        col = {2: '#6a6f72', 3: '#77695a', 4: '#5b6251', 5: '#46505a', 6: '#3a3b3d'}[c]; t = np.tile(H(col), (512, 512, 1)); yy, xx = np.mgrid[0:512, 0:512]; q = np.stack([xx, yy, xx * 0], -1).reshape(-1, 3) / 512; t *= (.72 + .5 * vn(q, 9, c, 5)).reshape(512, 512, 1); sc = np.clip((vn(q * [1, 7, 1], 14, c + 5, 3) - .66) * 9, 0, 1).reshape(512, 512, 1); t = t * (1 - sc * .5) + 190 * sc * .5; im = Image.fromarray(np.clip(t, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); d.text((256, 235), str(c), font=ft, fill=(170, 180, 184), anchor='mm'); d.text((256, 400), 'БР', font=ft.font_variant(size=64), fill=(150, 160, 164), anchor='mm'); t = np.array(im)
        def slab(dx, dz, a):
            n = 24; g = np.linspace(-1, 1, n + 1); X, Y = np.meshgrid(g, g); wx = np.where(Y > .45, 1 - (Y - .45) * .75, 1) * .72; x, y = X * wx, Y; z = .22 * (1 - X ** 2) + .05 * (1 - Y ** 2); T = []
            for s in (1, -1):
                for i in range(n):
                    for j in range(n):
                        p = [(x[a_, b_], y[a_, b_], z[a_, b_] + (0 if s > 0 else -.1), X[a_, b_] * .5 + .5, .5 - Y[a_, b_] * .5, X[a_, b_] * .5 * s, .1 * Y[a_, b_], s) for a_, b_ in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))]; T += [p[0], p[1], p[2], p[0], p[2], p[3]]
            e = [(0, j) for j in range(n)] + [(i, n) for i in range(n)] + [(n, n - j) for j in range(n)] + [(n - i, 0) for i in range(n)]
            for k in range(len(e)):
                (i0, j0), (i1, j1) = e[k], e[(k + 1) % len(e)]; nx, ny = X[i0, j0], Y[i0, j0]; p = [(x[i0, j0], y[i0, j0], z[i0, j0], .02, .02, nx, ny, 0), (x[i1, j1], y[i1, j1], z[i1, j1], .02, .02, nx, ny, 0), (x[i1, j1], y[i1, j1], z[i1, j1] - .1, .02, .02, nx, ny, 0), (x[i0, j0], y[i0, j0], z[i0, j0] - .1, .02, .02, nx, ny, 0)]; T += [p[0], p[1], p[2], p[0], p[2], p[3]]
            T = np.array(T, np.float32); r = np.radians(a); R = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]]); T[:, :3] = T[:, :3] @ R.T + [dx, 0, dz]; return T
        A = np.vstack([slab(-.28, -.35, 9), slab(.2, .1, -7)]); e = np.array([.45, .25, 1.]); e /= np.linalg.norm(e); q = pv.render(A.astype(np.float32), np.clip(t, 0, 254).astype(np.uint8), e * 7, np.zeros(3), 20, 576, 576); al = (~(q > 252).all(2)).astype(np.float32); o = cv2.resize(q.astype(np.float32) * al[..., None], (144, 144), interpolation=cv2.INTER_AREA); a = cv2.resize(al, (144, 144), interpolation=cv2.INTER_AREA); cv2.imwrite(f'{I}plates_{c}.png', np.dstack([np.clip(o / np.maximum(a, .02)[..., None], 0, 255), a * 255]).astype(np.uint8)); open(f'{M}plates_{c}.json', 'w').write(json.dumps(dict(parent='item/generated', textures=dict(layer0=f'stalarmor:item/plates_{c}')))); ov.append(dict(predicate={'stalarmor:n': c / 100}, model=f'stalarmor:item/plates_{c}'))
    open(M + 'part_plates.json', 'w').write(json.dumps(dict(parent='item/generated', textures=dict(layer0='stalarmor:item/plates_4'), overrides=ov)))
    ms, _ = base('rig'); t = cv2.imread(f'{OUT}/textures/vest/rig_olive.png'); s = [(b, x.reshape(-1, 3, 8)[x.reshape(-1, 3, 8)[:, :, 1].max(1) < 5.2].reshape(-1, 8)) for b, x in ms]; cv2.imwrite(I + 'part_straps.png', icon(s, t)); open(M + 'part_straps.json', 'w').write(json.dumps(dict(parent='item/generated', textures=dict(layer0='stalarmor:item/part_straps'))))
    q = [cv2.imread(I + f, -1) for f in ('shell_carrier_olive.png', 'shell_scrap_rust.png', 'plates_2.png', 'plates_4.png', 'plates_6.png', 'part_straps.png')]; cv2.imwrite('/tmp/vparts.jpg', np.hstack([(x[..., :3] * (x[..., 3:] / 255.) + 60 * (1 - x[..., 3:] / 255.)).astype(np.uint8) for x in q]))
def depth(dirs):
    """во сколько сжать грудь костюма под броником: по глубине его карманов → stalarmor_suits.json"""
    import glob; r = {}
    for d in dirs:
        for f in sorted(glob.glob(d + '/models/gltf/suits/*.glb')):
            id = os.path.basename(f)[:-4]
            if id.endswith(('_l1', '_l2', '_glass')): continue
            b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); B_ = b[28 + n:]; sc = [s for s in g['scenes'] if s.get('name') == 'b1']
            if not sc: continue
            z = []
            for nd in sc[0]['nodes']:
                for pr in g['meshes'][g['nodes'][nd]['mesh']]['primitives']: a = g['accessors'][pr['attributes']['POSITION']]; v = g['bufferViews'][a['bufferView']]; z.append(np.frombuffer(B_, '<f4', a['count'] * 3, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3) * 16)
            z = np.vstack(z); m = (z[:, 1] > .5) & (z[:, 1] < 10.5); r[id] = round(float(np.clip(2.55 / max(-z[m][:, 2].min(), 1), .55, 1)), 2)
    json.dump(r, open(D + '/pkg/stalarmor_suits.json', 'w')); print(len(r), 'костюмов', r)
if __name__ == '__main__': humans() if sys.argv[1:] == ['humans'] else (main(sys.argv[1:]), parts(), humans())
