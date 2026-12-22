"""Вторая волна анимаций (пак 0.60): python3 port_more.py <пак> <папка с моделями> [ид,ид]   — на копии пака, можно повторно.
Источники (CC BY, ref/CREDITS.md): crak — «FPS AK-74m animations» Cransh, djak — «fps AK animated» DJMaesen, carb — «fps animated carbine» DJMaesen;
для булл-папов, ППШ и «Бизона» — движения уже перенесённых моделей, магазин и кисти привязаны к нашим деталям. P90 — своя (top_mag).
crak носит два магазина: новый — mag_and_bullet, старый — additional_magazine (копию рисует TACZ, окно видимости — old)."""
import sys, os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import port_all as po, pistol_anim as pa, gltf_anim as ga, packpatch as pp

NEW = {'AK_Reload': (.62, 1.88), 'AK_Reload_full': (.62, 1.88), 'AK_Reload_var2': (.48, 2.2)}       # когда в кадре второй магазин
def two_mags(S):
    n = S.r.name['Pmag2_063']; G = lambda c, t: (lambda W: S.G0 @ np.linalg.inv(W[S.gun]) @ W[n])(S.r.world(c, t))
    seat = np.linalg.inv(ga._ortho(G('AK_Reload_var2', 2.0))); f0 = S.frame
    def frame(c, t):
        f = f0(c, t); f['old'] = f['mag']
        if c in NEW and NEW[c][0] <= t < NEW[c][1]: f['mag'] = ga._ortho(G(c, t)) @ seat
        elif c in NEW: f['mag'] = np.eye(4)
        return f
    S.frame = frame; return S

# клип, t0, t1, скорость, левая, готово (t исходника); правая; old — окно второго магазина
CR_T = dict(clip=('AK_Reload', 0, 2.62, 1.12), left=[(0, 'r'), (.12, 'r'), (.75, 'm'), (1.93, 'm'), (2.2, 'r')], feed=1.92, old=(.62, 1.42))
CR_V = dict(clip=('AK_Reload_var2', 0, 2.72, 1.08), left=[(0, 'r'), (.12, 'r'), (.6, 'm'), (1.8, 'm'), (2.0, 'o'), (2.25, 'o'), (2.56, 'r')], feed=1.84, old=(.48, 2.2))
CR_E = dict(clip=('AK_Reload_full', 0, 3.42, 1.15), left=[(0, 'r'), (.12, 'r'), (.75, 'm'), (1.93, 'm'), (2.36, 'h'), (2.6, 'h'), (3.1, 'r')], feed=2.62, old=(.62, 1.42))
DJ_T = dict(clip=('allanims', 3.2, 5.1, .82), left=[(3.2, 'r'), (3.28, 'r'), (3.72, 'm'), (4.72, 'm'), (4.98, 'r')], feed=4.68)
DJ_E = dict(clip=('allanims', .2, 3.2, .97), left=[(.2, 'r'), (.28, 'r'), (.72, 'm'), (1.74, 'm'), (2.28, 'h'), (2.6, 'h'), (3.12, 'r')], feed=2.62)
CB_T = dict(clip=('allanims', .3, 2.25, .85), left=[(.3, 'r'), (.36, 'r'), (.7, 'm'), (1.62, 'm'), (2.12, 'r')], feed=1.52)
CB_E = dict(clip=('allanims', .3, 2.25, .75), left=[(.3, 'r'), (.36, 'r'), (.7, 'm'), (1.56, 'm'), (1.76, 'c'), (1.9, 'c'), (2.14, 'r')], feed=1.88)
CB_H = dict(clip=('allanims', 2.3, 4.45, .78), left=[(2.3, 'r'), (2.36, 'r'), (2.7, 'm'), (3.52, 'm'), (3.82, 'h'), (4.02, 'h'), (4.36, 'r')], feed=4.06)
SM_T = dict(src='smg', clip=('KDW_Reload_fast', 0.0, 3.45, 1.45), left=[(0, 'r'), (.12, 'r'), (.38, 'm'), (2.85, 'm'), (3.2, 'r')], feed=2.65)
AC_T = dict(src='acr', clip=('Arms_FPS_Anim_Reload_Fast', 0.0, 1.52, .66), left=[(0, 'r'), (.12, 'r'), (.36, ('o', (1.0, -9.0, -1.0))), (.5, ('o', (1.0, -9.0, -1.0))), (.6, 'm'), (1.08, 'm'), (1.27, 'r')], feed=1.0, hide=(.47, .52))
SG_T = dict(src='saiga', clip=('Saiga_Reload_Fast', 0.0, 2.52, 1.1), left=[(0, 'r'), (.2, 'r'), (.5, 'm'), (.95, 'm'), (1.5, 'm'), (2.05, 'm'), (2.4, 'r')], feed=1.88, hide=(1.36, 1.46))
VS_T = dict(src='vsk', clip=('VSK_ReloadNotFull', 0.0, 2.85, 1.2), left=[(0, 'r'), (.12, 'r'), (.45, 'm'), (1.6, 'm'), (2.3, 'm'), (2.65, 'r')], feed=2.2)
VS_E = dict(src='vsk', clip=('VSK_ReloadFull', 0.0, 4.2, 1.25), left=[(0, 'r'), (.12, 'r'), (.45, 'm'), (1.67, 'm'), (2.42, 'm'), (3.2, 'h'), (3.55, 'h'), (4.05, 'r')], feed=3.6)
RK = lambda m, t: dict(m, rack=t)                                   # после смены магазина правая дёргает затвор (движение из «Сайги»); t — где обрезать
DR = {'crak': ('crak', 'AK_Draw', 0, .63, 1.15), 'djak': ('djak', 'allanims', 7.5, 8.1, 1.1), 'carb': ('carb', 'allanims', 6.93, 7.4, .9), 'm4': ('m4', 'Draw', 8.97, 10.0, 2.05)}
CFG = {   # hd — кисть относительно рукоятки затвора
    'ak74m': dict(src='crak', tac=CR_T, emp=CR_E, slide=3.86, hd=(-.5, -.8, .3)),
    'an94': dict(src='crak', tac=CR_V, emp=CR_E, slide=3.2, hd=(-.5, -.8, .3)),
    'akm': dict(src='djak', tac=DJ_T, emp=DJ_E, slide=3.3, hd=(.3, .9, .2)),
    'hk416': dict(src='carb', tac=CB_T, emp=CB_E, lift=(.6, 2.8, -3.0, 8), arm_w=.5, rot_k=.75),
    'lr300': dict(src='carb', tac=CB_T, emp=CB_H, slide=3.4, hd=(1.2, -.2, .5), lift=(.5, 2.8, -4.0, 6), arm_w=.7),
    'groza': dict(src='saiga', tac=SG_T, emp=RK(SG_T, 2.15), slide=3.0, h=(-3.3, 9.3, .4), hr=1, lift=(.5, 2.0, -8.0, 10), arm_w=.7, draw='m4', more=1),
    'l85a1': dict(src='djak', tac=AC_T, emp=DJ_E, slide=2.6, h=(-1.2, 9.6, 9.3), rot_k=.8, lift=(.5, 3.0, -9.5, 8), arm_w=.7, draw='carb', more=1),
    'aug': dict(src='carb', tac=CB_T, emp=CB_H, slide=2.4, h=(2.2, 9.9, -5.6), rot_k=.65, lift=(.2, 2.3, -11.0, 9), arm_w=.7, draw='carb', more=1),
    'bizon': dict(src='djak', tac=DJ_T, emp=DJ_E, slide=2.6, h=(-1.9, 9.6, -3.3), gy=0.0, lift=(.4, 1.5, -2.0, 0), draw='djak', more=1),
    'ppsh': dict(src='smg', tac=SM_T, emp=RK(SM_T, 3.4), slide=3.0, h=(-2.4, 9.4, -5.2), hr=1, lift=(.5, 2.0, -3.0, 0), arm_w=.6, rot_k=.8, draw='m4', more=1),
    'p90': dict(src='m4', tac=None, emp=None, draw='m4', more=1),
}
# настоящий затвор (границы куска в lower); прежняя «bolt» была чужой деталью — возвращается в lower
BOLTS = {'groza': [((-2.9, 9.23, -.04), (0, 11.39, 6.93))], 'l85a1': [((-1.76, 7.72, 8.91), (.71, 9.39, 12.81))], 'bizon': [((-2.32, 7.3, -3.78), (.61, 9.74, -1.04))], 'ppsh': [((-1.92, 9.48, -5.9), (-.62, 10.05, -5.37))]}
def prep_p90(G, pack):
    """целик стоял над магазином и без него висел в воздухе — на корпус за магазином, прицельная камера вместе с ним"""
    P = G.B['lower']['poly_mesh']['positions']; n = 0
    for v in P:
        if abs(v[0]) < .38 and v[1] > 9.86 and 9.78 < v[2] < 10.39: v[2] += 1.95; n += 1
    if n:
        G.B['iron_view']['pivot'][2] += 1.95; print('p90 целик', n); pp.save(pack, G.gid, G.geo)
def prep_bizon(G, pack):
    if pa.move_polys(G, 'lower', 'mag_standard', pa.comp_sel(G, 'lower', [((-.26, 4.64, -12.07), (-.09, 5.12, -11.1))])): pp.save(pack, G.gid, G.geo)
def prep(G, pack):
    if G.gid == 'p90': prep_p90(G, pack)
    if G.gid == 'bizon': prep_bizon(G, pack)
    if G.gid not in BOLTS: return
    bx = BOLTS[G.gid]; old = G.B['bolt'].get('poly_mesh')
    if old and old['positions'] and np.abs(np.array(old['positions']).min(0) - bx[0][0]).max() < .05: return
    if old and old['polys']: pa.move_polys(G, 'bolt', 'lower', lambda C, _: np.ones(len(C), bool)); G.B['bolt'].pop('poly_mesh')
    n = pa.move_polys(G, 'lower', 'bolt', pa.comp_sel(G, 'lower', bx)); print(G.gid, 'затвор', n); pp.save(pack, G.gid, G.geo)

def geom(G, c):
    V = np.array(G.B['mag_standard']['poly_mesh']['positions']); lo, hi = V.min(0), V.max(0); O = (lo + hi) / 2; y = lo[1] + c.get('gy', .36) * (hi[1] - lo[1])
    q = V[np.abs(V[:, 1] - y) < 1.2]; z = O[2] if len(q) < 4 else (q[:, 2].min() + q[:, 2].max()) / 2
    P = {'m': ('m', np.array(c.get('grab', [O[0] + max(0.0, (hi[0] - lo[0]) / 2 - .75) + .15, y, z]), float)), 'c': ('p', np.array([1.7, hi[1] - .3, O[2] + 1.2]))}
    if G.B['bolt'].get('poly_mesh') and 'hd' in c:
        B = np.array(G.B['bolt']['poly_mesh']['positions']); P['h'] = ('b' if c.get('slide') else 'p', B[B[:, 0] < B[:, 0].min() + .6].mean(0) + c['hd'])
    if 'h' in c: P['h'] = ('b' if c.get('slide') else 'p', np.array(c['h'], float))
    return O, P

def one(G, S, c, m, O, P, slide):
    clip, t0, t1, sp = m['clip']; L = [(t, P.get(g, g)) for t, g in m['left']]
    if m.get('old') and any(g == 'o' for _, g in L):          # рука уносит старый магазин: держит его там же, где держал автор
        f = S.frame(clip, 2.05); k = S.k; M = pa.F @ S.R; S4 = np.eye(4); S4[:3, :3] = k * M; S4[:3, 3] = O - k * M @ S.a
        off = lambda t: None; p = P['m'][1]; X = lambda t: (S4 @ S.frame(clip, t)['old'] @ np.linalg.inv(S4) @ np.r_[p, 1])[:3]; L = [(t, ('p', X(t)) if g == 'o' else g) for t, g in L]
    ev = {'left': L}
    if c.get('more'): ev['right'] = [(t0, 'r')]                    # пушка уходит далеко от глаз — правая тоже тянется от плеча
    if m.get('right'): ev['right'] = [(t, P.get(g, g)) for t, g in m['right']]
    X = po.play(G, S, clip, t0, t1, O, speed=sp, ev=ev, mag=True, slide=slide, hide=m.get('hide'), old=m.get('old'), lift=c.get('lift'), arm_w=c.get('arm_w', .35), rot_k=c.get('rot_k', 1.0), kr=S.k * c.get('kr', .5), reach=bool(c.get('more')))
    return X, round((m['feed'] - t0) / sp, 3)

def p90(G, empty):
    """магазин сверху: рука берёт за зад, поднимает его вокруг переднего упора, вынимает назад; новый — передом под планку и хлопок по заду; пустой — ещё рукоятка взвода слева"""
    from mg_anim import Line, about, shift, rotx, rotz; from val_anim import ch; from scipy.spatial.transform import Rotation as Ro; import handpose
    A = 3.05 if empty else 2.35; HL, HR = G.hand['left'], G.hand['right']; V = np.array(G.B['mag_standard']['poly_mesh']['positions']); fr = np.array([0, 9.0, V[:, 2].min()]); mc = (V.min(0) + V.max(0)) / 2; O = np.array([0, 7.0, 0])
    g = [1.2, -1.6, -12.5]; e = [(2.02, [*g, 13, -4, 14]), (2.2, [.8, -1.6, -8, 8, 6, -6]), (2.36, [.8, -1.6, -7.4, 9, 7, -8]), (2.46, [.8, -1.7, -8, 7, 6, -6]), (2.75, [.4, -.8, -3.5, 3, 2, -2]), (A, [0] * 6)] if empty else [(A, [0] * 6)]
    root = Line([(0, [0] * 6), (.36, [*g, 12, -4, 12]), (.52, [g[0], g[1] + .5, g[2], 15, -4, 14]), (.95, [g[0], g[1], g[2], 11, -6, 16]), (1.5, [*g, 12, -4, 14]), (1.72, [g[0], g[1] - .9, g[2], 17, -4, 13]), (1.84, [*g, 12, -4, 13])] + e)
    ang = Line([(0, 0), (.42, 0), (.56, -13), (.72, -10), (.95, -28), (1.12, -28), (1.42, -9), (1.58, -12), (1.70, 0), (A, 0)])
    pos = Line([(0, [0] * 3), (.55, [0] * 3), (.74, [.4, 1.8, 7.0]), (.96, [9, -9, 13]), (1.12, [9, -9, 13]), (1.40, [.4, 1.7, 6.0]), (1.57, [0, 0, .2]), (1.60, [0] * 3), (A, [0] * 3)])
    roll = Line([(0, 0), (.6, 0), (.96, -35), (1.12, -35), (1.42, 0), (A, 0)])
    MAG = lambda t: shift(pos(t)) @ about(rotx(float(ang(t)[0])), fr) @ about(rotz(float(roll(t)[0])), mc)
    rear = np.array([.9, 10.1, 9.2]); top = np.array([.2, 10.9, 9.4]); pr = (-.35, -.95, 0); hd = np.array([2.0, 8.6, -3.0]); PULL = Line([(0, 0), (2.2, 0), (2.34, 2.4), (2.38, 2.4), (2.44, .2), (A, 0)]) if empty else None
    LH = [(0, HL['h'], HL['palm'], None), (.2, (HL['h'] + rear) / 2 + [3.2, -.5, 0], (-.9, -.2, 0), None), (.38, rear, pr, 'm'), (1.58, rear, pr, 'm'), (1.64, top + [0, .9, .3], (0, -1, 0), None), (1.70, top, (0, -1, 0), None), (1.78, top, (0, -1, 0), None)]
    LH += [(1.96, (top + hd) / 2 + [2.4, 0, 0], (-.7, -.6, 0), None), (2.16, hd, (-1, 0, .1), 's'), (2.38, hd, (-1, 0, .1), 's'), (2.52, hd + [1.6, -.3, .4], (-1, .1, 0), None), (2.8, HL['h'], HL['palm'], None), (A, HL['h'], HL['palm'], None)] if empty else [(1.98, (HL['h'] + top) / 2 + [3.0, -.4, 0], (-.9, -.1, 0), None), (2.2, HL['h'], HL['palm'], None), (A, HL['h'], HL['palm'], None)]
    I = np.eye(4); FR = {None: lambda t: I, 'm': MAG, 's': lambda t: shift([0, 0, float(PULL(t)[0])])}; ts = [round(x, 4) for x in np.arange(0, A - 1e-3, 1 / 30)] + [A]
    def ROOT(t): x = root(t); D = about(Ro.from_euler('xyz', [x[3], x[4], x[5]], degrees=True).as_matrix(), O); D[:3, 3] += x[:3]; return D
    B = {}
    for n, f in (('root', ROOT), ('mag_and_bullet', MAG)):
        q = [(t, *ga._bone_ch(f(t), G.bones[n]['pivot'])) for t in ts]; B[n] = {'rotation': ch(po._un([(t, r) for t, r, _ in q]), False), 'position': ch([(t, p) for t, _, p in q], False)}
    kt = [k[0] for k in LH]
    def point(t):
        i = min(np.searchsorted(kt, t, side='right') - 1, len(LH) - 2); a, b = LH[i], LH[i + 1]; w = po.sm((t - a[0]) / (b[0] - a[0])); Da, Db = FR[a[3]](t), FR[b[3]](t)
        return (Da @ np.r_[a[1], 1])[:3] * (1 - w) + (Db @ np.r_[b[1], 1])[:3] * w, Da[:3, :3] @ np.array(a[2], float) * (1 - w) + Db[:3, :3] @ np.array(b[2], float) * w
    for side, H in (('left', HL), ('right', HR)):
        keys = []; x = H['x'].copy(); last = None
        for i, t in enumerate(ts):
            if i % 2 and t != A: continue
            h, pl = point(t) if side == 'left' else (H['h'], np.array(H['palm'])); pl = pl / np.linalg.norm(pl)
            if t in (0, A): p = H['pose']; x = H['x'].copy()
            else: d = (np.linalg.inv(ROOT(t)) @ np.r_[H['sh'], 1])[:3] - h; n = max(np.linalg.norm(H['sh'] - H['h']), np.linalg.norm(d) + 1.5); p, *_, x = handpose.solve(G.bones, side, h, h + d / np.linalg.norm(d) * n, pl, x)
            p = {k: list(map(float, v)) for k, v in p.items()}
            if last: p['rotation'] = [v - 360 * round((v - l) / 360) for v, l in zip(p['rotation'], last)]
            last = p['rotation']; keys.append((t, p))
        B[side + 'hand'] = {k: ch([(t, p[k]) for t, p in keys], False) for k in ('rotation', 'position', 'scale')}
    return {'loop': False, 'animation_length': A, 'bones': B}, 2.42 if empty else 1.72

def build(pack, gid, SS):
    c = CFG[gid]; G = pa.Gun(pack, gid); prep(G, pack); an = G.anim['animations']; O, P = geom(G, c); S = SS(c['src']); f = {}; cd = {}
    if gid == 'p90':
        for k in ('tactical', 'empty'): n = 'reload_' + k; an[n], f[k] = p90(G, k == 'empty'); an[n + '_xmag'] = an[n]; cd[k] = an[n]['animation_length']
    else:
     for k, m in (('tactical', c['tac']), ('empty', c['emp'])):
        n = 'reload_' + k; Z = SS(m['src']) if 'src' in m else S; an[n], f[k] = one(G, Z, c, m, O, P, c.get('slide', 0.0) if k == 'empty' and not m.get('rack') else 0.0)
        if m.get('rack'):
            r = po.RACK; Y = SS('saiga'); rk = po.play(G, Y, r[0], r[1], r[2], O, speed=r[3], ev={'right': [(t, P.get(g, g)) for t, g in r[4]]}, slide=c['slide'], lead=.1, arm_w=.9, reach=bool(c.get('more'))); ta = (m['rack'] - m['clip'][1]) / m['clip'][3]
            an[n] = pa.then(an[n], rk, ta); f[k] = round(ta + .1 + (r[5] - r[1]) / r[3], 3)
        an[n + '_xmag'] = an[n]; cd[k] = an[n]['animation_length']
    src, clip, t0, t1, sp = DR[c.get('draw', c['src'])]; Z = SS(src); d_ = po.play(G, Z, clip, t0, t1, O, speed=sp, z0=False, kr=Z.k * .6, arm_w=.7, ev={'left': [(t1, 'r')]}); an['draw'] = d_
    if c.get('more'):                                          # пушки, где всё было старое: ещё убирание и осмотр
        for nm, (src, clip, t0, t1, sp), z1, rk in (('put_away', ('m4', 'Holster', 8.37, 8.93, 1.4), False, .55), ('inspect', ('acr', 'Arms_FPS_Anim_rifle_inspect', 0, 2.653, .85), True, 1.0)):
            Z = SS(src); an[nm] = po.play(G, Z, clip, t0, t1, O, speed=sp, z1=z1, kr=Z.k * .6, arm_w=.7, rot_k=rk, ev={'left': [(t1, 'r')]})
        for n in ('inspect_empty', 'inspect_xmag', 'inspect_empty_xmag', 'inspect_01'):
            if n in an: an[n] = an['inspect']
    json.dump(G.anim, open(os.path.join(pack, 'assets/zone/animations', gid + '.animation.json'), 'w'), separators=(',', ':'))
    p = os.path.join(pack, 'data/zone/data/guns', gid + '_data.json'); d = json.load(open(p)); d['reload']['feed'] = f; d['reload']['cooldown'] = cd; json.dump(d, open(p, 'w'), ensure_ascii=False, indent=1)
    print(gid, f, cd, 'draw', an['draw']['animation_length'], d.get('draw_time'), flush=True)

if __name__ == '__main__':
    root = sys.argv[2]; C = {}
    def SS(n):
        if n not in C: C[n] = two_mags(po.load(n, root)) if n == 'crak' else po.load(n, root)
        return C[n]
    for g in (sys.argv[3].split(',') if len(sys.argv) > 3 else CFG): build(sys.argv[1], g, SS)
