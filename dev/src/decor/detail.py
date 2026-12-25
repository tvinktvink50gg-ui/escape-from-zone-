"""Огромные вещи (экскаватор, краны, радар): одной картинки на них не хватает — вышло бы 7 точек на блок. Поэтому цвет берётся в углы треугольников с запечённой картинки, а рисунок краски, царапин и ржавчины — общий, 128 точек на блок (textures/block/detail.png).
mesh/<ид>.dt: 'DT1', число треугольников; по углам x,y,z (float, до масштаба 1,12), нормаль (3 байта), цвет (3 байта), u,v (uint16)."""
import os, sys, struct, numpy as np, cv2
BIGS = ('excavator', 'gallery', 'crane_gantry', 'crane_bridge', 'radar', 'emitter'); S = 1.12; GR = 2.0; TILE = 4.0; NORM = .80
def clip(poly, a, lo, hi):
    """обрезать многоугольник (строки: координата в плоскости 0,1 …) полосой lo..hi по столбцу a"""
    for v, sg in ((lo, 1), (hi, -1)):
        out = []
        for i in range(len(poly)):
            p, q = poly[i], poly[(i + 1) % len(poly)]; dp, dq = (p[a] - v) * sg, (q[a] - v) * sg
            if dp >= 0: out.append(p)
            if dp * dq < 0: out.append(p + (q - p) * (dp / (dp - dq)))
        poly = out
        if len(poly) < 3: return []
    return poly
def make(dm, im, out):
    b = open(dm, 'rb').read(); k = struct.unpack('>i', b[4:8])[0]; r = np.frombuffer(b[8:], dtype=[('p', '>f4', 3), ('n', 'i1', 3), ('b', 'u1'), ('t', '>u2', 2)]); P = r['p'].astype(float).reshape(k, 3, 3) * S; N = r['n'].astype(float).reshape(k, 3, 3); T = r['t'].astype(float).reshape(k, 3, 2) / 65535; I = cv2.GaussianBlur(im, (0, 0), 1.1).astype(np.float32); w = I.shape[0]
    Tc = T * .8 + T.mean(1, keepdims=True) * .2; C = I[np.clip((Tc[..., 1] * w).astype(int), 0, w - 1), np.clip((Tc[..., 0] * w).astype(int), 0, w - 1)][..., ::-1]; m = C.mean(1, keepdims=True); C = m + (C - m) * .75; F = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ax = np.abs(F).argmax(1); R_ = []
    for i in range(k):
        o = [a for a in range(3) if a != ax[i]]; o = o if ax[i] != 0 else [2, 1]; UV = P[i][:, o]; V = np.concatenate([UV, P[i], N[i], C[i]], 1); lo, hi = np.floor(UV.min(0) / GR + 1e-6).astype(int), np.ceil(UV.max(0) / GR - 1e-6).astype(int)
        for a in range(lo[0], max(hi[0], lo[0] + 1)):
            q0 = clip(list(V), 0, a * GR, a * GR + GR) if hi[0] - lo[0] > 1 else list(V)
            for c in range(lo[1], max(hi[1], lo[1] + 1)):
                q = clip(q0, 1, c * GR, c * GR + GR) if hi[1] - lo[1] > 1 else q0
                if len(q) < 3: continue
                q = np.array(q); ba, bc = np.floor(a * GR / TILE) * TILE, np.floor(c * GR / TILE) * TILE; q[:, 0] = (q[:, 0] - ba) / TILE; q[:, 1] = 1 - (q[:, 1] - bc) / TILE; R_ += [q[[0, j, j + 1]] for j in range(1, len(q) - 1) if np.linalg.norm(np.cross(q[j, 2:5] - q[0, 2:5], q[j + 1, 2:5] - q[0, 2:5])) > 1e-7]
    R_ = np.concatenate(R_); z = np.zeros(len(R_), dtype=[('p', '>f4', 3), ('n', 'i1', 3), ('c', 'u1', 3), ('t', '>u2', 2)]); z['p'] = R_[:, 2:5] / S; z['n'] = np.clip(np.round(R_[:, 5:8]), -127, 127); z['c'] = np.clip(np.round(R_[:, 8:11] / NORM), 0, 255); z['t'] = np.round(np.clip(R_[:, :2], 0, 1) * 65535); open(out, 'wb').write(b'DT1\0' + struct.pack('>i', len(z) // 3) + z.tobytes()); return k, len(z) // 3
def picture(p):
    """общий рисунок: светлое поле, зерно, царапины, сколы до грунта, ржавые пятна и потёки — умножается на цвет вещи"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../style/py')); from lib import fft, sm, blur, shade, mix, fill, streak0, N as Q
    c = fill(np.array([1, 1, 1], np.float32)) * (1 + .055 * fft(7100, 2.2, 1, 40) + .035 * fft(7101, .8, 20, 220))[..., None]; H = .25 * fft(7102, 1, 20, 200); sc = sum((fft(7103 + i, .7, 6, 220, ax=a, ay=b) > 2.45) * 1. for i, (a, b) in enumerate(((1, 14), (14, 1)))); c = c * (1 + .16 * blur(sc.astype(np.float32), .6))[..., None]
    m = fft(7110, 1.7, 2, 170) + .35 * fft(7111, .8, 20, 220); a = sm(1.62, 1.72, m); ha = sm(1.0, 1.62, m) * (1 - a); c = mix(c, c * np.array([.90, .80, .70], np.float32), ha * .8); ru = np.array([.50, .33, .24], np.float32) * (1 + .22 * fft(7112, .9, 10, 220))[..., None]; c = mix(c, ru, a); H = H - 1.4 * a; st = streak0(7113, 1.1, 120); c = mix(c, c * np.array([.80, .64, .50], np.float32), st * .75); g = sm(.4, 1.8, fft(7114, 2.1, 1, 50) + .3 * fft(7115, .8, 20, 200)); c = mix(c, c * np.array([.74, .70, .62], np.float32), g * .5); c = c * shade(H, .4)[..., None]
    cv2.imwrite(p, (np.clip(c * NORM, 0, 1)[..., ::-1] * 255).astype(np.uint8)) if p.endswith('.jpg') else open(p, 'wb').write(cv2.imencode('.jpg', (np.clip(c * NORM, 0, 1)[..., ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes())
