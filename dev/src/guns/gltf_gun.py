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
        for kind, ref in (('baseColor', pbr.get('baseColorTexture') or sg.get('diffuseTexture')), ('normal', m.get('normalTexture'))):
            if not ref: continue
            try: uri = g['images'][g['textures'][ref['index']]['source']]['uri']
            except Exception: continue
            f = os.path.join(os.path.dirname(path), uri)
            if os.path.exists(f): TEXMAP[(td, m.get('name'), kind)] = f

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
        f = find_tex(texdir, m); b = cv2.imread(f) if f else None
        if b is not None and m in TEXFIX: b = TEXFIX[m](b)
        if b is None:
            f = (factors or {}).get(m, [0.3, 0.3, 0.3, 1])
            c = [int(255 * (v ** (1 / 2.2))) for v in f[:3]]
            AT[y:y + s, x:x + s] = (c[2], c[1], c[0]); continue
        if factors and m in factors and any(v < 0.999 for v in factors[m][:3]):
            b = (b.astype(np.float32) * np.array(factors[m][2::-1], np.float32)).clip(0, 255).astype(np.uint8)
        b = cv2.resize(b, (s, s), interpolation=cv2.INTER_AREA).astype(np.float32)
        fn = find_tex(texdir, m, ('normal',)); n = cv2.imread(fn) if fn else None
        if n is not None:
            n = cv2.resize(n, (s, s), interpolation=cv2.INTER_AREA).astype(np.float32) / 127.5 - 1
            b *= ((0.62 + 0.38 * np.clip(n[:, :, 0], 0, 1)) * (1 + 0.10 * n[:, :, 1]))[:, :, None]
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
    pos, ip = uniq(P, 4); nor, inn = uniq(N, 3); uvs, iu = uniq(U, 5)
    polys = [[[int(ip[a]), int(inn[a]), int(iu[a])], [int(ip[b]), int(inn[b]), int(iu[b])], [int(ip[c]), int(inn[c]), int(iu[c])], [int(ip[c]), int(inn[c]), int(iu[c])]] for a, b, c in I]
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


def build_comps(path, bone_of_comp, xf, layout, W, H, skip=()):
    """как build, но кость выбирается по номеру связного куска (порядок — части glTF, внутри — components())"""
    load_texmap(path)
    g, parts = gltfload.load(path)
    out = {}; k = 0; info = []
    for p in parts:
        for tris in components(p['P'], p['I']):
            b = bone_of_comp(k); k += 1
            if not b or p['mat'] in skip: continue
            x, y, s = layout[p['mat']]
            vid = np.unique(p['I'][tris]); remap = -np.ones(len(p['P']), int); remap[vid] = np.arange(len(vid))
            U = np.clip(p['UV'][vid], 0, 1).copy()
            if not find_tex(os.path.join(os.path.dirname(path), 'textures'), p['mat']):
                U[:] = 0.5                                  # материал без картинки — сплошной цвет: середина клетки, а не стык с соседями
            U[:, 0] = (x + U[:, 0] * s) / W; U[:, 1] = (y + U[:, 1] * s) / H
            out.setdefault(b, []).append((xf(p['P'][vid]), p['N'][vid] @ xf.R.T, U, remap[p['I'][tris]]))
    fac = {m['name']: m.get('pbrMetallicRoughness', {}).get('baseColorFactor', [1, 1, 1, 1]) for m in g['materials']}
    return out, atlas(os.path.join(os.path.dirname(path), 'textures'), layout, W, H, fac)

def comp_boxes(path):
    """рамки и центры связных кусков в координатах glTF (для привязки)"""
    g, parts = gltfload.load(path); res = []
    for p in parts:
        for tris in components(p['P'], p['I']):
            V = p['P'][np.unique(p['I'][tris])]; res.append((V.min(0), V.max(0)))
    return res
