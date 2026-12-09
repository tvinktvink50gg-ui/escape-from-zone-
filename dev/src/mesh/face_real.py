"""Реалистичное лицо для бокс-головы (в стиле сталкерских моделей): рельеф из гауссиан -> свет и тень,
цвет кожи с покраснениями, глубоко посаженные глаза, густые брови, щетина.
Координаты лица: u = X / W (−1 справа персонажа .. +1 слева), v = (Y − Yc) / H."""
import numpy as np
from bbsuit import hexc, fbm, vnoise, hash3

W, YC, H = 3.9, 28.0, 4.0
L = np.array([0.35, 0.55, 0.76]); L = L / np.linalg.norm(L)       # свет сверху-слева-спереди (в координатах u, v, к зрителю)


def g(x, y):
    return np.exp(-(x * x + y * y))


def height(u, v):
    au = np.abs(u)
    h = -0.45 * u ** 2 - 0.12 * np.clip(v - 0.55, 0, None) * 2           # округлость, лоб уходит назад
    h += 0.22 * g(u / 0.75, (v - 0.43) / 0.07) * (au < 0.85)              # надбровная дуга
    h -= 0.55 * g((au - 0.42) / 0.23, (v - 0.25) / 0.13)                   # глазницы
    h += 0.24 * g((au - 0.42) / 0.17, (v - 0.235) / 0.07)                 # глазное яблоко
    h += 0.48 * np.exp(-(u / 0.085) ** 2) * np.clip((0.36 - v) / 0.5, 0, 1) * (v > -0.2)   # спинка носа
    h += 0.32 * g(u / 0.14, (v + 0.12) / 0.09)                            # кончик носа
    h += 0.14 * g((au - 0.16) / 0.075, (v + 0.16) / 0.065)                # крылья носа
    h -= 0.12 * g((au - 0.085) / 0.04, (v + 0.2) / 0.022)              # ноздри
    h += 0.13 * g((au - 0.56) / 0.18, (v - 0.02) / 0.13)                  # скулы
    t = np.clip((-v - 0.12) / 0.32, 0, 1)                                 # носогубные складки
    h -= 0.045 * np.exp(-((au - (0.22 + 0.13 * t)) / 0.05) ** 2) * (v < -0.1) * (v > -0.46)
    h += 0.06 * g(u / 0.32, (v + 0.33) / 0.05)                            # над губой
    h += 0.1 * g(u / 0.29, (v + 0.375) / 0.035)                           # верхняя губа
    h -= 0.22 * np.exp(-(u / 0.27) ** 6) * np.exp(-((v + 0.405) / 0.014) ** 2)   # линия рта
    h += 0.15 * g(u / 0.23, (v + 0.445) / 0.045)                          # нижняя губа
    h -= 0.1 * g(u / 0.24, (v + 0.53) / 0.035)                            # ямка под губой
    h += 0.34 * g(u / 0.26, (v + 0.73) / 0.12)                             # подбородок
    h -= 0.1 * g(u / 0.06, (v + 0.68) / 0.05)                              # ямочка
    h -= 0.14 * np.clip(au - 0.3, 0, None) * np.clip(-v - 0.45, 0, None) * 6  # линия челюсти уходит назад
    h -= 0.12 * np.clip(au - 0.78, 0, None) * 4                           # скулы уходят вбок
    return h


def paint_face(P, n, pal, shadow=None):
    X, Y = P[..., 0], P[..., 1]
    u, v = X / W, (Y - YC) / H
    au = np.abs(u)
    e = 0.012
    hx = (height(u + e, v) - height(u - e, v)) / (2 * e)
    hy = (height(u, v + e) - height(u, v - e)) / (2 * e)
    N = np.stack([-hx * 0.55, -hy * 0.55, np.ones_like(u)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    Lm = L * np.array([np.sign(1), 1, 1])
    diff = np.clip(N @ Lm, 0, 1)
    h = height(u, v)
    cav = np.clip(-(h + 0.45 * u ** 2) * 1.9, 0, 0.62)                  # впадины темнее
    light = 0.5 + 0.55 * diff - 0.8 * cav
    # ---- цвет кожи
    sk = hexc(pal['skin'])
    red = hexc('#b56a55')
    col = np.broadcast_to(sk, P.shape).copy()
    redm = 0.5 * g(u / 0.18, (v + 0.1) / 0.15) + 0.35 * g((au - 0.55) / 0.22, (v + 0.02) / 0.16) + 0.25 * g(u / 0.5, (v - 0.75) / 0.2)
    col = col * (1 - redm[..., None] * 0.5) + red * (redm[..., None] * 0.5)
    under = g((au - 0.42) / 0.2, (v - 0.12) / 0.06)                        # мешки под глазами
    col = col * (1 - under[..., None] * 0.25) + hexc('#7a5650') * (under[..., None] * 0.25)
    # губы
    lips = (g(u / 0.29, (v + 0.375) / 0.03) * 0.8 + g(u / 0.23, (v + 0.445) / 0.04)).clip(0, 1)
    col = col * (1 - lips[..., None] * 0.55) + hexc('#94594a') * (lips[..., None] * 0.55)
    # щетина: подбородок, челюсть, над губой
    beard = 0.45 * np.clip((-v - 0.15) * 2.0, 0, 1) * (0.6 + 0.4 * fbm(P, 1.2, 9)) * (1 - 0.8 * lips) * (1 - 0.7 * g(u / 0.2, (v + 0.15) / 0.12))
    dots = hash3(P * 2.0, 7) > 0.62
    col = np.where((dots & (beard > 0.25))[..., None], col * (1 - 0.45 * beard[..., None]) + hexc('#3e3129') * (0.45 * beard[..., None]), col)
    col = col * (1 - 0.12 * beard[..., None])
    # поры/пятна
    col = col * (0.95 + 0.08 * fbm(P, 3.0, 5))[..., None]
    sock = g((au - 0.42) / 0.26, (v - 0.27) / 0.12)
    out = col * (light * (1 - 0.28 * sock))[..., None]
    # ---- глаза
    ex = (au - 0.42) / 0.175; ey = (v - 0.236) / 0.062
    eye = (ex ** 2 + ey ** 2) < 1
    lid_up = eye & (ey > 0.35)
    scl = hexc('#b8aea2') * (0.78 + 0.22 * np.clip(1 - ey, 0, 1))[..., None]
    out = np.where(eye[..., None], scl * (0.55 + 0.45 * diff)[..., None], out)
    ix = (au - 0.425) / 0.07; iy = (v - 0.232) / 0.07
    iris = eye & ((ix ** 2 + iy ** 2) < 1)
    irc = hexc('#566553') * (0.75 + 0.35 * np.clip(-iy, 0, 1))[..., None]
    out = np.where(iris[..., None], irc, out)
    rim = iris & ((ix ** 2 + iy ** 2) > 0.65)
    out = np.where(rim[..., None], hexc('#2b302a'), out)
    pupil = (ix ** 2 + iy ** 2) < 0.28
    out = np.where((pupil & eye)[..., None], hexc('#0d0c0b'), out)
    spec = eye & (np.abs(ix + 0.35) < 0.28) & (np.abs(iy - 0.4) < 0.28)
    out = np.where(spec[..., None], hexc('#e8e6de'), out)
    out = np.where(lid_up[..., None], out * 0.55, out)                     # тень верхнего века/ресниц
    lash = (np.abs(((au - 0.42) / 0.19) ** 2 + ((v - 0.25) / 0.066) ** 2 - 1) < 0.22) & (v > 0.245)
    out = np.where(lash[..., None], hexc('#1c1612'), out)
    # ---- брови: штрихи
    by = 0.395 - 0.06 * np.clip(0.3 - au, 0, None) * 3 - 0.02 * (au > 0.6)
    brow = (np.abs(v - by) < 0.045 - 0.02 * np.clip(au - 0.55, 0, None) * 3) & (au > 0.12) & (au < 0.72)
    strokes = hash3(P * [3.0, 1.0, 3.0], 11) > 0.25
    out = np.where((brow & strokes)[..., None], hexc('#2a2019') * (0.8 + 0.4 * diff)[..., None], out)
    out = np.where((brow & ~strokes)[..., None], out * 0.6, out)
    if shadow is not None: out = out * (1 - shadow[..., None])
    return np.clip(out, 0, 1)


def relief(p, k=1.0):
    """Смещение точки лица вперёд по рельефу (для геометрии головы)."""
    x, y, z = p
    if z > -2.0: return p
    u, v = x / W, (y - YC) / H
    hr = height(np.array(u), np.array(v)) + 0.45 * u * u + 0.12 * max(v - 0.55, 0) * 2 + 0.12 * max(abs(u) - 0.78, 0) * 4
    m = np.clip((0.92 - abs(u)) / 0.2, 0, 1) * np.clip((0.95 - v) / 0.25, 0, 1) * np.clip((v + 0.98) / 0.12, 0, 1)
    return np.array([x, y, z - k * float(hr) * float(m)])
