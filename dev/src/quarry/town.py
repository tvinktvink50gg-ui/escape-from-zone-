"""Посёлок городского типа «Горняк» на горе к югу от карьера: дорога-серпантин и сам посёлок.
Работает на глобальных gen.py (q, s, dec, yard, fence…): gen.py зовёт hill(E) и town(E). Размеры — как в жизни: этаж 2,7 м (3 блока), хрущёвка 12×39 м."""
from site_ import *
OUT_D = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}; CCW = {'north': 'west', 'west': 'south', 'south': 'east', 'east': 'north'}; OPP = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}; SH = 'stalhouse:'; Y0 = GT + 1
PLANT = []; FOES = []; FLATS = []
def use(E): globals().update({k: v for k, v in E.items() if k in ('q', 's', 'r', 'dec', 'yard', 'fence', 'S_ALL', 'AS', 'ZONES', 'm_gv')})
P_ = lambda i, x, z, ro=None, y=None: (lambda yy: s.soft(q.get(int(x), yy, int(z))) and (q.set(int(x), yy, int(z), 0), s.mark(int(x), int(z), int(x), int(z), 0), s.prop(i, int(x), yy, int(z), ro)))(s.y(x, z) + 1 if y is None else y)
loot = lambda x, z, c, n=65, up=0.: s.lootp(int(x), s.y(x, z) + 1 + up, int(z), c, n)
D_ = lambda L_: [dec(*e) for e in L_]
def base_(X_, Z_, yaw, lx, lz): a = math.radians(yaw); c, k = math.cos(a), math.sin(a); return math.floor(X_ + lx * c + lz * k), math.floor(Z_ - lx * k + lz * c)      # главная клетка вещи — там, где у неё опора, а не в проходе
SLAB = lambda t: ('minecraft:smooth_stone_slab', dict(type=t))
# ================================================================ дорога в гору
def hill(E):
    use(E); L_ = line([p for p in HILL if p[2] is not None]); d = np.gradient(L_[:, :2], axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; nx, nz = -d[:, 1], d[:, 0]; at = lambda z0: int(np.argmin(abs(L_[:, 1] - z0)))
    a0, a1 = at(646), at(820); k = a0                                                    # отбойник — с той стороны, где обрыв
    def side(i, sd, off): return L_[i, 0] + nx[i] * sd * off, L_[i, 1] + nz[i] * sd * off
    deep = lambda i, sd: L_[i, 2] - min(s.y(*side(i, sd, t)) for t in (8, 11, 14))
    while k < a1:
        for sd in (-1, 1):
            if deep(k, sd) > 2.2 and r.random() > .07:
                x, z = side(k, sd, 5.0); yaw = math.degrees(math.atan2(nx[k] * -sd, nz[k] * -sd)) % 360; dec('guard_rail', x, z, round(yaw / 5) * 5, L_[k, 2] + 1, m=False, strict=False)
        k += 4 if abs(d[k] @ d[min(k + 5, len(d) - 1)] - 1) > .02 else 5
    def road(i, z0, sd, off, da=0, up=0, n=0): k = at(z0) if n == 0 else [j for j in range(len(L_)) if abs(L_[j, 1] - z0) < .8][n]; x, z = side(k, sd, off); yaw = math.degrees(math.atan2(d[k, 0], d[k, 1])); return dec(i, x, z, round(((yaw + da) % 360) / 5) * 5, L_[k, 2] + 1 + up if abs(off) < 4.4 else None)
    road('sign_hill', 652, -1, 6, 180); road('sign_turn', 690, 1, 6, 180); road('sign_turn', 768, -1, 6.4, 0); [dec('sign_chevron', x, z, a) for x, z, a in ((411, 717, 270), (411, 726, 270), (408, 735, 285), (299, 766, 60), (296, 772, 75))]
    for z0 in (662, 684, 700, 746, 760, 782, 804): road('power_pole', z0, 1 if z0 > 730 else -1, 8.5, 90)
    [road('lamp_post', z0, -1, 6.2, 90) for z0 in (792, 816)]
    # что здесь случилось: колонна эвакуации не доехала
    road('paz672', 676, 1, 1.8, 175); road('zil131_wreck', 693, -1, 1.5, 40); road('vaz_burnt', 700, 1, 2.3, 200); road('volga_white', 751, 1, 1.9, 5); road('uaz469_wreck', 760, -1, 1.6, 150); road('vaz_wagon', 788, 1, 2.0, 190); road('mosk_green', 808, -1, 2.1, 10)
    x, z = 421, 716; dec('zil131_wreck', x, z, 100, None); [P_(i, x + a, z + b) for i, a, b in (('crate_broken', -5, 2), ('crate_broken', -4, 5), ('tyre', 4, 4), ('tin_sheet', -3, -5), ('jerrycan', 5, -3), ('decal_oil', -6, -1), ('remains', -7, 3))]; loot(x - 5, z + 4, 'ammo', 70); loot(x - 4, z - 4, 'food', 70); loot(x + 5, z, 'garage', 60)      # грузовик пробил отбойник
    [P_(i, x, z, ro) for i, x, z, ro in (('decal_soot_floor', 366, 697, 0), ('papers', 330, 680, 0), ('suitcase', 334, 676, 3), ('suitcase', 331, 684, 9), ('stroller', 327, 672, 5), ('clothes', 338, 688, 0), ('body_tarp', 341, 679, 2), ('decal_blood_floor', 336, 681, 0), ('shells', 362, 753, 0), ('cans', 398, 737, 0), ('remains', 304, 782, 4), ('trash_bags', 303, 806, 0), ('papers', 297, 800, 0))]; [loot(*e) for e in ((333, 678, 'pockets'), (329, 683, 'home'), (365, 700, 'garage', 50), (301, 786, 'med', 60))]
    # смотровая площадка на втором повороте: виден весь карьер; пост стрелка из мешков
    cx, cz = 414, 741; yy = s.y(cx, cz); s.pad(cx - 6, cz - 5, cx + 6, cz + 5, yy, T('crushed'), 8); [P_(i, cx + a, cz - 4, ro) for i, a, ro in (('sandbag_wall', -3, 0), ('sandbag_loophole', -2, 0), ('sandbag_wall', -1, 0), ('sandbag_half', 0, 0), ('sandbag_wall', 1, 0), ('sandbag_loophole', 2, 0), ('sandbag_wall', 3, 0))]; D_([('bench', cx - 3, cz + 2, 0), ('table_metal', cx + 2, cz + 1, 0), ('stool', cx + 2.4, cz + 2.2, 180), ('sign_quarry', cx - 5, cz + 4, 200)]); [P_(*e) for e in (('shells', cx - 2, cz - 3, 0), ('barrel_fire', cx + 4, cz + 2, 0), ('cans', cx + 3, cz + 3, 0), ('ladder_lean', cx - 5, cz - 3, 4))]; loot(cx + 2, cz + 2, 'rifle', 60); loot(cx - 1, cz + 1, 'food', 70); FOES.append(('npc:scav', cx, cz, 2, 75))
    # родник и крест у дороги на середине подъёма
    x, z = 333, 768; P_('grave', x, z, 8); P_('candles', x + 1, z + 1); P_('bench', x, z) if False else None; dec('bench', x + 4, z + 1, 200); loot(x + 1, z + 2, 'pockets', 60)
    FOES.extend([('blind_dog', 352, 722, 4, 70), ('npc:raider', 300, 818, 3, 80)])
# ================================================================ многоквартирный дом
def flats(x0, z0, rot, secs, floors, face, opens, roof='flat', seed=0, W=13, hole=None, ratio=.55, frames=('', '_blue', '_green'), balc=True):
    """дом из тонких стен stalhouse. В своих осях фасад с подъездами — z = 0 (север), rot — повороты по часовой (0 — подъезды на север, 1 — восток, 2 — юг, 3 — запад).
    Секция 22×W: лестница 4 клетки посередине, на площадке три квартиры. opens — в какие подъезды можно войти."""
    G_, _rot, _rotp, low = m_gv['G'], m_gv['_rot'], m_gv['_rotp'], m_gv['low_roof']; g = G_(); rr = random.Random(seed); L_ = 22 * secs; TOP = 2 + 3 * floors; plan = {}; conc = 'staldecor:concrete_dirty'; doors = []
    def rect_(a, b, c, d, nm, o, U, mir): [o.__setitem__((U + (21 - u if mir else u), v), nm) for u in range(a, b + 1) for v in range(c, d + 1)]
    whole = {(u, v) for u in range(L_) for v in range(W)}
    for sc in range(secs):
        U = 22 * sc
        for k in range(floors):
            y0 = 2 + 3 * k; Fs = []
            for mir in (0, 1): o = {}; rect_(0, 4, 0, 4, 'детская' if mir and k % 2 else 'спальня', o, U, mir); rect_(5, 8, 0, 4, 'кухня', o, U, mir); rect_(0, 3, 5, 7, 'ванная', o, U, mir); rect_(4, 8, 5, 7, 'коридор', o, U, mir); rect_(0, 8, 8, W - 1, 'горница', o, U, mir); Fs.append((o, (U + (13 if mir else 8), 5, 'west' if mir else 'east')))
            o = {}; rect_(9, 12, 6, W - 1, 'спальня', o, U, 0); Fs.append((o, (U + 10, 6, 'north')))
            for n, (o, dr) in enumerate(Fs):
                op = sc in opens and rr.random() < ratio; inn = {nm: dict(кухня='paint', ванная='paint', коридор=rr.choice(('paper1', 'paper3'))).get(nm) or rr.choice(('paper1', 'paper2', 'paper3')) for nm in set(o.values())}; fr = rr.choice(frames); ex = {c: [f for f, (a, b) in OUT_D.items() if (c[0] + a, c[1] + b) not in o] for c in o}; need = {}
                for c, e in ex.items():
                    if e: need[c] = [set(e), any((c[0] + OUT_D[f][0], c[1] + OUT_D[f][1]) not in whole for f in e)]
                pairs = {}
                for c in o:                                                        # перегородки: на границе комнат, у наружной стены — угловой блок
                    for f in ('east', 'south'):
                        b = (c[0] + OUT_D[f][0], c[1] + OUT_D[f][1])
                        if b in o and o[b] != o[c]: pairs.setdefault(frozenset((o[b], o[c])), []).append((c, b, f))
                gaps = set(); parts = {}
                for key, E_ in pairs.items():
                    E_.sort()
                    if 'коридор' in key: good = [e for e in E_ if not ex[e[0]] and not ex[e[1]]] or E_; dw = good[len(good) // 2]; gaps.add((dw[0], dw[1]))
                gc = {a for a, _ in gaps}                                          # клетка с проёмом свободна: соседняя перегородка переходит в клетку за ней
                for key, E_ in pairs.items():
                    for c, b, f in E_:
                        cell, fc = (c, f) if len(need.get(c, [()])[0]) < 2 else (b, OPP[f])
                        gap = (c, b) in gaps
                        if cell in gc and not gap and b not in need: cell, fc = b, OPP[f]
                        if len(need.get(cell, [()])[0]) >= 2: continue
                        if gap: parts.setdefault(cell, []).append((fc, True)); continue
                        if cell in need and not gap: need[cell][0].add(fc)
                        else: parts.setdefault(cell, []).append((fc, False))
                if not op and rr.random() < .5: inn = dict.fromkeys(inn, 'white')
                for c, nm in o.items():
                    u, v = c; ins = inn[nm]
                    for y in (y0 + 1, y0 + 2, y0 + 3):
                        cl = y == y0 + 3; i = 'white' if ins == 'paint' and y > y0 + 1 else ins
                        if c in need:
                            sd, fac = need[c]; sd = sorted(sd, key=list(OUT_D).index); f, cor = sd[0], False
                            if len(sd) > 1: f, cor = next(((a, True) for a in sd for b in sd if CCW[a] == b), (sd[0], False))
                            if (u, v) == dr[:2] and not cl: continue
                            nm_ = f'wall_{("peel" if rr.random() < .06 else face) if fac else "white"}_{i}'
                            if y == y0 + 2 and fac and not cor and (v == 0 and (u - U) % 22 in (2, 3, 6, 7, 14, 15, 18, 19) or v == W - 1 and (u - U) % 22 in (2, 3, 6, 7, 10, 11, 14, 15, 18, 19)): nm_ = 'window_' + ('glass' if rr.random() < .5 else 'broken' if rr.random() < .62 else rr.choice(('boarded', 'empty'))) + fr
                            g.set(u, y, v, SH + nm_, facing=f, corner=str(cor).lower(), ceil=str(cl).lower())
                        elif c in parts:
                            f, gp = parts[c][0]; f2 = [p for p in parts[c][1:]]
                            if gp and not cl:
                                if y == y0 + 1 and rr.random() < .4: [g.set(u, y + j, v, 'spruce_door', facing=OPP[f], half=h, hinge='right', open='true') for j, h in enumerate(('lower', 'upper'))]
                                elif g.get(u, y, v) is None: g.air(u, y, v)
                                continue
                            cor = False
                            if f2 and CCW[f2[0][0]] == f: f, cor = f2[0][0], True
                            elif f2 and CCW[f] == f2[0][0]: cor = True
                            g.set(u, y, v, SH + 'part_' + (i if i in ('paper1', 'paper2', 'paper3', 'paint', 'white') else 'white'), facing=f, corner=str(cor).lower(), ceil=str(cl).lower())
                        elif cl: g.set(u, y, v, SH + 'ceiling')
                        else: g.air(u, y, v)
                    if k == 0:
                        g.set(u, 1, v, conc)
                        if c in need: sd = sorted(need[c][0], key=list(OUT_D).index); f, cor = next(((a, True) for a in sd for b in sd if CCW[a] == b), (sd[0], False)); g.set(u, 2, v, SH + f'wall_{face if need[c][1] else "white"}_white', facing=f, corner=str(cor).lower(), ceil='true')
                        else: g.set(u, 2, v, SH + 'ceiling')
                doors.append((dr[0], y0 + 1, dr[1], OPP[dr[2]], op)); [plan.setdefault((sc, k, n, op), {}).setdefault(nm, []).append(c) for c, nm in o.items()]
        # ---- лестница: марши из плит по полблока, между маршами 2,5 блока
        a, b = U + 9, U + 12; g.fill(a, 1, 0, b, TOP, 0, 'staldecor:panel')
        for u in range(a, b + 1):
            for v in range(1, 6):
                for y in range(1, TOP + 1): g.air(u, y, v)
        put = lambda u0, u1, v, y, t: [g.set(u, y, v, SLAB(t)[0], type=t, waterlogged='false') for u in range(u0, u1 + 1)]
        g.fill(a, 1, 2, a + 1, 2, 3, conc); g.fill(b - 1, 1, 3, b, 1, 3, conc); g.fill(a, 1, 4, b, 1, 5, conc); put(b - 1, b, 1, 1, 'bottom'); put(b - 1, b, 2, 1, 'top'); put(b - 1, b, 3, 2, 'bottom')
        for k in range(floors):
            y0 = 2 + 3 * k; F = y0 + 1; put(a, b, 4, y0, 'top'); put(a, b, 5, y0, 'top')
            if k < floors - 1: put(a, a + 1, 3, F, 'bottom'); put(a, a + 1, 2, F, 'top'); put(a, b, 1, F + 1, 'bottom'); put(b - 1, b, 2, F + 1, 'top'); put(b - 1, b, 3, F + 2, 'bottom'); [g.set(u, F + 2, 0, 'gray_stained_glass_pane', east='true', west='true') if rr.random() < .7 else g.set(u, F + 2, 0, 'air') for u in (a + 1, a + 2)]
            else: [g.set(u, F, 3, 'staldecor:railing', east='true', west='true') for u in (a, a + 1)]
        [put(a, b, v, TOP, 'top') for v in range(1, 6)]
        g.set(a + 1, 1, 0, 'air'); g.set(a + 1, 2, 0, 'air')
        if roof == 'flat': [g.set(a, y, 4, 'ladder', facing='east') for y in range(TOP - 2, TOP + 2)]
    if roof == 'flat':
        for u in range(L_):
            for v in range(W): (g.get(u, TOP + 1, v) != 'minecraft:ladder') and g.set(u, TOP + 1, v, 'staldecor:asphalt'); (u in (0, L_ - 1) or v in (0, W - 1)) and g.set(u, TOP + 2, v, 'staldecor:panel')
        for sc in range(secs): [g.set(22 * sc + u, TOP + 2 + j, 9, 'stalunder:pipe', axis='y') for u in (4, 17) for j in (0, 1)]
    else:
        low(g, 0, 0, L_, W, 'x', TOP, roof); [g.air(u, y, v) for u in range(L_) for v in range(W) for y in range(TOP + 1, TOP + W // 4 + 2)]
        for u in (4, L_ - 5): [g.set(u, y, 6, SH + 'chimney', top=str(y == TOP + 5).lower(), ceil='false') for y in range(TOP + 1, TOP + 6) if not (g.get(u, y, 6) or '').startswith(SH + 'roof')]
    if hole:                                                                       # обвал: угол дома снесён сверху донизу
        cu, cv, ru, rv = hole
        for (u, y, v) in list(g.b):
            e = math.hypot((u - cu) / ru, (v - cv) / rv) + (TOP - y) * .035 + .12 * math.sin(u * 2.3 + v * 1.7 + y * 1.1)
            if e < 1 and y > 2: g.b[(u, y, v)] = ('minecraft:air', ())
            elif e < 1.14 and y > 2 and rr.random() < .3 and 'ceiling' not in g.b[(u, y, v)][0]: g.b[(u, y, v)] = ('minecraft:air', ())
        full = {c for c, (n, _) in g.b.items() if n != 'minecraft:air' and 'pane' not in n}; Q_ = [c for c in full if c[1] <= 2]; seen = set(Q_)                     # что ни на чём не держится — упало
        while Q_:
            u, y, v = Q_.pop()
            for e in ((u + 1, y, v), (u - 1, y, v), (u, y + 1, v), (u, y - 1, v), (u, y, v + 1), (u, y, v - 1)):
                if e in full and e not in seen: seen.add(e); Q_.append(e)
        for c in full - seen: g.b[c] = ('minecraft:air', ())
        for u, v in {(c[0], c[2]) for c in full}:                                  # гора обломков на месте угла
            t = 5.2 * max(0, 1 - math.hypot((u - cu) / ru, (v - cv) / rv) * 1.05); t += rr.uniform(-.8, .8) if t > .4 else 0
            for y in range(3, 3 + max(0, round(t))):
                if g.get(u, y, v) in (None, 'minecraft:air'): g.set(u, y, v, 'staldecor:' + rr.choice(('concrete_dirty', 'crushed', 'crushed', 'panel', 'brick_white')))
    # ---- в мир
    w, d = (L_, W) if rot % 2 == 0 else (W, L_); s.pad(x0 - 1, z0 - 1, x0 + w, z0 + d, GT, T('concrete_dirty'), TOP + 10); A3 = lambda u, v: (lambda p: (p[0] + x0, p[1] + z0))(_rot(u, v, rot, L_, W)); dir_ = lambda f: DIRS[(DIRS.index(f) + rot) % 4]
    for (u, y, v), (n, p) in g.b.items(): a, b = A3(u, v); q.set(a, GT + y, b, R.id(n, **dict(_rotp(p, rot))))
    def XZ(u, v):                                                                  # точка в своих осях → мир
        return {0: (x0 + u, z0 + v), 1: (x0 + W - v, z0 + u), 2: (x0 + L_ - u, z0 + W - v), 3: (x0 + v, z0 + L_ - u)}[rot]
    for u, y, v, f, op in doors:
        a, b = A3(u, v)
        if hole and q.get(a, GT + y + 2, b) == 0: continue
        if op: s.q.door(a, GT + y, b, dir_(f), rr.choice(('spruce_door', 'dark_oak_door')), rr.random() < .7)
        else: s.q.door(a, GT + y, b, dir_(f), 'iron_door', False)
    for sc in range(secs):
        a, b = A3(22 * sc + 10, 0); out = dir_('north'); X_, Z_ = XZ(22 * sc + 10.6, -.02); yw = YAW[out]; s.at('porch', X_, Y0, Z_, yw, False, base=base_(X_, Z_, yw, 1.25, .6))
        if sc in opens: s.q.door(a, Y0, b, OPP[out], 'stalinterior:door_steel', True)
        else: s.q.door(a, Y0, b, OPP[out], 'iron_door', False); o_ = (a + VEC[out][0], b + VEC[out][1]); q.get(o_[0], Y0, o_[1]) == 0 and s.prop('boards_door', o_[0], Y0, o_[1], {'north': 8, 'east': 12, 'south': 0, 'west': 4}[out], inset=False)
        s.guard(a + VEC[out][0] * 2, Y0, b + VEC[out][1] * 2, 2)
    if balc:
        for k in range(1, floors):
            for sc in range(secs):
                for c in (3, 19):
                    a, b = A3(22 * sc + c, W - 1)
                    if q.get(a, GT + 5 + 3 * k - 1, b) == 0 or rr.random() < .22: continue
                    X_, Z_ = XZ(22 * sc + c, W + .02); s.at('balcony_glazed' if rr.random() < .42 else 'balcony', X_, GT + 3 + 3 * k, Z_, YAW[dir_('south')], False)
    for _ in range(2 * secs if roof == 'flat' else 0):
        a, b = XZ(rr.uniform(3, L_ - 3), rr.uniform(3, W - 3)); q.get(int(a), GT + TOP + 1, int(b)) != 0 and q.get(int(a), GT + TOP + 2, int(b)) == 0 and s.at('antenna', a, GT + TOP + 2, b, rr.randrange(0, 360, 15), False)
    # ---- обстановка открытых квартир
    n_ = 0; free_ = lambda a, yy, b: s.soft(q.get(a, yy, b)) and s.soft(q.get(a, yy + 1, b)) and q.get(a, yy - 1, b) != 0
    for (sc, k, n, op), rm in sorted(plan.items()):
        if not op: continue
        story = rr.choice(('left', 'left', 'looted', 'siege', 'camp')); full = dict(left=.95, looted=.5, siege=.85, camp=.6)[story]; yy = GT + 3 + 3 * k; big = None
        for nm, cs in sorted(rm.items(), key=lambda e: e[0]):
            fr = {A3(*c) for c in cs}; fr = {c for c in fr if free_(c[0], yy, c[1])}
            if len(fr) < 3: continue
            xs, zs = sorted({c[0] for c in fr}), sorted({c[1] for c in fr}); nx, nz = max(sum((a, b) in fr for b in zs) for a in xs), max(sum((a, b) in fr for a in xs) for b in zs); xs, zs = [a for a in xs if sum((a, b) in fr for b in zs) >= .55 * nx], [b for b in zs if sum((a, b) in fr for a in xs) >= .55 * nz]
            if not xs or not zs: continue
            rc = (xs[0], zs[0], xs[-1], zs[-1]); s.home(nm, rc, yy, full, story != 'siege'); n_ += 1
            if nm == 'горница': big = rc
        if not big: continue
        if story == 'siege': s.body(big, yy); s.litter(big, yy, [('decal_blood_floor', 2), ('shells', 1), ('candles', 1), ('mattress', 1)]); s.onwall(big, yy, ['decal_claws', 'decal_blood', rr.choice(('decal_text_help', 'decal_text_in'))]); s.lootp((big[0] + big[2]) // 2, yy, (big[1] + big[3]) // 2, 'ammo', 60)
        elif story == 'looted': s.litter(big, yy, [('papers', 2), ('glass_floor', 1), ('clothes', 1), ('chair_over', 1), ('leaves_pile', 1)])
        elif story == 'camp': s.op = s.openings(big, yy); s.seq(big, yy, 'west', ['cot_bare', 'box:duffel']); s.litter(big, yy, [('cans', 2), ('bottles', 1), ('candles', 1), ('cardboard', 1)]); s.lootp((big[0] + big[2]) // 2, yy, big[1], 'food', 65)
    for sc in opens:                                                               # подъезд: ящики, мусор, следы
        for k in range(floors):
            yy = GT + 3 + 3 * k; c = [A3(22 * sc + u, v) for u in range(9, 13) for v in (4, 5)]; rc = (min(a for a, _ in c), min(b for _, b in c), max(a for a, _ in c), max(b for _, b in c)); s.op = s.openings(rc, yy); s.litter(rc, yy, [(i, 1) for i in rr.sample(('papers', 'bottles', 'leaves_pile', 'cardboard', 'decal_blood_drag', 'glass_floor', 'cans'), 2)]); s.onwall(rc, yy, [rr.choice(('decal_text_out', 'decal_moss', 'decal_blood', 'decal_crack', 'notice_board'))]); k == 0 and s.onwall(rc, yy, ['mailbox', 'mailbox', 'notice_board'])
            a, b = A3(22 * sc + 11, 5); q.get(a, yy + 1, b) == 0 and rr.random() < .6 and q.set(a, yy + 1, b, 'light', level=6)
    FLATS.append((x0, z0, w, d, floors, n_)); return A3
def rubble(x, z, rx, rz, n, y=None):
    for _ in range(n):
        a, b = int(x + r.gauss(0, rx)), int(z + r.gauss(0, rz)); yy = next((k for k in range(Y0, Y0 + 9) if q.get(a, k, b) == 0 and q.get(a, k - 1, b) != 0), Y0); (P_ if yy == Y0 else lambda i, u, w: s.prop(i, u, yy, w))(r.choice(('rubble_big', 'rubble_pile', 'rubble_big', 'slab_broken', 'rebar_bunch', 'bricks_pile', 'rubble_small')), a, b)
def chimney(cx, cz, y, h, r0=3.4):
    s.pad(cx - 4, cz - 4, cx + 4, cz + 4, y, T('concrete_dirty'), h + 5)
    for yy in range(y + 1, y + h + 1):
        rad = r0 - (yy - y - 1) * .028
        for a in range(-4, 5):
            for b in range(-4, 5): d = math.hypot(a, b); (q.set(cx + a, yy, cz + b, T('brick_red') if (yy - y - 1) // 5 % 2 or yy < y + h - 16 else T('brick_white')) if rad - 1.1 < d <= rad else None)
def boxhouse(x0, z0, x1, z1, h, wall, floor, roof='panel', over=1, para=True):
    """одноэтажная коробка с плоской крышей и карнизом"""
    s.pad(x0 - 1, z0 - 1, x1 + 1, z1 + 1, GT, T('concrete_dirty'), h + 10); q.fill(x0, GT, z0, x1, GT, z1, T(floor)); q.shell(x0, Y0, z0, x1, GT + h, z1, T(wall)); q.fill(x0 - over, Y0 + h, z0 - over, x1 + over, Y0 + h, z1 + over, T(roof)); para and q.shell(x0, Y0 + h + 1, z0, x1, Y0 + h + 1, z1, T(roof)); [q.set(r.randint(x0 + 2, x1 - 2), Y0 + h + 1, r.randint(z0 + 2, z1 - 2), 'stalunder:pipe', axis='y') for _ in range(3 if para else 0)]
def panes(x0, y0, z0, x1, y1, z1, br=.3):
    ew = x1 != x0
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1): q.set(x, y, z, 0) if r.random() < br else q.set(x, y, z, 'gray_stained_glass_pane', **(dict(east=True, west=True) if ew else dict(north=True, south=True)))
def lights(x0, z0, x1, z1, y, st=7, lv=8, p=.6): [q.get(x, y, z) == 0 and r.random() < p and q.set(x, y, z, 'light', level=lv) for x in range(x0, x1 + 1, st) for z in range(z0, z1 + 1, st)]
# ================================================================ посёлок
def town(E):
    use(E); CD = [T('concrete_dirty')] * 5 + [T('crushed')]; AB = [T('asphalt')] * 4 + [T('asphalt_broken')] * 2
    # ---- улицы: Горняков (с севера на юг) и Шахтёрская (поперёк), тротуары, дворовые проезды
    yard(296, 828, 303, 1008, AB, GT); [yard(a, 830, b, 1006, CD, GT) for a, b in ((292, 294), (305, 307))]; yard(210, 902, 426, 908, AB, GT); [yard(210, a, 291, b, CD, GT) for a, b in ((900, 901), (909, 910))]; [yard(308, a, 426, b, CD, GT) for a, b in ((900, 901), (909, 910))]
    [yard(*b, AB, GT) for b in ((210, 851, 262, 854), (210, 881, 262, 884), (262, 851, 266, 902), (398, 912, 404, 1000), (210, 962, 282, 965), (210, 976, 282, 979), (282, 911, 286, 996), (308, 850, 348, 856))]
    # ---- пятиэтажки
    flats(212, 836, 2, 2, 5, 'silicate', (0,), seed=501); flats(212, 887, 0, 2, 5, 'silicate', (1,), seed=502, W=12); flats(271, 838, 3, 2, 5, 'white', (0,), seed=503, hole=(40, 9, 13, 11), ratio=.5); flats(408, 913, 3, 2, 5, 'silicate', (1,), seed=504)
    rubble(277, 842, 5, 5, 46); rubble(269, 843, 2.5, 4, 14); [loot(x, z, c) for x, z, c in ((268, 847, 'home'), (269, 838, 'med'), (267, 842, 'tools'))]
    # ---- двухэтажки у водонапорной башни
    flats(214, 948, 2, 1, 2, 'yellow', (0,), 'slate', 511, 12, ratio=.8, balc=False); flats(256, 948, 2, 1, 2, 'redbrick', (0,), 'red', 512, 12, ratio=.8, balc=False); flats(214, 984, 0, 1, 2, 'redbrick', (0,), 'tin', 513, 12, ratio=.8, balc=False); flats(256, 984, 0, 1, 2, 'yellow', (), 'slate', 514, 12, balc=False)
    dec('water_tower', 247, 971, 180); D_([('rug_rack', 240, 973, 90), ('bench', 232, 967, 180), ('bench', 228, 974, 0), ('dumpster', 252, 981, 0), ('woodpile', 222, 973, 0), ('woodpile', 226, 973, 0), ('vaz_beige', 262, 964, 85), ('mosk_orange', 270, 977, 95), ('kennel', 251, 966, 90), ('sandbox', 236, 970, 0), ('swing', 268, 971, 90)]); [P_(*e) for e in (('clothesline', 258, 970, 0), ('stroller', 235, 967, 3), ('toys', 237, 973, 0), ('trash_bags', 253, 979, 0), ('trash_pile', 254, 982, 0), ('bicycle', 229, 962, 2), ('body_tarp', 244, 980, 4), ('decal_blood_floor', 243, 978, 0))]
    # ---- двор пятиэтажек
    D_([('slide', 232, 866, 90), ('swing', 224, 870, 0), ('carousel', 240, 872, 0), ('sandbox', 222, 862, 30), ('rocket', 246, 864, 0), ('rug_rack', 254, 874, 0), ('bench', 228, 859, 180), ('bench', 244, 859, 180), ('bench', 236, 877, 0), ('urn', 230.6, 859, 0), ('urn', 238.6, 877, 0), ('flowerbed', 250, 858, 0), ('flowerbed', 218, 877, 0), ('dumpster', 264.6, 893, 90), ('dumpster', 264.6, 896, 90), ('lamp_post', 236, 856, 180), ('lamp_post', 216, 879, 0), ('phone_booth', 288, 898, 180)]); [P_(*e) for e in (('clothesline', 250, 878, 0), ('toys', 223, 864, 0), ('toys', 233, 870, 0), ('stroller', 243, 861, 4), ('tyre_bed', 230, 877, 0), ('tyre_bed', 241, 877, 0), ('tyre_bed', 220, 857, 0), ('bicycle', 247, 856, 8), ('trash_bags', 266, 891, 0), ('trash_pile', 267, 898, 0), ('decal_blood_floor', 239, 868, 0), ('remains', 248, 869, 3), ('scarecrow', 226, 879, 0) if False else ('barrel_fire', 257, 861, 0))]
    D_([('vaz_red', 222, 852, 88), ('vaz_blue', 234, 853, 92), ('volga_black', 246, 852, 270), ('vaz_burnt', 228, 883, 85), ('mosk_green', 250, 882, 268), ('bukhanka_wreck', 264, 868, 10), ('zil131_wreck', 264, 884, 350), ('fence_po2', 208.6, 860, 90), ('fence_po2', 208.6, 866, 90)]); [loot(*e) for e in ((223, 865, 'home', 50), (238, 870, 'pockets'), (257, 864, 'food'), (265, 880, 'garage'))]
    # трансформаторная будка
    boxhouse(257, 866, 261, 871, 3, 'brick_white', 'floor_concrete', para=False); q.fill(259, Y0, 871, 260, Y0 + 1, 871, 0); rm = (258, 867, 260, 870); S_ALL(rm, Y0); s.seq(rm, Y0, 'north', ['switchgear', 'switchgear']); s.lootp(259, Y0, 869, 'tools', 70)
    # ---- теплотрасса: от котельной через улицу к домам
    x = 402.
    while x > 312:
        if not 374 < x < 382: s.at('heat_pipe', x - 3.4, Y0, 863.5, 0, False); s.mark(int(x - 7), 862, int(x), 865, 0)
        x -= 6.75
    s.at('heat_gate', 299.5, Y0, 863.5, 0, False, base=(293, 863)); [s.at('heat_pipe', a, Y0, 863.5, 0, False) for a in (289.4,)]
    # ---- котельная
    s.hall(404, 836, 426, 855, GT, 8, 'brick_red', gates=(('s', 415, 5, 4), ('w', 846, 3, 3)), roof='corr_rust', br=.45); rm = (405, 837, 425, 854); D_([('boiler', 410, 842, 0, Y0), ('boiler', 417, 842, 0, Y0)]); S_ALL(rm, Y0); s.seq(rm, Y0, 'east', ['switchgear', 'switchgear', 'console+arm', 'workbench*tools', 'box:toolbox', 'table_metal*food+stool']); s.seq(rm, Y0, 'south', ['box:locker', 'lockers3', 'box:locker'], 418); s.onwall(rm, Y0, ['shelf_tools', 'clock_wall', 'poster_1', 'key_board']); dec('pump', 422, 851, 90, Y0); s.litter(rm, Y0, [('decal_soot_floor', 3), ('papers', 1), ('bottles', 1)]); chimney(421, 862, GT, 40); dec('board_boiler', 415, 856.1, 0, Y0 + 5, m=False, strict=False)
    for a in range(-6, 7):
        for b in range(-5, 6):
            e = 3.4 - math.hypot(a, b * 1.15) * .62 + (n3[866 + b, 408 + a] - .5) * 1.2; [q.set(408 + a, GT + k, 866 + b, T('lignite')) for k in range(1, int(e) + 1)]; e >= 1 and s.mark(408 + a, 866 + b, 408 + a, 866 + b, 0)
    P_('wheelbarrow', 401, 868, 2); dec('zil131', 398, 858, 90); loot(400, 870, 'tools')
    # ---- гаражи
    for k in range(7):
        x = 312 + k * 5; op = k in (1, 4, 5); s.pad(x, 838, x + 5, 847, GT, T('concrete_dirty'), 8); q.shell(x, Y0, 838, x + 5, Y0 + 2, 846, T('brick_white') if k % 3 else T('brick_red')); q.fill(x, Y0 + 3, 838, x + 5, Y0 + 3, 847, T('concrete_dirty')); q.fill(x + 1, Y0, 846, x + 4, Y0 + 2, 846, 0) if op else None
        s.at('garage_gate_open' if op else 'garage_gate', x + 3, Y0, 846.9 if op else 847.1, 0, False, base=(x + 1 if op else x + 3, 847))
        if op:
            rm = (x + 1, 839, x + 4, 845); S_ALL(rm, Y0)
            if k == 4: dec('uaz469', x + 3, 842.4, 0, Y0); s.lootp(x + 1, Y0, 845, 'garage', 70)
            else: s.seq(rm, Y0, 'north', ['workbench*tools' if k == 1 else 'rack_parts*garage', 'box:toolbox']); s.seq(rm, Y0, 'west', ['tires', 'barrel_red', 'jerrycans']); s.seq(rm, Y0, 'east', ['rack_boxes*garage', 'gas']); s.onwall(rm, Y0, ['shelf_tools', 'shelf_jars']); s.litter(rm, Y0, [('decal_oil', 1), ('cans', 1)])
    D_([('vaz_wagon', 326, 853, 80), ('tires', 349, 849, 0), ('dumpster', 310.4, 848, 90)]); P_('tyre_stack', 341, 850); P_('decal_oil', 320, 852)
    # ---- универсам
    x0, z0, x1, z1 = 312, 878, 340, 896; boxhouse(x0, z0, x1, z1, 5, 'tile_wall', 'tile_floor', over=2); q.fill(x0 + 1, Y0, 884, x1 - 1, Y0 + 4, 884, T('wall_white')); q.fill(334, Y0, 884, 335, Y0 + 1, 884, 0); q.fill(330, Y0, z0, 332, Y0 + 2, z0, 0)
    [panes(a, Y0, z1, min(a + 5, x1 - 1), Y0 + 3, z1, .38) for a in range(x0 + 1, x1, 7)]; q.fill(325, Y0, z1, 327, Y0 + 2, z1, 0); s.guard(326, Y0, z1, 3); dec('board_shop', 326.5, z1 + 3.1, 0, Y0 + 4.95, m=False, strict=False); hall_ = (313, 885, 339, 895); S_ALL(hall_, Y0)
    [s.put_in('shop_shelf', hall_, Y0, a, b, yw, 'food' if r.random() < .22 else None, 55) for a, yw in ((315.4, 90), (317.8, 270), (321.0, 90), (323.4, 270), (330.6, 90), (333.0, 270), (336.4, 90)) for b in (887.4, 888.8, 890.2, 891.6)]; s.seq(hall_, Y0, 'north', ['shop_counter*food', 'shop_counter', 'shop_counter', 'box:fridge', 'fridge'], 313, 333); [s.put_in('cash_desk', hall_, Y0, a, 894, 90, 'pockets', 70) for a in (322.5, 330.5)]; s.litter(hall_, Y0, [('cans', 5), ('glass_floor', 5), ('cardboard', 4), ('papers', 3), ('trash_pile', 1)]); s.body(hall_, Y0); s.onwall(hall_, Y0, ['poster_3', 'clock_wall', 'decal_blood']); s.prop('chair_over', 324, Y0, 892)
    back = (313, 879, 339, 883); S_ALL(back, Y0); s.seq(back, Y0, 'north', ['pallet_crates', 'rack_boxes*food', 'rack_boxes', 'rack_boxes*food', 1, 'crate']); s.seq(back, Y0, 'west', ['box:cabinet', 'desk_crt*office+chair']); s.lootp(337, Y0, 880, 'food', 75); s.litter(back, Y0, [('cardboard', 4)]); lights(315, 886, 338, 895, Y0 + 3); lights(315, 881, 338, 882, Y0 + 3, p=.5); D_([('zil131_tent', 336, 872, 90), ('dumpster', 322, 875, 0), ('crate', 327, 876, 0), ('pallet_crates', 316, 875, 0)]); P_('cardboard', 325, 875)
    D_([('kiosk', 345, 897, 0), ('bench', 316, 899, 0), ('urn', 318, 899, 0), ('volga_militia', 334, 903.4, 80), ('vaz_beige', 318, 906.6, 275)])
    # ---- школа и площадка: сюда садились вертолёты
    s.office(352, 836, 402, 857, GT, 2, 'brick_white', 'Школа', ['class', 'class', 'boss', 'class', 'wc', 'class', 'store', 'class', 'eat', 'class', 'cab'], 's', 4); dec('board_school', 377.6, 858.12, 0, Y0 + 4.2, m=False, strict=False)
    yard(356, 868, 398, 892, AB, GT); [q.fill(a, GT, b, c, GT, d, T('wall_white')) for a, b, c, d in ((373, 876, 373, 884), (381, 876, 381, 884), (373, 880, 381, 880))]; D_([('hoop', 357, 880, 90), ('hoop', 397, 880, 270), ('floodlight', 358, 870, 45), ('floodlight', 396, 890, 225), ('generator', 354, 893, 0), ('paz672', 388, 887, 95), ('bukhanka_med', 364, 887, 80), ('crate', 367, 872, 0), ('ammo_boxes', 369, 872, 0), ('pallet_crates', 391, 872, 0)]); [P_(*e) for e in (('barrel_fire', 368, 871, 0), ('barrel_fire', 386, 871, 0), ('barrel_fire', 368, 889, 0), ('suitcase', 383, 889, 0), ('suitcase', 380, 890, 4), ('suitcase', 377, 888, 2), ('toys', 378, 890, 0), ('clothes', 382, 886, 0), ('papers', 375, 887, 0), ('body_tarp', 362, 883, 0), ('body_tarp', 362, 881, 0), ('shells', 371, 873, 0), ('stroller', 385, 883, 5))]; [loot(*e) for e in ((367, 874, 'ammo', 75), (379, 889, 'home'), (363, 884, 'med', 75), (391, 874, 'food', 70))]
    # ---- поликлиника, поссовет с милицией
    s.office(212, 916, 258, 937, GT, 2, 'wall_white', 'Поликлиника', ['med', 'med', 'cab', 'med', 'wc', 'store', 'med', 'lock', 'med', 'boss'], 'n', 4); dec('board_clinic', 235.6, 915.9, 180, Y0 + 4.2, m=False, strict=False); [dec('gurney', x, z, a, Y0 + k * 4) for x, z, a, k in ((222, 926.6, 0, 0), (244, 927, 5, 0), (228, 926.6, 0, 1))]; D_([('bukhanka_med', 226, 913, 90), ('bench', 246, 913, 0)]); [P_(*e) for e in (('body_tarp', 218, 913, 0), ('body_tarp', 221, 913, 0), ('decal_blood_drag', 236, 914, 0))]
    s.office(264, 916, 291, 937, GT, 2, 'brick_red', 'Поссовет', ['post', 'arms', 'cell', 'cab', 'boss', 'cab', 'sleep', 'ctrl'], 'n', 4); dec('board_police', 272, 915.9, 180, Y0 + 4.2, m=False, strict=False); dec('board_council', 283, 915.9, 180, Y0 + 4.2, m=False, strict=False); D_([('volga_militia', 268, 912.4, 90), ('uaz469', 287, 911.6, 270)])
    # ---- площадь с памятником
    yard(308, 911, 352, 946, [T('tile_floor')] * 3 + [T('concrete_dirty')] * 3, GT); dec('monument', 330, 928, 180); D_([(i, x, z, a) for i, x, z, a in [('flowerbed', 330 + a * 6, 928 + b * 6, 0) for a in (-1, 1) for b in (-1, 1)] + [('bench', 318, 928, 90), ('bench', 342, 928, 270), ('bench', 330, 916, 180), ('bench', 324, 940, 0), ('urn', 318, 930, 0), ('urn', 342, 930, 0), ('lamp_post', 312, 914, 135), ('lamp_post', 348, 914, 225), ('lamp_post', 312, 942, 45), ('lamp_post', 348, 942, 315), ('phone_booth', 350, 922, 270), ('phone_booth', 350, 924, 270), ('kiosk', 347, 934, 270), ('btr80_wreck', 321, 919, 40), ('jersey', 310, 922, 90), ('jersey', 310, 926, 90)]])
    [P_(*e) for e in (('sandbag_wall', 324, 924, 4), ('sandbag_loophole', 324, 925, 4), ('sandbag_wall', 324, 926, 4), ('sandbag_half', 325, 923, 0), ('shells', 326, 925, 0), ('decal_blood_floor', 328, 936, 0), ('body_tarp', 334, 938, 0), ('body_tarp', 336, 938, 1), ('remains', 339, 921, 5), ('papers', 330, 935, 0), ('papers', 315, 936, 0), ('trash_pile', 346, 930, 0), ('decal_soot_floor', 320, 922, 0))]; [loot(*e) for e in ((326, 926, 'rifle', 60), (322, 922, 'ammo', 70), (338, 922, 'pockets'))]
    dk()
    # ---- столовая и почта
    x0, z0, x1, z1 = 360, 914, 396, 928; boxhouse(x0, z0, x1, z1, 4, 'brick_white', 'tile_floor'); q.fill(380, Y0, z0 + 1, 380, Y0 + 3, z1 - 1, T('wall_green')); [panes(a, Y0 + 1, z0, a + 3, Y0 + 2, z0, .35) for a in (362, 367, 375, 382, 391)]; q.fill(371, Y0, z0, 372, Y0 + 2, z0, 0); q.fill(387, Y0, z0, 388, Y0 + 2, z0, 0); q.fill(362, Y0, z1, 363, Y0 + 1, z1, 0); dec('board_canteen', 372, z0 - 1.1, 180, Y0 + 3.75, m=False, strict=False); dec('board_post', 388, z0 - 1.1, 180, Y0 + 3.75, m=False, strict=False)
    rm = (361, 915, 379, 927); S_ALL(rm, Y0); s.seq(rm, Y0, 'south', ['stove', 'stove', 'kitchen', 'sink', 'box:fridge', 'food_shelf*food'], 364); [s.put_in('shop_counter', rm, Y0, a, 923.4, 180, 'food' if a > 372 else None) for a in (368, 370.1, 372.2, 374.3)]; [s.table('table_kitchen', rm, Y0, a, b, 0, 4, 'food' if (a + b) % 2 else None) for a in (364, 368, 375, 378) for b in (917, 920)]; s.onwall(rm, Y0, ['poster_3', 'clock_wall', 'shelf_service', 'shelf_dishes']); s.litter(rm, Y0, [('cans', 2), ('papers', 1), ('glass_floor', 2)])
    rm = (381, 915, 395, 927); S_ALL(rm, Y0); s.seq(rm, Y0, 'south', ['rack_boxes*home', 'rack_boxes', 'box:cabinet', 'rack_boxes*office', 'box:safe']); [s.put_in('cash_desk', rm, Y0, a, 921, 180, 'office' if a < 385 else None) for a in (383, 386)]; s.seq(rm, Y0, 'east', ['bench', 'chair']); s.onwall(rm, Y0, ['mailbox', 'mailbox', 'notice_board', 'clock_wall', 'poster_1']); s.litter(rm, Y0, [('papers', 7), ('cardboard', 2)]); lights(363, 917, 394, 926, Y0 + 2)
    # ---- рынок
    yard(360, 934, 397, 960, [T('crushed'), T('concrete_dirty'), 'coarse_dirt'], GT)
    for z in (938, 946, 954):
        for a in (362, 378): [q.fill(b, Y0, c, b, Y0 + 2, c, 'spruce_fence') for b in (a, a + 6, a + 12) for c in (z, z + 3)]; q.fill(a - 1, Y0 + 3, z - 1, a + 13, Y0 + 3, z + 4, T(('corr_blue', 'corr_rust', 'corr_gray')[(z // 8 + a) % 3])); [r.random() < .8 and dec('table_metal', a + 2 + k * 2.4, z + 1.6, 0, Y0) for k in range(5)]; [P_(i, a + r.randint(0, 12), z + r.choice((0, 3))) for i in r.sample(('crate_broken', 'crate', 'potato_sacks', 'basket', 'jars', 'cardboard', 'crate_bottles', 'trash_bags', 'pallet_broken'), 5)]; loot(a + 3, z + 3, 'food', 60)
    # ---- эвакопункт у южного выезда
    yard(354, 966, 402, 1002, [T('crushed'), 'coarse_dirt', T('dirt_road')], GT); D_([('zil131_kung', 362, 972, 90), ('zil131_tent', 374, 971, 85), ('paz672', 388, 972, 92), ('container', 358, 996, 0), ('container_open', 364, 996, 0), ('water_tank', 370, 997, 0), ('generator', 374, 997, 0), ('floodlight', 356, 968, 45), ('floodlight', 398, 998, 225), ('btr80', 394, 990, 200), ('sign_zone', 352, 984, 270), ('radio', 377, 996, 0), ('table_metal', 380, 996, 0), ('stool', 380, 997.4, 180)]); q.fill(376, Y0 + 3, 992, 390, Y0 + 3, 998, T('corr_gray')); [q.fill(a, Y0, b, a, Y0 + 2, b, 'spruce_fence') for a in (376, 383, 390) for b in (992, 998)]; [dec('cot', a, 994.6, 0, Y0) for a in (384, 386.4, 388.8)]
    [P_('body_tarp', 358 + k % 6 * 3, 980 + k // 6 * 3, 4 + r.choice((0, 8))) for k in range(17) if k not in (4, 11)]; [P_('barbed_coil', a, 1003, 0) for a in range(354, 402)]; [P_(*e) for e in (('sandbag_wall', 404, 980, 4), ('sandbag_loophole', 404, 981, 4), ('sandbag_wall', 404, 982, 4), ('papers', 372, 985, 0), ('papers', 381, 987, 0), ('suitcase', 368, 990, 0), ('clothes', 378, 984, 0), ('barrel_fire', 392, 982, 0), ('decal_blood_floor', 366, 987, 0))]; [loot(*e) for e in ((386, 996, 'med', 80), (380, 995, 'tech', 65, .9), (366, 993, 'ammo', 75), (372, 993, 'food', 70), (361, 976, 'rifle', 55))]
    # ---- въезд: стела, кордон; юг: шлагбаум
    dec('stele', 285, 822, 155, None, strict=False); D_([('jersey', 297, 832, 0), ('jersey', 302, 836, 0), ('uaz469_wreck', 309.6, 832, 20), ('sign_zone', 308, 829, 180), ('floodlight', 291, 834, 200), ('bus_stop', 311, 868, 270), ('lamp_post', 308.6, 844, 270), ('lamp_post', 291, 870, 90), ('lamp_post', 308.6, 892, 270), ('lamp_post', 290.6, 942, 90), ('lamp_post', 309, 958, 270), ('lamp_post', 290.6, 976, 90), ('lamp_post', 246, 911.4, 0), ('lamp_post', 372, 911.4, 0), ('lamp_post', 404, 898.6, 180), ('lamp_post', 262, 898.6, 180)]); [P_(*e) for e in (('sandbag_wall', 292, 836, 0), ('sandbag_loophole', 293, 836, 0), ('sandbag_wall', 294, 836, 0), ('shells', 293, 838, 0), ('barrel_fire', 306, 838, 0))]; loot(293, 839, 'ammo', 65)
    D_([('btr80', 306, 998, 170), ('jersey', 297, 1000, 0), ('jersey', 302, 996, 0), ('sign_zone', 292, 1002, 0), ('floodlight', 293, 996, 160), ('paz672', 299, 978, 8), ('vaz_blue', 298, 962, 355), ('volga_white', 301.6, 950, 185), ('mosk_orange', 297.6, 926, 10), ('bukhanka', 301.6, 890, 175), ('vaz_burnt', 298, 874, 25), ('vaz_wagon', 260, 905, 85), ('zil131', 392, 905, 95), ('heat_pipe', 289.4, 863.5, 0) if False else ('urn', 293, 868, 0)]); [P_('barrier' if k < 7 else 'barrier_end', 296 + k, 1003, 0) for k in range(8)]; [P_(*e) for e in (('sandbag_wall', 305, 1002, 0), ('sandbag_wall', 306, 1002, 0), ('suitcase', 300, 970, 0), ('papers', 298, 968, 0), ('body_tarp', 302, 985, 0), ('stroller', 297, 955, 3), ('trash_bags', 304, 940, 0), ('decal_blood_drag', 299, 934, 0), ('papers', 280, 904, 0), ('shells', 330, 905, 0), ('decal_soot_floor', 298, 876, 0))]
    [dec('power_pole', x, 899, 0) for x in (216, 240, 264, 352, 376, 400)]; [PLANT.append((x, z, t)) for x, z, t in [(289, k, 'birch_1' if k % 3 else 'birch_2') for k in range(842, 1000, 13) if k not in (907,)] + [(309, k, 'birch_3') for k in (948, 976, 988)] + [(a, b, 'birch_2') for a, b in ((230, 874), (246, 878), (218, 868), (314, 936), (346, 918), (232, 944), (250, 944), (330, 950), (358, 932), (262, 968), (222, 968))] + [(a, b, 'bush_1') for a, b in ((226, 857), (240, 857), (214, 911), (252, 911), (320, 946), (340, 946), (356, 863), (394, 863))]]
    FOES.extend([('npc:raider', 330, 936, 3, 80), ('npc:raider', 380, 984, 4, 85), ('npc:raider', 299, 992, 3, 75), ('npc:scav', 236, 866, 3, 75), ('npc:scav', 246, 972, 2, 70), ('npc:scav', 376, 950, 3, 75), ('npc:scav', 377, 880, 3, 70), ('blind_dog', 226, 892 - 24, 3, 55), ('snork', 284, 846, 2, 60), ('npc:scav', 330, 858, 2, 65), ('flesh', 420, 890, 2, 50)])
def dk():
    """дом культуры: портик, вестибюль, зал на полторы сотни мест, сцена. В зале собирали на эвакуацию, потом сделали мертвецкую"""
    x0, z0, x1, z1 = 312, 954, 348, 988; h = 9; boxhouse(x0, z0, x1, z1, h, 'wall_white', 'tile_floor'); q.shell(x0, Y0, z0, x1, Y0, z1, T('concrete_dirty')); s.pad(x0 - 1, z0 - 7, x1 + 1, z0 - 1, GT, T('concrete_dirty'), 16)
    [q.fill(x0 + 2 + k, Y0 - 1 + 0, z0 - 6 + k, x1 - 2 - k, Y0 - 1, z0 - 1, T('concrete_dirty')) for k in range(1)]; [q.fill(a, Y0, z0 - 4, a, Y0 + h - 2, z0 - 4, T('limestone')) for a in (316, 321, 326, 334, 339, 344)]; q.fill(x0 + 2, Y0 + h - 1, z0 - 5, x1 - 2, Y0 + h, z0 - 1, T('panel')); [q.fill(330 - 14 + k * 2, Y0 + h + 1 + k // 2, z0 - 5, 330 + 14 - k * 2, Y0 + h + 1 + k // 2, z0 - 4, T('wall_white')) for k in range(7)]
    dec('board_dk', 330.5, z0 - 5.1, 180, Y0 + h - 1.05, m=False, strict=False); dec('slogan', 330.5, z0 + 4, 180, Y0 + h + 1, m=False, strict=False)
    q.fill(328, Y0, z0, 332, Y0 + 2, z0, 0); s.guard(330, Y0, z0, 4); [panes(a, Y0 + 1, z0, a + 2, Y0 + 5, z0, .35) for a in (315, 320, 338, 343)]; [panes(xx, Y0 + 4, b, xx, Y0 + 6, b + 1, .3) for xx in (x0, x1) for b in (966, 971, 976)]
    zw = 962; q.fill(x0 + 1, Y0, zw, x1 - 1, Y0 + h - 1, zw, T('wall_white')); [q.fill(a, Y0, zw, a + 1, Y0 + 2, zw, 0) for a in (318, 329, 330, 341)]; q.fill(329, Y0, zw, 331, Y0 + 2, zw, 0); lob = (x0 + 1, z0 + 1, x1 - 1, zw - 1); S_ALL(lob, Y0)
    s.seq(lob, Y0, 'west', ['cash_desk*pockets', 'box:coat_rack', 'box:coat_rack']); s.seq(lob, Y0, 'east', ['wardrobe', 'box:locker', 'bench']); s.seq(lob, Y0, 'south', ['bench', 'bench'], 320, 328); [s.prop('body_tarp', a, Y0, b, 4) for a in (334, 337, 340) for b in (957, 959) if q.get(a, Y0, b) == 0]; s.litter(lob, Y0, [('papers', 4), ('candles', 2), ('decal_blood_floor', 2), ('leaves_pile', 2)]); s.onwall(lob, Y0, ['poster_1', 'poster_2', 'poster_3', 'notice_board', 'mirror_wall', 'clock_wall']); s.lootp(336, Y0, 960, 'med', 70); s.lootp(322, Y0, 957, 'pockets', 60); lights(316, 957, 346, 960, Y0 + 5, 8, 9, .7)
    q.fill(x0 + 1, Y0, 980, x1 - 1, Y0, z1 - 1, 'dark_oak_planks'); q.fill(x0 + 1, Y0 + 1, 980, x0 + 4, Y0 + h - 1, 980, T('wall_white')); q.fill(x1 - 4, Y0 + 1, 980, x1 - 1, Y0 + h - 1, 980, T('wall_white')); q.fill(x0 + 5, Y0 + h - 2, 980, x1 - 5, Y0 + h - 1, 980, 'red_wool'); [q.fill(a, Y0 + 1, 981, a + 1, Y0 + h - 3, 981, 'red_wool') for a in (317, 341)]; [q.fill(a, Y0, 979, a + 1, Y0, 979, 'dark_oak_stairs', facing='south', half='bottom', shape='straight') for a in (314, 345)]
    hall_ = (x0 + 1, zw + 1, x1 - 1, 979); S_ALL(hall_, Y0)
    for k in range(9):
        for a in (315.2, 317.8, 320.4, 323.0, 336.6, 339.2, 341.8):
            if r.random() < (.72 if a < 330 else .45): s.at('seats4', a + 1.0, Y0, 965.4 + k * 1.45, 180 + r.choice((0, 0, 0, 5, 355)), True)
    [s.prop('body_tarp', a, Y0, b, 4 + r.choice((0, 8))) for a in (328, 331, 334) for b in (967, 970, 973) if q.get(a, Y0, b) == 0]; s.litter(hall_, Y0, [('papers', 5), ('decal_blood_floor', 3), ('candles', 3), ('suitcase', 2), ('clothes', 2)]); s.onwall(hall_, Y0, ['radiator', 'radiator', 'radiator', 'decal_text_dead', 'decal_leak'], 1); lights(316, 966, 346, 978, Y0 + 6, 8, 8, .6)
    st = (x0 + 1, 981, x1 - 1, z1 - 1); yy = Y0 + 1; dec('piano', 319, 984, 60, yy); D_([('table_metal', 330, 984, 0, yy), ('chair', 329.4, 985.2, 180, yy), ('chair', 331, 985.3, 175, yy), ('radio', 336, 986, 0, yy)]); s.box('gun_crate', 344, yy, 986, 'north'); s.lootp(330, yy + .9, 984, 'boss', 80) if False else s.lootp(333, yy, 983, 'rifle', 60); s.lootp(320, yy, 986, 'home', 60); s.litter(st, yy, [('papers', 2), ('shells', 2), ('bottles', 1)]); s.body(st, yy, ('remains',)); q.fill(346, yy, z1, 346, yy + 1, z1, 0); q.fill(345, GT + 1, z1 + 1, 347, GT + 1, z1 + 1, 'stalunder:concrete_stairs', facing='north', half='bottom', shape='straight'); lights(318, 984, 344, 984, yy + 4, 8, 8, .8)
    FOES.append(('npc:raider', 330, 957, 3, 80)); FOES.append(('controller', 326, 976, 1, 35))
# ================================================================ лес: тропы и то, что вдоль них; дальние дороги
def booth(x, z, f):
    y = s.y(x, z); s.pad(x - 3, z - 3, x + 3, z + 3, y, T('concrete_dirty'), 6); q.shell(x - 2, y + 1, z - 2, x + 2, y + 3, z + 2, T('brick_white')); q.fill(x - 3, y + 4, z - 3, x + 3, y + 4, z + 3, T('corr_gray')); dx, dz = VEC[f]; q.fill(x + dx * 2, y + 1, z + dz * 2, x + dx * 2, y + 2, z + dz * 2, 0); s.dress('post', (x - 1, z - 1, x + 1, z + 1), y + 1)
def tower(x, z):
    """охотничья вышка: четыре столба, помост, навес, лестница"""
    y = s.y(x, z); s.pad(x - 3, z - 3, x + 3, z + 3, y, 'coarse_dirt', 14); [q.fill(x + a, y + 1, z + b, x + a, y + 9, z + b, 'spruce_fence') for a in (-2, 2) for b in (-2, 2)]; q.fill(x - 2, y + 6, z - 2, x + 2, y + 6, z + 2, 'dark_oak_planks'); [q.set(x + a, y + 7, z + b, 'spruce_fence') for a in range(-2, 3) for b in range(-2, 3) if abs(a) == 2 or abs(b) == 2]; q.fill(x - 3, y + 10, z - 3, x + 3, y + 10, z + 3, T('corr_rust')); q.fill(x, y + 1, z + 3, x, y + 6, z + 3, 'spruce_planks') if False else None
    for k in range(1, 8): q.set(x, y + k, z + 2, 'spruce_planks') if k < 6 else None; q.set(x, y + k, z + 3, 'ladder', facing='south') if k < 7 else None
    q.set(x, y + 6, z + 2, 'dark_oak_planks'); q.fill(x, y + 7, z + 2, x, y + 8, z + 2, 0); q.set(x, y + 7, z + 3, 'ladder', facing='south') if False else None; s.prop('crate', x - 1, y + 7, z - 1); s.prop('cans', x + 1, y + 7, z); s.prop('mattress', x - 1, y + 7, z + 1, 0); s.lootp(x + 1, y + 7, z - 1, 'rifle', 60); s.lootp(x, y + 7, z, 'ammo', 70)
def dugout(x, z):
    """землянка: сруб в земле, накат из брёвен, вход с юга"""
    y = s.y(x, z); q.fill(x - 4, y - 3, z - 3, x + 4, y + 1, z + 3, 'spruce_planks'); q.fill(x - 3, y - 2, z - 2, x + 3, y, z + 2, 0); q.fill(x - 4, y + 1, z - 3, x + 4, y + 1, z + 3, 'spruce_log', axis='x'); q.fill(x - 3, y + 2, z - 2, x + 3, y + 2, z + 2, 'coarse_dirt'); [q.set(a, y + 2 if abs(a - x) < 4 and abs(b - z) < 3 else y + 1, b, 'grass_block', snowy='false') for a in range(x - 5, x + 6) for b in range(z - 4, z + 4) if (abs(a - x) == 5 or b == z - 4) and q.get(a, y + 1, b) in s.q.soft]
    for k in range(4): q.fill(x, y - 2 + k, z + 3 + k, x + 1, y + 2 + k, z + 3 + k, 0); q.fill(x, y - 3 + k, z + 3 + k, x + 1, y - 3 + k, z + 3 + k, 'spruce_stairs', facing='south', half='bottom', shape='straight') if k else q.fill(x, y - 3, z + 3, x + 1, y - 3, z + 3, 'spruce_planks')
    s.mark(x - 5, z - 4, x + 5, z + 7, 0); rm = (x - 3, z - 2, x + 3, z + 2); yy = y - 2; s.work = 'tea'; S_ALL(rm, yy); s.seq(rm, yy, 'north', ['cot_bare', 'burzhuika', 'cot_bare']); s.seq(rm, yy, 'east', ['table_kitchen*food+stool']); s.seq(rm, yy, 'west', ['box:gun_crate', 'box:duffel']); s.work = None; s.litter(rm, yy, [('cans', 1), ('candles', 1), ('shells', 1)]); s.lootp(x, yy, z, 'med', 60); q.set(x + 2, y, z - 1, 'light', level=8)
def forest(E):
    use(E); hs = m_gv['HOUSE']; yg = lambda x, z: s.y(x, z)
    hs('small', 'green', .3, 249, 704, 3, 641, 'camp'); [P_(*e) for e in (('chop_block', 244, 710, 0), ('tools_lean', 252, 711, 0) if False else ('wheelbarrow', 243, 713, 3), ('campfire_out', 242, 702, 0), ('log_seat', 242, 700, 0), ('log_seat', 240, 702, 4), ('beehive', 262, 700, 12), ('beehive', 262, 703, 12), ('body_tarp', 241, 716, 3))]; D_([('woodpile', 254, 712, 0), ('well', 238, 709, 0)]); loot(243, 703, 'food', 70)      # сторожка лесника на развилке
    tower(546, 778); tower(222, 742); dugout(508, 800)
    # стоянка на развилке троп: костёр, лежаки, ящики
    x, z = 566, 732; [P_(i, x + a, z + b, ro) for i, a, b, ro in (('campfire_out', 0, 0, 0), ('log_seat', 0, -2, 0), ('log_seat', 2, 0, 4), ('log_seat', -2, 1, 4), ('mattress', 3, 4, 2), ('mattress', -3, 4, 6), ('crate', 4, -2, 0), ('crate_broken', 5, -1, 0), ('cans', 1, 1, 0), ('bottles', -1, 2, 0), ('jerrycan', 5, 2, 0), ('tin_lean', -4, -2, 4), ('papers', 2, 3, 0), ('remains', -4, 1, 3))]; dec('uaz469', x + 9, z + 2, 130); [loot(*e) for e in ((x + 1, z + 2, 'food', 75), (x + 4, z - 1, 'ammo', 65), (x - 3, z + 3, 'pockets', 60))]
    # брошенная радиостанция связистов
    D_([('zil131_kung', 604, 788, 60), ('generator', 598, 792, 0), ('radio', 610, 794, 200), ('table_metal', 608, 795, 0), ('antenna', 600, 796, 0), ('floodlight', 613, 786, 250), ('crate', 597, 787, 0)]); [P_(*e) for e in (('cable_coil', 602, 794, 0), ('cable_floor', 604, 795, 0), ('papers', 607, 797, 0), ('body_tarp', 611, 798, 5), ('shells', 612, 792, 0), ('jerrycan', 599, 794, 0))]; [loot(*e) for e in ((607, 793, 'tech', 80), (598, 789, 'tools', 65), (610, 797, 'med', 50))]
    # лесосека у восточной дороги
    D_([('woodpile', 640, 978, 0), ('woodpile', 644, 978, 0), ('woodpile', 640, 974, 10), ('mtz80_wreck', 650, 980, 40), ('mtz80', 630, 975, 200), ('zil131_wreck', 660, 978, 80)]); [P_(*e) for e in (('planks_stack', 636, 979, 0), ('planks_stack', 635, 976, 1), ('planks_mess', 645, 982, 0), ('log_seat', 641, 983, 0), ('campfire_out', 641, 981, 0), ('chop_block', 648, 975, 0), ('tyre', 655, 981, 0), ('jerrycan', 632, 979, 0))]; [loot(*e) for e in ((642, 982, 'food', 60), (652, 983, 'tools', 70), (633, 978, 'garage', 60))]
    # родник с крестом на западной тропе; ряд безымянных могил в лесу
    D_([('well', 186, 994, 0), ('bench', 182, 996, 90)]); [P_(*e) for e in (('grave', 190, 997, 8), ('candles', 190, 996, 0), ('bucket', 187, 996, 0))]; loot(184, 995, 'pockets', 55)
    [P_('grave' if k % 4 else 'body_tarp', 470 + k % 5 * 4, 1005 + k // 5 * 3, 8) for k in range(10)]; [P_(*e) for e in (('tools_lean', 468, 1003, 0) if False else ('wheelbarrow', 468, 1003, 2), ('lamp_kerosene', 478, 1003, 0))]; dec('sign_radiation', 466, 1000, 0); loot(476, 1003, 'home', 50)
    # машина на западной лесной тропе: подорвались
    D_([('uaz469_wreck', 183, 560, 25), ('sign_zone', 190, 540, 0)]); [P_(*e) for e in (('decal_soot_floor', 184, 564, 0), ('remains', 187, 562, 2), ('barbed_coil', 176, 548, 2), ('barbed_coil', 177, 549, 2), ('shells', 186, 557, 0), ('crate_broken', 180, 564, 0))]; [loot(*e) for e in ((186, 561, 'ammo', 70), (181, 563, 'med', 55))]
    # дальние дороги: столбы, заставы, брошенное
    for P, i0, i1, sd in ((TWEST, 10, 200, 1), (TEAST, 12, 590, -1), (QEAST, 10, 370, 1), (NORTH, 60, 206, 1)):
        L_ = line([(x, z, 0) for x, z, _ in P]); g = np.gradient(L_[:, :2], axis=0)
        for k in range(i0, min(i1, len(L_)), 27):
            u, v = g[k] / np.linalg.norm(g[k]); x, z = L_[k, 0] - v * 7.5 * sd, L_[k, 1] + u * 7.5 * sd; 1 < x < N - 2 and 1 < z < NZ - 2 and dec('power_pole', x, z, 90 if abs(u) < abs(v) else 0)
    booth(178, 917, 'north'); D_([('jersey', 172, 905.6, 90), ('jersey', 176, 910.6, 90), ('sign_zone', 168, 902, 270), ('floodlight', 180, 902, 300), ('uaz469', 188, 912.5, 80)]); [P_('barrier' if k < 5 else 'barrier_end', 174, 904 + k, 4) for k in range(6)]; [P_(i, 180, z, 4) for i, z in (('sandbag_wall', 900), ('sandbag_loophole', 901), ('sandbag_wall', 902))]; loot(184, 914, 'ammo', 65)
    booth(722, 490, 'south'); D_([('jersey', 728, 498, 90), ('jersey', 724, 503, 90), ('sign_zone', 732, 494, 90), ('btr80_wreck', 712, 496, 70), ('volga_militia', 704, 503, 95)]); [P_('barrier' if k < 5 else 'barrier_end', 726, 497 + k, 4) for k in range(6)]; loot(716, 493, 'rifle', 50)
    D_([('bus_stop', 474, 902.4, 0), ('paz672', 540, 922, 95), ('vaz_red', 556, 919, 80), ('vaz_burnt', 580, 918, 110), ('zil131_tent', 616, 912, 85), ('volga_white', 500, 917, 280), ('sign_turn', 456, 913, 90), ('bukhanka_med', 212, 905, 92), ('mosk_orange', 196, 906, 85)]); [P_(*e) for e in (('suitcase', 545, 926, 0), ('papers', 548, 918, 0), ('clothes', 552, 924, 0), ('body_tarp', 571, 922, 3), ('decal_soot_floor', 582, 915, 0), ('crate_broken', 624, 915, 0), ('crate', 626, 909, 0), ('remains', 476, 905, 0), ('trash_bags', 470, 903, 0), ('shells', 610, 917, 0))]; [loot(*e) for e in ((547, 925, 'home', 60), (625, 912, 'food', 75), (574, 923, 'pockets', 60), (477, 903, 'pockets', 50))]
    FOES.extend([('npc:scav', 246, 712, 2, 70), ('npc:sniper', 546, 778, 1, 45), ('npc:scav', 562, 736, 3, 75), ('npc:raider', 606, 796, 2, 70), ('wolf', 640, 990, 3, 60), ('npc:raider', 182, 908, 3, 80), ('npc:raider', 716, 500, 3, 75), ('boar', 520, 850, 3, 60), ('blind_dog', 200, 620, 4, 60), ('bloodsucker', 508, 812, 1, 40), ('wolf', 480, 700, 2, 50), ('npc:scav', 550, 920, 3, 70)])
