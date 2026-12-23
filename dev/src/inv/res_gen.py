"""Ящик «Личный склад»: python3 res_gen.py"""
import os, json, numpy as np
from PIL import Image, ImageDraw, ImageFilter
R = os.path.dirname(os.path.abspath(__file__)) + '/res/'; A = R + 'assets/stalinv/'; rng = np.random.default_rng(4)
def js(p, o): p = R + p; os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, 'w'), ensure_ascii=False, indent=1)
def metal(w, h, c):
    n = rng.normal(0, 5, (h, w, 1)) + np.asarray(Image.fromarray(rng.integers(0, 255, (h // 4 + 1, w // 4 + 1), np.uint8)).resize((w, h), Image.BICUBIC), float)[..., None] / 255 * 14 - 7; return Image.fromarray(np.clip(np.array(c, float) + n, 0, 255).astype(np.uint8))
def rust(im, k):
    d = ImageDraw.Draw(im)
    for _ in range(k): x, y = rng.integers(0, im.width), rng.choice([rng.integers(0, 4), rng.integers(im.height - 5, im.height)]); d.point((int(x), int(y)), (96, 62, 38)); d.point((int(x), min(im.height - 1, int(y) + 1)), (74, 52, 36))
G = (74, 82, 62); f = metal(32, 28, G); d = ImageDraw.Draw(f)
d.rectangle((0, 0, 31, 27), outline=(40, 45, 34)); d.line((1, 1, 30, 1), (104, 113, 88)); d.rectangle((0, 8, 31, 9), (38, 42, 32)); d.line((0, 10, 31, 10), (98, 106, 82))
for x in (5, 23): d.rectangle((x, 6, x + 3, 13), (112, 114, 108), (44, 46, 44)); d.point((x + 1, 11), (30, 30, 30))
d.rectangle((12, 14, 19, 17), (30, 33, 27)); d.rectangle((12, 14, 19, 15), (120, 122, 114)); d.rectangle((8, 20, 23, 24), (196, 188, 158), (60, 60, 48)); d.line((10, 22, 21, 22), (70, 66, 54)); rust(f, 26)
s = metal(32, 28, G); d = ImageDraw.Draw(s); d.rectangle((0, 0, 31, 27), outline=(40, 45, 34)); d.rectangle((0, 8, 31, 9), (38, 42, 32)); d.line((0, 10, 31, 10), (98, 106, 82)); d.rectangle((9, 14, 22, 18), (36, 40, 31)); d.rectangle((10, 13, 21, 14), (110, 112, 104)); rust(s, 26)
t = metal(32, 32, (80, 88, 67)); d = ImageDraw.Draw(t); d.rectangle((0, 2, 31, 29), outline=(42, 47, 36)); d.line((1, 3, 30, 3), (110, 119, 94)); [d.line((x, 6, x, 25), (60, 67, 50)) or d.line((x + 1, 6, x + 1, 25), (100, 109, 85)) for x in (7, 15, 23)]; rust(t, 20)
at = Image.new('RGB', (64, 64)); at.paste(f, (0, 0)); at.paste(s, (32, 0)); at.paste(t, (0, 32)); at.paste(metal(32, 32, (46, 50, 40)), (32, 32)); at.save(A + 'textures/block/stash.png')
q = lambda x, y, w, h: [x / 4, y / 4, (x + w) / 4, (y + h) / 4]
F = {'north': {'texture': '#t', 'uv': q(0, 0, 32, 28)}, 'south': {'texture': '#t', 'uv': q(32, 0, 32, 28)}, 'east': {'texture': '#t', 'uv': q(34, 0, 28, 28)}, 'west': {'texture': '#t', 'uv': q(34, 0, 28, 28)}, 'up': {'texture': '#t', 'uv': q(0, 34, 32, 28)}, 'down': {'texture': '#t', 'uv': q(32, 34, 32, 28)}}
js('assets/stalinv/models/block/stash.json', {'parent': 'block/block', 'textures': {'t': 'stalinv:block/stash', 'particle': 'stalinv:block/stash'}, 'elements': [{'from': [0, 0, 1], 'to': [16, 14, 15], 'faces': F}]}); js('assets/stalinv/models/item/stash.json', {'parent': 'stalinv:block/stash'})
js('assets/stalinv/blockstates/stash.json', {'variants': {f'facing={k}': {'model': 'stalinv:block/stash', 'y': y} for k, y in (('north', 0), ('east', 90), ('south', 180), ('west', 270))}})
js('data/stalinv/loot_tables/blocks/stash.json', {'type': 'minecraft:block', 'pools': [{'rolls': 1, 'entries': [{'type': 'minecraft:item', 'name': 'stalinv:stash'}]}]})
L = {'key.categories.stalinv': 'Сталкер', 'block.stalinv.stash': 'Личный склад'}; js('assets/stalinv/lang/ru_ru.json', L); js('assets/stalinv/lang/en_us.json', L)
