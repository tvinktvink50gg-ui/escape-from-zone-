"""Мастерская декораций: формы из простых тел в метрах → развёртка xatlas → запекание в Blender (место, нормаль, материал, затенение, рёбра) → краска в numpy → .dm для мода и картинка-проверка.
Ось: x вправо, y назад (лицом к −y), z вверх, начало — на полу в середине."""
import bpy, numpy as np, math, os, sys, struct, json, cv2, xatlas, time
from scipy import ndimage as ni
OUT = os.environ.get('DOUT', '/home/claude/w/decor/out'); os.makedirs(OUT, exist_ok=True)
A = np.array; V = lambda *a: np.array(a, float)
def nrm(v): v = np.asarray(v, float); return v / max(1e-9, np.linalg.norm(v))
def R(ax=0, ay=0, az=0):
    a, b, c = np.radians([ax, ay, az]); X = A([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = A([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = A([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); return Z @ Y @ X
def frame(d):
    d = nrm(d); u = nrm(np.cross(d, [0, 0, 1] if abs(d[2]) < .95 else [1, 0, 0])); return u, np.cross(d, u), d

class Obj:
    """набор деталей. Деталь: вершины, грани, материал, ключ (одинаковые ключи делят картинку), угол сглаживания"""
    def __init__(s, name, tex=512, ru='', **kw): s.name, s.tex, s.ru, s.kw = name, tex, ru, kw; s.p = []; s.dec = []; s.M = [(np.eye(3), np.zeros(3))]; s._key = None; s.mir = False
    # --- расстановка
    def at(s, t=(0, 0, 0), r=None): return _Ctx(s, np.eye(3) if r is None else r, V(*t))
    def key(s, k): return _Key(s, k)
    def both(s): return _Mir(s)
    def add(s, mat, v, f, sm=35):
        v = np.asarray(v, float); key = s._key and (s._key, len([1 for q in s.p if q['grp'] == s._kid])); 
        for m, t in reversed(s.M): v = v @ m.T + t
        fl = np.prod([np.linalg.det(m) for m, _ in s.M]) < 0; f = [list(q)[::-1] if fl else list(q) for q in f]; s.p.append(dict(m=mat, v=v, f=f, sm=sm, k=key, grp=s._kid if s._key else None))
        if s.mir: s.p.append(dict(m=mat, v=v * [-1, 1, 1], f=[q[::-1] for q in f], sm=sm, k=('mir', id(s.p[-1]), len(s.p)) if False else key and (key, 'm'), grp=None))
        return s
    _kid = None
    # --- тела
    def box(s, mat, c, sz, r=None, bev=0, open=''):
        """bev — фаска; open — какие грани не нужны (букв x X y Y z Z: минус/плюс)"""
        h = A(sz, float) / 2; b = min(bev, *(h * .98))
        if b <= 0:
            v = A([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * h; F = dict(x=[0, 1, 3, 2], X=[4, 6, 7, 5], y=[0, 4, 5, 1], Y=[2, 3, 7, 6], z=[0, 2, 6, 4], Z=[1, 5, 7, 3]); f = [q for k, q in F.items() if k not in open]
        else:
            v = []; idx = {}
            for x in (-1, 1):
                for y in (-1, 1):
                    for z in (-1, 1):
                        for a in range(3): p = A([x, y, z]) * (h - b); p[a] = A([x, y, z])[a] * h[a]; idx[(x, y, z, a)] = len(v); v.append(p)
            f = []
            for a in range(3):
                o = [i for i in range(3) if i != a]
                for q in (-1, 1):
                    r_ = []
                    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)): k = [0, 0, 0]; k[a] = q; k[o[0]] = i; k[o[1]] = j; r_.append(idx[(*k, a)])
                    f.append(r_)
            for a, b_ in ((0, 1), (0, 2), (1, 2)):
                c_ = 3 - a - b_
                for i in (-1, 1):
                    for j in (-1, 1):
                        def g(t, ax): k = [0, 0, 0]; k[a] = i; k[b_] = j; k[c_] = t; return idx[(*k, ax)]
                        f.append([g(-1, a), g(1, a), g(1, b_), g(-1, b_)])
            for x in (-1, 1):
                for y in (-1, 1):
                    for z in (-1, 1): f.append([idx[(x, y, z, a)] for a in range(3)])
            v = A(v); n = []
            for q in f: a = v[q]; m = np.cross(a[1] - a[0], a[2] - a[0]); n.append(q if m @ a.mean(0) > 0 else q[::-1])
            f = n
        if r is not None: v = v @ r.T
        return s.add(mat, v + A(c, float), f)
    def lathe(s, mat, o, d, prof, n=16, caps=True, sm=40, ph=0, arc=360):
        """точёная: prof [(вдоль, радиус)…]"""
        u, w, d = frame(d); full = arc >= 360; k = n if full else n + 1; an = np.radians(ph + np.arange(k) * arc / n); C = np.outer(np.cos(an), u) + np.outer(np.sin(an), w); v = np.concatenate([A(o, float) + d * t + C * r for t, r in prof]); f = []
        for i in range(len(prof) - 1):
            for j in range(n if full else n): j2 = (j + 1) % k; f.append([i * k + j, i * k + j2, (i + 1) * k + j2, (i + 1) * k + j])
        if caps and full:
            if prof[0][1] > 1e-4: f.append(list(range(k))[::-1])
            if prof[-1][1] > 1e-4: f.append([(len(prof) - 1) * k + j for j in range(k)])
        a = v[f[0]]; return s.add(mat, v, f, sm)
    def cyl(s, mat, a, b, r, n=12, r2=None, bev=0, **k):
        a, b = A(a, float), A(b, float); L = np.linalg.norm(b - a); r2 = r if r2 is None else r2; p = [(0, r), (L, r2)] if not bev else [(0, r - bev), (bev, r), (L - bev, r2), (L, r2 - bev)]; return s.lathe(mat, a, b - a, p, n, **k)
    def tube(s, mat, P, r, n=8, caps=True, bend=None):
        """трубка по точкам; bend — скруглить углы радиусом"""
        P = [A(q, float) for q in P]
        if bend:
            Q = [P[0]]
            for a, b, c in zip(P, P[1:], P[2:]):
                e, g = nrm(a - b), nrm(c - b); t = min(bend, np.linalg.norm(a - b) * .49, np.linalg.norm(c - b) * .49)
                for u in np.linspace(0, 1, 5): Q.append((1 - u) ** 2 * (b + e * t) + 2 * u * (1 - u) * b + u * u * (b + g * t))
            P = Q + [P[-1]]
        v = []; u = None
        for i, p in enumerate(P):
            d = nrm((P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)])); u = frame(d)[0] if u is None else nrm(u - d * (u @ d)); w = np.cross(d, u); an = np.arange(n) * 2 * np.pi / n; v.append(p + (np.outer(np.cos(an), u) + np.outer(np.sin(an), w)) * r)
        f = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(P) - 1) for j in range(n)]
        if caps: f += [list(range(n))[::-1], [(len(P) - 1) * n + j for j in range(n)]]
        return s.add(mat, np.concatenate(v), f, 50)
    def prism(s, mat, poly, ax, a, b, sm=35, caps=True):
        """многоугольник, вытянутый вдоль оси ax от a до b; точки — остальные две оси по порядку"""
        P = [tuple(q) for q in poly]; n = len(P); o = [i for i in range(3) if i != ax]; ar = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n)); P = P if (ar > 0) == (ax != 1) else P[::-1]; v = np.zeros((2 * n, 3))
        for i, q in enumerate(P): v[i, o[0]], v[i, o[1]], v[i, ax] = q[0], q[1], min(a, b); v[i + n] = v[i]; v[i + n, ax] = max(a, b)
        f = [[i, (i + 1) % n, (i + 1) % n + n, i + n] for i in range(n)] + ([list(range(n))[::-1], list(range(n, 2 * n))] if caps else []); return s.add(mat, v, f, sm)
    def loft(s, mat, rings, closed=True, caps=True, sm=40):
        n = len(rings[0]); v = np.concatenate([A(r, float) for r in rings]); m = n if closed else n - 1; f = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(rings) - 1) for j in range(m)]
        if caps and closed:
            f += [list(range(n))[::-1], [(len(rings) - 1) * n + j for j in range(n)]]; c = v.mean(0); vol = sum(np.dot(v[q[0]] - c, np.cross(v[q[i]] - c, v[q[i + 1]] - c)) for q in f for i in range(1, len(q) - 1)); f = f if vol > 0 else [q[::-1] for q in f]
        return s.add(mat, v, f, sm)
    def sheet(s, mat, pts, th=.004):
        """тонкий лист с двух сторон"""
        P = A(pts, float); n = nrm(np.cross(P[1] - P[0], P[2] - P[0])) * th / 2; k = len(P); return s.add(mat, np.concatenate([P + n, P - n]), [list(range(k)), list(range(k, 2 * k))[::-1]])
    def ball(s, mat, c, r, n=12, m=6, half=False): a = np.linspace(-90 if not half else 0, 90, m + 1); r = A(r, float) * np.ones(3); q = len(s.p); s.lathe(mat, (0, 0, 0), (0, 0, 1), [(math.sin(math.radians(t)), max(1e-5, math.cos(math.radians(t)))) for t in a], n, caps=half); return s._sc(q, r, c)
    def _sc(s, q, r, c):
        for p in s.p[q:]:
            v = p['v']
            for m, t in s.M[1:]: v = (v - t) @ np.linalg.inv(m).T
            v = v * r + A(c, float)
            for m, t in reversed(s.M): v = v @ m.T + t
            p['v'] = v
        return s
    def cut(s, k, mat, tool, sm=35, use_self=False):
        """вычесть тело: k — номер детали с конца (−1 — последняя), tool(o) — рисует инструмент"""
        t = Obj('t'); tool(t); p = s.p[k]; a = _me(p['v'], p['f'], 'a'); v, f, n = [], [], 0
        for q in t.p: v.append(q['v']); f += [[i + n for i in z] for z in q['f']]; n += len(q['v'])
        v = np.concatenate(v)
        for m, tt in reversed(s.M): v = v @ m.T + tt
        b = _me(v, f, 'b'); a.data.materials.append(_mt('ma')); b.data.materials.append(_mt('mb')); md = a.modifiers.new('x', 'BOOLEAN'); md.object = b; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.use_self = use_self
        try: md.material_mode = 'TRANSFER'
        except Exception: pass
        d = bpy.context.evaluated_depsgraph_get(); e = a.evaluated_get(d).to_mesh(); vv = A([q.co[:] for q in e.vertices]); ma = [[list(q.vertices) for q in e.polygons if (e.materials[q.material_index].name if len(e.materials) > q.material_index and e.materials[q.material_index] else 'ma') == w] for w in ('ma', 'mb')]
        s.p.pop(k if k >= 0 else len(s.p) + k)
        for w, F in enumerate(ma):
            if not F: continue
            u = sorted({i for q in F for i in q}); r = {i: j for j, i in enumerate(u)}; s.p.append(dict(m=p['m'] if w == 0 else mat or p['m'], v=vv[u], f=[[r[i] for i in q] for q in F], sm=p['sm'] if w == 0 else sm, k=None, grp=None))
        bpy.data.objects.remove(a); bpy.data.objects.remove(b); return s
    def decal(s, img, c, u, v, depth=.04, op=1.):
        """картинка (H×W×4, 0..1) на поверхность: центр c, полуоси u и v (вверх)"""
        c, u, v = A(c, float), A(u, float), A(v, float)
        for m, t in reversed(s.M): c, u, v = m @ c + t, m @ u, m @ v
        s.dec.append((img, c, u, v, depth, op)); return s
class _Ctx:
    def __init__(c, s, m, t): c.s, c.q = s, (m, t)
    def __enter__(c): c.s.M.append(c.q); return c.s
    def __exit__(c, *a): c.s.M.pop()
class _Key:
    def __init__(c, s, k): c.s, c.k = s, k
    def __enter__(c): c.o = (c.s._key, c.s._kid); c.s._key = c.k; Obj._n = getattr(Obj, '_n', 0) + 1; c.s._kid = Obj._n; return c.s
    def __exit__(c, *a): c.s._key, c.s._kid = c.o
class _Mir:
    def __init__(c, s): c.s = s
    def __enter__(c): c.s.mir = True; return c.s
    def __exit__(c, *a): c.s.mir = False

def _mt(n): return bpy.data.materials.get(n) or bpy.data.materials.new(n)
def _me(v, f, n):
    m = bpy.data.meshes.new(n); m.from_pydata([tuple(q) for q in v], [], [tuple(q) for q in f]); m.validate(); m.update(); o = bpy.data.objects.new(n, m); bpy.context.scene.collection.objects.link(o); return o
def _reset():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
    for m in list(bpy.data.materials): bpy.data.materials.remove(m)
    for m in list(bpy.data.images): bpy.data.images.remove(m)

def text(s, h=64, col=(1, 1, 1), font='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', pad=4, stencil=False):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(font, h); b = f.getbbox(s); im = Image.new('L', (b[2] - b[0] + 2 * pad, b[3] - b[1] + 2 * pad)); ImageDraw.Draw(im).text((pad - b[0], pad - b[1]), s, 255, font=f); a = np.asarray(im, np.float32) / 255
    return np.dstack([np.full_like(a, c) for c in col] + [a])

# ------------------------------------------------------------------ краска
_g = np.random.default_rng(5).random((64, 64, 64)).astype(np.float32)
_rm = [R(*a) for a in ((31, 47, 12), (63, 15, 71), (17, 68, 39), (52, 29, 84))]      # каждый слой повёрнут — у шума нет квадратиков вдоль осей
def noise(P, s, o=1):
    t = 0; a = 1; n = 0; P = np.asarray(P, np.float64)
    for i in range(o): x = (P * s * 2 ** i) @ _rm[i % 4] + 17.3 * i; f = np.floor(x); u = x - f; x = f + u * u * (3 - 2 * u); t = t + a * ni.map_coordinates(_g, (x % 64).T, order=1, mode='grid-wrap'); n += a; a *= .55
    return (t / n).astype(np.float32)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): t = t[:, None] if np.ndim(t) == 1 else t; return a * (1 - t) + np.asarray(b, np.float32) * t
def col(h): h = h.lstrip('#'); return A([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
RUST, RUST2, DIRT, DUST = col('52301f'), col('6f4a33'), col('3b3227'), col('8a7d66')
MATS = {}
def fine(q, d, o=1): return noise(q.P, max(4., q.px / d), o)      # шум по размеру точки картинки: d — точек на крупинку
def rubs(q, w=.016):
    """царапины: тонкие линии уровня вытянутого шума в трёх направлениях"""
    t = 0
    for i, m in enumerate(([.25, 1, 1], [1, .3, 1], [1, 1, .22])): n = noise(q.P * m + i * 7.7, max(3., q.px / 30), 1); t = np.maximum(t, ss(w, w * .3, abs(n - .5)) * ss(.60, .72, noise(q.P + i * 3.1, max(1., q.px / 70), 2)))
    return t
def crisp(C, q, s=1.):
    """последний проход: зерно, поры и потёртости размером с точку картинки — чтобы вблизи не было мыла"""
    g, g2 = fine(q, 1.7) - .5, fine(q, 4.5, 2) - .5; p = ss(.79, .87, fine(q, 3.2)); L = C.mean(1, keepdims=True); k = C * (1 + (.11 * g + .11 * g2) * s)[:, None]; return k * (1 - .20 * p * s)[:, None] + (.035 * ss(.80, .9, fine(q, 2.4)) * s)[:, None] * (1 - L)
def paint(c, chip=.5, rust=.4, dirt=.5, under=None, gl=.06):
    """крашеный металл: сколы на рёбрах до грунта и ржавчины, тонкие ржавые потёки, царапины, пыль"""
    c = col(c) if isinstance(c, str) else A(c, np.float32); un = col('6b5b4c') if under is None else col(under); m_ = c.mean(); c = m_ + (c - m_) * .86
    def f(q):
        P, N = q.P, q.N; n1, n2, n3 = noise(P, 1.3, 3), noise(P, 9, 3), fine(q, 3, 2); hi = fine(q, 7, 2); up = np.clip(1 - abs(N[:, 2]), 0, 1); k = c * (1 + (n1 - .5) * .22 + (n3 - .5) * gl * 2)[:, None]; k = mix(k, k.mean(1, keepdims=True) * 1.12 * np.ones(3), ss(.55, .85, n1 * .8 + hi * .2) * .28)
        sc = rubs(q); k = k * (1 + .22 * sc)[:, None]; st = noise(P * [1, 1, .06], 34, 2); st2 = noise(P * [1, 1, .05], max(34, q.px / 4), 1); r = ss(.70 - rust * .2, .80 - rust * .16, st * .5 + st2 * .2 + n1 * .3) * up * min(1, rust * 1.6); k = mix(k, mix(k * .72, RUST2, .6), r * .8)
        w = q.edge * 1.5 + (n2 - .5) * 1.0 + (hi - .5) * .9 + (n3 - .5) * .5; t = 1.16 - chip * .72; ch = ss(t, t + .05, w); rim = ss(t - .10, t - .02, w) * (1 - ch); k = k * (1 + .16 * rim)[:, None]; k = mix(k, mix(un * (.95 + n3 * .5)[:, None], RUST2 * (.6 + n3[:, None] * .7), ss(.46, .6, n2 * .6 + hi * .4)), ch)
        v = n2 * .33 + n1 * .47 + hi * .20; t = .745 - rust * .13; sp = ss(t, t + .03, v); hl = ss(t - .07, t, v) * (1 - sp); k = mix(k, k * [.86, .72, .6], hl * .7); k = mix(k, mix(RUST * (.65 + n3 * .7)[:, None], RUST2 * (.6 + n3 * .5)[:, None], ss(.4, .62, hi)), sp)
        du = ss(.52, .66, noise(P, 3.1, 4) * .62 + hi * .38) * (.2 + .5 * np.clip(N[:, 2], 0, 1)); k = mix(k, DUST * (.7 + n3 * .3)[:, None], du * dirt * .6); return grime(k, q, dirt)
    return f
def grime(k, q, d, low=.55):
    low = max(low, (q.z1 - q.z0) * .4)
    n = noise(q.P, 6, 3) * .62 + fine(q, 5, 2) * .38; n = ss(.3, .7, n); g = np.clip((1 - q.cav) * 1.25 + ss(low, 0, q.P[:, 2] - q.z0) * .85 * n + ss(.6, 1, q.N[:, 2]) * .3 * n, 0, 1) * d; return mix(k, mix(DIRT * (.8 + .4 * fine(q, 2.5))[:, None], DUST, ss(.3, .9, q.N[:, 2]) * .6 + .15), g)
def metal(c='77736b', rust=.35, dirt=.4):
    c = col(c)
    def f(q): n1, n2, n3, hi = noise(q.P, 2, 3), noise(q.P, 14, 3), fine(q, 2.4), fine(q, 7, 2); k = c * (.84 + (n3 - .5) * .2 + (hi - .5) * .16 + q.edge * .45 + (n1 - .5) * .2 + rubs(q) * .3)[:, None]; v = n1 * .42 + n2 * .33 + hi * .25 - q.edge * .1 + (1 - q.cav) * .15; t = .67 - rust * .30; r = ss(t, t + .06, v); hl = ss(t - .09, t, v) * (1 - r); k = mix(k, k * [.88, .74, .6], hl * .7); return grime(mix(k, mix(RUST * (.6 + n3[:, None] * .8), RUST2 * (.7 + n3[:, None] * .6), ss(.4, .62, hi * .6 + n2 * .4)), r), q, dirt)
    return f
def rusty(a='4f3426', b='785238', dirt=.4):
    a, b = col(a), col(b)
    def f(q): n1, n2, n3, hi = noise(q.P, 2.2, 3), noise(q.P, 17, 3), fine(q, 2.2), fine(q, 6, 2); v = n1 * .4 + n2 * .32 + hi * .28; k = mix(a * (.55 + n3 * .8)[:, None], b * (.65 + n3 * .6)[:, None], ss(.42, .58, v)); k = mix(k, k * .5, ss(.66, .74, fine(q, 11, 2)) * .7); k = mix(k, b * [1.12, 1.0, .8], ss(.62, .66, v) * .6); return grime(k * (1 + q.edge * .35 + rubs(q) * .2)[:, None], q, dirt)
    return f
def wood(c='8a6a45', ax=0, plank=0, off=(0, 0), old=.5, pnt=None, wear=.45):
    """дерево: ax — вдоль волокон; plank — ширина доски; pnt — краска поверх"""
    c = col(c); pc = None if pnt is None else col(pnt)
    def f(q):
        P = q.P; o = [i for i in range(3) if i != ax]; st = np.ones(3); st[ax] = .06; pid = 0
        if plank: N = abs(q.N); w = np.where(N[:, o[0]] > N[:, o[1]], P[:, o[1]], P[:, o[0]]) + off[0]; pid = np.floor(w / plank); e = abs((w / plank) % 1 - .5) * 2; gap = ss(.93, .985, e)
        S = P * st + np.outer(np.asarray(pid) * np.ones(len(P)), [3.7, 1.9, 5.1]); g = noise(S, 60, 2); g2 = noise(S, 14, 2); rg = .5 + .5 * np.sin(g2 * 38); k = c * (.72 + g * .35 + rg * .16)[:, None]; k = mix(k, k.mean(1, keepdims=True) * [1.02, 1, .95], old * (.5 + .5 * g2)); k = k * (1 + (_g[(pid * 7 % 64).astype(int) if plank else 0, 3, 5] - .5) * .35 * np.ones(len(P)))[:, None]
        if pc is not None: n = noise(P, 11, 3) * .38 + g * .34 + fine(q, 5, 2) * .28 + q.edge * .35; k = mix(pc * (1 + (fine(q, 2) - .5) * .16)[:, None] * (.85 + noise(P, 2, 2) * .25 + (g - .5) * .1)[:, None], k * .85, ss(.76 - wear * .38, .80 - wear * .37, n))
        else: fi = noise(S, max(60, q.px / 2.2), 1); k = k * (1 + q.edge * .25 + (fi - .5) * .22 * (1 - .6 * ss(.6, .8, abs(q.N[:, ax]))))[:, None]; k = k * (1 - .32 * ss(.8, .6, abs(q.N[:, ax])) * ss(.76, .84, noise(S * [1, 1, 1], max(30, q.px / 6), 1)))[:, None]
        if plank: k = k * (1 - gap * .72)[:, None]
        return grime(k, q, .45)
    return f
def flat(c, var=.12, s=30, dirt=.45, edge=.1):
    """резина, пластик, ткань, камень"""
    c = col(c)
    def f(q): n, n2, hi = noise(q.P, s, 3), noise(q.P, 3, 2), fine(q, 3, 2); k = c * (1 + (n - .5) * var * 1.4 + (hi - .5) * var * 2.4 + (n2 - .5) * var + q.edge * (edge + .12) + rubs(q) * .25)[:, None]; return grime(mix(k, k * .6 + DUST * .25, ss(.6, .7, n2 * .55 + fine(q, 8, 2) * .45) * .45), q, dirt)
    return f
def concrete(c='8f8b82', dirt=.5):
    c = col(c)
    def f(q): n1, n2, n3, hi = noise(q.P, 1.4, 4), noise(q.P, 25, 3), fine(q, 4.5), fine(q, 2, 2); k = c * (.78 + n1 * .25 + n2 * .12 + (hi - .5) * .2)[:, None]; k = mix(k, k * .45, ss(.79, .84, n3 * .75 + n2 * .25)); k = mix(k, k * 1.18, ss(.76, .82, fine(q, 3.4)) * .7); cn = noise(q.P + 5, 1.6, 4); ck = ss(.0045, .0015, abs(cn - .5)) * ss(.5, .62, noise(q.P, 1.1, 2)); k = k * (1 - .45 * ck)[:, None]; st = noise(q.P * [1, 1, .07], 18, 2); k = mix(k, k * .6, ss(.55, .8, st) * np.clip(1 - abs(q.N[:, 2]), 0, 1) * .7); return grime(k * (1 + q.edge * .15)[:, None], q, dirt)
    return f
def fabric(c, c2=None, s=220, dirt=.4, fn=None):
    c = col(c)
    def f(q):
        k = c * np.ones((len(q.P), 3), np.float32) if fn is None else fn(q); s_ = min(s, q.px * 1.5); w = .5 + .25 * np.sin(q.P[:, 0] * s_) * np.sin(q.P[:, 2] * s_) + .25 * np.sin(q.P[:, 1] * s_); n, hi = noise(q.P, 5, 3), fine(q, 3, 2); th = fine(q, 1.6); k = k * (.80 + w * .26 + (n - .5) * .3 + (hi - .5) * .22 + (th - .5) * .14 + q.edge * .22)[:, None]; k = mix(k, k * [.72, .66, .58], ss(.6, .68, n * .6 + fine(q, 9, 2) * .4) * .55); return grime(k, q, dirt)
    return f
def glass(c='26302f', dirt=.5):
    c = col(c)
    def f(q): n = noise(q.P, 3, 4); st = noise(q.P * [1, 1, .08], 30, 2); k = c * (1.0 + ss(-.4, 1, q.P[:, 2] * .3) * .5)[:, None]; hi = fine(q, 2.6, 2); return mix(k, DUST * (.6 + hi * .4)[:, None], np.clip(ss(.42, .7, n * .75 + hi * .25) * .5 + ss(.55, .72, st * .8 + hi * .2) * .35 + (1 - q.cav) * .6, 0, 1) * dirt)
    return f
def glow(c): c = col(c); return lambda q: c * np.ones((len(q.P), 3), np.float32) * (.85 + .15 * q.cav)[:, None]
class Q: pass

# ------------------------------------------------------------------ запекание
def _nodes(kind, n=0):
    m = bpy.data.materials.new('b_' + kind + str(n)); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); e = t.nodes.new('ShaderNodeEmission'); t.links.new(e.outputs[0], o.inputs[0]); im = t.nodes.new('ShaderNodeTexImage'); im.name = 'IM'; t.nodes.active = im
    return m, t, e, im
def bake(vu, fu, uvu, mid, norm, occ, tex, spp):
    """vu/fu/uvu — вершины, треугольники, развёртка по углам; occ — прочие тела"""
    _reset(); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp; sc.cycles.use_denoising = False; sc.render.bake.margin = 0; sc.render.threads_mode = 'AUTO'; o = _me(vu, fu, 'u'); me = o.data; ul = me.uv_layers.new(name='uv'); ul.data.foreach_set('uv', uvu.reshape(-1).astype(np.float32)); me.shade_smooth(); me.normals_split_custom_set([tuple(q) for q in norm]); 
    if occ: _me(occ[0], occ[1], 'occ').data.shade_flat()
    m, t, e, im = _nodes('x'); me.materials.append(m); g = t.nodes.new('ShaderNodeNewGeometry'); sep = t.nodes.new('ShaderNodeCombineColor')
    def ao(d, s): a = t.nodes.new('ShaderNodeAmbientOcclusion'); a.inputs['Distance'].default_value = d; a.samples = s; return a.outputs['AO']
    bv = t.nodes.new('ShaderNodeBevel'); bv.samples = 6; bv.inputs['Radius'].default_value = .016; dt = t.nodes.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; t.links.new(bv.outputs[0], dt.inputs[0]); t.links.new(g.outputs['Normal'], dt.inputs[1]); t.links.new(ao(1.4, 4), sep.inputs[0]); t.links.new(ao(.14, 4), sep.inputs[1]); t.links.new(dt.outputs['Value'], sep.inputs[2])
    bpy.context.view_layer.objects.active = o; o.select_set(True); res = {}
    def run(kind, sp, link=None):
        i = bpy.data.images.new(kind, tex, tex, float_buffer=True, alpha=True); i.colorspace_settings.name = 'Non-Color'; im.image = i; sc.cycles.samples = sp
        if link: t.links.new(link, e.inputs[0])
        bpy.ops.object.bake(type='EMIT' if link else kind, margin=0, use_clear=True); a = np.empty(tex * tex * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(tex, tex, 4)[::-1]
    res['ao'] = run('ao', spp, sep.outputs[0]); return res
def raster(uv, tri, attrs, tex):
    """растеризация по развёртке: attrs — значения по углам (T,3,k) → карта; номер треугольника"""
    ID = np.full((tex, tex), -1, np.int32); uvp = uv * [tex, tex]; out = np.zeros((tex, tex, attrs.shape[2]), np.float32)
    for grow in (0, 1):
        for i, p in enumerate(uvp):
            x0, y0 = np.floor(p.min(0) - grow).astype(int); x1, y1 = np.ceil(p.max(0) + grow).astype(int); x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, tex - 1), min(y1, tex - 1); d = (p[1, 0] - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (p[1, 1] - p[0, 1])
            if abs(d) < 1e-9 or x1 < x0 or y1 < y0: continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); b = ((X - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (Y - p[0, 1])) / d; c = ((p[1, 0] - p[0, 0]) * (Y - p[0, 1]) - (X - p[0, 0]) * (p[1, 1] - p[0, 1])) / d; a = 1 - b - c
            if grow: h = grow * max(np.linalg.norm(p[1] - p[0]), np.linalg.norm(p[2] - p[0]), np.linalg.norm(p[2] - p[1])) / abs(d); k = (np.minimum(np.minimum(a, b), c) > -h) & (ID[y0:y1 + 1, x0:x1 + 1] < 0)
            else: k = np.minimum(np.minimum(a, b), c) >= -1e-6
            if not k.any(): continue
            ys, xs = np.nonzero(k); W = np.stack([a[k], b[k], c[k]], 1); 
            if grow: W = np.clip(W, 0, 1); W /= W.sum(1, keepdims=True)
            ID[y0 + ys, x0 + xs] = i; out[y0 + ys, x0 + xs] = W @ attrs[i]
    return ID, out

SIZE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sizes.json'))) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sizes.json')) else {}
def finish(o, spp=20, hide=True, preview=True):
    o.tex = SIZE.get(o.name, o.tex); t0 = time.time(); mats = sorted({p['m'] for p in o.p}); L = []
    for p in o.p:                                                                                             # треугольники и нормали по углам
        v = p['v']; T = []; FN = []
        for f in p['f']:
            a = v[f]; n = np.zeros(3)
            for i in range(len(f)): n += np.cross(a[i], a[(i + 1) % len(f)])
            n = nrm(n)
            if len(f) <= 4 or _conv(a, n): t = [[f[0], f[i], f[i + 1]] for i in range(1, len(f) - 1)]
            else: from mathutils.geometry import tessellate_polygon as tp; from mathutils import Vector; t = [[f[i] for i in q] for q in tp([[Vector(q) for q in a]])]; t = [q if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]]) @ n > 0 else q[::-1] for q in t]
            for q in t:
                if np.linalg.norm(np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])) > 1e-9: T.append(q); FN.append(n)
        T, FN = A(T), A(FN); ar = np.linalg.norm(np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]), axis=1); key = {}; inc = {}
        r = [tuple(np.round(q, 5)) for q in v]
        for i, q in enumerate(T):
            for c in q: inc.setdefault(r[c], []).append(i)
        cs = math.cos(math.radians(p['sm'])); N = np.zeros((len(T), 3, 3))
        for i, q in enumerate(T):
            for j, c in enumerate(q): k = A(inc[r[c]]); k = k[FN[k] @ FN[i] > cs]; N[i, j] = nrm((FN[k] * ar[k, None]).sum(0))
        L.append(dict(V=v[T], N=N, m=mats.index(p['m']), k=p['k']))
    if hide: _hide(L)
    first = {}; uniq = []; dup = []
    for i, l in enumerate(L):
        if l['k'] is not None and l['k'] in first: dup.append(i); l['src'] = first[l['k']]
        else: uniq.append(i); l['src'] = i; first.setdefault(l['k'], i) if l['k'] is not None else None
    Vv = np.concatenate([L[i]['V'] for i in uniq]); Nn = np.concatenate([L[i]['N'] for i in uniq]); mid = np.concatenate([np.full(len(L[i]['V']), L[i]['m']) for i in uniq]); off = np.cumsum([0] + [len(L[i]['V']) for i in uniq]); pos = dict(zip(uniq, off))
    q = np.round(np.concatenate([Vv.reshape(-1, 3), Nn.reshape(-1, 3) * .01, np.repeat(np.concatenate([np.full(len(L[i]['V']), i) for i in uniq]), 3)[:, None]], 1), 5); u, ix = np.unique(q, axis=0, return_inverse=True); F = ix.reshape(-1, 3).astype(np.uint32)
    at = xatlas.Atlas(); at.add_mesh(u[:, :3].astype(np.float32), F, nrmv(u[:, 3:6] * 100).astype(np.float32)); co = xatlas.ChartOptions(); co.normal_deviation_weight = 2.; co.max_cost = 3.; co.max_iterations = 2; po = xatlas.PackOptions(); po.padding = max(2, o.tex // 256); po.resolution = o.tex; po.bilinear = True; po.rotate_charts = True; at.generate(co, po); lo, hi = 1., None
    if at.width > o.tex * 1.02 or at.height > o.tex * 1.02 or at.atlas_count > 1:
        tpu = at.texels_per_unit
        for _ in range(12):
            tpu *= .94; po.texels_per_unit = tpu; a2 = xatlas.Atlas(); a2.add_mesh(u[:, :3].astype(np.float32), F, nrmv(u[:, 3:6] * 100).astype(np.float32)); a2.generate(co, po); at = a2
            if at.width <= o.tex and at.height <= o.tex and at.atlas_count <= 1: break
    vm, fi, uv = at[0]; W, H = at.width, at.height; UV = (uv * [W, H] / o.tex)[fi]; UV = np.clip(UV, 0, 1)                             # (T,3,2), y вниз
    allv = [L[i]['V'] for i in dup]; oc = None
    if allv: z = np.concatenate(allv).reshape(-1, 3); oc = (z, np.arange(len(z)).reshape(-1, 3))
    w = np.ones(len(Vv), bool); bk = bake(Vv.reshape(-1, 3), np.arange(len(Vv) * 3).reshape(-1, 3), np.stack([UV[..., 0], 1 - UV[..., 1]], -1), mid, Nn.reshape(-1, 3), oc, o.tex, spp)
    ID, at_ = raster(UV, None, np.concatenate([Vv, Nn], 2).astype(np.float32), o.tex); ok = ID >= 0; ao = bk['ao']; av = ao[..., 3] > .5; d, ii = ni.distance_transform_edt(~av, return_indices=True); ao = ao[ii[0], ii[1]]; ao = ao[ok]; q = Q(); q.P = at_[ok][:, :3].astype(np.float32); q.N = nrmv(at_[ok][:, 3:]); q.ao = np.clip(ao[:, 0], 0, 1); q.cav = np.clip(ao[:, 1] * 1.05, 0, 1); q.edge = ss(.004, .2, 1 - ao[:, 2]) * ss(.45, .8, q.cav); M = mid[ID[ok]]; e1, e2 = UV[:, 1] - UV[:, 0], UV[:, 2] - UV[:, 0]; q.px = float(np.sqrt(np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum() * o.tex ** 2 / np.linalg.norm(np.cross(Vv[:, 1] - Vv[:, 0], Vv[:, 2] - Vv[:, 0]), axis=1).sum())); q.z0 = Vv[..., 2].min(); q.z1 = Vv[..., 2].max(); C = np.zeros((len(M), 3), np.float32)
    for i, n in enumerate(mats):
        k = M == i
        if not k.any(): continue
        z = Q(); z.__dict__ = {a: (b[k] if isinstance(b, np.ndarray) else b) for a, b in q.__dict__.items()}; C[k] = (o.kw.get('mats', {}).get(n) or MATS[n])(z)
        if n not in ('lamp', 'glow', 'screen'): C[k] = crisp(C[k], z, .55 if 'glass' in n else 1.)
    al = np.ones(len(M), np.float32); C = C * (.5 + .5 * q.ao ** .8)[:, None] * 1.12
    for img, c, uu, vv, dep, op in o.dec:
        n = nrm(np.cross(uu, vv)); D = q.P - c; a, b = D @ uu / (uu @ uu), D @ vv / (vv @ vv); k = (abs(a) < 1) & (abs(b) < 1) & (abs(D @ n) < dep) & (q.N @ n > .35)
        if not k.any(): continue
        h, w_ = img.shape[:2]; s_ = [ni.map_coordinates(img[..., j], [(.5 - b[k] / 2) * (h - 1), (a[k] / 2 + .5) * (w_ - 1)], order=1) for j in range(4)]; wn = 1 - ss(.64, .72, noise(q.P[k], 14, 3) * .7 + noise(q.P[k], max(20., q.px / 4), 1) * .3) * .75; t = s_[3] * op * wn; C[k] = C[k] * (1 - t[:, None]) + np.stack(s_[:3], 1) * t[:, None] * (.55 + .45 * q.ao[k])[:, None]
    I = np.zeros((o.tex, o.tex, 3), np.float32); I[ok] = np.clip(C, 0, 1); d, ii = ni.distance_transform_edt(~ok, return_indices=True); I = I[ii[0], ii[1]]; I = np.clip(I + .4 * (I - cv2.GaussianBlur(I, (0, 0), 1.0)), 0, 1); T8 = (I * 255 + .5).astype(np.uint8); cv2.imwrite(f'{OUT}/{o.name}.jpg', T8[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    VV, NN, UU = [], [], []
    for i, l in enumerate(L): a = pos[l['src']]; b = a + len(L[l['src']]['V']); VV.append(l['V']); NN.append(l['N']); UU.append(UV[a:b])
    VV, NN, UU = map(np.concatenate, (VV, NN, UU)); save(o, VV, NN, UU); print(f'{o.name}: {len(VV)} тр., занято {ok.mean():.0%}, {time.time() - t0:.0f} с, размер {np.ptp(VV.reshape(-1, 3), 0).round(2)}', flush=True)
    if preview: look(o.name, VV, NN, UU, T8)
    return VV, NN, UU, T8
def nrmv(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def _conv(a, n): k = len(a); return all(np.cross(a[(i + 1) % k] - a[i], a[(i + 2) % k] - a[(i + 1) % k]) @ n > -1e-9 for i in range(k))
def _hide(L):
    """убрать то, чего не видно ни с одной стороны: лучи из точек треугольника наружу"""
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    V_ = np.concatenate([l['V'] for l in L]); b = BVHTree.FromPolygons([Vector(q) for q in V_.reshape(-1, 3)], [tuple(q) for q in np.arange(len(V_) * 3).reshape(-1, 3)]); rng = np.random.default_rng(1); D = nrmv(rng.normal(size=(60, 3))); vis = np.zeros(len(V_), bool); fn = nrmv(np.cross(V_[:, 1] - V_[:, 0], V_[:, 2] - V_[:, 0])); W = A([[.34, .33, .33], [.8, .1, .1], [.1, .8, .1], [.1, .1, .8], [.48, .48, .04], [.04, .48, .48], [.48, .04, .48]])
    for i in range(len(V_)):
        for w in W:
            p = w @ V_[i] + fn[i] * .0015
            for d in D:
                if d @ fn[i] < .12: continue
                h = b.ray_cast(Vector(p), Vector(d), .6)
                if h[0] is None: vis[i] = True; break
            if vis[i]: break
    o = 0; g = {}
    for l in L: l['vis'] = vis[o:o + len(l['V'])]; o += len(l['V']); 
    for l in L:
        if l['k'] is not None: g[l['k']] = g[l['k']] | l['vis'] if l['k'] in g and len(g[l['k']]) == len(l['vis']) else l['vis']
    for l in L: k = g[l['k']] if l['k'] is not None and len(g[l['k']]) == len(l['vis']) else l['vis']; l['V'], l['N'] = l['V'][k], l['N'][k]
    L[:] = [l for l in L if len(l['V'])]
def save(o, V_, N, U):
    """.dm: 'DM1', число треугольников; по углам: x,y,z (float, оси игры), нормаль (3 байта), u,v (uint16)"""
    P = np.stack([V_[..., 0], V_[..., 2], -V_[..., 1]], -1); Nn = np.stack([N[..., 0], N[..., 2], -N[..., 1]], -1); r = np.zeros(len(P) * 3, dtype=[('p', '>f4', 3), ('n', 'i1', 3), ('b', 'u1'), ('t', '>u2', 2)]); r['p'] = P.reshape(-1, 3); r['n'] = np.clip(np.round(Nn.reshape(-1, 3) * 127), -127, 127); r['t'] = np.clip(np.round(U.reshape(-1, 2) * 65535), 0, 65535); open(f'{OUT}/{o.name}.dm', 'wb').write(b'DM1\0' + struct.pack('>i', len(P)) + r.tobytes())
# ------------------------------------------------------------------ картинка-проверка: свой растеризатор (как в игре: краска × свет по нормали)
def look(name, V_, N, U, T, size=560, views=((-35, 18), (145, 22)), man=True):
    import ctypes; ims = []
    P = V_.reshape(-1, 3); c = (P.min(0) + P.max(0)) / 2; rad = np.linalg.norm(np.ptp(P, axis=0)) / 2
    for az, el in views:
        a, e = math.radians(az), math.radians(el); f = -A([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)]); r = nrm(np.cross(f, [0, 0, 1])); u = np.cross(r, f); X = (P - c) @ np.stack([r, u, f], 1); w, h = int(size * 1.35), size; X -= (X.max(0) + X.min(0)) / 2; s = min(w / np.ptp(X[:, 0]), h / np.ptp(X[:, 1])) * .96; xy = np.stack([X[:, 0] * s + w / 2, h / 2 - X[:, 1] * s], 1).reshape(-1, 3, 2); z = X[:, 2].reshape(-1, 3); n = N.reshape(-1, 3); sh = np.clip(.62 + .3 * n[:, 2] + .18 * (n @ nrm([-.5, -.8, .3])), .4, 1.1).reshape(-1, 3); I = np.full((h, w, 3), 176, np.uint8); Z = np.full((h, w), 1e9, np.float32); tex = T.shape[0]
        g = (xy[:, 1] - xy[:, 0]); g2 = xy[:, 2] - xy[:, 0]; ar = g[:, 0] * g2[:, 1] - g[:, 1] * g2[:, 0]
        for i in np.nonzero(ar < -1e-6)[0] if (ar < 0).mean() > .3 else []: _tri(I, Z, xy[i], z[i], U[i], sh[i], T, tex, ar[i])
        ims.append(I)
    cv2.imwrite(f'{OUT}/{name}_look.jpg', np.concatenate(ims, 1)[..., ::-1])
def _tri(I, Z, p, z, uv, sh, T, tex, d):
    h, w = Z.shape; x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int); x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w - 1), min(y1, h - 1)
    if x1 < x0 or y1 < y0: return
    X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); b = ((X - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (Y - p[0, 1])) / d; c = ((p[1, 0] - p[0, 0]) * (Y - p[0, 1]) - (X - p[0, 0]) * (p[1, 1] - p[0, 1])) / d; a = 1 - b - c; k = (a >= -1e-4) & (b >= -1e-4) & (c >= -1e-4)
    if not k.any(): return
    q = a * z[0] + b * z[1] + c * z[2]; zz = Z[y0:y1 + 1, x0:x1 + 1]; k &= q < zz; zz[k] = q[k]; u = a[k, None] * uv[0] + b[k, None] * uv[1] + c[k, None] * uv[2]; t = T[np.clip((u[:, 1] * tex).astype(int), 0, tex - 1), np.clip((u[:, 0] * tex).astype(int), 0, tex - 1)]; I[y0:y1 + 1, x0:x1 + 1][k] = np.clip(t * (a * sh[0] + b * sh[1] + c * sh[2])[k, None], 0, 255)
# ------------------------------------------------------------------ общие узлы
def line(o, a, b, n, w=.012, c=(.03, .03, .03), op=.85, depth=.05):
    a, b = A(a, float), A(b, float); u = (b - a) / 2; v = nrm(np.cross(n, u)) * w / 2; i = np.ones((4, 4, 4), np.float32); i[..., :3] = c; return o.decal(i, (a + b) / 2, u, v, depth, op)
def lines(o, P, n, close=False, **k):
    for a, b in zip(P, P[1:] + (P[:1] if close else [])): line(o, a, b, n, **k)
def patch(o, c, u, v, colr, op=1., depth=.05, soft=0):
    i = np.ones((16, 16, 4), np.float32); i[..., :3] = col(colr) if isinstance(colr, str) else colr
    if soft: g = np.linspace(-1, 1, 16); i[..., 3] = np.clip((1 - np.hypot(*np.meshgrid(g, g))) / soft, 0, 1)
    return o.decal(i, c, u, v, depth, op)
def tire(c, r, w, kind='off'):
    """покрышка: рисунок протектора по углу вокруг оси x"""
    c = A(c, float); base = flat('242322', .12, 40, .75, .25)
    def f(q):
        k = base(q); d = q.P - c; rr = np.hypot(d[:, 1], d[:, 2]); a = np.arctan2(d[:, 2], d[:, 1]); x = d[:, 0] / (w / 2); out = ss(.86, .9, rr / r)
        if kind == 'off': t = (a / (2 * np.pi) * 18 + abs(x) * .55 + (x > 0) * .5) % 1; g = ss(.0, .06, abs(t - .5) - .27) * ss(.9, .97, rr / r + .05)
        else: g = np.maximum(ss(.35, .5, np.cos(x * 14)), ss(.75, .9, np.cos(a * 60 + x * 6)) * .6) * ss(.95, .99, rr / r)
        rib = ss(.7, .9, np.cos(rr / r * 60)) * (rr / r < .9) * .25; return k * (1 - g * .72 * out - rib)[:, None]
    return f
def wheel(o, c, r=.55, w=.3, rim='rim', ty='tire', key='wheel', side=1, bolts=8, dish=.05, flat_=0, rr=.56, n=22):
    """колесо; наружная сторона — side·x"""
    with o.at(c, None if side > 0 else R(0, 0, 180)):
        with o.key(key):
            h = w / 2; s = r * rr; o.lathe(ty, (-h, 0, 0), (1, 0, 0), [(.02, s), (0, s + .03), (0, r * .86), (w * .12, r * .985), (w * .28, r), (w * .72, r), (w * .88, r * .985), (w, r * .86), (w, s + .03), (w - .02, s)], n, caps=False, sm=50)
            o.lathe(rim, (-h, 0, 0), (1, 0, 0), [(w - .02, s), (w - dish - .08, s * .9), (w - dish - .06, s * .62), (w - dish, s * .55), (w - dish + .03, s * .42), (w - dish + .03, s * .3), (w - dish + .09, s * .26), (w - dish + .1, 0)], 14, caps=False, sm=40); o.lathe(rim, (-h, 0, 0), (1, 0, 0), [(.1, 0), (.1, s * .8), (.02, s)][::1], 14, caps=False)
            for i in range(bolts): a = i * 2 * math.pi / bolts; o.cyl('metal', (h - dish + .005, math.cos(a) * s * .48, math.sin(a) * s * .48), (h - dish + .045, math.cos(a) * s * .48, math.sin(a) * s * .48), .018, 5)
def sag(P, k=.0): return P
MATS.update(metal=metal('6e6a62', .5), dark=flat('1b1a19', .15, 25, .5), black=flat('0b0b0b', .1, 25, .2, 0), rubber=flat('201f1e', .12, 30, .6), rust=rusty(), chrome=metal('a5a49e', .22, .35), glass=glass(), alu=metal('9a9a96', .08, .45), lamp=flat('c9c6b4', .1, 20, .5), red=flat('7a1d14', .1, 20, .45), orange=flat('b0601c', .1, 20, .45), seat=fabric('3b3128', dirt=.6), brown=fabric('4c3524', dirt=.6), wood=wood('8a6a45', 0, .14), brass=metal('9c7a3c', .1, .4))
def ring(pts):
    """половина сечения (x≥0 снизу вверх, x=0 в начале и конце) → полный обход"""
    return [(x, y, z) for x, y, z in pts] + [(-x, y, z) for x, y, z in pts[::-1] if x > 1e-6]
def rrect(x0, x1, y0, y1, z, r=.06, n=3):
    out = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(n + 1): a = math.radians(a0 + 90 * i / n); out.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    return out
