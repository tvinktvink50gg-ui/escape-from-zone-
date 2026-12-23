"""Топографическая карта Зоны для экрана рейдов: python3 topo.py <map.npz> <выход.png>   (1 точка = 1 блок, -1024…1023)
map.npz пишет gen.py-дамп: H, water, occ, tree, bld, fen"""
import sys, numpy as np, cv2
D = np.load(sys.argv[1]); H = D['H'].astype(np.float32); N = H.shape[0]; wat = D['water'] > -900; occ = D['occ']; tree, bld, fen = D['tree'], D['bld'], D['fen']
rng = np.random.default_rng(4); S = cv2.GaussianBlur(H, (0, 0), 3)
im = np.full((N, N, 3), (52, 64, 66), np.float32)                                    # BGR: выцветшая бумага в тёмной теме
im *= (1 + (S - S.mean())[..., None] * .006)
gy, gx = np.gradient(cv2.GaussianBlur(H, (0, 0), 2)); im *= np.clip(1 + (gx + gy) * -.22, .72, 1.3)[..., None]     # отмывка рельефа
f = cv2.GaussianBlur(tree.astype(np.float32), (0, 0), 7); f = np.clip(f / max(np.percentile(f[f > 0], 80), 1e-6), 0, 1); f = np.clip((f - .18) * 3.2, 0, 1)[..., None]
im = im * (1 - f * .55) + np.float32([42, 62, 44]) * f * .55                                      # лес пятном
dots = cv2.dilate((tree > 0).astype(np.uint8), np.ones((2, 2), np.uint8)); im[dots > 0] = im[dots > 0] * .45 + np.float32([38, 66, 46]) * .55
fld = (occ == 4); hat = ((np.add.outer(np.arange(N), np.arange(N)) % 9) == 0); im[fld] = im[fld] * .8 + np.float32([50, 84, 92]) * .2; im[fld & hat] = np.float32([62, 98, 106])
for st, c, a in ((4, (70, 98, 116), .38), (20, (82, 120, 146), .7)):                              # горизонтали
    q = np.floor(S / st); e = (q != np.roll(q, 1, 0)) | (q != np.roll(q, 1, 1)); e[0] = e[:, 0] = False; e &= ~wat; im[e] = im[e] * (1 - a) + np.float32(c) * a
sh = cv2.dilate(wat.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; im[sh] = (150, 122, 84); im[wat] = (104, 80, 52); dist = cv2.distanceTransform(wat.astype(np.uint8), cv2.DIST_L2, 5); im[(dist > 5) & (dist < 6.2)] = (122, 96, 64)
road = ((occ == 1) | (occ == 6)).astype(np.uint8); road = cv2.morphologyEx(road, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); im[(cv2.dilate(road, np.ones((3, 3), np.uint8)) > 0) & (road == 0)] = (26, 30, 32); im[road > 0] = (112, 134, 142)
im[(fen > 0)] = (44, 54, 128)
b = cv2.morphologyEx(bld, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(b)
for i in range(1, n):
    if st[i, 4] < 14: b[lab == i] = 0
im[cv2.dilate(b, np.ones((3, 3), np.uint8)) > 0] = (18, 20, 22); im[b > 0] = (150, 170, 178); im[(b > 0) & (cv2.erode(b, np.ones((3, 3), np.uint8)) > 0)] = (92, 108, 114)
g = np.zeros((N, N), bool); k = np.arange(N) - 1024; g[(k % 100) == 0] = True; g[:, (k % 100) == 0] = True; im[g] = im[g] * .78 + np.float32([120, 140, 140]) * .22
im += rng.normal(0, 1.6, (N, N, 1)); im += cv2.GaussianBlur(rng.normal(0, 1, (N, N)).astype(np.float32), (0, 0), 40)[..., None] * 60                 # зерно и пятна бумаги
yy, xx = np.mgrid[0:N, 0:N]; d = np.maximum(np.abs(xx - 1024), np.abs(yy - 1024)); im *= np.clip(1.25 - np.clip(d - 860, 0, 200) / 170, .25, 1)[..., None]
cv2.imwrite(sys.argv[2], np.clip(im, 0, 255).astype(np.uint8))
