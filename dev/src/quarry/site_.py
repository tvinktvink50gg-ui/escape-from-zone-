"""Постройки карьера: промплощадка, фабрика, станция, деревня, бункер, посты."""
from terr import *
import json
S_ = 1.12
_ext = {}
def ext(i):
    """размеры вещи в блоках: x0, x1, z0, z1, высота"""
    if i not in _ext and not os.path.exists(f'{DRES}/assets/staldecor/mesh/{i}.dm'): _ext[i] = (-1, 1, -1, 1, 1)
    if i not in _ext: b = open(f'{DRES}/assets/staldecor/mesh/{i}.dm', 'rb').read()[8:]; p = np.frombuffer(b, dtype=[('p', '>f4', 3), ('n', 'V8')])['p'].astype(float) * S_; _ext[i] = (p[:, 0].min(), p[:, 0].max(), p[:, 2].min(), p[:, 2].max(), p[:, 1].max())
    return _ext[i]
def rotbox(i, yaw):
    x0, x1, z0, z1, h = ext(i); a = math.radians(yaw); c, s = math.cos(a), math.sin(a); P = [(x * c + z * s, -x * s + z * c) for x in (x0, x1) for z in (z0, z1)]; return min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P)
BURIED = ('exit_', 'sign_ozerne', 'grave_road', 'log_fallen', 'stump_old', 'boulder', 'branches', 'trash_', 'antenna_tv', 'roof_vent', 'manhole', 'wire_torn', 'suitcases', 'bike_rusty')      # низ нарочно уходит в землю
THIN = ('stalhouse:wall_', 'stalhouse:part_', 'stalhouse:window_')                  # стены хат: 3/16 у края клетки
from dress import Dress, TWORK
class Site(Dress):
    ox = oz = 0
    def __init__(s, q, I):
        s.q, s.I = q, I; s.r = random.Random(77); s.OC = np.zeros((NZ + 2 * PAD, N + 2 * PAD), bool); s.HI = np.pad(I['hi'], PAD, mode='edge'); s.DR = np.pad(I['drop'], PAD, mode='edge'); s.loot = []; s.tables = []; s.stat = {}; s.jr = None; s.shift(0, 0)
    def shift(s, dx, dz):
        """участок целиком сдвинут: дальше все координаты — его собственные"""
        s.ox, s.oz = dx, dz; s.q.shift(dx, dz); k = (slice(PAD + dz, PAD + dz + NZ), slice(PAD + dx, PAD + dx + N)); s.occ = s.OC[k]; s.I['hi'] = s.HI[k]; s.dr = s.DR[k]; s.keep = set(); s.gates = []; s.needs = []
    def y(s, x, z): return int(s.I['hi'][int(z), int(x)])
    def drop(s, x, z): return float(s.dr[int(z), int(x)])                    # насколько полотно дороги ниже верха своей клетки
    def level(s, x0, z0, x1, z1, y):
        """ровная площадка на высоте y: слои дорог сверху убрать"""
        a = s.q.A[y + 1, z0:z1 + 1, x0:x1 + 1]; a[np.isin(a, list(LAY))] = 0; s.dr[z0:z1 + 1, x0:x1 + 1] = 0
    def mark(s, x0, z0, x1, z1, m=1): s.occ[max(0, z0 - m):z1 + 1 + m, max(0, x0 - m):x1 + 1 + m] = True
    # ---- вещи в точных координатах
    def hang(s, i, X, Y, Z, yaw=0):
        """повесить на соседнюю вещь (калитка на столб): занятые клетки пропускаем, стоит в ближайшей свободной"""
        q = s.q; yaw = round(yaw / 5) * 5 % 360; x, y, z = math.floor(X), math.floor(Y + 1e-6), math.floor(Z); o = (round((X - x) * 16) - 8, round((Y - y) * 16), round((Z - z) * 16) - 8); C = [c for c in q.form(i, yaw, o) if c[1] >= 0 and q.get(x + c[0], y + c[1], z + c[2]) in q.soft]
        if not C: return False
        m = min(C, key=lambda c: c[0] ** 2 + c[2] ** 2 + c[1] ** 2); return q.put(i, x + m[0], y + m[1], z + m[2], yaw, tuple(a - 16 * b for a, b in zip(o, m)))
    def at(s, i, X_, Y_, Z_, yaw=0, strict=True, mark=False, ground=False, base=None, thin=False):
        """strict — не в стену и не в другую вещь (по габаритам); ground — низ может чуть уйти в неровную землю"""
        x, y, z = math.floor(X_), math.floor(Y_ + 1e-6), math.floor(Z_); x, z = base or (x, z); y += s.q.get(x, y, z) in LAY; o = (round((X_ - x) * 16) - 8, round((Y_ - y) * 16), round((Z_ - z) * 16) - 8); b = rotbox(i, yaw); bb = (X_ + b[0] + s.ox, Y_, Z_ + b[2] + s.oz, X_ + b[1] + s.ox, Y_ + ext(i)[4], Z_ + b[3] + s.oz); ok = True
        if strict:
            C = s.q.form(i, yaw, o); C = [c for c in C if c[1] >= 0] if i.startswith(('picket', 'fence_po2', 'guard_rail', *BURIED)) else C; bad = [c for c in C if (lambda v: v not in s.q.soft and v not in LAY)(s.q.get(x + c[0], y + c[1], z + c[2]))]; nm = [R.states[s.q.get(x + c[0], y + c[1], z + c[2])][0] for c in bad]; hard = [c for c, n in zip(bad, nm) if n != 'staldecor:decor' and not (thin and n.startswith(THIN))]; bad = [c for c, n in zip(bad, nm) if not (thin and n.startswith(THIN))]; ok = (not hard or ground and all(c[1] == 0 for c in hard) and len(hard) <= .34 * len(C)) and (len(bad) == len(hard) or not s.hit(bb))
        if strict and not ok: s.fail.append((i, round(X_, 1), Y_, round(Z_, 1), 'стена' if hard else 'вещь'))
        ok = ok and s.q.put(i, x, y, z, yaw, o); s.stat[i] = s.stat.get(i, 0) + bool(ok)
        if ok:
            for a in range(int(bb[0]) >> 4, (int(bb[3]) >> 4) + 1):
                for c in range(int(bb[2]) >> 4, (int(bb[5]) >> 4) + 1): s.bbs.setdefault((a, c), []).append(bb); s.jr is not None and s.jr.append((a, c))
        if ok and i in TWORK: s.tables.append((i, X_ + s.ox, Y_, Z_ + s.oz, yaw, s.work))
        if ok and mark: s.mark(int(bb[0] - s.ox), int(bb[2] - s.oz), int(bb[3] - s.ox), int(bb[5] - s.oz))
        return ok
    bbs = {}; fail = []
    def hit(s, q, m=.03): return any(q[0] + m < b[3] and b[0] + m < q[3] and q[1] + m < b[4] and b[1] + m < q[4] and q[2] + m < b[5] and b[2] + m < q[5] for a in range(int(q[0]) >> 4, (int(q[3]) >> 4) + 1) for c in range(int(q[2]) >> 4, (int(q[5]) >> 4) + 1) for b in s.bbs.get((a, c), ()))
    def wall(s, i, room, y, side, t, gap=.055, strict=True):
        """к стене: room — (x0, z0, x1, z1) внутренние клетки; side — у какой стены; t — место вдоль неё (координата)"""
        yaw = dict(north=0, west=90, south=180, east=270)[side]; b = rotbox(i, yaw); x0, z0, x1, z1 = room; ns = side in ('north', 'south'); wz = dict(north=z0 - 1, south=z1 + 1, west=x0 - 1, east=x1 + 1)[side]; c = range(math.floor(t + b[0 if ns else 2] + .1), math.floor(t + b[1 if ns else 3] - .1) + 1); back = [[s.q.get(*((v, int(y) + k, wz) if ns else (wz, int(y) + k, v))) for v in c] for k in (0, 1, 2)]
        thin = all(R.states[v][0].startswith(THIN) and dict(R.states[v][1]).get('facing') == side for v in back[0]); gap -= .8125 * thin
        if strict and ext(i)[4] > 1.9 and any(v == 0 or 'window_' in R.states[v][0] or 'glass' in R.states[v][0] for v in back[1] + (back[2] if ext(i)[4] > 2.6 else [])): return False          # высокое не ставим к окну
        if ns: X_ = t; Z_ = z0 - b[2] + gap if side == 'north' else z1 + 1 - b[3] - gap
        else: Z_ = t; X_ = x0 - b[0] + gap if side == 'west' else x1 + 1 - b[1] - gap
        if strict:
            for cx in range(math.floor(X_ + b[0] + .1), math.floor(X_ + b[1] - .1) + 1):
                for cz in range(math.floor(Z_ + b[2] + .1), math.floor(Z_ + b[3] - .1) + 1):
                    if (cx, y, cz) in s.keep: return False
        s.last = (X_, y, Z_, yaw); return s.at(i, X_, y, Z_, yaw, strict, base=((math.floor(t), z0 if side == 'north' else z1) if ns else (x0 if side == 'west' else x1, math.floor(t))) if thin else None, thin=thin)
    def furnish(s, room, y, items, center=(), tries=40):
        x0, z0, x1, z1 = room
        for i in center: b = rotbox(i, 0); a = s.r.choice([0, 180] if b[1] - b[0] > b[3] - b[2] and x1 - x0 >= z1 - z0 else [90, 270] if b[1] - b[0] > b[3] - b[2] else [0, 90, 180, 270]); s.at(i, (x0 + x1 + 1) / 2, y, (z0 + z1 + 1) / 2, a)
        for i in items:
            w = ext(i); hw = (w[1] - w[0]) / 2
            for _ in range(tries):
                side = s.r.choice(['north', 'south', 'west', 'east']); a, b = (x0, x1 + 1) if side in ('north', 'south') else (z0, z1 + 1)
                if b - a < 2 * hw + .05: continue
                t = s.r.choice([a + hw + .03, b - hw - .03, s.r.uniform(a + hw + .03, b - hw - .03)]); t = round(t * 16) / 16
                if i == 'carpet_wall':
                    if s.wall(i, room, y + .8, side, t, .055, False): break
                    continue
                if s.wall(i, room, y, side, t): break
    def guard(s, x, y, z, k=1):
        for a in range(-k, k + 1):
            for b in range(-k, k + 1): s.keep.add((x + a, y, z + b))
    def lootp(s, x, y, z, cat, ch=60, exact=False): y -= s.drop(x, z) if s.q.get(math.floor(x), math.floor(y) - 1, math.floor(z)) in LAY else 0; s.loot.append((x + s.ox + (0 if exact else .5), y + .02, z + s.oz + (0 if exact else .5), cat, ch))
    def box(s, i, x, y, z, f, cat=''): 
        if s.q.get(x, y, z) in s.q.soft: s.q.set(x, y, z, 'stalloot:' + i, facing=f); s.q.bent(x, y, z, 'stalloot:box', cat=cat)
    def lamp(s, x, y, z, f, k='lamp'): 
        if s.q.get(x, y, z) in s.q.soft: s.q.set(x, y, z, 'stalunder:' + k, facing=f)
    # ---- шлюз
    def gate(s, kind, x, y, z, f, name, key='', auto=0, siren=True, panels=()):
        w, h = dict(big=(7, 5), small=(5, 4), vault=(5, 5))[kind]; cc = dict(north=(-1, 0), south=(1, 0), east=(0, -1), west=(0, 1))[f]
        s.gates.append((x, y, z, w // 2 + 2))
        for dx in range(-(w // 2) - 1, w // 2 + 2):
            for dy in range(0, h + 1):
                p = (x + cc[0] * dx, y + dy, z + cc[1] * dx); s.q.set(*p, 'stalloot:gate', facing=f, open=False); e = dict(gx=dx, gy=dy)
                if dx == 0 and dy == 0: e.update(kind=kind, name=name, key=key, auto=auto, siren=Byte(siren), t=('F', 0.), dir=0)
                s.q.bent(*p, 'stalloot:gate', **e)
        for (px, py, pz, pf) in panels: s.q.set(px, py, pz, 'stalloot:gate_panel', facing=pf); s.q.bent(px, py, pz, 'stalloot:gate_panel', gate=nbt2.IntArr([x - px, y - py, z - pz]))
    # ---- плоская площадка под постройку
    def pad(s, x0, z0, x1, z1, y, top, clear=30):
        s.q.fill(x0, y + 1, z0, x1, min(H - 1, y + clear), z1, 0); s.q.fill(x0, y - 4, z0, x1, y - 1, z1, 'dirt'); s.q.fill(x0, y, z0, x1, y, z1, top); s.mark(x0, z0, x1, z1); s.I['hi'][z0:z1 + 1, x0:x1 + 1] = y; s.dr[z0:z1 + 1, x0:x1 + 1] = 0
    # ================================================================ корпуса
    def windows(s, x0, z0, x1, z1, y0, y1, step=4, wid=2, br=.3, sides='nsew', blk='gray_stained_glass_pane'):
        q = s.q
        for side in sides:
            a, b = (x0, x1) if side in 'ns' else (z0, z1)
            for t in range(a + 2, b - wid, step):
                gone = s.r.random() < br
                for k in range(wid):
                    for y in range(y0, y1 + 1):
                        x, z = (t + k, z0 if side == 'n' else z1) if side in 'ns' else (x0 if side == 'w' else x1, t + k); ax = dict(east=True, west=True) if side in 'ns' else dict(north=True, south=True)
                        q.set(x, y, z, 0) if gone and s.r.random() < .75 else q.set(x, y, z, blk, **ax)
    def hall(s, x0, z0, x1, z1, y, h, wall, gates=(), roof='corr_gray', col='panel', win=True, floor='floor_concrete', br=.35):
        """цех: каркас, окна лентой, двускатная крыша из профнастила; gates — (сторона, центр, ширина, высота)"""
        q = s.q; s.pad(x0 - 1, z0 - 1, x1 + 1, z1 + 1, y, T('concrete_dirty'), h + 16); q.fill(x0, y, z0, x1, y, z1, T(floor)); q.shell(x0, y + 1, z0, x1, y + 1, z1, T('concrete_dirty')); q.shell(x0, y + 2, z0, x1, y + h, z1, T(wall)); alongx = x1 - x0 >= z1 - z0
        for t in range(x0, x1 + 1, 6): [q.fill(t, y + 1, z, t, y + h, z, T(col)) for z in (z0, z1)]
        for t in range(z0, z1 + 1, 6): [q.fill(x, y + 1, t, x, y + h, t, T(col)) for x in (x0, x1)]
        if win: s.windows(x0, z0, x1, z1, y + h - 4, y + h - 2, 6, 4, br); [q.fill(t, y + 1, z, t, y + h, z, T(col)) for t in range(x0, x1 + 1, 6) for z in (z0, z1)]
        # фермы и крыша
        half = ((z1 - z0) if alongx else (x1 - x0)) / 2
        for k in range(int(half) + 2):
            ry = y + h + 1 + k // 3; lay = (T(roof),)
            if alongx: [q.fill(x0 - 1, ry, zz, x1 + 1, ry, zz, T(roof)) for zz in (z0 - 1 + k, z1 + 1 - k)]; [q.fill(x, y + h + 1, zz, x, ry, zz, T(wall)) for x in (x0, x1) for zz in (z0 + k - 1, z1 + 1 - k) if z0 <= zz <= z1]
            else: [q.fill(xx, ry, z0 - 1, xx, ry, z1 + 1, T(roof)) for xx in (x0 - 1 + k, x1 + 1 - k)]; [q.fill(xx, y + h + 1, z, xx, ry, z, T(wall)) for z in (z0, z1) for xx in (x0 + k - 1, x1 + 1 - k) if x0 <= xx <= x1]
        for t in range((x0 if alongx else z0) + 6, (x1 if alongx else z1), 6):
            if alongx: q.fill(t, y + h, z0 + 1, t, y + h, z1 - 1, 'iron_bars', east=False, west=False, north=True, south=True)
            else: q.fill(x0 + 1, y + h, t, x1 - 1, y + h, t, 'iron_bars', east=True, west=True)
        for _ in range(5): a, b = s.r.randint(x0 + 2, x1 - 3), s.r.randint(z0 + 2, z1 - 3); [q.set(a + i, yy, b + j, 0) for i in range(2) for j in range(2) for yy in range(y + h + 1, y + h + 10) if q.get(a + i, yy, b + j) == T(roof)]
        for side, c, w, gh in gates:
            for t in range(c - w // 2, c + (w + 1) // 2):
                for yy in range(y + 1, y + 1 + gh): x, z = (t, z0 if side == 'n' else z1) if side in 'ns' else (x0 if side == 'w' else x1, t); q.set(x, yy, z, 0)
                s.guard(*((t, y + 1, z0 if side == 'n' else z1) if side in 'ns' else (x0 if side == 'w' else x1, y + 1, t)), 3)
        for t in range((x0 if alongx else z0) + 3, (x1 if alongx else z1), 9): c = (z0 + z1) // 2 if alongx else (x0 + x1) // 2; q.set(*((t, y + h - 1, c) if alongx else (c, y + h - 1, t)), 'light', level=9) if s.r.random() < .7 else None
    def office(s, x0, z0, x1, z1, y, floors, wall, name, kinds, door='s', fh=5, br=.3):
        """контора: коридор вдоль x, комнаты по сторонам, лестница в торце; вход посередине стороны door"""
        q, r = s.q, s.r; s.pad(x0 - 1, z0 - 1, x1 + 1, z1 + 1, y, T('concrete_dirty'), floors * fh + 8); cz0, cz1 = (z0 + z1) // 2 - 1, (z0 + z1) // 2 + 1; st = x1 - 9; k = 0; late = []
        for f in range(floors):
            b = y + f * fh; q.fill(x0, b, z0, x1, b, z1, T('floor_concrete')); q.shell(x0, b + 1, z0, x1, b + fh, z1, T(wall)); q.shell(x0, b + fh, z0, x1, b + fh, z1, T('panel')); f == 0 and q.fill(x0 + 1, b, cz0, x1 - 1, b, cz1, T('tile_floor')); inn = [T('wall_green')] if f % 2 == 0 else [T('wall_blue')]
            for zz in (cz0 - 1, cz1 + 1): q.fill(x0 + 1, b + 1, zz, x1 - 1, b + 2, zz, inn); q.fill(x0 + 1, b + 3, zz, x1 - 1, b + fh - 1, zz, T('wall_white'))
            s.windows(x0, z0, x1, z1, b + 2, b + 3, 6, 3, br, 'ns'); [q.fill(xx, b + 2, cz0, xx, b + 3, cz1, 'gray_stained_glass_pane', north=True, south=True) for xx in (x0, x1)]; q.fill(x1, b + 2, z0 + 3, x1, b + 3, z0 + 5, 'gray_stained_glass_pane', north=True, south=True)
            for sd, (za, zb) in enumerate(((z0 + 1, cz0 - 2), (cz1 + 2, z1 - 1))):
                xx = x0 + 1; end = x1 - 1 if sd else st - 1
                while xx < end - 2:
                    w = 11 if r.random() < .3 and xx + 23 < end else 5; xe = min(xx + w - 1, end); xe = end if end - xe < 4 else xe
                    if xe < end: q.fill(xe + 1, b + 1, za, xe + 1, b + fh - 1, zb, T('wall_white')); q.fill(xe + 1, b + 1, za, xe + 1, b + 2, zb, inn)
                    dx = xx + 1 if r.random() < .5 else xe - 1; dz = cz0 - 1 if sd == 0 else cz1 + 1; kd = kinds[k % len(kinds)]; k += 1
                    if r.random() < .55: q.fill(dx, b + 1, dz, dx, b + 2, dz, 0)
                    else: s.q.door(dx, b + 1, dz, 'south' if sd == 0 else 'north', r.choice(['dark_oak_door', 'spruce_door']), r.random() < .6)
                    late.append((kd, (xx, za, xe, zb), b + 1)); s.q.set((xx + xe) // 2, b + fh - 1, (za + zb) // 2, 'light', level=8) if r.random() < .5 else None; xx = xe + 2
            # лестница: два марша в северной половине у торца
            q.fill(st, b + 1, z0 + 1, st, b + fh - 1, cz0 - 2, T('wall_white')); q.fill(st + 1, b + 1, cz0 - 1, x1 - 1, b + fh - 1, cz0 - 1, 0)
            if f < floors - 1:
                zl = z0 + 1 + 3 * (f % 2)
                for i in range(fh): q.fill(st + 2 + i, b + 1 + i, zl, st + 2 + i, b + 1 + i, zl + 1, 'stalunder:concrete_stairs', facing='east', half='bottom', shape='straight'); q.fill(st + 2 + i, b + 1, zl, st + 2 + i, b + i, zl + 1, T('concrete_dirty')) if i else None
        for f in range(floors - 1): b = y + f * fh; zl = z0 + 1 + 3 * (f % 2); q.fill(st + 2, b + fh, zl, st + 5, b + fh, zl + 1, 0); q.fill(st + 6, b + fh, zl, st + 6, b + fh, zl + 1, 'stalunder:concrete_stairs', facing='east', half='bottom', shape='straight'); q.fill(st + 2, b + fh + 1, zl + 2, st + 5, b + fh + 1, zl + 2, T('railing', east=True, west=True)) if f == floors - 2 else None
        [s.dress(*l) for l in late]; t = y + floors * fh; q.fill(x0, t, z0, x1, t, z1, T('panel')); q.shell(x0, t + 1, z0, x1, t + 1, z1, T('panel')); [q.set(r.randint(x0 + 2, x1 - 2), t + 1, r.randint(z0 + 2, z1 - 2), 'stalunder:pipe', axis='y') for _ in range(4)]
        dc = (x0 + x1) // 2; zd = z1 if door == 's' else z0; q.fill(dc, y + 1, min(zd, cz1 + 1 if door == 's' else zd), dc + 1, y + 3, max(zd, cz0 - 1 if door == 'n' else zd), 0); [q.fill(xx, y + 1, zz, xx, y + fh - 1, zz, T('wall_white')) for xx in (dc - 1, dc + 2) for zz in range(min(zd, cz1 + 1) + (door == 'n'), max(zd, cz0 - 1) + (door == 'n') * 1 - (door == 's') * 0) if (cz1 < zz < z1 if door == 's' else z0 < zz < cz0)]; o = 1 if door == 's' else -1; q.fill(dc - 2, y + 4, zd + o, dc + 3, y + 4, zd + 2 * o, T('panel')); q.fill(dc - 1, y, zd + o, dc + 2, y, zd + 2 * o, T('panel')); s.guard(dc, y + 1, zd, 2)
        # расчистить тамбур от мебели
        return dc, zd
    def backed(s, x, y, z, sd):   # за спиной стена, а не ворота и не проём (и на шаг в стороны)
        dx, dz = dict(north=(0, -1), south=(0, 1), west=(-1, 0), east=(1, 0))[sd]; g = s.gates
        return all(s.q.get(x + dx + dz * k, y + 1, z + dz + dx * k) != 0 for k in (-1, 0, 1)) and not any(abs(x - a) <= w and abs(z - c) <= w and abs(y - b) < 6 for a, b, c, w in g)
