"""Анимации АК из «AK-74M Animations (BLENDER)» — LokitoBlu (модель оружия — FJH), CC BY 4.0: доставание, убирание, выстрел, перезарядки. Руки — наши.
  python3 ak_anim.py <пак> <ak-74m_animations_blender/scene.gltf> [ид,ид]     (на копии пака; затвор отделяется один раз)
Опора — середина магазина: движения магазина и левой кисти ложатся на магазин пушки, правая кисть на затворе — на рукоятку пушки."""
import sys, os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import pistol_anim as pa, packpatch as pp

K = 1.222                                     # px пушки на единицу исходника (943 мм = 46,1 px)
# carrier — куски кости lower, которые ездят с затвором (границы, см. tools/comps.py) или функция отбора; slide — ход, px; lo — сдвиг левой кисти у магазина
CFG = {
    'ak74m': dict(),
    'akm': dict(carrier=lambda C: (C[:, 0] < -0.8) & (C[:, 1] > 8.09) & (C[:, 1] < 8.63) & (C[:, 2] > -5.66) & (C[:, 2] < -5.3), slide=3.3),
    'rpk': dict(carrier=[((-1.85, 8.87, -5.81), (-0.89, 9.38, -5.29)), ((-1.03, 8.78, -7.35), (0.51, 10.29, -1.78))], slide=3.0, speed=(0.72, 0.83)),
    'rpk16': dict(carrier=[((-2.92, 7.77, -19.63), (0.91, 10.95, -2.82))], speed=(0.72, 0.83)),   # большие магазины — чуть медленнее
    'saiga': dict(carrier=[((-2.76, 8.82, -17.9), (0.81, 10.7, -2.26))]),
    'vityaz': dict(carrier=[((-2.27, 7.54, -12.83), (0.71, 10.04, 0.01))], slide=3.2),
    'an94': dict(carrier=[((-2.35, 8.94, -7.97), (-0.45, 9.8, -1.66))], slide=3.2),
}

def source(path):
    S = pa.Src(path, 'Gun_56', 'Slide_53', 'Magazine_51', {'left': 'l_wrist_15', 'right': 'r_wrist_42'}, {'left': 'l_forearm_21', 'right': 'r_forearm_47'}, ('Repose', 0.0), (-4.865, -6.9, 11.5), K)
    S.full = [('Reload_Complete', 2.07)]; S.level('Reload_Complete', 2.07); return S

def build(pack, gid, S):
    c = CFG[gid]; G = pa.Gun(pack, gid)
    if 'carrier' in c:
        q = c['carrier']; sel = (lambda C, _: q(C)) if callable(q) else pa.comp_sel(G, 'lower', q); print(gid, 'затвор: граней', pa.move_polys(G, 'lower', 'bolt', sel))
    M = np.array(G.B['mag_standard']['poly_mesh']['positions']); lo, hi = M.min(0), M.max(0); O = (lo + hi) / 2
    B = np.array(G.B['bolt']['poly_mesh']['positions']); h = B[B[:, 0] < B[:, 0].min() + 0.6].mean(0)
    k = S.k; Mx = pa.F @ S.R; T = lambda p: O + k * Mx @ (p - S.a)
    fist = S.frame('Reload_Complete', 1.93)['right'][0]                        # момент, когда рука взяла рукоятку: кулак — на ней, чуть снаружи
    away = {'right': h + np.array([-0.7, -0.3, 0.5]) - T(fist), 'left': np.array(c.get('lo', (max(0.0, (hi[0] - lo[0]) / 2 - 0.75), 0, 0)))}
    sl = c.get('slide', 3.16 * k); vt, ve = c.get('speed', (0.8, 0.93)); an = G.anim['animations']; kr = k * 0.9
    P = lambda *a, **q: pa.port(G, S, *a, O=O, away=away, **q)
    print(gid, 'опора', O.round(1), 'рукоятка', h.round(1), 'сдвиг правой', away['right'].round(2), 'левой', away['left'].round(2))
    tac = P('Reload_Fast', 0, 1.7667, speed=vt, mag=True, kr=kr); emp = P('Reload_Complete', 0, 2.8333, speed=ve, slide=sl, mag=True, kr=kr)
    an['draw'] = P('Draw', 0, 0.5, speed=1.0, z0=False, kr=kr); an['put_away'] = P('Not_Draw', 0, 0.3333, speed=0.85, z1=False, kr=kr)
    an['shoot'] = P('Shot', 0, 0.25, speed=1.0, slide=sl, hands=False, kr=kr)
    an['reload_tactical'] = tac; an['reload_empty'] = emp
    for n in ('reload_tactical', 'reload_empty'): an[n + '_xmag'] = an[n]
    pp.save(pack, gid, G.geo); json.dump(G.anim, open(os.path.join(pack, 'assets/zone/animations', gid + '.animation.json'), 'w'), separators=(',', ':'))
    p = os.path.join(pack, 'data/zone/data/guns', gid + '_data.json'); d = json.load(open(p))
    d['reload']['feed'] = {'tactical': round(1.27 / vt, 3), 'empty': round(2.2 / ve, 3)}; d['reload']['cooldown'] = {'tactical': tac['animation_length'], 'empty': emp['animation_length']}
    json.dump(d, open(p, 'w'), ensure_ascii=False, indent=1); print('   ', d['reload']['feed'], d['reload']['cooldown'])

if __name__ == '__main__':
    S = source(sys.argv[2])
    for g in (sys.argv[3].split(',') if len(sys.argv) > 3 else CFG): build(sys.argv[1], g, S)
