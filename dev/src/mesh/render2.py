import numpy as np
from PIL import Image

L0 = np.array([0.2, 1.0, -0.7]); L0 /= np.linalg.norm(L0)
L1 = np.array([-0.2, 1.0, 0.7]); L1 /= np.linalg.norm(L1)

def render(prims, tex, yaw=0, size=(520, 760), scale=17, pitch=8, bg=(70, 72, 70)):
    """Свет как у сущностей Minecraft: два направленных источника по 0.6 и рассеянный 0.4."""
    T = tex.astype(float) / 255; TH, TW = T.shape[:2]
    yaw, pitch = np.radians(yaw), np.radians(pitch)
    Ry = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]])
    Rx = np.array([[1, 0, 0], [0, np.cos(pitch), -np.sin(pitch)], [0, np.sin(pitch), np.cos(pitch)]])
    R = Rx @ Ry
    W, H = size
    img = np.zeros((H, W, 3)); img[:] = np.array(bg) / 255; img *= np.linspace(1.15, 0.75, H)[:, None, None]
    zb = np.full((H, W), np.inf)
    order = sorted(prims, key=lambda p: p.kind == 2)
    for p in order:
        Vc = (p.V - [0, 17, 0]) @ R.T
        sx, sy, sz = W / 2 - Vc[:, 0] * scale, H / 2 - Vc[:, 1] * scale, Vc[:, 2]
        lit = np.clip(0.4 + 0.6 * (np.clip(p.N @ L0, 0, 1) + np.clip(p.N @ L1, 0, 1)), 0, 1)
        if p.kind: lit[:] = 1
        uv = p.atlas_uv
        for q in p.Q:
            for a, b, c in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                if a == b or b == c or a == c: continue
                xs, ys = sx[[a, b, c]], sy[[a, b, c]]
                x0, x1 = int(max(0, np.floor(xs.min()))), int(min(W - 1, np.ceil(xs.max())))
                y0, y1 = int(max(0, np.floor(ys.min()))), int(min(H - 1, np.ceil(ys.max())))
                if x1 < x0 or y1 < y0: continue
                den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
                if abs(den) < 1e-9: continue
                X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
                w0 = ((ys[1] - ys[2]) * (X - xs[2]) + (xs[2] - xs[1]) * (Y - ys[2])) / den
                w1 = ((ys[2] - ys[0]) * (X - xs[2]) + (xs[0] - xs[2]) * (Y - ys[2])) / den
                w2 = 1 - w0 - w1
                m = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
                if not m.any(): continue
                z = w0 * sz[a] + w1 * sz[b] + w2 * sz[c]
                sub = zb[y0:y1 + 1, x0:x1 + 1]
                m &= z < sub
                if not m.any(): continue
                u = w0 * uv[a, 0] + w1 * uv[b, 0] + w2 * uv[c, 0]
                v = w0 * uv[a, 1] + w1 * uv[b, 1] + w2 * uv[c, 1]
                tx = T[np.clip((v * TH).astype(int), 0, TH - 1), np.clip((u * TW).astype(int), 0, TW - 1)]
                li = w0 * lit[a] + w1 * lit[b] + w2 * lit[c]
                col = tx[..., :3] * li[..., None]
                reg = img[y0:y1 + 1, x0:x1 + 1]
                if p.kind == 2:
                    al = tx[..., 3:4]; reg[m] = (reg * (1 - al) + col * al)[m]
                else:
                    sub[m] = z[m]; reg[m] = col[m]
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))

def sheet(prims, tex, path, views=(0, 180, -35, 145)):
    ims = [render(prims, tex, v) for v in views]
    out = Image.new('RGB', (sum(i.width for i in ims), ims[0].height)); x = 0
    for i in ims: out.paste(i, (x, 0)); x += i.width
    out.save(path)
