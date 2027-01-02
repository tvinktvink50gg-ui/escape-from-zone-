"""Земля для stalgraf: фото CC0 (ambientCG через godot_hterrain_demo и Terrain3D) → 9 слоёв, в тон Зоне.
tex.py <папка с клонами> → res/assets/stalgraf/tex/<слой>_c.jpg (цвет 1024), <слой>_n.jpg (512: нормаль x, y и высота)"""
import cv2, numpy as np, os, sys
S = sys.argv[1]; Z = S + '/godot_hterrain_demo/addons/zylann.hterrain_demo/textures/ground/src/'; T = S + '/Terrain3D/project/demo/assets/textures/'
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'res/assets/stalgraf/tex'); os.makedirs(O, exist_ok=True); N = 1024
def rd(p, n=N):
    a = cv2.imread(p, -1); assert a is not None, p; a = a.astype(np.float32) / (65535 if a.dtype == np.uint16 else 255); return cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA if a.shape[0] >= n else cv2.INTER_CUBIC)
g1 = lambda a: a if a.ndim == 2 else a[..., 0]
blur = lambda a, s: cv2.GaussianBlur(np.pad(a, [(64, 64), (64, 64)] + [(0, 0)] * (a.ndim - 2), 'wrap'), (0, 0), s)[64:-64, 64:-64]
def seam(a, w=40):                                                       # края, где фото не сходится (трава 957 точек), — переход внахлёст
    b = np.roll(a, N // 2, 0); k = np.clip((np.abs(np.arange(N) - N / 2) - 2) / w, 0, 1); k = (k * k * (3 - 2 * k)).reshape([-1] + [1] * (a.ndim - 1)); c = np.roll(np.roll(a, N // 4, 1), N // 2 + N // 8, 0); return b * k + c * (1 - k)
def grade(c, rgb, sat, con=1., flat=.0):
    """средний цвет rgb, насыщенность и контраст; flat — убрать крупные пятна, чтобы повтор не бросался в глаза"""
    if flat: c = c * (1 - flat + flat * c.mean((0, 1)) / np.maximum(blur(c, 60), .02))
    l = (c * [.11, .59, .30]).sum(2, keepdims=True); c = l + (c - l) * sat; m = c.mean((0, 1)); c = (c - m) * con + m; return np.clip(c * (np.array(rgb[::-1], np.float32) / 255 / np.maximum(c.mean((0, 1)), 1e-3)), 0, 1)
def put(n, c, h, k=3.):
    h = h - blur(h, 50); h = np.clip(.5 + h / (4.5 * h.std() + 1e-6), 0, 1); H = cv2.resize(h, (512, 512), interpolation=cv2.INTER_AREA)
    dx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * k; dy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * k; L = np.sqrt(dx * dx + dy * dy + 1)
    cv2.imwrite(f'{O}/{n}_c.jpg', np.clip(c * 255, 0, 255).astype(np.uint8), [1, 88]); cv2.imwrite(f'{O}/{n}_n.jpg', (np.dstack([H, .5 - dy / L * .5, .5 - dx / L * .5]) * 255).astype(np.uint8), [1, 92, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, 0x111111]); print(n, (c.mean((0, 1))[::-1] * 255).round())
gr, grh = seam(rd(Z + 'grass/grass_albedo.png')), seam(g1(rd(Z + 'grass/grass_depth.png'))); le, leh = rd(Z + 'leaves/leaves_albedo.png'), g1(rd(Z + 'leaves/leaves_depth.png')); sa, sah = rd(Z + 'sand/sand_albedo.png'), g1(rd(Z + 'sand/sand_depth.png'))
ro, roh = rd(Z + 'rocks07/Rocks07_col.png')[..., :3], g1(rd(Z + 'rocks07/Rocks07_disp.jpg')); m = rd(T + 'ground037_alb_ht.png'); mo, moh = m[..., :3], m[..., 3]; m = rd(T + 'rock023_alb_ht.png'); cl, clh = m[..., :3], m[..., 3]
# щебень: те же камни мельче (×3), в два слоя по высоте
k = N // 3 + 1; sm = lambda a: np.tile(cv2.resize(a, (512, 512), interpolation=cv2.INTER_AREA), (2, 2, 1)[:a.ndim]) if a.ndim == 3 else np.tile(cv2.resize(a, (512, 512), interpolation=cv2.INTER_AREA), (2, 2))
gv, gvh = sm(ro), sm(roh)
# голый грунт: та же луговая земля без зелени, с мелким сором и прелой листвой
lm = np.clip((leh - np.quantile(leh, .78)) * 8, 0, 1)[..., None] * .5; eg = (gr * [.11, .59, .30]).sum(2, keepdims=True); gn = np.clip((gr[..., 1:2] - gr[..., 2:3]) * 9, 0, 1)
co = eg * [.80, .97, 1.14] * (1 - gn * .25) * (1 - lm) + le * .62 * lm; coh = grh + leh * lm[..., 0] * .4
put('grass', grade(gr, (74, 74, 45), .62, 1.0, .5), grh); put('moss', grade(mo, (82, 77, 47), .55, 1.05, .5), moh); put('leaves', grade(le, (88, 69, 52), 1.0, .92, .3), leh)
put('coarse', grade(co, (82, 70, 56), .9, 1.05, .5), coh); put('mud', grade(sa, (58, 49, 38), .9, 1.1, .3), sah, 2.); put('gravel', grade(gv, (92, 88, 82), .5, 1.15, .4), gvh)
put('clay', grade(sa * .8 + gr * .35, (106, 92, 70), .75, 1.25, .3), sah * .6 + grh * .5, 3.); put('dark', grade(gv, (44, 41, 39), .35, 1.25, .4), gvh); put('rock', grade(cl, (96, 92, 86), .5, 1.1, .3), clh, 3.4)
