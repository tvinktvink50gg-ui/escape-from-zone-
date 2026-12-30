"""Рисованные лица Зоны: скруглённая голова с крупными простыми чертами, без фотографий.
python3 toon.py [номер …] → pkg/assets/stalface/toon/N.bin, skins/…/textures/toon/N.jpg и N_h.png; лист /tmp/toon.jpg
Точки модели: 1/16 блока, y вниз (низ головы 0, макушка −8), лицо к −z. Части: 0 кожа, 1–2 глаза, 4 волосы. Формат — как у cube.py."""
import sys, os, struct, numpy as np, cv2
R = os.path.dirname(os.path.abspath(__file__)) + '/'; OUT = R + 'pkg/assets/stalface/toon/'; TX = R + 'skins/assets/stalface/textures/toon/'
HALF = np.array([3.92, 4.05, 3.95]); CEN = np.array([0, -4.0, 0.])
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
ga = lambda d, s: np.exp(-(d / s) ** 2)
# ---------------------------------------------------------------- шум
_P = np.random.RandomState(7).rand(64, 64, 64).astype(np.float32)
def noise(x, y, z=0.):
    x, y, z = np.broadcast_arrays(np.asarray(x, float), y, z); i = [np.floor(c).astype(int) for c in (x, y, z)]; f = [c - k for c, k in zip((x, y, z), i)]; f = [c * c * (3 - 2 * c) for c in f]; r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + _P[(i[0] + a) & 63, (i[1] + b) & 63, (i[2] + c) & 63] * (f[0] if a else 1 - f[0]) * (f[1] if b else 1 - f[1]) * (f[2] if c else 1 - f[2])
    return r * 2 - 1
# ---------------------------------------------------------------- лица
D = dict(pow=4.1, jaw=.17, fat=0., chin=.30, nw=1., nl=0., nh=1., hump=0., ew=.64, eh=.225, ex=1.50, ey=-4.58, tilt=0., mw=1.02, my=-1.88, lip=.72, frown=.05, brow=1., bang=0., by=-5.28, bt=.20, cheek=.2, skin=(214, 164, 134), hair=(58, 42, 32), iris=(92, 124, 142), age=.2, bags=.2, stub=.35, beard=None, style='short', red=.5, scar=(), freck=0., ears=1., lid=.16)
def F_(**k): d = dict(D); d.update(k); return d
F = [
 F_(jaw=0.16, nw=1.08, hump=.10, bang=.10, stub=.6, hair=(52, 38, 28), style='crop', age=.35, skin=(206, 156, 126)),                                              # 0 обычный сталкер
 F_(jaw=0.14, nw=1.2, age=1., style='bald', beard='full', hair=(172, 168, 160), iris=(98, 140, 168), skin=(204, 150, 122), bags=.7, eh=.20, frown=.10),            # 1 старый вояка: седая борода
 F_(jaw=0.24, nw=.84, brow=.75, bt=.15, stub=.12, hair=(132, 98, 62), style='side', age=0., freck=.8, iris=(96, 142, 138), skin=(226, 180, 152), ears=1.2, eh=.25), # 2 молодой русый
 F_(jaw=0.10, nw=1.45, nl=-.1, chin=.42, brow=1.2, bt=.24, bang=.14, stub=.85, hair=(44, 34, 28), style='buzz', iris=(104, 78, 52), age=.45, scar=((1.55, -6.2, 1.8, -5.1), (1.9, -3.85, 2.2, -2.5)), fat=.05),        # 3 широкий, сломанный нос, шрам
 F_(jaw=0.16, nw=1.25, nl=.1, fat=.05, beard='mustache', hair=(84, 58, 38), style='crop', iris=(120, 86, 56), age=.55, bags=.6, stub=.25),                           # 4 усатый
 F_(jaw=0.12, nw=1.12, nh=.80, cheek=.34, eh=.19, tilt=.09, brow=.85, hair=(28, 24, 24), style='short', iris=(74, 52, 38), skin=(204, 154, 112), stub=.2, age=.25, red=.3),                 # 5 степняк
 F_(jaw=0.26, nw=.92, hump=.14, fat=-.05, cheek=.30, beard='full', hair=(134, 74, 40), style='side', iris=(104, 134, 92), skin=(220, 170, 142), age=.35, freck=.4),          # 6 худой, рыжая борода
 F_(jaw=0.08, nw=1.3, nh=1.05, fat=.12, chin=.18, style='bald', hair=(74, 58, 46), stub=.12, red=.9, iris=(112, 124, 128), age=.4, bags=.5),                       # 7 полный, лысый
 F_(jaw=0.15, nw=1.12, hump=.16, beard='big', hair=(30, 25, 23), style='swept', iris=(78, 54, 38), skin=(198, 146, 112), brow=1.3, bt=.26, age=.35),                           # 8 густая чёрная борода
 F_(jaw=0.23, nw=.9, bang=.20, brow=.95, stub=.45, hair=(38, 30, 26), style='crop', iris=(126, 156, 168), age=.05, frown=.06, skin=(214, 166, 138)),                            # 9 наглый, бритые виски
 F_(jaw=0.19, nw=1.05, nl=.12, hump=.10, style='recede', hair=(154, 152, 148), stub=.5, age=1., bags=.9, iris=(120, 132, 138), eh=.19, fat=-.03, skin=(208, 160, 134)),            # 10 седой, морщины
 F_(jaw=0.06, nw=1.2, chin=.52, brow=1.15, bt=.24, bang=.12, stub=.9, style='crop', hair=(70, 54, 42), iris=(94, 134, 166), scar=((-2.15, -6.5, -2.5, -5.05), (-2.45, -3.7, -2.35, -2.9)), age=.4),                      # 11 мощная челюсть, шрам через бровь
 F_(jaw=0.18, nw=1.0, nh=.9, brow=.85, bt=.17, stub=.2, hair=(178, 142, 92), style='short', iris=(118, 152, 172), skin=(228, 182, 156), age=.05, freck=.5, red=.7),              # 12 светлый, простое лицо
 F_(jaw=0.18, nw=1.12, nl=.14, hump=.2, stub=.95, hair=(28, 24, 23), style='swept', iris=(72, 50, 36), skin=(182, 130, 96), bags=.6, brow=1.2, bt=.23, age=.3, red=.3),              # 13 смуглый, щетина
 F_(jaw=0.17, nw=1.15, beard='goatee', style='long', hair=(104, 90, 78), iris=(104, 130, 100), age=.75, bags=.6, scar=((2.0, -4.0, 2.7, -1.9), (2.5, -3.7, 2.1, -2.3)), skin=(204, 152, 124)),    # 14 ветеран, шрамы
]
# ---------------------------------------------------------------- форма
SIDES = {  # сторона: (s, t) → точка куба
 'f': lambda s, t: (s, t, -1 + 0 * s), 'b': lambda s, t: (-s, t, 1 + 0 * s), 'r': lambda s, t: (1 + 0 * s, t, s), 'l': lambda s, t: (-1 + 0 * s, t, -s), 'u': lambda s, t: (s, -1 + 0 * s, -t), 'd': lambda s, t: (s, 1 + 0 * s, t)}
class Head:
    def __init__(h, p): p = dict(p); hc = np.array(p['hair'], float); p['hair'] = tuple((hc * .68 + hc.mean() * .32) * .88); h.p = p; h.e = (p['ex'], p['ey'], p['ew'], p['eh'])
    # --- глаз: клетка сетки → миндалина
    def eyeST(h): ex, ey, a, b = h.e; return ex / 4.03, (ey + 4) / 4.05, a / 4.03, b / 4.05
    def prof(h, p):
        """половинная высота века: верх и низ; p −1 — внутренний угол"""
        q = np.clip(np.abs(p), 0, 1); up = (1 - q ** 2.4) * .98 + .04; lo = (1 - np.abs(np.clip(p, -1, 1) + .1) ** 2.0 / 1.21) * .76 + .04; k = ss(1, 2.1, np.abs(p)); return up * (1 - k) + k, lo * (1 - k) + k
    def pq(h, s, t):
        """место относительно глаза в клетках сетки: p по ширине (−1 внутри, 1 снаружи), q по высоте"""
        es, et, a, b = h.eyeST(); return (np.abs(s) - es) / a, (t - et) / b
    def warp(h, s, t):
        p, q = h.pq(s, t); u, l = h.prof(p); b = h.eyeST()[3]; f = lambda q, r: np.where(np.abs(q) <= 1, q * r, np.sign(q) * (r + (np.abs(q) - 1) * (1 + (1 - r) / 1.6 * (np.abs(q) < 2.6))))
        g = lambda q, r: np.where(np.abs(q) >= 2.6, q, f(q, r)); q2 = np.where(q < 0, g(q, u), g(q, l)); return s, t + (q2 - q) * b + h.p['tilt'] * -b * np.clip(p, -1.5, 1.5) * ss(2.6, 1, np.abs(q)) * ss(2.4, 1.2, np.abs(p))
    # --- основа
    def base(h, v):
        P = h.p; v = np.stack(np.broadcast_arrays(*v), -1).astype(float); k = P['pow']; v = v / (np.abs(v) ** k).sum(-1, keepdims=True) ** (1 / k); n = nrm(np.sign(v) * np.abs(v) ** (k - 1) + v * .12); o = CEN + v * HALF; y = o[..., 1]
        o[..., 0] *= (1 - P['jaw'] * ss(-3.6, -.1, y)) * (1 - .035 * ss(-5.8, -8, y)) * (1 + P['fat'] * ga(y + 2.1, 1.7)); o[..., 2] *= 1 - .10 * ss(-2.6, 0, y) * (o[..., 2] > 0); return o, n
    def lift(h, o, n, beard=True):
        """черты лица: насколько поверхность выше основы"""
        P = h.p; x, y = o[..., 0], o[..., 1]; X = np.abs(x); w = ss(.45, .85, -n[..., 2]); H = 0 * x; ex, ey, a, b = h.e
        H = H + (.34 * ga(y - P['by'] - .05 * X, .42) * ss(.05, .7, X) * ss(3.5, 2.4, X) + .10 * ga(y - P['by'], .5) * ss(.8, 0, X)) * (.6 + .4 * P['brow'])                     # надбровье
        d = np.sqrt(((X - ex) / (a * 1.75)) ** 2 + ((y - ey + .05) / (b * 2.35)) ** 2); H = H - .36 * ss(1.25, .45, d)                                                             # глазница
        H = H + (P['cheek'] * .85) * ga(X - 2.45, .85) * ga(y + 3.55, .55) - (.11 - P['fat']) * ga(X - 2.35, .70) * ga(y + 2.15, .80) + .10 * ga(X - 2.7, .7) * ga(y + .95, .5)
        yt = -3.30 + P['nl']; nw = P['nw']; u = np.clip((y + 5.25) / (yt + 5.25), 0, 1); wd = (.40 + .16 * u ** 1.5) * (.7 + .3 * nw); z = (.14 + (.52 * P['nh'] - .14) * u ** 1.15 + P['hump'] * ga(u - .45, .24)) * ss(-5.9, -5.0, y) * ss(yt + .46, yt - .02, y)       # спинка
        cr = np.exp(-(X / wd) ** 2 * 1.1); H = np.maximum(H, 0) + np.minimum(H, 0) * (1 - ss(wd * 2.1, wd * 1.1, X) * ss(-5.7, -5.0, y) * ss(yt + .5, yt, y)) + z * cr
        H = H + .50 * P['nh'] * np.exp(-(X / (.60 * (.5 + .5 * nw))) ** 2 - (np.where(y > yt + .02, (y - yt - .02) / .36, (y - yt - .02) / .66)) ** 2) + .36 * np.sqrt(nw) * np.exp(-((X - .60 * nw) / (.27 * nw)) ** 2 - ((y - yt - .16) / .27) ** 2)     # шарик и крылья
        my, mw, L = P['my'], P['mw'], P['lip']; c = my + P['frown'] * (X / mw) ** 2 * 1.2 - .02 + .030 * np.cos(X / mw * 4.2); m = ss(mw * 1.12, mw * .72, X); H = H + .20 * ga(X, 1.7) * ga(y - my, .95)
        H = H + m * L * (.15 * ga(y - c + .20, .15) - .15 * ga(y - c, .08) + .20 * ga(y - c - .27, .19)) - .09 * ga(X, .75) * ga(y - c - .66, .20) - .08 * ga(X - mw * 1.12, .2) * ga(y - c, .22)    # губы, уголки
        H = H + P['chin'] * np.exp(-(X / 1.15) ** 2 - ((y + .72) / .62) ** 2) - .05 * P['age'] * ga(X - 1.45 - .30 * (y + 2.6), .13) * ss(-3.3, -2.9, y) * ss(-1.4, -1.9, y)                       # подбородок, складка у носа
        H = H * w
        if beard: H = H + h.beard(o, n)[1]
        return H + h.brows(o, n) * .035
    def brows(h, o, n):
        P = h.p; x, y = o[..., 0], o[..., 1]; X = np.abs(x); t = (X - .62) / 2.0; c = P['by'] + .10 - P['bang'] * 1.4 * (.45 - t) * -1 - .22 * np.sin(np.clip(t, 0, 1) * np.pi * .8) ; c = P['by'] + .12 + P['bang'] * 1.5 * (.5 - t) - .20 * np.sin(np.clip(t, 0, 1) * 2.6)
        th = P['bt'] * (1.06 - .55 * np.clip(t, 0, 1) ** 2) * (1 + .22 * noise(x * 6, y * 2.2, 3) + .22 * noise(x * 15 + y * 9, y * 4, 5)); return ss(1.15, .45, np.abs(y - c) / np.maximum(th * np.sqrt(ss(-.10, .22, t)), 1e-3)) * ss(-.10, -.02, t) * ss(1.06, .94, t) * ss(.35, .7, -n[..., 2])
    # --- борода: где (0…1) и толщина
    def beard(h, o, n):
        P = h.p; k = P['beard']; x, y, z = o[..., 0], o[..., 1], o[..., 2]
        if not k: return 0 * x, 0 * x
        X = np.abs(x); fr = ss(.3, .8, -n[..., 2]); r = np.where(z < -1.6, 0, (z + 1.6)); j = .10 * noise(x * 3, y * 3, z * 3); my, mw = P['my'], P['mw']; lips = ss(1.04, .84, np.sqrt((x / (mw * .98)) ** 2 + ((y - my - .05) / .40) ** 2)) * fr
        top = -2.30 - .30 * ss(1.0, 2.0, X) - .55 * ss(2.2, 3.7, X) - 1.25 * np.clip(r / 1.5, 0, 1) + j; full = ss(-.10, .12, y - top) * ss(.9, .5, z)
        mus = ss(-.10, .10, y - (-2.62 + .10 * X + .8 * j)) * ss(.10, -.10, y - (my - .16 + .34 * ss(.7, 1.5, X) + .30 * ss(1.1, 1.5, X))) * ss(1.72, 1.45, X) * fr
        chin = ss(1.25, 1.0, X + j) * ss(-.1, .12, y - (my + .52 - .9 * ss(.75, 1.05, X))) * fr
        m = dict(full=np.maximum(full, mus), big=np.maximum(full, mus), mustache=mus, goatee=np.maximum(mus, np.maximum(chin, ss(.34, .2, np.abs(X - mw * 1.12)) * ss(-.1, .1, y - my + .2) * fr)))[k] * (1 - lips)
        cl = noise(x * 2.4 + y * .3, y * .9, z * 2.4); d = dict(full=.20, big=.34, mustache=.13, goatee=.17)[k]; return m, m * d * (1 + .28 * cl) * (1 + (.9 if k == 'big' else .45) * ss(-1.6, -.3, y) * ss(3.4, 1.2, X) * fr * (k != 'mustache'))
    def skin(h, side, s, t, full=True):
        if side == 'f': s, t = h.warp(s, t)
        o, n = h.base(SIDES[side](s, t)); return (o + n * h.lift(o, n)[..., None], o, n) if full else (o, n)
    # --- волосы: край причёски и толщина
    def hair(h, o, n):
        st = h.p['style']; x, y, z = o[..., 0], o[..., 1], o[..., 2]; a = np.degrees(np.abs(np.arctan2(x, -z))); w_, l_ = h.flow(o); j = .16 * noise(x * 1.7, y * 1.2, z * 1.7 + 5) + .24 * np.abs(noise(w_ * 1.35, l_ * .2, 21)); rec = {'recede': 1.0, 'mohawk': -.1}.get(st, 0.)
        B = np.interp(a, [0, 22, 38, 50, 60, 70, 80, 90, 112, 124, 150, 180], [-6.72 - rec * .55, -6.74 - rec * 1.0, -6.6 - rec * 1.1, -6.0 - rec * .4, -5.2, -3.9, -4.0, -5.35, -5.35, -3.4, -2.3, -2.1])
        if st == 'long': B = np.interp(a, [0, 20, 40, 55, 70, 90, 120, 180], [-6.5, -6.45, -6.1, -5.0, -3.0, -2.2, -1.3, -1.1])
        if st == 'side': B = B + .55 * ss(-1.0, 2.2, x) * ss(46, 30, a) - .05
        m = B + j * .7 - y; top = ss(-6.4, -7.7, y); T = np.full_like(x, .30)
        if st == 'crop': T = .22 + .20 * top
        if st == 'short': T = .26 + .34 * top + .22 * ss(-1, -3.6, z) * top
        if st == 'side': p_ = x + 1.35; T = .28 + .55 * top * ss(-.1, .7, p_) + .30 * top * ss(.1, -.6, p_) - .22 * top * ga(p_, .20) + .38 * ss(.5, -3.6, z) * top * ss(0, .8, p_) * ss(4.2, 2.6, x)
        if st == 'swept': T = .30 + .48 * top + .40 * ss(-1.0, -3.4, z) * top
        if st == 'recede': T = .24 + .16 * top
        if st == 'long': T = .42 + .30 * top + .14 * ss(-4, -2, y)
        if st == 'mohawk': c = ss(1.95, 1.45, np.abs(x) + .12 * j); T = .34 + .62 * top; m = np.where(top > .02, np.minimum(m, (c - .5) * 1.6), -1)
        w, l = h.flow(o); T = T * (1 + .24 * noise(w * 1.55, l * .28, 9) + .10 * noise(w * 3.6, l * .5, 11)); return m, T * .80
    def flow(h, o):
        """координаты поперёк и вдоль прядей"""
        st = h.p['style']; x, y, z = o[..., 0], o[..., 1], o[..., 2]; top = ss(-6.6, -7.6, y); a = np.arctan2(x, -z)
        if st == 'side': return (z + .35 * x) * top + (a * 3.2 + .25 * y) * (1 - top), x * top + y * (1 - top)
        return (x + .22 * z) * top + (a * 3.2 + (.55 * y if st == 'swept' else .1 * y)) * (1 - top), z * top + y * (1 - top)
# ---------------------------------------------------------------- картинка кожи: места сторон
TS = 1024; REG = dict(f=(0, 0, 680), r=(684, 0, 340), l=(684, 344, 340), b=(0, 684, 340), u=(344, 684, 340), d=(688, 688, 160), e=(688, 852, 168), a=(860, 688, 160), k=(862, 852, 160)); PAD = 4
def uvof(g, s, t): x, y, w = REG[g]; return (x + PAD + (np.asarray(s) + 1) / 2 * (w - 2 * PAD)) / TS, (y + PAD + (np.asarray(t) + 1) / 2 * (w - 2 * PAD)) / TS
def texels(w, lim=1.03): c = np.clip((np.arange(w) + .5 - PAD) / (w - 2 * PAD) * 2 - 1, -lim, lim); return np.meshgrid(c, c)
C = lambda c: np.array(c, float) / 255
def mix(a, b, k): return a + (b - a) * np.asarray(k)[..., None]
def paintSkin(h, side, w):
    P = h.p; s, t = texels(w); q, o, n = h.skin(side, s, t); x, y, z = o[..., 0], o[..., 1], o[..., 2]; X = np.abs(x); fr = ss(.4, .85, -n[..., 2]); sk = C(P['skin']); ex, ey, a, b = h.e; age = P['age']; hc = C(P['hair'])
    N = nrm(np.cross(np.gradient(q, axis=1), np.gradient(q, axis=0))); N *= np.sign((N * n).sum(-1, keepdims=True) + 1e-9)
    c = np.broadcast_to(sk, o.shape).copy(); red = sk * [.97, .78, .73]; dark = sk * [.66, .52, .50]; lite = np.minimum(sk * [1.12, 1.13, 1.14], 1)
    c = mix(c, lite, .30 * ga(X, 1.6) * ga(y + 6.3, .8) * fr + .35 * ga(X - 2.4, .8) * ga(y + 3.75, .4) * fr + .4 * ga(X, .20) * ss(-5.4, -4.6, y) * ss(-3.1, -3.3, y) * fr)
    c = mix(c, red, P['red'] * (.55 * ga(X - 2.35, .9) * ga(y + 3.0, .7) + .55 * ga(X, .6) * ga(y + 3.2, .42)) * fr); c = mix(c, red, .25 * ss(-1.4, 0, y))
    c = mix(c, dark, .55 * ss(-1.0, .05, y) * ss(.2, .8, n[..., 1]) + .25 * ss(.3, .9, n[..., 1]))
    # глазница, веки, мешки
    p, e_ = h.pq(s, t) if side == 'f' else (s * 0 + 9, t * 0 + 9); d = np.sqrt(((X - ex) / (a * 1.5)) ** 2 + ((y - ey + .12) / (b * 2.1)) ** 2); c = mix(c, dark, .55 * ss(1.2, .5, d) * fr)
    c = mix(c, sk * [.70, .54, .56], (.30 + .5 * P['bags']) * ga(X - ex + .05, a * .85) * ga(y - ey - b * 1.75, .17) * fr); c = mix(c, lite, .30 * P['bags'] * ga(X - ex, a * .8) * ga(y - ey - b * 2.5, .14) * fr)
    if side == 'f':
        lash = ss(1.55, 1.12, -e_) * (e_ < 0) * ss(1.16, .98, np.abs(p)); c = mix(c, C((48, 34, 29)), .80 * lash); c = mix(c, dark * .8, .65 * ss(1.55, 1.1, e_) * (e_ > 0) * ss(1.10, .9, np.abs(p))); c = mix(c, dark * .85, .60 * ga(-e_ - 2.25, .20) * ss(1.35, .9, np.abs(p)))      # ресницы, нижний край, складка века
    # нос и рот
    yt = -3.30 + P['nl']; nw = P['nw']; c = mix(c, dark, .42 * ga(X - .72 * nw - .16, .20) * ga(y - yt + .15, .55) * fr); c = mix(c, C((52, 28, 24)), .95 * ss(1.1, .6, np.sqrt(((X - .33 * nw) / (.19 * nw)) ** 2 + ((y - yt - .43) / .12) ** 2)) * fr); c = mix(c, dark, .55 * ga(X, .75 * nw) * ga(y - yt - .52, .16) * fr)
    my, mw = P['my'], P['mw']; cy = my + P['frown'] * (X / mw) ** 2 * 1.2 - .02 + .030 * np.cos(X / mw * 4.2); lipc = sk * [.78, .67, .65]; bow = .20 - .10 * ga(X, .16) - .16 * (X / mw) ** 2; lo = .32 - .26 * (X / mw) ** 2
    c = mix(c, lipc, .85 * ss(-bow - .05, -bow + .05, y - cy) * ss(lo + .06, lo - .06, y - cy) * ss(mw * 1.02, mw * .9, X) * fr); c = mix(c, np.minimum(lipc * 1.10, 1), .25 * ga(y - cy - .24, .08) * ga(X, .6) * fr)
    c = mix(c, C((58, 26, 24)), .92 * ss(.075, .03, np.abs(y - cy)) * ss(mw * 1.10, mw * .98, X) * fr); c = mix(c, dark, .42 * ga(y - cy - .62, .15) * ga(X, .62) * fr + .45 * ga(X - mw * 1.12, .16) * ga(y - cy - .02, .2) * fr)
    # возраст: крупные мазки, не поры
    line = lambda d_, w_, k: (k * ga(d_, w_), .55 * k * ga(d_ - w_ * 1.9, w_ * 1.1))
    def stroke(d_, w_, k):
        nonlocal c; a_, b_ = line(d_, w_, k); c = mix(c, dark, a_); c = mix(c, lite, b_)
    wob = .06 * noise(x * 1.1, y * 1.1, 2)
    stroke(X - 1.28 - .42 * (y + 3.0) - .1 * ss(-2.4, -1.4, y), .12, (.05 + .55 * age) * ss(-3.25, -2.9, y) * ss(-1.35, -1.9, y) * fr)
    for k_, yy in ((1., -6.15), (.8, -6.5), (.6, -6.85)): stroke(y - yy - .10 * np.cos(x * 1.2) - wob, .055, .55 * k_ * ss(.25, .8, age) * ss(2.3, 1.5, X) * fr)
    stroke(X - .26 - .08 * (y + 5.6), .05, (.10 + .55 * age) * ss(-6.0, -5.75, y) * ss(-5.15, -5.4, y) * fr)
    for g in (-.22, 0, .22): stroke(y - ey - g * (1 + 1.6 * (X - ex - a)) * 1.1, .035, .55 * ss(.35, .9, age) * ss(ex + a * 1.12, ex + a * 1.3, X) * ss(ex + a * 1.95, ex + a * 1.6, X) * fr)
    # щетина и бритая голова: ровный тон
    j = noise(x * 6, y * 6, z * 6) * .5 + noise(x * 14, y * 14, z * 14) * .5; r = np.where(z < -1.6, 0, z + 1.6); top = -2.45 - .25 * ss(1., 2., X) - .6 * ss(2.2, 3.7, X) - 1.2 * np.clip(r / 1.5, 0, 1)
    zone = ss(-.15, .35, y - top) * ss(1.0, .4, z) * (1 - .75 * ss(1.05, .8, np.sqrt((x / mw) ** 2 + ((y - my - .06) / .42) ** 2)) * fr) * (1 - .5 * ga(X, .5) * ga(y - my - .75, .2)); shade = hc * .55 + sk * [.34, .32, .33]
    c = mix(c, shade, np.clip(P['stub'] * zone * (.62 + .16 * j), 0, 1))
    m, T = h.hair(o, n) if P['style'] != 'bald' else (h_ring(h, o), 0); m2 = m if P['style'] not in ('mohawk',) else h_ring(h, o, 0); k = dict(bald=.13, buzz=.80, mohawk=.50).get(P['style'], .85); c = mix(c, hc * .8 + sk * .14, k * ss(-.12, .22, m2) * (.90 + .16 * j))
    if P['beard']:
        bm, bh = h.beard(o, n); w_ = x * ss(.2, .8, -n[..., 2]) + z * ss(.8, .2, -n[..., 2]); st = .45 * noise(w_ * 5.5 + 2 * noise(x, y, z), y * 1.1) + .6 * noise(w_ * 17 + 2 * noise(x * 1.5, y * 1.5, z), y * 2.6, 3) + .5 * noise(w_ * 34, y * 5, 6); edge = bm + .55 * (noise(w_ * 24, y * 7, 8) - .1) * ss(.02, .3, bm) * ss(1., .7, bm); edge = np.maximum(edge, .75 * ss(.10, .45, noise(x * 21 + 5, y * 21, z * 21)) * ss(.0, .12, bm)); c = mix(c, hc * (1.0 + .42 * st[..., None]) * (.80 + .35 * ss(.1, .5, bh)[..., None]), ss(.30, .75, edge) * .96)
    br = h.brows(o, n); st = noise(x * 9 + y * 5, y * 3, 1); hb = np.minimum(hc * (.62 if hc.mean() < .5 else .72), 1); st2 = noise(x * 24 + y * 15, y * 5, 4); c = mix(c, hb * (1 + .25 * st[..., None]), np.clip(br * (.74 + .30 * st2), 0, .92))
    if P['freck']: f = noise(x * 9, y * 9, z * 9 + 7); c = mix(c, sk * [.74, .55, .46], .42 * P['freck'] * ss(.40, .58, f) * ga(y + 3.6, .8) * ss(3.6, 2.6, X) * fr)
    for x0, y0, x1, y1 in P['scar']: v = np.array([x1 - x0, y1 - y0]); L = np.linalg.norm(v); u = ((x - x0) * v[0] + (y - y0) * v[1]) / L; e = ((x - x0) * v[1] - (y - y0) * v[0]) / L + .07 * np.sin(u * 3.1); f = ss(0, .3, u) * ss(L, L - .3, u) * fr; c = mix(c, sk * [.84, .64, .60], .75 * f * ss(.17, .08, np.abs(e))); c = mix(c, np.minimum(sk * [1.12, .98, .95], 1), .7 * f * ss(.075, .03, np.abs(e)))
    # мягкий свет сверху, углубления темнее
    H = ((q - o) * n).sum(-1); B = cv2.GaussianBlur(H, (0, 0), w * .022) - H; B2 = cv2.GaussianBlur(H, (0, 0), w * .05) - H; L = (N * nrm(np.array([.0, -.75, -.66]))).sum(-1); c = c * (1 - .62 * np.clip(B, 0, .28) - .42 * np.clip(B2, 0, .4) + .20 * np.clip(-B, 0, .3))[..., None] * (.90 + .13 * L)[..., None]
    big, mid = noise(x * .9 + 3, y * .9, z * .9), noise(x * 2.3, y * 2.3, z * 2.3 + 4); fine, pore = noise(x * 13, y * 13, z * 13), noise(x * 27, y * 27, z * 27); sd = P['seed'] = P.get('seed', 0)
    c = c * (1 + .06 * mid + .045 * fine + .055 * pore)[..., None]; c = mix(c, sk * [.80, .60, .55], .22 * ss(.15, .75, noise(x * 1.7 + 9, y * 1.7, z * 1.7)) * fr)                                    # пятна, поры
    dots = noise(x * 21 + 5, y * 21, z * 21); c = mix(c, hc * .5 + sk * .10, np.clip(P['stub'] + .15, 0, 1) * zone * .55 * ss(.12, .50, dots) * (1 - ss(.25, .6, h.beard(o, n)[0])))                      # отдельные волоски щетины
    g = noise(x * .8 + sd * 5.3, y * .8 + sd, z * .8) * .6 + noise(x * 2.1 + sd, y * 1.5, z * 2.1) * .4; dirt = ss(.05, .55, g + .25 * ss(-3.0, -1.0, y) + .15 * ga(X - 3.2, .8)) * (.42 + .25 * noise(x * 7, y * 5, z * 7)); c = mix(c, C((70, 58, 46)), .58 * dirt * (1 - .6 * ss(1.4, .6, d) * fr))      # грязь
    l_ = c.mean(-1, keepdims=True); c = l_ + (c - l_) * .70; return np.clip(c * [.85, .85, .83], 0, 1)
def h_ring(h, o, r=.3): s = h.p['style']; h.p = dict(h.p, style='recede' if r else 'crop'); m = h.hair(o, o)[0] - r * .3; h.p = dict(h.p, style=s); return m
def paintEye(h, w):
    P = h.p; s, t = texels(w); r = np.hypot(s, t); ir = C(P['iris']) * .62 + C(P['iris']).mean() * .16; c = np.broadcast_to(C((168, 160, 150)), s.shape + (3,)).copy(); c = mix(c, C((146, 104, 94)), .55 * ss(.42, .75, np.abs(s))); a = np.arctan2(t, s); RI = .275
    k = ss(RI, RI - .05, r); col = ir * (.80 + .20 * noise(a * 5, r * 3)[..., None]) * (1 + .55 * ss(.0, .5, t / RI)[..., None]); col = mix(col, ir * .30, ss(RI - .11, RI - .02, r)); c = mix(c, col, k); c = mix(c, C((14, 12, 13)), ss(.125, .100, r)); c = mix(c, C((255, 255, 255)), .62 * ss(.045, .02, np.hypot(s + .07, t + .05)))
    return c * (1 - .55 * ss(.12, -.20, t))[..., None]
def paintEar(h, w):
    P = h.p; s, t = texels(w); r = np.hypot(s, t); sk = C(P['skin']); c = np.broadcast_to(sk * [1.0, .88, .85], s.shape + (3,)).copy(); c = mix(c, sk * [.62, .44, .41], .70 * ss(.74, .52, r) * ss(.62, .30, t)); c = mix(c, sk * [.98, .80, .76], .75 * ss(.30, .10, np.abs(np.hypot(s - .12, (t + .02) * .8) - .30) * 2) * ss(.35, -.1, s)); c = mix(c, sk * [.36, .22, .20], .8 * ss(.22, .10, np.hypot(s + .22, (t - .08) * .7))); c = c * (1 - .15 * ss(.2, 1, t) + .07 * noise(s * 14, t * 14) + .05 * noise(s * 40, t * 40))[..., None]; c = mix(c, C((70, 58, 46)), .30 * ss(-.1, .6, noise(s * 3 + h.p.get('seed', 0), t * 3))); l_ = c.mean(-1, keepdims=True); return np.clip((l_ + (c - l_) * .62) * .79, 0, 1)
def paintHair(h):
    """полоса 1024×512: шесть сторон по 340×256"""
    P = h.p; W = np.zeros((512, 1024, 4)); hc = C(P['hair']); W[..., :3] = hc; W[..., 3] = 1
    if P['style'] in ('bald', 'buzz'): return W[:64, :64]
    for g, (cx, cy) in HREG.items():
        u = np.clip((np.arange(340) + .5 - PAD) / (340 - 2 * PAD) * 2 - 1, -1.03, 1.03); v = np.clip((np.arange(256) + .5 - PAD) / (256 - 2 * PAD) * 2 - 1, -1.03, 1.03); s, t = np.meshgrid(u, v); o, n = h.base(SIDES[g](s, t)); m, T = h.hair(o, n); w, l = h.flow(o)
        k = .35 * noise(w * 1.55, l * .28, 9) + .45 * noise(w * 3.6, l * .5, 11) + .55 * noise(w * 9, l * .7, 13) + .60 * noise(w * 21, l * 1.2, 14); c = hc * (.92 + .34 * k)[..., None]; c = mix(c, np.minimum(hc * 1.35 + .03, 1), .22 * ss(.25, 1.0, k) * ss(.2, .9, -n[..., 1])); c = c * (.58 + .42 * ss(.0, .55, m))[..., None] * (.86 + .16 * ss(.2, 1, -n[..., 1]))[..., None]
        W[cy:cy + 256, cx:cx + 340, :3] = np.clip(c, 0, 1)
    return W
HREG = dict(f=(0, 0), r=(342, 0), l=(684, 0), b=(0, 256), u=(342, 256), d=(684, 256))
def huv(g, s, t): x, y = HREG[g]; return (x + PAD + (np.asarray(s) + 1) / 2 * (340 - 2 * PAD)) / 1024, (y + PAD + (np.asarray(t) + 1) / 2 * (256 - 2 * PAD)) / 512
# ---------------------------------------------------------------- сетка
def lines(h, lod):
    """линии передней стороны (густо у глаз, носа и рта) и редкие — для боков; редкие входят в густые"""
    es, et, a, b = h.eyeST(); k = (1, 2, 4)[lod]; sp = lambda *z: np.concatenate([np.linspace(p, q, max(1, round(n / k)), endpoint=False) for p, q, n in z]); H = sp((0, es - a, 11), (es - a, es + a, 14), (es + a, 1, 8)); S = np.r_[-1, -H[:0:-1], H, 1]
    T = np.r_[sp((-1, -.62, 4), (-.62, et - b, 12), (et - b, et + b, 6), (et + b, .12, 5), (.12, .34, 8), (.34, .74, 16), (.74, 1, 5)), 1]; i0, i1 = np.searchsorted(S, [es - a - 1e-6, es + a - 1e-6]); j0, j1 = np.searchsorted(T, [et - b - 1e-6, et + b - 1e-6]); return S, T, (i0, i1, j0, j1)
def sparse(A, n):
    r = [0]; w = np.linspace(-1, 1, n + 1)
    for v in w[1:-1]:
        i = int(np.abs(A - v).argmin())
        if i > r[-1] and i < len(A) - 1: r.append(i)
    return r + [len(A) - 1]
class Mesh:
    def __init__(m): m.P, m.U, m.B = [], [], []
    def way(m, at=(0, -4, 0)):
        P = m.P[-1].reshape(-1, 4, 3)
        if not len(P): return
        f = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1])
        if (f * (P.mean(1) - at)).sum() < 0:
            for A in (m.P, m.U, m.B): A[-1] = A[-1].reshape(-1, 4, A[-1].shape[-1])[:, ::-1].reshape(-1, A[-1].shape[-1])
    def quad(m, p, u, b=None): m.quad_(p, u, b); m.way()
    def quad_(m, p, u, b=None): m.P.append(np.asarray(p).reshape(-1, 3)); m.U.append(np.stack(np.broadcast_arrays(*u), -1).reshape(-1, 2)); m.B.append(np.zeros((len(m.P[-1]), 3)) if b is None else np.asarray(b).reshape(-1, 3))
    def grid(m, p, uv, b=None, keep=None, at=(0, -4, 0)):
        q = lambda a: np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], 2).reshape(-1, 4, a.shape[-1]); uv = np.stack(np.broadcast_arrays(*uv), -1); k = slice(None) if keep is None else keep.reshape(-1); P = q(p)[k]; m.P.append(P.reshape(-1, 3)); m.U.append(q(uv)[k].reshape(-1, 2)); m.B.append((q(b)[k] if b is not None else P * 0).reshape(-1, 3)); m.way(at)
    def done(m, out):
        P, U, B = np.vstack(m.P), np.vstack(m.U), np.vstack(m.B); a, b, c, d = (P[i::4] for i in range(4)); f = np.cross(c - a, d - b); w = np.unique(np.round(P * 300).astype(int), axis=0, return_inverse=True)[1].ravel(); N = np.zeros((w.max() + 1, 3)); np.add.at(N, w, np.repeat(f, 4, 0)); return P, U, nrm(N[w]) * out, B
def build(h, lod):
    P = h.p; S, T, (i0, i1, j0, j1) = lines(h, lod); n = (14, 9, 5)[lod]; Si, Ti = sparse(S, n), sparse(T, n); K = Mesh(); G = lambda a, b: np.meshgrid(a, b); es, et, ea, eb = h.eyeST()
    s, t = G(S, T); q = h.skin('f', s, t)[0]; keep = np.ones((len(T) - 1, len(S) - 1), bool); mi = lambda i: len(S) - 1 - i; keep[j0:j1, i0:i1] = False; keep[j0:j1, mi(i1):mi(i0)] = False
    # глаза: шар чуть позади век
    eye = []; RB = 1.35
    for sg in (1, -1):
        top = q[j0, i0:i1 + 1] if sg > 0 else q[j0, mi(i1):mi(i0) + 1]; bot = q[j1, i0:i1 + 1] if sg > 0 else q[j1, mi(i1):mi(i0) + 1]; mid = (top + bot) / 2; c = mid[len(mid) // 2].copy(); c[0] = mid[:, 0].mean(); zf = np.median(np.r_[top[:, 2], bot[:, 2]]); eye.append(np.array([c[0], c[1] - .10, zf + .07 + RB * .92]))
    # моргание: верхнее веко ложится на нижнее поверх шара
    b = np.zeros(q.shape); p_, q_ = h.pq(s, t); u, l = h.prof(p_)
    for k, sg in enumerate((1, -1)):
        c = eye[k]; on = (np.sign(s) == sg) & (q_ <= -.999) & (q_ > -2.45) & (np.abs(p_) < 1.7); w = ss(-2.45, -1.0, q_) * ss(1.7, 1.0, np.abs(p_)); dy = (u + l) * eb * 4.05 * .97; ny = q[..., 1] + dy * w; dz = (RB + .07) ** 2 - (q[..., 0] - c[0]) ** 2 - (ny - c[1]) ** 2; zb = c[2] - np.sqrt(np.maximum(dz, .02)) * .92; nz = q[..., 2] + (np.minimum(zb, q[..., 2]) - q[..., 2]) * w; b[on, 1] = (ny - q[..., 1])[on]; b[on, 2] = (nz - q[..., 2])[on]
    K.grid(q, uvof('f', s, t), b, keep)
    for sg in (1, -1):                       # толщина века: кромка внутрь
        a0, a1 = (i0, i1) if sg > 0 else (mi(i1), mi(i0)); ring = [(j0, i) for i in range(a0, a1)] + [(j, a1) for j in range(j0, j1)] + [(j1, i) for i in range(a1, a0, -1)] + [(j, a0) for j in range(j1, j0, -1)]; J = np.array(ring + ring[:1]); E = q[J[:, 0], J[:, 1]]; Bq = b[J[:, 0], J[:, 1]]; I = E + [0, 0, .42]; upm = (J[:, 0] == j0) * 1.
        K.grid(np.stack([E, I]), (REG['k'][0] / TS + (.02 + .10 * np.stack([upm, upm])), np.full((2, len(J)), (REG['k'][1] + 40) / TS)), np.stack([Bq, Bq]), at=E.mean(0) * 2 - [0, 0, 0] if False else (0, -4, 0))
    def strip(g, dense, spar, edge, inner):   # край с густыми линиями → редкая сетка
        for a, c in zip(spar[:-1], spar[1:]):
            A, B_ = inner(a), inner(c); mid = (a + c) // 2 if c - a > 1 else c; tri = [(A, edge(i), edge(i + 1)) for i in range(a, mid)] + [(A, edge(mid), B_)] + [(B_, edge(i), edge(i + 1)) for i in range(mid, c)]
            for x_ in tri: st = np.array([*x_, x_[2]], float); K.quad(h.skin(g, st[:, 0], st[:, 1])[0], uvof(g, st[:, 0], st[:, 1]))
    Z = np.linspace(-1, 1, n + 1); sS, sT = S[Si], T[Ti]
    # бока: у переднего края s=−1 (r) и s=1 (l)
    for g, e in (('r', -1), ('l', 1)):
        zz = Z[1:] if e < 0 else Z[:-1]; a, c = G(zz, sT); K.grid(h.skin(g, a, c)[0], uvof(g, a, c)); ix = zz[0] if e < 0 else zz[-1]; strip(g, T, Ti, lambda i, e=e: (e, T[i]), lambda i, ix=ix: (ix, T[i]))
    for g in 'ud':                            # верх: t = 1 у лица, низ: t = −1 у лица
        e = 1 if g == 'u' else -1; zz = Z[:-1] if e > 0 else Z[1:]; a, c = G(sS, zz); K.grid(h.skin(g, a, c)[0], uvof(g, a, c)); ix = zz[-1] if e > 0 else zz[0]; strip(g, S, Si, lambda i, e=e: (S[i], e), lambda i, ix=ix: (S[i], ix))
    a, c = G(-sS[::-1], sT); K.grid(h.skin('b', a, c)[0], uvof('b', a, c))
    if P['style'] != 'long': ears(h, K, lod)
    skin = K.done(None or 1)
    E = []
    for k in (0, 1):                          # глазное яблоко
        m = Mesh(); nn = (10, 8, 5)[lod]; a, c = G(np.linspace(-1, 1, nn + 1), np.linspace(-1, 1, nn + 1)); u_ = a * np.sqrt(1 - c * c / 2); v_ = c * np.sqrt(1 - a * a / 2); r = np.hypot(u_, v_) * .95; f = np.sin(r) / np.maximum(np.hypot(u_, v_), 1e-6); p = eye[k] + np.stack([u_ * f, v_ * f, -np.cos(r) * .92], -1) * RB; rr = r / 1.25; m.grid(p, uvof('e', u_ * 1.0, v_ * 1.0)); E.append(m.done(1))
    # волосы
    HM = None
    if P['style'] not in ('bald', 'buzz'):
        HM = Mesh(); nn = (26, 15, 8)[lod]; L = np.sin(np.linspace(-1, 1, nn + 1) * 1.15) / np.sin(1.15)
        for g in 'frlbud':
            if g == 'd' and P['style'] != 'long': continue
            a, c = G(L, L); o, n_ = h.base(SIDES[g](a, c)); m, Th = h.hair(o, n_); d = -.22 + (Th + .22) * np.sqrt(ss(-.12, .75, m)); keep = (m > -.42); kq = keep[:-1, :-1] | keep[1:, :-1] | keep[:-1, 1:] | keep[1:, 1:]; HM.grid(o + n_ * d[..., None], huv(g, a, c), keep=kq)
        HM = HM.done(1)
    return np.array(eye), skin, E, HM
def ears(h, K, lod):
    nr, na = ((5, 18), (3, 12), (2, 8))[lod]; e = h.p['ears']
    for sg in (1, -1):
        r, a = np.meshgrid(np.linspace(0, 1, nr + 1), np.linspace(0, 2 * np.pi, na + 1)); ca, sa = np.cos(a), np.sin(a); w = .62 * (1 + .12 * -sa) * e ** .5; hh = .98; z = ca * w * r; y = sa * hh * r; z = z + .10 * y; lift = .30 + .30 * e * ss(-.6, .8, ca * r) ; rim = .16 * ga(r - .80, .20) - .13 * ss(.66, .34, r) * ss(.95, .45, sa * r + .1); X = lift + rim; X = np.where(r > .93, X - .10, X)
        o = h.base((np.full(1, 1.), np.full(1, -.09), np.full(1, .10)))[0][0]; f = lambda X_: np.stack([sg * (o[0] - .12 + X_), -4.28 + y, .42 + z], -1); u, v = uvof('a', r * ca * .96, r * sa * .96); K.grid(f(X)[:, ::-sg], (u[:, ::-sg], v[:, ::-sg])); Q_ = f(X)[:, -1]; In = np.stack([sg * (o[0] - .45) + 0 * Q_[:, 0], -4.28 + (Q_[:, 1] + 4.28) * .80, .42 + (Q_[:, 2] - .42) * .74], -1); back = np.stack([Q_, In], 1); K.grid(back[:, ::-sg], (np.repeat(u[:, -1:], 2, 1), np.repeat(v[:, -1:], 2, 1)), at=(sg * 3.9, -4.28, .42))
def gear():
    """маски и шлемы, посаженные на прежний куб (cube.py gear), — на рисованную голову: место на поверхности новое, толщина и детали те же. Повторно не запускать — сначала cube.py gear"""
    import cube; G = cube.GEAR + 'cube/'; h = Head(D); HO, PO = np.array([4.0, 4.05, 4.0]), 5.0
    for p in sorted(os.listdir(G)):
        d = open(G + p, 'rb').read(); m, l = struct.unpack_from('>ii', d, 0); o = 8; f = open(G + p, 'wb'); f.write(struct.pack('>ii', m, l))
        for _ in range(l):
            n, = struct.unpack_from('>i', d, o); o += 4; f.write(struct.pack('>i', n))
            for _ in range(n):
                b, c = struct.unpack_from('>ii', d, o); o += 8; v = np.frombuffer(d, '>f4', c * 8, o).reshape(-1, 8).astype(float).copy(); o += c * 32
                if b == 0 or True:
                    P = v[:, :3] * 16; q = P.copy(); q[:, 0] /= cube.taper(q[:, 1]); u = (q - CEN) / HO; r = np.maximum((np.abs(u) ** PO).sum(1, keepdims=True) ** (1 / PO), 1e-6); u = u / r; old = CEN + u * HO; old[:, 0] *= cube.taper(old[:, 1]); k = np.clip(r * 1.6 - .6, 0, 1); nb, nn = h.base(u.T); dv = P - old
                    if p == 'resp.bin': w = ss(-2.6, -1.8, P[:, 2]) * ss(1.6, 2.4, np.abs(P[:, 0])); dn = (dv * nn).sum(1); dv = dv - nn * (np.maximum(dn - .22, 0) * .9 * w)[:, None]      # ремни — по голове, а не в воздухе
                    v[:, :3] = (P * (1 - k) + (nb + nn * .05 + dv) * k) / 16
                f.write(struct.pack('>ii', b, c) + v.astype('>f4').tobytes())
        f.close()
def part(kind, P, U, N, B, flip=1):
    v = np.c_[P / 16, U, N].astype(float); v[:, 4] = v[:, 4] / 1.5 if kind < 3 else (v[:, 4] + 2) / 3; v[:, :3] = np.round(v[:, :3] * 8192) / 8192; v[:, 3:5] = np.round(v[:, 3:5] * 8192 * 3) / 8192 / 3; v[:, 5:] = np.round(v[:, 5:] * 64) / 64; i = np.nonzero(np.abs(B).sum(1) > 1e-4)[0]; return kind, v, i, B[i] / 16
def orient(P, N):
    """нормали наружу"""
    c = P - [0, -4, 0]; return N * np.sign((N * c).sum())
def make(i, tex=True):
    import cube; h = Head(dict(F[i], seed=i)); L = []
    for lod in range(3):
        eye, sk, E, HM = build(h, lod); Q = [part(0, sk[0], sk[1], sk[2], sk[3])]
        for k in (0, 1): P, U, N, B = E[k]; N = N * np.sign((N * (P - eye[k])).sum()); Q.append(part(1 + k, P, U, N, B))
        if HM: Q.append(part(4, HM[0], HM[1], HM[2], HM[3] * 0))
        L.append(Q)
    if tex:
        im = np.zeros((TS, TS, 3)); im[:] = C(F[i]['skin'])
        for g, (x, y, w) in REG.items(): im[y:y + w, x:x + w] = paintEye(h, w) if g == 'e' else paintEar(h, w) if g == 'a' else np.where((np.arange(w) > w * .09)[None, :, None], C((48, 32, 28)), C(F[i]['skin']) * [.72, .42, .40]) if g == 'k' else paintSkin(h, g, w)
        os.makedirs(TX, exist_ok=True); os.makedirs(OUT, exist_ok=True); cv2.imwrite(TX + f'{i}.jpg', np.round(im[..., ::-1] * 255).astype(np.uint8), [1, 93, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); hi = paintHair(h); cv2.imwrite(TX + f'{i}_h.png', np.round(hi[..., [2, 1, 0]] * 255).astype(np.uint8))
        cube.write(OUT + f'{i}.bin', eye / 16, L)
    return eye / 16, L
def atlas(i): a = cv2.imread(TX + f'{i}.jpg'); h = cv2.resize(cv2.imread(TX + f'{i}_h.png'), (1024, 512)); return np.dstack([np.vstack([a, h]), np.full((1536, 1024), 255, np.uint8)])
def shot(l, at, e, w=330, H=360, fov=26, blink=0):
    import cube; l = [(k, v.copy(), bi, bd) for k, v, bi, bd in l]
    for k, v, bi, bd in l:
        if len(bi): v[bi, :3] += bd * blink
    return cube.shot(l, at, e, w, H, fov)
if __name__ == '__main__' and sys.argv[1:] == ['gear']: gear()
elif __name__ == '__main__':
    A = [a for a in sys.argv[1:] if a.isdigit()]; ids = [int(a) for a in A] or range(15); Z = 1.9 if len(ids) < 4 else 1; O = []
    for i in ids: eye, L = make(i); at = atlas(i); O.append(np.hstack([shot(L[0], at, e, int(330 * Z), int(360 * Z)) for e in ((0, 0, 1), (.7, .12, .8))]))
    print({k: len(v) // 4 for k, v, _, _ in L[0]}, [sum(len(v) // 4 for _, v, _, _ in l) for l in L]); n = 1 if len(ids) < 4 else 3
    while len(O) % n: O.append(O[0] * 0 + 255)
    cv2.imwrite('/tmp/toon.jpg', np.vstack([np.hstack(O[j:j + n]) for j in range(0, len(O), n)]), [1, 90])
