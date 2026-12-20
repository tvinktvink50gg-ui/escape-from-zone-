"""Готовая модель оружия из glTF (например, со Sketchfab под CC BY) → кости TACZ + общий атлас текстур.
Детали glTF раскладываются по костям анимации (магазин, затвор, приклад…), рельеф из карт нормалей запекается в цвет."""
import os, numpy as np, cv2, gltfload

TEXFIX = {}

TEXMAP = {}      # (папка textures, материал, вид) → файл: по самому glTF (материалы могут делить одну картинку)

def load_texmap(path):
    import json
    try: g = json.load(open(path))
    except Exception: return
    td = os.path.join(os.path.dirname(path), 'textures')
    for m in g.get('materials', []):
        pbr = m.get('pbrMetallicRoughness', {}); sg = m.get('extensions', {}).get('KHR_materials_pbrSpecularGlossiness', {})
        for kind, ref in (('baseColor', pbr.get('baseColorTexture') or sg.get('diffuseTexture')), ('normal', m.get('normalTexture')),
                          ('metallicRoughness', pbr.get('metallicRoughnessTexture'))):
            if not ref: continue
            try: uri = g['images'][g['textures'][ref['index']]['source']]['uri']
            except Exception: continue
            f = os.path.join(os.path.dirname(path), uri)
            if os.path.exists(f): TEXMAP[(td, m.get('name'), kind)] = f

WORN = {}        # настройки перекраса текущей пушки: {'on': bool, 'metal_dark': 0..1, 'bbox': (lo, hi)}

def _noise(s, cell, seed):
    """гладкий шум s×s (0..1): случайная сетка cell×cell, растянутая кубически"""
    r = np.random.RandomState(seed).rand(cell + 3, cell + 3).astype(np.float32)
    big = cv2.resize(r, (s * (cell + 3) // cell, s * (cell + 3) // cell), interpolation=cv2.INTER_CUBIC)
    return big[s // cell:s // cell + s, s // cell:s // cell + s]

def _fbm(s, seed, cells=(4, 9, 21, 48), w=(0.5, 0.27, 0.15, 0.08)):
    out = sum(_noise(s, c, seed * 7 + k) * wk for k, (c, wk) in enumerate(zip(cells, w)))
    return (out - out.min()) / (out.max() - out.min() + 1e-6)

def worn_tile(bgr, s, seed=0, nrm=None, rough=None):
    """потёртый материал из одного цвета (BGR): пятна, царапины до металла, сколы, грязь — как у «Вала».
    nrm/rough — карты модели в той же раскладке (если есть): рельеф и затёртость по шероховатости"""
    base = np.array(bgr, np.float32); lum = base.mean()
    metalish = lum < 70                                  # тёмное — воронёный металл/краска; светлое — полимер/дерево не трогаем сильно
    col = np.broadcast_to(base, (s, s, 3)).astype(np.float32).copy()
    n1 = _fbm(s, seed + 1) - 0.5; n2 = _fbm(s, seed + 2, (24, 60, 130, 250)) - 0.5
    var = max(6.0, lum * 0.18)
    col += (n1 * var * 2.2 + n2 * var * 0.9)[..., None]
    gr_ = cv2.GaussianBlur(np.random.RandomState(seed + 9).randn(s, s).astype(np.float32), (0, 0), 0.8)
    col += (gr_ * (2.5 + lum * 0.04))[..., None]                     # мелкое зерно (литьё/воронение), чтобы вблизи не было «пластилина»
    rng = np.random.RandomState(seed + 5)
    lay = np.zeros((s, s), np.float32)                   # царапины: короткие штрихи пучками
    for _ in range(int(s * 0.5)):
        x, y = rng.randint(0, s, 2); a = rng.choice([rng.uniform(-0.4, 0.4), rng.uniform(1.2, 1.9)]) + rng.normal(0, 0.15)
        L = rng.uniform(0.01, 0.06) * s
        cv2.line(lay, (int(x), int(y)), (int(x + L * np.cos(a)), int(y + L * np.sin(a))), float(rng.uniform(0.3, 1.0)), 1, cv2.LINE_AA)
    lay *= np.clip((_fbm(s, seed + 3) - 0.45) * 4, 0, 1)   # пятнами, а не везде
    metal = base * 0.7 + np.array([62, 62, 66], np.float32) * (0.9 if metalish else 0.5)   # потёртость — серый металл, не белый
    k = lay[..., None] * (0.55 if metalish else 0.3)
    col = col * (1 - k) + metal * k
    chips = np.clip((_fbm(s, seed + 4, (6, 14, 33, 70)) - 0.74) * 9, 0, 1)[..., None] * (0.45 if metalish else 0.15)
    col = col * (1 - chips) + metal * chips
    grime = np.clip((_fbm(s, seed + 6) - 0.5) * 2.2, 0, 1)[..., None]
    col *= 1 - grime * 0.28
    col += (np.array([10, 18, 24], np.float32) * grime * 0.5)        # бурый налёт (BGR)
    if rough is not None:                                            # гладкие места модели — затёрты руками до блеска
        sm = np.clip(1 - rough.astype(np.float32) / 255, 0, 1)[..., None]
        col = col * (1 - sm * 0.15) + metal * sm * 0.15
    if nrm is not None:
        n = nrm.astype(np.float32) / 127.5 - 1
        col *= ((0.62 + 0.38 * np.clip(n[:, :, 0], 0, 1)) * (1 + 0.10 * n[:, :, 1]))[:, :, None] / 0.85
    return np.clip(col, 0, 255).astype(np.uint8)

def _darken_metal(b, mr):
    """текстура с картой металличности: без отражений металл в игре выглядит серым — притемнить и добавить налёт"""
    met = cv2.resize(mr, (b.shape[1], b.shape[0]), interpolation=cv2.INTER_AREA)[:, :, 0].astype(np.float32) / 255   # B = metallic
    k = WORN.get('metal_dark', 0.45)
    b = b.astype(np.float32) * (1 - k * met)[..., None]
    g = _fbm(min(b.shape[:2]), 17)
    g = cv2.resize(g, (b.shape[1], b.shape[0]))
    b *= (1 - np.clip((g - 0.55) * 2, 0, 1) * 0.18)[..., None]
    return np.clip(b, 0, 255).astype(np.uint8)

def find_tex(texdir, m, kinds=('baseColor', 'diffuse')):
    """файл картинки материала: по glTF (load_texmap), иначе <m>_baseColor / _diffuse, .png / .jpeg / .jpg — или None"""
    for k in kinds:
        f = TEXMAP.get((texdir, m, 'baseColor' if k == 'diffuse' else k))
        if f: return f
    for k in kinds:
        for ext in ('.png', '.jpeg', '.jpg'):
            f = os.path.join(texdir, m + '_' + k + ext)
            if os.path.exists(f): return f
    return None      # материал → функция(картинка) → картинка: правка текстуры при сборке (стереть наклейки и т. п.)

def atlas(texdir, layout, W, H, factors=None):
    """layout: {материал: (x, y, размер)} → атлас W×H (BGR); без картинки — заливка цветом материала (baseColorFactor)"""
    AT = np.zeros((H, W, 3), np.uint8)
    for m, (x, y, s) in layout.items():
        f = find_tex(texdir, m); b = cv2.imread(f, cv2.IMREAD_UNCHANGED) if f else None
        if b is not None and b.ndim == 2: b = cv2.cvtColor(b, cv2.COLOR_GRAY2BGR)
        if b is not None and b.shape[2] == 4:                       # прозрачные места (пластик магазина AUG и т. п.): в игре альфы нет —
            a = b[:, :, 3:4].astype(np.float32) / 255               # кладём на тёмный дымчатый пластик, а не на случайный цвет под альфой
            b = (b[:, :, :3] * a + np.array([38, 40, 42], np.float32) * (1 - a)).astype(np.uint8)
        if b is not None and m in TEXFIX: b = TEXFIX[m](b)
        if b is None:
            f = WORN.get('colors', {}).get(m) or (factors or {}).get(m, [0.3, 0.3, 0.3, 1])
            c = [int(255 * (v ** (1 / 2.2))) for v in f[:3]]
            if WORN.get('on'):
                c = [int(v * (1 - WORN.get('metal_dark', 0.45) * WORN.get('metal', {}).get(m, 0))) for v in c]   # металл без отражений темнее                                    # перекрас: не заливка, а потёртый материал этого цвета
                fn = find_tex(texdir, m, ('normal',)); fr = find_tex(texdir, m, ('metallicRoughness',))
                nrm = cv2.resize(cv2.imread(fn), (s, s), interpolation=cv2.INTER_AREA) if fn else None
                rg = cv2.resize(cv2.imread(fr), (s, s), interpolation=cv2.INTER_AREA)[:, :, 1] if fr else None
                AT[y:y + s, x:x + s] = worn_tile((c[2], c[1], c[0]), s, __import__('zlib').crc32(m.encode()) % 1000, nrm, rg); continue
            AT[y:y + s, x:x + s] = (c[2], c[1], c[0]); continue
        if WORN.get('on') and b is not None and b[:, :, :3].std() < 4:      # картинка-заливка одного цвета — тоже потёртый материал
            b = worn_tile(tuple(float(v) for v in b[:, :, :3].reshape(-1, 3).mean(0)), s, __import__('zlib').crc32(m.encode()) % 1000)
        if WORN.get('on') and WORN.get('metal_dark'):
            fr = find_tex(texdir, m, ('metallicRoughness',))
            if fr is not None: b = _darken_metal(b, cv2.imread(fr))
        if factors and m in factors and any(v < 0.999 for v in factors[m][:3]):
            b = (b.astype(np.float32) * np.array(factors[m][2::-1], np.float32)).clip(0, 255).astype(np.uint8)
        b = cv2.resize(b, (s, s), interpolation=cv2.INTER_AREA).astype(np.float32)
        fn = find_tex(texdir, m, ('normal',)); n = cv2.imread(fn) if fn else None
        if n is not None:
            n = cv2.resize(n, (s, s), interpolation=cv2.INTER_AREA).astype(np.float32) / 127.5 - 1
            b *= ((0.62 + 0.38 * np.clip(n[:, :, 0], 0, 1)) * (1 + 0.10 * n[:, :, 1]))[:, :, None]
        if WORN.get('on') and b.mean() < 28: b = b * 1.7 + 10              # почти чёрная картинка: в игре — чёрное пятно; до тёмно-серого
        if WORN.get('on'):                                            # ровные места картинки (заливка) — потёртости поверх
            gr = cv2.cvtColor(np.clip(b, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
            sd = np.sqrt(np.maximum(cv2.blur(gr * gr, (31, 31)) - cv2.blur(gr, (31, 31)) ** 2, 0))
            flat = np.clip((2.5 - sd) / 2.0, 0, 1)
            if flat.mean() > 0.05:
                lum = max(float(gr.mean()), 1.0); w = worn_tile((lum, lum, lum), s, __import__('zlib').crc32(m.encode()) % 997).astype(np.float32)
                b = b + (w - lum) * flat[..., None]
        AT[y:y + s, x:x + s] = np.clip(b, 0, 255).astype(np.uint8)
    return AT

def build(path, bone_of, xf, layout, W, H, skip=()):
    """bone_of(имя детали) → кость или None; xf(P) → координаты модели TACZ (и для нормалей — xf.R).
    Возвращает ({кость: [(P, N, UV, I)]}, атлас)"""
    g, parts = gltfload.load(path)
    out = {}
    for p in parts:
        b = bone_of(p['name'])
        if not b or p['mat'] in skip: continue
        x, y, s = layout[p['mat']]
        U = np.clip(p['UV'], 0, 1).copy(); U[:, 0] = (x + U[:, 0] * s) / W; U[:, 1] = (y + U[:, 1] * s) / H
        P = xf(p['P']); N = p['N'] @ xf.R.T
        out.setdefault(b, []).append((P, N, U, p['I']))
    return out, atlas(os.path.join(os.path.dirname(path), 'textures'), layout, W, H)

def poly_mesh(chunks):
    """[(P, N, UV, I)] → словарь poly_mesh (треугольник = четырёхугольник с повтором вершины), v снизу вверх"""
    P = np.vstack([c[0] for c in chunks]); N = np.vstack([c[1] for c in chunks]); U = np.vstack([c[2] for c in chunks])
    off = np.cumsum([0] + [len(c[0]) for c in chunks[:-1]])
    I = np.vstack([c[3] + o for c, o in zip(chunks, off)])
    U = U.copy(); U[:, 1] = 1 - U[:, 1]
    P = P * [-1, 1, 1]; N = N * [-1, 1, 1]; I = I[:, ::-1]      # TACZ рисует модель зеркально по x: правый бок (+x у нас) должен стать правым в игре
    # TACZ рисует оружие с отсечением задних граней (entityCutout), а модели сделаны двусторонними: тонкие пластины,
    # открытые торцы и грани с обратным обходом иначе просвечивают. Добавляем каждой грани обратную сторону.
    n0 = len(P); P = np.vstack([P, P]); N = np.vstack([N, -N]); U = np.vstack([U, U]); I = np.vstack([I, I[:, ::-1] + n0])
    def uniq(A, nd):
        r = np.round(A, nd); _, first, inv = np.unique(r, axis=0, return_index=True, return_inverse=True)
        return r[first].tolist(), inv.ravel()
    # нормаль каждого угла — в ту же сторону, что и грань по обходу: иначе вывернутые в модели нормали дают чёрные «тени»
    g = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); Nc = N[I]
    Nc = Nc * np.where(np.einsum('tkj,tj->tk', Nc, g) < 0, -1.0, 1.0)[:, :, None]
    pos, ip = uniq(P, 4); nor, inc = uniq(Nc.reshape(-1, 3), 3); uvs, iu = uniq(U, 5); inc = inc.reshape(-1, 3)
    polys = [[[int(ip[a]), int(n[0]), int(iu[a])], [int(ip[b]), int(n[1]), int(iu[b])], [int(ip[c]), int(n[2]), int(iu[c])], [int(ip[c]), int(n[2]), int(iu[c])]] for (a, b, c), n in zip(I, inc)]
    return {'normalized_uvs': True, 'positions': pos, 'normals': nor, 'uvs': uvs, 'polys': polys}

def components(P, I):
    """связные куски сетки (по общим вершинам и совпадающим позициям) → список массивов индексов треугольников"""
    key = np.round(P, 5); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    par = np.arange(inv.max() + 1)
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, c in inv[I]:
        ra, rb, rc = find(a), find(b), find(c)
        par[rb] = ra; par[find(rc)] = ra
    roots = np.array([find(v) for v in inv[I[:, 0]]])
    return [np.nonzero(roots == r)[0] for r in np.unique(roots)]


def build_comps(path, bone_of_comp, xf, layout, W, H, skip=(), cut=None, uvfix=None):
    """как build, но кость выбирается по номеру связного куска (порядок — части glTF, внутри — components())"""
    load_texmap(path)
    g, parts = gltfload.load(path)
    if WORN.get('on'): A_ = np.vstack([p_['P'] for p_ in parts]); WORN['bbox'] = (A_.min(0), A_.max(0))
    out = {}; k = 0; info = []
    for p in parts:
        for tris in components(p['P'], p['I']):
            b = bone_of_comp(k); k += 1
            if not b or p['mat'] in skip: continue
            if cut and (k - 1) in cut:                      # срезать часть куска (планка, слитая с цевьём): условие на треугольники в координатах glTF
                tris = tris[cut[k - 1](p['P'][p['I'][tris]].mean(1))]
                if not len(tris): continue
            x, y, s = layout[p['mat']]
            vid = np.unique(p['I'][tris]); remap = -np.ones(len(p['P']), int); remap[vid] = np.arange(len(vid))
            U = p['UV'][vid].astype(float).copy()
            td_ = os.path.join(os.path.dirname(path), 'textures'); Ii = remap[p['I'][tris]]; Pv, Nv = p['P'][vid], p['N'][vid]
            _g = np.cross(Pv[Ii[:, 1]] - Pv[Ii[:, 0]], Pv[Ii[:, 2]] - Pv[Ii[:, 0]])          # нормали вывернуты внутрь (в модели) — кусок тёмный, как в тени
            if ((_g * Nv[Ii].mean(1)).sum(1) < 0).mean() > 0.6: Nv = -Nv
            if not find_tex(td_, p['mat']):
                if WORN.get('on') and (find_tex(td_, p['mat'], ('normal',)) or find_tex(td_, p['mat'], ('metallicRoughness',))):
                    pass                                    # карты рельефа есть — своя развёртка модели
                elif WORN.get('on'):                        # трипланарная развёртка по габаритам пушки (вершины у граней — свои)
                    lo_, hi_ = WORN['bbox']; Q = (Pv - lo_) / (hi_ - lo_).max()
                    Tn = np.cross(Pv[Ii[:, 1]] - Pv[Ii[:, 0]], Pv[Ii[:, 2]] - Pv[Ii[:, 0]]); ax = np.abs(Tn).argmax(1)
                    pick = {0: (2, 1), 1: (0, 2), 2: (0, 1)}
                    fi = Ii.reshape(-1); Pv, Nv = Pv[fi], Nv[fi]; Qf = Q[fi]; axf = np.repeat(ax, 3)
                    U = np.zeros((len(fi), 2))
                    for a_, (i0, i1) in pick.items():
                        mk_ = axf == a_; U[mk_] = np.c_[Qf[mk_, i0], Qf[mk_, i1]] * 0.96 + 0.02
                    U = np.clip(U, 0.005, 0.995); Ii = np.arange(len(fi)).reshape(-1, 3)
                else:
                    U[:] = 0.5                              # материал без картинки — сплошной цвет: середина клетки, а не стык с соседями
            if (U.min() < -0.001 or U.max() > 1.001) and len(U) == len(Pv):   # повтор текстуры (u > 1): в атласе повтора нет —
                fi = Ii.reshape(-1); Ut = U[fi].reshape(-1, 3, 2)             # каждый треугольник сдвигаем на целое число в [0, 1]
                Ut -= np.floor(Ut.min(1, keepdims=True) + 1e-4)
                U = np.clip(Ut.reshape(-1, 2), 0.002, 0.998); Pv, Nv = Pv[fi], Nv[fi]; Ii = np.arange(len(fi)).reshape(-1, 3)
            if uvfix and (k - 1) in uvfix: U = np.tile(np.array(uvfix[k - 1], float), (len(U), 1))   # кусок с чёрной развёрткой — цветом соседнего
            U = np.clip(U, 0, 1); U[:, 0] = (x + U[:, 0] * s) / W; U[:, 1] = (y + U[:, 1] * s) / H
            out.setdefault(b, []).append((xf(Pv), Nv @ xf.R.T, U, Ii))
    fac = {m['name']: m.get('pbrMetallicRoughness', {}).get('baseColorFactor', [1, 1, 1, 1]) for m in g['materials']}
    WORN['metal'] = {m['name']: m.get('pbrMetallicRoughness', {}).get('metallicFactor', 1.0) for m in g['materials']}
    return out, atlas(os.path.join(os.path.dirname(path), 'textures'), layout, W, H, fac)

def comp_boxes(path):
    """рамки и центры связных кусков в координатах glTF (для привязки)"""
    g, parts = gltfload.load(path); res = []
    for p in parts:
        for tris in components(p['P'], p['I']):
            V = p['P'][np.unique(p['I'][tris])]; res.append((V.min(0), V.max(0)))
    return res
