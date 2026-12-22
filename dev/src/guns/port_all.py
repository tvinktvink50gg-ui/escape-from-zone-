"""Анимации из скачанных CC BY-моделей → пушки пака (всё, кроме АК и пистолетов).  python3 port_all.py <пак> <папка с моделями> [ид,ид]
Источники и лицензии — ref/CREDITS.md. Механика — pistol_anim.port: движение оружия, магазина/патрона, затвора и кистей; руки наши.
SRC: узлы модели; масштаб — по размеру кисти; ось ствола — по ходу затвора, «верх» — плоскость симметрии оружия."""
import sys, os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import pistol_anim as pa, gltf_anim as ga, packpatch as pp, handpose
from val_anim import ch

SRC = {   # папка, корпус, затвор, магазин, кисти, локти, покой (клип, t), (клип, t) затвор сзади
    'm4': ('m4_-_fps_weapon_animations_pack_v.1', 'Main_j_049', 'Bolt_j_052', 'Mag1_j_050', ('LeftHand_028', 'RightHand_05'), ('LeftForeArm_027', 'RightForeArm_04'), ('Reload', 0.03), ('Reload_Empty', 4.0)),
    'acr': ('animated_fps_hands_rifle_animation_pack', 'ACRRifle_058', 'Rif_059', 'Pmag_061', ('Hand_L_016', 'Hand_R_038'), ('Forearm_L_04', 'Forearm_R_010'), ('Arms_FPS_Anim_Reload_Fast', 0.0), ('Arms_FPS_Anim_Shoot', 0.03)),
    'vsk': ('fps_animations_vsk', 'Body_051', 'Slider_052', 'Mag_055', ('Hand_L_028', 'Hand_R_03'), ('Forearm_L_027', 'Forearm_R_00'), ('VSK_ReloadFull', 0.0), ('VSK_ReloadFull', 3.4)),
    'saiga': ('fps_arms_saiga_animations_remake', 'Saiga_058', 'Rif_059', 'Pmag_062', ('Hand_L_016', 'Hand_R_037'), ('Forearm_L_04', 'Forearm_R_010'), ('Saiga_Reload_Full', 0.0), ('Saiga_Reload_Full', 3.5)),
    'smg': ('smg_fps_animations', 'PBody_058', 'Rif_059', 'Pmag_061', ('Hand_L_016', 'Hand_R_00'), ('Forearm_L_04', 'Forearm_R_010'), ('KDW_Reload_full', 0.0), ('KDW_Reload_full', 3.52)),
    'sg': ('animated_shotgun', 'Base_060', 'Pump_061', 'Shell_062', ('hand_L.L_010', 'hand_L.R_035'), ('lowerarm_L.L_09', 'lowerarm_L.R_034'), ('Shoot', 0.0), ('Shoot', 0.62)),
    'sn': ('sniper_animated', 'base', 'bolt', 'mag', ('L_wrist_03', 'R_wrist_027'), ('L_elbow_02', 'R_elbow_026'), ('allanims', 0.0), ('allanims', 1.0)),
    'lmg1': ('lmg1', 'base', 'bolt', 'mag', ('L_wrist_02', 'R_wrist_025'), ('L_elbow_01', 'R_elbow_024'), ('allanims', 0.0), ('allanims', 0.83)),    # распакованы как lmg1..3: 3446e013, c02dc666, 50d67a9e
    'lmg2': ('lmg2', 'base', 'bolt', 'mag', ('L_wrist_02', 'R_wrist_026'), ('L_elbow_01', 'R_elbow_025'), ('allanims', 0.0), ('allanims', 1.17)),
    'lmg3': ('lmg3', 'base', 'bolt', 'mag', ('L_wrist_03', 'R_wrist_027'), ('L_elbow_02', 'R_elbow_026'), ('allanims', 0.0), ('allanims', 1.0)),
    'djak': ('djak', 'base', 'bolt', 'mag', ('L_wrist_03', 'R_wrist_026'), ('L_elbow_02', 'R_elbow_025'), ('allanims', 0.0), ('allanims', 2.45)),   # fps_ak_animated
    'carb': ('carb', 'base', 'handle', 'clip', ('L_wrist_03', 'R_wrist_027'), ('L_elbow_02', 'R_elbow_026'), ('allanims', 0.0), ('allanims', 3.95)),   # fps_animated_carbine
    'crak': ('crak', 'PBody_058', 'Rif_059', 'Pmag_062', ('Hand_L_016', 'Hand_R_037'), ('Forearm_L_04', 'Forearm_R_010'), ('AK_Idle', 0.0), ('AK_Reload_full', 2.5)),   # fps_ak-74m_animations
    # третья волна (port_more2.py): deag/scor/uzi — 1Matzh, mp5/snp/rem/ben/pm — Cransh, smg9/rif — DJMaesen
    'deag': ('deag', 'Weapon_0726', 'Charging_Handle_0727', 'Magazine_0732', ('DEF-hand.L_0458', 'DEF-hand.R_0583'), ('DEF-forearm.L_0456', 'DEF-forearm.R_0581'), ('Idle', 0.0), ('Reload_Empty', 2.0)),
    'scor': ('scor', 'Weapon_0725', 'Changing_handle_0726', 'Magazine_0730', ('DEF-hand.L_0458', 'DEF-hand.R_0583'), ('DEF-forearm.L_0456', 'DEF-forearm.R_0581'), ('Idle', 0.0), ('Reload_Empty', 2.0)),
    'uzi': ('uzi', 'UZI Body_0725', 'UZI Bullet C_0730', 'UZI Mag_0713', ('DEF-hand.L_0459', 'DEF-hand.R_0583'), ('DEF-forearm.L_0457', 'DEF-forearm.R_0581'), ('Idle', 0.0), ('Reload_Empty', 2.45)),
    'mp5': ('mp5', 'bdy_86', 'charginghandle_79', 'mag_82', ('Hand_L_47', 'Hand_R_72'), ('Forearm_L_51', 'Forearm_R_76'), ('Arms_Idle', 0.0), ('Arms_fullreload', 1.0)),
    'snp': ('snp', 'Body_057', 'Bolt_059', 'Mag_060', ('Hand_L_015', 'Hand_R_037'), ('Forearm_L_04', 'Forearm_R_010'), ('SRifle_Idle', 0.0), ('SRifle_Shot_nosight', 0.8)),
    'rem': ('rem', 'Body_058', 'Slide_059', 'Load_061', ('Hand_L_016', 'Hand_R_038'), ('Forearm_L_04', 'Forearm_R_010'), ('SG_FPS_Idle', 0.0), ('SG_FPS_Shot', 0.5)),
    'ben': ('ben', 'Main_054', 'Slider_055', 'Shell_058', ('hand_L_05', 'hand_R_031'), ('lowerarm_L_04', 'lowerarm_R_030'), ('M4_Idle', 0.0), ('M4_ReloadFull_type1', 3.0)),
    'smg9': ('smg9', 'base', 'bolt', 'mag', ('L_wrist_00', 'R_wrist_026'), ('L_elbow_02', 'R_elbow_025'), ('allanims', 0.0), ('allanims', 2.1)),
    'pm': ('pm', 'Body_015', 'Slide_016', 'Mag_019', ('Hand_L_021', 'Hand_R_042'), ('Forearm_L_04', 'Forearm_R_010'), ('MK_Idle', 0.0), ('MK_ReloadFull', 2.4)),
    'rif': ('rif', 'base', 'bolt', 'clip', ('L_wrist_03', 'R_wrist_026'), ('L_elbow_02', 'R_elbow_025'), ('allanimationsloop', 0.0), ('allanimationsloop', 2.65)),
    'ak': ('ak-74m_animations_blender', 'Gun_56', 'Slide_53', 'Magazine_51', ('l_wrist_15', 'r_wrist_42'), ('l_forearm_21', 'r_forearm_47'), ('Repose', 0.0), ('Reload_Complete', 2.07)),
}
HAND_PX = 10.2       # длина кисти (запястье → кончик среднего) в px пушки: у «animated pistol» при масштабе 42,4

def verts(S, node, thr=0.5):
    """вершины детали исходника в покое (опорная система)"""
    import srcview as sv
    out = []
    if not hasattr(S, '_pr'): S._pr = sv.prims(S.r)
    for d in S._pr:
        if 'J' in d:
            J = S.r.g['skins'][d['skin']]['joints']
            if node not in J: continue
            m = (d['W'] * (d['J'] == J.index(node))).sum(1) > thr
            if m.any(): out.append(sv.mesh_at(S.r, [dict(d, idx=np.arange(len(d['P'])))], S.W0, 1)[:, :3][m])
        else:
            i = d['node']; ok = False
            while i is not None:
                if i == node: ok = True; break
                i = S.r.parent.get(i)
            if ok: out.append(sv.mesh_at(S.r, [dict(d, idx=np.arange(len(d['P'])))], S.W0, 1)[:, :3])
    return np.vstack(out) if out else np.zeros((0, 3))

def tip_len(S, side):
    n = S.wrist[side]; best = 0
    def go(i, L):
        nonlocal best
        best = max(best, L)
        for c in S.r.N[i].get('children', []): go(c, L + np.linalg.norm(S.W0[c][:3, 3] - S.W0[i][:3, 3]))
    go(n, 0); return best

def load(name, root):
    d, gun, sl, mag, wr, el, idle, back = SRC[name]; S = pa.Src(os.path.join(root, d, 'scene.gltf'), gun, sl, mag, dict(zip(('left', 'right'), wr)), dict(zip(('left', 'right'), el)), idle, (0, 0, 0), 1.0)
    S.name = name; S.full = [back]
    W = S.r.world(*back); D = S.G0 @ np.linalg.inv(W[S.gun]) @ W[S.slide]; f = S.W0[S.slide][:3, 3] - D[:3, 3]; S.travel = np.linalg.norm(f)
    V = verts(S, S.gun); Vc = V - V.mean(0); _, _, vt = np.linalg.svd(Vc[:: max(1, len(Vc) // 4000)], full_matrices=False)
    f = f / np.linalg.norm(f)
    if f[2] < 0: f = -f
    lat = vt[2] * np.sign(vt[2][0]); lat = lat - f * (lat @ f); lat /= np.linalg.norm(lat); u = np.cross(f, lat); S.R = np.array([lat, u, f]); S.fwd = f
    S.k = HAND_PX / np.mean([tip_len(S, 'left'), tip_len(S, 'right')])
    if name in ('m4', 'vsk', 'sg', 'lmg1', 'lmg2', 'lmg3', 'deag', 'uzi', 'ben', 'pm', 'smg9'): S.R = np.eye(3); S.fwd = S.R[2]
    S.k = {'sn': 0.376, 'sg': 1.0}.get(name, S.k)
    M = verts(S, S.mag); S.magv = M @ S.R.T; S.slv = verts(S, S.slide) @ S.R.T; S.gunv = V @ S.R.T
    S.a = {'vsk': S.W0[S.mag][:3, 3] - [0, .06, 0], **{x: S.frame(*S.idle)['right'][0] for x in ('sg', 'deag', 'uzi', 'pm', 'rem', 'ben')}}.get(name)
    if S.a is None: S.a = (M.min(0) + M.max(0)) / 2
    return S

# ---------------------------------------------------------------- перенос куска клипа
def sm(w): return w * w * (3 - 2 * w)

def play(G, S, clip, t0, t1, O, speed=1.0, ev=None, mag=False, slide=0.0, bolt_ax=None, kr=None, z0=True, z1=True, lead=0.0, hide=None, step=2, shell=None, rot_k=1.0, arm_w=0.35, lift=None, hands=('left', 'right'), ext=None, old=None, reach=False, shell_side='left', lw=None):
    """ev[рука] — [(t исходника, цель)]: 'r' — как в покое, ('m', точка) — на магазине, ('b', точка) — на затворе, ('p', точка) — в точке пушки;
    между ключами сдвиг кисти меняется плавно, а движение берётся из исходника. bolt_ax — (x, y) оси поворотного затвора. hide — магазин спрятан (t, t)."""
    k = S.k; kr = 0.5 * k if kr is None else kr; L = (t1 - t0) / speed + lead; M = pa.F @ S.R; ev = ev or {}
    S4 = np.eye(4); S4[:3, :3] = k * M; S4[:3, 3] = O - k * M @ S.a; Si = np.linalg.inv(S4); T = lambda p: (S4 @ np.r_[p, 1])[:3]
    f0 = S.frame(*S.idle); full = max(np.linalg.norm(S.frame(c, t)['slide'][:3, 3] - f0['slide'][:3, 3]) for c, t in S.full)
    def obj(f, what, t=None):                                                           # перенос магазина/затвора пушки (система костей)
        if what == 'm': return ga._ortho(S4 @ f['mag'] @ Si)
        if what == 'b':
            d = np.linalg.norm(f['slide'][:3, 3] - f0['slide'][:3, 3]) / full; D = np.eye(4); d = np.clip((d - 0.06) / 0.94, 0, 1); D[2, 3] = slide * d
            if bolt_ax is not None:
                R = M @ f['slide'][:3, :3] @ M.T; a = np.arctan2(R[1, 0] - R[0, 1], R[0, 0] + R[1, 1]); c, s_ = np.cos(a), np.sin(a); D[:2, :2] = [[c, -s_], [s_, c]]; p = np.r_[bolt_ax, 0]; D[:3, 3] += p - D[:3, :3] @ p
            return D
        if ext and what in ext: return ext[what](t, (lambda: obj(f, 'm')))     # крышка, лента пулемёта
        return np.eye(4)
    offs = {}
    for side in ('left', 'right'):
        b0 = T(f0[side][0]); o = []
        for t, g in ev.get(side, [(t0, 'r')]):
            if g == 'r': o.append((t, G.hand[side]['h'] - b0))
            elif g[0] == 'o': o.append((t, G.hand[side]['h'] - b0 + np.array(g[1])))          # как в покое, но со сдвигом (рука не лезет в камеру)
            elif g[0] == 'v': o.append((t, g[1] - T(S.frame(*getattr(S, 'vref', ('Reload', .42)))[side][0])))   # ружьё: в момент вставки патрона кисть — в этой точке
            else: f = S.frame(clip, t); o.append((t, (obj(f, g[0], t) @ np.r_[g[1], 1])[:3] - T(f[side][0])))
        offs[side] = o
    def off(side, t):
        o = offs[side]
        if t <= o[0][0]: return o[0][1]
        for (a, u), (b, v) in zip(o, o[1:]):
            if t <= b: return u + (v - u) * sm((t - a) / (b - a))
        return o[-1][1]
    ts = [0.0] + [round(float(x), 4) for x in np.arange(lead or 1 / 30, L - 1e-3, 1 / 30)] + [round(L, 4)]; src = lambda t: t0 + max(t - lead, 0) * speed
    if old: ts = sorted(set(ts + [round((x - t0) / speed + lead + d, 4) for x in old for d in (-.001, .001)]))      # второй магазин: подмена за один кадр
    rest = lambda t: (t == 0 and z0) or (t == ts[-1] and z1); B = {}; RD = {}; rr, rp, sl, sr, mr, mp, ms = [], [], [], [], [], [], []; Fr = {t: S.frame(clip, src(t)) for t in ts}
    un = lambda ks: _un(ks)
    for t in ts:
        f = Fr[t]
        if rest(t): rr.append((t, [0, 0, 0])); rp.append((t, [0, 0, 0]))
        else:
            R = M @ f['Rroot'] @ M.T
            if rot_k != 1: from scipy.spatial.transform import Rotation as Ro; R = Ro.from_rotvec(Ro.from_matrix(R).as_rotvec() * rot_k).as_matrix()
            lf = np.zeros(3)
            if lift is not None: w = sm(min(1, t / .5, max(0, (L - t) / .5))) if lw is None else lw(t / L); a = np.radians(lift[3] * w); lf = np.array(lift[:3]) * w; R = R @ np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
            D = np.eye(4); D[:3, :3] = R; D[:3, 3] = O - R @ O + kr * M @ f['da'] + lf; RD[t] = D; r_, p_ = ga._bone_ch(D, G.bones['root']['pivot']); rr.append((t, r_)); rp.append((t, p_))
        if slide:
            r_, p_ = ga._bone_ch(obj(f, 'b'), G.bones['bolt']['pivot']); sl.append((t, p_)); sr.append((t, r_))
        if mag:
            if rest(t): mr.append((t, [0, 0, 0])); mp.append((t, [0, 0, 0]))
            else: r_, p_ = ga._bone_ch(obj(f, 'm'), G.bones['mag_and_bullet']['pivot']); mr.append((t, r_)); mp.append((t, p_))
    B['root'] = {'rotation': ch(un(rr), False), 'position': ch(rp, False)}
    if slide:
        B['bolt'] = {'position': ch(sl, False)}
        if bolt_ax is not None: B['bolt']['rotation'] = ch(un(sr), False)
    if mag:
        B['mag_and_bullet'] = {'rotation': ch(un(mr), False), 'position': ch(mp, False)}
        if hide: a, b = [(x - t0) / speed + lead for x in hide]; B['mag_and_bullet']['scale'] = ch([(0, [1] * 3), (a, [1] * 3), (a + .005, [0] * 3), (b, [0] * 3), (b + .005, [1] * 3), (L, [1] * 3)], False)
    if old:                                                                     # старый магазин — additional_magazine (TACZ рисует там копию)
        a, b = [(x - t0) / speed + lead for x in old]; ar, ap = [], []
        for t in ts:
            r_, p_ = ga._bone_ch(ga._ortho(S4 @ Fr[t]['old'] @ Si), G.bones['additional_magazine']['pivot']); ar.append((t, r_)); ap.append((t, p_))
        kk = [(0, 0), (a - .001, 0), (a + .001, 1), (b - .001, 1), (b + .001, 0), (L, 0)]
        B['additional_magazine'] = {'rotation': ch(_un(ar), False), 'position': ch(ap, False), 'scale': ch([(round(t, 4), [float(v)] * 3) for t, v in kk], False)}
    hs = [t for i, t in enumerate(ts) if i % step == 0 or t == ts[-1]]; track = {}
    for side in hands:
        H = G.hand[side]; b0 = T(f0[side][0]); keys = []; x = H.get('cont', H['x']) if not z0 else H['x']; x = x.copy(); moved = side in ev
        for t in hs:
            f = Fr[t]; p, dr, Rw = f[side]; h = T(p) + off(side, src(t)); track.setdefault(side, []).append((t, h))
            Rd = pa.rot_between(M @ f0[side][1], M @ dr); ang = np.degrees(np.arccos(np.clip((np.trace(Rd) - 1) / 2, -1, 1)))
            if rest(t) or not moved or (np.linalg.norm(h - H['h']) < 0.12 and ang < 2): keys.append((t, H['pose'])); x = H['x'].copy(); continue
            arm = Rd @ (H['sh'] - H['h']); n = np.linalg.norm(arm); g_ = (np.linalg.inv(RD.get(t, np.eye(4))) @ np.r_[H['sh'], 1])[:3] - h; arm = arm / n * (1 - arm_w) + g_ / np.linalg.norm(g_) * arm_w; arm = arm / np.linalg.norm(arm) * (max(n, np.linalg.norm(g_) + 1.5) if reach else n); Rr = M @ Rw @ f0[side][2].T @ M.T
            pose, fit, h_, s_, x = handpose.solve(G.bones, side, h, h + arm, Rr @ H['palm'], x); keys.append((t, pose))
        H['cont'] = x.copy(); ks = []; last = None
        for t, p in keys:
            p = json.loads(json.dumps({a: list(map(float, b)) for a, b in p.items()}))
            if last: p['rotation'] = [v - 360 * round((v - l) / 360) for v, l in zip(p['rotation'], last)]
            last = p['rotation']; ks.append((t, p))
        B[side + 'hand'] = {c: ch([(t, p[c]) for t, p in ks], False) for c in ('rotation', 'position', 'scale')}
    if shell:                                                                   # патрон едет с кистью; shell = (t исходника у окна, виден с, виден до)
        ti, a, b = shell; w = np.array([q[1] for q in track[shell_side]]); tt = [q[0] for q in track[shell_side]]; ti = (ti - t0) / speed; hi = np.array([np.interp(ti, tt, w[:, i]) for i in range(3)])
        B['mag_and_bullet'] = {'position': ch([(t, (q - hi).round(3).tolist()) for t, q in track[shell_side]], False)}
        a, b = [(v - t0) / speed for v in (a, b)]; on = lambda t: a <= t <= b; e = .004; kk = [(0, on(0))]
        for v in (a, b):
            if 0 < v - e and v < L: kk += [(v - e, on(v - e)), (v + e, on(v + e))]
        kk.append((L, on(L))); B['mag_and_bullet']['scale'] = ch([(round(t, 4), [1.0 if y else 0.0] * 3) for t, y in kk], False)
    return {'loop': False, 'animation_length': round(L, 4), 'bones': B}

def _un(ks):
    out = []; last = None
    for t, r in ks:
        r = list(map(float, r))
        if last: r = [v - 360 * round((v - l) / 360) for v, l in zip(r, last)]
        out.append((t, r)); last = r
    return out

# ---------------------------------------------------------------- какой пушке какие движения
MAG = {   # источник: клип, t0, t1, скорость, ключи левой ('m' — на магазине), магазин встал (t), спрятать магазин (t, t)
    'm4': dict(tac=('Reload', 0.03, 2.85, 1.2, [(.03, 'r'), (.32, 'r'), (.6, 'm'), (2.25, 'm'), (2.65, 'r')], 1.95, None),
               emp=('Reload_Empty', 3.7, 6.95, 1.1, [(3.7, 'r'), (4.0, 'r'), (4.28, 'm'), (5.95, 'm'), (6.33, 'c'), (6.5, 'c'), (6.78, 'r')], 6.42, None)),
    'acr': dict(tac=('Arms_FPS_Anim_Reload_Fast', 0.0, 1.52, 0.72, [(0, 'r'), (.12, 'r'), (.36, ('o', (1.0, -9.0, -3.0))), (.5, ('o', (1.0, -9.0, -3.0))), (.6, 'm'), (1.08, 'm'), (1.27, 'r')], 1.0, (.47, .52))),
    'vsk': dict(tac=('VSK_ReloadNotFull', 0.0, 2.85, 1.2, [(0, 'r'), (.12, 'r'), (.45, 'm'), (1.6, 'm'), (2.3, 'm'), (2.65, 'r')], 2.2, None),
                emp=('VSK_ReloadFull', 0.0, 4.2, 1.25, [(0, 'r'), (.12, 'r'), (.45, 'm'), (1.67, 'm'), (2.42, 'm'), (3.2, 'h'), (3.55, 'h'), (4.05, 'r')], 3.6, None)),
    'saiga': dict(tac=('Saiga_Reload_Fast', 0.0, 2.52, 1.1, [(0, 'r'), (.2, 'r'), (.5, 'm'), (.95, 'm'), (1.5, 'm'), (2.05, 'm'), (2.4, 'r')], 1.88, (1.36, 1.46)),
                  emp=('Saiga_Reload_Full', 0.0, 4.25, 1.3, [(0, 'r'), (.3, 'r'), (.6, 'm'), (1.15, 'm'), (1.75, 'm'), (2.35, 'm'), (2.7, 'r')], 3.6, (1.5, 1.76), [(2.62, 'r'), (3.2, 'h'), (3.62, 'h'), (4.1, 'r')])),
    'smg': dict(tac=('KDW_Reload_fast', 0.0, 3.45, 1.45, [(0, 'r'), (.12, 'r'), (.38, 'm'), (2.85, 'm'), (3.2, 'r')], 2.65, None),
                emp=('KDW_Reload_full', 0.0, 4.2, 1.35, [(0, 'r'), (.12, 'r'), (.36, 'm'), (2.82, 'm'), (3.3, 'h'), (3.56, 'h'), (3.92, 'r')], 3.6, None)),
    'sn': dict(tac=('allanims', 2.0, 3.85, 0.8, [(2.0, 'r'), (2.12, 'r'), (2.45, 'm'), (3.3, 'm'), (3.72, 'r')], 3.28, None)),
}
RACK = ('Saiga_Reload_Full', 2.66, 4.25, 1.2, [(2.66, 'r'), (3.2, 'h'), (3.62, 'h'), (4.1, 'r')], 3.6)     # правая рука дёргает затвор
BOLT = ('allanims', 0.45, 2.0, 1.83, [(.45, 'r'), (.72, 'h'), (1.45, 'h'), (1.92, 'r')], 1.35)                 # болт: повернуть, назад, вперёд, закрыть
# src — перезарядка, rack — досылание правой после неё, slide — ход затвора px, h — где держать рукоятку, c — где кнопка затворной задержки (слева)
CFG = {
    'm4a1': dict(src='m4'), 'hk416': dict(src='m4'), 'sr25': dict(src='m4'), 'g28': dict(src='m4'), 'usas': dict(src='m4'), 'scarl': dict(src='m4'), 'lr300': dict(src='m4'),
    'g36': dict(src='acr', rack=1, slide=2.6, h=(-0.9, 10.9, -8.2)), 'sg550': dict(src='acr', rack=1, h=(-1.5, 9.6, -3.4)), 'scarh': dict(src='acr', rack=1, slide=2.4, h=(-1.3, 9.8, -7.2)),
    'as_val': dict(src='vsk', slide=2.6), 'vss': dict(src='vsk', slide=2.6),
    'svd': dict(src='saiga', slide=2.6, h=(-1.2, 7.6, 1.9)), 'vityaz': dict(src='saiga', slide=3.2),
    'mp7': dict(src='smg', h=(0.0, 8.4, 8.6)), 'vector': dict(src='smg', slide=2.4, h=(1.2, 7.55, -3.2)), 'evo3': dict(src='smg', slide=2.6, h=(1.6, 8.76, -5.0)),
    'sv98': dict(src='sn', slide=3.4, ax=(0.3, 8.75)), 'l96a1': dict(src='sn', slide=3.6, ax=(0.81, 9.4)),
    'mossberg': dict(src='sg', slide=2.6), 'r870': dict(src='sg', slide=2.6), 'spas': dict(src='sg'),
}

def prep(G, pack, A=None):
    if G.gid == 'l96a1':
        print('магазин', pa.move_polys(G, 'lower', 'mag_standard', pa.comp_sel(G, 'lower', [((.14, 4.73, -4.29), (1.46, 8.79, -.6))])),
              'затвор', pa.move_polys(G, 'lower', 'bolt', pa.comp_sel(G, 'lower', [((-2.21, 7.91, .57), (-1.42, 8.7, 1.36)), ((-1.83, 8.28, .01), (.41, 9.51, 1.01)), ((-.09, 9.0, -.03), (.66, 9.61, .4)), ((.42, 9.01, -5.48), (1.2, 9.79, 1.46))])))
    if G.gid == 'mp7': pa.dj_mag(G, pack, A, np.array([0, -4.1, 3.6]), sx=.85, sy=1.05)

def concat(*parts):
    """клипы подряд (стыки совпадают по позе); (клип, время обрезки|None)"""
    out = {'loop': False, 'animation_length': 0.0, 'bones': {}}; T0 = 0.0; allb = {b: set() for p, _ in parts for b in p['bones']}
    for p, _ in parts:
        for b, c in p['bones'].items(): allb[b] |= set(c)
    for p, cut in parts:
        L = p['animation_length'] if cut is None else cut
        for b, cs in allb.items():
            for c in cs:
                d = out['bones'].setdefault(b, {}).setdefault(c, {}); src = p['bones'].get(b, {}).get(c)
                if src is None: src = {t_: [1.0] * 3 if c == 'scale' and b not in ('mag_and_bullet', 'shell_port') else [0.0] * 3 for t_ in ('0.0000', '%.4f' % L)}
                for k, v in src.items():
                    if float(k) <= L + 1e-6: d['%.4f' % (float(k) + T0 + (1e-3 if T0 and float(k) == 0 else 0))] = v
        T0 += L
    out['animation_length'] = round(T0, 4); return out

def build(pack, gid, SS):
    c = CFG[gid]; S = SS(c['src']); G = pa.Gun(pack, gid); prep(G, pack, SS('dj') if gid == 'mp7' else None); an = G.anim['animations']; tube = c['src'] == 'sg'
    p = os.path.join(pack, 'data/zone/data/guns', gid + '_data.json'); d = json.load(open(p)); sl = c.get('slide', 0.0); HL, HR = G.hand['left']['h'], G.hand['right']['h']
    V = np.array(G.B['mag_standard']['poly_mesh']['positions']); lo, hi = V.min(0), V.max(0); O = (lo + hi) / 2
    yc = lo[1] + 0.36 * (hi[1] - lo[1]); q = V[np.abs(V[:, 1] - yc) < 1.2]; zc = O[2] if len(q) < 4 else (q[:, 2].min() + q[:, 2].max()) / 2
    if gid == 'mp7': yc = lo[1] + .3
    if gid == 'l96a1' or gid == 'sv98': yc = lo[1] + .6
    pm = ('m', np.array([O[0] + max(0.0, (hi[0] - lo[0]) / 2 - .75) + .15, yc, zc])); h = c.get('h')
    if h is None and sl and not tube: B = np.array(G.B['bolt']['poly_mesh']['positions']); h = B[B[:, 0] < B[:, 0].min() + .5].mean(0) + (0.0 if c['src'] == 'vsk' else np.array([-.6, -.3, .4]))
    ph = ('b' if sl else 'p', np.array(h if h is not None else [0, 0, 0], float)); pc = ('p', np.array([1.7, hi[1] - .3, O[2] + 1.2]))
    K = lambda ev: [(t, {'m': pm, 'h': ph, 'c': pc}.get(g, g)) for t, g in ev]
    def run(e, slide=0.0, S=S, O=O, **kw):
        q = {'left': K(e[4])};  q.update({'right': K(e[7])} if len(e) > 7 else {}); return play(G, S, e[0], e[1], e[2], O, speed=e[3], ev=q, mag=True, slide=slide, hide=e[6], **{**dict(arm_w={'acr': .9, 'smg': .6}.get(c['src'], .35), lift={'m4': (.6, 2.6, -2.0, 0), 'acr': (0.5, 3.0, -1.5, 26), 'smg': (.5, 3.5, -3.0, 0), 'vsk': (0.3, .8, -.5, 0)}.get(c['src']), rot_k=.75 if c['src'] == 'smg' else 1.0), **kw})
    feed = lambda e, t: round((t - e[1]) / e[3], 3)
    if not tube:
        m = MAG[c['src']]; e = m['tac']; tac = run(e); an['reload_tactical'] = tac; f = {'tactical': feed(e, e[5])}
        if c['src'] == 'sn':
            r = BOLT; bt = play(G, S, r[0], r[1], r[2], O, speed=r[3], ev={'right': K(r[4])}, slide=sl, bolt_ax=c['ax'], kr=S.k * .35, arm_w=.8); an['bolt'] = bt
            ta = (3.72 - e[1]) / e[3]; an['reload_empty'] = pa.then(tac, bt, ta); f['empty'] = round(ta + feed(r, r[5]), 3); d['bolt_action_time'] = bt['animation_length']
        elif c.get('rack'):
            Z = SS('saiga'); r = RACK; rk = play(G, Z, r[0], r[1], r[2], O, speed=r[3], ev={'right': K(r[4])}, slide=sl, lead=.1, arm_w=.9); ta = (1.3 - e[1]) / e[3]
            an['reload_empty'] = pa.then(tac, rk, ta); f['empty'] = round(ta + .1 + feed(r, r[5]), 3)
        else: e = m['emp']; an['reload_empty'] = run(e, slide=sl); f['empty'] = feed(e, e[5])
        for n in ('reload_tactical', 'reload_empty'): an[n + '_xmag'] = an[n]
        d['reload']['feed'] = f; d['reload']['cooldown'] = {'tactical': an['reload_tactical']['animation_length'], 'empty': an['reload_empty']['animation_length']}
    else:
        OR = HR.copy(); sh = np.array([(lo[0] + hi[0]) / 2, lo[1] - .75, O[2] + .6]); kr = S.k * .45; pump = d['bolt'] == 'manual_action'
        ps = ('v', sh); b = ('b', HL)
        st = play(G, S, 'ReloadStart', 0, .625, OR, speed=1.3, ev={'left': [(0, 'r'), (.12, 'r'), (.5, ps)]}, kr=kr, z1=False, shell=(.5, .5, 9)); A0 = G.hand['left']['cont'].copy()
        off = [(0, ps)]
        ins = play(G, S, 'Reload', 0, .7, OR, speed=1.25, ev={'left': off}, kr=kr, z0=False, z1=False, shell=(.42, -1, .43))
        G.hand['left']['cont'] = A0
        en = play(G, S, 'ReloadEnd', 0, .7, OR, speed=1.4, ev={'left': [(0, ps), (.35, 'r')]}, kr=kr, z0=False)
        for x in (en,): x['bones']['mag_and_bullet'] = {'scale': {'0.0000': [0.0] * 3, '%.4f' % x['animation_length']: [0.0] * 3}}
        for x in (st, ins, en): x['bones']['shell_port'] = {'scale': {'0.0000': [0.0] * 3, '%.4f' % x['animation_length']: [0.0] * 3}}
        an['reload_intro'], an['reload_loop'], an['reload_end'] = st, ins, en; Ls, Li, Le = [x['animation_length'] for x in (st, ins, en)]; fi = .43 / 1.25
        sp = d['script_param']; sp.update(intro=Ls, loop=Li, ending=Le, loop_feed=round(fi, 3), intro_empty_feed=round(Ls + fi, 3))
        if pump:
            bt = play(G, S, 'Shoot', .4, 1.04, OR, speed=1.15, ev={'left': [(.4, b), (.45, b), (1.0, b)]}, slide=sl, kr=kr); an['bolt'] = bt; bt['bones']['mag_and_bullet'] = {'scale': {'0.0000': [0.0] * 3}}
            an['reload_intro_empty'] = concat((st, None), (ins, None), (en, None), (bt, None), (st, None)); sp.update(bolt_time=bt['animation_length'], bolt_feed_time=round(bt['animation_length'] * .6, 3)); d['bolt_action_time'] = bt['animation_length']
        else:
            an['reload_intro_empty'] = concat((st, None), (ins, None)); an['reload_loop_2'] = concat((ins, None), (ins, None)); sp.update(loop_2=an['reload_loop_2']['animation_length'], loop_feed_2=round(Li + fi, 3)); an['shoot']['bones'].pop('bolt', None)
        sp['intro_empty'] = an['reload_intro_empty']['animation_length']
    if tube:                                                                    # патрон в руке и патрон у окна видны только в перезарядке
        an['bolt' if pump else 'reload_end']['bones'].setdefault('shell_port', {'scale': {'0.0000': [0.0] * 3}})
    # доставание / убирание / осмотр
    D = {'smg': ('smg', 'KDW_Draw', 0, .648, 1.3), 'sg': ('sg', 'Take', 0, .625, 1.25)}.get(c['src'], ('m4', 'Draw', 8.97, 10.0, 2.05))
    I = {'acr': ('acr', 'Arms_FPS_Anim_rifle_inspect', 0, 2.653, .85), 'm4': ('acr', 'Arms_FPS_Anim_rifle_inspect', 0, 2.653, .85), 'smg': ('smg', 'KDW_Ispect', 0, 7.265, 1.45), 'sg': ('sg', 'Watch', 0, 2.5, .9)}.get(c['src'])
    P = ('sg', 'Hide', 0, .625, 1.55) if tube else ('m4', 'Holster', 8.37, 8.93, 1.4); an_o = lambda n: HR.copy() if n == 'sg' else O
    for nm, q, z0, z1 in (('draw', D, False, True), ('put_away', P, True, False), ('inspect', I, True, True)):
        if q is None: continue
        Z = SS(q[0]); an[nm] = play(G, Z, q[1], q[2], q[3], an_o(q[0]), speed=q[4], z0=z0, z1=z1, kr=Z.k * .6, arm_w=.7, rot_k=.55 if nm == 'put_away' else 1.0, ev={'left': [(q[2], 'r')]})
    if I is not None:
        for n in ('inspect_empty', 'inspect_xmag', 'inspect_empty_xmag', 'inspect_01'):
            if n in an: an[n] = an['inspect']
    pp.save(pack, gid, G.geo); json.dump(G.anim, open(os.path.join(pack, 'assets/zone/animations', gid + '.animation.json'), 'w'), separators=(',', ':')); json.dump(d, open(p, 'w'), ensure_ascii=False, indent=1)
    print(gid, d.get('script_param') if tube else (d['reload']['feed'], d['reload']['cooldown']), 'bolt', d.get('bolt_action_time'), flush=True)

if __name__ == '__main__':
    root = sys.argv[2]; C = {}
    def SS(n):
        if n not in C: C[n] = pa.sources(os.path.join(root, 'animated_pistol/scene.gltf'), os.path.join(root, 'fps_pistol_animations/scene.gltf'))[0] if n == 'dj' else load(n, root)
        return C[n]
    for g in (sys.argv[3].split(',') if len(sys.argv) > 3 else CFG): build(sys.argv[1], g, SS)
