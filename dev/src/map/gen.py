import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import World, R, N, fbm, noise2
from scipy import ndimage
import builds2 as B2
from builds import panel, izba, shop, garages, bus_stop, transformer
S = 'sbm:'

W = World(7)
rng = np.random.default_rng(7)
r = W.r
H = W.H

# ------------------------------------------------------------ 1. площадки поселений
TOWN = (280, 390, 585, 665, 66)
VA = (950, 225, 1195, 300, 67)
VB = (160, 1145, 405, 1220, 65)
FARM = (760, 880, 920, 1010, 66)
NII = (1060, 1120, 1245, 1265, 67)
for (x0, z0, x1, z1, y) in (TOWN, VA, VB, FARM, NII):
    W.flatten(x0, z0, x1, z1, y, margin=35)
H[:] = np.maximum(H, 63.5)

# ------------------------------------------------------------ 2. речка у восточного края
zz = np.arange(N)
rc = 1418 + 28 * np.sin(zz / 170.0) + 14 * np.sin(zz / 61.0 + 1.3)
rw = 13 + 5 * np.sin(zz / 97.0 + 0.7)
WL = 62
X = np.arange(N)[None, :]
d = np.abs(X - rc[:, None]); wv = rw[:, None]
bank = np.clip((d - wv) / 14.0, 0, 1)
H[:] = np.where(d < wv + 14, (WL + 1.2) * (1 - bank) + H * bank, H)
inriver = d < wv
depth = 1 + 4.5 * (1 - (d / wv) ** 2)
H[:] = np.where(inriver, WL - depth, H)
W.water[inriver] = WL
W.occ[inriver] = 3
W.biome[d < wv + 6] = 2
sand, gravel, clay = R.id('sand'), R.id('gravel'), R.id('clay')
bed = rng.random((N, N))
W.surf[inriver] = np.where(bed[inriver] < 0.5, gravel, np.where(bed[inriver] < 0.8, sand, clay))
W.sub[inriver] = gravel
shore = (d >= wv) & (d < wv + 3)
W.surf[shore] = np.where(bed[shore] < 0.6, sand, gravel); W.sub[shore] = sand

# ------------------------------------------------------------ 3. дороги
ASF = [R.id(S + 'asfalt_1'), R.id(S + 'asfalt_2')]
PATH, CDIRT, GRAV, BETON = R.id('dirt_path'), R.id('coarse_dirt'), R.id('gravel'), R.id(S + 'beton')

def spline(pts, step=1.0):
    pts = np.array(pts, float); out = []
    P = np.vstack([pts[0], pts, pts[-1]])
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        n = max(2, int(np.linalg.norm(p2 - p1) / step))
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-2]); return np.array(out)

ROADS = []
def road(pts, kind, width):
    P = spline(pts)
    P = P[(P[:, 0] >= 0) & (P[:, 0] < N) & (P[:, 1] >= 0) & (P[:, 1] < N)]
    hs = np.array([H[int(z), int(x)] for x, z in P])
    k = 31; hs = np.convolve(np.pad(hs, k, mode='edge'), np.ones(k) / k, mode='same')[k:-k]
    hw = width / 2.0; sh = 4
    for (x, z), hy in zip(P, hs):
        x0, x1 = int(x - hw - sh), int(x + hw + sh) + 1; z0, z1 = int(z - hw - sh), int(z + hw + sh) + 1
        for zi in range(max(0, z0), min(N, z1)):
            for xi in range(max(0, x0), min(N, x1)):
                dd = math.hypot(xi + 0.5 - x, zi + 0.5 - z)
                if dd <= hw:
                    if W.occ[zi, xi] == 3: continue
                    H[zi, xi] = hy; W.occ[zi, xi] = 1; W.cover[zi, xi] = 0; W.cover2[zi, xi] = 0
                    if kind == 'asphalt':
                        W.surf[zi, xi] = GRAV if (dd > hw - 0.8 or r.random() < 0.03) else ASF[r.random() < 0.3]
                    elif kind == 'street':
                        W.surf[zi, xi] = BETON if dd > hw - 2 else (ASF[r.random() < 0.3] if r.random() > 0.02 else GRAV)
                    else:
                        W.surf[zi, xi] = (CDIRT if dd > hw - 1 else PATH) if r.random() > 0.08 else GRAV
                    W.sub[zi, xi] = GRAV
                elif dd <= hw + sh and W.occ[zi, xi] == 0:
                    t = 1 - (dd - hw) / sh
                    H[zi, xi] = H[zi, xi] * (1 - t) + hy * t
    ROADS.append((P, kind, width, hs))

# трасса: город -> развилка -> колхоз -> НИИ
road([(585, 530), (700, 560), (775, 640), (830, 780), (840, 870)], 'asphalt', 8)
road([(840, 1015), (900, 1060), (1000, 1095), (1060, 1150)], 'asphalt', 8)
road([(840, 870), (835, 940), (840, 1015)], 'asphalt', 7)
# грунтовки
road([(775, 640), (850, 520), (930, 380), (970, 280), (950, 262)], 'dirt', 5)
road([(430, 665), (400, 800), (350, 950), (300, 1080), (300, 1150)], 'dirt', 5)
road([(405, 1185), (560, 1230), (760, 1250), (950, 1235), (1060, 1200)], 'dirt', 5)
road([(1245, 1200), (1320, 1215), (1385, 1240)], 'dirt', 4)
road([(1195, 262), (1280, 270), (1360, 300)], 'dirt', 4)
# улицы деревень
road([(945, 262), (1200, 262)], 'dirt', 6)
road([(155, 1182), (410, 1182)], 'dirt', 6)
# улицы города
for zc in (450, 530, 610): road([(280, zc), (585, zc)], 'street', 13)
for xc in (330, 430, 530): road([(xc, 390), (xc, 665)], 'street', 13)

def place_flat(w, x, z, rot=0, h=None, margin=3):
    Wd, Dd = W.size_of(w)
    if h is None: h = int(round(float(np.median(H[max(0,z):z + Dd, max(0,x):x + Wd]))))
    W.flatten(x, z, x + Wd - 1, z + Dd - 1, h, margin=margin)
    W.place(w, x, z, h, rot=rot)
    return Wd, Dd

# ------------------------------------------------------------ 4. городок
ty = TOWN[4]
cols = [(290, 323), (337, 423), (437, 523), (537, 578)]
rows = [(398, 443), (457, 523), (537, 603), (617, 660)]
seed = 100
def town_row(x0, x1, zedge, south=True):
    """заполнить ряд вдоль улицы постройками"""
    global seed
    x = x0 + 2
    while x < x1 - 8:
        seed += 1
        kind = r.choices(['panel', 'ruin', 'shop', 'garages', 'tr'], [5, 3, 1.5, 1.5, 0.8])[0]
        w = {'panel': lambda: panel(seed, r.choice((4, 5)), False), 'ruin': lambda: panel(seed, 4, True), 'shop': lambda: shop(seed),
             'garages': lambda: garages(seed), 'tr': lambda: transformer(seed)}[kind]()
        Wd, Dd = W.size_of(w)
        if x + Wd > x1: x += 3; continue
        z = zedge - Dd if south else zedge
        place_flat(w, x, z, rot=0 if south else 2, h=ty)
        x += Wd + r.randint(3, 7)
for (cx0, cx1) in cols:
    for i, (rz0, rz1) in enumerate(rows):
        if cx0 == 437 and rz0 == 457:   # Дом культуры у площади
            place_flat(B2.dk(5), 448, rz1 - 30, 0, h=ty); continue
        town_row(cx0, cx1, rz1, True)
        if rz1 - rz0 > 45: town_row(cx0, cx1, rz0, False)
# площадь с обелиском
for zi in range(505, 556):
    for xi in range(405, 456):
        if W.occ[zi, xi] != 2:
            H[zi, xi] = ty; W.occ[zi, xi] = 5; W.cover[zi, xi] = 0; W.surf[zi, xi] = R.id(S + 'belayaplitka4') if (xi + zi) % 2 else R.id('polished_andesite')
W.place(B2.monument(1), 424, 524, ty, occ=5)
for (x, z) in ((410, 510), (450, 510), (410, 550), (450, 550)): W.set(x, ty + 1, z, S + 'fonarstolb', facing='south')
for (x, z, f) in ((418, 515, 'south'), (440, 515, 'south'), (418, 546, 'north'), (440, 546, 'north')): W.set(x, ty + 1, z, 'doomsday_decoration:parkbenches', facing=f)
place_flat(B2.water_tower(1), 296, 625, h=ty)
# фонари и остановки вдоль улиц
for zc in (450, 530, 610):
    for x in range(286, 580, 18): W.set(x, ty + 1, zc - 6, S + 'fonarstolb', facing='south') if W.occ[zc - 6, x] == 1 else None
for (x, z) in ((480, 437), (360, 517), (500, 617)):
    place_flat(bus_stop(1), x, z - 4, h=ty)

# ------------------------------------------------------------ 5. деревни
def village(x0, x1, zc, yy, sd):
    i = 0
    for x in range(x0, x1 - 15, 19):
        i += 1
        if r.random() < 0.12: continue
        w = izba(sd + i, ruined=r.random() < 0.4)
        if i % 2: place_flat(w, x, zc - 4 - 16, 0, h=yy)
        else: place_flat(w, x, zc + 4, 2, h=yy)
        # огород за домом
        gz0 = zc - 4 - 16 - 12 if i % 2 else zc + 4 + 16 + 1
        crop = r.choice(['wheat', 'potatoes', 'carrots', 'dead'])
        for zz2 in range(gz0, gz0 + 11):
            for xx in range(x + 1, x + 14):
                if 0 <= zz2 < N and W.occ[zz2, xx] == 0:
                    H[zz2, xx] = yy; W.occ[zz2, xx] = 4; W.surf[zz2, xx] = R.id('farmland', moisture=0)
                    if crop == 'dead' or r.random() < 0.25: W.cover[zz2, xx] = R.id('dead_bush') if r.random() < 0.3 else 0
                    elif zz2 % 2: W.cover[zz2, xx] = R.id(crop, age=r.randint(2, 7) if crop != 'wheat' else r.randint(3, 7))
    place_flat(shop(sd + 77), x1 - 2, zc + 5, 2, h=yy)
    place_flat(bus_stop(sd), x0 - 12, zc - 9, h=yy)
    place_flat(transformer(sd), x0 + 4, zc + 26, h=yy)
village(965, 1180, 262, VA[4], 300)
village(175, 390, 1182, VB[4], 500)

# ------------------------------------------------------------ 6. колхоз
fy = FARM[4]
place_flat(B2.barn(1, 40), 770, 900, h=fy); place_flat(B2.barn(2, 34), 770, 925, h=fy)
place_flat(B2.silo(1), 820, 900, h=fy); place_flat(B2.silo(2, 13), 832, 900, h=fy)
place_flat(B2.shed(1), 850, 930, h=fy); place_flat(B2.shed(2, 12), 850, 948, h=fy)
place_flat(shop(901), 880, 900, h=fy)
place_flat(garages(902), 880, 960, h=fy)
place_flat(transformer(903), 905, 935, h=fy)
for x in range(762, 920):
    for z in (888, 1005):
        if W.occ[z, x] == 0 and r.random() < 0.85: W.set(x, fy + 1, z, 'spruce_fence')
for z in range(888, 1006):
    for x in (762, 918):
        if W.occ[z, x] == 0 and r.random() < 0.85: W.set(x, fy + 1, z, 'spruce_fence')
for (fx0, fz0, fx1, fz1, crop) in ((610, 860, 750, 1000, 'wheat'), (870, 1025, 1010, 1080, 'potatoes'), (640, 1020, 800, 1120, 'wheat'), (930, 880, 1010, 1000, 'dead')):
    for zi in range(fz0, fz1):
        for xi in range(fx0, fx1):
            if W.occ[zi, xi] != 0: continue
            W.occ[zi, xi] = 4; W.surf[zi, xi] = R.id('farmland', moisture=0) if crop != 'dead' else R.id('coarse_dirt')
            if crop == 'dead':
                W.cover[zi, xi] = R.id('dead_bush') if r.random() < 0.08 else (R.id('stalflora:dry_grass') if r.random() < 0.3 else 0)
            elif zi % 2 and r.random() > 0.15: W.cover[zi, xi] = R.id(crop, age=r.randint(3, 7))
    for _ in range(12):
        hx, hz = r.randint(fx0, fx1 - 1), r.randint(fz0, fz1 - 1)
        W.set(hx, int(round(H[hz, hx])) + 1, hz, 'hay_block', axis='y'); W.cover[hz, hx] = 0

# ------------------------------------------------------------ 7. НИИ и лаборатория
ny = NII[4]
nm = B2.nii_main(11)
mw, md = W.size_of(nm)
nox, noz = 1110, 1150
W.place(B2.lab(12), nox, noz, ny - 31, occ=0, clear_cover=False)
place_flat(nm, nox, noz, h=ny)
# забор из бетонных плит
x0, z0, x1, z1 = NII[0] + 4, NII[1] + 4, NII[2] - 4, NII[3] - 4
for x in range(x0, x1 + 1):
    for z in (z0, z1):
        if W.occ[z, x] == 1: continue
        for y in (1, 2, 3): W.set(x, ny + y, z, S + 'beton' if r.random() > 0.05 else 'air')
        W.set(x, ny + 4, z, 'iron_bars')
for z in range(z0, z1 + 1):
    for x in (x0, x1):
        if W.occ[z, x] == 1: continue
        for y in (1, 2, 3): W.set(x, ny + y, z, S + 'beton' if r.random() > 0.05 else 'air')
        W.set(x, ny + 4, z, 'iron_bars')
place_flat(transformer(1201), 1075, 1140, h=ny); place_flat(garages(1202), 1180, 1225, h=ny)
place_flat(B2.water_tower(3), 1215, 1135, h=ny); place_flat(B2.shed(3, 24), 1080, 1220, h=ny)
place_flat(bus_stop(1203), 1044, 1150, h=ny)

# ------------------------------------------------------------ 8. река: пирсы и избушка рыбака
for (pz, side) in ((1240, -1), (300, -1)):
    cx = int(rc[pz] - rw[pz]) - 1
    W.place(B2.pier(pz), cx - 1, pz - 1, WL + 1, occ=2, clear_cover=False)
    place_flat(B2.hut(pz), cx - 16, pz + 4)

# ------------------------------------------------------------ 9. лес и поляны
busy = ndimage.maximum_filter(W.occ > 0, size=9)
forest = (fbm(57, 210) > 0.47) & ~busy
glades = []
for _ in range(400):
    gx, gz = r.randint(40, N - 40), r.randint(40, N - 40)
    if forest[gz, gx] and all(math.hypot(gx - a, gz - b) > 90 for a, b, _ in glades):
        glades.append((gx, gz, r.randint(10, 22)))
    if len(glades) >= 18: break
gzz, gxx = np.mgrid[0:N, 0:N]
for (gx, gz, gr) in glades:
    sl = (slice(max(0, gz - gr), gz + gr + 1), slice(max(0, gx - gr), gx + gr + 1))
    m = (gxx[sl] - gx) ** 2 + (gzz[sl] - gz) ** 2 <= gr * gr
    forest[sl][m] = False
for i, (gx, gz, gr) in enumerate(glades):
    k = i % 4
    if k == 0: place_flat(B2.hut(700 + i), gx - 3, gz - 3)
    elif k == 1: W.place(B2.camp(i), gx - 3, gz - 3, W.h(gx, gz), occ=2)
    elif k == 2:
        W.set(gx, W.h(gx, gz) + 1, gz, 'doomsday_decoration:' + r.choice(['blackpickuptruck', 'bluepickuptruck', 'brownpickuptruck']), facing=r.choice(['north', 'east']))
        W.occ[gz, gx] = 2
W.biome[forest] = 1

OFF = {}
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'off.txt')):
    n, v = l.strip().split(':'); a = [int(t) for t in v.strip(',').split(',')]
    OFF[n] = [a[i:i + 3] for i in range(0, len(a), 3)]
treeocc = np.zeros((N, N), bool)
kindn = fbm(91, 160)
def tree(x, z, t):
    cells = OFF[t]
    cols = [(x + c[0], z + c[2]) for c in cells]
    for (a, b) in cols:
        if not (0 <= a < N and 0 <= b < N) or treeocc[b, a] or W.occ[b, a]: return False
    y = W.h(x, z) + 1
    for i, c in enumerate(cells): W.set(x + c[0], y + c[1], z + c[2], 'stalflora:tree_' + t, cell=i, rot=0)
    for (a, b) in cols: treeocc[b, a] = True; W.cover[b, a] = 0; W.cover2[b, a] = 0
    for dz in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if 0 <= z + dz < N and 0 <= x + dx < N: treeocc[z + dz, x + dx] = True
    return True
ntrees = 0
for gz in range(2, N - 2, 5):
    for gx in range(2, N - 2, 5):
        x, z = min(N - 1, gx + r.randint(0, 3)), min(N - 1, gz + r.randint(0, 3))
        if W.occ[z, x] or W.water[z, x]: continue
        f = forest[z, x]
        if not f and r.random() > 0.012: continue
        if f and r.random() > 0.8: continue
        kn = kindn[z, x]
        if r.random() < 0.06: t = r.choice(['dead_1', 'dead_2', 'dead_3'])
        elif r.random() < 0.18: t = r.choice(['bush_1', 'bush_2', 'bush_3'])
        elif kn > 0.55: t = r.choice(['pine_1', 'pine_2', 'spruce_1', 'spruce_2'])
        elif kn < 0.42: t = r.choice(['birch_1', 'birch_2', 'birch_3'])
        else: t = r.choice(['birch_1', 'pine_1', 'spruce_1', 'birch_2', 'pine_2'])
        ntrees += tree(x, z, t)
print('trees', ntrees, 'glades', len(glades))

# ------------------------------------------------------------ 10. трава и растения
G = {k: R.id('stalflora:' + k) for k in ('zone_grass', 'dry_grass', 'weeds', 'sedge', 'fern')}
TGL, TGU = R.id('stalflora:zone_tall_grass', half='lower'), R.id('stalflora:zone_tall_grass', half='upper')
RDL, RDU = R.id('stalflora:reeds', half='lower'), R.id('stalflora:reeds', half='upper')
u = rng.random((N, N))
free = (W.occ == 0) & (W.water == 0) & ~treeocc & (W.cover == 0)
grass = W.surf == R.id('grass_block', snowy='false')
m = free & grass
dens = 0.35 + 0.3 * fbm(33, 60)
cov = np.zeros((N, N), np.int32); cov2 = np.zeros((N, N), np.int32)
fo = forest
cov[m & (u < dens * 0.55)] = G['zone_grass']
cov[m & (u >= dens * 0.55) & (u < dens * 0.7)] = G['dry_grass']
cov[m & (u >= dens * 0.7) & (u < dens * 0.78)] = G['weeds']
tall = m & (u >= dens * 0.78) & (u < dens * 0.9) & ~fo
cov[tall] = TGL; cov2[tall] = TGU
fern = m & fo & (u > 0.86)
cov[fern] = G['fern']
nearw = (d >= wv) & (d < wv + 4)
sed = free & nearw & (u < 0.35); cov[sed] = G['sedge']
rd = free & nearw & (u >= 0.35) & (u < 0.6); cov[rd] = RDL; cov2[rd] = RDU
W.cover[:] = np.where(W.cover == 0, cov, W.cover); W.cover2[:] = np.where(W.cover2 == 0, cov2, W.cover2)
# в посёлках по газонам — немного травы
W.surf[(W.occ == 0) & fo & (u < 0.15) & grass] = R.id('podzol', snowy='false')

def biome_name(cx, cz):
    x, z = min(N - 1, cx * 16 + 8), min(N - 1, cz * 16 + 8)
    b = W.biome[z, x]
    return ['minecraft:plains', 'minecraft:forest', 'minecraft:river'][b]
W.biome_name = biome_name

SPAWN = (430, ty + 1, 560)
if __name__ == '__main__':
    import writer, pickle
    out = sys.argv[1]
    writer.write_world(W, os.path.join(out, 'region'))
    print('states', len(R.states))
    print('SPAWN', SPAWN)
