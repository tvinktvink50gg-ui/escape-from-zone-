"""Дорожные покрытия: картинка 512×512 ложится на 4×4 блока (RoadModel.java), у вида несколько вариантов с одинаковыми краями; для каждого вида — рваная кромка, которой он заходит на соседний."""
import os, sys, math, numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'style', 'py')); import lib; from lib import *
GEN = os.environ.get('DRES', '/home/claude/w/decor/res/assets/staldecor'); y_, x_ = np.mgrid[0:N, 0:N].astype(np.float32)
inside = lambda: 1 - edgew()                     # 1 внутри картинки, 0 у края: то, что рисуется только у варианта, к краю сходит на нет
var = lambda s: rng(s * 131 + 7 + 7919 * lib.VAR)
def stone(s, tone, n=130, big=.75, amp=.16, wear=1.):
    """асфальт вблизи: битум и мелкий щебень"""
    d1, d2, i = worley(n, s, 1); r = rng(s); c = fill(col(*tone)) * (1 + .055 * fft(s + 1, 2.4, 1, 30) + .035 * fft(s + 2, 1.2, 12, 120))[..., None]; on = (r.random(n * n) > big)[i] * sm(2., 1.1, d1) * wear; t = r.normal(amp, amp, n * n)[i]; w = col(255, 246, 228)
    c = c * (1 + on * t)[..., None] * (1 + (on * .5 * t)[..., None] * (w - .93)); H = on * .42 + .3 * fft(s + 3, .5, 40, 256); return c, H
def far(e, lo, hi): return sm(lo, hi, e)
def net(n, seed, w, warp=9):
    """сетка трещин: толщина и сами трещины; одинакова у всех вариантов"""
    d1, d2, i = worley(n, seed, 1., warp=warp); return np.clip(1 - (d2 - d1) / (w * np.clip(1 + .45 * fft0(seed + 6, 1.5, 3, 40), .3, 2.2)), 0, 1), i
def walk(im, r, x, y, a, L, w, lim=None, deep=0, br=.13):
    """трещина: ломаная с изломами, к концу тоньше, с боковыми ветками"""
    t = 0; dr = 0
    while t < L:
        st = r.uniform(4, 15); dr = dr * .6 + r.normal(0, .16); a_ = a + dr + r.normal(0, .42); nx, ny = x + st * math.cos(a_), y + st * math.sin(a_); k = max(.35, w * (1 - (t / L) ** 2 * .8) * r.uniform(.6, 1.25))
        for ox in ((-N, 0, N) if lim is None else (0,)):
            for oy in ((-N, 0, N) if lim is None else (0,)): cv2.line(im, (int((x + ox) * 16), int((y + oy) * 16)), (int((nx + ox) * 16), int((ny + oy) * 16)), min(1., .45 + k * .4), max(1, int(round(k))), cv2.LINE_AA, 4)
        if deep < 2 and r.random() < br: walk(im, r, nx, ny, a_ + r.choice((-1, 1)) * r.uniform(.5, 1.25), (L - t) * r.uniform(.15, .55), k * .75, lim, deep + 1, br)
        x, y = nx, ny; t += st
        if lim is None: x %= N; y %= N
        elif not (lim < x < N - lim and lim < y < N - lim): return
def longs(seed, w=1.6, n=5, own=5, L=(120, 420), dir_=None, br=.13):
    """трещины: n общих на все варианты (заворачиваются за край) и own своих внутри картинки"""
    im = np.zeros((N, N), np.float32); r = rng(seed)
    for _ in range(n): walk(im, r, *r.uniform(0, N, 2), r.uniform(0, 6.28) if dir_ is None else r.normal(dir_, .25) + math.pi * r.integers(2), r.uniform(*L), w * r.uniform(.7, 1.3), None, 0, br)
    r = var(seed + 1)
    for _ in range(own): walk(im, r, *r.uniform(40, N - 40, 2), r.uniform(0, 6.28) if dir_ is None else r.normal(dir_, .25) + math.pi * r.integers(2), r.uniform(*L), w * r.uniform(.7, 1.3), 20, 0, br)
    return np.clip(im, 0, 1)
def crackit(c, k, d=.62): return c * (1 - d * np.clip(k * 1.4, 0, 1))[..., None] * (1 + .10 * np.roll(np.clip(k * 1.4, 0, 1), (1, 1), (0, 1)))[..., None]
def soil(s, a=(112, 97, 74), b=(86, 73, 54)): t = sm(-1, 1, fft(s, 1.8, 2, 90)); c = mix(fill(col(*a)), fill(col(*b)), t) * (1 + .10 * fft(s + 1, .5, 30, 256))[..., None]; d1, d2, i = worley(46, s + 2, 1); r = rng(s + 3); on = (r.random(46 * 46) > .72)[i] * sm(4.2, 3., d1); return mix(c, fill(col(138, 130, 114)) * r.normal(1, .13, 46 * 46)[i][..., None] * shade(np.clip(5 - d1, 0, 4), .3)[..., None], on * .9)
def tops(c, s, amt=.5, thr=.35, k=1.):
    """пыль и песок сверху"""
    f = fft(s, 2.2, 1, 60) + .35 * fft(s + 1, .8, 20, 200); return mix(c, soil(s + 5), sm(thr, thr + .9, f) * amt * k)
def rects(s, n, lo, hi):
    """заплаты: прямоугольники внутри картинки; вернуть (маска, шов, номер)"""
    r = var(s); m = np.zeros((N, N), np.float32); sd = np.full((N, N), 1e3, np.float32); i = np.zeros((N, N), int); done = []
    for k in range(n * 8):
        w, h = r.uniform(lo, hi, 2) * 128 / 2; a = r.normal(0, .035); cx, cy = r.uniform(60 + w, N - 60 - w), r.uniform(60 + h, N - 60 - h)
        if len(done) >= n or not (60 + w < N - 60 - w and 60 + h < N - 60 - h) or any(abs(cx - a_) < w + b_ + 10 and abs(cy - c_) < h + d_ + 10 for a_, b_, c_, d_ in done): continue
        done.append((cx, w, cy, h)); X = (x_ - cx) * math.cos(a) + (y_ - cy) * math.sin(a); Y = -(x_ - cx) * math.sin(a) + (y_ - cy) * math.cos(a); e = np.maximum(np.abs(X) - w, np.abs(Y) - h) + .35 * fft0(s + 40 + k, 1.4, 6, 120); m = np.maximum(m, sm(.8, -.8, e)); i[e < 0] = len(done); sd = np.where(np.abs(e) < np.abs(sd), e, sd)
    return m, sd, i
def holes(s, n, lo, hi, keep=70):
    """ямы: глубина 0…1 в пикселях от края (расстояние внутрь, с рваным краем)"""
    r = var(s); d = np.full((N, N), -99., np.float32); done = []; w1 = 11 * fft0(s + 3 + lib.VAR * 77, 2.1, 3, 26); w2 = 3.2 * fft0(s + 4 + lib.VAR * 77, 1.2, 14, 90)
    for _ in range(n * 10):
        R_ = r.uniform(lo, hi) * 128 / 2; cx, cy = r.uniform(keep + R_, N - keep - R_, 2)
        if len(done) >= n or any(math.hypot(cx - a, cy - b) < R_ + c + 14 for a, b, c in done): continue
        done.append((cx, cy, R_)); a = r.uniform(0, 3.14); q = r.uniform(.7, 1); X = (x_ - cx) * math.cos(a) + (y_ - cy) * math.sin(a); Y = (-(x_ - cx) * math.sin(a) + (y_ - cy) * math.cos(a)) / q; d = np.maximum(d, R_ - np.hypot(X, Y))
    return d + (w1 + w2) * sm(-60, -20, d)
def leaves(c, s, dens, kinds=((168, 134, 58), (140, 98, 50), (108, 78, 48), (126, 112, 66), (88, 66, 46)), size=(6, 13), need=0):
    """опавшие листья: прожилка, тень, свёрнутый край; кучками по шуму; за край картинки заворачиваются"""
    r = rng(s); f = fft0(s + 1, 2.2, 1, 24); f = (f - f.min()) / np.ptp(f); K = 4; im = np.zeros((N, N, 4), np.float32); c = c.copy(); P = []
    n = int(1900 * dens); xs = r.uniform(0, N, (n, 2)); p = r.random(n); g = f[xs[:, 1].astype(int) % N, xs[:, 0].astype(int) % N]; xs = xs[p < np.clip(g * 2.6 - .9, .05, 1)]
    for q in range(need):
        x, y, a = r.uniform(0, N), r.uniform(0, N), r.uniform(0, 3.14); L = r.uniform(5, 11); k = np.array(kinds[2 if q % 3 else 1]) / 255 * r.uniform(.7, 1.15)
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                if -20 < x + ox < N + 20 and -20 < y + oy < N + 20: cv2.line(c, (int((x + ox) * 8), int((y + oy) * 8)), (int((x + ox + L * math.cos(a)) * 8), int((y + oy + L * math.sin(a)) * 8)), tuple(float(v) for v in k), 1, cv2.LINE_AA, 3)
    for x, y in xs:
        L = r.uniform(*size); a = r.uniform(0, 6.28); w = L * r.uniform(.5, .78) * r.uniform(.6, 1); t = np.linspace(0, 1, 9); half = w / 2 * np.sin(np.pi * t ** .8) ** .8; body = np.r_[np.c_[t * L - L / 2, half], np.c_[t[::-1] * L - L / 2, -half[::-1]]]; R_ = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); k = np.array(kinds[r.choice(len(kinds), p=(.24, .24, .2, .16, .16) if len(kinds) == 5 else None)]) / 255 * r.uniform(.72, 1.14); stem = np.array([[-L / 2, 0], [-L * .78, r.uniform(-1, 1)]]) @ R_; rib = np.array([[-L / 2, 0], [L * .42, 0]]) @ R_; pts = body @ R_; hl = body.copy(); hl[9:, 1] = 0; hl = hl @ R_
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                X, Y = x + ox, y + oy
                if not (-14 < X < N + 14 and -14 < Y < N + 14): continue
                F = lambda p, dx=0, dy=0: np.round((p + [X + dx, Y + dy]) * 16).astype(np.int32); 
                x0, y0, x1, y1 = [int(v) for v in (max(0, X - 14), max(0, Y - 14), min(N, X + 15), min(N, Y + 15))]; sh = np.zeros((N, N), np.uint8) if False else None
                sub = c[y0:y1, x0:x1]; mk = np.zeros(sub.shape[:2], np.uint8); cv2.fillPoly(mk, [np.round((pts + [X + 1.2 - x0, Y + 1.5 - y0]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); sub *= 1 - .42 * (mk[..., None] / 255.)
                cv2.fillPoly(c, [F(pts)], tuple(float(v) for v in k), cv2.LINE_AA, 4); cv2.fillPoly(c, [F(hl)], tuple(float(v) for v in k * 1.12), cv2.LINE_AA, 4); cv2.polylines(c, [F(rib)], False, tuple(float(v) for v in k * .72), 1, cv2.LINE_AA, 4); cv2.polylines(c, [F(stem)], False, tuple(float(v) for v in k * .6), 1, cv2.LINE_AA, 4)
    return c
def finish(c, H, s, cl=.92): return np.clip(c * shade(H, .3)[..., None] * grain(s, .02), 0, 1)
K = {}
def kind(var_, ru): return lambda f: K.__setitem__(f.__name__, (f, var_, ru)) or f
@kind(3, 'Асфальт городской')
def asphalt_city():
    """ровный, с заплатами разного возраста и залитыми битумом швами"""
    c, H = stone(300, (88, 87, 83), 140, .8, .13); m, e, i = rects(310, 2 + lib.VAR % 2, .7, 1.9); r = var(311); t = r.choice([.74, .82, 1.13, .9], 9)[i]; p, Hp = stone(316, (88, 87, 83), 118, .7, .10); c = mix(c, p * t[..., None], m); H = H * (1 - m) + (Hp + .9) * m; c = c * (1 - .55 * np.exp(-(e / 1.7) ** 2))[..., None]
    tar = blur(cv2.dilate(longs(320, 1.6, 2, 2, (260, 620), None, .025), np.ones((4, 4))), 1.3); c = mix(c, fill(col(46, 45, 44)) * (1 + .05 * fft(325, .8, 20, 200))[..., None], sm(.25, .6, tar) * .86); H = H * (1 - sm(.25, .6, tar)) + 1.2 * tar; c = crackit(c, longs(330, 1., 4, 4, (60, 260)) * (1 - np.clip(tar * 3, 0, 1)), .55); return tops(finish(c, H, 302), 335, .22, .7)
@kind(3, 'Асфальт')
def asphalt():
    """трасса: светлый, вытертый до щебня, длинные трещины"""
    c, H = stone(340, (103, 100, 93), 112, .55, .17); k = np.maximum(longs(350, 2., 3, 3, (260, 620)), longs(353, 1., 7, 6, (60, 220))); n, _ = net(6, 356, 1.5, 4); k = np.maximum(k, n * sm(.1, .5, fft(357, 2.4, 1, 6))); H = H - 2.2 * k; c = crackit(c, k, .66); return tops(finish(c, H, 342), 360, .38, .35)
@kind(3, 'Асфальт разбитый')
def asphalt_broken():
    """сетка мелких трещин, местами куски выкрошились до щебня"""
    c, H = stone(370, (97, 94, 87), 112, .55, .16); n, i = net(20, 376, 2.1, 2.5); b, j = net(8, 379, 2.6, 4); a = sm(-.75, .1, fft(381, 2.2, 1, 9)); k = np.maximum(n * a, b); q = var(383).normal(0, 1, 400)[i]; h = fft(384, 2.0, 2, 16) + q * .55; gone = sm(1.15, 1.35, h) * a; gone = np.clip(blur(gone, .8), 0, 1); c = c * (1 + .05 * rng(385).normal(0, 1, 400)[i])[..., None]; c = crackit(c, k, .74); H = H - 2.6 * k - gone * 4; g, Hg = stone(388, (104, 96, 80), 60, .25, .16); c = mix(c, g * .86, gone); return tops(finish(c, H + Hg * gone, 372), 390, .5, .2)
@kind(3, 'Асфальт с ямами')
def asphalt_holes():
    """ямы до основания: осыпавшийся край, щебень, в глубоких — тёмная сырая грязь"""
    c, H = stone(400, (99, 96, 89), 112, .55, .16); n, i = net(17, 406, 2., 2.5); d = holes(410, 3, .7, 1.75, 62); near = sm(-46, -8, d); k = np.maximum(longs(412, 1.6, 4, 4), n * np.maximum(near, sm(.6, 1.1, fft(414, 2.2, 1, 8)))); k = k * sm(3, -1, d); c = crackit(c, k, .7); H = H - 2.2 * k
    m1 = sm(-1, 1.2, d); m2 = sm(7, 11, d + 3 * fft(415, 1.4, 8, 90)); g, Hg = stone(418, (92, 85, 72), 62, .2, .18); s_ = soil(421, (104, 90, 68), (74, 62, 46)); c = mix(c, g * .92, m1); c = mix(c, s_, m2 * .92); wet = sm(22, 34, d + 5 * fft(424, 2, 2, 20)); c = mix(c, fill(col(50, 45, 37)) * (1 + .04 * fft(425, 2.4, 1, 20))[..., None], wet * .82)
    D = -np.clip(d + 1, 0, 9) * .55 - np.clip(d - 9, 0, 16) * .12; H = H * (1 - m1) + (Hg * 1.2 * (1 - m2)) * m1 * (1 - wet) + blur(D, .9) * 1.9; lit = np.clip(blur(np.roll(1 - m1, (6, 4), (0, 1)), 2.6), 0, 1) * m1; c = c * (1 - .5 * lit)[..., None]; deb = fft(428, 1.2, 20, 120); c = mix(c, g, sm(1.5, 1.9, deb) * near * (1 - m1) * .8); return tops(finish(c, H, 402), 430, .35, .35, 1 - m1)
@kind(3, 'Асфальт, заросший')
def asphalt_moss():
    """трава и мох из трещин"""
    c, H = stone(440, (95, 94, 86), 112, .55, .15); n, i = net(9, 446, 2.6, 4); b, _ = net(22, 447, 1.7, 2.5); k = np.maximum(n, b * sm(.2, .8, fft(448, 2.2, 1, 9))); c = crackit(c, k, .7); H = H - 2 * k; d1, d2, _ = worley(9, 446, 1., warp=4); w = np.clip(7 + 8 * fft(449, 1.8, 2, 14), 0, 26); m = sm(1, -.4, (d2 - d1) / np.maximum(w, .1) + .3 * fft(450, .9, 20, 200)); f = fft(451, 2.2, 1, 40) + .3 * fft(452, .7, 30, 200); m = np.maximum(m, sm(1.0, 1.35, f)); g = mix(fill(col(70, 74, 46)), fill(col(92, 88, 58)), sm(-1, 1, fft(453, 1.2, 6, 160))) * (1 + .2 * fft(454, .3, 60, 256))[..., None]; c = mix(c, soil(455), sm(.0, .8, blur(m, 3)) * .55); c = mix(c, g, m * .92); r = var(456)
    q = np.argwhere(m > .8)      # былинки
    for y, x in q[r.integers(0, len(q), 900)]: a = r.uniform(-3.14, 0); L = r.uniform(4, 11); k_ = np.array([(104, 100, 64), (86, 90, 54), (128, 116, 78)][r.integers(3)]) / 255 * r.uniform(.75, 1.15); cv2.line(c, (int(x) * 8, int(y) * 8), (int((x + L * math.cos(a)) * 8), int((y + L * math.sin(a)) * 8)), tuple(float(v) for v in k_), 1, cv2.LINE_AA, 3) if 14 < x < N - 14 and 14 < y < N - 14 else None
    return tops(finish(c, H + m * 1.2, 442), 458, .35, .4)
@kind(2, 'Асфальт в грязи и песке')
def asphalt_dirt():
    c, H = stone(470, (99, 96, 88), 112, .55, .16); k = np.maximum(longs(476, 1.6), net(6, 478, 1.7, 4)[0] * sm(0, .5, fft(479, 2.4, 1, 6))); c = crackit(c, k, .66); H = H - 2 * k; s_ = soil(481); f = fft(484, 1.9, 1, 50) + .3 * fft(485, .8, 20, 200); m = sm(-.55, .75, f); c = mix(finish(c, H, 472), s_, m * .93); t = sm(1.3, 1.6, fft(486, 1.6, 4, 60)); return mix(c, s_ * .74, t * .7)
@kind(3, 'Асфальт в листве')
def asphalt_leaves():
    c, H = stone(490, (94, 92, 85), 112, .55, .15); k = np.maximum(longs(496, 1.6), net(6, 498, 1.7, 4)[0] * sm(0, .5, fft(499, 2.4, 1, 6))); c = finish(crackit(c, k, .66), H - 2 * k, 492); c = tops(c, 501, .5, .1); return leaves(c * .97, 505, 1., need=1100)      # листья у всех вариантов одни и те же у края — см. joint
@kind(2, 'Асфальт в масле и саже')
def asphalt_oil():
    c, H = stone(520, (86, 84, 79), 118, .65, .12); k = np.maximum(longs(526, 1.5), net(6, 528, 1.6, 4)[0] * sm(.1, .5, fft(529, 2.4, 1, 6))); c = crackit(c, k, .6); H = H - 1.8 * k; f = fft(531, 2.5, 1, 40); so = sm(-.2, 1.2, f); c = c * (1 - .36 * so)[..., None]; r = var(533); o = np.zeros((N, N), np.float32); w = 5 * fft(534, 2, 3, 40)
    for _ in range(5): R_ = r.uniform(5, 50) * r.uniform(.3, 1); x, y = r.uniform(70, N - 70, 2); o = np.maximum(o, sm(R_ + 3, R_ - 5, np.hypot(x_ - x, y_ - y) + w))
    for _ in range(34): x, y = r.uniform(30, N - 30, 2); o = np.maximum(o, .7 * sm(4.2, 2., np.hypot(x_ - x, (y_ - y)) + .15 * w)) if r.random() < .5 else o
    rim = np.clip(blur(o, 5) - o, 0, 1); c = c * (1 - .72 * o)[..., None] * (1 - .35 * rim)[..., None]; c = mix(c, fill(col(98, 62, 40)), sm(1.35, 1.9, fft(537, 2, 2, 50)) * .5); H = H * (1 - .7 * o); return tops(finish(c, H, 522), 539, .25, .6)
@kind(2, 'Дорожные плиты')
def asphalt_plates():
    """железобетонные дорожные плиты 2×4 блока вразбежку: ячеистый верх, петли, трава в швах"""
    gx = np.minimum(x_ % 256, 256 - x_ % 256); hf = (x_ // 256).astype(int); yy = (y_ + hf * 256) % N; gy = np.minimum(yy, N - yy); e = np.minimum(gx, gy) + 1.0 * fft(550, 1.8, 3, 60); co = np.hypot(gx, gy) + 9 * fft(551, 1.6, 3, 40); chip = sm(26, 18, co) * (rng(552).random(4)[hf] > .3)
    c = fill(col(134, 130, 119)) * (1 + .05 * fft(553, 2.4, 1, 40) + .03 * fft(554, 1, 20, 200))[..., None] * np.array([1., .94])[hf][..., None]; u, v = x_ / 16, y_ / 16; h1 = np.abs(((u + v) % 2) - 1); h2 = np.abs(((u - v) % 2) - 1); cell = sm(.16, .05, np.minimum(h1, h2)); wear = sm(-.6, .7, fft(555, 2, 1, 20)); H = cell * 1.5 * wear * sm(12, 18, e) + .35 * fft(556, .6, 40, 256); d1, d2, i = worley(90, 557, 1); on = (rng(558).random(8100) > .7)[i] * sm(2.6, 1.6, d1) * (1 - wear); c = c * (1 + .12 * on)[..., None]; H = H + on
    for lx in (52, 204):      # петли в лунках
        for ly in (70, 442): dx, dy = np.abs(x_ % 256 - lx), np.abs(yy - ly); w = sm(1, -1, np.maximum(dx - 6, dy - 15)); c = mix(c, fill(col(62, 56, 48)), w * .85); H = H - 3 * w; c = mix(c, fill(col(112, 66, 40)), sm(1.2, .2, np.abs(dx - 0) - 1.4) * sm(1, -1, dy - 12) * .9)
    k = longs(560, 1.2, 2, 3, (80, 260)) * .9; c = crackit(c, k, .6); H = H - 1.6 * k; j = sm(5.2, 3., e); j = np.maximum(j, chip); g = mix(soil(563), fill(col(78, 82, 46)) * (1 + .2 * fft(564, .4, 50, 256))[..., None], sm(-.1, .6, fft(565, 1.8, 2, 40))); c = mix(c, g, j); H = H * (1 - j) - 3.5 * sm(6.5, 3.5, np.minimum(e, 1e3)) - 3 * chip; c = mix(c, fill(col(112, 70, 44)), sm(1.7, 2.3, fft(567, 2, 3, 50)) * .4); return tops(finish(c, H, 552), 570, .4, .25)
@kind(2, 'Грунтовая дорога')
def dirt_road():
    c = soil(580, (118, 101, 76), (92, 77, 56)); f = fft(584, 2.2, 1, 40); c = c * (1 + .08 * f)[..., None]; H = 1.6 * fft(585, 1.8, 3, 80); c = mix(c, c * .72, sm(.9, 1.5, fft(586, 2, 2, 30)) * .8); d1, d2, i = worley(90, 587, 1); on = (rng(588).random(8100) > .86)[i] * sm(2.8, 1.8, d1); c = mix(c, fill(col(132, 124, 108)) * rng(589).normal(1, .12, 8100)[i][..., None], on * .8); r = var(590)
    for _ in range(260): x, y = r.uniform(20, N - 20, 2); a = r.uniform(0, 3.14); L = r.uniform(4, 12); cv2.line(c, (int(x * 8), int(y * 8)), (int((x + L * math.cos(a)) * 8), int((y + L * math.sin(a)) * 8)), tuple(float(v) for v in np.array((122, 110, 76)) / 255 * r.uniform(.7, 1.2)), 1, cv2.LINE_AA, 3)
    return finish(c, H + on * 1.4, 582)
@kind(2, 'Щебень')
def crushed():
    d1, d2, i = worley(44, 595, .95, warp=2); e = d2 - d1; m = sm(.6, 2.6, e); r = rng(596); P = np.array([(132, 127, 115), (118, 114, 104), (142, 134, 118), (108, 102, 92), (124, 112, 94)], np.float32) / 255; c = P[r.integers(0, 5, 44 * 44)][i] * (r.normal(1, .10, 44 * 44)[i] * (1 + .06 * fft(597, .8, 20, 256)))[..., None]; H = np.sqrt(np.clip(e / 12, 0, 1)) * 4 * m + r.normal(0, .9, 44 * 44)[i] * m; c = mix(fill(col(74, 66, 52)), c, m) * cav(H, 4, .06)[..., None]; return tops(finish(c, H, 598), 599, .45, .15)
def fringe(c, s, soft=1.):
    """кромка: верх — 4 куска стороны (покрытие заходит с северного края), низ — 4 уголка (с северо-западного угла); 128 на блок"""
    a = 46 + 13 * fft(s, 1.7, 1, 12)[0] + 6 * fft(s + 1, 1.2, 8, 60)[0]; y = np.arange(128)[:, None].astype(np.float32); m = (y + (7 * fft(s + 2, 1.1, 14, 120)[:128]) < np.clip(a, 14, 92)[None]) & (y < 100); sp = fft(s + 3, .8, 20, 110)[:128]; m = (m & (sp < 1.9)) | ((sp > 1.75) & (y < np.clip(a + 26, 0, 104)[None])); f = fft(s + 4, 1.5, 3, 50)[:128]
    xx = np.arange(N)[None] % 256; xx = np.minimum(xx, 255 - xx); xx = np.where((np.arange(N)[None] // 128) % 2 == 0, np.arange(N)[None] % 128, 127 - np.arange(N)[None] % 128); rr = np.hypot(xx, 127 - y); q = ((rr + 8 * f < 48) | ((sp > 1.75) & (rr < 74))) & (y > 20); return c[:256].copy(), np.concatenate([m, q])
LOOK = {}
def put(name, c, a=None):
    c = zone(c, .82); im = np.clip(c * 255 + (rng(3).uniform(-.4, .4, c.shape) if a is None else 0), 0, 255).astype(np.uint8)[..., ::-1]
    if a is None: ok, b = cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, 88]); open(f'{GEN}/textures/block/road/{name}.png', 'wb').write(b.tobytes())
    else:
        from PIL import Image; p = Image.fromarray(im[..., ::-1]).quantize(200, dither=Image.Dither.NONE); pal = p.getpalette()[:600]; ix = np.array(p); ix[~a] = 255; o = Image.fromarray(ix, 'P'); pal = pal + [0] * (765 - len(pal)) + [90, 86, 78]; o.putpalette(pal); o.save(f'{GEN}/textures/block/road/{name}.png', transparency=255)
    return im
def marks():
    """стёртая разметка: осевая, край перехода, стоп-линия — 128 на блок, 4 варианта в ряд"""
    a = np.zeros((384, N), bool); w = fft(600, 1.4, 2, 90)[:128] + .5 * fft(601, .5, 40, 256)[:128]; x = (np.arange(N) % 128)[None] + 1.2 * fft(602, 1.4, 4, 60)[:128]; y = np.arange(128)[:, None] + 1.2 * fft(603, 1.4, 4, 60)[:128]; th = np.repeat([.9, .5, .2, .7], 128)[None]
    a[:128] = (abs(x - 64) < 9) & (w < th); a[128:256] = (abs(x - 64) < 30) & (w < th + .1); a[256:] = (abs(y - 64) < 26) & (w < th); c = fill(col(186, 184, 174)) * (1 + .05 * fft(604, 1.4, 4, 100))[..., None]; put('marks', c[:384], a)
def make(only=None):
    os.makedirs(f'{GEN}/textures/block/road', exist_ok=True); show = {}
    for n, (f, nv, ru) in K.items():
        if only and n not in only: continue
        for v in range(nv):
            lib.VAR = v; c = f(); lib.VAR = 0
            if v == 0: base = c
            if n == 'asphalt_leaves' and v: pass
            show[n, v] = put(f'{n}_{v}', c)
            if v == 0: im, a = fringe(c, 700 + sum(map(ord, n))); show[n, 'f'] = np.dstack([put(f'{n}_f', im, a), a.astype(np.uint8) * 255]); cv2.imwrite(f'{GEN}/textures/block/t/{n}.png', show[n, 0][192:320, 192:320])
    if not only or 'soil' in only: im, a = fringe(soil(620), 911); put('soil_f', im, a); marks()
    lg = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../style/res/stylepack/assets/stalstyle/textures/span/staldecor/t/lignite.png')      # уголь заходит на грунт своим краем
    if (not only or 'soil' in only) and os.path.exists(lg): im, a = fringe(cv2.imread(lg)[..., ::-1].astype(np.float32) / 255 / .985, 917); put('lignite_f', im, a)
    return show
if __name__ == '__main__':
    S = make(set(sys.argv[1:]) or None); ks = [k for k in S if k[1] == 0]; ks or sys.exit(); cv2.imwrite('/tmp/roads.jpg', np.concatenate([np.concatenate([S[k], S.get((k[0], 1), S[k])], 1) for k in ks])[:, :]) if len(ks) < 4 else [cv2.imwrite(f'/tmp/roads{i}.jpg', np.concatenate([np.concatenate([S[k] for k in ks[i * 5 + j:i * 5 + j + 1]] + [S[ks[i * 5 + j][0], 1]], 1) for j in range(len(ks[i * 5:i * 5 + 5]))])) for i in range((len(ks) + 4) // 5)]
