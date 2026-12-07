# Скруглённые модели костюмов под тело stalzone (body_default) + 3D-снаряжение.
import sys, os, struct, math, numpy as np
sys.path.insert(0, os.path.expanduser('~/w/mesh'))
from lp import Prim, rbox
import gen3d as G
from PIL import Image

BONES = ['head', 'body', 'right_arm', 'left_arm', 'right_leg', 'left_leg']
PIV = G.PIV
TW = 128.0

def cube_uv(face, q, lo, size, tex):
    X0, Y0, Z0 = lo; w, h, d = size; Z1 = Z0 + d
    U, V = tex
    u1, u2, u5 = U + d, U + d + w, U + 2 * d + 2 * w
    v0, v1 = V, V + d
    x, y, z = q; ax, sg = face
    if ax == 2 and sg < 0: return u1 + (x - X0), v1 + (y - Y0)
    if ax == 2 and sg > 0: return u5 - (x - X0), v1 + (y - Y0)
    if ax == 0 and sg < 0: return u1 - (z - Z0), v1 + (y - Y0)
    if ax == 0 and sg > 0: return u2 + (z - Z0), v1 + (y - Y0)
    if ax == 1 and sg < 0: return u1 + (x - X0), v0 + (Z1 - z)
    return u2 + (x - X0), v1 - (z - Z0)

class Mesh:
    def __init__(s): s.ch = []          # (bone, V(model px), N, UV(0..1), Q)
    def add(s, bone, V, N, UV, Q): s.ch.append((bone, np.asarray(V, float), np.asarray(N, float), np.asarray(UV, float), np.asarray(Q, int)))
    def box(s, bone, lo, size, tex, infl, r, seg=2):
        lo = np.array(lo, float); size = np.array(size, float)
        p = Prim(bone, 'x', 0, r); l2, h2 = lo - infl, lo + size + infl
        rbox(p, l2, h2, r, seg=seg); p.done()
        UV = np.zeros((len(p.V), 2))
        for i in range(len(p.V)):
            isl = p.I[i]; face = (isl // 2, -1 if isl % 2 == 0 else 1)
            q = (np.clip(p.V[i], l2, h2) - l2) / (h2 - l2) * size + lo
            ax = face[0]; q[ax] = lo[ax] if face[1] < 0 else lo[ax] + size[ax]
            for k in range(3):
                if k != ax: q[k] = np.clip(q[k], lo[k] + 0.1, lo[k] + size[k] - 0.1)
            UV[i] = cube_uv(face, q, lo, size, tex)
        s.add(bone, p.V, p.N, UV / TW, p.Q)
    def disc(s, bone, c, axis, R, depth, cap, side, dome=0.0, seg=20):
        """Цилиндр по оси axis (вперёд от c), крышка с круглой развёрткой cap, боковина side."""
        c = np.array(c, float); ax = np.array(axis, float); ax /= np.linalg.norm(ax)
        ref = np.array([0, 1, 0.]) if abs(ax[1]) < .9 else np.array([1, 0, 0.])
        e1 = np.cross(ref, ax); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
        V, N, UV, Q = [], [], [], []
        def v(p, n, uv): V.append(p); N.append(n); UV.append(uv); return len(V) - 1
        # боковина
        su, sv, sw, sh = side
        rows = []
        for j, t in enumerate((0.0, depth)):
            row = []
            for k in range(seg + 1):
                a = 2 * math.pi * k / seg; d = math.cos(a) * e1 + math.sin(a) * e2
                row.append(v(c + ax * t + d * R, d, (su + sw * k / seg, sv + sh * j)))
            rows.append(row)
        for k in range(seg): Q.append((rows[0][k], rows[0][k + 1], rows[1][k + 1], rows[1][k]))
        # крышка: кольца, центр выпуклый на dome
        cu, cv, cw, chh = cap; fr = [1.0, 0.86, 0.79, 0.6, 0.35, 0.0]
        rings = []
        for f in fr:
            ring = []
            z = depth + (dome * (1 - (f / 0.79) ** 2) if f <= 0.79 else 0)
            for k in range(seg + 1):
                a = 2 * math.pi * k / seg; d = math.cos(a) * e1 + math.sin(a) * e2
                nn = ax if f > 0.79 else (ax + d * (f / 0.79) * dome * 1.2 / R); nn = nn / np.linalg.norm(nn)
                ring.append(v(c + ax * z + d * R * f, nn, (cu + cw / 2 + math.cos(a) * f * cw / 2, cv + chh / 2 - math.sin(a) * f * chh / 2)))
            rings.append(ring)
        for i in range(len(fr) - 1):
            for k in range(seg): Q.append((rings[i][k], rings[i + 1][k], rings[i + 1][k + 1], rings[i][k + 1]))
        s.add(bone, V, N, np.array(UV) / TW, Q)

def gp(name):  # деталь из таблицы gen3d в координатах модели
    p = G.PD[name]; px, py, pz = PIV[p[1]]
    return p[1], (p[4] + px, p[5] + py, p[6] + pz), (p[7], p[8], p[9]), (p[2], p[3]), p[10]

RAD = {'hood': (1.9, 3), 'helmet': (2.3, 3), 'sphere': (3.6, 3), 'snout': (1.1, 3), 'vest': (0.7, 2), 'pouch': (0.4, 2), 'pack': (1.0, 2),
       'tank': (1.9, 3), 'pad_r': (1.3, 2), 'pad_l': (1.3, 2), 'knee_r': (0.45, 2), 'knee_l': (0.45, 2), 'thigh': (0.4, 2), 'coat_r': (0.9, 2), 'coat_l': (0.9, 2)}
INF = {'hood': 0.8, 'helmet': 0.78, 'sphere': 1.35, 'vest': 0.72, 'coat_r': 0.6, 'coat_l': 0.6, 'pad_r': 0.14, 'pad_l': 0.14}
SHIFT = {'pouch': (0, 0, -0.15), 'pack': (0, 0, 0.1), 'tank': (0, 0, 0.25)}

def build(flags):
    m = Mesh()
    base = [('head', (-4, -8, -4), (8, 8, 8), (0, 0), 0.56, 1.7), ('body', (-4, 0, -2), (8, 12, 4), (16, 16), 0.32, 1.05),
            ('right_arm', (-8, 0, -2), (4, 12, 4), (40, 16), 0.32, 1.15), ('left_arm', (4, 0, -2), (4, 12, 4), (32, 48), 0.32, 1.15),
            ('right_leg', (-3.9, 12, -2), (4, 12, 4), (0, 16), 0.3, 1.0), ('left_leg', (-0.1, 12, -2), (4, 12, 4), (16, 48), 0.3, 1.0)]
    for bone, lo, sz, tex, inf, r in base: m.box(bone, lo, sz, tex, inf, r)
    for nm in flags:
        if nm in ('snout', 'filter', 'lens_r', 'lens_l'): continue
        bone, lo, sz, tex, inf = gp(nm)
        lo = np.add(lo, SHIFT.get(nm, (0, 0, 0)))
        r, seg = RAD[nm]; m.box(bone, lo, sz, tex, INF.get(nm, inf), r, seg)
    if 'snout' in flags:
        m.box('head', (-2.3, -3.4, -5.55), (4.6, 3.1, 1.8), (96, 12), 0.0, 1.05, 3)
        m.disc('head', (0, -1.75, -5.2), (0, 0.42, -1), 1.5, 1.9, G.FCAP, G.FSIDE, dome=0.1)
        for sx in (-1, 1):
            m.disc('head', (sx * 2.05, -4.15, -4.45), (sx * 0.12, 0, -1), 1.38, 0.62, G.LENS, G.LRIM, dome=0.3)
    return m

def export(m, path):
    with open(path, 'wb') as f:
        f.write(struct.pack('>ii', 0x53544D32, len(m.ch)))
        for bone, V, N, UV, Q in m.ch:
            px, py, pz = PIV[bone]; buf = bytearray(); n = 0
            for q in Q:
                for i in q:
                    buf += struct.pack('>8f', (V[i, 0] - px) / 16, (V[i, 1] - py) / 16, (V[i, 2] - pz) / 16, N[i, 0], N[i, 1], N[i, 2], UV[i, 0], UV[i, 1])
                n += 4
            f.write(struct.pack('>bbi', BONES.index(bone), 0, n)); f.write(buf)
    return sum(len(c[4]) for c in m.ch)

L0 = np.array([0.2, -1.0, -0.7]); L0 /= np.linalg.norm(L0)
L1 = np.array([-0.2, -1.0, 0.7]); L1 /= np.linalg.norm(L1)
def render(m, tex, yaw=-30, size=(260, 420), scale=11, pitch=10, bg=(52, 54, 50)):
    T = np.asarray(tex).astype(float) / 255; TH, TWp = T.shape[:2]
    ya, pi = math.radians(yaw), math.radians(pitch)
    Ry = np.array([[math.cos(ya), 0, math.sin(ya)], [0, 1, 0], [-math.sin(ya), 0, math.cos(ya)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(pi), -math.sin(pi)], [0, math.sin(pi), math.cos(pi)]])
    R = Rx @ Ry; W, H = size
    img = np.zeros((H, W, 3)); img[:] = np.array(bg) / 255; zb = np.full((H, W), np.inf)
    for bone, V, N, UV, Q in m.ch:
        Vc = (V - [0, 7, 0]) @ R.T; Nc = N
        sx, sy, sz = W / 2 + Vc[:, 0] * scale, H / 2 + Vc[:, 1] * scale, Vc[:, 2]
        lit = np.clip(0.4 + 0.6 * (np.clip(Nc @ L0, 0, 1) + np.clip(Nc @ L1, 0, 1)), 0, 1)
        for q in Q:
            for a, b, c in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                if a == b or b == c or a == c: continue
                xs, ys = sx[[a, b, c]], sy[[a, b, c]]
                x0, x1 = int(max(0, np.floor(xs.min()))), int(min(W - 1, np.ceil(xs.max())))
                y0, y1 = int(max(0, np.floor(ys.min()))), int(min(H - 1, np.ceil(ys.max())))
                if x1 < x0 or y1 < y0: continue
                den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
                if abs(den) < 1e-9: continue
                X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
                w0 = ((ys[1] - ys[2]) * (X - xs[2]) + (xs[2] - xs[1]) * (Y - ys[2])) / den
                w1 = ((ys[2] - ys[0]) * (X - xs[2]) + (xs[0] - xs[2]) * (Y - ys[2])) / den
                w2 = 1 - w0 - w1
                mm = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
                if not mm.any(): continue
                z = w0 * sz[a] + w1 * sz[b] + w2 * sz[c]
                sub = zb[y0:y1 + 1, x0:x1 + 1]; mm &= z < sub
                if not mm.any(): continue
                u = w0 * UV[a, 0] + w1 * UV[b, 0] + w2 * UV[c, 0]; v = w0 * UV[a, 1] + w1 * UV[b, 1] + w2 * UV[c, 1]
                tx = T[np.clip((v * TH).astype(int), 0, TH - 1), np.clip((u * TWp).astype(int), 0, TWp - 1)]
                mm &= tx[..., 3] > 0.1
                li = w0 * lit[a] + w1 * lit[b] + w2 * lit[c]
                reg = img[y0:y1 + 1, x0:x1 + 1]
                sub[mm] = z[mm]; reg[mm] = (tx[..., :3] * li[..., None])[mm]
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))

if __name__ == '__main__':
    OUT = G.OUT; os.makedirs(OUT + '/mesh', exist_ok=True)
    only = sys.argv[1:]
    meta = {}
    for line in open(OUT + '/flags.txt'):
        a = line.split(); meta[a[0]] = (a[1], a[2].split(',') if len(a) > 2 else [])
    tiles = []
    for id_, (cls, flags) in meta.items():
        if only and id_ not in only: continue
        tex = Image.open(f'{OUT}/suit/{id_}.png').convert('RGBA')
        m = build(flags); n = export(m, f'{OUT}/mesh/{id_}.bin')
        a = render(m, tex, -30); b = render(m, tex, 150)
        t = Image.new('RGB', (520, 420)); t.paste(a, (0, 0)); t.paste(b, (260, 0)); tiles.append((id_, t))
        ic = render(m, tex, -30, size=(260, 420), bg=(0, 0, 0))
        icon = ic.crop(Image.fromarray((np.asarray(ic).sum(-1) > 0).astype(np.uint8) * 255).getbbox())
        sc = 32 / max(icon.size); icon = icon.resize((max(1, int(icon.size[0] * sc)), max(1, int(icon.size[1] * sc))), Image.LANCZOS)
        al = Image.fromarray(((np.asarray(icon).sum(-1) > 12) * 255).astype(np.uint8))
        out = Image.new('RGBA', (32, 32)); icon = icon.convert('RGBA'); icon.putalpha(al)
        out.paste(icon, ((32 - icon.size[0]) // 2, (32 - icon.size[1]) // 2)); out.save(f'{OUT}/item/{id_}.png')
    cols = 4; rows = (len(tiles) + cols - 1) // cols
    from PIL import ImageDraw
    sh = Image.new('RGB', (cols * 520, rows * 440), (40, 40, 36)); dr = ImageDraw.Draw(sh)
    for k, (id_, t) in enumerate(tiles):
        x, y = (k % cols) * 520, (k // cols) * 440; sh.paste(t, (x, y + 20)); dr.text((x + 6, y + 4), id_, fill=(230, 230, 210))
    sh.save(OUT + '/preview_mesh.png')
