"""Ресурсы stalunder: blockstates/models/items/lang/текстуры."""
import json, os, shutil, subprocess, sys
R = os.path.expanduser('~/w/under/res'); NS = 'stalunder'
A = f'{R}/assets/{NS}'
for d in ('blockstates', 'models/block', 'models/item', 'textures/block', 'lang'): os.makedirs(f'{A}/{d}', exist_ok=True)
def W(p, o): open(f'{A}/{p}', 'w').write(json.dumps(o, ensure_ascii=False, indent=1))
subprocess.run([sys.executable, os.path.expanduser('~/w/under/texgen.py'), f'{A}/textures/block'], check=True)
T = lambda t: f'{NS}:block/{t}'
items = {}

VAR = ('concrete', 'concrete_2', 'floor')
def cube(id, tex):
    W(f'models/block/{id}.json', {'parent': 'minecraft:block/cube_all', 'textures': {'all': T(tex)}})
    if id in VAR:
        lst = [{'model': f'{NS}:block/{id}', 'weight': 6, **({'y': y} if y else {})} for y in (0, 90, 180, 270)]
        for k, wgt in (('v1', 2), ('v2', 3), ('v3', 2)):
            W(f'models/block/{id}_{k}.json', {'parent': 'minecraft:block/cube_all', 'textures': {'all': T(tex + '_' + k)}})
            lst.append({'model': f'{NS}:block/{id}_{k}', 'weight': wgt})
        W(f'blockstates/{id}.json', {'variants': {'': lst}})
    else: W(f'blockstates/{id}.json', {'variants': {'': {'model': f'{NS}:block/{id}'}}})
    items[id] = id

def stairs(id, tex):
    for suf, par in (('', 'stairs'), ('_inner', 'inner_stairs'), ('_outer', 'outer_stairs')):
        W(f'models/block/{id}{suf}.json', {'parent': f'minecraft:block/{par}', 'textures': {'bottom': T(tex), 'top': T(tex), 'side': T(tex)}})
    v = {}
    rot = {'east': 0, 'south': 90, 'west': 180, 'north': 270}
    for f, y0 in rot.items():
        for half in ('bottom', 'top'):
            for shape in ('straight', 'inner_left', 'inner_right', 'outer_left', 'outer_right'):
                m = f'{NS}:block/{id}' + ('_inner' if 'inner' in shape else '_outer' if 'outer' in shape else '')
                y = y0
                if shape in ('inner_left', 'outer_left'): y -= 90
                if half == 'top' and shape != 'straight': y += 90
                e = {'model': m, 'uvlock': True}
                if half == 'top': e['x'] = 180
                y %= 360
                if y: e['y'] = y
                v[f'facing={f},half={half},shape={shape}'] = e
    W(f'blockstates/{id}.json', {'variants': v}); items[id] = id

def slab(id, tex, full):
    W(f'models/block/{id}.json', {'parent': 'minecraft:block/slab', 'textures': {'bottom': T(tex), 'top': T(tex), 'side': T(tex)}})
    W(f'models/block/{id}_top.json', {'parent': 'minecraft:block/slab_top', 'textures': {'bottom': T(tex), 'top': T(tex), 'side': T(tex)}})
    W(f'blockstates/{id}.json', {'variants': {'type=bottom': {'model': f'{NS}:block/{id}'}, 'type=top': {'model': f'{NS}:block/{id}_top'},
                                              'type=double': {'model': f'{NS}:block/{full}'}}}); items[id] = id

def arc(id, tex):
    el = []
    for k in range(4):
        dist = 16 - (k * 4 + 2); h = round((256 - dist * dist) ** .5, 2)
        el.append({'from': [0, h, k * 4], 'to': [16, 16, k * 4 + 4],
                   'faces': {f: {'texture': '#t', **({'cullface': c} if c else {})} for f, c in
                             (('north', 'north' if k == 0 else None), ('south', None), ('down', None), ('up', 'up'), ('east', 'east'), ('west', 'west'))}})
    W(f'models/block/{id}.json', {'parent': 'minecraft:block/block', 'ambientocclusion': False, 'textures': {'t': T(tex), 'particle': T(tex)}, 'elements': el})
    W(f'blockstates/{id}.json', {'variants': {f'facing={f}': ({'model': f'{NS}:block/{id}', 'y': y, 'uvlock': True} if y else {'model': f'{NS}:block/{id}', 'uvlock': True})
                                              for f, y in (('north', 0), ('east', 90), ('south', 180), ('west', 270))}}); items[id] = id

def family(id, tex, a=False):
    cube(id, tex); stairs(id + '_stairs', tex); slab(id + '_slab', tex, id)
    if a: arc(id + '_arc', tex)

family('concrete', 'concrete', True); family('concrete_2', 'concrete_2'); family('floor', 'floor')
family('rib', 'rib', True); family('brick', 'brick', True)
W('models/block/concrete_damp.json', {'parent': 'minecraft:block/cube_bottom_top', 'textures': {'side': T('concrete_damp'), 'top': T('concrete'), 'bottom': T('concrete')}})
lst = [{'model': f'{NS}:block/concrete_damp', 'weight': 6, **({'y': y} if y else {})} for y in (0, 90, 180, 270)]
for k, wgt in (('v1', 2), ('v2', 3), ('v3', 2)):
    W(f'models/block/concrete_damp_{k}.json', {'parent': 'minecraft:block/cube_bottom_top', 'textures': {'side': T('concrete_damp_' + k), 'top': T('concrete'), 'bottom': T('concrete')}})
    lst.append({'model': f'{NS}:block/concrete_damp_{k}', 'weight': wgt})
W('blockstates/concrete_damp.json', {'variants': {'': lst}}); items['concrete_damp'] = 'concrete_damp'

def axis_states(id):
    W(f'blockstates/{id}.json', {'variants': {'axis=z': {'model': f'{NS}:block/{id}'}, 'axis=x': {'model': f'{NS}:block/{id}', 'y': 90},
                                              'axis=y': {'model': f'{NS}:block/{id}', 'x': 90}}}); items[id] = id
# труба: восьмигранник из двух брусков (второй повёрнут на 45°)
fz = lambda: {f: {'texture': '#t'} for f in ('north', 'south', 'east', 'west', 'up', 'down')}
W('models/block/pipe.json', {'parent': 'minecraft:block/block', 'textures': {'t': T('pipe'), 'particle': T('pipe')}, 'elements': [
    {'from': [4, 4, 0], 'to': [12, 12, 16], 'faces': fz()},
    {'from': [4, 4, 0.01], 'to': [12, 12, 15.99], 'rotation': {'origin': [8, 8, 8], 'axis': 'z', 'angle': 45}, 'faces': fz()},
    {'from': [3, 3, 0], 'to': [13, 13, 1.5], 'faces': fz()}]})
axis_states('pipe')
def wall_states(id):
    W(f'blockstates/{id}.json', {'variants': {f'facing={f}': ({'model': f'{NS}:block/{id}', 'y': y} if y else {'model': f'{NS}:block/{id}'})
                                              for f, y in (('north', 0), ('east', 90), ('south', 180), ('west', 270))}}); items[id] = id
rz = lambda: {f: {'texture': '#r'} for f in ('north', 'south', 'east', 'west', 'up', 'down')}
# кабели по стене (стена — юг модели, z=16), идут вдоль X; кронштейны
W('models/block/cable.json', {'parent': 'minecraft:block/block', 'textures': {'t': T('cable'), 'r': T('rib'), 'particle': T('cable')}, 'elements': [
    {'from': [2, 2, 12], 'to': [3, 10, 16], 'faces': rz()}, {'from': [13, 2, 12], 'to': [14, 10, 16], 'faces': rz()},
    {'from': [0, 2.5, 13], 'to': [16, 4.5, 15], 'faces': fz()}, {'from': [0, 4.8, 12.5], 'to': [16, 7, 14.7], 'faces': fz()},
    {'from': [0, 7.3, 13.2], 'to': [16, 9, 15], 'faces': fz()}, {'from': [0, 5.2, 14.8], 'to': [16, 6.8, 16], 'faces': fz()}]})
wall_states('cable')
# лампа-бра в сетке
W('models/block/lamp.json', {'parent': 'minecraft:block/block', 'textures': {'t': T('lamp'), 'r': T('rib'), 'particle': T('lamp')}, 'elements': [
    {'from': [4, 5, 14], 'to': [12, 11, 16], 'faces': rz()},
    {'from': [5, 6, 11], 'to': [11, 10, 14], 'shade': False, 'faces': {f: {'texture': '#t'} for f in ('north', 'east', 'west', 'up', 'down')}},
    {'from': [4.5, 5.5, 10.5], 'to': [5.2, 10.5, 14], 'faces': rz()}, {'from': [10.8, 5.5, 10.5], 'to': [11.5, 10.5, 14], 'faces': rz()},
    {'from': [4.5, 7.6, 10.5], 'to': [11.5, 8.4, 11], 'faces': rz()}]})
wall_states('lamp')
RU = {}
# гермодверь
import subprocess as _sp
_sp.run([sys.executable, os.path.expanduser('~/w/under/germo_tex.py'), f'{A}/textures/block'], check=True)
gv = {}
for i in range(9):
    tex = T(f'germo_{i}')
    W(f'models/block/germo_{i}.json', {'parent': 'minecraft:block/block', 'textures': {'d': tex, 'r': T('rib'), 'particle': tex}, 'elements': [
        {'from': [0, 0, 0], 'to': [16, 16, 16], 'faces': {'north': {'texture': '#d', 'uv': [16, 0, 0, 16]}, 'south': {'texture': '#d'},
                                                          'east': {'texture': '#r'}, 'west': {'texture': '#r'}, 'up': {'texture': '#r'}, 'down': {'texture': '#r'}}}]})
    for ax, y in (('x', 0), ('z', 90)):
        gv[f'axis={ax},open=false,part={i}'] = {'model': f'{NS}:block/germo_{i}', **({'y': y} if y else {})}
        gv[f'axis={ax},open=true,part={i}'] = {'model': f'{NS}:block/germo_open'}
W('models/block/germo_open.json', {'textures': {'particle': T('rib'), 't': T('rib')}, 'elements': [
    {'from': [0, 0, 0], 'to': [16, 1, 16], 'faces': {'up': {'texture': '#t'}, 'down': {'texture': '#t'}}}]})
W('blockstates/germodoor.json', {'variants': gv})
W('models/item/germodoor.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': T('germo_4')}})
RU['germodoor'] = 'Гермодверь 3×3'
for i, m in items.items(): W(f'models/item/{i}.json', {'parent': f'{NS}:block/{m}'})
RU0 = {'concrete': 'Бетон тоннеля', 'concrete_2': 'Бетон тоннеля (тёмный)', 'concrete_damp': 'Сырой бетон', 'floor': 'Пол тоннеля',
      'rib': 'Ржавый тюбинг', 'brick': 'Старый кирпич', 'pipe': 'Ржавая труба', 'cable': 'Кабели на лотке', 'lamp': 'Лампа в сетке'}
lang = {'itemGroup.stalunder': 'Подземелья Зоны', 'block.stalunder.germodoor': 'Гермодверь 3×3'}
for i in items:
    b = i.replace('_stairs', '').replace('_slab', '').replace('_arc', '')
    n = RU0.get(b, b) + (' — ступени' if i.endswith('_stairs') else ' — плита' if i.endswith('_slab') else ' — скругление' if i.endswith('_arc') else '')
    lang[f'block.{NS}.{i}'] = n
W('lang/ru_ru.json', lang); W('lang/en_us.json', lang)
open(f'{R}/pack.mcmeta', 'w').write('{"pack":{"description":"stalunder","pack_format":15}}\n')
open(f'{R}/META-INF/MANIFEST.MF', 'w').write('Manifest-Version: 1.0\n\n')
open(f'{R}/META-INF/mods.toml', 'w').write('''modLoader="javafml"
loaderVersion="[47,)"
license="All rights reserved"
[[mods]]
modId="stalunder"
version="1.0.0"
displayName="Подземелья Зоны"
description="Блоки для подземок: бетон, тюбинги, кирпич, скругления свода, трубы, кабели, лампы."
[[dependencies.stalunder]]
    modId="forge"
    mandatory=true
    versionRange="[47,)"
    ordering="NONE"
    side="BOTH"
''')
print('блоков', len(items))
