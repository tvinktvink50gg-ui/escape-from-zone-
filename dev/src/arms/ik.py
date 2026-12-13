"""Пустые руки с локтем: двухзвенный IK (плечо→локоть→запястье) — та же математика, что в EmptyHands.java.
Поза руки (правой, в системе камеры): W — запястье, h — куда смотрят пальцы, pn — нормаль ладони, pole — куда торчит локоть."""
import sys, math, numpy as np, cv2
sys.path.insert(0, '/root/w/arms'); import arms
from sim import load, mirror, blend
S = 0.45
J0 = np.array([-1/16, (24 - arms.SHOULDER_Y - 2) / 16, 0]); J1 = np.array([-1/16, (24 - arms.ELBOW_Y - 2) / 16, 0]); J2 = np.array([-1/16, (24 - arms.WRIST_Y - 2) / 16, 0])
LU = (arms.SHOULDER_Y - arms.ELBOW_Y) / 16 * S; LF = (arms.ELBOW_Y - arms.WRIST_Y) / 16 * S
nz = lambda v: v / max(1e-9, np.linalg.norm(v))
def perp(v, u): return v - u * np.dot(v, u)
def seg_matrix(origin, X, Y, Z, J):
    M = np.eye(4); M[:3, 0] = X * S; M[:3, 1] = Y * S; M[:3, 2] = Z * S; M[:3, 3] = origin
    return M @ np.array([[1, 0, 0, -J[0]], [0, 1, 0, -J[1]], [0, 0, 1, -J[2]], [0, 0, 0, 1.0]])
def solve(sh, W, h, pn, pole, left):
    """→ матрицы плеча, предплечья, кисти (локальные координаты меша → камера)"""
    m = np.array([-1, 1, 1.0]) if left else np.ones(3)
    sh, W, h, pn, pole = sh * m, W * m, nz(h * m), nz(pn * m), nz(pole * m)
    d = W - sh; L = np.linalg.norm(d); L = min(L, (LU + LF) * 0.999); dirv = nz(d); W = sh + dirv * L
    a = (LU * LU - LF * LF + L * L) / (2 * L); hh = math.sqrt(max(0.0, LU * LU - a * a))
    p = nz(perp(pole, dirv)); E = sh + dirv * a + p * hh
    uu = nz(E - sh); uf = nz(W - E)
    sgn = -1 if left else 1                                   # у левой (зеркальной) ладонь смотрит в −X меша
    # кисть: Y — пальцы, X — ладонь (правая) ; ортогонализуем
    hY = h; hX = nz(perp(pn, hY)) * sgn; hZ = np.cross(hX, hY)
    # предплечье: Y — вдоль, X — поворачивается вслед за ладонью
    fY = uf; fX = nz(perp(hX, fY)); fZ = np.cross(fX, fY)
    # плечо: локоть сгибается вперёд — предплечье лежит по −Z плеча
    uY = uu; bz = perp(uf, uY)
    uZ = -nz(bz) if np.linalg.norm(bz) > 1e-3 else nz(perp(-p, uY)); uX = np.cross(uY, uZ)
    j = lambda J: J * m
    return (seg_matrix(sh, uX, uY, uZ, j(J0)), seg_matrix(E, fX, fY, fZ, j(J1)), seg_matrix(W, hX, hY, hZ, j(J2)))
def apply(a, M):
    V = a[:, :3] @ M[:3, :3].T + M[:3, 3]; N = a[:, 3:6] @ M[:3, :3].T; N /= np.linalg.norm(N, axis=1, keepdims=True)
    Q = np.arange(len(a)).reshape(-1, 4)
    F = np.where(np.all(a[Q[:, 0], :3] == a[Q[:, 1], :3], 1)[:, None], Q[:, 1:4], Q[:, :3])
    return V, N, a[:, 6:8], a[:, 8:11], F
def frame(M, pr, pl=None, W=480, H=270):
    tex = arms.atlas()[:, :, :3].astype(float) / 255; ch = []
    for p, left in ((pr, False), (pl or pr, True)):
        U, Fo, Hm = solve(np.array(p['sh'], float), np.array(p['W'], float), np.array(p['h'], float), np.array(p['pn'], float), np.array(p['pole'], float), left)
        g = lambda n: mirror(M[n]) if left else M[n]
        hd = blend(M, p['fing']); hd = mirror(hd) if left else hd
        ch += [apply(g('upper'), U), apply(g('fore'), Fo), apply(hd, Hm)]
    img = arms.render_tris(ch, tex, W * 2, H * 2, fov=70, bg=150)
    return cv2.resize((img[:, :, ::-1] * 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_AREA)
