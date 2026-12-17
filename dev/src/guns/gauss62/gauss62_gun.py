"""gauss_gun() для «Изделия № 62» v2: кости, вспышки, анимация выстрела. В zone_guns.py: GUNS['gauss'] = Spec(gauss62_gun.make(globals()), ...)"""
import numpy as np, cv2
import gauss62
from val_anim import ch
OFF = 400.0                                     # вспышки спрятаны ниже кадра, выстрел поднимает их на место
TEX = (6144, 3072)
def leaf_times(name):
    """когда видна кость вспышки: [(от, до)], секунды от нажатия на спуск"""
    n = name.split('_')[0]; F = 0.033; out = []
    if n.startswith('arc'):                      # волна от казны (6) к дулу (0), потом редкие искры остывания
        k = int(n[3]); v = 'abc'.index(n[4]); t0 = 0.01 + (6 - k) * 0.025
        out = [(t0 + i * F, t0 + (i + 1) * F) for i in range(6) if (i + k) % 3 == v]
        out += [(t, t + F * 1.5) for j, t in enumerate((0.34, 0.42, 0.5, 0.6, 0.72, 0.86)) if (j * 3 + k * 2) % 7 < 2 and (j + k) % 3 == v]
    elif n.startswith('ring'): k = int(n[4]); out = [(0.01 + (6 - k) * 0.025, 0.4 + (6 - k) * 0.05)]
    elif n.startswith('muzzlefx'): v = 'abc'.index(n[-1]); out = [(0.17 + i * F, 0.17 + (i + 1) * F) for i in range(6) if i % 3 == v]
    elif n == 'railfx': out = [(0.13, 0.17), (0.2, 0.23)]
    elif n == 'boltfx': out = [(0.18, 0.36)]
    return out
def step(iv, L, on=(0, OFF, 0)):
    ks = [(0, [0, 0, 0])]
    for a, b in iv:
        if a - 0.001 > ks[-1][0]: ks.append((a - 0.001, [0, 0, 0]))
        ks += [(a, list(on)), (b - 0.002, list(on)), (b - 0.001, [0, 0, 0])]
    return ch(ks + [(L, [0, 0, 0])], False)
def make(zg):
    Gun, skeleton, add_hands = zg['Gun'], zg['skeleton'], zg['add_hands']; import gauss_anim
    ext, tex = gauss62.load(); AX, SY = gauss62.AX, gauss62.SY
    G = Gun(); skeleton(G, 'ak74m', SY); Bn = G.bones
    Bn['iron_view']['pivot'] = [0, SY, 13.0]; Bn['idle_view']['pivot'] = [3.3, 11.78, 15.0]
    for n, z in (('muzzle_default', -28.4), ('muzzle_pos', -28.6), ('muzzle_flash', -29.2)): Bn[n]['pivot'] = [0, AX, z]
    Bn['scope_pos']['pivot'] = [0, 9.42, 0.5]; Bn['laser_pos']['pivot'] = [-1.1, 7.4, -3.0]; Bn['shell']['pivot'] = [0.6, 8.4, -2.0]
    Bn['selector']['pivot'] = [1.0, 7.45, 4.5]; Bn['stock_default']['pivot'] = [0, 8.2, 8.48]
    for n, pv in (('refit_view', (34, 7.0, -5.0)), ('refit_scope_view', (10, 13.2, 8.0)), ('refit_laser_view', (-7, 6.5, -9.5)), ('refit_muzzle_view', (12, 7.4, -36))): Bn[n]['pivot'] = list(pv)
    for b in ext:
        if b in Bn: continue
        par = b.replace('_glow_illuminated', '') if b.endswith('_glow_illuminated') else 'barrel'
        G.bone(b, par, (0, 0, 0) if 'glow' in b else (0, AX, -17))
    h, w = TEX[1], TEX[0]; t = cv2.resize(tex, (w, h), interpolation=cv2.INTER_AREA); t[..., 3] = np.where(t[..., 3] > 127, 255, 0)
    G.ext = ext; G.ext_tex = t; A = gauss_anim.animations(); L = A['shoot']['animation_length']; B = A['shoot']['bones']
    for k in list(B):
        if k.startswith('arc') or k in ('bolt_fx', 'rail_fx'): del B[k]
    for b in list(ext):
        if not b.startswith(gauss62.FX): continue
        ext[b] = [(c[0] - [0, OFF, 0],) + tuple(c[1:]) for c in ext[b]]
        if b.startswith('boltfx'):
            B[b] = {'position': ch([(0, [0, 0, 0]), (0.179, [0, 0, 0]), (0.18, [0, OFF, 0]), (0.22, [0, OFF, -4]), (0.36, [0, OFF, -70]), (0.361, [0, 0, 0]), (L, [0, 0, 0])], False)}
        else: B[b] = {'position': step(leaf_times(b), L)}
    G.anims = A; gp = np.vstack([c[0] for c in ext['grip']]); add_hands(G, gp[:, 1].max(), gp[:, 2].min(), lh_dz=13.5)
    return G
