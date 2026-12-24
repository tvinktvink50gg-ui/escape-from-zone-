"""Проверка проходов по готовой карте: можно ли дойти пешком (без прыжков через вещи) от точки до точки."""
import numpy as np, pickle, sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/../map18")
from collections import deque
A = np.load('/home/claude/w/quarry/A.npy'); st, be, loot, hi = pickle.load(open('/home/claude/w/quarry/S.pkl', 'rb'))
def kind(n, p):
    if n in ('minecraft:air', 'minecraft:light', 'minecraft:chain') or n.startswith('stalflora') or n.startswith('stalunder:lamp') or n in ('stalunder:cable',) or 'door' in n or n == 'stalloot:gate' or n == 'staldecor:rails': return 0
    if n in ('minecraft:ladder',): return 2
    if n == 'staldecor:decor' or n in ('staldecor:railing', 'minecraft:iron_bars', 'stalunder:pipe') or 'pane' in n: return 3
    return 1
K = np.array([kind(n, dict(p)) for n, p in st], np.uint8)[A]
def reach(s, lim=3_000_000):
    seen = {s}; q = deque([s])
    while q and len(seen) < lim:
        x, y, z = q.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for dy in (0, 1, -1, -2):
                a, b, c = x + dx, y + dy, z + dz
                if not (0 <= a < 1024 and 0 <= c < 1024): continue
                if K[b, c, a] in (1, 3) or K[b + 1, c, a] in (1, 3) or K[b - 1, c, a] not in (1,): continue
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
    x, z = 256, 440; S = reach((x, int(hi[z, x]) + 1, z)); print('клеток', len(S))
    for n, *p in (('въезд', 170, hi[508, 170] + 1, 508), ('АБК 1', 211, 101, 383), ('АБК 2', 211, 106, 383), ('АБК 3', 211, 111, 383), ('гараж', 302, 101, 345), ('мехцех', 215, 101, 330), ('котельная', 198, 101, 280), ('склад', 300, 101, 284), ('фабрика низ', 430, 101, 216), ('фабрика 2', 430, 111, 216), ('фабрика 3', 430, 120, 216), ('бункеры', 430, 116, 183), ('станция', 362, 101, 205), ('уступ 74', 700, 75, 455), ('дно', 500, 61, 430), ('шлюз Б', 722, 75, 454), ('галерея', 760, 75, 454), ('командный', 755, 75, 442), ('ЭВМ', 777, 75, 441), ('машинный мостки', 808, 75, 440), ('машинный низ', 800, 70, 446), ('ФВУ', 837, 75, 442), ('казарма', 750, 75, 470), ('столовая', 772, 75, 471), ('мед', 789, 75, 470), ('оружейная', 810, 75, 468), ('склад б', 830, 75, 474), ('туалет', 742, 75, 481), ('офицерская', 758, 75, 482), ('лифтовый холл', 801, 75, 490), ('верх лестницы', 800, 101, 496), ('портал', 800, 101, 512), ('перед порталом', 800, 101, 540), ('деревня', 306, hi[760, 306] + 1, 760), ('юг', 306, hi[850, 306] + 1, 850), ('юго-восток', 737, hi[840, 737] + 1, 840)): print(('  есть ' if near(S, int(p[0]), int(p[1]), int(p[2])) else '  НЕТ  ') + n)
