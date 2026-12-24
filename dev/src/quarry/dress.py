"""Обстановка по смыслу: ряды вдоль стен в понятном порядке, проходы и двери свободны, рядом с мебелью — свой ящик, добыча лежит на столах.
Запись ряда: 'вещь', 'box:ящик', 'p:мелочь stalprops', число — промежуток; 'вещь*добыча' — положить на стол, 'вещь+chair' — стул перед ней, 'a|b' — что влезет."""
import math
from qw import *
S16 = dict(north=0, east=4, south=8, west=12); OPP = dict(north='south', south='north', east='west', west='east'); LEFT = dict(north='west', west='south', south='east', east='north')
FLAT = {f'stalprops:{i}' for i in ('papers', 'cans', 'bottles', 'leaves_pile', 'shells', 'candles', 'glass_floor', 'cardboard', 'boards_torn', 'boards_window', 'cable_floor', 'bricks_scatter', 'rubble_small', 'remains', 'remains_sitting', 'body_tarp')}
class Dress:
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
        q = s.q; M = 12; x0, z0, x1, z1 = rm; k = (slice(y - 1, y + 7), slice(max(0, z0 - M), z1 + M + 1), slice(max(0, x0 - M), x1 + M + 1)); a = q.A[k].copy(); s.jr, q.jb, n0 = [], [], len(q.log); ok = f()
        if ok:
            nd = [(a_, c) for a_, b, c in s.needs if b == y and x0 <= a_ <= x1 and z0 <= c <= z1] + ([need] if need else []); ok = s.walkok(rm, y, s.op, nd)
            if not ok:
                q.A[k] = a; [s.bbs[c].pop() for c in s.jr[::-1]]
                for X_, Y_, Z_, old in q.jb[::-1]:
                    e = q.be[(X_ >> 4, Z_ >> 4)]
                    if old is None: e.pop((X_, Y_, Z_), None)
                    else: e[(X_, Y_, Z_)] = old
        if not ok: del q.log[n0:]
        s.jr = q.jb = None; return ok
    def cellbox(s, b, rm, y, side, c):
        """ящик добычи спиной к стене side, c — клетка вдоль неё"""
        x0, z0, x1, z1 = rm; x, z = dict(north=(c, z0), south=(c, z1), west=(x0, c), east=(x1, c))[side]; dx, dz = VEC[OPP[side]]
        if s.q.get(x, y, z) != 0 or s.q.get(x, y + 1, z) != 0 or (x, y, z) in s.keep or not s.backed(x, y, z, side): return False
        if b in ('locker', 'fridge', 'gun_crate') and 'window' in R.states[s.q.get(x - dx, y + 1, z - dz)][0]: return False
        def f(): s.box(b, x, y, z, OPP[side]); return True
        if s.trial(rm, y, f, (x + dx, z + dz)): s.needs.append((x + dx, y, z + dz)); return True
        return False
    TOPS = {'desk_crt': .87, 'table_kitchen': .86, 'table_metal': .87, 'workbench': .97, 'kitchen': .96, 'map_table': .97, 'bench': .52, 'crate': .63, 'stove': .96, 'rack_boxes': .68, 'rack_parts': .68, 'food_shelf': .63, 'cot': .62, 'cot_bare': .5, 'bed': .62, 'barrel_blue': .96, 'pallet_crates': 1.0, 'op_table': .97, 'sofa': .57, 'ammo_boxes': .46, 'bunk': .62, 'mask_shelf': .58, 'pallet': .17}
    def ontop(s, i, cat, ch, X_, y, Z_, yaw, side=None):
        w = ext_(i); k = s.r.choice((-1, 1)) if side is None else side; dx, dz = (w[1] - w[0]) * .3 * k, (w[2] + w[3]) / 2 + .08; a = math.radians(yaw); s.lootp(X_ + dx * math.cos(a) + dz * math.sin(a), y + s.TOPS.get(i, w[4]), Z_ - dx * math.sin(a) + dz * math.cos(a), cat, ch, True)
    def seq(s, rm, y, side, items, a=None, b=None, rev=False, gap=.055, mid=False, left=None):
        """ряд вещей вдоль стены side от начала (rev — с конца); что не влезло — пропущено. Возвращает, сколько встало"""
        x0, z0, x1, z1 = rm; lo, hi = (x0, x1 + 1) if side in ('north', 'south') else (z0, z1 + 1); a, b = lo if a is None else a, hi if b is None else b; t = .03; n = 0; L_ = b - a; items = list(items)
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
        """плоская мелочь, ходить не мешает"""
        x0, z0, x1, z1 = rm
        for i, n in what:
            for _ in range(n):
                for _ in range(k):
                    x, z = s.r.randint(x0, x1), s.r.randint(z0, z1)
                    if s.q.get(x, y, z) == 0 and s.q.get(x, y - 1, z) not in (0,) and R.states[s.q.get(x, y - 1, z)][0] != 'staldecor:decor': s.prop(i, x, y, z); break
    # ---- комнаты
    def sides(s, rm, y):
        """(сторона двери, напротив, левая, правая); без двери — по длинной стене"""
        x0, z0, x1, z1 = rm; s.op = s.openings(rm, y); c = {}; [c.__setitem__(d, c.get(d, 0) + 1) for _, _, d in s.op]; d = max(c, key=c.get) if c else ('south' if x1 - x0 < z1 - z0 else 'west'); return d, OPP[d], LEFT[d], OPP[LEFT[d]]
    def flat(s, i, rm, y, X_, Z_, yaw=0): return s.at(i, X_, y, Z_, yaw, True)          # ковёр: последним, проходу не мешает
    def dress(s, kind, rm, y):
        x0, z0, x1, z1 = rm; d, far, l, r = s.sides(rm, y); cx, cz = (x0 + x1 + 1) / 2, (z0 + z1 + 1) / 2; W = (x1 - x0 if d in ('north', 'south') else z1 - z0) + 1; big = W >= 8; rv = d in ('south', 'east'); S = lambda sd, it, near=True, **k: s.seq(rm, y, sd, it, rev=(near == rv), **k)       # near — от двери вглубь
        dv = VEC[far]; ax = 90 if d in ('north', 'south') else 0
        if kind == 'cab':                                                         # кабинет: стол у окна, картотека рядом, шкаф у двери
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
            S(l, ['rack_parts*tools', 'rack_boxes', 'rack_parts', 'rack_boxes']); S(r, ['box:toolbox', 'rack_boxes*garage', 'box:toolbox', 'crate']); big and S(far, ['pallet_crates', 'crate'], mid=True)
        elif kind == 'sleep': S(l, ['cot', 'cot', 'cot', 'cot']); S(r, ['lockers3', 'box:locker', 'box:duffel', 'table_kitchen+stool*home'])
        elif kind == 'wc': S(l, ['toilet', .3, 'toilet', .3, 'toilet', .3, 'toilet']); S(r, ['sink', .1, 'sink', .1, 'sink'])
        elif kind == 'camp':                                                      # пустая комната, где ночевал бродяга
            S(l, ['cot_bare', 'box:duffel'], False); X_, Z_ = (x0 + x1) // 2, (z0 + z1) // 2; s.prop('candles', X_, y, Z_); s.prop('cans', X_ + 1, y, Z_); s.prop('bottles', X_, y, Z_ + 1); s.lootp(X_ + 1, y, Z_ - 1, 'food', 70); s.litter(rm, y, [('cardboard', 1), ('papers', 1)])
        elif kind == 'post': S(l, ['table_metal*pockets+stool']); S(r, ['box:locker'])
    # ---- жильё: комната деревенского дома; full — сколько осталось обстановки
    def home(s, k, rm, y, full=1., rug=True):
        x0, z0, x1, z1 = rm; s.op = s.openings(rm, y); c = {}; [c.__setitem__(d, c.get(d, 0) + 1) for _, _, d in s.op]; W, H_ = x1 - x0 + 1, z1 - z0 + 1; cx, cz = (x0 + x1 + 1) / 2, (z0 + z1 + 1) / 2
        def flush(d):  # стена вплотную (не вдвинутая) — к ней ящики
            v = [s.q.get(*p) for p in ([(x, y, z0 - 1 if d == 'north' else z1 + 1) for x in range(x0, x1 + 1)] if d in ('north', 'south') else [(x0 - 1 if d == 'west' else x1 + 1, y, z) for z in range(z0, z1 + 1)])]; return sum(dict(R.states[a][1]).get('facing') != d for a in v) > len(v) / 2
        o = sorted(DIRS, key=lambda d: (c.get(d, 0) * 3, -(W if d in ('north', 'south') else H_))); fl = sorted(DIRS, key=lambda d: (not flush(d), c.get(d, 0))); keep = lambda it: [i for i in it if not isinstance(i, str) or i[:4] == 'box:' or s.r.random() < full]; S = lambda d, it, **kw: s.seq(rm, y, d, keep(it), **kw); B = lambda b, d=None: next((1 for e in ([d] if d else fl) for v in (range(x0, x1 + 1) if e in ('north', 'south') else range(z0, z1 + 1)) if s.cellbox(b, rm, y, e, v)), 0); a, b_, c_ = o[0], o[1], o[2]; long_ = 0 if W >= H_ else 90
        if k == 'кухня': B('fridge', None); S(a, ['stove_gas', 'kitchen', 'sink'], rev=s.r.random() < .5); s.r.random() < full and s.table('table_kitchen', rm, y, cx + .3, cz + .2, long_, 3, 'food'); s.litter(rm, y, [('cans', 1), ('bottles', s.r.randint(0, 1))])
        elif k == 'горница': S(a, ['wall_unit|wardrobe', 'tv'], mid=True); B('cabinet'); S(b_, ['sofa', 'armchair'], mid=True) and s.r.random() < full and s.wall('carpet_wall', rm, y + 1.05, b_, (cx if b_ in ('north', 'south') else cz), .055, False); S(c_, ['chair']); rug and s.r.random() < full and s.flat('carpet', rm, y, cx, cz, long_); s.lootp(int(cx), y, int(cz), 'home', 45)
        elif k == 'спальня': S(a, ['bed', 'wardrobe', 'bed']) ; B('duffel'); S(b_, ['chair', 'wardrobe']); s.r.random() < full and s.flat('carpet', rm, y, cx, cz, long_)
        elif k == 'детская': S(a, ['cot', 'wardrobe', 'cot']); B('duffel'); S(b_, ['chair'])
        elif k in ('сени', 'коридор'): k == 'сени' and B('coat_rack'); S(a, ['bench', 'wardrobe', 'barrel_blue'] if k == 'сени' else ['wardrobe']); s.litter(rm, y, [('leaves_pile', 1)])
        elif k == 'кабинет': S(a, ['desk_crt*office+chair', 'wardrobe']); B('safe'); s.litter(rm, y, [('papers', 2)])
        elif k == 'магазин': S(a, ['food_shelf*food', 'food_shelf', 'food_shelf*food', 'food_shelf']); S(b_, ['food_shelf', 'food_shelf*food']); B('fridge', b_) or B('fridge'); s.put_in('table_metal', rm, y, cx, cz, long_, 'food'); s.litter(rm, y, [('cans', 3), ('cardboard', 2)])
        elif k == 'подсобка': S(a, ['rack_boxes*food', 'rack_boxes', 'rack_boxes']); B('duffel'); S(b_, ['crate', 'pallet_crates']); s.litter(rm, y, [('cardboard', 2)])
        elif k == 'хлев': S(a, ['haystack', 'woodpile', 'barrel_rust']); B('toolbox'); S(b_, ['haystack', 'crate'])
        elif k == 'кладовка': S(a, ['rack_boxes*food', 'jerrycans']); B('toolbox')
        elif k == 'предбанник': S(a, ['bench', 'washer']); B('coat_rack')
        elif k == 'парилка': S(a, ['burzhuika', 'bench']); S(b_, ['bench', 'barrel_blue'])
        elif k == 'веранда': s.r.random() < full and s.table('table_kitchen', rm, y, cx, cz, long_, 2, 'food'); S(b_, ['chair', 'bench'])
        elif k == 'терраса': S(a, ['bench'])
WALLP = {'remains_sitting', 'boards_window', 'boards_door', 'barricade', 'boards_torn', 'decal_leak', 'decal_crack', 'decal_moss', 'decal_bullets', 'decal_soot', 'decal_blood', 'decal_claws', 'decal_text_out', 'decal_text_help', 'decal_text_dead', 'decal_text_in'}; THIN_ = ('stalhouse:wall_', 'stalhouse:part_', 'stalhouse:window_')
def ext_(i): import site_; return site_.ext(i)
def rotbox_(i, a): import site_; return site_.rotbox(i, a)
