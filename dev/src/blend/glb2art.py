"""glb (Meshy, узловая анимация) → artmesh «Артефактов Зоны» + атлас альбедо/свечения с мипами + иконка 64x64."""
import json, struct, sys, os, io, math, numpy as np
from PIL import Image

CT = {5126: ('<f4', 4), 5123: ('<u2', 2), 5125: ('<u4', 4), 5121: ('<u1', 1)}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

def load(path):
    d = open(path, 'rb').read(); o = 12; J = B = None
    while o < len(d):
        L, t = struct.unpack('<II', d[o:o + 8]); c = d[o + 8:o + 8 + L]; o += 8 + L
        if t == 0x4E4F534A: J = json.loads(c)
        else: B = c
    return J, B

def acc(J, B, i):
    a = J['accessors'][i]; dt, sz = CT[a['componentType']]; n = NC[a['type']]
    if 'bufferView' not in a:
        arr = np.zeros((a['count'], n))
        sp = a.get('sparse')
        if sp:
            ii, vv = sp['indices'], sp['values']; c = sp['count']
            ib = J['bufferViews'][ii['bufferView']]; idt, isz = CT[ii['componentType']]
            ix = np.frombuffer(B, idt, count=c, offset=ib.get('byteOffset', 0) + ii.get('byteOffset', 0))
            vb = J['bufferViews'][vv['bufferView']]
            val = np.frombuffer(B, dt, count=c * n, offset=vb.get('byteOffset', 0) + vv.get('byteOffset', 0)).reshape(c, n)
            arr[ix.astype(int)] = val
        return arr
    bv = J['bufferViews'][a['bufferView']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', sz * n)
    raw = np.frombuffer(B, np.uint8, count=st * (a['count'] - 1) + sz * n, offset=off)
    if st == sz * n: arr = np.frombuffer(raw.tobytes(), dt).reshape(a['count'], n)
    else: arr = np.stack([np.frombuffer(raw[k * st:k * st + sz * n].tobytes(), dt) for k in range(a['count'])])
    arr = arr.astype(np.float64)
    if a.get('normalized'): arr /= {5121: 255, 5123: 65535}[a['componentType']]
    return arr

def image(J, B, ti):
    if ti is None: return None
    src = J['textures'][ti]['source']; bv = J['bufferViews'][J['images'][src]['bufferView']]
    o = bv.get('byteOffset', 0); return Image.open(io.BytesIO(B[o:o + bv['byteLength']])).convert('RGBA')

def q2m(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def trs(t, r, s):
    M = np.eye(4); M[:3, :3] = q2m(r) @ np.diag(s); M[:3, 3] = t; return M
def slerp(a, b, f):
    d = np.dot(a, b)
    if d < 0: b = -b; d = -d
    if d > 0.9995: q = a + (b - a) * f; return q / np.linalg.norm(q)
    th = math.acos(d); return (math.sin((1 - f) * th) * a + math.sin(f * th) * b) / math.sin(th)

def sample(times, vals, t, path, interp):
    if t <= times[0]: return vals[0]
    if t >= times[-1]: return vals[-1]
    i = int(np.searchsorted(times, t) - 1); f = (t - times[i]) / max(times[i + 1] - times[i], 1e-9)
    if interp == 'STEP': return vals[i]
    if path == 'rotation': return slerp(vals[i], vals[i + 1], f)
    return vals[i] * (1 - f) + vals[i + 1] * f

def convert(path, name, outdir, CELL=1024, fps=30.0, noglow=False, glass=None, flip=12, membrane=None, noroot=False, gpumorph=False, ext=None, skip=()):
    J, B = load(path)
    nodes = J['nodes']; parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []): parent[c] = i
    base = []
    for n in nodes:
        if 'matrix' in n:
            M = np.array(n['matrix']).reshape(4, 4).T; t = M[:3, 3]; s = np.linalg.norm(M[:3, :3], axis=0)
            R = M[:3, :3] / s; w = math.sqrt(max(0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
            r = np.array([(R[2, 1] - R[1, 2]) / (4 * w), (R[0, 2] - R[2, 0]) / (4 * w), (R[1, 0] - R[0, 1]) / (4 * w), w])
            base.append([t, r, s])
        else: base.append([np.array(n.get('translation', [0, 0, 0]), float), np.array(n.get('rotation', [0, 0, 0, 1]), float), np.array(n.get('scale', [1, 1, 1]), float)])
    # анимация (первая; если несколько — все каналы вместе)
    chans = []; T = 0; morph = {}
    for an in J.get('animations', []):
        for ch in an['channels']:
            if ch['target']['path'] == 'weights' and 'node' in ch['target']:
                sm = an['samplers'][ch['sampler']]; morph[ch['target']['node']] = (acc(J, B, sm['input'])[:, 0], acc(J, B, sm['output'])); continue
            if ch['target']['path'] not in ('translation', 'rotation', 'scale') or 'node' not in ch['target']: continue
            sm = an['samplers'][ch['sampler']]; tm = acc(J, B, sm['input'])[:, 0]; vv = acc(J, B, sm['output'])
            if noroot and ch['target']['path'] == 'rotation' and ch['target']['node'] not in parent:
                # покачивание корня оставляем, убираем только вращение вокруг вертикали (swing-twist)
                q = np.array(vv, float); tw = q.copy(); tw[:, 0] = 0; tw[:, 2] = 0; tw /= np.linalg.norm(tw, axis=1, keepdims=True)
                x1, y1, z1, w1 = q.T; x2, y2, z2, w2 = (-tw[:, 0], -tw[:, 1], -tw[:, 2], tw[:, 3])
                vv = np.stack([w1*x2 + x1*w2 + y1*z2 - z1*y2, w1*y2 - x1*z2 + y1*w2 + z1*x2, w1*z2 + x1*y2 - y1*x2 + z1*w2, w1*w2 - x1*x2 - y1*y2 - z1*z2], 1)
            chans.append((ch['target']['node'], ch['target']['path'], tm, vv, sm.get('interpolation', 'LINEAR'))); T = max(T, tm[-1])
    nf = max(1, int(round(T * fps))) if chans else 0
    def world_all(t):
        loc = [list(b) for b in base]
        for nd, p, tm, vv, ip in chans:
            v = sample(tm, vv, t, p, ip)
            loc[nd][{'translation': 0, 'rotation': 1, 'scale': 2}[p]] = np.array(v, float)
        L = [trs(*l) for l in loc]; W = [None] * len(nodes)
        def w(i):
            if W[i] is None: W[i] = (w(parent[i]) @ L[i]) if i in parent else L[i]
            return W[i]
        return [w(i) for i in range(len(nodes))]
    frames = [world_all(k / fps) for k in range(nf)] if nf else []
    if ext:   # анимация из .blend (драйверы/ключи), которой нет в glb: движение исходника переносим на узел glb
        import extanim
        EX, efps, enf = extanim.bake(ext)
        r0 = world_all(0.0); fps = float(efps); frames = [list(r0) for _ in range(enf)]; nf = enf; hit = 0
        for ni, n in enumerate(nodes):
            nm = n.get('name', '')
            for cand in (nm, nm.replace('__Baked', ''), 'Imported_' + nm):
                Ms = EX.get(cand)
                if Ms and max(np.abs(M - Ms[0]).max() for M in Ms) > 1e-5:
                    k0 = int(np.argmax([abs(np.linalg.det(M[:3, :3])) for M in Ms])); inv0 = np.linalg.inv(Ms[k0])
                    for k in range(enf): frames[k][ni] = Ms[k] @ inv0 @ r0[ni]
                    hit += 1; break
        print('из .blend анимировано узлов', hit, 'кадров', enf, 'fps', efps)
    rest = world_all(0.0) if chans else None
    if rest is None:
        L = [trs(*b) for b in base]; rest = []
        for i in range(len(nodes)):
            M = L[i]; j = i
            while j in parent: j = parent[j]; M = L[j] @ M
            rest.append(M)
    # материалы → ячейки атласа
    mats = J['materials']; cells = []; solids = []; seen = {}
    for mi, m in enumerate(mats):
        pb = m.get('pbrMetallicRoughness', {})
        key = (pb.get('baseColorTexture', {}).get('index'), m.get('emissiveTexture', {}).get('index'))
        alb = image(J, B, pb.get('baseColorTexture', {}).get('index')); emi = image(J, B, m.get('emissiveTexture', {}).get('index'))
        bf = np.array(pb.get('baseColorFactor', [1, 1, 1, 1])); ef = np.array(m.get('emissiveFactor', [0, 0, 0]))
        es = m.get('extensions', {}).get('KHR_materials_emissive_strength', {}).get('emissiveStrength', 1.0)
        if alb is None and emi is None: solids.append(mi); cells.append(None)
        elif key in seen: cells.append(seen[key])
        else: seen[key] = len(set(c for c in cells if c is not None)); cells.append(seen[key])
        mats[mi]['_x'] = (alb, emi, bf, ef * es)
    nc = max(1, len(set(c for c in cells if c is not None))); cols = min(nc, 2); rows = (nc + 1) // 2
    W_, H_ = CELL * cols, CELL * rows + (32 if solids else 0)
    A = np.zeros((H_, W_, 4)); E = np.zeros((H_, W_, 4)); E[..., 3] = 1
    region = {}
    for mi, m in enumerate(mats):
        alb, emi, bf, ef = m['_x']
        if cells[mi] is None:
            k = solids.index(mi); x0, y0 = k * 32, CELL * rows; w = h = 32
            A[y0:y0 + 32, x0:x0 + 32] = bf; E[y0:y0 + 32, x0:x0 + 32, :3] = np.clip(ef if ef.max() > 0 else bf[:3] * 0.9, 0, 1)
        else:
            c = cells[mi]; x0, y0 = (c % cols) * CELL, (c // cols) * CELL; w = h = CELL
            a = np.asarray(alb.resize((CELL, CELL), Image.LANCZOS)) / 255.0 if alb else np.ones((CELL, CELL, 4))
            A[y0:y0 + CELL, x0:x0 + CELL] = a * bf
            if emi is not None: E[y0:y0 + CELL, x0:x0 + CELL, :3] = np.clip(np.asarray(emi.resize((CELL, CELL), Image.LANCZOS))[..., :3] / 255.0 * (ef if ef.max() > 0 else 1), 0, 1)
        region[mi] = (x0, y0, w, h)
        if glass and m.get('name') == glass[0] and cells[mi] is not None:
            A[y0:y0 + CELL, x0:x0 + CELL] = glass[1](CELL); E[y0:y0 + CELL, x0:x0 + CELL, :3] = 0
    # геометрия
    groups = []; verts = []; glow = np.zeros(3); gw = 0
    MD = []; MS = []; MW = []   # GPU-морф: дельты на вершину, слот, веса по кадрам
    for ni, n in enumerate(nodes):
        if 'mesh' not in n: continue
        if skip and any(n.get('name', '').startswith(p) for p in skip): continue
        if membrane and n.get('name') in membrane['drop'] and n.get('name') != membrane['node']: continue
        track = [f[ni] for f in frames] if frames else None
        keys = [None]
        if ni in morph and frames and not gpumorph: keys = list(range(flip))
        for key in keys:
            gi = len(groups)
            if key is None:
                moving = track is not None and any(np.abs(M - track[0]).max() > 1e-6 for M in track)
                groups.append((rest[ni] if not track else track[0], track if moving else None))
            else:   # морф-анимация → набор поз, каждая видна в своём окне кадров (остальные сжаты в точку)
                Z = np.zeros((4, 4)); Z[3, 3] = 1
                tr = [track[f] if ((f * flip * 4 // len(frames)) % flip) == key and (f % 7) != (gi % 7) else Z for f in range(len(frames))]
                groups.append((tr[0], tr))
                tm, wv = morph[ni]; nt = wv.shape[0] // len(tm); ww = np.asarray(sample(tm, wv.reshape(len(tm), -1), (key + 0.5) / flip * T, 'w', 'LINEAR'))
            if membrane and n.get('name') == membrane['node']:
                # мембрана-«зеркало»: двусторонняя слегка вогнутая линза, UV = локальные координаты диска (-1..1 → 0..1)
                rx, ry, segs, rings = membrane['rx'], membrane['ry'], 48, 10
                def pt(a, f):
                    x, y = math.cos(a) * f, math.sin(a) * f
                    return (x * rx, y * ry, -0.03 * (1 - f * f)), (0.5 + 0.5 * x, 0.5 + 0.5 * y)
                for ri in range(rings):
                    f0, f1 = ri / rings, (ri + 1) / rings
                    for k in range(segs):
                        a0, a1 = 2 * math.pi * k / segs, 2 * math.pi * (k + 1) / segs
                        quad = [pt(a0, f0), pt(a0, f1), pt(a1, f1), pt(a1, f0)]
                        for tri in ((0, 1, 2), (0, 2, 3)):
                            if f0 == 0 and tri == (0, 1, 2) and False: pass
                            for q in tri:
                                (x, y, z), (u, v) = quad[q]
                                verts.append((x, y, z, 0, 0, -1, u, v, 1, 1, 1, 0, 0, 0, float(gi), 1.0))
                continue
            for pr in J['meshes'][n['mesh']]['primitives']:
                at = pr['attributes']; P = acc(J, B, at['POSITION'])
                if key is not None and 'targets' in pr:
                    P = P.copy()
                    for ti, tg in enumerate(pr['targets']):
                        if ti < len(ww) and 'POSITION' in tg: P += ww[ti] * acc(J, B, tg['POSITION'])
                N = acc(J, B, at['NORMAL']) if 'NORMAL' in at else None
                _m = J['materials'][pr.get('material', 0)]; _pb = _m.get('pbrMetallicRoughness', {})
                _tc = (_pb.get('baseColorTexture') or _m.get('emissiveTexture') or {}).get('texCoord', 0)
                _k = 'TEXCOORD_%d' % _tc if 'TEXCOORD_%d' % _tc in at else 'TEXCOORD_0'
                UV = acc(J, B, at[_k]) if _k in at else np.zeros((len(P), 2))
                idx = acc(J, B, pr['indices'])[:, 0].astype(int) if 'indices' in pr else np.arange(len(P))
                mi = pr.get('material', 0); m = mats[mi]; x0, y0, w, h = region[mi]
                blend = 1.0 if m.get('alphaMode') == 'BLEND' else 0.0
                alb, emi, bf, ef = m['_x']
                em = 0.0 if noglow else (1.0 if (emi is not None or ef.max() > 0 or cells[mi] is None) else 0.0)
                if em: glow += ef if ef.max() > 0 else np.array([1, 0.6, 0.3]); gw += 1
                slot = -1
                if gpumorph and ni in morph and frames and 'targets' in pr:
                    if key is None and not any(x[0] == ni for x in MW): MW.append((ni, morph[ni]))
                    slot = [x[0] for x in MW].index(ni)
                    TD = [acc(J, B, tg['POSITION']) if 'POSITION' in tg else np.zeros_like(P) for tg in pr['targets']]
                for t0 in range(0, len(idx) - 2, 3):
                    tri = idx[t0:t0 + 3]
                    fn = np.cross(P[tri[1]] - P[tri[0]], P[tri[2]] - P[tri[0]]); fn /= max(np.linalg.norm(fn), 1e-12)
                    for k in tri:
                        nn = N[k] if N is not None else fn
                        u = (x0 + np.clip(UV[k, 0] % 1.0 if UV[k, 0] > 1 or UV[k, 0] < 0 else UV[k, 0], 0, 1) * w) / W_
                        v = (y0 + np.clip(UV[k, 1] % 1.0 if UV[k, 1] > 1 or UV[k, 1] < 0 else UV[k, 1], 0, 1) * h) / H_
                        if cells[mi] is None: u, v = (x0 + 16) / W_, (y0 + 16) / H_
                        gv = float(gi)
                        if slot >= 0:
                            MD.append([TD[q][k] for q in range(len(TD))]); MS.append(slot); gv = gi + len(MD) / 32768.0
                        verts.append((*P[k], *nn, u, v, 1, 1, 1, em, em, em, gv, blend))
    # нормализация в блок: центр (0.5,0.5,0.5), наибольший размер 0.8 — как у прежних artmesh (Грави)
    Pv = np.array([v[:3] for v in verts]); Gv = np.array([int(v[14]) for v in verts]); lo = np.full(3, 1e9); hi = -lo
    for fr in range(0, max(1, len(frames)), 7):
        for gi, (bind, tr) in enumerate(groups):
            M = tr[fr] if tr else bind; m = Gv == gi
            if abs(np.linalg.det(M[:3, :3])) < 1e-12: continue
            if not m.any(): continue
            Wp = Pv[m][::3] @ M[:3, :3].T + M[:3, 3]; lo = np.minimum(lo, Wp.min(0)); hi = np.maximum(hi, Wp.max(0))
    sc = 0.8 / max(hi - lo); ctr = (lo + hi) / 2
    Nm = np.eye(4); Nm[:3, :3] *= sc; Nm[:3, 3] = 0.5 - ctr * sc
    groups = [(Nm @ b, [Nm @ M for M in tr] if tr else None) for b, tr in groups]
    halo = (glow / max(gw, 1)); halo = halo / max(halo.max(), 1e-6)
    os.makedirs(outdir + '/artmesh', exist_ok=True); os.makedirs(outdir + '/textures/artmesh', exist_ok=True)
    for kind, img in (('albedo', A), ('emissive', E)):
        im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
        for lv in range(5): im.resize((max(1, W_ >> lv), max(1, H_ >> lv)), Image.LANCZOS).save(f'{outdir}/textures/artmesh/{name}_{kind}_{lv}.png', optimize=True)
    def row34(M): return [M[0, 0], M[0, 1], M[0, 2], M[0, 3], M[1, 0], M[1, 1], M[1, 2], M[1, 3], M[2, 0], M[2, 1], M[2, 2], M[2, 3]]
    with open(f'{outdir}/artmesh/{name}.artmesh', 'wb') as f:
        f.write(struct.pack('>ii', 1095914547, 1))
        f.write(struct.pack('>4f', *halo, 0.0 if noglow else 1.3))
        f.write(struct.pack('>iiif', 1 if frames else 0, len(groups), len(frames), fps))
        for bind, track in groups:
            f.write(struct.pack('>i3f', 0, 0, 0, 0)); f.write(struct.pack('>12f', *row34(bind)))
            if track: f.write(struct.pack('>i', 1)); [f.write(struct.pack('>12f', *row34(M))) for M in track]
            else: f.write(struct.pack('>i', 0))
        f.write(struct.pack('>i', len(verts)))
        f.write(np.array(verts, '>f4').tobytes())
    if MD:
        K = max(len(d) for d in MD); S = len(MW)
        D = np.zeros((len(MD), K, 3), '>f4')
        for i, d in enumerate(MD): D[i, :len(d)] = d
        Wt = np.zeros((len(frames), S, K), '>f4')
        for si, (ni_, (tm, wv)) in enumerate(MW):
            W2 = wv.reshape(len(tm), -1)
            for fi in range(len(frames)): w_ = np.asarray(sample(tm, W2, fi / fps, 'w', 'LINEAR')).reshape(-1); Wt[fi, si, :len(w_)] = w_[:K]
        with open(f'{outdir}/artmesh/{name}.morph', 'wb') as f:
            f.write(struct.pack('>iiii', K, S, len(MD), len(frames))); f.write(D.tobytes()); f.write(np.array(MS, '>i4').tobytes()); f.write(Wt.tobytes())
        print('морф: вершин', len(MD), 'ключей', K, 'слотов', S)
    print(name, 'вершин', len(verts), 'групп', len(groups), 'анимир.', sum(1 for g in groups if g[1]), 'кадров', len(frames), 'атлас', W_, H_)
    return groups, verts, A, E

MASK = False
def haze(n):
    """Искажение пространства: прозрачные струи-завихрения с радужной каймой, как марево."""
    y, x = np.mgrid[0:n, 0:n] / n
    cx, cy = x - 0.5, y - 0.5; r = np.hypot(cx, cy); a = np.arctan2(cy, cx)
    f = np.sin(a * 5 + r * 26 + 3 * np.sin(y * 9)) * 0.5 + 0.5
    g = np.sin(a * 3 - r * 18 + 2 * np.sin(x * 11) + 1.3) * 0.5 + 0.5
    streak = np.clip((f - 0.72) * 4, 0, 1) + np.clip((g - 0.8) * 4, 0, 1) * 0.7
    out = np.zeros((n, n, 4))
    hue = (a / (2 * np.pi) + r * 2) % 1
    rgb = np.stack([0.75 + 0.25 * np.cos(2 * np.pi * (hue)), 0.75 + 0.25 * np.cos(2 * np.pi * (hue - 1 / 3)), 0.85 + 0.15 * np.cos(2 * np.pi * (hue - 2 / 3))], -1)
    out[..., :3] = rgb * (0.55 + 0.45 * streak[..., None])
    out[..., 3] = np.clip(0.06 + 0.55 * streak, 0, 0.7)
    return out

def icon(groups, verts, A, E, out, size=64):
    V = np.array(verts); P = V[:, :3]; N = V[:, 3:6]; UV = V[:, 6:8]; G = V[:, 14].astype(int); EM = V[:, 11]
    W = np.zeros((len(V), 3)); Nw = np.zeros_like(N)
    for gi, (bind, tr) in enumerate(groups):
        m = G == gi; M = bind
        if abs(np.linalg.det(M[:3, :3])) < 1e-12: W[m] = np.nan; Nw[m] = 0; continue
        W[m] = P[m] @ M[:3, :3].T + M[:3, 3]; Nw[m] = N[m] @ M[:3, :3].T
    Nw /= np.maximum(np.linalg.norm(Nw, axis=1, keepdims=True), 1e-9)
    ya, pi = math.radians(-30), math.radians(20)
    R = np.array([[1, 0, 0], [0, math.cos(pi), -math.sin(pi)], [0, math.sin(pi), math.cos(pi)]]) @ np.array([[math.cos(ya), 0, math.sin(ya)], [0, 1, 0], [-math.sin(ya), 0, math.cos(ya)]])
    C = W @ R.T; C[:, 1] *= -1; Nc = Nw @ R.T
    ok = ~np.isnan(C).any(1); lo, hi = C[ok].min(0), C[ok].max(0); C = np.nan_to_num(C, nan=-1e6); S = size * 4; sc = S * 0.86 / max(hi[0] - lo[0], hi[1] - lo[1]); ctr = (lo + hi) / 2
    sx = (C[:, 0] - ctr[0]) * sc + S / 2; sy = (C[:, 1] - ctr[1]) * sc + S / 2; sz = -C[:, 2]
    img = np.zeros((S, S, 4)); zb = np.full((S, S), np.inf); TH, TW = A.shape[:2]
    global UVL; UVL = np.zeros((S, S, 2))
    L = np.array([0.4, 0.7, -0.6]); L /= np.linalg.norm(L)
    order = np.argsort(V[:, 15][::3], kind='stable')   # непрозрачные первыми
    for t in order:
        a, b, c = 3 * t, 3 * t + 1, 3 * t + 2
        xs, ys = sx[[a, b, c]], sy[[a, b, c]]
        x0, x1 = int(max(0, xs.min())), int(min(S - 1, xs.max() + 1)); y0, y1 = int(max(0, ys.min())), int(min(S - 1, ys.max() + 1))
        if x1 < x0 or y1 < y0: continue
        den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(den) < 1e-12: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        w0 = ((ys[1] - ys[2]) * (X - xs[2]) + (xs[2] - xs[1]) * (Y - ys[2])) / den
        w1 = ((ys[2] - ys[0]) * (X - xs[2]) + (xs[0] - xs[2]) * (Y - ys[2])) / den; w2 = 1 - w0 - w1
        mm = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        z = w0 * sz[a] + w1 * sz[b] + w2 * sz[c]; sub = zb[y0:y1 + 1, x0:x1 + 1]; mm &= z < sub
        if not mm.any(): continue
        u = w0 * UV[a, 0] + w1 * UV[b, 0] + w2 * UV[c, 0]; v = w0 * UV[a, 1] + w1 * UV[b, 1] + w2 * UV[c, 1]
        ty = np.clip((v * TH).astype(int), 0, TH - 1); tx = np.clip((u * TW).astype(int), 0, TW - 1)
        al = A[ty, tx]; em = E[ty, tx, :3] * EM[a]
        nn = Nc[a] * w0[..., None] + Nc[b] * w1[..., None] + Nc[c] * w2[..., None]
        nn /= np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-9)
        li = 0.45 + 0.75 * np.clip(-(nn @ L) * -1, 0, 1)
        col = np.clip(al[..., :3] * li[..., None] + em, 0, 1)
        reg = img[y0:y1 + 1, x0:x1 + 1]
        if V[a, 15] > 0 and MASK:
            reg = img[y0:y1 + 1, x0:x1 + 1]; reg[mm, :3] = [1, 0, 1]; reg[mm, 3] = 1; sub[mm] = z[mm]
            lu = img.setdefault if False else None
            UVL[y0:y1 + 1, x0:x1 + 1][mm] = np.stack([u, v], -1)[mm]; continue
        if V[a, 15] > 0:   # полупрозрачное — смешивание, без записи глубины
            k = (al[..., 3] * 0.85)[..., None]; reg[mm, :3] = reg[mm, :3] * (1 - k[mm]) + col[mm] * k[mm]; reg[mm, 3] = np.maximum(reg[mm, 3], al[..., 3][mm])
        else:
            mm &= al[..., 3] > 0.3; sub[mm] = z[mm]; reg[mm, :3] = col[mm]; reg[mm, 3] = 1
    if MASK:   # анимированная иконка: вихрь в мембране, 16 кадров
        m = (img[..., 0] > 0.99) & (img[..., 1] < 0.01) & (img[..., 2] > 0.99)
        lx = UVL[..., 0] * 2 - 1; ly = UVL[..., 1] * 2 - 1; r = np.hypot(lx, ly); ang = np.arctan2(ly, lx)
        frames = []
        NF = 1 if os.environ.get('STILL') else 16
        for f in range(NF):
            ph = f / 16 * 2 * np.pi
            sw = np.sin(ang * 3 + r * 9 - ph * 1.0) * 0.5 + 0.5; sw2 = np.sin(ang * 2 - r * 6 + ph * 2 + 1.3) * 0.5 + 0.5
            st = np.clip((sw - 0.55) * 3, 0, 1) + 0.6 * np.clip((sw2 - 0.7) * 3, 0, 1)
            hue = (ang / (2 * np.pi) + r * 0.8 + f / 16) % 1
            irid = np.stack([0.6 + 0.4 * np.cos(2 * np.pi * hue), 0.6 + 0.4 * np.cos(2 * np.pi * (hue - .33)), 0.75 + 0.25 * np.cos(2 * np.pi * (hue - .66))], -1)
            if NF == 1:   # неподвижная иконка «зеркала марева»: тёмная прозрачная плёнка, мягкие радужные струи, светлый обод
                sw3 = np.sin(ang * 2 + r * 7 + np.sin(ang * 3) * 1.5) * 0.5 + 0.5
                base = np.array([0.20, 0.24, 0.30]) * (0.85 + 0.15 * sw3[..., None])
                c = base + np.clip((sw3 - 0.6) * 2.5, 0, 1)[..., None] * irid * 0.45 + np.clip(r - 0.72, 0, 1)[..., None] * 1.6 * np.array([0.65, 0.78, 1.0])
            else:
                base = np.array([0.16, 0.17, 0.22]) * (1 - 0.3 * r[..., None])
                c = base + st[..., None] * irid * 0.85 + np.clip(r - 0.8, 0, 1)[..., None] * 1.2 * np.array([0.7, 0.8, 1.0])
            fr = img.copy(); fr[m, :3] = np.clip(c[m], 0, 1); fr[m, 3] = 0.92
            frames.append(Image.fromarray((fr * 255).astype(np.uint8), 'RGBA').resize((size, size), Image.LANCZOS))
        if NF == 1: frames[0].save(out); return
        sheet = Image.new('RGBA', (size, size * 16))
        for k, fimg in enumerate(frames): sheet.paste(fimg, (0, k * size))
        sheet.save(out); open(out + '.mcmeta', 'w').write('{"animation":{"frametime":2,"interpolate":true}}')
        return
    im = Image.fromarray((img * 255).astype(np.uint8), 'RGBA').resize((size, size), Image.LANCZOS)
    im.save(out)

if __name__ == '__main__':
    src, name, outdir, iconout = sys.argv[1:5]
    opt = sys.argv[5:]
    kw = {}
    if 'noglow' in opt: kw['noglow'] = True
    if 'haze' in opt: kw['glass'] = ('Lens_Glass_PBR', haze)
    if 'flip3' in opt: kw['flip'] = 3
    if 'noroot' in opt: kw['noroot'] = True
    if 'gpumorph' in opt: kw['gpumorph'] = True
    for o in opt:
        if o.startswith('ext='): kw['ext'] = o[4:]
        if o.startswith('skip='): kw['skip'] = tuple(o[5:].split(','))
    if "membrane" in opt: globals()["MASK"] = True
    if 'membrane' in opt: kw['membrane'] = dict(node='02_Convex_Glass_Lens', drop=('02_Convex_Glass_Lens', '03_Inner_Mirage'), rx=0.985, ry=1.155)
    g, v, A, E = convert(src, name, outdir, **kw)
    icon(g, v, A, E, iconout)
