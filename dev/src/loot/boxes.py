"""Ящики для обыска: python3 boxes.py [ид,ид] → модели частей (OBJ), текстура, assets/stalloot/boxes/<ид>.json — как части двигаются.
Часть: pivot (м), open — поворот {axis, deg} и сдвиг {move} при открытии, from/to — доля анимации, empty — то же для пустого; show: always | full (видна, пока не вычистили) | empty; sway — качается при обыске."""
import sys, os, json; from kit import *; from items import *; from items import R
BOX = {}
def box(id, name, w, h, d, res=384, **kw):
    def g(f): BOX[id] = dict(name=name, dim=(w, h, d), f=f, res=res, kw=kw); return f
    return g
# начало координат — середина низа блока, перед — в сторону +z; сантиметры
def jacket(m, T, C, L=62, seed=1, hood=False, zipc=STL):
    r = np.random.default_rng(seed); n = 28; a = np.arange(n) * 2 * np.pi / n; S = []
    for y in np.linspace(0, 1, 13):                    # 0 — низ, 1 — плечи
        w = np.interp(y, [0, .15, .6, .88, 1], [15.5, 15, 14.4, 15, 8]); d = np.interp(y, [0, .2, .7, .9, 1], [6.4, 5.6, 5.8, 5.2, 3.2]); f = 1 + (.10 * (1 - y) + .03) * np.sin(a * 5 + seed + y * 3) + .04 * np.sin(a * 9 + y * 11 + seed * 2); S.append(np.c_[np.cos(a) * w * f, np.full(n, -L + y * (L - 3)) + .8 * np.sin(a * 3 + seed) * (1 - y), np.sin(a) * d * f])
    m.loft(S, C, T)
    for s in (1, -1): t = np.linspace(0, 1, 12); m.tube(np.c_[s * (11 + 6.4 * np.sin(t * 1.35)), -7 - (L * .84) * t, 1.2 + 2.2 * t + .5 * np.sin(t * 9 + seed)], np.interp(t, [0, .2, .9, 1], [4.4, 4.7, 3.5, 3.7]) * (1 + .05 * np.sin(np.arange(12) * 2.4 + seed)), C, 12, T); m.box((s * 14.3 - 2.6, -L * .97, 1), (s * 14.3 + 2.6, -L * .90, 6.2), BLK, .8, T)
    m.torus((0, -2.6, .4), 5.4, 1.7, C, 18, 8, T, 1, .75); m.box((-.35, -L + 3, 5.4), (.35, -5, 6.9), zipc, .1, T); [m.box((s * 8 - 4, -L * .72, 5), (s * 8 + 4, -L * .5, 7.4), C, .7, T) for s in (1, -1)]; [m.box((s * 8 - 4.2, -L * .53, 5.4), (s * 8 + 4.2, -L * .48, 7.9), C, .4, T) for s in (1, -1)]
    if hood: m.blob((0, -8, -5.5), 9, 8, 4.4, C, 16, 10, .08, .3, seed, T)
KH = mat((92, 90, 62), mid=.28, gr=.14, ec=(120, 116, 88), dirt=.3); NV = mat((42, 48, 62), mid=.26, gr=.12, ec=(78, 82, 92), dirt=.3); CAM = mat((98, 98, 68), mid=.2, gr=.12, camo=[((58, 66, 42), .5), ((92, 66, 42), .62), ((36, 36, 30), .68)], dirt=.3)
@box('coat_rack', 'Вешалка с куртками', 1, 1, .4, 512, kind='wall', slots=8, cat='pockets', sound='cloth')
def _(m, A):
    m.box((-48, 86, -50), (48, 97, -47.4), WOOD, .5); X = (-29, 1, 31)
    for x in X: m.box((x - 1.4, 87, -47.6), (x + 1.4, 95.5, -46.6), DST, .2); m.tube([(x, 93, -46.6), (x, 93.4, -42), (x, 95.6, -40.2)], .75, DST, 8); m.tube([(x, 89, -46.6), (x, 87.6, -43.4), (x, 89.6, -41.6)], .65, DST, 8)
    for i, (x, C, L, h) in enumerate(zip(X, (KH, NV, CAM), (66, 61, 70), (True, False, True))):
        m.use(f'coat{i}'); jacket(m, seq(rot(1, (4, -5, 2)[i]), mv(x, 88.5, -40.5)), C, L, i + 2, h); A[f'coat{i}'] = dict(pivot=(x, 93, -42), sway=1., phase=i * 1.7, show='full', empty=dict(axis='z', deg=(-70, 38, 80)[i], move=(0, -62, 14)))
    m.use('hanger'); m.tube([(31 + dx, 88 + dy, -41) for dx, dy in ((0, 4), (1.4, 2.6), (0, 1), (0, -1), (-13, -6), (-13.6, -8), (13.6, -8), (13, -6), (0, -1))], .45, WOOD, 7); A['hanger'] = dict(show='empty', pivot=(31, 92, -41), sway=.6)
    m.use('heap'); T = seq(lambda V: np.c_[V[:, 0] * 1.25, np.clip((V[:, 2] + 7) * .55, .1, 9) + 1.2 * np.sin(V[:, 0] * .32) * np.cos(V[:, 1] * .23) + 1, (V[:, 1] + 33) * .72], mv(-6, 0, -14)); jacket(m, T, NV, 61, 9); jacket(m, seq(lambda V: np.c_[V[:, 0] * 1.1, np.clip((V[:, 2] + 7) * .5, .1, 7) + 1.1 * np.sin(V[:, 0] * .3 + 1) * np.cos(V[:, 1] * .2) + 5, (V[:, 1] + 33) * .6], rot(1, 58), mv(16, 0, -20)), KH, 62, 5); A['heap'] = dict(show='empty', pivot=(0, 0, -16), pop=1)
@box('duffel', 'Спортивная сумка', 1, .5, .6, 384, kind='floor', slots=12, cat='bag', sound='zip')
def _(m, A):
    C = mat((44, 56, 78), mid=.24, gr=.12, ec=(84, 94, 112), dirt=.35); n = 26; a = np.arange(n) * 2 * np.pi / n
    prof = lambda x, k=1: np.c_[np.full(n, x), np.clip(15 + np.sin(a) * 15 * k * (1 + .03 * np.sin(x * .4 + a * 3)), .1, None), np.cos(a) * 16.5 * (1 + .03 * np.sin(x * .5 + a * 4))]
    X = np.r_[-39, -37, np.linspace(-33, 33, 11), 37, 39]; K = np.interp(np.abs(X), [33, 37, 39], [1, .93, .7]); m.use('body'); lim = 24.5; m.loft([np.minimum(prof(x, k), [99, lim, 99]) for x, k in zip(X, K)][::-1], C); [m.tube(np.c_[np.full(25, x), 15 + np.sin(b) * 15.6, np.cos(b) * 17.1], .9, BLK, 7, flat=1.6) for x in (-17, 17) for b in [np.linspace(-1.35, .62, 25)]]; [m.tube(np.c_[np.full(25, x), 15 + np.sin(b) * 15.6, -np.cos(b) * 17.1], .9, BLK, 7, flat=1.6) for x in (-17, 17) for b in [np.linspace(-1.35, .62, 25)]]
    m.box((-36, 24.2, -9), (36, 24.7, 9), mat((22, 24, 28)), .05); m.box((-39.4, 8, -9), (-38.4, 20, 9), BLK, .5); m.box((8, 5, 16), (30, 19, 18.4), C, 1.2); m.box((9, 17.6, 17.6), (29, 18.6, 19), STL, .2); A['body'] = dict(pivot=(0, 0, 0), sway=.25, squash=.52)
    for s, nm in ((1, 'flapf'), (-1, 'flapb')):
        m.use(nm); b = np.linspace(.62, np.pi / 2 - .02, 8); V = []; F = []
        for x in np.linspace(-36.5, 36.5, 15): V += [(x, 15 + np.sin(t) * 15.3 * np.interp(abs(x), [30, 37], [1, .95]), s * np.cos(t) * 16.8) for t in b] + [(x, 14.4 + np.sin(t) * 15 * np.interp(abs(x), [30, 37], [1, .95]), s * np.cos(t) * 16.1) for t in b]
        for i in range(14):
            for j in range(7): q = (i * 16 + j, i * 16 + j + 1, (i + 1) * 16 + j + 1, (i + 1) * 16 + j); F.append(q if s > 0 else q[::-1]); q = tuple(k + 8 for k in q); F.append(q[::-1] if s > 0 else q)
            q = (i * 16 + 7, i * 16 + 15, (i + 1) * 16 + 15, (i + 1) * 16 + 7); F.append(q if s > 0 else q[::-1])
        m.add(V, F, C); m.box((-36, 29.6, s * .1), (36, 30.4, s * .9), STL, .1); A[nm] = dict(pivot=(0, 24, s * 13.6), open=dict(axis='x', deg=s * 128), empty=dict(move=(0, -11.5, s * 1.5)), sway=.3)
    m.use('strap'); m.tube([(-17, 26, 12), (-17, 33, 10), (-8, 38, 8), (8, 38, 8), (17, 33, 10), (17, 26, 12)], 1.1, BLK, 8, flat=1.6); A['strap'] = dict(pivot=(0, 25, 12), open=dict(axis='x', deg=108), empty=dict(move=(0, -11.5, 3))); m.use('stuff'); r = np.random.default_rng(4); [m.blob((r.uniform(-26, 26), 20.6 + r.uniform(-1, 1.4), r.uniform(-5, 5)), r.uniform(5, 9), 3.2, r.uniform(4, 6), (KH, NV, WHT, RED, CAM)[i % 5], 12, 8, .18, .3, i) for i in range(11)]; A['stuff'] = dict(show='full', pivot=(0, 0, 0))
@box('cabinet', 'Картотека', .8, 1, .8, 512, kind='floor', slots=12, cat='office', sound='drawer')
def _(m, A):
    C = mat((108, 114, 104), rust=.2, ec=(158, 160, 150), metal=.12); m.box((-38, 0, -42), (38, 3, 36), DST, .4); [m.box(p, q, C, .5) for p, q in (((-40, 2, -44), (-37.4, 98, 38)), ((37.4, 2, -44), (40, 98, 38)), ((-40, 96, -44), (40, 99, 38)), ((-40, 2, -44), (40, 98, -42)))]; [m.box((-38, y, -42), (38, y + 1.4, 36), C, .2) for y in (2.6, 33.8, 64.8)]; m.box((-37.5, 4, -41.9), (37.5, 96, -41), mat((40, 42, 38)), .1)
    for i, y in enumerate((4.4, 35.6, 66.6)):
        m.use(f'drawer{i}'); m.box((-36.8, y, 35), (36.8, y + 28.6, 39), C, .7); [m.box(p, q, C, .2) for p, q in (((-34, y + 1, -38), (-33, y + 20, 36)), ((33, y + 1, -38), (34, y + 20, 36)), ((-34, y + 1, -38), (34, y + 2, 36)), ((-34, y + 1, -38), (34, y + 20, -37)))]; m.tube([(-9, y + 11, 38.8), (-9, y + 11, 42), (9, y + 11, 42), (9, y + 11, 38.8)], .8, STL, 8); m.box((-8, y + 17, 38.7), (8, y + 24, 39.7), STL, .2); m.decal(2, 1, (-7.4, y + 17.5, 39.3), (7.4, y + 23.5, 40), label(180, 80, (214, 206, 180, 255), [(('А – Ж', 'З – О', 'П – Я')[2 - i], .5, .5, .5, (40, 34, 30))])); A[f'drawer{i}'] = dict(pivot=(0, 0, 0), open=dict(move=(0, 0, (34, 52, 24)[i])), at=((.35, 1), (0, .7), (.2, .9))[i], empty=dict(axis='z', deg=(0, 0, -5)[i], move=((0, 0, 14), (0, 0, 6), (0, -2, 22))[i]))
        m.use(f'files{i}'); r = np.random.default_rng(i); [m.box((-31 + r.uniform(0, 3), y + 2, z), (31 - r.uniform(0, 6), y + r.uniform(17, 24), z + 1.6), (PAP, mat((150, 122, 78)), mat((120, 134, 120)))[int(r.integers(3))], .1, rot(0, r.uniform(-7, 7), (0, y + 2, z))) for z in np.arange(-34, 32, 5.2)]; A[f'files{i}'] = dict(like=f'drawer{i}', show='full')
    m.use('papers'); r = np.random.default_rng(7); [m.box((-9, 0, -13), (9, .25, 13), PAP, 0, seq(rot(1, r.uniform(0, 180)), rot(0, r.uniform(-3, 3)), mv(r.uniform(-26, 26), .3 + i * .12, 50 + r.uniform(-6, 18)))) for i in range(8)]; A['papers'] = dict(show='empty', pivot=(0, 0, 50), pop=1)
@box('toolbox', 'Ящик с инструментом', .7, .5, .5, 384, kind='floor', slots=9, cat='tools', sound='metal')
def _(m, A):
    C = mat((150, 40, 30), rust=.25, ec=(196, 130, 110), metal=.1); I = mat((96, 34, 28)); [m.box(p, q, C, .5) for p, q in (((-30, 0, -14), (30, 1.4, 14)), ((-30, 0, -14), (-28.6, 20, 14)), ((28.6, 0, -14), (30, 20, 14)), ((-30, 0, -14), (30, 20, -12.6)), ((-30, 0, 12.6), (30, 20, 14)))]; [m.box((x - 2.4, 14, 13.8), (x + 2.4, 19.4, 15), STL, .3) for x in (-18, 18)]; m.decal(2, 1, (-12, 4, 13.8), (12, 13, 14.4), label(260, 100, (150, 40, 30, 0), [('ИНСТРУМЕНТ', .5, .5, .4, (226, 214, 190), 'c')]))
    m.use('lid'); m.box((-30.4, 20, -14.4), (30.4, 25, 14.4), C, 1.6); m.box((-28, 19.4, -12), (28, 20.4, 12), I, .2); m.tube([(-10, 24.6, 0), (-10, 29, 0), (10, 29, 0), (10, 24.6, 0)], 1, BLK, 8); [m.box((x - 1.9, 18.6, 14), (x + 1.9, 22.6, 15.6), STL, .3) for x in (-18, 18)]; A['lid'] = dict(pivot=(0, 20, -14), open=dict(axis='x', deg=-112), empty=dict(axis='x', deg=-14), sway=.1)
    m.use('tray'); [m.box(p, q, C, .2) for p, q in (((-28, 13, -12), (28, 14, 12)), ((-28, 13, 11), (28, 18.4, 12)), ((-28, 13, -12), (28, 18.4, -11)), ((-.6, 13, -12), (.6, 18.4, 12)))]; A['tray'] = dict(pivot=(0, 13, -12), open=dict(move=(0, 5, 0)), at=(.5, 1), empty=dict(axis='x', deg=-16, move=(0, 2, -4)))
    m.use('tools'); m.tube([(-25, 16, -6), (-6, 16.4, -4)], 1.1, STL, 8); m.tube([(-24, 15.6, 2), (-15, 15.6, 3)], 1.5, RED, 8); m.tube([(-15, 15.6, 3), (-4, 15.6, 4)], .5, STL, 6); m.tube([(4, 15.8, 6), (24, 16.4, 4)], 1.3, WOOD, 8); m.box((20, 14.6, -1), (25, 18, 9), DST, .5); m.torus((9, 15, -5), 3.4, 1.1, BLU, 20, 7); [m.cyl((x, 14, -7), (x, 17, -7), 1, STL, 6) for x in (15, 18, 21, 24)]; A['tools'] = dict(like='tray', show='full')
@box('med_cabinet', 'Аптечный шкафчик', .75, .9, .35, 384, kind='wall', slots=9, cat='med', sound='metal')
def _(m, A):
    C = mat((198, 196, 184), rust=.18, ec=(150, 140, 120), dirt=.35); [m.box(p, q, C, .4) for p, q in (((-35, 6, -50), (35, 92, -48.6)), ((-35, 6, -50), (-33.4, 92, -24)), ((33.4, 6, -50), (35, 92, -24)), ((-35, 6, -50), (35, 7.6, -24)), ((-35, 90.4, -50), (35, 92, -24)), ((-34, 34, -49), (34, 35.2, -27)), ((-34, 62, -49), (34, 63.2, -27)))]
    m.use('door'); m.box((-34.6, 7, -24), (34.6, 91, -22), C, .5); m.box((-30, 11, -22.2), (30, 87, -21.4), C, .3); m.box((26, 44, -22), (29, 54, -18.6), STL, .5); X = label(240, 240, (198, 196, 184, 0), [('rect', .38, .08, .62, .92, (176, 34, 28)), ('rect', .08, .38, .92, .62, (176, 34, 28))]); m.decal(2, 1, (-15, 36, -22), (15, 66, -21), X); A['door'] = dict(pivot=(-34.6, 0, -23), open=dict(axis='y', deg=-118), empty=dict(axis='y', deg=-24, move=(0, -1.5, 0)), sway=.12)
    m.use('meds'); r = np.random.default_rng(3); k = 0
    for y in (7.6, 35.2, 63.2):
        x = -30
        while x < 27:
            w = r.uniform(4, 8); z = r.uniform(-44, -35); k += 1
            if k % 3 == 0: h = r.uniform(9, 14); G_ = (mat((108, 66, 30)), WHT, mat((60, 100, 70)))[k % 9 // 3]; m.cyl((x + w / 2, y, z), (x + w / 2, y + h, z), w * .42, G_, 14, bev=.3); m.cyl((x + w / 2, y + h, z), (x + w / 2, y + h + 2.4, z), w * .3, (WHT, BLK, RED)[k % 3], 12)
            else: m.box((x, y, z - 3), (x + w, y + r.uniform(6, 15), z + 4), (WHT, BLU, RED, YEL, GRN)[int(r.integers(5))], .15, rot(1, r.uniform(-14, 14), (x + w / 2, 0, z)))
            x += w + r.uniform(1, 4)
    A['meds'] = dict(show='full', pivot=(0, 0, 0)); m.use('left'); m.cyl((-8, 9.4, -36), (4, 9.4, -33), 1.9, mat((108, 66, 30)), 12); m.box((10, 35.2, -40), (17, 37.4, -33), WHT, .1, rot(1, 30, (13, 0, -36))); A['left'] = dict(show='empty', pivot=(0, 0, 0))
@box('fridge', 'Холодильник', 1, 1.9, .9, 512, kind='floor', slots=15, cat='food', sound='fridge')
def _(m, A):
    C = mat((204, 200, 184), rust=.16, ec=(150, 138, 116), dirt=.4); I = mat((176, 184, 180), dirt=.45); [m.box((x - 3, 0, z - 3), (x + 3, 5, z + 3), BLK, .5) for x in (-36, 36) for z in (-36, 30)]; [m.box(p, q, C, 1) for p, q in (((-46, 4, -44), (-41, 186, 34)), ((41, 4, -44), (46, 186, 34)), ((-46, 181, -44), (46, 187, 34)), ((-46, 4, -44), (46, 12, 34)), ((-46, 4, -44), (46, 186, -38)))]; [m.box(p, q, I, .2) for p, q in (((-41.2, 11, -38.2), (41.2, 182, -37.4)), ((-41.2, 11, -38), (-40.4, 182, 32)), ((40.4, 11, -38), (41.2, 182, 32)), ((-41, 146, -38), (41, 149, 30)), ((-41, 11.6, -38), (41, 12.6, 32)))]; [m.tube([(x, y, -37), (x, y, 26)], .5, STL, 6) for y in (48, 84, 118) for x in np.linspace(-38, 38, 11)]; [m.tube([(-40, y, z), (40, y, z)], .6, STL, 6) for y in (48, 84, 118) for z in (-20, 26)]
    m.use('door'); m.box((-46, 8, 34), (46, 184, 41), C, 2); m.box((-41, 13, 32.4), (41, 179, 34.4), I, .5); [m.box((-37, y, 26), (37, y + 1.4, 33), I, .3) for y in (30, 70, 110)]; [m.box((-37, y, 26), (37, y + 9, 27), I, .3) for y in (30, 70, 110)]; m.box((30, 90, 41), (35, 122, 45.4), STL, 1); m.decal(2, 1, (-34, 158, 40.6), (2, 170, 41.6), label(240, 80, (204, 200, 184, 0), [('МОРОЗКО', .5, .5, .7, (60, 66, 84), 'c')])); A['door'] = dict(pivot=(-46, 0, 34), open=dict(axis='y', deg=-104), empty=dict(axis='y', deg=-22), sway=.05)
    m.use('food'); r = np.random.default_rng(5)
    for y in (12.6, 48.6, 84.6, 118.6):
        x = -34
        while x < 28:
            w = r.uniform(8, 15); z = r.uniform(-16, 8); t = int(r.integers(4))
            if t == 0: m.cyl((x + w / 2, y, z), (x + w / 2, y + 13, z), w * .42, (STL, GRN, RED)[int(r.integers(3))], 16, bev=.4)
            elif t == 1: m.cyl((x + w / 2, y, z), (x + w / 2, y + 15, z), w * .34, mat((86, 110, 70)), 14); m.cyl((x + w / 2, y + 15, z), (x + w / 2, y + 23, z), w * .3, mat((86, 110, 70)), 12, 1.4)
            elif t == 2: m.box((x, y, z - 6), (x + w, y + r.uniform(8, 18), z + 6), (PAP, YEL, BLU)[int(r.integers(3))], .4)
            else: m.blob((x + w / 2, y + 4.4, z), w * .5, 4.6, 5, (mat((170, 120, 60)), MEAT, mat((160, 150, 70)))[int(r.integers(3))], 12, 8, .1, .4, int(r.integers(99)))
            x += w + r.uniform(1, 6)
    A['food'] = dict(show='full', pivot=(0, 0, 0)); m.use('left'); m.cyl((-10, 15.4, 4), (8, 15.4, 9), 3, mat((86, 110, 70)), 12, 2.6); m.box((8, 48.6, -8), (24, 49.4, 6), PAP, .1, rot(1, 20)); A['left'] = dict(show='empty', pivot=(0, 0, 0))
@box('gun_crate', 'Оружейный ящик', 1, .5, .55, 512, kind='floor', slots=10, cat='weapon', sound='wood')
def _(m, A):
    C = mat((92, 100, 66), mid=.28, gr=.1, ec=(150, 118, 76), es=.7); r = np.random.default_rng(1)
    for z in (-24, 21.6): [m.box((-49, 1 + i * 9, z), (49, 9.6 + i * 9, z + 2.4), C, .3) for i in range(3)]
    for x in (-49, 46.6): [m.box((x, 1 + i * 9, -24), (x + 2.4, 9.6 + i * 9, 24), C, .3) for i in range(3)]
    m.box((-48, 0, -23), (48, 1.6, 23), WOOD, .2); [m.box((x - 3, 0, z), (x + 3, 28, z + 1.6), C, .3) for x in (-34, 34) for z in (-25.4, 24)]; [m.box((x - 2.6, 20, 25.2), (x + 2.6, 27, 26.8), DST, .3) for x in (-20, 20)]; [m.tube([(s * 49.4, 18, -7), (s * 53, 15, -7), (s * 53, 15, 7), (s * 49.4, 18, 7)], 1, mat((150, 128, 84)), 7) for s in (1, -1)]; m.decal(2, 1, (-28, 5, 23.6), (28, 23, 24.2), label(420, 130, (92, 100, 66, 0), [('5,45×39   АК-74М', .5, .3, .34, (224, 214, 180), 'c'), ('10 шт.  в/ч 12-07', .5, .72, .26, (224, 214, 180), 'c')]))
    m.use('lid'); [m.box((-49.6, 28, -25 + i * 10), (49.6, 30.4, -15.4 + i * 10), C, .3) for i in range(5)]; [m.box((x - 3, 30.2, -24), (x + 3, 32, 24), C, .3) for x in (-34, 34)]; [m.box((x - 2.2, 25, 25), (x + 2.2, 30, 27), DST, .3) for x in (-20, 20)]; A['lid'] = dict(pivot=(0, 28, -25), open=dict(axis='x', deg=-104), empty=dict(axis='x', deg=-26, move=(0, 0, 0)), sway=.08)
    m.use('straw'); S = mat((178, 150, 86), mid=.4, gr=.3, fur=.6); [m.blob((x, 5, z), 15, 4.4, 9, S, 14, 8, .2, .5, int(x + 90)) for x in (-34, -12, 11, 34) for z in (-12, 11)]; [m.tube([(p := np.array([r.uniform(-44, 44), 8.4, r.uniform(-19, 19)])), p + [r.uniform(-5, 5), r.uniform(0, 2.6), r.uniform(-4, 4)]], .22, S, 4) for _ in range(70)]; A['straw'] = dict(pivot=(0, 0, 0)); m.use('guns')
    for z, y in ((-10, 11), (9, 12)): m.box((-22, y, z - 2), (8, y + 5, z + 2), DST, .6); m.tube([(8, y + 3, z), (38, y + 3, z)], 1, BLK, 8); m.box((8, y + 1, z - 1.8), (22, y + 5, z + 1.8), mat((132, 66, 28)), .8); m.box((-42, y - 1, z - 1.6), (-22, y + 5, z + 1.6), mat((132, 66, 28)), 1, rot(2, 4, (-22, y + 2, z))); m.tube([(-3, y + 1, z), (0, y - 2, z + 5), (6, y - 3, z + 11)], 2, mat((90, 44, 26)), 8); m.tube([(36, y + 3, z), (36, y + 7, z)], .6, BLK, 6)
    A['guns'] = dict(show='full', pivot=(0, 0, 0))
@box('pc_case', 'Системный блок', .5, .5, .6, 384, kind='floor', slots=6, cat='tech', sound='metal')
def _(m, A):
    C = mat((192, 184, 160), ec=(150, 140, 118), dirt=.4); [m.box(p, q, C, .4) for p, q in (((-10, 1, -24), (10, 2.4, 22)), ((-10, 43, -24), (10, 44.4, 22)), ((9, 1, -24), (10.4, 44.4, 22)), ((-10, 1, -24), (10, 44, -22.8)))]; m.box((-10.6, .6, 21), (10.6, 45, 25), C, 1); [m.box((-8.4, y, 24.6), (8.4, y + 4.6, 25.8), mat((178, 170, 146)), .3) for y in (37, 31.4)]; m.box((-6, 27, 24.6), (6, 28.6, 25.7), BLK, .1); m.cyl((0, 18, 24.8), (0, 18, 26.2), 1.8, GRY, 16, bev=.2); m.cyl((5, 18, 24.8), (5, 18, 25.6), .5, mat((60, 200, 80)), 8); [m.box((-7, 4 + i * 1.6, 24.7), (7, 4.8 + i * 1.6, 25.3), BLK, .05) for i in range(5)]; m.box((8, 3, -22), (9, 42, 20), PCB, .05); [m.box((a, 1, b), (a + 3, 1.6, b + 3), RUB, .1) for a in (-9, 6) for b in (-22, 18)]
    m.use('panel'); m.box((-11, 1.2, -23.8), (-9.8, 44.2, 21.6), C, .4); A['panel'] = dict(pivot=(-10.4, 1, 0), open=dict(axis='z', deg=78, move=(-4, 0, 0)), empty=dict(axis='z', deg=12), sway=.1)
    m.use('guts'); m.box((-8, 31, -22), (8, 42, -6), GRY, .4); m.box((-7, 13, -18), (7.6, 14, 6), PCB, .05); m.box((-6, 14, -14), (6, 17, 2), BLK, .4); m.box((2, 24, 4), (8, 27, 19), STL, .2); m.box((-2, 22, -4), (8, 30, 3), DST, .3); m.torus((-1, 26, -.4), 3, .4, BLK, 18, 6, ax=0); [m.tube([(0, 32, -6), (d, 26, 0), (6, 20 - d, 8 + d), (7.6, 12, 10)], .4, (RED, YEL, BLK)[i], 5) for i, d in enumerate((-3, 0, 3))]; A['guts'] = dict(show='full', pivot=(0, 0, 0))
    m.use('wires'); [m.tube([(6, 32, -8), (d, 26, -2), (d * 1.4 - 3, 14, 4 + d), (d - 4, 4, 2)], .4, (RED, YEL, BLK)[i], 5) for i, d in enumerate((-4, 0, 3))]; A['wires'] = dict(show='empty', pivot=(0, 0, 0))
@box('safe', 'Сейф', .8, .9, .75, 384, kind='floor', slots=8, cat='gold', sound='safe')
def _(m, A):
    C = mat((70, 80, 72), rust=.14, ec=(134, 138, 126), metal=.15); I = mat((52, 56, 52)); m.box((-38, 0, -36), (38, 4, 32), DST, .5); [m.box(p, q, C, .9) for p, q in (((-38, 3, -36), (-31, 88, 32)), ((31, 3, -36), (38, 88, 32)), ((-38, 81, -36), (38, 88, 32)), ((-38, 3, -36), (38, 10, 32)), ((-38, 3, -36), (38, 88, -29)))]; m.box((-31, 44, -29), (31, 45.6, 26), I, .2); m.box((-31.2, 9.8, -29.2), (31.2, 81.2, -28.4), I, .1)
    m.use('door'); m.box((-38, 3, 32), (38, 88, 39), C, 1.2); m.box((-30, 11, 26), (30, 80, 32.4), I, .8); m.box((-31, 12, 38.6), (31, 79, 40), C, .5); [m.cyl((30, y, 29), (34, y, 29), 1.8, STL, 12, bev=.2) for y in (22, 45, 68)]; m.cyl((8, 56, 39), (8, 56, 43.6), 6, STL, 26, 5, bev=.4); m.cyl((8, 56, 43.4), (8, 56, 44.4), 3.4, BLK, 20); [m.box((-.35, 4.4, 0), (.35, 5.6, .5), BLK, 0, seq(rot(2, q), mv(8, 56, 43))) for q in range(0, 360, 30)]; m.cyl((8, 34, 39), (8, 34, 43), 2, STL, 16); [m.tube([(8, 34, 42.6), (8 + 10 * np.cos(q), 34 + 10 * np.sin(q), 43.4)], 1, STL, 8) for q in (.5, 2.6, 4.7)]; [m.cyl((-38.6, y, 32), (-38.6, y + 14, 32), 2, DST, 12, bev=.3) for y in (14, 60)]; A['door'] = dict(pivot=(-38.6, 0, 33), open=dict(axis='y', deg=-116), empty=dict(axis='y', deg=-10), sway=.03)
    m.use('treasure'); r = np.random.default_rng(2); [m.box((-26 + i * 9, 45.6, -20), (-19 + i * 9, 45.6 + 2.6 * (1 + i % 4), -6), mat((112, 134, 96)), .15, rot(1, r.uniform(-9, 9), (-22 + i * 9, 0, -13))) for i in range(6)]; [m.box((-24 + (i % 3) * 13, 10 + (i // 3) * 4, -14), (-13 + (i % 3) * 13, 13.6 + (i // 3) * 4, 6), GOLD, .8) for i in range(5)]; m.box((14, 10, -16), (28, 24, 8), mat((112, 40, 34)), .6); A['treasure'] = dict(show='full', pivot=(0, 0, 0))
@box('locker', 'Шкафчик', .6, 1.9, .6, 512, kind='floor', slots=12, cat='pockets', sound='metal')
def _(m, A):
    C = mat((74, 92, 104), rust=.24, ec=(140, 146, 146), metal=.1); [m.box(p, q, C, .4) for p, q in (((-30, 0, -28), (-28.6, 188, 28)), ((28.6, 0, -28), (30, 188, 28)), ((-30, 186.6, -28), (30, 188, 28)), ((-30, 0, -28), (30, 6, 28)), ((-30, 0, -28), (30, 188, -26.6)), ((-29, 156, -27), (29, 157.4, 26)))]; m.tube([(-28.6, 148, 0), (28.6, 148, 0)], .9, STL, 8)
    m.use('door'); m.box((-29.6, 6.6, 28), (29.6, 187, 30), C, .5); [m.box((-14, 160 + i * 4, 29.6), (14, 161.6 + i * 4, 30.6), BLK, .1) for i in range(5)]; [m.box((-14, 16 + i * 4, 29.6), (14, 17.6 + i * 4, 30.6), BLK, .1) for i in range(5)]; m.box((21, 88, 30), (24.6, 104, 33), STL, .6); m.decal(2, 1, (-10, 138, 29.6), (10, 150, 30.6), label(200, 120, (206, 200, 180, 255), [(' 17 ', .5, .5, .8, (40, 40, 44))])); A['door'] = dict(pivot=(-29.6, 0, 28.6), open=dict(axis='y', deg=-112), empty=dict(axis='y', deg=-36, move=(0, -2, 0)), sway=.08)
    m.use('coat'); jacket(m, seq(lambda V: V * [.92, 1, 1.1], rot(1, 66), mv(0, 146, 2)), CAM, 74, 3, True); A['coat'] = dict(show='full', pivot=(0, 148, 0), sway=.8); m.use('boots'); [m.tube([(x, 7.4, 14), (x, 8.6, 6), (x, 9, -4), (x, 14, -8), (x, 28, -8)], [3.6, 4.4, 4.4, 4.4, 4.8], BLK, 12) for x in (-9, 5)]; m.box((-22, 157.4, -20), (4, 172, 8), KH, 1.4); A['boots'] = dict(show='full', pivot=(0, 0, 0)); m.use('hanger'); m.tube([(0, 150, 0), (0, 144, 0), (4, 138, 12), (4, 137, 13), (-4, 137, -13), (0, 144, 0)], .5, WOOD, 6); A['hanger'] = dict(show='empty', pivot=(0, 148, 0), sway=.6)
def pose(A, st):                                       # предпросмотр: closed / open / empty
    def f(name, V):
        a = A.get(name, {}); a = dict(A.get(a['like'], {}), **{k: v for k, v in a.items() if k == 'show'}) if 'like' in a else a; sh = a.get('show', 'always')
        if (sh == 'full' and st == 'empty') or (sh == 'empty' and st != 'empty'): return V * 0 + V.reshape(-1, 3).mean(0) * 0
        V = V.reshape(-1, 3); p = np.array(a.get('pivot', (0, 0, 0)), float)
        if st == 'empty' and 'squash' in a: V = V * [1.04, a['squash'], 1.1]
        for k in (['open'] if st != 'closed' else []) + (['empty'] if st == 'empty' else []):
            q = a.get(k)
            if q:
                if 'deg' in q: V = rot('xyz'.index(q['axis']), q['deg'], p)(V)
                V = V + np.array(q.get('move', (0, 0, 0)), float)
        return V.reshape(-1, 3, 3)
    return f
if __name__ == '__main__':
    os.makedirs(R + 'models/box', exist_ok=True); os.makedirs(R + 'textures/block', exist_ok=True); BD = os.path.dirname(os.path.abspath(__file__)) + '/boxes_json/'; os.makedirs(BD, exist_ok=True); sh = []
    for id in (sys.argv[1].split(',') if len(sys.argv) > 1 else BOX):
        B = BOX[id]; m = Mesh(); A = {}; B['f'](m, A); P, img = build(m, B['res'], 60.); print(id, sum(len(v[0]) for v in P.values()), 'граней', len(P), 'частей', flush=True); cv2.imwrite(R + f'textures/block/{id}.png', img[..., [2, 1, 0, 3]])
        for k, (T, N, UV) in P.items(): obj(R + f'models/box/{id}_{k}.obj', T / 100 + [.5, 0, .5], N, UV, f'stalloot:block/{id}')
        cm = lambda q: {**q, **({'move': [x / 100 for x in q['move']]} if 'move' in q else {})}; J = {k: {**{a: b for a, b in v.items()}, 'pivot': [(x / 100 + (.5 if i != 1 else 0)) for i, x in enumerate(v.get('pivot', (0, 0, 0)))], **{z: cm(v[z]) for z in ('open', 'empty') if z in v}} for k, v in A.items()}; json.dump(dict(parts=[dict(name=k, **J.get(k, {})) for k in P], **B['kw'], name=B['name'], dim=B['dim']), open(BD + f'{id}.json', 'w'), ensure_ascii=False, indent=1)
        e = (.7, .5, 1.3)
        for st in ('closed', 'open', 'empty'): S = shot(P, img, e, 420, 420, 30, pose(A, st)); cv2.putText(S, f'{id} {st}', (6, 18), 0, .5, (0, 0, 200), 1); sh.append(S)
    while len(sh) % 6: sh.append(np.full_like(sh[0], 255))
    cv2.imwrite('/tmp/boxes.jpg', np.vstack([np.hstack(sh[i:i + 6]) for i in range(0, len(sh), 6)]))
