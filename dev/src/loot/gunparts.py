"""Части оружия из моделей пака: python3 gunparts.py <распакованный Zone-Guns> [ид,ид]
Модель пушки разбирается на связные куски: ствол с цевьём (всё, что впереди магазина), приклад, коробка (остальное); пистолет — рамка и затвор.
→ res/assets/stalloot/textures/item/gunpart/<ид>_<часть>.png, модели с переключателем и res/stalloot_guns.json (что бывает и как называется)."""
import sys, os, re, json; D = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [D + '/../guns/tools', D + '/../guns']
import numpy as np, cv2, packview as pv
P = sys.argv[1]; O = D + '/res/assets/stalloot/'; A = P + '/assets/zone/'; KIND = dict(receiver=('Ствольная коробка', 2, 2), barrel=('Ствол с цевьём', 3, 1), stock=('Приклад', 2, 1), frame=('Рамка', 1, 1), slide=('Затвор', 1, 1))
def tris(g):
    geo = json.load(open(A + f'geo_models/gun/{g}_geo.json'))['minecraft:geometry'][0]; out = []
    for b in geo['bones']:
        pm = b.get('poly_mesh'); n = b['name']
        if not pm or pv.extra(b) or n.endswith('_illuminated') or n.startswith(('lefthand', 'righthand')) or n == 'bullet': continue
        X = np.array(pm['positions'], float); N = np.array(pm['normals'], float); U = np.array(pm['uvs'], float)
        if not pm.get('normalized_uvs', True): U = U / [geo['description']['texture_width'], geo['description']['texture_height']]
        _, w = np.unique((X * 200).round().astype(int), axis=0, return_inverse=True); w = w.ravel(); par = np.arange(w.max() + 1)
        def f(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        Q = [np.array(q) for q in pm['polys']]
        for q in Q:
            a = f(w[q[0, 0]])
            for k in q[1:, 0]: par[f(w[k])] = a
        C = {}
        for q in Q:
            c = f(w[q[0, 0]])
            for t in ((0, 1, 2), (0, 2, 3)): C.setdefault(c, []).append([np.r_[X[q[i, 0]], U[q[i, 2]], N[q[i, 1]]] for i in t])
        for t in C.values(): t = np.array(t, np.float32).reshape(-1, 8); t[:, 4] = 1 - t[:, 4]; out.append((n, t))
    return out
def split(g, typ):
    C = tris(g); Z = np.concatenate([t[:, 2] for _, t in C]); lo, hi = Z.min(), Z.max(); L = hi - lo; mag = [t for n, t in C if n == 'mag_standard']
    if typ == 'pistol':
        bolt = [t for n, t in C if n in ('bolt', 'cover')]; rest = [t for n, t in C if n not in ('bolt', 'cover', 'mag_standard')]
        return dict(frame=rest, slide=bolt) if bolt and rest else {}
    front = np.concatenate(mag)[:, 2].min() if mag else lo + L * .5; front = np.clip(front, lo + L * .28, lo + L * .60); R = dict(barrel=[], stock=[], receiver=[]); back = lo + L * .74
    for n, t in C:
        a, b = t[:, 2].min(), t[:, 2].max(); m = (a + b) / 2
        if n == 'mag_standard': continue
        if n.startswith('stock') or a > back: R['stock'].append(t)
        elif n in ('barrel', 'handguard_default') or b < front + L * .06 or m < front - L * .04 and b < front + L * .20: R['barrel'].append(t)
        else:                                                                      # длинный цельный кусок режем по плоскости: перед — ствол, зад — приклад
            c = t.reshape(-1, 3, 8)[:, :, 2].mean(1); fr = c < front - L * .02; bk = (c > back) & (typ != 'x')
            for k, s in (('barrel', fr), ('stock', bk & ~fr), ('receiver', ~fr & ~bk)):
                q = t.reshape(-1, 3, 8)[s].reshape(-1, 8)
                if len(q): R[k].append(q)
    if g in ('groza',): R['barrel'], R['receiver'] = R['receiver'], R['barrel']
    if g == 'spas': R['barrel'] += R['receiver']; R['receiver'] = []
    n = sum(len(t) for k in R for t in R[k]); return {k: v for k, v in R.items() if sum(len(t) for t in v) > n * .02}
def icon(T, tex, w, h, px):
    X = np.vstack(T).astype(np.float32); lo, hi = X[:, :3].min(0), X[:, :3].max(0); c = (lo + hi) / 2; L = max((hi - lo).max(), 2); d = np.array([1, .16, .20]); d /= np.linalg.norm(d)
    im = pv.render(X, tex, c + d * L * 3.2, c, 22, 1024, 768, cull=-1); a = (~(im >= 250).all(2)).astype(np.uint8) * 255; nc, lab, st, _ = cv2.connectedComponentsWithStats(a); a[np.isin(lab, [i for i in range(1, nc) if st[i, 4] < .03 * (a > 0).sum()])] = 0; im[a == 0] = 255; ys, xs = np.where(a > 0); im, a = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1], a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    W, H = w * px, h * px; k = min((W - 6) / im.shape[1], (H - 6) / im.shape[0]); s = (max(1, int(im.shape[1] * k)), max(1, int(im.shape[0] * k))); m = cv2.resize(a.astype(np.float32) / 255, s, interpolation=cv2.INTER_AREA)
    rgb = cv2.resize(im.astype(np.float32) * (a[..., None] > 0), s, interpolation=cv2.INTER_AREA) / np.maximum(m, 1e-3)[..., None]; S = max(W, H); out = np.zeros((S, S, 4), np.float32); y, x = (S - s[1]) // 2, (S - s[0]) // 2
    out[y:y + s[1], x:x + s[0], :3] = np.clip((rgb - 50) * 1.75 + 74, 0, 255); out[y:y + s[1], x:x + s[0], 3] = np.where(m > .45, 255, 0); return out.astype(np.uint8)
if __name__ == '__main__':
    lang = json.load(open(A + 'lang/ru_ru.json')); os.makedirs(O + 'textures/item/gunpart', exist_ok=True); G = {}; S = open(D + '/../inv/src/ru/stalker/stalinv/Sizes.java').read(); ids = [k for q in re.findall(r'"(\dx\d [a-z0-9_ ]+)"', S.split('String[] g = {')[1].split('};')[0]) for k in q.split()[1:]]
    only = sys.argv[2].split(',') if len(sys.argv) > 2 else ids; sheet = []
    for g in ids:
        typ = json.load(open(P + f'/data/zone/index/guns/{g}.json'))['type']; T = split(g, typ); tex = cv2.imread(A + f'textures/gun/uv/{g}.png', cv2.IMREAD_UNCHANGED); G[g] = dict(name=re.sub(r'\s+', ' ', lang.get(f'zone.gun.{g}.name', g)), type=typ, parts=list(T))
        if g not in only: continue
        row = []
        for k, t in T.items(): _, w, h = KIND[k]; im = icon(t, tex, w, h, {3: 40, 2: 48}.get(w, 64)); cv2.imwrite(O + f'textures/item/gunpart/{g}_{k}.png', im); row.append((k, im))
        sheet.append((g, row)); print(g, typ, {k: sum(len(q) for q in v) // 3 for k, v in T.items()}, flush=True)
    json.dump(G, open(D + '/res/stalloot_guns.json', 'w'), ensure_ascii=False, indent=0)
    n = 0
    for k, (nm, w, h) in KIND.items():                                             # модель части — обычная картинка с толщиной; какая пушка — переключатель
        ov = [];
        for i, g in enumerate(ids):
            if k not in G[g]['parts']: continue
            m = f'gunpart/{g}_{k}'; json.dump(dict(parent='minecraft:item/generated', textures=dict(layer0=f'stalloot:item/{m}')), open((os.makedirs(O + 'models/item/gunpart', exist_ok=True) or O + f'models/item/{m}.json'), 'w')); ov.append(dict(predicate={'stalloot:gun': round((i + 1) / 100, 2)}, model=f'stalloot:item/{m}')); n += 1
        json.dump(dict(parent='minecraft:item/generated', textures=dict(layer0=ov and f"stalloot:item/gunpart/{[g for g in ids if k in G[g]['parts']][0]}_{k}"), overrides=ov), open(O + f'models/item/gun_{k}.json', 'w'))
    print('частей', n); rows = []
    for g, r in sheet:
        c = np.full((100, 330, 3), 60, np.uint8); x = 4; cv2.putText(c, g, (4, 12), 0, .4, (255, 255, 255), 1)
        for k, im in r: H, W = im.shape[:2]; a = im[..., 3:] / 255; y = 50 - H // 2 + 2; q = c[max(0, y):y + H, x:x + W]; s = im[max(0, -y):][:q.shape[0]]; q[:] = q * (1 - s[..., 3:] / 255) + s[..., :3] * (s[..., 3:] / 255); x += W + 6
        rows.append(c)
    while len(rows) % 5: rows.append(rows[0] * 0)
    cv2.imwrite('/tmp/gunparts.jpg', np.vstack([np.hstack(rows[i:i + 5]) for i in range(0, len(rows), 5)]))
