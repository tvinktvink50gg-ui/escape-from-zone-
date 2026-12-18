"""Раскраска ролей кусков по записи READY (до сборки): python3 roles.py <ид>[,<ид>…] → /tmp/roles.png
синий — приклад, зелёный — рукоять, красный — магазин, жёлтый/оранжевый — мушка/целик, чёрный — убрано, серый — корпус."""
import sys, os, numpy as np, cv2
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [D, os.path.join(D, 'gauss62')]; os.chdir(D)
import gltfload, gltf_gun
src = open('zone_guns.py').read(); g_ = {'__name__': 'roles', '__file__': os.path.join(D, 'zone_guns.py')}
exec(compile(src[:src.index('\nGUNS = {')], 'zone_guns.py', 'exec'), g_)
READY = {k: g_['READY'][k] for k in sys.argv[1].split(',')}
COL = {'mag': (40, 40, 220), 'grip': (40, 170, 40), 'stock': (200, 120, 30), 'front': (0, 220, 240), 'rear': (0, 160, 240), 'bolt': (220, 220, 0),
       'drop': (30, 30, 30), 'barrel': (120, 60, 160), 'rail': (90, 200, 200)}
tiles = []
for gid, cfg in READY.items():
    g, parts = gltfload.load(f"ref/{cfg['dir']}/scene.gltf")
    ia = 'xyz'.index(cfg['fwd'][1]); iu = 'xyz'.index(cfg['up'][1])
    comps = [(p, t) for p in parts for t in gltf_gun.components(p['P'], p['I'])]
    raw = gltf_gun.comp_boxes(f"ref/{cfg['dir']}/scene.gltf")
    A = np.vstack([p['P'] for p in parts]); lo, hi = A.min(0), A.max(0); Sp = 1500 / (hi[ia] - lo[ia])
    role = {}
    for r, x0, y0, x1, y1 in cfg.get('px', []):
        for k, (a, b) in enumerate(raw):
            ax0, ax1 = 50 + (a[ia] - lo[ia]) * Sp, 50 + (b[ia] - lo[ia]) * Sp; ay0, ay1 = 40 + (hi[iu] - b[iu]) * Sp, 40 + (hi[iu] - a[iu]) * Sp
            cx, cy = (ax0 + ax1) / 2, (ay0 + ay1) / 2
            if x0 <= cx <= x1 and y0 <= cy <= y1 and ax1 - ax0 <= 2 * (x1 - x0) + 30 and ay1 - ay0 <= 2 * (y1 - y0) + 30: role[k] = r if role.get(k) in (None, 'drop', 'rail', 'barrel', 'front', 'rear') or r in ('grip',) else role[k]
    for k in cfg.get('drop', []): role[k] = 'drop'
    S = 700 / (hi[ia] - lo[ia]); H = int((hi[iu] - lo[iu]) * S) + 40; img = np.full((max(H, 200), 760, 3), 235, np.uint8)
    order = sorted(range(len(comps)), key=lambda k: -np.prod((raw[k][1] - raw[k][0])[[ia, iu]]))
    for k in order:
        p, t = comps[k]
        col = COL.get(role.get(k), (170, 170, 170)); P = p['P']
        for tr in p['I'][t]:
            cv2.fillConvexPoly(img, np.c_[30 + (P[tr, ia] - lo[ia]) * S, 20 + (hi[iu] - P[tr, iu]) * S].astype(np.int32), col)
    if cfg.get('grip_px'):
        gx, gy = cfg['grip_px']; cv2.circle(img, (int(30 + (gx - 50) * S / Sp), int(20 + (gy - 40) * S / Sp)), 6, (0, 0, 255), -1)
    cv2.putText(img, gid, (8, 18), 0, 0.55, (0, 0, 255), 1)
    img = img[:300] if img.shape[0] >= 300 else np.vstack([img, np.full((300 - img.shape[0], 760, 3), 235, np.uint8)])
    tiles.append(cv2.resize(img, (570, 225)))
while len(tiles) % 3: tiles.append(np.full_like(tiles[0], 235))
cv2.imwrite('/tmp/roles.png', np.vstack([np.hstack(tiles[k:k + 3]) for k in range(0, len(tiles), 3)]))
