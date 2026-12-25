"""Оборудование цехов: конвейеры из секций, подвесные линии, станки и трубы. Всё стоит: выключено, порвано, разобрано. Зовётся после того, как цех построен и обставлен вдоль стен."""
from site_ import *; from scipy import ndimage as ni
def use(E): globals().update({k: v for k, v in E.items() if k in ('q', 's', 'dec', 'S_ALL', 'I')})
_r = np.random.default_rng(77)
def fill(rm, y, items, step=(4, 4), m=.7):
    """расставить по сетке внутри цеха: ('станок', углы, добыча) или просто имя; проходы проверяет s.trial, лишнее не ставится"""
    S_ALL(rm, y); x0, z0, x1, z1 = rm; P = [(a + .5, b + .5) for a in range(x0 + 2, x1 - 1, step[0]) for b in range(z0 + 2, z1 - 1, step[1])]; ok = 0
    for it in items:
        i, yw, cat = (it + (None, None))[:3] if isinstance(it, tuple) else (it, None, None); yw = yw if yw is not None else (0, 90, 180, 270)
        for k in _r.permutation(len(P))[:70]:
            a, b = P[k]; w = int(_r.choice(yw)); e = rotbox(i, w)
            if a + e[0] < x0 + m or a + e[1] > x1 + 1 - m or b + e[2] < z0 + m or b + e[3] > z1 + 1 - m: continue
            if s.put_in(i, rm, y, a, b, w, cat, 70): ok += 1; break
    return ok
def chain(names, x, y, z, yaw=90, L=3., strict=True):
    """секции встык вдоль оси: yaw 90 — по x, 0 — по z; возвращает, сколько встало"""
    n = 0
    for k, i in enumerate(names):
        if not i: continue
        a = i.split('/'); w = yaw + (180 if len(a) > 1 else 0); n += bool(s.at(a[0], x + (k * L if yaw == 90 else 0), y, z + (k * L if yaw != 90 else 0), w % 360, strict))
    return n
def up(i, pts, y, yaw=90, dz=0): return sum(bool(s.at(i, x, y, z, yaw, False, base=(math.floor(x), math.floor(z) + dz))) for x, z in pts)      # dz — увести опорную клетку вбок от того, что стоит под линией
BL = ['belt_drive', 'belt_parts', 'belt_line', 'belt_parts', 'belt_line', 'belt_parts', 'belt_torn', None, 'belt_line', 'belt_parts', 'belt_line', 'belt_parts', 'roller_line', 'roller_line', 'belt_line', 'belt_parts', 'belt_torn', 'belt_line', 'belt_parts', 'belt_drive/']
def sky(rm, y, h, n, lv=11):
    """провалы в крыше цеха и слабый рассеянный свет: иначе середина чёрная"""
    x0, z0, x1, z1 = rm; rf = {T(k) for k in ('corr_gray', 'corr_rust', 'corr_blue')}
    for _ in range(n):
        a, b, R_ = _r.integers(x0 + 6, x1 - 6), _r.integers(z0 + 5, z1 - 5), _r.uniform(2.2, 4.2)
        for i in range(-5, 6):
            for j in range(-5, 6):
                if math.hypot(i, j * 1.2) + _r.uniform(-.6, .6) < R_: [q.set(a + i, yy, b + j, 0) for yy in range(y + h, y + h + 16) if q.get(a + i, yy, b + j) in rf]
        s.prop('tin_sheet', int(a), y, int(b), int(_r.integers(4))) if q.get(a, y, b) == 0 else None
    [q.set(a, y + 6, b, 'light', level=lv) for a in range(x0 + 4, x1 - 2, 9) for b in range(z0 + 4, z1 - 2, 8) if q.get(a, y + 6, b) == 0]
def zavod(Y):
    n = 0; bm = T('corr_rust'); sky((793, 641, 881, 683), Y, 11, 7); sky((673, 641, 759, 683), Y, 15, 7); sky((677, 719, 755, 751), Y, 10, 6); sky((795, 719, 871, 749), Y, 8, 3, 9); sky((677, 807, 711, 829), Y, 9, 2)
    # механосборочный: сборочная линия, над ней подвесной конвейер, манипуляторы, разобранные моторы
    rm = (793, 641, 881, 683); q.fill(800, Y + 5, 657, 878, Y + 5, 657, bm); [q.fill(a, Y + 5, 651, a, Y + 5, 657, bm) for a in range(800, 880, 12)]; n += chain(BL, 806.5, Y, 657.5); n += up('overhead_line', [(808 + k * 4, 657.5) for k in range(17) if k not in (5, 12)], Y + 1.5, dz=-2); n += sum(bool(s.at('robot_arm', a, Y, 660.6, w, True)) for a, w in ((816, 180), (832.5, 200), (848, 160)))
    [q.fill(805, Y + 8, z, 874, Y + 8, z + 1, bm) for z in (651, 673)]; n += up('duct', [(806 + k * 3, 652.) for k in range(22) if k not in (4, 5, 13)], Y + 4.6); n += up('cable_tray', [(806 + k * 3, 674.) for k in range(23) if k not in (9, 17)], Y + 4.6); s.at('duct_fall', 820, Y, 647, 90)
    n += fill(rm, Y, [('milling', None, 'tools'), 'milling', 'milling', 'milling', ('engine_stand', None, 'garage'), 'engine_stand', 'engine_stand', ('tool_cart', None, 'tools'), ('tool_cart', None, 'tools'), 'tool_cart', 'tool_cart', 'compressor', 'welding_post', 'welding_post', 'gears', 'gears', 'forklift', 'guillotine_m', 'scrap_pile'])
    # литейный: шихта, прокат, вагонетки, дымосос
    rm = (673, 641, 759, 683); q.fill(681, Y + 11, 673, 754, Y + 11, 674, bm); n += up('duct', [(682 + k * 3, 674.) for k in range(24) if k not in (7, 8, 16)], Y + 7.6); n += fill(rm, Y, ['rolling_stand', 'hopper', 'fan_big', ('mine_cart', None, 'garage'), 'mine_cart', 'mine_cart', 'mine_cart_tipped', 'coils', 'scrap_pile', 'winch', 'welding_post', 'forklift', 'gears', ('tool_cart', None, 'tools'), 'valve_rack'])
    # прессовый: рольганг между рядами прессов
    rm = (677, 719, 755, 751); n += chain(['roller_line'] * 4 + ['belt_parts', None, 'roller_line', 'roller_line', 'belt_torn', 'roller_line', 'roller_line'], 700.5, Y, 738.5); n += up('cable_tray', [(684 + k * 3, 735.5) for k in range(22) if k not in (6, 15)], Y + 6.6); n += fill(rm, Y, ['guillotine_m', 'coils', 'coils', 'coils', 'forklift', ('tool_cart', None, 'tools'), 'compressor', 'gears', 'scrap_pile', ('tool_cart', None, 'garage')])
    # склад: приёмный рольганг, погрузчик
    rm = (795, 719, 871, 749); n += chain(['roller_line'] * 3 + ['roller_line'], 819.5, Y, 736.5, 0) if False else fill(rm, Y, ['forklift', 'roller_line', 'roller_line', 'coils', ('mine_cart', None, 'garage')])
    # котельная: обвязка, дымосос; снаружи углеподача
    rm = (677, 807, 711, 829); n += fill(rm, Y, [('valve_rack', (0, 180)), ('valve_rack', (0, 180)), 'fan_big', 'compressor', ('mine_cart', None, 'garage')], (3, 3)); n += up('duct', [(682 + k * 3, 818.5) for k in range(9) if k != 3], Y + 6.6)
    for e in (('hopper', 730, 812, 0), ('bucket_elev', 716.5, 818, 90), ('mine_cart', 726, 829, 80), ('mine_cart_tipped', 731, 830, 30), ('scrap_pile', 672, 800, 0), ('tank_v', 668, 818, 90), ('tank_v', 668, 823.5, 90), ('tank_v', 668, 812.5, 90), ('valve_rack', 671.5, 820.5, 90),
        # двор
        ('scrap_pile', 764, 648, 30), ('scrap_pile', 767, 651, 200), ('gears', 763, 654, 0), ('coils', 788, 648, 90), ('coils', 788, 651.6, 90), ('forklift', 786, 660, 40), ('rolling_stand', 764, 744, 90), ('ball_mill', 676, 768, 90), ('jaw_crusher', 686, 764, 0), ('duct_fall', 790, 676, 30), ('mine_cart_tipped', 788, 726, 60), ('coils', 860, 758.5, 0), ('hopper', 672, 776, 0), ('scrap_pile', 680, 786, 90), ('scrap_pile', 676, 782, 10),
        # грузовая станция
        ('coils', 736, 860, 90), ('coils', 739.5, 860, 90), ('scrap_pile', 768, 861, 0), ('scrap_pile', 771.5, 860, 120), ('winch', 754, 861, 90), ('mine_cart', 716, 861, 10), ('mine_cart', 719, 862, 85), ('gears', 760, 861, 0)): n += bool(dec(*e))
    [s.lootp(a, Y, b, c, p) for a, b, c, p in ((766, 654, 'garage', 65), (678, 764, 'tools', 60), (756, 862, 'garage', 60), (729, 827, 'garage', 55))]; print('оборудование, завод:', n)
def nii(Y):
    n = 0; rm = (349, 271, 397, 295); sky(rm, Y, 13, 3); n += up('duct', [(354 + k * 3, 271.5 + 1) for k in range(13) if k not in (5, 9)], Y + 5.6); n += up('cable_tray', [(354 + k * 3, 293.5) for k in range(13) if k != 6], Y + 5.6); n += fill(rm, Y, [('vacuum_ch', None, 'science'), 'compressor', 'valve_rack', ('tool_cart', None, 'tools'), 'centrifuges']); print('оборудование, НИИ:', n)
def x7(BY, R4):
    n = 0; y = BY + 1
    for k, L_ in dict(lab=[('glovebox', (0, 180), 'science'), 'glovebox', 'vacuum_ch'], spec=['glovebox', 'compressor'], eng=['valve_rack', 'compressor', ('tool_cart', None, 'tools'), 'fan_big'], sh=['valve_rack', 'winch'], srv=['cable_tray'] if False else [], iso=[]).items(): n += fill(R4(k), y, L_, (3, 3), .5) if L_ else 0
    print('оборудование, Х-7:', n)
def quarry():
    y = 101; n = 0; sky((185, 311, 243, 341), y, 9, 4); sky((277, 313, 327, 349), y, 12, 3); sky((279, 267, 327, 287), y, 7, 2, 9)
    # мехцех и гараж
    n += fill((185, 311, 243, 341), y, ['milling', ('milling', None, 'tools'), 'guillotine_m', 'engine_stand', ('tool_cart', None, 'tools'), 'compressor', 'welding_post', 'gears', ('tool_cart', None, 'tools'), 'scrap_pile']); n += up('cable_tray', [(192 + k * 3, 326.5) for k in range(15) if k not in (4, 10)], y + 6.6)
    n += fill((277, 313, 327, 349), y, ['engine_stand', ('tool_cart', None, 'garage'), 'compressor', 'winch', ('tool_cart', None, 'tools')]); n += fill((279, 267, 327, 287), y, ['forklift', 'roller_line', 'coils']); n += fill((187, 267, 209, 285), y, [('valve_rack', (0, 180)), 'fan_big', 'compressor'], (3, 3))
    for e in (('hopper', 344, 232, 0), ('scrap_pile', 186, 246, 0), ('scrap_pile', 190, 249, 70), ('gears', 196, 250, 0), ('forklift', 270, 280, 200), ('jaw_crusher', 240, 246, 90), ('ball_mill', 186, 300, 0) if False else ('coils', 234, 246, 0), ('tank_v', 214, 270, 0), ('tank_v', 214, 276, 0), ('duct_fall', 214, 262, 60)): n += bool(dec(*e))
    # в карьере: передвижная сортировка — бункер, дробилка, грохот, конвейеры; стоит с того дня, как бросили
    hi = I['hi'].astype(int); W, D_ = 30, 13; fl = (ni.maximum_filter(hi, (D_, W)) == ni.minimum_filter(hi, (D_, W))) & ~ni.maximum_filter(s.occ, (D_ + 2, W + 2)) & (I['d'] > 12); zz, xx = np.nonzero(fl)
    if len(zz):
        k = np.argmin(np.hypot(xx - 470, zz - 400)); cx, cz = int(xx[k]), int(zz[k]); g = float(hi[cz, cx]) + 1; X0 = cx - 13; print('сортировка в карьере:', cx, int(g), cz)
        for i, a, b, w in (('hopper', 1.5, 0, 0), ('conveyor', 5.2, 0, 90), ('jaw_crusher', 9.0, 0, 90), ('conveyor', 12.8, 0, 90), ('vib_screen', 16.6, 0, 90), ('conveyor', 20.6, 0, 90), ('gravel_pile', 24.6, 0, 0), ('gravel_pile', 17, 4.4, 40), ('screw_conv', 9.5, 4.6, 90), ('generator', 3, 4.6, 90), ('mine_cart_tipped', 23, -3.6, 200), ('mine_cart', 19.5, -4, 85), ('scrap_pile', 0, -4.6, 0), ('winch', 6, -4, 0), ('barrel_rust', 5.4, 5, 0), ('barrel_blue', 6.4, 5.3, 0), ('tool_cart', 13, -3.4, 30), ('floodlight', 11, -5, 0), ('body_tarp', 14.6, 3.6, 0)): n += bool(s.at(i, X0 + a + .5, g, cz + b + .5, w, False)) if i != 'body_tarp' else 0
        s.mark(X0 - 2, cz - 6, X0 + 27, cz + 6, 0); s.lootp(X0 + 14, int(g), cz - 4, 'tools', 65); s.lootp(X0 + 7, int(g), cz + 5, 'garage', 60)
    print('оборудование, карьер:', n)
