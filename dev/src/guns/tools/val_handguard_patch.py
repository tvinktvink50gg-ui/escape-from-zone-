"""АС Вал: цевье из исходного геометрии пака (handguard_default): верх как был, бока плоские W, угол r, прямая полоса снизу;
сзади плавно к ширине коробки. python3 val_handguard_patch.py <исходный geo.json> <выход geo.json> [W] [r]"""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import packpatch as pp
src, dst = sys.argv[1], sys.argv[2]; W = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0; r = float(sys.argv[4]) if len(sys.argv) > 4 else 0.15
geo = json.load(open(src)); BN = ('handguard_default',)
b = [b for b in geo['minecraft:geometry'][0]['bones'] if b['name'] == 'handguard_default'][0]; pm = b['poly_mesh']
P0 = np.array(pm['positions'])
tri = []
for q in pm['polys']:
    k = [c[0] for c in q]
    for t in ((k[0], k[1], k[2]), (k[0], k[2], k[3])):
        if len(set(t)) == 3: tri.append(P0[list(t)])
T = np.array(tri); A, B, C = T[:, 0], T[:, 1], T[:, 2]
def ray(y, z, s):
    v0 = B[:, 1:] - A[:, 1:]; v1 = C[:, 1:] - A[:, 1:]; v2 = np.array([y, z]) - A[:, 1:]
    d = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]; ok = abs(d) > 1e-12; dd = np.where(ok, d, 1)
    u = (v2[:, 0] * v1[:, 1] - v2[:, 1] * v1[:, 0]) / dd; w = (v0[:, 0] * v2[:, 1] - v0[:, 1] * v2[:, 0]) / dd
    h = ok & (u >= -1e-6) & (w >= -1e-6) & (u + w <= 1 + 1e-6); x = (A[:, 0] + u * (B[:, 0] - A[:, 0]) + w * (C[:, 0] - A[:, 0]))[h] * s
    return x.max() if len(x) else np.nan
# сетка внешнего профиля (по исходнику; бока симметричны после mirror — берём +x)
ZS = np.linspace(-8.74, -4.07, 48); YS = np.linspace(5.8, 9.15, 68)
G = np.array([[ray(y, z, 1) for y in YS] for z in ZS])
for i in range(len(ZS)):                       # дыры в сетке (просветы профиля) — соседними
    row = G[i]; m = np.isnan(row)
    if m.all(): row[:] = 0.6
    elif m.any(): row[m] = np.interp(YS[m], YS[~m], row[~m])
def O(y, z):
    fi = np.interp(z, ZS, np.arange(len(ZS))); i0 = int(min(len(ZS) - 2, fi)); t = fi - i0
    return (1 - t) * np.interp(y, YS, G[i0]) + t * np.interp(y, YS, G[i0 + 1])
RT = float(sys.argv[6]) if len(sys.argv) > 6 else 1.4
ymid = 7.3; yb = 5.86; ysh0, ysh1 = 8.0, 8.95
def target(y, z, o):
    sq = 0.55 + (o - 0.55) * 0.5 if o > 0.55 else o
    delta = W - O(ymid, ZR)
    if y < yb + r: Tt = W - r + np.sqrt(max(0.0, r * r - (yb + r - y) ** 2)) if y >= yb else W - r
    elif y <= ysh0: Tt = W
    else: f = np.clip((ysh1 - y) / (ysh1 - ysh0), 0, 1); f = f * f * (3 - 2 * f); Tt = max(o + delta * f, sq)
    wz = np.clip((-4.0 - z) / RT, 0, 1); wz = wz * wz * (3 - 2 * wz)
    return sq + (Tt - sq) * wz
# коэффициент растяжения по x на сетке, сглаженный (иначе тонкие детали выворачиваются)
ZR = -7.0   # профиль середины цевья: нос и края масштабируются как середина, не раздуваются «коброй»
OU = lambda y, z: max(O(y, z), O(y, ZR), 0.3)
Gs = np.array([[target(y, z, OU(y, z)) / OU(y, z) for y in YS] for z in ZS])
import cv2
SM = float(sys.argv[5]) if len(sys.argv) > 5 else 2.0
Gs = cv2.GaussianBlur(Gs.astype(np.float32), (0, 0), sigmaX=SM, sigmaY=SM * 0.5, borderType=cv2.BORDER_REPLICATE)
def g(y, z):
    fi = np.interp(z, ZS, np.arange(len(ZS))); i0 = int(min(len(ZS) - 2, fi)); t = fi - i0
    return (1 - t) * np.interp(y, YS, Gs[i0]) + t * np.interp(y, YS, Gs[i0 + 1])
import copy, meshcheck as mc
print('убрано обратных копий', pp.rebuild_backfaces(geo, BN, drop=True))
for z0 in (-7.6, -6.9, -6.2, -5.5, -5.0, -4.6): pp.cut_z(geo, z0, (-2, 2, 5.5, 9.7), BN)
print('добавлено обратных', pp.add_backfaces(geo, BN))
ref = copy.deepcopy(geo)
for p in pm['positions']: p[0] = float(p[0] * g(p[1], p[2]))
print('перекрутов', mc.folds(geo, ref, 'handguard_default'), 'нормалей', pp.renormal(geo, BN))
json.dump(geo, open(dst, 'w'), separators=(',', ':'))
