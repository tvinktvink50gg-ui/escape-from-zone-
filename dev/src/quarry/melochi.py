"""Мелочи поверх готовой карты: провода между столбами, приметные выходы из рейда, камни и валежник, брошенные вещи, антенны на крышах. Зовёт run() в gen.py; модели — decor/extra.py."""
import math, random, numpy as np, scipy.ndimage as ni
import zabor
from qw import R
S_ = 1.12; LOG = {}
def _b(v): v = v[1] if isinstance(v, tuple) else v; return [q - 256 if q > 127 else q for q in v]
# ---------------------------------------------------------------- провода
def poles(s, torn=.1):
    """столбы стоят как попало: соединить соседей, траверсу развернуть поперёк линии, повесить провода с провисом"""
    q, r = s.q, random.Random(41); M = {}
    for e in q.be.values():
        for (x, y, z), v in e.items():
            if v.get('i') == 'power_pole': c = _b(v['c']) if 'c' in v else (0, 0, 0); M.setdefault((x - c[0], y - c[1], z - c[2]), [None, []])[1].append((x, y, z)); 'c' in v or M[(x, y, z)].__setitem__(0, v)
    P = []
    for (x, y, z), (v, C) in M.items():
        if v: o = _b(v['o']) if 'o' in v else (0, 0, 0); P.append(dict(m=(x, y, z), o=o, C=C, X=x + .5 + o[0] / 16, Y=y + o[1] / 16, Z=z + .5 + o[2] / 16, e=[]))
    E = sorted((math.hypot(a['X'] - b['X'], a['Z'] - b['Z']), i, j) for i, a in enumerate(P) for j, b in enumerate(P) if i < j); E = [e for e in E if 11 < e[0] < 36]; L = []; H = 7.27 * S_
    for d, i, j in E:
        a, b = P[i], P[j]; u = ((b['X'] - a['X']) / d, (b['Z'] - a['Z']) / d)
        if len(a['e']) > 1 or len(b['e']) > 1 or abs(a['Y'] - b['Y']) > d * .4 or any(u[0] * w[0] + u[1] * w[1] > -.35 for w in a['e']) or any(-u[0] * w[0] - u[1] * w[1] > -.35 for w in b['e']): continue
        if any(q.get(int(a['X'] + (b['X'] - a['X']) * t), int(a['Y'] + (b['Y'] - a['Y']) * t + H - .5), int(a['Z'] + (b['Z'] - a['Z']) * t)) not in q.soft for t in np.linspace(.08, .92, int(d))): continue      # сквозь дом или крону не тянуть
        a['e'].append(u); b['e'].append((-u[0], -u[1])); L.append((i, j, d))
    for p in P:
        if not p['e']: continue
        t = np.array(p['e'][0]) - (np.array(p['e'][1]) if len(p['e']) > 1 else 0); t = t / max(1e-6, np.linalg.norm(t)); yaw = round(math.degrees(math.atan2(-t[0], -t[1])) / 5) * 5
        for c in p['C']: q.set(*c, 0); q.be.get((c[0] >> 4, c[2] >> 4), {}).pop(c, None)
        q.put('power_pole', *p['m'], yaw % 360, tuple(p['o']))
    n = 0
    for i, j, d in L:
        a, b = P[i], P[j]; A, B = (a['X'], a['Z']), (b['X'], b['Z'])
        if r.random() < torn: zabor._place(s, 'wire_torn', A, B, a['Y'], a['Y'], 4.48, post=True, solo=True); LOG['оборвано'] = LOG.get('оборвано', 0) + 1; continue
        k = max(2, round(d / 5)); sg = d * .03; h = lambda t: a['Y'] + H + (b['Y'] - a['Y']) * t - 4 * sg * t * (1 - t); w = lambda t: (A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t); n += sum(bool(zabor._place(s, 'wires', w(c / k), w((c + 1) / k), h(c / k), h((c + 1) / k), 4 * S_, solo=True)) for c in range(k))
    LOG['столбов'], LOG['пролётов'], LOG['кусков провода'] = len(P), len(L), n
# ---------------------------------------------------------------- место на земле
def _y(s, i, X, Z, yaw):
    """высота земли под вещью: самая низкая клетка; None — слишком неровно"""
    from site_ import rotbox
    b = rotbox(i, yaw); h = [s.y(x, z) + 1 - s.drop(x, z) for x in range(math.floor(X + b[0]), math.floor(X + b[1]) + 1) for z in range(math.floor(Z + b[2]), math.floor(Z + b[3]) + 1)]; return min(h) if max(h) - min(h) <= 1.01 else None
def put(s, i, X, Z, yaw, strict=True):
    y = _y(s, i, X, Z, yaw)
    if y is None or not s.at(i, X, y, Z, yaw, strict, mark=True, ground=True): return False
    LOG[i] = LOG.get(i, 0) + 1; return True
# ---------------------------------------------------------------- выходы
def exits(s, ex, mid, r=5):
    """вокруг места выхода — столбики с зелёными огнями, за ним щит «Выход» лицом к карте; на дороге ещё поднятый шлагбаум"""
    for name, x, z, t, *_ in ex:
        X, Z = x + .5, z + .5; u = np.array([mid[0] - X, mid[1] - Z]); u /= np.linalg.norm(u); v = np.array([-u[1], u[0]]); face = lambda w: round(math.degrees(math.atan2(w[0], w[1])) / 5) * 5 % 360; ok = 0; F, s.fail = s.fail, []
        for k in range(10): a = 2 * math.pi * (k + .5) / 10; ok += put(s, 'exit_post', X + math.cos(a) * (r + .7), Z + math.sin(a) * (r + .7), 0) or put(s, 'exit_post', X + math.cos(a + .2) * (r + 1.4), Z + math.sin(a + .2) * (r + 1.4), 0)
        g = any(put(s, 'exit_sign', *(np.array([X, Z]) - u * (r + d) + v * w), face(u)) for d in (1.6, 2.6, .6, 3.6) for w in (0, 2.5, -2.5, 5, -5, 7.5, -7.5)) or any(put(s, 'exit_sign', *(np.array([X, Z]) + v * w - u * d), face(u)) for w in (r + 2, -r - 2, r + 3.5, -r - 3.5) for d in (0, 2, 4))
        n = R.states[s.q.get(x, s.y(x, z), z)][0]; road = any(k in n for k in ('asphalt', 'dirt_road', 'crushed')); b = road and any(put(s, 'exit_barrier', *(np.array([X, Z]) + u * (r + 2.2) + v * w), (face(u) + (0 if w > 0 else 180)) % 360) for w in (4.6, -4.6, 5.8, -5.8, 7.2, -7.2)); s.fail = F
        LOG.setdefault('выходы', []).append(f'{name}: столбиков {ok}, щит {int(g)}, шлагбаум {int(bool(b))}')
# ---------------------------------------------------------------- лес, дворы, крыши
def _doors(s):
    bad = [i for i, (n, p) in enumerate(R.states) if 'door' in n or 'gate' in n or 'panel' in n and False]; q = s.q.A; return np.isin(q, bad).any(0)
def wild(s, area, n, seed=5, skip=()):
    """n — сколько чего; только по траве и земле, не у вещей, не на дорогах и не в посёлках (skip); могилы — у обочины, лицом к дороге"""
    r = random.Random(seed); x0, z0, x1, z1 = area; top = {i for i, (m, p) in enumerate(R.states) if m.split(':')[1] in ('grass_block', 'dirt', 'coarse_dirt', 'podzol', 'rooted_dirt', 'moss_block')}; occ = ni.binary_dilation(s.occ, iterations=2); road = np.isin(np.take_along_axis(s.q.A[:, :s.I['hi'].shape[0], :s.I['hi'].shape[1]], s.I['hi'][None], 0)[0], [i for i, (m, p) in enumerate(R.states) if 'asphalt' in m or 'dirt_road' in m]); dist, (ry, rx) = ni.distance_transform_edt(~road, return_indices=True)
    for a, b, c, d in skip: occ[b - 4:d + 5, a - 4:c + 5] = True
    for i, k in n.items():
        done = 0
        for _ in range(k * (900 if i == 'grave_road' else 14)):
            if done >= k: break
            x, z = r.randint(x0, x1), r.randint(z0, z1)
            if occ[z, x] or s.q.get(x, s.y(x, z), z) not in top or any(s.q.get(x + a, s.y(x + a, z + b), z + b) not in top for a, b in ((3, 0), (-3, 0), (0, 3), (0, -3))): continue
            if i == 'grave_road' and not 4 < dist[z, x] < 8: continue
            F, s.fail = s.fail, []; ok = put(s, i, x + r.random(), z + r.random(), round(math.degrees(math.atan2(rx[z, x] - x, ry[z, x] - z)) / 5) * 5 % 360 if i == 'grave_road' else r.randrange(0, 360, 5)); s.fail = F
            if ok: done += 1; occ[max(0, z - 5):z + 6, max(0, x - 5):x + 6] = True
def yards(s, rects, n, seed=6):
    """брошенное — у стен и заборов, но не у дверей"""
    r = random.Random(seed); door = ni.binary_dilation(_doors(s), iterations=4); near = ni.binary_dilation(s.occ, iterations=3)
    for (x0, z0, x1, z1), m in zip(rects, [n] * len(rects) if isinstance(n, dict) else n):
        for i, k in m.items():
            done = 0
            for _ in range(k * 60):
                if done >= k: break
                x, z = r.randint(x0, x1), r.randint(z0, z1)
                if s.occ[z, x] or not near[z, x] or door[z, x] or 'rail' in R.states[s.q.get(x, s.y(x, z) + 1, z)][0]: continue
                F, s.fail = s.fail, []; done += put(s, i, x + .5, z + .5, r.randrange(0, 360, 5)); s.fail = F
def roofs(s, rects, seed=8, ant=.7):
    """антенны на домах, вентшахты на плоских крышах"""
    r = random.Random(seed); A = s.q.A; skip = np.array([n.split(':')[0] in ('stalflora', 'stalprops', 'stalloot', 'stalarts') or n in ('minecraft:air', 'staldecor:decor', 'minecraft:light', 'minecraft:water') or any(k in n for k in ('leaves', 'log', 'vine', 'grass', 'fern', 'bush', 'snow_layer', 'fence', 'bars', 'ladder')) for n, p in R.states])
    for x0, z0, x1, z1 in rects:
        B = ~skip[A[:, z0:z1, x0:x1]]; top = B.shape[0] - 1 - B[::-1].argmax(0); hi = s.I['hi'][z0:z1, x0:x1]; m = top - hi >= 4; L, k = ni.label(m)
        for i in range(1, k + 1):
            zz, xx = np.nonzero(L == i)
            if len(zz) < 36: continue
            t = top[zz, xx]; H = np.bincount(t).argmax(); flat = (t == H).mean() > .6
            if flat:
                f = ni.binary_erosion((L == i) & (top == H), iterations=2); c = [(x, z) for z, x in zip(*np.nonzero(f))]; r.shuffle(c); used = []
                for (x, z), what in zip(c, ['roof_vent', 'roof_vent', 'antenna_tv', 'roof_vent', 'antenna_tv'][:2 + len(c) // 70]):
                    if any(math.dist((x, z), u) < 5 for u in used): continue
                    F, s.fail = s.fail, []; ok = s.at(what, x + x0 + .5, H + 1, z + z0 + .5, r.choice((0, 90)), True); s.fail = F; ok and used.append((x, z)); LOG[what] = LOG.get(what, 0) + bool(ok)
            elif r.random() < ant:
                M = np.nonzero(t == t.max())[0]; j = M[len(M) // 2 + r.randint(-min(2, len(M) // 3), min(2, len(M) // 3))]; F, s.fail = s.fail, []; ok = s.at('antenna_tv', xx[j] + x0 + .5, t.max() + 1, zz[j] + z0 + .5, r.randrange(0, 180, 15), False); s.fail = F; LOG['antenna_tv'] = LOG.get('antenna_tv', 0) + bool(ok)
