"""gunkit — набор для своих пушек TACZ в стиле сборки «Escape from Zone».

Как сделать новую пушку (смотри zone_guns.py как пример):
  1. G = Gun(); skeleton(G, 'ak74m')  — кости как у автоматов TACZ: работают анимации, руки и прицеливание tacz:ak74m.
  2. Детали из готовых блоков:  receiver(G, grip_mat) — ствольная коробка АК-типа с рукоятью;
     suppressor(G, mat, длина_цевья, деревянное?) — интегрированный глушитель с цевьём; mag(G, патронов) — стальной магазин.
     Свои детали — примитивами:  G.cyl(кость, 'z'|'x', центр, радиус, от, до, материал, 8|16)  — цилиндр;
     G.rprism(кость, 'z'|'y', u0, u1, v0, v1, от, до, материал, радиус_скругления)  — скруглённый брусок;
     G.box(...)  — простой брусок (faces={'east': 'наклейка'} — своя картинка на грань).
  3. Размеры — в единицах модели (1 ед. ≈ 22 мм у настоящего оружия: mm(875) → длина «Вала»).
     Ось канала ствола y = 8.5, дуло в сторону −z, приклад в +z, линия прицела y ≈ 10.82 (iron_view).
  4. Материалы атласа: steel, magst, tube, sup, poly, wood, wood2, rubber, brass (гильза), tip (носик пули).
     Новый материал — region(...) в разделе текстур (потёртости, ржавчина, грязь — общие функции).
  5. write_pack(папка, {id: Spec(G, имя, описание, патронов, режимы, rpm, урон, разброс_в_прицеле, ...)})
     собирает пак: модели, общую текстуру, значки, данные TACZ, патрон 9×39, рецепты, языки и превью /tmp/guns_prev.png.
  6. preview(G) — быстрый просмотр одной пушки; from_geo(путь) — взять модель, поправленную в Blockbench, и собрать её тем же write_pack.
"""
import json, math, os, sys
import numpy as np, cv2
from dataclasses import dataclass, field

NS = 'zone'
def mm(v): return v / 22.0
TW = 1024
rng = np.random.default_rng(3)

# ================= текстура-атлас 1024×1024: реальные покрытия с износом =================
def noise(sig, seed, shape):
    w = np.random.default_rng(seed).random(shape).astype(np.float32); t = cv2.GaussianBlur(w, (0, 0), sig)
    return (t - t.min()) / (np.ptp(t) + 1e-6)
def fbm(seed, shape, sigs=(1, 3, 9, 27), wts=(.15, .25, .3, .3)):
    return sum(noise(sg, seed * 7 + i, shape) * wt for i, (sg, wt) in enumerate(zip(sigs, wts)))
ATL = np.zeros((TW, TW, 4), np.float32); ATL[..., 3] = 255
REG = {}
def scratches(img, r, n, col, ln=(6, 40), wid=1, along=None, a=.55, mask=None):
    h, w = img.shape[:2]; lay = np.zeros((h, w), np.float32)
    for _ in range(n):
        x, y = r.uniform(0, w), r.uniform(0, h); L = r.uniform(*ln)
        ang = (along if along is not None else r.uniform(0, math.pi)) + r.normal(0, .25)
        pts = [(x, y)]
        for k in range(4):                                     # чуть кривые царапины
            ang += r.normal(0, .08); x += math.cos(ang) * L / 4; y += math.sin(ang) * L / 4; pts.append((x, y))
        cv2.polylines(lay, [np.int32(pts)], False, float(r.uniform(.4, 1)), wid, cv2.LINE_AA)
    if mask is not None: lay *= np.clip((mask - .35) / .3, 0, 1)
    lay = np.clip(lay, 0, 1)[..., None] * a
    return img * (1 - lay) + np.array(col, np.float32) * lay
def cuts(img, r, n, base):
    """порезы и забоины: тёмная бороздка с блестящей кромкой"""
    h, w = img.shape[:2]
    for _ in range(n):
        x, y = r.uniform(0, w), r.uniform(0, h); L = r.uniform(4, 14); ang = r.uniform(0, math.pi)
        p0 = (int(x), int(y)); p1 = (int(x + math.cos(ang) * L), int(y + math.sin(ang) * L))
        cv2.line(img, (p0[0], p0[1] + 1), (p1[0], p1[1] + 1), tuple(float(c) for c in np.array(base) * 2.6 + 30), 1, cv2.LINE_AA)
        cv2.line(img, p0, p1, tuple(float(c) * .55 for c in base), 1, cv2.LINE_AA)
    return img
def rust(img, r, seed, amt):
    h, w = img.shape[:2]; m = fbm(seed, (h, w), (1, 2, 5, 12), (.2, .3, .3, .2))
    sp = np.clip((m - (1 - amt)) / .08, 0, 1)[..., None]
    col = np.array([112, 62, 38], np.float32) * (.7 + .6 * noise(1, seed + 5, (h, w))[..., None])   # BGR: ржаво-коричневый
    img = img * (1 - sp * .85) + col * sp * .85
    halo = np.clip((m - (1 - amt * 1.8)) / .1, 0, 1)[..., None] * .25                               # рыжий ореол
    return img * (1 - halo) + np.array([120, 72, 42], np.float32) * halo
def dirt(img, seed, amt, col=(66, 60, 52)):
    h, w = img.shape[:2]; m = np.clip((fbm(seed, (h, w), (2, 6, 18, 40)) - (.55 - amt)) / .3, 0, 1)[..., None] * .55
    img = img * (1 - m) + np.array(col, np.float32) * m
    dust = (noise(.6, seed + 3, (h, w)) > .82)[..., None] * (noise(10, seed + 4, (h, w)) > .5)[..., None]
    return img * (1 - dust * .3) + np.array([138, 130, 118], np.float32) * dust * .3
def region(name, x0, y0, x1, y1, kind, seed):
    h, w = y1 - y0, x1 - x0; r = np.random.default_rng(seed)
    if kind in ('steel', 'magst', 'tube', 'sup'):          # фосфатированная / воронёная сталь
        base = {'steel': (46, 46, 44), 'magst': (40, 42, 43), 'tube': (50, 50, 48), 'sup': (44, 43, 46)}[kind]
        f = fbm(seed, (h, w)); img = np.array(base, np.float32) * (.82 + .36 * f[..., None])
        img *= (.92 + .16 * noise(.5, seed + 1, (h, w)))[..., None]                         # зерно фосфата
        if kind == 'sup':                                                                   # побежалость от нагрева
            g = np.linspace(1, 0, w)[None, :, None] * fbm(seed + 9, (h, w))[..., None]
            img = img * (1 - g * .35) + np.array([62, 54, 74], np.float32) * g * .35
        wear = np.clip((fbm(seed + 2, (h, w), (1, 3, 8, 20)) - .62) / .1, 0, 1)[..., None]  # вытертый до металла
        img = img * (1 - wear * .7) + np.array([118, 122, 124], np.float32) * (.8 + .4 * noise(.7, seed + 6, (h, w))[..., None]) * wear * .7
        img = scratches(img, r, w * h // 700, (150, 155, 158), (5, 30), 1, a=.35, mask=fbm(seed + 21, (h, w), (4, 12, 30, 60)))
        img = scratches(img, r, w * h // 4000, (170, 175, 178), (20, 70), 1, along=0, a=.45, mask=fbm(seed + 22, (h, w), (4, 12, 30, 60)))
        img = cuts(img, r, w * h // 12000, base)
        img = rust(img, r, seed + 11, .16 if kind != 'tube' else .22)
        img = dirt(img, seed + 13, .2, (58, 56, 52))
    elif kind in ('poly', 'magpoly'):                      # полимер с мелкой фактурой, потёртости белесые
        base = (34, 35, 33) if kind == 'poly' else (46, 36, 32); f = fbm(seed, (h, w)); img = np.array(base, np.float32) * (.85 + .3 * f[..., None])
        img *= (.88 + .24 * noise(.6, seed + 1, (h, w)))[..., None]
        sc = np.clip((fbm(seed + 2, (h, w), (1, 2, 6, 15)) - .64) / .08, 0, 1)[..., None]
        img = img * (1 - sc * .5) + np.array([78, 80, 80], np.float32) * sc * .5
        img = scratches(img, r, w * h // 900, (88, 90, 90), (4, 22), 1, a=.4, mask=fbm(seed + 21, (h, w), (4, 12, 30, 60)))
        img = cuts(img, r, w * h // 15000, base)
        img = dirt(img, seed + 13, .32, (62, 54, 42))
    elif kind in ('wood', 'wood2'):                        # берёза/бук под лаком, лак протёрт, вмятины
        base = (118, 70, 36) if kind == 'wood' else (96, 56, 30)
        yy = np.arange(h)[:, None].astype(np.float32); warp = fbm(seed, (h, w), (2, 8, 25, 60)) * 30
        fq = .22 + .3 * noise(40, seed + 7, (h, w)); gr = (np.sin((yy + warp) * fq) * .5 + .5) ** 1.6; fine = cv2.GaussianBlur(np.random.default_rng(seed).random((h, w)).astype(np.float32), (0, 0), sigmaX=6, sigmaY=.4)
        fine = (fine - fine.min()) / (np.ptp(fine) + 1e-6)
        img = np.array(base, np.float32) * (.7 + .3 * gr[..., None] + .35 * fine[..., None])
        knots = np.clip((noise(14, seed + 3, (h, w)) - .82) / .1, 0, 1)[..., None]; img *= (1 - knots * .45)
        varn = np.clip((fbm(seed + 2, (h, w), (2, 5, 12, 30)) - .6) / .12, 0, 1)[..., None]      # стёртый лак — светлее и матовее
        img = img * (1 - varn * .45) + np.array([150, 112, 76], np.float32) * varn * .45
        img = scratches(img, r, w * h // 1000, (178, 136, 96), (5, 25), 1, a=.45, mask=fbm(seed + 21, (h, w), (4, 12, 30, 60)))
        for _ in range(w * h // 6000):                                                     # вмятины
            cx, cy = int(r.uniform(0, w)), int(r.uniform(0, h)); rr = int(r.uniform(2, 5))
            cv2.ellipse(img, (cx, cy), (rr + 1, rr), r.uniform(0, 180), 0, 360, tuple(float(c) * .7 for c in base), -1, cv2.LINE_AA)
        img = cuts(img, r, w * h // 10000, base)
        img = dirt(img, seed + 13, .3, (50, 40, 30))
    elif kind == 'case':                                   # стальная лакированная гильза 9×39 (зелёно-коричневый лак)
        img = np.array([96, 86, 48], np.float32) * (.8 + .4 * fbm(seed, (h, w))[..., None])
        img = scratches(img, r, w * h // 120, (160, 150, 120), (3, 10), 1, a=.4)
    elif kind == 'tip':
        img = np.array([24, 24, 26], np.float32) * (.8 + .4 * fbm(seed, (h, w))[..., None])
    else:                                                  # резина затыльника
        img = np.array([26, 26, 27], np.float32) * (.8 + .4 * fbm(seed, (h, w))[..., None])
        for yy in range(0, h, 6): img[yy:yy + 2] *= .6                                     # рифление
        img = dirt(img, seed + 13, .35, (70, 62, 50))
    ATL[y0:y1, x0:x1, :3] = np.clip(img, 0, 255); REG[name] = (x0, y0, x1, y1)
region('steel',   0,   0, 512, 256, 'steel', 1)
region('poly',  512,   0, 1024, 256, 'poly', 2)
region('wood',    0, 256, 512, 448, 'wood', 3)
region('wood2', 512, 256, 1024, 448, 'wood2', 4)
region('sup',     0, 448, 512, 640, 'sup', 5)
region('magst', 512, 448, 1024, 640, 'magst', 6)
region('tube',    0, 640, 256, 768, 'tube', 7)
region('brass', 256, 640, 384, 704, 'case', 8)
region('tip',   384, 640, 448, 704, 'tip', 9)
region('rubber', 448, 640, 576, 704, 'rubber', 10)
region('magpoly', 0, 800, 512, 1024, 'magpoly', 11)
# наклейки на крупные грани: заклёпки ствольной коробки, штамповка крышки
def decal(name, x0, y0, x1, y1, src, seed, draw):
    sx0, sy0, sx1, sy1 = REG[src]; ATL[y0:y1, x0:x1] = ATL[sy0:sy0 + (y1 - y0), sx0 + 13:sx0 + 13 + (x1 - x0)]
    img = ATL[y0:y1, x0:x1, :3].copy(); draw(img); ATL[y0:y1, x0:x1, :3] = np.clip(img, 0, 255); REG[name] = (x0, y0, x1, y1)
def rivet(img, x, y, rr=4):
    cv2.circle(img, (x + 1, y + 1), rr, (22, 22, 22), -1, cv2.LINE_AA); cv2.circle(img, (x, y), rr, (92, 94, 95), -1, cv2.LINE_AA)
    cv2.circle(img, (x - 1, y - 1), max(1, rr // 2), (150, 152, 154), -1, cv2.LINE_AA)
def d_lower(img):                                          # 12.1×1.55 ед. → 242×31 текс.
    h, w = img.shape[:2]
    for x in (14, 30, 46): rivet(img, x, h // 2, 3)       # передний вкладыш
    for x in (w - 40, w - 22): rivet(img, x, h // 2, 3)   # задний вкладыш
    cv2.line(img, (60, 3), (60, h - 3), (25, 25, 25), 1, cv2.LINE_AA); cv2.line(img, (w - 52, 3), (w - 52, h - 3), (25, 25, 25), 1, cv2.LINE_AA)
    for x in range(70, w - 60, 30): cv2.line(img, (x, h - 4), (x + 18, h - 4), (60, 62, 62), 1, cv2.LINE_AA)
def d_cover(img):                                          # крышка: продольные выштамповки
    h, w = img.shape[:2]
    for y in (h // 3, 2 * h // 3):
        cv2.line(img, (10, y + 1), (w - 10, y + 1), (20, 20, 20), 2, cv2.LINE_AA); cv2.line(img, (10, y - 1), (w - 10, y - 1), (95, 97, 98), 1, cv2.LINE_AA)
decal('lower_side', 576, 640, 832, 672, 'steel', 1, d_lower)
decal('cover_side', 576, 672, 832, 720, 'steel', 2, d_cover)
decal('lower_side2', 576, 720, 832, 752, 'steel', 3, d_lower)
decal('cover_side2', 576, 752, 832, 800, 'steel', 4, d_cover)
def d_mag(img):                                            # боковина магазина 6Л24: выштамповка-«змейка»
    h, w = img.shape[:2]; n = 7; xs = np.linspace(w * .14, w * .86, n); y0, y1 = int(h * .12), int(h * .86)
    pts = []
    for i, x in enumerate(xs):
        a, b = (y0, y1) if i % 2 == 0 else (y1, y0); pts += [(int(x), a), (int(x), b)]
    for off, col, th in ((2, (70, 60, 56), 5), (0, (16, 13, 12), 5)):
        cv2.polylines(img, [np.int32([(x + off, y + off) for x, y in pts])], False, col, th, cv2.LINE_AA)
    cv2.rectangle(img, (0, 0), (w - 1, 6), (24, 20, 18), -1)
decal('mag_side', 832, 640, 960, 864, 'magpoly', 5, d_mag)

PX = 20.0  # текселей на единицу модели
def uvface(mat, a, b, k):
    x0, y0, x1, y1 = REG[mat]
    if mat.endswith('_side') or mat.endswith('_side2') or mat == 'mag_side': return {'uv': [float(x0), float(y0)], 'uv_size': [float(x1 - x0), float(y1 - y0)]}
    w, h = min(x1 - x0 - 1, max(1, a * PX)), min(y1 - y0 - 1, max(1, b * PX))
    r = np.random.default_rng(k)
    return {'uv': [float(x0 + r.integers(0, max(1, int(x1 - x0 - w)))), float(y0 + r.integers(0, max(1, int(y1 - y0 - h))))], 'uv_size': [round(w, 2), round(h, 2)]}

# ================= геометрия =================
class Gun:
    def __init__(s): s.bones = {}; s.order = []; s.k = 0; s.prims = {}
    def _mark(s, bone, start, prim):
        """кубики, из которых собран примитив, помечаются — в сглаженной модели их заменит настоящий цилиндр/призма"""
        for c in s.bones[bone]['cubes'][start:]: c['_prim'] = True
        s.prims.setdefault(bone, []).append(prim)
    def bone(s, name, parent=None, pivot=(0, 0, 0)):
        if name not in s.bones:
            s.bones[name] = {'name': name, 'pivot': list(pivot), 'cubes': []}
            if parent: s.bones[name]['parent'] = parent
            s.order.append(name)
        return s.bones[name]
    def box(s, bone, a, b, mat, rot=None, piv=None, faces=None):
        x0, y0, z0 = a; x1, y1, z1 = b; sx, sy, sz = x1 - x0, y1 - y0, z1 - z0; s.k += 6
        c = {'origin': [round(x0, 4), round(y0, 4), round(z0, 4)], 'size': [round(sx, 4), round(sy, 4), round(sz, 4)],
             'uv': {'north': uvface(mat, sx, sy, s.k), 'south': uvface(mat, sx, sy, s.k + 1), 'east': uvface(mat, sz, sy, s.k + 2),
                    'west': uvface(mat, sz, sy, s.k + 3), 'up': uvface(mat, sx, sz, s.k + 4), 'down': uvface(mat, sx, sz, s.k + 5)}}
        for f, m in (faces or {}).items(): c['uv'][f] = uvface(m, 1, 1, 0)
        if rot: c['rotation'] = list(rot); c['pivot'] = list(piv)
        s.bones[bone]['cubes'].append(c)
    def rbox(s, bone, a, b, mat, rot, piv):
        """(устар.)"""
        s.box(bone, a, b, mat, rot, piv)
    def cyl(s, bone, axis, c, r, l0, l1, mat, n=16):
        """цилиндр: n=8 или 16 граней; r — до грани; axis 'z' / 'x'; c — центр в двух других осях"""
        st = len(s.bones[bone]['cubes'])
        t = r * math.tan(math.pi / n); steps = [0, 45] if n == 8 else [0, 22.5, 45, 67.5]
        for ang in steps:
            for (hu, hv) in ((r, t), (t, r)):
                if axis == 'z':
                    cx, cy = c; a, b = (cx - hu, cy - hv, l0), (cx + hu, cy + hv, l1); rot = [0, 0, ang]; piv = [cx, cy, (l0 + l1) / 2]
                else:
                    cy, cz = c; a, b = (l0, cy - hu, cz - hv), (l1, cy + hu, cz + hv); rot = [ang, 0, 0]; piv = [(l0 + l1) / 2, cy, cz]
                s.box(bone, a, b, mat, rot if ang else None, piv if ang else None)
        s._mark(bone, st, {'type': 'cyl', 'axis': axis, 'c': tuple(c), 'r': r, 'l0': l0, 'l1': l1, 'mat': mat})
    def rprism(s, bone, axis, u0, u1, v0, v1, l0, l1, mat, cr):
        """скруглённый брусок вдоль оси (z или y): сечение u×v (z: u=x,v=y; y: u=x,v=z), радиус скругления cr (по 8-гранной дуге)"""
        cr = min(cr, (u1 - u0) / 2 - 1e-3, (v1 - v0) / 2 - 1e-3)
        st = len(s.bones[bone]['cubes'])
        s.prims.setdefault(bone, []).append({'type': 'rprism', 'axis': axis, 'u0': u0, 'u1': u1, 'v0': v0, 'v1': v1, 'l0': l0, 'l1': l1, 'mat': mat, 'cr': cr})
        def B(uu0, uu1, vv0, vv1, rot=None, piv=None):
            if axis == 'z': s.box(bone, (uu0, vv0, l0), (uu1, vv1, l1), mat, rot, piv)
            else: s.box(bone, (uu0, l0, vv0), (uu1, l1, vv1), mat, rot, piv)
        B(u0, u1, v0 + cr, v1 - cr); B(u0 + cr, u1 - cr, v0, v1)
        if cr < 0.02:
            for c in s.bones[bone]['cubes'][st:]: c['_prim'] = True
            return
        t = cr * math.tan(math.pi / 8)
        for pu, pv in ((u0 + cr, v0 + cr), (u1 - cr, v0 + cr), (u0 + cr, v1 - cr), (u1 - cr, v1 - cr)):
            for (hu, hv) in ((cr, t), (t, cr)):
                if axis == 'z': B(pu - hu, pu + hu, pv - hv, pv + hv, [0, 0, 45], [pu, pv, (l0 + l1) / 2])
                else: B(pu - hu, pu + hu, pv - hv, pv + hv, [0, 45, 0], [pu, (l0 + l1) / 2, pv])
        for c in s.bones[bone]['cubes'][st:]: c['_prim'] = True
    def prof(s, bone, pts, x0, x1, mat, b=0.1, smooth=1):
        """плита по контуру: pts — многоугольник (z, y) в координатах модели, толщина по x от x0 до x1, фаска-скругление b.
        В сглаженной модели — настоящий контур со скруглёнными краями; в кубиках (значки) — полосы по контуру."""
        P = [tuple(map(float, p)) for p in pts]
        for _ in range(smooth):                                      # Чайкин: мягкие углы
            Q = []
            for i in range(len(P)):
                a, c = P[i], P[(i + 1) % len(P)]
                Q += [(0.75 * a[0] + 0.25 * c[0], 0.75 * a[1] + 0.25 * c[1]), (0.25 * a[0] + 0.75 * c[0], 0.25 * a[1] + 0.75 * c[1])]
            P = Q
        st = len(s.bones[bone]['cubes'])
        ys = [p[1] for p in P]; ya, yb = min(ys), max(ys); nb = max(2, min(10, int((yb - ya) / 0.35)))
        for k in range(nb):                                          # кубики-полосы для значков
            yc = ya + (k + 0.5) * (yb - ya) / nb; xs = []
            for i in range(len(P)):
                (za, y0_), (zb, y1_) = P[i], P[(i + 1) % len(P)]
                if (y0_ - yc) * (y1_ - yc) < 0: xs.append(za + (yc - y0_) / (y1_ - y0_) * (zb - za))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                if xs[j + 1] - xs[j] > 0.02: s.box(bone, (x0, ya + k * (yb - ya) / nb, xs[j]), (x1, ya + (k + 1) * (yb - ya) / nb, xs[j + 1]), mat)
        s._mark(bone, st, {'type': 'prof', 'pts': P, 'x0': x0, 'x1': x1, 'mat': mat, 'b': b})
    def tilt(s, parent, name, pivot, rx=0.0, ry=0.0):
        """дочерняя кость с наклоном (градусы, как в TACZ: rx>0 поднимает то, что сзади пивота): для наклонных трубок, затыльников"""
        b = s.bone(name, parent, pivot); b['rotation'] = [rx, ry, 0]; return name
    def geo(s):
        return {'format_version': '1.12.0', 'minecraft:geometry': [{
            'description': {'identifier': 'geometry.unknown', 'texture_width': TW, 'texture_height': TW,
                            'visible_bounds_width': 4, 'visible_bounds_height': 3, 'visible_bounds_offset': [0, 0.5, 0]},
            'bones': [{k: v for k, v in s.bones[n].items() if k != 'cubes' or v} for n in s.order]}]}

def skeleton(G, body, sight_y=10.82):
    """sight_y — высота линии прицеливания (верх мушки и прорези целика)"""
    """иерархия костей как у автоматов TACZ (имена нужны анимациям)"""
    G.bone('root', None, (0, 7.3, 2.3)); G.bone('ak74_default', 'root', (0, 7.3, 2.3))
    G.bone('mag_and_lefthand', 'ak74_default', (0, 3.4, -3.5)); G.bone('mag_and_bullet', 'mag_and_lefthand', (0, 3.4, -3.5))
    G.bone('magazine', 'mag_and_bullet', (0, 3.4, -3.5)); G.bone('bullet_in_mag', 'magazine', (0, 6.9, -3.2))
    G.bone('mag_standard', 'magazine', (0, 4, -3.8)); G.bone('bullet', 'mag_and_bullet', (0, 6.9, -3.2))
    G.bone('lefthand', 'mag_and_lefthand', (-6, 19, 0)); G.bone('lefthand_pos', 'lefthand', (0, 8, 0))
    G.bone('gun_and_righthand', 'ak74_default', (0, 7.3, 2.3)); G.bone(body, 'gun_and_righthand', (0, 7.3, 2.3))
    for n, pv in (('barrel', (0, 8.5, -6)), ('handguard_default', (0, 8.5, -9)), ('gun_body', (0, 0, -6)), ('lower', (0, 7, 0)),
                  ('selector', (0.95, 8.5, 0)), ('bolt', (1, 9, -4)), ('mag_release', (0, 5.8, -1.6)), ('stock_default', (0, 7.6, 5.7)),
                  ('muzzle_default', (0, 8.5, -24)), ('mount', (0, 9, 0)), ('sight', (0, 0, -6)), ('cover', (0, 9, 0)), ('grip', (0, 5, 3))):
        G.bone(n, body, pv)
    G.bone('lower', 'gun_body'); G.bone('cover', 'sight'); G.bone('grip', 'sight')
    G.bone('bullet_in_barrel', 'bolt', (0, 8.6, -6.6))
    G.bone('positioning2', body, (0, 7, -1.4))
    for n, pv in (('muzzle_flash', (0, 8.5, -25)), ('muzzle_pos', (0, 8.5, -24.2)), ('laser_pos', (-1.3, 8.5, -14)), ('scope_pos', (0, 10.7, 1.9)),
                  ('stock_pos', (0, 7.7, 8)), ('grip_pos', (0, 7.2, -12)), ('shell', (-0.2, 8.9, -4))):
        G.bone(n, 'positioning2', pv)
    G.bone('additional_magazine', body, (0, 3.4, -3.5)); G.bone('constraint', body, (0, 7.75, -3))
    G.bone('righthand', 'gun_and_righthand', (6, 19, 0)); G.bone('righthand_pos', 'righthand', (0, 8, 0))
    G.bone('camera', None, (3.3, 12.6, 11.5)); G.bone('views', None, (0, 0, 0))
    for n, pv in (('idle_view', (3.3, 12, 11.5)), ('iron_view', (0, sight_y, 9.5)), ('refit_view', (25.5, 9, -7)), ('refit_muzzle_view', (12, 9, -33)),
                  ('refit_stock_view', (12, 7, 10)), ('refit_scope_view', (10, 12, 9)), ('refit_extended_mag_view', (8.5, 1.3, 0.8)),
                  ('refit_grip_view', (11, 6, -11)), ('refit_laser_view', (-7, 6.5, -21))):
        G.bone(n, 'views', pv)
    VROT = {'idle_view': [0, 0, 2.5], 'refit_view': [0, 89.9, 0], 'refit_muzzle_view': [0, 120, 0], 'refit_stock_view': [0, 90, 0],
            'refit_scope_view': [0, 50, 0], 'refit_extended_mag_view': [-15, 63.76, 0], 'refit_grip_view': [0, 90, 0], 'refit_laser_view': [-15, -135, 0]}
    for n, r in VROT.items(): G.bones[n]['rotation'] = r                 # поворот камеры экрана модификаций (как у TACZ)
    G.bones['laser_pos']['rotation'] = [0, 0, -90]
    for hand, x0 in (('lefthand_pos', -8), ('righthand_pos', 4)):     # место руки игрока (как у оружия TACZ)
        G.bones[hand]['cubes'].append({'origin': [x0, 8, -2], 'size': [4, 12, 4], 'uv': {
            'north': {'uv': [0, 0], 'uv_size': [4, 12]}, 'east': {'uv': [4, 0], 'uv_size': [4, 12]}, 'south': {'uv': [8, 0], 'uv_size': [4, 12]},
            'west': {'uv': [0, 12], 'uv_size': [4, 12]}, 'up': {'uv': [16, 13], 'uv_size': [4, 4]}, 'down': {'uv': [16, 21], 'uv_size': [4, -4]}}})
    G.bone('positioning', None, (0, 0, 0))
    for n, pv in (('fixed', (1.35, 6.8, 0.98)), ('ground', (0, -4, -2)), ('thirdperson_hand', (0, 6.76, 2.24))): G.bone(n, 'positioning', pv)
    G.bones['fixed']['rotation'] = [0, 90, 0]

def receiver(G, grip_mat, rear_sight=True):
    rp = G.rprism
    rp('cover', 'z', -0.9, 0.9, 8.0, 10.15, -5.6, 5.4, 'steel', 0.6)              # крышка ствольной коробки, скруглённый верх
    G.box('cover', (-0.905, 8.1, -5.5), (0.905, 9.5, 5.3), 'steel', faces={'east': 'cover_side', 'west': 'cover_side2'})
    rp('cover', 'z', -0.92, 0.92, 8.6, 8.75, -5.0, 5.0, 'steel', 0.05)              # рёбра штамповки
    if rear_sight:
        rp('cover', 'z', -0.55, 0.55, 9.9, 10.75, -5.75, -4.35, 'steel', 0.25)      # колодка целика
        rp('cover', 'z', -0.5, -0.1, 10.7, 11.05, -5.6, -4.5, 'steel', 0.08)        # целик с прорезью
        rp('cover', 'z', 0.1, 0.5, 10.7, 11.05, -5.6, -4.5, 'steel', 0.08)
    rp('lower', 'z', -0.96, 0.96, 6.55, 8.1, -6.3, 5.8, 'steel', 0.3)               # нижняя часть коробки
    G.box('lower', (-0.965, 6.75, -6.1), (0.965, 7.9, 5.6), 'steel', faces={'east': 'lower_side', 'west': 'lower_side2'})
    rp('lower', 'z', -0.86, 0.86, 5.7, 6.6, -5.0, -1.8, 'steel', 0.2)               # горловина магазина
    G.cyl('lower', 'x', (5.0, 1.0), 0.13, -0.2, 0.2, 'steel', 8)                    # спусковая скоба: петля
    G.box('lower', (-0.2, 4.87, -0.6), (0.2, 5.13, 1.1), 'steel')
    G.box('lower', (-0.2, 5.0, -0.7), (0.2, 6.6, -0.45), 'steel')
    G.cyl('lower', 'x', (5.0, -0.57), 0.13, -0.2, 0.2, 'steel', 8)
    rp('lower', 'y', -0.13, 0.13, 0.25, 0.55, 5.5, 6.6, 'steel', 0.1)               # спуск
    rp('lower', 'y', -0.13, 0.13, 0.4, 0.7, 5.25, 5.6, 'steel', 0.1)
    for i in range(14):                                                             # пистолетная рукоять: плавный наклон назад
        y1 = 6.6 - i * 0.34; y0 = y1 - 0.36; dz = i * 0.1; bulge = 0.08 * math.sin(i / 13 * math.pi)
        rp('grip', 'y', -0.66 - bulge, 0.66 + bulge, 2.05 + dz, 3.95 + dz + bulge, y0, y1, grip_mat, 0.5)
    rp('grip', 'y', -0.72, 0.72, 3.25, 5.55, 1.7, 1.95, grip_mat, 0.55)             # затыльник рукояти
    rp('selector', 'z', 0.95, 1.07, 8.2, 8.75, -4.7, 1.4, 'steel', 0.2)            # переводчик
    rp('selector', 'z', 0.95, 1.12, 7.9, 8.45, 0.6, 1.6, 'steel', 0.15)
    rp('bolt', 'z', 0.9, 1.25, 8.8, 9.3, -4.6, -3.4, 'steel', 0.15)                 # рукоятка затвора с шариком
    G.cyl('bolt', 'x', (9.05, -4.0), 0.3, 1.2, 1.75, 'steel', 8)
    rp('mag_release', 'y', -0.2, 0.2, -1.85, -1.4, 5.5, 6.0, 'steel', 0.1)
    for b in ('bullet_in_mag', 'bullet', 'bullet_in_barrel'):                      # патроны
        z = -6.6 if b == 'bullet_in_barrel' else -4.0; y = 8.52 if b == 'bullet_in_barrel' else 6.97
        G.cyl(b, 'z', (0, y), 0.23, z + 0.9, z + 2.0, 'brass', 8); G.cyl(b, 'z', (0, y), 0.2, z, z + 0.9, 'steel', 8); G.cyl(b, 'z', (0, y), 0.12, z - 0.25, z, 'tip', 8)

def suppressor(G, hg_mat, hg_len, vss_hg=False):
    G.cyl('barrel', 'z', (0, 8.5), 1.0, -23.5, -6.6, 'sup')                         # корпус глушителя
    G.cyl('barrel', 'z', (0, 8.5), 0.92, -23.85, -23.5, 'steel')                    # передняя крышка с фаской
    G.cyl('barrel', 'z', (0, 8.5), 0.78, -24.0, -23.85, 'steel')
    G.cyl('barrel', 'z', (0, 8.5), 0.32, -24.03, -23.95, 'rubber', 8)               # дульное отверстие
    for z in (-19.0, -9.0): G.cyl('barrel', 'z', (0, 8.5), 1.06, z - 0.25, z + 0.25, 'steel')   # хомуты
    G.cyl('barrel', 'z', (0, 8.5), 1.1, -21.7, -20.6, 'steel')                      # основание мушки
    rp = G.rprism
    rp('barrel', 'z', -0.45, 0.45, 9.3, 9.85, -21.6, -20.7, 'steel', 0.2)
    rp('barrel', 'z', -0.08, 0.08, 9.8, 10.82, -21.25, -21.05, 'steel', 0.03)      # мушка
    for sx in (-1, 1): rp('barrel', 'z', sx * 0.45 - 0.06, sx * 0.45 + 0.06, 9.8, 10.95, -21.5, -20.8, 'steel', 0.03)   # намушник
    G.cyl('barrel', 'z', (0, 8.5), 1.18, -6.75, -6.15, 'steel')                     # гайка крепления
    if vss_hg:                                                                      # ВСС: деревянное цевьё, овальное
        rp('handguard_default', 'z', -1.22, 1.22, 7.05, 9.85, -6.6 - hg_len, -6.6, hg_mat, 0.75)
        rp('handguard_default', 'z', -1.05, 1.05, 7.2, 9.7, -6.6 - hg_len - 0.3, -6.6 - hg_len, 'steel', 0.6)
        for z in range(int(hg_len) - 1):                                            # насечка под пальцы
            for sx in (-1, 1): G.box('handguard_default', (sx * 1.215 - 0.01, 7.7, -8.0 - z), (sx * 1.215 + 0.01, 8.9, -7.75 - z), 'wood2')
    else:                                                                           # «Вал»: пластиковое цевьё с прорезями
        G.cyl('handguard_default', 'z', (0, 8.5), 1.36, -6.6 - hg_len, -6.6, hg_mat)
        G.cyl('handguard_default', 'z', (0, 8.5), 1.2, -6.6 - hg_len - 0.35, -6.6 - hg_len, hg_mat)
        for i in range(5):
            z0 = -8.0 - i * 1.15
            for sx in (-1, 1): G.box('handguard_default', (sx * 1.36 - 0.02, 8.05, z0 - 0.7), (sx * 1.36 + 0.02, 8.95, z0), 'rubber')
            G.box('handguard_default', (-0.25, 9.84, z0 - 0.7), (0.25, 9.88, z0), 'rubber')

def mag_poly(G, rounds):
    """полимерный магазин 9×39 как у «Вала» на фото: прямой, широкий, боковины с выштамповкой-«змейкой», крышка с бортиком"""
    B = 'mag_standard'; rp = G.rprism; H = 4.6 if rounds >= 20 else 2.6; y1 = 6.45; y0 = y1 - H
    rp(B, 'y', -0.58, 0.58, -4.85, -1.9, y0, y1, 'magpoly', 0.25)                  # корпус
    G.box(B, (-0.592, y0 + 0.15, -4.6), (0.592, y1 - 0.25, -2.15), 'magpoly', faces={'east': 'mag_side', 'west': 'mag_side'})
    rp(B, 'y', -0.46, 0.46, -5.0, -4.75, y0 + 0.1, y1 - 0.1, 'magpoly', 0.12)       # передняя кромка
    rp(B, 'y', -0.65, 0.65, -5.15, -1.75, y0 - 0.3, y0 + 0.02, 'magpoly', 0.22)     # крышка
    rp(B, 'y', -0.5, 0.5, -2.2, -1.85, 6.0, 7.0, 'magst', 0.12)                     # зацеп
    rp(B, 'z', -0.5, 0.5, 6.4, 6.75, -4.6, -2.0, 'magst', 0.15)                     # губки

def mag(G, rounds):
    """стальной магазин 9×39: 20 патр. (немного изогнут) или 10 патр.; рёбра на боковинах, задняя стенка с зацепом,
    губки с патроном, крышка с выступом спереди"""
    n = 15 if rounds >= 20 else 7; hs = 0.3; rp = G.rprism; B = 'mag_standard'
    curve = (lambda i: -0.004 * i * i) if rounds >= 20 else (lambda i: 0.0)
    rp(B, 'z', -0.5, 0.5, 6.4, 6.75, -4.55, -2.0, 'magst', 0.15)                     # губки
    rp(B, 'y', -0.42, 0.42, -2.25, -1.85, 6.0, 7.0, 'magst', 0.12)                   # зацеп защёлки
    for i in range(n):
        y1 = 6.45 - i * hs; y0 = y1 - hs - 0.02; dz = curve(i)
        rp(B, 'y', -0.56, 0.56, -4.7 + dz, -1.95 + dz * 0.5, y0, y1, 'magst', 0.22)   # корпус
        for sx in (-1, 1):                                                           # выштампованные рёбра
            for zc in (-3.95, -2.75):
                zz = zc + dz * (0.8 if zc < -3 else 0.6)
                rp(B, 'y', sx * 0.56 - 0.05, sx * 0.56 + 0.05, zz - 0.17, zz + 0.17, y0 + 0.01, y1 - 0.01, 'magst', 0.04)
        rp(B, 'y', -0.32, 0.32, -4.82 + dz, -4.6 + dz, y0, y1, 'magst', 0.1)          # передняя кромка
    yb = 6.45 - n * hs; dz = curve(n)
    rp(B, 'y', -0.62, 0.62, -4.95 + dz, -1.8 + dz * 0.5, yb - 0.28, yb + 0.02, 'magst', 0.18)   # крышка
    rp(B, 'y', -0.45, 0.45, -5.25 + dz, -4.9 + dz, yb - 0.25, yb - 0.05, 'magst', 0.1)          # выступ крышки
    rp(B, 'y', -0.2, 0.2, -3.4 + dz * .7, -3.0 + dz * .7, yb - 0.33, yb - 0.25, 'magst', 0.1)   # фиксатор крышки


@dataclass
class Spec:
    G: object; name: str; desc: str; rounds: int; modes: list; rpm: int; dmg: float; aimacc: float
    kind: str = 'rifle'; iron_zoom: float = 1.33; aim_time: float = 0.22; weight: float = 2.6
    en: str = ''; recipe_iron: int = 26; recipe_logs: int = 1
    ammo: str = '9x39'; sounds: dict = None; animation_default: str = 'tacz:ak74m'; spread: float = 0
    state_machine: str = 'tacz:ak47_state_machine'
    script: str = ''; script_param: dict = None
    bolt: str = 'closed_bolt'; bolt_action_time: float = 0; sm_param: dict = None
    def __post_init__(s):                                  # ружьё с подствольным магазином — патроны по одному (скрипты TACZ M1014 / M870)
        tp = getattr(s.G, 'tube_param', None); act = getattr(s.G, 'action', '')
        if s.state_machine != 'tacz:ak47_state_machine': return
        if tp and 'bolt_time' in tp:                       # помповое: после выстрела — помпа (анимация bolt)
            s.state_machine, s.script, s.script_param, s.bolt = 'tacz:m870_state_machine', 'tacz:m870_gun_logic', dict(tp), 'manual_action'
            s.bolt_action_time = tp['bolt_time']; s.sm_param = {'bolt_shell_ejecting_time': 0.2}
        elif tp:
            s.state_machine, s.script, s.script_param = 'tacz:m1014_state_machine', 'tacz:m1014_gun_logic', dict(tp)
        elif act == 'bolt':                                # продольно-скользящий затвор
            s.state_machine, s.bolt, s.bolt_action_time = 'tacz:manual_action_state_machine', 'manual_action', 0.85
            s.sm_param = {'bolt_shell_ejecting_time': 0.42}
    shell: str = '9x39'; eject: tuple = (5, 2, 1)          # гильза (shells.CAL, None — без гильз) и куда летит: +x вправо, +y вверх

def _R(rot, tacz=False):
    rx, ry, rz = [math.radians(v) for v in rot]
    if tacz: rx, rz = -rx, -rz
    X = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Y = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Z = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    return Z @ Y @ X
FACES = {'west': ([0, 2, 3, 1], (-1, 0, 0)), 'east': ([4, 5, 7, 6], (1, 0, 0)), 'down': ([0, 1, 5, 4], (0, -1, 0)), 'up': ([2, 6, 7, 3], (0, 1, 0)),
         'north': ([0, 4, 6, 2], (0, 0, -1)), 'south': ([1, 3, 7, 5], (0, 0, 1))}
def render(G, scale, w, h, silhouette=False, yaw=0.0, pitch=0.0, cz=-3.5, cy=7.0):
    """орто-рендер: вид справа (с +X), дуло влево; yaw/pitch — поворот камеры"""
    V = _R([pitch, 0, 0]) @ _R([0, -90 + yaw, 0])
    L = np.array([0.35, 0.8, 0.5]); L /= np.linalg.norm(L)
    polys = []
    for n in G.order:
        if n.endswith('_pos') or n in ('bullet', 'bullet_in_mag', 'bullet_in_barrel'): continue
        for c in G.bones[n]['cubes']:
            o = np.array(c['origin'], float); sz = np.array(c['size'], float)
            P = np.array([[o[0] + sz[0] * i, o[1] + sz[1] * j, o[2] + sz[2] * k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
            Rm = np.eye(3)
            if 'rotation' in c: pv = np.array(c['pivot'], float); Rm = _R(c['rotation'], True); P = (P - pv) @ Rm.T + pv
            bn = n
            while bn:
                bb = G.bones[bn]
                if bb.get('rotation') and any(bb['rotation']):
                    Rb = _R(bb['rotation'], True); pv = np.array(bb['pivot'], float); P = (P - pv) @ Rb.T + pv; Rm = Rb @ Rm
                bn = bb.get('parent')
            P = (P - np.array([0, cy, cz])) @ V.T
            for f, (ix, nrm) in FACES.items():
                nv = V @ (Rm @ np.array(nrm, float))
                if nv[2] <= 1e-6: continue
                u, v = c['uv'][f]['uv']; us, vs = c['uv'][f]['uv_size']; col = ATL[int(v):int(v + max(1, abs(vs))), int(u):int(u + max(1, abs(us))), :3].reshape(-1, 3).mean(0)
                sh = 0.45 + 0.75 * max(0.0, float((Rm @ np.array(nrm, float)) @ L))
                col = (235, 235, 235) if silhouette else tuple(float(min(255, q * sh * 1.25)) for q in col[::-1])
                pts = np.array([[w / 2 + P[i][0] * scale, h / 2 - P[i][1] * scale] for i in ix])
                polys.append((P[ix][:, 2].mean(), pts, col))
    for bn, chunks in (getattr(G, 'ext', None) or {}).items():           # готовая модель: треугольники
        T = G.ext_tex; th, tw = T.shape[:2]
        for (P0, N0, U0, I0) in chunks:
            if P0[:, 1].max() < -100: continue                          # спрятанные вспышки (гаусс) на значок не рисуем
            P = (P0 - np.array([0, cy, cz])) @ V.T; Nv = N0 @ V.T
            for a, b, c_ in I0:
                nn = Nv[a] + Nv[b] + Nv[c_]
                if nn[2] <= 0: continue
                if silhouette: col = (235, 235, 235)
                else:
                    uv = (U0[a] + U0[b] + U0[c_]) / 3; col = T[min(th - 1, int(uv[1] * th)), min(tw - 1, int(uv[0] * tw)), :3].astype(float)
                    sh = 0.45 + 0.75 * max(0.0, float((N0[a] + N0[b] + N0[c_]) / 3 @ L)); col = tuple(float(min(255, q * sh * 1.25)) for q in col)
                pts = np.array([[w / 2 + P[i][0] * scale, h / 2 - P[i][1] * scale] for i in (a, b, c_)])
                polys.append((P[[a, b, c_]][:, 2].mean(), pts, col))
    polys.sort(key=lambda t: t[0])
    img = np.zeros((h * 4, w * 4, 4), np.uint8)
    for _, pts, col in polys:
        cv2.fillConvexPoly(img, np.round(pts * 4).astype(np.int32), (*[int(q) for q in col], 255), cv2.LINE_AA)
    return cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)

def slot_icon(G, W=128, H=64):
    """значок в инвентаре: лёгкий поворот (видно объём), пушка вписана в рамку, тёмная обводка для читаемости"""
    img = render(G, 6.0, 640, 320, yaw=14, pitch=9, cz=-6.0, cy=7.0)
    a = img[..., 3]; ys, xs = np.where(a > 8)
    if len(xs) == 0: return np.zeros((H, W, 4), np.uint8)
    img = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    k = min((W - 6) / img.shape[1], (H - 6) / img.shape[0])
    img = cv2.resize(img, (max(1, int(img.shape[1] * k)), max(1, int(img.shape[0] * k))), interpolation=cv2.INTER_AREA)
    out = np.zeros((H, W, 4), np.uint8); y0 = (H - img.shape[0]) // 2; x0 = (W - img.shape[1]) // 2
    out[y0:y0 + img.shape[0], x0:x0 + img.shape[1]] = img
    rgb = out[..., :3].astype(np.float32)                                   # чуть контрастнее и светлее — на тёмном фоне слота
    rgb = np.clip((rgb - 60) * 1.18 + 72, 0, 255)
    al = out[..., 3]; ring = cv2.dilate((al > 40).astype(np.uint8), np.ones((3, 3), np.uint8)) & (al <= 40)
    res = np.dstack([rgb, al]).astype(np.uint8); res[ring > 0] = (22, 22, 24, 210)
    return res

# вкладка творческого режима (тип пушки в TACZ): пулемёты, марксманские, гаусс — в «Тяжёлое оружие»
TAB = {g: 'mg' for g in ('pkp', 'm249', 'mg42', 'bren', 'rpk')}
TAB.update({g: 'dmr' for g in ('svd', 'sr25', 'hk417')}); TAB.update({g: 'rpg' for g in ('gauss', 'sgauss')})

def front_only(chunks):
    """только лицевые грани: tacz-mesh-loader рисует без отсечения, изнаночные копии из poly_mesh лишь удваивают вес (см. gauss62/README)"""
    import gltf_gun
    m = gltf_gun.poly_mesh(chunks); Q = m['polys'][:len(m['polys']) // 2]
    for k, key in enumerate(('positions', 'normals', 'uvs')):
        use = sorted({v[k] for q in Q for v in q}); r = {o: n for n, o in enumerate(use)}; m[key] = [m[key][o] for o in use]
        Q = [[[r[x] if t == k else x for t, x in enumerate(v)] for v in q] for q in Q]
    m['polys'] = Q; return m

_VF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test_version.txt')
TEST_VERSION = open(_VF).read().strip() if os.path.exists(_VF) else '0.10'   # номер тестовой версии (stalrefit рисует в углу); растёт сам при каждой сборке пака; перед выкладкой игрокам убрать

def write_pack(OUT, guns):
    A = os.path.join(OUT, 'assets', NS); D = os.path.join(OUT, 'data', NS)
    for d in ('display/guns', 'display/ammo', 'geo_models/gun', 'textures/gun/uv', 'textures/gun/hud', 'textures/gun/slot', 'textures/ammo/slot', 'lang'):
        os.makedirs(os.path.join(A, d), exist_ok=True)
    for d in ('index/guns', 'index/ammo', 'data/guns', 'recipes/gun', 'recipes/ammo'): os.makedirs(os.path.join(D, d), exist_ok=True)
    J = lambda p, o: open(p, 'w', encoding='utf-8').write(json.dumps(o, ensure_ascii=False, indent=1))
    J(os.path.join(OUT, 'gunpack.meta.json'), {'namespace': NS, 'name': NS})
    if TEST_VERSION:
        v = '%.2f' % (float(open(_VF).read()) + 0.01) if os.path.exists(_VF) else TEST_VERSION   # каждая сборка — новый номер
        open(_VF, 'w').write(v); open(os.path.join(A, 'test_version.txt'), 'w').write(v)
    J(os.path.join(A, 'gunpack_info.json'), {'name': 'zone.pack.name', 'version': '1.0.0', 'desc': 'zone.pack.desc', 'authors': ['Escape from Zone'], 'date': '2026-12-11'})
    tex = cv2.cvtColor(np.clip(ATL, 0, 255).astype(np.uint8), cv2.COLOR_RGBA2BGRA)
    lang = {'zone.pack.name': 'Оружие Зоны', 'zone.pack.desc': 'Собственное оружие сборки Escape from Zone',
            'zone.ammo.9x39.name': 'Патрон 9×39 СП-6'}
    cred = [sp.G.credit for sp in guns.values() if getattr(sp.G, 'credit', None)]
    if cred: lang['zone.pack.desc'] += '. Модели: ' + '; '.join(cred)
    for gid, sp in guns.items():
        G, nm, desc, rounds, modes, rpm, dmg, aimacc = sp.G, sp.name, sp.desc, sp.rounds, sp.modes, sp.rpm, sp.dmg, sp.aimacc
        geo = G.geo()
        if os.environ.get('MESH', '1') == '1':                       # сглаженная модель (tacz-mesh-loader)
            import copy, gunmesh
            geo, nq = gunmesh.meshify(copy.deepcopy(geo), G.prims, REG); print(gid, 'poly_mesh quads', nq)
        if getattr(G, 'anims', None):                                  # свои анимации (недостающие берутся из default_animation)
            os.makedirs(os.path.join(A, 'animations'), exist_ok=True)
            J(os.path.join(A, 'animations', gid + '.animation.json'), {'format_version': '1.8.0', 'animations': G.anims})
        texname = 'atlas'
        if getattr(G, 'ext', None):                                   # готовая модель (glTF) — свои меши и атлас
            import gltf_gun
            for b in geo['minecraft:geometry'][0]['bones']:
                if b['name'] in G.ext: b.pop('cubes', None); b['poly_mesh'] = (front_only if getattr(G, 'front_only', False) else gltf_gun.poly_mesh)(G.ext[b['name']])
            texname = gid; cv2.imwrite(os.path.join(A, 'textures/gun/uv', gid + '.png'), G.ext_tex)
        elif getattr(G, 'photo', None) and os.environ.get('MESH', '1') == '1':   # текстура с фото (вид сбоку)
            geo, ptex = gunmesh.photo_texture(geo, G.photo, tex); texname = gid
            cv2.imwrite(os.path.join(A, 'textures/gun/uv', gid + '.png'), ptex)
        else:
            for b in geo['minecraft:geometry'][0]['bones']:
                for c in b.get('cubes', []): c.pop('_prim', None)
        J(os.path.join(A, 'geo_models/gun', gid + '_geo.json'), geo)
        cv2.imwrite(os.path.join(A, 'textures/gun/uv', 'atlas.png'), tex)
        cv2.imwrite(os.path.join(A, 'textures/gun/slot', gid + '.png'), slot_icon(G))
        cv2.imwrite(os.path.join(A, 'textures/gun/hud', gid + '.png'), render(G, 2.9, 128, 64, True))
        J(os.path.join(A, 'display/guns', gid + '_display.json'), {
            'model': f'{NS}:gun/{gid}_geo', 'texture': f'{NS}:gun/uv/{texname}', 'hud': f'{NS}:gun/hud/{gid}', 'slot': f'{NS}:gun/slot/{gid}',
            **({'animation': f'{NS}:{gid}', 'default_animation': sp.animation_default} if getattr(G, 'anims', None) else {'animation': sp.animation_default}),
            'state_machine': sp.state_machine, **({'state_machine_param': sp.sm_param} if sp.sm_param else {}), 'use_default_animation': 'rifle',
            'third_person_animation': 'default', 'player_animator_3rd': 'tacz:rifle_default.player_animation', 'show_crosshair': False,
            'transform': {'scale': {'thirdperson': [0.6, 0.6, 0.6], 'ground': [0.6, 0.6, 0.6], 'fixed': [1.2, 1.2, 1.2]}},
            'iron_zoom': sp.iron_zoom, 'model_fov': 60, 'zoom_model_fov': 40,
            **({'shell': {'model': f'{NS}:shell/{sp.shell}_shell', 'texture': f'{NS}:shell/{sp.shell}_shell',
                          'initial_velocity': list(sp.eject), 'random_velocity': [0.8, 0.8, 0.3], 'acceleration': [0.0, -10, 0.0],
                          'angular_velocity': [360, -1200, 90], 'living_time': 1.2}} if sp.shell else {}),
            'ammo': {'tracer_color': '#FFDDAA', 'enable_bullet_hole': True},
            'sounds': sp.sounds or {'shoot': 'tacz:ak74m/ak74m_silence', 'shoot_3p': 'tacz:ak74m/ak74m_silence_3p', 'silence': 'tacz:ak74m/ak74m_silence',
                       'silence_3p': 'tacz:ak74m/ak74m_silence_3p', 'draw': 'tacz:ak74m/ak74m_draw', 'put_away': 'tacz:ak74m/ak74m_put_away',
                       'dry_fire': 'tacz:dry_fire', 'fire_select': 'tacz:fire_select', 'head_hit': 'tacz:head_hit', 'flesh_hit': 'tacz:flesh_hit', 'kill': 'tacz:kill',
                       'melee_push': 'tacz:melee_stock/melee_stock_01', 'melee_stock': 'tacz:melee_stock/melee_stock_02'},
            'offhand_show': {'pos': [3, 20, 3.5], 'rotate': [0, 0, 60], 'scale': [0.5, 0.5, 0.5]},
            'hotbar_show': {'0': {'pos': [-3, 20, 3], 'rotate': [-180, 0, 120], 'scale': [0.5, 0.5, 0.5]}}})
        J(os.path.join(D, 'index/guns', gid + '.json'), {'name': f'zone.gun.{gid}.name', 'display': f'{NS}:{gid}_display', 'data': f'{NS}:{gid}_data',
                                                         'tooltip': f'zone.gun.{gid}.desc', 'type': TAB.get(gid, sp.kind), 'sort': 10})
        J(os.path.join(D, 'data/guns', gid + '_data.json'), {
            'allow_ammo_unload': True, 'ammo': sp.ammo if ':' in sp.ammo else f'{NS}:{sp.ammo}', 'ammo_amount': rounds, 'bolt': sp.bolt, 'rpm': rpm,
            **({'bolt_action_time': sp.bolt_action_time} if sp.bolt == 'manual_action' else {}),
            'bullet': {'life': 0.8, 'bullet_amount': 8 if sp.kind == 'shotgun' else 1, 'damage': dmg, 'tracer_count_interval': 0,
                       'extra_damage': {'armor_ignore': 0.35, 'head_shot_multiplier': 2.0,
                                        'damage_adjust': [{'distance': 25, 'damage': dmg}, {'distance': 60, 'damage': dmg * 0.75}, {'distance': 'infinite', 'damage': dmg * 0.5}]},
                       'speed': 190, 'gravity': 0.22, 'knockback': 0, 'friction': 0.02, 'ignite': False, 'pierce': 1},
            'fire_sound': {'fire_multiplier': 0.25, 'silence_multiplier': 0.25},
            'reload': {'type': 'magazine', 'infinite': False, 'feed': {'empty': 2.6, 'tactical': 1.17}, 'cooldown': {'empty': 3.1, 'tactical': 2.3}},
            'draw_time': 0.5, 'put_away_time': 0.4, 'aim_time': sp.aim_time, 'sprint_time': 0.2, 'weight': sp.weight,
            'movement_speed': {'base': 0.0, 'aim': -0.15, 'reload': -0.1}, 'fire_mode': modes, 'crawl_recoil_multiplier': 0.5,
            'recoil': {'pitch': [{'time': 0, 'value': [0.32, 0.32]}, {'time': 0.1, 'value': [0.32, 0.32]}, {'time': 0.45, 'value': [-0.12, -0.12]}, {'time': 0.6, 'value': [0, 0]}],
                       'yaw': [{'time': 0, 'value': [-0.12, 0.1]}, {'time': 0.35, 'value': [0, 0]}]},
            'inaccuracy': {'stand': 3.5, 'move': 4.5, 'sneak': 2.0, 'lie': 1.2, 'aim': aimacc},
            'melee': {'distance': 1, 'cooldown': 0.7, 'default': {'animation_type': 'melee_stock', 'distance': 1, 'range_angle': 40, 'cooldown': 0, 'damage': 1, 'knockback': 0.5, 'prep': 0.1}},
            'allow_attachment_types': ['scope', 'laser', 'grip'],
            **({'script': sp.script} if sp.script else {}), **({'script_param': sp.script_param} if sp.script_param else {})})
        os.makedirs(os.path.join(D, 'tacz_tags/attachments/allow_attachments'), exist_ok=True)       # какие модификации ставятся (TACZ 1.2)
        J(os.path.join(D, 'tacz_tags/attachments/allow_attachments', gid + '.json'),
          getattr(sp, 'attachments', ['#tacz:scope_scope', '#tacz:scope_sight', '#tacz:ar_laser', '#tacz:grip', '#tacz:ammo_mod_no_he']))
        J(os.path.join(D, 'recipes/gun', gid + '.json'), {'type': 'tacz:gun_smith_table_crafting', 'result': {'type': 'gun', 'id': f'{NS}:{gid}'},
            'materials': [{'item': {'tag': 'forge:ingots/iron'}, 'count': sp.recipe_iron}, {'item': {'tag': 'minecraft:logs'}, 'count': sp.recipe_logs},
                          {'item': {'tag': 'forge:gems/lapis'}, 'count': 6}]})
        lang[f'zone.gun.{gid}.name'] = nm; lang[f'zone.gun.{gid}.desc'] = desc
    import shells; shells.write(A)                                  # свои гильзы по калибрам
    # патрон 9×39: модель и гильза — стандартные из TACZ (по ссылке), значок свой
    J(os.path.join(D, 'index/ammo', '9x39.json'), {'name': 'zone.ammo.9x39.name', 'display': f'{NS}:9x39_display', 'stack_size': 60, 'sort': 3})
    J(os.path.join(A, 'display/ammo', '9x39_display.json'), {'model': 'tacz:ammo/762x39', 'texture': 'tacz:ammo/uv/762x39', 'slot': f'{NS}:ammo/slot/9x39',
        'shell': {'model': f'{NS}:shell/9x39_shell', 'texture': f'{NS}:shell/9x39_shell'}, 'tracer_color': '#FFDDAA',
        'transform': {'scale': {'thirdperson': [0.9, 0.9, 0.9], 'ground': [0.9, 0.9, 0.9], 'fixed': [1.25, 1.25, 1.25]}}})
    ic = np.zeros((16, 16, 4), np.uint8)
    cv2.rectangle(ic, (5, 7), (10, 14), (60, 130, 180, 255), -1); cv2.rectangle(ic, (6, 2), (9, 6), (60, 70, 80, 255), -1); cv2.rectangle(ic, (6, 7), (7, 13), (110, 180, 220, 255), -1)
    cv2.imwrite(os.path.join(A, 'textures/ammo/slot', '9x39.png'), ic)
    J(os.path.join(D, 'recipes/ammo', '9x39.json'), {'type': 'tacz:gun_smith_table_crafting', 'result': {'type': 'ammo', 'id': f'{NS}:9x39', 'count': 30},
        'materials': [{'item': {'tag': 'forge:ingots/copper'}, 'count': 14}, {'item': {'tag': 'forge:gunpowder'}, 'count': 3}, {'item': {'tag': 'forge:ingots/iron'}, 'count': 2}]})
    if any(sp.ammo == 'gauss_cell' for sp in guns.values()):          # батарея «Изделия № 62»
        J(os.path.join(D, 'index/ammo', 'gauss_cell.json'), {'name': 'zone.ammo.gauss_cell.name', 'display': f'{NS}:gauss_cell_display', 'stack_size': 16, 'sort': 4})
        J(os.path.join(A, 'display/ammo', 'gauss_cell_display.json'), {'model': 'tacz:ammo/762x39', 'texture': 'tacz:ammo/uv/762x39', 'slot': f'{NS}:ammo/slot/gauss_cell',
            'tracer_color': '#88DDFF', 'transform': {'scale': {'thirdperson': [0.9, 0.9, 0.9], 'ground': [0.9, 0.9, 0.9], 'fixed': [1.25, 1.25, 1.25]}}})
        ic = np.zeros((16, 16, 4), np.uint8)
        cv2.rectangle(ic, (4, 3), (11, 14), (50, 60, 55, 255), -1); cv2.rectangle(ic, (6, 5), (9, 12), (255, 230, 120, 255), -1); cv2.rectangle(ic, (6, 1), (9, 2), (150, 150, 150, 255), -1)
        cv2.imwrite(os.path.join(A, 'textures/ammo/slot', 'gauss_cell.png'), ic)
        J(os.path.join(D, 'recipes/ammo', 'gauss_cell.json'), {'type': 'tacz:gun_smith_table_crafting', 'result': {'type': 'ammo', 'id': f'{NS}:gauss_cell', 'count': 4},
            'materials': [{'item': {'tag': 'forge:ingots/copper'}, 'count': 6}, {'item': {'tag': 'forge:dusts/redstone'}, 'count': 8}, {'item': {'tag': 'forge:gems/lapis'}, 'count': 2}]})
        lang['zone.ammo.gauss_cell.name'] = 'Заряд гаусс-винтовки'
        import gauss_snd; gauss_snd.make(os.path.join(A, 'tacz_sounds', 'gauss'))
    J(os.path.join(A, 'lang', 'ru_ru.json'), lang)
    en = dict(lang); en.update({f'zone.gun.{g}.name': sp.en or sp.name for g, sp in guns.items()}); en['zone.ammo.9x39.name'] = '9x39 SP-6'; en['zone.ammo.gauss_cell.name'] = 'Gauss rifle charge'
    J(os.path.join(A, 'lang', 'en_us.json'), en)
    # превью
    rows = [np.concatenate([render(guns[g].G, 9.5, 440, 190), render(guns[g].G, 9.5, 440, 190, yaw=35, pitch=18)], 1) for g in guns]
    prev = np.concatenate(rows, 0); prev[..., :3][prev[..., 3] == 0] = 200
    cv2.imwrite('/tmp/guns_prev.png', prev)
    cv2.imwrite('/tmp/guns_atlas.png', tex)

def from_geo(path):
    """загрузить модель, поправленную в Blockbench (Bedrock geo json), обратно в Gun — чтобы собрать её в пак этим же write_pack"""
    geo = json.load(open(path, encoding='utf-8'))['minecraft:geometry'][0]; G = Gun()
    for b in geo['bones']:
        G.bones[b['name']] = dict(b, cubes=list(b.get('cubes', []))); G.order.append(b['name'])
    return G

def preview(G, path='/tmp/gun_one.png'):
    """быстрый просмотр одной пушки без сборки пака: вид сбоку и три четверти"""
    img = np.concatenate([render(G, 9.5, 440, 190), render(G, 9.5, 440, 190, yaw=35, pitch=18)], 1)
    img[..., :3][img[..., 3] == 0] = 200; cv2.imwrite(path, img); return path
