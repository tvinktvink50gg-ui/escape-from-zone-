"""Текстуры домов Зоны 128×128: побелка с осыпью, дранка, кирпич, обои, шифер, ржавая жесть, половицы, потолок, окна, мусор."""
import numpy as np, cv2, os, sys
N = 128; OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
def vn(cells, seed):
    w = np.random.default_rng(seed).random((N, N)).astype(np.float32)
    t = cv2.GaussianBlur(np.tile(w, (3, 3)), (0, 0), N / cells / 2.2)[N:2 * N, N:2 * N]
    return (t - t.min()) / (np.ptp(t) + 1e-6)
def fbm(seed, octs=((3, .45), (6, .25), (12, .15), (24, .1), (64, .05))):
    v = sum(vn(c, seed + i) * a for i, (c, a) in enumerate(octs)); return (v - v.min()) / (np.ptp(v) + 1e-6)
def col(c, n, var): return np.clip(np.array(c, np.float32)[None, None] * (1 + (n[..., None] - .5) * var), 0, 255)
def mix(a, b, m): m = np.clip(m, 0, 1)[..., None]; return a * (1 - m) + b * m
def save(name, img, alpha=None):
    img = np.clip(img, 0, 255).astype(np.uint8)
    if alpha is not None: img = np.dstack([img, np.clip(alpha, 0, 255).astype(np.uint8)])
    cv2.imwrite(f'{OUT}/{name}.png', cv2.cvtColor(img, cv2.COLOR_RGBA2BGRA if alpha is not None else cv2.COLOR_RGB2BGR))
def cracks(img, k, seed, depth=.8):
    r = np.random.default_rng(seed)
    for _ in range(k):
        x, y = r.random() * N, r.random() * N; a = r.random() * 6.28
        for _ in range(int(r.integers(20, 70))):
            a += r.normal(0, .45); x = (x + np.cos(a)) % N; y = (y + np.sin(a)) % N; img[int(y), int(x)] *= depth
    return img
def streaks(img, seed, n=16, amt=.25, col_=(90, 80, 60)):
    r = np.random.default_rng(seed); s = np.zeros((N, N), np.float32)
    for _ in range(n):
        x = r.integers(N); L = r.integers(20, 128); w = r.integers(1, 3); s[:L, x:x + w] += np.linspace(.2, 1, L)[:, None] * r.uniform(.3, 1)
    s = cv2.GaussianBlur(s, (0, 0), 1.3); return mix(img, np.array(col_, np.float32), s * amt)
def grime_bottom(img, seed, amt=.35):
    g = np.linspace(0, 1, N)[:, None] ** 3 * (0.6 + 0.4 * fbm(seed)); return mix(img, np.array([80, 72, 58], np.float32), g * amt)
# ---------- подложки
def lath(seed):                                            # дранка: косые планки с глиной
    yy, xx = np.mgrid[0:N, 0:N]; d = ((xx + yy) % 16) < 11; n = fbm(seed)
    wood = col((118, 92, 62), n, .5); clay = col((128, 112, 88), fbm(seed + 1), .4)
    img = np.where(d[..., None], wood, clay * .7); return img
def bricks(seed):
    n = fbm(seed); img = col((128, 66, 46), n, .45); r = np.random.default_rng(seed)
    for row in range(0, N, 8):
        img[row:row + 1] = (150, 140, 125); off = 8 if (row // 8) % 2 else 0
        for x in range(off, N + 16, 16): img[row:row + 8, x % N:(x % N) + 1] = (150, 140, 125)
        for x in range(off, N, 16): img[row + 1:row + 8, x + 1:x + 16] *= r.uniform(.8, 1.15)
    return img
def clay(seed): return col((150, 138, 112), fbm(seed), .35)
# ---------- побелка снаружи
def plaster(seed, under, amt):
    n = fbm(seed); img = col((214, 211, 198), n, .12); img = mix(img, img * .82, vn(20, seed + 2) * .5)
    img = streaks(img, seed + 3, 14, .22); img = grime_bottom(img, seed + 4, .4)
    peel = fbm(seed + 5, ((2, .5), (5, .3), (14, .2))); m = (peel > 1 - amt).astype(np.float32)
    edge = cv2.dilate(m, np.ones((3, 3), np.uint8)) - m                       # край осыпи — тень
    img = mix(img, under, m); img = mix(img, img * .55, edge * .8)
    return cracks(img, 5, seed + 6)
save('plaster_white', plaster(1, clay(11), .08))
save('plaster_peel', plaster(2, lath(12), .42))
save('plaster_brick', plaster(3, bricks(13), .38))
# ---------- внутри
def wallpaper(seed, base, patt):
    n = fbm(seed); img = col(base, n, .14); yy, xx = np.mgrid[0:N, 0:N]
    if patt == 'stripe':
        img = mix(img, img * .82, ((xx % 16) < 5).astype(np.float32) * .7)
        for y in range(8, N, 16):
            for x in range(10, N, 16): cv2.circle(img, (x, y), 2, tuple(float(c) * .75 for c in base), -1, cv2.LINE_AA)
    else:
        for y in range(0, N, 21):
            for x in range(0, N, 21):
                cx, cy = (x + (10 if (y // 21) % 2 else 0)) % N, y + 6
                for a in range(5):
                    ang = a * 1.256; cv2.ellipse(img, (cx + int(4 * np.cos(ang)), cy + int(4 * np.sin(ang))), (3, 2), np.degrees(ang), 0, 360, (150, 92, 80), -1, cv2.LINE_AA)
                cv2.circle(img, (cx, cy), 2, (180, 150, 70), -1, cv2.LINE_AA)
    img = mix(img, img * .9 + np.array([20, 15, 0]), fbm(seed + 1) * .6)                   # выгорание
    stain = (fbm(seed + 2, ((2, .6), (6, .4))) > .74).astype(np.float32)
    img = mix(img, img * .65 + np.array([40, 30, 10]), cv2.GaussianBlur(stain, (0, 0), 3) * .8)  # подтёки
    img = streaks(img, seed + 3, 10, .3, (100, 85, 55)); img = grime_bottom(img, seed + 4, .35)
    tear = (fbm(seed + 5, ((3, .5), (8, .5))) > .8).astype(np.float32)                         # оборванные куски — серая штукатурка
    img = mix(img, col((170, 165, 152), fbm(seed + 6), .3), tear)
    img = mix(img, img * .6, cv2.dilate(tear, np.ones((3, 3), np.uint8)) - tear)
    return cracks(img, 3, seed + 7, .7)
save('paper1', wallpaper(21, (122, 146, 118), 'stripe'))
save('paper2', wallpaper(22, (196, 178, 140), 'flower'))
w = col((196, 206, 210), fbm(23), .12); w = streaks(w, 24, 12, .2); w = grime_bottom(w, 25, .3)
peel = (fbm(26, ((3, .6), (9, .4))) > .82).astype(np.float32); w = mix(w, clay(27), peel); w = mix(w, w * .6, cv2.dilate(peel, np.ones((3, 3), np.uint8)) - peel)
save('white_in', cracks(w, 4, 28))
def boards(seed, base=(118, 104, 86), vertical=True):
    n = fbm(seed); img = col(base, n, .35); r = np.random.default_rng(seed); yy, xx = np.mgrid[0:N, 0:N]
    for k in range(0, N, 16):
        img[:, k:k + 16] *= r.uniform(.82, 1.12); img[:, k:k + 1] *= .45
        g = np.sin((yy[:, k:k + 16] + fbm(seed + k)[:, k:k + 16] * 30) * .7) * .06; img[:, k:k + 16] *= (1 + g[..., None])
        for _ in range(2):                                    # гвозди
            y = int(r.integers(4, N - 4)); img[y:y + 2, k + 7:k + 9] = (60, 50, 42)
    img = cracks(img, 6, seed + 3, .6)
    return img if vertical else np.transpose(img, (1, 0, 2))
save('boards', boards(31))
# пол: крашеные половицы, вытертые до дерева
fl = boards(32, (104, 62, 42), False); wear = fbm(33, ((2, .5), (5, .3), (12, .2)))
save('floor', mix(fl, col((138, 112, 82), fbm(34), .3), np.clip((wear - .55) / .25, 0, 1) * .8))
# потолок: побелка, ржавые подтёки, осыпь до дранки
c = col((206, 204, 194), fbm(41), .1); st = fbm(42, ((2, .6), (5, .4)))
for t in (.62, .7, .78): c = mix(c, c * .8 + np.array([30, 18, 0]), ((st > t) & (st < t + .015)).astype(np.float32))
c = mix(c, c * .85 + np.array([25, 15, 0]), np.clip((st - .62) / .2, 0, 1) * .5)
pl = (fbm(43, ((3, .5), (8, .5))) > .8).astype(np.float32); c = mix(c, lath(44), pl); c = mix(c, c * .55, cv2.dilate(pl, np.ones((3, 3), np.uint8)) - pl)
save('ceiling', cracks(c, 6, 45))
# ---------- крыша
yy, xx = np.mgrid[0:N, 0:N]; wave = np.sin(xx / N * 2 * np.pi * 8)          # 8 волн на блок, вдоль ската
def slate(seed):
    img = col((150, 152, 146), fbm(seed), .2) * (1 + wave[..., None] * .13)
    img = mix(img, np.array([92, 100, 70], np.float32), np.clip((fbm(seed + 1) - .6) / .2, 0, 1) * .6)   # мох
    r = np.random.default_rng(seed)
    for _ in range(40):                                                                                   # лишайник
        x, y = r.integers(N), r.integers(N); cv2.circle(img, (int(x), int(y)), int(r.integers(1, 4)), (196, 168, 80) if r.random() < .5 else (170, 176, 150), -1, cv2.LINE_AA)
    img = streaks(img, seed + 2, 22, .35, (70, 70, 64)); return cracks(img, 4, seed + 3, .5)
save('slate', slate(51))
under = col((60, 58, 54), fbm(52), .3)
for y in range(0, N, 32): under[y:y + 10] = col((112, 92, 66), fbm(53), .3)[y:y + 10]                     # обрешётка
save('slate_under', under)
tin = col((128, 130, 128), fbm(54), .18) * (1 + wave[..., None] * .18)
rust = fbm(55, ((2, .4), (5, .3), (14, .3))); tin = mix(tin, col((138, 72, 36), fbm(56), .5), np.clip((rust - .4) / .3, 0, 1))
save('tin', streaks(tin, 57, 18, .3, (90, 50, 25)))
# ---------- окна
fr = col((200, 198, 186), fbm(61), .12); fr = mix(fr, col((110, 100, 84), fbm(62), .4), (fbm(63, ((4, .5), (10, .5))) > .6).astype(np.float32))
save('frame', cracks(fr, 4, 64))
g = col((150, 170, 160), fbm(65), .3); ga = 120 + fbm(66) * 80
save('glass', g, ga)
r = np.random.default_rng(67); gb = np.zeros((N, N), np.float32)
for _ in range(9):                                                         # осколки у краёв рамы
    cx, cy = [int(v) for v in r.choice([0, N], 2)]; cx = int(r.integers(0, N)) if r.random() < .5 else cx
    pts = np.int32([[cx, cy], [cx + r.integers(-40, 40), cy + r.integers(-40, 40)], [cx + r.integers(-40, 40), cy + r.integers(-40, 40)]])
    cv2.fillConvexPoly(gb, np.clip(pts, 0, N - 1), 255)
save('glass_broken', g * .9, gb)
# ---------- мусор на полу
def debris(seed, kind):
    r = np.random.default_rng(seed); img = np.zeros((N, N, 3), np.float32); a = np.zeros((N, N), np.float32)
    for _ in range(70 if kind == 'plaster' else 26):
        x, y = int(r.integers(N)), int(r.integers(N))
        if kind == 'plaster':
            s = int(r.integers(2, 9)); pts = np.int32([[x + r.integers(-s, s), y + r.integers(-s, s)] for _ in range(5)])
            c = (205, 202, 190) if r.random() < .6 else (150, 136, 110)
            cv2.fillConvexPoly(img, cv2.convexHull(pts), c); cv2.fillConvexPoly(a, cv2.convexHull(pts), 255)
        else:
            w, h = int(r.integers(10, 26)), int(r.integers(8, 20)); ang = r.uniform(0, 180)
            box = np.int32(cv2.boxPoints(((x, y), (w, h), ang)))
            t = r.uniform(.75, 1.0); c = (205 * t, 196 * t, 168 * t)
            cv2.fillConvexPoly(img, box, c); cv2.fillConvexPoly(a, box, 255)
            for k in range(3): cv2.line(img, tuple(box[0] + (k + 1) * (box[1] - box[0]) // 4), tuple(box[3] + (k + 1) * (box[2] - box[3]) // 4), (120, 115, 105), 1)
    dust = (fbm(seed + 1) > .55).astype(np.float32) * (vn(64, seed + 2) > .5)
    img = np.where((a > 0)[..., None], img * (0.75 + 0.35 * fbm(seed + 3))[..., None], np.array([120, 110, 92], np.float32)); a = np.maximum(a, dust * 255)
    return img, a
save('debris_plaster', *debris(71, 'plaster')); save('debris_paper', *debris(72, 'paper'))
# ---------- новые материалы: крашеные доски, жёлтая штукатурка, кирпич, синие обои, крашеная панель, цветные рамы, красная жесть
def painted_boards(seed, paint):
    b = boards(seed, (112, 104, 92))                                         # серое дерево под краской
    p = col(paint, fbm(seed + 1), .12) * (1 + (b / b.mean() - 1) * .35)
    peel = np.clip((fbm(seed + 2, ((3, .4), (8, .35), (20, .25))) - .58) / .12, 0, 1)
    img = mix(p, b, peel); img = mix(img, img * .6, (cv2.dilate((peel > .5).astype(np.float32), np.ones((3, 3), np.uint8)) - (peel > .5)) * .6)
    img = streaks(img, seed + 3, 12, .25); return grime_bottom(img, seed + 4, .35)
save('boards_blue', painted_boards(81, (92, 130, 168)))
save('boards_green', painted_boards(82, (96, 140, 100)))
save('plaster_yellow', plaster(83, clay(84), .1) * np.array([1.0, .93, .68]))
def brick_face(seed, base, mortar):
    n = fbm(seed); img = col(base, n, .35); r = np.random.default_rng(seed)
    for row in range(0, N, 8):
        img[row:row + 1] = mortar; off = 8 if (row // 8) % 2 else 0
        for x in range(off, N + 16, 16): img[row:row + 8, x % N:(x % N) + 1] = mortar
        for x in range(off, N, 16): img[row + 1:row + 8, x + 1:x + 16] *= r.uniform(.82, 1.12)
    img = streaks(img, seed + 1, 10, .25, (60, 55, 50)); return cracks(grime_bottom(img, seed + 2, .45), 3, seed + 3)
save('brick_red', brick_face(85, (138, 70, 50), (120, 112, 100)))
save('brick_silicate', brick_face(86, (200, 198, 188), (150, 148, 140)))
save('paper3', wallpaper(87, (118, 140, 176), 'stripe'))
pi = col((206, 210, 206), fbm(88), .1); low = col((88, 128, 104), fbm(89), .14); yy = np.arange(N)[:, None]
pi = np.where((yy > N * .3)[..., None], low, pi); pi[int(N * .3) - 2:int(N * .3) + 1] = (60, 80, 66)
pi = streaks(pi, 90, 8, .2); pi = grime_bottom(pi, 91, .3)
pe = (fbm(92, ((3, .6), (9, .4))) > .8).astype(np.float32); pi = mix(pi, clay(93), pe)
save('paint_in', cracks(pi, 3, 94))
for nm, c in (('frame_blue', (90, 128, 170)), ('frame_green', (92, 138, 98))):
    f = col(c, fbm(95), .15); f = mix(f, col((110, 100, 84), fbm(96), .4), (fbm(97, ((4, .5), (10, .5))) > .62).astype(np.float32)); save(nm, f)
tr = col((150, 62, 46), fbm(98), .18) * (1 + wave[..., None] * .16)
tr = mix(tr, col((120, 66, 36), fbm(99), .5), np.clip((fbm(100, ((2, .4), (5, .3), (14, .3))) - .5) / .3, 0, 1))
save('tin_red', streaks(tr, 101, 16, .3, (80, 40, 25)))
save('dark', np.zeros((16, 16, 3), np.float32) + (14, 12, 10))                       # темнота подпола
print('tex ok')
