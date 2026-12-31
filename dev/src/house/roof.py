"""Крыши по-настоящему: скат 1:2 (27°, как у шифера в деревне), волны объёмом, свес 7 точек (40 см), ветровая доска, конёк, козырёк, труба 40×40 см.
Модели OBJ. Размеры в точках блока; скат смотрит вверх на север (высокая сторона z = 0), v — путь от свеса: v = 16 - z."""
import os, sys, json, math, numpy as np
D_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D_ + '/../props/py')
from mesh import Mesh, box, tube, obj, euler, R
NS = 'stalhouse'; T_ = .55                                                        # толщина листа
def y_(v): return v / 2
def slab(m, x0, x1, v0, v1, up, mat, th=T_, amp=.42, y0=0., lap=.55, under='slate_under', wav=True):
    """кусок листа: x0…x1, v0…v1; низ листа приподнят на lap — нахлёст"""
    xs = sorted({x0, x1, *[a + .5 for a in range(math.floor(x0) - 1, math.ceil(x1) + 1) if x0 < a + .5 < x1]}) if wav else [x0, x1]; h = lambda x: (amp * math.cos(math.pi * (x - .5)) if wav else 0) + th
    P = np.zeros((len(xs), 2, 3)); U = np.zeros((len(xs), 2, 2))
    for i, x in enumerate(xs):
        for j, (v, l) in enumerate(((v0, lap), (v1, 0.))): P[i, j] = (x, y0 + y_(v) + h(x) + l, 16 - v); U[i, j] = (x / 16, (16 - v) / 16 + (.375 if up else 0))
    m.grid(P, U, mat, False, False)
    # торец нижнего края и подшивка снизу
    for a, b in zip(range(len(xs)), range(1, len(xs))): m.add([(xs[a], y0 + y_(v0) - .1, 16 - v0), (xs[b], y0 + y_(v0) - .1, 16 - v0), P[b, 0], P[a, 0]], [(xs[a] / 16, .1), (xs[b] / 16, .1), (xs[b] / 16, 0), (xs[a] / 16, 0)], mat)
    m.add([(x0, y0 + y_(v0) - .1, 16 - v0), (x0, y0 + y_(v1) - .1, 16 - v1), (x1, y0 + y_(v1) - .1, 16 - v1), (x1, y0 + y_(v0) - .1, 16 - v0)], [(x0 / 16, 1 - v0 / 16), (x0 / 16, 1 - v1 / 16), (x1 / 16, 1 - v1 / 16), (x1 / 16, 1 - v0 / 16)], under)
def plank(m, x0, x1, v0, v1, lo, hi, y0=0., mat='boards'):
    """доска вдоль ската между высотами lo…hi над ним"""
    q = lambda x, v, d: (x, y0 + y_(v) + d, 16 - v); L = (v1 - v0) / 16; uv = [(0, 0), (L, 0), (L, .2), (0, .2)]
    for x, fl in ((x0, 0), (x1, 1)): P = [q(x, v0, hi), q(x, v1, hi), q(x, v1, lo), q(x, v0, lo)]; m.add(P[::-1] if fl else P, uv[::-1] if fl else uv, mat)
    m.add([q(x0, v0, hi), q(x1, v0, hi), q(x1, v1, hi), q(x0, v1, hi)], [(0, 0), (.06, 0), (.06, L), (0, L)], mat); m.add([q(x0, v1, lo), q(x1, v1, lo), q(x1, v0, lo), q(x0, v0, lo)], [(0, 0), (.06, 0), (.06, L), (0, L)], mat)
    m.add([q(x0, v0, lo), q(x1, v0, lo), q(x1, v0, hi), q(x0, v0, hi)], [(.02, 0), (.02, max(.06, (x1 - x0) / 16)), (.10, max(.06, (x1 - x0) / 16)), (.10, 0)], mat); m.add([q(x1, v1, lo), q(x0, v1, lo), q(x0, v1, hi), q(x1, v1, hi)], [(0, .2), (.06, .2), (.06, 0), (0, 0)], mat)
def felt(m, x0, x1, v0, v1, y0):
    """рубероид под сдвинутым или сколотым листом: крыша не светится насквозь"""
    P = [(x0, y0 + y_(v0) - .12, 16 - v0), (x1, y0 + y_(v0) - .12, 16 - v0), (x1, y0 + y_(v1) - .12, 16 - v1), (x0, y0 + y_(v1) - .12, 16 - v1)]; U = [(x0 / 16, 1 - v0 / 16), (x1 / 16, 1 - v0 / 16), (x1 / 16, 1 - v1 / 16), (x0 / 16, 1 - v1 / 16)]; m.add(P, U, 'slate_under'); m.add(P[::-1], U[::-1], 'slate_under')
def bare():
    """крыша обвалилась: стропила, остатки обрешётки и конькового бруса"""
    out = {}
    for nm, up in (('low', 0), ('high', 1)):
        y0 = 8. * up
        for v, lat in enumerate(((3., 11.), (3.,), (11.,))): m = Mesh(); [plank(m, x - .9, x + .9, 0, 16, -2.6, -.5, y0) for x in (4., 12.)]; [plank(m, a, b, w, w + 1.8, -.5, .2, y0) for w in lat for a, b in ((0, 16) if v == 0 else (0, 9.5) if v == 1 else (6., 16),)]; out[f'{nm}_{v}'] = m
        for s, (w0, w1) in dict(l=(-1.2, 0.), r=(16., 17.2)).items():
            m = Mesh(); plank(m, w0, w1, 0, 16, -2.2, .7, y0); out[f'verge_{s}_{nm}'] = m; out[f'gable_{s}_{nm}'] = SRC_[f'gable_{s}_{nm}']; m = Mesh(); plank(m, w0, w1, 14.8, 16, -2.6, .4, y0); out[f'verge_{s}_ridge_{nm}'] = m
        m = Mesh(); plank(m, 0, 16, 14.6, 16, -3.4, -.6, y0); out[f'ridge_{nm}'] = m
    m = Mesh(); [plank(m, x - .8, x + .8, -6, 0, -2.4, -.5) for x in (4., 12.)]; out['eave'] = m
    for s, (a, b) in dict(l=(-1.2, 0.), r=(16., 17.2)).items(): m = Mesh(); plank(m, a, b, -7, 0, -2.2, .7); out[f'verge_{s}_eave'] = m; out[f'canopy_{s}'] = m
    m = Mesh(); m += out['low_0']; out['canopy'] = m.tr(None, (0, CAN, 0)); return out
SRC_ = {}
def parts(mat):
    out = {}
    for nm, up in (('low', 0), ('high', 1)):
        y0 = 8. * up; lap = .55 if not up else 0.
        m = Mesh(); slab(m, 0, 16, 0, 16, up, mat, y0=y0, lap=lap); out[nm + '_0'] = m
        m = Mesh(); slab(m, 0, 11.5, 0, 16, up, mat, y0=y0, lap=lap); slab(m, 11.5, 16, 6.5, 16, up, mat, y0=y0, lap=0.); [plank(m, 11.5, 16, v, v + 2, -.1, .5, y0) for v in (1.5, 5.)]; felt(m, 11.5, 16, 0, 6.6, y0); out[nm + '_1'] = m                                   # отколот угол
        m = Mesh(); slab(m, 0, 8, 0, 16, up, mat, y0=y0, lap=lap); slab(m, 8, 16, -2.2, 16, up, mat, y0=y0 + .35, lap=lap + .3); felt(m, 8, 16, 0, 16, y0); out[nm + '_2'] = m                                                        # лист сполз
        for s, (a, b, w0, w1) in dict(l=(-5., 0., -5.7, -4.7), r=(16., 21., 20.7, 21.7)).items():
            m = Mesh(); slab(m, a, b, 0, 16, up, mat, y0=y0, lap=lap); plank(m, w0, w1, 0, 16, -2.2, .7, y0); out[f'verge_{s}_{nm}'] = m
            m = Mesh(); x0, x1 = (0, 3) if s == 'l' else (13, 16); g = lambda v: y0 + y_(v) - .1                                # фронтон под скатом
            for x, fl in ((x0, 0), (x1, 1)):
                P = [(x, 0, 16), (x, g(0), 16), (x, g(16), 0), (x, 0, 0)]; U = [(0, 1), (0, 1 - g(0) / 16), (1, 1 - g(16) / 16), (1, 1)]; P, U = (P, U) if not fl else (P[::-1], U[::-1])
                m.add(P, U, 'boards') if g(0) > .2 else m.add([P[k] for k in ((0, 2, 3) if not fl else (0, 1, 3))], [U[k] for k in ((0, 2, 3) if not fl else (0, 1, 3))], 'boards')
            m.add([(x0, 0, 16), (x1, 0, 16), (x1, max(g(0), .05), 16), (x0, max(g(0), .05), 16)], [(0, 1), (.2, 1), (.2, .5), (0, .5)], 'boards'); m.add([(x1, 0, 0), (x0, 0, 0), (x0, g(16), 0), (x1, g(16), 0)], [(0, 1), (.2, 1), (.2, .5), (0, .5)], 'boards'); out[f'gable_{s}_{nm}'] = m
        m = Mesh(); top = y0 + 8 + .15; rx = [(3.4, -1.05), (1.2, .35), (0., .75)]                                                 # конёк: половина накладки
        def ridge(m, a, b):
            for (z0, h0), (z1, h1) in zip(rx, rx[1:]): m.add([(a, top + h0 + .55, z0), (b, top + h0 + .55, z0), (b, top + h1 + .55, z1), (a, top + h1 + .55, z1)], [(a / 16, .3), (b / 16, .3), (b / 16, .1), (a / 16, .1)], RID[mat])
            z0, h0 = rx[0]; m.add([(a, top + h0 + .1, z0), (b, top + h0 + .1, z0), (b, top + h0 + .55, z0), (a, top + h0 + .55, z0)], [(a / 16, .34), (b / 16, .34), (b / 16, .3), (a / 16, .3)], RID[mat])
        ridge(m, 0, 16); out[f'ridge_{nm}'] = m
        for s, (a, b) in dict(l=(-5.9, 0.), r=(16., 21.9)).items():
            m = Mesh(); ridge(m, a, b); x = a if s == 'l' else b; P = [(x, top - 1.6, 0), (x, top - 1.6, 3.4), (x, top - .5, 3.4), (x, top + 1.3, 0)]; m.add(P if s == 'l' else P[::-1], [(0, 1), (.2, 1), (.2, .9), (0, .8)], 'boards'); out[f'verge_{s}_ridge_{nm}'] = m
    # свес с концами стропил
    m = Mesh(); slab(m, 0, 16, -7, 0, 1, mat, lap=.55); [plank(m, x - .8, x + .8, -6, 0, -2.0, -.1) for x in (4., 12.)]; plank(m, 0, 16, -7, -6, -1.4, -.1); wall_ = [(0, -.2, 15.4), (16, -.2, 15.4), (16, 1.6, 15.4), (0, 1.6, 15.4)]; [m.add(wall_[::k], [(0, .12), (1, .12), (1, 0), (0, 0)][::k], 'boards') for k in (1, -1)]; out['eave'] = m      # доска по верху стены: под свесом не светит
    for s, (a, b, w0, w1) in dict(l=(-5., 0., -5.7, -4.7), r=(16., 21., 20.7, 21.7)).items(): m = Mesh(); slab(m, a, b, -7, 0, 1, mat, lap=.55); plank(m, w0, w1, -7.4, 0, -2.2, .7); plank(m, min(a, b), max(a, b), -7, -6, -1.4, -.1); out[f'verge_{s}_eave'] = m
    # козырёк над дверью: тот же скат, приподнят на 28 см — не задевает голову, но ещё под свесом крыши
    m = Mesh(); m += out['low_0']; m += out['eave']; out['canopy'] = m.tr(None, (0, CAN, 0))
    for s in 'lr': m = Mesh(); m += out[f'verge_{s}_low']; m += out[f'verge_{s}_eave']; out[f'canopy_{s}'] = m.tr(None, (0, CAN, 0))
    return out
CAN = 5.
RID = dict(slate='slate', tin='tin', tin_red='tin_red')
def struts():
    m = Mesh()
    for x in (1.2, 14.8): m += box(1.3, 9.5, 1.3, 'boards', .1, 1).tr(None, (x, -4.6, .9)); m += box(1.2, 13.5, 1.2, 'boards', .1, 2).tr(euler(52, 0, 0), (x, -3.6, 5.6)); m += box(1.2, 1.2, 14, 'boards', .1, 3).tr(R('x', 26.6), (x, 2.9, 9.0))
    return m.tr(None, (0, CAN, 0))
def pipe(top=False, h=16.):
    m = Mesh(); w = 7.2; a = (16 - w) / 2
    def sh(m, a, b, y0, y1):
        for M in (0, 90, 180, 270):
            q = Mesh(); q.add([(a, y0, b), (b, y0, b), (b, y1, b), (a, y1, b)], [(a / 16, 1 - y0 / 16), (b / 16, 1 - y0 / 16), (b / 16, 1 - y1 / 16), (a / 16, 1 - y1 / 16)], 'brick_red'); q.tr(None, (-8, 0, -8)).tr(R('y', M), (8, 0, 8)); m += q
    if not top: sh(m, a, 16 - a, 0, h); return m
    sh(m, a, 16 - a, 0, 11); c = a - .9
    for y0, y1 in ((9, 11.2),): sh(m, c, 16 - c, y0, y1)
    [m.add([(p, y, p2) for p, p2 in ((c, 16 - c), (16 - c, 16 - c), (16 - c, c), (c, c))][::k], [(0, .5), (.5, .5), (.5, 0), (0, 0)], 'brick_red') for y, k in ((11.2, 1), (9, -1))]
    m.add([(p, 11.25, q) for p, q in ((6, 10), (10, 10), (10, 6), (6, 6))], [(0, 0), (.1, 0), (.1, .1), (0, .1)], 'slate_under')                      # дымоход и жестяной колпак на ножках
    [m.__iadd__(box(.35, 3.4, .35, 'tin', .05, 1).tr(None, (x, 12.7, z))) for x in (5, 11) for z in (5, 11)]; t = 14.2; e = [(4, t, 4), (12, t, 4), (12, t, 12), (4, t, 12)]; k = (8, t + 2.4, 8)
    for i in range(4): p, q = e[i], e[(i + 1) % 4]; m.add([q, p, k], [(0, .3), (.4, .3), (.2, 0)], 'tin'); m.add([p, q, k], [(0, .3), (.4, .3), (.2, 0)], 'tin')
    return m
def shade(m, sheet=('slate', 'tin', 'tin_red')):
    """свет: по направлению грани и впадинам волн"""
    C = []
    for P, Nn, U, mt in m.f:
        n = Nn / (np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-9); c = .56 + .44 * np.clip(n[:, 1], 0, 1) + .16 * np.abs(n[:, 2]) * (n[:, 1] < .5) + .04 * np.abs(n[:, 0]); c = np.where(n[:, 1] < -.3, .55, c)
        if mt in sheet and (n[:, 1] > .5).all(): c = c * (.90 + .10 * np.cos(np.pi * (P[:, 0] - .5)))
        C.append(np.clip(c, 0, 1))
    return C
def write(A, W, lang, T):
    os.makedirs(f'{A}/models/obj', exist_ok=True); open(f'{A}/models/obj/h.mtl', 'w').write(''.join(f'newmtl {m}\nmap_Kd {NS}:block/{m}\n' for m in ('slate', 'tin', 'tin_red', 'slate_under', 'boards', 'brick_red'))); n = 0
    def mdl(id, m, part, disp=None):
        q = obj(m, shade(m), f'{A}/models/obj/{id}.obj', 'h.mtl'); j = {'loader': 'forge:obj', 'model': f'{NS}:models/obj/{id}.obj', 'automatic_culling': False, 'shade_quads': False, 'emissive_ambient': False, 'ambientocclusion': False, 'render_type': 'minecraft:cutout_mipped', 'textures': {'particle': T(part)}}
        if disp: j['display'] = disp; j['gui_light'] = 'side'
        W(f'models/block/{id}.json', j); return q
    DSP = {'gui': {'rotation': [30, 225, 0], 'translation': [0, 0, 0], 'scale': [.55] * 3}, 'fixed': {'rotation': [0, 180, 0], 'scale': [.5] * 3}, 'ground': {'translation': [0, 2, 0], 'scale': [.3] * 3}, 'thirdperson_righthand': {'rotation': [75, 45, 0], 'translation': [0, 2.5, 0], 'scale': [.36] * 3}, 'firstperson_righthand': {'rotation': [0, 45, 0], 'scale': [.38] * 3}}
    ROT = {'north': 0, 'east': 90, 'south': 180, 'west': 270}; LO, HI = 'eave|low|ridge_low', 'high|ridge_high'
    n += mdl('chimney', pipe(), 'brick_red', DSP) + mdl('chimney_top', pipe(True), 'brick_red') + mdl('canopy_struts', struts(), 'boards')
    W('blockstates/chimney.json', {'multipart': [{'when': {'top': 'false'}, 'apply': {'model': f'{NS}:block/chimney'}}, {'when': {'top': 'true'}, 'apply': {'model': f'{NS}:block/chimney_top'}}, {'when': {'ceil': 'true'}, 'apply': {'model': f'{NS}:block/ceil_part'}}]}); W('models/item/chimney.json', {'parent': f'{NS}:block/chimney'}); lang[f'block.{NS}.chimney'] = 'Труба печная, кирпич'
    for mat, tx, nm in (('slate', 'slate', 'шифер'), ('tin', 'tin', 'жесть'), ('red', 'tin_red', 'красная жесть'), ('bare', 'boards', 'стропила без кровли')):
        id = f'roof_{mat}_low'; Q = parts(tx) if mat != 'bare' else bare(); mat == 'slate' and SRC_.update(Q); [mdl(f'{id}_{k}', m, tx, DSP if k == 'low_0' else None) for k, m in Q.items()]; mp = []
        for f, y in ROT.items():
            r = {'y': y} if y else {}; add = lambda k, **c: mp.append({'when': {'facing': f, **c}, 'apply': {'model': f'{NS}:block/{id}_{k}', **r}})
            for h, rows in (('low', LO), ('high', HI)):
                mp.append({'when': {'facing': f, 'row': rows}, 'apply': [{'model': f'{NS}:block/{id}_{h}_{v}', 'weight': w, **r} for v, w in ((0, 14), (1, 1), (2, 2))]})
                for s, e in (('l', '1|3'), ('r', '2|3')): add(f'verge_{s}_{h}', row=rows, end=e); add(f'gable_{s}_{h}', row=rows, end=e); add(f'verge_{s}_ridge_{h}', row='ridge_' + h, end=e)
                add(f'ridge_{h}', row='ridge_' + h)
            add('eave', row='eave'); [add(f'verge_{s}_eave', row='eave', end=e) for s, e in (('l', '1|3'), ('r', '2|3'))]; add('canopy', row='canopy'); [add(f'canopy_{s}', row='canopy', end=e) for s, e in (('l', '1|3'), ('r', '2|3'))]; mp.append({'when': {'facing': f, 'row': 'canopy'}, 'apply': {'model': f'{NS}:block/canopy_struts', **r}})
        mp.append({'when': {'pipe': 'true'}, 'apply': {'model': f'{NS}:block/chimney'}}); W(f'blockstates/{id}.json', {'multipart': mp}); W(f'models/item/{id}.json', {'parent': f'{NS}:block/{id}_low_0'}); lang[f'block.{NS}.{id}'] = f'Крыша пологая: {nm}'
    return n
