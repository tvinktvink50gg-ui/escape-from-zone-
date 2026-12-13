"""Превью анимаций пустых рук от первого лица — та же математика, что в ArmsAnim.java (для подбора поз)."""
import sys, math, struct, numpy as np, cv2
sys.path.insert(0, '/root/w/arms'); import arms

def load(path):
    d = open(path, 'rb').read(); o = 8; n = struct.unpack('>i', d[4:8])[0]; M = {}
    for _ in range(n):
        ln = struct.unpack('>h', d[o:o + 2])[0]; o += 2; name = d[o:o + ln].decode(); o += ln
        cnt = struct.unpack('>i', d[o:o + 4])[0]; o += 4
        a = np.frombuffer(d[o:o + cnt * 44], '>f4').reshape(-1, 11).astype(float); o += cnt * 44
        M[name] = a
    return M

def mirror(a):
    b = a.reshape(-1, 4, 11)[:, ::-1, :].reshape(-1, 11).copy(); b[:, 0] *= -1; b[:, 3] *= -1; return b

def ry(a): return arms.rot_y(math.radians(a))
def rx(a): return arms.rot_x(math.radians(a))

def place(a, T, yaw, pitch, roll, s):
    """локальные координаты руки → камера: T · Ry(yaw) · Rx(pitch) · Ry(roll) · s · Rz(180)"""
    R = ry(yaw) @ rx(pitch) @ ry(roll) @ np.diag([-1, -1, 1.0])
    V = a[:, :3] @ R.T * s + T; N = a[:, 3:6] @ R.T
    Q = np.arange(len(a)).reshape(-1, 4)
    F = np.where(np.all(a[Q[:, 0], :3] == a[Q[:, 1], :3], 1)[:, None], Q[:, 1:4], Q[:, :3])
    return V, N, a[:, 6:8], a[:, 8:11], F

def frame(M, arm_params, W=640, H=360, fov=70):
    tex = arms.atlas()[:, :, :3].astype(float) / 255
    ch = []
    for side, (T, yaw, pitch, roll, s, pose) in arm_params.items():
        sl = M['sleeve'] if side == 'R' else mirror(M['sleeve'])
        hd = blend(M, pose); hd = hd if side == 'R' else mirror(hd)
        for a in (sl, hd): ch.append(place(a, np.array(T), yaw, pitch, roll, s))
    img = arms.render_tris(ch, tex, W * 2, H * 2, fov=fov, bg=150)
    return cv2.resize((img[:, :, ::-1] * 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_AREA)

def blend(M, pose):
    if isinstance(pose, str): return M['hand_' + pose]
    out = None
    for nm, w in pose.items():
        a = M['hand_' + nm] * w
        out = a if out is None else out + a
    return out

def bbox(M, arm_params, fov=70, aspect=16/9):
    """экранная рамка кисти каждой руки в долях экрана (−1..1)"""
    f = 1 / math.tan(math.radians(fov) / 2); out = {}
    for side, (T, yaw, pitch, roll, s, pose) in arm_params.items():
        hd = blend(M, pose); hd = hd if side == 'R' else mirror(hd)
        V = place(hd, np.array(T), yaw, pitch, roll, s)[0]
        Z = -V[:, 2]; X = V[:, 0] / Z * f / aspect; Y = V[:, 1] / Z * f
        out[side] = (round(X.min(), 2), round(X.max(), 2), round(Y.min(), 2), round(Y.max(), 2), round(Z.min(), 2))
    return out
