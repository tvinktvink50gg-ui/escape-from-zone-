"""Этап 5 карты: аномальные поля, места артефактов (вокруг аномалий их рождают выбросы) и скрытые радиационные пятна.
Правит готовые регионы на месте, постройки игроков не трогает.
python3 anom.py <папка region> <папка для изменённых регионов>
"""
import sys, os, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mca import World

SRC, DST = sys.argv[1], sys.argv[2]
W = World(SRC)
rnd = random.Random(1805)

NATURAL = {'grass_block', 'dirt', 'coarse_dirt', 'podzol', 'rooted_dirt', 'sand', 'mud', 'stone', 'andesite', 'tuff',
           'moss_block', 'clay', 'mossy_cobblestone', 'blackstone', 'mycelium', 'gravel'}
PLANTW = ('grass', 'fern', 'flower', 'poppy', 'dandelion', 'tulip', 'orchid', 'allium', 'bluet', 'daisy', 'cornflower',
          'lily', 'bush', 'sapling', 'mushroom', 'vine', 'snow', 'rose', 'peony', 'lilac', 'sunflower', 'sweet_berry',
          'stalflora', 'reed', 'cattail', 'carpet', 'moss_carpet', 'leaf_litter', 'pebble', 'branch', 'twig')
TREE = ('log', 'leaves', 'wood')

def nm(k): return k.split('[')[0].split(':', 1)[1] if k and ':' in k else (k or '')
def is_plant(k):
    n = nm(k); full = k.split('[')[0]
    return n not in NATURAL and n != 'grass_block' and (any(w in full for w in PLANTW))

def ground(x, z):
    """(y земли, блок) или None. Пропускает траву/цветы."""
    y = W.top(x, z)
    if y is None: return None
    for _ in range(4):
        k = W.get(x, y, z)
        if k == 'minecraft:air' or is_plant(k) or 'leaves' in k: y -= 1; continue
        return y, k
    return None

def natural_col(x, z, allow_water=False):
    g = ground(x, z)
    if not g: return True                 # густая крона
    n = nm(g[1])
    if n in NATURAL or any(t in n for t in TREE): return True
    return allow_water and n == 'water'

def spot_ok(x, z, r=4, wet=False):
    g = ground(x, z)
    if not g or nm(g[1]) not in NATURAL: return None
    y = g[0]; above = W.get(x, y + 1, z)
    if not (above == 'minecraft:air' or is_plant(above)): return None
    for dx in range(-r, r + 1, 2):
        for dz in range(-r, r + 1, 2):
            if not natural_col(x + dx, z + dz, allow_water=wet): return None
            gg = ground(x + dx, z + dz)
            if gg and abs(gg[0] - y) > (7 if wet else 4) and nm(gg[1]) != 'water': return None      # обрыв/постройка
    return y

placed_be = 0; placed = []           # (x,z,тип)
def put(x, y, z, key, be=False):
    global placed_be
    above = W.get(x, y + 1, z)
    if above and 'half=lower' in above: W.set(x, y + 2, z, 'minecraft:air')
    W.set(x, y + 1, z, key)
    if be:
        W.chunk(x, z).add_be({'id': (8, 'stalarts:anomaly'), 'x': (3, x), 'y': (3, y + 1), 'z': (3, z), 'keepPacked': (1, 0)})
        placed_be += 1

SCORCH = {'zharka': ['minecraft:coarse_dirt', 'minecraft:blackstone', 'minecraft:coarse_dirt'],
          'kissel': ['minecraft:mud'], 'steam': ['minecraft:mud', 'minecraft:coarse_dirt'],
          'voronka': ['minecraft:coarse_dirt'], 'karusel': ['minecraft:coarse_dirt'], 'myasorubka': ['minecraft:coarse_dirt', 'minecraft:rooted_dirt'],
          'electra': ['minecraft:gravel', 'minecraft:coarse_dirt'], 'trampoline': ['minecraft:coarse_dirt']}
def scorch(x, z, a):
    for _ in range(7):
        dx, dz = x + rnd.randint(-2, 2), z + rnd.randint(-2, 2)
        g = ground(dx, dz)
        if not g or nm(g[1]) not in ('grass_block', 'dirt', 'podzol', 'sand', 'coarse_dirt'): continue
        W.set(dx, g[0], dz, rnd.choice(SCORCH.get(a, ['minecraft:coarse_dirt'])))
        up = W.get(dx, g[0] + 1, dz)
        if up and is_plant(up):
            if 'half=lower' in up: W.set(dx, g[0] + 2, dz, 'minecraft:air')
            W.set(dx, g[0] + 1, dz, 'minecraft:dead_bush' if a == 'zharka' and rnd.random() < .5 else 'minecraft:air')

THEMES = {   # (основная, вторая, доля основной, заражение)
    'thermo': (['zharka'], ['steam', 'trampoline'], .75, 'thermo'),
    'electro': (['electra'], ['trampoline', 'voronka'], .7, 'rad'),
    'wet': (['kissel', 'steam'], ['karusel'], .8, 'bio'),
    'dark': (['karusel'], ['myasorubka', 'voronka'], .7, 'psy'),
    'grav': (['voronka', 'karusel'], ['trampoline', 'electra'], .75, 'rad'),
    'bubble': (['bubble'], ['voronka', 'karusel'], .5, 'psy'),
}

def field(cx, cz, theme, count, radius, contam_lv=1, wet=False):
    main, side, p, c = THEMES[theme]; got = []; myaso = 0
    for t in range(count * 30):
        if len(got) >= count: break
        ang = rnd.random() * math.tau; d = rnd.random() ** .6 * radius
        x, z = cx + round(math.cos(ang) * d), cz + round(math.sin(ang) * d)
        if any((x - a) ** 2 + (z - b) ** 2 < 16 for a, b in got): continue
        y = spot_ok(x, z, 3, wet)
        if y is None: continue
        a = rnd.choice(main) if rnd.random() < p else rnd.choice(side)
        if theme == 'dark' and count >= 8 and not got: a = 'myasorubka'
        if a == 'myasorubka':
            if myaso: a = 'karusel'
            myaso += 1
        scorch(x, z, a); put(x, y, z, 'stalarts:anomaly_' + a, be=True)
        got.append((x, z)); placed.append((x, z, a))
    if got and c:
        for i in range(1 + (count > 6) + (count > 10)):
            x, z = rnd.choice(got); x += rnd.randint(-3, 3); z += rnd.randint(-3, 3)
            y = spot_ok(x, z, 1, wet)
            if y is not None: put(x, y, z, 'stalzone:contam_%s[level=%d]' % (c, min(3, contam_lv + (i == 0 and count > 10))))
    return got

def sign(x, z, lines, rot):
    for t in range(30):
        y = spot_ok(x, z, 1)
        if y is not None: break
        x += rnd.randint(-2, 2); z += rnd.randint(-2, 2)
    else: return False
    put(x, y, z, 'minecraft:dark_oak_sign[rotation=%d,waterlogged=false]' % rot)
    msgs = [json.dumps({'text': s}, ensure_ascii=False) for s in (lines + ['', '', '', ''])[:4]]
    W.chunk(x, z).add_be({'id': (8, 'minecraft:sign'), 'x': (3, x), 'y': (3, y + 1), 'z': (3, z), 'keepPacked': (1, 0), 'is_waxed': (1, 1),
                          'front_text': (10, {'messages': (9, (8, msgs)), 'color': (8, 'red'), 'has_glowing_text': (1, 1)}),
                          'back_text': (10, {'messages': (9, (8, ['{"text":""}'] * 4)), 'color': (8, 'black'), 'has_glowing_text': (1, 0)})})
    return True

# --------------------------------------------------------------- именные поля
NAMED = [  # имя, центр, тема, аномалий, радиус, уровень заражения, у воды
    ('Пекло',          (710, 730),   'thermo', 14, 26, 2, False),
    ('Гроза',          (660, -620),  'electro', 12, 26, 1, False),
    ('Гнилая заводь',  (300, -250),  'wet',    10, 22, 2, True),
    ('Сырой овраг',    (-90, 790),   'wet',     8, 18, 1, True),
    ('Мясорубка',      (-560, -860), 'dark',   10, 22, 2, False),
    ('Карусели',       (-160, -220), 'grav',   12, 24, 1, False),
    ('Пузыри',         (140, 770),   'bubble',  7, 18, 1, False),
    ('Старое пожарище', (-870, -150), 'thermo',  9, 20, 1, False),
]
SITES = [(-320, -730, -20, -480), (-900, 150, -300, 680), (570, 300, 890, 630), (600, -330, 770, -180),
         (-730, -530, -600, -400), (60, 610, 210, 700)]
SPAWN = (-40, 75)
def far_from_sites(x, z, m):
    if math.hypot(x - SPAWN[0], z - SPAWN[1]) < 130: return False
    return all(not (a - m <= x <= c + m and b - m <= z <= d + m) for a, b, c, d in SITES)

report = []
for name, (cx, cz), th, n, r, lv, wet in NAMED:
    got = field(cx, cz, th, n, r, lv, wet)
    ok = sign(cx, cz + r + 6, ['ОСТОРОЖНО!', 'Аномальное поле', '«%s»' % name, 'Бросай болты'], 0) if got else False
    report.append('%-16s %5d %5d %-8s %2d аномалий%s' % (name, cx, cz, th, len(got), '' if ok else ' (без таблички)'))

# --------------------------------------------------------------- россыпь малых полей
def near_water(x, z, r=30):
    for a in range(0, 360, 45):
        g = ground(x + round(math.cos(math.radians(a)) * r), z + round(math.sin(math.radians(a)) * r))
        if g and nm(g[1]) == 'water': return True
    return False
def foresty(x, z):
    n = 0
    for dx in range(-8, 9, 4):
        for dz in range(-8, 9, 4):
            g = ground(x + dx, z + dz)
            if g and any(t in g[1] for t in TREE): n += 1
    return n >= 4

small = 0; tries = 0
centers = [(c[0], c[1]) for _, c, *_ in NAMED]
while small < 34 and tries < 4000:
    tries += 1
    x, z = rnd.randint(-880, 880), rnd.randint(-880, 880)
    if not far_from_sites(x, z, 35) or any(math.hypot(x - a, z - b) < 110 for a, b in centers): continue
    if spot_ok(x, z, 3, True) is None: continue
    if near_water(x, z): th = 'wet'
    elif x > 420 and z < -420: th = 'electro'
    elif foresty(x, z): th = 'dark' if rnd.random() < .5 else 'grav'
    else: th = rnd.choice(['grav', 'grav', 'electro', 'thermo'])
    got = field(x, z, th, rnd.randint(3, 6), 10, 1, th == 'wet')
    if len(got) >= 2: small += 1; centers.append((x, z))

# --------------------------------------------------------------- скрытые радиационные пятна
hot = 0; tries = 0
while hot < 60 and tries < 3000:
    tries += 1
    x, z = rnd.randint(-890, 890), rnd.randint(-890, 890)
    if not far_from_sites(x, z, 10): continue
    y = spot_ok(x, z, 1, True)
    if y is None: continue
    lv = 3 if rnd.random() < .07 else 2 if rnd.random() < .35 else 1
    put(x, y, z, 'stalzone:contam_rad[level=%d]' % lv); hot += 1
# радиационный «хвост» вдоль ж/д ветки завода и у военного лагеря
for (cx, cz, n) in [(730, 650, 8), (690, -250, 6)]:
    k = 0
    for t in range(200):
        if k >= n: break
        x, z = cx + rnd.randint(-90, 90), cz + rnd.randint(-40, 40)
        y = spot_ok(x, z, 1)
        if y is not None: put(x, y, z, 'stalzone:contam_rad[level=%d]' % rnd.choice([1, 1, 2])); k += 1; hot += 1

print('\n'.join(report))
print('малых полей:', small, '| аномалий всего:', placed_be, '| рад. пятен:', hot)
from collections import Counter; print(Counter(a for *_, a in placed))
json.dump([(x, z, a) for x, z, a in placed], open(os.path.join(os.path.dirname(os.path.abspath(DST)), 'anom_list.json'), 'w'))
print('изменено регионов:', W.write(DST))
