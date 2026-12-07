"""Карта 1800×1800, ЭТАП 1: рельеф, река, дороги, мосты/брод, леса, поля, резерв площадок под объекты.
Запуск:  python3 gen1.py <папка_мира>   (мир должен быть закрыт)
Участок: регионы r.-2..1 × r.-2..1 (мир X/Z -1024..1023); детальная зона -900..899, вокруг — переход к обычной генерации.
"""
import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import World, R, N, OFF, CORE0, CORE1, FLAT, fbm, noise2, L
from scipy import ndimage

W = World(18); r = W.r; H = W.H
rng = np.random.default_rng(18)
W.OFFC = OFF // 16
S = 'sbm:'
ZZ, XX = np.mgrid[0:N, 0:N]
WX, WZ = XX + OFF, ZZ + OFF                      # мировые координаты клеток

def bid(name, **p): return R.id(name, **p)
GRASS = bid('grass_block', snowy='false'); DIRT = bid('dirt'); CDIRT = bid('coarse_dirt'); PODZOL = bid('podzol', snowy='false')
GRAV = bid('gravel'); SAND = bid('sand'); CLAY = bid('clay'); MUD = bid('mud'); STONE = bid('stone')
ANDE = bid('andesite'); TUFF = bid('tuff'); COBM = bid('mossy_cobblestone'); PATH = bid('dirt_path'); ROOTED = bid('rooted_dirt')

# =========================================================== 1. РЕЛЬЕФ
Y0 = 62                                   # обычный мир: уровень моря 63
base = Y0 + 6 + (fbm(18, 420) - 0.5) * 26 + (fbm(31, 120, 3) - 0.5) * 9 + (fbm(47, 34, 2) - 0.5) * 2.2
# гряда на северо-востоке: скалы и крутые склоны
ridge_m = np.clip(1 - np.hypot((WX - 680) / 330.0, (WZ + 650) / 300.0), 0, 1) ** 0.8
ridged = 1 - np.abs(fbm(77, 160) * 2 - 1)
base += ridge_m * (14 + 30 * ridged)
# холмы на западе
base += np.clip(1 - np.hypot((WX + 700) / 260.0, (WZ + 100) / 220.0), 0, 1) * 10 * fbm(91, 90)
H[:] = base.astype(np.float32)

# --- овраги на юге: две извилистые промоины с крутыми стенками
def ravine(pts, width, depth):
    P = spline(pts, 1.0)
    for (x, z) in P:
        lx, lz = int(x), int(z)
        rr = int(width * 1.8) + 2
        z0, z1, x0, x1 = max(0, lz - rr), min(N, lz + rr + 1), max(0, lx - rr), min(N, lx + rr + 1)
        d = np.hypot(XX[z0:z1, x0:x1] + 0.5 - x, ZZ[z0:z1, x0:x1] + 0.5 - z)
        w = width * (0.8 + 0.4 * noise2(int(x) % 97, 9, 1)[0, 0])
        prof = np.clip(1 - (d / (w * 1.6)) ** 2.6, 0, 1)          # крутые стенки, плоское дно
        cut = depth * prof
        H[z0:z1, x0:x1] = np.minimum(H[z0:z1, x0:x1], H[z0:z1, x0:x1] - cut * (H[z0:z1, x0:x1] > -40))
        W.occ[z0:z1, x0:x1][prof > 0.85] = 7                         # дно оврага

def spline(pts, step=1.0):
    pts = np.array([(L(a), L(b)) for a, b in pts], float); out = []
    P = np.vstack([pts[0], pts, pts[-1]])
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        n = max(2, int(np.linalg.norm(p2 - p1) / step))
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-2]); return np.array(out)

ravine([(-260, 700), (-180, 760), (-90, 790), (10, 840), (90, 880)], 9, 13)
ravine([(120, 760), (200, 800), (260, 860), (300, 905)], 7, 10)

# --- резерв площадок под объекты следующих этапов (выравниваются мягко)
def flatten(x0, z0, x1, z1, y, margin=30, occ=5):
    x0, z0, x1, z1 = L(x0), L(z0), L(x1), L(z1)
    X0, Z0, X1, Z1 = max(0, x0 - margin), max(0, z0 - margin), min(N - 1, x1 + margin), min(N - 1, z1 + margin)
    zz, xx = ZZ[Z0:Z1 + 1, X0:X1 + 1], XX[Z0:Z1 + 1, X0:X1 + 1]
    dx = np.maximum(0, np.maximum(x0 - xx, xx - x1)); dz = np.maximum(0, np.maximum(z0 - zz, zz - z1))
    t = np.clip(1 - np.hypot(dx, dz) / max(1, margin), 0, 1); t = t * t * (3 - 2 * t)
    H[Z0:Z1 + 1, X0:X1 + 1] = H[Z0:Z1 + 1, X0:X1 + 1] * (1 - t) + y * t
    W.occ[z0:z1 + 1, x0:x1 + 1] = occ
SITES = {   # мировые прямоугольники (x0,z0,x1,z1,высота)
    'nii':      (-320, -730, -20, -480, 9),
    'village':  (-780, 330, -380, 610, 5),
    'factory':  (570, 300, 890, 630, 4),
    'milcamp':  (600, -330, 770, -180, 12),
    'forestcamp': (-730, -530, -600, -400, 8),
    'rescamp':  (60, 610, 210, 700, 6),
}
for k, (x0, z0, x1, z1, y) in SITES.items(): flatten(x0, z0, x1, z1, y + Y0, margin=34)

# =========================================================== 2. РЕКА (с севера на юг, восточнее центра)
zl = np.arange(N); zw = zl + OFF
rc = L(390) + 70 * np.sin(zw / 230.0) + 28 * np.sin(zw / 71.0 + 1.1) + 10 * np.sin(zw / 23.0)    # центр, локально
rw = 8.5 + 3.5 * np.sin(zw / 140.0 + 0.4) + 1.5 * np.sin(zw / 37.0)                            # полуширина
WL = Y0 - 2
d = np.abs(XX - rc[:, None]); wv = rw[:, None]
valley = np.clip((d - wv) / 40.0, 0, 1); valley = valley * valley * (3 - 2 * valley)
H[:] = np.where(d < wv + 40, (WL + 1.6) * (1 - valley) + np.maximum(H, WL + 1.6) * valley, H)
# крутой берег там, где река подрезает склон
steep = (fbm(12, 80) > 0.6) & (d < wv + 6) & (d >= wv)
H[steep] = np.maximum(H[steep], WL + 3 + 2 * fbm(13, 20)[steep])
inriver = d < wv
depth = 0.6 + 4.6 * (1 - (d / wv) ** 2) * (0.7 + 0.5 * fbm(14, 60))
H[:] = np.where(inriver, WL - depth, H)
# отмели и песчаные косы
bar = inriver & (fbm(15, 26) > 0.72) & (d < wv * 0.7)
H[bar] = WL + 0.3 + (fbm(16, 8)[bar] > 0.6)
W.water[inriver & ~bar] = WL; W.water[inriver & bar & (H < WL + 1)] = WL
W.occ[inriver] = 3
W.biome[d < wv + 8] = 2
bed = rng.random((N, N))
W.surf[inriver] = np.where(bed[inriver] < 0.45, GRAV, np.where(bed[inriver] < 0.75, SAND, np.where(bed[inriver] < 0.9, CLAY, MUD)))
W.sub[inriver] = GRAV
shore = (d >= wv) & (d < wv + 3.5)
W.surf[shore] = np.where(bed[shore] < 0.45, SAND, np.where(bed[shore] < 0.7, GRAV, np.where(bed[shore] < 0.85, MUD, GRASS)))
W.surf[bar] = np.where(bed[bar] < 0.6, SAND, GRAV)

# =========================================================== 3. КРАЙ УЧАСТКА: спуск к плоскому миру
edge = np.minimum(np.minimum(XX - CORE0, CORE1 - 1 - XX), np.minimum(ZZ - CORE0, CORE1 - 1 - ZZ))
out = edge < 0
t = np.clip(-edge / 118.0, 0, 1); t = t * t * (3 - 2 * t)
EDGE_Y = Y0 + 5                           # к краю участка — к высоте обычных равнин вокруг
H[:] = np.where(out, H * (1 - t) + EDGE_Y * t + (fbm(61, 30) - 0.5) * 6 * (1 - t) * t * 4, H)
W.water[out & (t > 0.15)] = -999

# =========================================================== 4. ДОРОГИ
ASF = [bid(S + 'asfalt_1'), bid(S + 'asfalt_2')]
WCARP, GCARP = bid('white_carpet'), bid('light_gray_carpet')
DECK, PARAP = bid(S + 'beton'), bid('andesite_wall', up='true', north='none', south='none', east='none', west='none')
ROADS = []

def near_water(x, z): return 0 <= int(z) < N and abs(x - rc[int(z)]) < rw[int(z)] + 4

def road(pts, kind, width, lamps=False, bridge=True):
    P = spline(pts)
    P = P[(P[:, 0] >= 2) & (P[:, 0] < N - 2) & (P[:, 1] >= 2) & (P[:, 1] < N - 2)]
    hs = np.array([H[int(z), int(x)] for x, z in P])
    k = 41 if kind == 'asphalt' else 21
    hs = np.convolve(np.pad(hs, k, mode='edge'), np.ones(k) / k, mode='same')[k:-k]
    wet = np.array([near_water(x, z) for x, z in P])
    if wet.any() and bridge and kind == 'asphalt':                 # мост: насыпь и пролёт над водой
        idx = np.nonzero(wet)[0]; c0, c1 = idx.min(), idx.max()
        deck = WL + 6
        for i in range(len(P)):
            dd = 0 if c0 <= i <= c1 else min(abs(i - c0), abs(i - c1))
            hs[i] = max(hs[i], deck - dd * 0.12)
    hw = width / 2.0; sh = 7
    seg = np.hypot(np.diff(P[:, 0]), np.diff(P[:, 1])); along = np.concatenate([[0], np.cumsum(seg)])
    lastlamp = -999
    for i, ((x, z), hy) in enumerate(zip(P, hs)):
        tx, tz = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); tl = math.hypot(tx, tz) or 1; tx, tz = tx / tl, tz / tl
        nx, nz = -tz, tx
        x0, x1 = int(x - hw - sh), int(x + hw + sh) + 1; z0, z1 = int(z - hw - sh), int(z + hw + sh) + 1
        over = wet[i] and kind == 'asphalt'
        for zi in range(max(0, z0), min(N, z1)):
            for xi in range(max(0, x0), min(N, x1)):
                px, pz = xi + 0.5 - x, zi + 0.5 - z
                dd = math.hypot(px, pz); lat = px * nx + pz * nz
                yy = int(round(hy))
                if dd <= hw:
                    if over and W.occ[zi, xi] == 3:                   # пролёт моста над водой
                        W.setb(xi, yy, zi, ASF[(xi * 7 + zi) % 3 == 0]); W.setb(xi, yy - 1, zi, DECK)
                        W.occ[zi, xi] = 6
                        continue
                    if W.occ[zi, xi] == 3 and kind == 'dirt':          # брод: каменистое мелководье
                        H[zi, xi] = WL - 1; W.surf[zi, xi] = GRAV; W.water[zi, xi] = WL; continue
                    if W.occ[zi, xi] in (3, 6): continue
                    H[zi, xi] = hy; W.occ[zi, xi] = 1; W.cover[zi, xi] = 0; W.cover2[zi, xi] = 0; W.sub[zi, xi] = GRAV
                    if kind == 'asphalt':
                        if abs(lat) > hw - 1.0: W.surf[zi, xi] = GRAV if r.random() < 0.8 else CDIRT      # обочина
                        else: W.surf[zi, xi] = ASF[r.random() < 0.3] if r.random() > 0.015 else GRAV
                    else:
                        a = abs(lat)
                        if a < 0.6: W.surf[zi, xi] = GRASS; W.cover[zi, xi] = R.id('stalflora:zone_grass') if r.random() < 0.5 else 0   # травяная полоса между колеями
                        elif a < 1.9: W.surf[zi, xi] = PATH if r.random() > 0.1 else (MUD if r.random() < 0.5 else GRAV)            # колеи
                        else: W.surf[zi, xi] = CDIRT if r.random() > 0.25 else GRAV
                elif dd <= hw + sh and W.occ[zi, xi] in (0, 7):
                    tt = 1 - (dd - hw) / sh; tt = tt * tt * (3 - 2 * tt)
                    H[zi, xi] = H[zi, xi] * (1 - tt) + hy * tt
                    if kind == 'asphalt' and dd <= hw + 1.2 and r.random() < 0.5: W.surf[zi, xi] = CDIRT
        # разметка: прерывистая осевая (3 через 3) и сплошные края
        if kind == 'asphalt':
            yy = int(round(hy)) + 1
            if int(along[i]) % 6 < 3:
                W.setb(int(x), yy, int(z), WCARP)
            for side in (-1, 1):
                ex, ez = int(x + nx * (hw - 1.6) * side), int(z + nz * (hw - 1.6) * side)
                if r.random() > 0.08: W.setb(ex, yy, ez, GCARP)
            if over:                                                   # парапеты моста
                for side in (-1, 1):
                    ex, ez = int(round(x + nx * (hw + 0.4) * side)), int(round(z + nz * (hw + 0.4) * side))
                    W.setb(ex, yy - 1, ez, DECK); W.setb(ex, yy, ez, PARAP)
                if int(along[i]) % 9 == 0:                              # опоры до дна
                    for side in (-1, 0, 1):
                        ex, ez = int(x + nx * hw * 0.7 * side), int(z + nz * hw * 0.7 * side)
                        if 0 <= ex < N and 0 <= ez < N:
                            for y in range(int(H[ez, ex]), yy - 2): W.set(ex, y, ez, 'stone_bricks')
            if lamps and along[i] - lastlamp > 38 and not over:
                side = 1 if (len(ROADS) + int(along[i] / 38)) % 2 else -1
                ex, ez = int(round(x + nx * (hw + 1.5) * side)), int(round(z + nz * (hw + 1.5) * side))
                if 0 <= ex < N and 0 <= ez < N:
                    face = ['north', 'east', 'south', 'west'][int(((math.degrees(math.atan2(-nx * side, nz * side)) + 45) % 360) // 90)]
                    W.set(ex, int(round(H[ez, ex])) + 1, ez, S + 'fonarstolb', facing=face); W.occ[ez, ex] = 2
                    lastlamp = along[i]
    ROADS.append((P, kind, width, hs))
    return P

# трасса запад—восток через мост
HWY = road([(-1000, 120), (-760, 85), (-560, 70), (-300, 110), (-60, 60), (180, 55), (330, 70), (430, 60), (600, 25), (820, -10), (1000, -40)], 'asphalt', 11, lamps=True)
# на север к НИИ
road([(-60, 60), (-80, -120), (-150, -300), (-170, -470)], 'asphalt', 9, lamps=True)
# на юго-восток к заводу (логистический подъезд)
road([(600, 25), (690, 150), (700, 230), (700, 300)], 'asphalt', 9, lamps=True)
# просёлки
road([(-560, 70), (-530, 200), (-590, 300), (-580, 340)], 'dirt', 5)                    # к деревне
road([(-420, 520), (-250, 580), (-60, 600), (70, 640)], 'dirt', 5)                    # деревня -> исследовательский лагерь
road([(210, 650), (300, 650), (380, 620), (470, 580), (570, 520)], 'dirt', 5)         # брод через реку -> задние ворота завода
road([(-110, -230), (-330, -300), (-520, -400), (-600, -460)], 'dirt', 4)             # лесная дорога к лагерю
road([(520, 40), (600, -80), (650, -180)], 'dirt', 5)                                 # к военному лагерю
road([(-170, -470), (40, -560), (250, -600), (330, -610)], 'dirt', 4)                 # тропа к пешеходному мосту
road([(450, -620), (560, -560), (640, -330)], 'dirt', 4)
# съезды с асфальта на грунт: гравийный «карман»
for (x, z) in ((-560, 70), (520, 40), (-110, -230)):
    lx, lz = L(x), L(z)
    for dz in range(-4, 5):
        for dx in range(-4, 5):
            if W.occ[lz + dz, lx + dx] == 1 and r.random() < 0.6 and W.surf[lz + dz, lx + dx] not in ASF: W.surf[lz + dz, lx + dx] = GRAV

# пешеходный деревянный мост через реку (на севере)
zb = L(-615); cx = rc[zb]; y = WL + 2
for xi in range(int(cx - rw[zb] - 4), int(cx + rw[zb] + 5)):
    for dz in (-1, 0, 1):
        W.set(xi, y, zb + dz, 'spruce_planks')
    W.set(xi, y + 1, zb - 2, 'spruce_fence', east='true', west='true'); W.set(xi, y + 1, zb + 2, 'spruce_fence', east='true', west='true')
    W.set(xi, y, zb - 2, 'spruce_planks'); W.set(xi, y, zb + 2, 'spruce_planks')
    if xi % 5 == 0:
        for dz in (-2, 2):
            for yy in range(int(H[zb + dz, xi]), y): W.set(xi, yy, zb + dz, 'spruce_log', axis='y')
    W.occ[zb - 2:zb + 3, xi] = np.where(W.occ[zb - 2:zb + 3, xi] == 3, 6, 2)

# =========================================================== 5. ПОВЕРХНОСТЬ: склоны, скалы
gy, gx = np.gradient(H)
slope = np.hypot(gx, gy)
free = W.occ == 0
rock = free & (slope > 1.25)
W.surf[rock] = np.where(fbm(71, 12)[rock] > 0.5, STONE, np.where(bed[rock] < 0.5, ANDE, TUFF)); W.sub[rock] = STONE
scree = free & (slope > 0.75) & (slope <= 1.25)
W.surf[scree] = np.where(bed[scree] < 0.35, GRAV, np.where(bed[scree] < 0.7, CDIRT, GRASS))
rav = W.occ == 7
W.surf[rav] = np.where(bed[rav] < 0.4, GRAV, np.where(bed[rav] < 0.7, MUD, CDIRT)); W.occ[rav] = 0
# ручей по дну оврагов
W.water[rav & (bed < 0.12)] = -999

# =========================================================== 6. ПОЛЯ у деревни
FIELDS = [(-900, 160, -620, 320, 'wheat'), (-600, 120, -420, 300, 'potatoes'), (-360, 360, -220, 520, 'carrots'),
          (-900, 640, -700, 760, 'beetroots'), (-680, 640, -420, 760, 'fallow'), (-360, 160, -200, 300, 'wheat')]
for (fx0, fz0, fx1, fz1, crop) in FIELDS:
    x0, z0, x1, z1 = L(fx0), L(fz0), L(fx1), L(fz1)
    fy = float(np.median(H[z0:z1, x0:x1]))
    sub = H[z0:z1, x0:x1]; H[z0:z1, x0:x1] = sub * 0.4 + fy * 0.6           # поле чуть выровнено
    for zi in range(z0, z1):
        for xi in range(x0, x1):
            if W.occ[zi, xi] != 0: continue
            if (xi - x0) % 47 in (0, 1) or (zi - z0) % 61 in (0, 1):          # межи-тропинки
                W.surf[zi, xi] = PATH; W.occ[zi, xi] = 4; continue
            W.occ[zi, xi] = 4
            if crop == 'fallow':
                W.surf[zi, xi] = CDIRT if r.random() < 0.6 else GRASS
                W.cover[zi, xi] = R.id('stalflora:dry_grass') if r.random() < 0.35 else (R.id('stalflora:weeds') if r.random() < 0.1 else 0)
            else:
                W.surf[zi, xi] = bid('farmland', moisture=7 if zi % 9 == 0 else 3)
                if zi % 9 == 0: W.surf[zi, xi] = bid('farmland', moisture=0); W.cover[zi, xi] = 0; continue      # борозда
                if r.random() > 0.06: W.cover[zi, xi] = bid(crop, age=r.choice([5, 6, 7, 7]) if crop == 'wheat' else r.choice([4, 5, 6, 7]) if crop != 'beetroots' else r.choice([2, 3]))
    # стога и рулоны сена, изгородь вдоль края поля
    for _ in range(14):
        hx, hz = r.randint(x0 + 3, x1 - 4), r.randint(z0 + 3, z1 - 4)
        if W.occ[hz, hx] != 4: continue
        y0 = W.h(hx, hz)
        for (a, b, c) in ((0, 1, 0), (1, 1, 0), (0, 1, 1), (1, 1, 1), (0, 2, 0), (1, 2, 1)):
            if r.random() < 0.9: W.set(hx + a, y0 + b, hz + c, 'hay_block', axis='y')
            W.cover[hz + c, hx + a] = 0
    for xi in range(x0 - 1, x1 + 1):
        for zi in (z0 - 1, z1):
            if 0 <= zi < N and W.occ[zi, xi] == 0 and r.random() < 0.88 and (xi - x0) % 40 != 20:
                W.set(xi, W.h(xi, zi) + 1, zi, 'spruce_fence', east='true', west='true'); W.cover[zi, xi] = 0
    for zi in range(z0 - 1, z1 + 1):
        for xi in (x0 - 1, x1):
            if 0 <= xi < N and W.occ[zi, xi] == 0 and r.random() < 0.88:
                W.set(xi, W.h(xi, zi) + 1, zi, 'spruce_fence', north='true', south='true'); W.cover[zi, xi] = 0

# =========================================================== 7. ЛЕСА
busy = ndimage.maximum_filter((W.occ > 0) & (W.occ != 7), size=7)
fn = fbm(57, 230)
forest = (fn > 0.5) & ~busy & (edge > -60)
forest |= (WX < -400) & (WZ < -150) & (fn > 0.36) & ~busy & (edge > -60)         # большой лес на северо-западе
forest |= (ridge_m > 0.25) & ~busy & (slope < 1.6) & (edge > -60)                  # ельник на гряде
forest |= (np.abs(XX - rc[:, None]) < rw[:, None] + 45) & (fbm(58, 90) > 0.45) & ~busy & (W.occ == 0)   # прибрежные рощи
forest &= W.water < -900
# поляны
glades = []
for _ in range(900):
    gx_, gz_ = r.randint(CORE0 + 40, CORE1 - 40), r.randint(CORE0 + 40, CORE1 - 40)
    if forest[gz_, gx_] and all(math.hypot(gx_ - a, gz_ - b) > 80 for a, b, _ in glades): glades.append((gx_, gz_, r.randint(9, 24)))
    if len(glades) >= 34: break
for (gx_, gz_, gr) in glades:
    sl = (slice(gz_ - gr, gz_ + gr + 1), slice(gx_ - gr, gx_ + gr + 1))
    m = (XX[sl] - gx_) ** 2 + (ZZ[sl] - gz_) ** 2 <= gr * gr * (0.8 + 0.4 * rng.random(XX[sl].shape))
    forest[sl][m] = False
W.biome[forest] = 1
W.biome[forest & (ridge_m > 0.25)] = 3
W.surf[forest & (W.surf == GRASS) & (bed < 0.25)] = PODZOL
W.surf[forest & (W.surf == GRASS) & (bed > 0.93)] = ROOTED

OFFS = {}
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'off.txt')):
    n, v = l.strip().split(':'); a = [int(t) for t in v.strip(',').split(',')]
    OFFS[n] = [a[i:i + 3] for i in range(0, len(a), 3)]
treeocc = np.zeros((N, N), bool)
def tree(x, z, t):
    cells = OFFS[t]
    for c in cells:
        a, b = x + c[0], z + c[2]
        if not (0 <= a < N and 0 <= b < N) or treeocc[b, a] or (W.occ[b, a] not in (0,)) or W.water[b, a] > -900: return False
    y = W.h(x, z) + 1
    for i, c in enumerate(cells): W.set(x + c[0], y + c[1], z + c[2], 'stalflora:tree_' + t, cell=i, rot=0)
    for c in cells: treeocc[z + c[2], x + c[0]] = True; W.cover[z + c[2], x + c[0]] = 0; W.cover2[z + c[2], x + c[0]] = 0
    treeocc[max(0, z - 1):z + 2, max(0, x - 1):x + 2] = True
    return True

kindn = fbm(91, 170); nt = 0
for gz_ in range(CORE0 - 40, CORE1 + 40, 4):
    for gx_ in range(CORE0 - 40, CORE1 + 40, 4):
        x, z = gx_ + r.randint(0, 3), gz_ + r.randint(0, 3)
        if not (2 < x < N - 3 and 2 < z < N - 3) or W.occ[z, x] or W.water[z, x] > -900: continue
        f = forest[z, x]
        if not f and r.random() > 0.01: continue
        if f and r.random() > (0.62 if W.biome[z, x] != 3 else 0.72): continue
        kn = kindn[z, x]; u = r.random()
        if u < 0.05: t = r.choice(['dead_1', 'dead_2', 'dead_3'])
        elif u < 0.2: t = r.choice(['bush_1', 'bush_2', 'bush_3'])
        elif u < 0.235: t = r.choice(['log_1', 'log_2'])                   # валежник
        elif u < 0.26: t = r.choice(['stump_1', 'stump_2'])
        elif W.biome[z, x] == 3 or kn > 0.56: t = r.choice(['spruce_1', 'spruce_2', 'pine_1', 'pine_2'])
        elif kn < 0.42 or W.biome[z, x] == 2: t = r.choice(['birch_1', 'birch_2', 'birch_3'])
        else: t = r.choice(['birch_1', 'pine_1', 'spruce_1', 'birch_2', 'pine_2', 'birch_3'])
        nt += tree(x, z, t)
# валуны в лесу и на склонах
nb = 0
for _ in range(2600):
    x, z = r.randint(CORE0, CORE1 - 1), r.randint(CORE0, CORE1 - 1)
    if W.occ[z, x] or treeocc[z, x] or W.water[z, x] > -900: continue
    if not (forest[z, x] or slope[z, x] > 0.6 or r.random() < 0.15): continue
    y0 = W.h(x, z); sz = r.choice([1, 1, 2, 2, 3])
    mat = r.choice(['cobblestone', 'mossy_cobblestone', 'andesite', 'stone', 'tuff'])
    for dx in range(-sz + 1, sz):
        for dz in range(-sz + 1, sz):
            hh = sz - abs(dx) - abs(dz) + (1 if r.random() < 0.3 else 0)
            for yy in range(0, max(0, hh)):
                if 0 <= x + dx < N and 0 <= z + dz < N:
                    W.set(x + dx, y0 + yy, z + dz, mat if r.random() > 0.2 else 'mossy_cobblestone'); W.cover[z + dz, x + dx] = 0; treeocc[z + dz, x + dx] = True
    nb += 1
print('trees', nt, 'boulders', nb, 'glades', len(glades), flush=True)

# =========================================================== 8. ТРАВА И ПРИБРЕЖНАЯ РАСТИТЕЛЬНОСТЬ
G = {k: R.id('stalflora:' + k) for k in ('zone_grass', 'dry_grass', 'weeds', 'sedge', 'fern')}
TGL, TGU = R.id('stalflora:zone_tall_grass', half='lower'), R.id('stalflora:zone_tall_grass', half='upper')
RDL, RDU = R.id('stalflora:reeds', half='lower'), R.id('stalflora:reeds', half='upper')
u = rng.random((N, N))
freec = (W.occ == 0) & (W.water < -900) & ~treeocc & (W.cover == 0) & (W.surf != STONE) & (W.surf != ANDE) & (W.surf != TUFF)
m = freec & ((W.surf == GRASS) | (W.surf == PODZOL) | (W.surf == CDIRT))
dens = 0.38 + 0.32 * fbm(33, 60)
cov = np.zeros((N, N), np.int32); cov2 = np.zeros((N, N), np.int32)
cov[m & (u < dens * 0.5)] = G['zone_grass']
cov[m & (u >= dens * 0.5) & (u < dens * 0.68)] = G['dry_grass']
cov[m & (u >= dens * 0.68) & (u < dens * 0.77)] = G['weeds']
tall = m & (u >= dens * 0.77) & (u < dens * 0.9) & ~forest
cov[tall] = TGL; cov2[tall] = TGU
cov[m & forest & (u > 0.82)] = G['fern']
nearw = (d >= wv) & (d < wv + 5) & freec
cov[nearw & (u < 0.3)] = G['sedge']
rd = nearw & (u >= 0.3) & (u < 0.62); cov[rd] = RDL; cov2[rd] = RDU
# камыш на мелководье у берега
shallow = inriver & ~bar & (d > wv - 2.2) & (H >= WL - 1.5) & (u < 0.35)
W.cover[:] = np.where(W.cover == 0, cov, W.cover); W.cover2[:] = np.where(W.cover2 == 0, cov2, W.cover2)
# кувшинки на тихой воде у берегов
for (zi, xi) in zip(*np.nonzero(inriver & ~bar & (d > wv - 3) & (u > 0.985))): W.set(int(xi), WL + 1, int(zi), 'lily_pad')
for (zi, xi) in zip(*np.nonzero(shallow & (u < 0.12))):
    W.set(int(xi), int(H[zi, xi]) + 1, int(zi), 'seagrass')

# =========================================================== 9. БИОМЫ И ТОЧКА ПОЯВЛЕНИЯ
BIOMES = ['minecraft:plains', 'minecraft:forest', 'minecraft:river', 'minecraft:taiga', 'minecraft:meadow']
def biome_name(cx, cz):
    b = W.biome[min(N - 1, cz * 16 + 8), min(N - 1, cx * 16 + 8)]
    return BIOMES[b]
W.biome_name = biome_name

# точка появления: обочина трассы у перекрёстка на НИИ
SPAWN = (-40, None, 75)
sx, sz = L(SPAWN[0]), L(SPAWN[2]); SPAWN = (SPAWN[0], int(round(H[sz, sx])) + 1, SPAWN[2])
print('SPAWN', SPAWN, flush=True)

if __name__ == '__main__':
    import writer
    outw = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == 'preview':
        import preview; preview.render(W, outw); sys.exit()
    writer.write_world(W, os.path.join(outw, 'region'), os.path.join(outw, 'entities'), os.path.join(outw, 'poi'))
    open(os.path.join(outw, 'spawn.txt'), 'w').write('%d %d %d' % SPAWN)
    print('states', len(R.states))
