"""Пулемёты с лентой (ПКП, MG 42, M249, РПД): крышка, лента, короб и рукоятка затвора — отдельные части; перезарядка — своя.
  python3 mg_anim.py <пак> <папка с моделями анимаций> [ид,ид]      (на копии пака 0.57, части отделяются один раз)
Ход: открыть крышку → снять короб → новый короб → уложить ленту → захлопнуть крышку → (пустой) дёрнуть рукоятку справа.
Всё задаётся в системе пушки: точки кисти, угол крышки, сдвиг короба, поворот ленты; позы рук считает handpose."""
import sys, os, json, numpy as np
from scipy.interpolate import PchipInterpolator as Pch
from scipy.spatial.transform import Rotation as Ro
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import pistol_anim as pa, gltf_anim as ga, packpatch as pp, handpose, cv2
from val_anim import ch
from port_all import _un

def comps(G, bone):
    """номера кусков и их границы: → (кусок каждой грани, {кусок: (lo, hi)})"""
    pm = G.B[bone]['poly_mesh']; P = np.array(pm['positions']); par = list(range(len(P)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for q in pm['polys']:
        for c in q[1:]: par[f(c[0])] = f(q[0][0])
    vr = np.array([f(i) for i in range(len(P))]); return np.array([f(q[0][0]) for q in pm['polys']]), {r: (P[vr == r].min(0), P[vr == r].max(0)) for r in set(vr)}

def move(G, a, b, rule):
    r, B = comps(G, a); ok = {k for k, (lo, hi) in B.items() if rule(lo, hi)}; return pa.move_polys(G, a, b, lambda C, _: np.array([x in ok for x in r]))

near = lambda *boxes: (lambda lo, hi: any(np.abs(lo - np.array(a)).max() < .03 and np.abs(hi - np.array(b)).max() < .03 for a, b in boxes))

# hinge — ось крышки (y, z); cov — какие куски уходят в крышку; bolt — куски рукоятки; slide — её ход; belt — куски ленты в коробе; bp — точка перегиба ленты (x, y)
CFG = {
    'pkp': dict(hinge=(9.6, -8.9), slide=4.6, bolt=near(((-2.56, 7.75, -3.09), (-1.04, 8.23, -2.35)), ((-1.98, 7.88, -2.81), (-1.05, 8.1, -2.2))),
                cov=lambda lo, hi: lo[1] > 9.13 and hi[2] < 6.4 and lo[2] > -9.1 and not (lo[0] > .9 and lo[2] > -.4) and not near(((-1.02, 9.24, -10.94), (1.02, 10.58, -1.02)))(lo, hi) and hi[1] > 10.3,
                tray=((-1.0, 8.95, -8.7), (1.0, 9.15, 5.6)), bp=(-2.6, 7.2), side=-1),
    'mg42': dict(hinge=(9.9, -5.2), slide=4.2, bolt=None, cov=lambda lo, hi: hi[1] > 10.3 and lo[2] > -5.3 and hi[2] < 11.5, tray=((-.74, 8.7, -5.0), (.74, 8.95, 10.0)), bp=(1.6, 8.6), side=1),
    'm249': dict(hinge=(11.2, -6.1), slide=4.4, bolt=near(((-3.06, 9.22, -4.63), (-1.11, 10.05, -3.92))),
                 cov=lambda lo, hi: (lo[1] > 10.4 and lo[2] > -6.4 and hi[2] < 7.85) or near(((-1.42, 10.17, -6.36), (1.69, 11.65, 7.79)))(lo, hi), tray=None, bp=(3.1, 6.3), side=1,
                 belt=lambda lo, hi: hi[0] - lo[0] < 1.3 and hi[1] - lo[1] < 1.2 and lo[1] > 6.4 and hi[0] < 3.2),
    'rpd': dict(far=-6.0, hinge=(9.2, -6.95), slide=3.6, bolt=near(((-2.84, 7.34, -3.01), (-1.4, 7.96, -2.36)), ((-1.77, 7.41, -2.89), (-1.4, 7.89, -2.5))),
                cov=lambda lo, hi: (lo[1] > 9.15 and lo[2] > -6.96 and hi[2] < 6) or near(((-1.7, 8.54, -6.92), (.91, 9.88, 5.45)), ((.46, 8.97, -6.85), (1.26, 9.68, -3.85)))(lo, hi), tray=((-.62, 8.1, -3.4), (.08, 8.3, 4.6)), bp=(2.3, 5.2), side=1,
                belt=lambda lo, hi: lo[1] > 5.35 and hi[1] - lo[1] < 1.6 and hi[0] - lo[0] < 1.6),
}

def round_src(pack):
    """патрон из ленты РПД: (позиции от центра, нормали, uv 0..1 внутри вырезки, треугольники, вырезка текстуры)"""
    G = pa.Gun(pack, 'rpd'); pm = None
    for bone in ('mag_standard', 'bullet'):
        if not G.B.get(bone, {}).get('poly_mesh'): continue
        r, B = comps(G, bone); c = [k for k, (lo, hi) in B.items() if np.abs(lo - np.array([-.15, 8.62, -6.73])).max() < .03]
        if c: pm = G.B[bone]['poly_mesh']; sel = r == c[0]; break
    P, N, U = [np.array(pm[k]) for k in ('positions', 'normals', 'uvs')]; T, seen = [], set()
    for q, y in zip(pm['polys'], sel):
        if not y: continue
        for tri in ((0, 1, 2), (0, 2, 3)):
            t = [q[i] for i in tri]; k = tuple(sorted(c[0] for c in t))
            if len(set(k)) < 3 or k in seen: continue
            seen.add(k); T.append(t)
    I = np.array(T).reshape(-1, 3); p = P[I[:, 0]]; n = N[I[:, 1]]; u = U[I[:, 2]]; c = (p.min(0) + p.max(0)) / 2
    out = np.einsum('ij,ij->i', n, (p - c) * [1, 1, 0]).mean(); n = n if out > 0 else -n
    tex = cv2.imread(os.path.join(pack, 'assets/zone/textures/gun/uv/rpd.png'))[..., :3]; h, w = tex.shape[:2]; lo, hi = u.min(0), u.max(0)
    crop = tex[int((1 - hi[1]) * h):int((1 - lo[1]) * h) + 1, int(lo[0] * w):int(hi[0] * w) + 1]; uv = np.c_[(u[:, 0] - lo[0]) / (hi[0] - lo[0]), (hi[1] - u[:, 1]) / (hi[1] - lo[1])]
    return p - c, n, uv.clip(.002, .998), np.arange(len(p)).reshape(-1, 3), crop

def prep(G, pack):
    c = CFG[G.gid]; duv = pa.dark_uv(G, pack) if G.gid != 'rpd' else metal_uv(G); G.B['cover']['pivot'] = [0, *c['hinge']]; G.bones['cover']['pivot'] = [0, *c['hinge']]; L = [G.gid, 'крышка', move(G, 'lower', 'cover', c['cov'])]
    if c['bolt']: L += ['рукоятка', move(G, 'lower', 'bolt', c['bolt'])]
    else:                                                                          # MG 42: рукоятки в модели не было
        pa.box(G, 'bolt', (-1.35, 7.55, -1.6), (-.9, 7.95, -.9), duv); pa.box(G, 'bolt', (-2.55, 7.6, -1.45), (-1.35, 7.9, -1.05), duv); pa.box(G, 'bolt', (-2.75, 7.35, -1.5), (-2.45, 8.15, -1.0), duv)
    if c.get('belt'): L += ['лента', move(G, 'mag_standard', 'bullet', c['belt'])]
    if G.gid == 'mg42': move(G, 'mag_standard', 'lower', near(((-.89, 8.33, -2.39), (-.36, 8.86, .86))))   # планка внутри коробки — не часть барабана
    if G.gid == 'mg42':                                                            # защёлка барабана висела отдельно от него — придвинуть вплотную
        pm = G.B['mag_standard']['poly_mesh']; r, B = comps(G, 'mag_standard'); ok = near(((1.0, 5.53, -.47), (2.16, 7.12, .34)), ((1.71, 6.45, -.26), (2.01, 6.86, .2)))
        for v in {c[0] for q, x in zip(pm['polys'], r) if ok(*B[x]) for c in q}: pm['positions'][v][0] += .75
    if G.gid == 'm249': L += ['звенья', move(G, 'lower', 'bullet', lambda lo, hi: lo[2] > -3.6 and hi[2] < -2.2 and hi[0] - lo[0] < .75 and hi[1] - lo[1] < .75 and hi[0] < 3.8 and lo[1] > 5.8 and lo[0] > -.4)]
    if c['tray']: pa.box(G, 'lower', *c['tray'], duv)
    if G.gid in ('pkp', 'mg42'):
        P, N, U, I, crop = round_src(pack); f = pa.ext_atlas(G, pack, crop, 512); k = 1.3
        if G.gid == 'pkp': pts = [(.35, 9.55, 0), (-.45, 9.55, 0), (-1.25, 9.5, 0), (-2.0, 9.25, 25), (-2.55, 8.7, 55), (-2.8, 7.95, 80), (-2.75, 7.2, 100), (-2.4, 6.5, 120)]; z = -5.9
        else: pts = [(-.35, 9.3, 0), (.42, 9.3, 0), (1.15, 9.25, 0)]; z = -2.6
        for x, y, a in pts:
            R = Ro.from_euler('z', -a, degrees=True).as_matrix(); pa.add_tris(G, 'bullet', (P * k) @ R.T + [x, y, z], N @ R.T, f(U), I)
            for dz in (-.35, .75): pa.box(G, 'bullet', (x - .46, y - .1, z + dz), (x + .46, y + .1, z + dz + .3), f(np.array([[.5, .02]]))[0] if 0 else duv)
        L += ['лента', len(pts)]
    print(*L)

def metal_uv(G):
    """РПД: дерево и металл в одной кости — берём точку крышки ствольной коробки"""
    r, B = comps(G, 'lower'); k = [k for k, (lo, hi) in B.items() if near(((-1.7, 8.54, -6.92), (.91, 9.88, 5.45)))(lo, hi)][0]; pm = G.B['lower']['poly_mesh']; U = np.array(pm['uvs'])
    q = [q for q, x in zip(pm['polys'], r) if x == k]; return U[[c[2] for c in q[len(q) // 3]]].mean(0)

def rotx(a): return Ro.from_euler('x', a, degrees=True).as_matrix()
def rotz(a): return Ro.from_euler('z', a, degrees=True).as_matrix()
def about(R, p): D = np.eye(4); D[:3, :3] = R; D[:3, 3] = np.asarray(p) - R @ np.asarray(p); return D
def shift(v): D = np.eye(4); D[:3, 3] = v; return D

class Line:
    """ключи [(t, вектор)] → плавная кривая без перелётов"""
    def __init__(s, ks): t = [k[0] for k in ks]; s.f = Pch(t, np.array([np.atleast_1d(np.array(k[1], float)) for k in ks])); s.a, s.b = t[0], t[-1]
    def __call__(s, t): return s.f(np.clip(t, s.a, s.b))

def reload(G, empty):
    c = CFG[G.gid]; HL, HR = G.hand['left'], G.hand['right']; sd = c['side']
    V = np.array(G.B['mag_standard']['poly_mesh']['positions']); mlo, mhi = V.min(0), V.max(0); mc = (mlo + mhi) / 2; drum = G.gid == 'mg42'
    C = np.array(G.B['cover']['poly_mesh']['positions']); clo, chi = C.min(0), C.max(0); hy, hz = c['hinge']; rear = np.array([0.0, C[C[:, 2] > chi[2] - 2.5][:, 1].max(), chi[2] - 1.6]); OP = -68
    A = 5.35 if empty else 4.35
    # пушка: поднять и довернуть, чтобы крышка и короб были в кадре
    f = c.get('far', -4.0)                                                        # отодвинуть от глаз: крышка и руки не закрывают экран
    root = Line([(0, [0] * 6), (.45, [.4, -.6, f, 5, 4, 12]), (.85, [.4, -1.0, f - .6, 2, 4, 14]), (1.25, [.9, .9, f, 6, 6, 24]), (1.38, [.9, .5, f, 4, 6, 26]), (2.1, [.9, .9, f, 6, 6, 26]), (2.3, [.9, 1.5, f, 8, 6, 24]), (2.42, [.8, .9, f, 5, 6, 22]), (2.75, [.5, -.4, f, 2, 4, 16]),
                 (3.2, [.4, -.8, f, 1, 4, 14]), (3.56, [.4, -.9, f, 1, 4, 13]), (3.65, [.4, -1.5, f, -3, 4, 12]), (3.84, [.3, -.6, f * .7, 1, 3, 9])]
                + ([(4.12, [.2, .3, f * .5, 3, -6, -14]), (4.32, [.2, .2, f * .5 + .8, 4, -7, -16]), (4.42, [.2, .3, f * .5 - .2, 2, -6, -13]), (4.8, [.1, .2, f * .2, 1, -2, -5]), (A, [0] * 6)] if empty else [(A, [0] * 6)]))
    cov = Line([(0, 0), (.5, 0), (.56, -4), (.84, OP - 4), (.94, OP), (3.32, OP), (3.6, -7), (3.645, 0), (A, 0)])
    # короб: вниз из-под пушки (барабан MG 42 — влево), новый — оттуда же
    out = np.array([3.0, -17, 7.0]) if not drum else np.array([9.0, -14, 6.0]); off = np.array([.3, -2.2, .4]) if not drum else np.array([2.4, -.5, .3])
    mag = Line([(0, [0] * 3), (1.24, [0] * 3), (1.36, off), (1.62, out), (1.80, out), (2.14, off * 1.15), (2.26, off * .25), (2.31, [0] * 3), (A, [0] * 3)])
    mrot = Line([(0, 0), (1.24, 0), (1.62, 14), (1.80, 18), (2.14, 5), (2.31, 0), (A, 0)])
    hang = -112 * sd                                                              # свисающая лента (поворот вокруг края короба)
    belt = Line([(0, 0), (1.0, 0), (1.22, hang * .55), (1.62, hang), (2.40, hang), (2.62, hang * .8), (2.95, hang * .12), (3.05, 0), (A, 0)]) if not empty else Line([(0, hang), (2.40, hang), (2.62, hang * .8), (2.95, hang * .12), (3.05, 0), (A, 0)])
    bp = np.array([c['bp'][0], c['bp'][1], 0]); slide = Line([(0, 0), (4.14, 0), (4.3, c['slide']), (4.35, c['slide']), (4.41, 0), (A, 0)]) if empty else None
    COV = lambda t: about(rotx(float(cov(t)[0])), (0, hy, hz)); MAG = lambda t: shift(mag(t)) @ about(rotz(float(mrot(t)[0]) * .6) @ rotx(float(mrot(t)[0])), mc); BLT = lambda t: MAG(t) @ about(rotz(float(belt(t)[0])), bp)
    ap = lambda D, p: (D @ np.r_[p, 1])[:3]; Bv = np.array(G.B['bullet']['poly_mesh']['positions']); tip = Bv[np.argsort(Bv[:, 0] * -sd)[-200:]].mean(0) + [.2 * sd, .5, .3]
    # кисть левой: (t, точка, ладонь, к чему привязана)
    I = np.eye(4); zg = hz + c.get('grip', .52) * (chi[2] - hz); w_ = C[np.abs(C[:, 2] - zg) < 1.5]; top = w_[:, 1].max(); e = min(w_[:, 0].max(), 1.4)
    on = np.array([e - .3, top + 1.2, zg]); und = np.array([e + 1.1, w_[:, 1].min() + .5, zg])          # сверху на крышке / под левым краем
    box = np.array([mc[0] + (.6 if not drum else 1.6), mlo[1] - .2, mc[2] + .4]) if not drum else np.array([mhi[0] - .2, mc[1] - 1.0, mc[2] + .6]); pb = (-.25, 1, 0) if not drum else (-1, .3, 0)
    LH = [(0, HL['h'], HL['palm'], None), (.22, (HL['h'] + und) / 2 + [2.0, .2, 0], (-.9, .3, 0), None), (.44, und, (-.8, .6, 0), 'c'), (.80, und, (-.8, .6, 0), 'c'), (1.0, np.array([mhi[0] + 1.6, (mlo[1] + 9) / 2, mc[2] + 1]), (-1, .2, 0), None),
          (1.16, box, pb, 'm'), (1.62, box, pb, 'm'), (1.80, box, pb, 'm'), (2.34, box, pb, 'm'), (2.52, tip + [.6 * sd, .6, .3], (-.3 * sd, -1, 0), 'b'), (2.62, tip, (-.3 * sd, -1, 0), 'b'), (3.05, tip, (-.2 * sd, -1, 0), 'b'),
          (3.14, tip + [0, -.35, 0], (0, -1, 0), 'b'), (3.32, on + [.6, .5, .4], (-.2, -1, 0), 'c'), (3.38, on, (0, -1, 0), 'c'), (3.68, on, (0, -1, 0), 'c'), (3.82, on + [1.6, .6, -.6], (-.6, -.8, 0), None), (4.0, (HL['h'] + on) / 2 + [2.4, -.4, 0], (-.9, .2, 0), None), (4.24, HL['h'], HL['palm'], None), (A, HL['h'], HL['palm'], None)]
    Q = np.array(G.B['bolt']['poly_mesh']['positions']); hb = Q[Q[:, 0] < Q[:, 0].min() + .7].mean(0) + [-.5, -.1, .5]
    RH = [(0, HR['h'], HR['palm'], None), (3.82, HR['h'], HR['palm'], None), (3.96, (HR['h'] + hb) / 2 + [-1.6, .2, .4], (.8, .3, -.3), None), (4.08, hb, (.7, .1, -.7), 's'), (4.41, hb, (.7, .1, -.7), 's'), (4.56, hb + [-1.2, 0, .8], (.9, .2, -.2), 's'), (4.80, HR['h'], HR['palm'], None), (A, HR['h'], HR['palm'], None)] if empty else None
    fr = {None: lambda t: I, 'c': COV, 'm': MAG, 'b': BLT, 's': lambda t: shift([0, 0, float(slide(t)[0])])}
    ts = [round(x, 4) for x in np.arange(0, A - 1e-3, 1 / 30)] + [A]; O = np.array([0, 7.0, 0])
    def ROOT(t): x = root(t); D = about(Ro.from_euler('xyz', [x[3], x[4], x[5]], degrees=True).as_matrix(), O); D[:3, 3] += x[:3]; return D
    B = {}
    def bone(n, fD, scale=None):
        r, p = [], []
        for t in ts: a, b = ga._bone_ch(fD(t), G.bones[n]['pivot']); r.append((t, a)); p.append((t, b))
        B[n] = {'rotation': ch(_un(r), False), 'position': ch(p, False)}
        if scale: B[n]['scale'] = ch([(t, [float(v)] * 3) for t, v in scale], False)
    bone('root', ROOT); bone('cover', COV); bone('mag_and_bullet', MAG, [(0, 1), (1.64, 1), (1.65, 0), (1.76, 0), (1.77, 1), (A, 1)])
    bone('bullet', lambda t: np.linalg.inv(MAG(t)) @ BLT(t), [(0, 0), (1.76, 0), (1.77, 1), (A, 1)] if empty else [(0, 1), (A, 1)])
    if empty: bone('bolt', fr['s'])
    for side, K, H in (('left', LH, HL), ('right', RH, HR)):
        if K is None: B[side + 'hand'] = {k: ch([(0, v), (A, v)], False) for k, v in H['pose'].items()}; continue
        # между ключами кривая строится по мировым (в системе пушки) точкам, а внутри одной привязки — в её системе
        kt = [k[0] for k in K]; keys = []; x = H['x'].copy(); last = None
        def point(t):
            i = min(np.searchsorted(kt, t, side='right') - 1, len(K) - 2); a, b = K[i], K[i + 1]; w = (t - a[0]) / (b[0] - a[0]); w = w * w * (3 - 2 * w)
            if a[3] == b[3]: D = fr[a[3]](t); return ap(D, np.array(a[1]) * (1 - w) + np.array(b[1]) * w), D[:3, :3] @ (np.array(a[2], float) * (1 - w) + np.array(b[2], float) * w)
            Da, Db = fr[a[3]](t), fr[b[3]](t); return ap(Da, a[1]) * (1 - w) + ap(Db, b[1]) * w, Da[:3, :3] @ np.array(a[2], float) * (1 - w) + Db[:3, :3] @ np.array(b[2], float) * w
        for i, t in enumerate(ts):
            if i % 2 and t != A: continue
            h, pl = point(t); pl = pl / (np.linalg.norm(pl) + 1e-9)
            if t in (0, A) or np.linalg.norm(h - H['h']) < .05: p = H['pose']; x = H['x'].copy()
            else:
                sh = (np.linalg.inv(ROOT(t)) @ np.r_[H['sh'], 1])[:3]; n = np.linalg.norm(H['sh'] - H['h']); d = sh - h; n = max(n, np.linalg.norm(d) + 2); p, *_, x = handpose.solve(G.bones, side, h, h + d / np.linalg.norm(d) * n, pl, x)
            p = {k: list(map(float, v)) for k, v in p.items()}
            if last: p['rotation'] = [v - 360 * round((v - l) / 360) for v, l in zip(p['rotation'], last)]
            last = p['rotation']; keys.append((t, p))
        B[side + 'hand'] = {k: ch([(t, p[k]) for t, p in keys], False) for k in ('rotation', 'position', 'scale')}
    return {'loop': False, 'animation_length': A, 'bones': B}

# ---------------------------------------------------------------- движения из «lmg animated» (DJMaesen, CC BY): какой пушке какой пулемёт
# tac/emp — (t0, t1, скорость, левая рука, лента (снята с лотка t, t; уложена t, t), момент готовности); цели: m — короб, c — крышка, l — конец ленты; emp ещё правая: h — рукоятка
LMG = {
    'pkp': dict(src='lmg1', lift=(.4, 1.6, -3.0, 6),
        tac=(1.0, 3.92, .76, [(1.0, 'r'), (1.1, 'r'), (1.36, 'c'), (1.68, 'c'), (1.98, 'm'), (2.7, 'm'), (2.98, 'l'), (3.17, 'l'), (3.36, 'c'), (3.5, 'c'), (3.8, 'r')], (1.86, 2.1, 2.86, 3.14), 3.5),
        emp=(6.03, 10.5, .86, [(6.03, 'r'), (6.93, 'r'), (7.2, 'c'), (7.52, 'c'), (7.81, 'm'), (8.53, 'm'), (8.81, 'l'), (9.0, 'l'), (9.19, 'c'), (9.33, 'c'), (9.64, 'r')], (7.69, 7.9, 8.69, 8.97), 10.3, [(6.1, 'r'), (6.4, 'h'), (6.62, 'h'), (6.98, 'r'), (9.6, 'r'), (9.86, 'h'), (10.3, 'h'), (10.45, 'r')])),
    'mg42': dict(src='lmg2', lift=(.4, .8, -4.0, 6),
        tac=(1.33, 5.0, .93, [(1.33, 'r'), (1.4, 'r'), (1.8, 'c'), (2.16, 'c'), (2.52, 'm'), (3.35, 'm'), (3.6, 'l'), (3.85, 'l'), (4.18, 'c'), (4.35, 'c'), (4.85, 'r')], (2.4, 2.62, 3.5, 3.8), 4.34),
        emp=(9.17, 14.92, 1.08, [(9.17, 'r'), (10.2, 'r'), (10.64, 'c'), (11.0, 'c'), (11.36, 'm'), (12.19, 'm'), (12.44, 'l'), (12.69, 'l'), (13.02, 'c'), (13.19, 'c'), (13.69, 'r')], (11.24, 11.46, 12.34, 12.64), 14.5, [(9.25, 'r'), (9.6, 'h'), (9.85, 'h'), (10.28, 'r'), (13.75, 'r'), (14.05, 'h'), (14.5, 'h'), (14.85, 'r')])),
    'm249': dict(src='lmg3', lift=(.4, 1.6, -3.0, 8),
        tac=(1.22, 4.6, .87, [(1.22, 'r'), (1.28, 'r'), (1.55, 'c'), (1.72, 'c'), (2.17, 'm'), (3.18, 'm'), (3.45, 'l'), (3.7, 'l'), (3.92, 'c'), (4.17, 'c'), (4.5, 'r')], (2.05, 2.4, 3.3, 3.62), 4.17),
        emp=(5.5, 10.52, .97, [(5.5, 'r'), (6.38, 'r'), (6.7, 'c'), (6.86, 'c'), (7.33, 'm'), (8.34, 'm'), (8.6, 'l'), (8.85, 'l'), (9.08, 'c'), (9.33, 'c'), (9.66, 'r')], (7.2, 7.5, 8.45, 8.78), 10.15, [(5.55, 'r'), (5.86, 'h'), (6.05, 'h'), (6.38, 'r'), (9.63, 'r'), (9.86, 'h'), (10.16, 'h'), (10.45, 'r')])),
}

def reload_lmg(G, S, e, lift):
    import port_all as po
    empty = len(e) > 6; c = CFG[G.gid]; sd = c['side']; t0, t1, sp = e[:3]; drum = G.gid == 'mg42'
    V = np.array(G.B['mag_standard']['poly_mesh']['positions']); mlo, mhi = V.min(0), V.max(0); mc = (mlo + mhi) / 2
    C = np.array(G.B['cover']['poly_mesh']['positions']); chi = C.max(0); hy, hz = c['hinge']; zg = hz + .56 * (chi[2] - hz); w_ = C[np.abs(C[:, 2] - zg) < 1.5]
    n = S.r.name; idle = S.idle; lid = n['lid']; Q0 = ga._ortho(S.W0[lid]); G0 = S.W0[S.gun]
    def lid_a(t): W = S.r.world(e_clip, t); L_ = ga._ortho(G0 @ np.linalg.inv(W[S.gun]) @ W[lid]); return np.degrees(np.arccos(np.clip((np.trace(Q0[:3, :3].T @ L_[:3, :3]) - 1) / 2, -1, 1)))
    e_clip = 'allanims'; g_ = np.arange(t0, t1 + .02, 1 / 60); A_ = np.array([lid_a(t) for t in g_]); A_ = A_ / A_.max() * -68
    cova = lambda t: float(np.interp(t, g_, A_)); COV = lambda t, m=None: about(rotx(cova(t)), (0, hy, hz))
    b = e[4]; hang = -112 * sd; bp = np.array([*c['bp'], 0]); BL = Line(([(t0, 0), (b[0], 0), (b[1], hang * .6), (b[1] + .2, hang), (b[2], hang), (b[2] + (b[3] - b[2]) * .5, hang * .5), (b[3], 0), (t1, 0)]) if not empty else [(t0, hang), (b[2], hang), (b[2] + (b[3] - b[2]) * .5, hang * .5), (b[3], 0), (t1, 0)])
    BLT = lambda t: about(rotz(float(BL(t)[0])), bp)
    Bv = np.array(G.B['bullet']['poly_mesh']['positions']); tip = Bv[np.argsort(Bv[:, 0] * -sd)[-200:]].mean(0) + [.2 * sd, .5, .3]
    q = np.array(G.B['bolt']['poly_mesh']['positions']); hb = q[q[:, 0] < q[:, 0].min() + .7].mean(0) + [-.5, -.1, .5]
    box = np.array([mhi[0] - .2, mc[1] - 1.0, mc[2] + .6]) if drum else np.array([mhi[0] - 1.6, mlo[1] + .3, mc[2] + .4])
    T = {'m': ('m', box), 'c': ('c', np.array([min(w_[:, 0].max(), 1.4) + .4, w_[:, 1].max() + .5, zg])), 'l': ('l', tip), 'h': ('b', hb)}; K = lambda ev: [(t, T.get(g, g)) for t, g in ev]
    ev = {'left': K(e[3])}
    if empty: ev['right'] = K(e[6])
    X = po.play(G, S, 'allanims', t0, t1, mc * [0 if not drum else 1, 1, 1], speed=sp, ev=ev, mag=True, slide=c['slide'] if empty else 0.0, lift=lift, rot_k=.75 if drum else 1.0, arm_w=.75, ext={'c': COV, 'l': lambda t, m: m() @ BLT(t)})
    L = X['animation_length']; ts = [round(x, 4) for x in np.arange(0, L - 1e-3, 1 / 30)] + [L]; src = lambda t: min(t0 + t * sp, t1)
    for nm, f in (('cover', COV), ('bullet', BLT)):
        r, p = [], []
        for t in ts: a, d = ga._bone_ch(f(src(t)), G.bones[nm]['pivot']); r.append((t, a)); p.append((t, d))
        X['bones'][nm] = {'rotation': ch(_un(r), False), 'position': ch(p, False)}
    if empty:                                                                      # у пустого лента появляется с новым коробом
        zm = [(t, v['mag'][:3, 3]) for t, v in ((t, S.frame('allanims', src(t))) for t in ts)]; m0 = S.frame(*idle)['mag'][:3, 3]; tm = max(zm, key=lambda x: np.linalg.norm(x[1] - m0))[0]
        X['bones']['bullet']['scale'] = ch([(0, [0.0] * 3), (tm, [0.0] * 3), (tm + .005, [1.0] * 3), (L, [1.0] * 3)], False)
    return X, round((e[5] - t0) / sp, 3)

def build(pack, gid, SS=None):
    G = pa.Gun(pack, gid)
    if not G.B['cover'].get('poly_mesh'): prep(G, pack)
    an = G.anim['animations']; fd, cd = {'tactical': 3.66, 'empty': 4.42}, {}
    if gid in LMG and SS:
        c = LMG[gid]; S = SS(c['src']); (an['reload_tactical'], fd['tactical']), (an['reload_empty'], fd['empty']) = [reload_lmg(G, S, c[k], c['lift']) for k in ('tac', 'emp')]
    else: an['reload_tactical'], an['reload_empty'] = reload(G, False), reload(G, True)
    cd = {k: an['reload_' + k]['animation_length'] for k in ('tactical', 'empty')}; print(gid, 'готов', fd, 'всего', cd)
    for n in ('reload_tactical', 'reload_empty'): an[n + '_xmag'] = an[n]
    an['shoot']['bones'].pop('bolt', None)                                         # рукоятка при стрельбе стоит
    if SS:                                                                         # доставание, убирание, осмотр — как у автоматов (port_all)
        import port_all as po
        O = (np.array(G.B['mag_standard']['poly_mesh']['positions']).min(0) + np.array(G.B['mag_standard']['poly_mesh']['positions']).max(0)) / 2; O[0] = 0
        for nm, (src, clip, t0, t1, sp), z0, z1 in (('draw', ('lmg2', 'allanims', 6.5, 7.25, 1.15) if gid in ('pkp', 'mg42') else ('m4', 'Draw', 8.97, 10.0, 1.6), False, True), ('put_away', ('lmg2', 'allanims', 6.1, 6.5, 1.0) if gid in ('pkp', 'mg42') else ('m4', 'Holster', 8.37, 8.93, 1.4), True, False), ('inspect', ('acr', 'Arms_FPS_Anim_rifle_inspect', 0, 2.653, .75), True, True)):
            Z = SS(src); an[nm] = po.play(G, Z, clip, t0, t1, O, speed=sp, z0=z0, z1=z1, kr=Z.k * .6, arm_w=.7, rot_k=.55 if nm == 'put_away' else 1.0, ev={'left': [(t1, 'r')]})
        for n in ('inspect_empty', 'inspect_xmag', 'inspect_empty_xmag', 'inspect_01'):
            if n in an: an[n] = an['inspect']
    pp.save(pack, gid, G.geo); json.dump(G.anim, open(os.path.join(pack, 'assets/zone/animations', gid + '.animation.json'), 'w'), separators=(',', ':'))
    p = os.path.join(pack, 'data/zone/data/guns', gid + '_data.json'); d = json.load(open(p)); d['reload']['feed'] = fd; d['reload']['cooldown'] = cd
    if SS: d['draw_time'] = 0.65
    json.dump(d, open(p, 'w'), ensure_ascii=False, indent=1); return G

if __name__ == '__main__':
    import port_all as po; C = {}
    def SS(n):
        if n not in C: C[n] = po.load(n, sys.argv[2])
        return C[n]
    for g in (sys.argv[3].split(',') if len(sys.argv) > 3 else CFG): build(sys.argv[1], g, SS)
