import numpy as np, os
from core import R, N, YMIN, YMAX, AIR
from anvil import Region, section_nbt, chunk_nbt

def build_chunk(W, cx, cz, ids):
    x0, z0 = cx * 16, cz * 16
    H = np.full((16, 16), 63, np.int32); surf = np.zeros((16, 16), np.int32); sub = np.zeros((16, 16), np.int32)
    cov = np.zeros((16, 16), np.int32); cov2 = np.zeros((16, 16), np.int32); wat = np.zeros((16, 16), np.int32)
    zs, xs = slice(z0, min(N, z0 + 16)), slice(x0, min(N, x0 + 16))
    nz, nx = zs.stop - zs.start, xs.stop - xs.start
    if nz <= 0 or nx <= 0: return None
    H[:nz, :nx] = np.round(W.H[zs, xs]).astype(np.int32); surf[:nz, :nx] = W.surf[zs, xs]; sub[:nz, :nx] = W.sub[zs, xs]
    cov[:nz, :nx] = W.cover[zs, xs]; cov2[:nz, :nx] = W.cover2[zs, xs]; wat[:nz, :nx] = W.water[zs, xs]
    inside = np.zeros((16, 16), bool); inside[:nz, :nx] = True
    hmax = YMAX - YMIN
    A = np.zeros((hmax, 16, 16), np.int32)       # [y,z,x]
    yy = np.arange(YMIN, YMAX)[:, None, None]
    Hb = H[None]
    A[yy <= Hb] = ids['stone']
    A[(yy < 0) & (yy <= Hb)] = ids['deepslate']
    A[(yy > Hb - 4) & (yy < Hb)] = np.broadcast_to(sub[None], A.shape)[(yy > Hb - 4) & (yy < Hb)]
    m = (yy == Hb); A[m] = np.broadcast_to(surf[None], A.shape)[m]
    m = (yy == Hb + 1) & (cov[None] > 0) & (wat[None] == 0); A[m] = np.broadcast_to(cov[None], A.shape)[m]
    m = (yy == Hb + 2) & (cov2[None] > 0) & (wat[None] == 0); A[m] = np.broadcast_to(cov2[None], A.shape)[m]
    m = (yy > Hb) & (yy <= wat[None]) & (wat[None] > 0); A[m] = ids['water']
    A[0] = ids['bedrock']
    A[:, ~inside] = AIR
    for (x, y, z), sid in W.sparse.get((cx, cz), {}).items():
        A[y - YMIN, z - z0, x - x0] = sid
    secs = []
    top = int(np.nonzero(A.reshape(hmax, -1).any(axis=1))[0].max()) if A.any() else 0
    for sy in range(-4, 20):
        a = (sy * 16) - YMIN
        if a > top: break
        blk = A[a:a + 16]
        if blk.shape[0] < 16: blk = np.concatenate([blk, np.zeros((16 - blk.shape[0], 16, 16), np.int32)])
        bio = 'minecraft:plains'
        secs.append(section_nbt(sy, blk, R.states, W.biome_name(cx, cz)))
    return chunk_nbt(cx, cz, secs)

def write_world(W, outdir):
    os.makedirs(outdir, exist_ok=True)
    ids = {k: R.id(k) for k in ('stone', 'deepslate', 'bedrock')}; ids['water'] = R.id('water', level=0)
    nc = (N + 15) // 16
    regs = {}
    for cz in range(nc):
        for cx in range(nc):
            b = build_chunk(W, cx, cz, ids)
            if b is None: continue
            k = (cx >> 5, cz >> 5)
            if k not in regs: regs[k] = Region(os.path.join(outdir, 'r.%d.%d.mca' % k))
            regs[k].put(cx, cz, b)
        print('row', cz, '/', nc, flush=True) if cz % 10 == 0 else None
    for r in regs.values(): r.save()
