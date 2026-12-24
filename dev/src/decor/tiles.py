"""Блоки для карьера и промзоны: бесшовные картинки 128×128, модели, список tiles.json."""
import os, json, numpy as np, cv2
GEN = os.environ.get('DRES', '/home/claude/w/decor/res/assets/staldecor'); N = 128
def pn(s, o=3, seed=0, n=N, sy=None):
    """бесшовный шум: s клеток на картинку"""
    t = np.zeros((n, n), np.float32); a = 1; q = 0; r = np.random.default_rng(seed)
    for i in range(o):
        kx, ky = min(n, s * 2 ** i), min(n, (sy or s) * 2 ** i); g = r.random((ky, kx)).astype(np.float32); g = np.pad(g, 2, mode='wrap'); y = np.arange(n) * ky / n + 2; x = np.arange(n) * kx / n + 2; X, Y = np.meshgrid(x, y); t += a * cv2.remap(g, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_LINEAR); q += a; a *= .55
    return t / q
def col(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def mix(a, b, t): return a * (1 - t[..., None]) + b * t[..., None]
Y, X = np.mgrid[0:N, 0:N].astype(np.float32)
def base(c, seed, amp=.25, s=4, fine=.12): return col(c) * (1 + (pn(s, 4, seed) - .5) * 2 * amp + (pn(64, 2, seed + 9) - .5) * 2 * fine)[..., None]
def cracks(seed, k=3):
    r = np.random.default_rng(seed); m = np.zeros((N * 3, N * 3), np.float32)
    for _ in range(k):
        p = r.uniform(N, 2 * N, 2); a = r.uniform(0, 6.28)
        for _ in range(26): q = p + 7 * np.array([np.cos(a), np.sin(a)]); cv2.line(m, tuple(int(v) for v in p), tuple(int(v) for v in q), 1., 1, cv2.LINE_AA); p = q; a += r.normal() * .5
    return sum(m[i * N:(i + 1) * N, j * N:(j + 1) * N] for i in range(3) for j in range(3)).clip(0, 1)
T = {}
def tile(ru, snd='stone', kind='cube', var=1, rot=False, tex=None): 
    def w(f): T[f.__name__] = (f, ru, snd, kind, var, rot); return f
    return w
@tile('Асфальт', var=3, rot=True)
def asphalt(v): g = pn(96, 1, 40 + v); k = base('56554f', 20 + v, .12, 3, .2); k = mix(k, col('8a877d'), ss(.8, .86, g) * .7); return mix(k, col('2e2c28'), ss(.12, .06, g) * .6) * (1 - cracks(60 + v, 1 + v)[..., None] * (.55 if v else .0))
@tile('Асфальт разбитый', var=3, rot=True)
def asphalt_broken(v): k = asphalt(v); m = ss(.5, .56, pn(3, 4, 70 + v)); return mix(k * (1 - cracks(80 + v, 5)[..., None] * .7), base('6b5f4a', 90 + v, .3, 8, .3), m)
@tile('Грунтовая дорога', 'gravel', var=3, rot=True)
def dirt_road(v): g = pn(40, 2, 100 + v); return mix(base('6d5b42', 101 + v, .25, 4, .2), col('9b8d72'), ss(.62, .72, g) * .7)
@tile('Профнастил синий', 'metal')
def corr_blue(v, c='3f5c74', rs=.62): r = .5 + .5 * np.cos(X / N * 2 * np.pi * 8); sh = .72 + .4 * ss(.1, .9, r) - .2 * ss(.35, .5, r) * ss(.65, .5, r); k = base(c, 110, .14) * sh[..., None]; st = pn(24, 2, 111, sy=2); return mix(k, col('6b4024') * (.7 + pn(32, 2, 112) * .7)[..., None] * sh[..., None], ss(rs, rs + .14, st * .6 + pn(4, 3, 113) * .4))
@tile('Профнастил серый', 'metal')
def corr_gray(v): return corr_blue(v, '8a8c86', .6)
@tile('Профнастил ржавый', 'metal')
def corr_rust(v): return corr_blue(v, '7a7468', .42)
@tile('Бетонная панель', var=2)
def panel(v): k = base('96928a', 120 + v, .12, 4, .1); st = pn(20, 2, 121 + v, sy=2); k = mix(k, k * .66, ss(.6, .8, st)); d = np.minimum(np.minimum(X, N - 1 - X), np.minimum(Y, N - 1 - Y)); return k * (1 - .55 * ss(2.4, .6, d) + .12 * ss(3, 3.5, d) * ss(6, 4.5, d))[..., None]
@tile('Бетон грязный', var=3, rot=True)
def concrete_dirty(v): k = base('86827a', 130 + v, .2, 3, .1); return mix(k, k * .6, ss(.55, .75, pn(5, 4, 135 + v))) * (1 - cracks(138 + v, v)[..., None] * .5)
@tile('Бетонный пол', var=3, rot=True)
def floor_concrete(v): k = base('75726b', 140 + v, .16, 4, .08); k = mix(k, col('4a4236'), ss(.6, .72, pn(3, 3, 145 + v)) * .55); return k * (1 - cracks(148 + v, 1)[..., None] * .4)
def bricks(c1, c2, mort, seed, rows=8, per=4, dirt=.4):
    h = N / rows; w = N / per; j = (Y // h).astype(int); x = (X + (j % 2) * w / 2) % N; i = (x // w).astype(int); fx, fy = x % w, Y % h; r = np.random.default_rng(seed); t = r.random((rows, per))[j, i]; k = col(c1) * (1 - t[..., None]) + col(c2) * t[..., None]; k = k * (.82 + pn(48, 2, seed + 1) * .36)[..., None]; e = np.minimum(np.minimum(fx, w - fx), np.minimum(fy, h - fy)); m = ss(1.6, .9, e + (pn(64, 1, seed + 2) - .5)); k = k * (1 - .25 * ss(3, 1.6, e))[..., None]; k = mix(k, col(mort) * (.8 + pn(64, 1, seed + 3) * .3)[..., None], m); return mix(k, col('4a4236'), ss(.5, .8, pn(4, 4, seed + 4)) * dirt)
@tile('Кирпич красный', var=2)
def brick_red(v): return bricks('6b3b2d', '835140', '8b8478', 150 + v * 7)
@tile('Кирпич силикатный', var=2)
def brick_white(v): return bricks('b5b0a2', 'a39d8c', '7d786d', 170 + v * 7)
@tile('Стена: зелёная краска', var=2)
def wall_green(v, c='61705a'): k = base(c, 180 + v, .1, 3, .05); p = ss(.66, .7, pn(5, 4, 185 + v)); k = mix(k, base('9a958a', 187 + v, .15), p); return k * (1 - .35 * ss(.0, .04, p) * ss(.3, .05, p))[..., None]
@tile('Стена: синяя краска', var=2)
def wall_blue(v): return wall_green(v, '566c78')
@tile('Стена: побелка', var=2)
def wall_white(v): k = base('b7b3a7', 190 + v, .1, 3, .05); st = pn(16, 2, 191 + v, sy=2); k = mix(k, k * [.8, .74, .6], ss(.62, .82, st) * .8); return mix(k, base('8b867b', 193 + v), ss(.72, .75, pn(5, 4, 194 + v)))
@tile('Плитка метлахская')
def tile_floor(v): c = ((X // 32 + Y // 32) % 2); k = mix(base('8a6b45', 200, .12), base('6a4030', 201, .12), c); e = np.minimum(np.minimum(X % 32, 32 - X % 32), np.minimum(Y % 32, 32 - Y % 32)); return mix(k * (.85 + pn(32, 2, 203) * .3)[..., None], col('4d473d'), ss(1.4, .7, e) + ss(.6, .8, pn(4, 3, 202)) * .4)
@tile('Кафель белый')
def tile_wall(v): k = base('b5b8ae', 210, .06, 4, .04); e = np.minimum(np.minimum(X % 32, 32 - X % 32), np.minimum(Y % 32, 32 - Y % 32)); r = np.random.default_rng(3).random((4, 4))[(Y // 32).astype(int), (X // 32).astype(int)]; k = mix(k * (.93 + r * .1)[..., None], col('8b867b'), (r > .93).astype(np.float32)); return mix(k, col('6a655a'), ss(1.3, .6, e)) * (1 - .3 * ss(.6, .85, pn(4, 4, 212)))[..., None]
@tile('Глина жёлтая', 'gravel', var=3, rot=True)
def clay_yellow(v): return mix(base('9a7a48', 220 + v, .2, 5, .15), base('7d5f38', 224 + v), ss(.5, .7, pn(6, 4, 226 + v)))
@tile('Глина серая', 'gravel', var=3, rot=True)
def clay_gray(v): return mix(base('7f7c72', 230 + v, .16, 5, .1), base('66635b', 234 + v), ss(.5, .7, pn(6, 4, 236 + v)))
@tile('Песок бурый', 'sand', var=3, rot=True)
def sand_brown(v): return base('a58a5e', 240 + v, .14, 4, .16)
@tile('Бурый уголь', var=3, rot=True)
def lignite(v): k = base('2e2925', 250 + v, .35, 8, .3); return mix(k, col('55504a'), ss(.7, .8, pn(24, 3, 254 + v)) * .6)
@tile('Известняк', var=3, rot=True)
def limestone(v): k = base('a39c88', 260 + v, .16, 5, .1); k = mix(k, k * .7, ss(.55, .7, pn(4, 4, 264 + v))); return k * (1 - cracks(268 + v, 3)[..., None] * .45)
@tile('Щебень', 'gravel', var=3, rot=True)
def crushed(v): r = np.random.default_rng(270 + v); p = r.uniform(0, N, (260, 2)); d = np.full((N, N), 1e9, np.float32); s = np.full((N, N), 1e9, np.float32); q = np.zeros((N, N)); 
@tile('Решётчатый настил', 'metal', 'grate')
def grate(v): a = ((X % 16 < 4) | (Y % 32 < 5)).astype(np.float32); k = base('6f6a60', 280, .15); k = mix(k, col('6b4024'), ss(.55, .75, pn(6, 3, 281)) * .8); return np.dstack([k, a])
@tile('Перила', 'metal', 'rail')
def railing(v): k = base('a5832f', 290, .12); return mix(k, col('5a3320'), ss(.6, .7, pn(8, 4, 291)))
@tile('Шпалы и рельсы', 'metal', 'track')
def rails(v): k = base('6a665c', 295, .2); return mix(k, col('6b4024'), ss(.45, .7, pn(6, 3, 296)))
def _crushed(v):
    r = np.random.default_rng(270 + v); p = r.uniform(0, N, (300, 2)); t = r.random(300); best = np.full((N, N), 1e9, np.float32); sec = best.copy(); idx = np.zeros((N, N), int)
    for i, (a, b) in enumerate(p): dx = np.abs(X - a); dx = np.minimum(dx, N - dx); dy = np.abs(Y - b); dy = np.minimum(dy, N - dy); d = np.hypot(dx, dy); n = d < best; sec = np.where(n, best, np.minimum(sec, d)); idx[n] = i; best = np.minimum(best, d)
    return (col('8b867a') * (.72 + t[idx] * .4)[..., None]) * (.5 + .5 * ss(.3, 3, sec - best))[..., None] * (.9 + pn(64, 1, 3) * .2)[..., None]
T['crushed'] = (_crushed,) + T['crushed'][1:]
if __name__ == '__main__':
    for d in ('textures/block/t', 'models/block', 'models/item', 'blockstates'): os.makedirs(f'{GEN}/{d}', exist_ok=True)
    out = []; W = lambda p, o: json.dump(o, open(f'{GEN}/{p}.json', 'w'))
    for n, (f, ru, snd, kind, var, rot) in T.items():
        for v in range(var): im = np.clip(f(v), 0, 1); im = im if im.shape[2] == 4 else im; cv2.imwrite(f'{GEN}/textures/block/t/{n}{v or ""}.png', (im[..., [2, 1, 0] + ([3] if im.shape[2] == 4 else [])] * 255 + .5).astype(np.uint8))
        t = f'staldecor:block/t/{n}'; out.append(dict(id=n, ru=ru, snd=snd, kind=kind))
        if kind == 'cube':
            L = []
            for v in range(var): W(f'models/block/{n}{v or ""}', {'parent': 'minecraft:block/cube_all', 'textures': {'all': t + (str(v) if v else '')}}); L += [dict(model=f'staldecor:block/{n}{v or ""}', **({'y': y} if y else {})) for y in ((0, 90, 180, 270) if rot else (0,))]
            W(f'blockstates/{n}', {'variants': {'': L}})
        elif kind == 'grate':
            fc = {k: dict(texture='#t', uv=[0, 0, 16, 16]) for k in ('up', 'down')}; fc.update({k: dict(texture='#t', uv=[0, 0, 16, 2]) for k in ('north', 'south', 'east', 'west')}); W(f'models/block/{n}', {'parent': 'minecraft:block/block', 'render_type': 'minecraft:cutout_mipped', 'ambientocclusion': False, 'textures': {'t': t, 'particle': t}, 'elements': [{'from': [0, 14, 0], 'to': [16, 16, 16], 'faces': fc}]}); W(f'blockstates/{n}', {'variants': {'': {'model': f'staldecor:block/{n}'}}})
        elif kind == 'rail':
            bx = lambda a, b: {'from': a, 'to': b, 'faces': {k: dict(texture='#t', uv=[0, 0, max(1, min(16, b[i] - a[i])), max(1, b[j] - a[j])]) for k, i, j in (('north', 0, 1), ('south', 0, 1), ('east', 2, 1), ('west', 2, 1), ('up', 0, 2), ('down', 0, 2))}}
            W(f'models/block/{n}_post', {'textures': {'t': t, 'particle': t}, 'elements': [bx([7.4, 0, 7.4], [8.6, 18, 8.6])]}); W(f'models/block/{n}_side', {'textures': {'t': t, 'particle': t}, 'elements': [bx([7.5, 17, 0], [8.5, 18, 8]), bx([7.6, 9, 0], [8.4, 9.8, 8]), bx([7.8, 0, 0], [8.2, 2.4, 8])]}); W(f'blockstates/{n}', {'multipart': [{'apply': {'model': f'staldecor:block/{n}_post'}}] + [{'when': {d: 'true'}, 'apply': {'model': f'staldecor:block/{n}_side', 'y': y}} for d, y in (('north', 0), ('east', 90), ('south', 180), ('west', 270))]}); W(f'models/item/{n}', {'parent': 'minecraft:item/generated', 'textures': {'layer0': t}}); continue
        elif kind == 'track':
            wd = {'w': 'minecraft:block/dark_oak_log', 't': t, 'g': 'staldecor:block/t/crushed', 'particle': t}; e = lambda a, b, x, uv=None: {'from': a, 'to': b, 'faces': {k: dict(texture=x, uv=[0, 0, 16, max(1, b[1] - a[1])] if k not in ('up', 'down') else [0, 0, 16, max(2, b[2] - a[2])] if x == '#w' else [0, 0, 16, 16]) for k in ('north', 'south', 'east', 'west', 'up')}}
            W(f'models/block/{n}', {'parent': 'minecraft:block/block', 'textures': wd, 'elements': [e([0, 0, 0], [16, 2, 16], '#g'), e([0, 2, 2], [16, 4, 6], '#w'), e([0, 2, 10], [16, 4, 14], '#w')]}); W(f'models/block/{n}_l', {'parent': 'minecraft:block/block', 'textures': wd, 'elements': [e([0, 0, 0], [16, 2, 16], '#g'), e([0, 2, 2], [16, 4, 6], '#w'), e([0, 2, 10], [16, 4, 14], '#w'), e([7, 4, 0], [9.5, 7, 16], '#t')]}); W(f'blockstates/{n}', {'variants': {f'axis={a},rail={r}': dict(model=f'staldecor:block/{n}' + ('_l' if r == 'true' else ''), **({'y': 90} if a == 'x' else {})) for a in 'xz' for r in ('true', 'false')}})
        W(f'models/item/{n}', {'parent': f'staldecor:block/{n}'})
    for n, ru in (('asphalt', 'Асфальт'), ('asphalt_broken', 'Асфальт разбитый'), ('dirt_road', 'Грунтовая дорога'), ('crushed', 'Щебень')):      # слои 1/8 блока — плавный уклон дорог
        out.append(dict(id=n + '_layer', ru=ru + ', слой', snd=T[n][2], kind='layer')); vs = {}
        for k in range(1, 9):
            L = []
            for v in range(3): tx = f'staldecor:block/t/{n}{v or ""}'; hh = k * 2; sd = {f: dict(uv=[0, 16 - hh, 16, 16], texture='#t', cullface=f) for f in ('north', 'south', 'west', 'east')}; W(f'models/block/{n}_layer{k}_{v}', {'ambientocclusion': False, 'textures': {'t': tx, 'particle': tx}, 'elements': [{'from': [0, 0, 0], 'to': [16, hh, 16], 'shade': False, 'faces': {'up': dict(uv=[0, 0, 16, 16], texture='#t'), 'down': dict(uv=[0, 0, 16, 16], texture='#t', cullface='down'), **sd}}]}); L += [dict(model=f'staldecor:block/{n}_layer{k}_{v}', **({'y': y} if y else {})) for y in (0, 90, 180, 270)]
            vs[f'layers={k}'] = L
        W(f'blockstates/{n}_layer', {'variants': vs}); W(f'models/item/{n}_layer', {'parent': f'staldecor:block/{n}_layer2_0'})
    json.dump(out, open(f'{GEN}/tiles.json', 'w'), ensure_ascii=False); ims = [cv2.resize(cv2.imread(f'{GEN}/textures/block/t/{n}.png'), (160, 160), interpolation=cv2.INTER_NEAREST) for n in T]; ims += [ims[0] * 0] * (-len(ims) % 9); cv2.imwrite('/tmp/tiles.jpg', np.concatenate([np.concatenate(ims[i:i + 9], 1) for i in range(0, len(ims), 9)]))
