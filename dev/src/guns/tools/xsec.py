"""Сечения пушки плоскостями z=const с цветом текстуры: python3 xsec.py <pack> <ид> z1,z2,... [x0 x1 y0 y1] → /tmp/xs_<ид>.jpg"""
import sys, os, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import packview as pv
def xsec(pack, gid, zs, box=None, S=60):
    T, tex, _ = pv.load(pack, gid); tri = T.reshape(-1, 3, 8); h, w = tex.shape[:2]
    P = tri[:, :, :3]; x0, x1, y0, y1 = box or (P[..., 0].min(), P[..., 0].max(), P[..., 1].min(), P[..., 1].max())
    out = []
    for z in zs:
        im = np.full((int((y1 - y0) * S) + 20, int((x1 - x0) * S) + 20, 3), 255, np.uint8)
        d = P[:, :, 2] - z; m = (d.min(1) < 0) & (d.max(1) > 0)
        for t, dd in zip(tri[m], d[m]):
            pts = []
            for i, j in ((0, 1), (1, 2), (2, 0)):
                if (dd[i] < 0) != (dd[j] < 0):
                    a = dd[i] / (dd[i] - dd[j]); pts.append(t[i] + a * (t[j] - t[i]))
            if len(pts) < 2: continue
            u, v = (pts[0][3:5] + pts[1][3:5]) / 2; c = tex[min(h - 1, int((1 - v) * h)), min(w - 1, int(u * w))][:3]
            p = [(int((q[0] - x0) * S) + 10, int((y1 - q[1]) * S) + 10) for q in pts[:2]]
            cv2.line(im, p[0], p[1], tuple(int(min(255, int(k) * 3)) for k in c), 2)
        cv2.putText(im, f'z={z}', (5, 15), 0, 0.45, (0, 0, 255), 1); out.append(im)
    H = max(i.shape[0] for i in out); out = [cv2.copyMakeBorder(i, 0, H - i.shape[0], 0, 4, cv2.BORDER_CONSTANT, value=(200, 200, 200)) for i in out]
    cv2.imwrite(f'/tmp/xs_{gid}.jpg', np.hstack(out)); return f'/tmp/xs_{gid}.jpg'
if __name__ == '__main__':
    a = sys.argv; print(xsec(a[1], a[2], [float(z) for z in a[3].split(',')], tuple(map(float, a[4:8])) if len(a) > 7 else None))
