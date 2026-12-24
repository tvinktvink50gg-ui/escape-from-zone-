"""Карьер «Глинище»: python3 gen.py <папка мода> → data/…/region, entities, raid.json, карта."""
from site_ import *
sys.path[:0] = [D + '/../village']
OUT_ = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/w/quarry/out'
q = Q(3); I = make(q); s = Site(q, I); r = s.r; G0 = 100
def dec(i, x, z, yaw=0, y=None, dy=0, m=True, strict=True): Y_ = (s.y(x, z) + 1 if y is None else y) + dy; return s.at(i, x, Y_, z, yaw, strict, m, y is None)
def yard(x0, z0, x1, z1, blk, y=G0): q.fill(x0, y, z0, x1, y, z1, blk); s.mark(x0, z0, x1, z1, 0)
def fence(pts, gaps=(), miss=.05, i='fence_po2', w=2.5 * S_):
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        L_ = math.hypot(xb - xa, zb - za); n = int(L_ / w); ux, uz = (xb - xa) / L_, (zb - za) / L_; yaw = 0 if abs(ux) > .5 else 90
        for k in range(n):
            t = (k + .5) * w; x, z = xa + ux * t, za + uz * t
            if any(a <= x <= c and b <= z <= d for a, b, c, d in gaps) or r.random() < miss: continue
            y = min(s.y(x + ux * d_, z + uz * d_) for d_ in (-1.2, 0, 1.2)); dec(i, x, z, yaw, y + 1, m=False); s.mark(int(x) - 1, int(z) - 1, int(x) + 1, int(z) + 1, 0)
AS = [T('asphalt')] * 5 + [T('asphalt_broken')] * 2
# ================================================================ промплощадка
def industry():
    x0, z0, x1, z1 = IND; yard(x0 + 3, z0 + 3, x1 - 3, z1 - 3, [T('dirt_road')] * 3 + ['coarse_dirt'] * 2 + [T('crushed')]); [yard(*b, AS) for b in ((252, 206, 264, 420), (180, 352, 332, 362), (180, 294, 332, 304), (180, 254, 332, 262), (272, 352, 332, 414), (184, 398, 252, 416))]
    fence([(x0, z1), (x0, z0), (x1, z0), (x1, z1), (x0, z1)], gaps=((250, z1 - 3, 266, z1 + 3), (x1 - 3, 291, x1 + 3, 307)))
    # АБК
    s.office(186, 372, 236, 394, G0, 3, 'brick_white', 'АБК', ['cab', 'lock', 'boss', 'eat', 'cab', 'med', 'store', 'cab', 'wc', 'ctrl', 'lock', 'empty', 'cab'], 's')
    # гараж БелАЗов
    s.hall(276, 312, 328, 350, G0, 13, 'corr_blue', gates=(('s', 286, 9, 8), ('s', 302, 9, 8), ('s', 318, 9, 8))); dec('belaz', 286, 330, 0, 101); dec('belaz', 302.5, 329, 0, 101); dec('dozer', 318, 327, 0, 101); rm = (277, 313, 327, 349); s.furnish(rm, 101, ['workbench', 'workbench', 'rack_parts', 'rack_parts', 'rack_boxes', 'drill', 'gas', 'fire_shield', 'jerrycans', 'barrels', 'tires', 'tires', 'barrel_rust', 'cable_reel', 'crate']); [s.boxwall(b, rm, 101) for b in ('toolbox', 'toolbox', 'locker', 'gun_crate')]
    # мехцех
    s.hall(184, 310, 244, 342, G0, 10, 'brick_red', gates=(('e', 326, 7, 6), ('w', 326, 5, 5))); [(dec('lathe_m', 192 + i * 9, 317, 0, 101), dec('lathe_m', 192 + i * 9, 335, 180, 101)) for i in range(4)]; dec('drill', 230, 317, 0, 101); dec('drill', 233, 317, 0, 101); dec('pallet_crates', 214, 326, 0, 101); dec('beams', 204, 326, 90, 101); dec('barrels', 236, 336, 0, 101); rm = (185, 311, 243, 341); s.furnish(rm, 101, ['workbench'] * 5 + ['rack_parts', 'rack_parts', 'rack_boxes', 'switchgear', 'fire_shield', 'gas', 'lockers3', 'lockers3', 'generator', 'crate', 'crate']); [s.boxwall(b, rm, 101) for b in ('toolbox', 'toolbox', 'toolbox', 'locker', 'cabinet')]
    # котельная и труба
    s.hall(186, 266, 210, 286, G0, 9, 'brick_red', gates=(('s', 198, 4, 4),)); [dec('tank_h', 192 + i * 7, 273, 0, 101) for i in range(3)]; rm = (187, 267, 209, 285); s.furnish(rm, 101, ['pump', 'pump', 'switchgear', 'workbench', 'barrel_rust', 'console']); cx, cz = 217, 272; s.pad(cx - 4, cz - 4, cx + 4, cz + 4, G0, T('concrete_dirty'), 50)
    for yy in range(101, 146):
        rad = 3.4 - (yy - 101) * .028
        for a in range(-4, 5):
            for b in range(-4, 5): d = math.hypot(a, b); (q.set(cx + a, yy, cz + b, T('brick_red') if (yy - 101) // 5 % 2 or yy < 126 else T('brick_white')) if rad - 1.1 < d <= rad else None)
        q.set(cx + 4 if yy < 112 else cx + 3 if yy < 146 else 0, yy, cz, 'ladder', facing='east') if q.get(cx + (3 if yy < 112 else 2), yy, cz) else None
    # подстанция
    yard(222, 266, 246, 288, T('crushed')); fence([(221, 289), (221, 265), (247, 265), (247, 289), (221, 289)], ((231, 287, 237, 291),), 0, 'picket', 2.23 * S_) if False else None; [dec('transformer', 227 + i * 7, 271, 0) for i in range(3)]; [dec('switchgear', 226 + i * 3, 283, 180) for i in range(4)]; [dec('power_pole', 224 + i * 16, 289, 0) for i in range(2)]; dec('sign_radiation', 247, 280, 90) if False else None
    # склад и контейнеры
    s.hall(278, 266, 328, 288, G0, 8, 'corr_rust', gates=(('s', 290, 6, 5), ('s', 314, 6, 5))); rm = (279, 267, 327, 287); [dec('rack_boxes' if (i + j) % 2 else 'rack_parts', 283 + i * 2.4, 272 + j * 5, 0, 101) for i in range(16) for j in range(2) if r.random() < .85]; s.furnish(rm, 101, ['pallet_bags', 'pallet_crates', 'crate', 'crate', 'barrels', 'pallet', 'fire_shield', 'desk_crt']); [s.boxwall(b, rm, 101) for b in ('gun_crate', 'toolbox', 'duffel')]
    for k, (x, z, a, i) in enumerate(((190, 216, 90, 'container'), (190, 220, 90, 'container_open'), (200, 216, 90, 'container'), (200, 228, 0, 'container'), (204, 228, 0, 'container_open'), (214, 220, 90, 'container'), (222, 232, 0, 'container_open'), (230, 218, 90, 'container'))): dec(i, x, z, a)
    dec('container', 190, 216, 90, 101 + 2.625); dec('container', 200, 228, 0, 101 + 2.625); [dec(i, x, z, a) for i, x, z, a in (('pallet_crates', 212, 230, 0), ('pallet', 215, 234, 30), ('barrels', 236, 226, 0), ('pipes', 236, 238, 0), ('beams', 229, 240, 0), ('cable_reel', 218, 242, 20), ('cable_reel', 221, 243, 70), ('rings', 188, 240, 0), ('fbs_stack', 196, 243, 0))]
    # ГСМ
    yard(286, 208, 332, 250, T('concrete_dirty')); [dec('tank_h', 294 + i * 6, 216, 0) for i in range(5)]; [dec(i, x, z, a) for i, x, z, a in (('barrel_red', 290, 232, 0), ('barrel_red', 291.2, 232.4, 0), ('barrel_blue', 290.4, 233.3, 0), ('pump', 300, 228, 0), ('pump', 306, 228, 0), ('fire_shield', 324, 230, 180), ('barrels', 328, 226, 0), ('zil131', 312, 240, 90))]
    # двор
    [dec(i, x, z, a) for i, x, z, a in (('zil131_tent', 268, 378, 0), ('zil131_wreck', 292, 372, 80), ('paz672', 246, 406, 270), ('uaz469', 240, 402, 180), ('volga_black', 232, 402, 175), ('mosk_green', 226, 403, 185), ('belaz', 312, 384, 200), ('dozer', 288, 398, 130), ('bukhanka', 262, 300, 100), ('tires', 330, 340, 0), ('gravel_pile', 300, 400, 0), ('gravel_pile', 304, 402, 40), ('fbs', 270, 340, 90), ('jersey', 256, 414, 0), ('jersey', 261, 416, 10), ('sign_quarry', 268, 424, 180), ('dumpster', 240, 372, 90), ('bench', 206, 400, 0), ('bench', 214, 400, 0), ('generator', 248, 330, 90), ('conveyor', 268, 244, 0), ('barrel_rust', 250, 312, 0), ('pallet_bags', 268, 292, 0), ('sandbags', 252, 417, 180))]
    [dec('lamp_post', x, z, a) for x, z, a in ((250, 370, 90), (266, 330, 270), (250, 290, 90), (266, 250, 270), (250, 214, 90), (300, 364, 0), (210, 364, 0), (230, 306, 180))]
# ================================================================ фабрика, галерея, станция
def plant():
    for k in range(14):
        zc, y0 = 430 - 7 - 14 * k, 61 + 3.5 * k; s.at('gallery', 430.5, y0, zc, 0, False); zz = 430 - 14 * k; gy = s.y(430, zz) + 1
        for j in range(int((y0 - gy) // 5)): s.at('trestle', 430.5, y0 - .1 - 5 * (j + 1), zz, 0, False)
        s.mark(424, zc - 8, 437, zc + 8, 0)
    x0, z0, x1, z1 = 412, 202, 448, 233; s.pad(x0 - 1, z0 - 1, x1 + 1, z1 + 1, G0, T('concrete_dirty'), 50)
    for f, (a, b) in enumerate(((100, 110), (110, 119), (119, 128))):
        q.shell(x0, a + 1, z0, x1, b, z1, T('panel') if f == 0 else T('corr_gray')); q.fill(x0 + 1, a, z0 + 1, x1 - 1, a, z1 - 1, T('floor_concrete') if f == 0 else 'air'); [q.fill(x, a + 1, z, x, b, z, T('concrete_dirty')) for x in (x0, 421, 430, 439, x1) for z in (z0, z1)]
        if f: [q.set(x, a, z, T('grate')) for x in range(x0 + 1, x1) for z in range(z0 + 1, z1) if not (418 <= x <= 424 and 210 <= z <= 224) and r.random() > .015]; [q.fill(x, a - 1, z0 + 1, x, a - 1, z1 - 1, T('railing')) for x in (421, 430, 439)] if False else None
        s.windows(x0, z0, x1, z1, b - 4, b - 2, 5, 3, .45)
    q.fill(x0, 129, z0, x1, 129, z1, T('corr_rust')); q.shell(x0, 129, z0, x1, 130, z1, T('panel')); [q.set(x, 129, z, 0) for x in range(x0 + 2, x1 - 2) for z in range(z0 + 2, z1 - 2) if r.random() < .02]
    # проёмы: галерея, ворота, выход на бункеры
    q.fill(428, 111, z1, 433, 114, z1, 0); q.fill(424, 101, z1, 430, 106, z1, 0); q.fill(x0, 101, 212, x0, 105, 217, 0); q.fill(428, 113, z0, 433, 116, z0, 0)
    # лестницы внутри: 101 → 110 → 119
    for (a, b), z in (((100, 110), 205), ((110, 119), 209)):
        n = b - a
        for i in range(n): q.fill(x1 - 4 - i, a + 1 + i, z, x1 - 4 - i, a + 1 + i, z + 1, 'stalunder:concrete_stairs', facing='west', half='bottom', shape='straight'); q.fill(x1 - 4 - i, a + 2 + i, z, x1 - 4 - i, min(b + 3, a + 5 + i), z + 1, 0)
        [q.set(x1 - 4 - i, a + 2 + i, z + 2 if z == 209 else z - 1, T('railing'), east=True, west=True) for i in range(n)]
    for x in range(417, 426): [q.set(x, a + 1, z, T('railing'), east=x < 425, west=x > 417) for a in (110, 119) for z in (209, 225)]
    for z in range(210, 225): [q.set(x, a + 1, z, T('railing'), north=True, south=True) for a in (110, 119) for x in (417, 425)]
    [q.fill(429, 111, 205 - k, 432, 111 + k, 205 - k, 'stalunder:concrete_stairs', facing='north', half='bottom', shape='straight') for k in (0,)]; q.fill(429, 111, 204, 432, 111, 203, T('concrete_dirty')); q.fill(429, 112, 204, 432, 112, 204, 'stalunder:concrete_stairs', facing='north', half='bottom', shape='straight'); q.fill(429, 112, 203, 432, 112, 202, T('concrete_dirty'))
    # дробилка: бетонный стол, воронка, привод
    q.fill(418, 101, 211, 424, 103, 223, T('concrete_dirty')); [q.shell(418 + k // 3, 104 + k, 211 + k // 3, 424 - k // 3, 104 + k, 223 - k // 3, T('corr_rust')) for k in range(0, 5)]; q.fill(420, 101, 211, 422, 102, 223, 0); [dec('conveyor', 421.5, z, 0, 101, strict=False) for z in (212.5, 217, 221.5)]
    [dec(i, x, z, a, y) for i, x, z, a, y in (('conveyor', 436, 216, 0, 101), ('conveyor', 436, 220.5, 0, 101), ('generator', 432, 226, 90, 101), ('console', 443, 222, 270, 120), ('rack19', 446, 219, 270, 120), ('desk_crt', 443, 228, 180, 120), ('armchair_office', 443, 226, 180, 120), ('switchgear', 446, 230, 270, 101), ('switchgear', 446, 227, 270, 101), ('pump', 414.5, 206, 90, 101), ('barrels', 415, 228, 0, 101), ('workbench', 440, 231.4, 180, 101), ('gas', 414, 222, 90, 101))]; [s.boxwall(b, (413, 203, 447, 232), y) for b, y in (('toolbox', 101), ('locker', 101), ('pc_case', 120), ('cabinet', 120), ('toolbox', 111))]
    # бункеры над путями
    s.at('gallery', 430.5, 113, 202 - 8, 0, False); X0, Z0, X1, Z1 = 416, 176, 446, 186
    s.pad(X0 - 2, Z0 - 4, X1 + 2, Z0 - 1, G0, T('crushed'), 4); [q.fill(x, 101, z, x + 1, 109, z, T('concrete_dirty')) for x in (X0, X0 + 10, X1 - 11, X1 - 1) for z in (Z0, Z1)]; q.fill(X0, 110, Z0, X1, 110, Z1, T('concrete_dirty')); q.shell(X0, 111, Z0, X1, 121, Z1, T('corr_blue')); q.fill(X0, 122, Z0, X1, 122, Z1, T('corr_gray')); q.fill(429, 116, Z1, 432, 119, Z1, 0); q.fill(X0 + 1, 115, Z0 + 1, X1 - 1, 115, Z1 - 1, T('grate')); [(q.fill(x, 110, 180, x + 3, 110, 182, 0), q.shell(x - 1, 109, 179, x + 4, 109, 183, T('corr_rust')), q.fill(x, 111, 180, x + 3, 114, 182, 0)) for x in (421, 430, 438)]; [q.fill(x, 111, Z0 + 1, x, 114, Z1 - 1, T('corr_rust')) for x in (426, 436)]
    [q.set(X1 + 1, yy, 181, 'ladder', facing='east') for yy in range(101, 116)]; q.fill(X1, 116, 181, X1, 117, 181, 0)
    # пути
    for zc in (181, 189):
        for x in range(0, 640 if zc == 181 else 560):
            if zc == 189 and x < 210: continue
            for dz in (-1, 0, 1):
                y = 100; q.fill(x, y + 1, zc + dz, x, y + 6, zc + dz, 0) if q.get(x, y + 2, zc + dz) not in q.soft and x < 170 else None; q.set(x, y + 1, zc + dz, T('rails', axis='x', rail=dz != 0))
    s.mark(0, 176, 640, 193, 0); [s.q.put('gondola', x, 102, z, 90, (0, -9, 0), False) for x, z in ((424, 181), (440, 181), (456, 181), (408, 181), (360, 181), (500, 189), (516, 189), (532, 189), (300, 189), (240, 181))]
    # станция
    s.hall(350, 198, 374, 212, G0, 6, 'brick_white', gates=(('s', 362, 3, 3), ('n', 362, 3, 3)), roof='corr_rust'); rm = (351, 199, 373, 211); s.furnish(rm, 101, ['bench', 'bench', 'desk_crt', 'radio', 'wardrobe', 'burzhuika', 'cot_bare', 'crate']); [s.boxwall(b, rm, 101) for b in ('duffel', 'cabinet')]; yard(340, 194, 384, 197, T('concrete_dirty'), 101); [dec('lamp_post', x, 193, 180, 101) for x in (344, 364, 384)]
# ================================================================ карьер
def pit():
    ex = s.at('excavator', 555.5, 61, 392.5, 180, False); print('экскаватор', ex, len(q.form('excavator', 180, (0, 0, 0)))); s.mark(520, 325, 640, 455, 0); [dec('conveyor', 440 + i * 4.48, 446.5, 90, 61) for i in range(31)]
    for t, dd, i, a in ((140, 14, 'belaz', 40), (100, 20, 'belaz', 95), (55, 41, 'zil131', 130), (25, 58, 'belaz', 150), (200, 15, 'uaz469_wreck', 20), (250, 40, 'dozer', 10), (300, 14, 'zil131_wreck', 60), (330, 42, 'bukhanka_wreck', 300), (120, 70, 'dozer', 80), (170, 75, 'belaz', 200), (220, 66, 'zil131_kung', 110), (215, 72, 'generator', 20), (225, 75, 'floodlight', 200), (240, 64, 'container', 60), (195, 64, 'container_open', 0), (190, 70, 'barrels', 0), (186, 68, 'crate', 0), (182, 64, 'fbs_stack', 0), (75, 72, 'pump', 0), (150, 80, 'gravel_pile', 0), (155, 86, 'gravel_pile', 30), (110, 90, 'gravel_pile', 0), (285, 40, 'cable_reel', 0), (292, 41, 'pipes', 0), (260, 15, 'power_pole', 0), (290, 15, 'power_pole', 0), (230, 15, 'power_pole', 0), (315, 15, 'power_pole', 0), (340, 16, 'power_pole', 0), (205, 40, 'conveyor', 10), (210, 42, 'conveyor', 40)):
        x, z = ring(t, dd); a = round(a / 5) * 5; dec(i, x, z, a) or dec(i, x + 3, z + 2, a) or dec(i, x - 3, z - 3, a)
    x, z = ring(208, 72); s.furn = None; [s.lootp(*(lambda p: (p[0], s.y(*p) + 1, p[1]))((round(ring(t, dd)[0]), round(ring(t, dd)[1]))), c) for t, dd, c in ((196, 66, 'garage'), (214, 74, 'tools'), (240, 60, 'food'), (150, 72, 'garage'))]
# ================================================================ деревня
def village():
    import re; src = open(D + '/../village/gen_village.py').read().replace("os.path.expanduser('~/w/map18')", repr(D + '/../map18')); m = {'__name__': 'gv', '__file__': D + '/../village/gen_village.py'}; exec(compile(src, 'gv', 'exec'), m); hata, plan, _rot, _rotp = m['hata'], m['plan'], m['_rot'], m['_rotp']; looks = list(m['LOOKS'])
    KIT = {'кухня': ['stove_gas', 'fridge', 'kitchen', 'table_kitchen', 'stool', 'oven'], 'горница': ['sofa', 'tv', 'wall_unit', 'armchair', 'carpet_wall', 'radio_home', 'chair'], 'спальня': ['bed', 'wardrobe', 'carpet_wall', 'chair'], 'детская': ['cot', 'wardrobe', 'stool'], 'сени': ['wardrobe', 'crate', 'barrel_blue', 'bench'], 'кабинет': ['desk_crt', 'chair', 'wardrobe', 'safe', 'armchair'], 'магазин': ['food_shelf', 'food_shelf', 'fridge', 'table_kitchen', 'food_shelf'], 'подсобка': ['rack_boxes', 'crate', 'crate', 'pallet_crates'], 'хлев': ['haystack', 'barrel_rust', 'crate', 'woodpile'], 'кладовка': ['rack_boxes', 'jerrycans'], 'предбанник': ['bench', 'washer'], 'парилка': ['burzhuika', 'bench', 'barrel_blue'], 'веранда': ['table_kitchen', 'stool', 'chair'], 'терраса': ['bench', 'stool'], 'коридор': ['wardrobe']}
    BX = {'кухня': 'fridge', 'горница': 'cabinet', 'спальня': 'duffel', 'сени': 'coat_rack', 'кабинет': 'safe', 'магазин': 'cabinet', 'подсобка': 'gun_crate', 'детская': 'duffel', 'хлев': 'toolbox', 'кладовка': 'toolbox'}
    def house(kind, look, ruin, fx, fz, rot, seed):
        """fx, fz — середина фасада на линии улицы"""
        g = hata(seed, kind, ruin, look); P = plan(kind, random.Random(seed)); mnx, mnz, mxx, mxz = g.bbox(); W, Dp = mxx - mnx + 1, mxz - mnz + 1; w, d = (W, Dp) if rot % 2 == 0 else (Dp, W); x0, z0 = {0: (fx - w // 2, fz), 1: (fx - w + 1, fz - d // 2), 2: (fx - w // 2, fz - d + 1), 3: (fx, fz - d // 2)}[rot]; y = s.y(x0 + w // 2, z0 + d // 2); s.pad(x0 - 1, z0 - 1, x0 + w, z0 + d, y, 'coarse_dirt', 18); T3 = lambda x, z: (lambda p: (p[0] + x0, p[1] + z0))(_rot(x - mnx, z - mnz, rot, W, Dp))
        for (x, yy, z), (n, p) in g.b.items():
            a, b = T3(x, z); ns = n.split(':')[0]
            if ns not in ('minecraft', 'stalhouse', 'stalflora'): n, p = 'minecraft:air', ()
            q.set(a, y + yy, b, R.id(n, **dict(_rotp(p, rot))))
        rooms = {}; [rooms.setdefault(nm, []).append(T3(*c)) for c, nm in P['rooms'].items()]
        for dx, dz, _ in P['doors']: a, b = T3(dx, dz); s.guard(a, y + 1, b, 2)
        # двери внутри и проёмы не заставлять
        for a in range(x0, x0 + w):
            for b in range(z0, z0 + d):
                if 'door' in R.states[q.get(a, y + 1, b)][0]: s.guard(a, y + 1, b, 1)
        for nm, c in rooms.items():
            xs, zs = [p[0] for p in c], [p[1] for p in c]; in_ = [(a, b) for a in range(min(xs), max(xs) + 1) for b in range(min(zs), max(zs) + 1) if q.get(a, y + 1, b) == 0 and q.get(a, y, b) != 0]
            if len(in_) < 4: continue
            rm = (min(p[0] for p in in_), min(p[1] for p in in_), max(p[0] for p in in_), max(p[1] for p in in_)); k = nm.strip(); it = [i for i in KIT.get(k, []) if r.random() < .82 - ruin * .4]; s.furnish(rm, y + 1, it, (), 24); b = BX.get(k); s.boxwall(b, rm, y + 1) if b and r.random() < .55 else None
            if k in ('горница', 'спальня', 'кухня', 'магазин') and r.random() < .6: p = r.choice(in_); s.lootp(p[0], y + 1, p[1], {'кухня': 'food', 'магазин': 'food'}.get(k, 'home'), 70) if q.get(p[0], y + 1, p[1]) == 0 else None
        return x0, z0, w, d, y
    def plot(kind, look, ruin, fx, fz, rot, seed, pw=22, pd=27):
        x0, z0, w, d, y = house(kind, look, ruin, fx, fz, rot, seed); bx, bz = {0: (0, 1), 1: (-1, 0), 2: (0, -1), 3: (1, 0)}[rot]; sx, sz = -bz, bx; put = lambda i, b, a, yaw=0: dec(i, fx + bx * b + sx * a + .5, fz + bz * b + sz * a + .5, (yaw + {0: 180, 1: 90, 2: 0, 3: 270}[rot]) % 360)
        for b, a, i, yw in ((19, -7, 'woodpile', 90), (20, 7, 'kennel', 0), (16, 9, 'barrel_blue', 0), (22, 2, 'haystack' if seed % 3 == 0 else 'bench', 0), (3, 9, 'bench', 0), (24, -3, 'well' if seed % 5 == 1 else 'crate', 0)): r.random() < .75 and put(i, b, a, yw)
        # огород
        for b in range(16, 25):
            for a in range(-5, 5):
                x, z = int(fx + bx * b + sx * a), int(fz + bz * b + sz * a)
                if not s.occ[z, x] and (b % 2): q.set(x, s.y(x, z), z, 'coarse_dirt')
        c = [(fx - bx * 3 + sx * e + bx * f, fz - bz * 3 + sz * e + bz * f) for e, f in ((-pw / 2, 0), (-2, 0))], [(fx - bx * 3 + sx * e, fz - bz * 3 + sz * e) for e in (2, pw / 2)], [(fx - bx * 3 + sx * pw / 2, fz - bz * 3 + sz * pw / 2), (fx + bx * pd + sx * pw / 2, fz + bz * pd + sz * pw / 2)]
        [fence([tuple(p) for p in l], miss=.14 + ruin * .4, i='picket', w=2.23 * S_) for l in c]
    HS = [('classic', 298, 668, 1), ('veranda', 298, 694, 1), ('long', 298, 721, 1), ('attic', 298, 748, 1), ('duplex', 298, 775, 1), ('small', 298, 801, 1), ('four', 298, 825, 1), ('office', 314, 672, 3), ('twostory', 314, 700, 3), ('lshape', 314, 726, 3), ('dacha', 314, 778, 3), ('banya', 314, 803, 3), ('four', 314, 825, 3), ('shop', 338, 743, 2), ('classic', 366, 743, 2), ('small', 393, 743, 2), ('veranda', 342, 758, 0), ('attic', 370, 758, 0), ('dacha', 397, 758, 0)]
    for k, (kd, fx, fz, rot) in enumerate(HS): plot(kd, 'shop' if kd == 'shop' else 'banya' if kd == 'banya' else [l for l in looks if l not in ('shop', 'banya')][(k * 5) % (len(looks) - 2)], [0, .25, 0, .5, .1, .7][k % 6], fx, fz, rot, 100 + k * 7)
    # ферма
    s.hall(200, 744, 236, 764, s.y(218, 754), 7, 'brick_red', gates=(('e', 754, 5, 5),), roof='corr_rust'); y = s.y(218, 754) + 1; [dec(i, x, z, a) for i, x, z, a in (('mtz80', 246, 754, 90), ('mtz80_wreck', 244, 770, 200), ('haystack', 206, 772, 0), ('haystack', 212, 775, 0), ('haystack', 209, 780, 0), ('zil131_wreck', 226, 778, 300), ('barrels', 238, 741, 0), ('woodpile', 220, 741, 0))]; [dec(i, x, z, a, y) for i, x, z, a in (('haystack', 204, 748, 0), ('haystack', 204, 753, 0), ('crate', 212, 747, 0), ('workbench', 222, 746, 0), ('barrel_rust', 228, 761, 0))]; s.boxwall('toolbox', (201, 745, 235, 763), y)
    # улица
    for i, x, z, a in (('vaz_beige', 303, 676, 5), ('mosk_orange', 311, 740, 170), ('vaz_burnt', 304, 790, 60), ('bukhanka_med', 311, 664, 180), ('vaz_wagon', 354, 749, 85), ('volga_white', 384, 753, 100), ('well', 318, 746, 0), ('sign_quarry', 299, 654, 0), ('dumpster', 330, 747, 0), ('bench', 326, 745, 0), ('paz672', 312, 850, 0), ('vaz_blue', 303, 730, 355), ('uaz469', 316, 690, 90)): dec(i, x, z, a)
    [dec('power_pole', 301 if k % 2 else 311, z, 90) for k, z in enumerate(range(660, 840, 24))]; [dec('power_pole', x, 746, 0) for x in range(330, 420, 24)]; [dec('lamp_post', 311, z, 270) for z in (680, 734, 790)]
# ================================================================ бункер
BY = 74
def bunker():
    CON = ['stalunder:concrete', 'stalunder:concrete', 'stalunder:concrete_2']; FL = [T('floor_concrete')] * 3 + [T('concrete_dirty')]
    def cave(x0, z0, x1, z1, h, y=BY, paint='wall_green', up='wall_white', rib=6, floor=FL):
        q.fill(x0, y, z0, x1, y, z1, floor)
        q.shell(x0 - 1, y + 1, z0 - 1, x1 + 1, y + 2, z1 + 1, T(paint)); q.shell(x0 - 1, y + 3, z0 - 1, x1 + 1, y + h, z1 + 1, T(up)); 
    def hollow(x0, z0, x1, z1, h, y=BY, rib=6):
        q.fill(x0, y + 1, z0, x1, y + h, z1, 0); 
        if rib:
            for x in range(x0 + rib // 2, x1, rib): q.fill(x, y + h, z0, x, y + h, z1, 'stalunder:rib'); [q.fill(x, y + 1, z, x, y + h, z, 'stalunder:rib') for z in (z0 - 1, z1 + 1)]
            for z in range(z0 + rib // 2, z1, rib): [q.fill(x, y + 1, z, x, y + h, z, 'stalunder:rib') for x in (x0 - 1, x1 + 1)]
    A_ = dict(gal=(728, 452, 846, 456, 5), ns=(798, 457, 802, 485, 5), lob=(790, 486, 810, 499, 6), cp=(736, 428, 765, 450, 7), evm=(768, 432, 786, 450, 5), eng=(790, 420, 826, 450, 7), fvu=(829, 430, 845, 450, 5), kaz=(736, 458, 762, 474, 5), sto=(765, 458, 779, 474, 5), med=(782, 458, 796, 474, 5), oru=(804, 458, 816, 472, 5), skl=(819, 458, 845, 478, 6), wc=(736, 477, 748, 485, 4), off=(751, 477, 765, 487, 4), dec=(717, 451, 727, 457, 5))
    PT = dict(gal='wall_green', kaz='wall_blue', sto='tile_wall', med='tile_wall', wc='tile_wall', eng='wall_green', evm='wall_blue'); FLR = dict(sto=T('tile_floor'), med=T('tile_floor'), wc=T('tile_floor'))
    [q.fill(x0 - 2, BY - 2, z0 - 2, x1 + 2, BY + h + 2, z1 + 2, CON) for x0, z0, x1, z1, h in A_.values()]
    for k, (x0, z0, x1, z1, h) in sorted(A_.items(), key=lambda e: e[0] in ('gal', 'ns')): cave(x0, z0, x1, z1, h, paint=PT.get(k, 'wall_green'), up='tile_wall' if k in ('med', 'wc') else 'wall_white', floor=FLR.get(k, FL))
    q.fill(788, 67, 418, 828, 82, 452, CON); q.fill(790, 69, 420, 826, 69, 450, FL); q.shell(789, 70, 419, 827, 73, 451, T('concrete_dirty')); q.shell(789, 74, 419, 827, 76, 451, T('wall_green')); q.shell(789, 77, 419, 827, 81, 451, T('wall_white'))
    for k, (x0, z0, x1, z1, h) in A_.items(): hollow(x0, z0, x1, z1, h)
    q.fill(790, 70, 420, 826, 81, 450, 0); [q.fill(x, 81, 420, x, 81, 450, 'stalunder:rib') for x in range(793, 826, 6)]
    # проёмы: (x0, z0, x1, z1)
    def door(x0, z0, x1, z1, h=3, frame=True):
        if frame: q.fill(x0 - (z0 != z1 or x0 != x1 and z1 - z0 < x1 - x0), BY + 1, z0 - (z1 - z0 > 0 and x1 - x0 < z1 - z0), x1 + (x1 - x0 > z1 - z0), BY + h + 1, z1 + (z1 - z0 > x1 - x0), 'stalunder:rib')
        q.fill(x0, BY + 1, z0, x1, BY + h, z1, 0); [s.guard(x, BY + 1, z, 2) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)]; q.fill(x0, BY, z0, x1, BY, z1, T('floor_concrete'))
    for a in ((749, 451, 751, 451), (776, 451, 778, 451), (807, 451, 809, 451), (836, 451, 838, 451), (748, 457, 750, 457), (771, 457, 773, 457), (788, 457, 790, 457), (809, 457, 811, 457), (831, 457, 833, 457), (741, 475, 742, 476), (757, 475, 758, 476), (766, 440, 767, 442), (780, 466, 781, 468)): door(*a)
    q.fill(798, BY + 1, 457, 802, BY + 4, 457, 0); q.fill(798, BY + 1, 485, 802, BY + 5, 486, 0); q.fill(727, BY + 1, 452, 728, BY + 5, 456, 0)
    # машинный зал: мостки на уровне пола бункера, лестницы вниз
    for x in range(790, 827):
        for z in range(420, 451):
            e = z >= 448 or x <= 791 or x >= 825 or z <= 421 or 807 <= x <= 809
            if e: q.set(x, 74, z, T('grate'))
    for x in range(790, 827):
        for z in range(420, 451):
            if q.get(x, 74, z) == T('grate'):
                fr = {d_: q.get(x + v[0], 74, z + v[1]) == 0 and 790 <= x + v[0] <= 826 and 420 <= z + v[1] <= 450 for d_, v in VEC.items()}
                if any(fr.values()): q.set(x, 75, z, T('railing'), **{d_: q.get(x + v[0], 74, z + v[1]) == T('grate') and any(q.get(x + v[0] + w[0], 74, z + v[1] + w[1]) == 0 for w in VEC.values()) for d_, v in VEC.items()})
    for i in range(5): q.fill(812 + i, 74 - i, 446, 812 + i, 74 - i, 447, 'stalunder:concrete_stairs', facing='west', half='bottom', shape='straight') if i else None; q.fill(812 + i, 75 - i, 446, 812 + i, 78, 447, 0)
    q.fill(812, 74, 446, 812, 74, 447, T('grate')); q.fill(812, 75, 448, 812, 75, 448, 0)
    E_ = lambda i, x, z, a, y=70: dec(i, x, z, a, y, strict=False); [E_('generator', x, 432, 90) for x in (796, 803, 814, 821)]; [E_('generator', x, 441, 90) for x in (796, 803)]; [E_('tank_h', x, 424, 90) for x in (799, 818)]; [E_('switchgear', x, 449.3, 180) for x in (793, 795.2, 797.4, 799.6)]; [E_('pump', x, z, a) for x, z, a in ((824, 428, 270), (824, 434, 270), (824, 440, 270))]; [E_(i, x, z, a) for i, x, z, a in (('generator', 814, 441, 90), ('generator', 821, 441, 90), ('water_tank', 792, 422, 0), ('rack_parts', 804.5, 449.3, 180), ('gas', 811, 422, 0), ('barrel_red', 808, 430, 0), ('barrel_red', 809, 431, 0), ('jerrycans', 808, 435, 0), ('cable_reel', 791.5, 437, 90), ('transformer', 823, 421.5, 0), ('crate', 807, 440, 20))]; E_('workbench', 820, 449.2, 180); E_('barrels', 806, 424, 0); E_('fire_shield', 791, 445, 90); E_('console', 795, 420.9, 0, 75) if False else None
    # раскладка комнат
    W_ = lambda k, i, sd, t, y=BY + 1: s.wall(i, A_[k][:4], y, sd, t); F_ = lambda k, i, y=BY + 1: s.furnish(A_[k][:4], y, i)
    [W_('cp', 'console', 'north', x) for x in (740, 742, 744, 746, 753, 755, 757, 759)]; [W_('cp', 'rack19', 'west', z) for z in (432, 433, 434, 435)]; [W_('cp', 'mainframe', 'east', z) for z in (431, 432.4, 433.8)]; [dec('armchair_office', x, 432, 180, BY + 1) for x in (741, 745, 754, 758)]; dec('map_table', 750, 440, 0, BY + 1); [dec('chair', x, z, a, BY + 1) for x, z, a in ((748.5, 438.4, 0), (751.5, 438.4, 0), (749.5, 441.6, 180), (751.5, 441.6, 180))]; [dec('desk_crt', x, 445, 0, BY + 1) for x in (740, 744, 756, 760)]; [dec('chair', x, 443.6, 0, BY + 1) for x in (740, 744.3, 756, 760)]; [dec('mainframe', 762.5, z, 270, BY + 1) for z in (443.5, 445, 446.5)]; [dec('rack19', x, 435.5, 0, BY + 1) for x in (742.5, 743.5, 757.5, 758.5)]; [q.fill(x, BY + 1, z, x, BY + 7, z, 'stalunder:rib') for x in (744, 757) for z in (438, 446)]; F_('cp', ['safe', 'fire_shield', 'lockers3', 'radio', 'desk_crt', 'desk_crt', 'table_metal', 'crate', 'mask_shelf', 'periscope']); s.lootp(750, BY + 2, 440, 'science', 90)
    [dec('mainframe', 771 + i * 1.3, 436 + j * 5, 0, BY + 1) for i in range(5) for j in range(2)]; [W_('evm', 'rack19', 'east', z) for z in (434, 435, 436, 437, 438)]; F_('evm', ['rack19', 'rack19', 'rack19', 'console', 'table_metal', 'crate', 'desk_crt', 'radio', 'desk_crt', 'armchair_office', 'console'])
    [W_('fvu', 'vent_unit', 'north', x) for x in (832, 835, 838, 841)]; F_('fvu', ['water_tank', 'water_tank', 'pump', 'pump', 'switchgear', 'mask_shelf', 'barrel_blue', 'barrels', 'crate', 'gas', 'workbench', 'lockers3', 'vent_unit'])
    for x in range(738, 761, 3): dec('bunk', x, 460.6, 0, BY + 1) if not 746 < x < 752 else None; dec('bunk', x, 472.2, 180, BY + 1) if x not in (741, 756, 759) else None
    F_('kaz', ['lockers3', 'lockers3', 'lockers3', 'mask_shelf', 'gun_rack', 'stool', 'stool', 'table_metal', 'lockers3', 'lockers3', 'burzhuika', 'crate', 'ammo_boxes', 'sandbags']); [dec('bunk', x, 466.4, 0, BY + 1) for x in (739, 742, 745, 754, 757)]
    [dec('table_metal', 767.5 + i * 3, z + .5, 0, BY + 1) for i in range(5) for z in (461, 465, 469)]; [dec('stool', 767.5 + i * 3 + a, z + .5 + b, r.choice((0, 15, 345)), BY + 1) for i in range(5) for z in (461, 465, 469) for a in (0, .9) for b in (-1, 1) if r.random() < .75]; [W_('sto', i, 'south', t) for i, t in (('stove', 767), ('sink', 768.4), ('kitchen', 772))]; F_('sto', ['food_shelf', 'fridge', 'food_shelf'])
    dec('op_table', 789, 466, 0, BY + 1); dec('op_lamp', 789, 466, 0, BY + 1, 2.0); F_('med', ['med_cabinet', 'med_cabinet', 'cot', 'cot', 'sink', 'desk_crt', 'med_cabinet', 'stool', 'cot', 'cot_bare', 'table_metal', 'crate', 'lockers3', 'fridge'])
    F_('oru', ['gun_rack', 'gun_rack', 'gun_rack', 'gun_rack', 'ammo_boxes', 'ammo_boxes', 'ammo_boxes', 'workbench', 'table_metal', 'gun_rack', 'gun_rack', 'crate', 'lockers3', 'safe', 'ammo_boxes']); dec('ammo_boxes', 810, 465, 0, BY + 1)
    [dec('rack_boxes' if (i + j) % 3 else 'food_shelf', 822.5 + i * 1.9, 463 + j * 5, 0, BY + 1) for i in range(12) for j in range(3) if i not in (4, 5)]; F_('skl', ['pallet_crates', 'pallet_bags', 'ammo_boxes', 'crate', 'barrels', 'water_tank'])
    [W_('wc', i, 'north', t) for i, t in (('toilet', 744.5), ('toilet', 746), ('toilet', 747.5))]; [W_('wc', 'sink', 'south', t) for t in (738, 739, 740)]; F_('off', ['bed', 'desk_crt', 'safe', 'wardrobe', 'armchair', 'carpet']); [W_('gal', 'fire_shield', 'north', 783), W_('gal', 'mask_shelf', 'south', 816.8), W_('gal', 'extinguisher', 'north', 760.5), W_('gal', 'sandbags', 'east', 454)]; [s.wall(r.choice(['crate', 'barrel_blue', 'cot_bare', 'pallet_crates', 'ammo_boxes', 'table_metal', 'chair', 'gas', 'lockers3', 'switchgear', 'cable_reel']), A_['gal'][:4], BY + 1, r.choice(['north', 'south']), x) for x in range(734, 844, 6)]
    for k, bs in dict(cp=('safe', 'cabinet', 'pc_case', 'cabinet'), evm=('pc_case', 'pc_case', 'cabinet'), kaz=('locker', 'duffel', 'duffel', 'coat_rack'), sto=('fridge',), med=('med_cabinet', 'med_cabinet'), oru=('gun_crate', 'gun_crate', 'gun_crate'), skl=('gun_crate', 'toolbox', 'duffel'), off=('safe', 'cabinet'), fvu=('toolbox',), wc=('duffel',)).items(): [s.boxwall(b, A_[k][:4], BY + 1, ) for b in bs]
    [s.lootp(x, BY + 1, z, c, h) for x, z, c, h in ((770, 446, 'tech', 70), (745, 466, 'home', 70), (775, 470, 'food', 80), (787, 470, 'med', 85), (812, 468, 'ammo', 90), (806, 470, 'rifle', 45), (830, 474, 'garage', 70), (842, 474, 'food', 70), (760, 482, 'gold', 40), (795, 449, 'tools', 70))]
    # свет: лампы по стенам
    for k, (x0, z0, x1, z1, h) in A_.items():
        yy = BY + min(4, h - 1); K = lambda: r.choice(['lamp', 'lamp', 'lamp', 'lamp_flicker', 'lamp_faulty', 'lamp_broken', 'lamp_red'])
        for x in range(x0 + 2, x1, 7): (s.lamp(x, yy, z0, 'south', K()) if q.get(x, yy, z0 - 1) else None, s.lamp(x + 3, yy, z1, 'north', K()) if x + 3 <= x1 and q.get(x + 3, yy, z1 + 1) else None)
        for z in range(z0 + 3, z1, 8): (s.lamp(x0, yy, z, 'east', K()) if q.get(x0 - 1, yy, z) else None, s.lamp(x1, yy, z + 2, 'west', K()) if z + 2 <= z1 and q.get(x1 + 1, yy, z + 2) else None)
    [s.lamp(x, 77, 419 + 1, 'south', 'lamp') for x in range(794, 826, 8)]
    # трубы и кабели под потолком галереи
    for x in range(728, 847): [q.set(x, BY + 5, z, 'stalunder:pipe', axis='x') for z in (452, 453) if q.get(x, BY + 5, z) == 0]; q.set(x, BY + 4, 456, 'stalunder:cable', facing='north') if q.get(x, BY + 4, 456) == 0 and q.get(x, BY + 4, 457) else None
    for z in range(457, 486): q.set(798, BY + 5, z, 'stalunder:pipe', axis='z') if q.get(798, BY + 5, z) == 0 else None
    # вход из карьера: портал, шлюз, дезактивация
    q.fill(713, 73, 446, 716, 84, 462, T('concrete_dirty')); q.fill(713, BY + 1, 452, 716, BY + 5, 456, 0); s.gate('small', 716, BY + 1, 454, 'west', 'Гермодверь Б — карьер', panels=((715, BY + 2, 450, 'west'), (718, BY + 2, 451, 'south')) if False else ()); s.gate('vault', 728, BY + 1, 454, 'west', 'Внутренняя гермодверь', panels=())
    for (px, pz, pf, gx) in ((714, 451, 'west', 716), (717, 457, 'north', 716), (727, 451, 'south', 728), (729, 457, 'north', 728)): q.set(px, BY + 2, pz, 'stalloot:gate_panel', facing=pf) if False else None
    def panel(px, py, pz, f, g): q.set(px, py, pz, 'stalloot:gate_panel', facing=f); q.bent(px, py, pz, 'stalloot:gate_panel', gate=nbt2.IntArr([g[0] - px, g[1] - py, g[2] - pz]))
    g1, g2 = (716, BY + 1, 454), (728, BY + 1, 454); panel(712, BY + 2, 450, 'west', g1); panel(718, BY + 2, 451, 'south', g1); panel(726, BY + 2, 451, 'south', g2); panel(730, BY + 2, 452, 'south', g2); [s.lamp(x, BY + 4, 457, 'north', 'lamp_red') for x in (720, 725)]; dec('mask_shelf', 722, 456.8, 180, BY + 1); dec('barrel_blue', 719, 456.5, 0, BY + 1); [dec(i, x, z, a) for i, x, z, a in (('btr80_wreck', 703, 468, 200), ('sandbags', 708, 449, 270), ('sandbags', 708, 459, 270), ('floodlight', 710, 446, 270), ('hedgehog', 700, 450, 0), ('sign_zone', 706, 445, 270), ('barrels', 709, 463, 0))]
    # вход А: портал в холме
    q.fill(786, 98, 497, 814, 109, 526, CON); q.fill(789, 100, 500, 811, 100, 523, FL); q.shell(788, 101, 499, 812, 102, 524, T('wall_green')); q.shell(788, 103, 499, 812, 107, 524, T('wall_white')); q.fill(789, 101, 500, 811, 107, 523, 0); [q.fill(x, 107, 500, x, 107, 523, 'stalunder:rib') for x in range(791, 812, 5)]; q.fill(784, 98, 524, 816, 110, 526, T('concrete_dirty')); q.fill(784, 109, 524, 816, 110, 527, T('panel')); q.fill(796, 101, 525, 804, 106, 526, 0); s.gate('big', 800, 101, 524, 'south', 'Гермоворота А', panels=()); ga = (800, 101, 524); panel(806, 102, 527, 'south', ga); panel(806, 102, 523, 'north', ga)
    [q.fill(x, 98, 527, x, 107 - (z_ - 527) // 2, 527, T('concrete_dirty')) for x in () for z_ in ()]; q.fill(784, 100, 527, 816, 100, 545, AS); q.fill(784, 101, 528, 816, 112, 546, 0); [q.fill(x, 98, 527, x, 108, 540, T('concrete_dirty')) for x in (783, 817)]; [q.fill(x, 109 - (z - 527) // 2, z, x, 112, z, 0) for x in (783, 817) for z in range(527, 541)]; s.mark(780, 495, 820, 548)
    q.fill(797, 101, 499, 803, 106, 499, T('concrete_dirty')); s.gate('vault', 800, 101, 499, 'south', 'Гермодверь А-2', panels=()); g3 = (800, 101, 499); panel(805, 102, 500, 'south', g3); panel(805, 102, 497, 'north', g3)
    [dec(i, x, z, a, 101) for i, x, z, a in (('uaz469', 806, 514, 190), ('zil131', 793.5, 512, 0), ('sandbags', 794.5, 503.5, 180), ('desk_crt', 809, 503, 270), ('ammo_boxes', 809.5, 507, 270), ('crate', 790.5, 503, 0), ('barrels', 791, 521.5, 0), ('fire_shield', 811, 520.6, 270))]; [s.lamp(x, 105, z, f, k) for x, z, f, k in ((789, 506, 'east', 'lamp'), (789, 516, 'east', 'lamp'), (811, 510, 'west', 'lamp'), (811, 518, 'west', 'lamp_flicker'))]; [s.boxwall(b, (789, 500, 811, 523), 101) for b in ('gun_crate', 'locker')]
    # лестница и шахта
    q.fill(788, 72, 484, 812, 109, 498, CON); q.fill(790, 74, 486, 810, 74, 497, FL); q.fill(790, 75, 486, 810, 80, 497, 0); q.fill(790, 100, 486, 810, 100, 497, FL); q.fill(790, 101, 486, 810, 106, 497, 0); q.fill(798, 101, 498, 802, 105, 498, 0); q.fill(798, BY + 1, 484, 802, BY + 5, 486, 0)
    q.fill(791, 75, 487, 797, 106, 497, 0); y = 100; lane = 0
    for n in (9, 9, 8):
        X_ = (791, 793) if lane == 0 else (795, 797)
        for i in range(n):
            z = 496 - i - 0 if lane == 0 else 488 + i; q.fill(X_[0], y - i, z, X_[1], y - i, z, 'stalunder:concrete_stairs', facing='south' if lane == 0 else 'north', half='bottom', shape='straight'); q.fill(X_[0], y - i - 1, z, X_[1], y - i - 1, z, 'stalunder:concrete')
        y -= n; zl = (487, 487) if lane == 0 else (497, 497); q.fill(791, y, min(zl), 797, y, max(zl), 'stalunder:concrete') if y > 74 else None
        if lane == 0 and n == 9: q.fill(791, y, 487, 797, y, 487, 'stalunder:concrete')
        lane ^= 1
    q.fill(794, 75, 489, 794, 99, 495, 'stalunder:concrete'); q.fill(798, 75, 487, 798, 99, 497, 'stalunder:concrete'); q.fill(798, 75, 490, 798, 77, 492, 0); q.fill(791, 100, 497, 798, 100, 497, FL); q.fill(795, 100, 487, 798, 100, 496, FL) if False else None
    q.fill(803, 75, 488, 809, 106, 494, 0); [q.fill(x, 75, z, x, 106, z, T('railing')) for x in (803, 809) for z in (488, 494)]; q.fill(804, 75, 489, 808, 75, 493, T('grate')); [q.set(806, yy, 491, 'chain', axis='y') for yy in range(78, 107)]; [(q.set(x, 101, 495, T('railing'), east=x < 809, west=x > 803)) for x in range(803, 810)]; [q.set(802, 101, z, T('railing'), north=z > 488, south=z < 494) for z in range(488, 495)]; q.fill(803, 75, 485, 809, 78, 487, 0); [s.lamp(790, 104, 492, 'east', 'lamp'), s.lamp(810, 104, 490, 'west', 'lamp_flicker'), s.lamp(791, 92, 487, 'south', 'lamp'), s.lamp(797, 84, 497, 'north', 'lamp'), s.lamp(790, 78, 490, 'east', 'lamp_red')]; [dec(i, x, z, a, 75) for i, x, z, a in (('crate', 800, 496, 0), ('sandbags', 801, 489, 90))]
    # площадка перед порталом
    [dec(i, x, z, a) for i, x, z, a in (('t72', 786.5, 556, 20), ('btr80', 815, 560, 340), ('zil131_kung', 828, 548, 80), ('hedgehog', 795, 560, 0), ('hedgehog', 806, 566, 30), ('hedgehog', 799, 570, 0), ('jersey', 792, 547, 0), ('jersey', 808, 550, 15), ('sandbags', 794, 541, 0), ('sandbags', 806, 541, 0), ('sign_zone', 810, 575, 0), ('sign_zone', 788, 574, 0), ('floodlight', 789, 538, 30), ('floodlight', 811, 538, 330), ('generator', 820, 544, 0), ('ammo_boxes', 823, 552, 0), ('barrels', 780, 545, 0), ('crate', 825, 556, 0))]
# ================================================================ посты, дороги
def posts():
    def booth(x, z, f):
        y = s.y(x, z); s.pad(x - 3, z - 3, x + 3, z + 3, y, T('concrete_dirty'), 6); q.shell(x - 2, y + 1, z - 2, x + 2, y + 3, z + 2, T('brick_white')); q.fill(x - 3, y + 4, z - 3, x + 3, y + 4, z + 3, T('corr_gray')); dx, dz = VEC[f]; q.fill(x + dx * 2, y + 1, z + dz * 2, x + dx * 2, y + 2, z + dz * 2, 0); px, pz = -dz, dx; [q.fill(x + px * 2 * k, y + 2, z + pz * 2 * k, x + px * 2 * k + abs(dx) * 0, y + 2, z + pz * 2 * k, 'gray_stained_glass_pane', **(dict(north=True, south=True) if px else dict(east=True, west=True))) for k in (-1, 1)]; s.guard(x + dx * 2, y + 1, z + dz * 2, 1); s.furnish((x - 1, z - 1, x + 1, z + 1), y + 1, ['table_metal', 'stool']); s.boxwall('locker', (x - 1, z - 1, x + 1, z + 1), y + 1)
    booth(182, 498, 'south'); [dec(i, x, z, a) for i, x, z, a in (('jersey', 180, 506, 90), ('jersey', 186, 513, 90), ('sandbags', 178, 501, 270), ('sign_zone', 172, 500, 270), ('hedgehog', 176, 517, 0), ('uaz469', 192, 499, 90), ('floodlight', 186, 503, 270), ('lamp_post', 200, 502, 180), ('vaz_burnt', 214, 511, 80), ('zil131_tent', 236, 500, 85))]
    booth(700, 630, 'south'); [dec(i, x, z, a) for i, x, z, a in (('btr80', 712, 626, 150), ('sandbags', 694, 634, 180), ('sandbags', 706, 645, 0), ('jersey', 690, 643, 60), ('sign_zone', 684, 633, 270), ('hedgehog', 682, 645, 0), ('hedgehog', 720, 640, 0), ('bukhanka_med', 676, 634, 260), ('volga_militia', 664, 648, 275))]; [dec(i, x, z, a) for i, x, z, a in (('t72_wreck', 742, 720, 40), ('uaz469_wreck', 730, 800, 20), ('mosk_orange', 470, 660, 95), ('zil131_wreck', 560, 650, 260), ('bukhanka_wreck', 620, 654, 280), ('haystack', 460, 720, 0), ('haystack', 468, 724, 0), ('haystack', 476, 718, 0), ('haystack', 484, 727, 0), ('mtz80_wreck', 500, 716, 130), ('sign_radiation', 520, 668, 0), ('sign_radiation', 600, 662, 0), ('sign_quarry', 312, 498, 270), ('sign_radiation', 356, 640, 0), ('t72', 640, 700, 250), ('hedgehog', 632, 705, 0), ('sandbags', 636, 712, 0))]
    [dec('power_pole', x, 498, 0) for x in range(210, 320, 26)]; [dec('power_pole', 296, z, 90) for z in range(530, 650, 28)]; [dec('lamp_post', x, 514, 0) for x in range(230, 320, 40)]
# ================================================================ лес, трава
def green():
    OF = {}
    for l in open(D + '/../map18/off.txt'): n, v = l.strip().split(':'); a = [int(t) for t in v.strip(',').split(',')]; OF[n] = [a[i:i + 3] for i in range(0, len(a), 3)]
    pit, dump, hi, rd = I['d'] > -5, I['dump'], I['hi'], I['road']; grass = {R.id('grass_block', snowy='false'), R.id('coarse_dirt'), R.id('podzol', snowy='false')}; ed = np.minimum(np.minimum(X - P0, P1 - X), np.minimum(Z - P0, P1 - Z)); f = (n4 * .6 + n2 * .4 > .5) | (ed < 18); f &= ~pit & ~dump; bl = ni.binary_dilation(s.occ, iterations=3) | (rd < 4) | pit; full = np.zeros((N, N), bool); nt = 0
    def tree(x, z, t):
        C_ = OF[t]; y = int(hi[z, x]) + 1
        for a, b, c in C_:
            xx, yy, zz = x + a, y + b, z + c
            if not (0 <= xx < N and 0 <= zz < N) or full[zz, xx] or s.occ[zz, xx] or q.A[yy, zz, xx]: return 0
        for i, (a, b, c) in enumerate(C_): q.A[y + b, z + c, x + a] = R.id('stalflora:tree_' + t, cell=i, rot=0); full[z + c, x + a] = True
        full[max(0, z - 1):z + 2, max(0, x - 1):x + 2] = True; return 1
    for gz in range(2, N - 6, 4):
        for gx in range(2, N - 6, 4):
            x, z = gx + r.randint(0, 3), gz + r.randint(0, 3); far = ed[z, x] < -60
            if bl[z, x] or dump[z, x] and r.random() > .03: continue
            if r.random() > (.5 if far else .66 if f[z, x] else .022): continue
            u, k = r.random(), n1[z, x]; t = r.choice(['dead_1', 'dead_2', 'dead_3']) if u < .06 else r.choice(['bush_1', 'bush_2', 'bush_3']) if u < .2 else r.choice(['log_1', 'log_2', 'stump_1', 'stump_2']) if u < .245 else r.choice(['spruce_1', 'spruce_2', 'pine_1', 'pine_2']) if k > .52 else r.choice(['birch_1', 'birch_2', 'birch_3', 'pine_1']); nt += tree(x, z, t)
    u = np.random.default_rng(8).random((N, N)); zz, xx = np.indices((N, N)); top = q.A[hi, zz, xx]; ab = q.A[np.minimum(hi + 1, H - 1), zz, xx]; ok = np.isin(top, list(grass)) & (ab == 0); m = ok & f & (u < .3) & (top == R.id('grass_block', snowy='false')); q.A[hi[m], zz[m], xx[m]] = R.id('podzol', snowy='false'); dn = .42 + .35 * n2; GR = lambda k, **p: R.id('stalflora:' + k, **p)
    for lo, hi_, b in ((0, .5, GR('zone_grass')), (.5, .7, GR('dry_grass')), (.7, .78, GR('weeds'))): m = ok & (u >= dn * lo) & (u < dn * hi_); q.A[hi[m] + 1, zz[m], xx[m]] = b
    m = ok & ~f & (u >= dn * .78) & (u < dn * .92) & (q.A[np.minimum(hi + 2, H - 1), zz, xx] == 0); q.A[hi[m] + 1, zz[m], xx[m]] = GR('zone_tall_grass', half='lower'); q.A[hi[m] + 2, zz[m], xx[m]] = GR('zone_tall_grass', half='upper'); m = ok & f & (u > .86); q.A[hi[m] + 1, zz[m], xx[m]] = GR('fern'); print('деревьев', nt)
# ================================================================ рейд и россыпь
def raid():
    Y = lambda x, z: s.y(x, z) + 1; W_ = lambda x, y, z: [x + WX, int(y), z + WZ]
    sp = [('Западная дорога', 176, 508, -90), ('Железная дорога', 176, 186, -90), ('Южная окраина', 306, 846, 180), ('Юго-восточный просёлок', 738, 846, 180), ('Восточный лес', 850, 640, 90), ('Северный лес', 560, 172, 0), ('За отвалами', 846, 200, 60), ('Поле у деревни', 440, 846, 180)]
    ex = [('Блокпост на западе', 166, 508, 'open', 0), ('Тупик станции', 646, 186, 'open', 0), ('Южная дорога', 306, 862, 'open', 0), ('Просёлок к болотам', 739, 862, 'chance', 45), ('Проводник за отвалами', 852, 172, 'pay', 6000), ('Вентшахта в лесу', 858, 420, 'chance', 35)]
    fo = [('npc:scav', 211, 396, 3, 90), ('npc:raider', 302, 356, 3, 70), ('npc:scav', 215, 326, 3, 80), ('npc:scav', 300, 292, 2, 70), ('npc:sniper', 444, 226, 1, 65), ('npc:raider', 430, 238, 3, 75), ('npc:scav', 362, 214, 2, 70), ('npc:raider', 548, 430, 3, 80), ('npc:sniper', 470, 300, 1, 45), ('npc:scav', 306, 672, 3, 80), ('npc:scav', 306, 760, 3, 80), ('npc:scav', 366, 750, 2, 70), ('npc:raider', 218, 768, 2, 55), ('npc:raider', 702, 640, 3, 85), ('npc:raider', 800, 552, 4, 90), ('npc:raider', 706, 455, 2, 80), ('blind_dog', 470, 720, 4, 80), ('flesh', 420, 600, 2, 60), ('boar', 620, 720, 3, 65), ('snork', 610, 446, 3, 70), ('snork', 760, 250, 2, 55), ('bloodsucker', 690, 760, 1, 45), ('wolf', 560, 240, 1, 40), ('blind_dog', 250, 580, 4, 60), ('chimera', 800, 700, 1, 25), ('pseudogiant', 500, 510, 1, 25)]
    fb = [('npc:raider', 755, 454, 2, 85), ('npc:raider', 748, 442, 3, 85), ('npc:boss', 755, 447, 1, 60), ('npc:raider', 820, 454, 2, 80), ('npc:scav', 772, 471, 2, 50), ('npc:raider', 800, 470, 2, 75), ('controller', 837, 446, 1, 35), ('snork', 832, 475, 2, 40)]
    J = dict(id='quarry', name='Карьер «Глинище»', desc='Угольный разрез с роторным экскаватором, промплощадка, деревня и бункер под холмом. В бункер два входа: гермоворота на холме и гермодверь прямо из карьера.', diff=4, minutes=45, join=10, area=[P0 + WX, P0 + WZ, P1 + WX, P1 + WZ], spawns=[dict(name=n, p=W_(x, Y(x, z), z), yaw=a) for n, x, z, a in sp], exits=[dict(name=n, p=W_(x, Y(x, z), z), type=t, param=pr) for n, x, z, t, pr in ex], foes=[dict(what=k, p=W_(x, Y(x, z), z), n=n, ch=c) for k, x, z, n, c in fo] + [dict(what=k, p=W_(x, BY + 1, z), n=n, ch=c) for k, x, z, n, c in fb], tp=W_(300, Y(300, 505), 505)); json.dump(J, open(OUT_ + '/raid.json', 'w'), ensure_ascii=False, indent=1)
def entities():
    by = {}
    for x, y, z, cat, ch in s.loot: by.setdefault((x >> 4, z >> 4), []).append({'id': 'stalloot:loose', 'Pos': L(6, [x + WX + .5, float(y) + .02, z + WZ + .5]), 'Motion': L(6, [0., 0., 0.]), 'Rotation': L(5, [('F', float(r.uniform(0, 360))), ('F', 0.)]), 'UUID': nbt2.IntArr([r.randint(-2 ** 31, 2 ** 31 - 1) for _ in range(4)]), 'cat': cat, 'chance': ch})
    os.makedirs(OUT_ + '/entities', exist_ok=True); regs = {}
    for (cx, cz), e in by.items(): k = ((cx >> 5) + RX, (cz >> 5) + RZ); regs.setdefault(k, Region(f'{OUT_}/entities/r.{k[0]}.{k[1]}.mca')).put(cx + RX * 32, cz, nbt2.dumps({'DataVersion': 3465, 'Position': nbt2.IntArr([cx + RX * 32, cz + RZ * 32]), 'Entities': L(10, e)}))
    [g.save() for g in regs.values()]; print('россыпь:', len(s.loot))
if __name__ == '__main__':
    import time; t = time.time()
    for f in (industry, plant, pit, village, bunker, posts, green): f(); print(f.__name__, round(time.time() - t), 'с', flush=True)
    print('не встало:', len(q.log), q.log[:12]); print('вещей', sum(s.stat.values()), 'нет места', [k for k, v in s.stat.items() if not v]); print('клеток вещей', sum(len(v) for v in q.be.values()))
    np.save('/home/claude/w/quarry/A.npy', q.A); import pickle; pickle.dump((R.states, q.be, s.loot, I['hi']), open('/home/claude/w/quarry/S.pkl', 'wb')); topview(q, '/tmp/top.png')
    raid(); entities(); lake = I['d'] > 50; q.write(OUT_ + '/region', lambda cx, cz: 'minecraft:swamp' if lake[cz * 16 + 8, cx * 16 + 8] else 'minecraft:plains'); print('записано', round(time.time() - t), 'с')
