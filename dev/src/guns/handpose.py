"""Свои позы рук TACZ (static_idle) под конкретную пушку: кисть правой руки — на рукояти, левой — под цевьём,
плечи — сбоку-снизу, чтобы рука не проходила сквозь оружие. Прямая кинематика повторяет TACZ:
кость = T(смещение анимации, y наоборот) · T(опора в системе MC: y вниз) · R(анимации: Rz·Ry·Rx) · S;
рука рисуется ванильной моделью после поворота на 180° вокруг z; конец кисти — низ куба руки (y = 12 px)."""
import math, numpy as np
from scipy.optimize import minimize

def _R(rx, ry, rz):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx

def _M(R, t): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = t; return M

class FK:
    def __init__(s, bones): s.b = bones          # {имя: {'pivot', 'parent'}}
    def part(s, n, pose):
        b = s.b[n]; p = np.array(b['pivot'], float)
        if b.get('parent'):
            pp = np.array(s.b[b['parent']]['pivot'], float); pos = np.array([p[0] - pp[0], pp[1] - p[1], p[2] - pp[2]])
        else: pos = np.array([p[0], 24 - p[1], p[2]])
        off = np.zeros(3); R = np.eye(3); S = np.ones(3)
        if n in pose:
            o = pose[n].get('position', [0, 0, 0]); off = np.array([o[0], -o[1], o[2]])
            r = [math.radians(v) for v in pose[n].get('rotation', [0, 0, 0])]; R = _R(*r)
            S = np.array(pose[n].get('scale', [1, 1, 1]), float)
        return _M(np.eye(3), off) @ _M(np.eye(3), pos) @ _M(R @ np.diag(S), np.zeros(3))
    def world(s, n, pose):
        ch = []; m = n
        while m: ch.append(m); m = s.b[m].get('parent')
        M = np.eye(4)
        for m in reversed(ch): M = M @ s.part(m, pose)
        return M
    def arm(s, side, pose):
        """мировые (bedrock) точки: конец кисти, плечо, «ладонь» (направление), в координатах модели"""
        M = s.world(side + 'hand_pos', pose) @ _M(_R(0, 0, math.pi), np.zeros(3))
        sx = -1 if side == 'right' else 1
        def W(p): q = M @ np.r_[p, 1.0]; return np.array([q[0], 24 - q[1], q[2]])
        hand, sh = W([sx * 6, 12, 0]), W([sx * 6, 0, 0])
        palm = W([sx * 6 - sx * 2, 10, 0]) - W([sx * 6, 10, 0])      # внутренняя сторона руки
        return hand, sh, palm / (np.linalg.norm(palm) + 1e-9)

def solve(bones, side, hand_t, shoulder_t, palm_t, x0=None, base=None):
    """x0 — продолжить с прошлой позы (для ключей анимации: углы меняются плавно, без перекрутов)"""
    fk = FK(bones); n = side + 'hand'
    def f(x):
        pose = dict(base or {}); pose[n] = {'rotation': list(x[:3]), 'position': list(x[3:6]), 'scale': [1, x[6], 1]}
        h, s, p = fk.arm(side, pose)
        c = (np.sum((h - hand_t) ** 2) * 4 + np.sum((s - shoulder_t) ** 2) * 0.5 + 6 * (1 - np.dot(p, palm_t)) + 0.2 * (x[6] - 1.5) ** 2)
        return c if x0 is None else c + 0.0004 * np.sum((x[:3] - x0[:3]) ** 2)
    best = None
    if x0 is not None:
        best = minimize(f, x0, method='Powell', options={'maxiter': 8000, 'xtol': 1e-3, 'ftol': 1e-7})
    for rx in (() if x0 is not None else (60, 90, 120)):
        for rz in (0, 90, 180, 270):
            r = minimize(f, [rx, 0, rz, 0, 0, 0, 1.5], method='Powell', options={'maxiter': 6000, 'xtol': 1e-3, 'ftol': 1e-6})
            if best is None or r.fun < best.fun: best = r
    x = best.x
    pose = {'rotation': [round(v, 3) for v in x[:3]], 'position': [round(v, 3) for v in x[3:6]], 'scale': [1, round(x[6], 3), 1]}
    bp = dict(base or {}); bp[n] = pose
    h, s, p = fk.arm(side, bp)
    return pose, best.fun, h, s, np.array(x)

def key_pose(G, side, hand_t, shoulder_t, palm_t, x0):
    bones = {k: {'pivot': v['pivot'], 'parent': v.get('parent')} for k, v in G.bones.items()}
    pose, f, h, s, x = solve(bones, side, np.asarray(hand_t, float), np.asarray(shoulder_t, float), np.asarray(palm_t, float) / np.linalg.norm(palm_t), x0)
    return pose, x

def static_idle(G, grip_top, grip_front_z, hg_bottom, hg_z, hg_halfw=0.8):
    """grip_top — y верха рукояти; grip_front_z — z передней кромки рукояти; hg_bottom/hg_z — низ и середина цевья.
    +x в bedrock — левая сторона игрока (TACZ зеркалит)."""
    bones = {k: {'pivot': v['pivot'], 'parent': v.get('parent')} for k, v in G.bones.items()}
    cam = np.array(G.bones['idle_view']['pivot'], float)                 # камера от бедра; плечи — около неё, снизу
    r_hand = np.array([-0.5, grip_top - 1.9, grip_front_z - 0.4]); r_sh = cam + np.array([-9.0, -9.0, 3.0])
    l_hand = np.array([0.9, hg_bottom - 1.45, hg_z]); l_sh = cam + np.array([5.0, -11.0, -1.0])   # кисть под цевьём, чуть слева
    rp, rf, rh, rs, rx = solve(bones, 'right', r_hand, r_sh, np.array([1.0, 0, 0]))
    lp, lf, lh, ls, lx = solve(bones, 'left', l_hand, l_sh, np.array([-0.3, 0.95, 0]) / np.linalg.norm([-0.3, 0.95, 0]))
    G.hand = dict(r_hand=r_hand, r_sh=r_sh, l_hand=l_hand, l_sh=l_sh, rx=rx, lx=lx, rp=rp, lp=lp, grip_top=grip_top, grip_front_z=grip_front_z,
                  hg_bottom=hg_bottom, hz=hg_z)
    import os
    if os.environ.get('GUNDBG'): print('right', rh.round(2), rs.round(2), round(rf, 3), '| left', lh.round(2), ls.round(2), round(lf, 3))
    return {'loop': True, 'animation_length': 0.0417, 'bones': {'righthand': rp, 'lefthand': lp}}

def _surf(G, skip=()):
    """точки поверхности пушки (в системе костей: меши потом зеркалятся по x): вершины + центры и середины рёбер треугольников"""
    out = []
    for b, ch in G.ext.items():
        if b in skip: continue
        for c in ch:
            T = c[0][c[3]]
            out += [T.reshape(-1, 3), T.mean(1), (T[:, 0] + T[:, 1]) / 2, (T[:, 1] + T[:, 2]) / 2, (T[:, 0] + T[:, 2]) / 2]
    return np.vstack(out) * [-1, 1, 1]

def arm_pen(G, pose, side='left', skip=(), P=None, deep=1.0):
    """насколько пушка входит в руку (коробка 4×12.6×4 от плеча до конца кисти): (точек глубже deep px, точек в касании ≤ 0.6 px)"""
    bones = {k: {'pivot': v['pivot'], 'parent': v.get('parent')} for k, v in G.bones.items()}
    P = _surf(G, skip) if P is None else P
    M = FK(bones).world(side + 'hand_pos', pose) @ _M(_R(0, 0, math.pi), np.zeros(3)); sx = -1 if side == 'right' else 1
    q = (np.c_[P[:, 0], 24 - P[:, 1], P[:, 2], np.ones(len(P))] @ np.linalg.inv(M).T)[:, :3] - [sx * 6, 0, 0]
    d = np.minimum.reduce([2 - np.abs(q[:, 0]), 2 - np.abs(q[:, 2]), q[:, 1] - 4.0, 12.6 - q[:, 1]])   # плечо (y < 4) не считаем
    return int((d > deep).sum()), int(((d > -0.6) & (d <= deep)).sum())

def fist_count(G, pose, side='left', skip=('mag_standard',), mirror=False):
    return arm_pen(G, pose, side, skip)[0]
