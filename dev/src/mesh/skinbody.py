"""Скруглённое тело игрока/НПС с развёрткой под стандартный скин 64×64 (тот же скин, что у обычной модели).
Строится сразу в пространстве модели Minecraft (y вниз), UV — по правилам ModelPart.Cube."""
import struct, numpy as np
from lp import Prim, rbox

# часть: (кость, бокс min, размеры, texOffs внутр., texOffs внешн., надув внешн., радиус)
def parts(slim):
    aw = 3 if slim else 4
    return [
        ('head', (-4, -8, -4), (8, 8, 8), (0, 0), (32, 0), 0.5, 1.15),
        ('body', (-4, 0, -2), (8, 12, 4), (16, 16), (16, 32), 0.25, 0.75),
        ('right_arm', (-4 - aw, -2 + 2, -2), (aw, 12, 4), (40, 16), (40, 32), 0.25, 0.85),
        ('left_arm', (4, -2 + 2, -2), (aw, 12, 4), (32, 48), (48, 48), 0.25, 0.85),
        ('right_leg', (-3.9, 12, -2), (4, 12, 4), (0, 16), (0, 32), 0.25, 0.7),
        ('left_leg', (-0.1, 12, -2), (4, 12, 4), (16, 48), (0, 48), 0.25, 0.7),
    ]

PIV = {'head': (0, 0, 0), 'body': (0, 0, 0), 'right_arm': (-5, 2, 0), 'left_arm': (5, 2, 0), 'right_leg': (-1.9, 12, 0), 'left_leg': (1.9, 12, 0)}
BONES = ['head', 'body', 'right_arm', 'left_arm', 'right_leg', 'left_leg']

def cube_uv(face, p, lo, size, tex):
    """UV точки p на грани face=(axis, sign) куба, как в ModelPart.Cube (в пикселях скина)."""
    X0, Y0, Z0 = lo; w, h, d = size; X1, Y1, Z1 = X0 + w, Y0 + h, Z0 + d
    U, V = tex
    u0, u1, u2, u3, u4, u5 = U, U + d, U + d + w, U + d + 2 * w, U + 2 * d + w, U + 2 * d + 2 * w
    v0, v1 = V, V + d
    x, y, z = p
    ax, sg = face
    if ax == 2 and sg < 0: return u1 + (x - X0), v1 + (y - Y0)          # север (перед)
    if ax == 2 and sg > 0: return u5 - (x - X0), v1 + (y - Y0)          # юг (спина)
    if ax == 0 and sg < 0: return u1 - (z - Z0), v1 + (y - Y0)          # запад (-x)
    if ax == 0 and sg > 0: return u2 + (z - Z0), v1 + (y - Y0)          # восток (+x)
    if ax == 1 and sg < 0: return u1 + (x - X0), v0 + (Z1 - z)          # верх (min y)
    return u2 + (x - X0), v1 - (z - Z0)                                 # низ (max y)

def build(slim):
    out = []   # (bone, kind, V, N, UV, Q)
    for bone, lo, size, tin, tout, infl, r in parts(slim):
        lo = np.array(lo, float); size = np.array(size, float)
        for kind, tex, inf, rr in ((0, tin, 0.0, r), (3, tout, infl, r + infl)):
            p = Prim(bone, 'skin', kind, rr)
            l2, h2 = lo - inf, lo + size + inf
            rbox(p, l2, h2, rr, seg=2)
            p.done()
            UV = np.zeros((len(p.V), 2))
            for i in range(len(p.V)):
                isl = p.I[i]; face = (isl // 2, -1 if isl % 2 == 0 else 1)
                q = (np.clip(p.V[i], l2, h2) - l2) / (h2 - l2) * size + lo      # на исходный куб
                # точку сажаем на плоскость своей грани
                ax = face[0]; q[ax] = lo[ax] if face[1] < 0 else lo[ax] + size[ax]
                # не даём UV вылезти за прямоугольник грани (полпикселя внутрь)
                for k in range(3):
                    if k != ax: q[k] = np.clip(q[k], lo[k] + 0.02, lo[k] + size[k] - 0.02)
                UV[i] = cube_uv(face, q, lo, size, tex)
            out.append((bone, kind, p.V, p.N, UV / 64.0, p.Q))
    return out

def export(path, slim):
    chunks = build(slim)
    with open(path, 'wb') as f:
        f.write(struct.pack('>ii', 0x53544D32, len(chunks)))
        for bone, kind, V, N, UV, Q in chunks:
            px, py, pz = PIV[bone]
            buf = bytearray(); n = 0
            for q in Q:
                for i in q:
                    buf += struct.pack('>8f', (V[i, 0] - px) / 16, (V[i, 1] - py) / 16, (V[i, 2] - pz) / 16,
                                       N[i, 0], N[i, 1], N[i, 2], UV[i, 0], UV[i, 1])
                n += 4
            f.write(struct.pack('>bbi', BONES.index(bone), kind, n)); f.write(buf)
    return sum(len(c[5]) for c in chunks)

if __name__ == '__main__':
    import sys
    d = sys.argv[1]
    print('default', export(d + '/body_default.bin', False), 'slim', export(d + '/body_slim.bin', True))
