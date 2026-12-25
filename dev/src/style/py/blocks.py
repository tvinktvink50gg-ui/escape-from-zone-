"""Полотна 4×4 блока для блоков staldecor и stalunder (стены, полы, породы) и земля для minecraft. Тот же почерк, что в spans.py; кладутся туда же, откуда их берёт SpanModel. Рядом — кусок 128×128 для самого блока (значок, частицы, запас)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spans import *; import spans, zlib
GEN = os.environ.get('DRES', '/home/claude/w/decor/res/assets/staldecor') + '/textures/block/t/'; MC = os.path.dirname(os.path.abspath(__file__)) + '/../res/stylepack/assets/minecraft/textures/block/'
Y, X = np.mgrid[0:N, 0:N].astype(np.float32); B = {}; IN = lambda: 1 - edgew()
def bl(name, var=1): return lambda f: B.__setitem__(name, (f, var)) or f
def grid(w, h, off=0., jit=0, s=0):
    """прямоугольная сетка швов: расстояние до шва, номер клетки"""
    r_ = (Y // h).astype(int); x = (X + (r_ % 2) * off * w) % N; c = (x // w).astype(int); e = np.minimum(np.minimum(x % w, w - x % w), np.minimum(Y % h, h - Y % h)); return e + (jit * fft0(s, 1.6, 4, 90) if jit else 0), r_ * int(N // w) + c
def hairs(s, n=4, w=1.0, keep=.45): return np.clip(cracks(n, s, w, 5, keep) * 1.3, 0, 1)
def dirtspec(s, k=1.7): return sm(k, k + .35, fft(s, .9, 20, 200))
def soilc(s, a, b): return mix(fill(col(*a)), fill(col(*b)), sm(-1.1, 1.1, fft(s, 1.6, 2, 120))) * (1 + .11 * fft(s + 1, .4, 30, 256))[..., None]
@bl('staldecor/t/panel', 2)
def _(s):
    """железобетонные стеновые панели 2×2 блока: шов с раствором, сколотые кромки, потёки от шва, открытый щебень"""
    c = concrete(s, (150, 147, 138), rough=.7, pits=.8, dirt=.35, st=.25, moss=.1, crk=.25, var=.06); e, i = grid(256, 256, 0, 1.0, s + 40); r = rng(s + 41); c = c * r.normal(1, .035, 4)[i][..., None]; ag, H = None, 0
    d1, d2, j = worley(100, s + 43, 1); on = (r.random(10000) > .45)[j] * sm(2.8, 1.8, d1); chip = sm(17, 9, e + 7 * fft(s + 44, 1.5, 3, 60)) * sm(.1, .6, fft(s + 45, 2.2, 1, 12)); a = mix(fill(col(118, 110, 96)), fill(col(150, 144, 130)) * r.normal(1, .12, 10000)[j][..., None], on) * (.92 + .1 * on)[..., None]; c = mix(c, a, chip * .9)
    jn = sm(5.2, 3.2, e); H = -4 * jn - 2.2 * chip + 1.1 * chip * on; c = mix(c, fill(col(92, 87, 78)) * (1 + .12 * fft(s + 46, .8, 20, 200))[..., None], jn); dn = (Y % 256) / 256; c = c * (1 - .26 * sm(.0, .03, dn) * sm(.6, .0, dn) * sm(.1, 1.4, fft(s + 47, 1.2, 4, 90, ax=1, ay=30)))[..., None]; k = hairs(s + 48, 3, 1.1, .55); return c * shade(H, .32)[..., None] * (1 - .45 * k)[..., None]
@bl('staldecor/t/concrete_dirty', 3)
def _(s):
    """бетонные плиты двора 2×2 блока: швы с землёй и травой, сколотые углы, трещины, пятна"""
    c = concrete(s, (138, 134, 124), rough=.6, pits=.7, dirt=.5, st=0, moss=.05, crk=0, var=.08); e, i = grid(256, 256, 0, 1.4, s + 40); r = rng(s + 41); c = c * r.normal(1, .06, 4)[i][..., None]; ex, ey = np.minimum(X % 256, 256 - X % 256), np.minimum(Y % 256, 256 - Y % 256); co = np.hypot(ex, ey) + 12 * fft(s + 42, 1.6, 3, 50); ch = sm(34, 24, co) * (rng(s + 43).random(4) > .35)[((X + 128) // 256).astype(int) % 2 * 2 + ((Y + 128) // 256).astype(int) % 2]
    k = np.maximum(hairs(s + 44, 4, 1.6, .5), hairs(s + 45, 9, 1.0, .75)); c = c * (1 - .6 * k)[..., None]; jn = np.maximum(sm(6.5, 3.6, e), ch); so = soilc(s + 46, (104, 90, 68), (76, 65, 48)); gr = fill(col(82, 84, 52)) * (1 + .22 * fft(s + 47, .3, 60, 256))[..., None]; c = mix(c, mix(so, gr, sm(-.1, .6, fft(s + 48, 1.7, 2, 50))), jn); f = fft(s + 49, 2.1, 1, 60) + .3 * fft(s + 50, .8, 20, 200); c = mix(c, so, sm(1.0, 1.9, f) * .75); c = c * (1 - .22 * sm(.6, 1.6, fft(s + 51, 2.3, 1, 30)))[..., None]
    return c * shade(-3 * jn - 2 * k + 1.2 * dirtspec(s + 52), .32)[..., None] * grain(s, .02)
@bl('staldecor/t/floor_concrete', 3)
def _(s):
    """пол цеха: затёртая стяжка, пятна масла, тонкие трещины, пыль и крошка"""
    c = concrete(s, (118, 115, 107), rough=.35, pits=.35, dirt=.25, st=0, moss=0, crk=0, var=.06); c = c * (1 + .06 * np.abs(fft(s + 40, 1.4, 2, 40, ax=2.5, ay=1)))[..., None]; k = np.maximum(hairs(s + 41, 3, 1.4, .5), hairs(s + 42, 7, .9, .85)); c = c * (1 - .6 * k)[..., None]; o = sm(1.55, 1.95, fft(s + 43, 2.6, 1, 40)); c = c * (1 - .32 * o)[..., None]; rim = np.clip(blur(o, 6) - o, 0, 1); c = c * (1 - .18 * rim)[..., None]
    du = sm(.3, 1.7, fft(s + 44, 1.9, 1, 60) + .3 * fft(s + 45, .7, 30, 256)); c = mix(c, fill(col(134, 122, 100)) * (1 + .06 * fft(s + 46, .5, 40, 256))[..., None], du * .45); d1, d2, j = worley(70, s + 47, 1); on = (rng(s + 48).random(4900) > .93)[j] * sm(3.4, 2.4, d1) * sm(0, 1, fft(s + 49, 2, 1, 20)); c = mix(c, fill(col(146, 138, 122)) * rng(s + 50).normal(1, .14, 4900)[j][..., None], on); return c * shade(-2 * k + 2 * on, .3)[..., None] * grain(s, .02)
def profile(s, base, rust, paintc=None, amt=.0):
    """профнастил: трапеция, 6 волн на блок, саморезы, нахлёст листов через 2 блока"""
    per = N / 24; t = np.abs(((X / per) % 1) - .5) * 2; H = 3.2 * sm(.30, .62, t); c = fill(col(*base)) * (1 + .05 * fft(s, 2.4, 1, 30) + .03 * fft(s + 1, 1, 10, 256, ax=1, ay=5))[..., None]
    if paintc is not None: c = mix(c, fill(col(*paintc)) * (1 + .06 * fft(s + 2, 2.2, 1, 40))[..., None], 1 - sm(1.35, 1.6, fft(s + 3, 1.7, 2, 140, ax=1, ay=.6)))
    q = Y % 256; H = H - 1.6 * np.exp(-(q / 1.6) ** 2); m = fft(s + 4, 2.0, 1.5, 200) + .55 * fft(s + 5, 1, 20, 200, ax=1, ay=3) + .7 * np.exp(-(q / 34) ** 2) * sm(-.4, 1.2, fft(s + 6, 1.2, 6, 90, ax=1, ay=30)); tt = NormalDist().inv_cdf(1 - rust) * 1.2; a = sm(tt - .22, tt + .32, m); ru = mix(fill(col(82, 52, 37)), fill(col(120, 78, 52)), norm(fft(s + 7, 1.3, 8, 220))) * (1 + .13 * fft(s + 8, .4, 30, 256))[..., None]; hl = sm(tt - .75, tt - .15, m) * (1 - a); c = mix(c, c * col(214, 178, 146), hl * .7); c = mix(c, ru, a)
    c = c * (.80 + .22 * sm(.3, .62, t))[..., None] * shade(H, .34)[..., None] * (1 - .5 * np.exp(-(q / 1.7) ** 2))[..., None]
    for yy in (14, 142, 270, 398):
        for k in range(24):
            if k % 3 == 0: cx = (k + .0) * per; d = np.hypot((X - cx + N / 2) % N - N / 2, Y - yy); c = c * (1 - .6 * np.exp(-((d - 3.2) / 1.) ** 2) + .25 * np.exp(-(d / 2) ** 2))[..., None]; c = c * (1 - .22 * np.exp(-(((X - cx + N / 2) % N - N / 2) / 1.8) ** 2) * (Y > yy) * np.exp(-np.clip(Y - yy, 0, None) / 30))[..., None]
    return weather(c, s + 20, .35, .4, .03, 0, (80, 48, 30)) * grain(s, .02)
@bl('staldecor/t/corr_gray')
def _(s): return profile(s, (138, 140, 136), .13)
@bl('staldecor/t/corr_blue')
def _(s): return profile(s, (120, 116, 108), .14, (70, 94, 116))
@bl('staldecor/t/corr_rust')
def _(s): return profile(s, (118, 114, 106), .58)
def oilpaint(s, c0, amt):
    """стена под масляной краской: пузыри и отслоения до штукатурки, потёки"""
    y = concrete(s + 1, c0, rough=.30, pits=.12, dirt=0, st=0, moss=0, crk=0, var=.05); u = mix(raw(s + 3), fill(col(166, 160, 146)), .4); c, a = peel(s + 2, y, u, amt, 2.2); c = c * (1 + .05 * sm(1.4, 1.9, fft(s + 5, 1.6, 6, 60)))[..., None]; return weather(c, s + 30, .45, .5, .04, .45) * grain(s, .018)
@bl('staldecor/t/wall_green', 2)
def _(s): return oilpaint(s, (98, 114, 92), .11)
@bl('staldecor/t/wall_blue', 2)
def _(s): return oilpaint(s, (88, 108, 120), .11)
@bl('staldecor/t/tile_floor', 2)
def _(s):
    """метлахская плитка: 4 на блок, сколы, выбитые плитки, грязь в швах"""
    e, i = grid(32, 32, 0, .45, s + 40); n = 256; ch = ((X // 32 + Y // 32) % 2) > .5; r = rng(s + 41); v = rng(s + 42 + 7919 * lib.VAR); c = np.where(ch[..., None], fill(col(136, 106, 70)), fill(col(98, 58, 44))) * r.normal(1, .075, n)[i][..., None] * (1 + .05 * fft(s + 43, 1.2, 6, 200))[..., None]; g = fft(s + 44, 1.1, 20, 200); c = c * (1 + .05 * g)[..., None]
    q = 2.4 - .0 * e; gone = ((v.random(n) < .05)[i] * (IN() > .5)); half = sm(9, 6, np.hypot(X % 32, Y % 32) + 5 * fft(s + 45, 1.2, 8, 90)) * (r.random(n) < .22)[i]; miss = np.maximum(gone * sm(1.2, 2.2, e), half * sm(1.2, 2.2, e)); mo = fill(col(112, 104, 90)) * (1 + .12 * fft(s + 46, .8, 16, 200))[..., None]; c = mix(c, mo, miss); jn = sm(2.0, 1.1, e); c = mix(c, fill(col(66, 58, 47)), jn * .9); k = hairs(s + 47, 5, 1.0, .5); c = c * (1 - .55 * k)[..., None]
    H = 1.4 * sm(.8, 2.6, e) * (1 - miss) - 1.2 * miss; f = fft(s + 48, 2.2, 1, 60) + .3 * fft(s + 49, .8, 20, 200); c = mix(c * shade(H, .32)[..., None], soilc(s + 50, (112, 98, 76), (84, 72, 54)), sm(.3, 1.9, f) * .6); return c * grain(s, .018)
@bl('staldecor/t/tile_wall', 2)
def _(s):
    """кафель: 4 плитки на блок, отбитые до раствора, жёлтые потёки, паутина трещин"""
    e, i = grid(32, 32, 0, .35, s + 40); n = 256; r = rng(s + 41); v = rng(s + 42 + 7919 * lib.VAR); c = fill(col(186, 188, 178)) * r.normal(1, .035, n)[i][..., None] * (1 + .03 * fft(s + 43, 2, 2, 40))[..., None]; c = c * mix(np.ones((N, N, 3), np.float32), fill(col(226, 214, 180)), (r.random(n) < .16)[i] * .8)
    cl = fft(s + 44, 2.4, 1, 8); gone = ((v.random(n)[i] + .16 * sm(.4, 1.4, cl[(Y // 32 * 32 + 16).astype(int), (X // 32 * 32 + 16).astype(int)]) > .955) * (IN() > .4)).astype(np.float32) * sm(.8, 1.6, e); mo = fill(col(136, 126, 108)) * (1 + .1 * fft(s + 45, .8, 16, 200) + .10 * np.sin((X + Y * .4) / 2.6))[..., None]; c = mix(c, mo, gone); half = sm(10, 7, np.hypot(X % 32, 32 - Y % 32) + 5 * fft(s + 46, 1.2, 8, 90)) * (r.random(n) < .10)[i] * sm(.8, 1.6, e); c = mix(c, mo, half); jn = sm(1.7, .8, e); c = mix(c, fill(col(96, 88, 74)), jn * .85); k = hairs(s + 47, 6, .8, .62) * (1 - gone); c = c * (1 - .5 * k)[..., None]
    H = 1.6 * sm(.6, 2.2, e) * (1 - gone) * (1 - half); return weather(c * shade(H, .3)[..., None], s + 20, .4, .55, .05, 0, (92, 72, 40)) * grain(s, .012)
@bl('staldecor/t/clay_yellow', 2)
def _(s):
    c = soilc(s, (156, 126, 80), (124, 96, 58)); H = 5.0 * fft(s + 40, 2.7, 2, 60) + 1.5 * np.abs(fft(s + 41, 1.5, 3, 70, ax=1, ay=7)) + .5 * fft(s + 49, .9, 20, 200); d1, d2, j = worley(26, s + 42, 1, warp=4); lump = sm(8, 2, d1) * (rng(s + 43).random(676) > .72)[j]; k = net_(s + 44, 11, 1.6) * sm(-.2, .7, fft(s + 45, 2.2, 1, 10)); c = c * (1 - .42 * k)[..., None] * (1 + .10 * lump)[..., None]; c = mix(c, fill(col(134, 122, 100)), sm(1.2, 1.7, fft(s + 46, 1.9, 2, 60)) * .5); return c * shade(H + 3 * lump - 2.5 * k, .34)[..., None] * cav(H, 5, .04)[..., None] * grain(s, .03)
def net_(s, n, w): d1, d2, _ = worley(n, s, 1, warp=4); return np.clip(1 - (d2 - d1) / (w * np.clip(1 + .5 * fft0(s + 6, 1.5, 3, 40), .3, 2.2)), 0, 1)
@bl('staldecor/t/clay_gray', 2)
def _(s):
    c = soilc(s, (134, 130, 118), (104, 100, 90)); k = net_(s + 44, 14, 2.0) * sm(-.5, .5, fft(s + 45, 2.2, 1, 10)); H = 4.2 * fft(s + 40, 2.7, 2, 60) + .5 * fft(s + 49, .9, 20, 200); c = c * (1 - .5 * k)[..., None]; c = mix(c, fill(col(120, 100, 74)), sm(1.1, 1.8, fft(s + 46, 1.9, 2, 60)) * .5); return c * shade(H - 3 * k, .32)[..., None] * grain(s, .03)
@bl('staldecor/t/lignite', 2)
def _(s):
    """бурый уголь: слоистый, колотый, с блеском на гранях и рыжими прослойками"""
    d1, d2, j = worley(15, s, 1, warp=3); y = Y + 5 * fft(s + 1, 2, 1, 12); b = np.sin(y / 9 + 1.2 * fft(s + 2, 1.6, 2, 30)); r = rng(s + 3); c = fill(col(50, 44, 40)) * (r.normal(1, .16, 225)[j] * (1 + .10 * b + .10 * fft(s + 4, .8, 10, 256)))[..., None]; e = d2 - d1; H = 3 * sm(0, 4, e) + 1.2 * b + r.normal(0, 2.6, 225)[j] * .9; gl = sm(1.5, 2.1, fft(s + 5, 1.0, 14, 160, ax=1, ay=.3)); c = mix(c, fill(col(116, 112, 108)), gl * .5); c = mix(c, fill(col(92, 66, 44)), sm(1.3, 1.9, fft(s + 6, 1.6, 2, 60, ax=1, ay=.25)) * .55); return c * shade(H, .42)[..., None] * (1 - .5 * sm(2.2, .6, e))[..., None] * grain(s, .04)
@bl('staldecor/t/limestone', 2)
def _(s):
    """известняк: пласты, колотые блоки, трещины с глиной"""
    ro = np.cumsum([0, 62, 96, 48, 110, 74, 122]); y = (Y + 6 * fft(s + 1, 2, 1, 14)) % N; k = np.searchsorted(ro, y, 'right') - 1; r = rng(s + 2); w = np.array([128, 170.67, 128, 256, 170.67, 128])[k]; x = (X + r.integers(0, N, 6)[k] + 5 * fft(s + 3, 2, 1, 14)) % N; ci = (x // w).astype(int); id_ = k * 8 + ci; ey = np.minimum(y - ro[k], ro[np.minimum(k + 1, 6)] - y); ex = np.minimum(x % w, w - x % w); e = np.minimum(ex, ey) + 2.4 * fft(s + 4, 1.4, 4, 90)
    c = fill(col(156, 149, 130)) * (r.normal(1, .07, 64)[id_] * (1 + .07 * fft(s + 5, 1.6, 4, 200)))[..., None]; H = 5 * sm(0, 7, e) + 3.4 * fft(s + 6, 2.5, 3, 70) + .5 * fft(s + 16, .9, 20, 200) + r.normal(0, 1.4, 64)[id_]; c = mix(c, soilc(s + 7, (120, 100, 70), (86, 70, 48)), sm(3.2, .8, e) * .85); c = mix(c, fill(col(126, 108, 80)), sm(.9, 1.8, fft(s + 8, 2, 1, 40, ax=1, ay=.5)) * .45); return c * shade(H, .36)[..., None] * (1 - .4 * hairs(s + 9, 6, 1., .6))[..., None] * grain(s, .03)
@bl('stalunder/concrete_damp', 1)
def _(s):
    c = concrete(s, (98, 97, 88), board=16, rough=.8, pits=.8, dirt=.3, st=.8, moss=.45, crk=.5, var=.09); w = sm(.2, 1.3, fft(s + 40, 2.2, 1, 30, ax=1, ay=.5)); c = c * (1 - .36 * w)[..., None]; sa = sm(1.5, 2.1, fft(s + 41, 1.5, 4, 90, ax=1, ay=.4)); return mix(c, fill(col(166, 162, 148)), sa * .5)
@bl('stalunder/rib', 1)
def _(s):
    """чугунный тюбинг: ребро и заклёпки на каждом блоке, ржавчина слоями"""
    e, i = grid(128, 128, 0, .5, s + 40); c = fill(col(92, 74, 60)) * (1 + .06 * fft(s, 2.2, 1, 60))[..., None]; a = sm(-.5, .9, fft(s + 1, 1.9, 2, 200)); c = mix(c, mix(fill(col(80, 48, 32)), fill(col(120, 72, 44)), norm(fft(s + 2, 1.3, 8, 220))) * (1 + .12 * fft(s + 3, .4, 30, 256))[..., None], a * .85); H = 5 * sm(15, 9, e) - 3 * sm(2.4, .8, e); u, v = X % 32, Y % 128; u2, v2 = X % 128, Y % 32
    for d in (np.hypot(u - 16, np.minimum(v, 128 - v) - 7.5), np.hypot(np.minimum(u2, 128 - u2) - 7.5, v2 - 16)): H = H + 2.6 * np.sqrt(np.clip(1 - (d / 4.2) ** 2, 0, 1)); c = c * (1 - .4 * np.exp(-((d - 4.8) / 1.2) ** 2))[..., None]
    return weather(c * shade(H, .36)[..., None] * cav(H, 5, .05)[..., None], s + 20, .4, .5, .05, 0, (60, 38, 26)) * grain(s, .03)
def small_():
    """мелкие картинки самих блоков: рельс, перила, шпала"""
    y = {}; s = 5200; y['rails'] = tin(s, (112, 108, 100), .5, True, 2)[40:168, 40:168]; pt = fill(col(150, 118, 44)) * (1 + .06 * fft(s + 1, 1.6, 2, 90))[..., None]; y['railing'] = weather(peel(s + 2, pt, mix(fill(col(82, 52, 37)), fill(col(120, 78, 52)), norm(fft(s + 3, 1.3, 8, 220))), .2, 2.0)[0], s + 4, .5, .2)[:128, :128]; y['sleeper'] = np.transpose(logs(s + 5, (78, 64, 50), .35), (1, 0, 2))[:128, :128] * .92
    for k, v in y.items(): save_(v, GEN + k + '.png', 92)
    g = GEN + 'grate.png'; a = cv2.imread(g, -1); m = tin(s + 6, (104, 100, 92), .4, True, 1)[:128, :128]; H = blur(a[..., 3].astype(np.float32) / 255, .8) if False else cv2.GaussianBlur(a[..., 3].astype(np.float32) / 255, (0, 0), .9); m = m * np.clip(.55 + .6 * H, 0, 1.1)[..., None]; cv2.imwrite(g, np.dstack([np.clip(zone(m, .82) * 255, 0, 255).astype(np.uint8)[..., ::-1], a[..., 3]]))
    for k, src in dict(brick_red='minecraft/bricks', brick_white='stalhouse/brick_silicate', wall_white='minecraft/white_concrete', sand_brown='minecraft/sand').items(): cv2.imwrite(GEN + k + '.png', cv2.imread(OUT + src + '.png')[190:318, 190:318], [cv2.IMWRITE_PNG_COMPRESSION, 9])
def save_(c, p, q=90): c = zone(c, .82); ok, b = cv2.imencode('.jpg', np.clip(c * 255 + rng(1).uniform(-.4, .4, c.shape), 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q]); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(b.tobytes())
def earth():
    """земля minecraft: бок дёрна и сама земля — вместо крупных пикселей; 128 на блок, бесшовно по горизонтали"""
    s = 4100; n = lambda c: c[:128, :128]; q = lambda k, a, b: None
    def small(seed, a, b, st):      # 512 → 128 бесшовно: рисуем вчетверо крупнее шумом меньших частот
        t = sm(-1, 1, fft0(seed, 1.6, 2, 40, n=128)); c = np.ones((128, 128, 3), np.float32) * (col(*a) * (1 - t[..., None]) + col(*b) * t[..., None]) * (1 + .10 * fft0(seed + 1, .5, 10, 64, n=128))[..., None]; d1, d2, j = worley(9, seed + 2, 1, size=128, warp=1.5); r = rng(seed + 3); on = (r.random(81) > st)[j] * sm(5.4, 4.2, d1); c = mix(c, np.ones((128, 128, 3), np.float32) * col(122, 112, 94) * r.normal(1, .12, 81)[j][..., None], on * .9); H = 1.5 * fft0(seed + 4, 1.6, 3, 50, n=128) + 2.4 * on * np.clip(1 - d1 / 7, 0, 1); return np.clip(c * shade(H, .34)[..., None], 0, 1)
    d = small(s, (104, 84, 60), (80, 63, 45), .84); cd = small(s + 10, (112, 95, 71), (84, 70, 52), .55); r = rng(s + 20)
    for _ in range(26): x, y = r.integers(0, 128), r.integers(20, 110); a = r.uniform(-.9, .9); L = r.uniform(8, 26); [cv2.line(d, (int(x + o), int(y)), (int(x + o + L * np.cos(a)), int(y + L * np.sin(a))), tuple(float(v) for v in col(70, 54, 38) * r.uniform(.7, 1.3)), 1, cv2.LINE_AA) for o in (-128, 0, 128)]
    ov = np.zeros((128, 128), np.float32); g = np.zeros((128, 128), np.float32)      # трава свисает с кромки: сама серая, цвет даёт биом
    for _ in range(420):
        x = r.uniform(0, 128); L = r.uniform(8, 30) * (1.35 if r.random() < .15 else 1); b = r.normal(0, .35); v = r.uniform(.42, .78)
        for o in (-128, 0, 128): P = np.array([(x + o + b * t * t * L * .5, t * L) for t in np.linspace(0, 1, 6)]); cv2.polylines(g, [np.round(P * 16).astype(np.int32)], False, float(v), 2 if L < 16 else 1, cv2.LINE_AA, 4); cv2.polylines(ov, [np.round(P * 16).astype(np.int32)], False, 1., 2 if L < 16 else 1, cv2.LINE_AA, 4)
    ov[:7] = 1; g[:7] = np.where(g[:7] < .3, .5, g[:7]); sh = np.clip(1 - .45 * blur(np.roll(ov, 5, 0), 2.) * (ov < .5), 0, 1); side = d * sh[..., None]; al = (ov > .45)
    w = lambda c, p, a=None: cv2.imwrite(MC + p, np.dstack([np.clip(zone(c, .82) * 255, 0, 255).astype(np.uint8)[..., ::-1]] + ([a.astype(np.uint8) * 255] if a is not None else []))); w(d, 'dirt.png'); w(cd, 'coarse_dirt.png'); w(side, 'grass_block_side.png'); w(np.repeat(g[..., None], 3, 2), 'grass_block_side_overlay.png', al); pd = mix(side, np.ones((128, 128, 3), np.float32) * col(92, 72, 46) * (g / .6)[..., None], al.astype(np.float32)); w(pd, 'podzol_side.png'); m = small(s + 30, (84, 74, 60), (62, 54, 44), .97); w(m, 'mud.png'); w(small(s + 40, (100, 80, 57), (76, 60, 43), .9), 'rooted_dirt.png'); return [d, cd, side, pd, m]
if __name__ == '__main__':
    only = sys.argv[1:]; L = []
    for n, (f, nv) in B.items():
        if only and not any(o in n for o in only): continue
        for v in range(nv):
            lib.VAR = v; c = f(zlib.crc32(n.encode()) % 90000); lib.VAR = 0; save_(c, OUT + n + (f'_v{v}' if v else '') + '.png')
            if v == 0 and n.startswith('staldecor'): save_(c[190:318, 190:318], GEN + n.split('/')[-1] + '.png', 92)
            if v < 2: L.append(np.clip(zone(c, .82) * 255, 0, 255).astype(np.uint8)[..., ::-1])
    small_() if not only or 'small' in only else None
    if not only or 'earth' in only: E = earth(); cv2.imwrite('/tmp/earth.jpg', np.concatenate([np.clip(np.tile(e, (1 if i in (2, 3) else 2, 2, 1))[:256] * 255, 0, 255).astype(np.uint8)[..., ::-1] if i not in (2, 3) else np.concatenate([np.clip(np.tile(e, (1, 2, 1)) * 255, 0, 255).astype(np.uint8)[..., ::-1]] * 2) for i, e in enumerate(E)], 1))
    if L: L += [L[0] * 0] * (-len(L) % 6); cv2.imwrite('/tmp/blocks.jpg', np.concatenate([np.concatenate([cv2.resize(a, (384, 384), interpolation=cv2.INTER_AREA) for a in L[i:i + 6]], 1) for i in range(0, len(L), 6)]), [1, 90])
