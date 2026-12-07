"""Конвертер .blend → artmesh («Артефакты Зоны»): геометрия, развёртка, запечённые альбедо и свечение."""
import struct, sys, os, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scene import objects
from mesh_read import meshes

sys.path.insert(0, '/root/w/mesh')
from bake import VNoise, dilate

N1, N2, N3 = VNoise(11), VNoise(12), VNoise(13)
ATL = 1024

def mat4(loc, rot, size):
    cx, cy, cz = np.cos(rot); sx, sy, sz = np.sin(rot)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    M = np.eye(4); M[:3, :3] = Rz @ Ry @ Rx @ np.diag(size); M[:3, 3] = loc; return M

def world(name, obs, ptr2name, override):
    o = obs[name]
    size = override.get(name, o['size'])
    L = mat4(np.array(o['loc']), np.array(o['rot']), np.array(size))
    if o['parent'] and o['parent'] in ptr2name:
        pinv = np.array(o['parentinv']).reshape(4, 4).T
        return world(ptr2name[o['parent']], obs, ptr2name, override) @ pinv @ L
    return L

def voronoi(P, scale, seed=0):
    """F1, F2 расстояния ячеистого шума."""
    Q = P * scale; i = np.floor(Q).astype(np.int64)
    f1 = np.full(len(P), 9.0); f2 = np.full(len(P), 9.0)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + [dx, dy, dz]
                h = (c[:, 0] * 73856093 ^ c[:, 1] * 19349663 ^ c[:, 2] * 83492791 ^ seed * 2654435761) & 0xFFFFFF
                jit = np.stack([(h & 255) / 255, ((h >> 8) & 255) / 255, ((h >> 16) & 255) / 255], 1)
                d = np.linalg.norm(c + jit - Q, axis=1)
                f2 = np.where(d < f1, f1, np.minimum(f2, d)); f1 = np.minimum(f1, d)
    return f1, f2

# ------------------------------------------------------------------ материалы → (альбедо, свечение, прозрачн.)
def shade(mat, P, N):
    n = len(P); E = np.zeros((n, 3)); f = N1.fbm(P * 3.0); g = N2.fbm(P * 9.0, 3)
    if mat == 'MAM_GemCore':
        f1, f2 = voronoi(P, 6.0, 1)
        vein = np.clip(1 - (f2 - f1) / 0.09, 0, 1) ** 1.5
        mask = np.clip((N3.fbm(P * 2.5) - 0.35) * 3, 0, 1)
        heat = np.clip(vein * (0.4 + 0.8 * mask) + np.clip(g - 0.62, 0, 1) * 2, 0, 1)
        rock = np.array([0.05, 0.012, 0.006]) * (0.6 + 0.8 * f)[:, None] + np.array([0.08, 0.07, 0.065]) * np.clip(g - 0.5, 0, 1)[:, None]
        A = rock * (1 - heat[:, None] * 0.6) + heat[:, None] * np.array([0.5, 0.12, 0.02])
        E = heat[:, None] * (np.array([1.0, 0.25, 0.02]) + np.clip(heat - 0.55, 0, 1)[:, None] * np.array([0.0, 1.0, 0.45]))
        return A, np.clip(E, 0, 1), 0
    if mat == 'MAM_GemShell':
        fl = np.clip(N1.fbm(P * [2, 2, 1.0] * 2.5 + 4) * 1.4 - 0.3, 0, 1)
        A = np.array([1.0, 0.5, 0.12]) * (0.55 + 0.45 * fl)[:, None]
        E = A * (0.15 + 0.35 * fl)[:, None]
        return np.clip(A, 0, 1), np.clip(E, 0, 1), 1
    if mat in ('MAM_GemSparks', 'MAM_FireSpark'):
        c = np.array([1.0, 0.42, 0.06]) if mat == 'MAM_FireSpark' else np.array([1.0, 0.3, 0.03])
        A = np.tile(c, (n, 1)); return A, A.copy(), 0
    if mat == 'MAM_Pumice':
        f1, f2 = voronoi(P, 9.0, 3); pits = np.clip(1 - f1 / 0.22, 0, 1) ** 2
        f1b, _ = voronoi(P, 22.0, 4); pits2 = np.clip(1 - f1b / 0.18, 0, 1) ** 2
        base = np.array([0.52, 0.48, 0.43]) * (0.8 + 0.35 * f)[:, None]
        A = base * (1 - 0.55 * pits - 0.35 * pits2)[:, None]
        stain = np.clip(N2.fbm(P * 1.6 + 7) - 0.55, 0, 1) * 1.8
        A = A * (1 - stain[:, None] * 0.6) + stain[:, None] * np.array([0.25, 0.04, 0.03]) * 0.6
        return np.clip(A, 0, 1), E, 0
    if mat in ('MAM_Bone', 'MAM_BoneCut'):
        streak = N3(P * [3, 3, 18]) * 0.15
        A = np.array([0.82, 0.76, 0.62]) * (0.82 + 0.25 * f + streak)[:, None]
        A *= (1 - 0.25 * np.clip(g - 0.6, 0, 1) * 3)[:, None]
        dirt = np.clip(N1.fbm(P * 2 + 3) - 0.6, 0, 1) * 2
        A = A * (1 - dirt[:, None] * 0.5) + dirt[:, None] * np.array([0.3, 0.06, 0.04]) * 0.5
        if mat == 'MAM_BoneCut':
            f1, _ = voronoi(P, 30.0, 5)
            A = np.array([0.55, 0.3, 0.22]) * (0.7 + 0.5 * np.clip(f1 / 0.4, 0, 1))[:, None]
        return np.clip(A, 0, 1), E, 0
    if mat == 'MAM_BloodSlime':
        A = np.array([0.32, 0.015, 0.012]) * (0.75 + 0.5 * f)[:, None]
        hi = np.clip(g - 0.7, 0, 1) * 2.5
        A = A + hi[:, None] * np.array([0.35, 0.08, 0.07])
        E = np.array([0.18, 0.005, 0.004]) * (0.6 + 0.6 * f)[:, None]
        return np.clip(A, 0, 1), E, 0
    return np.tile([0.6, 0.6, 0.6], (n, 1)), E, 0

# ------------------------------------------------------------------ сборка
def build(path, skip=(), override=None, types=None, halo=(1, 0.4, 0.1), halo_scale=1.0):
    override = override or {}
    b, obs, mats = objects(path)
    _, ms = meshes(path)
    ptr2name = {v['ptr']: k for k, v in obs.items()}
    ptr2mesh = {m['ptr']: k for k, m in ms.items()}
    import struct as st
    tris = []   # (P[3,3] мир, matname, group)
    groups = []
    for name, o in obs.items():
        if o['type'] != 1 or name in skip: continue
        mn = ptr2mesh.get(o['data']); m = ms[mn]
        b.after = 0
        blk = b.deref(m['matptr']); matname = None
        if blk and m['totcol']:
            p = st.unpack('<Q', b.d[blk[5]:blk[5] + 8])[0]; matname = mats.get(p, {}).get('name')
        if matname is None: matname = 'MAM_GemShell' if 'Shell' in name else 'X'
        W = world(name, obs, ptr2name, override)
        P = np.frombuffer(m['attrs']['position'][4], '<f4').reshape(-1, 3).astype(float)
        cv = np.frombuffer(m['attrs']['.corner_vert'][4], '<i4')
        P = (np.c_[P, np.ones(len(P))] @ W.T)[:, :3]
        P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1)                    # Blender Z-вверх → Y-вверх
        tp, piv = types(name, P) if types else (0, P.mean(0))
        gi = len(groups); groups.append((tp, piv))
        offs = m['offs']
        for fi in range(m['nf']):
            idx = cv[offs[fi]:offs[fi + 1]]
            for k in range(1, len(idx) - 1):
                tris.append((P[[idx[0], idx[k], idx[k + 1]]], matname, gi))
    print(path, 'треугольников', len(tris), 'групп', len(groups))
    return tris, groups, halo, halo_scale

def unwrap(tris):
    """Развёртка: треугольники по доминирующей оси нормали → связные куски → упаковка."""
    T = np.array([t[0] for t in tris]); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    area = np.linalg.norm(n, axis=1) / 2; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    ax = np.abs(n).argmax(1); sg = np.sign(n[np.arange(len(n)), ax]); key = ax * 2 + (sg > 0)
    # связность по общим вершинам внутри одного направления и группы
    vk = {}
    parent = list(range(len(T)))
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for i, t in enumerate(T):
        for v in t:
            k = (tuple(np.round(v, 5)), key[i], tris[i][2], tris[i][1])
            if k in vk: parent[find(i)] = find(vk[k])
            else: vk[k] = i
    comps = {}
    for i in range(len(T)): comps.setdefault(find(i), []).append(i)
    isl = []
    for c in comps.values():
        a = ax[c[0]]; u, v = [k for k in range(3) if k != a]
        UV = T[c][:, :, [u, v]]
        lo = UV.reshape(-1, 2).min(0); hi = UV.reshape(-1, 2).max(0)
        isl.append((c, lo, hi - lo, UV))
    tot = sum(max(s[0], 1e-4) * max(s[1], 1e-4) for _, _, s, _ in isl)
    dens = np.sqrt(0.55 * ATL * ATL / tot); PAD = 3
    while True:
        x = y = rowh = 0; ok = True; place = []
        for c, lo, s, UV in sorted(isl, key=lambda z: -z[2][1]):
            W, H = int(np.ceil(s[0] * dens)) + 2 * PAD, int(np.ceil(s[1] * dens)) + 2 * PAD
            if x + W > ATL: x = 0; y += rowh; rowh = 0
            if y + H > ATL: ok = False; break
            place.append((c, lo, UV, x + PAD, y + PAD)); x += W; rowh = max(rowh, H)
        if ok: break
        dens *= 0.93
    uv = np.zeros((len(T), 3, 2))
    for c, lo, UV, ox, oy in place:
        uv[c] = (UV - lo) * dens + [ox, oy]
    return uv   # в текселях

def bake(tris, uv):
    H = W = ATL
    pos = np.zeros((H, W, 3)); nrm = np.zeros((H, W, 3)); tid = np.full((H, W), -1)
    for i, (P, mat, g) in enumerate(tris):
        xs, ys = uv[i, :, 0], uv[i, :, 1]
        x0, x1 = max(0, int(xs.min()) - 1), min(W - 1, int(xs.max()) + 2)
        y0, y1 = max(0, int(ys.min()) - 1), min(H - 1, int(ys.max()) + 2)
        den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(den) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((ys[1] - ys[2]) * (X - xs[2]) + (xs[2] - xs[1]) * (Y - ys[2])) / den
        w1 = ((ys[2] - ys[0]) * (X - xs[2]) + (xs[0] - xs[2]) * (Y - ys[2])) / den
        w2 = 1 - w0 - w1
        m = (w0 > -0.02) & (w1 > -0.02) & (w2 > -0.02)
        val = np.clip(w0, 0, 1)[..., None] * P[0] + np.clip(w1, 0, 1)[..., None] * P[1] + np.clip(w2, 0, 1)[..., None] * P[2]
        val /= np.maximum(np.clip(w0, 0, 1) + np.clip(w1, 0, 1) + np.clip(w2, 0, 1), 1e-9)[..., None]
        nn = np.cross(P[1] - P[0], P[2] - P[0]); nn /= max(np.linalg.norm(nn), 1e-12)
        sl = (slice(y0, y1 + 1), slice(x0, x1 + 1))
        pos[sl][m] = val[m]; nrm[sl][m] = nn; tid[sl][m] = i
    filled = tid >= 0
    alb = np.zeros((H, W, 4)); emi = np.zeros((H, W, 4))
    P = pos[filled]; Nn = nrm[filled]; T = tid[filled]
    mats = np.array([tris[t][1] for t in T])
    A = np.zeros((len(P), 3)); E = np.zeros((len(P), 3)); AL = np.ones(len(P))
    for mname in set(mats):
        mm = mats == mname
        A[mm], E[mm], tr = shade(mname, P[mm], Nn[mm])
        if tr: AL[mm] = 0.32
    # затенение в углублениях
    tree = cKDTree(P[::5]); occ = np.zeros(len(P)); sub = np.arange(0, len(P), 2)
    scale = np.ptp(P, axis=0).max()
    for d in (0.02, 0.05):
        dd = d * scale
        cnt = tree.query_ball_point(P[sub] + Nn[sub] * dd, dd * 0.9, return_length=True)
        occ[sub] += np.clip(cnt / 25.0, 0, 1)
    occ[1::2] = occ[0::2][:len(occ[1::2])]
    A *= (1 - 0.45 * np.clip(occ / 2, 0, 1))[:, None]
    alb[filled, :3] = A; alb[filled, 3] = AL; emi[filled, :3] = E; emi[filled, 3] = 1
    alb = dilate(alb, filled, 4); emi = dilate(emi, filled, 4)
    return alb, emi

def write(name, tris, groups, halo, halo_scale, uv, alb, emi, outdir, blend_mats=('MAM_GemShell',)):
    os.makedirs(outdir + '/artmesh', exist_ok=True); os.makedirs(outdir + '/textures/artmesh', exist_ok=True)
    for kind, img in (('albedo', alb), ('emissive', emi)):
        im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
        for lv in range(5):
            im.resize((ATL >> lv, ATL >> lv), Image.LANCZOS).save(f'{outdir}/textures/artmesh/{name}_{kind}_{lv}.png')
    with open(f'{outdir}/artmesh/{name}.artmesh', 'wb') as f:
        f.write(struct.pack('>ii', 1095914547, 1))
        f.write(struct.pack('>4f', *halo, halo_scale))
        f.write(struct.pack('>iiif', 0, len(groups), 0, 0.0))
        for t, piv in groups:
            f.write(struct.pack('>i3f', t, *piv))
            f.write(struct.pack('>12f', 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0))
            f.write(struct.pack('>i', 0))
        f.write(struct.pack('>i', len(tris) * 3))
        acc = {}
        for i, (P, mat, g) in enumerate(tris):
            nn = np.cross(P[1] - P[0], P[2] - P[0])
            for k in range(3): acc.setdefault((g, tuple(np.round(P[k], 4))), np.zeros(3)).__iadd__(nn)
        for i, (P, mat, g) in enumerate(tris):
            fn = np.cross(P[1] - P[0], P[2] - P[0]); fn /= max(np.linalg.norm(fn), 1e-12)
            em = 1.0 if mat in ('MAM_GemCore', 'MAM_GemShell', 'MAM_GemSparks', 'MAM_FireSpark', 'MAM_BloodSlime') else 0.0
            bl = 1.0 if mat in blend_mats else 0.0
            for k in range(3):
                u, v = uv[i, k] / ATL
                nn = acc[(g, tuple(np.round(P[k], 4)))]; nn = nn / max(np.linalg.norm(nn), 1e-12)
                if np.dot(nn, fn) < 0.5: nn = fn          # острые рёбра остаются острыми
                f.write(struct.pack('>16f', *P[k], *nn, u, v, 1, 1, 1, em, em, em, float(g), bl))


def fire_types(name, P):
    if name.startswith('OBFireSpark'): return 1, P.mean(0)
    if name.startswith('OBGem_Spark'): return 3, np.zeros(3)
    if name == 'OBGem_Shell': return 3, np.zeros(3)
    if name == 'OBGem_Core': return 2, P.mean(0)
    return 0, P.mean(0)

def blood_types(name, P):
    if name.startswith('OBBlood_FallDrop'): return 2, P.mean(0)
    return 0, P.mean(0)

C4 = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])

def build_anim(path, skip=(), halo=(1, 0.4, 0.1), halo_scale=1.0):
    from anim import channels, scene_range
    b, obs, mats = objects(path)
    _, ms = meshes(path)
    sf, ef, fps = scene_range(b)
    frames = list(range(sf, ef + 1))
    ptr2name = {v['ptr']: k for k, v in obs.items()}
    ptr2mesh = {m['ptr']: k for k, m in ms.items()}
    ch = {n: channels(b, o) for n, o in obs.items()}
    cache = {}
    def W(name, f):
        key = (name, f)
        if key in cache: return cache[key]
        o = obs[name]; loc, rot, sc = ch[name](f)
        L = mat4(np.array(loc), np.array(rot), np.array(sc))
        if o['parent'] and o['parent'] in ptr2name:
            L = W(ptr2name[o['parent']], f) @ np.array(o['parentinv']).reshape(4, 4).T @ L
        cache[key] = L; return L
    import struct as st
    tris, groups = [], []
    for name, o in obs.items():
        if o['type'] != 1 or name in skip: continue
        m = ms[ptr2mesh.get(o['data'])]
        b.after = 0
        blk = b.deref(m['matptr']); matname = None
        if blk and m['totcol']:
            p = st.unpack('<Q', b.d[blk[5]:blk[5] + 8])[0]; matname = mats.get(p, {}).get('name')
        if matname is None: matname = 'MAM_GemShell' if 'Shell' in name else 'X'
        Ws = [C4 @ W(name, f) @ np.linalg.inv(C4) for f in frames]
        dets = [abs(np.linalg.det(w[:3, :3])) for w in Ws]
        best = Ws[int(np.argmax(dets))]
        moving = any(np.abs(w - Ws[0]).max() > 1e-6 for w in Ws)
        P = np.frombuffer(m['attrs']['position'][4], '<f4').reshape(-1, 3).astype(float)
        P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1)                 # локальные, Y вверх
        PB = (np.c_[P, np.ones(len(P))] @ best.T)[:, :3]               # для запекания текстур
        gi = len(groups)
        groups.append((Ws[0], Ws if moving else None))
        cv = np.frombuffer(m['attrs']['.corner_vert'][4], '<i4'); offs = m['offs']
        for fi in range(m['nf']):
            idx = cv[offs[fi]:offs[fi + 1]]
            for k in range(1, len(idx) - 1):
                tri = [idx[0], idx[k], idx[k + 1]]
                tris.append((PB[tri], matname, gi, P[tri]))
    print(path, 'треугольников', len(tris), 'групп', len(groups), 'анимировано', sum(1 for g in groups if g[1]), 'кадров', len(frames), 'fps', fps)
    return tris, groups, frames, fps, halo, halo_scale

def row34(M): return [M[0, 0], M[0, 1], M[0, 2], M[0, 3], M[1, 0], M[1, 1], M[1, 2], M[1, 3], M[2, 0], M[2, 1], M[2, 2], M[2, 3]]

def write_anim(name, tris, groups, frames, fps, halo, halo_scale, uv, alb, emi, outdir, blend_mats=('MAM_GemShell',)):
    os.makedirs(outdir + '/artmesh', exist_ok=True); os.makedirs(outdir + '/textures/artmesh', exist_ok=True)
    for kind, img in (('albedo', alb), ('emissive', emi)):
        im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
        for lv in range(5):
            im.resize((ATL >> lv, ATL >> lv), Image.LANCZOS).save(f'{outdir}/textures/artmesh/{name}_{kind}_{lv}.png')
    with open(f'{outdir}/artmesh/{name}.artmesh', 'wb') as f:
        f.write(struct.pack('>ii', 1095914547, 1))
        f.write(struct.pack('>4f', *halo, halo_scale))
        f.write(struct.pack('>iiif', 1, len(groups), len(frames), float(fps)))
        for bind, track in groups:
            f.write(struct.pack('>i3f', 0, 0, 0, 0))
            f.write(struct.pack('>12f', *row34(bind)))
            if track:
                f.write(struct.pack('>i', 1))
                for M in track: f.write(struct.pack('>12f', *row34(M)))
            else:
                f.write(struct.pack('>i', 0))
        f.write(struct.pack('>i', len(tris) * 3))
        acc = {}
        for i, (PB, mat, g, P) in enumerate(tris):
            nn = np.cross(P[1] - P[0], P[2] - P[0])
            for k in range(3): acc.setdefault((g, tuple(np.round(P[k], 5))), np.zeros(3)).__iadd__(nn)
        for i, (PB, mat, g, P) in enumerate(tris):
            fn = np.cross(P[1] - P[0], P[2] - P[0]); fn /= max(np.linalg.norm(fn), 1e-12)
            em = 1.0 if mat in ('MAM_GemCore', 'MAM_GemShell', 'MAM_GemSparks', 'MAM_FireSpark', 'MAM_BloodSlime') else 0.0
            bl = 1.0 if mat in blend_mats else 0.0
            for k in range(3):
                u, v = uv[i, k] / ATL
                nn = acc[(g, tuple(np.round(P[k], 5)))]; nn = nn / max(np.linalg.norm(nn), 1e-12)
                if np.dot(nn, fn) < 0.5: nn = fn
                f.write(struct.pack('>16f', *P[k], *nn, u, v, 1, 1, 1, em, em, em, float(g), bl))

def run_anim(out):
    for src, name, skip, halo, hs, bm in (('a.blend', 'fireball', (), (1.0, 0.45, 0.1), 1.2, ('MAM_GemShell',)),
                                         ('b.blend', 'stone_blood', ('OBBlood_SurfaceTarget',), (0.9, 0.1, 0.08), 0.9, ())):
        t, g, fr, fps, h, hs2 = build_anim(src, skip, halo, hs)
        tb = [(x[0], x[1], x[2]) for x in t]
        uv = unwrap(tb); alb, emi = bake(tb, uv)
        write_anim(name, t, g, fr, fps, h, hs2, uv, alb, emi, out, bm)

if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[2] == 'anim':
    run_anim(sys.argv[1]); sys.exit()

if __name__ == '__main__':
    out = sys.argv[1]
    sp = {f'OBFireSpark_{i:02d}': (0.035, 0.035, 0.035) for i in range(30)}
    t, g, h, hs = build('a.blend', skip=(), override=sp, types=fire_types, halo=(1.0, 0.45, 0.1), halo_scale=1.2)
    uv = unwrap(t); alb, emi = bake(t, uv); write('fireball', t, g, h, hs, uv, alb, emi, out)
    dr = {'OBBlood_FallDrop_1': (0.8, 0.8, 1.0)}
    t, g, h, hs = build('b.blend', skip=('OBBlood_SurfaceTarget',), override=dr, types=blood_types, halo=(0.9, 0.1, 0.08), halo_scale=0.9)
    uv = unwrap(t); alb, emi = bake(t, uv); write('stone_blood', t, g, h, hs, uv, alb, emi, out, blend_mats=())
