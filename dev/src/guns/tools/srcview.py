"""Просмотр анимаций исходной glTF-модели (оружие + её руки, со скиннингом) кадрами — чтобы понять, что делает автор.
python3 srcview.py <scene.gltf> <клип|-> t0 t1 кадров ex,ey,ez tx,ty,tz [fov] → /tmp/src.jpg   ('-' — первый клип)
Без камеры (auto) — глаза между плеч."""
import sys, os, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import packview as pv, gltf_anim as ga

def tex_of(r, path, size=1024):
    d = os.path.dirname(path); out = {}; g = r.g
    for i, m in enumerate(g['materials']):
        t = m.get('pbrMetallicRoughness', {}).get('baseColorTexture') or m.get('extensions', {}).get('KHR_materials_pbrSpecularGlossiness', {}).get('diffuseTexture')
        im = cv2.imread(os.path.join(d, g['images'][g['textures'][t['index']]['source']]['uri'])) if t else np.full((8, 8, 3), 128, np.uint8)
        out[i] = cv2.resize(im, (size, size), interpolation=cv2.INTER_AREA)
    return np.hstack([out[i] for i in sorted(out)]), len(out)

def prims(r):
    out = []
    for i, n in enumerate(r.N):
        if 'mesh' not in n: continue
        for p in r.g['meshes'][n['mesh']]['primitives']:
            a = p['attributes']; idx = r.acc(p['indices'])[:, 0].astype(int)
            d = dict(node=i, idx=idx, P=r.acc(a['POSITION']), N=r.acc(a['NORMAL']), U=r.acc(a['TEXCOORD_0']), mat=p.get('material', 0), skin=n.get('skin'))
            if 'JOINTS_0' in a and n.get('skin') is not None:
                w = r.acc(a['WEIGHTS_0']); d['J'] = r.acc(a['JOINTS_0']).astype(int); d['W'] = w / (w.sum(1, keepdims=True) + 1e-9)
            out.append(d)
    return out

def mesh_at(r, pr, W, nt):
    T = []
    for d in pr:
        if 'J' in d:
            sk = r.g['skins'][d['skin']]; ibm = r.acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
            M = np.array([W[j] @ ibm[k] for k, j in enumerate(sk['joints'])]); Mv = (M[d['J']] * d['W'][:, :, None, None]).sum(1)
        else: Mv = np.repeat(W[d['node']][None], len(d['P']), 0)
        P = np.einsum('nij,nj->ni', Mv[:, :3, :3], d['P']) + Mv[:, :3, 3]; N = np.einsum('nij,nj->ni', Mv[:, :3, :3], d['N'])
        U = d['U'] % 1.0; U = np.c_[(U[:, 0] + d['mat']) / nt, U[:, 1]]
        T.append(np.c_[P, U, N][d['idx']])
    return np.vstack(T).astype(np.float32)

if __name__ == '__main__':
    p = sys.argv[1]; r = ga.Rig(p); clip = sys.argv[2] if sys.argv[2] != '-' else list(r.clips)[0]
    t0, t1, n = float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]); tex, nt = tex_of(r, p); pr = prims(r)
    eye = np.array([float(v) for v in sys.argv[6].split(',')]); tg = np.array([float(v) for v in sys.argv[7].split(',')]); fov = float(sys.argv[8]) if len(sys.argv) > 8 else 60
    ims = []
    for t in np.linspace(t0, t1, n):
        im = pv.render(mesh_at(r, pr, r.world(clip, t), nt), tex, eye, tg, fov, 400, 300); cv2.putText(im, f'{clip[-14:]} {t:.2f}', (4, 16), 0, 0.45, (0, 0, 255), 1); ims.append(im)
    while len(ims) % 4: ims.append(ims[-1] * 0 + 255)
    cv2.imwrite('/tmp/src.jpg', np.vstack([np.hstack(ims[i:i + 4]) for i in range(0, len(ims), 4)]))
