import numpy as np
from PIL import Image

def gather(mesh, pose=None):
    Vs, Ns, Cs, Fs, Es = [], [], [], [], []
    off = 0
    for bone, parts in mesh.parts.items():
        for V, N, C, F, emit in parts:
            Vs.append(V); Ns.append(N); Cs.append(C); Fs.append(F + off); Es.append(np.full(len(V), emit, dtype=object))
            off += len(V)
    return np.vstack(Vs), np.vstack(Ns), np.vstack(Cs), np.vstack(Fs), np.concatenate(Es)

def render(mesh, yaw_deg=0, size=(520, 760), scale=17, bg=(70, 72, 70), pitch_deg=8):
    V, N, C, F, E = gather(mesh)
    yaw, pitch = np.radians(yaw_deg), np.radians(pitch_deg)
    Ry = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]])
    Rx = np.array([[1, 0, 0], [0, np.cos(pitch), -np.sin(pitch)], [0, np.sin(pitch), np.cos(pitch)]])
    R = Rx @ Ry
    Vc = (V - [0, 17, 0]) @ R.T
    Nc = N @ R.T
    W, H = size
    # камера смотрит в +z (видит перед модели, т.е. -z сторону)
    sx = W / 2 - Vc[:, 0] * scale
    sy = H / 2 - Vc[:, 1] * scale
    sz = Vc[:, 2]
    L = np.array([-0.45, 0.6, -0.65]); L /= np.linalg.norm(L)
    L2 = np.array([0.6, 0.2, 0.5]); L2 /= np.linalg.norm(L2)
    ndl = np.clip(Nc @ L, 0, 1); ndl2 = np.clip(Nc @ L2, 0, 1)
    view = np.array([0, 0, -1.0])
    rim = np.clip(1 - np.abs(Nc @ view), 0, 1) ** 3
    h = Nc @ (L + view) / np.linalg.norm(L + view)
    spec = np.clip(h, 0, 1) ** 24 * 0.35
    shade = (0.28 + 0.85 * ndl + 0.25 * ndl2)[:, None] * C + spec[:, None] + 0.12 * rim[:, None]
    shade = np.where((E != False)[:, None], C * 1.15, shade)
    img = np.zeros((H, W, 3)); img[:] = np.array(bg) / 255
    # фон-градиент
    img *= np.linspace(1.15, 0.75, H)[:, None, None]
    zb = np.full((H, W), np.inf)
    glassF = F[np.array([E[f[0]] == 'glass' for f in F])] if len(F) else F
    F = F[np.array([E[f[0]] != 'glass' for f in F])]
    for passn, FF in ((0, F), (1, glassF)):
      for f in FF:
          a, b, c = f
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
          col = w0[..., None] * shade[a] + w1[..., None] * shade[b] + w2[..., None] * shade[c]
          if passn == 0:
              sub[m] = z[m]
              img[y0:y1 + 1, x0:x1 + 1][m] = col[m]
          else:
              reg = img[y0:y1 + 1, x0:x1 + 1]
              reg[m] = reg[m] * 0.5 + col[m] * 0.5
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))

def sheet(mesh, path, views=(0, 180, -35, 145)):
    ims = [render(mesh, v) for v in views]
    W = sum(i.width for i in ims)
    out = Image.new('RGB', (W, ims[0].height))
    x = 0
    for i in ims: out.paste(i, (x, 0)); x += i.width
    out.save(path)
    tri = sum(len(p[3]) for ps in mesh.parts.values() for p in ps)
    return tri
