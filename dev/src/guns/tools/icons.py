"""Обновить значки в инвентаре по готовому паку: python3 icons.py <пак> <ид,ид>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, animview as av, packview as pv
def icon(P, g, W=128, H=64):
    b, p, an, t, V, vs = av.load(P, g); X = np.vstack([v for k, v in p.items() if k not in ('bullet',)]).astype(np.float32); lo, hi = X[:, :3].min(0), X[:, :3].max(0); c = (lo + hi) / 2; L = (hi - lo).max()
    d = np.array([1, .16, .25]); d /= np.linalg.norm(d); im = pv.render(X, t, c + d * L * 2.1, c, 30, 1024, 512, cull=-1); a = (~(im >= 250).all(2)).astype(np.uint8) * 255
    ys, xs = np.where(a > 0); im, a = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1], a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; k = min((W - 6) / im.shape[1], (H - 6) / im.shape[0]); s = (int(im.shape[1] * k), int(im.shape[0] * k))
    m = cv2.resize(a.astype(np.float32) / 255, s, interpolation=cv2.INTER_AREA); rgb = cv2.resize(im.astype(np.float32) * (a[..., None] > 0), s, interpolation=cv2.INTER_AREA) / np.maximum(m, 1e-3)[..., None]
    out = np.zeros((H, W, 4), np.float32); y, x = (H - s[1]) // 2, (W - s[0]) // 2; out[y:y + s[1], x:x + s[0], :3] = np.clip((rgb - 50) * 1.7 + 66, 0, 255); out[y:y + s[1], x:x + s[0], 3] = m * 255
    al = out[..., 3]; ring = (cv2.dilate((al > 40).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (al <= 40); out[ring] = (22, 22, 24, 210); cv2.imwrite(f'{P}/assets/zone/textures/gun/slot/{g}.png', out.astype(np.uint8))
if __name__ == '__main__':
    for g in sys.argv[2].split(','): icon(sys.argv[1], g)
