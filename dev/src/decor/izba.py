"""Деревенский двор и печь: русская печь 2×2 клетки, глухой дощатый забор, калитки. Запечь: python3 izba.py [ид…]"""
from fences import *
ID = {}
def iz(ru, tex, cat=YARD, **m):
    def f(fn): D[fn.__name__] = dict(f=fn, ru=ru, cat=cat, tex=tex, light=0, soft=False, mats=m); ID[fn.__name__] = 1; return fn
    return f
def arch(o, m, x0, x1, z0, z1, top, y0, y1, n=9, rise=None):
    """стенка с арочным проёмом x0…x1, пятка свода z1, верх стенки top; от y0 до y1"""
    c, w = (x0 + x1) / 2, (x1 - x0) / 2; h = rise or w; P = [(c - w * math.cos(a), z1 + h * math.sin(a)) for a in np.linspace(0, math.pi, n)]
    for (a, b), (c_, d) in zip(P, P[1:]): o.prism(m, [(a, b), (c_, d), (c_, top), (a, top)], 1, y0, y1, 50)
def limew(q):
    """побелка по глине: копоть у топки, трещины, внизу облупилась до кирпича"""
    P = q.P; n = noise(P, 5, 3); C = col('b9b3a4') * (.9 + .16 * n)[:, None]; C = mix(C, col('8f8778'), .55 * ss(.52, .7, noise(P + 9, 2.4, 2)) + .0 * n)
    z = P[:, 2]; brick = ss(.645, .68, noise(P + 3, 3.2, 3) + .10 * ss(.55, .1, z)); rw = np.floor(z / .075); u = (P[:, 0] + P[:, 1]) / .26 + .5 * (rw % 2); mort = np.maximum(ss(.80, .90, np.abs((z / .075) % 1 * 2 - 1)), ss(.90, .95, np.abs(u % 1 * 2 - 1))); B = mix(col('68402f') * (.8 + .4 * noise(P + 5, 9, 2))[:, None], col('8b8375'), mort); C = mix(C, B, brick)
    edge = ss(.61, .645, noise(P + 3, 3.2, 3) + .10 * ss(.55, .1, z)) * (1 - brick); C = mix(C, col('7d7362'), .7 * edge)
    soot = ss(.55, .0, np.hypot(P[:, 0] * 1.1, (z - 1.33) * .9)) * ss(-.3, -.55, P[:, 1]); C = mix(C, col('1c1916'), .85 * soot * (.7 + .5 * n)); return C * (.55 + .45 * q.cav)[:, None]
@iz('Печь русская, побелённая', 512, HOME, w=limew, cast=paint('2c2b29', .3, .7, .5))
def stove_rus(o):
    H, Y = 1.76, .80; f = -Y + .24                                                        # тело печи и лицевая стенка с устьем и подпечьем
    o.box('w', (0, (f + .24 + Y) / 2, H / 2), (1.68, Y - f - .24 + .04, H), bev=.02)
    [o.box('w', (s * .63, f + .02, H / 2), (.42, .44, H), bev=.02) for s in (-1, 1)]; o.box('w', (0, f + .02, .77), (.86, .44, .2)); arch(o, 'w', -.42, .42, 0, 1.10, H, f - .2, f + .24, 11, .27); arch(o, 'w', -.28, .28, 0, .34, .68, f - .2, f + .24, 9, .2); [o.box('w', (s * .355, f + .02, .34), (.15, .44, .68)) for s in (-1, 1)]
    o.box('black', (0, f + .235, .92), (.9, .02, .98)); o.box('black', (0, f + .235, .32), (.6, .02, .64)); o.box('stone' if 'stone' in MATS else 'conc', (0, -Y + .02, .855), (.96, .16, .05), bev=.01)                 # шесток
    with o.at((.36, -Y + .15, .88), R(0, 0, -34)): o.prism('cast', [(-.30, 0), (.30, 0), (.30, .20), *[(.30 * math.cos(a), .20 + .22 * math.sin(a)) for a in np.linspace(.3, math.pi - .3, 7)], (-.30, .20)], 1, -.012, .012); o.box('cast', (0, -.03, .24), (.16, .02, .025))          # заслонка снята
    o.lathe('dark', (-.18, -Y + .16, .88), (0, 0, 1), [(0, .06), (.05, .10), (.13, .115), (.19, .08), (.22, .09), (.22, .07)], 13)
    o.box('w', (0, .19, H - .02), (1.72, 1.30, .05), bev=.015); [o.box('w', (x, f + .02, H - .05), (.44, .5, .07), bev=.02) for x in (-.62, .62)]; o.box('w', (0, f - .215, H - .07), (1.5, .04, .07), bev=.01)
    [o.box('black', (x, f - .19, z), (.10, .03, .13)) for x, z in ((-.62, 1.28), (.62, 1.28))]                                                                       # печурки
    with o.at((.86, .28, .62)): o.box('dwoody' if 'dwoody' in MATS else 'dwood', (-.02, 0, 0), (.05, .9, .06)); [o.box('dwoodz', (-.02, s * .3, -.31), (.05, .06, .62)) for s in (-1, 1)]
    r = rnd(4); [o.cyl('dwoody', (x, f - .1, z), (x + r.normal() * .02, f + .22, z + .01), .035, 7) for x, z in ((-.17, .04), (-.09, .04), (0, .04), (.08, .04), (-.13, .1), (-.04, .1), (.05, .1))]
GW = dict(m=wood('756a5c', 2, 0, old=.8), mx=wood('6c6154', 0, 0, old=.8), post=wood('6b5539', 2))
def bd(o, i, h, r, z0=.06, lean=0.):
    x = -1.115 + (i + .5) * .1394; t = r.normal(); a, b = 1.62 + h, 1.62 + h + r.normal() * .02; w = .066
    with o.at((x, r.normal() * .004, 0), R(0, lean, 0)): o.add('m', [(s * w, y, z) for y in (-.011, .011) for s, z in ((-1, z0), (1, z0 + t * .01), (1, b), (-1, a))], [[0, 1, 2, 3], [7, 6, 5, 4], [1, 0, 4, 5], [2, 1, 5, 6], [3, 2, 6, 7], [0, 3, 7, 4]], 20)
@iz('Забор глухой, доски', 384, **GW)
def picketb(o): ppost(o, h=1.62); [rail(o, -1.115, 1.115, z) for z in (.38, 1.30)]; r = rnd(6); [bd(o, i, r.normal() * .03 - .10 * (i == 5), r) for i in range(16)]
@iz('Забор глухой, доски, ломаный', 384, **GW)
def picketb_bad(o):
    ppost(o, h=1.62); rail(o, -1.115, 1.115, .38); rail(o, -1.115, .32, 1.30, 5); r = rnd(9)
    for i in range(16):
        if i not in (7, 8, 12, 13): bd(o, i, r.normal() * .03 - (.62 if i in (10, 11) else 0), r, lean=float(r.normal() * .8 + (7 if i == 14 else 0)))
    with o.at((.35, -.42, .02), R(-90, 0, 24)): o.box('m', (0, 0, .4), (.13, .022, 1.5))
    with o.at((-.35, -.5, .035), R(-90, 0, -58)): o.box('m', (0, 0, .2), (.13, .022, 1.5))
@iz('Забор глухой, два столба', 384, **GW)
def picketb_end(o): picketb(o); ppost(o, 1.115, 1.62)
@iz('Столб забора, высокий', 128, **GW)
def picketb_post(o): ppost(o, 0, 1.62)
def hinge(o, z): o.box('rust', (.16, -.030, z), (.30, .008, .035)); o.cyl('rust', (0, -.03, z - .04), (0, -.03, z + .04), .012, 6)
@iz('Калитка из штакетника, открыта', 256, **W1)
def picket_gate(o):
    """петли в x = 0, полотно идёт вправо"""
    [rail_(o, .03, .98, z) for z in (.32, .92)]; o.box('mx', (.5, .031, .62), (1.02, .034, .07), R(0, -31, 0)); r = rnd(5); [pk(o, .07 + i * .1394, r.normal() * .012, .07) for i in range(7)]; [hinge(o, z) for z in (.32, .92)]; o.box('rust', (.93, -.03, .74), (.09, .012, .05))
def rail_(o, x0, x1, z, n=4): d = (x1 - x0) / n; [o.box('mx', (x0 + (i + .5) * d, .031, z), (d, .036, .075), open=('x' if i else '') + ('X' if i < n - 1 else '')) for i in range(n)]
@iz('Калитка дощатая, открыта', 256, **GW)
def picketb_gate(o):
    [rail_(o, .03, .98, z) for z in (.38, 1.30)]; o.box('mx', (.5, .031, .84), (1.18, .034, .08), R(0, -43, 0)); r = rnd(7)
    for i in range(7):
        with o.at((1.115 + .0 + .02, 0, 0)): bd(o, i, r.normal() * .012, r, .08)
    [hinge(o, z) for z in (.38, 1.30)]; o.cyl('rust', (.90, -.012, .86), (.90, -.05, .86), .035, 9)
if __name__ == '__main__':
    for n in sys.argv[1:] or ID:
        d = D[n]; o = Obj(n, d['tex'], d['ru'], mats=dict(d['mats']))
        try: d['f'](o); finish(o, spp=16)
        except Exception as e: import traceback; print('ОШИБКА', n, repr(e), traceback.extract_tb(e.__traceback__)[-1].lineno)
