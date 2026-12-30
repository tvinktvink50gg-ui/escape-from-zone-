"""Доска объявлений (блок stalraid:board): доски, жесть, нитки и лампа — мастерская decor/bk.py, бумаги — отдельными гранями с чёткой картинкой (papers.py). Итог — models/block/board.obj.
python3 papers.py && python3 board.py"""
import sys, os, json, math, struct
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/../../decor'); os.environ.setdefault('DOUT', '/tmp/board_out')
from props import *; import bk, numpy as np, cv2
T = json.load(open(HERE + '/sheets.json')); r = rnd(4); FRONT = -.052                     # лицо щита; бумаги — перед ним
# бумага: имя, центр x, z, ширина, поворот°, загнутые углы (0 левый нижний, 1 правый нижний, 2 правый верхний, 3 левый верхний), слой, булавки
PAP = [('zona', -.03, .93, .70, -.8, (1,), 0, 'rr'), ('quarry', -.17, .40, .45, 2.2, (0,), 1, 'yb'), ('lager', .205, .355, .315, -3.5, (1, 2), 2, 'r'),
       ('t1', -.845, 1.075, .255, 1.5, (1,), 0, 'r'), ('t2', -.555, 1.06, .255, -2.2, (0, 1), 0, 'r'), ('t4', -.85, .70, .255, -1.4, (1,), 0, 'b'), ('t3', -.565, .685, .255, 2.6, (0,), 0, 'n'), ('n1', -.83, .345, .27, -3, (1,), 0, 'g'), ('ph1', -.54, .33, .20, 5, (), 1, 't'),
       ('wanted', .56, 1.055, .27, 1.6, (0, 1), 0, 'nn'), ('order', .86, 1.07, .25, -1.2, (0,), 0, 'yy'), ('flyer', .55, .70, .25, -1.8, (), 0, 'r'), ('n2', .86, .725, .235, 3, (0,), 0, 'b'), ('news', .55, .345, .25, 2.4, (1,), 0, 'n'), ('draw', .85, .45, .25, -3.2, (0,), 1, 'yg'), ('ph2', .735, .27, .175, -7, (), 2, 't'), ('n3', .90, .235, .20, 4, (1,), 1, 'r'), ('n4', -.38, 1.235, .19, 4, (0,), 2, 'g'), ('ph3', .385, .60, .165, 6, (), 2, 't')]
def place(p):
    n, x, z, w, a, curl, lay, pin = p; _, u, v, U, Vv = T[n]; h = w * Vv / U; return n, V(x, FRONT - .003 - .0045 * lay, z), w, h, R(0, -a, 0), curl, pin
MATS.update(plank=wood('6d5a43', 0), beam=wood('57442f', 0), post=wood('57442f', 2), signw=wood('8a7a5c', 0, 0, pnt='4a5344', wear=.42), thread=flat('8c1f18', .2, 60, .1, .1), pr=flat('a3241b', .1, 20, .1, .6), py=flat('c29a2b', .1, 20, .1, .6), pb=flat('2b4f8c', .1, 20, .1, .6), pg=flat('3f7a3a', .1, 20, .1, .6), tape=flat('b9a878', .12, 14, .3, .2), bulb=flat('ffe2a0', 0, 5, 0, 0), dummy=flat('b8aa84', .05, 20, 0, 0), shade=paint('3f5a4c', .6, .6), rope=flat('9a835c', .3, 60, .3, .1), postb=paint('35506a', .55, .6))
def board(o):
    W, H = 2.16, 1.52
    for s in (-1, 1): o.box('post', (s * (W / 2 - .05), -.03, .76), (.10, .06, 1.52), bev=.008); [o.box('dark', (s * (W / 2 - .05), -.062, z), (.112, .005, .085)) for z in (.12, 1.36)]; screw(o, [(s * (W / 2 - .05) + a * .035, -.065, z + b * .022) for z in (.12, 1.36) for a in (-1, 1) for b in (-1, 1)], .007)
    z = .13; hs = [.142, .155, .148, .16, .138, .152, .15, .147]; k = 1.23 / sum(hs)
    for i, h in enumerate(hs):                                              # щит из старых досок, одна надтреснута
        h *= k
        with o.at((r.normal() * .004, 0, z + h / 2), R(0, r.normal() * .25, 0)): o.box('plank', (0, -.036 + r.normal() * .0015, 0), (1.99, .028, h - .006), bev=.004); [screw(o, [(x, -.0505, q)], .0055, m='rust') for x in (-.95, -.33 + r.normal() * .01, .33 + r.normal() * .01, .95) for q in (-h * .27, h * .27)]
        z += h
    o.box('dark', (0, -.012, .745), (1.96, .012, 1.22)); o.box('beam', (0, -.04, .065), (2.10, .075, .105), bev=.008); o.box('beam', (0, -.04, 1.42), (2.10, .075, .11), bev=.008); o.box('beam', (0, -.075, .124), (1.96, .06, .014), bev=.003)
    with o.at((0, 0, 1.485), R(0, .7, 0)):                                  # вывеска на двух болтах
        o.box('signw', (0, -.088, 0), (1.20, .02, .185), bev=.004); screw(o, [(-.56, -.098, 0), (.56, -.098, 0)], .013)
    for x, t, w in ((-.70, 'ЗАДАНИЯ', .155), (.70, 'ОБЪЯВЛЕНИЯ', .20)):       # жестяные таблички
        with o.at((x, 0, 1.302), R(0, -1.1 if x < 0 else .8, 0)): o.box('redp' if x < 0 else 'postb', (0, -.055, 0), (w * 2 + .06, .004, .075)); screw(o, [(-w - .015, -.057, 0), (w + .015, -.057, 0)], .006)
    pins = {}
    for q in PAP:
        n, c, w, h, M, curl, pin = place(q); y = c[1]
        with o.at(tuple(c), M):
            o.box('dummy', (0, .0008, 0), (w, .0012, h)); P = [(0, h / 2 - .016)] if len(pin) == 1 else [(-w / 2 + .02, h / 2 - .016), (w / 2 - .02, h / 2 - .016)]
            if pin == 't': [o.box('tape', (sx * w * .44, -.0022, h * .47), (.055, .0012, .02), R(0, sx * 38, 0)) for sx in (-1, 1)]; continue
            for (px, pz), m in zip(P, pin):
                if m == 'n': o.cyl('rust', (px, .004, pz), (px, -.007, pz), .0065, 7)
                else: o.lathe('p' + m, (px, 0, pz), (0, -1, 0), [(0, .009), (.003, .0095), (.005, .0055), (.013, .005), (.016, .0085), (.021, .0075), (.023, 0)], 9, caps=False)
        pins[n] = c + M @ V(P[0][0], -.012, P[0][1])
    def onmap(n, fx, fy): q = [p for p in PAP if p[0] == n][0]; _, c, w, h, M, _, _ = place(q); return c + M @ V((fx - .5) * w, -.012, (.5 - fy) * h)
    def string(a, b, sag):                                                  # красная нитка от места на карте к заданию
        P = [a + (b - a) * t + V(0, -.004 - .006 * math.sin(math.pi * t), -sag * 4 * t * (1 - t)) for t in np.linspace(0, 1, 9)]; o.tube('thread', P, .0022, 4); o.lathe('pr', tuple(a + V(0, .008, 0)), (0, -1, 0), [(0, .007), (.004, .0075), (.012, .0045), (.016, .007), (.020, 0)], 8, caps=False)
    string(onmap('zona', .30, .25), pins['t2'], .035); string(onmap('zona', .755, .35), pins['t3'], .05); string(onmap('zona', .76, .73), pins['t4'], .09); string(onmap('quarry', .48, .35), pins['t1'], .13); string(onmap('lager', .46, .45), pins['n1'] + V(.0, 0, 0), .05)
    # нож в «разыскивается»
    with o.at((.655, FRONT - .006, .985), R(-24, 0, -20)): o.add('chrome', [(-.012, 0, 0), (0, -.0025, 0), (.012, 0, 0), (0, .0025, 0), (-.012, -.085, 0), (0, -.085, .003), (.012, -.085, 0), (0, -.085, -.003)], [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]); o.box('steel', (0, -.089, 0), (.05, .008, .014), bev=.002); o.lathe('dark', (0, -.092, 0), (0, -1, 0), [(0, .010), (.02, .013), (.05, .011), (.08, .0135), (.095, .012), (.097, 0)], 10)
    # жетоны на гвозде
    o.cyl('rust', (.415, -.045, .895), (.415, -.075, .90), .004, 6); a = np.linspace(0, 1, 13); o.tube('steel', [V(.415 + .03 * math.sin(math.pi * 2 * t), -.066, .898 - .13 * math.sin(math.pi * t)) for t in a], .0017, 4)
    for dx, an, y in ((-.004, 8, -.064), (.008, -12, -.0675)):
        with o.at((.415 + dx, y, .752), R(0, an, 0)): o.prism('alu', [(.017 * math.copysign(abs(math.cos(t)) ** .6, math.cos(t)), .027 * math.copysign(abs(math.sin(t)) ** .8, math.sin(t))) for t in np.arange(16) * math.pi / 8], 1, -.001, .001)
    # карандаш на верёвке
    o.cyl('rust', (-.40, -.045, .60), (-.40, -.07, .603), .004, 6); o.tube('rope', [V(-.40 + .018 * math.sin(t * 5), -.062, .60 - .30 * t) for t in np.linspace(0, 1, 9)], .0028, 5)
    with o.at((-.396, -.061, .30), R(0, 7, 0)): o.cyl('py', (0, 0, 0), (0, 0, -.12), .0052, 6); o.cyl('plank', (0, 0, -.12), (0, 0, -.137), .0052, 6, r2=.0012); o.cyl('pr', (0, 0, .012), (0, 0, 0), .0054, 6)
    # лампа на гнутой трубе над вывеской
    o.lathe('dark', (0, -.05, 1.44), (0, -1, 0), [(0, .035), (.012, .035), (.016, .012)], 12); o.tube('dark', [V(0, y, zz) for y, zz in ((-.02, 1.545), (-.05, 1.60), (-.13, 1.72), (-.22, 1.765), (-.29, 1.75), (-.31, 1.715))], .011, 8)
    with o.at((0, -.312, 1.712), R(-16, 0, 0)): o.lathe('shade', (0, 0, 0), (0, 0, -1), [(-.012, .018), (0, .03), (.02, .034), (.045, .075), (.075, .125), (.082, .128)], 20, caps=False, sm=50); o.lathe('whitep', (0, 0, 0), (0, 0, -1), [(.0815, .127), (.076, .121), (.047, .072), (.024, .03)], 20, caps=False, sm=50); o.lathe('bulb', (0, 0, -.022), (0, 0, -1), [(0, .012), (.012, .014), (.03, .026), (.045, .027), (.058, .018), (.063, 0)], 12, caps=False, sm=60)
# таблички с чёткими надписями: имя, центр, ширина, высота, поворот как у самих досок
SIGNS = [('sign', V(0, -.0988, 1.485), 1.196, .1815, R(0, .7, 0)), ('pl1', V(-.70, -.0576, 1.302), .368, .0735, R(0, -1.1, 0)), ('pl2', V(.70, -.0576, 1.302), .458, .0735, R(0, .8, 0))]
S, ZC = 1.12, .78                                                                  # блоков в метре; середина доски — середина блока
def game(P): return np.stack([.5 - P[..., 0] * S, .5 + (P[..., 2] - ZC) * S, 1 + P[..., 1] * S], -1)          # лицом на север, спиной к z = 1
def turn(N): return np.stack([-N[..., 0], N[..., 2], N[..., 1]], -1)
def sheet(p):
    """бумага сеткой, углы загнуты к зрителю; обе стороны"""
    n, c, w, h, M, curl, _ = place(p); nm, u0, v0, U, Vv = T[n]; nx, nz = 6, 7; X, Z = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, nz)); Y = -.0012 - .0035 * np.sin(X * math.pi) * (.5 + .5 * np.sin(Z * 5 + c[0] * 9)) * (1 - Z)
    for k in curl: a, b = ((1 - X), (1 - Z)) if k == 0 else (X, 1 - Z) if k == 1 else (X, Z) if k == 2 else (1 - X, Z); t = np.clip((a * 1. + b * h / w) - (1 + h / w) + .42, 0, 1) / .42; Y = Y - .034 * t ** 2 * (w / .25)
    P = np.stack([(X - .5) * w, Y, (Z - .5) * h], -1) @ M.T + c; uv = np.stack([u0 + X * U, v0 + (1 - Z) * Vv], -1); gx = np.gradient(P, axis=1); gz = np.gradient(P, axis=0); N = np.cross(gx, gz); N /= np.linalg.norm(N, axis=-1, keepdims=True); N = np.where(N[..., 1:2] > 0, -N, N); F = [((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)) for j in range(nz - 1) for i in range(nx - 1)]
    return nm, P, uv, N, F
def export(VV, NN, UU):
    keep = np.ones(len(VV), bool)
    for p in PAP: _, c, w, h, M, _, _ = place(p); L = (VV - c) @ M; keep &= ~((abs(L[..., 1] - .0008) < .0009) & (abs(L[..., 0]) < w / 2 + .001) & (abs(L[..., 2]) < h / 2 + .001)).all(1)
    VV, NN, UU = VV[keep], NN[keep], UU[keep]; o = ['mtllib board.mtl']; n = 0; f = lambda a: ' '.join(f'{x:.5f}' for x in a)
    def quad(P, U, N): nonlocal n; o.extend('v ' + f(q) for q in P); o.extend('vt ' + f(q) for q in U); o.extend('vn ' + f(q) for q in N); o.append('f ' + ' '.join(f'{n + i + 1}/{n + i + 1}/{n + i + 1}' for i in range(len(P)))); n += len(P)
    o.append('usemtl wood'); G, H = game(VV), turn(NN); [quad(G[i], UU[i], H[i]) for i in range(len(G))]
    for nm in ('pa', 'pb'):
        o.append('usemtl ' + nm)
        for p in PAP:
            m, P, uv, N, F = sheet(p)
            if m != nm: continue
            G, H = game(P), turn(N)
            for q in F: I = tuple(zip(*q)); quad(G[I], uv[I], H[I]); quad(G[I][::-1], uv[I][::-1], -H[I][::-1])
        for n_, c, w, h, M in SIGNS if nm == 'pb' else (): _, u, v, U, Q = T[n_]; P = V([-w / 2, 0, -h / 2], [w / 2, 0, -h / 2], [w / 2, 0, h / 2], [-w / 2, 0, h / 2]) @ M.T + c; quad(game(P), A([(u, v + Q), (u + U, v + Q), (u + U, v), (u, v)]), turn(np.tile(M @ V(0, -1, 0), (4, 1))))
    A_ = HERE + '/../res/assets/stalraid/'; open(A_ + 'models/block/board.obj', 'w').write('\n'.join(o) + '\n'); open(A_ + 'models/block/board.mtl', 'w').write(''.join(f'newmtl {m}\nmap_Kd #{m}\n' for m in ('wood', 'pa', 'pb'))); print('граней', len(VV), '+ бумаги')
    from PIL import Image; Image.open('/tmp/board_out/board.jpg').save(A_ + 'textures/block/board_wood.png', optimize=True)
    d = dict(loader='forge:obj', model='stalraid:models/block/board.obj', automatic_culling=False, shade_quads=True, flip_v=False, emissive_ambient=False, render_type='minecraft:cutout_mipped', ambientocclusion=False, textures=dict(wood='stalraid:block/board_wood', pa='stalraid:block/board_pa', pb='stalraid:block/board_pb', particle='stalraid:block/board_side'), display=dict(gui=dict(rotation=[8, 200, 0], translation=[0, 0, 0], scale=[.38] * 3), ground=dict(translation=[0, 3, 0], scale=[.25] * 3), fixed=dict(rotation=[0, 0, 0], scale=[.4] * 3), thirdperson_righthand=dict(rotation=[10, 180, 0], translation=[0, 3, 0], scale=[.22] * 3), firstperson_righthand=dict(rotation=[0, 200, 0], translation=[0, 3, 0], scale=[.13] * 3))); json.dump(d, open(A_ + 'models/block/board.json', 'w'), indent=1)
if __name__ == '__main__':
    o = bk.Obj('board', 1024, ''); board(o); VV, NN, UU, _ = bk.finish(o, spp=16, hide=False); export(VV, NN, UU)
