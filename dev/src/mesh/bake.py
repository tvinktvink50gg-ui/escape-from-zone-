"""Упаковка развёртки в атлас и запекание реалистичной текстуры."""
import numpy as np
from scipy.spatial import cKDTree

ATLAS = 1024
PAD = 3

# ------------------------------------------------------------------ шум
class VNoise:
    def __init__(self, seed):
        r = np.random.default_rng(seed)
        self.perm = r.permutation(4096); self.val = r.random(4096)

    def _h(self, ix, iy, iz):
        return self.val[(self.perm[(self.perm[(ix * 7919) & 4095] + iy * 31) & 4095] + iz * 131) & 4095]

    def __call__(self, P):
        P = np.asarray(P, float)
        i = np.floor(P).astype(int); f = P - i
        f = f * f * (3 - 2 * f)
        out = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                    out = out + w * self._h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
        return out

    def fbm(self, P, oct=4):
        s, a, tot = 0, 1, 0
        for o in range(oct):
            s = s + a * self(P * (2 ** o) + o * 17.3); tot += a; a *= 0.5
        return s / tot

N1, N2, N3, N4 = VNoise(1), VNoise(2), VNoise(3), VNoise(4)

def hexc(h):
    if not isinstance(h, str): return np.array(h, float)
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])

# ------------------------------------------------------------------ упаковка
def pack(prims):
    isl = []
    for pi, p in enumerate(prims):
        for ii, (w, h) in enumerate(p.islands): isl.append((pi, ii, w, h))
    area = sum(w * h for _, _, w, h in isl)
    dens = np.sqrt(0.62 * ATLAS * ATLAS / area)
    while True:
        place = {}; x = y = rowh = 0; ok = True
        for pi, ii, w, h in sorted(isl, key=lambda t: -t[3]):
            W, H = int(np.ceil(w * dens)) + 2 * PAD, int(np.ceil(h * dens)) + 2 * PAD
            if x + W > ATLAS: x = 0; y += rowh; rowh = 0
            if y + H > ATLAS: ok = False; break
            place[(pi, ii)] = (x + PAD, y + PAD); x += W; rowh = max(rowh, H)
        if ok: return place, dens
        dens *= 0.95

# ------------------------------------------------------------------ запекание
def bake(prims, pal):
    place, dens = pack(prims)
    H = W = ATLAS
    tex = np.zeros((H, W, 4)); tex[..., :3] = 0.25
    # буфер атрибутов по текселям
    pos = np.zeros((H, W, 3)); nrm = np.zeros((H, W, 3)); uvl = np.zeros((H, W, 2))
    pid = np.full((H, W), -1, int); iid = np.full((H, W), -1, int)
    for pi, p in enumerate(prims):
        # итоговые UV вершин (в долях атласа)
        uv = np.zeros((len(p.V), 2))
        for vi in range(len(p.V)):
            ox, oy = place[(pi, p.I[vi])]
            uv[vi] = (ox + p.UV[vi, 0] * dens, oy + p.UV[vi, 1] * dens)
        p.atlas_uv = uv / ATLAS
        for q in p.Q:
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                a, b, c = tri
                if a == b or b == c or a == c: continue
                xs, ys = uv[[a, b, c], 0], uv[[a, b, c], 1]
                x0, x1 = int(np.floor(xs.min())) - 1, int(np.ceil(xs.max())) + 1
                y0, y1 = int(np.floor(ys.min())) - 1, int(np.ceil(ys.max())) + 1
                x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(W - 1, x1), min(H - 1, y1)
                den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
                if abs(den) < 1e-9: continue
                X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
                w0 = ((ys[1] - ys[2]) * (X - xs[2]) + (xs[2] - xs[1]) * (Y - ys[2])) / den
                w1 = ((ys[2] - ys[0]) * (X - xs[2]) + (xs[0] - xs[2]) * (Y - ys[2])) / den
                w2 = 1 - w0 - w1
                m = (w0 >= -0.6 / dens) & (w1 >= -0.6 / dens) & (w2 >= -0.6 / dens)   # с запасом по краю
                w0c, w1c, w2c = np.clip(w0, 0, 1), np.clip(w1, 0, 1), np.clip(w2, 0, 1)
                s = w0c + w1c + w2c; w0c /= s; w1c /= s; w2c /= s
                sl = (slice(y0, y1 + 1), slice(x0, x1 + 1))
                for arr, src in ((pos, p.V), (nrm, p.N), (uvl, p.UV)):
                    val = w0c[..., None] * src[a] + w1c[..., None] * src[b] + w2c[..., None] * src[c]
                    arr[sl][m] = val[m]
                pid[sl][m] = pi; iid[sl][m] = p.I[a]
    filled = pid >= 0
    P = pos[filled]; Nn = nrm[filled]; Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9)
    UVl = uvl[filled]; PI = pid[filled]; II = iid[filled]
    # --- затенение в щелях по облаку точек поверхности
    cloud = P[::7]
    tree = cKDTree(cloud)
    occ = np.zeros(len(P))
    sub = np.arange(0, len(P), 3)
    for d in (0.35, 0.8, 1.6):
        cnt = tree.query_ball_point(P[sub] + Nn[sub] * d, d * 0.85, return_length=True)
        occ[sub] += np.clip(cnt / (40.0 * d * d + 6), 0, 1)
    # заполняем пропуски
    if len(sub) < len(P):
        t2 = cKDTree(P[sub]); _, j = t2.query(P, k=1); occ = occ[sub][j]
    ao = 1 - 0.55 * np.clip(occ / 2.2, 0, 1)
    col = np.zeros((len(P), 3)); alpha = np.ones(len(P))
    # размеры острова и расстояние до края (для фасок, швов, заклёпок)
    IW = np.zeros(len(P)); IH = np.zeros(len(P)); R = np.zeros(len(P))
    mats = np.empty(len(P), dtype=object)
    for pi, p in enumerate(prims):
        m = PI == pi
        if not m.any(): continue
        isz = np.array(p.islands)
        IW[m] = isz[II[m], 0]; IH[m] = isz[II[m], 1]; R[m] = p.r; mats[m] = p.mat
    du = np.minimum(UVl[:, 0], IW - UVl[:, 0]); dv = np.minimum(UVl[:, 1], IH - UVl[:, 1])
    dedge = np.minimum(du, dv)
    for mat in set(mats):
        m = mats == mat
        col[m], alpha[m] = shade(mat, pal, P[m], Nn[m], UVl[m], IW[m], IH[m], dedge[m], du[m], dv[m], R[m])
    col *= np.where(np.isin(mats, ['glow', 'glass']), 1, ao)[:, None]
    tex[filled, :3] = np.clip(col, 0, 1); tex[filled, 3] = alpha
    # расширяем края островов (чтобы не было швов при фильтрации)
    tex = dilate(tex, filled, 4)
    return (tex * 255).astype(np.uint8), dens

def dilate(tex, mask, n):
    t = tex.copy(); m = mask.copy()
    for _ in range(n):
        acc = np.zeros_like(t); cnt = np.zeros(m.shape)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sm = np.roll(m, (dy, dx), (0, 1)); st = np.roll(t, (dy, dx), (0, 1))
            acc += st * sm[..., None]; cnt += sm
        new = (~m) & (cnt > 0)
        t[new] = acc[new] / cnt[new][:, None]; m |= new
    return t

# ------------------------------------------------------------------ материалы
def scratches(UV, IW, IH, seed, density=1.0):
    """Тонкие царапины: отрезки в пространстве острова."""
    out = np.zeros(len(UV))
    key = np.floor(UV / 1.6).astype(int)
    h = (key[:, 0] * 73856093 ^ key[:, 1] * 19349663 ^ seed * 83492791) & 0xFFFF
    ang = (h % 360) * np.pi / 180
    cx = (key[:, 0] + ((h >> 4) % 100) / 100) * 1.6; cy = (key[:, 1] + ((h >> 8) % 100) / 100) * 1.6
    dx, dy = UV[:, 0] - cx, UV[:, 1] - cy
    along = dx * np.cos(ang) + dy * np.sin(ang); across = -dx * np.sin(ang) + dy * np.cos(ang)
    ln = 0.4 + ((h >> 3) % 7) * 0.15
    hit = (np.abs(across) < 0.045) & (np.abs(along) < ln) & ((h % 10) < 4 * density)
    out[hit] = 1 - np.abs(along[hit]) / ln[hit]
    return out

def shade(mat, pal, P, N, UV, IW, IH, dedge, du, dv, R):
    n = len(P); alpha = np.ones(n)
    base = hexc(pal['camo'][0] if mat == 'camo' else pal.get(mat, pal.get('metal')))
    big = (IW > 2.2) & (IH > 2.2)
    f1 = N1.fbm(P * 0.7); f2 = N2.fbm(P * 1.3); f3 = N3.fbm(P * 4.0, 3); f4 = N4.fbm(P * [0.6, 2.2, 0.6] * 3, 3)
    down = np.clip(-N[:, 1], 0, 1); up = np.clip(N[:, 1], 0, 1)
    if mat in ('metal', 'metal2', 'dark', 'hazard', 'bolt', 'servo', 'brass', 'filter', 'helmet', 'plate'):
        c = base * (0.9 + 0.22 * f1)[:, None]
        if mat == 'hazard':   # жёлто-чёрные полосы
            stripe = ((UV[:, 0] + UV[:, 1]) / 0.55).astype(int) % 2 == 0
            c = np.where(stripe[:, None], hexc('#b8902c') * (0.85 + 0.2 * f2)[:, None], hexc('#1c1c1a'))
        bevel = dedge < np.clip(R * 1.05, 0.12, 0.32)
        # стёртая краска на фасках и сколы до грунта/металла
        chip = (f2 + bevel * 0.25 + 0.1 * f3) > 0.9
        wear = bevel & (f3 > 0.5)
        steel = hexc('#8a877d') * (0.85 + 0.3 * f3)[:, None]
        primer = hexc('#5a4a3a') * (0.9 + 0.2 * f3)[:, None]
        c = np.where(wear[:, None], c * 0.4 + steel * 0.6, c)
        c = np.where(chip[:, None], np.where((f3 > 0.55)[:, None], steel, primer), c)
        # швы плит: тёмная канавка по краю плоской части и светлая кромка
        seam = (R < 0.7) & big & (np.abs(dedge - R * 1.05 - 0.05) < 0.05)
        c = np.where(seam[:, None], c * 0.45, c)
        # заклёпки в углах больших граней
        for cx, cy in ((0.55, 0.55), (0.55, -0.55), (-0.55, 0.55), (-0.55, -0.55)):
            rx = np.where(cx > 0, UV[:, 0] - (R + cx), (IW + cx - R) - UV[:, 0])
            ry = np.where(cy > 0, UV[:, 1] - (R + cy), (IH + cy - R) - UV[:, 1])
            d = np.hypot(rx, ry)
            flat = R < 0.7
            rv = flat & big & (IW > 3) & (IH > 3) & (d < 0.24)
            light = np.clip(0.5 - (rx + ry) * 2.2, 0, 1)
            c = np.where(rv[:, None], hexc('#6e6c64') * (0.6 + 0.6 * light)[:, None], c)
            ring = flat & big & (IW > 3) & (IH > 3) & (d >= 0.24) & (d < 0.32)
            c = np.where(ring[:, None], c * 0.5, c)
        # царапины
        sc = scratches(UV, IW, IH, hash(mat) & 255)
        c = c + (sc * 0.35)[:, None] * (steel - c * 0.6)
        # ржавчина: пятна и подтёки вниз
        rust_m = np.clip((N1.fbm(P * 0.9 + 40) - 0.64) * 3 + bevel * 0.12 + down * 0.15, 0, 1)
        streak = np.clip((f4 - 0.66) * 4, 0, 1) * np.clip(1 - up, 0, 1)
        rust = np.clip(rust_m + streak * 0.6, 0, 1)
        rc = hexc('#5c3a1e') * (0.7 + 0.5 * f3)[:, None]
        c = c * (1 - rust[:, None] * 0.6) + rc * rust[:, None] * 0.6
        # грязь снизу и пыль сверху
        c *= (1 - 0.22 * np.clip(f1 - 0.35, 0, 1) - 0.12 * down)[:, None]
        c = c + (up * np.clip(f2 - 0.5, 0, 1) * 0.15)[:, None] * hexc('#8a8270')
    elif mat == 'camo':
        cols = [hexc(c) for c in pal['camo']]
        kind = pal.get('camo_kind', 'blob')
        Q = P
        if kind == 'digital': Q = np.floor(P / 0.45) * 0.45                       # пиксели
        if kind == 'flora': Q = P * np.array([1.0, 0.18, 1.0])                     # вытянутые вертикальные полосы
        a = N1.fbm(Q * 0.38 + 3, 3); bb = N2.fbm(Q * 0.55 + 11, 3); cc = N3.fbm(Q * 0.9 + 21, 2)
        if kind == 'flora': a = N1.fbm(Q * [0.9, 0.38, 0.9] + 3, 3)
        if kind == 'berezka':                                                      # мелкие «листики» по светлому
            a = N1.fbm(P * 0.3 + 3, 3) * 0.6 + N4(P * 2.2) * 0.4; bb = N2.fbm(P * 1.4 + 11, 2); cc = N3.fbm(P * 1.8 + 21, 2)
        c = np.tile(cols[0], (n, 1))
        c = np.where((a > 0.52)[:, None], cols[1], c)
        c = np.where((bb > 0.58)[:, None], cols[2], c)
        c = np.where((cc > (0.72 if kind == 'berezka' else 0.66))[:, None], cols[3], c)
        weave = (np.sin(UV[:, 0] * 2 * np.pi / 0.16) * np.sin(UV[:, 1] * 2 * np.pi / 0.16)) * 0.05
        c = c * (0.9 + 0.15 * f3 + weave)[:, None]
        stitch = (dedge > 0.18) & (dedge < 0.24) & (((UV[:, 0] + UV[:, 1]) / 0.2).astype(int) % 2 == 0)
        c = np.where(stitch[:, None], c * 0.7, c)
        c *= (1 - 0.25 * np.clip(f2 - 0.45, 0, 1) - 0.18 * down)[:, None]
        c = c + (up * np.clip(f2 - 0.55, 0, 1) * 0.15)[:, None] * hexc('#7a7058')
    elif mat in ('fabric', 'strap', 'mask', 'knit', 'white', 'wool', 'tape', 'red', 'scarf'):
        weave = (np.sin(UV[:, 0] * 2 * np.pi / 0.18) * np.sin(UV[:, 1] * 2 * np.pi / 0.18)) * 0.06
        c = base * (0.88 + 0.25 * f1 + weave)[:, None]
        stitch = (dedge > 0.2) & (dedge < 0.26) & (((UV[:, 0] + UV[:, 1]) / 0.2).astype(int) % 2 == 0)
        c = np.where(stitch[:, None], c * 1.35, c)
        c *= (1 - 0.25 * np.clip(f2 - 0.45, 0, 1) - 0.15 * down)[:, None]
    elif mat == 'cloak':
        # цельная мешковина маскхалата: пятна трёх тонов, волокна, плетение, пыль сверху
        cA, cB, cC = hexc(pal.get('shag', '#6b6a47')), hexc(pal.get('shag2', '#5c5d3e')), hexc(pal.get('shag3', '#4c4f35'))
        m1 = N1.fbm(P * 0.45 + 9, 3); m2 = N2.fbm(P * 0.8 + 3, 3)
        c = np.where((m1 > 0.55)[:, None], cA, cB)
        c = np.where((m2 > 0.62)[:, None], cC, c)
        fib = (N3.fbm(P * [2.4, 0.5, 2.4], 3) - 0.5) * 0.22 + (N4(P * [8.0, 1.2, 8.0]) - 0.5) * 0.1
        weave = (np.sin(UV[:, 0] * 2 * np.pi / 0.2) * np.sin(UV[:, 1] * 2 * np.pi / 0.2)) * 0.04
        c = c * (0.88 + 0.18 * f1 + fib + weave)[:, None]
        c *= (1 - 0.18 * np.clip(f2 - 0.5, 0, 1) - 0.25 * down)[:, None]
        c = c + (up * np.clip(f2 - 0.5, 0, 1) * 0.14)[:, None] * hexc('#8a8262')
    elif mat.startswith('shag') or mat.startswith('leaf'):
        # мешковина маскхалата: волокна вдоль полосы, бахрома и тень под верхним слоем
        fib = (N3.fbm(P * [2.2, 0.25, 2.2], 3) - 0.5) * 0.3 + (N4(P * [7.0, 0.5, 7.0]) - 0.5) * 0.12
        weave = (np.sin(UV[:, 0] * 2 * np.pi / 0.22) * np.sin(UV[:, 1] * 2 * np.pi / 0.22)) * 0.05
        c = base * (0.86 + 0.22 * f1 + fib + weave)[:, None]
        vrel = np.clip(UV[:, 1] / np.maximum(IH, 0.1), 0, 1)
        c *= (0.62 + 0.38 * np.clip(vrel * 1.6, 0, 1))[:, None]                  # тень под перекрытием
        fringe = (vrel > 0.82) & (N2(P * [9, 1, 9]) > 0.55)
        c = np.where(fringe[:, None], c * 0.7, c)
        moss = np.clip((N1.fbm(P * 0.5 + 77) - 0.6) * 3, 0, 1)
        c = c * (1 - moss[:, None] * 0.35) + hexc('#3e4128') * moss[:, None] * 0.35
        c *= (1 - 0.2 * np.clip(f2 - 0.5, 0, 1) - 0.2 * down)[:, None]
        c = c + (up * np.clip(f2 - 0.55, 0, 1) * 0.12)[:, None] * hexc('#8a8260')
    elif mat == 'leather':
        c = base * (0.85 + 0.25 * f1 + 0.1 * f3)[:, None]
        worn = (dedge < 0.18) & (f3 > 0.45)
        c = np.where(worn[:, None], c * 1.25, c)
        stitch = (dedge > 0.16) & (dedge < 0.22) & (((UV[:, 0] + UV[:, 1]) / 0.2).astype(int) % 2 == 0)
        c = np.where(stitch[:, None], c * 0.65, c)
        c *= (1 - 0.2 * np.clip(f2 - 0.45, 0, 1) - 0.12 * down)[:, None]
    elif mat == 'armband':
        weave = (np.sin(UV[:, 0] * 2 * np.pi / 0.18) * np.sin(UV[:, 1] * 2 * np.pi / 0.18)) * 0.04
        c = base * (0.9 + 0.1 * f1 + weave)[:, None]
        cu, cv = UV[:, 0] - IW / 2, UV[:, 1] - IH / 2
        s = np.minimum(IW, IH)
        cross = ((np.abs(cu) < s * 0.14) & (np.abs(cv) < s * 0.4)) | ((np.abs(cv) < s * 0.14) & (np.abs(cu) < s * 0.4))
        c = np.where(cross[:, None], hexc('#b8261e') * (0.9 + 0.1 * f3)[:, None], c)
        c *= (1 - 0.2 * np.clip(f2 - 0.5, 0, 1) - 0.1 * down)[:, None]
    elif mat == 'patch':
        c = np.tile(base, (n, 1)); tri = (np.abs(UV[:, 1] - IH / 2) < (UV[:, 0]) * 0.6) & (UV[:, 0] < IW * 0.9)
        c = np.where(tri[:, None], hexc('#1c1c1a'), c) * (0.9 + 0.1 * f3)[:, None]
    elif mat == 'skin':
        c = base * (0.92 + 0.1 * f1)[:, None]
    elif mat in ('rubber', 'hose', 'boot', 'gp5'):
        c = base * (0.9 + 0.2 * f3)[:, None]
        if mat == 'hose':
            rib = (np.sin(UV[:, 1] * 2 * np.pi / 0.45) > 0.3)
            c = np.where(rib[:, None], c * 1.6, c * 0.85)
        c = c + (up * np.clip(f2 - 0.45, 0, 1) * 0.25)[:, None] * hexc('#6a6458')
    elif mat == 'steel':
        brushed = N3(P * [0.5, 14, 0.5]) * 0.18
        c = base * (0.8 + brushed + 0.15 * f1)[:, None]
        c *= (1 - 0.3 * np.clip(N1.fbm(P * 1.7 + 40) - 0.6, 0, 1) * 3)[:, None]
    elif mat == 'glow':
        c = base * (0.95 + 0.1 * f3)[:, None]
    elif mat == 'glass':
        c = base * 0.7; alpha[:] = 0.42
    else:
        c = np.tile(base, (n, 1)) * (0.9 + 0.2 * f1)[:, None]
    return np.clip(c, 0, 1), alpha
