"""Обстановка по смыслу: ряды вдоль стен в понятном порядке, проходы и двери свободны, рядом с мебелью — свой ящик, добыча лежит на столах.
Запись ряда: 'вещь', 'box:ящик', 'p:мелочь stalprops', число — промежуток; 'вещь*добыча' — положить на стол, 'вещь+chair' — стул перед ней, 'a|b' — что влезет."""
import math
from qw import *
S16 = dict(north=0, east=4, south=8, west=12); OPP = dict(north='south', south='north', east='west', west='east'); LEFT = dict(north='west', west='south', south='east', east='north')
FLAT = {f'stalprops:{i}' for i in ('papers', 'cans', 'bottles', 'leaves_pile', 'shells', 'candles', 'glass_floor', 'cardboard', 'boards_torn', 'boards_window', 'cable_floor', 'bricks_scatter', 'rubble_small', 'remains', 'remains_sitting', 'body_tarp', 'free', 'shelf_tools', 'shelf_folders', 'shelf_service', 'shelf_meds', 'shelf_empty', 'key_board', 'notice_board', 'jars', 'pots', 'books', 'lamp_kerosene', 'mattress', 'clothes', 'boots_pair', 'rug_runner', 'toys', 'chair_over', 'scarecrow', 'mailbox', 'curtain', 'clock_wall', 'photos_wall', 'calendar_wall', 'mirror_wall', 'poster_1', 'poster_2', 'poster_3', 'broom', 'tools_lean', 'ladder_lean', 'shelf_jars', 'shelf_books', 'shelf_dishes', 'radiator', 'sign_village', 'clothesline')}
PB = {l.split('|')[0]: ([tuple(map(float, b.split(','))) for b in l.split('|')[6].split(';')], int(l.split('|')[8])) for l in open(os.path.dirname(os.path.abspath(__file__)) + '/../props/res/props.txt', encoding='utf8') if l.count('|') >= 8}
WORK = dict(office=('phone', 'journal', 'desk_lamp', 'folders_stack', 'abacus', 'typewriter', 'glass_holder', 'ashtray', 'folders_stack', 'lunch'), bench=('vise', 'tools_set', 'tools_set', 'helmet_work', 'lunch', 'soldering', 'ashtray', 'drawings'), tea=('tea_set', 'dinner_set', 'samovar', 'glass_holder', 'tea_set', 'ashtray'), cook=('pots', 'dinner_set', 'tea_set', 'jars'), lab=('microscope', 'flasks', 'journal', 'oscilloscope', 'folders_stack', 'desk_lamp', 'flasks'), command=('phone', 'radio_set', 'journal', 'drawings', 'glass_holder', 'ashtray', 'desk_lamp', 'phone'), map=('drawings', 'journal', 'ashtray', 'glass_holder', 'phone'), shop=('abacus', 'journal', 'jars', 'glass_holder'))      # что лежит на рабочем месте
TWORK = dict(workbench='bench', desk_crt='office', desk_lcd='office', table_metal='office', table_kitchen='tea', kitchen='cook', map_table='map', stove='cook')
class Dress:
    work = None; modern = False
    # ---- столы: рабочие вещи точно на столешнице (stalprops:free)
    _sf = {}
    def surface(s, i):
        """свободное место столешницы в точках: маска [z, x], начало; занято тем, что уже стоит на столе"""
        if i not in s._sf:
            import cv2; T = s.TOPS[i] * 16; b = open(f'{DRES}/assets/staldecor/mesh/{i}.dm', 'rb').read()[8:]; P = np.frombuffer(b, dtype=[('p', '>f4', 3), ('n', 'V8')])['p'].astype(float).reshape(-1, 3, 3) * 1.12 * 16; o = np.floor(P[..., [0, 2]].min((0, 1))).astype(int) - 1; C = {}; sz = np.ceil(P[..., [0, 2]].max((0, 1))).astype(int) - o + 2; ok, no = np.zeros((sz[1], sz[0]), np.uint8), np.zeros((sz[1], sz[0]), np.uint8)
            for t in P:                                                              # высота столешницы — по самой модели
                if np.ptp(t[:, 1]) < .5 and abs(t[:, 1].mean() - T) < 1.6: e, f = t[1] - t[0], t[2] - t[0]; k = round(t[:, 1].mean(), 1); C[k] = C.get(k, 0) + abs(e[0] * f[2] - e[2] * f[0])
            T = max(k for k in C if C[k] > max(C.values()) * .4)
            for t in P:
                q = np.round(t[:, [0, 2]] - o).astype(np.int32)
                if t[:, 1].max() > T + .6 and t[:, 1].min() < T + 9: cv2.fillConvexPoly(no, q, 1); cv2.polylines(no, [q], True, 1)
                elif abs(t[:, 1].mean() - T) < .35 and np.ptp(t[:, 1]) < .5: cv2.fillConvexPoly(ok, q, 1)
            s._sf[i] = (ok & ~cv2.dilate(no, np.ones((3, 3), np.uint8)) & 1, o, T)
        return s._sf[i]
    def desks(s, zones=()):
        """на каждый стол — от одной до четырёх вещей по назначению комнаты; добыча остаётся видна"""
        cells = {}; n = 0; sam = []
        for i, X_, Y_, Z_, yaw, work in s.tables:
            work = work or next((w for (a, b, c, e), w in zones if a <= X_ <= c + 1 and b <= Z_ <= e + 1), None) or TWORK[i]; M, o, T = s.surface(i); M = M.copy(); an = math.radians(yaw); c, k = math.cos(an), math.sin(an)
            if i == 'workbench': work = 'bench'
            for lx, ly, lz, *_ in s.loot:                                            # не на добычу
                dx, dz = (lx - X_) * 16, (lz - Z_) * 16
                if abs(ly - Y_) < 2 and abs(dx) + abs(dz) < 40: u, v = dx * c - dz * k - o[0], dx * k + dz * c - o[1]; M[max(0, int(v) - 3):int(v) + 4, max(0, int(u) - 3):int(u) + 4] = 0
            if s.r.random() < .1: continue
            if i == 'workbench':                                                     # над верстаком — щит с инструментом
                sd = {0: 'north', 90: 'west', 180: 'south', 270: 'east'}.get(yaw % 360); f_ = (math.floor(X_), int(Y_) + 1, math.floor(Z_))
                if sd and s.q.get(*f_) == 0: s.stick('shelf_tools', *f_, sd)
            left = s.r.choice((3, 3, 4, 4)); had = set(); area = lambda p: max(b[3] for b in PB[p][0]) - min(b[0] for b in PB[p][0])
            for p in sorted(s.r.sample(WORK[work], len(WORK[work])), key=lambda p: area(p) < 6):       # сперва крупное, пепельницы и стаканы — на остаток
                if left <= 0 or p in had or area(p) < 6 and s.r.random() < .5: continue
                if p == 'samovar' and any(abs(X_ - e) + abs(Z_ - f) < 24 and abs(Y_ - h) < 3 for e, h, f in sam): continue      # самовар один на комнату
                bx, kinds = PB[p]; x0, z0, x1, z1 = min(b[0] for b in bx) - 8, min(b[2] for b in bx) - 8, max(b[3] for b in bx) - 8, max(b[5] for b in bx) - 8; x0, z0, x1, z1 = [math.floor(v * .86) if v < 0 else math.ceil(v * .86) for v in (x0, z0, x1, z1)]; w, h = x1 - x0, z1 - z0
                if w >= M.shape[1] or h >= M.shape[0]: continue
                I_ = np.pad(M.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0))); F_ = np.argwhere(I_[h:, w:] - I_[:-h, w:] - I_[h:, :-w] + I_[:-h, :-w] == w * h)
                if not len(F_): continue
                b_, a_ = F_[s.r.randrange(len(F_))]; M[b_:b_ + h, a_:a_ + w] = 0; u, v = a_ + o[0] - x0, b_ + o[1] - z0; wx, wy, wz = round(X_ * 16 + u * c + v * k), round(Y_ * 16 + T + .25), round(Z_ * 16 - u * k + v * c)
                fr = [(x, y, z) for y in (wy >> 4, (wy >> 4) + 1) for x in (wx >> 4, (wx >> 4) - 1, (wx >> 4) + 1) for z in (wz >> 4, (wz >> 4) - 1, (wz >> 4) + 1) if s.q.get(x, y, z) == 0 or (x, y, z) in cells]
                if not fr: continue
                q = min(fr, key=lambda e: (e not in cells) * .4 + abs(e[0] + .5 - wx / 16) + abs(e[2] + .5 - wz / 16) + abs(e[1] - wy / 16) * .3); cells.setdefault(q, []).append({'i': p, 'p': nbt2.IntArr([s.r.randrange(kinds), round(yaw / 2.5 + s.r.uniform(-6, 6)) % 144, wx - q[0] * 16, wy - q[1] * 16, wz - q[2] * 16])}); n += 1; left -= 1; had.add(p); p == 'samovar' and sam.append((X_, Y_, Z_))
        for (x, y, z), l in cells.items(): s.q.set(x, y, z, 'stalprops:free'); s.q.bent(x, y, z, 'stalprops:free', l=L(10, l))
        print('на столах вещей', n, 'столов', len(s.tables))
    # ---- проходимость
    def soft(s, v): n = R.states[v][0]; return v == 0 or n in FLAT or n.startswith(('stalprops:decal', 'stalunder:lamp', 'minecraft:light', 'stalflora', 'stalhouse:debris'))
    def openings(s, rm, y):
        """клетки комнаты у проёмов и дверей"""
        x0, z0, x1, z1 = rm; out = []; ps = lambda x, z: all((lambda v: s.soft(v) or 'door' in R.states[v][0])(s.q.get(x, y + k, z)) for k in (0, 1))
        for x in range(x0, x1 + 1): out += [(x, z0, 'north')] * ps(x, z0 - 1) + [(x, z1, 'south')] * ps(x, z1 + 1)
        for z in range(z0, z1 + 1): out += [(x0, z, 'west')] * ps(x0 - 1, z) + [(x1, z, 'east')] * ps(x1 + 1, z)
        return out
    def walkok(s, rm, y, op, need=(), lost=2):
        x0, z0, x1, z1 = rm; fr = {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1) if s.soft(s.q.get(x, y, z)) and s.soft(s.q.get(x, y + 1, z))}; st = [(a, b) for a, b, _ in op]
        if not fr: return False
        if any(p not in fr for p in st): return False
        a = st[0] if st else next(iter(fr)); seen = {a}; Q_ = [a]
        while Q_:
            x, z = Q_.pop()
            for p in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                if p in fr and p not in seen: seen.add(p); Q_.append(p)
        return all(p in seen for p in st) and all(p in seen for p in need) and len(fr) - len(seen) <= max(lost, len(fr) // 30)
    def trial(s, rm, y, f, need=None):
        """поставить и проверить, что комната осталась проходимой; иначе убрать"""
        q = s.q; M = 12; x0, z0, x1, z1 = rm; k = (slice(y - 1, y + 7), slice(max(0, z0 - M), z1 + M + 1), slice(max(0, x0 - M), x1 + M + 1)); a = q.A[k].copy(); s.jr, q.jb, n0 = [], [], len(q.log); nt = len(s.tables); ok = f()
        if ok:
            nd = [(a_, c) for a_, b, c in s.needs if b == y and x0 <= a_ <= x1 and z0 <= c <= z1] + ([need] if need else []); ok = s.walkok(rm, y, s.op, nd)
            if not ok:
                q.A[k] = a; [s.bbs[c].pop() for c in s.jr[::-1]]
                for X_, Y_, Z_, old in q.jb[::-1]:
                    e = q.be[(X_ >> 4, Z_ >> 4)]
                    if old is None: e.pop((X_, Y_, Z_), None)
                    else: e[(X_, Y_, Z_)] = old
        if not ok: del q.log[n0:], s.tables[nt:]
        s.jr = q.jb = None; return ok
    def cellbox(s, b, rm, y, side, c):
        """ящик добычи спиной к стене side, c — клетка вдоль неё"""
        x0, z0, x1, z1 = rm; x, z = dict(north=(c, z0), south=(c, z1), west=(x0, c), east=(x1, c))[side]; dx, dz = VEC[OPP[side]]
        if s.q.get(x, y, z) != 0 or s.q.get(x, y + 1, z) != 0 or (x, y, z) in s.keep or not s.backed(x, y, z, side): return False
        if b in ('locker', 'fridge', 'gun_crate') and 'window' in R.states[s.q.get(x - dx, y + 1, z - dz)][0]: return False
        def f(): s.box(b, x, y, z, OPP[side]); return True
        if s.trial(rm, y, f, (x + dx, z + dz)): s.needs.append((x + dx, y, z + dz)); return True
        return False
    TOPS = {'lab_island': 1.01, 'lab_bench': 1.01, 'school_desk': .84, 'desk_crt': .87, 'table_kitchen': .86, 'table_metal': .87, 'desk_lcd': .845, 'glass_case': 1.13, 'freezer': .92, 'fridge_drinks': .76, 'atm': 1.0, 'terminal': .1, 'workbench': .97, 'kitchen': .96, 'map_table': .97, 'bench': .52, 'crate': .63, 'stove': .96, 'rack_boxes': .68, 'rack_parts': .68, 'food_shelf': .63, 'cot': .62, 'cot_bare': .5, 'bed': .62, 'barrel_blue': .96, 'pallet_crates': 1.0, 'op_table': .97, 'sofa': .57, 'ammo_boxes': .46, 'bunk': .62, 'mask_shelf': .58, 'pallet': .17}
    def ontop(s, i, cat, ch, X_, y, Z_, yaw, side=None):
        w = ext_(i); k = s.r.choice((-1, 1)) if side is None else side; dx, dz = (w[1] - w[0]) * .3 * k, (w[2] + w[3]) / 2 + (.55 if i == 'lab_island' else -.12 if i == 'lab_bench' else .08); a = math.radians(yaw); s.lootp(X_ + dx * math.cos(a) + dz * math.sin(a), y + s.TOPS.get(i, w[4]), Z_ - dx * math.sin(a) + dz * math.cos(a), cat, ch, True)
    def seq(s, rm, y, side, items, a=None, b=None, rev=False, gap=.055, mid=False, left=None):
        """ряд вещей вдоль стены side от начала (rev — с конца); что не влезло — пропущено. Возвращает, сколько встало"""
        x0, z0, x1, z1 = rm; lo, hi = (x0, x1 + 1) if side in ('north', 'south') else (z0, z1 + 1); a, b = lo if a is None else a, hi if b is None else b; t = .03; n = 0; L_ = b - a; items = list(items)
        if s.modern: items = [i if not isinstance(i, str) else i.replace('desk_crt', 'desk_lcd') if s.r.random() < .75 else i for i in items]; items = [('desk_lcd*tech+chair' if s.r.random() < .45 else 'tv') if i == 'tv' else i for i in items]      # городок 2010 года: плоские мониторы
        if mid: tw = sum((i if isinstance(i, (int, float)) else 1 if ':' in i else (lambda w: w[1] - w[0])(ext_(i.split('|')[0].split('*')[0].split('+')[0]))) + .05 for i in items); t = max(.03, (L_ - tw) / 2)
        for it in items:
            if isinstance(it, (int, float)): t += it; continue
            done = False
            for i in it.split('|'):
                nm, *c = i.split('*'); cat = c[0].split('+')[0] if c else None; ch = 'chair' if '+chair' in i else 'stool' if '+stool' in i else 'armchair_office' if '+arm' in i else None; nm = nm.split('+')[0]; t1 = t
                w = 1. if ':' in nm else ext_(nm)[1] - ext_(nm)[0]; e = ext_(nm) if ':' not in nm else None
                while t1 + w <= L_ + .001:
                    if nm[:2] == 'p:' or nm[:4] == 'box:':
                        c_ = math.ceil(a + t1 - .05) if not rev else math.floor(b - t1 + .05) - 1
                        if not lo <= c_ < hi: break
                        ok = s.cellbox(nm[4:], rm, y, side, c_) if nm[:4] == 'box:' else s.trial(rm, y, lambda: s.prop(nm[2:], *dict(north=(c_, y, z0), south=(c_, y, z1), west=(x0, y, c_), east=(x1, y, c_))[side], S16[side])); end = (c_ + 1 - a) if not rev else (b - c_)
                    else:
                        yw = dict(north=0, west=90, south=180, east=270)[side]; bx = rotbox_(nm, yw); lo_, hi_ = (bx[0], bx[1]) if side in ('north', 'south') else (bx[2], bx[3]); c_ = a + t1 - lo_ if not rev else b - t1 - hi_; c_ = round(c_ * 16) / 16; ok = s.trial(rm, y, lambda: s.wall(nm, rm, y, side, c_, gap)); end = t1 + w + .04
                    if ok:
                        if ':' not in nm:
                            X_, _, Z_, yw = s.last
                            if cat: s.ontop(nm, cat, s.r.choice((60, 70, 80)), X_, y, Z_, yw)
                            if ch: d = e[3] + (.5 if ch == 'armchair_office' else .38); q_ = math.radians(yw); s.trial(rm, y, lambda: s.at(ch, X_ + d * math.sin(q_), y, Z_ + d * math.cos(q_), (yw + 180 + s.r.choice((0, 15, 345))) % 360))
                        t = end; n += 1; done = True; break
                    t1 += .25
                if done: break
            if not done and left is not None: left.append(it)
        return n
    def around(s, rm, y, items, first=None, op=True):
        """по порядку вдоль всех стен: чему не хватило места у одной, идёт к следующей"""
        if op: s.op = s.openings(rm, y)
        W, H_ = rm[2] - rm[0], rm[3] - rm[1]; o = sorted(DIRS, key=lambda k: (k != first, -(W if k in ('north', 'south') else H_)))
        for sd in o: l = []; s.seq(rm, y, sd, items, left=l); items = l
        return items
    def put_in(s, i, rm, y, X_, Z_, yaw=0, cat=None, n=60): 
        ok = s.trial(rm, y, lambda: s.at(i, X_, y, Z_, yaw)); ok and cat and s.ontop(i, cat, n, X_, y, Z_, yaw); return ok
    def table(s, i, rm, y, X_, Z_, yaw=0, seats=4, cat=None, seat='stool'):
        """стол со стульями"""
        if not s.put_in(i, rm, y, X_, Z_, yaw, cat): return False
        w = ext_(i); a = math.radians(yaw)
        for k, (dx, dz, yw) in enumerate(((-.42, w[3] + .33, 180), (.42, w[2] - .33, 0), (.42, w[3] + .33, 180), (-.42, w[2] - .33, 0))[:seats]): dx *= min(1.4, (w[1] - w[0]) / 1.3); s.put_in(seat, rm, y, X_ + dx * math.cos(a) + dz * math.sin(a), Z_ - dx * math.sin(a) + dz * math.cos(a), (yw + yaw + s.r.choice((0, 0, 10, 350))) % 360)
        return True
    def prop(s, i, x, y, z, rot=None, force=False, **kw):
        """мелочь stalprops в клетку"""
        if s.q.get(x, y, z) != 0 and not force: return False
        b = s.q.get(x, y - 1, z)
        if b in site_LAY():                                                       # на уклоне дороги — точно по полотну
            ro = s.r.randrange(16) if rot is None else rot % 16; s.q.set(x, y, z, 'stalprops:free'); s.q.bent(x, y, z, 'stalprops:free', l=L(10, [{'i': i, 'p': nbt2.IntArr([s.r.randrange(PB[i][1]), -9 * ro % 144, 8, -2 * (8 - site_LAY()[b]), 8])}])); return True
        if i in WALLP: kw.setdefault('inset', False)
        s.q.set(x, y, z, 'stalprops:' + i, rot=s.r.randrange(16) if rot is None else rot % 16, waterlogged=False, **kw); return True
    def stick(s, i, x, y, z, side):
        """на стену side клетки (x, y, z): за тонкой стеной — вплотную к ней"""
        dx, dz = VEC[side]; v = s.q.get(x + dx, y, z + dz); n, p = R.states[v]; thin = n.startswith(THIN_) and dict(p).get('facing') == side
        if v == 0 or n == 'staldecor:decor': return False
        return s.prop(i, x, y, z, S16[side], inset=thin)
    def body(s, rm, y, kinds=('remains', 'body_tarp')):
        """останки: лежащему нужны три свободные клетки, сидящему — стена"""
        x0, z0, x1, z1 = rm; fl = lambda x, z: s.q.get(x, y - 1, z) != 0; ok = lambda x, z: s.soft(s.q.get(x, y, z)) and fl(x, z) and x0 <= x <= x1 and z0 <= z <= z1; c = [(x, z, 'x' if dx else 'z') for x in range(x0, x1 + 1) for z in range(z0, z1 + 1) for dx, dz in ((1, 0), (0, 1)) if s.q.get(x, y, z) == 0 and fl(x, z) and ok(x + dx, z + dz) and ok(x - dx, z - dz)]; w = [(x, z, d) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1) for d in DIRS if s.q.get(x, y, z) == 0 and fl(x, z) and fl(x - VEC[d][0], z - VEC[d][1]) and not s.soft(s.q.get(x + VEC[d][0], y, z + VEC[d][1])) and R.states[s.q.get(x + VEC[d][0], y, z + VEC[d][1])][0] != 'staldecor:decor' and s.soft(s.q.get(x - VEC[d][0], y, z - VEC[d][1]))]
        if w and (not c or s.r.random() < .4): x, z, d = s.r.choice(w); return s.stick('remains_sitting', x, y, z, d)
        if c: x, z, a = s.r.choice(c); return s.prop(s.r.choice(kinds), x, y, z, (0 if a == 'x' else 4) + s.r.choice((0, 8)))
    def litter(s, rm, y, what, k=6):
        """мелочь на полу; то, через что не перешагнёшь (корзина, мешки, вёдра), не встаёт в проёмах и не отгораживает угол"""
        x0, z0, x1, z1 = rm; op = s.__dict__.get('op'); s.op = s.openings(rm, y)
        for i, n in what:
            flat = f'stalprops:{i}' in FLAT or i.startswith('decal')
            for _ in range(n):
                for _ in range(k):
                    x, z = s.r.randint(x0, x1), s.r.randint(z0, z1)
                    if s.q.get(x, y, z) == 0 and s.q.get(x, y - 1, z) not in (0,) and R.states[s.q.get(x, y - 1, z)][0] != 'staldecor:decor' and (s.prop(i, x, y, z) if flat else s.trial(rm, y, lambda: s.prop(i, x, y, z))): break
        s.op = op
    def onwall(s, rm, y, items, up=1, tries=30, solid=False):
        """на стены: полки, часы, фото — на уровне глаз (up = 1), батареи и веники — у пола (up = 0)"""
        x0, z0, x1, z1 = rm; c = [(x, z, k) for k in DIRS for x, z in ([(x, z0 if k == 'north' else z1) for x in range(x0, x1 + 1)] if k in ('north', 'south') else [(x0 if k == 'west' else x1, z) for z in range(z0, z1 + 1)])]; s.r.shuffle(c); n = 0
        for i in items:
            for j, (x, z, k) in enumerate(c[:tries]):
                v = R.states[s.q.get(x + VEC[k][0], y + up, z + VEC[k][1])][0]
                if s.q.get(x, y + up, z) != 0 or s.q.get(x, y + up - 1, z) == 0 and up == 0 or any(w in v for w in ('window', 'glass', 'door', 'air', 'light', ':decor', 'stalloot', 'stalprops')) or up and i.startswith('shelf') and any(a == x and b == z for a, b, _ in s.op): continue
                if s.stick(i, x, y + up, z, k): c.pop(j); n += 1; break
        return n
    def curtains(s, rm, y, p=.6):
        x0, z0, x1, z1 = rm
        for k in DIRS:
            for x, z in ([(x, z0 if k == 'north' else z1) for x in range(x0, x1 + 1)] if k in ('north', 'south') else [(x0 if k == 'west' else x1, z) for z in range(z0, z1 + 1)]):
                if 'window_' in R.states[s.q.get(x + VEC[k][0], y + 1, z + VEC[k][1])][0] and s.q.get(x, y + 1, z) == 0 and s.r.random() < p: s.stick('curtain', x, y + 1, z, k)
    def pick(s, *a): return s.r.choice(a)
    def center(s, i, rm, y, ro=None, n=8):
        """мелочь ближе к середине комнаты, где она не мешает ходить; возвращает клетку"""
        x0, z0, x1, z1 = rm; c = sorted(((x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1) if s.q.get(x, y, z) == 0 and s.q.get(x, y - 1, z) != 0), key=lambda p: abs(p[0] - (x0 + x1) / 2) + abs(p[1] - (z0 + z1) / 2))
        for x, z in c[:n]:
            if s.trial(rm, y, lambda: s.prop(i, x, y, z, s.r.randrange(16) if ro is None else ro)): return x, z
    # ---- комнаты
    def sides(s, rm, y):
        """(сторона двери, напротив, левая, правая); без двери — по длинной стене"""
        x0, z0, x1, z1 = rm; s.op = s.openings(rm, y); c = {}; [c.__setitem__(d, c.get(d, 0) + 1) for _, _, d in s.op]; d = max(c, key=c.get) if c else ('south' if x1 - x0 < z1 - z0 else 'west'); return d, OPP[d], LEFT[d], OPP[LEFT[d]]
    def flat(s, i, rm, y, X_, Z_, yaw=0): return s.at(i, X_, y, Z_, yaw, True)          # ковёр: последним, проходу не мешает
    def dress(s, kind, rm, y):
        s.work = dict(cab='office', boss='office', ctrl='command', med='lab', eat='tea', post='command', store='bench', sleep='tea', camp='tea', lab='lab', serv='lab', isol='lab').get(kind); s.dress_(kind, rm, y); s.work = None
    def dress_(s, kind, rm, y):
        x0, z0, x1, z1 = rm; d, far, l, r = s.sides(rm, y); cx, cz = (x0 + x1 + 1) / 2, (z0 + z1 + 1) / 2; W = (x1 - x0 if d in ('north', 'south') else z1 - z0) + 1; big = W >= 8; rv = d in ('south', 'east'); S = lambda sd, it, near=True, **k: s.seq(rm, y, sd, it, rev=(near == rv), **k)       # near — от двери вглубь
        dv = VEC[far]; ax = 90 if d in ('north', 'south') else 0
        v = s.r.randrange(3)
        if kind == 'cab' and v:                                                   # ещё два вида кабинетов: чертёжная и бухгалтерия
            if v == 1: S(l, ['table_metal*office+chair', 'table_metal*office+chair', 'box:cabinet'], False); S(r, ['rack_boxes*office', 'box:cabinet', 'wardrobe']); s.onwall(rm, y, ['shelf_folders', 'notice_board', 'calendar_wall', s.pick('poster_1', 'poster_2')])
            else: S(l, ['desk_crt*office+chair', 'box:cabinet', 'box:cabinet', 'box:cabinet'], False); S(r, ['desk_crt+chair', 'wardrobe', 'chair'], False); s.onwall(rm, y, ['clock_wall', 'calendar_wall', 'shelf_folders', s.pick('key_board', 'shelf_books')])
            s.litter(rm, y, [('papers', 3), ('books', 1)])
        elif kind == 'cab':                                                         # кабинет: стол у окна, картотека рядом, шкаф у двери
            S(l, ['desk_crt*office+chair', 'box:cabinet', 'box:cabinet'], False); S(r, ['wardrobe', 'chair', 'chair', 'box:pc_case' if s.r.random() < .5 else 'chair']); big and S(r, ['desk_crt*office+chair', 'box:cabinet'], False); s.litter(rm, y, [('papers', 3)])
        elif kind == 'boss':                                                      # начальник: стол лицом к двери, сейф за спиной, диван для гостей
            k = (z1 - z0 if d in ('north', 'south') else x1 - x0) / 2 - 1.6; X_, Z_ = cx + dv[0] * k, cz + dv[1] * k; yw = YAW[far]; s.put_in('desk_crt', rm, y, X_, Z_, yw, 'office', 80); s.put_in('armchair_office', rm, y, X_ + dv[0] * .95, Z_ + dv[1] * .95, YAW[d]); S(far, ['box:safe'], True); S(l, ['wall_unit|wardrobe', 'box:cabinet']); S(r, ['sofa|armchair', 'radio' if big else 'chair']); s.flat('carpet', rm, y, cx - dv[0] * 1.2, cz - dv[1] * 1.2, ax); s.litter(rm, y, [('papers', 2)])
        elif kind == 'lock':                                                      # раздевалка: шкафчики в ряд по обеим стенам, лавка посередине
            S(l, ['lockers3', 'box:locker', 'lockers3', 'box:locker', 'lockers3']); S(r, ['box:coat_rack', 'lockers3', 'lockers3', 'box:locker', 'lockers3']); s.put_in('bench', rm, y, cx, cz, ax, 'pockets', 70)
        elif kind == 'eat':                                                       # столовая: плита, мойка и холодильник рядом, столы с табуретами
            S(l, ['stove', 'kitchen', 'sink', 'box:fridge'], False); [s.table('table_kitchen', rm, y, cx + (dv[0] or 0) * k + (o if dv[1] else 0), cz + (dv[1] or 0) * k + (o if dv[0] else 0), ax, 4 if big else 2, 'food' if j else None) for j, k in enumerate((1.6, -1.6)) for o in ((-2.2, 2.6) if big else (.9,))]; s.litter(rm, y, [('cans', 1), ('bottles', 1)])
        elif kind == 'med':                                                       # медпункт: аптечные шкафы и мойка с одной стороны, кушетки с другой
            S(l, ['box:med_cabinet', 'med_cabinet', 'sink', 'med_cabinet', 'box:med_cabinet']); S(r, ['cot', 'cot', 'cot']) if big else S(r, ['cot']); S(r, ['desk_crt*med+chair'], False)
        elif kind == 'ctrl':                                                      # диспетчерская: пульты под окном, стойки связи у стены
            S(far, ['console+arm'] * (5 if big else 2), mid=True); S(l, ['rack19', 'rack19', 'rack19', 'box:pc_case']); S(r, ['radio', 'switchgear', 'box:pc_case'])
        elif kind == 'store':                                                     # кладовая: стеллажи, инструмент
            S(l, ['rack_parts*tools', 'rack_boxes', 'rack_parts', 'rack_boxes']); S(r, ['box:toolbox', 'rack_boxes*garage', 'box:toolbox', 'crate']); big and S(far, ['pallet_crates', 'crate'], mid=True); s.onwall(rm, y, ['shelf_tools', s.pick('key_board', 'shelf_empty')])
        elif kind == 'sleep': S(l, ['cot', 'cot', 'cot', 'cot']); S(r, ['lockers3', 'box:locker', 'box:duffel', 'table_kitchen+stool*home'])
        elif kind == 'class':                                                     # класс: доска на стене, парты рядами лицом к ней
            bd = max((l, r), key=lambda k: s.backed((x0 + x1) // 2 if k in ('north', 'south') else (x0 if k == 'west' else x1), y, (z0 + z1) // 2 if k in ('west', 'east') else (z0 if k == 'north' else z1), k)); vb = VEC[bd]; ns = bd in ('north', 'south'); D_ = (z1 - z0 if ns else x1 - x0) + 1; W2 = (x1 - x0 if ns else z1 - z0) + 1; s.wall('blackboard', rm, y + .95, bd, cx if ns else cz, .02, False)
            for a in range(int((D_ - 2.4) / 1.6)):
                for b in range(max(1, int((W2 - .6) / 2.1))):
                    if s.r.random() < .14: continue
                    t = D_ / 2 - 2.5 - a * 1.6; u = (b - (max(1, int((W2 - .6) / 2.1)) - 1) / 2) * 2.1; s.put_in('school_desk', rm, y, cx + vb[0] * t + (u if ns else 0), cz + vb[1] * t + (0 if ns else u), YAW[bd], 'home' if s.r.random() < .12 else None, 50)
            S(OPP[bd], ['box:cabinet', 'wardrobe'], False); s.onwall(rm, y, ['shelf_books', 'poster_2', 'clock_wall']); s.litter(rm, y, [('papers', 3), ('books', 1), ('toys', 1)])
        elif kind == 'cell':                                                      # камера: нары, решётка у двери
            S(far, ['bunk', 'toilet'], False); S(l, ['cot_bare']); s.body(rm, y, ('remains',)); s.onwall(rm, y, ['decal_text_help', 'decal_claws', 'decal_blood']); s.litter(rm, y, [('decal_blood_floor', 1), ('bottles', 1)])
        elif kind == 'arms': S(l, ['gun_rack', 'box:gun_crate', 'gun_rack']); S(r, ['ammo_boxes', 'box:gun_crate', 'ammo_boxes']); S(far, ['table_metal*ammo+stool'], mid=True); s.litter(rm, y, [('shells', 2), ('papers', 1)]); s.onwall(rm, y, ['key_board', 'poster_1'])
        elif kind == 'lab':                                                       # лаборатория: столы с колбами у стены, вытяжка в углу, остров посередине
            S(l, ['fume_hood', 'lab_bench*science', 'lab_bench', 'lab_bench*science'][: 4 if big else 3], False); S(r, ['box:cabinet', ('autoclave', 'dewar', 'box:med_cabinet')[v], 'box:pc_case', 'case_yellow', 'dewar']); big and s.put_in('lab_island', rm, y, cx, cz, ax, 'science', 70); s.onwall(rm, y, ['shelf_meds', 'notice_board', 'clock_wall', 'shelf_folders'][v:]); s.litter(rm, y, [('papers', 2), ('glass_floor', 2)])
        elif kind == 'serv':                                                      # машинный зал: ряды шкафов ЭВМ, стойки, пульт
            S(far, ['console+arm', 'console+arm'], mid=True); S(l, ['rack19', 'rack19', 'rack19', 'box:pc_case', 'rack19']); S(r, ['mainframe', 'mainframe', 'box:pc_case', 'mainframe']); big and [s.put_in('mainframe', rm, y, cx + k * 1.4, cz, ax) for k in (-1, 0, 1)]; s.litter(rm, y, [('papers', 2), ('cable_floor', 2)])
        elif kind == 'isol':                                                      # изолятор: капсула, клетка, колба; кто-то выбрался
            S(l, ['capsule', 'case_yellow'], False); S(r, [('cage', 'specimen_tank', 'specimen_broken')[v], 'box:med_cabinet']); s.onwall(rm, y, ['decal_claws', 'decal_blood', 'shelf_meds']); s.litter(rm, y, [('decal_blood_floor', 1), ('papers', 1), ('glass_floor', 1)])
        elif kind == 'empty': s.litter(rm, y, [('papers', 2), ('leaves_pile', 2), ('cardboard', 1), ('chair_over', 1)]); s.onwall(rm, y, ['radiator', s.pick('poster_1', 'poster_2', 'calendar_wall')])
        elif kind == 'ruin': s.litter(rm, y, [('rubble_small', 3), ('bricks_scatter', 2), ('decal_moss_floor', 2), ('leaves_pile', 2), ('glass_floor', 1)]); s.onwall(rm, y, ['decal_moss', 'decal_crack', 'decal_leak'])
        elif kind == 'wc': S(l, ['toilet', .3, 'toilet', .3, 'toilet', .3, 'toilet']); S(r, ['sink', .1, 'sink', .1, 'sink'])
        elif kind == 'camp':                                                      # пустая комната, где ночевал бродяга
            S(l, ['cot_bare', 'box:duffel'], False); X_, Z_ = (x0 + x1) // 2, (z0 + z1) // 2; s.prop('candles', X_, y, Z_); s.prop('cans', X_ + 1, y, Z_); s.prop('bottles', X_, y, Z_ + 1); s.lootp(X_ + 1, y, Z_ - 1, 'food', 70); s.litter(rm, y, [('cardboard', 1), ('papers', 1)])
        if kind in ('cab', 'boss', 'lock', 'eat', 'med', 'ctrl', 'sleep'):
            x_, z_ = {'north': (None, z0), 'south': (None, z1), 'west': (x0, None), 'east': (x1, None)}[far]
            for t in (range(x0 + 1, x1, 4) if x_ is None else range(z0 + 1, z1, 4)): a, b = (t, z_) if x_ is None else (x_, t); s.q.get(a, y, b) == 0 and 'glass' in R.states[s.q.get(a + VEC[far][0], y + 1, b + VEC[far][1])][0] and s.stick('radiator', a, y, b, far)
            s.onwall(rm, y, {'cab': ['shelf_folders', 'notice_board'], 'eat': ['poster_3', 'clock_wall', 'shelf_dishes', 'shelf_service'], 'lock': ['poster_1', 'mirror_wall'], 'med': ['shelf_meds', 'shelf_meds', 'calendar_wall'], 'boss': ['clock_wall', 'shelf_folders', 'shelf_books'], 'ctrl': ['clock_wall', 'notice_board', 'key_board'], 'sleep': ['photos_wall', 'mirror_wall']}.get(kind, []) if s.r.random() < .8 else [])
        if kind == 'post': S(l, ['table_metal*pockets+stool']); S(r, ['box:locker']); s.onwall(rm, y, ['key_board', 'notice_board', 'clock_wall'])
    # ---- жильё: комната деревенского дома; full — сколько осталось обстановки
    def home(s, k, rm, y, full=1., rug=True): s.work = dict(кабинет='office', магазин='shop').get(k, 'tea'); s.home_(k, rm, y, full, rug); s.work = None
    def home_(s, k, rm, y, full=1., rug=True):
        x0, z0, x1, z1 = rm; s.op = s.openings(rm, y); c = {}; [c.__setitem__(d, c.get(d, 0) + 1) for _, _, d in s.op]; W, H_ = x1 - x0 + 1, z1 - z0 + 1; cx, cz = (x0 + x1 + 1) / 2, (z0 + z1 + 1) / 2
        def flush(d):  # стена вплотную (не вдвинутая) — к ней ящики
            v = [s.q.get(*p) for p in ([(x, y, z0 - 1 if d == 'north' else z1 + 1) for x in range(x0, x1 + 1)] if d in ('north', 'south') else [(x0 - 1 if d == 'west' else x1 + 1, y, z) for z in range(z0, z1 + 1)])]; return sum(dict(R.states[a][1]).get('facing') != d for a in v) > len(v) / 2
        o = sorted(DIRS, key=lambda d: (c.get(d, 0) * 3, -(W if d in ('north', 'south') else H_))); fl = sorted(DIRS, key=lambda d: (not flush(d), c.get(d, 0))); keep = lambda it: [i for i in it if not isinstance(i, str) or i[:4] == 'box:' or s.r.random() < full]; S = lambda d, it, **kw: s.seq(rm, y, d, keep(it), **kw); B = lambda b, d=None: next((1 for e in ([d] if d else fl) for v in (range(x0, x1 + 1) if e in ('north', 'south') else range(z0, z1 + 1)) if s.cellbox(b, rm, y, e, v)), 0); a, b_, c_ = o[0], o[1], o[2]; long_ = 0 if W >= H_ else 90
        P = lambda *it, n=1: s.litter(rm, y, [(i, 1) for i in s.r.sample(it, min(n, len(it))) if s.r.random() < .35 + full * .6]); w = lambda *it, n=2: s.onwall(rm, y, s.r.sample(it, min(n, len(it)))); v = s.r.randrange(3)
        if k == 'кухня':
            B('fridge', None); S(a, [['stove_gas', 'kitchen', 'sink'], ['kitchen', 'stove_gas', 'washer'], ['sink', 'kitchen']][v], rev=s.r.random() < .5)
            if s.r.random() < full: s.table('table_kitchen', rm, y, cx + .3, cz + .2, long_, 3, 'food') if v == 0 else (lambda t: t and [s.put_in('stool', rm, y, t[0] + .5 + p, t[1] + .5 + q, 0) for p, q in ((-.3, 1.15), (.4, -1.15))])(s.center('table_laid', rm, y, 0 if long_ == 0 else 4))
            else: s.center('table_over', rm, y)
            P('pots', 'jars', 'crate_bottles', 'basket', 'potato_sacks', 'bucket_lying', 'chair_over', n=3); w('shelf_dishes', 'shelf_jars', 'shelf_service', 'shelf_empty', 'clock_wall', 'calendar_wall', n=4)
        elif k == 'горница':
            S(a, [['wall_unit|wardrobe', 'tv'], ['tv', 'sofa'], ['wardrobe', 'sofa|armchair', 'radio']][v], mid=True); B('cabinet'); S(b_, [['sofa', 'armchair'], ['wall_unit|wardrobe', 'armchair'], ['armchair', 'chair']][v], mid=True) and s.r.random() < full * .7 and s.wall('carpet_wall', rm, y + 1.05, b_, (cx if b_ in ('north', 'south') else cz), .055, False); S(c_, ['chair'])
            rug and s.r.random() < full and s.flat('carpet', rm, y, cx, cz, long_); s.lootp(int(cx), y, int(cz), 'home', 45); w('photos_wall', 'clock_wall', 'shelf_books', 'calendar_wall', 'mirror_wall', 'shelf_service', 'shelf_empty', n=4); P('books', 'toys', 'clothes', 'chair_over', 'lamp_kerosene', n=2)
        elif k == 'спальня': S(a, [['bed', 'wardrobe', 'bed'], ['wardrobe', 'bed'], ['cot', 'wardrobe', 'cot']][v]); B('duffel'); S(b_, ['chair', 'wardrobe']); v == 1 and s.center('mattress', rm, y, 0 if long_ == 0 else 4); v != 1 and s.r.random() < full and s.flat('carpet', rm, y, cx, cz, long_); w('photos_wall', 'mirror_wall', 'shelf_books', 'calendar_wall'); P('clothes', 'suitcase', 'boots_pair', 'books', 'lamp_kerosene', n=2)
        elif k == 'детская': S(a, [['cot', 'wardrobe', 'cot'], ['bed', 'wardrobe'], ['cot', 'cot']][v]); B('duffel'); S(b_, ['chair']); P('toys', 'stroller', 'books', 'clothes', n=3); w('photos_wall', 'shelf_books', n=1)
        elif k in ('сени', 'коридор'):
            k == 'сени' and B('coat_rack'); S(a, [['bench', 'wardrobe', 'barrel_blue'], ['wardrobe', 'bench'], ['barrel_blue', 'crate', 'bench']][v] if k == 'сени' else ['wardrobe']); s.litter(rm, y, [('leaves_pile', 1)]); k == 'сени' and (P('boots_pair', 'bucket', 'basket', 'potato_sacks', 'crate_bottles', n=2), s.onwall(rm, y, [s.pick('broom', 'tools_lean')], 0), w('mirror_wall', 'shelf_jars', 'shelf_empty', 'key_board', n=2))
        elif k == 'ванная': S(a, ['bathtub', 'sink'] if v else ['sink', 'toilet']); S(b_, ['toilet' if v else 'washer']); w('mirror_wall', n=1); P('tub', 'bucket_lying', 'broom', n=1)
        elif k == 'кабинет': S(a, ['desk_crt*office+chair', 'wardrobe']); B('safe'); s.litter(rm, y, [('papers', 2), ('books', 1)]); w('shelf_books', 'shelf_folders', 'clock_wall', 'calendar_wall', n=3)
        elif k == 'магазин': S(a, ['food_shelf*food', 'food_shelf', 'food_shelf*food', 'food_shelf']); S(b_, ['food_shelf', 'food_shelf*food']); B('fridge', b_) or B('fridge'); s.put_in('table_metal', rm, y, cx, cz, long_, 'food'); s.litter(rm, y, [('cans', 3), ('cardboard', 2)])
        elif k == 'подсобка': S(a, ['rack_boxes*food', 'rack_boxes', 'rack_boxes']); B('duffel'); S(b_, ['crate', 'pallet_crates']); s.litter(rm, y, [('cardboard', 2)])
        elif k == 'хлев': S(a, ['haystack', 'woodpile', 'barrel_rust']); B('toolbox'); S(b_, ['haystack', 'crate']); P('tub', 'potato_sacks', 'bucket', n=2); s.onwall(rm, y, ['tools_lean'], 0)
        elif k == 'кладовка': S(a, ['rack_boxes*food', 'jerrycans']); B('toolbox'); P('jars', 'potato_sacks', 'crate_bottles', 'basket', n=2); w('shelf_jars', 'shelf_jars', 'shelf_empty', n=3)
        elif k == 'предбанник': S(a, ['bench', 'washer']); B('coat_rack'); P('tub', 'boots_pair', n=1); s.onwall(rm, y, ['broom'], 0)
        elif k == 'парилка': S(a, ['burzhuika', 'bench']); S(b_, ['bench', 'barrel_blue'])
        elif k == 'веранда': s.r.random() < full and s.table('table_kitchen', rm, y, cx, cz, long_, 2, 'food'); S(b_, ['chair', 'bench'])
        elif k == 'терраса': S(a, ['bench']); P('basket', 'boots_pair', 'chair_over', n=1)
        k in ('кухня', 'горница', 'спальня', 'детская', 'кабинет', 'веранда') and s.curtains(rm, y)
WALLP = {'shelf_tools', 'shelf_folders', 'shelf_service', 'shelf_meds', 'shelf_empty', 'key_board', 'notice_board', 'shelf_jars', 'shelf_books', 'shelf_dishes', 'clock_wall', 'photos_wall', 'calendar_wall', 'mirror_wall', 'curtain', 'radiator', 'mailbox', 'tools_lean', 'ladder_lean', 'broom', 'poster_1', 'poster_2', 'poster_3', 'remains_sitting', 'boards_window', 'boards_door', 'barricade', 'boards_torn', 'decal_leak', 'decal_crack', 'decal_moss', 'decal_bullets', 'decal_soot', 'decal_blood', 'decal_claws', 'decal_text_out', 'decal_text_help', 'decal_text_dead', 'decal_text_in'}; THIN_ = ('stalhouse:wall_', 'stalhouse:part_', 'stalhouse:window_')
def site_LAY(): import terr; return terr.LAY
def ext_(i): import site_; return site_.ext(i)
def rotbox_(i, a): import site_; return site_.rotbox(i, a)
