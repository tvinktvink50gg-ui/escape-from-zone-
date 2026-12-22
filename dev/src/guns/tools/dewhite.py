"""Белые потёки и кромки на текстурах — убрать, не трогая рисунок, дерево, краску и цветные метки.
python3 dewhite.py <пак> [ид,ид]   — на копии пака, ОДИН раз (правит assets/zone/textures/gun/uv/<ид>.png; настройки — CFG)
Как работает: 1) «верхушка» — светлые тонкие штрихи относительно местного фона (морфологическое открытие) гасятся до доли a;
2) кривая — нейтральный цвет светлее knee сжимается (slope), белые детали становятся сталью. Насыщенные цвета (дерево, песок, красное) не меняются."""
import sys, os, json, numpy as np, cv2
D = dict(k=.008, t0=7, a=.25, knee=70, slope=.28, sat=.22, gain=1.0)      # k — толщина штриха в долях ширины; knee — с какой яркости сжимать; gain — притемнить весь металл;
# parts — [((x,x),(y,y),(z,z), яркость)]: деталь целиком сделать серой сталью этой яркости (для цветных разводов)
CFG = {     # только пушки, где белое было видно; камуфляж (SCAR-H, L96A1), АС «Вал», «Витязь», ВСС, гаусс и ровные тёмные не трогаем
    'usp': dict(knee=33, slope=.17, a=.24), 'aug': dict(knee=28, slope=.11, a=.15), 'rpk': dict(knee=74, slope=.36, a=.36, gain=.74), 'g36': dict(knee=40, slope=.28, a=.2),
    'vector': dict(knee=48, slope=.3), 'sgauss': dict(knee=52, slope=.25, a=.22), 'akm': dict(knee=58, slope=.32, a=.3), 'ak74m': dict(knee=60, slope=.25, a=.22),
    'groza': dict(knee=72, slope=.42, a=.45, gain=.86, sat=.3, parts=[((-9, 9), (0, 20), (-99, -12.2), .42)]),
    'spas': dict(knee=66, slope=.32, gain=.85), 'mp7': dict(knee=42, slope=.3), 'sv98': dict(knee=70, slope=.32, gain=.72), 'pkp': dict(knee=66, slope=.3),
    'svd': dict(knee=66, slope=.3), 'scarl': dict(knee=70, slope=.3), 'mg42': dict(knee=60, slope=.3), 'deagle': dict(knee=135, slope=.45, a=.5),
}

def clean(im, c, masks=()):
    c = {**D, **c}; bgr = im[..., :3].astype(np.float32)
    for m, k in masks:                                              # серая деталь: рисунок остаётся, цвет и белизна — нет
        g = bgr @ np.float32([.114, .587, .299]); m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1)[..., None]; bgr = bgr * (1 - m) + (g[..., None] * k) * m
    L = bgr @ np.float32([.114, .587, .299]); mx = bgr.max(2); sat = (mx - bgr.min(2)) / (mx + 12)
    n = np.clip((c['sat'] - cv2.GaussianBlur(sat, (0, 0), 1.0)) / (c['sat'] * .35), 0, 1)              # 1 — серое/белое, 0 — цвет
    k = max(3, int(round(c['k'] * im.shape[1]))) | 1; ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    base = cv2.GaussianBlur(cv2.morphologyEx(cv2.GaussianBlur(L, (0, 0), .8), cv2.MORPH_OPEN, ker), (0, 0), k * .25)
    top = np.maximum(0, L - base - c['t0']); L1 = L - top * (1 - c['a']) * n
    L1 = L1 * (c['gain'] * n + 1 - n); q = L1 > c['knee']; L2 = np.where(q, c['knee'] + (L1 - c['knee']) * (c['slope'] * n + 1 - n), L1)
    out = im.copy(); out[..., :3] = np.clip(bgr * (L2 / np.maximum(L, 1e-3))[..., None], 0, 255).round().astype(np.uint8); return out

def used(pack, gid, wh, box=None):
    """какие точки атласа видны на пушке (без полей вокруг развёртки)"""
    g = json.load(open(os.path.join(pack, 'assets/zone/geo_models/gun', gid + '_geo.json')))['minecraft:geometry'][0]; W, H = wh; m = np.zeros((H, W), np.uint8)
    for b in g['bones']:
        p = b.get('poly_mesh')
        if not p: continue
        U = np.array(p['uvs'], float) * [W, -H] + [0, H]
        P = np.array(p['positions'], float)
        for q in p['polys']:
            if box is not None:
                v = P[[k[0] for k in q]]
                if any(v[:, i].min() < lo or v[:, i].max() > hi for i, (lo, hi) in enumerate(box)): continue
            cv2.fillConvexPoly(m, np.round(U[[k[2] for k in q]]).astype(np.int32), 1)
    return m > 0

if __name__ == '__main__':
    pack = sys.argv[1]
    for g in (sys.argv[2].split(',') if len(sys.argv) > 2 else CFG):
        p = os.path.join(pack, 'assets/zone/textures/gun/uv', g + '.png'); a = cv2.imread(p, cv2.IMREAD_UNCHANGED); c = CFG.get(g, {}); b = clean(a, c, [(used(pack, g, a.shape[1::-1], x[:3]), x[3]) for x in c.get('parts', [])]); m = used(pack, g, a.shape[1::-1])
        d = np.abs(a[..., :3].astype(int) - b[..., :3]).max(2); La, Lb = a[..., :3].mean(2)[m], b[..., :3].mean(2)[m]
        print('%-7s изменено на пушке %4.1f%%, ярче 150: %.1f%% → %.1f%%, средняя яркость %.0f → %.0f' % (g, 100 * (d[m] > 12).mean(), 100 * (La > 150).mean(), 100 * (Lb > 150).mean(), La.mean(), Lb.mean()), flush=True); cv2.imwrite(p, b)
