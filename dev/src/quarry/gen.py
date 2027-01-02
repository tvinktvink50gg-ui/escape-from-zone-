"""Карьер «Глинище»: python3 gen.py <папка мода> → data/…/region, entities, raid.json, карта."""
import os, sys
if __name__ == '__main__' and os.environ.get('PYTHONHASHSEED') != '0': os.environ['PYTHONHASHSEED'] = '0'; os.execv(sys.executable, [sys.executable] + sys.argv)      # одинаковая карта при каждом запуске
from site_ import *
import zabor
sys.path[:0] = [D + '/../village']
OUT_ = sys.argv[1] if len(sys.argv) > 1 else WD + '/out'
q = Q(3); I = make(q); s = Site(q, I); r = s.r; G0 = 100
def dec(i, x, z, yaw=0, y=None, dy=0, m=True, strict=True): Y_ = (s.y(x, z) + 1 - s.drop(x, z) if y is None else y) + dy; return s.at(i, x, Y_, z, yaw, strict, m, y is None)
def yard(x0, z0, x1, z1, blk, y=G0): s.level(x0, z0, x1, z1, y); q.fill(x0, y, z0, x1, y, z1, blk); s.mark(x0, z0, x1, z1, 0)
def fence(pts, gaps=(), miss=.05, i='fence_po2', w=None, **kw): return zabor.run(s, pts, gaps, miss, i, **kw)
S_ALL = lambda rm, y=101: setattr(s, 'op', s.openings(rm, y))
AS = [T('asphalt')] * 5 + [T('asphalt_broken')] * 2
# ================================================================ промплощадка
def industry():
    x0, z0, x1, z1 = IND; yard(x0 + 3, z0 + 3, x1 - 3, z1 - 3, [T('dirt_road')] * 3 + ['coarse_dirt'] * 2 + [T('crushed')]); [yard(*b, AS) for b in ((252, 206, 264, 420), (180, 352, 332, 362), (180, 294, 332, 304), (180, 254, 332, 262), (272, 352, 332, 414), (184, 398, 252, 416))]
    fence([(x0, z1), (x0, z0), (x1, z0), (x1, z1), (x0, z1)], gaps=((250, z1 - 3, 266, z1 + 3), (x1 - 3, 291, x1 + 3, 307), (249, z0 - 3, 267, z0 + 3)))
    # АБК
    s.office(186, 372, 236, 394, G0, 3, 'brick_white', 'АБК', ['cab', 'lock', 'boss', 'eat', 'cab', 'med', 'store', 'cab', 'wc', 'ctrl', 'lock', 'camp', 'cab'], 's')
    # гараж БелАЗов
    s.hall(276, 312, 328, 350, G0, 13, 'corr_blue', gates=(('s', 286, 9, 8), ('s', 302, 9, 8), ('s', 318, 9, 8))); dec('belaz', 286, 330, 0, 101); dec('belaz', 302.5, 330, 0, 101); dec('dozer', 318, 330, 0, 101); rm = (277, 313, 327, 349); S_ALL(rm); s.seq(rm, 101, 'north', ['workbench*tools', 'box:toolbox', 'table_metal+stool', 'workbench', 'box:toolbox', 'table_metal', 'rack_parts*garage', 'rack_parts', 'rack_boxes', 'drill', 2, 'tires', 'tires', 1.5, 'pallet_crates', 'crate']); s.seq(rm, 101, 'west', ['barrel_red', 'barrel_red', 'barrel_blue', 'jerrycans', .5, 'gas', 1, 'cable_reel']); s.seq(rm, 101, 'east', ['lockers3', 'box:locker', 'lockers3', 'bench*pockets', 1, 'fire_shield']); [s.prop('decal_oil', x, 101, z) for x, z in ((286, 338), (303, 337), (318, 336), (294, 341))]; [s.prop(i, x, 101, z) for i, x, z in (('tyre_stack', 294, 331), ('tyre_stack', 295, 332), ('bucket', 310, 324))]
    # мехцех
    s.hall(184, 310, 244, 342, G0, 10, 'brick_red', gates=(('e', 326, 7, 6), ('w', 326, 5, 5))); [(dec('lathe_m', 193 + i * 8, 317, 0, 101), dec('lathe_m', 193 + i * 8, 335, 180, 101)) for i in range(4)]; dec('drill', 229, 316, 0, 101); dec('drill', 233, 316, 0, 101); dec('beams', 206, 326, 90, 101); dec('beams', 213, 326, 90, 101); dec('pallet_crates', 222, 326, 0, 101); rm = (185, 311, 243, 341); S_ALL(rm); s.seq(rm, 101, 'north', ['workbench*tools', 'box:toolbox', 'table_metal+stool', 1, 'rack_parts*tools', 'rack_parts', 1.5, 'rack_parts', 'box:toolbox', 'workbench*garage'], 192); s.seq(rm, 101, 'south', ['box:locker', 'lockers3', 'box:locker', 'lockers3', 'bench*pockets', 3, 'switchgear', 'switchgear', 3, 'gas', 'gas', 4, 'table_metal+stool', 'workbench*tools', 'box:toolbox', 'rack_boxes']); s.seq(rm, 101, 'east', ['fire_shield']); [s.prop('decal_oil', x, 101, z) for x, z in ((197, 321), (213, 331), (230, 320))]
    for rm_, n_ in (((277, 313, 327, 349), 3), ((185, 311, 243, 341), 4)): s.op = s.openings(rm_, 101); s.onwall(rm_, 101, ['poster_1', 'poster_2', 'poster_1', 'poster_3'][:n_], 2, 90); s.onwall(rm_, 101, ['shelf_tools'] * 4 + ['notice_board', 'key_board', 'shelf_empty'], 1, 120); s.onwall(rm_, 101, ['broom', 'broom'], 0, 90)
    # котельная и труба
    s.hall(186, 266, 210, 286, G0, 9, 'brick_red', gates=(('s', 198, 4, 4),)); [dec('tank_h', 191.5 + i * 6.5, 271, 0, 101) for i in range(3)]; rm = (187, 267, 209, 285); S_ALL(rm); s.seq(rm, 101, 'west', ['switchgear', 'console+arm', 'table_metal*home+stool'], rev=True); s.seq(rm, 101, 'east', ['workbench*tools', 'box:toolbox', 'barrel_rust'], rev=True); [dec('pump', x, 278, 90, 101) for x in (191.5, 198, 204.5)]; cx, cz = 217, 272; s.pad(cx - 4, cz - 4, cx + 4, cz + 4, G0, T('concrete_dirty'), 50)
    for yy in range(101, 146):
        rad = 3.4 - (yy - 101) * .028
        for a in range(-4, 5):
            for b in range(-4, 5): d = math.hypot(a, b); (q.set(cx + a, yy, cz + b, T('brick_red') if (yy - 101) // 5 % 2 or yy < 126 else T('brick_white')) if rad - 1.1 < d <= rad else None)
        q.set(cx + 4 if yy < 112 else cx + 3 if yy < 146 else 0, yy, cz, 'ladder', facing='east') if q.get(cx + (3 if yy < 112 else 2), yy, cz) else None
    # подстанция
    yard(222, 266, 246, 288, T('crushed')); fence([(221, 289), (221, 265), (247, 265), (247, 289), (221, 289)], ((231, 287, 237, 291),), 0, 'picket', 2.23 * S_) if False else None; [dec('transformer', 227 + i * 7, 271, 0) for i in range(3)]; [dec('switchgear', 226 + i * 3, 283, 180) for i in range(4)]; [dec('power_pole', 224 + i * 16, 289, 0) for i in range(2)]; dec('sign_radiation', 247, 280, 90) if False else None
    # склад и контейнеры
    s.hall(278, 266, 328, 288, G0, 8, 'corr_rust', gates=(('s', 290, 6, 5), ('s', 314, 6, 5))); rm = (279, 267, 327, 287); [dec('rack_boxes' if (i + j) % 2 else 'rack_parts', 283 + i * 2.4, 272 + j * 5, 0, 101) for i in range(16) for j in range(2) if r.random() < .85]; S_ALL(rm); s.seq(rm, 101, 'west', ['pallet_bags', 'pallet_bags', 'pallet_crates', 'pallet_crates', 'box:gun_crate']); s.seq(rm, 101, 'east', ['desk_crt*office+chair', 'box:cabinet', 'fire_shield', 'box:toolbox', 'pallet_crates', 'crate']); s.lootp(292, 101, 279, 'garage', 60); s.lootp(310, 101, 274, 'tools', 60)
    for k, (x, z, a, i) in enumerate(((190, 216, 90, 'container'), (190, 220, 90, 'container_open'), (200, 216, 90, 'container'), (200, 228, 0, 'container'), (204, 228, 0, 'container_open'), (214, 220, 90, 'container'), (222, 232, 0, 'container_open'), (230, 218, 90, 'container'))): dec(i, x, z, a)
    dec('container', 190, 216, 90, 101 + 2.625); dec('container', 200, 228, 0, 101 + 2.625); [dec(i, x, z, a) for i, x, z, a in (('pallet_crates', 212, 230, 0), ('pallet', 215, 234, 30), ('barrels', 236, 226, 0), ('pipes', 236, 238, 0), ('beams', 229, 240, 0), ('cable_reel', 218, 242, 20), ('cable_reel', 221, 243, 70), ('rings', 188, 240, 0), ('fbs_stack', 196, 243, 0))]
    # ГСМ
    yard(286, 208, 332, 250, T('concrete_dirty')); [dec('tank_h', 294 + i * 6, 216, 0) for i in range(5)]; [dec(i, x, z, a) for i, x, z, a in (('barrel_red', 290, 232, 0), ('barrel_red', 291.2, 232.4, 0), ('barrel_blue', 290.4, 233.3, 0), ('pump', 300, 228, 0), ('pump', 306, 228, 0), ('fire_shield', 324, 230, 180), ('barrels', 328, 226, 0), ('zil131', 312, 240, 90))]
    # двор
    [dec(i, x, z, a) for i, x, z, a in (('paz672', 196, 407, 90), ('volga_black', 233, 402, 180), ('mosk_green', 226, 402, 180), ('uaz469', 240, 402, 180), ('zil131_tent', 276, 372, 0), ('zil131', 284, 372, 0), ('zil131_wreck', 292, 372, 0), ('belaz', 312, 378, 180), ('belaz', 323, 378, 180), ('bukhanka', 262, 288, 0), ('gravel_pile', 300, 405, 0), ('gravel_pile', 305, 407, 40), ('gravel_pile', 302, 410, 80), ('fbs', 270, 332, 90), ('sign_quarry', 268, 424, 180), ('dumpster', 240, 372, 90), ('bench', 206, 400, 0), ('bench', 214, 400, 0), ('pallet_bags', 274, 290, 0), ('pallet_bags', 276, 290, 0))]; [s.prop('tyre_stack', x, 101, 354 - 3) for x in (274,)]
    [dec('lamp_post', x, z, a) for x, z, a in ((250, 370, 90), (266, 330, 270), (250, 290, 90), (266, 250, 270), (250, 214, 90), (300, 364, 0), (210, 364, 0), (230, 306, 180))]
# ================================================================ фабрика, галерея, станция
def plant():
    for k in range(4, 14):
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
    [dec(i, x, z, a, y) for i, x, z, a, y in (('conveyor', 434.5, 214, 0, 101), ('conveyor', 434.5, 218.5, 0, 101), ('generator', 444, 212, 90, 101), ('console', 443, 222, 270, 120), ('rack19', 446, 219, 270, 120), ('desk_crt', 443, 228, 180, 120), ('armchair_office', 443, 226, 180, 120), ('switchgear', 446, 230, 270, 101), ('switchgear', 446, 227, 270, 101), ('pump', 414.5, 206, 90, 101), ('barrels', 415, 228, 0, 101), ('gas', 414, 222, 90, 101))]; rm = (413, 203, 447, 232); [(S_ALL(rm, y), s.seq(rm, y, sd, it, a, b_)) for y, sd, it, a, b_ in ((101, 'south', ['box:toolbox', 'workbench*tools', 'box:locker'], 433, 447), (111, 'west', ['box:toolbox', 'rack_parts*tools'], 205, 214), (120, 'south', ['box:pc_case', 'box:cabinet'], 437, 447))]
    # бункеры над путями
    s.at('gallery', 430.5, 113, 202 - 8, 0, False); X0, Z0, X1, Z1 = 416, 176, 446, 186
    s.pad(X0 - 2, Z0 - 4, X1 + 2, Z0 - 1, G0, T('crushed'), 4); [q.fill(x, 101, z, x + 1, 109, z, T('concrete_dirty')) for x in (X0, X0 + 10, X1 - 11, X1 - 1) for z in (Z0, Z1)]; q.fill(X0, 110, Z0, X1, 110, Z1, T('concrete_dirty')); q.shell(X0, 111, Z0, X1, 121, Z1, T('corr_blue')); q.fill(X0, 122, Z0, X1, 122, Z1, T('corr_gray')); q.fill(429, 116, Z1, 432, 119, Z1, 0); q.fill(X0 + 1, 115, Z0 + 1, X1 - 1, 115, Z1 - 1, T('grate')); [(q.fill(x, 110, 180, x + 3, 110, 182, 0), q.shell(x - 1, 109, 179, x + 4, 109, 183, T('corr_rust')), q.fill(x, 111, 180, x + 3, 114, 182, 0)) for x in (421, 430, 438)]; [q.fill(x, 111, Z0 + 1, x, 114, Z1 - 1, T('corr_rust')) for x in (426, 436)]
    [q.set(X1 + 1, yy, 181, 'ladder', facing='east') for yy in range(101, 116)]; q.fill(X1, 116, 181, X1, 117, 181, 0)
# ================================================================ станция и поезда
def rails():
    for zc in (181, 189):
        for x in range(N):                                                          # обе колеи — от края до края карты
            for dz in (-1, 0, 1):
                y = 100; q.fill(x, y + 1, zc + dz, x, y + 6, zc + dz, 0) if q.get(x, y + 2, zc + dz) not in q.soft and not 200 < x < 640 else None; q.set(x, y + 1, zc + dz, T('rails', axis='x', rail=dz != 0))
    s.mark(0, 176, N - 2, 193, 0)
    for z in range(176, 194):                                                       # переезд: настил между рельсами вровень с ними
        for x in range(254, 263): v = R.states[q.get(x, 101, z)]; (q.set(x, 101, z, 'staldecor:asphalt_layer', layers=2) if v[0] == 'minecraft:air' and any(R.states[q.get(x, 101, z + e)][0] == 'staldecor:rails' for e in (-1, 1)) else None)
    [dec(i, x, z, a) for i, x, z, a in (('sign_chevron', 266, 174, 180), ('sign_chevron', 250, 196, 0), ('lamp_post', 268, 194, 200), ('vaz_beige', 259, 196, 12))]; [s.prop(i, x, s.y(x, z) + 1, z, ro) for i, x, z, ro in [('barrier' if k < 4 else 'barrier_end', 254 + k, 174, 0) for k in range(5)]]
    for x0, z, n in ((366, 181, 5), (490, 189, 4), (560, 181, 3), (218, 189, 3)):                                                       # составы: шаг 18, между вагонами клетка со сцепкой
        for k in range(n):
            q.put('gondola', x0 + 18 * k, 102, z, 90, (0, -9, 0), False)
            if k: s.prop('coupler', x0 + 18 * k - 9, 102, z, 0)
    s.prop('coupler', 366 - 9, 102, 181, 0)                                                                                             # состав под погрузкой: передняя сцепка свободна
    s.hall(346, 198, 370, 212, G0, 6, 'brick_white', gates=(('s', 358, 3, 3), ('n', 358, 3, 3)), roof='corr_rust'); rm = (347, 199, 369, 211); S_ALL(rm); s.seq(rm, 101, 'west', ['desk_crt*office+chair', 'box:cabinet', 'radio']); s.seq(rm, 101, 'east', ['cot_bare', 'box:duffel', 'burzhuika', 'table_kitchen*food+stool']); s.seq(rm, 101, 'south', ['bench', 'bench'], 360); [s.put_in('bench', rm, 101, x, 205, 0) for x in (353, 356)]; s.litter(rm, 101, [('papers', 2), ('bottles', 1), ('leaves_pile', 2)]); yard(336, 194, 380, 197, T('concrete_dirty'), 101); [dec('lamp_post', x, 193, 180, 101) for x in (340, 358, 376)]; [dec('bench', x, 197, 180, 102) for x in (344, 372)]
# ================================================================ карьер
def pit():
    ex_, ez_, yw = EXC; ex = s.at('excavator', ex_, FLOOR + 1, ez_, yw, False); print('экскаватор', ex, len(q.form('excavator', yw, (0, 0, 0)))); s.mark(int(ex_) - 16, int(ez_) - 16, int(ex_) + 16, int(ez_) + 16, 0)
    [dec('conveyor', 449 - i * 3.17, 421 - i * 3.17, 45, 75, strict=False) for i in range(14)]                                      # от отвальной стрелы к галерее
    for t, dd, i, a in ((8, 45, 'belaz', 200), (350, 52, 'belaz', 215), (20, 60, 'dozer', 250), (100, 40, 'belaz', 80), (330, 14, 'zil131_wreck', 60), (180, 14, 'uaz469_wreck', 20), (225, 14, 'dozer', 330), (285, 14, 'power_pole', 0), (255, 14, 'power_pole', 0), (212, 14, 'power_pole', 0), (310, 14, 'power_pole', 0), (345, 14, 'power_pole', 0), (15, 14, 'power_pole', 0), (222, 40, 'pump', 90), (262, 38, 'pipes', 80), (120, 40, 'gravel_pile', 0), (113, 41, 'gravel_pile', 30), (125, 37, 'gravel_pile', 0)):
        x, z = ring(t, dd); a = round(a / 5) * 5; dec(i, x, z, a) or dec(i, x + 3, z + 2, a) or dec(i, x - 3, z - 3, a)
    # бытовка смены на дне: вагончик, навес, стол, прожектор — здесь лут рабочих
    x, z = 566, 345; [dec(i, x + a, z + b, c) for i, a, b, c in (('container_open', 0, 0, 90), ('container', 0, 5, 90), ('table_metal', -6.5, 0, 90), ('stool', -7.4, -.6, 90), ('stool', -7.4, .7, 90), ('floodlight', -9, 5, 60), ('generator', 1, 9, 0), ('jerrycans', 3.4, 9.6, 0), ('barrel_red', 4.6, 9, 0), ('barrel_red', 5.2, 9.8, 0))]; s.lootp(x - 6.5, s.y(x - 6, z) + 1.87, z, 'food', 80, True); s.lootp(x - 2, s.y(x, z) + 1, z, 'garage', 70); s.lootp(x + 3, s.y(x, z) + 1, z + 7, 'tools', 70)
    [s.lootp(a, s.y(a, b) + 1, b, c, 50) for a, b, c in ((478, 340, 'tools'), (505, 362, 'garage'), (424, 345, 'home'))]
# ================================================================ деревня
m_gv = {'__name__': 'gv', '__file__': D + '/../village/gen_village.py'}; exec(compile(open(D + '/../village/gen_village.py').read().replace("os.path.expanduser('~/w/map18')", repr(D + '/../map18')), 'gv', 'exec'), m_gv)
def village_kit():
    """house — дом с историей, plot — дом с двором; их берут и другие карты"""
    m = m_gv; hata, plan, _rot, _rotp = m['hata'], m['plan'], m['_rot'], m['_rotp']; looks = list(m['LOOKS'])
    def house(kind, look, ruin, fx, fz, rot, seed, story):
        """fx, fz — середина фасада на линии улицы. story — что здесь случилось:
        left — уехали в спешке; nailed — хозяева заколотили и ушли; siege — заперлись внутри, но беда была уже в доме; ruin — разруха; camp — потом ночевали сталкеры"""
        g = hata(seed, kind, ruin, look); P = plan(kind, random.Random(seed)); mnx, mnz, mxx, mxz = g.bbox(); W, Dp = mxx - mnx + 1, mxz - mnz + 1; w, d = (W, Dp) if rot % 2 == 0 else (Dp, W); x0, z0 = {0: (fx - w // 2, fz), 1: (fx - w + 1, fz - d // 2), 2: (fx - w // 2, fz - d + 1), 3: (fx, fz - d // 2)}[rot]; y = s.y(x0 + w // 2, z0 + d // 2); s.pad(x0 - 1, z0 - 1, x0 + w, z0 + d, y, 'coarse_dirt', 18); T3 = lambda x, z: (lambda p: (p[0] + x0, p[1] + z0))(_rot(x - mnx, z - mnz, rot, W, Dp))
        for (x, yy, z), (n, p) in g.b.items():
            a, b = T3(x, z); ns = n.split(':')[0]
            if ns not in ('minecraft', 'stalhouse', 'stalflora') or n[10:] in ('chest', 'composter', 'hay_block', 'barrel', 'crafting_table', 'cauldron', 'loom', 'smoker'): n, p = 'minecraft:air', ()
            q.set(a, y + yy, b, R.id(n, **dict(_rotp(p, rot))))
        st = lambda x, yy, z: (lambda e: (e[0], dict(e[1])))(R.states[q.get(x, yy, z)]); full = dict(left=.6, nailed=1., siege=.9, ruin=.25, camp=.45)[story]; doors = []
        for dx, dz, _ in P['doors']:                                              # наружные двери: клетка и куда смотрят наружу
            a, b = T3(dx, dz); n, p = st(a, y + 1, b); outs = [f for f, v in VEC.items() if 'door' in n and p.get('facing') == OPP_[f]] or [f for f, v in VEC.items() if s.soft(q.get(a + v[0], y + 1, b + v[1])) and (a + v[0] - x0) * (a + v[0] - x0 - w + 1) >= 0 or (b + v[1] - z0) * (b + v[1] - z0 - d + 1) >= 0]; doors.append((a, b, outs[0] if outs else 'north'))
        # комнаты: прямоугольники без стен
        rooms = []
        for up, m in ((0, P['rooms']), (1, P['up'] or {})):
            by = {}; [by.setdefault(nm, []).append(T3(*c)) for c, nm in m.items()]
            for nm, c in by.items():
                yy = y + 1 + up * 3; fr = {p for p in c if s.soft(q.get(p[0], yy, p[1])) and s.soft(q.get(p[0], yy + 1, p[1])) and q.get(p[0], yy - 1, p[1]) != 0}
                if len(fr) < 4: continue
                xs, zs = sorted({p[0] for p in fr}), sorted({p[1] for p in fr}); nx, nz = max(sum((a, b) in fr for b in zs) for a in xs), max(sum((a, b) in fr for a in xs) for b in zs); xs, zs = [a for a in xs if sum((a, b) in fr for b in zs) >= .55 * nx], [b for b in zs if sum((a, b) in fr for a in xs) >= .55 * nz]
                if xs and zs: rooms.append((nm.strip(), (xs[0], zs[0], xs[-1], zs[-1]), yy))
        ground = [e for e in rooms if e[2] == y + 1]; walls = [(a, b, st(a, y + 1, b)[1].get('facing')) for a in range(x0, x0 + w) for b in range(z0, z0 + d) if st(a, y + 1, b)[0].startswith(('stalhouse:wall_', 'stalhouse:window_')) and st(a, y + 1, b)[1].get('corner') != 'true']
        wins = [(a, yy, b, st(a, yy, b)[1]['facing']) for a in range(x0, x0 + w) for yy in (y + 2, y + 5) for b in range(z0, z0 + d) if st(a, yy, b)[0].startswith('stalhouse:window_')]; out = lambda a, b, f, k=1: (a + VEC[f][0] * k, b + VEC[f][1] * k); suf = lambda n: '_blue' if n.endswith('_blue') else '_green' if n.endswith('_green') else ''
        last = max(ground, key=lambda e: min(abs((e[1][0] + e[1][2]) / 2 - a) + abs((e[1][1] + e[1][3]) / 2 - b) for a, b, _ in doors)) if ground else None; near = lambda e, a, b: max(e[1][0] - a, a - e[1][2], 0) + max(e[1][1] - b, b - e[1][3], 0)
        breach = None; hatch = None; pv = [k for k in sorted((e for e in g.b if g.b[e][0].endswith('calcite') or g.b[e][0].endswith(':furnace')), key=lambda e: (e[1], e[0], e[2]))]
        if len(pv) == 8:                                                          # русская печь вместо куба: топка — туда, где свободнее
            c_ = [T3(e[0], e[2]) for e in pv[:4]]; X_, Z_ = min(e[0] for e in c_), min(e[1] for e in c_); fr_ = {f: sum(q.get(X_ + a + VEC[f][0] * k + (VEC[f][0] > 0), y + 1, Z_ + b + VEC[f][1] * k + (VEC[f][1] > 0)) == 0 or s.soft(q.get(X_ + a + VEC[f][0] * k + (VEC[f][0] > 0), y + 1, Z_ + b + VEC[f][1] * k + (VEC[f][1] > 0))) for k in (1, 2) for a, b in (((0, 0), (1, 0)) if VEC[f][1] else ((0, 0), (0, 1)))) for f in DIRS}; f = max(DIRS, key=lambda k: fr_[k])
            [q.set(a, y + k, b, 0) for a, b in c_ for k in (1, 2)]; s.at('stove_rus', X_ + 1, y + 1, Z_ + 1, {'south': 0, 'east': 90, 'north': 180, 'west': 270}[f]) or print('печь не встала', kind, fx, fz, f, fr_, s.fail[-1])
        if story in ('siege', 'nailed') and last: a, b, f = doors[0]; breach = doors[0]; [q.set(a, y + k, b, 'stalhouse:door_broken', facing=f, half=h_) for k, h_ in ((1, 'lower'), (2, 'upper'))]      # вошли через дверь: выломана
        if 'loft' in P:                                                            # холодный чердак: старьё и тайник
            (a, b), (c, e) = T3(*P['loft'][:2]), T3(*P['loft'][2:4]); lf = (min(a, c), min(b, e), max(a, c), max(b, e)); yy = y + P['loft'][4]; s.litter(lf, yy, [(i, 1) for i in r.sample(('suitcase', 'basket', 'jars', 'books', 'clothes', 'crate_broken', 'potato_sacks', 'chair_over', 'cardboard', 'mattress'), 6)]); q.get(lf[2], yy, lf[3]) == 0 and q.get(lf[2], yy - 1, lf[3]) != 0 and s.box('duffel', lf[2], yy, lf[3], 'north'); s.lootp((lf[0] + lf[2]) // 2, yy, lf[1] + 1, 'home', 60)
        for nm, rm, yy in rooms: s.home(nm, rm, yy, full, not (story == 'siege' and last and rm == last[1]))
        if story in ('siege', 'nailed') and breach:
            for a, yy, b, f in wins:
                if (a, b) == breach[:2]: continue
                n, p = st(a, yy, b); q.set(a, yy, b, 'stalhouse:window_boarded' + suf(n), **p); o_ = out(a, b, f)
                if s.soft(q.get(o_[0], yy, o_[1])) and r.random() < .85: q.set(o_[0], yy, o_[1], 0); s.stick('boards_window', o_[0], yy, o_[1], OPP_[f])
            for a, b, f in doors:
                if (a, b, f) == breach: continue
                n, p = st(a, y + 1, b)
                if 'door' not in n: s.q.door(a, y + 1, b, OPP_[f], 'spruce_door')
                o_ = out(a, b, f); [q.set(o_[0], y + k, o_[1], 0) for k in (1, 2) if R.states[q.get(o_[0], y + k, o_[1])][0].startswith('stalflora')]; s.q.get(o_[0], y + 1, o_[1]) == 0 and s.prop('boards_door', o_[0], y + 1, o_[1], {'north': 8, 'east': 12, 'south': 0, 'west': 4}[f], inset=False)
            a, b, f = breach; o_, i_ = out(a, b, f), out(a, b, f, -1); [q.set(o_[0], y + k, o_[1], 0) for k in (1, 2) if R.states[q.get(o_[0], y + k, o_[1])][0].startswith('stalflora')]; q.get(o_[0], y + 1, o_[1]) == 0 and s.prop('boards_torn', o_[0], y + 1, o_[1], {'north': 8, 'east': 12, 'south': 0, 'west': 4}[f], inset=False)
            p, h_ = (i_, f) if story == 'siege' else (out(a, b, f, 2), f); s.soft(q.get(p[0], y + 1, p[1])) and q.set(p[0], y + 1, p[1], 'stalhouse:door_fallen', facing=h_)                    # у siege вышибли внутрь, у nailed сорвали наружу
            # надпись у двери
            da, db, df = doors[0]; sx, sz = -VEC[df][1], VEC[df][0]; o_ = out(da, db, df)
            for k in (2, -2, 1, -1, 3, -3):
                p = (o_[0] + sx * k, y + 2, o_[1] + sz * k); n = st(p[0] - VEC[df][0], y + 2, p[2] - VEC[df][1])[0]
                if s.soft(q.get(*p)) and n.startswith('stalhouse:wall_'): q.set(*p, 0); s.stick('decal_text_help' if story == 'siege' and seed % 2 else 'decal_text_in' if story == 'siege' else r.choice(('decal_text_dead', 'decal_text_out')), *p, OPP_[df]); break
        if story == 'siege' and breach:
            nm, rm, yy = last; x1_, z1_, x2_, z2_ = rm; free = lambda e: [(a, b) for a in range(e[1][0], e[1][2] + 1) for b in range(e[1][1], e[1][3] + 1) if q.get(a, e[2], b) == 0 and R.states[q.get(a, e[2] - 1, b)][0] != 'staldecor:decor']; dead = 0
            for a, b, f in doors[1:]:                                              # остальные двери изнутри подпёрты
                i_ = out(a, b, f, -1); q.get(i_[0], y + 1, i_[1]) == 0 and s.prop('barricade', i_[0], y + 1, i_[1], S16_[f], inset=True)
            fr = free(last)
            if fr:                                                                 # люк в подпол выломан снизу — оно пришло оттуда
                c = min(fr, key=lambda p: -abs(p[0] - breach[0]) - abs(p[1] - breach[1])); q.set(c[0], yy, c[1], 'stalhouse:hatch_torn', facing=OPP_[breach[2]]); [s.prop('planks_mess' if k else 'decal_claws' if False else 'decal_blood_floor', p[0], yy, p[1]) for k, p in enumerate(sorted([p for p in fr if p != c], key=lambda p: abs(p[0] - c[0]) + abs(p[1] - c[1]))[:2])]
                fr = free(last); line_ = sorted(fr, key=lambda p: abs(p[0] - breach[0]) + abs(p[1] - breach[1]))
                for a, b in line_[:3]: s.prop('decal_blood_drag', a, yy, b, 4 if breach[2] in ('north', 'south') else 0)     # волокли к пролому
                fr = free(last); [(lambda p: (s.prop('decal_blood_floor', p[0], yy, p[1])))(r.choice(fr)) for _ in range(2) if fr]; s.body(rm, yy); s.body(rm, yy, ('remains',)); s.litter(rm, yy, [('mattress', 1), (r.choice(('toys', 'lamp_kerosene', 'jars')), 1), ('pots' if r.random() < .5 else 'suitcase', 1)]); fr = free(last); fr and s.prop('shells', *(lambda p: (p[0], yy, p[1]))(r.choice(fr))); fr = free(last); fr and s.prop('candles', *(lambda p: (p[0], yy, p[1]))(r.choice(fr))); line_ and [s.lootp(*(lambda p: (p[0], yy, p[1]))(r.choice(line_)), k, w_) for k, w_ in (('ammo', 70), ('med', 55))]
            for e in ground:                                                       # следы по стенам и на полу в остальных комнатах
                fr = free(e); wl = [(a, b, f) for a, b in fr for f in DIRS if (lambda v: v[0].startswith(('stalhouse:wall_', 'stalhouse:part_')))(st(a + VEC[f][0], y + 2, b + VEC[f][1])) and q.get(a, y + 2, b) == 0]; r.shuffle(wl)
                for (a, b, f), k in zip(wl, ['decal_claws', 'decal_blood', 'decal_bullets', 'decal_blood', 'decal_claws', 'decal_blood', 'decal_text_help'][:7 if e is last else 3]): s.stick(k, a, y + 2, b, f)
                if e is not last and fr: a, b = r.choice(fr); s.prop(r.choice(('decal_blood_floor', 'shells', 'candles', 'bottles')), a, e[2], b); r.random() < .4 and s.body(e[1], e[2], ('body_tarp',))
            for a, b, f in doors: o_ = out(a, b, f); p = (o_[0] - VEC[f][1], y + 2, o_[1] + VEC[f][0]); s.soft(q.get(*p)) and st(p[0] - VEC[f][0], y + 2, p[2] - VEC[f][1])[0].startswith('stalhouse:wall_') and s.stick('decal_claws', *p, OPP_[f])
            SIEGE.append((breach[0], y + 1, breach[1], last))
        if story == 'left':                                                        # дверь настежь, вещи, что не увезли, у порога
            for a, b, f in doors:
                for k in (1, 2):
                    n, p = st(a, y + k, b)
                    if 'door' in n: q.set(a, y + k, b, n, **{**p, 'open': 'true'})
                o_ = out(a, b, f, 2); o2 = (o_[0] + VEC[f][1], o_[1] + VEC[f][0]); s.soft(q.get(o_[0], y + 1, o_[1])) and (q.set(o_[0], y + 1, o_[1], 0), s.prop('papers', o_[0], y + 1, o_[1])); s.soft(q.get(o2[0], y + 1, o2[1])) and (q.set(o2[0], y + 1, o2[1], 0), s.prop('crate_broken', o2[0], y + 1, o2[1]))
        if story == 'ruin':
            for nm, rm, yy in rooms: s.litter(rm, yy, [('rubble_small', 2), ('bricks_scatter', 1), ('leaves_pile', 2), ('decal_moss_floor', 1), ('glass_floor', 1)])
        if story == 'camp' and ground:                                             # ночёвка сталкеров: лежаки, свечи, тайник
            nm, rm, yy = max(ground, key=lambda e: (e[1][2] - e[1][0] + 1) * (e[1][3] - e[1][1] + 1)); s.op = s.openings(rm, yy); [s.seq(rm, yy, k, ['cot_bare', 'box:gun_crate' if k == 'north' else 'box:duffel']) for k in ('north', 'south')]; s.litter(rm, yy, [('cans', 2), ('bottles', 2), ('candles', 2), ('cardboard', 2)]); s.lootp((rm[0] + rm[2]) // 2, yy, (rm[1] + rm[3]) // 2, 'ammo', 70)
        if story in ('left', 'nailed', 'camp') and seed % 2:                       # люк в подпол в кухне
            fr = [(a, b, e[2]) for e in ground if e[0] in ('кухня', 'сени') for a in range(e[1][0], e[1][2] + 1) for b in range(e[1][1], e[1][3] + 1) if q.get(a, e[2], b) == 0]; fr and (lambda p: q.set(p[0], p[2], p[1], 'stalhouse:hatch', facing=r.choice(DIRS)))(r.choice(fr))
        for a, yy, b, f in wins:                                                   # под битыми окнами — стекло
            i_ = out(a, b, f, -1)
            if 'broken' in st(a, yy, b)[0] and q.get(i_[0], yy - 1, i_[1]) == 0 and r.random() < .7: s.prop('glass_floor', i_[0], yy - 1, i_[1])
        return x0, z0, w, d, y
    m_gv['HOUSE'] = house
    YARD_D = {(314, 726): 16, (314, 778): 20}                                   # угловые дворы короче: задняя межа общая с соседом
    def plot(kind, look, ruin, fx, fz, rot, seed, story, pw=22, pd=27):
        x0, z0, w, d, y = house(kind, look, ruin, fx, fz, rot, seed, story); bx, bz = {0: (0, 1), 1: (-1, 0), 2: (0, -1), 3: (1, 0)}[rot]; sx, sz = -bz, bx; put = lambda i, b, a, yaw=0: dec(i, fx + bx * b + sx * a + .5, fz + bz * b + sz * a + .5, (yaw + {0: 180, 1: 90, 2: 0, 3: 270}[rot]) % 360)
        FR = dict(south=0, west=4, north=8, east=12); back = {(0, 1): 'south', (0, -1): 'north', (1, 0): 'east', (-1, 0): 'west'}[(bx, bz)]; hs = FR[OPP_[back]]; cell = lambda b, a: (fx + bx * b + sx * a, fz + bz * b + sz * a)
        def pp(i, b, a, ro=None):
            (x, z) = cell(b, a); yy = s.y(x, z) + 1
            if s.occ[z, x] or not s.soft(q.get(x, yy, z)): return False
            s.mark(x, z, x, z, 0); return s.prop(i, x, yy, z, r.randrange(16) if ro is None else ro)
        if seed % 3 == 0:                                                          # сарай в глубине двора
            sg = m['shed'](seed, 5, 4, r.choice(('slate', 'tin'))); (cx_, cz_) = cell(22, 7); w_, d_ = (5, 4) if rot % 2 == 0 else (4, 5); X0, Z0 = cx_ - w_ // 2, cz_ - d_ // 2
            if not s.occ[Z0 - 1:Z0 + d_ + 1, X0 - 1:X0 + w_ + 1].any():
                yy = s.y(cx_, cz_); s.pad(X0, Z0, X0 + w_ - 1, Z0 + d_ - 1, yy, 'coarse_dirt', 6); [q.set(*(lambda p: (p[0] + X0, yy + k[1], p[1] + Z0))(_rot(k[0], k[2], (rot + 2) % 4, 5, 4)), R.id(n_, **dict(_rotp(p_, (rot + 2) % 4)))) for k, (n_, p_) in sg.b.items()]
                rs = (X0 + 1, Z0 + 1, X0 + w_ - 2, Z0 + d_ - 2); s.op = s.openings(rs, yy + 1); s.litter(rs, yy + 1, [(i, 1) for i in r.sample(('potato_sacks', 'crate_bottles', 'tub', 'jars', 'bucket', 'basket'), 2)]); s.onwall((X0, Z0, X0 + w_ - 1, Z0 + d_ - 1), yy + 1, [], 0); s.lootp(cx_, yy + 1, cz_, 'tools', 70)
        pool = [('woodpile', 19, -7, 90, 0), ('kennel', 20, 7, 0, 0), ('bench', 17, 3, 0, 0), ('well', 24, -3, 0, 0), ('haystack', 23, 3, 0, 0), ('P:outhouse', 26, -8, hs, 1), ('P:clothesline', 16, 0, 0 if bx == 0 else 4, 1), ('P:chop_block', 17, -5, None, 1), ('P:wheelbarrow', 18, 5, None, 1), ('P:tub', 15, 4, None, 1), ('P:bicycle', 15, -4, None, 1), ('P:stroller', 14, 6, None, 1), ('P:crate_bottles', 15, 7, None, 1)]
        yard_ = [('P:outhouse', 26, -8, hs, 1)] + r.sample(pool[:5], 2) + r.sample(pool[6:], 4)
        for i, b, a, yw, pr in yard_: pp(i[2:], b, a, yw) if pr else put(i, b, a, yw)
        if r.random() < .45: [pp('beehive', 21 + k % 2 * 2, -4 + k * 2, hs) for k in range(3)]
        [pp('tyre_bed', -1, a) for a in (-4, 4) if r.random() < .5]; r.random() < .5 and pp('scarecrow', 20, 0, hs)
        # огород
        for b in range(16, 25):
            for a in range(-5, 5):
                x, z = int(fx + bx * b + sx * a), int(fz + bz * b + sz * a)
                if not s.occ[z, x] and (b % 2): q.set(x, s.y(x, z), z, 'coarse_dirt')
        # на стенах дома: ящик для писем у двери, лестница и инструмент
        for i, up, n_ in (('mailbox', 2, 1), ('ladder_lean', 1, 1), ('tools_lean', 1, 1)):
            cand = [(a, b, f) for a in range(x0 - 1, x0 + w + 1) for b in range(z0 - 1, z0 + d + 1) for f in DIRS if s.soft(q.get(a, y + up, b)) and s.soft(q.get(a, y + 1, b)) and 'stalprops' not in R.states[q.get(a, y + up, b)][0] and R.states[q.get(a + VEC[f][0], y + up, b + VEC[f][1])][0].startswith('stalhouse:wall_') and R.states[q.get(a + VEC[f][0], y + 3, b + VEC[f][1])][0].startswith('stalhouse:wall_') and dict(R.states[q.get(a + VEC[f][0], y + up, b + VEC[f][1])][1]).get('facing') == OPP_[f]]
            if cand and r.random() < .6: a, b, f = r.choice(cand); q.set(a, y + up, b, 0); s.stick(i, a, y + up, b, f)
        cr = lambda b, a: (fx + .5 - bx * 3 + bx * b + sx * a, fz + .5 - bz * 3 + bz * b + sz * a); h_, D3 = pw / 2, YARD_D.get((fx, fz), pd + 3)      # забор вокруг двора: калитка у крыльца, лаз на задах
        fk = 'picketb' if seed % 5 in (1, 3) else 'picket'
        if kind != 'shop':
            [fence(l, miss=.05 + ruin * .3, bad=.12 + ruin * .4, i=fk, out=(fx + bx * 8, fz + bz * 8)) for l in ([cr(0, -1), cr(0, -h_), cr(D3, -h_), cr(D3, -1.1)], [cr(0, 1), cr(0, h_), cr(D3, h_), cr(D3, 1.1)])]
            if seed % 7 != 2:                                                      # калитка на левом столбе, распахнута во двор
                (gx_, gz_), aw = cr(0, -1), {(0, 1): 270, (0, -1): 90, (1, 0): 0, (-1, 0): 180}[(bx, bz)]; s.hang(fk + '_gate', gx_ + bx * .08, s.y(int(gx_), int(gz_)) + 1, gz_ + bz * .08, (aw + (15 if seed % 2 else -10)) % 360) or print('калитка не встала', fx, fz)

        return x0, z0, w, d, y
    m_gv['PLOT'] = plot; return looks, house, plot
def village():
    looks, house, plot = village_kit(); m = m_gv
    HS = [('classic', 298, 668, 1, 'left'), ('veranda', 298, 694, 1, 'siege'), ('long', 298, 721, 1, 'nailed'), ('attic', 298, 748, 1, 'siege'), ('duplex', 298, 775, 1, 'ruin'), ('small', 298, 801, 1, 'camp'), ('office', 314, 672, 3, 'left'), ('twostory', 314, 700, 3, 'siege'), ('lshape', 314, 726, 3, 'nailed'), ('dacha', 314, 778, 3, 'siege'), ('banya', 314, 803, 3, 'left'), ('shop', 338, 743, 2, 'left'), ('classic', 366, 743, 2, 'siege'), ('small', 393, 743, 2, 'nailed'), ('veranda', 342, 758, 0, 'camp'), ('attic', 370, 758, 0, 'ruin'), ('dacha', 397, 758, 0, 'nailed')]
    for k, (kd, fx, fz, rot, stt) in enumerate(HS): plot(kd, 'shop' if kd == 'shop' else 'banya' if kd == 'banya' else [l for l in looks if l not in ('shop', 'banya')][(k * 5) % (len(looks) - 2)], dict(left=.2, nailed=0., siege=.1, ruin=.7, camp=.4)[stt], fx, fz, rot, 100 + k * 7, stt)
    # ферма
    s.hall(200, 744, 236, 764, s.y(218, 754), 7, 'brick_red', gates=(('e', 754, 5, 5),), roof='corr_rust'); y = s.y(218, 754) + 1; [dec(i, x, z, a) for i, x, z, a in (('mtz80', 247, 748, 90), ('mtz80_wreck', 244, 770, 200), ('haystack', 206, 772, 0), ('haystack', 212, 775, 0), ('haystack', 209, 780, 0), ('zil131_wreck', 226, 778, 300), ('woodpile', 220, 741, 0))]; rm = (201, 745, 235, 763); S_ALL(rm, y); s.seq(rm, y, 'west', ['haystack', 'haystack', 'haystack', 'haystack']); s.seq(rm, y, 'north', ['workbench*tools', 'box:toolbox', 'table_metal', 'barrel_blue', 'barrel_rust', 1, 'pallet_bags', 'pallet_bags', 'crate*food'], 214); s.seq(rm, y, 'south', ['woodpile', 'woodpile', 2, 'cot_bare', 'box:duffel'], 214); s.litter(rm, y, [('decal_blood_floor', 2), ('leaves_pile', 4)]); s.body((216, 750, 230, 758), y, ('body_tarp',)); s.body((216, 750, 230, 758), y, ('body_tarp',))
    # улица: брошенные машины, автобус эвакуации, перегороженная дорога
    for i, x, z, a in (('vaz_beige', 303, 679, 5), ('mosk_orange', 311, 740, 170), ('vaz_burnt', 304, 790, 60), ('bukhanka_med', 309, 663, 180), ('vaz_wagon', 354, 749, 85), ('volga_white', 382, 752, 100), ('well', 318, 747, 0), ('dumpster', 327, 746, 0), ('paz672', 308, 712, 15), ('vaz_blue', 303, 733, 355)): dec(i, x, z, a)
    [s.prop('sign_village', x, s.y(x, z) + 1, z, ro) for x, z, ro in ((298, 652, 8), (312, 814, 0), (428, 757, 12))]
    [s.prop(i, x, s.y(x, z) + 1, z) for i, x, z in (('suitcase', 305, 707), ('suitcase', 309, 716), ('stroller', 304, 722), ('toys', 305, 723), ('clothes', 310, 709), ('suitcase', 331, 751), ('bicycle', 345, 752), ('basket', 326, 753), ('crate_bottles', 334, 745), ('crate_bottles', 335, 745), ('trash_bags', 325, 745), ('trash_pile', 330, 747), ('papers', 306, 705), ('papers', 309, 720), ('decal_blood_floor', 307, 719), ('papers', 304, 716), ('cardboard', 311, 718), ('shells', 307, 742), ('decal_soot_floor', 304, 787), ('decal_soot_floor', 305, 792), ('body_tarp', 309, 706), ('remains', 303, 724)) if s.soft(q.get(x, s.y(x, z) + 1, z))]
    [dec('power_pole', 302.6, z, 90) for z in range(657, 816, 24)]; [dec('power_pole', x, 747.4, 0) for x in range(330, 420, 24)]; [dec('lamp_post', 310.4, z, 270) for z in (684, 736, 790)]
ZONES = [(r, 'bench') for r in ((277, 313, 327, 349), (185, 311, 243, 341), (200, 744, 236, 764))]; SIEGE = []; OPP_ = dict(north='south', south='north', east='west', west='east'); S16_ = dict(north=0, east=4, south=8, west=12)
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
    W_ = lambda k, i, sd, t, y=BY + 1: s.wall(i, A_[k][:4], y, sd, t); F_ = lambda k, i, first=None: s.around(A_[k][:4], BY + 1, i, first)
    [W_('cp', 'console', 'north', x) for x in (740, 742, 744, 746, 753, 755, 757, 759)]; [W_('cp', 'rack19', 'west', z) for z in (432, 433, 434, 435)]; [W_('cp', 'mainframe', 'east', z) for z in (431, 432.4, 433.8)]; [dec('armchair_office', x, 432, 180, BY + 1) for x in (741, 745, 754, 758)]; dec('map_table', 750, 440, 0, BY + 1); [dec('chair', x, z, a, BY + 1) for x, z, a in ((748.5, 438.4, 0), (751.5, 438.4, 0), (749.5, 441.6, 180), (751.5, 441.6, 180))]; [dec('desk_crt', x, 445, 0, BY + 1) for x in (740, 744, 756, 760)]; [dec('chair', x, 443.6, 0, BY + 1) for x in (740, 744.3, 756, 760)]; [dec('mainframe', 762.5, z, 270, BY + 1) for z in (443.5, 445, 446.5)]; [dec('rack19', x, 435.5, 0, BY + 1) for x in (742.5, 743.5, 757.5, 758.5)]; [q.fill(x, BY + 1, z, x, BY + 7, z, 'stalunder:rib') for x in (744, 757) for z in (438, 446)]; F_('cp', ['radio', 'radio', 'box:pc_case', 'periscope', 'box:safe', 'box:cabinet', 'box:cabinet', 'mask_shelf', 'fire_shield']); s.lootp(750, BY + 2, 440, 'science', 90)
    [dec('mainframe', 771 + i * 1.3, 436 + j * 5, 0, BY + 1) for i in range(5) for j in range(2)]; [W_('evm', 'rack19', 'east', z) for z in (434, 435, 436, 437, 438)]; F_('evm', ['console+arm', 'console+arm', 'box:pc_case', 'desk_crt*tech+chair', 'box:cabinet', 'rack19', 'rack19', 'box:pc_case'])
    [W_('fvu', 'vent_unit', 'north', x) for x in (832, 835, 838, 841)]; F_('fvu', ['water_tank', 'water_tank', 'pump', 'pump', 'switchgear', 'workbench*tools', 'box:toolbox', 'mask_shelf', 'gas', 'barrel_blue', 'barrel_blue'], 'south')
    for x in range(738, 761, 3): dec('bunk', x, 460.6, 0, BY + 1) if not 746 < x < 752 else None; dec('bunk', x, 472.2, 180, BY + 1) if x not in (741, 756, 759) else None
    F_('kaz', ['lockers3', 'box:locker', 'lockers3', 'box:locker', 'box:coat_rack', 'gun_rack', 'mask_shelf', 'box:duffel', 'table_metal*home+stool'], 'west'); [dec('bunk', x, 466.4, 0, BY + 1) for x in (739, 742, 745, 754, 757)]
    [dec('table_metal', 767.5 + i * 3, z + .5, 0, BY + 1) for i in range(5) for z in (461, 465, 469)]; [dec('stool', 767.5 + i * 3 + a, z + .5 + b, r.choice((0, 15, 345)), BY + 1) for i in range(5) for z in (461, 465, 469) for a in (0, .9) for b in (-1, 1) if r.random() < .75]; S_ALL(A_['sto'][:4], BY + 1); s.seq(A_['sto'][:4], BY + 1, 'south', ['stove', 'kitchen', 'sink', 'box:fridge', 'box:fridge', 'food_shelf*food', 'food_shelf']); s.seq(A_['sto'][:4], BY + 1, 'east', ['food_shelf*food'])
    dec('op_table', 789, 466, 0, BY + 1); dec('op_lamp', 789, 466, 0, BY + 1, 2.0); S_ALL(A_['med'][:4], BY + 1); s.seq(A_['med'][:4], BY + 1, 'south', ['cot', 'cot', 'cot', 'cot', 'desk_crt*med+chair']); s.seq(A_['med'][:4], BY + 1, 'west', ['box:med_cabinet', 'med_cabinet', 'sink', 'box:med_cabinet']); s.seq(A_['med'][:4], BY + 1, 'east', ['med_cabinet', 'med_cabinet', 'table_metal*med'])
    S_ALL(A_['oru'][:4], BY + 1); s.seq(A_['oru'][:4], BY + 1, 'west', ['gun_rack', 'gun_rack', 'gun_rack', 'box:gun_crate', 'gun_rack', 'gun_rack']); s.seq(A_['oru'][:4], BY + 1, 'east', ['box:gun_crate', 'ammo_boxes', 'ammo_boxes', 'box:gun_crate', 'ammo_boxes', 'ammo_boxes']); s.seq(A_['oru'][:4], BY + 1, 'south', ['workbench*ammo', 'box:toolbox', 'workbench*rifle']); s.put_in('table_metal', A_['oru'][:4], BY + 1, 810.5, 465.5, 90, 'ammo')
    [dec('rack_boxes' if (i + j) % 3 else 'food_shelf', 822.5 + i * 1.9, 463 + j * 5, 0, BY + 1) for i in range(12) for j in range(3) if i not in (4, 5)]; F_('skl', ['pallet_crates', 'pallet_crates', 'box:duffel', 'pallet_bags', 'pallet_bags', 'box:toolbox', 'barrel_blue', 'barrel_blue', 'water_tank'], 'south')
    [W_('wc', i, 'north', t) for i, t in (('toilet', 744.5), ('toilet', 746), ('toilet', 747.5))]; [W_('wc', 'sink', 'south', t) for t in (738, 739, 740)]; F_('off', ['desk_crt*office+chair', 'box:safe', 'box:cabinet', 'bed', 'wardrobe', 'armchair'], 'south'); s.flat('carpet', A_['off'][:4], BY + 1, 758.5, 482, 0); [W_('gal', 'fire_shield', 'north', 783), W_('gal', 'mask_shelf', 'south', 816.8), W_('gal', 'extinguisher', 'north', 760.5)]
    [s.lootp(x, BY + 1, z, c, h) for x, z, c, h in ((770, 446, 'tech', 70), (745, 466, 'home', 70), (775, 470, 'food', 80), (787, 470, 'med', 85), (812, 468, 'ammo', 90), (806, 470, 'rifle', 45), (830, 474, 'garage', 70), (842, 474, 'food', 70), (760, 482, 'gold', 40), (795, 449, 'tools', 70))]
    for k, l in dict(cp=['notice_board', 'clock_wall', 'shelf_folders'], evm=['shelf_folders', 'clock_wall'], kaz=['photos_wall', 'mirror_wall', 'poster_1', 'key_board'], sto=['shelf_service', 'poster_3', 'shelf_dishes', 'clock_wall'], med=['shelf_meds', 'shelf_meds', 'calendar_wall'], oru=['shelf_tools', 'shelf_tools', 'key_board'], off=['shelf_books', 'shelf_folders', 'clock_wall'], fvu=['shelf_tools', 'poster_1'], skl=['shelf_empty', 'key_board', 'poster_2']).items(): s.op = s.openings(A_[k][:4], BY + 1); s.onwall(A_[k][:4], BY + 1, l, 1, 90)
    dx, dz = SH['bnk']; ZONES.extend(((A_[k][0] + dx, A_[k][1] + dz, A_[k][2] + dx, A_[k][3] + dz), w) for k, w in dict(cp='command', evm='lab', med='lab', sto='tea', oru='bench', kaz='tea', off='office', fvu='bench').items())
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
    g1, g2 = (716, BY + 1, 454), (728, BY + 1, 454); panel(712, BY + 2, 450, 'west', g1); panel(718, BY + 2, 451, 'south', g1); panel(726, BY + 2, 451, 'south', g2); panel(730, BY + 2, 452, 'south', g2); [s.lamp(x, BY + 4, 457, 'north', 'lamp_red') for x in (720, 725)]; dec('mask_shelf', 722, 456.8, 180, BY + 1); dec('barrel_blue', 719, 456.5, 0, BY + 1); [dec(i, x, z, a) for i, x, z, a in (('btr80_wreck', 703, 468, 200), ('sandbags', 708, 449, 270), ('sandbags', 708, 459, 270), ('floodlight', 710, 446, 270), ('sign_zone', 706, 445, 270))]
    # вход А: портал в холме
    q.fill(786, 98, 497, 814, 109, 526, CON); q.fill(789, 100, 500, 811, 100, 523, FL); q.shell(788, 101, 499, 812, 102, 524, T('wall_green')); q.shell(788, 103, 499, 812, 107, 524, T('wall_white')); q.fill(789, 101, 500, 811, 107, 523, 0); [q.fill(x, 107, 500, x, 107, 523, 'stalunder:rib') for x in range(791, 812, 5)]; q.fill(784, 98, 524, 816, 110, 526, T('concrete_dirty')); q.fill(784, 109, 524, 816, 110, 527, T('panel')); q.fill(796, 101, 525, 804, 106, 526, 0); s.gate('big', 800, 101, 524, 'south', 'Гермоворота А', panels=()); ga = (800, 101, 524); panel(806, 102, 527, 'south', ga); panel(806, 102, 523, 'north', ga)
    [q.fill(x, 98, 527, x, 107 - (z_ - 527) // 2, 527, T('concrete_dirty')) for x in () for z_ in ()]; q.fill(784, 100, 527, 816, 100, 545, AS); q.fill(784, 101, 528, 816, 112, 546, 0); [q.fill(x, 98, 527, x, 108, 540, T('concrete_dirty')) for x in (783, 817)]; [q.fill(x, 109 - (z - 527) // 2, z, x, 112, z, 0) for x in (783, 817) for z in range(527, 541)]; s.mark(780, 495, 820, 548)
    q.fill(797, 101, 499, 803, 106, 499, T('concrete_dirty')); s.gate('vault', 800, 101, 499, 'south', 'Гермодверь А-2', panels=()); g3 = (800, 101, 499); panel(805, 102, 500, 'south', g3); panel(805, 102, 497, 'north', g3)
    [dec(i, x, z, a, 101) for i, x, z, a in (('uaz469', 806, 514, 190), ('zil131', 793.5, 512, 0), ('zil131_kung', 806.5, 514, 180))[:0]]; dec('uaz469', 806.5, 516, 180, 101); dec('zil131', 793.5, 515, 0, 101); rm = (789, 500, 811, 523); S_ALL(rm); s.seq(rm, 101, 'north', ['desk_crt*office+chair', 'box:locker', 'lockers3']); s.seq(rm, 101, 'north', ['box:gun_crate', 'ammo_boxes', 'crate*ammo'], rev=True); s.seq(rm, 101, 'east', ['fire_shield', 'barrel_red', 'barrel_red', 'jerrycans'], rev=True); [s.lamp(x, 105, z, f, k) for x, z, f, k in ((789, 506, 'east', 'lamp'), (789, 516, 'east', 'lamp'), (811, 510, 'west', 'lamp'), (811, 518, 'west', 'lamp_flicker'))]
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
    q.fill(803, 75, 488, 809, 106, 494, 0); [q.fill(x, 75, z, x, 106, z, T('railing')) for x in (803, 809) for z in (488, 494)]; q.fill(804, 75, 489, 808, 75, 493, T('grate')); [q.set(806, yy, 491, 'chain', axis='y') for yy in range(78, 107)]; [(q.set(x, 101, 495, T('railing'), east=x < 809, west=x > 803)) for x in range(803, 810)]; [q.set(802, 101, z, T('railing'), north=z > 488, south=z < 494) for z in range(488, 495)]; q.fill(803, 75, 485, 809, 78, 487, 0); [s.lamp(790, 104, 492, 'east', 'lamp'), s.lamp(810, 104, 490, 'west', 'lamp_flicker'), s.lamp(791, 92, 487, 'south', 'lamp'), s.lamp(797, 84, 497, 'north', 'lamp'), s.lamp(790, 78, 490, 'east', 'lamp_red')]
    # площадка перед порталом: круговая оборона ворот А — огневые точки по сторонам дороги, ежи поперёк подъезда
    [dec(i, x, z, a) for i, x, z, a in (('t72', 785, 559, 0), ('btr80', 817, 556, 350), ('zil131_kung', 829, 560, 0), ('jersey', 794, 549, 0), ('jersey', 806, 549, 0), ('sign_zone', 811, 573, 0), ('floodlight', 789, 540, 30), ('floodlight', 811, 540, 330), ('generator', 822, 541, 0))]
    for x0_, m_ in ((792, 1), (808, -1)): [s.prop(i, x0_ + m_ * a, s.y(x0_ + m_ * a, 545 + b) + 1, 545 + b, ro) for i, a, b, ro in (('sandbag_wall', -1, 0, 0), ('sandbag_loophole', 0, 0, 0), ('sandbag_wall', 1, 0, 0), ('sandbag_half', -2, -1, 4), ('sandbag_half', -2, -2, 4), ('shells', 0, -1, 0))]
    [s.prop('hedgehog', x, s.y(x, z) + 1, z) for x, z in ((794, 566), (797, 568), (803, 566), (806, 568))]
# ================================================================ посты, дороги
def posts():
    def booth(x, z, f):
        y = s.y(x, z); s.pad(x - 3, z - 3, x + 3, z + 3, y, T('concrete_dirty'), 6); q.shell(x - 2, y + 1, z - 2, x + 2, y + 3, z + 2, T('brick_white')); q.fill(x - 3, y + 4, z - 3, x + 3, y + 4, z + 3, T('corr_gray')); dx, dz = VEC[f]; q.fill(x + dx * 2, y + 1, z + dz * 2, x + dx * 2, y + 2, z + dz * 2, 0); px, pz = -dz, dx; [q.fill(x + px * 2 * k, y + 2, z + pz * 2 * k, x + px * 2 * k + abs(dx) * 0, y + 2, z + pz * 2 * k, 'gray_stained_glass_pane', **(dict(north=True, south=True) if px else dict(east=True, west=True))) for k in (-1, 1)]; s.dress('post', (x - 1, z - 1, x + 1, z + 1), y + 1)
    P_ = lambda i, x, z, ro=0: s.soft(q.get(x, s.y(x, z) + 1, z)) and (q.set(x, s.y(x, z) + 1, z, 0), s.prop(i, x, s.y(x, z) + 1, z, ro))
    # западный въезд: застава на дороге — будка, шлагбаум, бетонные блоки змейкой, бойница смотрит на дорогу
    zr = 455; booth(184, 443, 'south'); [dec(i, x, z, a) for i, x, z, a in (('jersey', 178, zr - 3, 90), ('jersey', 186, zr + 2, 90), ('sign_zone', 172, 448, 270), ('uaz469', 194, 443, 90), ('floodlight', 180, 447, 270))]; [P_('barrier' if k < 4 else 'barrier_end', 182, 450 + k, 4) for k in range(5)]; [P_(i, 176, z, 4) for i, z in (('sandbag_wall', 463), ('sandbag_loophole', 464), ('sandbag_wall', 465))]; [P_('sandbag_half', x, 462, 0) for x in (177, 178)]; P_('barrel_fire', 187, 447); P_('trash_bags', 188, 444)
    [dec('vaz_burnt', 214, 452, 80), dec('volga_white', 226, 447, 95)]
    # южный просёлок: старый кордон карантина у выезда
    zc = 634; xr = 675; booth(xr + 10, zc, 'west'); [dec(i, x, z, a) for i, x, z, a in (('btr80', xr + 17, zc - 8, 180), ('sign_zone', xr - 8, zc + 6, 0), ('bukhanka_med', xr - 8, zc - 6, 5), ('volga_militia', xr + 1, zc - 14, 170), ('floodlight', xr + 6, zc + 5, 330), ('jersey', xr - 4, zc + 3, 0), ('jersey', xr + 4, zc - 2, 0))]; [P_(i, x, zc + 8, 0) for i, x in (('sandbag_wall', xr + 7), ('sandbag_loophole', xr + 8), ('sandbag_wall', xr + 9))]; [P_('barbed_coil', x, zc + 10, 0) for x in range(xr - 16, xr + 18) if not xr - 4 <= x <= xr + 4]
    [dec('power_pole', x, 440, 0) for x in range(206, 330, 26)]; [dec('power_pole', 296, z, 90) for z in (462,)]; [dec('lamp_post', x, 460, 0) for x in range(210, 320, 40)]
# ================================================================ поля: у каждого пустыря своё место
def fields():
    P_ = lambda i, x, z, ro=None: s.soft(q.get(int(x), s.y(x, z) + 1, int(z))) and (q.set(int(x), s.y(x, z) + 1, int(z), 0), s.mark(int(x), int(z), int(x), int(z), 0), s.prop(i, int(x), s.y(x, z) + 1, int(z), ro)); D_ = lambda L_: [dec(*e) for e in L_]; loot = lambda x, z, c, n=65, up=0.: s.lootp(x, s.y(x, z) + 1 + up, z, c, n)
    # кладбище техники: облучённые машины рядами за забором
    yard(446, 488, 524, 528, [T('dirt_road')] * 3 + ['coarse_dirt'] * 2, s.y(485, 508)) if False else None
    fence([(446, 530), (446, 486), (526, 486), (526, 530), (446, 530)], ((478, 526, 494, 534),), .16); D_([(i, 453 + k * 7.5, 495, a) for k, (i, a) in enumerate((('zil131_wreck', 0), ('zil131', 5), ('bukhanka_wreck', 0), ('uaz469_wreck', 355), ('zil131_wreck', 0), ('vaz_burnt', 10), ('mosk_orange', 0), ('btr80_wreck', 0), ('uaz469_wreck', 5), ('bukhanka_wreck', 0)))]); D_([(i, 455 + k * 8, 512, a) for k, (i, a) in enumerate((('mtz80_wreck', 180), ('vaz_burnt', 185), ('paz672', 180), ('zil131_wreck', 175)))]); D_([('t72_wreck', 505, 514, 200), ('volga_white', 516, 512, 180), ('sign_radiation', 476, 533, 0), ('sign_radiation', 497, 533, 0)]); [P_(i, x, z) for i, x, z in (('tyre_stack', 474, 505), ('tyre_mess', 476, 506), ('tyre_stack', 499, 504), ('barrel_rust', 449, 524), ('barrel_lying', 451, 523), ('barrel_green', 450, 525), ('tin_sheet', 466, 519), ('rebar_bunch', 520, 502), ('decal_oil', 470, 508), ('decal_oil', 459, 502), ('cable_coil', 522, 524))]; [loot(x, z, c) for x, z, c in ((465, 503, 'garage'), (489, 505, 'tools'), (512, 503, 'garage'), (522, 520, 'tech'))]
    # сгоревшая колонна на дороге к бункеру
    D_([('btr80_wreck', 566, 543, 100), ('zil131_wreck', 580, 541, 80), ('zil131_wreck', 594, 537, 110), ('uaz469_wreck', 605, 545, 200)]); [P_(i, x, z) for i, x, z in (('decal_soot_floor', 573, 542), ('decal_soot_floor', 574, 545), ('decal_soot_floor', 587, 540), ('decal_soot_floor', 600, 541), ('shells', 602, 541), ('shells', 575, 549), ('crate_broken', 588, 545), ('rubble_small', 571, 539), ('tyre', 586, 534), ('decal_blood_floor', 603, 548), ('jerrycan', 590, 544))]; [P_(i, 572 + k, 551, 8) for k, i in enumerate(('sandbag_torn', 'sandbag_wall', 'sandbag_half'))]; [loot(x, z, c) for x, z, c in ((589, 546, 'ammo'), (574, 550, 'med'), (604, 549, 'rifle'), (582, 546, 'food'))]
    # лагерь геологов на опушке: вагончик, стол под открытым небом, костёр
    D_([('zil131_kung', 470, 602, 90), ('container', 486, 594, 90), ('table_metal', 480, 604, 0), ('stool', 479.4, 605.1, 180), ('stool', 480.7, 602.9, 0), ('generator', 494, 602, 0), ('radio', 482, 596.5, 0), ('crate', 478, 597, 0), ('crate', 476.6, 597.2, 0), ('drill', 490, 607, 180)]); [P_(i, x, z, ro) for i, x, z, ro in (('campfire_out', 481, 612, 0), ('log_seat', 481, 610, 0), ('log_seat', 479, 612, 4), ('log_seat', 483, 613, 4), ('cans', 480, 614, 0), ('bottles', 484, 611, 0), ('jerrycan', 495, 604, 0), ('papers', 478, 603, 0), ('cable_coil', 492, 605, 0))]; [loot(*e) for e in ((478, 604, 'science', 80), (482, 605, 'food'), (485, 598, 'tools'), (474, 606, 'home'))]
    # сенокос: копны и брошенный трактор
    D_([('haystack', 548 + (k % 4) * 11 + (k // 4) * 3, 572 + (k // 4) * 13, k * 25 % 90) for k in range(10)] + [('mtz80_wreck', 566, 590, 130), ('woodpile', 596, 588, 90)]); loot(568, 593, 'garage')
    # стоянка охотников у восточной дороги
    [P_(i, x, z, ro) for i, x, z, ro in (('campfire_out', 632, 584, 0), ('log_seat', 632, 582, 0), ('log_seat', 634, 585, 4), ('bottles', 630, 585, 0), ('cans', 633, 587, 0), ('crate_broken', 629, 581, 0))]; D_([('uaz469', 624, 586, 40)]); [loot(*e) for e in ((631, 587, 'food'), (628, 583, 'ammo', 50))]
    # насосная на северном борту: качала воду из карьера
    s.hall(452, 222, 464, 232, s.y(458, 227), 5, 'brick_red', gates=(('s', 458, 3, 3),), roof='corr_rust', br=.5); y = s.y(458, 227) + 1; rm = (453, 223, 463, 231); s.around(rm, y, ['pump', 'pump', 'pump', 'switchgear', 'workbench*tools', 'box:toolbox', 'box:locker'], 'north'); D_([('water_tank', 468, 226, 0), ('water_tank', 470, 226, 0), ('pipes', 458, 240, 0), ('pipes', 462, 241, 5)]); loot(458, 229, 'tools')
    # площадка ЖБИ у путей
    D_([(i, x, z, a) for i, x, z, a in (('fbs_stack', 500, 208, 0), ('fbs_stack', 505, 208, 0), ('fbs_stack', 510, 208, 0), ('fbs', 500, 214, 0), ('fbs', 504, 214, 5), ('rings', 520, 210, 0), ('rings', 526, 211, 40), ('rings', 524, 216, 0), ('beams', 536, 210, 0), ('beams', 539, 210, 0), ('beams', 542, 211, 5), ('container_open', 552, 214, 180), ('dozer', 530, 226, 60), ('power_pole', 494, 222, 90), ('power_pole', 520, 222, 90), ('power_pole', 546, 222, 90), ('power_pole', 572, 222, 90))]); [P_(i, x, z) for i, x, z in (('concrete_pipe', 514, 217), ('concrete_pipe', 516, 217), ('concrete_ring', 513, 221), ('pallet_stack', 547, 208), ('rebar_bunch', 535, 218), ('sand_heap', 507, 220), ('brick_stack', 498, 220), ('brick_stack', 499, 221))]; [loot(*e) for e in ((552, 218, 'garage'), (526, 214, 'tools', 50))]
    # между дорогой и карьером: обзорная площадка с доской почёта смены — брошенный автобус рабочих
    D_([('paz672', 372, 462, 80), ('bench', 384, 458, 180), ('sign_quarry', 345, 452, 200), ('container', 352, 470, 0), ('jersey', 398, 474, 0), ('jersey', 402, 475, 10)]); [loot(*e) for e in ((384, 461, 'pockets'), (352, 476, 'garage'))]
    # делянка у деревни
    D_([('woodpile', 436, 556, 0), ('woodpile', 440, 556, 0), ('mtz80', 440, 562, 60), ('woodpile', 437, 568, 0)]); [P_('planks_stack', 445, 566), P_('log_seat', 433, 561)]; loot(442, 566, 'tools')
    # сельское кладбище за огородами: старые кресты и ряд свежих могил без имён
    fence([(212, 498), (212, 478), (244, 478), (244, 498), (212, 498)], ((226, 495, 231, 501),), .12, 'picket', 2.23 * S_)
    for k in range(4):
        for a in range(7):
            x, z = 215 + a * 4, 481 + k * 4
            if k == 3: P_('body_tarp' if a % 3 == 1 else 'grave' if a % 3 == 0 else 'decal_mud', x, z, 4 if a % 3 == 1 else 8)
            elif r.random() < .8: P_('grave', x, z, 8)
    D_([('bench', 240, 489, 270), ('sign_radiation', 233, 501, 0)]); [P_(i, x, z, ro) for i, x, z, ro in (('candles', 219, 484, 0), ('tools_lean', 243, 496, 12), ('lamp_kerosene', 227, 488, 0), ('wheelbarrow', 236, 496, 3))]; loot(229, 492, 'pockets', 60)
    # пасека на опушке и брошенный покос
    [P_('beehive', 520 + a * 3, 606 + b * 4, 0) for a in range(4) for b in range(2)]; [P_(i, x, z) for i, x, z in (('scarecrow', 536, 612), ('bucket', 527, 604), ('chair_over', 530, 612), ('crate_broken', 518, 612))]; loot(531, 610, 'food')
    # одинокие машины и следы бегства вдоль дорог
    D_([('mosk_green', 520, 545, 100), ('vaz_red', 536, 557, 60), ('vaz_blue', 641, 508, 40), ('bukhanka_wreck', 660, 560, 160), ('uaz469_wreck', 720, 520, 20), ('sign_radiation', 690, 500, 0), ('volga_black', 648, 535, 200)]); [P_('papers', 522, 548), P_('trash_bags', 538, 560), P_('decal_blood_floor', 646, 510), P_('remains', 645, 511, 6), P_('remains', 577, 548, 3), P_('body_tarp', 598, 546, 8), P_('body_tarp', 600, 548, 9), P_('remains', 486, 609, 2), P_('body_tarp', 672, 625, 0), P_('body_tarp', 672, 627, 1), P_('body_tarp', 672, 629, 15)]; [loot(*e) for e in ((538, 558, 'pockets'), (643, 510, 'pockets'), (662, 564, 'med', 50))]
# ================================================================ дорога в гору и посёлок — town.py
import town as T_
def hill(): T_.hill(globals())
def town(): T_.town(globals())
def machines(): import oborud; oborud.use(globals()); oborud.quarry()
def forest(): T_.forest(globals())
# ================================================================ лес, трава
def green():
    OF = {}
    for l in open(D + '/../map18/off.txt'): n, v = l.strip().split(':'); a = [int(t) for t in v.strip(',').split(',')]; OF[n] = [a[i:i + 3] for i in range(0, len(a), 3)]
    pit, dump, hi, rd = I['d'] > -5, I['dump'], I['hi'], I['road']; grass = {R.id('grass_block', snowy='false'), R.id('coarse_dirt'), R.id('podzol', snowy='false')}; ed = np.minimum(np.minimum(X - P0, P1 - X), np.minimum(Z - PZ0, PZ1 - Z)); f = (n4 * .6 + n2 * .4 > .5) | (ed < 18); f |= (Z > 662) & (rect(196, 640, 424, 1004) > 6 + (n2 - .5) * 30); f &= rect(*TOWN) > 5; f &= ~pit & ~dump; bl = ni.binary_dilation(s.occ, iterations=3) | (rd < 4) | pit; full = np.zeros((NZ, N), bool); nt = 0
    def tree(x, z, t):
        C_ = OF[t]; y = int(hi[z, x]) + 1
        for a, b, c in C_:
            xx, yy, zz = x + a, y + b, z + c
            if not (0 <= xx < N and 0 <= zz < NZ) or full[zz, xx] or s.occ[zz, xx] or q.A[yy, zz, xx]: return 0
        for i, (a, b, c) in enumerate(C_): q.A[y + b, z + c, x + a] = R.id('stalflora:tree_' + t, cell=i, rot=0); full[z + c, x + a] = True
        full[max(0, z - 1):z + 2, max(0, x - 1):x + 2] = True; return 1
    for x, z, t in T_.PLANT: nt += tree(x, z, t)
    for gz in range(2, NZ - 6, 4):
        for gx in range(2, N - 6, 4):
            x, z = gx + r.randint(0, 3), gz + r.randint(0, 3); far = ed[z, x] < -60
            if bl[z, x] or dump[z, x] and r.random() > .03: continue
            if r.random() > (.5 if far else .66 if f[z, x] else .022): continue
            u, k = r.random(), n1[z, x]; t = r.choice(['dead_1', 'dead_2', 'dead_3']) if u < .06 else r.choice(['bush_1', 'bush_2', 'bush_3']) if u < .2 else r.choice(['log_1', 'log_2', 'stump_1', 'stump_2']) if u < .245 else r.choice(['spruce_1', 'spruce_2', 'pine_1', 'pine_2']) if k > .52 else r.choice(['birch_1', 'birch_2', 'birch_3', 'pine_1']); nt += tree(x, z, t)
    u = np.random.default_rng(8).random((NZ, N)); zz, xx = np.indices((NZ, N)); top = q.A[hi, zz, xx]; ab = q.A[np.minimum(hi + 1, H - 1), zz, xx]; ok = np.isin(top, list(grass)) & (ab == 0) & (hi < H - 3); m = ok & f & (u < .3) & (top == R.id('grass_block', snowy='false')); q.A[hi[m], zz[m], xx[m]] = R.id('podzol', snowy='false'); dn = .42 + .35 * n2; GR = lambda k, **p: R.id('stalflora:' + k, **p)
    ok &= ~(ni.binary_dilation(s.occ, iterations=2) & (np.random.default_rng(9).random((NZ, N)) < .62))                              # у вещей трава реже — их видно
    for lo, hi_, b in ((0, .5, GR('zone_grass')), (.5, .7, GR('dry_grass')), (.7, .78, GR('weeds'))): m = ok & (u >= dn * lo) & (u < dn * hi_); q.A[hi[m] + 1, zz[m], xx[m]] = b
    nr = ni.binary_dilation(s.occ, iterations=4) | (abs(X - 306) < 9) & (Z > 470); m = ok & ~f & ~nr & (u >= dn * .78) & (u < dn * .92) & (q.A[np.minimum(hi + 2, H - 1), zz, xx] == 0); q.A[hi[m] + 1, zz[m], xx[m]] = GR('zone_tall_grass', half='lower'); q.A[hi[m] + 2, zz[m], xx[m]] = GR('zone_tall_grass', half='upper'); m = ok & f & (u > .86); q.A[hi[m] + 1, zz[m], xx[m]] = GR('fern'); print('деревьев', nt)
# ================================================================ рейд и россыпь
EXITS = [('Блокпост на западе', 169, 456, 'open', 0), ('Пути на восток', 730, 185, 'open', 0), ('Южный выезд из посёлка', 299, 1007, 'open', 0), ('Эвакопункт', 352, 990, 'chance', 45), ('Западная дорога из посёлка', 170, 908, 'chance', 50), ('Дорога на восток', 730, 500, 'chance', 50), ('Кордон карантина', 676, 645, 'chance', 45), ('Проводник за отвалами', 726, 176, 'pay', 6000), ('Вентшахта в лесу', 728, 420, 'chance', 35)]
def cover_():
    import takt as K
    def tales(t): K.grave(t, 226, 524, 0); K.burn(t, 250, 776, 20); K.evac(t, 352, 470, 80, 1, 5); t.put('zil131', 388, 985, 0)
    K.run(s, 'quarry', (P0, PZ0, P1, PZ1), [((206, 826, 430, 1006), 'town'), ((262, 484, 430, 640), 'rural'), ((190, 740, 260, 800), 'rural'), ((176, 196, 336, 420), 'ind'), ((340, 196, 438, 250), 'ind'), ((620, 390, 735, 450), 'mil'), ((620, 560, 720, 660), 'rural')], tales=tales)
def dead_(): import takt as K; K.settle(s, mil=((620, 340, 735, 450), (290, 940, 410, 1012)))
def small():
    import melochi as m; m.poles(s); m.exits(s, EXITS, (430, 560)); m.wild(s, (P0 + 6, PZ0 + 6, P1 - 6, PZ1 - 6), dict(boulders=55, boulder_big=26, log_fallen=40, stump_old=45, branches=45, grave_road=4), skip=((262, 484, 430, 640), (190, 770, 420, 960))); V = (262, 484, 430, 640); G = (190, 770, 420, 960)
    m.yards(s, (V, G, (205, 235, 335, 330)), (dict(trash_heap=5, trash_bags=6, bike_rusty=5, stroller=2, suitcases=6, manhole=2, road_closed=1), dict(trash_heap=7, trash_bags=10, bike_rusty=4, stroller=5, suitcases=8, manhole=5, road_closed=2), dict(trash_heap=5, manhole=3, trash_bags=3))); m.roofs(s, (V, G)); print('мелочи', m.LOG)
def raid():
    Y = lambda x, z: s.y(x, z) + 1; W_ = lambda x, y, z: [x + WX, int(y), z + WZ]
    sp = [('Западная дорога', 200, 454, -90), ('Железная дорога', 176, 185, -90), ('Южный въезд в посёлок', 300, 1010, 180), ('Лес у посёлка', 440, 880, 90), ('Восточный лес', 722, 505, 90), ('Северный борт', 440, 206, 0), ('За отвалами', 722, 290, 60), ('Поле у деревни', 440, 636, 180), ('Сенокос', 610, 636, 180)]
    ex = EXITS
    fo = [('npc:scav', 211, 398, 3, 90), ('npc:raider', 302, 358, 3, 70), ('npc:scav', 215, 326, 3, 80), ('npc:scav', 300, 292, 2, 70), ('npc:sniper', 416, 226, 1, 65), ('npc:raider', 402, 240, 3, 75), ('npc:scav', 358, 215, 2, 70), ('npc:raider', 556, 352, 3, 80), ('npc:sniper', 430, 262, 1, 40), ('npc:scav', 306, 500, 3, 75), ('npc:scav', 366, 574, 2, 70), ('npc:raider', 218, 592, 2, 55), ('npc:raider', 682, 628, 3, 85), ('npc:raider', 670, 460, 4, 90), ('npc:raider', 574, 362, 2, 80), ('npc:scav', 485, 520, 3, 75), ('npc:scav', 480, 607, 2, 60), ('blind_dog', 560, 580, 4, 80), ('flesh', 420, 600, 2, 60), ('boar', 600, 600, 3, 65), ('snork', 536, 385, 3, 70), ('snork', 650, 260, 2, 55), ('bloodsucker', 700, 560, 1, 45), ('wolf', 480, 240, 1, 40), ('blind_dog', 250, 520, 4, 60), ('chimera', 700, 300, 1, 25)]
    fb = [(k, x - 130, z - 93, n, c) for k, x, z, n, c in (('npc:raider', 755, 454, 2, 85), ('npc:raider', 748, 442, 3, 85), ('npc:boss', 755, 447, 1, 60), ('npc:raider', 820, 454, 2, 80), ('npc:scav', 772, 471, 2, 50), ('npc:raider', 800, 470, 2, 75), ('controller', 837, 446, 1, 35), ('snork', 832, 475, 2, 40))]
    fo += T_.FOES; [fo.append((k, a + w // 2, b + d // 2, n, c)) for (a, b, w, d, fl, _), k, n, c in zip(T_.FLATS, ('npc:sniper', 'bloodsucker', 'snork', 'npc:sniper'), (1, 1, 2, 1), (65, 45, 50, 55))]
    dx, dz = SH['vil']; fh = [('snork' if k % 2 else 'bloodsucker', (e[3][1][0] + e[3][1][2]) // 2 + dx, (e[3][1][1] + e[3][1][3]) // 2 + dz, 1, 45) for k, e in enumerate(SIEGE)]                                       # кое-где оно ещё в доме
    fo += fh[1::2]
    J = dict(id='quarry', name='Карьер «Глинище»', desc='Угольный разрез с роторным экскаватором, промплощадка, вымершая деревня, бункер под холмом и посёлок «Горняк» на горе. В бункер два входа: гермоворота на холме и гермодверь прямо из карьера.', diff=4, minutes=55, join=10, area=[P0 + WX, PZ0 + WZ, P1 + WX, PZ1 + WZ], spawns=[dict(name=n, p=W_(x, Y(x, z), z), yaw=a) for n, x, z, a in sp], exits=[dict(name=n, p=W_(x, Y(x, z), z), type=t, param=pr, r=5) for n, x, z, t, pr in ex], foes=[dict(what=k, p=W_(x, Y(x, z), z), n=n, ch=c) for k, x, z, n, c in fo] + [dict(what=k, p=W_(x, BY + 1, z), n=n, ch=c) for k, x, z, n, c in fb], tp=W_(300, Y(300, 452), 452)); json.dump(J, open(OUT_ + '/raid.json', 'w'), ensure_ascii=False, indent=1)
def entities():
    by = {}
    for x, y, z, cat, ch in s.loot: by.setdefault((int(x) >> 4, int(z) >> 4), []).append({'id': 'stalloot:loose', 'Pos': L(6, [float(x + WX), float(y), float(z + WZ)]), 'Motion': L(6, [0., 0., 0.]), 'Rotation': L(5, [('F', float(r.uniform(0, 360))), ('F', 0.)]), 'UUID': nbt2.IntArr([r.randint(-2 ** 31, 2 ** 31 - 1) for _ in range(4)]), 'cat': cat, 'chance': ch})
    os.makedirs(OUT_ + '/entities', exist_ok=True); regs = {}
    for (cx, cz), e in by.items(): k = ((cx >> 5) + RX, (cz >> 5) + RZ); regs.setdefault(k, Region(f'{OUT_}/entities/r.{k[0]}.{k[1]}.mca')).put(cx + RX * 32, cz, nbt2.dumps({'DataVersion': 3465, 'Position': nbt2.IntArr([cx + RX * 32, cz + RZ * 32]), 'Entities': L(10, e)}))
    [g.save() for g in regs.values()]; print('заборы', zabor.STAT, getattr(s, 'rail_log', [])); os.environ.get('ZABOR') and zabor.picture(s, tuple(map(int, os.environ['ZABOR'].split(','))), '/tmp/zabor.png'); print('россыпь:', len(s.loot))
def run(parts, raid_, wet=None):
    """parts — (функция, сдвиг участка); raid_ — точки рейда; wet — где болотный биом"""
    import time, pickle; t = time.time()
    for f, k in parts: s.shift(*(SH[k] if k else (0, 0))); f(); print(f.__name__, round(time.time() - t), 'с', flush=True)
    s.shift(0, 0); os.environ.get('FAIL') and print('нет места:', s.fail); print('не нашлось места:', s.fail and {k: sum(e[0] == k for e in s.fail) for k in ('belaz', 'zil131', 'dozer', 't72')})
    print('не встало:', len(q.log), q.log[:12]); print('вещей', sum(s.stat.values()), 'нет места', [k for k, v in s.stat.items() if not v]); print('клеток вещей', sum(len(v) for v in q.be.values()))
    for x, y, z in (json.load(open(WD + '/bad.json')) if os.path.exists(WD + '/bad.json') else []):      # ящик, к которому не подойти (нашёл walk.py), — убрать
        if R.states[q.get(x, y, z)][0].startswith('stalloot:'): q.set(x, y, z, 0); q.be.get((x >> 4, z >> 4), {}).pop((x, y, z), None)
    if os.path.exists(WD + '/bad_loot.json'): bl = {tuple(e) for e in json.load(open(WD + '/bad_loot.json'))}; s.loot[:] = [e for e in s.loot if (int(e[0]), int(e[1]), int(e[2])) not in bl]
    import asph; asph.lay(q, I['hi']); os.makedirs(OUT_, exist_ok=True); np.save(WD + '/A.npy', q.A); pickle.dump((R.states, q.be, s.loot, I['hi']), open(WD + '/S.pkl', 'wb')); topview(q, '/tmp/top.png')
    raid_(); entities(); wet = wet if wet is not None else np.zeros((NZ, N), bool); q.write(OUT_ + '/region', lambda cx, cz: 'minecraft:swamp' if wet[cz * 16 + 8, cx * 16 + 8] else 'minecraft:plains'); print('записано', round(time.time() - t), 'с')
if __name__ == '__main__':
    run(((industry, 0), (plant, 'plant'), (rails, 0), (pit, 0), (village, 'vil'), (bunker, 'bnk'), (posts, 0), (fields, 0), (hill, 0), (town, 0), (machines, 0), (forest, 0), (lambda: s.desks(ZONES), 0), (cover_, 0), (small, 0), (dead_, 0), (green, 0)), raid, ni.binary_dilation(I['lake'], iterations=10))
    print('вымершие дома (пролом, комната):', [(a + SH['vil'][0], b, c + SH['vil'][1], e[0], [v + SH['vil'][k % 2] for k, v in enumerate(e[1])]) for a, b, c, e in SIEGE])
