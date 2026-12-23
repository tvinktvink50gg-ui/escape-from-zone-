"""Одна пушка из ref/ в уже собранный пак (остальные исходники не нужны): python3 onegun.py <пак> <ид>[,ид]
Настройки — ONE ниже (как READY в zone_guns.py). Для старой пушки меняются только модель, атлас, иконки и базовые анимации (данные стрельбы остаются);
дальше — перенести перезарядки (port_*.py). Текстуры перед укладкой печёт pbr_bake: рельеф, затенение и металл с карт модели уходят в цвет."""
import sys, os, json, re, shutil, types, cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import gltf_gun, gltfload
src = open(os.path.join(HERE, 'zone_guns.py'), encoding='utf-8').read(); cut = src.index('\nGUNS = {')
Z = types.ModuleType('zg'); Z.__file__ = os.path.join(HERE, 'zone_guns.py'); exec(compile(src[:cut], 'zone_guns.py', 'exec'), Z.__dict__)

# ---------------------------------------------------------------- запекание PBR в цвет
def erase(a, boxes):
    """стереть наклейку: прямоугольник (доли атласа) — цветом вокруг, с зерном"""
    a = a.copy(); h, w = a.shape[:2]
    for x0, y0, x1, y1, *smp in boxes:
        X0, Y0, X1, Y1 = int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h); m = int(.004 * w); ring = np.vstack([a[Y1:Y1 + m, X0:X1].reshape(-1, a.shape[2]), a[Y0:Y1, X1:X1 + m].reshape(-1, a.shape[2])]).astype(np.float32); c = np.median(ring, 0) if not smp else np.median(a[int(smp[1] * h):int(smp[3] * h), int(smp[0] * w):int(smp[2] * w)].reshape(-1, a.shape[2]).astype(np.float32), 0); n = cv2.GaussianBlur(np.random.default_rng(3).standard_normal((Y1 - Y0, X1 - X0)).astype(np.float32), (0, 0), w / 700) * 14; a[Y0:Y1, X0:X1] = np.clip(c + n[..., None], 0, 255).astype(a.dtype)
    return a

def pbr_bake(base, mr, nrm, s, metal=62, sat=1.0, warm=None, gain=1.0, ao=1.0, edge=.55):
    """metal — средняя яркость голого металла после запекания (в игре отражений нет, поэтому светлый металл выглядел бы белым)"""
    R = lambda a: cv2.resize(a, (s, s), interpolation=cv2.INTER_AREA).astype(np.float32); b = R(base[..., :3]); L = b @ np.float32([.114, .587, .299])
    if base.shape[2] == 4: a = R(base[..., 3]) / 255; b = b * a[..., None] + 38 * (1 - a[..., None])
    A = np.ones((s, s), np.float32); M = np.zeros((s, s), np.float32); Rg = np.full((s, s), .6, np.float32)
    if mr is not None: m = R(mr[..., :3]); M = m[..., 0] / 255; Rg = m[..., 1] / 255; r = m[..., 2] / 255; A = r if (r.std() > .02 and r.mean() > .35) else A      # R — затенение, если автор его положил
    if M.max() > .3:                                                     # металл: сжать к metal, блеск (низкая шероховатость) — чуть светлее
        w = np.clip(M * 1.3 - .15, 0, 1); q = w > .5; med = float(np.median(L[q])) if q.any() else 100.; k = metal / max(med, 8.); k = min(k, 2.2)
        T = metal * (np.maximum(L, 1) / max(med, 8.)) ** .75; T *= 1 + .30 * np.clip(np.median(Rg[q]) - Rg, -.5, .5) if q.any() else 1; T = np.where(T > metal * 1.6, metal * 1.6 + (T - metal * 1.6) * .35, T)
        b = b * (1 - w[..., None]) + b * (T / np.maximum(L, 1))[..., None] * w[..., None]
    sh = np.clip(.25 + .75 * A, 0, 1) ** ao
    if nrm is not None:
        n = R(nrm[..., :3]) / 127.5 - 1; nx, ny = n[..., 2], n[..., 1]; c = np.zeros((s, s), np.float32)
        for sg, wt in ((1.0, .6), (3.0, .4)):                              # кривизна из нормалей: рёбра светлее, щели темнее
            gx = cv2.Sobel(cv2.GaussianBlur(nx, (0, 0), sg), cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(cv2.GaussianBlur(ny, (0, 0), sg), cv2.CV_32F, 0, 1, ksize=3) / 8; c += wt * sg * (gx - gy)
        sh = sh * (1 + edge * np.clip(c * 1.6, -.9, .55)) * (1 - .22 * np.clip(np.hypot(nx, ny), 0, 1)) * (1 + .10 * ny)
    b = b * sh[..., None] * gain; L = b @ np.float32([.114, .587, .299])
    if sat != 1 or warm:
        S = (b.max(2) - b.min(2)) / (b.max(2) + 8); w = np.clip((S - .32) * 7, 0, 1)[..., None] if warm else 0; g_ = L[..., None] + (b - L[..., None]) * sat; b = g_ * (1 - w) + b * (warm or 1) * w      # warm — дерево и бакелит: цвет остаётся, яркость ниже
    return np.clip(b, 0, 255).astype(np.uint8)
_ltm = gltf_gun.load_texmap; CUR = {}
def load_texmap(path):
    _ltm(path); td = os.path.join(os.path.dirname(path), 'textures'); od = os.path.join(os.path.dirname(path), 'baked'); os.makedirs(od, exist_ok=True)
    for (d, m, k) in list(gltf_gun.TEXMAP):
        if d != td or k != 'baseColor' or od in gltf_gun.TEXMAP[(d, m, k)]: continue
        rd = lambda q: (cv2.imread(gltf_gun.TEXMAP[(d, m, q)], cv2.IMREAD_UNCHANGED if q == 'baseColor' else cv2.IMREAD_COLOR) if (d, m, q) in gltf_gun.TEXMAP else None)
        f = os.path.join(od, m + '_baseColor.png'); b = rd('baseColor'); b = cv2.cvtColor(b, cv2.COLOR_GRAY2BGR) if b.ndim == 2 else b; b = (b / 257).astype(np.uint8) if b.dtype == np.uint16 else b
        kw = dict(CUR.get('bake', {})); kw.update(kw.pop('mats', {}).get(m, {})); er = kw.pop('erase', None); F_ = (lambda a: None if a is None else erase(a, er)) if er else (lambda a: a); cv2.imwrite(f, pbr_bake(F_(b), F_(rd('metallicRoughness')), F_(rd('normal')), min(2048, b.shape[0]), **kw)); gltf_gun.TEXMAP[(d, m, 'baseColor')] = f
        for q in ('normal', 'metallicRoughness'): gltf_gun.TEXMAP.pop((d, m, q), None)
gltf_gun.load_texmap = load_texmap
_ft = gltf_gun.find_tex
def find_tex(td, m, kinds=('baseColor', 'diffuse')): return None if (kinds[0] in ('normal', 'metallicRoughness') and CUR) else _ft(td, m, kinds)
gltf_gun.find_tex = find_tex

_ld = gltfload.load; LEV = {}
def load(path):
    g, parts = _ld(path); c = LEV.get(os.path.abspath(path)); k = 0
    if not c: return g, parts
    C = [(p, np.unique(p['I'][t])) for p in parts for t in gltf_gun.components(p['P'], p['I'])]
    if c.get('lev') is not None:                                          # выровнять по стволу
        f = 'xyz'.index(c['fwd'][1]); u = 'xyz'.index(c['up'][1])
        if isinstance(c['lev'], tuple):                                    # по прицельной линии: (кусок мушки, кусок кольца целика, центр кольца ниже верха, px)
            a_, b_, dn = c['lev']; tp = lambda k: C[k][0]['P'][C[k][1]][np.argmax(C[k][0]['P'][C[k][1]][:, u])]; d = tp(a_) - tp(b_); d[u] += dn / 1500 * np.ptp(np.vstack([p['P'] for p in parts])[:, f])
        else: p, v = C[c['lev']]; Q = p['P'][v]; d = np.linalg.svd(Q - Q.mean(0), full_matrices=False)[2][0]
        d = d * np.sign(d[f]); th = np.arctan2(d[u], d[f]); co, si = np.cos(-th), np.sin(-th); M = np.eye(3); M[f, f] = co; M[f, u] = -si; M[u, f] = si; M[u, u] = co
        for p in parts: p['P'] = p['P'] @ M.T; p['N'] = p['N'] @ M.T
    A = np.vstack([p['P'] for p in parts]); fi, ui = 'xyz'.index(c['fwd'][1]), 'xyz'.index(c['up'][1]); S = 1500 / np.ptp(A[:, fi]); mv = list(c.get('move', []))
    for ids, (dx, dy) in c.get('move_px', []): d = np.zeros(3); d[fi] = dx / S; d[ui] = dy / S; mv.append((ids, d))      # сдвиг в точках вида сбоку
    for ids, dv in mv:
        for i in ids: p, v = C[i]; p['P'] = p['P'].copy() if not p.get('own') else p['P']; p['own'] = 1; p['P'][v] += np.array(dv)
    return g, parts
gltfload.load = load

CC = lambda t, a, u: f'«{t}» — {a}, CC BY 4.0 (sketchfab.com/3d-models/{u})'
B = dict(anim='tacz:ak74m', center=True, auto_sy=True)
exec(open(os.path.join(HERE, 'onegun_cfg.py'), encoding='utf-8').read())

def make(gid):
    c = dict(ONE[gid]); CUR.clear(); CUR.update(bake=c.pop('bake', {})); new = c.pop('spec', None); kind = c.pop('gkind', 'rifle')
    path = os.path.abspath(os.path.join(Z.REF, c['dir'], 'scene.gltf')); LEV[path] = dict(lev=c.pop('lev', None), move=c.pop('move', []), move_px=c.pop('move_px', []), fwd=c['fwd'], up=c['up']); G = Z._ready_gun(c); G.credit = c['credit']; f = c.pop('post_fn', None)
    if f: f(G)
    sp = Z.Spec(G, *new) if isinstance(new, tuple) else Z.Spec(G, **new) if new else Z.Spec(G, gid, '', 30, ['semi'], 600, 5.0, .1, kind=kind); return G, sp, bool(new)

def put(pack, gid):
    G, sp, new = make(gid); T = '/tmp/one'; shutil.rmtree(T, ignore_errors=True); Z.TEST_VERSION = None; Z.write_pack.__globals__['TEST_VERSION'] = None; Z.write_pack(T, {gid: sp}); n = 0
    for r, _, fs in os.walk(T):
        for f in fs:
            p = os.path.relpath(os.path.join(r, f), T); keep = re.search(rf'(^|/){gid}(_|\.)', p)
            if not keep or '/lang/' in p: continue
            if not new and ('/data/' in '/' + p and p.startswith('data')): continue
            if not new and '/display/' in p: continue
            os.makedirs(os.path.dirname(os.path.join(pack, p)), exist_ok=True); shutil.copy(os.path.join(r, f), os.path.join(pack, p)); n += 1
    LD, SD = os.path.join(pack, 'assets/zone/lang'), os.path.join(T, 'assets/zone/lang')
    for f in os.listdir(LD):
        L = json.load(open(os.path.join(LD, f), encoding='utf-8')); S = json.load(open(os.path.join(SD, f), encoding='utf-8')) if os.path.exists(os.path.join(SD, f)) else {}
        if new: L.update({k: v for k, v in S.items() if re.search(rf'\.{gid}\.', k)})
        d = L['zone.pack.desc']; old = OLD_CREDIT.get(gid)
        if old: d = re.sub(r'(; |Модели: )«[^«»]*(?:«[^»]*»[^»]*)?»[^;]*' + re.escape(old) + r'[^;)]*\)', lambda m: 'Модели: ' if m.group(1) == 'Модели: ' else '', d).replace('Модели: ; ', 'Модели: ')
        u = re.search(r'3d-models/([\w-]+)', G.credit).group(1)
        if u not in d: d += '; ' + G.credit
        L['zone.pack.desc'] = d; json.dump(L, open(os.path.join(LD, f), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(gid, 'файлов', n, 'новая' if new else 'замена', 'кости', sorted(G.ext), flush=True); return G

if __name__ == '__main__':
    for g in sys.argv[2].split(','): put(sys.argv[1], g)
