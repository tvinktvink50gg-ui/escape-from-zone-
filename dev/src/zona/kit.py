"""Общие приёмы большой карты поверх движка карьера: q — блоки, s — участок, r — случай."""
import os, sys; D_K = os.path.dirname(os.path.abspath(__file__)); sys.path[1:1] = [D_K, D_K + '/../quarry']            # первой остаётся папка своей карты: её terr.py и mapconf.py
import gen as G0_
from gen import *
import town as T_
from town import P_, D_, loot, SLAB, base_, OUT_D, CCW, OPP
T_.use(vars(G0_)); FOES, PLANT = T_.FOES, T_.PLANT
flats, rubble, chimney, boxhouse, panes, lights, booth, tower, dugout = T_.flats, T_.rubble, T_.chimney, T_.boxhouse, T_.panes, T_.lights, T_.booth, T_.tower, T_.dugout
CON = ['stalunder:concrete', 'stalunder:concrete', 'stalunder:concrete_2']; FLC = [T('floor_concrete')] * 3 + [T('concrete_dirty')]; CD = [T('concrete_dirty')] * 5 + [T('crushed')]; AB = [T('asphalt')] * 4 + [T('asphalt_broken')] * 2; GB = R.id('grass_block', snowy='false'); GRV = [T('crushed'), T('dirt_road'), 'coarse_dirt']
def lvl(y): T_.GT = y; T_.Y0 = y + 1                                              # высота площадки для домов из town.py
def Pn(L_): [P_(*e) for e in L_]
def Ln(L_): [loot(*e) for e in L_]
def room(rm, y, **sides):
    """ряды вдоль стен: north=[…] …; on=[…] — на стены, lit=[…] — на пол"""
    S_ALL(rm, y); on, lit = sides.pop('on', None), sides.pop('lit', None); [s.seq(rm, y, k, v) for k, v in sides.items()]; on and s.onwall(rm, y, on); lit and s.litter(rm, y, lit)
def sign(i, x, z, a, y): dec(i, x, z, a, y, m=False, strict=False)
def anomaly(cx, cz, kinds, n, R_, contam=None):
    """поле аномалий stalarts (без мода клетки просто пустые); рядом пятно заражения"""
    got = []
    for _ in range(n * 30):
        if len(got) >= n: break
        a, d = r.uniform(0, 6.283), R_ * r.random() ** .6; x, z = int(cx + math.cos(a) * d), int(cz + math.sin(a) * d); y = s.y(x, z)
        if s.occ[z - 1:z + 2, x - 1:x + 2].any() or any(math.hypot(x - u, z - v) < 4 for u, v in got) or q.get(x, y + 1, z) not in q.soft or I['wet'][z, x]: continue
        k = r.choice(kinds); [q.set(x + u, s.y(x + u, z + v), z + v, 'coarse_dirt') for u in range(-2, 3) for v in range(-2, 3) if abs(u) + abs(v) < 4 and r.random() < .7 and s.y(x + u, z + v) == y]; q.set(x, y + 1, z, 'stalarts:anomaly_' + k); q.bent(x, y + 1, z, 'stalarts:anomaly'); s.mark(x - 1, z - 1, x + 1, z + 1, 0); got.append((x, z))
    if contam and got: x, z = got[0]; x += 2; y = s.y(x, z); q.get(x, y + 1, z) in q.soft and q.set(x, y + 1, z, 'stalzone:contam_' + contam, level=2)
    return got
def mtower(x, z, f='south', h=8):
    """караульная вышка: стальные стойки, будка из профлиста, лестница, прожектор"""
    y = s.y(x, z); s.pad(x - 3, z - 3, x + 3, z + 3, y, T('concrete_dirty'), h + 8); [q.fill(x + a, y + 1, z + b, x + a, y + h, z + b, T('panel')) for a in (-2, 2) for b in (-2, 2)]; q.fill(x - 2, y + h, z - 2, x + 2, y + h, z + 2, T('grate')); q.shell(x - 2, y + h + 1, z - 2, x + 2, y + h + 1, z + 2, T('corr_gray')); [q.fill(x + a, y + h + 2, z + b, x + a, y + h + 3, z + b, T('corr_gray')) for a in (-2, 2) for b in (-2, 2)]; q.fill(x - 3, y + h + 4, z - 3, x + 3, y + h + 4, z + 3, T('corr_rust'))
    dx, dz = VEC[f]; q.fill(x + dx, y + 1, z + dz, x + dx, y + h, z + dz, T('panel')); [q.set(x + dx * 0, y + k, z, 'ladder', facing=OPP[f]) for k in range(1, h + 1)]; s.prop('crate', x - dz or x - 1, y + h + 1, z + 1); s.lootp(x + 1, y + h + 1, z - 1, 'rifle', 50); s.lootp(x - 1, y + h + 1, z - 1, 'ammo', 70); s.prop('shells', x + 1, y + h + 1, z + 1); FOES.append(('npc:sniper', x, z, 1, 35))
def downstairs(x0, z0, yt, yb):
    """лестница в шахте 7×11: вход сверху с юга (z0+10), марши по 9; возвращает, у какого торца низ"""
    x1, z1 = x0 + 6, z0 + 10; q.fill(x0 - 1, yb - 1, z0 - 1, x1 + 1, yt, z1 + 1, CON); q.fill(x0, yb + 1, z0, x1, yt + 4, z1, 0); q.fill(x0, yb, z0, x1, yb, z1, FLC); y, lane, rem = yt, 0, yt - yb
    q.fill(x0, yt, z1, x1, yt, z1, FLC); q.fill(x0 + 4, yt, z0 + 4, x1, yt, z1, FLC)
    while rem > 0:
        n = min(9, rem); X_ = (x0, x0 + 2) if lane == 0 else (x0 + 4, x1)
        for i in range(n):
            z = z1 - 1 - i if lane == 0 else z0 + 1 + i; q.fill(X_[0], y - i, z, X_[1], y - i, z, 'stalunder:concrete_stairs', facing='south' if lane == 0 else 'north', half='bottom', shape='straight'); q.fill(X_[0], y - i - 1, z, X_[1], y - i - 1, z, 'stalunder:concrete') if y - i - 1 > yb else None
        y -= n; rem -= n; end = 'n' if lane == 0 else 's'; za, zb = (z0, z1 - 1 - n) if lane == 0 else (z0 + 1 + n, z1); y > yb and q.fill(x0 if n == 9 else X_[0], y, za, x1 if n == 9 else X_[1], y, zb, 'stalunder:concrete'); lane ^= 1
    q.fill(x0 + 3, yb + 1, z0 + 2, x0 + 3, yt + 1, z1 - 2, 'stalunder:concrete'); [s.lamp(x0 if k % 2 else x1, y_, z0 + 5, 'east' if k % 2 else 'west', r.choice(('lamp', 'lamp_flicker', 'lamp_red'))) for k, y_ in enumerate(range(yb + 4, yt, 9))]; return end
def under(A_, BY, PT={}, FLR={}, doors=(), low={}, white=(), rib=6):
    """подземные помещения: k → (x0, z0, x1, z1, высота); low — где пол ниже; doors — проёмы"""
    b = lambda k: BY - low.get(k, 0)
    [q.fill(x0 - 2, b(k) - 2, z0 - 2, x1 + 2, BY + h + 2, z1 + 2, CON) for k, (x0, z0, x1, z1, h) in A_.items()]
    for k, (x0, z0, x1, z1, h) in A_.items(): y = b(k); q.fill(x0, y, z0, x1, y, z1, FLR.get(k, FLC)); q.shell(x0 - 1, y + 1, z0 - 1, x1 + 1, y + 2, z1 + 1, T(PT.get(k, 'wall_green'))); q.shell(x0 - 1, y + 3, z0 - 1, x1 + 1, BY + h, z1 + 1, T('tile_wall' if k in white else 'wall_white'))
    for k, (x0, z0, x1, z1, h) in A_.items():
        y = b(k); q.fill(x0, y + 1, z0, x1, BY + h, z1, 0)
        if min(x1 - x0, z1 - z0) >= 4: [(q.fill(x, BY + h, z0, x, BY + h, z1, 'stalunder:rib'), [q.fill(x, y + 1, z, x, BY + h, z, 'stalunder:rib') for z in (z0 - 1, z1 + 1)]) for x in range(x0 + rib // 2, x1, rib)]
    for x0, z0, x1, z1 in doors:
        nx = q.get(x0 - 1, BY + 1, (z0 + z1) // 2) == 0 or q.get(x1 + 1, BY + 1, (z0 + z1) // 2) == 0; q.fill(x0 - (not nx), BY + 1, z0 - nx, x1 + (not nx), BY + 4, z1 + nx, 'stalunder:rib') if max(x1 - x0, z1 - z0) < 6 else None
    for x0, z0, x1, z1 in doors: q.fill(x0, BY + 1, z0, x1, BY + 3, z1, 0); q.fill(x0, BY, z0, x1, BY, z1, T('floor_concrete')); [s.guard(x, BY + 1, z, 2) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)]
def ulamps(A_, BY, low={}):
    K = lambda: r.choice(['lamp', 'lamp', 'lamp', 'lamp_flicker', 'lamp_faulty', 'lamp_broken', 'lamp_red'])
    for k, (x0, z0, x1, z1, h) in A_.items():
        yy = BY + min(4, h - 1)
        for x in range(x0 + 2, x1, 7): (s.lamp(x, yy, z0, 'south', K()) if q.get(x, yy, z0 - 1) else None, s.lamp(x + 3, yy, z1, 'north', K()) if x + 3 <= x1 and q.get(x + 3, yy, z1 + 1) else None)
        for z in range(z0 + 3, z1, 8): (s.lamp(x0, yy, z, 'east', K()) if q.get(x0 - 1, yy, z) else None, s.lamp(x1, yy, z + 2, 'west', K()) if z + 2 <= z1 and q.get(x1 + 1, yy, z + 2) else None)
def panel_(px, py, pz, f, g): q.set(px, py, pz, 'stalloot:gate_panel', facing=f); q.bent(px, py, pz, 'stalloot:gate_panel', gate=nbt2.IntArr([g[0] - px, g[1] - py, g[2] - pz]))
