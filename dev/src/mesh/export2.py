import struct, numpy as np, sys, os
from PIL import Image
import suits_lp, bake
BONES = ['head', 'body', 'right_arm', 'left_arm', 'right_leg', 'left_leg']
PIV = {'head': (0, 0, 0), 'body': (0, 0, 0), 'right_arm': (-5, 2, 0), 'left_arm': (5, 2, 0), 'right_leg': (-1.9, 12, 0), 'left_leg': (1.9, 12, 0)}

def export(name, b, outdir):
    prims = b.finish()
    tex, dens = bake.bake(prims, b.pal)
    os.makedirs(outdir + '/meshes', exist_ok=True); os.makedirs(outdir + '/textures/suit', exist_ok=True)
    Image.fromarray(tex).save(f'{outdir}/textures/suit/{name}.png')
    groups = {}
    for p in prims:
        groups.setdefault((BONES.index(p.bone), p.kind), []).append(p)
    with open(f'{outdir}/meshes/{name}.bin', 'wb') as f:
        f.write(struct.pack('>ii', 0x53544D32, len(groups)))
        for (bi, kind), ps in groups.items():
            px, py, pz = PIV[BONES[bi]]
            buf = bytearray(); n = 0
            for p in ps:
                X = (p.V[:, 0] - px) / 16; Y = ((24 - p.V[:, 1]) - py) / 16; Z = (p.V[:, 2] - pz) / 16
                for q in p.Q:
                    for i in q:
                        buf += struct.pack('>8f', X[i], Y[i], Z[i], p.N[i, 0], -p.N[i, 1], p.N[i, 2], p.atlas_uv[i, 0], p.atlas_uv[i, 1])
                    n += 4
            f.write(struct.pack('>bbi', bi, kind, n)); f.write(buf)
    return tex, prims

if __name__ == '__main__':
    tex, prims = export('bastion', suits_lp.bastion(), sys.argv[1])
    print('quads', sum(len(p.Q) for p in prims))
    import render2; render2.sheet(prims, tex, '/mnt/user-data/outputs/bastion_preview.png')

