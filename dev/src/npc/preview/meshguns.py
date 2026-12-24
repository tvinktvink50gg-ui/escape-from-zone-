"""Пушки пака (poly_mesh) → /…/<ид>.tri: треугольники относительно рукоятки (thirdperson_hand), пиксели модели, развёртка. python3 meshguns.py <Zone-Guns> <папка> ид…
Рядом <ид>.hold — где на модели цевьё и рукоятка (по костям пака), для проверки хвата."""
import json, sys, struct, os, re
import numpy as np
root, out, ids = sys.argv[1], sys.argv[2], sys.argv[3:]; os.makedirs(out, exist_ok=True); S = .6
HIDE = ('lefthand', 'righthand', 'muzzle_flash', 'bullet', 'shell', 'view', 'additional', 'illuminated')
for i in ids:
    d = json.loads(re.sub(r'^\s*//.*', '', open(f'{root}/assets/zone/display/guns/{i}_display.json').read(), flags=re.M)); g = json.load(open(f'{root}/assets/zone/geo_models/{d["model"].split(":")[1]}.json'))['minecraft:geometry'][0]
    B = {b['name']: b for b in g['bones']}; h = np.array(B['thirdperson_hand']['pivot'], float); R = []
    def chain(b):
        while b: yield b['name'].lower(); b = B.get(b.get('parent'))
    for b in g['bones']:
        m = b.get('poly_mesh')
        if not m or any(k in c for c in chain(b) for k in HIDE if not c.startswith(('mag_and', 'gun_and'))): continue
        P, U = np.array(m['positions'], float), np.array(m['uvs'], float)
        for q in m['polys']:
            for t in (range(3), (0, 2, 3)) if len(q) == 4 else (range(3),):
                T = [q[k] for k in t]; p = P[[v[0] for v in T]]
                if np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) < 1e-9: continue
                for v in T: x = (P[v[0]] - h) * S; u = U[v[2]]; R += [x[0], -x[1], x[2], u[0], u[1]]
    a = np.array(R, '>f4'); open(f'{out}/{i}.tri', 'wb').write(struct.pack('>i', len(a) // 15) + a.tobytes())
    t = f'{root}/assets/zone/textures/{d["texture"].split(":")[1]}.png'
    if not os.path.exists(f'{out}/{i}.png'): os.symlink(t, f'{out}/{i}.png')
    q = a.reshape(-1, 5); print(i, len(a) // 15, 'тр., x %.1f…%.1f  y %.1f…%.1f  z %.1f…%.1f' % tuple(v for k in range(3) for v in (q[:, k].min(), q[:, k].max())))
