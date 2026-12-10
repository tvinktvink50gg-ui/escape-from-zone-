"""Процедурные «реалистичные» текстуры 128×128 для подземки (бесшовные)."""
import numpy as np, cv2, os, sys
N = 128
rng = np.random.default_rng(11)

def vnoise(cells, seed):
    """периодический шум: белый шум, размытый на торе (без сетки)"""
    w = np.random.default_rng(seed).random((N, N)).astype(np.float32)
    t = np.tile(w, (3, 3)); t = cv2.GaussianBlur(t, (0, 0), N / cells / 2.2)[N:2 * N, N:2 * N]
    return (t - t.min()) / (np.ptp(t) + 1e-6)
def fbm(seed, octs=((4, .5), (8, .25), (16, .15), (32, .07), (64, .03))):
    v = sum(vnoise(c, seed + i) * a for i, (c, a) in enumerate(octs)); return (v - v.min()) / (np.ptp(v) + 1e-6)
def wrapblur(a, k):
    t = np.tile(a, (3, 3)); t = cv2.GaussianBlur(t, (0, 0), k); return t[N:2 * N, N:2 * N]
def col(base, var, n): return np.clip(np.array(base, np.float32)[None, None] + (n[..., None] - .5) * var, 0, 255)

def cracks(img, k, seed, dark=40):
    r = np.random.default_rng(seed)
    for _ in range(k):
        x, y = r.random() * N, r.random() * N; a = r.random() * 6.28
        for _ in range(int(r.integers(15, 60))):
            a += r.normal(0, .5); x = (x + np.cos(a)) % N; y = (y + np.sin(a)) % N
            img[int(y), int(x)] *= (1 - dark / 255 * 1.6)
    return img

def concrete(seed, base=(84, 83, 79), damp=0.0):
    n = fbm(seed); fine = vnoise(64, seed + 9) * .6 + vnoise(128, seed + 8) * .4
    img = col(base, 40, n) + (fine[..., None] - .5) * 26
    st = fbm(seed + 30, ((3, .7), (6, .3))); img *= (1 - np.clip(st - .5, 0, 1)[..., None] * .8)   # пятна
    # вертикальные потёки
    s = np.zeros((N, N), np.float32); r = np.random.default_rng(seed + 3)
    for _ in range(14):
        x = r.integers(N); L = r.integers(20, 120); w = r.integers(1, 3)
        s[:L, x:x + w] += np.linspace(1, 0, L)[:, None] * r.uniform(.3, 1)
    s = wrapblur(s, 1.2); img *= (1 - np.clip(s, 0, 1)[..., None] * .3)
    # поры
    p = r.random((N, N)) < .012; img[p] *= .55
    img[N // 2 - 1:N // 2 + 1, :] *= .82                                                              # шов опалубки
    img = cracks(img, 3, seed + 5)
    if damp:
        g = np.linspace(0, 1, N)[:, None] ** 2.2 * damp; m = fbm(seed + 40)[..., None]
        green = np.array([34, 40, 28], np.float32)
        img = img * (1 - g[..., None] * (.3 + .5 * m)) + green * g[..., None] * (.3 + .5 * m)
    return img

def floor(seed):
    img = concrete(seed, (62, 61, 58)) * .95
    wet = fbm(seed + 50, ((3, .6), (8, .4))); m = np.clip((wet - .5) * 3, 0, 1)[..., None]
    img = img * (1 - m * .35) + np.array([30, 32, 30], np.float32) * m * .35
    r = np.random.default_rng(seed); g = r.random((N, N)) < .02; img[g] = img[g] * .6 + 40
    return img

def rust(seed, base=(74, 50, 36)):
    n = fbm(seed); img = col(base, 44, n)
    dk = fbm(seed + 7, ((6, .6), (24, .4))); img *= (1 - np.clip(dk - .45, 0, 1)[..., None] * .9)
    paint = fbm(seed + 13, ((8, .5), (20, .5))) > .7                                                  # остатки серой краски
    img[paint] = img[paint] * .45 + np.array([70, 72, 68]) * .55
    r = np.random.default_rng(seed); img[r.random((N, N)) < .03] *= .5
    for x in (0, 1, N - 2, N - 1): img[:, x] *= .55                                                   # фланцы
    for y in (6, N - 7):
        for x in range(8, N, 24):
            cv2.circle(img, (x, y), 3, (40, 30, 24), -1); cv2.circle(img, (x - 1, y - 1), 1, (120, 90, 60), -1)
    return img

def brick(seed):
    img = np.zeros((N, N, 3), np.float32); r = np.random.default_rng(seed)
    bh, bw = 16, 32
    for row in range(N // bh):
        off = (row % 2) * bw // 2
        for c in range(-1, N // bw + 1):
            x0 = c * bw + off; tone = np.array([70, 44, 36]) * r.uniform(.7, 1.05)
            for x in range(x0, x0 + bw): img[row * bh:(row + 1) * bh, x % N] = tone
    n = fbm(seed); img = img * (.75 + .5 * n[..., None])
    for row in range(N // bh):
        img[row * bh:row * bh + 2] = img[row * bh:row * bh + 2] * .3 + 40
        off = (row % 2) * bw // 2
        for c in range(N // bw + 1): x = (c * bw + off) % N; img[row * bh:(row + 1) * bh, x:x + 2] = img[row * bh:(row + 1) * bh, x:x + 2] * .3 + 40
    g = np.linspace(.2, 1, N)[:, None] ** 2; m = fbm(seed + 3)[..., None]
    img = img * (1 - g[..., None] * .5 * m) + np.array([40, 48, 30]) * g[..., None] * .5 * m
    return cracks(img, 4, seed + 1)

def pipe(seed):
    img = rust(seed, (66, 58, 50)); y = np.linspace(-1, 1, N)[:, None]
    return img * (0.55 + 0.45 * np.sqrt(np.clip(1 - y ** 2, 0, 1)))[..., None]

def cable(seed):
    n = fbm(seed); img = col((26, 26, 28), 18, n)
    for y in range(0, N, 8): img[y:y + 1] *= .6
    return img

def lamp():
    img = np.full((N, N, 3), 60, np.float32)
    cv2.rectangle(img, (16, 30), (112, 98), (235, 230, 200), -1)
    for x in range(16, 113, 16): img[26:102, x:x + 3] = (45, 45, 45)
    img[28:32, 14:114] = (45, 45, 45); img[96:100, 14:114] = (45, 45, 45)
    return img

def bullets(img, seed, k=9):
    r = np.random.default_rng(seed); img = img.copy()
    cx, cy = r.integers(20, 108, 2)
    for _ in range(k):
        x, y = int(cx + r.normal(0, 18)) % N, int(cy + r.normal(0, 18)) % N; rr = r.uniform(3, 5.5)
        cv2.circle(img, (x, y), int(rr + 3), tuple(float(c) for c in (img[y, x] * 1.08)), -1, cv2.LINE_AA)   # сколотый край
        cv2.circle(img, (x, y), int(rr), (24, 23, 22), -1, cv2.LINE_AA)
        cv2.circle(img, (x + 1, y + 1), max(1, int(rr / 2)), (12, 12, 12), -1, cv2.LINE_AA)
        for _ in range(4):                                                                              # трещинки от удара
            a = r.random() * 6.28; L = r.uniform(4, 10)
            cv2.line(img, (x, y), (int(x + np.cos(a) * (rr + L)), int(y + np.sin(a) * (rr + L))), tuple(float(c) for c in img[y, x] * 0 + 40), 1, cv2.LINE_AA)
    return img
def scratches(img, seed, k=7):
    r = np.random.default_rng(seed); img = img.copy()
    for _ in range(k):
        x, y = r.integers(0, N, 2); a = r.uniform(-.6, .6) + (r.random() < .5) * 1.57; L = r.uniform(8, 30)
        p2 = (int(x + np.cos(a) * L), int(y + np.sin(a) * L))
        cv2.line(img, (int(x), int(y)), p2, tuple(float(c) for c in img[y, x] * 1.18), 1, cv2.LINE_AA)
        cv2.line(img, (int(x) + 1, int(y) + 1), (p2[0] + 1, p2[1] + 1), tuple(float(c) for c in img[y, x] * .6), 1, cv2.LINE_AA)
    return img
def chipped(img, seed):
    r = np.random.default_rng(seed); img = img.copy()
    m = np.zeros((N, N), np.float32); cx, cy = r.integers(24, 104, 2)
    pts = np.array([[cx + r.normal(0, 26), cy + r.normal(0, 18)] for _ in range(14)], np.int32)
    cv2.fillPoly(m, [cv2.convexHull(pts)], 1.0); m = cv2.GaussianBlur(m, (0, 0), 1.2)
    rough = fbm(seed + 77)[..., None]
    inner = cv2.erode(m, np.ones((5, 5), np.uint8))
    img = img * (1 - m[..., None]) + (img * .55 + rough * 30) * m[..., None]
    img = img * (1 - inner[..., None] * .35)
    edge = np.clip(m - inner, 0, 1)[..., None]; img = img + edge * 22
    for k in range(2):                                                                                 # оголённая арматура
        y = int(cy - 6 + k * 10)
        x0, x1 = int(pts[:, 0].min()) + 4, int(pts[:, 0].max()) - 4
        if x1 > x0:
            Lr = np.zeros((N, N), np.float32); cv2.line(Lr, (x0, y), (x1, y), 1.0, 2, cv2.LINE_AA); Lr *= inner
            img = img * (1 - Lr[..., None]) + np.array([62, 40, 28], np.float32) * Lr[..., None]
    return img

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
T = {'concrete': concrete(1), 'concrete_2': concrete(2, (74, 74, 72)), 'concrete_damp': concrete(3, damp=1.0),
     'floor': floor(4), 'rib': rust(5), 'brick': brick(6), 'pipe': pipe(7), 'cable': cable(8), 'lamp': lamp()}
for b in ('concrete', 'concrete_2', 'concrete_damp', 'floor'):
    T[b + '_v1'] = bullets(T[b], 101 + len(b)); T[b + '_v2'] = scratches(T[b], 202 + len(b)); T[b + '_v3'] = chipped(T[b], 303 + len(b))
for k, v in T.items(): cv2.imwrite(os.path.join(OUT, k + '.png'), np.clip(v, 0, 255).astype(np.uint8)[..., ::-1])
# превью: каждая текстура 2×2 повтора
row = [np.clip(v, 0, 255).astype(np.uint8) for k, v in T.items() if k.startswith('concrete') or k.startswith('floor')]
cv2.imwrite('/tmp/tex_preview.png', np.concatenate(row, 1)[..., ::-1])
print('ok', list(T))
