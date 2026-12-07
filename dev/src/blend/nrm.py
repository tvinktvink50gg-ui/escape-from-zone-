"""Атлас карт нормалей той же раскладки, что albedo в glb2art (ячейки по (baseColor, emissive))."""
import sys, numpy as np
from PIL import Image
sys.path.insert(0, '/root/w/blend')
from glb2art import load, image
def build(path, name, outdir, CELL=1024):
    J, B = load(path)
    mats = J['materials']; cells = []; solids = []; seen = {}; nimg = {}; simg = {}
    for mi, m in enumerate(mats):
        pb = m.get('pbrMetallicRoughness', {})
        key = (pb.get('baseColorTexture', {}).get('index'), m.get('emissiveTexture', {}).get('index'))
        has = key[0] is not None or key[1] is not None
        if not has: solids.append(mi); cells.append(None)
        elif key in seen: cells.append(seen[key])
        else: seen[key] = len(set(c for c in cells if c is not None)); cells.append(seen[key])
        nt = m.get('normalTexture')
        if nt and cells[mi] is not None and cells[mi] not in nimg: nimg[cells[mi]] = (image(J, B, nt['index']), nt.get('scale', 1.0))
        if cells[mi] is not None and cells[mi] not in simg:
            mr = pb.get('metallicRoughnessTexture')
            simg[cells[mi]] = (image(J, B, mr['index']) if mr else None, pb.get('roughnessFactor', 1.0), pb.get('metallicFactor', 1.0))
    nc = max(1, len(set(c for c in cells if c is not None))); cols = min(nc, 2); rows = (nc + 1) // 2
    W_, H_ = CELL * cols, CELL * rows + (32 if solids else 0)
    N = np.zeros((H_, W_, 4)); N[..., 0] = 0.5; N[..., 1] = 0.5; N[..., 2] = 1; N[..., 3] = 1
    for c, (img, sc) in nimg.items():
        x0, y0 = (c % cols) * CELL, (c // cols) * CELL
        a = np.asarray(img.convert('RGB').resize((CELL, CELL), Image.LANCZOS)) / 255.0
        v = a * 2 - 1; v[..., :2] *= sc; v /= np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-6)
        N[y0:y0 + CELL, x0:x0 + CELL, :3] = v * 0.5 + 0.5
    im = Image.fromarray((N * 255).astype(np.uint8))
    for lv in (range(5) if nimg else ()): im.resize((max(1, W_ >> lv), max(1, H_ >> lv)), Image.LANCZOS).save(f'{outdir}/{name}_normal_{lv}.png', optimize=True)
    S = np.zeros((H_, W_, 4)); S[..., 3] = 1
    for c, (img, rf, mf) in simg.items():
        x0, y0 = (c % cols) * CELL, (c // cols) * CELL
        if img is not None:
            a = np.asarray(img.convert('RGB').resize((CELL, CELL), Image.LANCZOS)) / 255.0
            S[y0:y0 + CELL, x0:x0 + CELL, 0] = 1 - np.clip(a[..., 1] * rf, 0, 1); S[y0:y0 + CELL, x0:x0 + CELL, 1] = np.clip(a[..., 2] * mf, 0, 1)
        else:
            S[y0:y0 + CELL, x0:x0 + CELL, 0] = 1 - rf; S[y0:y0 + CELL, x0:x0 + CELL, 1] = mf
    if S[..., 0].max() > 0.05:
        im2 = Image.fromarray((S * 255).astype(np.uint8))
        for lv in range(5): im2.resize((max(1, W_ >> lv), max(1, H_ >> lv)), Image.LANCZOS).save(f'{outdir}/{name}_spec_{lv}.png', optimize=True)
    print(name, 'блеск макс %.2f' % S[..., 0].max(), 'металл макс %.2f' % S[..., 1].max())
    print(name, 'нормали:', len(nimg), 'ячеек из', nc, W_, H_)
if __name__ == '__main__': build(*sys.argv[1:4])
