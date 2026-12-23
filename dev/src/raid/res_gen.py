"""Ресурсы stalraid: python3 res_gen.py <topo.png> → res/ (карта, шрифты Roboto, иконки, модели, измерения)."""
import sys, os, json
from PIL import Image, ImageDraw, ImageEnhance
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools import subset
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'res'); A = R + '/assets/stalraid/'
def js(p, o):
    p = R + '/' + p; os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, 'w'), ensure_ascii=False, indent=1)
m = Image.open(sys.argv[1]).convert('RGB'); m = ImageEnhance.Brightness(m).enhance(1.12)
m.quantize(256, dither=0).save(A + 'textures/gui/map.png'); m.resize((1024, 1024), Image.LANCZOS).quantize(256, dither=0).save(A + 'textures/gui/map_s.png')
SH = 1.5
F = '/usr/share/fonts/truetype/google-fonts/ofl/roboto/Roboto[wdth,wght].ttf'; T = ''.join(map(chr, range(32, 127))) + ''.join(map(chr, range(0x400, 0x460))) + '«»—–·×№₽…−■□✔°\u00a0'
for n, w, s in (('ui', 400, 9), ('bold', 700, 9), ('big', 700, 13)):
    f = instantiateVariableFont(TTFont(F), {'wght': w, 'wdth': 100}); o = subset.Options(); o.hinting = False; q = subset.Subsetter(o); q.populate(text=T); q.subset(f); f.save(A + f'font/{n}.ttf')
    js(f'assets/stalraid/font/{n}.json', {'providers': [{'type': 'ttf', 'file': f'stalraid:{n}.ttf', 'size': s, 'oversample': 6, 'shift': [0, SH]}, {'type': 'reference', 'id': 'minecraft:default'}] if False else [{'type': 'ttf', 'file': f'stalraid:{n}.ttf', 'size': s, 'oversample': 6, 'shift': [0, SH]}]})
# планшет: корпус, экран с кусочком карты, метки
S = 8; t = Image.new('RGBA', (32 * S, 32 * S)); d = ImageDraw.Draw(t); d.rounded_rectangle((3 * S, 6 * S, 29 * S, 26 * S), 2 * S, (38, 42, 40)); d.rounded_rectangle((4 * S, 7 * S, 28 * S, 25 * S), S, (58, 63, 58)); c = m.crop((330, 1180, 330 + 480, 1180 + 340)).resize((20 * S, 14 * S)); t.paste(ImageEnhance.Brightness(c).enhance(1.35), (6 * S, 9 * S))
for x, y, k in ((11, 13, (125, 200, 100)), (21, 19, (225, 95, 70)), (19, 12, (225, 170, 70))): d.ellipse((x * S - 10, y * S - 10, x * S + 10, y * S + 10), k, (15, 18, 18), 3)
d.rectangle((26.6 * S, 14 * S, 27.4 * S, 18 * S), (25, 28, 27)); t.resize((32, 32), Image.LANCZOS).save(A + 'textures/item/tablet.png')
b = Image.new('RGB', (128, 128), (52, 40, 28)); d = ImageDraw.Draw(b); d.rectangle((3, 3, 124, 124), (78, 60, 41)); d.rectangle((7, 7, 120, 120), (30, 26, 20)); b.paste(ImageEnhance.Brightness(m.crop((64, 64, 1984, 1984)).resize((110, 110), Image.LANCZOS)).enhance(1.75), (9, 9)); d = ImageDraw.Draw(b)
for x, y in ((28, 74), (62, 40), (92, 88), (88, 52)): d.ellipse((x - 3, y - 3, x + 3, y + 3), (200, 60, 45), (60, 15, 12))
d.line((28, 74, 62, 40, 88, 52), (170, 50, 40), 1); b.save(A + 'textures/block/board.png'); Image.new('RGB', (16, 16), (70, 54, 37)).save(A + 'textures/block/board_side.png')
fc = {k: {'texture': '#s', 'uv': [0, 0, 16, 16]} for k in ('south', 'east', 'west', 'up', 'down')}; fc['north'] = {'texture': '#f', 'uv': [0, 0, 16, 16]}
js('assets/stalraid/models/block/board.json', {'parent': 'block/block', 'gui_light': 'front', 'textures': {'f': 'stalraid:block/board', 's': 'stalraid:block/board_side', 'particle': 'stalraid:block/board_side'}, 'elements': [{'from': [0, 1, 14.5], 'to': [16, 15, 16], 'faces': fc}], 'display': {'gui': {'rotation': [0, 180, 0], 'translation': [0, 0, 0], 'scale': [.95, .95, .95]}}})
js('assets/stalraid/models/item/board.json', {'parent': 'stalraid:block/board'}); js('assets/stalraid/models/item/tablet.json', {'parent': 'item/generated', 'textures': {'layer0': 'stalraid:item/tablet'}})
js('assets/stalraid/blockstates/board.json', {'variants': {f'facing={k}': {'model': 'stalraid:block/board', 'y': y} for k, y in (('north', 0), ('east', 90), ('south', 180), ('west', 270))}})
L = {'item.stalraid.tablet': 'Планшет рейдов', 'block.stalraid.board': 'Карта рейдов', 'key.categories.stalraid': 'Рейды Зоны', 'key.stalraid.map': 'Карта рейдов', 'key.stalraid.exits': 'Список выходов'}
js('assets/stalraid/lang/ru_ru.json', L); js('assets/stalraid/lang/en_us.json', L)
js('data/stalraid/loot_tables/blocks/board.json', {'type': 'minecraft:block', 'pools': [{'rolls': 1, 'entries': [{'type': 'minecraft:item', 'name': 'stalraid:board'}]}]})
for k in ('pve', 'pvp'): js(f'data/stalraid/dimension/{k}.json', {'type': 'minecraft:overworld', 'generator': {'type': 'minecraft:flat', 'settings': {'biome': 'minecraft:plains', 'lakes': False, 'features': False, 'layers': [], 'structure_overrides': []}}})
js('pack.mcmeta', {'pack': {'pack_format': 15, 'description': 'Рейды Зоны'}})
