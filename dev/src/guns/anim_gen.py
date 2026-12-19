"""Свои анимации для всех пушек «Оружия Зоны»: доставание, убирание, переключение режима, перезарядки (обычная и с пустым
магазином, в т. ч. для увеличенных магазинов), осмотр, выстрел.
Руки в каждом ключе заданы явно и решаются той же кинематикой, что и поза покоя (handpose): первый и последний ключ —
ровно поза покоя, поэтому после анимации ничего не «телепортируется». Промежуточные позы решаются от предыдущей,
чтобы углы менялись плавно.
Магазины: старый — additional_magazine (TACZ рисует там копию магазина), новый — mag_and_bullet внутри mag_and_lefthand
(левая рука — дочерняя кость mag_and_lefthand и едет вместе с ним).
kind: 'under' — магазин снизу, 'top' — сверху (Bren), 'belt' — короб с лентой снизу (ПКП, M249), 'belt0' — лента без короба (MG 42)."""
import numpy as np
import handpose
from val_anim import ch

Z3 = [0, 0, 0]

def _bbox(G, bone):
    if bone not in G.ext: return None
    P = np.vstack([c[0] for c in G.ext[bone]]) * [-1, 1, 1]        # меши потом зеркалятся по x — переводим в систему костей
    return P.min(0), P.max(0)

def _section(G, z):
    """верх и полуширина ствольной коробки в сечении z (без магазина и рукояти)"""
    top, hw = None, 0.9
    for bone, chs in G.ext.items():
        if bone in ('mag_standard', 'grip'): continue
        for c in chs:
            T = c[0][c[3]]; ok = (T[:, :, 2].min(1) <= z + 0.4) & (T[:, :, 2].max(1) >= z - 0.4) & (np.abs(T[:, :, 0]).max(1) < 2.6)
            if ok.any():
                y = T[ok][:, :, 1].max(); top = y if top is None else max(top, y); hw = max(hw, np.abs(T[ok][:, :, 0]).max())
    return top, hw

def _cover_z(G):
    """передний и задний край крышки ствольной коробки (кость cover), если она есть"""
    if 'cover' not in G.ext: return None
    P = np.vstack([c[0] for c in G.ext['cover']]); return P[:, 2].min(), P[:, 2].max()

def _pose_ch(keys):
    """keys: [(t, поза)] → каналы кости руки"""
    return {'rotation': ch([(t, p['rotation']) for t, p in keys]), 'position': ch([(t, p['position']) for t, p in keys]),
            'scale': ch([(t, p['scale']) for t, p in keys])}

class Hands:
    def __init__(s, G):
        s.G = G; h = G.hand; s.h = h
        s.idleL, s.idleR = h['lp'], h['rp']
        s.x = h['lx']; s.xr = h['rx']
    def R(s, hand, sh=None, palm=(1, 0, 0)):
        p, s.xr = handpose.key_pose(s.G, 'right', hand, s.h['r_sh'] if sh is None else sh, palm, s.xr)
        return p
    def L(s, hand, sh=None, palm=(-0.3, 0.95, 0)):
        """поза левой руки с кистью в hand (система модели, кости в покое); решается от предыдущей"""
        p, s.x = handpose.key_pose(s.G, 'left', hand, s.h['l_sh'] if sh is None else sh, palm, s.x)
        return p
    def reset(s): s.x = s.h['lx']; s.xr = s.h['rx']

def _still(H, L):
    return {'lefthand': _pose_ch([(0, H.idleL), (L, H.idleL)]), 'righthand': _pose_ch([(0, H.idleR), (L, H.idleR)])}

def _draw(H):
    L = 0.8; B = _still(H, L)
    B['root'] = {'rotation': ch([(0, [-38, 12, 28]), (0.45, [4, -2, -3]), (0.62, [-1, 0, 1]), (L, Z3)]),
                 'position': ch([(0, [2, -9, 5]), (0.45, [0, 0.3, 0]), (0.62, [0, -0.1, 0]), (L, Z3)])}
    B['camera'] = {'rotation': ch([(0, [-1.5, 0, 0]), (0.45, [0.4, 0, 0]), (L, Z3)])}
    return {'loop': False, 'animation_length': L, 'bones': B}

def _put_away(H):
    L = 0.45; B = _still(H, L)
    B['root'] = {'rotation': ch([(0, Z3), (L, [-38, 12, 28])]), 'position': ch([(0, Z3), (L, [2, -9, 5])])}
    return {'loop': False, 'animation_length': L, 'bones': B}

def _switch(H):
    L = 0.5; B = _still(H, L)
    B['root'] = {'rotation': ch([(0, Z3), (0.12, [2, 3, -10]), (0.26, [2, 3, -10]), (0.3, [1.5, 3, -9]), (L, Z3)]),
                 'position': ch([(0, Z3), (0.12, [0.4, -0.3, 0]), (0.3, [0.4, -0.3, 0]), (L, Z3)])}
    B['selector'] = {'rotation': ch([(0, Z3), (0.22, Z3), (0.27, [12, 0, 0]), (L, [12, 0, 0])], False)}
    return {'loop': False, 'animation_length': L, 'bones': B}

def _inspect(H, mag_check):
    L = 4.4; B = _still(H, L)
    # показать левый бок (крен влево, поворот стволом вправо — приклад уходит от камеры), потом правый, в конце — взгляд сверху
    B['root'] = {'rotation': ch([(0, Z3), (0.2, [-4, -4, -8]), (0.55, [-10, -24, -42]), (1.6, [-11, -26, -46]), (2.1, [-14, -20, -30]),
                                 (2.5, [-22, 14, 44]), (3.3, [-24, 18, 50]), (3.8, [-10, 4, 8]), (L, Z3)]),
                 'position': ch([(0, Z3), (0.2, [0, -1.2, 0]), (0.55, [-0.3, -0.7, -1.0]), (1.6, [-0.2, -0.4, -1.0]), (2.1, [-0.6, -1.6, -1.0]),
                                 (2.5, [-0.8, -1.8, -0.4]), (3.3, [-0.6, -1.4, -0.3]), (3.8, [0, -0.6, 0]), (L, Z3)])}
    B['camera'] = {'rotation': ch([(0, Z3), (0.6, [0.3, 0.2, 0]), (2.3, [0.2, -0.2, 0]), (L, Z3)])}
    return {'loop': False, 'animation_length': L, 'bones': B}

def _shoot(kick=1.0, bolt=True):
    A = _shoot0(kick)
    if not bolt: A['bones'].pop('bolt')                       # помпа и продольно-скользящий затвор — затвор после выстрела вручную
    return A

def _bolt_pt(G):
    """рукоятка затвора: справа на коробке (система костей)"""
    h = G.hand; sy = G.bones['iron_view']['pivot'][1]; bb = _bbox(G, 'bolt')
    rtop, rhw = _section(G, h['grip_front_z'] - 3.5)
    rtop = min(rtop if rtop is not None else sy - 1.0, sy)
    if bb is not None: return np.array([bb[0][0] - 0.9, (bb[0][1] + bb[1][1]) / 2, (bb[0][2] + bb[1][2]) / 2])
    return np.array([-(rhw + 0.9), rtop - 1.3, h['grip_front_z'] - 4.5])

def _bolt_cycle(G, H):
    """продольно-скользящий затвор после выстрела: правая рука — рукоятку вверх, назад, вперёд, вниз (TACZ manual_action, анимация bolt)"""
    H.reset(); rsh = np.array(G.hand['r_sh'], float); b = _bolt_pt(G) + [-0.4, 0, 0]; L = 0.85
    k = lambda p: H.R(p, rsh + [0, 1, -1], (1, 0, 0))
    rh = [(0, H.idleR), (0.15, k(b)), (0.24, k(b + [-0.3, 1.0, 0])), (0.4, k(b + [-0.3, 1.0, 3.2])), (0.52, k(b + [-0.3, 1.0, 0])), (0.6, k(b)), (L, H.idleR)]
    return {'loop': False, 'animation_length': L, 'bones': {
        'righthand': _pose_ch(rh), 'lefthand': _pose_ch([(0, H.idleL), (L, H.idleL)]),
        'bolt': {'position': ch([(0, Z3), (0.24, Z3), (0.4, [0, 0, 3.2]), (0.52, Z3), (L, Z3)], False)},
        'root': {'rotation': ch([(0, Z3), (0.15, [2, 4, -8]), (0.4, [3, 5, -10]), (0.6, [2, 4, -8]), (L, Z3)]),
                 'position': ch([(0, Z3), (0.15, [0.3, -0.3, 0.2]), (0.6, [0.3, -0.3, 0.2]), (L, Z3)])}}}

def _pump(G, H):
    """помпа после выстрела: левая рука с цевьём (кость bolt) — назад и вперёд"""
    L = 0.55; back = [0, -0.1, 2.6]; ks = [(0, Z3), (0.08, Z3), (0.2, back), (0.27, back), (0.4, Z3), (L, Z3)]
    B = {'lefthand': _pose_ch([(0, H.idleL), (L, H.idleL)]), 'righthand': _pose_ch([(0, H.idleR), (L, H.idleR)]),
         'mag_and_lefthand': {'position': ch(ks)}, 'root': {'rotation': ch([(0, Z3), (0.2, [1.5, 0.5, -2]), (0.4, [0.5, 0, -0.5]), (L, Z3)])}}
    if 'bolt' in G.ext: B['bolt'] = {'position': ch(ks, False)}
    return {'loop': False, 'animation_length': L, 'bones': B}

def _shoot0(kick=1.0):
    return {'loop': False, 'animation_length': 0.3, 'bones': {
        'bolt': {'position': ch([(0, Z3), (0.025, [0, 0, 1.9]), (0.075, Z3), (0.3, Z3)], False)},
        'root': {'position': ch([(0, Z3), (0.03, [0, 0.08 * kick, 0.45 * kick]), (0.12, [0, 0.02, 0.1]), (0.3, Z3)]),
                 'rotation': ch([(0, Z3), (0.03, [1.1 * kick, 0.2, 0.3]), (0.14, [0.2, 0, 0]), (0.3, Z3)])}}}

def _reload(G, H, kind, empty):
    """перезарядка: левая рука берёт магазин, вынимает, уходит к подсумку, вставляет новый, (пустой) — передёргивает затвор"""
    H.reset(); h = G.hand
    mb = _bbox(G, 'mag_standard')
    bb = _bbox(G, 'bolt')
    lsh = np.array(h['l_sh'], float)
    sy = G.bones['iron_view']['pivot'][1]
    zc = h['grip_front_z'] - 3.5
    rtop, rhw = _section(G, zc)
    if rtop is None: rtop = sy - 1.0
    rtop = min(rtop, sy)
    if bb is not None: bolt = np.array([bb[0][0] - 0.9, (bb[0][1] + bb[1][1]) / 2, (bb[0][2] + bb[1][2]) / 2])
    else: bolt = np.array([-(rhw + 0.9), rtop - 1.3, h['grip_front_z'] - 4.5])      # рукоятка затвора — справа на коробке
    cover = np.array([0.3, rtop - 1.2, zc])                                         # крышка ствольной коробки (кисть над ней)
    hand = []                                                                     # (t, поза левой руки)
    mal_p, mal_r = [(0, Z3)], [(0, Z3)]                                          # mag_and_lefthand
    add_p, add_r, add_s = [(0, Z3)], [(0, Z3)], [(0, [1, 1, 1])]                 # старый магазин
    mab_s = [(0, [1, 1, 1])]                                                       # новый магазин
    root_r, root_p = [(0, Z3)], [(0, Z3)]
    bolt_p = [(0, Z3)]
    t = 0.0
    hand.append((0, H.idleL))
    if mb is not None:
        lo, hi = mb; c = (lo + hi) / 2; hgt = hi[1] - lo[1]; hw = (hi[0] - lo[0]) / 2
        top = kind == 'top'
        tilt = [0, -4, 16] if top else [0, -4, -18]
        root_r.append((0.3, tilt)); root_p.append((0.3, [1, -1.2, 0.5]))
        if top:   # сверху: берём за верх магазина, тянем вверх
            grab = [c[0] + 0.3, hi[1] + 1.4, c[2]]; palm = (0, -1, 0); sh = lsh + [3, 8, 2]
            pull = np.array([0, hgt * 0.45 + 1.2, 0]); pouch = np.array([7, -4, 8])
        else:     # снизу: берём сбоку-снизу, тянем вниз
            grab = [hw + 1.2, lo[1] + hgt * 0.35, c[2]]; palm = (-1, 0.15, 0); sh = lsh + [0, -2, 2]
            pull = np.array([0, -(hgt * 0.45 + 1.2), 0.4]); pouch = np.array([2.5, -16, 7])
        g = H.L(grab, sh, palm)
        hand.append((0.32, g))
        mab_s += [(0.33, [1, 1, 1]), (0.34, [0, 0, 0])]                            # подменяем на копию: старый — additional_magazine
        G_t = 0.4
        if empty:   # пустой: защёлка — магазин падает сам, рука идёт к подсумку
            add_p += [(G_t, Z3), (G_t + 0.08, (pull * 0.5).tolist()), (G_t + 0.3, (pull * 2.5 + [0.5, -14 if not top else 0, -2]).tolist())]
            add_r += [(G_t, Z3), (G_t + 0.3, [-40 if not top else 30, 8, 0])]
            add_s += [(G_t + 0.3, [1, 1, 1]), (G_t + 0.31, [0, 0, 0])]
            mal_p += [(G_t, Z3), (0.8, pouch.tolist()), (1.0, pouch.tolist())]
            mal_r += [(G_t, Z3), (0.8, [-10, 0, 8]), (1.0, [-10, 0, 8])]
        else:       # обычная: рука вынимает старый магазин и уносит его к подсумку
            add_p += [(G_t, Z3), (0.55, pull.tolist()), (0.8, pouch.tolist())]
            add_r += [(G_t, Z3), (0.55, [4, 0, 0]), (0.8, [-10, 0, 8])]
            add_s += [(0.8, [1, 1, 1]), (0.81, [0, 0, 0])]
            mal_p += [(G_t, Z3), (0.55, pull.tolist()), (0.8, pouch.tolist()), (1.0, pouch.tolist())]
            mal_r += [(G_t, Z3), (0.55, [4, 0, 0]), (0.8, [-10, 0, 8]), (1.0, [-10, 0, 8])]
        mab_s += [(0.85, [0, 0, 0]), (0.86, [1, 1, 1])]                            # в подсумке — уже новый
        hand.append((1.0, g))
        mal_p += [(1.2, (pull * 1.3 + [0, 0, -0.6]).tolist()), (1.32, (pull * 0.3).tolist()), (1.4, Z3), (1.45, (-pull * 0.06).tolist()), (1.52, Z3)]
        mal_r += [(1.2, [14 if not top else -10, 0, 0]), (1.4, Z3)]
        hand.append((1.52, g))
        root_r += [(1.0, [tilt[0] + 5, tilt[1], tilt[2] + 1]), (1.4, [tilt[0] + 3, tilt[1], tilt[2] - 1]), (1.5, tilt)]
        root_p += [(1.4, [1, -1.0, 0.5]), (1.5, [1, -1.2, 0.5])]
        t = 1.52
        if top:   # от верхнего магазина к цевью — снаружи слева, а не сквозь коробку
            hand.append((1.72, H.L([c[0] + 4.5, lo[1] - 1.5, c[2] + 1], lsh + [3, 3, 2], (-1, 0, 0)))); t = 1.72
    cov_r = None
    if kind.startswith('belt'):   # пулемёт: открыть крышку, (сменить короб с лентой), уложить ленту, закрыть ударом ладони
        up = lsh + [2, -0.5, -1]                                                 # плечо низко слева — рука к крышке снизу, не через весь экран
        cz = _cover_z(G); cvp = np.array([0.3, rtop - 1.2, cz[1] - 1.2]) if cz else cover    # за задний край крышки
        T0 = 0.78
        for L_ in (hand, mal_p, mal_r, add_p, add_r, add_s, mab_s, root_r, root_p):   # смена короба — после открытия крышки
            L_[:] = [(k if k == 0 else k + T0, v) for k, v in L_]
        t = t + T0 if mb is not None else T0
        A_ = -62                                                                  # крышка открыта (поворот у переднего края)
        cv = H.L(cvp + [0, 1.5, 0], up, (0, -1, 0)); cvo = H.L(cvp + [0, 4.6, 1.2], up + [0, 2, 0], (0, -0.4, 0.9))
        hand += [(0.28, cv), (0.36, cv), (0.58, cvo)]
        root_r += [(0.28, [3, -6, -14]), (0.6, [3, -6, -14])]; root_p += [(0.28, [1, -1.6, 0.3]), (0.6, [1, -1.6, 0.3])]
        if mb is not None: hand.append((0.7, H.L(cvp + [rhw + 3.0, -2.0, 1.5], lsh + [0, 2, 1], (-1, 0, 0))))   # к коробу — снаружи слева
        cov_r = [(0, Z3), (0.36, Z3), (0.58, [A_, 0, 0]), (0.64, [A_ + 4, 0, 0]), (0.68, [A_, 0, 0])]
        hand.append((t + 0.3, H.L(cover + [0, 1.4, -0.5], up, (0, -1, 0))))          # укладывает ленту в лоток
        hand.append((t + 0.5, H.L(cover + [-0.4, 1.4, -1.5], up, (0, -1, 0))))
        hand.append((t + 0.7, H.L(cvp + [0, 4.8, 1.2], up + [0, 2, 0], (0, -0.4, 0.9))))   # к открытой крышке
        hand.append((t + 0.88, H.L(cvp + [0, 2.4, 0], up, (0, -1, 0))))
        hand.append((t + 0.94, H.L(cvp + [0, 1.4, 0], up, (0, -1, 0))))               # хлоп
        cov_r += [(t + 0.7, [A_, 0, 0]), (t + 0.9, [-6, 0, 0]), (t + 0.94, Z3)]
        root_r += [(t + 0.3, [3, -6, -14]), (t + 0.88, [3, -6, -14]), (t + 0.94, [5, -6, -12]), (t + 1.05, [3, -6, -14])]
        root_p += [(t + 0.3, [1, -1.6, 0.3]), (t + 0.94, [1, -1.9, 0.3]), (t + 1.05, [1, -1.6, 0.3])]
        hand.append((t + 1.15, H.L(cvp + [rhw + 4.5, 0.0, 2.0], lsh + [0, 2, 1], (-1, 0, 0))))   # наружу влево, не сквозь коробку
        t += 1.2
        for L_ in (hand, root_r, root_p): L_.sort(key=lambda kv: kv[0])
    rh = [(0, H.idleR)]
    if empty and getattr(G, 'pistol', False):   # пистолет: левая рука сверху хватает затвор-кожух сзади, оттягивает и отпускает
        bb2 = _bbox(G, 'bolt'); zr = bb2[1][2] - 0.6 if bb2 is not None else h['grip_front_z'] + 1.0
        yt = (bb2[1][1] if bb2 is not None else rtop) + 0.9; up = lsh + [2, 3, 0]
        k = H.L([0.2, yt, zr], up, (0, -1, 0)); k2 = H.L([0.2, yt, zr + 1.8], up, (0, -1, 0))
        hand += [(t + 0.3, k), (t + 0.36, k), (t + 0.48, k2), (t + 0.52, k2)]
        bolt_p += [(t + 0.36, Z3), (t + 0.48, [0, 0, 1.8]), (t + 0.52, [0, 0, 1.8]), (t + 0.56, Z3)]
        root_r += [(t + 0.3, [6, -4, -10]), (t + 0.48, [8, -4, -12]), (t + 0.6, [6, -4, -10])]
        t += 0.6
    elif empty or kind.startswith('belt'):   # затвор справа: правая рука отпускает рукоять, дёргает рукоятку затвора и возвращается
        hand.append((t + 0.25, H.idleL))
        rsh = np.array(h['r_sh'], float)
        rh.append((t, H.idleR))
        b = H.R(bolt + [-0.4, 0, 0], rsh + [0, 1, -1], (1, 0, 0)); rh += [(t + 0.3, b), (t + 0.4, b)]
        rh.append((t + 0.5, H.R(bolt + [-0.4, 0, 2.4], rsh + [0, 1, 0], (1, 0, 0))))
        rh += [(t + 0.95, H.idleR)]
        bolt_p += [(t + 0.4, Z3), (t + 0.5, [0, 0, 2.4]), (t + 0.53, [0, 0, 2.4]), (t + 0.58, Z3)]
        root_r += [(t + 0.3, [4, 10, -26]), (t + 0.5, [6, 10, -25]), (t + 0.62, [4, 10, -26])]
        root_p += [(t + 0.3, [0.5, -0.5, 0]), (t + 0.5, [0.5, -0.3, 0.4]), (t + 0.62, [0.5, -0.5, 0])]
        t += 0.62
    end = t + 0.5 if len(rh) == 1 else t + 0.4; L = end + 0.15
    hand.append((end, H.idleL)); hand.append((L, H.idleL))
    root_r += [(end, Z3), (L, Z3)]; root_p += [(end, Z3), (L, Z3)]
    B = {'lefthand': _pose_ch(hand), 'righthand': _pose_ch(rh + [(L, H.idleR)]),
         'root': {'rotation': ch(root_r), 'position': ch(root_p)},
         'camera': {'rotation': ch([(0, Z3), (0.3, [0.4, 0, -0.3]), (max(1.4, end - 0.5), [0.5, 0.1, -0.2]), (L, Z3)])}}
    if mb is not None:
        for k in (mal_p, add_p): k.append((L, Z3))
        for k in (mal_r, add_r): k.append((L, Z3))
        B['mag_and_lefthand'] = {'position': ch(mal_p), 'rotation': ch(mal_r)}
        B['additional_magazine'] = {'position': ch(add_p, False), 'rotation': ch(add_r, False), 'scale': ch(add_s + [(L, [0, 0, 0])], False)}
        B['mag_and_bullet'] = {'scale': ch(mab_s + [(L, [1, 1, 1])], False)}
        o = T0 if kind.startswith('belt') else 0
        B['mag_release'] = {'rotation': ch([(0, Z3), (0.34 + o, Z3), (0.38 + o, [-35, 0, 0]), (0.5 + o, [-35, 0, 0]), (0.56 + o, Z3), (L, Z3)], False)}
    if cov_r and 'cover' in G.ext: B['cover'] = {'rotation': ch(cov_r + [(L, Z3)], False)}
    if len(bolt_p) > 1: B['bolt'] = {'position': ch(bolt_p + [(L, Z3)], False)}
    return {'loop': False, 'animation_length': round(L, 4), 'bones': B}

def _at(chn, t):
    """значение канала в момент t (линейно между ключами)"""
    if isinstance(chn, list): return np.array(chn, float)
    ks = sorted((float(k), np.array(v['post'] if isinstance(v, dict) and 'post' in v else v, float)) for k, v in chn.items())
    if t <= ks[0][0]: return ks[0][1]
    for (t0, a), (t1, b) in zip(ks, ks[1:]):
        if t <= t1: return a + (b - a) * (t - t0) / max(t1 - t0, 1e-9)
    return ks[-1][1]

def pin_shoulders(G, A, step=0.1):
    """оружие в анимации поворачивается (root), а плечи — у камеры: кисти остаются там, куда их несёт оружие,
    плечи — где были бы без поворота; руки перерешиваются через каждые step секунд"""
    bones = {k: {'pivot': v['pivot'], 'parent': v.get('parent')} for k, v in G.bones.items()}
    fk = handpose.FK(bones)
    B = A['bones']; L = A['animation_length']
    if 'root' not in B: return A
    ts = sorted(set([round(x, 3) for x in np.arange(0, L, step)] + [round(L, 4)] +
                    [round(float(k), 4) for b in ('root', 'lefthand', 'righthand') if b in B for c in B[b].values() if isinstance(c, dict) for k in c]))
    for side in ('left', 'right'):
        n = side + 'hand'; x = G.hand['lx' if side == 'left' else 'rx']; keys = []
        for t in ts:
            pose = {b: {c: _at(B[b][c], t).tolist() for c in B[b]} for b in ('root', 'mag_and_lefthand', n) if b in B}
            if np.allclose(pose['root'].get('rotation', Z3), 0, atol=0.05) and np.allclose(pose['root'].get('position', Z3), 0, atol=0.02):
                keys.append((t, pose[n])); continue                    # оружие на месте — поза как есть
            h, _, p = fk.arm(side, pose)                                 # кисть вместе с оружием
            nr = {k: v for k, v in pose.items() if k != 'root'}
            _, sh, _ = fk.arm(side, nr)                                  # плечо — как без поворота
            np_, f, _, _, x = handpose.solve(bones, side, h, sh, p, x, base=pose)
            keys.append((t, np_))
        B[n] = _pose_ch(keys)
    return A

def _tube(G, H, pump=False):
    """ружьё с подствольным магазином (скрипт TACZ m1014): reload_intro(_empty) → reload_loop / reload_loop_2 (по 1 / 2 патрона) → reload_end.
    Патрон в руке — mag_standard (едет с mag_and_lefthand), патрон у окна выброса — shell_port."""
    H.reset(); h = G.hand; lsh = np.array(h['l_sh'], float); rsh = np.array(h['r_sh'], float)
    c = G._shell_hand; e = G._shell_port
    hp = c + [0, -0.75, 0.6]                                                    # кисть под патроном, ладонью вверх
    g = H.L(hp, lsh + [1, -1, 1], (-0.25, 1, 0))
    pouch = [3.2, -15, 6]; tilt = [-6, -14, -40]; tpos = [1.5, 0.5, 0.5]   # набок и выше — окно снизу видно
    def shell_s(keys): return {'scale': ch(keys, False)}
    A = {}
    # вступление: рука с цевья — к подсумку, ружьё — набок
    L = 0.5
    A['reload_intro'] = {'loop': False, 'animation_length': L, 'bones': {
        'lefthand': _pose_ch([(0, H.idleL), (L, g)]), 'righthand': _pose_ch([(0, H.idleR), (L, H.idleR)]),
        'mag_and_lefthand': {'position': ch([(0, Z3), (0.12, [0.8, -1, 0.3]), (L, pouch)])},
        'mag_and_bullet': shell_s([(0, [0, 0, 0]), (L - 0.05, [0, 0, 0]), (L, [1, 1, 1])]), 'shell_port': shell_s([(0, [0, 0, 0]), (L, [0, 0, 0])]),
        'root': {'rotation': ch([(0, Z3), (0.4, tilt), (L, tilt)]), 'position': ch([(0, Z3), (0.4, tpos), (L, tpos)])}}}
    # пустое: патрон — в окно выброса сверху, ладонью закрыть затвор, потом как обычно
    H.reset(); L = 1.55
    so = lsh + [0, -2, 2]                                                         # плечо низко — рука снизу-слева, не через весь экран
    over = H.L(e + [0.6, 1.5, 0.6], so, (0.3, -1, 0)); over2 = H.L(e + [0.4, 0.8, 0.4], so, (0.3, -1, 0))
    slap = H.L(e + [0.4, 1.0, -1.4], so, (0.6, -0.5, 0.6)); g2 = H.L(hp, lsh + [1, -1, 1], (-0.25, 1, 0))
    roll_e = [-4, 10, 38]
    if pump:   # помповое: патрон в окно, рука на цевьё — передёрнуть, потом набок и к подсумку
        L = 1.95; back = [0, -0.1, 2.6]; pk = [(0, Z3), (1.2, Z3), (1.32, back), (1.38, back), (1.5, Z3)]
        A['reload_intro_empty'] = {'loop': False, 'animation_length': L, 'bones': {
            'lefthand': _pose_ch([(0, H.idleL), (0.5, over), (0.72, over), (0.86, over2), (0.98, over2), (1.15, H.idleL), (1.5, H.idleL), (L, g2)]),
            'righthand': _pose_ch([(0, H.idleR), (L, H.idleR)]),
            'mag_and_lefthand': {'position': ch(pk + [(1.6, [0.8, -1, 0.3]), (L, pouch)])},
            'mag_and_bullet': shell_s([(0, [0, 0, 0]), (L - 0.05, [0, 0, 0]), (L, [1, 1, 1])]),
            'shell_port': {'scale': ch([(0, [0, 0, 0]), (0.5, [0, 0, 0]), (0.51, [1, 1, 1]), (0.95, [1, 1, 1]), (0.96, [0, 0, 0]), (L, [0, 0, 0])], False),
                           'position': ch([(0, [0, 1.2, 0.2]), (0.72, [0, 1.2, 0.2]), (0.9, [0, -0.3, 0]), (L, [0, -0.3, 0])], False)},
            'root': {'rotation': ch([(0, Z3), (0.4, roll_e), (1.0, roll_e), (1.2, Z3), (1.32, [1.5, 0.5, -2]), (1.5, Z3), (1.85, tilt), (L, tilt)]),
                     'position': ch([(0, Z3), (0.4, [-0.5, -0.8, 0.3]), (1.0, [-0.5, -0.8, 0.3]), (1.2, Z3), (1.85, tpos), (L, tpos)])}}}
        if 'bolt' in G.ext: A['reload_intro_empty']['bones']['bolt'] = {'position': ch(pk + [(L, Z3)], False)}
    else: A['reload_intro_empty'] = {'loop': False, 'animation_length': L, 'bones': {
        'lefthand': _pose_ch([(0, H.idleL), (0.5, over), (0.72, over), (0.86, over2), (0.98, over2), (1.08, slap), (1.14, slap), (L, g2)]),
        'righthand': _pose_ch([(0, H.idleR), (L, H.idleR)]),
        'mag_and_lefthand': {'position': ch([(0, Z3), (1.14, Z3), (1.2, [0.8, -1, 0.3]), (L, pouch)])},
        'mag_and_bullet': shell_s([(0, [0, 0, 0]), (L - 0.05, [0, 0, 0]), (L, [1, 1, 1])]),
        'shell_port': {'scale': ch([(0, [0, 0, 0]), (0.5, [0, 0, 0]), (0.51, [1, 1, 1]), (0.95, [1, 1, 1]), (0.96, [0, 0, 0]), (L, [0, 0, 0])], False),
                       'position': ch([(0, [0, 1.2, 0.2]), (0.72, [0, 1.2, 0.2]), (0.9, [0, -0.3, 0]), (L, [0, -0.3, 0])], False)},
        'bolt': {'position': ch([(0, [0, 0, 2.4]), (1.08, [0, 0, 2.4]), (1.12, Z3), (L, Z3)], False)},
        'root': {'rotation': ch([(0, Z3), (0.4, roll_e), (1.0, roll_e), (1.12, [-2, 4, 22]), (1.45, tilt), (L, tilt)]),
                 'position': ch([(0, Z3), (0.4, [-0.5, -0.8, 0.3]), (1.0, [-0.5, -0.8, 0.3]), (1.45, tpos), (L, tpos)])}}}
    def push(t0):    # от подсумка — под ружьё, вверх в окно и большим пальцем вперёд
        return [(t0 + 0.26, [0.3, -1.6, 1.0]), (t0 + 0.36, Z3), (t0 + 0.44, [0, 0.75, -1.7]), (t0 + 0.47, [0, 0.8, -1.9])]
    def loop(n):
        T = 0.6; L = T * n; pos = [(0, pouch)]; sc = [(0, [1, 1, 1])]
        for i in range(n):
            t0 = T * i; pos += push(t0) + [(t0 + T, pouch)]; sc += [(t0 + 0.47, [1, 1, 1]), (t0 + 0.48, [0, 0, 0]), (t0 + T - 0.02, [0, 0, 0]), (t0 + T, [1, 1, 1])]
        rr = [(0, tilt)] + [(T * i + 0.44, [tilt[0] + 1.5, tilt[1], tilt[2] - 2]) for i in range(n)] + [(L, tilt)]
        return {'loop': False, 'animation_length': L, 'bones': {
            'lefthand': _pose_ch([(0, g), (L, g)]), 'righthand': _pose_ch([(0, H.idleR), (L, H.idleR)]),
            'mag_and_lefthand': {'position': ch(pos)}, 'mag_and_bullet': shell_s(sc), 'shell_port': shell_s([(0, [0, 0, 0]), (L, [0, 0, 0])]),
            'root': {'rotation': ch(rr), 'position': ch([(0, tpos), (L, tpos)])}}}
    A['reload_loop'] = loop(1); A['reload_loop_2'] = loop(2)
    L = 0.5
    A['reload_end'] = {'loop': False, 'animation_length': L, 'bones': {
        'lefthand': _pose_ch([(0, g), (L, H.idleL)]), 'righthand': _pose_ch([(0, H.idleR), (L, H.idleR)]),
        'mag_and_lefthand': {'position': ch([(0, pouch), (0.36, [0.8, -1, 0.3]), (L, Z3)])},
        'mag_and_bullet': shell_s([(0, [0, 0, 0]), (L, [0, 0, 0])]), 'shell_port': shell_s([(0, [0, 0, 0]), (L, [0, 0, 0])]),
        'root': {'rotation': ch([(0, tilt), (0.4, Z3), (L, Z3)]), 'position': ch([(0, tpos), (0.4, Z3), (L, Z3)])}}}
    G.tube_param = {'intro_empty': A['reload_intro_empty']['animation_length'], 'intro': 0.5, 'loop': 0.6, 'loop_2': 1.2, 'ending': 0.5,
                    'intro_empty_feed': 0.95, 'loop_feed': 0.45, 'loop_feed_2': 1.05}
    if pump:
        G.tube_param = {k: G.tube_param[k] for k in ('intro_empty', 'intro', 'loop', 'ending', 'loop_feed')}
        G.tube_param.update(intro_empty_feed=1.0, bolt_time=0.55, bolt_feed_time=0.3)
        A.pop('reload_loop_2'); A['bolt'] = _pump(G, H)
    return A

def animations(G, kind='under', keep=()):
    """все анимации с руками; keep — имена, которые у пушки свои (например, выстрел гаусса)"""
    H = Hands(G)
    A = {'draw': _draw(H), 'put_away': _put_away(H), 'switch_auto': _switch(H), 'switch_semi': _switch(H),
         'inspect': _inspect(H, True), 'inspect_empty': _inspect(H, True), 'shoot': _shoot(1.6 if kind.startswith('belt') else 1.0)}
    act = getattr(G, 'action', '')                            # 'pump' — помпа, 'bolt' — продольно-скользящий затвор
    if act in ('pump', 'bolt'): A['shoot'] = _shoot(1.0, bolt=False)
    if act == 'bolt': A['bolt'] = _bolt_cycle(G, H)
    if kind == 'tube':
        A.update(_tube(G, H, act == 'pump')); names = [n for n in ('reload_intro', 'reload_intro_empty', 'reload_loop', 'reload_loop_2', 'reload_end', 'bolt') if n in A]
        A['inspect_01'] = A['inspect']
        A['static_idle'] = dict(G.anims['static_idle']); A['static_idle']['bones'] = dict(A['static_idle']['bones'],
            mag_and_bullet={'scale': [0, 0, 0]}, shell_port={'scale': [0, 0, 0]})
    else:
        A['reload_tactical'] = _reload(G, H, kind, False)
        A['reload_empty'] = _reload(G, H, kind, True); names = ['reload_tactical', 'reload_empty'] + (['bolt'] if 'bolt' in A else [])
    for n in ['draw', 'put_away', 'switch_auto', 'switch_semi', 'inspect', 'inspect_empty'] + names:
        A[n] = pin_shoulders(G, A[n])
    for n in ('reload_tactical', 'reload_empty', 'inspect', 'inspect_empty'):
        if n in A: A[n + '_xmag'] = A[n]
    for n in keep: A.pop(n, None)
    return A
