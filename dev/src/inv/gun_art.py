"""Большие картинки пушек для клеток инвентаря: python3 gun_art.py <распакованный Zone-Guns> → res/assets/stalinv/textures/gun/<ид>.png (48 точек на клетку)"""
import sys, os, re; D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D + '/../guns/tools'); sys.path.insert(0, D + '/../guns')
import numpy as np, cv2, animview as av, packview as pv
P = sys.argv[1]; O = D + '/res/assets/stalinv/textures/gun/'; S = open(D + '/src/ru/stalker/stalinv/Sizes.java').read(); Z = {}
for q in re.findall(r'"(\dx\d [a-z0-9_ ]+)"', S.split('String[] g = {')[1].split('};')[0]): q = q.split(); Z.update({k: tuple(map(int, q[0].split('x'))) for k in q[1:]})
def finish(x):
    """общий стиль значков (armor/gear/gear.py): светлее тени, чёткость, блик сверху слева, контур и мягкая тень"""
    al = x[..., 3].astype(np.float32) / 255; o = 255 * np.clip(x[..., :3].astype(np.float32) / 255, 0, 1) ** .88; m = al[..., None]; bl = cv2.GaussianBlur(o * m, (0, 0), 1.4) / np.maximum(cv2.GaussianBlur(al, (0, 0), 1.4)[..., None], .02); o = o + (o - bl) * .45; n = cv2.GaussianBlur(al, (0, 0), 2.); rim = np.clip(al - np.roll(np.roll(n, 2, 0), 2, 1), 0, 1) * (al > .6); o = o + rim[..., None] * np.array([150, 165, 175]) * .40
    out = cv2.dilate(al, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))); sh = np.roll(np.roll(cv2.GaussianBlur(al, (0, 0), 2.5), 2, 0), 1, 1) * .5; base = np.maximum(out * .9, sh); A = al + (1 - al) * base; C = (np.clip(o, 0, 255) * m + np.array([13, 15, 15]) * ((1 - al) * base)[..., None]) / np.maximum(A, .01)[..., None]; return np.dstack([np.clip(C, 0, 255), A * 255]).astype(np.uint8)

def icon(g, W, H):
    b, p, an, t, V, vs = av.load(P, g); X = np.vstack([v for k, v in p.items() if k not in ('bullet', 'shell_port') and not (k == 'mag_standard' and ('shell_port' in p or g == 'nagant'))]).astype(np.float32); lo, hi = X[:, :3].min(0), X[:, :3].max(0); c = (lo + hi) / 2; L = (hi - lo).max()
    d = np.array([1, .10, .12]); d /= np.linalg.norm(d); im = pv.render(X, t, c + d * L * 3.2, c, 20, 1536, 768, cull=0); a = (~(im >= 250).all(2)).astype(np.uint8) * 255
    ys, xs = np.where(a > 0); im, a = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1], a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; k = min((W - 8) / im.shape[1], (H - 8) / im.shape[0]); s = (int(im.shape[1] * k), int(im.shape[0] * k))
    m = cv2.resize(a.astype(np.float32) / 255, s, interpolation=cv2.INTER_AREA); rgb = cv2.resize(im.astype(np.float32) * (a[..., None] > 0), s, interpolation=cv2.INTER_AREA) / np.maximum(m, 1e-3)[..., None]
    out = np.zeros((H, W, 4), np.float32); y, x = (H - s[1]) // 2, (W - s[0]) // 2; out[y:y + s[1], x:x + s[0], :3] = np.clip((rgb - 50) * 1.75 + 74, 0, 255); out[y:y + s[1], x:x + s[0], 3] = m * 255
    al = out[..., 3]; ring = (cv2.dilate((al > 40).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (al <= 40); out[ring] = (14, 15, 16, 200); cv2.imwrite(O + g + '.png', finish(out.astype(np.uint8))); print(g, W, H, s, flush=True)
if __name__ == '__main__':
    for g, (w, h) in Z.items():
        if len(sys.argv) > 2 and g not in sys.argv[2].split(','): continue
        try: icon(g, w * 48, h * 48)
        except Exception as e: print('!!', g, repr(e)[:200])
