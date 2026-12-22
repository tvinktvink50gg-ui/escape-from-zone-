"""Дырки и «тени» по бокам: пушка сбоку с двух сторон (почти без перспективы), сквозные просветы внутри силуэта,
которых нет на другой стороне, и тёмные пятна. python3 holes.py <pack> [ids] → /tmp/ho_<id>.jpg и список"""
import sys, os, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import packview as pv
def check(pack, gid, W=900, H=360):
    T, tex, V = pv.load(pack, gid); P = T[:, :3]; lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2
    L = max(hi[2] - lo[2], 1); d = 600; fov = np.degrees(2 * np.arctan(L * 0.55 / d)) * H / W * 1.0
    fov = np.degrees(2 * np.arctan((L * 0.55 * H / W) / d))
    out = []; ims = []
    for s in (1, -1):
        im = pv.render(T, tex, c + [s * d, 0, 0], c, fov, W, H)
        if s < 0: im = np.ascontiguousarray(im[:, ::-1])
        ims.append(im)
    masks = [(im.min(2) < 250).astype(np.uint8) for im in ims]
    res = []
    for i, m in enumerate(masks):
        filled = m.copy(); ff = np.zeros((H + 2, W + 2), np.uint8); cv2.floodFill(filled, ff, (0, 0), 2)
        holes = (filled == 0).astype(np.uint8)                       # фон, не связанный с краем — просвет
        other = cv2.dilate(masks[1 - i], np.ones((3, 3), np.uint8))
        bad = holes & other                                           # с другой стороны там металл
        bad = cv2.morphologyEx(bad, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        dark = ((ims[i].max(2) < 14) & (m > 0)).astype(np.uint8); dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        res.append((int(bad.sum()), int(dark.sum())))
        ov = ims[i].copy(); ov[bad > 0] = (0, 0, 255); ov[dark > 0] = (255, 0, 255); ims[i] = ov
    cv2.imwrite(f'/tmp/ho_{gid}.jpg', np.vstack(ims), [cv2.IMWRITE_JPEG_QUALITY, 75])
    return res
if __name__ == '__main__':
    pack = sys.argv[1]; d = os.path.join(pack, 'assets/zone/geo_models/gun')
    ids = sys.argv[2].split(',') if len(sys.argv) > 2 else sorted(f[:-9] for f in os.listdir(d) if f.endswith('_geo.json'))
    for g in ids:
        r = check(pack, g); flag = ' ← ' + ('ДЫРА ' if max(r[0][0], r[1][0]) > 150 else '') + ('ТЕНЬ' if max(r[0][1], r[1][1]) > 1500 else '')
        print(f'{g:10s} просвет +x {r[0][0]:6d} −x {r[1][0]:6d}   тёмное +x {r[0][1]:6d} −x {r[1][1]:6d}{flag if flag.strip() != "←" else ""}')
