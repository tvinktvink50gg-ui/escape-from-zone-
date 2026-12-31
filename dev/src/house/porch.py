"""Веранда (перила, столбы, верхняя балка с подкосами), настил, дощатый потолок, выбитая дверь, люк подпола, голая обрешётка потолка.
Коробки в точках блока, сторона facing — север (z = 0); картинки общие с домами, новых нет."""
import random
def write(G):
    el, face, model, W, T, item, lang, NS, ROT = (G[k] for k in ('el', 'face', 'model', 'W', 'T', 'item', 'lang', 'NS', 'ROT'))
    def st(a, b, t='#w', rot=None, seed=0, up=False):
        """брусок; рисунок берётся по длине, со своим сдвигом у каждого. up — рисунок картинки уже идёт вдоль бруска"""
        r = random.Random(repr((a, b, seed))); d = [q - p for p, q in zip(a, b)]
        def uv(w, h):
            w, h = min(w, 16), min(h, 16); u = r.uniform(0, 16 - w); v = r.uniform(0, 16 - h); return [round(q, 2) for q in (u, v, u + w, v + h)]
        lie = d[1] < max(d[0], d[2]) and not up; F = {}
        for f, (w, h) in dict(north=(d[0], d[1]), south=(d[0], d[1]), east=(d[2], d[1]), west=(d[2], d[1]), up=(d[0], d[2]), down=(d[0], d[2])).items():
            turn = lie and w > h; F[f] = face(t, uv(h, w) if turn else uv(w, h), **({'rotation': 90} if turn else {}))
        return el([round(q, 3) for q in a], [round(q, 3) for q in b], F, rot)
    R = lambda o, ax, an: {'origin': o, 'axis': ax, 'angle': an}
    def corner(E):
        """то же вдоль западной стороны: (x, z) → (z, x)"""
        out = []
        for e in E:
            a, b = e['from'], e['to']; fs = e['faces']; r = e.get('rotation'); m = {'north': 'west', 'west': 'north', 'south': 'east', 'east': 'south', 'up': 'up', 'down': 'down'}
            if r: o = r['origin']; r = {'origin': [o[2], o[1], o[0]], 'axis': {'x': 'z', 'z': 'x', 'y': 'y'}[r['axis']], 'angle': -r['angle']}
            out.append(el([a[2], a[1], a[0]], [b[2], b[1], b[0]], {m[k]: v for k, v in fs.items()}, r))
        return out
    def states(id, base, extra):
        mp = []
        for f, y in ROT.items():
            r = {'y': y} if y else {}; [mp.append({'when': {'facing': f, **c}, 'apply': {'model': f'{NS}:block/{m}', **r}}) for m, c in ([(base, {})] if base else []) + extra]
        return mp
    post = lambda y0, y1, tail=(): [st([.6, y0, .6], [3.4, y1, 3.4]), *tail]
    for sf, tx, nm in (('', 'frame', 'белая'), ('_blue', 'frame_blue', 'синяя'), ('_green', 'frame_green', 'зелёная')):
        X = {'w': T(tx), 'b': T('boards'), 'particle': T(tx)}; p = f'veranda{sf}'
        rail = [st([0, 13.6, .7], [16, 14.7, 3.3]), st([0, 12.2, 1.4], [16, 13.6, 2.6]), st([0, 2.2, 1.3], [16, 3.6, 2.7])] + [st([x + .75, 3.6, 1.5], [x + 1.75, 12.2, 2.5], seed=x) for x in (0, 3.2, 6.4, 9.6, 12.8)]
        model(f'{p}_rail', X, rail); model(f'{p}_rail_c', X, corner(rail)); model(f'{p}_foot', X, post(0, 16, (st([.1, 0, .1], [3.9, 2, 3.9]), st([.3, 2, .3], [3.7, 2.7, 3.7])))); model(f'{p}_post', X, post(0, 16))
        beam = [st([0, 12.6, .4], [16, 14, 3.6]), st([0, 9.2, 1.6], [16, 12.6, 2.2])] + [st([x + .2, 8.1, 1.65], [x + 3.0, 9.2, 2.15], seed=x) for x in (0, 3.2, 6.4, 9.6, 12.8)]
        cap = post(0, 12.6, (st([.1, 7.6, .1], [3.9, 8.6, 3.9]), st([3.0, 6.6, 1.5], [4.2, 15.0, 2.5], rot=R([3.6, 6.6, 2], 'z', -45))))
        model(f'{p}_beam', X, beam); model(f'{p}_beam_c', X, corner(beam)); model(f'{p}_cap', X, cap)
        W(f'blockstates/{p}_rail.json', {'multipart': states(p, f'{p}_rail', [(f'{p}_rail_c', {'corner': 'true'}), (f'{p}_foot', {'post': 'true'})])})
        W(f'blockstates/{p}_post.json', {'multipart': states(p, None, [(f'{p}_foot', {'foot': 'true'}), (f'{p}_post', {'foot': 'false'})])})
        W(f'blockstates/{p}_beam.json', {'multipart': states(p, f'{p}_beam', [(f'{p}_beam_c', {'corner': 'true'}), (f'{p}_cap', {'post': 'true'})]) + [{'when': {'ceil': 'true'}, 'apply': {'model': f'{NS}:block/ceiling_boards'}}]})
        for k, n in (('rail', 'перила'), ('post', 'столб'), ('beam', 'балка')): item(f'{p}_{k}', f'{p}_{k}'); lang[f'block.{NS}.{p}_{k}'] = f'Веранда {nm}: {n}'
    B = {'b': T('boards'), 'w': T('boards'), 't': T('tin'), 'k': T('dark'), 'particle': T('boards')}
    model('ceiling_boards', B, [el([0, 14, 0], [16, 16, 16], {'down': face('#b', [0, 0, 16, 16]), 'up': face('#b', [0, 0, 16, 16], 'up'), **{f: face('#b', [0, 0, 16, 2]) for f in ('north', 'south', 'east', 'west')}})]); W('blockstates/ceiling_boards.json', {'variants': {'': {'model': f'{NS}:block/ceiling_boards'}}}); item('ceiling_boards', 'ceiling_boards'); lang[f'block.{NS}.ceiling_boards'] = 'Потолок дощатый'
    W('models/block/deck.json', {'parent': 'minecraft:block/cube_bottom_top', 'textures': {'top': T('boards'), 'bottom': T('boards'), 'side': T('boards'), 'particle': T('boards')}}); W('blockstates/deck.json', {'variants': {'': {'model': f'{NS}:block/deck'}}}); item('deck', 'deck'); lang[f'block.{NS}.deck'] = 'Настил дощатый'
    # потолок обвалился: лаги, остатки досок и дранки
    for v, (cut, laths) in enumerate(((((1, 0, 5.5), (12.5, 9, 16)), (2, 6.5, 13)), (((5, 6, 16), (9.5, 0, 4)), (4, 11)), (((0, 11, 16),), (1, 8.5, 14)))):
        E = [st([2.2, 12.4, 0], [4.4, 16, 16]), st([10.4, 12.4, 0], [12.6, 16, 16])] + [st([x, 14.6, a], [x + 3, 15.4, b], rot=None) for x, a, b in cut] + [st([.3 if i % 2 else 0, 12.0, z], [16 if i % 2 else 11.5, 12.4, z + .9]) for i, z in enumerate(laths)]
        model(f'ceiling_torn_{v}', B, E)
    W('blockstates/ceiling_torn.json', {'variants': {'': [{'model': f'{NS}:block/ceiling_torn_{v}', **({'y': y} if y else {})} for v in range(3) for y in (0, 180)]}}); item('ceiling_torn', 'ceiling_torn_0'); lang[f'block.{NS}.ceiling_torn'] = 'Потолок обвалился: лаги'
    # выбитая дверь: коробка, у петель и сверху торчат обломки досок
    lo = [st([0, 0, 0], [1.3, 16, 3.2]), st([14.7, 0, 0], [16, 16, 3.2]), st([1.3, 0, .2], [14.7, .7, 2.8]), st([1.3, .9, .9], [3.6, 11.5, 2.1]), st([3.6, .9, .9], [5.4, 5.2, 2.1]), st([1.3, 3.0, 2.1], [6.6, 4.6, 2.8]), st([1.2, 3.3, .4], [4.6, 4.3, .9], '#t'), st([12.9, .9, 1.0], [14.7, 2.6, 2.0])]
    hi = [st([0, 0, 0], [1.3, 16, 3.2]), st([14.7, 0, 0], [16, 16, 3.2]), st([1.3, 14.9, 0], [14.7, 16, 3.2]), st([1.3, 6.4, .9], [3.4, 14.9, 2.1]), st([3.4, 10.6, .9], [5.2, 14.9, 2.1]), st([5.2, 12.8, .9], [7.3, 14.9, 2.1]), st([1.3, 11.2, 2.1], [8.6, 12.6, 2.8]), st([1.2, 11.4, .4], [4.6, 12.4, .9], '#t')]
    model('door_broken_lower', B, lo); model('door_broken_upper', B, hi); W('blockstates/door_broken.json', {'multipart': [{'when': {'facing': f, 'half': h}, 'apply': {'model': f'{NS}:block/door_broken_{h}', **({'y': y} if y else {})}} for f, y in ROT.items() for h in ('lower', 'upper')]}); item('door_broken', 'door_broken_lower'); lang[f'block.{NS}.door_broken'] = 'Дверь выбита: коробка'
    leaf = [st([x, .5, z0], [x + 2.5, 1.7, z1], seed=i) for i, (x, z0, z1) in enumerate(((2, -9.5, 15.2), (4.6, -13.8, 15.2), (7.2, -14.2, 15.2), (9.8, -14.2, 15.2), (12.4, -14.2, 9.0)))] + [st([2.4, 1.7, z], [14.4, 2.5, z + 2.2]) for z in (-10.6, 8.4)] + [st([5.6, 1.7, -8.2], [7.8, 2.45, 8.4], seed=9), st([12.7, 1.7, -1.4], [13.5, 2.9, 1.6], '#t')]
    model('door_fallen', B, leaf); W('blockstates/door_fallen.json', {'variants': {f'facing={f}': {'model': f'{NS}:block/door_fallen', **({'y': y} if y else {})} for f, y in ROT.items()}}); item('door_fallen', 'door_fallen'); lang[f'block.{NS}.door_fallen'] = 'Дверь выбита: полотно на полу'
    # люк в подпол: закрытый и проломленный снизу
    ring = [st([12.2, .7, 7.1], [12.8, 1.1, 8.9], '#t'), st([13.6, .7, 7.1], [14.2, 1.1, 8.9], '#t'), st([12.8, .7, 7.1], [13.6, 1.1, 7.6], '#t'), st([12.8, .7, 8.4], [13.6, 1.1, 8.9], '#t')]; rim = [st([0, 0, 0], [16, .6, 1]), st([0, 0, 15], [16, .6, 16]), st([0, 0, 1], [1, .6, 15]), st([15, 0, 1], [16, .6, 15])]
    model('hatch', B, rim + [st([1.1, 0, 1.1 + 2.78 * i], [14.9, .55, 1.1 + 2.78 * i + 2.6], seed=i) for i in range(5)] + [st([2.4, .55, 1.4], [4, 1, 14.6]), st([10, .55, 1.4], [11.6, 1, 14.6])] + ring)
    dark = el([1, .04, 1], [15, .05, 15], {'up': face('#k', [0, 0, 16, 16])}); torn = [st([1.1, 0, 1.1], [14.9, .55, 3.7]), st([1.1, 0, 3.9], [4.8, .55, 6.4]), st([11.4, 0, 3.9], [14.9, .55, 6.4], seed=2), st([1.1, .1, 6.7], [6.4, .65, 9.2], rot=R([1.1, .1, 8], 'z', 22.5)), st([10.6, .1, 6.7], [14.9, .65, 9.2], rot=R([14.9, .1, 8], 'z', -45)), st([1.1, .1, 9.5], [5.2, .65, 12], rot=R([1.1, .1, 11], 'z', 45)), st([12.2, 0, 9.5], [14.9, .55, 12], seed=3), st([1.1, 0, 12.3], [14.9, .55, 14.9], seed=4)]
    model('hatch_torn', B, rim + [dark] + torn)
    for h, nm in (('hatch', 'Люк в подпол'), ('hatch_torn', 'Люк в подпол, выломан снизу')): W(f'blockstates/{h}.json', {'variants': {f'facing={f}': {'model': f'{NS}:block/{h}', **({'y': y} if y else {})} for f, y in ROT.items()}}); item(h, h); lang[f'block.{NS}.{h}'] = nm
