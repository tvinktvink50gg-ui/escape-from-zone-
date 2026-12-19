"""Сетка кадров анимации для нескольких пушек: python3 animgrid.py <pack> <ids> <анимация> <доли через запятую> [fp|side] → /tmp/ag.jpg"""
import sys, os, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import animview as av
def grid(pack, ids, anim, fr=(0.0, 0.35, 0.55, 0.8), view='side', W=360, H=230, out='/tmp/ag.jpg'):
    rows = []
    for g in ids:
        b, p, a, t, V, vs = av.load(pack, g)
        if anim not in a: continue
        A = a[anim]; L = A['animation_length']; P = np.vstack(list(p.values()))[:, :3]; c = (P.min(0) + P.max(0)) / 2
        eye, tg, fov = (V['idle_view'] + [0, 0.5, 2.0], None, 62) if view == 'fp' else (c + [22, 13, 12], c + [0, -2, -4], 55)
        ims = []
        for f in fr:
            im = av.frame(b, p, av.pose_at(A, a['static_idle'], f * L), t, eye, vs, W, H, fov, target=tg)
            cv2.putText(im, f'{g} {f * L:.2f}', (4, 16), 0, 0.45, (0, 0, 255), 1); ims.append(im)
        rows.append(np.hstack(ims))
    cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 75]); return out
if __name__ == '__main__':
    print(grid(sys.argv[1], sys.argv[2].split(','), sys.argv[3], [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else (0.0, 0.35, 0.55, 0.8),
               sys.argv[5] if len(sys.argv) > 5 else 'side'))
