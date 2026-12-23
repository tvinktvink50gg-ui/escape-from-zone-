"""Перезарядки для пушек с новыми моделями (пак 0.63): python3 port_new.py <пак> <папка моделей анимаций> [ид,ид]   — сразу после onegun.py.
Движения те же, что были у этих пушек (port_all / port_more / port_more2 / ak_small_anim / mg_anim), изменены только точки хвата; ПМ, ТТ — «Makarov PM FPS animations»; наган — своя (по патрону через дверцу)."""
import sys, os, json, numpy as np
from scipy.spatial.transform import Rotation as Ro
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import port_all as po, port_more as pm, port_more2 as p2, pistol_anim as pa, ak_small_anim as ak, mg_anim as mg, gltf_anim as ga, handpose, packpatch as pp
from val_anim import ch
from port_all import _un
C = {}; ROOT_ = None
def S1(n):
    if ('1', n) not in C: C['1', n] = po.load(n, ROOT_)
    return C['1', n]
def S2(n):
    if ('2', n) not in C: C['2', n] = p2.source(n, ROOT_)
    return C['2', n]
def bone_box(G, b): P = np.array(G.B[b]['poly_mesh']['positions']); return P.min(0), P.max(0)

pm.CFG['hk416'] = dict(pm.CFG['hk416'], lift=(-.2, .3, -11.0, 3), rot_k=.5, arm_w=.7, more=1, draw='carb'); p2.CFG['l96a1'] = dict(p2.CFG['l96a1'], lift=(-.2, -.2, -8.0, 0), reach=1)
po.CFG['svd'] = dict(src='saiga', slide=2.6); po.prep = lambda *a, **k: None
pm.BOLTS.pop('ppsh', None); pm.CFG['ppsh'] = dict(pm.CFG['ppsh'], slide=3.4, hd=(-.3, .1, .3)); pm.CFG['ppsh'].pop('h')
ak.SLIDE['aks74u'] = 3.0
p2.CFG['l96a1'] = dict(p2.CFG['l96a1'], ax=(.95, 9.0), hd=(-.4, -.2, .2))
P_TAC = dict(clip=('MK_ReloadFast', 0, 2.12, 1.05), left=[(0, 'r'), (.05, 'r'), (.38, 'm'), (1.84, 'm'), (2.04, 'r')], feed=1.76); P_EMP = dict(clip=('empty', 0, 2.94, 1.12), left=[(0, 'r'), (.05, 'r'), (.38, 'm'), (1.84, 'm'), (2.14, 'h'), (2.44, 'h'), (2.86, 'r')], feed=2.46)
p2.CFG['pm'] = dict(src='pm', slide=1.75, h=(.2, 8.0, 4.6), arm_w=.4, gy=.1, swap=1.0, lift=(.3, 3.4, -3.0, 10), tac=P_TAC, emp=P_EMP)
p2.CFG['tt33'] = dict(p2.CFG['pm'], slide=2.0, h=(.15, 8.0, 4.9))
mg.CFG['pkp'] = dict(hinge=(9.9, -8.85), slide=4.4, bolt=lambda lo, hi: False, cov=lambda lo, hi: ((lo[1] > 8.95 and hi[1] > 10.9) or (lo[1] > 10.05 and hi[1] > 10.5)) and lo[2] > -9.0 and hi[2] < 6.45 and -2.6 < lo[0] < 1.5, tray=None, bp=(-2.6, 7.2), side=-1,
                     belt=lambda lo, hi: hi[0] - lo[0] < 1.9 and hi[1] - lo[1] > .3 and hi[1] > 6.0 and lo[1] > 5.3)
_ra = mg.round_src; _mp = mg.prep
def mg_prep(G, pack):
    c = mg.CFG['pkp']; G.B['cover']['pivot'] = [0, *c['hinge']]; G.bones['cover']['pivot'] = [0, *c['hinge']]
    print('ПКМ: крышка', mg.move(G, 'lower', 'cover', c['cov']), 'лента', mg.move(G, 'mag_standard', 'bullet', c['belt']))
mg.prep = mg_prep

def pistol_parts(G, pack):
    """ПМ: в модели только донце магазина — сам магазин и патроны из «animated pistol»; ТТ: патроны — отдельно (у пустого не видны)"""
    if G.gid == 'pm':
        A = pa.sources(os.path.join(ROOT_, 'animated_pistol/scene.gltf'), os.path.join(ROOT_, 'fps_pistol_animations/scene.gltf'))[0]; lo, hi = bone_box(G, 'mag_standard'); A.k = 42.4 * .80
        pa.dj_mag(G, pack, A, np.array([0, hi[1] - .12, (lo[2] + hi[2]) / 2 + .5]), sx=.85, sy=1.0, tilt=0); print('ПМ магазин', [np.round(x, 2).tolist() for x in bone_box(G, 'mag_standard')])
    else: print('ТТ патроны', mg.move(G, 'mag_standard', 'bullet', lambda lo, hi: hi[1] - lo[1] < .75))
    pp.save(pack, G.gid, G.geo)

# ---------------------------------------------------------------- наган
def cartridge(G):
    """патрон в руке — копия верхнего патрона барабана (гильза + пуля), центр в нуле"""
    pm_ = G.B['bolt']['poly_mesh']; r, B = mg.comps(G, 'bolt'); P, N, U = [np.array(pm_[k], float) for k in ('positions', 'normals', 'uvs')]; dr = max(B, key=lambda k: np.ptp([B[k][0][1], B[k][1][1]])); small = {k: v for k, v in B.items() if k != dr and v[1][2] - v[0][2] > .8}
    k0 = max(small, key=lambda k: small[k][1][1]); lo, hi = small[k0]; pick = {k for k, v in B.items() if k != dr and abs((v[0][0] + v[1][0]) / 2 - (lo[0] + hi[0]) / 2) < .12 and abs((v[0][1] + v[1][1]) / 2 - (lo[1] + hi[1]) / 2) < .12}
    return pm_, r, pick, (lo + hi) / 2, B[dr]
NAG = [float(v) for v in os.environ.get('NAG', '1.5,3.2,-6,20,-70,20').split(',')]
def NG(k): v = list(NAG); v[1] -= .18 * k; v[5] += 1.0 * k; return v
def nagant(G, pack):
    HL, HR = G.hand['left'], G.hand['right']; pm_, r, pick, cc, (dlo, dhi) = cartridge(G); ax = (dlo + dhi) / 2; piv = [0.0, float(ax[1]), float(ax[2])]
    for g_ in (G.B['bolt'], G.bones['bolt']): g_['pivot'] = piv
    if not G.B['mag_standard'].get('poly_mesh'):                                 # патрон в левой руке
        T = pa.mesh_of(G, 'mag_standard'); mp, mn, mu = {}, {}, {}
        def rr(d, src, dst, i, sh=0):
            if i not in d: d[i] = len(dst); dst.append((cc + (np.array(src[i], float) - cc) * .96).tolist() if src is pm_['positions'] else list(src[i]))
            return d[i]
        for q, y in zip(pm_['polys'], r):
            if y in pick: T['polys'].append([[rr(mp, pm_['positions'], T['positions'], c[0], 0), rr(mn, pm_['normals'], T['normals'], c[1]), rr(mu, pm_['uvs'], T['uvs'], c[2])] for c in q])
    gate = np.array([-(ax[0] - 0) - .72, ax[1] + .15, dhi[2] + .25]); gate[0] = -.72                                  # гнездо справа, у дверцы
    n = 7; T0, STEP = .62, .46; TE = T0 + n * STEP; A = round(TE + .72, 4); Oq = np.array([0, 6.6, 3.0])
    root = mg.Line([(0, [0] * 6), (.42, NG(0)), (T0, NG(0))] + [x for i in range(n) for x in ((T0 + (i + .58) * STEP, NG(1)), (T0 + (i + .95) * STEP, NG(0)))] + [(TE + .22, (np.array(NG(0)) * .45).tolist()), (A, [0] * 6)])
    def RT(t): x = root(t); D = mg.about(Ro.from_euler('xyz', [x[3], x[4], x[5]], degrees=True).as_matrix(), Oq); D[:3, 3] += x[:3]; return D
    drum = lambda t: -360 / n * sum(po.sm(np.clip((t - (T0 + (i + .62) * STEP)) / (.30 * STEP), 0, 1)) for i in range(n))
    tip = gate + np.array([-.35, .55, 1.35]); away = gate + np.array([-2.6, 1.1, 4.6]); pal = np.array([.55, -.75, -.25]); K = [(0, HL['h'], HL['palm']), (.16, HL['h'] + [.7, -.9, .8], HL['palm']), (.44, away + [0, .8, .6], pal)]
    for i in range(n):
        t = T0 + i * STEP; K += [(t + .20 * STEP, tip + [0, .1, .9], pal), (t + .50 * STEP, tip, pal), (t + .62 * STEP, tip, pal)] + ([(t + .98 * STEP, away, pal)] if i < n - 1 else [])
    K += [(TE + .12, tip + [-.8, 1.0, .6], pal), (TE + .42, HL['h'] + [.8, -.6, .4], HL['palm']), (A - .06, HL['h'], HL['palm']), (A, HL['h'], HL['palm'])]
    ts = [round(x, 4) for x in np.arange(0, A - 1e-3, 1 / 30)] + [A]; hp = mg.Line([(k[0], np.r_[k[1], k[2]]) for k in K]); B = {}
    rr_, rp, dr, mp, ms = [], [], [], [], []
    for t in ts:
        a, b = ga._bone_ch(RT(t), G.bones['root']['pivot']); rr_.append((t, a)); rp.append((t, b)); D = mg.about(Ro.from_euler('z', drum(t), degrees=True).as_matrix(), piv); a, _ = ga._bone_ch(D, piv); dr.append((t, a))
        w = (t - T0) / STEP; i = np.floor(w); f = w - i; c = hp(t)[:3] - tip; pos = gate + [0, 0, .2] + c * [1, 1, 1]; pos[2] -= max(0, min(1, (f - .42) / .16)) * 1.0 if 0 <= i < n else 0
        D = np.eye(4); D[:3, 3] = pos - cc; _, p_ = ga._bone_ch(D, G.bones['mag_and_bullet']['pivot']); mp.append((t, p_)); ms.append((t, 1.0 if (-.5 <= w < 0 or (0 <= i < n and (f < .60 or f > .93)) and w < n - .3) else 0.0))
    rot = _un(dr); B['root'] = {'rotation': ch(_un(rr_), False), 'position': ch(rp, False)}; B['bolt'] = {'rotation': ch(rot, False)}; B['mag_and_bullet'] = {'position': ch(mp, False), 'scale': ch([(t, [v] * 3) for t, v in ms], False)}
    keys = []; x = HL['x'].copy(); last = None
    for j, t in enumerate(ts):
        if j % 2 and t != A: continue
        v = hp(t); h, pl = v[:3], v[3:] / np.linalg.norm(v[3:])
        if t in (0, A) or np.linalg.norm(h - HL['h']) < .05: p = HL['pose']; x = HL['x'].copy()
        else: sh = (np.linalg.inv(RT(t)) @ np.r_[HL['sh'], 1])[:3]; d = sh - h; L = max(np.linalg.norm(HL['sh'] - HL['h']), np.linalg.norm(d) + 2); p, *_, x = handpose.solve(G.bones, 'left', h, h + d / np.linalg.norm(d) * L, pl, x)
        p = {k: list(map(float, q)) for k, q in p.items()}
        if last: p['rotation'] = [q - 360 * round((q - l) / 360) for q, l in zip(p['rotation'], last)]
        last = p['rotation']; keys.append((t, p))
    B['lefthand'] = {k: ch([(t, p[k]) for t, p in keys], False) for k in ('rotation', 'position', 'scale')}; B['righthand'] = {k: ch([(0, v), (A, v)], False) for k, v in HR['pose'].items()}
    an = G.anim['animations']; R = {'loop': False, 'animation_length': A, 'bones': B}; off = {'scale': {'0.0000': [0.0] * 3}}
    for a in an.values():
        if a is R: continue
        a.setdefault('bones', {}); a['bones'].pop('bolt', None); a['bones'].setdefault('mag_and_bullet', {}); a['bones']['mag_and_bullet'] = dict(off)
    for k in ('reload_tactical', 'reload_empty', 'reload_tactical_xmag', 'reload_empty_xmag'): an[k] = R
    an['static_idle']['bones'].pop('mag_and_bullet', None); an['static_idle']['bones']['mag_and_bullet'] = dict(off); sh_ = an['shoot']; Ls = sh_['animation_length']; sh_['bones']['bolt'] = {'rotation': ch([(0, [0, 0, 0]), (min(.12, Ls * .6), [0, 0, 360 / 7]), (Ls, [0, 0, 360 / 7])], False)}
    an['static_bolt_caught'] = {'loop': True, 'animation_length': .0417, 'bones': {}}; S = S2('pm'); O = HR['h'].copy()
    for nm, q, z0, z1 in (('draw', ('MK_Draw', 0, .6, 1.2), False, True),):
        pass
    p = os.path.join(pack, 'data/zone/data/guns', G.gid + '_data.json'); d = json.load(open(p)); d['reload']['feed'] = {k: round(TE - .1, 3) for k in ('empty', 'tactical')}; d['reload']['cooldown'] = {k: A for k in ('empty', 'tactical')}; json.dump(d, open(p, 'w'), ensure_ascii=False, indent=1)
    pp.save(pack, G.gid, G.geo); json.dump(G.anim, open(os.path.join(pack, 'assets/zone/animations', G.gid + '.animation.json'), 'w'), separators=(',', ':')); print('наган', A, 'барабан', np.round(ax, 2), 'гнездо', gate.round(2))

def pistol_draw(pack, gid):
    """доставание и убирание — как у остальных пистолетов («animated pistol»)"""
    G = pa.Gun(pack, gid); A = pa.sources(os.path.join(ROOT_, 'animated_pistol/scene.gltf'), os.path.join(ROOT_, 'fps_pistol_animations/scene.gltf'))[0]; A.k = 42.4; O = G.hand['right']['h'] * [0, 1, 1]; al = 'allanimations'; an = G.anim['animations']; keep = an['shoot'] if gid == 'nagant' else None
    an['draw'] = pa.port(G, A, al, 187 / 30, 176 / 30, O, speed=.75, z0=False, kr=A.k * .9); an['put_away'] = pa.port(G, A, al, 176 / 30, 187 / 30, O, speed=.95, z1=False, kr=A.k * .9)
    if keep is None: an['shoot'] = pa.port(G, A, al, 0, 11 / 30, O, speed=1.7, slide=p2.CFG[gid]['slide'], hands=False, kr=A.k * .22)
    else:
        for n in ('draw', 'put_away'): an[n]['bones']['mag_and_bullet'] = {'scale': {'0.0000': [0.0] * 3}}
    json.dump(G.anim, open(os.path.join(pack, 'assets/zone/animations', gid + '.animation.json'), 'w'), separators=(',', ':'))

HOW = {'svd': 'po', 'mossberg': 'po', 'm4a1': 'po', 'sr25': 'po', 'ppsh': 'pm', 'hk416': 'pm', 'spas': 'p2', 'l96a1': 'p2', 'aks74u': 'ak', 'pkp': 'mg', 'pm': 'pi', 'tt33': 'pi', 'nagant': 'na'}
if __name__ == '__main__':
    pack, ROOT_ = sys.argv[1:3]
    for g in (sys.argv[3].split(',') if len(sys.argv) > 3 else HOW):
        w = HOW[g]
        if w == 'po': po.build(pack, g, S1)
        if w == 'pm': pm.build(pack, g, S1)
        if w == 'p2': p2.build(pack, g, S2)
        if w == 'ak':
            A_ = ak.Aks(); ak.build(pack, g, A_); G = pa.Gun(pack, g); M = np.array(G.B['mag_standard']['poly_mesh']['positions']); lo, hi = M.min(0), M.max(0); B = np.array(G.B['bolt']['poly_mesh']['positions']); m = (lo + hi) / 2
            c = dict(top=ak.top_of(M), hold=np.array([m[0] + .35, lo[1] + .38 * (hi[1] - lo[1]), m[2]]), low=np.array([m[0] + .2, lo[1] - .5, m[2]]), handle=B[B[:, 0] < B[:, 0].min() + .6].mean(0), slide=3.0)
            for n in ('draw', 'put_away'): G.anim['animations'][n] = ak.clip(G, A_, n, c, 1.8)
            json.dump(G.anim, open(os.path.join(pack, 'assets/zone/animations', g + '.animation.json'), 'w'), separators=(',', ':'))
        if w == 'mg': mg.build(pack, g, S1)
        if w == 'pi':
            G = pa.Gun(pack, g)
            if not G.B['bullet'].get('poly_mesh'): pistol_parts(G, pack)
            p2.build(pack, g, S2); pistol_draw(pack, g)
        if w == 'na': nagant(pa.Gun(pack, g), pack); pistol_draw(pack, g)
