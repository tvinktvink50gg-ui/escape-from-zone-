"""Карта как в рейдовых играх: от укрытия до укрытия — не больше дюжины шагов. Улицы перегорожены по делу (авария, баррикада, ремонт, бросили автобус), на пустых местах — развалины, окопы, курганы, техника.
Здесь же покойники: сами по себе на дороге не лежат — их собирали, увозили, хоронили или жгли (evac, grave, burn), остальные — там, где понятно, что случилось.
  run(s, карта, area, zones, skip) — после застройки, до мелочей и леса; settle(s) — в самом конце застройки: старые stalprops:remains… → люди staldecor.
zones — [(прямоугольник, вид)]: town, rural, mil, ind, camp; остальное — wild. Проверка: python3 /…/tools/maps/gap.py <карта>."""
import math, os, random, numpy as np, scipy.ndimage as ni
from qw import *
from site_ import rotbox, ext
_D = os.path.dirname(os.path.abspath(__file__)); LOG = {}
def rot(lx, lz, yaw): a = math.radians(yaw); c, n = math.cos(a), math.sin(a); return lx * c + lz * n, -lx * n + lz * c
def snap(y): return round(y / 5) * 5 % 360
class Takt:
    def __init__(t, s, name, area, zones, skip, seed=17, swap={}):
        t.swap = swap
        t.s, t.q, t.name, t.area, t.zones, t.skip = s, s.q, name, area, zones, skip; t.r = random.Random(seed); A = s.q.A; hi = s.I['hi']; t.hi = hi; t.nz, t.nx = hi.shape
        nm = [n for n, p in R.states]; t.ROAD = np.array([n.startswith(('staldecor:asphalt', 'staldecor:dirt_road', 'staldecor:crushed')) for n in nm]); t.zz, t.xx = np.indices(hi.shape); top = A[hi, t.zz, t.xx]; t.road = t.ROAD[top]; t.grass = np.isin(top, [i for i, n in enumerate(nm) if n in ('minecraft:grass_block', 'minecraft:dirt', 'minecraft:coarse_dirt', 'minecraft:podzol')])
        t.rock = np.isin(top, [i for i, n in enumerate(nm) if n in ('staldecor:clay_yellow', 'staldecor:clay_gray', 'staldecor:lignite', 'staldecor:sand_brown', 'staldecor:limestone')]); t.cov = t._cov(slice(None), slice(None)); f = f'{_D}/trees_{name}.npz'; T_ = np.load(f)['p'] if os.path.exists(f) else np.zeros((0, 2), int); t.tree = np.zeros(hi.shape, bool); T_ = T_[(T_[:, 0] < t.nx) & (T_[:, 1] < t.nz)]; t.tree[T_[:, 1], T_[:, 0]] = True; t.wood = ni.uniform_filter(t.tree.astype(np.float32), 25) * 625 > 7
        x0, z0, x1, z1 = area; t.ok = np.zeros(hi.shape, bool); t.ok[z0 + 8:z1 - 7, x0 + 8:x1 - 7] = True; t.roof = (A[np.clip(hi + 4, 0, H - 1), t.zz, t.xx] != 0) | (A[np.clip(hi + 7, 0, H - 1), t.zz, t.xx] != 0)
        for a, b, c, d in skip: t.ok[max(0, b):d + 1, max(0, a):c + 1] = False
        t.wet = np.isin(A[np.clip(hi + 1, 0, H - 1), t.zz, t.xx], [i for i, n in enumerate(nm) if n == 'minecraft:water']); t.ok &= ~t.wet & ~t.roof
    def _cov(t, a, b):
        """что закрывает стоящего хотя бы по пояс: во второй клетке над землёй не пусто, либо вещь в первой выше полуметра"""
        A, hi = t.q.A, t.hi[a, b]; zz, xx = np.indices(t.hi.shape); zz, xx = zz[a, b], xx[a, b]; S = np.array([not (n in ('minecraft:air', 'minecraft:light', 'minecraft:water') or n.startswith(('stalflora:', 'stalprops:decal')) or n in ('stalprops:papers', 'stalprops:shells', 'stalprops:free')) for n, p in R.states]); return S[A[np.clip(hi + 2, 0, H - 1), zz, xx]]
    def zone(t, x, z): return next((k for (a, b, c, d), k in t.zones if a <= x <= c and b <= z <= d), 'wild')
    def dist(t, c): return ni.distance_transform_edt(~c)
    # ---- установка
    def put(t, i, x, z, yaw=0, dy=0, strict=True):
        import melochi; s = t.s; F, s.fail = s.fail, []; yaw = snap(yaw); ok = False
        b = rotbox(i, yaw); X0, X1, Z0, Z1 = math.floor(x + b[0]), math.floor(x + b[1]), math.floor(z + b[2]), math.floor(z + b[3])
        if 1 <= X0 and X1 < t.nx - 1 and 1 <= Z0 and Z1 < t.nz - 1 and not (strict and (t.roof[Z0:Z1 + 1, X0:X1 + 1].any() or t.wet[Z0:Z1 + 1, X0:X1 + 1].any())):
            y = melochi._y(s, i, x, z, yaw); ok = y is not None and s.at(i, x, y + dy, z, yaw, strict, mark=True, ground=True)
        s.fail = F; LOG[i] = LOG.get(i, 0) + bool(ok); return ok
    def hold(t, i, X_, Y, Z_, yaw):
        """положить на другую вещь (в кузов): записать в ближайшую свободную клетку"""
        q = t.q; x, y, z = math.floor(X_), math.floor(Y), math.floor(Z_); C = sorted((a * a + b * b * 1.5 + c * c, a, b, c) for a in range(-3, 4) for b in range(0, 4) for c in range(-3, 4))
        for _, a, b, c in C:
            if q.get(x + a, y + b, z + c) == 0: return bool(q.put(i, x + a, y + b, z + c, snap(yaw), (round((X_ - x - a) * 16) - 8, round((Y - y - b) * 16), round((Z_ - z - c) * 16) - 8)))
        return False
    def prop(t, i, x, z, ro=None):
        x, z = math.floor(x), math.floor(z)
        if t.roof[z, x] or t.wet[z, x] or not t.s.soft(t.q.get(x, t.hi[z, x] + 1, z)): return False
        t.q.set(x, int(t.hi[z, x]) + 1, z, 0); return t.s.prop(i, x, int(t.hi[z, x]) + 1, z, ro)
    def scene(t, x, z, yaw, L_, must=True):
        """L_: (вещь, вбок, вдоль, поворот) — в осях места; имя с «:» — мелочь stalprops. Возвращает, сколько встало"""
        n = 0
        for k_, (i, a, b, *w) in enumerate(L_):
            dx, dz = rot(a, b, yaw); w = w[0] if w else 0; n += bool(t.prop(i[1:], x + dx, z + dz, int(round(-(yaw + w) / 22.5)) % 16) if i[0] == ':' else t.put(i, x + dx, z + dz, yaw + w))
            if must and k_ == 0 and not n: return 0                                # главной вещи нет места — сцены нет
        t.upd(x, z); return n
    def upd(t, x, z, r=18): a, b = slice(max(0, int(z) - r), int(z) + r), slice(max(0, int(x) - r), int(x) + r); t.cov[a, b] = t._cov(a, b)
    def loot(t, x, z, c, n): x, z = int(x), int(z); t.s.lootp(x, int(t.hi[z, x]) + 1, z, c, n)
    # ---- земля
    def ground(t, x, z, h, top=None):
        x, z, o = int(x), int(z), int(t.hi[int(z), int(x)]); q = t.q
        if h == o or t.s.occ[z, x] or t.roof[z, x] or t.road[z, x] and top is None: return
        m = q.get(x, o, z); u = R.id('dirt') if t.grass[z, x] else m; m = m if top is None else q.b(top)
        if h > o: [q.set(x, y, z, u) for y in range(o, h)]; q.set(x, h, z, m)
        else: [q.set(x, y, z, 0) for y in range(h + 1, o + 1)]; q.set(x, h, z, m)
        t.hi[z, x] = h; t.__dict__.setdefault('dug', set()).add((x, z))
    def heap(t, x, z, r, h, top=None, sq=1., yaw=0):
        """курган или (h < 0) воронка с валиком"""
        c, n = math.cos(yaw), math.sin(yaw); R_ = int(r * 1.5) + 2; C = [(a, b) for a in range(-R_, R_ + 1) for b in range(-R_, R_ + 1)]
        if any(t.s.occ[int(z) + b, int(x) + a] or t.road[int(z) + b, int(x) + a] or not t.ok[int(z) + b, int(x) + a] for a, b in C if a * a + b * b < (r * .8) ** 2): return False
        base = {(a, b): int(t.hi[int(z) + b, int(x) + a]) for a, b in C}; ph = t.r.uniform(0, 6)
        for a, b in C: u, v = a * c + b * n, (-a * n + b * c) * sq; d = math.hypot(u, v) / (r * (1 + .12 * math.sin(3 * math.atan2(v, u) + ph))); k = h * (1 - d * d) ** 1. if d < 1 else 0; k = k if h > 0 else (k if d < 1 else 0) + (1.1 * max(0, 1 - abs(d - 1.12) / .28)); t.ground(x + a, z + b, base[a, b] + round(k), top)
        t.upd(x, z, R_ + 4); return True
    def even(t, x, z, r_, most=2):
        """площадка под большую вещь: ровно в середине, к краям сходит на нет"""
        a, b = slice(z - r_, z + r_ + 1), slice(x - r_, x + r_ + 1); C = t.hi[a, b].copy(); y = int(np.median(C[3:-3, 3:-3]))
        for i in range(C.shape[0]):
            for j in range(C.shape[1]):
                d = math.hypot(i - r_, j - r_); k = min(1, max(0, (r_ - d) / 2.5))
                if k > 0 and abs(C[i, j] - y) <= most: t.ground(x - r_ + j, z - r_ + i, round(C[i, j] + (y - C[i, j]) * k))
    def relax(t, keep=()):
        """насыпанное и срытое нами: перепад с соседом не больше блока, иначе склон рвётся торчащими клиньями; keep — ямы, где стенки нужны"""
        H_ = np.pad(t.hi, 1, mode='edge'); M_ = np.stack([H_[:-2, 1:-1], H_[2:, 1:-1], H_[1:-1, :-2], H_[1:-1, 2:]]); dn = t.hi - M_.min(0); up = M_.max(0) - t.hi; wild = (((t.hi > M_).sum(0) >= 3) | ((t.hi < M_).sum(0) >= 3) | (dn > 1) & (dn < 5) | (up > 1) & (up < 5)) & (t.grass | t.rock) & t.ok & ~t.s.occ & ~t.road; wild = ni.binary_dilation(wild) & (t.grass | t.rock) & t.ok & ~t.s.occ & ~t.road
        D_ = [c for c in t.__dict__.get('dug', set()) | {(int(x), int(z)) for z, x in np.argwhere(wild)} if not any(a <= c[0] <= e and b <= c[1] <= f for a, b, e, f in keep)]; n = 0
        for _ in range(8):
            ch = 0
            for x, z in D_:
                N_ = [int(t.hi[z + b, x + a]) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)) if 0 <= x + a < t.nx and 0 <= z + b < t.nz and not t.s.occ[z + b, x + a]]; h = int(t.hi[z, x])
                if not N_: continue
                F4 = [int(t.hi[z + b, x + a]) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + a < t.nx and 0 <= z + b < t.nz]
                if sum(v < h for v in F4) >= 3 and max(F4) <= h and _ < 3: t.ground(x, z, h - 1); ch += 1; continue
                if sum(v > h for v in F4) >= 3 and min(F4) >= h and _ < 3: t.ground(x, z, h + 1); ch += 1; continue
                lo, hi = min(N_), max(N_)
                if h > lo + 1 and h >= hi: t.ground(x, z, h - 1); ch += 1
                elif h < hi - 1 and h <= lo: t.ground(x, z, h + 1); ch += 1
            n += ch
            if not ch: break
        LOG['склонов выправлено'] = n
    def spot(t, x, z, r_=10, far=45):
        """ближайшее место, где в радиусе r_ пусто и почти ровно"""
        bad = t.s.occ | t.road | t.roof | t.wet | ~t.ok; d = t.dist(bad); h = t.hi.astype(np.float32); sp = ni.maximum_filter(h, 2 * r_ - 3) - ni.minimum_filter(h, 2 * r_ - 3); g = np.hypot(t.xx - x, t.zz - z) + np.where((d >= r_) & (sp <= 4), 0, 1e4) + sp * 3; i = int(g.argmin()); return (x, z) if g.flat[i] > 1e3 or g.flat[i] - sp.flat[i] * 3 > far else (i % t.nx + .5, i // t.nx + .5)
    def bare(t, x, z, r_, top=('coarse_dirt', 'coarse_dirt', 'dirt')):
        """вытоптано: травы нет, края рваные"""
        for a in range(-r_, r_ + 1):
            for b in range(-r_, r_ + 1):
                X_, Z_ = int(x) + a, int(z) + b; d = math.hypot(a, b) + 1.6 * math.sin(a * .9 + b * .5) + t.r.uniform(-.8, .8)
                if d < r_ and 0 < X_ < t.nx and 0 < Z_ < t.nz and t.grass[Z_, X_] and not t.road[Z_, X_]: t.q.set(X_, int(t.hi[Z_, X_]), Z_, t.r.choice(top))
    # ---------------------------------------------------------------- улицы
    def street(t, step=dict(town=10.5, rural=13, mil=14, ind=14, camp=11, wild=21), n=400):
        s, r = t.s, t.r; rd = t.road & t.ok; lab = ni.binary_opening(rd, iterations=1); wid = ni.distance_transform_edt(t.road); wide = ni.maximum_filter(wid, 9); onr = t.cov & ni.binary_dilation(t.road, iterations=2); last = None; tried = np.zeros(rd.shape, bool); done = 0; Z_ = np.full(rd.shape, step['wild'], np.float32)
        for (a, b, c, d), k in t.zones[::-1]: Z_[max(0, b):d + 1, max(0, a):c + 1] = step[k]
        for _ in range(n):
            onr = t.cov & ni.binary_dilation(t.road, iterations=2); d = t.dist(onr); v = np.where(lab & ~tried & (wid > 1.6), d / Z_, 0); i = int(v.argmax()); z, x = divmod(i, t.nx)
            if v[z, x] < 1: break
            # направление улицы — по вытянутости полотна вокруг
            W = 9; a, b = max(0, z - W), max(0, x - W); P = np.argwhere(t.road[a:z + W + 1, b:x + W + 1]) - [z - a, x - b]; C = np.cov(P.T) if len(P) > 8 else np.eye(2); w, V = np.linalg.eigh(C); u = V[:, 1]; yaw = math.degrees(math.atan2(u[1], u[0])); hw = float(wide[z, x]); k = t.zone(x, z); yard = hw > 7.5 or w[0] / max(w[1], 1e-6) > .6
            if r.random() < .5: yaw += 180
            L_ = None
            for _k in range(5):
                f = r.choice(YARD[k] if yard else STREET[k] if hw > 2.6 else LANE); 
                if f is last: continue
                if t.scene(x + .5, z + .5, yaw + r.uniform(-4, 4), f(r, hw)): L_ = f; last = f; break
            if L_: done += 1; LOG.setdefault('сцены', {}); LOG['сцены'][L_.__name__] = LOG['сцены'].get(L_.__name__, 0) + 1; r.random() < .30 and t.loot(x + r.randint(-2, 2), z + r.randint(-2, 2), r.choice(('pockets', 'food', 'garage', 'ammo', 'med', 'home')), r.randint(35, 60))
            tried[max(0, z - 3):z + 4, max(0, x - 3):x + 4] = True
        LOG['улиц'] = done
    # ---------------------------------------------------------------- пустыри
    def field(t, far=13, n=260):
        r = t.r; done = 0; last = None; no = np.zeros(t.cov.shape, bool)
        for _ in range(n):
            d = np.where(t.ok & ~t.road & ~t.wood & ~no & (t.grass | t.rock), np.minimum(t.dist(t.cov), t.dist(t.tree)), 0); i = int(d.argmax()); z, x = divmod(i, t.nx)
            if d[z, x] < far: break
            k = t.zone(x, z); k = 'rock' if t.rock[z, x] else k; F = FIELD[t.swap.get(k, k)]; ok = False
            for _k in range(6):
                f = r.choice(F)
                if f is last and len(F) > 2: continue
                if f in EVEN: t.even(x, z, 11 if f in (warm, digger) else 8)
                if f(t, x + .5, z + .5, r): ok = True; last = f; break
            no[max(0, z - 4):z + 5, max(0, x - 4):x + 5] = True
            if ok: done += 1; LOG.setdefault('сцены', {}); LOG['сцены'][f.__name__] = LOG['сцены'].get(f.__name__, 0) + 1; r.random() < .3 and t.loot(x + 1, z + 1, r.choice(('pockets', 'food', 'ammo', 'tools', 'med')), r.randint(35, 60))
        LOG['пустырей'] = done
# ================================================================ что бывает на улице (вбок, вдоль; hw — полуширина полотна)
CARS = dict(town=('vaz_red', 'vaz_blue', 'vaz_beige', 'vaz_wagon', 'mosk_green', 'mosk_orange', 'volga_black', 'volga_white', 'vaz_burnt'), new=('lanos_silver', 'lanos_cherry', 'vaz_beige', 'mosk_orange', 'vaz_burnt'))
def _c(r): return r.choice(CARS['town'])
def crash(r, hw): e = r.choice((-1, 1)); return [(_c(r), -e * hw * .3, -2.4, r.uniform(25, 50) * e), (_c(r), e * hw * .42, 2.2, r.uniform(-25, -60) * e), (':glass_floor', 0, 0), (':suitcase', e * 2.6, 5), (':papers', -e * 2, 4), ('tires', -e * hw * .8, 4.4, 20)]
def queue(r, hw): e = r.choice((-1, 1)); return [(_c(r), e * hw * .45, -4, r.uniform(-6, 6)), (_c(r), e * hw * .40, 3.2, r.uniform(-9, 9)), ('suitcases', -e * hw * .5, .5, 30), (':clothes', -e * hw * .5, 3), (':stroller', e * hw * .9, 7)]
def busjam(r, hw): e = r.choice((-1, 1)); return [('paz672', e * hw * .22, 0, 62 * e), (':suitcase', -e * hw * .7, 3), (':suitcase', -e * hw * .5, 4), (':clothes', -e * hw * .6, 5), ('trash_bags', e * hw * .9, -5, 0)]
def chicane(r, hw): e = r.choice((-1, 1)); i = r.choice(('jersey', 'fbs_stack')); return [(i, -e * hw * .55, -3.4, 0), (i, -e * (hw * .55 - 2.8), -3.4, 4), (i, e * hw * .55, 2.6, 0), (i, e * (hw * .55 - 2.8), 2.6, -5), (':barbed_coil', e * hw * .9, 1), (':tyre_stack', -e * hw * .9, -1.6), (':shells', 0, -1)]
def post(r, hw): e = r.choice((-1, 1)); return [('sandbags', -e * hw * .5, 0, 0), ('sandbags', -e * (hw * .5 - 2.5), .3, 6), ('hedgehog', e * hw * .55, 1.4, 30), ('hedgehog', e * hw * .2, 4.2, 70), ('ammo_boxes', -e * hw * .5, -1.8, 10), (':shells', -e * hw * .4, -1), (':barrel_fire', -e * hw * .9, -3), ('fbs', e * hw * .8, -2.6, 80)]
def works(r, hw): e = r.choice((-1, 1)); return [('road_closed', e * hw * .4, -5.2, 0), ('road_closed', e * hw * .4, 5.4, 180), ('rings', e * hw * .45, 0, 20), ('pipes', e * hw * .5, 3.0, 90) if hw > 3.4 else ('fbs', e * hw * .5, 2.6, 0), ('gravel_pile', e * hw * .6, -3.6, 40), (':bricks_scatter', e * .6, 1)]
def cargo(r, hw): e = r.choice((-1, 1)); return [(r.choice(('zil131_wreck', 'zil131', 'zil131_tent', 'bukhanka_wreck')), e * hw * .5, 0, 14 * e), ('crate', -e * hw * .3, -3.4, 30), ('crate', -e * hw * .45, -2.5, 70), (':crate_broken', -e * hw * .2, -5), (':pallet_broken', -e * hw * .5, 4), (':jerrycan', e * hw * .2, 6)]
def tree(r, hw): e = r.choice((-1, 1)); return [('log_fallen', e * hw * .6, 0, 4), ('branches', -e * hw * .2, 1.5, 50), ('branches', e * hw * .9, -3, 10)]
def rubbish(r, hw): e = r.choice((-1, 1)); return [('dumpster', e * hw * .5, 0, 70), ('trash_heap', e * hw * .6, 3.6, 30), ('trash_bags', e * hw * .4, -2.8, 0), (':tyre_mess', -e * hw * .5, -3), ('tires', -e * hw * .5, 1.8, 0)]
def barr(r, hw): e = r.choice((-1, 1)); return [('bench', -e * hw * .65, 0, 0), ('tires', -e * (hw * .65 - 1.9), .2, 10), (':barrel_lying', -e * (hw * .65 - 3.2), 1), (':pallet_lean', -e * hw * .65, -1, 0), ('trash_heap', -e * hw * .5, 2.6, 0), (_c(r), e * hw * .55, -3, 80)]
def rocks(r, hw): e = r.choice((-1, 1)); return [('boulder_big', e * hw * .7, 0, r.uniform(0, 360)), ('boulders', e * hw * .2, 2.4, 40), ('boulders', e * hw * .8, -2.9, 110)]
def armor(r, hw): e = r.choice((-1, 1)); return [(r.choice(('btr80_wreck', 'uaz469_wreck', 'btr80')), e * hw * .45, 0, 16 * e), ('hedgehog', -e * hw * .6, 3.8, 20), ('sandbags', -e * hw * .5, -4.4, 4), (':shells', -e * .8, -3), (':decal_soot_floor', e * hw * .3, 4)]
def tractor(r, hw): e = r.choice((-1, 1)); return [(r.choice(('mtz80', 'mtz80_wreck')), e * hw * .4, 0, 18 * e), ('haystack', e * hw * .7, 4.8, 10), (':wheelbarrow', -e * hw * .5, 3), ('pallet_bags', -e * hw * .6, -2, 10)]
def boxes(r, hw): a = r.uniform(-10, 10); return [('container', -2.4, 0, a), ('container_open', 2.6, 1.6, a + 3), ('pallet_crates', 0, -5, 10), ('pallet_crates', 1.5, -5.4, 30), ('barrels', -4.6, 3, 0)]
def stacks(r, hw): return [('fbs_stack', -2.4, 0, 0), ('fbs_stack', 1.4, .2, 6), ('rings', 3.6, 3.4, 30), ('pipes', -3.2, 4.6, 80), ('beams', .6, 3.4, 10)]
def iron(r, hw): return [('pipes', 0, 0, r.uniform(0, 180)), ('cable_reel', 3.2, 1.4, 20), ('cable_reel', 3.6, -.9, 60), ('barrels', -3.2, 1.6, 0), (':tin_sheet', -2, -3), ('pallet_crates', -3, -1.6, 0)]
def lorry(r, hw): a = r.uniform(-20, 20); return [(r.choice(('zil131', 'zil131_wreck', 'zil131_kung', 'zil131_tent')), 0, 0, a), ('barrels', 3.4, 2.4, 0), ('crate', 3.2, -1.6, 20), (':jerrycan', -3, 2), ('tires', -3.2, -2, 30)]
def parked(r, hw): a = r.uniform(-8, 8); return [(_c(r), -2.2, 0, a), (_c(r), 1.6, .4, a + r.uniform(-20, 20)), (':trash_bags', 4, 2), (':tyre_mess', -4.4, 3)]
def camp_(r, hw): return [('tent_army', 0, 0, 0), ('sandbags', -3.4, 4.6, 0), ('ammo_boxes', 2.6, 4.4, 20), (':campfire_out', 0, 6), (':log_seat', 1, 8), ('barrels', 4.6, 2, 0)]
def paving(r, hw): return [('flowerbed', 0, 0, 0), ('bench', 2.6, 0, 90), ('bench', -2.6, .3, 270), ('fbs', 0, 3.4, 20), (':leaves_pile', 1, 2)]
def lane(r, hw): e = r.choice((-1, 1)); return [(r.choice(('boulder_big', 'stump_old', 'boulders', 'log_fallen')), e * 1.5, 0, r.uniform(-30, 30)), ('branches', -e * 2.6, 1.6, 40)]
STREET = dict(town=(crash, queue, busjam, chicane, post, works, cargo, barr, busjam, crash), rural=(crash, queue, tree, cargo, tractor, barr, tractor), mil=(chicane, post, armor, cargo, chicane), ind=(cargo, works, chicane, rubbish, post), camp=(queue, tree, barr, works), wild=(crash, tree, cargo, rocks, post, armor, queue, tree))
YARD = dict(town=(parked, stacks, boxes, rubbish, lorry, paving), rural=(tractor, lorry, rubbish, iron), mil=(boxes, lorry, camp_, stacks, armor), ind=(boxes, stacks, iron, lorry, boxes), camp=(paving, parked, rubbish), wild=(lorry, rocks, stacks, iron))
LANE = (lane,)
# ================================================================ что бывает на пустыре
def hay(t, x, z, r): a = r.uniform(0, 360); return t.scene(x, z, a, [('haystack', -2.6, 0, 0), ('haystack', 2.2, 1.6, 40), ('haystack', .2, -3.8, 70), (':tools_lean', 4.6, 0)][:r.choice((2, 3, 4))]) > 0
def stones(t, x, z, r): a = r.uniform(0, 360); return t.scene(x, z, a, [('boulder_big', 0, 0, 0), ('boulder_big', 3.6, 1.8, 130), ('boulders', -2.8, 1.8, 50), ('boulders', 2, -2.6, 100)]) > 0
def mound(t, x, z, r): return t.heap(x, z, r.uniform(5, 7.5), r.choice((2, 3, 3)), sq=r.uniform(1, 1.6), yaw=r.uniform(0, 3)) and (t.scene(x, z, r.uniform(0, 360), [('boulders', 6.5, 1, 0), ('stump_old', -5, 4, 0)]) or True)
def crater(t, x, z, r): return t.heap(x, z, r.uniform(3.6, 5.2), -2) and (t.scene(x, z, 0, [(':decal_soot_floor', 0, 0), ('log_fallen', 7.5, 1, r.uniform(0, 90))]) or True)
def ruin(t, x, z, r):
    """фундамент и остатки стен хаты: печь, труба, обломки"""
    s, q = t.s, t.q; w, d = r.choice(((8, 6), (9, 7), (7, 6))); x0, z0 = int(x - w / 2), int(z - d / 2); C = t.hi[z0 - 1:z0 + d + 2, x0 - 1:x0 + w + 2]
    if C.max() - C.min() > 2 or s.occ[z0 - 1:z0 + d + 2, x0 - 1:x0 + w + 2].any() or t.road[z0:z0 + d + 1, x0:x0 + w + 1].any(): return False
    y = int(np.median(C)); [t.ground(a, b, y) for a in range(x0 - 1, x0 + w + 2) for b in range(z0 - 1, z0 + d + 2)]; W_ = q.b(T(r.choice(('brick_red', 'brick_red', 'brick_white')))); gap = r.randrange(2, w - 2); P = r.uniform(0, 6)
    for a in range(x0, x0 + w + 1):
        for b in range(z0, z0 + d + 1):
            edge = a in (x0, x0 + w) or b in (z0, z0 + d)
            if edge and not (b == z0 + d and a - x0 in (gap, gap + 1)): h = max(0, round(1.35 + 1.5 * math.sin(a * .9 + b * 1.3 + P) + r.uniform(-.6, .6))); h = 3 if (a, b) == (x0, z0) else h; [q.set(a, y + 1 + k, b, W_) for k in range(h)]
            elif not edge: q.set(a, y, b, T('floor_concrete') if r.random() < .55 else 'coarse_dirt')
    s.mark(x0, z0, x0 + w, z0 + d, 1); t.hi[z0:z0 + d + 1, x0:x0 + w + 1] = y; t.scene(x, z, 0, [('stove_rus', -w / 2 + 2.2, -d / 2 + 2.2, 0), (':rubble_big', w / 2 - 2, d / 2 - 2), (':rubble_pile', w / 2 + 2, 1), (':bricks_pile', -w / 2 - 2, 2), (':rubble_pile', 1, d / 2 + 2), (':planks_mess', 1, 0), (':bricks_scatter', -1, 1)]); t.loot(x + 1, z + 1, r.choice(('home', 'pockets', 'food', 'ammo')), 45); return True
def trench(t, x, z, r):
    """окоп зигзагом, бруствер в сторону поля, мешки"""
    a = r.uniform(0, math.pi); u = (math.cos(a), math.sin(a)); v = (-u[1], u[0]); L_ = []
    for k in np.arange(-8, 8.01, .5): off = 1.6 * (1 if int((k + 8) // 4) % 2 else -1); L_.append((x + u[0] * k + v[0] * off, z + u[1] * k + v[1] * off))
    K = {(int(p[0]) + i, int(p[1]) + j) for p in L_ for i in (0, 1) for j in (0, 1)}; B = {(int(p[0] + v[0] * 2.6) + i, int(p[1] + v[1] * 2.6) + j) for p in L_ for i in (0, 1) for j in (0, 1)} - K
    if any(t.s.occ[b, a_] or t.road[b, a_] or not t.ok[b, a_] for a_, b in K | B): return False
    h = {c: int(t.hi[c[1], c[0]]) for c in K | B}; [t.ground(*c, h[c] - 1, 'coarse_dirt') for c in K]; [t.ground(*c, h[c] + 1, 'coarse_dirt') for c in B]; t.upd(x, z, 14); yw = -math.degrees(a); t.scene(x + v[0] * 2.8, z + v[1] * 2.8, yw, [(':sandbag_wall', -3, 0, 0), (':sandbag_loophole', -2, 0, 0), (':sandbag_wall', -1, 0, 0), (':sandbag_half', 4, 0, 0)]); t.scene(x, z, yw, [('ammo_boxes', 6, -3.6, 0), (':shells', 0, -1), (':cans', 3, 1)]); return True
def wreck(t, x, z, r): a = r.uniform(0, 360); return t.scene(x, z, a, [(r.choice(('mtz80_wreck', 'zil131_wreck', 'uaz469_wreck', 'bukhanka_wreck', 'vaz_burnt')), 0, 0, 0), (':tyre_mess', 3.4, 1), ('boulders', -4, 2, 0), (':tin_sheet', 3, -3)]) > 0
def warm(t, x, z, r): a = r.uniform(0, 360); return t.scene(x, z, a, [(r.choice(('btr80_wreck', 'btr80', 'uaz469_wreck', 't72_wreck')), 0, 0, 0), ('hedgehog', 6, 2, 0), ('hedgehog', 6.4, -1.6, 40), (':decal_soot_floor', -4, 2), (':shells', 4, 4)]) > 0
def blocks_(t, x, z, r): a = r.uniform(0, 180); return t.scene(x, z, a, [('fbs_stack', 0, 0, 0), ('fbs_stack', 3.4, 1.2, 70), ('rings', -3.8, 1.6, 20), (':concrete_pipe', 0, 3), (':rebar_bunch', 2, -2), ('pipes', -2, -3.6, 90)]) > 0
def logs(t, x, z, r): a = r.uniform(0, 180); return t.scene(x, z, a, [('woodpile', -2, 0, 0), ('woodpile', .6, .1, 0), ('woodpile', -1, 2.4, 90), ('stump_old', 3.6, 2, 0), (':chop_block', 3, -1), ('log_fallen', 0, -4, 0)]) > 0
def shack(t, x, z, r): a = r.choice((0, 90, 180, 270)); return t.scene(x, z, a, [('container_open', 0, 0, 0), ('table_kitchen', 3.2, 3.4, 20), (':campfire_out', 4, 0), (':log_seat', 5.6, 0), ('barrels', -2.6, 3, 0), ('woodpile', -2.4, -2, 90)]) > 0
def spoil(t, x, z, r): m = t.q.get(int(x), int(t.hi[int(z), int(x)]), int(z)); return t.heap(x, z, r.uniform(5, 9), r.choice((3, 4, 5)), sq=r.uniform(1, 1.7), yaw=r.uniform(0, 3)) and (t.scene(x, z, r.uniform(0, 360), [('boulder_big', 8, 2, 0), ('boulders', 6.6, -3, 0), ('gravel_pile', -8, 2, 0)]) or True)
def digger(t, x, z, r): a = r.uniform(0, 360); return t.scene(x, z, a, [(r.choice(('belaz', 'dozer', 'dozer', 'zil131_wreck')), 0, 0, 0), ('boulders', 5, 3, 0), ('barrels', -4.6, 1, 0), ('boulder_big', 4.6, -4.4, 60), (':tyre_stack', -4, -3)]) > 0
def pipeyard(t, x, z, r): a = r.uniform(0, 180); return t.scene(x, z, a, [('pipes', 0, 0, 0), ('pipes', 3.2, .4, 4), ('cable_reel', -2.6, 2, 0), ('boulder_big', -4, -2.6, 0), ('rings', 1, 4.4, 90)]) > 0
def shore(t, x, z, r): a = r.uniform(0, 360); return t.scene(x, z, a, [(r.choice(('boat_broken', 'boat')), 0, 0, 0), ('boulder_big', 3.4, 1.4, 40), ('boulders', -3, -1, 0), ('log_fallen', 1, 5, 80), (':crate_broken', 2, -2)]) > 0
def rest(t, x, z, r): a = r.uniform(0, 360); return t.scene(x, z, a, [('log_fallen', 0, 3.4, 90), ('stump_old', -2.6, 0, 0), ('boulder_big', 3.6, -1, 0), (':campfire_out', 0, 0), (':log_seat', 1, -2), (':bottles', -1, 1)]) > 0
FIELD = dict(nature=(mound, stones, rest, logs, ruin, mound, stones, trench), beach=(shore, stones, shore), rural=(hay, hay, ruin, wreck, logs, mound, trench, stones), town=(ruin, blocks_, shack, wreck, mound, logs), mil=(trench, crater, warm, blocks_, mound), ind=(blocks_, shack, mound, wreck, pipeyard), camp=(logs, mound, stones, shack), wild=(mound, stones, ruin, wreck, trench, crater, logs, warm, mound), rock=(spoil, spoil, stones, digger, pipeyard, spoil))
EVEN = (wreck, warm, blocks_, logs, shack, digger, pipeyard, hay)
# ================================================================ что сделали с погибшими
def evac(t, x, z, yaw, rows=2, n=5, truck='zil131'):
    """сборный пункт: машина с телами в кузове, ряд мешков к погрузке, стол со списками, носилки — и никто не уехал"""
    s = t.s; rx, rz = rot(3, -4, yaw); x, z = t.spot(x + rx, z + rz, 12); x, z = x - rx, z - rz; t.even(int(x), int(z), 9); t.even(int(x + rx * 1.4), int(z + rz * 1.6), 13); ok = t.put(truck, x, z, yaw)
    t.bare(x, z, 9); t.bare(x + rx * 1.5, z + rz * 1.8, 8)
    if ok and truck == 'zil131': bx, bz = rot(0, -2.7, yaw); LOG['в кузове'] = t.hold('body_stack', x + bx, s.y(x, z) + 1 - s.drop(x, z) + 1.32, z + bz, yaw)
    t.scene(x, z, yaw, [(('body_bag', 'body_bag', 'body_cover', 'body_wrap')[(k * 3 + j) % 4], 3.6 + k * 1.25, -7.2 - j * 2.9, 0) for j in range(rows) for k in range(n)] + [('body_litter', .6, -7.0, 4), ('table_metal', 4.6, .6, 90), (':papers', 5, 2), (':folders_stack', 3, 3), ('sign_zone', 6.4, -3.6, 90), ('barrel_blue', 3.0, -2.2, 0), ('barrel_blue', 3.9, -2.5, 0), ('body_bag', 1.9, -4.2, 90), ('floodlight', 7.4, 1.6, 200)], must=False); LOG.setdefault('вывоз', []).append((int(x), int(z)))
def grave(t, x, z, yaw, L_=12, W_=4, deep=2, n=6):
    """братская могила: вырыли бульдозером, уложили ряд, засыпать не успели"""
    s, q = t.s, t.q; x, z = t.spot(x, z, 11); y = int(np.median(t.hi[int(z) - 4:int(z) + 5, int(x) - 4:int(x) + 5])); ax = abs(math.cos(math.radians(yaw))) > .7; w, d = (W_, L_) if ax else (L_, W_)
    for a in range(-w // 2 - 2, w // 2 + 3):
        for b in range(-d // 2 - 2, d // 2 + 3):
            X_, Z_ = int(x) + a, int(z) + b; e = max(abs(a) - w / 2, abs(b) - d / 2); s.occ[Z_, X_] = False; t.ground(X_, Z_, y - deep if e <= 0 else y - deep + 1 if e <= 1 and deep > 1 and (b if ax else a) > 0 else y, 'coarse_dirt')
    t.hi[int(z) - d // 2:int(z) + d // 2 + 1, int(x) - w // 2:int(x) + w // 2 + 1] = y - deep; ok = 0
    for k in range(n):
        g = -L_ / 2 + 1.1 + k * 1.15; X_, Z_ = (x, z + g) if ax else (x + g, z); ok += s.at('body_wrap' if k % 4 else 'body_bag', X_, y - deep + 1, Z_, 90 if ax else 0, False, mark=True)
    s.mark(int(x) - w // 2 - 1, int(z) - d // 2 - 1, int(x) + w // 2 + 1, int(z) + d // 2 + 1, 0); t.pits = t.__dict__.get('pits', []) + [(int(x) - w // 2 - 2, int(z) - d // 2 - 2, int(x) + w // 2 + 2, int(z) + d // 2 + 2)]; o = W_ / 2 + 6.5; k_ = (1, 0) if ax else (0, 1); [t.heap(x + k_[0] * o + (0 if ax else j), z + k_[1] * o + (j if ax else 0), 3.2, 2, 'coarse_dirt') for j in (-L_ / 4, L_ / 4)]; yw = 0 if ax else 90
    t.scene(x, z, yw, [('dozer', -1, L_ / 2 + 7, 180), ('body_stack', -W_ / 2 - 3.2, -2, 0), ('body_cart', -W_ / 2 - 4, 3.4, 20), ('sign_radiation', -W_ / 2 - 2, -L_ / 2 - 1, 0), ('barrel_blue', -W_ / 2 - 2.2, 5.6, 0), ('barrel_blue', -W_ / 2 - 3, 6, 0), (':tools_lean', -W_ / 2 - 2, 1), (':lamp_kerosene', -W_ / 2 - 2, -4), ('grave_road', W_ / 2 + 2, -L_ / 2 - 3, 0), (':grave', W_ / 2 + 4, -L_ / 2 - 3, 0), (':grave', W_ / 2 + 6, -L_ / 2 - 3, 0)], must=False); t.upd(x, z, 20); LOG.setdefault('могила', []).append((int(x), int(z), ok))
def burn(t, x, z, yaw):
    """сожгли, чтобы не разносить заразу: костёр, дрова, бочки с соляркой, те, до кого не дошла очередь"""
    x, z = t.spot(x, z, 10); t.even(int(x), int(z), 10); t.bare(x, z, 10); t.scene(x, z, yaw, [('pyre', 0, 0, 0), ('pyre', 6.4, 1.2, 70), ('body_cart', -5.4, 3.0, -30), ('body_wrap', -4.0, -1.4, 10), ('body_wrap', -5.1, -1.8, 4), ('body_cover', -6.6, -1.6, 0), ('woodpile', -1, 6, 0), ('woodpile', 1.8, 6.2, 0), ('barrel_red', 4, 6.4, 0), ('barrel_red', 4.9, 6.0, 0), ('jerrycans', 2.9, 4.6, 20), (':decal_soot_floor', 2, -3), (':decal_soot_floor', -2, 3), (':decal_soot_floor', 5, -2), ('body_burnt', 3.4, -4.4, 40), (':tools_lean', -3, 5), ('sign_zone', -2, -6.4, 180)], must=False); LOG.setdefault('костёр', []).append((int(x), int(z)))
# ================================================================ старые «останки» → люди
OLD = ('stalprops:remains', 'stalprops:remains_sitting', 'stalprops:body_tarp'); SIDE = {0: 'north', 4: 'east', 8: 'south', 12: 'west'}
def settle(s, sci=(), mil=(), seed=5):
    """sci, mil — где лежат учёные и солдаты. На дорогах одиночек убираем; ряды — мешки и покрывала; в домах — кто лежит, кто сидит у стены"""
    q, r = s.q, random.Random(seed); A = q.A; hi = s.I['hi']; ids = {i: (n.split(':')[1], int(dict(p).get('rot', 0))) for i, (n, p) in enumerate(R.states) if n in OLD}; Y_, Z_, X_ = np.nonzero(np.isin(A, list(ids))); L_ = [(int(x), int(y), int(z), *ids[int(A[y, z, x])]) for x, y, z in zip(X_, Y_, Z_)]
    for e in list(q.be.values()):
        for (x, y, z), v in list(e.items()):
            if v.get('id') == 'stalprops:free' and v.get('l') and v['l'][0]['i'] in ('remains', 'body_tarp'): L_.append((x, y, z, v['l'][0]['i'], 0)); q.set(x, y, z, 0); e.pop((x, y, z), None)
    out = lambda x, y, z: not A[y + 2:min(H, y + 16), z, x].any(); inn = lambda B, x, z: any(a <= x <= c and b <= z <= d for a, b, c, d in B); st = {}; P = np.array([(x, z) for x, y, z, *_ in L_]) if L_ else np.zeros((0, 2)); F, s.fail = s.fail, []
    def lay(ks, x, y, z, yaws):
        for i in ks:
            for dx, dz in ((0, 0), (.5, 0), (-.5, 0), (0, .5), (0, -.5), (.9, 0), (-.9, 0), (0, .9), (0, -.9)):
                for w in yaws:
                    b = rotbox(i, w); X, Z = x + .5 + dx, z + .5 + dz; c = [(a, d) for a in range(math.floor(X + b[0] + .12), math.floor(X + b[1] - .12) + 1) for d in range(math.floor(Z + b[2] + .12), math.floor(Z + b[3] - .12) + 1)]
                    if all(s.soft(q.get(a, y, d)) and q.get(a, y - 1, d) != 0 and not s.soft(q.get(a, y - 1, d)) for a, d in c) and not s.hit((X + b[0] + .15, y + .02, Z + b[2] + .15, X + b[1] - .15, y + .3, Z + b[3] - .15)) and s.at(i, X, y, Z, w, False): return i
    for x, y, z, k, ro in L_:
        q.set(x, y, z, 0); o = out(x, y, z); n = int(((abs(P - [x, z]) <= 9).all(1)).sum()); M_, S_ = inn(mil, x, z), inn(sci, x, z); g = None; yaw = snap(-22.5 * ro + 90)
        if k == 'remains_sitting' and ro in SIDE: s.fail = []; g = s.wall('body_wall2' if M_ or r.random() < .25 else 'body_wall', (x, z, x, z), y, SIDE[ro], (x if SIDE[ro] in ('north', 'south') else z) + .5, .02, False) and 'body_wall' or None
        elif o and R.states[q.get(x, y - 1, z)][0].startswith(('staldecor:asphalt', 'staldecor:dirt_road', 'staldecor:crushed')) and n < 4: g = 'убран с дороги'
        elif n >= 4 and k == 'body_tarp': g = lay([('body_bag', 'body_cover', 'body_bag', 'body_wrap')[(x + z) % 4], 'body_bag'], x, y, z, [snap(-22.5 * ro + 90), 0, 90])
        elif k == 'body_tarp': g = lay([r.choice(('body_cover', 'body_wrap')), 'body_bag', 'body_wrap'], x, y, z, [yaw] + list(range(0, 180, 30)))
        elif o and r.random() < .4: g = 'убран'
        else: f = ['body_chem', 'body_mask'] if S_ else ['body_soldier'] if M_ else ['body_olive', 'body_worker', 'body_mask', 'body_olive']; w = r.randrange(0, 72) * 5; g = lay([r.choice(f), r.choice(f), 'body_cover', 'body_bag'], x, y, z, [(w + 40 * j) % 360 // 5 * 5 for j in range(9)])
        st[g or 'не встал'] = st.get(g or 'не встал', 0) + 1
    s.fail = F; print('погибшие:', st)
def run(s, name, area, zones, skip=(), tales=lambda t: None, far=13, swap={}):
    t = Takt(s, name, area, zones, list(skip), swap=swap); tales(t); t.street(); t.field(far); t.relax(t.__dict__.get('pits', ())); print('укрытия:', LOG)
