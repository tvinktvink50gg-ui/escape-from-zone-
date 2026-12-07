import struct, numpy as np, sys
import suits
BONES = ['head', 'body', 'right_arm', 'left_arm', 'right_leg', 'left_leg']
PIV = {'head': (0, 0, 0), 'body': (0, 0, 0), 'right_arm': (-5, 2, 0), 'left_arm': (5, 2, 0), 'right_leg': (-1.9, 12, 0), 'left_leg': (1.9, 12, 0)}

def export(mesh, path, glass_alpha=0.42):
    chunks = []
    for bone, ps in mesh.parts.items():
        groups = {0: [], 1: [], 2: []}
        for V, N, C, F, emit in ps:
            kind = 2 if emit == 'glass' else (1 if emit else 0)
            groups[kind].append((V, N, C, F))
        for kind, lst in groups.items():
            if not lst: continue
            buf = bytearray(); n = 0
            px, py, pz = PIV[bone]
            for V, N, C, F in lst:
                X = (V[:, 0] - px) / 16; Y = ((24 - V[:, 1]) - py) / 16; Z = (V[:, 2] - pz) / 16
                NX, NY, NZ = N[:, 0], -N[:, 1], N[:, 2]
                a = int(glass_alpha * 255) if kind == 2 else 255
                col = np.clip(C * (0.75 if kind == 2 else 1), 0, 1)
                for f in F:
                    for i in (f[0], f[1], f[2], f[2]):
                        r, g, b = (col[i] * 255).astype(int)
                        buf += struct.pack('>6fI', X[i], Y[i], Z[i], NX[i], NY[i], NZ[i], (a << 24) | (r << 16) | (g << 8) | b)
                    n += 4
            chunks.append((BONES.index(bone), kind, n, bytes(buf)))
    with open(path, 'wb') as f:
        f.write(struct.pack('>ii', 0x5354414D, len(chunks)))
        for b, k, n, data in chunks:
            f.write(struct.pack('>bbi', b, k, n)); f.write(data)
    return sum(c[2] for c in chunks)

if __name__ == '__main__':
    import os
    os.makedirs(sys.argv[1], exist_ok=True)
    print('bastion verts', export(suits.bastion(), sys.argv[1] + '/bastion.bin'))
