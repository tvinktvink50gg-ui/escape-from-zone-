"""LOD для artmesh: кластеризация вершин (сетка по группе), выкидываем вырожденные треугольники, дописываем вторым уровнем."""
import struct, sys, numpy as np
def read(path):
    d = open(path, 'rb').read()
    mode, ng, nf, fps = struct.unpack('>iiif', d[24:40]); o = 40
    for g in range(ng):
        o += 16 + 48; has = struct.unpack('>i', d[o:o + 4])[0]; o += 4
        if has: o += 48 * nf
    nv = struct.unpack('>i', d[o:o + 4])[0]
    V = np.frombuffer(d[o + 4:o + 4 + nv * 64], '>f4').reshape(-1, 16).astype(np.float64)
    return d[:o + 4 + nv * 64], V
def decimate(V, cells):
    out = []
    G = V[:, :3]; hglob = max((G.max(0) - G.min(0)).max(), 1e-6) / cells
    for key in np.unique(V[:, [14, 15]], axis=0):
        m = (V[:, 14] == key[0]) & (V[:, 15] == key[1]); W = V[m]
        P = W[:, :3]; lo = P.min(0); h = hglob
        q = np.floor((P - lo) / h).astype(np.int64)
        uvq = np.floor(W[:, 6:8] * 24).astype(np.int64)                 # не склеиваем разные острова UV
        kk = q[:, 0] * 73856093 ^ q[:, 1] * 19349663 ^ q[:, 2] * 83492791 ^ uvq[:, 0] * 2654435761 ^ uvq[:, 1] * 40503
        uniq, inv = np.unique(kk, return_inverse=True)
        rep = np.zeros((len(uniq), 16)); cnt = np.zeros(len(uniq))
        np.add.at(rep, inv, W); np.add.at(cnt, inv, 1); rep /= cnt[:, None]
        first = np.full(len(uniq), -1); first[inv[::-1]] = np.arange(len(inv))[::-1]; rep[:, 6:14] = W[first, 6:14]  # UV/цвет от реальной вершины
        n = rep[:, 3:6]; rep[:, 3:6] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        rep[:, 14] = key[0]; rep[:, 15] = key[1]
        T = inv.reshape(-1, 3)
        ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
        out.append(rep[T[ok].reshape(-1)])
    return np.concatenate(out)
if __name__ == '__main__':
    path, cells = sys.argv[1], float(sys.argv[2])
    head, V = read(path)
    L = decimate(V, cells)
    open(path, 'wb').write(head + struct.pack('>i', len(L)) + L.astype('>f4').tobytes())
    print(path.split('/')[-1], len(V), '->', len(L))
