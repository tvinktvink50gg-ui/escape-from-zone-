import numpy as np, os
from core import R, N, YMIN, YMAX, AIR
from anvil import Region, section_nbt, chunk_nbt

def build_chunk(W, cx, cz, ids):
    x0, z0 = cx * 16, cz * 16
    zs, xs = slice(z0, z0 + 16), slice(x0, x0 + 16)
    H = np.round(W.H[zs, xs]).astype(np.int32); surf = W.surf[zs, xs]; sub = W.sub[zs, xs]
    cov = W.cover[zs, xs]; cov2 = W.cover2[zs, xs]; wat = W.water[zs, xs].astype(np.int32)
    hmax = YMAX - YMIN
    A = np.zeros((hmax, 16, 16), np.int32)
    yy = np.arange(YMIN, YMAX)[:, None, None]; Hb = H[None]
    A[yy <= Hb] = ids['stone']
    A[(yy < 0) & (yy <= Hb)] = ids['deepslate']
    m = (yy > Hb - 4) & (yy < Hb); A[m] = np.broadcast_to(sub[None], A.shape)[m]
    m = (yy == Hb); A[m] = np.broadcast_to(surf[None], A.shape)[m]
    dry = wat[None] < Hb + 1
    m = (yy == Hb + 1) & (cov[None] > 0) & dry; A[m] = np.broadcast_to(cov[None], A.shape)[m]
    m = (yy == Hb + 2) & (cov2[None] > 0) & dry; A[m] = np.broadcast_to(cov2[None], A.shape)[m]
    m = (yy > Hb) & (yy <= wat[None]); A[m] = ids['water']
    A[0] = ids['bedrock']
    for (x, y, z), sid in W.sparse.get((cx, cz), {}).items():
        A[y - YMIN, z - z0, x - x0] = sid
    secs = []
    nz = np.nonzero(A.reshape(hmax, -1).any(axis=1))[0]
    top = int(nz.max()) if len(nz) else 0
    for sy in range(-4, 20):
        a = (sy * 16) - YMIN
        if a > top: break
        secs.append(section_nbt(sy, A[a:a + 16], R.states, W.biome_name(cx, cz)))
    return chunk_nbt(cx + W.OFFC, cz + W.OFFC, secs, W.bes.get((cx, cz)))

def write_world(W, outdir, entdir=None, poidir=None):
    for d in (outdir, entdir, poidir):
        if d: os.makedirs(d, exist_ok=True)
    ids = {k: R.id(k) for k in ('stone', 'deepslate', 'bedrock')}; ids['water'] = R.id('water', level=0)
    nc = N // 16; regs = {}
    for cz in range(nc):
        for cx in range(nc):
            b = build_chunk(W, cx, cz, ids)
            gx, gz = cx + W.OFFC, cz + W.OFFC
            k = (gx >> 5, gz >> 5)
            if k not in regs: regs[k] = Region(os.path.join(outdir, 'r.%d.%d.mca' % k))
            regs[k].put(gx, gz, b)
        if cz % 16 == 0: print('row', cz, '/', nc, flush=True)
    for k, r in regs.items():
        r.save()
        for d in (entdir, poidir):           # пустые файлы сущностей/POI: старые объекты не всплывут
            if d: open(os.path.join(d, 'r.%d.%d.mca' % k), 'wb').write(bytes(8192))
