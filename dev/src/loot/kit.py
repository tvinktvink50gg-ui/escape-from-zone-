"""Набор для предметов и ящиков: примитивы (см, y вверх) → развёртка xatlas → тени и потёртости лучами (guns/tools/bake.c) → OBJ + PNG."""
import os, sys, subprocess, numpy as np, cv2, xatlas; D = os.path.dirname(os.path.abspath(__file__)); G = D + '/../guns'; sys.path[:0] = [G, G + '/tools']
import uplift as U, packview as pv
from PIL import Image, ImageDraw, ImageFont
def mat(c, mid=.16, big=.14, gr=.05, ec=None, es=.35, dirt=.25, ao=1., rust=0., a=255, fur=0., stripe=None, camo=None, metal=.0): return dict(c=np.array(c, float), mid=mid, big=big, gr=gr, ec=np.array(ec if ec is not None else np.minimum(np.array(c) * 1.5 + 30, 255), float), es=es, dirt=dirt, ao=ao, rust=rust, a=a, fur=fur, stripe=stripe, camo=camo, metal=metal)
class Mesh:
    def __init__(s): s.t = []; s.m = []; s.p = []; s.mats = []; s.dec = []; s.part = 'main'; s.parts = ['main']
    def use(s, name):
        s.part = name; s.parts += [] if name in s.parts else [name]; return s
    def mid(s, m):
        for i, q in enumerate(s.mats):
            if q is m: return i
        s.mats.append(m); return len(s.mats) - 1
    def add(s, V, F, m, T=None):
        V = np.asarray(V, float); V = V if T is None else T(V); k = s.mid(m); pi = s.parts.index(s.part)
        for f in F:
            for i in range(1, len(f) - 1):
                q = V[[f[0], f[i], f[i + 1]]]
                if np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0])) > 1e-7: s.t.append(q); s.m.append(k); s.p.append(pi)
    # --- примитивы
    def box(s, a, b, m, bev=.25, T=None):
        a, b = np.minimum(a, b).astype(float), np.maximum(a, b).astype(float); r = min(bev, (b - a).min() * .45)
        if r < .02: V = [[(a, b)[i >> k & 1][k] for k in range(3)] for i in range(8)]; return s.add(V, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], m, T)
        V = []; ix = {}
        for i in range(8):
            c = np.array([(a, b)[i >> k & 1][k] for k in range(3)]); sg = np.array([1 if i >> k & 1 else -1 for k in range(3)])
            for ax in range(3): v = c - sg * r; v[ax] = c[ax]; ix[i, ax] = len(V); V.append(v)
        F = []
        for ax in range(3):
            u, w = (ax + 1) % 3, (ax + 2) % 3
            for sd in (0, 1):
                q = [ix[sd << ax | i << u | j << w, ax] for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]; F.append(q if sd else q[::-1])
            for i in (0, 1):
                for j in (0, 1):                      # фаски вдоль оси ax
                    k0, k1 = i << u | j << w, 1 << ax | i << u | j << w; q = [ix[k0, u], ix[k1, u], ix[k1, w], ix[k0, w]]; F.append(q if (i + j) % 2 else q[::-1])
        for i in range(8): q = [ix[i, 0], ix[i, 1], ix[i, 2]]; F.append(q if bin(i).count('1') % 2 else q[::-1])
        s.add(V, F, m, T)
    def lathe(s, prof, m, n=20, T=None, c=(0, 0, 0)):  # профиль (r, y) снизу вверх, ось y
        P = np.array(prof, float); a = np.arange(n) * 2 * np.pi / n; V = [[r * np.cos(t) + c[0], y + c[1], r * np.sin(t) + c[2]] for r, y in P for t in a]; F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(len(P) - 1) for j in range(n)]
        if P[0, 0] > 1e-3: F.append(tuple(range(n)))
        if P[-1, 0] > 1e-3: F.append(tuple((len(P) - 1) * n + j for j in range(n))[::-1])
        s.add(V, F, m, T)
    def cyl(s, a, b, r, m, n=16, r2=None, bev=.0, T=None):
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); r2 = r if r2 is None else r2; z = (b - a) / L; R = frame(z); p = [(r - bev, 0), (r, bev), (r2, L - bev), (r2 - bev, L)] if bev else [(r, 0), (r2, L)]
        s.lathe(p, m, n, lambda V: (lambda W: T(W) if T else W)(V @ R + a))
    def tube(s, path, r, m, n=10, T=None, close=False, flat=1.):
        P = np.array(path, float); k = len(P); r = np.broadcast_to(np.asarray(r, float), (k,)); d = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if close else np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; u = np.cross(d[0], [0, 1, 0]); u = u if np.linalg.norm(u) > .1 else np.cross(d[0], [1, 0, 0]); u /= np.linalg.norm(u); V = []; a = np.arange(n) * 2 * np.pi / n
        for i in range(k): u = u - d[i] * (u @ d[i]); u /= np.linalg.norm(u) + 1e-9; w = np.cross(d[i], u); V += [P[i] + (u * np.cos(t) * flat + w * np.sin(t)) * r[i] for t in a]
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) % k * n + (j + 1) % n, (i + 1) % k * n + j) for i in range(k if close else k - 1) for j in range(n)]
        if not close: F += [tuple(range(n))[::-1], tuple((k - 1) * n + j for j in range(n))]
        s.add(V, F, m, T)
    def torus(s, c, R, r, m, n=28, k=8, T=None, ax=1, sq=1.):
        a = np.arange(n) * 2 * np.pi / n; u, w = (ax + 1) % 3, (ax + 2) % 3; P = np.zeros((n, 3)); P[:, u] = np.cos(a) * R; P[:, w] = np.sin(a) * R * sq; s.tube(P + c, r, m, k, T, True)
    def blob(s, c, rx, ry, rz, m, n=18, k=12, nz=0., f=.35, seed=0, T=None):
        V = []; F = []; rng = np.random.default_rng(seed); K = rng.normal(0, f, (6, 3)); ph = rng.uniform(0, 6.3, 6)
        for i in range(k + 1):
            for j in range(n): t, p = np.pi * i / k, 2 * np.pi * j / n; d = np.array([np.sin(t) * np.cos(p), -np.cos(t), np.sin(t) * np.sin(p)]); q = d * (rx, ry, rz); V.append(q * (1 + nz * np.sin(K @ q + ph).mean() * 2) + c)
        for i in range(k):
            for j in range(n): F.append((i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n))
        s.add(V, F, m, T)
    def loft(s, secs, m, T=None):                      # сечения-кольца одинаковой длины снизу вверх
        n = len(secs[0]); V = np.concatenate([np.asarray(q, float) for q in secs]); F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(len(secs) - 1) for j in range(n)]; s.add(V, F + [tuple(range(n)), tuple((len(secs) - 1) * n + j for j in range(n))[::-1]], m, T)
    def decal(s, ax, sd, a, b, img, lo=None): s.dec.append((ax, sd, np.minimum(a, b).astype(float), np.maximum(a, b).astype(float), np.asarray(img.convert('RGBA')).astype(np.float32), s.parts.index(s.part)))   # картинка на грань: ось, сторона, углы
def frame(z):
    z = np.asarray(z, float) / np.linalg.norm(z); u = np.cross([0, 0, 1.], z); u = u if np.linalg.norm(u) > .05 else np.array([1., 0, 0]); u /= np.linalg.norm(u); return np.array([u, z, np.cross(u, z)])
def rot(ax, deg, c=(0, 0, 0)):
    a = np.radians(deg); u, w = (ax + 1) % 3, (ax + 2) % 3; R = np.eye(3); R[u, u] = R[w, w] = np.cos(a); R[u, w] = -np.sin(a); R[w, u] = np.sin(a); c = np.array(c, float); return lambda V: (V - c) @ R.T + c
def mv(x, y, z): return lambda V: V + np.array([x, y, z], float)
def seq(*f):
    def g(V):
        for q in f: V = q(V)
        return V
    return g
F_ = '/usr/share/fonts/truetype/google-fonts/ofl/'
def label(w, h, bg, items, border=None, wear=.05, seed=1):
    """этикетка: items — (текст, x, y, кегль, цвет, жирность) в долях"""
    im = Image.new('RGBA', (w, h), bg); d = ImageDraw.Draw(im)
    if border: d.rectangle((2, 2, w - 3, h - 3), outline=border, width=max(1, h // 40))
    for t in items:
        if t[0] == 'rect': d.rectangle([t[1] * w, t[2] * h, t[3] * w, t[4] * h], fill=t[5]); continue
        if t[0] == 'oval': d.ellipse([t[1] * w, t[2] * h, t[3] * w, t[4] * h], fill=t[5]); continue
        f = ImageFont.truetype(F_ + 'roboto/Roboto[wdth,wght].ttf', int(t[3] * h)); wd = 75 if len(t) > 5 and t[5] == 'c' else 100; f.set_variation_by_axes([800, wd] if 'eight' in str(f.get_variation_axes()[0]['name']) else [wd, 800]); d.text((t[1] * w, t[2] * h), t[0], fill=t[4], font=f, anchor='mm')
    a = np.array(im).astype(np.float32); r = np.random.default_rng(seed); n = cv2.GaussianBlur(r.random((h, w)).astype(np.float32), (0, 0), 2.2); n = (n - n.min()) / np.ptp(n); a[..., 3] *= np.where(n < wear * 1.8, .25, 1); a[..., :3] *= (.88 + .2 * n)[..., None]; return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def build(M, size, unit=24., name='x', ang=42, hide=0):
    """→ части {имя: (позиции n×3×3, нормали, uv)}, картинка RGBA. unit — сколько единиц запекания на самую длинную сторону"""
    T = np.array(M.t); n = len(T); own = np.array(M.m); part = np.array(M.p); k = unit / np.ptp(T.reshape(-1, 3), 0).max(); P = (T.reshape(-1, 3) * k); tris = np.arange(3 * n).reshape(n, 3); N = np.zeros((n, 3, 3))
    key = part * 1000 + own
    for q in np.unique(key): i = np.flatnonzero(key == q); N[i] = U.smooth(P, None, tris[i], ang)
    V = P.reshape(n, 3, 3)
    # свар одинаковых вершин внутри материала — xatlas режет по швам сам
    W = np.round(np.c_[P, np.repeat(key, 3) * 50.], 3); _, first, inv = np.unique(W, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); A = xatlas.Atlas(); A.add_mesh(P[first].astype(np.float32), inv.reshape(n, 3).astype(np.uint32)); co = xatlas.ChartOptions(); co.max_iterations = 1; po = xatlas.PackOptions(); po.padding = 1; po.create_image = False; po.resolution = 0; po.texels_per_unit = 4.; A.generate(co, po)
    vm, idx, uv = A[0]; idx = idx.reshape(-1, 3).astype(np.int64); assert len(idx) == n, (len(idx), n); uv = uv * [A.width, A.height] / 4.; ch = U.comps_(idx, len(uv)); vis = U.openness(V, N, np.zeros((n, 3, 2)), own.astype(float), n); NU = U.pack_(uv, idx, ch, size, size, V, N, np.zeros((n, 3, 2)), own.astype(float), n, vis, 2)
    keep = np.ones(n, bool) if not hide else (np.asarray(vis).reshape(n, -1).max(1) > hide) | (np.linalg.norm(T - np.roll(T, 1, 1), axis=2).max(1) > 30); U.pack_in(V, N, NU, np.zeros((n, 3, 2)), own.astype(float), n); subprocess.run([U.BK, '/tmp/bk.in', '/tmp/bk.out', str(size), str(size)], check=True); f = open('/tmp/bk.out', 'rb'); m = int(np.fromfile(f, np.int32, 1)[0]); R = np.fromfile(f, np.float32).reshape(m, 17); tx = R[:, 0].copy().view(np.int32); g = R[:, 9].astype(int)
    pos, nr = R[:, 1:4] / k, R[:, 4:7]; ao1, ao2, ed, n1, n2, n3 = R[:, 10], R[:, 11], R[:, 12], R[:, 13], R[:, 14], R[:, 15]; col = np.zeros((m, 4), np.float32)
    for i, q in enumerate(M.mats):
        s = g == i
        if not s.any(): continue
        c = np.repeat(q['c'][None], s.sum(), 0)
        if q['camo'] is not None:
            for j, (cc, th) in enumerate(q['camo']): w = smoothstep(th, th + .03, fbm(pos[s] * .11 + j * 7.7)); c = c * (1 - w[:, None]) + np.array(cc, float) * w[:, None]
        if q['stripe']: ax, per, cc, th = q['stripe']; w = (np.sin(pos[s, ax] * 2 * np.pi / per) > th).astype(float) * .8; c = c * (1 - w[:, None]) + np.array(cc, float) * w[:, None]
        c = c * (1 + q['big'] * (n1[s] - .5) * 2 + q['mid'] * (n2[s] - .5) * 2 + q['gr'] * (n3[s] - .5) * 2)[:, None]
        if q['fur']: h = fbm(pos[s] * [2.4, .35, 2.4]) * .6 + fbm(pos[s] * [6, .8, 6] + 3) * .4; c = c * (1 + q['fur'] * (h - .5) * 3)[:, None]
        if q['rust']: w = smoothstep(.62 - q['rust'] * .35, .8 - q['rust'] * .3, n2[s] * .55 + n1[s] * .3 + (1 - ao1[s]) * .5 + ed[s] * .25); c = c * (1 - w[:, None]) + (np.array([112, 62, 34.]) * (.7 + .6 * n3[s])[:, None]) * w[:, None]
        e = np.clip(ed[s] * 3.2 * (n2[s] * 1.4 - .15), 0, 1) * q['es']; c = c * (1 - e[:, None]) + q['ec'] * e[:, None]
        if q['metal']: c = c * (1 + q['metal'] * (.55 * nr[s, 1] + .25 * np.sin(nr[s, 0] * 3 + 1) + .2 * np.sin(nr[s, 1] * 7)))[:, None]
        w = np.clip((1 - ao1[s]) * 1.1 + (1 - ao2[s]) * .35 + (n1[s] - .55) * .8, 0, 1) * q['dirt']; c = c * (1 - w[:, None]) + np.array([46, 40, 32.]) * w[:, None]
        o = (1 - q['ao'] * (1 - np.clip(ao1[s] * .55 + .45, 0, 1))) * (1 - q['ao'] * .55 * (1 - ao2[s])); col[s, :3] = c * o[:, None]; col[s, 3] = q['a']
    pt = None
    for ax, sd, a, b, im, pi in M.dec:
        s = (nr[:, ax] * sd > .75) & np.all((pos > a - .02) & (pos < b + .02), 1); u, w = [(2, 1), (0, 2), (0, 1)][ax]; fu = (pos[s, u] - a[u]) / (b[u] - a[u]); fv = (pos[s, w] - a[w]) / (b[w] - a[w])
        if (ax == 0 and sd > 0) or (ax == 2 and sd < 0): fu = 1 - fu
        if ax != 1: fv = 1 - fv
        if ax == 1 and sd < 0: fu = 1 - fu
        dn = U.DENS[0] * k * 1.15; H, Wd = max(6, int((b[w] - a[w]) * dn)), max(6, int((b[u] - a[u]) * dn)); im = cv2.resize(im, (Wd, H), interpolation=cv2.INTER_AREA) if Wd < im.shape[1] else im; H, Wd = im.shape[:2]; px = cv2.remap(im, (fu * Wd - .5).astype(np.float32), (fv * H - .5).astype(np.float32), cv2.INTER_AREA if 0 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(-1, 4) if s.any() else np.zeros((0, 4)); al = px[:, 3:] / 255; sh = np.clip(ao1[s] * .5 + ao2[s] * .5, .3, 1)[:, None]; col[s, :3] = col[s, :3] * (1 - al) + px[:, :3] * sh * al
    img = np.zeros((size * size, 4), np.float32); img[tx] = col; ok = np.zeros(size * size, bool); ok[tx] = True; img = img.reshape(size, size, 4); ok = ok.reshape(size, size)
    for _ in range(4):                                 # запас цвета за швами
        k3 = np.ones((3, 3), np.float32); w = cv2.filter2D(ok.astype(np.float32), -1, k3); b = cv2.filter2D(img * ok[..., None], -1, k3) / np.maximum(w, 1)[..., None]; nw = ~ok & (w > 0); img[nw] = b[nw]; ok |= nw
    img[~ok] = (40, 38, 35, 255); img = np.clip(img, 0, 255).astype(np.uint8); out = {}
    for i, p in enumerate(M.parts):
        s = (part == i) & keep
        if s.any(): o = np.argsort([M.mats[j]['a'] for j in own[s]], kind='stable')[::-1]; out[p] = (T[s][o], N[s][o], NU[s][o])
    return out, img
def smoothstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def fbm(p):
    s = 0; a = .5; n = 0; p = np.asarray(p, float)
    for _ in range(4): s = s + a * vn(p); n += a; a *= .5; p = p * 2.03 + 11.3
    return s / n
def vn(p):
    f = np.floor(p); q = p - f; q = q * q * (3 - 2 * q); f = f.astype(np.int64); r = 0
    for i in range(8):
        o = np.array([i & 1, i >> 1 & 1, i >> 2 & 1]); c = f + o; h = (c[:, 0] * 374761393 + c[:, 1] * 668265263 + c[:, 2] * 2147483647) & 0xffffffff; h = ((h ^ h >> 13) * 1274126177) & 0xffffffff; h = ((h ^ h >> 16) & 0xffff) / 65535; w = np.prod(np.where(o, q, 1 - q), 1); r = r + h * w
    return r
def obj(path, tri, nrm, uv, tex):
    """OBJ для загрузчика Forge (flip_v)"""
    with open(path, 'w') as f:
        f.write(f'mtllib {os.path.basename(path)[:-4]}.mtl\n'); vs = {}; ns = {}; ts = {}; L = []; out = []
        def ix(d, v, fmt, tag):
            k = fmt % tuple(v)
            if k not in d: d[k] = len(d) + 1; out.append(tag + ' ' + k)
            return d[k]
        for t in range(len(tri)): L.append('f ' + ' '.join('%d/%d/%d' % (ix(vs, tri[t, j], '%.4f %.4f %.4f', 'v'), ix(ts, (uv[t, j, 0], 1 - uv[t, j, 1]), '%.5f %.5f', 'vt'), ix(ns, nrm[t, j], '%.3f %.3f %.3f', 'vn')) for j in range(3)))
        f.write('\n'.join(out) + '\nusemtl m\n' + '\n'.join(L) + '\n')
    open(path[:-4] + '.mtl', 'w').write(f'newmtl m\nmap_Kd {tex}\n')
def shot(parts, img, eye=(1, .55, 1.25), W=360, H=300, fov=28, tr=None):
    X = np.concatenate([np.concatenate([(tr(k, v[0]) if tr else v[0]).reshape(-1, 3), v[2].reshape(-1, 2), v[1].reshape(-1, 3)], 1) for k, v in parts.items()]).astype(np.float32); lo, hi = X[:, :3].min(0), X[:, :3].max(0); c = (lo + hi) / 2; L = np.linalg.norm(hi - lo); e = np.array(eye, float); e /= np.linalg.norm(e); return pv.render(X, img[..., [2, 1, 0, 3]], c + e * L * 2.1, c, fov, W, H)
