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
