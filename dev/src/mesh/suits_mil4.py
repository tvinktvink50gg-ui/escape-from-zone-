"""Военные костюмы мода stalmil (guard_blue, heavy_blue, heavy_green, heavy_digital) в стиле обновлённого «Военного разведчика».
Сборка: python3 suits_mil4.py <папка>  →  meshes/<id>.bin (STM2), suit/<id>.png, item/<id>.png, preview.png"""
import os, sys, struct, numpy as np
from PIL import Image
from lp import Builder
import bake
from suits_zone import wrist
from suits_mil import (pal, body, carrier, balaclava, helmet, visor, headset, radio, gp5, m40, backpack, goggles,
                       CAMO_EMR, CAMO_DARK)

CAMO_BLUE = ['#3d4655', '#2f3643', '#4b5465', '#252a34']        # городская «синяя цифра», приглушённая
CAMO_DIGI = ['#56604a', '#3e4636', '#6b7159', '#2d3328']        # «цифра» посветлее


def pads(b, mat='plate', shoulder=True, thigh=False, collar=False, groin=False):
    if shoulder:                                                                                     # наплечники
        b.box('right_arm', (-8.65, 20.2, -2.65), (-3.55, 24.5, 2.65), 0.8, mat, mirror=True, soft=True)
        b.box('right_arm', (-8.75, 19.6, -2.5), (-3.9, 20.3, 2.5), 0.3, 'strap', mirror=True, soft=True)
    if thigh:
        b.box('right_leg', (-4.45, 8.2, -2.6), (0.45, 11.8, 2.6), 0.6, mat, mirror=True, soft=True)
    if collar:
        b.box('body', (-3.9, 22.2, -3.4), (3.9, 25.0, 3.4), 1.0, mat, soft=True)
    if groin:
        b.box('body', (-2.3, 9.4, -3.05), (2.3, 12.2, -2.35), 0.5, mat, soft=True)


def military_1():
    """Охрана (синяя): городской камуфляж, каска, противогаз М40, лёгкий плитник, рация на плече."""
    b = Builder(pal(camo=CAMO_BLUE, helmet='#3a4250', fabric='#363c47', strap='#2c313a', plate='#3b4250', leather='#2f2d2b'))
    balaclava(b, eyes=False); m40(b); helmet(b, low=28.4); headset(b)
    body(b); wrist(b); carrier(b, pouches=3); radio(b)
    return b


def military_2():
    """Бронекостюм военного (синий): тяжёлый плитник, ГП-5, наплечники, набедренники, высокий ворот."""
    b = Builder(pal(camo=CAMO_BLUE, helmet='#363e4b', fabric='#333944', strap='#2a2f38', plate='#384050', leather='#2f2d2b'))
    balaclava(b, eyes=False); gp5(b); helmet(b, low=28.8)
    body(b, elbow=True); wrist(b); carrier(b, heavy=True, mat='plate'); pads(b, thigh=True, collar=True)
    return b


def military_3():
    """Бронекостюм военного: зелёная цифра, тяжёлый плитник с подсумками, М40 и поднятое забрало, наплечники и паховая защита."""
    b = Builder(pal(camo=CAMO_EMR, helmet='#55604a', plate='#4a5340'))
    balaclava(b, eyes=False); m40(b); helmet(b, low=27.8); visor(b, up=True)
    body(b, elbow=True); wrist(b); carrier(b, heavy=True); pads(b, groin=True)
    return b


def military_4():
    """Броня военного (цифра): светлая цифра, ГП-5, тяжёлый плитник, наплечники, вещмешок."""
    b = Builder(pal(camo=CAMO_DIGI, helmet='#5a6450', plate='#4f5845', fabric='#4b5341'))
    balaclava(b, eyes=False); gp5(b); helmet(b, low=28.8)
    body(b, elbow=True); wrist(b); carrier(b, heavy=True, pouches=4); pads(b, thigh=True); backpack(b, 'pack')
    return b


SUITS = dict(guard_blue=military_1, heavy_blue=military_2, heavy_green=military_3, heavy_digital=military_4)
import suits_zone
SUITS.update(suits_zone.SUITS)
import suits_sc
SUITS.update(suits_sc.SUITS)

BONES = ['head', 'body', 'right_arm', 'left_arm', 'right_leg', 'left_leg']
PIV = {'head': (0, 0, 0), 'body': (0, 0, 0), 'right_arm': (-5, 2, 0), 'left_arm': (5, 2, 0), 'right_leg': (-1.9, 12, 0), 'left_leg': (1.9, 12, 0)}


def export_stm2(prims, path, only=None):
    """Формат stalsuits: STM2, куски по костям, четырёхугольники; координаты — модельные (Y вниз) от шарнира кости, /16."""
    chunks = []
    for bone in BONES:
        if only and bone not in only: continue
        buf = bytearray(); n = 0; px, py, pz = PIV[bone]
        for p in prims:
            if p.bone != bone: continue
            X = (p.V[:, 0] - px) / 16; Y = ((24 - p.V[:, 1]) - py) / 16; Z = (p.V[:, 2] - pz) / 16
            N = np.stack([p.N[:, 0], -p.N[:, 1], p.N[:, 2]], 1)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
            UV = p.atlas_uv
            for q in p.Q:
                for i in q:
                    i = int(i); buf += struct.pack('>8f', X[i], Y[i], Z[i], N[i, 0], N[i, 1], N[i, 2], UV[i, 0], UV[i, 1])
                n += 4
        if n: chunks.append((BONES.index(bone), n, buf))
    with open(path, 'wb') as f:
        f.write(struct.pack('>ii', 0x53544D32, len(chunks)))
        for bi, n, buf in chunks: f.write(struct.pack('>bbi', bi, 0, n)); f.write(buf)


def icon(prims, tex, path):
    import render2
    im = render2.render(prims, tex, yaw=-30, size=(260, 380), scale=8.5, bg=(0, 0, 0))
    a = np.asarray(im).astype(int); m = a.sum(-1) > 6
    ys, xs = np.where(m); im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)); m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    sc = 32 / max(im.size); sz = (max(1, round(im.size[0] * sc)), max(1, round(im.size[1] * sc)))
    rgba = im.convert('RGBA'); rgba.putalpha(Image.fromarray((m * 255).astype(np.uint8)))
    rgba = rgba.resize(sz, Image.LANCZOS); out = Image.new('RGBA', (32, 32)); out.paste(rgba, ((32 - sz[0]) // 2, (32 - sz[1]) // 2)); out.save(path)


LODS = ((0, 1024, ''), (1, 512, '_l1'), (2, 256, '_l2'))


def build_lod(out, name, make):
    """Варианты одного костюма для stalzone: <name> (вблизи), <name>_l1 (средний), <name>_l2 (дальний)."""
    import export_glb, lp, bake
    res = None
    for d, at, suf in LODS:
        lp.DETAIL, bake.ATLAS = d, at
        tex, prims = export_glb.export_glb(name + suf, make(), f'{out}/models/gltf/suits/{name}{suf}.glb', f'{out}/textures/suit/{name}{suf}.png')
        export_stm2(prims, f'{out}/meshes/{name}{suf}.bin', only=('right_arm', 'left_arm'))
        if d == 0: res = (tex, prims)
    lp.DETAIL, bake.ATLAS = 0, 1024
    return res


def build_zone(out, names):
    """Ресурсы в пространстве stalzone — костюм рисует сам stalzone (glb через gltf_renderer_api, как «Разведчика»):
    models/gltf/suits/zm_<id>.glb, textures/suit/zm_<id>.png, meshes/zm_<id>.bin (только руки — для вида от первого лица и запасной отрисовки)."""
    import export_glb
    for d in ('models/gltf/suits', 'textures/suit', 'meshes', 'item'): os.makedirs(f'{out}/{d}', exist_ok=True)
    for n in names:
        z = 'zm_' + n
        tex, prims = build_lod(out, z, SUITS[n])
        icon(prims, tex, f'{out}/item/{n}.png'); print('ok', n, flush=True)


def build_friend_lods(out):
    """Средний и дальний варианты военных костюмов stalzone (сам stalzone рисует только полный, stalmil подменяет по расстоянию)."""
    import suits_mil, suits_scout2, export_glb, lp, bake
    for d in ('models/gltf/suits', 'textures/suit', 'meshes'): os.makedirs(f'{out}/{d}', exist_ok=True)
    makers = dict(suits_mil.SUITS); makers['milscout'] = suits_scout2.scout2
    for n, mk in makers.items():
        for d, at, suf in LODS[1:]:
            lp.DETAIL, bake.ATLAS = d, at
            tex, prims = export_glb.export_glb(n + suf, mk(), f'{out}/models/gltf/suits/{n}{suf}.glb', f'{out}/textures/suit/{n}{suf}.png')
            export_stm2(prims, f'{out}/meshes/{n}{suf}.bin', only=('right_arm', 'left_arm'))
        print('ok', n, flush=True)
    lp.DETAIL, bake.ATLAS = 0, 1024


if __name__ == '__main__':
    if sys.argv[1] == '--zone':
        build_zone(sys.argv[2], sys.argv[3:] or list(SUITS)); sys.exit()
    if sys.argv[1] == '--friend-lods':
        build_friend_lods(sys.argv[2]); sys.exit()
    out = sys.argv[1]; names = sys.argv[2:] or list(SUITS)
    for d in ('meshes', 'suit', 'item'): os.makedirs(f'{out}/{d}', exist_ok=True)
    import render2
    tiles = []
    for n in names:
        b = SUITS[n](); prims = b.finish(); tex, _ = bake.bake(prims, b.pal)
        Image.fromarray(tex).save(f'{out}/suit/{n}.png'); export_stm2(prims, f'{out}/meshes/{n}.bin'); icon(prims, tex, f'{out}/item/{n}.png')
        views = (0, -35, 90, 180) if len(names) <= 4 else (-30, 150)
        row = Image.new('RGB', (len(views) * 300, 440))
        for k, yaw in enumerate(views):
            row.paste(render2.render(prims, tex, yaw=yaw, size=(300, 440), scale=10), (k * 300, 0))
        from PIL import ImageDraw; ImageDraw.Draw(row).text((6, 6), n, fill=(255, 255, 200))
        tiles.append(row); print('ok', n, flush=True)
    cols = 1 if len(names) <= 4 else 4; w, h = tiles[0].size; rows = -(-len(tiles) // cols)
    sheet = Image.new('RGB', (w * cols, h * rows))
    for i, t in enumerate(tiles): sheet.paste(t, (w * (i % cols), h * (i // cols)))
    sheet.save(f'{out}/preview.png')
