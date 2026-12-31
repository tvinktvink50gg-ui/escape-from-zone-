"""Ресурсы stalhouse: модели, состояния, предметы, язык, текстуры.  python3 res_gen.py <папка ресурсов>"""
import json, os, subprocess, sys
R = sys.argv[1]; NS = 'stalhouse'; A = f'{R}/assets/{NS}'
for d in ('blockstates', 'models/block', 'models/item', 'textures/block', 'lang'): os.makedirs(f'{A}/{d}', exist_ok=True)
def W(p, o): open(f'{A}/{p}', 'w').write(json.dumps(o, ensure_ascii=False, indent=1))
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'texgen.py'), f'{A}/textures/block'], check=True)
T = lambda t: f'{NS}:block/{t}' if ':' not in t else t
ROT = {'north': 0, 'east': 90, 'south': 180, 'west': 270}
lang = {'itemGroup.stalhouse': 'Дома Зоны'}
def face(tex, uv, cull=None, **k):
    f = {'texture': tex, 'uv': uv}; f.update(k)
    if cull: f['cullface'] = cull
    return f
def el(fr, to, faces, rot=None):
    e = {'from': fr, 'to': to, 'faces': faces}
    if rot: e['rotation'] = rot
    return e
def model(name, textures, elements, rt=None):
    m = {'parent': 'minecraft:block/block', 'ambientocclusion': False, 'textures': textures, 'elements': elements}
    if rt: m['render_type'] = rt
    W(f'models/block/{name}.json', m)
def item(id, model_name): W(f'models/item/{id}.json', {'parent': f'{NS}:block/{model_name}'})
def box(fr, to, tex_out, tex_in='#in', side='#out', cull_n=False):
    """панель у северной стороны: north — наружу, south — внутрь"""
    x0, y0, z0 = fr; x1, y1, z1 = to
    return el(fr, to, {'north': face(tex_out, [16 - x1, 16 - y1, 16 - x0, 16 - y0], 'north' if cull_n else None),
                       'south': face(tex_in, [x0, 16 - y1, x1, 16 - y0]),
                       'east': face(side, [z0, 16 - y1, z1, 16 - y0]), 'west': face(side, [z0, 16 - y1, z1, 16 - y0]),
                       'up': face(side, [x0, z0, x1, z1]), 'down': face(side, [x0, z0, x1, z1])})
CEIL = 'ceil_part'
model(CEIL, {'c': T('ceiling'), 'b': T('boards'), 'particle': T('ceiling')},
      [el([0, 14, 0], [16, 16, 16], {'down': face('#c', [0, 0, 16, 16]), 'up': face('#b', [0, 0, 16, 16], 'up')}),
       el([.15, 14, .15], [15.85, 16, 15.85], {f: face('#b', [0, 0, 16, 2]) for f in ('north', 'south', 'east', 'west')})])      # торцы чуть внутри: вровень со стеной они мерцали бы полосой
def panel_block(id, out, inn, name, kind='wall', frame='frame'):
    tx = {'out': T(out), 'in': T(inn), 'particle': T(out)}
    if kind == 'wall':
        model(f'{id}', tx, [box([0, 0, 0], [16, 16, 3], '#out', '#in', '#out', True)])
    else:                                                     # окно: проём 3..13 × 3..14, рама, переплёт, стекло/доски
        tx.update({'f': T(frame), 'g': T('glass_broken' if kind in ('broken', 'boarded') else 'glass'), 'b': T('boards')})
        E = [box([0, 0, 0], [2, 16, 3], '#out', '#in', '#out', True), box([14, 0, 0], [16, 16, 3], '#out', '#in', '#out', True),
             box([2, 0, 0], [14, 1, 3], '#out', '#in', '#out', True), box([2, 15, 0], [14, 16, 3], '#out', '#in', '#out', True)]
        def fr(a, b, t='#f'):
            """деталь рамы: развёртка не выходит за картинку, даже если деталь выступает из клетки"""
            c = lambda v: max(0, min(16, v)); w = [c(q) for q in a], [c(q) for q in b]; (x0, y0, z0), (x1, y1, z1) = w; z0, z1 = min(z0, 15), max(z1, min(z0, 15) + .5)
            return el(a, b, {'north': face(t, [16 - x1, 16 - y1, 16 - x0, 16 - y0]), 'south': face(t, [x0, 16 - y1, x1, 16 - y0]), 'east': face(t, [z0, 16 - y1, z1, 16 - y0]), 'west': face(t, [z0, 16 - y1, z1, 16 - y0]), 'up': face(t, [x0, z0, x1, z1]), 'down': face(t, [x0, z0, x1, z1])})
        E += [fr([2, 1, .5], [3, 15, 2.5]), fr([13, 1, .5], [14, 15, 2.5]), fr([3, 1, .5], [13, 2, 2.5]), fr([3, 14, .5], [13, 15, 2.5])]
        E += [fr([.1, .6, -.6], [2.2, 15.4, 0]), fr([13.8, .6, -.6], [15.9, 15.4, 0]), fr([-.3, 15, -1.0], [16.3, 16.6, 0]), fr([-.7, 16.6, -1.5], [16.7, 17.2, 0]), fr([-.2, -.2, -1.5], [16.2, .7, 0])]                       # наличники, карниз, отлив
        E.append(fr([1.4, .3, 3], [14.6, 1, 4.6]))                                                         # подоконник
        if kind != 'empty':
            E += [fr([7.6, 2, 1], [8.4, 14, 2]), fr([3, 10, 1], [13, 10.8, 2])]
            E.append(el([3, 2, 1.5], [13, 14, 1.5], {'north': face('#g', [3, 2, 13, 14]), 'south': face('#g', [3, 2, 13, 14])}))
        if kind == 'boarded':
            for y in (3.4, 7.6, 11.6): E.append(fr([.6, y, -1.5], [15.4, y + 2.3, -.65], '#b'))
        model(id, tx, E, 'minecraft:translucent' if kind == 'glass' else 'minecraft:cutout')
    # угол: вторая стенка у западной стороны
    model(f'{id}_corner', tx, [el([0, 0, 3], [3, 16, 16], {'west': face('#out', [3, 0, 16, 16], 'west'), 'east': face('#in', [3, 0, 16, 16]),
                                                            'south': face('#out', [0, 0, 3, 16]), 'up': face('#out', [0, 3, 3, 16]), 'down': face('#out', [0, 3, 3, 16])})])
    mp = []
    for f, y in ROT.items():
        a = {'model': f'{NS}:block/{id}'}; c = {'model': f'{NS}:block/{id}_corner'}
        if y: a['y'] = y; c['y'] = y
        mp.append({'when': {'facing': f}, 'apply': a}); mp.append({'when': {'facing': f, 'corner': 'true'}, 'apply': c})
    mp.append({'when': {'ceil': 'true'}, 'apply': {'model': f'{NS}:block/{CEIL}'}})
    if id.startswith('part_'):                                # перегородка заходит в клетку наружной стены и упирается в неё
        for s, (x0, x1) in (('l', (-13, 0)), ('r', (16, 29))):
            u = (3, 16) if s == 'l' else (0, 13)
            model(f'{id}_ext_{s}', tx, [el([x0, 0, 0], [x1, 16, 3], {'north': face('#out', [16 - u[1], 0, 16 - u[0], 16]), 'south': face('#in', [u[0], 0, u[1], 16]), 'up': face('#out', [u[0], 0, u[1], 3]), 'down': face('#out', [u[0], 0, u[1], 3])})])
            for f, y in ROT.items(): mp.append({'when': {'facing': f, 'ext': '1|3' if s == 'l' else '2|3'}, 'apply': {'model': f'{NS}:block/{id}_ext_{s}', **({'y': y} if y else {})}})
    W(f'blockstates/{id}.json', {'multipart': mp}); item(id, id); lang[f'block.{NS}.{id}'] = name
ON = {'white': ('plaster_white', 'побелка'), 'peel': ('plaster_peel', 'осыпь, дранка'), 'brick': ('plaster_brick', 'осыпь, кирпич'),
      'blue': ('boards_blue', 'синие доски'), 'green': ('boards_green', 'зелёные доски'), 'yellow': ('plaster_yellow', 'жёлтая штукатурка'),
      'redbrick': ('brick_red', 'красный кирпич'), 'silicate': ('brick_silicate', 'белый кирпич')}
IN = {'paper1': ('paper1', 'зелёные обои'), 'paper2': ('paper2', 'обои в цветочек'), 'paper3': ('paper3', 'синие обои'), 'white': ('white_in', 'побелка'),
      'paint': ('paint_in', 'крашеная панель'), 'boards': ('boards', 'доски')}
for o, (ot, on) in ON.items():
    for i, (it, inn) in IN.items():
        if i != 'boards': panel_block(f'wall_{o}_{i}', ot, it, f'Стена: {on} / {inn}')
for i, (it, inn) in IN.items(): panel_block(f'part_{i}', it, it, f'Перегородка: {inn}')
for k, nm in (('glass', 'Окно'), ('broken', 'Окно, разбитое'), ('boarded', 'Окно, заколоченное'), ('empty', 'Окно, пустой проём')):
    for fr, frn in (('', ''), ('_blue', ', синяя рама'), ('_green', ', зелёная рама')):
        panel_block(f'window_{k}{fr}', 'plaster_white', 'white_in', nm + frn, k, 'frame' + fr)
# ---- крыша 45°: высокая сторона — facing
for mat, nm in (('slate', 'шифер'), ('tin', 'жесть'), ('red', 'красная жесть')):
    id = f'roof_{mat}'; tx = {'t': T('tin_red' if mat == 'red' else mat), 'u': T('slate_under'), 'b': T('boards'), 'particle': T('tin_red' if mat == 'red' else mat)}
    model(id, tx, [el([0, 7.4, -3.31], [16, 8.6, 19.31], {'up': face('#t', [0, 0, 16, 16]), 'down': face('#u', [0, 0, 16, 16]),
                                                         'north': face('#t', [0, 0, 16, 1]), 'south': face('#t', [0, 0, 16, 1]),
                                                         'east': face('#t', [0, 0, 16, 1]), 'west': face('#t', [0, 0, 16, 1])},
                      {'origin': [8, 8, 8], 'axis': 'x', 'angle': 45})])
    for side, (x0, x1) in (('l', (0, 3)), ('r', (13, 16))):    # треугольник фронтона под скатом
        E = []
        for j in range(7):
            h = 16 - 2 * j - 2.4
            E.append(el([x0, 0, 2 * j], [x1, h, 2 * j + 2], {f: face('#b', [2 * j, 16 - h, 2 * j + 2, 16]) for f in ('east', 'west')} |
                        {'up': face('#b', [x0, 0, x1, 2]), 'south': face('#b', [x0, 16 - h, x1, 16]), 'north': face('#b', [x0, 16 - h, x1, 16])}))
        model(f'{id}_end_{side}', tx, E)
    mp = []
    for f, y in ROT.items():
        add = lambda m, cond: mp.append({'when': {'facing': f, **cond}, 'apply': {'model': f'{NS}:block/{m}', **({'y': y} if y else {})}})
        add(id, {}); add(f'{id}_end_l', {'end': '1'}); add(f'{id}_end_r', {'end': '2'})
    W(f'blockstates/{id}.json', {'multipart': mp}); item(id, id); lang[f'block.{NS}.{id}'] = f'Крыша: {nm}'
    rid = f'ridge_{mat}'
    model(rid, tx, [el([0, 0.5, 12.2], [16, 1.7, 16.2], {'up': face('#t', [0, 0, 16, 4]), 'down': face('#u', [0, 0, 16, 4]),
                                                         'north': face('#t', [0, 0, 16, 1]), 'south': face('#t', [0, 0, 16, 1]), 'east': face('#t', [0, 0, 4, 1]), 'west': face('#t', [0, 0, 4, 1])},
                       {'origin': [8, 0, 16], 'axis': 'x', 'angle': -45}),
                    el([0, 0.5, 15.8], [16, 1.7, 19.8], {'up': face('#t', [0, 0, 16, 4]), 'down': face('#u', [0, 0, 16, 4]),
                                                         'north': face('#t', [0, 0, 16, 1]), 'south': face('#t', [0, 0, 16, 1]), 'east': face('#t', [0, 0, 4, 1]), 'west': face('#t', [0, 0, 4, 1])},
                       {'origin': [8, 0, 16], 'axis': 'x', 'angle': 45})])
    W(f'blockstates/{rid}.json', {'variants': {f'facing={f}': {'model': f'{NS}:block/{rid}', **({'y': y} if y else {})} for f, y in ROT.items()}})
    item(rid, rid); lang[f'block.{NS}.{rid}'] = f'Конёк: {nm}'
# ---- пологая крыша, козырёк, труба
import roof; print('граней крыши и трубы', roof.write(A, W, lang, T))
# ---- потолок, половицы, мусор
W('blockstates/ceiling.json', {'variants': {'': {'model': f'{NS}:block/{CEIL}'}}}); item('ceiling', CEIL); lang[f'block.{NS}.ceiling'] = 'Потолок (побелка)'
W('models/block/boards.json', {'parent': 'minecraft:block/cube_all', 'textures': {'all': T('floor')}})
W('blockstates/boards.json', {'variants': {'': [{'model': f'{NS}:block/boards', **({'y': y} if y else {})} for y in (0, 180)]}}); item('boards', 'boards')
lang[f'block.{NS}.boards'] = 'Половицы крашеные'
for d, nm in (('debris_plaster', 'Мусор: штукатурка'), ('debris_paper', 'Мусор: бумаги')):
    model(d, {'t': T(d), 'particle': T(d)}, [el([0, 0, 0], [16, 0.25, 16], {'up': face('#t', [0, 0, 16, 16])})], 'minecraft:cutout')
    W(f'blockstates/{d}.json', {'variants': {'': [{'model': f'{NS}:block/{d}', **({'y': y} if y else {})} for y in (0, 90, 180, 270)]}})
    item(d, d); lang[f'block.{NS}.{d}'] = nm
# ---- веранда, выбитая дверь, люк подпола, дощатый потолок, ободранный потолок
import porch; porch.write(globals())
W('lang/ru_ru.json', lang); W('lang/en_us.json', lang)
print('res ok', len(lang) - 1)
