import numpy as np, os
from PIL import Image
OUT = os.path.expanduser('~/w/inter/res/assets/stalinterior/textures/block')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(3)

def vnoise(n, scale, seed, tile=True):
    """плиткуемый value-noise"""
    r = np.random.default_rng(seed); g = max(2, int(n / scale))
    grid = r.random((g, g))
    c = np.arange(n) * g / n; i = c.astype(int); f = c - i; f = f * f * (3 - 2 * f)
    i1 = (i + 1) % g
    a = grid[i][:, i]; b = grid[i1][:, i]; cc = grid[i][:, i1]; d = grid[i1][:, i1]
    fz = f[:, None]; fx = f[None, :]
    return (a * (1 - fz) + b * fz) * (1 - fx) + (cc * (1 - fz) + d * fz) * fx
def fbm(n, scale, seed, o=4):
    t = 0; a = 1; s = 0
    for k in range(o):
        t = t + vnoise(n, max(1.0, scale / 2 ** k), seed + k * 17) * a; s += a; a *= 0.5
    return t / s
def col(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)
def save(name, img, a=None):
    img = np.clip(img, 0, 255).astype(np.uint8)
    if a is not None: img = np.dstack([img, np.clip(a, 0, 255).astype(np.uint8)])
    Image.fromarray(img).save(f'{OUT}/{name}.png')
N = 64

def grime(img, s, k=0.25):
    g = fbm(N, 24, s); d = fbm(N, 6, s + 5)
    return img * (1 - k * np.clip(g - 0.45, 0, 1)[..., None] * 2) * (0.94 + 0.12 * d[..., None])
def cracks(img, s, n=3, dark=0.45):
    r = np.random.default_rng(s); out = img.copy()
    for _ in range(n):
        x, y = r.uniform(0, N), r.uniform(0, N); a = r.uniform(0, 6.28)
        for t in range(r.integers(10, 30)):
            a += r.normal(0, 0.5); x = (x + np.cos(a)) % N; y = (y + np.sin(a)) % N
            out[int(y), int(x)] *= dark
    return out
def plaster(base, s, rough=0.08):
    n = fbm(N, 10, s); f = fbm(N, 3, s + 9)
    return base * (1 - rough + rough * 2 * n[..., None]) * (0.96 + 0.08 * f[..., None])

# ---------------- крашеные стены (масляная краска, сколы до штукатурки)
def paint(c, s):
    img = plaster(np.ones((N, N, 3)) * col(c), s, 0.05)
    chip = fbm(N, 5, s + 3) > 0.74
    img[chip] = plaster(np.ones((N, N, 3)) * col('#cfc8b8'), s + 1)[chip]
    sheen = fbm(N, 32, s + 7)[..., None]; img *= 0.9 + 0.2 * sheen
    return cracks(grime(img, s), s, 2)
save('paint_green', paint('#4f6b4a', 11)); save('paint_blue', paint('#4d6680', 12))
# двухцветная: низ краска, полоса, верх побелка
def two(c, s):
    top = plaster(np.ones((N, N, 3)) * col('#d9d4c6'), s, 0.07); bot = paint(c, s + 2)
    img = top.copy(); img[30:] = bot[30:]; img[28:30] = col('#2e3a2c') if 'g' in c else col('#2c3440')
    img[24:28] *= (0.85 + 0.15 * fbm(N, 6, s)[24:28, :, None])
    return grime(img, s + 9, 0.3)
save('paint_two_green', two('#4f6b4a', 21)); save('paint_two_blue', two('#4d6680', 22))
# побелка
wb = plaster(np.ones((N, N, 3)) * col('#dcd8cc'), 31, 0.06); save('whitewash', cracks(grime(wb, 31, 0.15), 31, 1, 0.7))
wd = grime(plaster(np.ones((N, N, 3)) * col('#cfc6b2'), 32, 0.08), 32, 0.5)
st = fbm(N, 20, 33); wd *= 1 - 0.3 * np.clip(st - 0.55, 0, 1)[..., None] * 3 * col('#3a2f20')[None, None] / 255 * 2
save('whitewash_dirty', cracks(wd, 32, 4, 0.5))
# облупленная штукатурка (видна дранка/кирпич)
def peel(under, s):
    pl = grime(plaster(np.ones((N, N, 3)) * col('#c8bfae'), s, 0.07), s, 0.3)
    hole = fbm(N, 14, s + 1) > 0.6; edge = (fbm(N, 14, s + 1) > 0.56) & ~hole
    img = pl.copy(); img[hole] = under[hole]; img[edge] *= 0.7
    return cracks(img, s, 3)
yy, xx = np.mgrid[0:N, 0:N]
brick = np.ones((N, N, 3)) * col('#8a4b36'); row = yy // 8; off = (row % 2) * 8
mort = (yy % 8 == 0) | (((xx + off) % 16) == 0)
brick = plaster(brick, 41, 0.15); brick[mort] = col('#9a9286') * (0.8 + 0.2 * fbm(N, 4, 4)[mort][:, None])
lath = np.ones((N, N, 3)) * col('#6d5a40') * (0.75 + 0.3 * (np.sin(yy * 1.2) > 0)[..., None])
save('plaster_peel', peel(lath, 42)); save('plaster_brick', peel(brick, 43))
# бетон с потёками
cn = plaster(np.ones((N, N, 3)) * col('#8b8a84'), 51, 0.14)
drip = np.clip(vnoise(N, 4, 52)[0][None, :] - 0.6, 0, 1) * 2.5 * np.linspace(1, 0.2, N)[:, None]
cn *= (1 - 0.35 * drip)[..., None]; cn[(fbm(N, 3, 53) > 0.78)] *= 0.75   # раковины
save('concrete_stain', cracks(grime(cn, 51, 0.3), 51, 2))
# кафель 4x4 (белый), отбитые плитки
def tiles(s, broken):
    img = np.ones((N, N, 3)) * col('#d8dcd8'); img *= (0.95 + 0.07 * fbm(N, 16, s)[..., None])
    g = (yy % 16 < 1) | (xx % 16 < 1); img[g] = col('#8f8f86')
    r = np.random.default_rng(s)
    for ty in range(4):
        for tx in range(4):
            img[ty * 16 + 1:ty * 16 + 16, tx * 16 + 1:tx * 16 + 16] *= r.uniform(0.92, 1.04)
            if broken and r.random() < 0.25:
                img[ty * 16:ty * 16 + 16, tx * 16:tx * 16 + 16] = plaster(np.ones((N, N, 3)) * col('#9d968a'), s + tx + ty * 4, 0.2)[ty * 16:ty * 16 + 16, tx * 16:tx * 16 + 16]
    return cracks(grime(img, s, 0.35), s, 3 if broken else 1, 0.55)
save('tile_white', tiles(61, False)); save('tile_broken', tiles(62, True))
# обои: выцветший ромб, полоска, рваные
wp = np.ones((N, N, 3)) * col('#b7ab86'); mot = (np.abs(((xx + yy) % 16) - 8) + np.abs(((xx - yy) % 16) - 8)) < 4
wp[mot] = col('#9a8c66'); wp = grime(plaster(wp, 71, 0.04), 71, 0.4)
fade = fbm(N, 30, 72)[..., None]; wp = wp * (0.85 + 0.25 * fade)
save('wallpaper_faded', wp)
ws = np.ones((N, N, 3)) * col('#a9b29a'); ws[(xx % 8) < 2] = col('#8e977c'); ws[(xx % 8) == 4] = col('#c3c7ae')
save('wallpaper_stripe', grime(plaster(ws, 73, 0.04), 73, 0.45))
torn = wp.copy(); hole = fbm(N, 12, 74) > 0.6
under = plaster(np.ones((N, N, 3)) * col('#a7a090'), 75, 0.1); torn[hole] = under[hole]
curl = (fbm(N, 12, 74) > 0.57) & ~hole; torn[curl] = torn[curl] * 1.1 + 15
save('wallpaper_torn', cracks(torn, 74, 2))
# потолок
save('ceiling_whitewash', cracks(grime(plaster(np.ones((N, N, 3)) * col('#d6d2c6'), 81, 0.05), 81, 0.2), 81, 2, 0.7))
cs = grime(plaster(np.ones((N, N, 3)) * col('#cdc7b8'), 82, 0.06), 82, 0.3)
ring = fbm(N, 26, 83); m = (ring > 0.52); cs[m] *= np.array([0.86, 0.8, 0.68]); cs[(ring > 0.52) & (ring < 0.54)] *= 0.8
save('ceiling_stain', cs)

# ---------------- накладки (32 px)
M = 32
def pl_tex():
    img = np.ones((M, M, 3)) * col('#6b4a32'); y = np.arange(M)[:, None]
    img *= (0.9 + 0.2 * vnoise(M, 4, 90)[..., None]); img[(y[:, 0] % 8) < 1] *= 0.7
    return img
save('plinth', pl_tex())
cor = np.ones((M, M, 3)) * col('#d9d5ca'); cor *= (0.92 + 0.1 * vnoise(M, 6, 91)[..., None]); save('cornice', cor)
ou = np.ones((M, M, 3)) * col('#e4e0d4') * (0.95 + 0.06 * vnoise(M, 8, 92)[..., None])
ou[12:16, 10:13] = 40; ou[12:16, 19:22] = 40; ou[0:2] *= 0.8; ou[-2:] *= 0.8; save('outlet', ou)
sw = np.ones((M, M, 3)) * col('#e1ddd0'); sw[8:24, 11:21] = col('#cfcabd'); sw[8:15, 11:21] *= 0.9; save('switch', sw)
pp = np.ones((M, M, 3)) * col('#c9c6bb') * (0.85 + 0.2 * vnoise(M, 6, 93)[..., None]); rust = vnoise(M, 5, 94) > 0.7
pp[rust] = col('#7a4a2a'); save('pipe', pp)
# 8 вариантов пятен/следов (с прозрачностью)
def decal(i):
    s = 200 + i * 7; img = np.zeros((M, M, 3)); a = np.zeros((M, M))
    yy2, xx2 = np.mgrid[0:M, 0:M]
    if i in (0, 1):     # подтёк сырости
        n = fbm(M, 10, s); m = n > 0.55; img[:] = col('#5a4630'); a[m] = (n[m] - 0.55) * 500; a = np.minimum(a, 150)
        edge = (n > 0.55) & (n < 0.58); img[edge] *= 0.7; a[edge] = 190
    elif i == 2:        # трещина
        img[:] = col('#2a2622'); x, y, ang = 16.0, 2.0, 1.57
        for t in range(40):
            ang += np.random.default_rng(s + t).normal(0, 0.45); x += np.cos(ang) * 0.8; y += abs(np.sin(ang)) * 0.8
            if 0 <= int(y) < M and 0 <= int(x) < M: a[int(y), int(x)] = 230
    elif i == 3:        # копоть
        n = fbm(M, 12, s) * np.clip(1 - yy2 / M, 0, 1) ** 0.5; img[:] = col('#1e1c1a'); a = np.clip((n - 0.3) * 400, 0, 170)
    elif i == 4:        # плесень
        n = fbm(M, 4, s); m = n > 0.6; img[:] = col('#2f3a26'); a[m] = 200; img[m & (fbm(M, 2, s + 1) > 0.5)] = col('#3d4a2c')
    elif i == 5:        # отклеившийся кусок обоев
        n = fbm(M, 14, s); m = (n > 0.5) & (yy2 < 20); img[:] = col('#b8ab88') * (0.9 + 0.2 * fbm(M, 4, s + 2)[..., None])
        img[m & (n < 0.54)] *= 0.6; a[m] = 255
    elif i == 6:        # потёртость/царапины
        img[:] = col('#3a342c'); r = np.random.default_rng(s)
        for _ in range(10):
            x0, y0 = r.uniform(4, 28), r.uniform(10, 30); dx = r.uniform(-1, 1)
            for t in range(r.integers(4, 12)):
                xi, yi = int(x0 + dx * t), int(y0 - t * 0.3)
                if 0 <= xi < M and 0 <= yi < M: a[yi, xi] = 120
    else:               # потёк ржавчины
        img[:] = col('#6b3a1e'); x = int(np.random.default_rng(s).uniform(8, 24))
        for y in range(M): w = 1 + int(2 * y / M); a[y, max(0, x - w):x + w] = 170 * (1 - y / M) + 40
    save(f'decal_{i}', img, a)
for i in range(8): decal(i)
img = np.zeros((M, M, 3)); img[:] = col('#5a5f50')
save('finisher_tex', img)
print('textures done', len(os.listdir(OUT)))
