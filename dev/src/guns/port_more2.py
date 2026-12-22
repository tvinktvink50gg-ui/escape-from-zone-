"""Третья волна анимаций (пак 0.61): python3 port_more2.py <пак> <папка с моделями> [ид,ид]   — на копии 0.60, можно повторно.
Источники (CC BY, ref/CREDITS.md): 1Matzh — scor (EVO 3), uzi (MP7), deag (Desert Eagle); Cransh — pm (Beretta), mp5 (AUG), snp (L96A1), rem (R870), ben (SPAS-12);
DJMaesen — smg9 (Vector), rif (SCAR-L, USAS-12). Движок — port_all.play.
Виртуальные клипы (virt): склейка и плавный переход между кусками исходника — start/loop/end ружей, перезарядка без досылания."""
import sys, os, json, numpy as np
from scipy.spatial.transform import Rotation as Ro
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import port_all as po, pistol_anim as pa, gltf_anim as ga, packpatch as pp, port_more as pm
from val_anim import ch
sm = lambda w: (lambda x: x * x * (3 - 2 * x))(min(1.0, max(0.0, w)))

# ---------------------------------------------------------------- кадры: смесь, виртуальные клипы, второй магазин
def mixR(a, b, w): q = Ro.from_matrix(ga._ortho(np.r_[np.c_[a, [0, 0, 0]], [[0, 0, 0, 1]]])[:3, :3]); d = Ro.from_matrix(q.as_matrix().T @ b); return (q * Ro.from_rotvec(d.as_rotvec() * w)).as_matrix()
def mix4(a, b, w): o = np.eye(4); o[:3, :3] = mixR(a[:3, :3], b[:3, :3], w); o[:3, 3] = a[:3, 3] * (1 - w) + b[:3, 3] * w; return o
def mix(f, g, w):
    if w <= 0: return f
    if w >= 1: return g
    o = {}
    for k, a in f.items():
        b = g[k]
        if k in ('left', 'right'): o[k] = (a[0] * (1 - w) + b[0] * w, a[1] * (1 - w) + b[1] * w, mixR(a[2], b[2], w))
        elif k == 'da': o[k] = a * (1 - w) + b * w
        else: o[k] = mixR(a, b, w) if a.shape == (3, 3) else mix4(a, b, w)
    return o
def virt(S, clips):
    base = S.frame
    def frame(c, t): return clips[c](base, t) if c in clips else base(c, t)
    S.frame = frame; return S
TWO = {'scor': ('Magazine_2_0732', ('Reload', 3.0), {'Reload': .48, 'Reload_Empty': .48}), 'deag': ('Magazine_2_0713', ('Reload', 3.1), {'Reload': .66})}
def two(S):
    node, st, new = TWO[S.name]; n = S.r.name[node]; G = lambda c, t: (lambda W: S.G0 @ np.linalg.inv(W[S.gun]) @ W[n])(S.r.world(c, t)); seat = np.linalg.inv(ga._ortho(G(*st))); f0 = S.frame
    def frame(c, t):
        f = f0(c, t); f['old'] = f['mag']
        if c in new and t >= new[c]: f['mag'] = ga._ortho(G(c, t)) @ seat
        elif c in new: f['mag'] = np.eye(4)
        return f
    S.frame = frame; return S
def source(n, root):
    S = po.load(n, root)
    if n in TWO: two(S)
    if n == 'pm':                                              # у ПМ затвор закрыт до конца, у нас пустой пистолет — на задержке
        def full(b, t): f = b('MK_ReloadFull', t); f['slide'] = b('MK_ReloadFull', 2.4)['slide'] if t < 2.4 else f['slide']; return f
        virt(S, {'empty': full})
    if n == 'rif':                                             # без досылания: после магазина (2,0) сразу к возврату руки (3,0)
        virt(S, {'tac': lambda b, t: mix(b('allanimationsloop', t), b('allanimationsloop', t + .95), sm((t - 1.98) / .22))})
    if n == 'rem':
        R = 'SG_FPS_Reload'; F = 1.92; S.vref = (R, 2.55)
        virt(S, {'st': lambda b, t: mix(b(R, .25 + t), b(R, F), sm((t - .3) / .2)), 'loop': lambda b, t: mix(b(R, F + t), b(R, F), sm((t - 1.2) / .12)), 'en': lambda b, t: mix(b(R, F), b(R, 5.45 + t), sm(t / .3))})
    if n == 'ben':
        R = 'M4_ReloadFull_type1'; F = 1.0; S.vref = (R, 1.35)
        virt(S, {'st': lambda b, t: mix(b(R, t * .2 / .42), b(R, F), sm((t - .3) / .12)), 'loop': lambda b, t: mix(b(R, F + t), b(R, F), sm((t - .76) / .08)), 'en': lambda b, t: mix(b(R, F), b('M4_ReloadOne_type1', 1.0 + t), sm(t / .3))})
    return S

# ---------------------------------------------------------------- пушки. rh — опора по правой кисти (пистолеты, магазин в рукоятке)
RH = ('deag', 'uzi', 'pm', 'rem', 'ben')
CFG = {
    'evo3': dict(src='scor', slide=2.6, h=(1.7, 8.8, -5.1), caught=1, lift=(.3, 1.2, -1.5, 0), arm_w=.5,
        tac=dict(clip=('Reload', 0, 2.9, 1.2), left=[(0, 'r'), (.06, 'r'), (.74, 'm'), (1.8, 'm'), (2.0, 'o'), (2.2, 'o'), (2.72, 'r')], feed=1.8, old=(.48, 2.22)),
        emp=dict(clip=('Reload_Empty', 0, 3.4, 1.15), left=[(0, 'r'), (.06, 'r'), (.72, 'm'), (1.9, 'm'), (2.3, 'h'), (2.6, 'h'), (3.28, 'r')], feed=2.62, old=(.48, 1.42)),
        put=dict(clip=('Unequip', .18, .72, 1.25), left=[(0, 'r')]),
        insp=dict(clip=('Inspect', 0, 9.7, 1.45), left=[(0, 'r'), (2.9, 'r'), (3.35, 'm'), (6.0, 'm'), (6.85, 'r'), (7.05, 'h'), (8.05, 'h'), (8.85, 'r')], slide=1)),
    'mp7': dict(src='uzi', h=(.5, 9.2, 8.0), lift=(.3, 1.6, -7.5, 0), arm_w=.6, gy=.08, reach=1,
        tac=dict(clip=('Reload', 0, 1.75, .85), left=[(0, 'r'), (.04, 'r'), (.24, 'm'), (1.24, 'm'), (1.52, 'r')], feed=1.08),
        emp=dict(clip=('Reload_Empty', 0, 3.38, 1.2), left=[(0, 'r'), (.05, 'r'), (.22, 'm'), (1.5, 'm'), (2.05, 'h'), (2.55, 'h'), (3.15, 'r')], feed=2.55, hide=(.74, .86)),
        put=dict(clip=('Unequip', .12, .68, 1.3), left=[(0, 'r')]),
        insp=dict(clip=('Inspect', 0, 5.45, 1.05), left=[(0, 'r'), (2.7, 'r'), (3.12, 'm'), (4.5, 'm'), (5.15, 'r')])),
    'vector': dict(src='smg9', slide=2.4, h=(1.3, 7.75, -3.2), lift=(.4, 2.2, -2.5, 0), arm_w=.6,
        tac=dict(clip=('allanims', 2.6, 4.4, .82), left=[(2.6, 'r'), (2.66, 'r'), (3.0, 'm'), (4.0, 'm'), (4.32, 'r')], feed=3.88),
        emp=dict(clip=('allanims', .2, 2.6, .85), left=[(.2, 'r'), (.26, 'r'), (.6, 'm'), (1.55, 'm'), (1.95, 'h'), (2.2, 'h'), (2.52, 'r')], feed=2.25),
        draw=dict(clip=('allanims', 6.9, 7.35, .85), left=[(0, 'r')])),
    'scarl': dict(src='rif', vs=3.0, h=(1.5, 11.0, -6.8), lift=(.5, 2.0, -3.0, 6), arm_w=.6, rot_k=.85,
        tac=dict(clip=('tac', .3, 2.33, .92), left=[(.3, 'r'), (.36, 'r'), (.72, 'm'), (1.92, 'm'), (2.25, 'r')], feed=1.86),
        emp=dict(clip=('allanimationsloop', .3, 3.28, 1.08), left=[(.3, 'r'), (.36, 'r'), (.72, 'm'), (1.95, 'm'), (2.44, 'h'), (2.76, 'h'), (3.18, 'r')], feed=2.78),
        draw=dict(clip=('allanimationsloop', 5.08, 5.5, .8), left=[(0, 'r')])),
    'usas': dict(src='rif', vs=3.4, h=(2.0, 9.2, -13.2), lift=(.4, 1.2, -1.5, 4), arm_w=.5, rot_k=.8,
        tac=dict(clip=('tac', .3, 2.33, .85), left=[(.3, 'r'), (.36, 'r'), (.72, 'm'), (1.92, 'm'), (2.25, 'r')], feed=1.86),
        emp=dict(clip=('allanimationsloop', .3, 3.28, 1.0), left=[(.3, 'r'), (.36, 'r'), (.72, 'm'), (1.95, 'm'), (2.44, 'h'), (2.76, 'h'), (3.18, 'r')], feed=2.78),
        draw=dict(clip=('allanimationsloop', 5.08, 5.5, .8), left=[(0, 'r')])),
    'aug': dict(src='mp5', slide=2.4, h=(2.3, 10.4, -6.0), caught=1, rot_k=.7, lift=(-.4, .6, -12.0, 4), arm_w=.7, reach=1,
        tac=dict(clip=('Arms_notfullreload', .05, 2.62, 1.08), left=[(0, 'r'), (.12, 'r'), (.55, 'm'), (2.15, 'm'), (2.46, 'r')], feed=2.06),
        emp=dict(clip=('Arms_fullreload', .05, 3.4, 1.15), left=[(0, 'r'), (.12, 'r'), (.55, 'm'), (2.35, 'm'), (2.72, 'h'), (2.92, 'h'), (3.24, 'r')], feed=2.86)),
    'l96a1': dict(src='snp', slide=3.6, ax=(.81, 9.4), hd=(-.5, -.3, .2), lift=(.2, .9, -3.0, 0), arm_w=.6,
        tac=dict(clip=('SRifle_Reload', .02, 2.92, 1.2), left=[(0, 'r'), (.06, 'r'), (.6, 'm'), (2.62, 'm'), (2.84, 'r')], feed=2.26),
        emp=dict(clip=('SRifle_Reload_Full', .1, 4.62, 1.38), left=[(0, 'r'), (1.04, 'r'), (1.5, 'm'), (3.48, 'm'), (3.72, 'r')], right=[(.1, 'r'), (.16, 'r'), (.5, 'h'), (.86, 'h'), (1.02, 'r'), (3.76, 'r'), (3.92, 'h'), (4.12, 'h'), (4.54, 'r')], feed=4.12),
        bolt=dict(clip=('SRifle_Shot_nosight', .14, 1.5, 1.4), left=[(0, 'r')], right=[(.14, 'r'), (.18, 'r'), (.46, 'h'), (1.05, 'h'), (1.44, 'r')])),
    'deagle': dict(src='deag', slide=2.2, h=(.3, 8.9, 4.6), arm_w=.4, gy=.1, swap=.66, lift=(.2, 2.8, -3.0, 0),
        tac=dict(clip=('Reload', 0, 3.1, 1.2), left=[(0, 'r'), (.05, 'r'), (.7, 'm'), (2.1, 'm'), (2.24, 'o'), (2.85, 'o'), (3.02, 'r')], feed=2.14, old=(.66, 2.86)),
        emp=dict(clip=('Reload_Empty', 0, 2.75, 1.05), left=[(0, 'r'), (.05, 'r'), (.95, 'm'), (1.62, 'm'), (2.05, 'h'), (2.26, 'h'), (2.7, 'r')], feed=2.32, hide=(.56, .68)),
        draw=dict(clip=('Equip', .05, 1.3, 2.2), left=[(0, 'r')]), put=dict(clip=('Unequip', 0, .7, 1.7), left=[(0, 'r')]),
        insp=dict(clip=('Inspect', 0, 3.6, .95), left=[(0, 'r'), (2.0, 'r'), (2.3, 'h'), (2.95, 'h'), (3.45, 'r')], slide=1)),
    'beretta': dict(src='pm', slide=2.15, h=(.2, 7.9, 4.6), arm_w=.4, gy=.1, swap=1.0, lift=(.3, 3.4, -3.0, 10),
        tac=dict(clip=('MK_ReloadFast', 0, 2.12, 1.05), left=[(0, 'r'), (.05, 'r'), (.38, 'm'), (1.84, 'm'), (2.04, 'r')], feed=1.76),
        emp=dict(clip=('empty', 0, 2.94, 1.12), left=[(0, 'r'), (.05, 'r'), (.38, 'm'), (1.84, 'm'), (2.14, 'h'), (2.44, 'h'), (2.86, 'r')], feed=2.46)),
    'r870': dict(src='rem', slide=2.6, tube=dict(side='left', st=(.5, 1.05), loop=(1.32, 2.0), en=(.45, .95), ti=.63, vis=(.1, .73), feed=.74, lift=(.2, 1.2, -1.0, 4), pump=('SG_FPS_Shot', .34, .92, 1.1))),
    'spas': dict(src='ben', tube=dict(side='right', st=(.42, .95), loop=(.84, 1.4), en=(.6, 1.15), ti=.35, vis=(.0, .56), feed=.56, lift=(.6, 2.2, -2.5, 24))),
}

def run(G, SS, c, m, O, P, slide, z0=True, z1=True, kr=.5, mag=True):
    S = SS(c['src']); clip, t0, t1, sp = m['clip']; O = G.hand['right']['h'].copy() if c['src'] in RH else O; L = [(t, P.get(g, g)) for t, g in m['left']]
    if any(g == 'o' for _, g in L):                                     # кисть уносит старый магазин: держит его за то же место
        k = S.k; M = pa.F @ S.R; S4 = np.eye(4); S4[:3, :3] = k * M; S4[:3, 3] = O - k * M @ S.a; p = P['m'][1]; X = lambda t: (S4 @ S.frame(clip, t)['old'] @ np.linalg.inv(S4) @ np.r_[p, 1])[:3]; L = [(t, ('p', X(t)) if g == 'o' else g) for t, g in L]
    ev = {'left': L}
    if m.get('right'): ev['right'] = [(t, P.get(g, g)) for t, g in m['right']]
    elif c.get('reach'): ev['right'] = [(t0, 'r')]
    ext = None
    if c.get('vs'):                                                       # рукоятки у модели нет — кисть всё равно тянет назад
        f0 = S.frame(*S.idle)['slide'][:3, 3]; full = np.linalg.norm(S.frame(*S.full[0])['slide'][:3, 3] - f0)
        def pull(t, _): D = np.eye(4); D[2, 3] = c['vs'] * min(1, np.linalg.norm(S.frame(clip, t)['slide'][:3, 3] - f0) / full); return D
        ext = {'k': pull}
    X = po.play(G, S, clip, t0, t1, O, speed=sp, ev=ev, mag=mag, slide=slide, bolt_ax=c.get('ax'), hide=m.get('hide'), old=m.get('old'), lift=c.get('lift') if m.get('lift', 1) else None, arm_w=c.get('arm_w', .4), rot_k=c.get('rot_k', 1.0), kr=S.k * kr, z0=z0, z1=z1, ext=ext, reach=bool(c.get('reach')))
    return X, round((m.get('feed', t0) - t0) / sp, 3)

def tube(G, S, c, an, d):
    """ружьё с трубчатым магазином: intro (до подсумка), loop (патрон → окно → подсумок), end"""
    u = c['tube']; V = np.array(G.B['mag_standard']['poly_mesh']['positions']); lo, hi = V.min(0), V.max(0); sh = np.array([(lo[0] + hi[0]) / 2, lo[1] - .75, (lo[2] + hi[2]) / 2 + .6]); side = u['side']; O = G.hand['right']['h'].copy(); kr = S.k * .45; ps = ('v', sh); hh = G.hand[side]
    P_ = lambda n, sp, L, ks, z0, z1, lw, shell=None: po.play(G, S, n, 0, L, O, speed=sp, ev={side: ks}, kr=kr, z0=z0, z1=z1, shell=shell, shell_side=side, arm_w=.45, lift=u.get('lift'), lw=lw)
    st = P_('st', u['st'][1], u['st'][0], [(0, 'r'), (.04, 'r'), (u['st'][0] * .9, ps)], True, False, lambda x: sm(x / .9)); A0 = hh['cont'].copy()
    ins = P_('loop', u['loop'][1], u['loop'][0], [(0, ps)], False, False, lambda x: 1.0, (u['ti'], *u['vis'])); hh['cont'] = A0
    en = P_('en', u['en'][1], u['en'][0], [(0, ps), (.05, ps), (u['en'][0] * .92, 'r')], False, True, lambda x: 1 - sm(x / .95))
    off = lambda x: {'scale': {'0.0000': [0.0] * 3, '%.4f' % x['animation_length']: [0.0] * 3}}
    for x in (st, en): x['bones']['mag_and_bullet'] = off(x)
    for x in (st, ins, en): x['bones']['shell_port'] = off(x)
    Ls, Li, Le = [x['animation_length'] for x in (st, ins, en)]; fi = u['feed'] / u['loop'][1]; sp = d['script_param']
    an['reload_intro'], an['reload_loop'], an['reload_end'] = st, ins, en; sp.update(intro=Ls, loop=Li, ending=Le, loop_feed=round(fi, 3), intro_empty_feed=round(Ls + fi, 3))
    if u.get('pump'):
        n, a, b, v = u['pump']; q = ('b', G.hand['left']['h']); bt = po.play(G, S, n, a, b, O, speed=v, ev={'left': [(a, q), (b, q)]}, slide=c['slide'], kr=kr); bt['bones']['mag_and_bullet'] = {'scale': {'0.0000': [0.0] * 3}}; bt['bones'].setdefault('shell_port', {'scale': {'0.0000': [0.0] * 3}})
        an['bolt'] = bt; an['reload_intro_empty'] = po.concat((st, None), (ins, None), (en, None), (bt, None), (st, None)); sp.update(bolt_time=bt['animation_length'], bolt_feed_time=round(bt['animation_length'] * .6, 3)); d['bolt_action_time'] = bt['animation_length']
    else: an['reload_intro_empty'] = po.concat((st, None), (ins, None)); an['reload_loop_2'] = po.concat((ins, None), (ins, None)); sp.update(loop_2=an['reload_loop_2']['animation_length'], loop_feed_2=round(Li + fi, 3))
    sp['intro_empty'] = an['reload_intro_empty']['animation_length']; print(G.gid, sp, flush=True)

def build(pack, gid, SS):
    c = CFG[gid]; G = pa.Gun(pack, gid); an = G.anim['animations']; S = SS(c['src']); dp = os.path.join(pack, 'data/zone/data/guns', gid + '_data.json'); d = json.load(open(dp))
    if 'tube' in c: tube(G, S, c, an, d)
    else:
        O, P = pm.geom(G, c); sl = c.get('slide', 0.0); f, cd = {}, {}
        if c.get('vs'): P['h'] = ('k', np.array(c['h'], float))
        for k, n in (('tactical', 'tac'), ('empty', 'emp')):
            a = 'reload_' + k; an[a], f[k] = run(G, SS, c, c[n], O, P, sl if n == 'emp' else 0.0); cd[k] = an[a]['animation_length']; an[a + '_xmag'] = an[a]
        if c.get('swap'): L = cd['empty']; t = c['swap'] / c['emp']['clip'][3]; an['reload_empty']['bones']['bullet'] = {'scale': ch([(0, [0, 0, 0]), (t - .01, [0, 0, 0]), (t, [1, 1, 1]), (L, [1, 1, 1])], False)}
        if c.get('caught'): an['static_bolt_caught'] = {'loop': True, 'animation_length': 0.0417, 'bones': {'bolt': {'position': [0, 0, sl]}}}
        if 'draw' in c: an['draw'] = run(G, SS, c, dict(c['draw'], lift=0), O, P, 0.0, z0=False, kr=.6, mag=False)[0]
        if 'put' in c: an['put_away'] = run(G, SS, c, dict(c['put'], lift=0), O, P, 0.0, z1=False, kr=.6, mag=False)[0]
        if 'bolt' in c: an['bolt'] = run(G, SS, c, dict(c['bolt'], lift=0), O, P, sl, kr=.35, mag=False)[0]; d['bolt_action_time'] = an['bolt']['animation_length']
        if 'insp' in c:
            an['inspect'] = run(G, SS, c, c['insp'], O, P, sl if c['insp'].get('slide') else 0.0)[0]
            for n in ('inspect_empty', 'inspect_xmag', 'inspect_empty_xmag', 'inspect_01'):
                if n in an: an[n] = an['inspect']
        d['reload']['feed'] = f; d['reload']['cooldown'] = cd; print(gid, f, cd, 'draw', an['draw']['animation_length'], 'put', an['put_away']['animation_length'], 'bolt', d.get('bolt_action_time'), 'insp', an['inspect'].get('animation_length'), flush=True)
    json.dump(G.anim, open(os.path.join(pack, 'assets/zone/animations', gid + '.animation.json'), 'w'), separators=(',', ':')); json.dump(d, open(dp, 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    root = sys.argv[2]; C = {}
    def SS(n):
        if n not in C: C[n] = source(n, root)
        return C[n]
    for g in (sys.argv[3].split(',') if len(sys.argv) > 3 else CFG): build(sys.argv[1], g, SS)
