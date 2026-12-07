"""Экспорт костюма в .glb для stalzone (GltfSuitsImpl): узлы b0..b5 по костям, материал cloth (+ glow/glass в индексе),
картинки: 0 — цвет, 1 — нормали (плоские), 2 — metallicRoughness. Координаты — как в meshes/*.bin (export2)."""
import io, json, struct, sys, numpy as np
from PIL import Image
import bake

BONES = ['head', 'body', 'right_arm', 'left_arm', 'right_leg', 'left_leg']
PIV = {'head': (0, 0, 0), 'body': (0, 0, 0), 'right_arm': (-5, 2, 0), 'left_arm': (5, 2, 0), 'right_leg': (-1.9, 12, 0), 'left_leg': (1.9, 12, 0)}

def png(arr):
    b = io.BytesIO(); Image.fromarray(arr).save(b, 'PNG'); return b.getvalue()

def export_glb(name, builder, out_glb, out_png=None, preview=None):
    prims = builder.finish()
    tex, dens = bake.bake(prims, builder.pal)
    if out_png: Image.fromarray(tex).save(out_png)
    H, W = tex.shape[:2]
    nrm = np.zeros((H, W, 4), np.uint8); nrm[...] = (128, 128, 255, 255)
    mr = np.zeros((H, W, 4), np.uint8); mr[...] = (0, 235, 0, 255)
    images = [png(tex), png(nrm), png(mr)]
    bin_ = bytearray(); views = []; accessors = []
    def add_view(data, target=None):
        while len(bin_) % 4: bin_.append(0)
        v = {'buffer': 0, 'byteOffset': len(bin_), 'byteLength': len(data)}
        if target: v['target'] = target
        bin_.extend(data); views.append(v); return len(views) - 1
    img_views = [add_view(im) for im in images]
    meshes, nodes = [], []
    for bi, bone in enumerate(BONES):
        P, N, UV, I = [], [], [], []
        base = 0
        px, py, pz = PIV[bone]
        for p in prims:
            if p.bone != bone: continue
            X = (p.V[:, 0] - px) / 16; Y = ((24 - p.V[:, 1]) - py) / 16; Z = (p.V[:, 2] - pz) / 16
            P.append(np.stack([X, Y, Z], 1)); N.append(np.stack([p.N[:, 0], -p.N[:, 1], p.N[:, 2]], 1)); UV.append(p.atlas_uv)
            for q in p.Q:
                a, b, c, d = (int(x) + base for x in q)
                I += [a, b, c, a, c, d]
            base += len(p.V)
        P = np.concatenate(P).astype(np.float32); N = np.concatenate(N).astype(np.float32); UV = np.concatenate(UV).astype(np.float32)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
        I = np.array(I, np.uint32)
        acc = []
        for arr, typ in ((P, 'VEC3'), (N, 'VEC3'), (UV, 'VEC2')):
            v = add_view(arr.tobytes(), 34962)
            a = {'bufferView': v, 'componentType': 5126, 'count': len(arr), 'type': typ}
            if arr is P: a['min'] = P.min(0).tolist(); a['max'] = P.max(0).tolist()
            accessors.append(a); acc.append(len(accessors) - 1)
        v = add_view(I.tobytes(), 34963)
        accessors.append({'bufferView': v, 'componentType': 5125, 'count': len(I), 'type': 'SCALAR'})
        meshes.append({'name': f'b{bi}', 'primitives': [{'attributes': {'POSITION': acc[0], 'NORMAL': acc[1], 'TEXCOORD_0': acc[2]}, 'indices': len(accessors) - 1, 'material': 0}]})
        nodes.append({'name': f'b{bi}', 'mesh': bi})
    gl = {'asset': {'version': '2.0', 'generator': 'stalker-zone suits'},
          'buffers': [{'byteLength': 0}], 'bufferViews': views, 'accessors': accessors, 'nodes': nodes, 'meshes': meshes,
          'materials': [
              {'name': 'cloth', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 1.0, 'roughnessFactor': 1.0, 'metallicRoughnessTexture': {'index': 2}},
               'alphaMode': 'MASK', 'doubleSided': True, 'normalTexture': {'index': 1, 'scale': 1.0}, 'alphaCutoff': 0.1},
              {'name': 'glow', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0.0, 'roughnessFactor': 0.3}, 'alphaMode': 'MASK', 'doubleSided': True,
               'alphaCutoff': 0.1, 'emissiveTexture': {'index': 0}, 'emissiveFactor': [1, 1, 1]},
              {'name': 'glass', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0.0, 'roughnessFactor': 0.06}, 'alphaMode': 'BLEND', 'doubleSided': True,
               'emissiveTexture': {'index': 0}, 'emissiveFactor': [1, 1, 1]}],
          'textures': [{'source': i, 'sampler': 0} for i in range(3)],
          'images': [{'bufferView': img_views[i], 'mimeType': 'image/png'} for i in range(3)],
          'samplers': [{'magFilter': 9728, 'minFilter': 9728, 'wrapS': 33071, 'wrapT': 33071}],
          'scenes': [{'name': f'b{i}', 'nodes': [i]} for i in range(6)], 'scene': 0}
    while len(bin_) % 4: bin_.append(0)
    gl['buffers'][0]['byteLength'] = len(bin_)
    js = json.dumps(gl, separators=(',', ':')).encode()
    while len(js) % 4: js += b' '
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bin_), 0x004E4942) + bytes(bin_)
    open(out_glb, 'wb').write(out)
    if preview:
        import render2; render2.sheet(prims, tex, preview, views=(0, -35, 90, 180))
    return tex, prims

if __name__ == '__main__':
    import suits_scout2
    export_glb('milscout', suits_scout2.scout2(), sys.argv[1] + '/milscout.glb', sys.argv[1] + '/milscout.png')
