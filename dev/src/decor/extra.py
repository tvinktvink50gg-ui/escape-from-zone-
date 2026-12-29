"""Мелочи и выходы: провода между столбами, выход из рейда (щит, столбики, шлагбаум), камни, упавшие деревья, мусор, брошенные вещи. Запечь: python3 extra.py [ид…]"""
from fences import *
from bk import noise, col, mix, ss, text, fine, grime, DIRT
XD = {}; ROAD = 'Дороги и поля'
def xd(ru, tex, cat=ROAD, light=0, soft=False, **m):
    def f(fn): D[fn.__name__] = dict(f=fn, ru=ru, cat=cat, tex=tex, light=light, soft=soft, mats=m); XD[fn.__name__] = 1; return fn
    return f
MOSS = col('55602f')
def stone(c='77736a', moss=.7):
    c = col(c)
    def f(q):
        n1, n2, n3, h = noise(q.P, 1.6, 4), noise(q.P, 9, 3), fine(q, 3, 2), fine(q, 7, 2); k = c * (.72 + n1 * .32 + (n2 - .5) * .3 + (n3 - .5) * .28)[:, None]; k = k * (1 - .5 * ss(.62, .7, noise(q.P * [1, 1, 2.2], 5, 4)) * (h * .6 + .3))[:, None]; li = ss(.6, .68, noise(q.P + 9, 7, 3)); k = mix(k, col('a3a08d') * (.8 + h * .3)[:, None], li * .45)
        m = ss(.45, .62, noise(q.P + 3, 2.6, 4) * .7 + h * .3) * ss(.1, .75, q.N[:, 2]) * moss; k = mix(k, MOSS * (.6 + n3 * .7)[:, None], m); return grime(k, q, .5)
    return f
def rock(o, c, r, seed, n=11, m=7, mat='stone'):
    """валун: сплюснутый шар с рублеными гранями, низ в земле"""
    g = rnd(seed); D_ = g.normal(size=(14, 3)); D_ /= np.linalg.norm(D_, axis=1)[:, None]; L_ = g.uniform(.74, .98, 14); V_ = []; r = A(r, float) * np.ones(3)
    for j in range(m + 1):
        t = math.pi * (j / m - .5)
        for i in range(n): a = 2 * math.pi * (i + .5 * (j % 2)) / n; d = np.array([math.cos(t) * math.cos(a), math.cos(t) * math.sin(a), math.sin(t)]); k = min([1.] + [l / max(1e-6, d @ q) for q, l in zip(D_, L_) if d @ q > 0]); V_.append(A(c, float) + d * k * r * (1 + g.normal() * .015))
    o.add(mat, V_, [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(m) for i in range(n)], 28)
# --- провода: прямой кусок 4 м, провис собирает раскладка (quarry/provoda.py) из нескольких кусков с наклоном
WX_ = (-.75, -.35, .35, .75)
@xd('Провода, кусок 4 м', 64, YARD, soft=True, w=flat('1c1c1b', .1, 30, .2))
def wires(o): [o.tube('w', [(-2, x, 0), (2, x, 0)], .014, 3, caps=False) for x in WX_]
@xd('Провод оборванный', 64, YARD, soft=True, w=flat('1c1c1b', .1, 30, .2))
def wire_torn(o):
    for x, L_, s in ((-.75, 3.6, 1), (.35, 2.4, 2)): r = rnd(s); o.tube('w', [(0, x, 7.3), (.35, x, 6.4), (.7, x + .05, 4.4), (.95, x + .1, 2.0), (1.15, x + .1, .5), (1.5, x + .1, .03)] + [(1.5 + L_ * k / 4, x + r.normal() * .25, .02) for k in range(1, 5)], .016, 4, caps=False)
# --- выход из рейда
GR, WH = '2f6b3c', 'dcd9c8'
def exlamp(o, z, x=0): o.cyl('dgray', (x, 0, z - .06), (x, 0, z), .07, 8); o.lathe('glow', (x, 0, z), (0, 0, 1), [(0, .055), (.1, .06), (.16, .045), (.18, 0)], 10); o.lathe('dgray', (x, 0, z + .16), (0, 0, 1), [(0, .09), (.03, .085), (.07, .02)], 8)
@xd('Щит «Выход»', 384, light=13, glow=glow('9dffb0'), gre=paint(GR, .4, .4, .4), whi=paint(WH, .35, .4, .4))
def exit_sign(o):
    [o.cyl('dgray', (s * .72, .05, -.6), (s * .72, .05, 2.75), .035, 8) for s in (-1, 1)]; o.box('gre', (0, 0, 2.2), (1.9, .03, .86), bev=.01); [o.box('whi', (0, -.018, 2.2 + s * .385), (1.8, .012, .04)) for s in (-1, 1)]; [o.box('whi', (s * .88, -.018, 2.2), (.04, .012, .8)) for s in (-1, 1)]
    o.decal(text('ВЫХОД', 96, (.9, .89, .82)), (.16, -.018, 2.2), (.56, 0, 0), (0, 0, .2), .03); o.prism('whi', [(-.62, 1.96), (-.82, 2.18), (-.69, 2.18), (-.69, 2.44), (-.55, 2.44), (-.55, 2.18), (-.42, 2.18)], 1, -.03, -.016); [exlamp(o, 2.8, s * .72) for s in (-1, 1)]
@xd('Столбик у выхода', 128, light=10, glow=glow('9dffb0'), gre=paint(GR, .4, .4, .4), whi=paint(WH, .35, .4, .4))
def exit_post(o): o.cyl('whi', (0, 0, -.5), (0, 0, 1.12), .06, 9); [o.cyl('gre', (0, 0, z), (0, 0, z + .2), .063, 9) for z in (.12, .52, .9)]; exlamp(o, 1.16)
@xd('Шлагбаум поднятый', 320, red=paint('9c2f24', .4, .4, .4), whi=paint(WH, .35, .4, .4))
def exit_barrier(o):
    o.box('conc', (0, 0, .1), (.5, .7, .5)); [o.box('dgray', (0, s * .13, .78), (.12, .06, 1.1)) for s in (-1, 1)]; a = math.radians(74)
    with o.at((0, 0, 1.2), R(0, -74, 0)):
        o.box('dgray', (-.5, 0, 0), (.36, .3, .34), bev=.02); [o.box('red' if k % 2 else 'whi', (-.3 + k * .55 + .275, 0, 0), (.55, .08, .1), open=('' if k == 9 else 'X') + ('' if k == 0 else 'x')) for k in range(10)]
@xd('Щит «Проезд закрыт»', 320, red=paint('9c2f24', .4, .4, .4), whi=paint(WH, .35, .4, .4))
def road_closed(o):
    for s in (-1, 1): o.box('dgray', (s * 1.0, 0, .55), (.06, .06, 1.1)); o.box('dgray', (s * 1.0, 0, .03), (.07, .8, .06)); o.tube('dgray', [(s * 1.0, .36, .05), (s * 1.0, .02, .6)], .018, 5)
    for z in (.95, .55): [o.prism('red' if k % 2 else 'whi', [(-1.2 + k * .3, z - .1), (-.9 + k * .3, z - .1), (-.9 + k * .3, z + .1), (-1.2 + k * .3, z + .1)], 1, -.055, -.032) for k in range(8)]
    o.box('whi', (0, -.045, 1.3), (1.3, .025, .3)); o.box('dgray', (0, 0, 1.15), (.06, .04, .3)); o.decal(text('ПРОЕЗД ЗАКРЫТ', 64, (.1, .1, .1)), (0, -.058, 1.3), (.58, 0, 0), (0, 0, .085), .03)
@xd('Крест у дороги', 320, rib=fabric('7a2320'), pine=fabric('33452b', '26341f', 60))
def grave_road(o):
    rock(o, (0, .1, .02), (.6, .45, .28), 4); o.box('dwoodz', (0, 0, .85), (.09, .06, 1.5)); o.box('dwood', (0, -.005, 1.25), (.62, .05, .08)); o.box('dwood', (0, -.005, .82), (.36, .05, .07), R(0, 18, 0)); o.box('dwood', (0, -.005, 1.48), (.28, .05, .06))
    P = [(math.cos(a) * .24, -.07, 1.0 + math.sin(a) * .24) for a in np.linspace(0, 2 * math.pi, 15)]; o.tube('pine', P, .055, 6, caps=False); o.sheet('rib', [(-.16, -.13, .86), (-.02, -.13, .84), (-.06, -.13, .5), (-.18, -.13, .54)]); o.cyl('redp', (.3, -.32, 0), (.3, -.32, .14), .045, 8); o.cyl('glass', (.3, -.32, .14), (.3, -.32, .2), .04, 8)
# --- лес и поле
@xd('Упавшая сосна', 384, bark=wood('5d4736', 0, 0, old=.9), barkz=wood('5d4736', 2, 0, old=.9), inn=wood('b0895a', 0, 0), soil=flat('3d3022', .4, 40, .6), leg=wood('5a4838', 1))
def log_fallen(o):
    r = rnd(3); P = [(x, .1 * math.sin(x * .7), .34 + .05 * math.sin(x * 1.9) + (.42 if x < -2.6 else .28 if x < -1.6 else .1 if x < 0 else 0)) for x in np.linspace(-3.4, 3.4, 9)]; rr = [.3, .27, .25, .24, .22, .2, .18, .15, .12]; o.loft('bark', [[(p[0], p[1] + math.cos(a) * q * (1 + .06 * math.sin(a * 5)), p[2] + math.sin(a) * q) for a in np.arange(10) * math.pi / 5] for p, q in zip(P, rr)], sm=60)
    a = np.arange(11) * 2 * math.pi / 11; o.loft('soil', [[(-3.75 + d, math.cos(t) * w * r.uniform(.8, 1.15), .75 + math.sin(t) * w * r.uniform(.8, 1.1)) for t in a] for d, w in ((0, .15), (.08, .75), (.3, .62), (.45, .25))], sm=20); [o.tube('leg', [(-3.6, math.cos(t) * .55, .75 + math.sin(t) * .55), (-3.75 + r.uniform(-.2, .1), math.cos(t) * .9, .78 + math.sin(t) * .9), (-3.85 + r.uniform(-.2, .2), math.cos(t + .2) * 1.15, .8 + math.sin(t + .2) * 1.1)], .035, 5) for t in np.linspace(0, 6, 9) if math.sin(t) > -.6]
    for x, t, l in ((-.9, .6, .9), (.1, 2.2, .7), (.9, 1.1, 1.1), (1.5, 2.6, .8), (2.1, .4, .9), (2.6, 1.6, .8), (3.1, 2.4, .6)): b = (x, .1 * math.sin(x * .7), .36); o.tube('barkz', [b, (x + .25, b[1] + math.cos(t) * l * .55, .36 + math.sin(t) * l * .5), (x + .55, b[1] + math.cos(t) * l, .36 + math.sin(t) * l * .85)], .035, 5)
@xd('Пень старый', 224, bark=wood('5d4736', 2, 0, old=.9), inn=wood('a5835a', 2, 0, old=.8), leg=wood('5a4838', 0, old=.9))
def stump_old(o):
    n = 14; r = rnd(6); w = [1 + .22 * max(0, math.cos(k * 2 * math.pi / n * 5)) for k in range(n)]; f = lambda q, z, j=0: [(math.cos(k * 2 * math.pi / n) * q * w[k], math.sin(k * 2 * math.pi / n) * q * w[k], z + (r.uniform(-.03, .05) if j else 0)) for k in range(n)]; top = [(math.cos(k * 2 * math.pi / n) * .31, math.sin(k * 2 * math.pi / n) * .31, .5 + .05 * math.sin(k * 1.7) + (.14 if k in (3, 4) else 0)) for k in range(n)]
    o.loft('bark', [f(.62, -.05), f(.44, .14), f(.34, .34), top], caps=False, sm=50); o.add('inn', top + [(0, 0, .46)], [[k, (k + 1) % n, n] for k in range(n)], 30); [rock(o, (math.cos(t) * .62, math.sin(t) * .62, 0), .12, 9 + i, 6, 4) for i, t in enumerate((.4, 2.6))]
@xd('Валуны', 384)
def boulders(o): rock(o, (-.35, .1, .28), (.85, .7, .6), 1); rock(o, (.75, -.25, .14), (.5, .42, .36), 2); rock(o, (.35, .75, .08), (.36, .32, .24), 3); [rock(o, (x, y, .02), q, 20 + i, 7, 5) for i, (x, y, q) in enumerate(((-1.1, -.55, .17), (.2, -.75, .13), (1.3, .35, .15), (-.9, .9, .12)))]
@xd('Валун большой', 384)
def boulder_big(o): rock(o, (0, 0, .7), (1.5, 1.15, 1.25), 7, 14, 9); rock(o, (1.35, -.6, .15), (.5, .45, .38), 8); rock(o, (-1.3, .7, .1), (.38, .4, .26), 9, 8, 5)
@xd('Куча веток', 320, leg=wood('6b5642', 0, old=.8), leg2=wood('564636', 1, old=.8))
def branches(o):
    r = rnd(11)
    for i in range(26): a = r.uniform(0, math.pi * 2); l = r.uniform(.6, 1.5); x, y = r.normal() * .35, r.normal() * .35; z = max(.03, .42 - math.hypot(x, y) * .45) * r.uniform(.1, 1); d = np.array([math.cos(a), math.sin(a), 0]); c = np.array([x, y, z]); m = c + [r.normal() * .06, r.normal() * .06, .05]; o.tube('leg' if i % 2 else 'leg2', [c - d * l / 2 + [0, 0, -z * .5], m, c + d * l / 2 + [0, 0, r.uniform(-z * .5, .12)]], r.uniform(.012, .035), 4)
# --- мусор и брошенное
@xd('Куча мусора', 384, YARD, card=fabric('8d6f4a', '75593a', 40), tin=metal('8a8a84', .5), news=fabric('a8a594', '8f8c7c', 90), rag=fabric('4c5563'), rag2=fabric('6b4a3c'), bot=glass('3b4a33'))
def trash_heap(o):
    r = rnd(5); n = 13; H = lambda x, y: max(-.02, .5 * (1 - math.hypot(x / 1.35, y / 1.0) ** 1.4)) + .05 * r.normal(); G = np.linspace(-1.35, 1.35, n); o.add('soil', [(x, y * .8, H(x, y * .8)) for y in G for x in G], [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(n - 1) for i in range(n - 1)], 50) if 0 else None
    o.loft('soil', [[(math.cos(t) * w * 1.3 * r.uniform(.9, 1.1), math.sin(t) * w * r.uniform(.9, 1.1), z) for t in np.arange(12) * math.pi / 6] for w, z in ((1.0, -.02), (.85, .14), (.55, .3), (.2, .4))], sm=30)
    for i in range(34):
        a, q = r.uniform(0, 6.28), r.uniform(.1, 1.15); x, y = math.cos(a) * q * 1.25, math.sin(a) * q * .95; z = max(.03, .42 * (1 - q)); rr = R(r.uniform(-40, 40), r.uniform(-40, 40), r.uniform(0, 180)); k = i % 6
        if k == 0: o.box('card', (x, y, z + .08), (r.uniform(.25, .5), r.uniform(.2, .4), r.uniform(.04, .26)), rr)
        elif k == 1: o.cyl('tin', (x, y, z + .04), (x + .1 * math.cos(a), y + .1 * math.sin(a), z + .07), .04, 8)
        elif k == 2: o.box('news', (x, y, z + .02), (.32, .24, .012), rr)
        elif k == 3: d = np.array([math.cos(i), math.sin(i), .2]); p = np.array([x, y, z + .05]); o.cyl('bot', p, p + d * .18, .036, 8); o.cyl('bot', p + d * .18, p + d * .27, .014, 6)
        elif k == 4: o.box('rag', (x, y, z + .03), (.4, .3, .05), rr, bev=.02)
        else: o.box('whitep', (x, y, z + .05), (.12, .12, .16), rr)
@xd('Мешки с мусором', 256, YARD, bag=flat('26282a', .3, 9, .35), bag2=flat('3c4246', .3, 9, .35))
def trash_bags(o):
    r = rnd(8)
    for i, (x, y, q) in enumerate(((-.35, 0, .34), (.32, .08, .3), (0, -.42, .27), (.05, .1, .62))):
        z0 = .42 if i == 3 else 0; q = .27 if i == 3 else q; n = 12; o.loft('bag' if i % 2 == 0 else 'bag2', [[(x + math.cos(t) * w * q * (1 + .1 * math.sin(t * 5 + i) + .06 * r.normal()), y + math.sin(t) * w * q * (1 + .1 * math.cos(t * 4 + i)), z0 + h * q * 2) for t in np.arange(n) * 2 * math.pi / n] for w, h in ((.7, 0), (1.05, .18), (1.08, .5), (.75, .85), (.22, 1.0), (.1, 1.06), (.26, 1.22))], sm=40)
@xd('Велосипед ржавый', 320, YARD, fr=paint('5d3f3a', .5, .9, .6))
def bike_rusty(o):
    T = lambda *P, q=.016, m='fr': o.tube(m, P, q, 6)
    with o.at((0, 0, 0), R(-14)):
        for x in (-.52, .52):
            P = [(x + math.cos(a) * .33, 0, .33 + math.sin(a) * .33) for a in np.linspace(0, 2 * math.pi, 17)]; o.tube('rubber', P, .02, 5, caps=False); [o.tube('rust', [(x, 0, .33), (x + math.cos(a) * .32, 0, .33 + math.sin(a) * .32)], .004, 3, caps=False) for a in np.arange(9) * 2 * math.pi / 9]; o.cyl('rust', (x, -.05, .33), (x, .05, .33), .025, 7)
        T((-.52, .03, .33), (-.14, .02, .3), (.38, 0, .72)); T((-.14, 0, .3), (-.22, 0, .82)); T((-.2, 0, .72), (.38, 0, .78)); T((-.52, .03, .33), (-.2, .02, .72)); T((.52, .03, .33), (.38, .02, .72), (.35, 0, .92)); T((.35, -.27, 1.0), (.37, 0, .92), (.35, .27, 1.0), m='rust'); o.box('rubber', (-.23, 0, .86), (.24, .13, .05), bev=.02); o.lathe('rust', (-.14, .04, .3), (0, 1, 0), [(0, .09), (.01, .09)], 12); T((-.14, .05, .3), (-.06, .06, .16), q=.01, m='rust'); T((-.14, -.05, .3), (-.22, -.06, .44), q=.01, m='rust')
@xd('Коляска брошенная', 320, YARD, clo=fabric('4b5c70', '3d4b5c', 120), fr=metal('8d8c86', .6))
def stroller(o):
    a = np.linspace(0, math.pi, 7); L_ = [(-.42, .22), (-.36, .02), (.3, .0), (.42, .22)]; o.prism('clo', [(-.42, .78), (-.34, .52), (.3, .5), (.42, .78)], 1, -.2, .2); o.loft('clo', [[(x, y, z) for y, z in ((-.21, .76), (-.2, .76 + h), (.2, .76 + h), (.21, .76))] for x, h in ((-.44, .06), (-.4, .26), (-.22, .38), (-.02, .36))], closed=False, caps=False, sm=40)
    for y in (-.23, .23): o.tube('fr', [(-.34, y, .16), (.34, y, .55), (.62, y, 1.02)], .011, 6); o.tube('fr', [(.34, y, .16), (-.34, y, .55)], .011, 6); [(o.lathe('rubber', (x, y - .02, .13), (0, 1, 0), [(0, .1), (0, .13), (.035, .13), (.035, .1), (0, .1)], 12, caps=False), o.lathe('fr', (x, y - .01, .13), (0, 1, 0), [(0, .1), (.02, .1)], 12)) for x in (-.34, .34)]
    o.tube('fr', [(.62, -.23, 1.02), (.62, .23, 1.02)], .014, 6)
@xd('Брошенные чемоданы', 384, YARD, le=fabric('6a4630', '55371f', 70), le2=fabric('3e4a42', '2f3932', 70), lin=fabric('9a8f7c'), c1=fabric('7c3b36'), c2=fabric('8f949a'))
def suitcases(o):
    def case(m, c, s, r): 
        with o.at(c, r): o.box(m, (0, 0, s[2] / 2), s, bev=.03); [o.box('dgray', (x, y, z), (.05, .05, .05)) for x in (-s[0] / 2, s[0] / 2) for y in (-s[1] / 2, s[1] / 2) for z in (.02, s[2] - .02)]; o.tube('dgray', [(-.07, -s[1] / 2, s[2] / 2), (-.06, -s[1] / 2 - .04, s[2] / 2), (.06, -s[1] / 2 - .04, s[2] / 2), (.07, -s[1] / 2, s[2] / 2)], .01, 5)
    case('le2', (-.75, .25, .0), (.7, .5, .2), R(0, 0, 25)); case('le', (-.7, .2, .2), (.55, .4, .17), R(0, 0, -12))
    with o.at((.45, -.1, 0), R(0, 0, -20)): o.box('le', (0, 0, .08), (.72, .5, .16), bev=.02); o.box('lin', (0, 0, .163), (.64, .42, .006)); o.box('le', (0, .36, .28), (.72, .1, .5), R(-14), bev=.02); [o.box(m, (x, y, z), (.26, .2, .05), R(0, 0, a), bev=.02) for m, x, y, z, a in (('c1', -.15, .02, .19, 12), ('c2', .16, -.05, .2, -20), ('lin', .02, .06, .23, 40))]
    [o.box(m, (x, y, .02), (w, h, .03), R(0, 0, a), bev=.01) for m, x, y, w, h, a in (('c2', .2, -.65, .5, .3, 30), ('c1', .85, -.55, .3, .42, -15), ('lin', -.15, -.5, .3, .2, 70))]
# --- крыши и дворы
@xd('Телеантенна на мачте', 160, YARD, al=metal('9a9a94', .35))
def antenna_tv(o): o.cyl('dgray', (0, 0, -.3), (0, 0, 3.0), .022, 6); o.cyl('al', (-.7, 0, 2.75), (.7, 0, 2.75), .014, 5); [o.cyl('al', (x, -l, 2.75), (x, l, 2.75), .008, 4) for x, l in ((-.68, .52), (-.42, .46), (-.2, .44), (.05, .4), (.28, .37), (.5, .34), (.68, .31))]; o.tube('dgray', [(0, .02, 2.72), (.04, .05, 1.4), (.02, .03, 0)], .007, 4); [o.tube('dgray', [(0, 0, 1.9), (math.cos(a) * 1.1, math.sin(a) * 1.1, -.05)], .006, 3) for a in (.5, 2.6, 4.7)]
@xd('Вентшахта на крыше', 256, YARD)
def roof_vent(o): o.box('dconc', (0, 0, .55), (.9, .62, 1.3)); o.box('conc', (0, 0, 1.42), (1.15, .86, .09)); [o.box('dconc', (x, y, 1.29), (.12, .1, .2)) for x in (-.38, .38) for y in (-.25, .25)]; [o.box('black', (x, s * .312, .92), (.26, .01, .16)) for x in (-.2, .2) for s in (-1, 1)]
@xd('Люк колодца открытый', 256, YARD)
def manhole(o): o.lathe('dconc', (0, 0, -.02), (0, 0, 1), [(0, .62), (.1, .58), (.1, .36), (-.0, .34)], 20, caps=False); o.lathe('black', (0, 0, 0), (0, 0, 1), [(.012, .35), (.013, 0)], 20, caps=False); o.lathe('rust', (.62, .3, .06), nrm([.25, .1, 1]), [(0, .34), (.05, .34), (.05, .3), (.035, .29), (.035, 0)], 20)
if __name__ == '__main__':
    for n in sys.argv[1:] or XD:
        d = D[n]; o = Obj(n, d['tex'], d['ru'], mats=dict(dict(stone=stone(), soil=flat('3d3022', .4, 40, .6)), **d['mats']))
        try: d['f'](o); finish(o, spp=16)
        except Exception as e: import traceback; print('ОШИБКА', n, repr(e), traceback.extract_tb(e.__traceback__)[-1].lineno)
