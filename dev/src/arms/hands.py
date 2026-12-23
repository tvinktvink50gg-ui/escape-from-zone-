"""Кисти «Рук Зоны»: анатомическая модель с костями (ref/generic-hand-right.glb — WebXR Input Profiles, MIT) →
две картинки (кожа, тактическая перчатка), позы и файл hand.bin для игры.
  python3 hands.py look      — /tmp/hands.jpg: позы с обеих сторон
  python3 hands.py out <папка ресурсов>  — assets/stalarms/{hand.bin,textures/hand_*.png}
Обработка идёт в покое: точка картинки → место на кисти (карта положений) → рисунок по месту, а не по развёртке."""
import json, struct, sys, os, numpy as np, cv2
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(D, '..', 'guns', 'tools'))
from packview import render

def glb(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); bi = b[28 + n:]
    T = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}; C = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(bi, '<' + T[a['componentType']], a['count'] * C[a['type']], o).reshape(a['count'], -1).astype(np.float64)
    return j, acc
J, acc = glb(os.path.join(D, 'ref', 'generic-hand-right.glb'))
P = J['meshes'][0]['primitives'][0]; at = P['attributes']
V, N, UV = acc(at['POSITION']), acc(at['NORMAL']), acc(at['TEXCOORD_0']); JI = acc(at['JOINTS_0']).astype(int); JW = acc(at['WEIGHTS_0']); TRI = acc(P['indices']).astype(int).reshape(-1, 3)
JW /= JW.sum(1, keepdims=True)
SK = J['skins'][0]; NAMES = [J['nodes'][i]['name'] for i in SK['joints']]; IBM = acc(SK['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
BIND = np.linalg.inv(IBM)                                   # кость → модель в покое
F = ('thumb', 'index-finger', 'middle-finger', 'ring-finger', 'pinky-finger')
def parent(n):
    for f in F:
        if n.startswith(f):
            c = [f + s for s in (('-metacarpal', '-phalanx-proximal', '-phalanx-distal', '-tip') if f == 'thumb' else ('-metacarpal', '-phalanx-proximal', '-phalanx-intermediate', '-phalanx-distal', '-tip'))]
            i = c.index(n); return c[i - 1] if i else 'wrist'
    return None
PAR = [NAMES.index(parent(n)) if parent(n) else -1 for n in NAMES]
ORD = sorted(range(len(NAMES)), key=lambda i: (lambda f, i: 0 if i < 0 else f(f, PAR[i]) + 1)(lambda f, i: 0 if i < 0 else f(f, PAR[i]) + 1, i))
LOC = [BIND[i] if PAR[i] < 0 else np.linalg.inv(BIND[PAR[i]]) @ BIND[i] for i in range(len(NAMES))]
# ------------------------------------------------------------------ позы: сгиб к ладони, градусы (proximal, intermediate, distal), развод; большой — свои углы
R = np.radians
def rx(a): c, s = np.cos(R(a)), np.sin(R(a)); M = np.eye(4); M[1:3, 1:3] = [[c, -s], [s, c]]; return M
def ry(a): c, s = np.cos(R(a)), np.sin(R(a)); M = np.eye(4); M[0, 0] = c; M[0, 2] = s; M[2, 0] = -s; M[2, 2] = c; return M
def rz(a): c, s = np.cos(R(a)), np.sin(R(a)); M = np.eye(4); M[:2, :2] = [[c, -s], [s, c]]; return M
#        index               middle              ring                pinky         : meta, prox, inter, dist, развод
POSES = {
    'open':    dict(f=[(0, 4, 8, 5, 3), (0, 2, 8, 5, 0), (0, 4, 10, 6, -2), (0, 6, 12, 7, -5)], th=[(6, 0, -6), (8, 0, 0), (4, 0, 0)]),
    'relaxed': dict(f=[(0, 26, 28, 14, 1), (0, 36, 36, 20, 0), (3, 44, 42, 24, 0), (6, 48, 44, 26, 1)], th=[(0, 12, 6), (14, 0, 0), (18, 0, 0)]),
    'fist':    dict(f=[(0, 90, 112, 78, -4), (0, 92, 112, 76, -1), (5, 92, 110, 74, 3), (10, 90, 106, 70, 8)], th=[(2.2, 22.9, -8.6), (61.2, 0, 15.2), (75.2, 0, 0)]),
}
# большой палец кулака подобран: подушечка ложится поверх указательного и среднего (оптимизация положения кончика)
def locals_(p):
    L = {}
    for fi, a in zip(F[1:], p['f']):
        m, pr, it, di, ab = a
        L[fi + '-metacarpal'] = rx(-m); L[fi + '-phalanx-proximal'] = ry(ab) @ rx(-pr); L[fi + '-phalanx-intermediate'] = rx(-it); L[fi + '-phalanx-distal'] = rx(-di)
    for n, (a, b, c) in zip(('thumb-metacarpal', 'thumb-phalanx-proximal', 'thumb-phalanx-distal'), p['th']): L[n] = ry(b) @ rz(c) @ rx(-a)
    return [L.get(n, np.eye(4)) for n in NAMES]
def skin(p):
    L = locals_(p); W = [None] * len(NAMES)
    for i in ORD: W[i] = (LOC[i] if PAR[i] < 0 else W[PAR[i]] @ LOC[i]) @ L[i]
    M = np.array([W[i] @ IBM[i] for i in range(len(NAMES))]); B = np.einsum('vk,vkij->vij', JW, M[JI])
    v = np.einsum('vij,vj->vi', B[:, :3, :3], V) + B[:, :3, 3]; n = np.einsum('vij,vj->vi', B[:, :3, :3], N); return v, n / np.linalg.norm(n, axis=1, keepdims=True)

def shots(tex, tint=(1, 1, 1), poses=('open', 'relaxed', 'fist'), S=420, ao=None):
    rows = []
    for q in poses:
        v, n = skin(POSES[q]); T = np.concatenate([v * 50, UV, n], 1)[TRI].reshape(-1, 8).astype(np.float32); c = T[:, :3].mean(0); c[1] -= .3
        rows.append(np.hstack([render(T, tex, c + np.array(e) * 14, c, 38, S, S) for e in ((1, .25, -.25), (-1, .15, -.3), (.25, -.35, -1), (.6, -1, -.3))]))
    return np.vstack(rows)
# ------------------------------------------------------------------ картинки: рисунок по месту на кисти
TS = 1024
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def bake():
    """карты: место, нормаль, веса костей в каждой точке картинки; за краем острова — ближайшая точка"""
    pos = np.zeros((TS, TS, 3)); nr = np.zeros((TS, TS, 3)); w = np.zeros((TS, TS, len(NAMES)), np.float32); m = np.zeros((TS, TS), bool)
    W = np.zeros((len(V), len(NAMES)), np.float32)
    for k in range(4): np.add.at(W, (np.arange(len(V)), JI[:, k]), JW[:, k])
    for t in TRI:
        a = UV[t] * TS; lo = np.maximum(np.floor(a.min(0)).astype(int) - 1, 0); hi = np.minimum(np.ceil(a.max(0)).astype(int) + 1, TS - 1)
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0] + 1) + .5, np.arange(lo[1], hi[1] + 1) + .5)
        d = (a[1, 0] - a[0, 0]) * (a[2, 1] - a[0, 1]) - (a[2, 0] - a[0, 0]) * (a[1, 1] - a[0, 1])
        if abs(d) < 1e-9: continue
        w1 = ((gx - a[0, 0]) * (a[2, 1] - a[0, 1]) - (a[2, 0] - a[0, 0]) * (gy - a[0, 1])) / d; w2 = ((a[1, 0] - a[0, 0]) * (gy - a[0, 1]) - (gx - a[0, 0]) * (a[1, 1] - a[0, 1])) / d; w0 = 1 - w1 - w2
        ok = (w0 > -.02) & (w1 > -.02) & (w2 > -.02)
        if not ok.any(): continue
        yy, xx = np.nonzero(ok); b = np.stack([w0[ok], w1[ok], w2[ok]], 1); Y, X = yy + lo[1], xx + lo[0]
        pos[Y, X] = b @ V[t]; nr[Y, X] = b @ N[t]; w[Y, X] = b @ W[t]; m[Y, X] = True
    from scipy.ndimage import distance_transform_edt
    ix = distance_transform_edt(~m, return_distances=False, return_indices=True)
    pos, nr, w = pos[tuple(ix)], nr[tuple(ix)], w[tuple(ix)]; nr /= np.linalg.norm(nr, axis=2, keepdims=True) + 1e-9
    return pos, nr, w, m
def noise(p, f, seed=0):
    """плавный 3D-шум −1…1 по месту"""
    rng = np.random.RandomState(seed); G = rng.rand(32, 32, 32).astype(np.float32) * 2 - 1; q = p * f + 100; i = np.floor(q).astype(int); t = q - i; t = t * t * (3 - 2 * t); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + G[(i[..., 0] + a) % 32, (i[..., 1] + b) % 32, (i[..., 2] + c) % 32] * (t[..., 0] if a else 1 - t[..., 0]) * (t[..., 1] if b else 1 - t[..., 1]) * (t[..., 2] if c else 1 - t[..., 2])
    return o
def fbm(p, f, seed=0, o=4): return sum(noise(p, f * 2 ** k, seed + k) * .5 ** k for k in range(o)) / 1.9
class Map:
    """где точка на кисти: палец (0 большой … 4 мизинец), t вдоль него (0 — костяшка, 1, 2 — суставы, 3 — кончик), тыл (1) или ладонь (−1), сбоку"""
    def __init__(s):
        s.p, s.n, s.w, s.m = bake(); B = {n: BIND[i] for i, n in enumerate(NAMES)}
        s.dors = s.n[..., 0]; s.wy = s.p[..., 1]
        s.t = np.full((TS, TS), -9.); s.f = np.zeros((TS, TS), int); s.lat = np.zeros((TS, TS)); s.fd = np.zeros((TS, TS)); best = np.full((TS, TS), 1e9)
        for k, fn in enumerate(F):
            js = [B[fn + a] for a in (('-metacarpal', '-phalanx-proximal', '-phalanx-distal', '-tip') if k == 0 else ('-phalanx-proximal', '-phalanx-intermediate', '-phalanx-distal', '-tip'))]
            pre = js[0][:3, 3] + js[0][:3, 2] * .02; pt = [pre] + [j[:3, 3] for j in js]; fr = [js[0]] + js
            wk = s.w[..., [i for i, n in enumerate(NAMES) if n.startswith(fn)]].sum(-1)
            for a in range(4):
                A, Bp = pt[a], pt[a + 1]; d = Bp - A; L = np.linalg.norm(d); u = ((s.p - A) @ d) / L ** 2; uc = np.clip(u, 0 if a else -9, 1 if a < 3 else 1.6)
                off = s.p - A - uc[..., None] * d; r = np.linalg.norm(off, axis=2) + (1 - np.clip(wk, 0, 1)) * .012
                M = fr[a]; b = r < best; best = np.where(b, r, best); s.f = np.where(b, k, s.f); s.t = np.where(b, a - 1 + uc, s.t)
                s.lat = np.where(b, off @ M[:3, 0], s.lat); s.fd = np.where(b, s.n @ M[:3, 1], s.fd)
        s.fw = s.w[..., [i for i, n in enumerate(NAMES) if 'phalanx' in n or 'tip' in n]].sum(-1)       # насколько это палец, а не ладонь
def cav(h, r=3, k=1.): return np.clip((h - cv2.GaussianBlur(h.astype(np.float32), (0, 0), r)) * k, -1, 1)
def ao_vert(v, n, rays=48, dist=.05):
    """затенение вершин: лучи из каждой точки по самой кисти"""
    rng = np.random.RandomState(3); d = rng.randn(rays, 3); d /= np.linalg.norm(d, axis=1, keepdims=True); A, E1, E2 = v[TRI[:, 0]], v[TRI[:, 1]] - v[TRI[:, 0]], v[TRI[:, 2]] - v[TRI[:, 0]]
    out = np.zeros(len(v)); tot = np.zeros(len(v))
    for q in d:
        c = n @ q; up = c > .08; P = np.cross(q, E2); det = (E1 * P).sum(1); inv = 1 / np.where(np.abs(det) < 1e-14, 1e-14, det)
        idx = np.nonzero(up)[0]; O = v[idx] + n[idx] * .0012
        T = O[:, None] - A[None]; u = (T * P).sum(2) * inv; Q = np.cross(T, E1[None]); vv = (Q @ q) * inv; t = (Q * E2).sum(2) * inv
        hit = (u >= 0) & (vv >= 0) & (u + vv <= 1) & (t > .0004) & (t < dist); tm = np.where(hit, t, dist).min(1)
        out[idx] += c[idx] * tm / dist; tot[idx] += c[idx]
    return out / np.maximum(tot, 1e-6)

def glove(M):
    """тактическая перчатка: ткань с тыла, кожа на ладони и кончиках, литые накладки на костяшках, швы, липучка на запястье"""
    p, f, t, lat, fd, w = M.p, M.f, M.t, M.lat, M.fd, M.fw; fin = f > 0; mm = 1000
    back = smooth(-.10, .10, np.where(w > .5, fd, M.dors)); H = np.zeros((TS, TS)); C = np.zeros((TS, TS, 3))
    # ткань: плотная вязка
    q = p * mm; weave = np.sin(q[..., 1] * 5.2) * np.sin((q[..., 2] + q[..., 0] * .6) * 5.2)
    cloth = np.array([88, 90, 92.]) * (1 + .10 * weave + .16 * fbm(p, 60, 5) + .05 * fbm(p, 500, 9))[..., None]
    # кожа: зерно, складки у суставов
    gr = fbm(p, 900, 21, 3); lea = np.array([104, 98, 90.]) * (1 + .10 * gr + .20 * fbm(p, 45, 31))[..., None]
    tips = smooth(2.02, 2.10, t) * (w > .3); leather = np.maximum(1 - back, tips)
    C = cloth * (1 - leather[..., None]) + lea * leather[..., None]; H += .25 * leather + .05 * gr * leather + .06 * weave * (1 - leather)
    fold = np.zeros((TS, TS))
    for j in (1, 2): fold += np.exp(-((t - j) / .055) ** 2) + .6 * np.exp(-((t - j - .13) / .035) ** 2) + .5 * np.exp(-((t - j + .13) / .04) ** 2)
    fold *= (w > .2); H -= .55 * fold * (1 - back) + .22 * fold * back
    # накладки: костяшки кулака (одна на палец), тонкие рёбра на средних суставах
    bump = np.zeros((TS, TS)); edge = np.zeros((TS, TS))
    for k in (1, 2, 3, 4):
        on = (f == k) & ((fd > 0) | (M.dors > .3)); r = np.sqrt(((t + .02) / .40) ** 4 + (lat * mm / (8.2 if k < 4 else 7.2)) ** 4) ** .5
        b = np.where(on, 1 - smooth(.86, 1.0, r), 0); bump = np.maximum(bump, b); edge = np.maximum(edge, np.where(on, np.exp(-((r - 1.03) / .07) ** 2), 0))
        ribs = np.where(on & (np.abs(lat * mm) < 5.2), smooth(.62, .66, t) * (1 - smooth(1.26, 1.30, t)), 0); rb = ribs * (.5 + .5 * np.cos((t - .96) * 2 * np.pi / .15)); bump = np.maximum(bump, .75 * smooth(.35, .75, rb))
    rub = np.array([62, 63, 66.]) * (1 + .06 * fbm(p, 300, 41) + .20 * fbm(p, 70, 43))[..., None]; k = smooth(.25, .6, bump)[..., None]; C = C * (1 - k) + rub * k; H += 1.3 * bump - .5 * edge
    # швы: по бокам пальцев и ладони, вокруг кончиков; стежки светлее
    seam = np.where((w > .35) & (t > -.2) & (t < 2.6), np.exp(-(np.abs(fd + .02) / .085) ** 2), 0); seam = np.maximum(seam, np.where(w <= .35, np.exp(-(np.abs(M.dors) / .09) ** 2), 0) * (p[..., 1] < .052))
    tipseam = np.exp(-((t - 2.05) / .03) ** 2) * (w > .3) * (fd > -.1); seam = np.maximum(seam, tipseam)
    st = np.where((w > .35), t * 26, p[..., 1] * mm * .42); dash = smooth(.15, .45, np.abs((st % 1) - .5) * 2) * smooth(.06, .16, np.abs(np.where(w > .35, fd - .16, M.dors - .17))) * 0
    H -= .7 * seam
    for off in (.20, -.22):
        ln = np.where(w > .35, fd, M.dors) - off; stc = np.exp(-(ln / .04) ** 2) * (((st % 1) > .28)) * (t < 2.0) * (p[..., 1] < .052) * (bump < .1); C += (np.array([150, 146, 138.]) * .55 - C * .35) * stc[..., None] * .75; H += .3 * stc
    # ладонь: подушки
    for (y, z, ry_, rz_) in ((-.004, .012, .016, .024), (.022, .028, .020, .013)):
        e = ((p[..., 1] - y) / ry_) ** 4 + ((p[..., 2] - z) / rz_) ** 4; pad = (1 - smooth(.8, 1.0, e)) * (M.dors < -.25); H += .5 * pad; ed = np.exp(-((e - 1) / .12) ** 2) * (M.dors < -.25); C *= (1 - .30 * ed)[..., None]; C += (lea * .88 - C) * (pad * .5)[..., None]
    # запястье: лента с липучкой, край
    y = p[..., 1]; band = smooth(.0500, .0508, y) * (1 - smooth(.0665, .0673, y)); bc = np.array([70, 71, 72.]) * (1 + .10 * np.sin(q[..., 1] * 9) + .14 * fbm(p, 80, 51))[..., None]; C = C * (1 - band[..., None]) + bc * band[..., None]; H += .8 * band
    tab = band * (M.dors > .2) * smooth(-.010, -.009, p[..., 2]) * (1 - smooth(.013, .014, p[..., 2])); C = C * (1 - .8 * tab[..., None]) + np.array([50, 51, 53.]) * (1 + .22 * np.sign(np.sin(q[..., 1] * 7) * np.sin(q[..., 2] * 7)))[..., None] * .8 * tab[..., None]; H += .5 * tab
    # потёртость: выступы светлее, грязь в складках и на кончиках
    cv = cav(H, 3, 1.0); C *= (1 + .42 * np.clip(cv, -1, 1))[..., None]; hi = np.clip(cav(H, 8, 1.0), 0, 1); wear = hi * smooth(-.1, .5, fbm(p, 130, 61)); C += wear[..., None] * np.array([52, 48, 42.])
    dirt = smooth(.0, .7, fbm(p, 38, 71) + .25 * smooth(1.6, 2.8, t) * w); C = C * (1 - .30 * dirt[..., None]) + np.array([92, 78, 58.]) * .30 * dirt[..., None]
    return C
def bare(M):
    """кожа: ногти, морщины на суставах, линии ладони, костяшки и кончики краснее, вены"""
    p, f, t, lat, fd, w = M.p, M.f, M.t, M.lat, M.fd, M.fw; mm = 1000; back = smooth(-.25, .25, np.where(w > .5, fd, M.dors)); H = np.zeros((TS, TS))
    base = np.array([212, 160, 128.]); C = np.tile(base, (TS, TS, 1)); palm = np.array([226, 172, 146.]); C = C * back[..., None] + palm * (1 - back[..., None])
    red = np.zeros((TS, TS))
    for j, a in ((0, .55), (1, .6), (2, .35)): red += a * np.exp(-((t - j) / .22) ** 2) * back
    red += .55 * smooth(2.3, 2.9, t) * (1 - .5 * back); red += .25 * (1 - back) * smooth(-.2, .5, fbm(p, 55, 5)); C += red[..., None] * np.array([10, -20, -20.])
    C *= (1 + .05 * fbm(p, 70, 3) + .035 * fbm(p, 420, 8))[..., None]; C += (fbm(p, 110, 15)[..., None]) * np.array([4, -4, -5.])
    # морщины суставов с тыла, складки снизу
    wob = fbm(p, 260, 25) * .03
    for j, s, k in ((1, .030, 9), (2, .024, 5)):
        for i in range(k): c = j + (i - (k - 1) / 2) * s * 1.25; H -= (.55 - .05 * abs(i - (k - 1) / 2)) * np.exp(-((t + wob - c) / (s * .30)) ** 2) * back * (np.abs(lat * mm) < 6.5) * smooth(.1, .5, fd)
        for c in (j - .03, j + .05): H -= .8 * np.exp(-((t + wob * .5 - c) / .018) ** 2) * (1 - back) * (w > .3)
    H -= .8 * np.exp(-((t + wob * .5 - .32) / .02) ** 2) * (1 - back) * (w > .3)
    # линии ладони (дуги)
    y, z = p[..., 1] * mm + 1.2 * fbm(p, 120, 33), p[..., 2] * mm
    for (cy, cz, r) in ((22, -26, 34), (-52, 14, 46), (-62, 2, 62)):
        d = np.hypot(y - cy, z - cz) - r; H -= .85 * np.exp(-(d / .55) ** 2) * (1 - back) * (w < .4) * (y < 46)
    H += .10 * fbm(p, 1500, 45, 2) + .06 * np.sin(q_ := (p[..., 1] * mm * 7 + 2 * fbm(p, 200, 47))) * (1 - back) * .4
    for sd, k in ((81, 1.), (83, .8)):
        v = np.abs(fbm(p * [1, .45, 1], 62, sd, 2)); H += .5 * k * np.exp(-(v / .05) ** 2) * back * (w < .3) * (y < 40) * (y > -30); C += (np.exp(-(v / .06) ** 2) * back * (w < .3) * (y < 40))[..., None] * np.array([-9, -3, 2.]) * k
    # ногти
    for k in range(5):
        c, L, hw = (2.38, .62, 6.4) if k == 0 else (2.72, .62, 5.0 if k < 4 else 4.2); on = (f == k) & (fd > .15); a = (t - c) / L; b = lat * mm / hw
        e = (np.abs(a) ** 3.2 + np.abs(b) ** 3.2); nail = np.where(on, 1 - smooth(.90, 1.0, e), 0); rim = np.where(on, np.exp(-((e - 1.08) / .10) ** 2), 0)
        nc = np.array([232, 182, 164.]) + 14 * smooth(.2, -.2, np.abs(b) - .4)[..., None]; nc = nc + np.where(a > .62, 1, 0)[..., None] * np.array([6, 30, 36.]); nc = nc + (np.exp(-(((a + .78) / .22) ** 2 + (b / .55) ** 2)))[..., None] * np.array([10, 22, 24.])
        C = C * (1 - nail[..., None]) + nc * nail[..., None]; H = H * (1 - nail) + .5 * nail; H -= .9 * rim; C *= (1 - .22 * rim)[..., None]
    C *= (1 + .34 * cav(H, 2.2, 1.0))[..., None]; dirt = smooth(.25, .9, fbm(p, 42, 71)); C = C * (1 - .10 * dirt[..., None]) + np.array([120, 92, 66.]) * .10 * dirt[..., None]
    return C
def img(C): return np.dstack([np.clip(C[..., ::-1], 0, 255).astype(np.uint8), np.full((TS, TS), 255, np.uint8)])
if __name__ == '__main__' and sys.argv[1:] == ['info']:
    for i in ORD: print(i, NAMES[i], NAMES[PAR[i]] if PAR[i] >= 0 else '-', BIND[i][:3, 3].round(4), 'x', BIND[i][:3, 0].round(2), 'y', BIND[i][:3, 1].round(2), 'z', BIND[i][:3, 2].round(2))
    T = np.concatenate([V, UV, N], 1)[TRI].reshape(-1, 8).astype(np.float32); T[:, :3] *= 50
    chk = np.full((512, 512, 4), 255, np.uint8); g = (np.indices((512, 512)).sum(0) // 32) % 2; chk[..., :3] = np.where(g[..., None], [90, 130, 190], [150, 180, 220])
    c = T[:, :3].mean(0); im = [render(T, chk, c + np.array(e) * 22, c, 35, 480, 480) for e in ((0.01, 1, 0), (0.01, -1, 0), (1, 0, 0), (-1, 0, 0))]
    uvm = np.full((480, 480, 3), 255, np.uint8)
    for t in TRI: cv2.polylines(uvm, [(UV[t] * 480).astype(np.int32)], True, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.imwrite('/tmp/hands.jpg', np.hstack(im + [uvm]))
if __name__ == '__main__' and sys.argv[1:] == ['poses']:
    g = np.full((64, 64, 4), 255, np.uint8); g[..., :3] = (150, 175, 215); cv2.imwrite('/tmp/hands.jpg', shots(g))
if __name__ == '__main__' and sys.argv[1:2] == ['look']:
    M = Map(); g, b = img(glove(M)), img(bare(M)); cv2.imwrite('/tmp/hand_glove.png', g); cv2.imwrite('/tmp/hand_skin.png', b)
    cv2.imwrite('/tmp/hands.jpg', np.hstack([shots(g, S=330), shots(b, S=330)]), [1, 92])
GLOVE_K, SKIN_K = 1.75, 1.10                            # картинка светлее, чем надо: в игре умножается на цвет перчатки костюма / кожи игрока
def quat(m):
    from scipy.spatial.transform import Rotation; return Rotation.from_matrix(m[:3, :3]).as_quat()   # x y z w
def export(res):
    """hand.bin (STH1, big-endian): кости, вершины, треугольники, позы. Система — кость кисти руки: начало в запястье, пальцы +y, ладонь +x, большой палец −z; метры"""
    T = np.diag([-1., -1, 1, 1]) @ np.array([[1, 0, 0, -BIND[0][0, 3]], [0, 1, 0, -BIND[0][1, 3]], [0, 0, 1, -BIND[0][2, 3]], [0, 0, 0, 1]]); Ti = np.linalg.inv(T)
    v = (np.c_[V, np.ones(len(V))] @ T.T)[:, :3]; n = N @ T[:3, :3].T; o = bytearray(b'STH1')
    def f(a): o.extend(np.asarray(a, '>f4').tobytes())
    def i(a): o.extend(np.asarray(a, '>i4').tobytes())
    i([len(NAMES), len(V), len(TRI), len(POSES)])
    for k in ORD: assert PAR[k] < 0 or ORD.index(PAR[k]) < ORD.index(k)
    i(ORD); i(PAR)
    for k in range(len(NAMES)): f((T @ LOC[k] if PAR[k] < 0 else LOC[k])[:3].T.ravel()); f((IBM[k] @ Ti)[:3].T.ravel())     # по столбцам: X Y Z сдвиг
    aos = []
    for q in ('open', 'relaxed', 'fist'): a, b = skin(POSES[q]); aos.append(ao_vert(a, b))
    for k in range(len(V)): f(v[k]); f(n[k]); f(UV[k]); i(JI[k]); f(JW[k]); f([a[k] for a in aos])
    i(TRI.ravel())
    for q in ('open', 'relaxed', 'fist'):
        for m in locals_(POSES[q]): f(quat(m))
    A = os.path.join(res, 'assets', 'stalarms'); os.makedirs(os.path.join(A, 'textures'), exist_ok=True); open(os.path.join(A, 'hand.bin'), 'wb').write(o)
    M = Map(); m3 = M.m[..., None]
    for nm, c, k in (('glove', glove(M), GLOVE_K), ('skin', bare(M), SKIN_K)):
        c = np.clip(c * k, 0, 255); print(nm, 'средний цвет', c[M.m].mean(0).round(1)); cv2.imwrite(os.path.join(A, 'textures', f'hand_{nm}.png'), img(c)[..., :3], [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print(len(o), 'байт'); 
if __name__ == '__main__' and sys.argv[1:2] == ['out']: export(sys.argv[2])
