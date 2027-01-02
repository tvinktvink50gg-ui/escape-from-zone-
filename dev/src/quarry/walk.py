"""Проверка проходов по готовой карте: можно ли дойти пешком (без прыжков через вещи) от точки до точки."""
import numpy as np, pickle, sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/../map18")
from collections import deque
FLAT = 'free shelf_tools shelf_folders shelf_service shelf_meds shelf_empty key_board notice_board jars pots books lamp_kerosene mattress clothes boots_pair rug_runner toys chair_over scarecrow mailbox curtain clock_wall photos_wall calendar_wall mirror_wall poster_1 poster_2 poster_3 broom tools_lean ladder_lean shelf_jars shelf_books shelf_dishes radiator sign_village clothesline remains remains_sitting body_tarp papers cans bottles leaves_pile shells candles glass_floor cardboard boards_torn boards_window cable_floor bricks_scatter rubble_small'.split()
WD = '/home/claude/w/' + os.environ.get('KARTA', 'quarry'); A = np.load(WD + '/A.npy'); st, be, loot, hi = pickle.load(open(WD + '/S.pkl', 'rb'))
NZ_, NX_ = A.shape[1:]
def kind(n, p):
    if n in ('minecraft:air', 'minecraft:light', 'minecraft:chain') or n.startswith('stalflora') or n.startswith('stalunder:lamp') or n in ('stalunder:cable',) or 'door' in n or n == 'stalloot:gate' or n == 'staldecor:rails' or n.startswith(('stalprops:decal', 'stalhouse:debris', 'stalhouse:hatch', 'stalhouse:veranda')) or n[10:] in FLAT: return 0
    if n in ('minecraft:ladder',): return 2
    if n == 'staldecor:decor' or n in ('staldecor:railing', 'minecraft:iron_bars', 'stalunder:pipe') or 'pane' in n and 'panel' not in n: return 3
    return 1
K = np.array([kind(n, dict(p)) for n, p in st], np.uint8)[A]
for e in be.values():
    for (x, y, z), v in e.items():
        if (v.get('i') == 'carpet' or str(v.get('i')).startswith('body_') and v.get('i') != 'body_cart') and 0 <= x < A.shape[2] and 0 <= z < A.shape[1]: K[y, z, x] = 0          # по ковру ходят
import math
for e in be.values():                                                                 # палатка: внутри можно ходить, вход спереди
    for (x, y, z), v in e.items():
        if v.get('i') == 'tent_army' and 0 <= x < A.shape[2] and 0 <= z < A.shape[1]:
            c = v.get('c'); c = [b - 256 if b > 127 else b for b in c[1]] if c else (0, 0, 0); w = math.radians(int(getattr(v['a'], 'v', v['a'])) * 5); lx, lz = c[0] * math.cos(w) - c[2] * math.sin(w), c[0] * math.sin(w) + c[2] * math.cos(w)
            if abs(lx) < 2.1 - .4 * c[1] and (lz > 2.4 and abs(lx) < .8 or -2.7 < lz <= 2.4) and c[1] < 2: K[y, z, x] = 0
DI = ((1, 0, 1), (-1, 0, 2), (0, 1, 4), (0, -1, 8)); FM = dict(east=1, west=2, south=4, north=8); CW = dict(north='west', west='south', south='east', east='north'); OP = {1: 2, 2: 1, 4: 8, 8: 4}
def thin(n, p):                                                                       # стены хат — 3/16 у края клетки: рядом с ними в той же клетке можно пройти
    if not n.startswith(('stalhouse:wall_', 'stalhouse:part_', 'stalhouse:window_')) and not n.startswith('stalhouse:veranda') or n.startswith('stalhouse:veranda') and not n.endswith('_rail'): return 0
    return FM[p['facing']] | (FM[CW[p['facing']]] if p.get('corner') == 'true' else 0)
M = np.array([thin(n, dict(p)) for n, p in st], np.uint8)[A]; K[M > 0] = 0; F_ = (K == 1) | np.array([thin(n, dict(p)) > 0 and dict(p).get('ceil') == 'true' for n, p in st])[A]
for k, (n, p) in enumerate(st):                                                       # перегородка с ext продолжается в соседней клетке
    p = dict(p)
    if p.get('ext', '0') != '0':
        for bit, d in ((1, CW[p['facing']]), (2, {v: k_ for k_, v in CW.items()}[p['facing']])):
            if int(p['ext']) & bit: Y_, Z_, X_ = np.nonzero(A == k); dx, dz = next((a, b) for a, b, m in DI if m == FM[d]); M[Y_, Z_ + dz, X_ + dx] |= FM[p['facing']]
SL = np.array([n.endswith('_slab') and dict(p).get('type') == 'bottom' or n.endswith('_layer') and dict(p)['layers'] != '8' for n, p in st])[A]; K[SL] = 0                 # ступень в полблока: стоят в той же клетке
def reach(s, lim=3_000_000):
    seen = {s}; q = deque([s])
    while q and len(seen) < lim:
        x, y, z = q.popleft()
        for dx, dz, m in DI:
            if (M[y, z, x] | M[y + 1, z, x]) & m: continue
            for dy in (0, 1, -1, -2):
                a, b, c = x + dx, y + dy, z + dz
                if not (0 <= a < NX_ and 0 <= c < NZ_): continue
                if K[b, c, a] in (1, 3) or K[b + 1, c, a] in (1, 3) or not (F_[b - 1, c, a] or SL[b, c, a]) or SL[b + 1, c, a]: continue
                if (M[b, c, a] | M[b + 1, c, a]) & OP[m]: continue
                if dy == 1 and K[y + 2, z, x] in (1, 3): continue
                if dy < 0 and any(K[y + t, c, a] in (1, 3) for t in range(2)): continue
                if (a, b, c) not in seen: seen.add((a, b, c)); q.append((a, b, c))
                break
        if K[y, z, x] == 2 or K[y + 1, z, x] == 2:
            p = (x, y + 1, z)
            if K[y + 2, z, x] not in (1, 3) and p not in seen: seen.add(p); q.append(p)
    return seen
def near(S, x, y, z, r=3): return any((x + a, y + b, z + c) in S for a in range(-r, r + 1) for b in range(-1, 2) for c in range(-r, r + 1))
if __name__ == '__main__':
    P_ = json.load(open(WD + '/points.json')) if os.path.exists(WD + '/points.json') else dict(start=[256, 440], pts=None)      # своя карта пишет, откуда идти и что проверить
    x, z = P_['start']; S = reach((x, int(hi[z, x]) + 1, z)); print('клеток', len(S)); H_ = lambda x, z: (x, hi[z, x] + 1, z); B = lambda x, z, y=75: (x - 130, y, z - 93)
    for n, *p in P_['pts'] if P_['pts'] is not None else (('въезд', *H_(170, 455)), ('АБК 1', 211, 101, 383), ('АБК 2', 211, 106, 383), ('АБК 3', 211, 111, 383), ('гараж', 294, 101, 345), ('мехцех', 218, 101, 330), ('котельная', 198, 101, 283), ('склад', 300, 101, 284), ('фабрика низ', 399, 101, 216), ('фабрика 2', 401, 111, 216), ('фабрика 3', 401, 120, 212), ('станция', 358, 101, 205), ('дно', *H_(500, 400)), ('у ротора', *H_(478, 372)), ('бытовка на дне', *H_(560, 350)), ('шлюз Б', *B(722, 454)), ('галерея', *B(760, 454)), ('командный', *B(748, 436)), ('ЭВМ', *B(777, 441)), ('машинный мостки', *B(808, 440)), ('машинный низ', *B(800, 446, 70)), ('ФВУ', *B(837, 442)), ('казарма', *B(750, 470)), ('столовая', *B(772, 471)), ('мед', *B(789, 470)), ('оружейная', *B(808, 468)), ('склад б', *B(830, 474)), ('туалет', *B(742, 481)), ('офицерская', *B(758, 482)), ('лифтовый холл', *B(801, 490)), ('верх лестницы', *B(800, 496, 101)), ('портал', *B(800, 512, 101)), ('перед порталом', *B(800, 540, 101)), ('деревня', *H_(306, 590)), ('юг', *H_(306, 644)), ('кордон', *H_(676, 640)), ('кладбище техники', *H_(485, 503)), ('геологи', *H_(485, 606)), ('насосная', 458, hi[227, 458] + 1, 227)): print(('  есть ' if near(S, int(p[0]), int(p[1]), int(p[2])) else '  НЕТ  ') + n)
    # ящики добычи и россыпь: к каждому можно подойти
    bad = [(R_, x, y, z) for e in be.values() for (x, y, z), v in e.items() if v.get('id') == 'stalloot:box' for R_ in [st[A[y, z, x]][0]] if not any((x + a, y + b, z + c) in S for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1))]; n = sum(v.get('id') == 'stalloot:box' for e in be.values() for v in e.values()); print('ящиков', n, 'не достать', bad); import json; f_ = WD + '/bad.json'; old = json.load(open(f_)) if os.path.exists(f_) else []; bad and json.dump(old + [list(b[1:]) for b in bad], open(f_, 'w'))      # недоступные ящики gen.py уберёт при следующем запуске
    bad = [(c, int(x), int(y), int(z)) for x, y, z, c, h in loot if not any((int(x) + a, int(y) + b, int(z) + d) in S for a in (-2, -1, 0, 1, 2) for b in (-1, 0, 1) for d in (-2, -1, 0, 1, 2))]; print('россыпи', len(loot), 'не достать', bad)
    f_ = WD + '/bad_loot.json'; old = json.load(open(f_)) if os.path.exists(f_) else []; bad and json.dump(old + [list(b[1:]) for b in bad], open(f_, 'w'))
