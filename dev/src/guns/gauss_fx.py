"""Разряды «Изделия № 62» — как у аномалии «Электра»: тонкая ломаная молния с ветками, белое ядро, голубое и фиолетовое
свечение с рваным краем. Геометрия — две скрещённые ленты вдоль пути (видны с любой стороны), картинка — полоса-градиент
внизу атласа (прозрачный край режется альфой, TACZ рисует оружие с отсечением по альфе). Кости с окончанием _illuminated
TACZ рисует без освещения и на полную яркость — разряд светится и в темноте.
Для мерцания у каждой катушки два варианта молний (a/b), анимация переключает их."""
import math, numpy as np

STRIP_H = 48                                   # высота полосы-градиента в атласе, px


def paint_strip(tex, rng):
    """дорисовать полосу внизу атласа (BGRA), вернуть (y0, y1) в долях высоты"""
    H, W = tex.shape[:2]
    used = np.where(tex[..., :3].reshape(H, -1).max(1) > 0)[0].max()
    y0 = H - STRIP_H - 2
    assert y0 > used + 2, 'нет места под полосу разряда в атласе'
    xs = np.arange(W)
    edge = 0.62 + 0.38 * np.abs(np.sin(xs * 0.11) * np.sin(xs * 0.037 + 1.0)) ** 0.7     # рваный край свечения
    edge *= 0.85 + 0.15 * rng.random(W)
    v = (np.arange(STRIP_H) + 0.5) / STRIP_H; r = np.abs(v - 0.5) * 2                          # 0 — середина, 1 — край
    R = r[:, None] / edge[None, :]
    stops = [(0.0, (255, 255, 255)), (0.2, (235, 248, 255)), (0.42, (150, 215, 255)), (0.7, (85, 135, 255)), (1.0, (140, 90, 255))]
    col = np.zeros((STRIP_H, W, 3), np.float32)
    for (a, ca), (b, cb) in zip(stops[:-1], stops[1:]):
        m = (R >= a) & (R < b); k = ((R - a) / (b - a))[..., None]
        col[m] = (np.array(ca) * (1 - k) + np.array(cb) * k)[m]
    alpha = np.where(R < 1.0, 255, 0).astype(np.uint8)
    tex[y0:y0 + STRIP_H, :, :3] = col[..., ::-1].astype(np.uint8)                              # атлас в BGR
    tex[y0:y0 + STRIP_H, :, 3] = alpha
    return y0 / H, (y0 + STRIP_H) / H


def frac(a, b, rng, rough=0.32, depth=5, bulge=None):
    """ломаная молнии делением отрезков пополам со сдвигом (самоподобные изломы)"""
    pts = [np.asarray(a, float), np.asarray(b, float)]
    amp = np.linalg.norm(pts[1] - pts[0]) * rough
    for _ in range(depth):
        out = [pts[0]]
        for p, q in zip(pts[:-1], pts[1:]):
            d = q - p; L = np.linalg.norm(d) + 1e-9; t = d / L
            o = rng.normal(0, 1, 3); o -= t * o.dot(t); o /= np.linalg.norm(o) + 1e-9
            out += [(p + q) / 2 + o * rng.uniform(-amp, amp), q]
        pts = out; amp *= 0.55
    P = np.array(pts)
    if bulge is not None:                                      # выгнуть дугу наружу (обтекает катушку)
        k = np.linspace(0, 1, len(P)); P = P + np.outer(np.sin(np.pi * k), bulge)
    return P


class Bolts:
    def __init__(s, v0, v1, W, rng):
        s.v0, s.v1, s.W, s.rng = v0, v1, W, rng; s.ch = {}

    def ribbon(s, bone, P, w0, w1=None):
        """скрещённые ленты вдоль ломаной P, ширина от w0 к w1"""
        w1 = w0 * 0.35 if w1 is None else w1
        n = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        up = np.array([0, 1, 0.]) if abs(T[0, 1]) < 0.9 else np.array([1, 0, 0.])
        u = np.cross(T[0], up); u /= np.linalg.norm(u)
        B1 = []; B2 = []
        for t in T:
            u = u - t * u.dot(t); u /= np.linalg.norm(u) + 1e-9; B1.append(u); B2.append(np.cross(t, u))
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        L = seg[-1] + 1e-9; w = w0 + (w1 - w0) * (seg / L)
        uo = s.rng.uniform(0, 0.8); us = 0.05                     # участок полосы: свой у каждой молнии (свой рваный край)
        Ps = []; Ns = []; UV = []; I = []
        for B in (B1, B2):
            base = len(Ps)
            for i in range(n):
                for side in (-1, 1):
                    Ps.append(P[i] + B[i] * w[i] * side); Ns.append(np.cross(T[i], B[i]))
                    UV.append([(uo + seg[i] * us) % 1.0 * 0.98 + 0.01, s.v0 if side < 0 else s.v1])
            for i in range(n - 1):
                a, b, c, d = base + 2 * i, base + 2 * i + 1, base + 2 * i + 3, base + 2 * i + 2
                I += [(a, b, c), (a, c, d)]
        s.ch.setdefault(bone, []).append((np.array(Ps), np.array(Ns), np.array(UV), np.array(I)))

    def bolt(s, bone, a, b, w=0.09, rough=0.3, depth=5, branches=2, bulge=None):
        P = frac(a, b, s.rng, rough, depth, bulge); s.ribbon(bone, P, w)
        for _ in range(branches):                                  # ветки: от случайной точки в сторону, тоньше и короче
            i = s.rng.integers(len(P) // 5, len(P) * 3 // 4); d = P[-1] - P[0]
            o = s.rng.normal(0, 1, 3); o -= d * o.dot(d) / d.dot(d); o /= np.linalg.norm(o)
            L = min(np.linalg.norm(d) * s.rng.uniform(0.2, 0.4), s.rng.uniform(0.5, 1.1))
            q = P[i] + (d / np.linalg.norm(d) * 0.6 + o) * L
            Pb = frac(P[i], q, s.rng, rough * 1.2, depth - 1); s.ribbon(bone, Pb, w * 0.6, w * 0.1)


def build(AX, tex, seed=62):
    """{кость: [(P, N, UV, I)]} — дуги катушек (arcK + варианты arcKa/arcKb), сгусток, вспышка по стволу"""
    rng = np.random.default_rng(seed)
    v0, v1 = paint_strip(tex, rng)
    B = Bolts(v0, v1, tex.shape[1], rng)
    RC = 1.33                                                       # край стальных щёк катушек
    for k in range(7):
        z0 = -26.2 + k * 2.75; z1 = z0 + 1.75
        for var in 'ab':
            bn = 'arc%d%s_illuminated' % (k, var)
            th = rng.uniform(0, 2 * math.pi)
            for j in range(2):                                      # щека → щека поверх обмотки
                a0 = th + j * math.pi + rng.uniform(-0.4, 0.4); a1 = a0 + rng.uniform(-0.9, 0.9)
                p0 = (RC * math.cos(a0), AX + RC * math.sin(a0), z0 - 0.11); p1 = (RC * math.cos(a1), AX + RC * math.sin(a1), z1 + 0.11)
                am = (a0 + a1) / 2; bul = np.array([math.cos(am), math.sin(am), 0]) * rng.uniform(0.15, 0.4)
                B.bolt(bn, p0, p1, w=rng.uniform(0.11, 0.15), rough=0.22, bulge=bul, branches=1)
            a2 = rng.choice([1, -1]) * rng.uniform(0.3, 1.2) + math.pi / 2       # щека → верхний лонжерон
            zc = rng.uniform(z0, z1)
            B.bolt(bn, (RC * math.cos(a2), AX + RC * math.sin(a2), z0 - 0.11 if rng.random() < 0.5 else z1 + 0.11),
                   (rng.uniform(-0.25, 0.25), AX + 1.27, zc), w=0.1, rough=0.35, branches=1)
            sx = rng.choice([1, -1])                                # щека → боковая тяга
            B.bolt(bn, (sx * RC * 0.95, AX + rng.uniform(-0.6, 0.6), z1 + 0.11), (sx * 1.42, AX + rng.uniform(-0.1, 0.1), rng.uniform(z0, z1)),
                   w=0.08, rough=0.4, branches=0)
            if k < 6 and rng.random() < 0.6:                         # длинная дуга на соседнюю катушку
                a3 = rng.uniform(0, 2 * math.pi)
                B.bolt(bn, (RC * math.cos(a3), AX + RC * math.sin(a3), z1 + 0.11), (RC * math.cos(a3 + 0.5), AX + RC * math.sin(a3 + 0.5), z1 + 1.0 + 0.11),
                       w=0.1, rough=0.3, bulge=np.array([math.cos(a3), math.sin(a3), 0]) * 0.35, branches=1)
    # сгусток: вытянутое ядро и короткие разряды вокруг
    for j in range(3):
        a = j * math.pi / 3
        P = np.array([(0, AX, -28.4), (0, AX, -29.5), (0, AX, -31.5), (0, AX, -33.6)], float)
        P = frac(P[0], P[-1], rng, 0.03, 3); B.ribbon('boltfx_illuminated', P, 0.42, 0.08)
    for j in range(7):
        a0 = j * 2 * math.pi / 7 + rng.uniform(-0.3, 0.3)
        B.bolt('boltfx_illuminated', (0.35 * math.cos(a0), AX + 0.35 * math.sin(a0), -29.0),
               (1.6 * math.cos(a0 + 0.5), AX + 1.6 * math.sin(a0 + 0.5), -31.8 - rng.uniform(0, 1.5)), w=0.12, rough=0.35, branches=2)
    # вспышка вдоль стержня и по верхнему лонжерону
    B.bolt('railfx_illuminated', (0, AX + 0.05, -6.0), (0, AX - 0.05, -28.8), w=0.16, rough=0.06, depth=6, branches=0)
    B.bolt('railfx_illuminated', (0.1, AX + 1.75, -6.0), (-0.1, AX + 1.75, -27.5), w=0.13, rough=0.08, depth=6, branches=4)
    return B.ch
