"""Правка уже собранного пака (без исходников glTF): зеркалить сторону, вырезать, залатать.
Координаты — как в geo пака (x — бок, y — вверх, z — вдоль ствола, дуло в минусе).
  python3 packpatch.py <pack> <ид> mirror zmin zmax ymin ymax [+1|-1]   — сторона со знаком (+1) копируется на другую, другая в коробке удаляется
  python3 packpatch.py <pack> <ид> squeeze zmin zmax ymin ymax a k [кости] — бока в коробке: |x|>a → a+(|x|−a)·k
"""
import json, sys, os, numpy as np

def path(pack, gid): return os.path.join(pack, 'assets/zone/geo_models/gun', gid + '_geo.json')
def load(pack, gid): return json.load(open(path(pack, gid)))
def save(pack, gid, geo): json.dump(geo, open(path(pack, gid), 'w'), separators=(',', ':'))

def mirror(geo, zmin, zmax, ymin, ymax, side=1, xmin=0.02, bones=None):
    """в коробке: удалить грани стороны -side, добавить зеркальные копии граней стороны side"""
    n_del = n_add = 0
    for b in geo['minecraft:geometry'][0]['bones']:
        pm = b.get('poly_mesh')
        if not pm or (bones and b['name'] not in bones): continue
        P = np.array(pm['positions'], float); N = np.array(pm['normals'], float)
        keep, add = [], []
        for q in pm['polys']:
            c = P[[k[0] for k in q[:3]]].mean(0)
            inside = zmin <= c[2] <= zmax and ymin <= c[1] <= ymax
            if inside and side * c[0] < -xmin: n_del += 1; continue
            keep.append(q)
            if inside and side * c[0] > xmin: add.append(q)
        if add:
            pos = pm['positions']; nor = pm['normals']; pmap, nmap = {}, {}
            for q in add:
                nq = []
                for (pi, ni, ui) in [q[0], q[2], q[1], q[1]]:          # обратный обход — зеркало
                    if pi not in pmap: pmap[pi] = len(pos); x, y, z = pos[pi]; pos.append([-x, y, z])
                    if ni not in nmap: nmap[ni] = len(nor); x, y, z = nor[ni]; nor.append([-x, y, z])
                    nq.append([pmap[pi], nmap[ni], ui])
                keep.append(nq); n_add += 1
        pm['polys'] = keep
    return n_del, n_add

def squeeze(geo, zmin, zmax, ymin, ymax, a, k, bones=None):
    """в коробке сжать бока к оси: |x| > a → a + (|x| − a)·k (цевье прижать к ствольной коробке)"""
    n = 0
    for b in geo['minecraft:geometry'][0]['bones']:
        pm = b.get('poly_mesh')
        if not pm or (bones and b['name'] not in bones): continue
        for p in pm['positions']:
            x, y, z = p
            if zmin <= z <= zmax and ymin <= y <= ymax and abs(x) > a:
                p[0] = (a + (abs(x) - a) * k) * (1 if x > 0 else -1); n += 1
    return n

if __name__ == '__main__':
    pack, gid, op = sys.argv[1:4]
    geo = load(pack, gid)
    if op == 'mirror':
        a = [float(v) for v in sys.argv[4:8]]; side = int(sys.argv[8]) if len(sys.argv) > 8 else 1
        print('удалено/добавлено', mirror(geo, *a, side=side))
    if op == 'squeeze':   # squeeze zmin zmax ymin ymax a k [кость,кость]
        a = [float(v) for v in sys.argv[4:10]]; bones = sys.argv[10].split(',') if len(sys.argv) > 10 else None
        print('вершин', squeeze(geo, *a, bones=bones))
    save(pack, gid, geo)

def cut_z(geo, z0, box, bones=None, ax=2):
    """разрезать грани плоскостью z=z0 (ax=1 — y=z0) (в коробке x0,x1,y0,y1) — добавить вершины посреди длинных граней"""
    x0, x1, y0, y1 = box; n = 0
    for b in geo['minecraft:geometry'][0]['bones']:
        pm = b.get('poly_mesh')
        if not pm or (bones and b['name'] not in bones): continue
        P, N, U = pm['positions'], pm['normals'], pm['uvs']; cache = {}; out = []
        def mid(c0, c1):
            k = (tuple(c0), tuple(c1)); kr = (tuple(c1), tuple(c0))
            if k in cache: return cache[k]
            if kr in cache: return cache[kr]
            a = (z0 - P[c0[0]][ax]) / (P[c1[0]][ax] - P[c0[0]][ax])
            lerp = lambda A, i, j: [A[i][t] + a * (A[j][t] - A[i][t]) for t in range(len(A[i]))]
            P.append(lerp(P, c0[0], c1[0])); N.append(lerp(N, c0[1], c1[1])); U.append(lerp(U, c0[2], c1[2]))
            r = [len(P) - 1, len(N) - 1, len(U) - 1]; cache[k] = r; return r
        for q in pm['polys']:
            poly = [q[0]] + [c for i, c in enumerate(q[1:], 1) if c != q[i - 1]]
            if len(poly) > 1 and poly[-1] == poly[0]: poly = poly[:-1]
            zs = [P[c[0]][ax] for c in poly]; cx = [P[c[0]][0] for c in poly]; cy = [P[c[0]][1] for c in poly]
            if not (min(zs) < z0 < max(zs)) or not (x0 <= sum(cx) / len(cx) <= x1 and y0 <= sum(cy) / len(cy) <= y1):
                out.append(q); continue
            A, Bp = [], []
            for i, c in enumerate(poly):
                d = poly[(i + 1) % len(poly)]; (A if P[c[0]][ax] < z0 else Bp).append(c)
                if (P[c[0]][ax] < z0) != (P[d[0]][ax] < z0):
                    m = mid(c, d); A.append(m); Bp.append(m)
            for pg in (A, Bp):
                for i in range(1, len(pg) - 1): out.append([pg[0], pg[i], pg[i + 1], pg[i + 1]])
            n += 1
        pm['polys'] = out
    return n

def renormal(geo, bones, box=None, angle=55):
    """пересчитать нормали граней в коробке по новой форме (после растяжений старые нормали дают тёмные пятна в игре);
    сглаживание по граням с общим углом < angle°, лицевые и обратные копии не смешиваются"""
    ca = np.cos(np.radians(angle)); n = 0
    for b in geo['minecraft:geometry'][0]['bones']:
        pm = b.get('poly_mesh')
        if not pm or b['name'] not in bones: continue
        P = np.array(pm['positions'], float); N = pm['normals']
        sel = []
        for qi, q in enumerate(pm['polys']):
            V = P[[c[0] for c in q]]; c = V.mean(0)
            if box and not all(box[2*i] <= c[i] <= box[2*i+1] for i in range(3)): continue
            g = np.cross(V[1] - V[0], V[2] - V[0]) + np.cross(V[2] - V[0], V[3] - V[0]); l = np.linalg.norm(g)
            if l < 1e-9: continue
            sel.append((qi, g / l, l))
        by = {}
        for qi, g, l in sel:
            for c in set(k[0] for k in pm['polys'][qi]): by.setdefault(c, []).append((g, l))
        for qi, g, l in sel:
            q = pm['polys'][qi]; nq = []
            for (pi, ni, ui) in q:
                acc = sum(gg * ll for gg, ll in by[pi] if np.dot(gg, g) > ca)
                acc = acc / (np.linalg.norm(acc) + 1e-12); N.append([float(v) for v in acc]); nq.append([pi, len(N) - 1, ui]); n += 1
            pm['polys'][qi] = nq
    return n

def add_backfaces(geo, bones):
    """каждой грани — обратная копия с той же диагональью (после drop + разрезов)"""
    n = 0
    for b in geo['minecraft:geometry'][0]['bones']:
        pm = b.get('poly_mesh')
        if not pm or b['name'] not in bones: continue
        N = pm['normals']; add = []
        for f in pm['polys']:
            bq = []
            for (pi, ni, ui) in [f[0], f[3], f[2], f[1]]:
                N.append([-v for v in N[ni]]); bq.append([pi, len(N) - 1, ui])
            add.append(bq); n += 1
        pm['polys'] += add
    return n

def rebuild_backfaces(geo, bones, box=None, drop=False):
    """двусторонние грани: обратная копия должна быть точным зеркалом лицевой (та же диагональ),
    иначе после разрезов копии делятся по-разному и в игре мерцают полосами (z-fighting).
    Пары ищутся по набору вершин; лицевая — та, у которой нормали совпадают с обходом. Вызывать ДО изменения формы."""
    n = 0
    for b in geo['minecraft:geometry'][0]['bones']:
        pm = b.get('poly_mesh')
        if not pm or b['name'] not in bones: continue
        P = np.array(pm['positions'], float); N = pm['normals']
        key = lambda q: frozenset(tuple(np.round(P[c[0]], 4)) for c in q)
        groups, keep = {}, []
        for q in pm['polys']:
            c = P[[k[0] for k in q]].mean(0)
            if box and not all(box[2*i] <= c[i] <= box[2*i+1] for i in range(3)): keep.append(q); continue
            groups.setdefault(key(q), []).append(q)
        for qs in groups.values():
            if len(qs) < 2: keep.extend(qs); continue
            def front(q):
                V = P[[k[0] for k in q]]; g = np.cross(V[1] - V[0], V[2] - V[0]) + np.cross(V[2] - V[0], V[3] - V[0])
                return float(np.dot(g, np.sum([N[k[1]] for k in q], 0)))
            f = max(qs, key=front); keep.append(f)
            if drop: n += 1; continue
            bq = []
            for (pi, ni, ui) in [f[0], f[3], f[2], f[1]]:
                N.append([-v for v in N[ni]]); bq.append([pi, len(N) - 1, ui])
            keep.append(bq); n += 1
        pm['polys'] = keep
    return n
