"""База «Депо» — место, откуда уходят в рейд: локомотивное депо, обнесённое забором, торговцы внутри. python3 bgen.py → /home/claude/w/baza/out (регион, base.json, shelter.nbt)."""
import os, sys
if os.environ.get('PYTHONHASHSEED') != '0': os.environ['PYTHONHASHSEED'] = '0'; os.execv(sys.executable, [sys.executable] + sys.argv)
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../zona')
from kit import *
Y = GL + 1; X0, Z0, X1, Z1 = 222, 222, 290, 258; WOOD = ['spruce_planks', 'spruce_planks', 'dark_oak_planks']
NPC, MARK, PT = [], [], {}
def npc(id_, name, role, x, z, yaw, suit, gun='', pose='', y=Y, **kw): NPC.append(dict(id=id_, name=name, role=role, x=x + WX, y=y, z=z + WZ, yaw=yaw, suit=suit, gun=gun, pose=pose, **kw))
def at(i, x, z, a=0, y=Y, **k): return dec(i, x, z, a, y, strict=False, **k)
def props(y, L_): [s.prop(i, x, y, z, ro) for i, x, z, ro in L_]
def glow(L_, lv=12): [q.get(x, y, z) == 0 and q.set(x, y, z, 'light', level=lv) for x, y, z in L_]
def hangl(x, z): q.set(int(x), Y + 3, int(z), 0); q.put('lampshade', int(x), Y + 3, int(z), 0, (0, -32, 0), False)
def tag(i, x, z, a, y): s.at(i, x, y, z, a, False)
# ================================================================ депо
def shells():
    lvl(GL); boxhouse(222, 205, 274, 221, 4, 'brick_white', 'tile_floor', para=False); boxhouse(291, 228, 314, 252, 5, 'brick_red', 'tile_floor', para=False); s.occ[:] = False
def seams():
    """общие стены и карнизы пристроек: цех их срезал, когда расчищал место"""
    q.fill(222, GL, 205, 274, GL, 221, T('tile_floor')); q.fill(222, Y, 221, 274, Y + 3, 221, T('brick_white')); q.fill(221, Y + 4, 221, 275, Y + 4, 221, T('panel')); q.fill(291, GL, 228, 291, GL, 252, T('tile_floor')); q.fill(291, Y, 228, 291, Y + 4, 252, T('brick_red')); q.fill(291, Y + 5, 227, 291, Y + 5, 253, T('panel'))
def depot():
    lvl(GL); [yard(*b, c, GL) for b, c in (((196, 259, 324, 324), CD), ((196, 196, 324, 221), CD))]; yard(238, 259, 260, 334, AB, GL)
    s.hall(X0, Z0, X1, Z1, GL, 9, 'brick_red', gates=(('w', 230, 6, 6), ('w', 250, 6, 6), ('s', 243, 6, 5)), roof='corr_rust', win=True, br=.06)
    half = (Z1 - Z0) / 2; [q.fill(X0 - 1, GL + 10 + k // 3, zz, X1 + 1, GL + 10 + k // 3, zz, T('corr_rust')) for k in range(int(half) + 2) for zz in (Z0 - 1 + k, Z1 + 1 - k)]                       # крыша целая: здесь живут
    q.fill(X0 + 1, GL, Z0 + 1, X1 - 1, GL, Z1 - 1, FLC); q.fill(X0 + 1, GL, 235, 269, GL, 245, [T('floor_concrete')] * 2 + [T('tile_floor')])
    for zc in (230, 250):                                                         # пути с запада прямо в цех
        for x in range(0, 270):
            if x < X0: q.fill(x, Y, zc - 2, x, Y + 7, zc + 2, 0) if x < X0 - 1 else None
            for dz in (-1, 0, 1): q.set(x, GL, zc + dz, T('crushed')) if x < X0 else None; q.set(x, Y, zc + dz, T('rails', axis='x', rail=dz != 0))
        s.mark(0, zc - 3, 200, zc + 3, 0); at('fbs', 271, zc, 90); [s.prop('tyre_stack', 270, Y, zc + k * 2) for k in (-1, 1)]
    RL = lambda i, x, z, a: q.put(i, x, Y + 1, z, a, (0, -9, 0), False); RL('loco', 258, 230, 90); RL('boxcar', 256, 250, 180); [RL('gondola', x, z, 90) for x, z in ((170, 230), (152, 230), (176, 250), (158, 250), (140, 250))]
    # ---- стена с гермодверью: личные убежища
    q.fill(206, GL, 234, X0, Y + 6, 246, CON); q.fill(X0 - 1, Y, 235, X0, Y + 6, 245, CON); q.fill(206, Y + 7, 233, X0 - 1, Y + 7, 247, T('concrete_dirty')); s.gate('vault', X0, Y, 240, 'east', 'Убежища'); tag('t_dom', X0 + 1.06, 240, 90, Y + 5.6)
    props(Y, [('sandbag_wall', X0 + 1, 235, 4), ('sandbag_wall', X0 + 1, 245, 4)]); at('floodlight', 224.5, 244.2, 60); at('console', 224, 236.4, 90); MARK.append(dict(do='shelter', box=[X0 - 1 + WX, Y, 237, X0 + WX, Y + 4, 243], text='Личное убежище', hint='ПКМ — войти'))
    # ---- доска рейдов посреди цеха
    q.fill(236, Y, 240, 240, Y, 240, 'dark_oak_planks'); q.fill(236, Y + 1, 240, 240, Y + 3, 240, 'spruce_planks'); [q.set(238, Y + 1, z, 'stalraid:board', facing=f) for z, f in ((241, 'south'), (239, 'north'))]; q.fill(235, Y, 240, 235, Y + 4, 240, 'spruce_fence'); q.fill(241, Y, 240, 241, Y + 4, 240, 'spruce_fence')
    tag('t_reid', 238.5, 241.06, 0, Y + 3.3); tag('t_reid', 238.5, 239.94, 180, Y + 3.3); at('map_table', 233, 243, 90); at('bench', 237, 244.3, 180); at('bench', 240.4, 244.3, 180); at('bench', 238.5, 235.6, 0)
    props(Y, [('crate', 231, 236, 0), ('suitcase', 242, 244, 3), ('ashtray', 242, 236, 0), ('papers', 235, 243, 0), ('journal', 231, 241, 0), ('bucket', 243, 236, 0)])
    npc('guide', 'Лис', 'Проводник', 234.6, 241.6, -60, 'stalmil:loner_4', 'zone:aks74u')
    # ---- камера хранения у южной стены
    rm = (223, 254, 239, 257); S_ALL(rm, Y)
    for x in (225, 228, 231, 234, 237): q.set(x, Y, 257, 'stalinv:stash', facing='north')
    [s.at('lockers3', x + .5, Y, 257.45, 180, False) for x in (223.4, 226.4, 229.4, 232.4, 235.4)]; tag('t_sklad', 231.5, 257.94, 180, Y + 2.6); props(Y, [('boots_pair', 224, 255, 2), ('clothes', 239, 256, 0)]); at('bench', 229, 254.4, 0); MARK.append(dict(do='label', box=[223 + WX, Y, 257, 238 + WX, Y + 1, 257], text='Камера хранения', hint='Личный склад: сюда не достанет никто'))
    # ---- мастерская механика, северо-восточный угол
    rm = (271, 223, 289, 236); S_ALL(rm, Y); s.seq(rm, Y, 'north', ['lathe_m', .4, 'milling', .4, 'workbench', .2, 'workbench', .3, 'gun_rack', .3, 'rack_parts']); s.seq(rm, Y, 'east', ['rack_parts', .2, 'drill', .4, 'engine_stand', .5, 'tool_cart']); [at('workbench', x, 235.4, 180) for x in (275, 277.4, 282.6, 285)]; at('tool_cart', 272.4, 226, 90)
    props(Y, [('tools_set', 274, 231, 2), ('tyre_stack', 288, 234, 0), ('decal_oil', 279, 230, 0), ('decal_oil', 275, 228, 4), ('gas_cylinder', 272, 224, 0), ('cable_coil', 287, 235, 0)]); props(Y + 1, [('vise', 275, 235, 8), ('soldering', 283, 235, 8), ('desk_lamp', 285, 235, 8), ('drawings', 277, 235, 0)])
    q.fill(271, Y + 5, 236, 289, Y + 5, 236, 'spruce_planks'); tag('t_meh', 280, 237.06, 0, Y + 4.1); npc('mechanic', 'Палыч', 'Механик', 280, 233.6, 0, 'stalmil:loner_2')
    # ---- снабжение, юго-восточный угол: прилавок за решёткой
    rm = (271, 244, 289, 257); S_ALL(rm, Y); [q.fill(x, Y, 244, x, Y + 4, 244, 'iron_bars', east=True, west=True) for x in (*range(271, 277), *range(283, 290))]; q.fill(277, Y + 3, 244, 282, Y + 4, 244, 'iron_bars', east=True, west=True); q.fill(270, Y, 245, 270, Y + 4, 257, 'iron_bars', north=True, south=True); q.fill(270, Y, 244, 270, Y + 5, 244, T('panel')); q.fill(290, Y, 244, 290, Y + 5, 244, T('panel')); q.fill(270, Y + 5, 244, 289, Y + 5, 244, T('panel'))
    [at('table_metal', x, 244.5, 180) for x in (278.4, 281.4)]; s.seq(rm, Y, 'south', ['gun_rack', .1, 'gun_rack', .1, 'gun_rack', .3, 'ammo_boxes', .2, 'ammo_boxes', .2, 'rack_boxes', .2, 'pallet_crates']); s.seq(rm, Y, 'east', ['lockers3', 'gun_rack', 'rack_boxes', 'safe', 'rack_boxes']); [s.put_in(i, rm, Y, x, z, a) for i, x, z, a in (('ammo_boxes', 273, 247, 90), ('crate', 273, 250, 0), ('ammo_boxes', 285.5, 250, 0))]
    props(Y, [('helmet_work', 276, 252, 0), ('sandbag_pile', 272, 255, 0)]); tag('t_snab', 280, 243.94, 180, Y + 4.3); npc('supply', 'Старшина Гром', 'Снабженец', 280, 246.4, 180, 'stalmil:heavy_1', 'zone:ak74m')
    # ---- вагон скупщика
    tag('t_skup', 256, 247.9, 180, Y + 4.4); npc('fence', 'Фома', 'Скупщик', 256.1, 250.6, 180, 'stalmil:bandit_3', y=Y + 1.85); MARK.append(dict(do='npc', id='fence', box=[254 + WX, Y, 247, 257 + WX, Y + 4, 251]))
    props(Y, [('crate', 249, 246, 2), ('crate_bottles', 250, 246, 0), ('tv' if 0 else 'radio_set', 262, 246, 8), ('jerrycan', 263, 246, 0), ('pallet_stack', 265, 247, 0), ('samovar', 248, 246, 0), ('tyre_lean', 266, 246, 0)]); at('bike_rusty', 245.5, 247, 90)
    # ---- северная кромка: склад деталей, проходы в пристройку
    rm = (223, 223, 269, 226); S_ALL(rm, Y); [s.at(i, x, Y, 223.5, 0, False) for i, x in (('rack_parts', 224.6), ('rack_boxes', 227), ('coils' if 0 else 'barrels', 238), ('rack_parts', 241), ('rack_boxes', 248.2), ('woodpile', 251), ('generator', 255.4), ('switchgear', 265), ('switchgear', 267))]
    props(Y, [('bricks_pile', 236, 234, 0), ('rebar_bunch', 246, 234, 2), ('concrete_ring', 249, 235, 0), ('pipes', 244, 254, 0), ('cable_reel_up', 247, 255, 0), ('sandbag_wall', 263, 235, 0), ('barrel_green', 267, 235, 0), ('barrel_red', 268, 235, 0)])
    for x in range(226, 290, 8):                                                  # свет: лампы на стойках вдоль платформы, под крышей — прожекторы
        glow([(x + k, Y + yy, z) for k in (0, 4) for z in (227, 234, 240, 246, 253) for yy in (3,)], 15); glow([(x, Y + 7, z) for z in (230, 240, 250)], 15)
    for x in (229, 246, 262): [s.lamp(x, Y + 4, Z0 + 1, 'south', 'lamp'), s.lamp(x, Y + 4, Z1 - 1, 'north', 'lamp')]
    [hangl(x, z) for x, z in ((280.5, 240.5), (272.5, 240.5), (246.5, 240.5), (230.5, 240.5), (256.5, 245.5), (280.5, 250.5), (280.5, 230.5))]; [q.fill(int(x), Y + 4, int(z), int(x), Y + 8, int(z), 'chain', axis='y') for x, z in ((280.5, 240.5), (272.5, 240.5), (246.5, 240.5), (230.5, 240.5), (256.5, 245.5), (280.5, 250.5), (280.5, 230.5))]
    [at('bench', x, z, a) for x, z, a in ((263, 244.4, 180), (266.5, 237.6, 0))]; at('burzhuika', 264.5, 240.5, 90); props(Y, [('log_seat', 262, 241, 0), ('log_seat', 264, 242, 4), ('pots', 266, 241, 0)])
    npc('g1', 'Кот', '', 262.6, 240.2, 90, 'stalmil:loner_1', pose='sit'); npc('g2', 'Ваня Шило', '', 264.6, 243.3, 180, 'stalmil:bandit_1'); npc('g3', 'Сержант', 'Охрана', 226.4, 243.4, -100, 'stalmil:heavy_green', 'zone:ak74m'); npc('g4', 'Дизель', 'Охрана', 246.8, 256.4, 180, 'stalmil:merc_1', 'zone:vityaz')
    tag('t_base', 243, 259.06, 0, Y + 5.3); PT['door'] = [[226.5, Y, 240.5, -90]]; PT['out'] = [[226.5, Y, 233.5, -90], [225.5, Y, 246.8, -90], [228.5, Y, 246.5, -90]]
# ================================================================ пристройка: медпункт, лаборатория, общежитие
def annex():
    lvl(GL); x0, z0, x1, z1 = 222, 205, 274, 221; seams(); [q.fill(x, Y, z0 + 1, x, Y + 3, z1 - 1, T(w)) for x, w in ((239, 'tile_wall'), (255, 'wall_white'))]; [q.fill(a, Y, 221, a + 1, Y + 2, 222, 0) for a in (231, 245, 262)]; [s.guard(a, Y, 221, 3) for a in (231, 245, 262)]
    [panes(a, Y + 1, z0, a + 2, Y + 2, z0, 0) for a in (225, 230, 235, 242, 247, 251, 258, 263, 268)]; q.fill(x0 + 1, Y + 1, z0 + 1, x0 + 1, Y, z0 + 1, 0)
    rm = (223, 206, 238, 220); S_ALL(rm, Y)                                        # медпункт: здесь приходят в себя после смерти
    [s.at('cot', x, Y, 207.3, 0, False) for x in (225, 228, 231, 234)]; [s.at('med_cabinet', 223.5, Y, z, 90, False) for z in (211, 213)]; s.at('sink', 223.6, Y, 215, 90, False); s.at('op_table', 227.5, Y, 213.6, 0, False); s.at('op_lamp', 225.6, Y, 213.6, 90, False); s.at('desk_crt', 236.5, Y, 214.4, 270, False); s.at('med_cabinet', 238.4, Y, 210.6, 270, False); s.at('gurney', 236.6, Y, 219.4, 0, False); s.at('fridge', 238.2, Y, 212.4, 270, False)
    s.onwall(rm, Y, ['shelf_meds', 'shelf_meds', 'poster_3', 'clock_wall', 'calendar_wall']); props(Y, [('bucket', 224, 209, 0), ('flasks', 238, 217, 0), ('decal_blood_floor', 229, 214, 0), ('boots_pair', 232, 209, 0)]); tag('t_med', 232, 222.94 + .12, 0, Y + 3.4); glow([(a, Y + 3, b) for a in (225, 229, 233, 237) for b in (208, 212, 216, 219)], 15)
    PT['dead'] = [[226.6, Y, 208.5, 0], [229.6, Y, 208.5, 0], [232.6, Y, 208.5, 0]]; npc('medic', 'Док Савелий', 'Врач', 233.6, 214.2, 30, 'stalmil:guard_blue'); npc('g5', 'Раненый', '', 235.4, 208.6, 180, 'stalmil:loner_1', pose='sit')
    rm = (240, 206, 254, 220); S_ALL(rm, Y); s.seq(rm, Y, 'north', ['fume_hood', 'lab_bench', 'lab_bench', 'glovebox', 'dewar']); s.seq(rm, Y, 'east', ['rack19', 'mainframe', 'specimen_tank', 'autoclave']); s.put_in('lab_island', rm, Y, 247.5, 211.5, 90); s.at('glass_case', 241.4, Y, 216.5, 90, False); s.at('glass_case', 241.4, Y, 214.5, 90, False); s.at('desk_crt', 250.4, Y, 216.4, 180, False); s.at('case_yellow', 253.6, Y, 219.4, 180, False)
    s.onwall(rm, Y, ['shelf_folders', 'shelf_meds', 'notice_board', 'poster_2']); props(Y, [('papers', 244, 218, 0), ('cable_floor', 252, 213, 0)]); tag('t_nauka', 246, 223.06, 0, Y + 3.4); glow([(a, Y + 3, b) for a in (242, 246, 250, 253) for b in (208, 212, 216, 219)], 15); npc('scientist', 'Профессор Каминский', 'Учёный', 246.2, 215.2, 10, 'stalmil:ssp_orange')
    rm = (256, 206, 273, 220); S_ALL(rm, Y); q.fill(256, GL, 206, 273, GL, 220, 'spruce_planks'); s.seq(rm, Y, 'north', ['bunk', .5, 'bunk', .5, 'bunk', .5, 'bunk', .5, 'bunk']); s.seq(rm, Y, 'east', ['lockers3', 'lockers3', 'wardrobe']); s.seq(rm, Y, 'south', [9, 'cot', .6, 'cot']); s.table('table_kitchen', rm, Y, 264, 213, 90, 4); s.at('burzhuika', 257, Y, 212, 90, False); s.at('tv', 273, Y, 211.5, 270, False)
    s.onwall(rm, Y, ['photos_wall', 'poster_1', 'shelf_books', 'clock_wall', 'mirror_wall']); props(Y, [('boots_pair', 260, 209, 2), ('clothes', 268, 209, 0), ('bottles', 262, 216, 0), ('rug_runner', 261, 219, 0)]); glow([(a, Y + 3, b) for a in (258, 262, 266, 271) for b in (208, 212, 216, 219)], 14); npc('g6', 'Мажор', '', 267, 217.4, 140, 'stalmil:merc_3'); npc('g7', 'Студент', '', 261.4, 214.8, -140, 'stalmil:loner_3')
# ================================================================ буфет
def buffet():
    lvl(GL); x0, z0, x1, z1 = 291, 228, 314, 252; q.fill(290, Y, 238, 291, Y + 3, 242, 0); s.guard(290, Y, 240, 4); [panes(a, Y + 1, z, a + 3, Y + 2, z, 0) for a in (295, 301, 307) for z in (z0, z1)]; rm = (292, 229, 313, 251); S_ALL(rm, Y)
    q.fill(309, Y, 229, 309, Y + 4, 233, T('wall_green')); [s.at('shop_counter', 307, Y, z, 270, False) for z in (236, 238, 240, 242, 244)]; [s.at(i, 313.4, Y, z, 270, False) for i, z in (('stove', 234.6), ('stove', 236), ('kitchen', 237.6), ('sink', 239.2), ('food_shelf', 241.4), ('food_shelf', 243.6), ('fridge', 245.6), ('freezer', 247.4))]
    [s.table('table_kitchen', rm, Y, a, b, 90 * ((a + b) % 2), 4) for a in (296, 301) for b in (233, 247)]; s.table('table_kitchen', rm, Y, 302, 240, 0, 4); [s.at('stool', a + .5 + dx, Y, b + .5 + dz, 0, False) for a in (296, 301) for b in (233, 247) for dx, dz in ((-1.5, 0), (1.5, 0))]; [s.at('stool', 305.4, Y, z, 0, False) for z in (237, 239, 241, 243)]; s.at('billiard', 297, Y, 250 - 10.5 + .5, 90, False) if False else None; s.at('piano', 293, Y, 249.4, 90, False); s.at('tv', 293, Y, 230, 60, False); s.at('sofa', 296.4, Y, 229.8, 0, False); s.at('coffee_vend', 312.6, Y, 231, 270, False)
    s.onwall(rm, Y, ['poster_1', 'poster_2', 'poster_3', 'clock_wall', 'shelf_dishes', 'shelf_service', 'notice_board', 'photos_wall', 'mirror_wall', 'radiator', 'radiator']); props(Y, [('bottles', 299, 249, 0), ('crate_bottles', 311, 250, 0), ('crate_bottles', 312, 250, 2), ('broom', 292, 236, 0)]); props(Y + 1, [('lunch', 296, 233, 0), ('glass_holder', 301, 247, 0), ('tea_set', 302, 240, 0)])
    [hangl(a + .5, b + .5) for a, b in ((296, 233), (301, 247), (302, 240), (296, 247), (301, 233), (308, 240))]; glow([(a, Y + 3, b) for a in (294, 298, 302, 306, 311) for b in (231, 236, 241, 246, 250)], 15); tag('t_bar', 292.06 - 2.1, 240.5, 270, Y + 4.2); npc('barman', 'Дядя Миша', 'Буфетчик', 309.2, 240.4, 90, 'stalmil:loner_2')
    npc('g8', 'Борода', '', 305.2, 242.4, -90, 'stalmil:loner_5'); npc('g9', 'Лысый', '', 302, 249.3, 180, 'stalmil:bandit_4'); npc('g10', 'Гитарист', '', 294.4, 244.2, -70, 'stalmil:loner_6')
# ================================================================ двор
def court():
    lvl(GL); fence([(190, 330), (190, 192), (328, 192), (328, 330), (190, 330)], ((187, 226, 193, 234), (187, 246, 193, 254), (252, 327, 260, 333)), 0); [props(Y, [('barbed_coil', x, z, 0)]) for x in range(196, 326, 9) for z in (193, 329) if not 250 < x < 262]
    for zc in (230, 250): q.put('hedgehog', 196, Y + 1, zc, 30, (0, -12, 0), False); q.put('fbs_stack', 193, Y + 1, zc, 90, (0, -12, 0), False); s.prop('barbed_coil', 198, Y + 1, zc, 4)                     # пути перегорожены
    # ---- ворота и застава
    booth(248, 322, 'east'); [s.prop('barrier' if k < 7 else 'barrier_end', 252 + k, Y, 326, 0) for k in range(8)]; at('sandbags', 263, 322, 270); at('sandbags', 263, 318, 270); D_([('floodlight', 250, 327, 200), ('sign_zone', 264, 333, 0), ('jersey', 251, 334, 20), ('jersey', 261, 338, -20), ('lamp_post', 262, 312, 270), ('lamp_post', 236, 300, 90), ('lamp_post', 262, 284, 270), ('lamp_post', 236, 268, 90)])
    at('zil131_tent', 266, 305, 0); at('uaz469', 232, 314, 70); at('btr80', 272, 268, 90); at('bukhanka_med', 222, 264, 90); props(Y, [('crate', 262, 300, 0), ('suitcase', 261, 302, 3), ('jerrycan', 270, 302, 0), ('tyre_stack', 276, 262, 0), ('tools_set', 268, 272, 0), ('decal_oil', 271, 272, 0)])
    npc('guard1', 'Прохор', 'Охрана', 254.6, 322.6, 0, 'stalmil:heavy_green', 'zone:ak74m'); npc('guard2', 'Зуб', 'Охрана', 260.6, 320.4, 20, 'stalmil:taran', 'zone:pkp'); npc('g11', 'Водила Степаныч', '', 262.4, 307.4, 90, 'stalmil:loner_2')
    PT['new'] = [[256.5, Y, 312.5, 180], [254.5, Y, 313.5, 180], [258.5, Y, 313.5, 180]]
    # ---- лагерь: палатки, кухня, костёр
    [at('tent_army', 206, z, 90) for z in (288, 298, 308)]; at('field_kitchen', 222, 302, 90); at('washstand', 214, 316, 180); [at('bench', x, z, a) for x, z, a in ((224, 285.4, 180), (224, 290.6, 0))]; props(Y, [('barrel_fire', 224, 288, 0), ('log_seat', 221, 288, 4), ('log_seat', 227, 288, 4), ('pots', 223, 302, 0), ('outhouse', 198, 318, 4), ('outhouse', 198, 315, 4), ('clothesline', 214, 294, 4), ('potato_sacks', 220, 305, 0), ('chop_block', 228, 296, 0)]); at('woodpile', 230, 296, 0); at('flagpole', 232, 276, 0)
    npc('g12', 'Бывалый', '', 224, 284.7, 0, 'stalmil:loner_6', pose='sit'); npc('g13', 'Зелёный', '', 226.9, 287.6, 90, 'stalmil:loner_1', pose='sit'); npc('g14', 'Повар Гриша', '', 224.4, 301.2, -120, 'stalmil:loner_2')
    # ---- толкучка у стены цеха и ремонт машин
    [at('stall', x, 262.6, 180) for x in (204 + 22, 231)]; props(Y, [('crate_bottles', 228, 261, 0), ('potato_sacks', 233, 262, 0), ('jars', 229, 264, 0), ('basket', 234, 264, 0), ('pallet_stack', 219, 268, 0), ('bicycle', 236, 263, 2)]); npc('g16', 'Барахольщик', '', 228.6, 261.6, 0, 'stalmil:bandit_2')
    at('zil131_wreck', 284, 284, 80); at('tool_cart', 279, 280, 0); at('engine_stand', 277.4, 286, 90); at('tires', 287, 276, 0); at('barrels', 281, 290, 0); at('welding_post', 276, 290, 90); at('workbench', 288.6, 292, 270); at('vaz_burnt', 285, 302, 20); at('scrap_pile', 286, 310, 0); props(Y, [('decal_oil', 281, 283, 0), ('decal_oil', 284, 287, 3), ('gas_cylinder', 275, 291, 0), ('tyre_mess', 288, 279, 0), ('tools_set', 280, 287, 0), ('rebar_bunch', 289, 306, 0)]); npc('g17', 'Гайка', '', 279.4, 283.4, -90, 'stalmil:loner_1')
    # ---- проезд отгорожен, склад у ворот, посты
    for z in range(272, 312, 6): z != 284 and z != 290 and (s.prop('fbs_block', 237, Y, z, 4), s.prop('fbs_block', 261, Y, z, 4))
    at('container', 274, 318, 90); at('container', 274, 322, 90); at('container_open', 283, 320, 90); at('pallet_crates', 268, 314, 0); at('pallet_bags', 271, 313, 0); at('ammo_boxes', 267, 317, 90); at('generator', 240, 320, 0); at('fire_shield', 246, 259.9, 0); at('sandbags', 240, 316, 90); at('sandbags', 252, 262.4, 0); at('sandbags', 235.4, 262.4, 0) if False else None; at('cable_reel', 243, 314, 0); at('dumpster', 219, 259.9 + 1.2, 0); at('water_tank', 214, 282, 0); at('uaz469_wreck', 204, 280, 20); at('vaz_blue', 232, 306, 100); at('tent_army', 218, 314, 180) if False else None; at('haystack', 199, 284, 0); at('woodpile', 196, 276, 0); at('bench', 244, 290, 90); at('map_table', 242, 306, 0) if False else None
    props(Y, [('crate', 240, 312, 0), ('crate', 241, 312, 3), ('pallet_stack', 264, 314, 0), ('barrel_red', 242, 320, 0), ('barrel_red', 243, 320, 0), ('jerrycan', 240, 318, 0), ('sandbag_pile', 245, 320, 0), ('cable_floor', 241, 300, 0), ('tyre_bed', 246, 276, 0), ('concrete_ring', 210, 276, 0), ('planks_stack', 228, 308, 0), ('wheelbarrow', 218, 297, 3), ('tub', 216, 316, 0), ('bucket', 215, 314, 0), ('clothesline', 214, 304, 4), ('suitcase', 209, 292, 0), ('crate_bottles', 210, 302, 0)]); PLANT.extend([(246, 282, 'birch_1'), (212, 276, 'pine_1'), (265, 292, 'birch_2'), (194, 300, 'pine_2'), (270, 298, 'bush_2'), (220, 320, 'birch_1'), (284, 316, 'bush_1')]) if False else None
    # ---- охотник: сторожка у западного забора
    x0, z0, x1, z1 = 196, 262, 207, 272; boxhouse(x0, z0, x1, z1, 3, 'wall_green', 'spruce_planks', roof='corr_rust', para=False); q.shell(x0, Y, z0, x1, Y + 2, z1, WOOD); q.fill(x1, Y, 266, x1, Y + 1, 267, 0); s.guard(x1, Y, 266, 2); panes(200, Y + 1, z1, 203, Y + 1, z1, 0); rm = (197, 263, 206, 271); S_ALL(rm, Y); s.seq(rm, Y, 'north', ['cot', 'wardrobe', 'gun_rack']); s.seq(rm, Y, 'west', ['burzhuika', 'workbench']); s.onwall(rm, Y, ['shelf_jars', 'tools_lean']); glow([(202, Y + 2, 267)], 12)
    at('carpet_wall', 208.04, 264.2, 90, Y + .9); at('cage', 210.4, 262.6, 0); at('table_metal', 211, 269.6, 90); at('woodpile', 200, 274, 0); props(Y, [('log_seat', 212, 272, 0), ('barrel_lying', 209, 273, 2), ('bucket', 212, 262, 0), ('chop_block', 214, 266, 0)]); tag('t_ohota', 208.1, 268, 90, Y + 2.4) ; npc('hunter', 'Егорыч', 'Охотник', 209.6, 268.2, -90, 'stalmil:loner_5', 'zone:mossberg')
    # ---- стрельбище вдоль восточного забора
    yard(292, 260, 324, 322, [T('dirt_road'), 'coarse_dirt', T('crushed')], GL); [at('fbs_stack', 291, z, 90) for z in range(266, 312, 5)]; [q.fill(292, Y, 260 + k, 324, Y + 3 - k, 260 + k, 'coarse_dirt') for k in range(4)]
    for x, zs in ((296, (270,)), (301, (282,)), (306, (266,)), (311, (290,)), (316, (274,)), (321, (265,))): [at('target', x, z, 0) for z in zs]
    [at('table_metal', x, 314, 180) for x in (297, 304, 311, 318)]; props(Y, [('sandbag_half', x, 313, 0) for x in (299, 306, 313, 320)] + [('shells', x, 315, 0) for x in (297, 304, 312)] + [('crate', 322, 317, 0)]); [q.fill(x, Y, 318, x, Y + 3, 318, 'spruce_fence') for x in (294, 302, 310, 318, 323)]; q.fill(293, Y + 4, 312, 324, Y + 4, 319, T('corr_gray')); [q.fill(x, Y, 312, x, Y + 3, 312, 'spruce_fence') for x in (294, 302, 310, 318, 323)]; glow([(x, Y + 2, 315) for x in (298, 306, 314, 321)], 14); tag('t_tir', 308, 319.06, 0, Y + 2.9); npc('g15', 'Инструктор', '', 308.6, 316.6, 180, 'stalmil:merc_4', 'zone:ak74m')
    # ---- задний двор
    at('tank_h', 236, 199, 90); at('transformer', 282, 210, 0); at('mast', 300, 206, 0); at('zil131_kung', 292, 214, 90); at('container', 250, 199, 0); at('container', 266, 198, 90); at('water_tank', 214, 208, 0); at('cable_reel', 288, 204, 0); at('fire_shield', 292.06 - 14, 220, 0); at('tires', 210, 200, 0); props(Y, [('trash_pile', 278, 203, 0), ('planks_stack', 242, 198, 0), ('brick_stack', 246, 202, 0)])
    [mtower(x, z, f) for x, z, f in ((197, 199, 'south'), (321, 199, 'south'), (197, 323, 'north'))]; FOES.clear(); s.loot.clear()
    npc('guard3', 'Ворон', 'Охрана', 197.5, 323.5, 0, 'stalmil:merc_1', 'zone:svd', y=Y + 9)
# ================================================================ личное убежище: вырезается в shelter.nbt
SH_ = (30, 30, 58, 50); SY = 22
def shelter():
    """одна комната с нишами; ниши — места под будущие улучшения (base.json → slots)"""
    x0, z0, x1, z1 = SH_; q.fill(x0 - 2, SY - 2, z0 - 2, x1 + 2, SY + 6, z1 + 2, CON); q.fill(x0, SY, z0, x1, SY, z1, FLC)
    R0 = [(34, 36, 50, 44, 4), (36, 31, 41, 35, 3), (44, 31, 50, 35, 3), (36, 45, 41, 49, 3), (44, 45, 50, 49, 3), (51, 37, 57, 43, 3)]                # общая комната и пять ниш
    for a, b, c, d, h in R0: q.fill(a, SY + 1, b, c, SY + h, d, 0)
    q.fill(33, SY + 1, 38, 33, SY + 4, 42, 0); s.gate('vault', 33, SY + 1, 40, 'east', 'Выход на базу')
    [q.fill(x, SY + 4, 36, x, SY + 4, 44, 'stalunder:rib') for x in (37, 42, 47)]; L_ = [(a, b) for a in (36, 40, 44, 48) for b in (38, 42)]; glow([(a, SY + 3, b) for a, b in L_], 14); glow([(a, SY + 3, b) for a, b in ((38, 33), (47, 33), (38, 47), (47, 47), (54, 40), (35, 40))], 13); [s.lamp(a, SY + 3, b, f, 'lamp') for a, b, f in ((38, 31, 'south'), (47, 31, 'south'), (38, 49, 'north'), (47, 49, 'north'), (57, 40, 'west'))]; y = SY + 1
    rm = (34, 36, 50, 44); S_ALL(rm, y); s.at('table_metal', 41.5, y, 40.5, 90, False); s.at('stool', 41.5, y, 39, 0, False); s.at('chair', 41.5, y, 42, 180, False); s.at('radio', 35, y, 36.6, 0, False); q.put('lampshade', 41, y + 2, 40, 0, (0, -32, 0), False); s.at('carpet', 45.5, y, 40.5, 90, False); s.at('burzhuika', 49.8, y, 36.8, 270, False); s.prop('map_wall' if 0 else 'notice_board', 35, y + 1, 44, 8); s.at('lockers3', 35.2, y, 44.3, 180, False)
    for z in (38, 40, 42): q.set(57, y, z, 'stalinv:stash', facing='west')                                        # склад
    s.at('rack_boxes', 53, y, 37.6, 0, False); s.at('crate', 55.4, y, 37.6, 0, False); s.prop('crate', 53, y, 43, 0); s.prop('cardboard', 55, y, 43, 0)
    s.at('bed', 37.4, y, 33, 0, False); s.at('wardrobe', 40.6, y, 31.6, 0, False); s.prop('boots_pair', 39, y, 34, 2); s.prop('poster_1', 39, y + 1, 31, 0)                                     # койка
    props(y, [('planks_mess', 47, 33, 0), ('rubble_small', 45, 32, 2), ('cable_floor', 49, 34, 0), ('tyre_mess', 38, 47, 0), ('bricks_scatter', 40, 48, 0), ('rubble_small', 37, 46, 1), ('cardboard', 47, 47, 0), ('barrel_rust', 50, 49, 0), ('papers', 45, 46, 2), ('decal_moss_floor', 48, 48, 0)]); [s.stick('decal_crack', a, y + 1, b, f) for a, b, f in ((46, 31, 'north'), (39, 49, 'south'))]
def pack_shelter():
    """структура игры: блоки ниши + вещи с NBT; 31 × 9 × 25"""
    a0, b0 = SH_[0] - 2, SH_[1] - 2; a1, b1 = SH_[2] + 2, SH_[3] + 2; pal, idx, B = [], {}, []
    for y in range(SY - 2, SY + 7):
        for z in range(b0, b1 + 1):
            for x in range(a0, a1 + 1):
                v = q.get(x, y, z); n, p = R.states[v]
                if v not in idx: idx[v] = len(pal); pal.append({'Name': n, **({'Properties': dict(p)} if p else {})})
                e = {'pos': L(3, [x - a0, y - SY + 2, z - b0]), 'state': idx[v]}; b = q.be.get((x >> 4, z >> 4), {}).get((x, y, z)); b and e.update(nbt={k: w for k, w in b.items() if k not in 'xyz'}); B.append(e)
    import gzip; gzip.open(OUT_ + '/shelter.nbt', 'wb').write(nbt2.dumps({'DataVersion': 3465, 'size': L(3, [a1 - a0 + 1, 9, b1 - b0 + 1]), 'palette': L(10, pal), 'blocks': L(10, B), 'entities': L(10, [])})); print('убежище: блоков', len(B), 'видов', len(pal))
def base_():
    o = lambda x, y, z: [x - SH_[0] + 2, y - SY + 2, z - SH_[1] + 2]; pack_shelter(); [q.be.get((x >> 4, z >> 4), {}).pop((x, y, z), None) for x in range(28, 62) for y in range(SY - 2, SY + 7) for z in range(28, 54)]; q.fill(28, SY - 2, 28, 61, SY + 6, 53, 'stone')
    w = lambda b: [b[0] + WX, *b[1:]]; J = dict(zone=[190 + WX, 192 + WZ, 328 + WX, 330 + WZ], points={k: [w(p) for p in v] for k, v in PT.items()}, npc=NPC, marks=MARK,
        shelter=dict(size=[33, 9, 25], enter=[*o(35.5, SY + 1, 40.5), -90], exit=[*o(32, SY + 1, 38), *o(33, SY + 5, 42)], slots=[dict(id='workbench', name='Верстак', box=[*o(44, SY + 1, 31), *o(50, SY + 3, 35)]), dict(id='medical', name='Медуголок', box=[*o(36, SY + 1, 45), *o(41, SY + 3, 49)]), dict(id='kitchen', name='Кухня и генератор', box=[*o(44, SY + 1, 45), *o(50, SY + 3, 49)]), dict(id='stash', name='Склад', box=[*o(51, SY + 1, 37), *o(57, SY + 3, 43)]), dict(id='bed', name='Койка', box=[*o(36, SY + 1, 31), *o(41, SY + 3, 35)])]))
    json.dump(J, open(OUT_ + '/base.json', 'w'), ensure_ascii=False, indent=1); print('людей', len(NPC))
    json.dump(dict(start=[256, 312], pts=[[n['name'], int(n['x'] - WX), Y if n['id'] != 'fence' else Y, int(n['z'] - WZ) - (3 if n['id'] == 'fence' else 0)] for n in NPC if n['id'] != 'guard3'] + [[k, int(p[0]), p[1], int(p[2])] for k, v in PT.items() for p in v] + [['доска', 238, Y, 242], ['гермодверь', 224, Y, 240], ['склад', 231, Y, 256]]), open(WD + '/points.json', 'w'), ensure_ascii=False)
def green_(): import zgreen; zgreen.green([((188, 190, 330, 332), 2)], [(188, 190, 330, 332)])
def small(): import melochi as m; m.poles(s); m.wild(s, (60, 60, 450, 450), dict(boulders=20, boulder_big=8, log_fallen=20, stump_old=20, branches=24), skip=((180, 180, 340, 345), (0, 222, 200, 258)))
if __name__ == '__main__': run(((shells, 0), (depot, 0), (annex, 0), (buffet, 0), (court, 0), (shelter, 0), (small, 0), (green_, 0)), base_)
