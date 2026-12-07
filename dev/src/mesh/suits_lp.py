"""Скруглённые костюмы в стиле «тяжёлый потёртый металл». Кости как у игрока Minecraft:
head (шея y=24), body, right_arm (плечо x=-5,y=22), left_arm, right_leg (x=-2,y=12), left_leg. Перед — -z."""
from lp import Builder, arc, bez

PAL_BASTION = dict(servo='#3b3d38', metal='#5f6257', metal2='#4a4c44', dark='#2c2d29', fabric='#4d4f3b', rubber='#161615',
                   steel='#7d7b72', glow='#ffa52a', bolt='#8e8c80', hazard='#b8862c')

def body_base(b, fab='fabric', glove='rubber', boot='rubber'):
    """Скруглённое тело под бронёй: ткань, перчатки, ботинки."""
    b.box('head', (-3.9, 24.1, -3.9), (3.9, 31.9, 3.9), 4.5, 'skin' if 'skin' in b.pal else fab)
    b.box('body', (-3.9, 12, -1.9), (3.9, 24, 1.9), 1.3, fab)
    b.cyl('right_arm', (-6.0, 23.4, 0), (-6.0, 12.8, 0), 1.85, fab, seg=16, bevel=0.6, mirror=True)
    b.box('right_arm', (-7.9, 11.0, -2.0), (-4.1, 13.4, 2.0), 1.6, glove, mirror=True, soft=True, n=8)
    b.box('right_leg', (-3.9, 1, -1.9), (-0.1, 12, 1.9), 1.4, fab, mirror=True)
    b.box('right_leg', (-4.1, 0, -2.6), (0.1, 2.2, 2.1), 0.8, boot, mirror=True)

def servo(b, bone, c, side, r=1.2, depth=0.9, yoff=0.0):
    """Сервопривод сбоку сустава: корпус, кольцо, ступица, редуктор и кабель. side=-1 — наружу влево (правая конечность)."""
    x, y, z = c; y += yoff
    o = side
    b.cyl(bone, (x, y, z), (x + o * depth, y, z), r, 'servo', seg=12, bevel=0.18, mirror=True)
    b.cyl(bone, (x + o * depth, y, z), (x + o * (depth + 0.18), y, z), r * 0.78, 'steel', seg=12, mirror=True)
    b.cyl(bone, (x + o * (depth + 0.18), y, z), (x + o * (depth + 0.38), y, z), r * 0.36, 'dark', seg=8, mirror=True)
    lo = (min(x + o * 0.1, x + o * depth * 0.9), y + r * 0.55, z - r * 0.5)
    hi = (max(x + o * 0.1, x + o * depth * 0.9), y + r * 1.25, z + r * 0.35)
    b.box(bone, lo, hi, 0.25, 'servo', mirror=True)                                   # редуктор
    b.cyl(bone, (x + o * depth * 0.5, y + r * 1.15, z + r * 0.4), (x + o * depth * 0.5, y + r * 1.15, z + r * 0.9), 0.22, 'rubber', seg=6, mirror=True)

def strut(b, bone, p0, p1, w=0.55, mat='metal2'):
    """Силовая балка каркаса между двумя точками (вертикальная)."""
    x0, y0, z0 = p0; x1, y1, z1 = p1
    b.box(bone, (min(x0, x1) - w / 2, min(y0, y1), min(z0, z1) - w * 0.7), (max(x0, x1) + w / 2, max(y0, y1), max(z0, z1) + w * 0.7), 0.2, mat, mirror=True)

def piston(b, bone, top, bot, r=0.48):
    """Гидроцилиндр: корпус, полированный шток, проушины."""
    top, bot = map(lambda v: __import__('numpy').array(v, float), (top, bot))
    mid = top + (bot - top) * 0.55
    b.cyl(bone, top, mid, r, 'dark', seg=8, bevel=0.12, mirror=True)
    b.cyl(bone, mid, bot, r * 0.45, 'steel', seg=8, mirror=True)
    b.cyl(bone, mid, mid + (bot - top) * 0.06, r * 1.15, 'steel', seg=8, mirror=True)
    for p in (top, bot):
        b.cyl(bone, p + [-0.35, 0, 0], p + [0.35, 0, 0], r * 0.7, 'servo', seg=8, mirror=True)

def bastion():
    b = Builder(PAL_BASTION)
    body_base(b)
    # ---- шлем
    b.box('head', (-4.7, 24.4, -4.9), (4.7, 33.2, 4.7), 3.2, 'metal', soft=True, n=8)
    b.box('head', (-4.3, 31.6, -3.6), (4.3, 33.6, 3.8), 1.2, 'metal2')                 # верхний гребень
    b.box('head', (-3.9, 27.9, -5.0), (3.9, 30.2, -4.6), 0.2, (0.05, 0.05, 0.05))         # тёмная ниша за стеклом
    b.box('head', (-2.5, 28.7, -5.1), (-1.1, 29.5, -4.95), 0.15, 'glow', emit=True, mirror=True)  # «глаза» за визором
    b.box('head', (-3.8, 28.0, -5.5), (3.8, 30.1, -5.15), 0.3, 'glow', emit='glass')    # полупрозрачный визор
    b.box('head', (-4.4, 27.7, -5.3), (4.4, 28.5, -4.2), 0.3, 'dark')
    b.box('head', (-2.8, 24.3, -6.0), (2.8, 27.6, -4.3), 1.2, 'dark')                 # респиратор
    b.cyl('head', (-1.9, 25.4, -5.6), (-3.0, 24.6, -7.0), 1.15, 'metal2', bevel=0.25, mirror=True)
    b.cyl('head', (-3.0, 24.6, -7.0), (-3.3, 24.4, -7.4), 0.85, 'steel', mirror=True)
    b.cyl('head', (0, 25.6, -6.0), (0, 25.6, -6.6), 0.7, 'steel')
    b.cyl('head', (-4.6, 28.6, 0.2), (-5.4, 28.6, 0.2), 1.6, 'metal2', bevel=0.3, mirror=True)  # «уши»
    b.cyl('head', (3.6, 31.5, 2.6), (3.6, 37.5, 2.6), 0.18, 'steel', seg=6)                     # антенна
    b.cyl('head', (3.6, 31.0, 2.6), (3.6, 31.9, 2.6), 0.5, 'dark', seg=8)
    # ---- корпус
    b.box('body', (-5.2, 16.2, -4.3), (5.2, 24.0, -1.4), 1.6, 'metal')               # грудная плита
    b.box('body', (-4.2, 17.4, -4.4), (4.2, 22.6, -3.3), 1.0, 'metal2')              # второй слой
    b.cyl('body', (0, 20.0, -4.2), (0, 20.0, -4.9), 0.9, 'glow', emit=True)           # ядро
    b.cyl('body', (0, 20.0, -4.1), (0, 20.0, -4.6), 1.35, 'steel')
    for i, y in enumerate((15.2, 13.6)):                                               # сегменты живота
        b.box('body', (-4.1 + i * 0.3, y, -3.2), (4.1 - i * 0.3, y + 1.5, -1.2), 0.6, 'metal2')
    b.box('body', (-4.7, 12.0, -2.9), (4.7, 13.4, 2.9), 0.6, 'dark')                  # пояс
    b.box('body', (-4.6, 11.4, -3.6), (-2.2, 13.6, -2.2), 0.6, 'fabric', mirror=True) # подсумки
    b.box('body', (-4.8, 12.0, -2.0), (-4.4, 23.0, 2.0), 0.4, 'metal2', mirror=True)
    # воротник
    b.tube('body', __import__('lp').arc((0, 24.2, 0.3), 3.6, 3.4, 6.0, 'y', 14), 0.95, 'metal2')
    b.box('body', (-4.6, 22.6, -3.4), (4.6, 24.6, 3.4), 1.0, 'metal')
    # спина: энергоблок с вентилятором
    b.box('body', (-4.0, 13.4, 2.0), (4.0, 23.6, 5.6), 1.6, 'metal')
    b.box('body', (-3.2, 14.6, 5.0), (3.2, 18.4, 6.1), 0.7, 'dark')
    b.cyl('body', (0, 20.4, 5.3), (0, 20.4, 6.4), 2.3, 'metal2', seg=18, bevel=0.3)
    b.cyl('body', (0, 20.4, 6.3), (0, 20.4, 6.6), 1.6, 'dark', seg=18)
    b.cyl('body', (0, 20.4, 6.5), (0, 20.4, 6.8), 0.5, 'steel', seg=10)
    b.box('body', (-3.0, 15.0, 6.0), (-1.0, 16.4, 6.4), 0.2, 'hazard', mirror=True)
    # шланги от спины к груди
    b.ribbed('body', ((-3.2, 23.0, 4.6), (-4.6, 27.5, 3.5), (-6.0, 26.0, -3.2), (-3.4, 21.6, -4.2)), 0.55, 'rubber', mirror=True)
    b.ribbed('body', ((-3.6, 15.5, 5.2), (-6.8, 15.0, 4.0), (-6.4, 13.0, -1.0), (-4.2, 12.8, -2.8)), 0.45, 'rubber', ribs=7, mirror=True)
    # ---- руки
    for bone in ('right_arm',):
        b.yoff = 1.2
        # наплечник: поднят выше, три слоя, сверху вздёрнутый борт, защищающий шею
        b.box(bone, (-10.2, 21.6, -3.8), (-3.4, 27.0, 3.8), 2.4, 'metal', mirror=True, soft=True, n=8)
        b.box(bone, (-10.6, 19.6, -3.5), (-4.4, 22.6, 3.5), 1.3, 'metal2', mirror=True, soft=True, n=8)
        b.box(bone, (-10.4, 17.8, -3.2), (-5.6, 20.0, 3.2), 0.95, 'metal', mirror=True, soft=True, n=8)
        b.box(bone, (-5.9, 24.6, -3.4), (-4.4, 29.4, 3.4), 0.6, 'metal2', mirror=True, rot=(0, 0, 8), pivot=(-5.2, 24.6, 0))
        b.box(bone, (-6.0, 28.8, -3.5), (-4.3, 29.6, 3.5), 0.3, 'steel', mirror=True, rot=(0, 0, 8), pivot=(-5.2, 24.6, 0))
        b.box(bone, (-10.0, 25.4, -3.0), (-5.0, 27.4, 3.0), 1.0, 'metal2', mirror=True, soft=True, n=8)
        # плечо и локоть — цилиндры
        b.cyl(bone, (-6.0, 19.6, 0), (-6.0, 16.2, 0), 1.75, 'metal2', seg=16, bevel=0.45, mirror=True)
        # наруч — овальный, сужается к кисти
        b.tube(bone, [(-6.0, 15.8, 0), (-6.0, 15.5, 0), (-6.0, 14.2, 0), (-6.0, 12.8, 0), (-6.0, 12.4, 0)],
               [1.6, 2.45, 2.55, 2.3, 1.7], 'metal', seg=18, mirror=True)
        b.tube(bone, [(-6.0, 14.9, 0), (-6.0, 14.3, 0)], 2.66, 'metal2', seg=18, mirror=True)
        b.box(bone, (-8.9, 12.9, -1.4), (-8.3, 15.1, 1.4), 0.3, 'metal2', mirror=True, soft=True)
        # кулак
        b.box(bone, (-7.9, 10.7, -2.1), (-4.1, 12.9, 2.1), 1.7, 'rubber', mirror=True, soft=True, n=8)
        b.cyl(bone, (-7.9, 11.6, -1.6), (-4.1, 11.6, -1.6), 0.55, 'rubber', seg=10, mirror=True)
        # гидравлика локтя: цилиндр с плеча на наруч
        # рёбра на костяшках
        for zz in (-1.3, -0.4, 0.5, 1.4):
            b.box(bone, (-8.1, 11.2, zz - 0.35), (-3.9, 12.6, zz + 0.35), 0.25, 'metal2', mirror=True)
        # ремни на плече
        b.tube(bone, __import__('lp').arc((-6.0, 18.0, 0), 1.95, 0, 6.29, 'y', 20), 0.22, 'fabric', seg=6, mirror=True)
        b.yoff = 0
    # ---- ноги
    for bone in ('right_leg',):
        b.box(bone, (-4.6, 7.0, -3.0), (0.2, 12.2, 2.6), 1.6, 'metal', mirror=True)       # бедро
        b.box(bone, (-4.9, 8.0, -1.8), (-4.2, 11.4, 1.8), 0.3, 'metal2', mirror=True)
        b.box(bone, (-4.0, 4.8, -3.8), (-0.4, 7.8, -1.6), 1.2, 'metal2', mirror=True)     # наколенник
        b.cyl(bone, (-2.2, 6.3, -3.9), (-2.2, 6.3, -4.3), 0.6, 'steel', seg=10, mirror=True)
        b.box(bone, (-4.5, 1.6, -3.0), (0.1, 5.4, 2.8), 1.5, 'metal', mirror=True)        # голень
        b.box(bone, (-4.8, 0.0, -4.2), (0.3, 2.0, 2.9), 0.8, 'dark', mirror=True)         # ботинок
        b.box(bone, (-4.6, 0.0, -4.6), (0.1, 1.2, -2.8), 0.5, 'metal2', mirror=True)
    # детали: заклёпки, полосы, накладки
    b.rivets('body', [(-4.2, 23.0, -3.95), (4.2, 23.0, -3.95), (-4.2, 17.2, -3.95), (4.2, 17.2, -3.95)], (0, 0, -1))
    b.box('body', (-4.9, 19.4, -4.05), (-2.6, 19.8, -3.85), 0.1, 'dark')
    b.box('body', (2.6, 19.4, -4.05), (4.9, 19.8, -3.85), 0.1, 'dark')
    b.box('body', (-2.2, 17.6, -4.6), (-1.0, 18.6, -4.3), 0.15, 'hazard')
    b.box('body', (1.0, 17.6, -4.6), (2.2, 18.6, -4.3), 0.15, 'hazard')
    b.rivets('right_arm', [(-7.2, 13.2, -2.45), (-4.8, 13.2, -2.45)], (0, 0, -1), mirror=True)
    b.rivets('right_leg', [(-4.2, 11.4, -3.05), (-0.2, 11.4, -3.05), (-4.2, 3.0, -3.05), (-0.2, 3.0, -3.05)], (0, 0, -1), mirror=True)
    b.box('right_leg', (-3.8, 8.2, -3.3), (-0.6, 10.8, -2.9), 0.25, 'metal2', mirror=True)
    b.box('right_leg', (-3.8, 2.2, -3.3), (-0.6, 4.6, -2.9), 0.25, 'metal2', mirror=True)
    # ---- детали для реализма
    # гребень и фонарь на шлеме, боковые болты
    b.box('head', (-0.7, 31.0, -4.2), (0.7, 33.9, 4.0), 0.3, 'metal2')
    b.cyl('head', (-4.9, 30.4, -2.4), (-5.4, 30.4, -2.4), 0.75, 'dark', seg=10, mirror=False)
    b.cyl('head', (-5.3, 30.4, -2.4), (-5.5, 30.4, -2.4), 0.55, (0.95, 0.92, 0.75), seg=10, emit=True)
    b.rivets('head', [(-4.75, 26.0, 1.6), (-4.75, 26.0, -1.2), (-4.75, 31.0, 1.6)], (-1, 0, 0), mirror=True, r=0.24)
    # вентиляционная решётка на груди
    for i in range(4):
        b.box('body', (-2.6, 17.0 + i * 0.5, -4.55), (-1.2, 17.3 + i * 0.5, -4.25), 0.08, 'dark', mirror=True)
    # разгрузочные ремни через плечи и пряжки
    b.box('body', (-3.6, 13.6, -3.55), (-2.8, 24.6, -3.25), 0.12, 'fabric', mirror=True)
    b.box('body', (-3.8, 15.6, -3.75), (-2.6, 16.4, -3.45), 0.1, 'steel', mirror=True)
    # подсумки с клапанами на поясе
    for x0 in (-4.5, -2.0, 0.6):
        b.box('body', (x0, 11.2, -3.9), (x0 + 1.9, 13.4, -2.9), 0.3, 'fabric')
        b.box('body', (x0 - 0.05, 12.9, -4.05), (x0 + 1.95, 13.5, -2.85), 0.15, (0.2, 0.21, 0.17))
    # баллоны по бокам энергоблока
    b.cyl('body', (-4.6, 14.4, 4.0), (-4.6, 22.6, 4.0), 0.95, 'metal2', seg=14, bevel=0.5, mirror=True)
    b.box('body', (-5.2, 18.0, 3.4), (-4.0, 18.6, 4.6), 0.1, 'steel', mirror=True)
    # колени: шарниры, поршни на бёдрах, ремни
    b.box('right_leg', (-4.4, 9.1, -3.15), (0.0, 9.6, 2.7), 0.12, 'fabric', mirror=True)
    b.box('right_leg', (-2.6, 9.0, -3.3), (-1.8, 9.7, -3.05), 0.08, 'steel', mirror=True)
    # ---- экзоскелетный каркас с сервоприводами
    # ноги: тазобедренный, коленный и голеностопный приводы снаружи, балки между ними, гидроцилиндр
    servo(b, 'right_leg', (-4.4, 10.8, 0.2), -1, r=1.7, depth=1.25)
    servo(b, 'right_leg', (-4.6, 6.2, 0.0), -1, r=1.55, depth=1.2)
    servo(b, 'right_leg', (-4.6, 1.8, 0.0), -1, r=1.0, depth=0.9)
    strut(b, 'right_leg', (-5.5, 7.4, 1.2), (-5.5, 9.6, 1.2), w=0.7)
    strut(b, 'right_leg', (-5.4, 2.6, 1.0), (-5.4, 5.0, 1.0), w=0.6)
    piston(b, 'right_leg', (-5.5, 10.4, -1.7), (-5.5, 6.8, -1.9), r=0.5)
    b.tube('right_leg', [(-5.4, 11.8, 0.9), (-5.7, 9.0, 1.4), (-5.6, 6.8, 1.2)], 0.18, 'rubber', seg=6, mirror=True)
    # колено спереди: наколенный привод с кожухом
    b.cyl('right_leg', (-3.9, 6.3, -3.9), (-0.5, 6.3, -3.9), 0.75, 'servo', seg=10, bevel=0.15, mirror=True)
    # руки: плечевой привод под наплечником, локтевой привод, балки и гидроцилиндр
    servo(b, 'right_arm', (-8.2, 16.0, 0.0), -1, r=1.55, depth=1.15, yoff=1.2)
    servo(b, 'right_arm', (-7.6, 20.6, 0.0), -1, r=1.1, depth=0.8, yoff=1.2)
    strut(b, 'right_arm', (-8.9, 17.2, 1.2), (-8.9, 20.0, 1.2), w=0.45)
    piston(b, 'right_arm', (-9.0, 20.0, -1.9), (-9.0, 14.0, -2.2), r=0.45)
    b.tube('right_arm', [(-8.6, 21.4, 1.3), (-9.0, 18.0, 1.6), (-8.9, 15.4, 1.5), (-8.8, 13.2, 1.2)], 0.17, 'rubber', seg=6, mirror=True)
    # корпус: позвоночник каркаса и поясная рама к бёдрам
    for i in range(5):
        y = 12.8 + i * 2.1
        b.box('body', (-0.9, y, 5.4), (0.9, y + 1.5, 6.4), 0.25, 'servo')
    b.box('body', (-0.35, 12.6, 5.6), (0.35, 23.4, 6.2), 0.12, 'steel')
    b.box('body', (-5.1, 11.6, -1.8), (-4.5, 13.0, 3.4), 0.2, 'metal2', mirror=True)
    servo(b, 'body', (-4.6, 12.3, 1.2), -1, r=0.95, depth=0.6)
    return b


PAL_SCOUT = dict(camo=['#4f5a37', '#36402a', '#6b6a48', '#262a1e'], fabric='#3f4730', dark='#22241f', rubber='#1a1a18',
                 strap='#33382a', metal='#4a4d45', metal2='#3b3e37', steel='#7d7b72', skin='#a0785c', mask='#30322b',
                 patch='#c9a12a', glow='#ffa52a', boot='#2a2620', servo='#3b3d38', hazard='#b8862c')

def scout():
    """Комплект разведчика: камуфляжная куртка и штаны, панама, балаклава, разгрузка, наколенники."""
    import numpy as np
    b = Builder(PAL_SCOUT)
    # ---- голова: балаклава с прорезью для глаз и панама
    b.box('head', (-4.1, 24.0, -4.1), (4.1, 32.2, 4.1), 1.3, 'mask', soft=True)
    b.box('head', (-3.3, 28.2, -4.35), (3.3, 29.9, -3.6), 0.35, 'skin', soft=True)          # кожа вокруг глаз
    b.box('head', (-2.6, 28.75, -4.45), (-1.3, 29.45, -4.2), 0.2, 'dark', mirror=True)      # глаза
    b.box('head', (-4.35, 30.2, -4.35), (4.35, 33.8, 4.35), 1.0, 'camo', soft=True)            # тулья
    b.box('head', (-6.2, 29.95, -6.2), (6.2, 30.6, 6.2), 1.4, 'camo', soft=True)               # поля
    b.box('head', (-4.45, 30.9, -4.45), (4.45, 31.6, 4.45), 0.9, 'strap', soft=True)          # лента
    # ---- корпус: куртка, воротник, разгрузка
    b.box('body', (-4.3, 12.0, -2.4), (4.3, 24.0, 2.4), 1.6, 'camo', soft=True)
    b.tube('body', arc((0, 24.0, 0.2), 3.0, 0, 6.29, 'y', 14), 0.75, 'camo', seg=7)       # воротник
    b.box('body', (-4.5, 15.4, -3.2), (4.5, 21.8, -1.8), 0.6, 'strap')                      # нагрудник разгрузки
    for i, x0 in enumerate((-4.2, -2.0, 0.2, 2.4)):                                           # подсумки под магазины
        b.box('body', (x0, 15.6, -4.1), (x0 + 1.8, 18.8, -2.9), 0.35, 'camo')
        b.box('body', (x0 - 0.05, 18.3, -4.25), (x0 + 1.85, 19.0, -2.85), 0.2, 'strap')
    b.box('body', (-4.0, 19.4, -3.7), (-1.6, 21.4, -2.9), 0.35, 'strap')                    # рация
    b.cyl('body', (-3.4, 21.4, -3.3), (-3.4, 25.2, -3.3), 0.14, 'rubber', seg=6)             # антенна рации
    b.box('body', (-3.8, 21.8, -2.6), (-2.6, 24.6, -1.9), 0.2, 'strap', mirror=True)        # лямки
    b.box('body', (-3.8, 21.8, 1.9), (-2.6, 24.6, 2.6), 0.2, 'strap', mirror=True)
    b.box('body', (-4.6, 11.6, -2.8), (4.6, 12.9, 2.8), 0.4, 'strap')                       # ремень
    b.box('body', (-0.7, 11.8, -3.0), (0.7, 12.7, -2.75), 0.1, 'steel')                     # пряжка
    b.box('body', (2.4, 10.8, -3.2), (4.3, 12.8, -1.6), 0.4, 'strap')                       # аптечка на поясе
    # рюкзак-гидратор
    b.box('body', (-3.2, 14.0, 2.2), (3.2, 22.6, 4.4), 1.2, 'camo', soft=True)
    b.box('body', (-2.6, 15.0, 4.2), (2.6, 18.2, 4.9), 0.5, 'strap')
    b.tube('body', bez((2.6, 22.2, 3.0), (4.4, 25.0, 1.0), (4.0, 23.0, -2.0), (3.0, 20.6, -3.2)), 0.22, 'rubber', seg=6)
    # ---- руки: рукава, закатанные манжеты, перчатки, нашивка
    for side in (1,):
        b.box('right_arm', (-8.1, 14.2, -2.1), (-3.9, 24.0, 2.1), 1.1, 'camo', mirror=True, soft=True)
        b.box('right_arm', (-8.3, 13.4, -2.3), (-3.7, 15.0, 2.3), 0.6, 'camo', mirror=True, soft=True)
        b.box('right_arm', (-8.0, 10.9, -2.05), (-4.0, 13.7, 2.05), 0.8, 'dark', mirror=True, soft=True)
        b.box('right_arm', (-8.2, 12.8, -2.2), (-3.8, 13.5, 2.2), 0.3, 'strap', mirror=True)
    b.box('left_arm', (8.25, 19.85, -1.25), (8.55, 22.05, 1.25), 0.12, 'patch')                  # нашивка-знак
    b.box('right_arm', (-8.25, 19.0, -1.0), (-7.95, 20.4, 1.0), 0.12, 'strap')             # флажок
    # ---- ноги: штаны с карманами, наколенники, ботинки
    b.cyl('right_leg', (-2.0, 12.2, 0), (-2.0, 3.0, 0), 2.2, 'camo', seg=12, bevel=0.8, mirror=True)
    b.box('right_leg', (-4.6, 7.6, -1.6), (-3.8, 10.6, 1.6), 0.35, 'camo', mirror=True)    # карман-карго
    b.box('right_leg', (-4.7, 10.2, -1.7), (-3.75, 10.8, 1.7), 0.2, 'strap', mirror=True)
    b.box('right_leg', (-3.9, 5.0, -2.9), (-0.1, 7.6, -1.6), 1.0, 'dark', mirror=True, soft=True)    # наколенник
    b.box('right_leg', (-4.2, 5.6, -2.0), (0.2, 6.6, 2.0), 0.25, 'strap', mirror=True)
    b.box('right_leg', (-4.3, 0.0, -3.0), (0.3, 3.4, 2.4), 1.0, 'boot', mirror=True, soft=True)     # ботинок
    b.box('right_leg', (-4.4, 0.0, -3.1), (0.4, 0.6, 2.5), 0.2, 'rubber', mirror=True)             # подошва
    b.box('right_leg', (-3.0, 1.4, -3.15), (-1.0, 3.2, -2.85), 0.1, 'strap', mirror=True)         # шнуровка
    # ---- детали
    # гарнитура: наушники, оголовье под панамой, микрофон
    b.box('head', (-4.6, 26.6, -1.3), (-3.9, 29.4, 1.3), 0.35, 'rubber', mirror=True, soft=True)
    b.box('head', (-4.75, 27.2, -0.8), (-4.5, 28.8, 0.8), 0.15, 'strap', mirror=True)
    b.box('head', (-4.55, 25.5, -3.6), (-4.25, 26.0, -0.6), 0.1, 'rubber')
    b.box('head', (-4.55, 25.5, -4.55), (-1.2, 26.0, -4.25), 0.1, 'rubber')
    b.box('head', (-1.3, 25.3, -4.75), (-0.3, 26.0, -4.3), 0.2, 'rubber')
    # куртка: молния, клапаны карманов, погоны, нарукавные карманы
    b.box('body', (-0.18, 12.9, -2.55), (0.18, 15.3, -2.35), 0.05, 'steel')
    b.box('body', (-4.4, 22.2, -2.6), (-2.6, 23.1, -2.3), 0.12, 'camo', mirror=True)
    b.box('body', (-4.4, 23.4, -1.2), (-3.0, 24.3, 1.2), 0.2, 'camo', mirror=True)
    b.box('right_arm', (-8.35, 19.6, -1.6), (-8.0, 22.2, 1.6), 0.15, 'camo', mirror=True)
    b.box('right_arm', (-8.4, 21.8, -1.65), (-8.05, 22.4, 1.65), 0.1, 'strap', mirror=True)
    # налокотники
    b.box('right_arm', (-8.4, 15.2, -1.4), (-6.4, 17.6, 1.4), 0.7, 'dark', mirror=True, soft=True)
    b.box('right_arm', (-8.3, 15.9, -2.2), (-3.8, 16.6, 2.2), 0.15, 'strap', mirror=True)
    # часы на левом запястье
    b.box('left_arm', (3.85, 13.7, -2.2), (8.15, 14.3, 2.2), 0.12, 'strap')
    b.box('left_arm', (5.3, 13.55, -2.45), (6.7, 14.45, -2.15), 0.12, 'steel')
    # нож на разгрузке, фонарь на лямке, карабин
    b.box('body', (2.6, 19.4, -4.0), (3.4, 21.8, -3.4), 0.2, 'rubber')
    b.box('body', (2.75, 21.8, -3.95), (3.25, 22.4, -3.45), 0.1, 'dark')
    b.cyl('body', (-3.2, 22.6, -2.9), (-3.2, 23.8, -2.9), 0.32, 'dark', seg=8)
    b.cyl('body', (-3.2, 23.8, -2.9), (-3.2, 24.0, -2.9), 0.36, 'steel', seg=8)
    b.tube('body', arc((1.6, 12.2, -3.0), 0.35, 0, 6.29, 'x', 8), 0.07, 'steel', seg=4)
    # набедренная кобура справа, планшет слева
    b.box('right_leg', (-4.7, 6.8, -0.9), (-3.7, 10.0, 1.4), 0.3, 'strap')
    b.box('right_leg', (-4.6, 9.8, -0.5), (-3.8, 11.4, 0.6), 0.2, 'dark')
    b.box('right_leg', (-4.4, 7.6, -2.6), (0.2, 8.1, 2.3), 0.12, 'strap')
    b.box('left_leg', (3.75, 7.0, -1.8), (4.5, 10.4, 1.8), 0.25, 'strap')
    b.box('left_leg', (3.7, 9.3, -1.6), (4.55, 10.0, 1.6), 0.1, 'steel')
    # гетры над ботинками
    b.box('right_leg', (-4.25, 3.0, -2.5), (0.25, 4.2, 2.3), 0.4, 'strap', mirror=True, soft=True)
    return b


PAL_MEDIC = dict(camo=['#5d6a40', '#45532f', '#7f7d55', '#2f3524'], fabric='#4a5536', dark='#242622', rubber='#1b1b19',
                 strap='#3a4130', metal='#4a4d45', steel='#7d7b72', armband='#dcdcd2', boot='#29251f', skin='#a0785c', glow='#ffa52a')

def medic():
    """Форма санитара: кепи, камуфляж, белые повязки с красным крестом, санитарная сумка. Голова — скин игрока."""
    b = Builder(PAL_MEDIC)
    # ---- кепи с козырьком
    b.box('head', (-4.45, 30.3, -4.45), (4.45, 33.0, 4.45), 0.9, 'camo', soft=True)
    b.box('head', (-4.0, 32.7, -4.0), (4.0, 33.3, 4.0), 0.5, 'camo', soft=True)
    b.box('head', (-3.8, 30.1, -7.0), (3.8, 30.65, -4.1), 0.6, 'camo', soft=True)      # козырёк
    b.box('head', (-4.55, 30.3, -4.55), (4.55, 31.0, 4.55), 0.4, 'strap', soft=True)
    # ---- куртка
    b.box('body', (-4.3, 12.0, -2.4), (4.3, 24.0, 2.4), 1.1, 'camo', soft=True)
    b.box('body', (-3.6, 22.6, -2.7), (3.6, 24.6, 2.6), 0.6, 'camo', soft=True)         # воротник-стойка
    b.box('body', (-0.18, 12.6, -2.55), (0.18, 22.8, -2.35), 0.05, 'steel')             # молния
    for x0 in (-3.9, 0.6):                                                              # нагрудные карманы
        b.box('body', (x0, 17.6, -2.75), (x0 + 3.3, 21.0, -2.3), 0.25, 'camo')
        b.box('body', (x0 - 0.05, 20.4, -2.9), (x0 + 3.35, 21.2, -2.3), 0.15, 'camo')
    b.box('body', (-4.6, 11.6, -2.8), (4.6, 12.9, 2.8), 0.4, 'strap')                  # ремень
    b.box('body', (-0.7, 11.8, -3.0), (0.7, 12.7, -2.75), 0.1, 'steel')
    # перевязь санитарной сумки: через левое плечо к правому бедру
    import numpy as np
    b.box('body', (-0.55, 11.8, -2.78), (0.55, 25.2, -2.4), 0.12, 'strap', rot=(0, 0, -33.7), pivot=(0, 18.5, -2.6))
    b.box('body', (-0.55, 11.8, 2.4), (0.55, 25.2, 2.78), 0.12, 'strap', rot=(0, 0, 33.7), pivot=(0, 18.5, 2.6))
    b.box('body', (-4.9, 9.4, -2.6), (-2.6, 13.0, 1.6), 0.5, 'strap', soft=True)       # сумка
    b.box('body', (-4.95, 12.2, -2.7), (-2.55, 13.1, 1.7), 0.25, 'strap')               # клапан
    b.box('body', (-4.15, 10.4, -2.72), (-3.35, 12.0, -2.55), 0.05, 'armband')          # крест на сумке
    # аптечка-подсумок сзади на ремне
    b.box('body', (-1.5, 10.8, 2.6), (1.5, 12.9, 3.8), 0.35, 'strap')
    # ---- рукава, повязки, перчатки
    b.box('right_arm', (-8.1, 14.2, -2.1), (-3.9, 24.0, 2.1), 1.1, 'camo', mirror=True, soft=True)
    b.box('right_arm', (-8.3, 13.4, -2.3), (-3.7, 15.0, 2.3), 0.6, 'camo', mirror=True, soft=True)
    b.box('right_arm', (-8.25, 19.2, -2.25), (-3.75, 21.6, 2.25), 0.5, 'armband', mirror=True, soft=True)   # повязка
    b.box('right_arm', (-8.0, 10.9, -2.05), (-4.0, 13.7, 2.05), 0.8, 'dark', mirror=True, soft=True)
    b.box('left_arm', (5.3, 13.7, -2.25), (6.7, 14.4, -2.1), 0.1, 'steel')              # часы
    # ---- штаны и сапоги
    b.box('right_leg', (-4.1, 3.6, -2.15), (0.1, 12.2, 2.15), 1.0, 'camo', mirror=True, soft=True)
    b.box('right_leg', (-4.6, 7.4, -1.6), (-3.8, 10.4, 1.6), 0.35, 'camo', mirror=True)    # карман-карго
    b.box('right_leg', (-4.7, 10.0, -1.7), (-3.75, 10.6, 1.7), 0.2, 'camo', mirror=True)
    b.box('right_leg', (-4.3, 0.0, -3.0), (0.3, 4.6, 2.4), 0.9, 'boot', mirror=True, soft=True)   # сапоги
    b.box('right_leg', (-4.4, 0.0, -3.1), (0.4, 0.6, 2.5), 0.2, 'rubber', mirror=True)
    b.box('right_leg', (-4.35, 4.0, -2.45), (0.35, 4.7, 2.45), 0.25, 'boot', mirror=True)
    return b

PAL_GHILLIE = dict(camo=['#5b6150', '#454b3d', '#7a7d6a', '#30342b'], fabric='#4b5042', dark='#1f211c', rubber='#191a17',
                   strap='#3a3e33', metal='#4a4d45', metal2='#3b3e37', steel='#7d7b72', skin='#a0785c', mask='#24261f',
                   patch='#6d6f5c', glow='#ffa52a', boot='#26241f', servo='#3b3d38', hazard='#b8862c',
                   jute1='#6e7260', jute2='#545a48', jute3='#8a8b76', jute4='#3d4236')

def ghillie():
    """Маскхалат: лохматая накидка из полос мешковины поверх камуфляжного комбинезона,
    капюшон с сетчатой вуалью на лице, перчатки, ботинки, ремень с подсумком."""
    import numpy as np, random
    rnd = random.Random(42)
    b = Builder(PAL_GHILLIE)
    J = ['jute1', 'jute2', 'jute3', 'jute4']
    # ---- основа: комбинезон
    b.box('head', (-4.2, 24.0, -4.2), (4.2, 32.4, 4.2), 1.6, 'camo', soft=True)                # капюшон
    b.box('head', (-3.4, 25.2, -4.5), (3.4, 30.6, -3.9), 0.6, 'mask', soft=True)                # сетчатая вуаль
    b.box('body', (-4.3, 12.0, -2.4), (4.3, 24.0, 2.4), 1.6, 'camo', soft=True)
    b.box('right_arm', (-8.1, 13.4, -2.1), (-3.9, 24.0, 2.1), 1.1, 'camo', mirror=True, soft=True)
    b.box('right_arm', (-8.0, 10.9, -2.05), (-4.0, 13.7, 2.05), 0.8, 'rubber', mirror=True, soft=True)   # перчатки
    b.cyl('right_leg', (-2.0, 12.2, 0), (-2.0, 3.0, 0), 2.2, 'camo', seg=12, bevel=0.8, mirror=True)
    b.box('right_leg', (-4.3, 0.0, -3.0), (0.3, 3.4, 2.4), 1.0, 'boot', mirror=True, soft=True)
    b.box('right_leg', (-4.4, 0.0, -3.1), (0.4, 0.6, 2.5), 0.2, 'rubber', mirror=True)
    # ремень, подсумок, ружейный ремень через плечо
    b.box('body', (-4.6, 11.6, -2.8), (4.6, 12.9, 2.8), 0.4, 'strap')
    b.box('body', (1.8, 10.6, -3.3), (4.0, 12.9, -2.0), 0.4, 'strap')
    for t in np.linspace(0, 1, 7)[:-1]:
        y0 = 23.6 - t * 10.5; x0 = -3.6 + t * 7.2
        b.box('body', (x0 - 0.7, y0 - 1.9, -2.75), (x0 + 0.7, y0, -2.45), 0.1, 'strap')
    # ---- лохматые полосы мешковины
    def strips(bone, n, x0, x1, y0, y1, z0, z1, length, droop=1.0, front=True, back=True, sides=True):
        for _ in range(n):
            face = rnd.choice([f for f, ok in (('f', front), ('b', back), ('l', sides), ('r', sides)) if ok])
            x = rnd.uniform(x0, x1); y = rnd.uniform(y0, y1); z = rnd.uniform(z0, z1)
            if face == 'f': z = z0 - 0.05
            elif face == 'b': z = z1 + 0.05
            elif face == 'l': x = x0 - 0.05
            else: x = x1 + 0.05
            L = length * rnd.uniform(0.6, 1.3); w = rnd.uniform(0.35, 0.8)
            ax = rnd.uniform(-18, 18) * droop; az = rnd.uniform(-22, 22) * droop
            if face in ('f', 'b'): rot = ((-1 if face == 'f' else 1) * (6 + abs(ax) * 0.8), 0, az)
            else: rot = (ax, 0, (1 if face == 'r' else -1) * (6 + abs(az) * 0.8))
            b.flap(bone, x, y, z, w, L, rnd.choice(J), face, rot)
    # капюшон: густая «грива», лицо закрыто вуалью, не обвешиваем перед
    strips('head', 140, -4.3, 4.3, 26.0, 33.2, -4.3, 4.3, 3.2, front=False)
    for _ in range(22):                                       # чёлка над вуалью
        x = rnd.uniform(-4.0, 4.0); L = rnd.uniform(1.0, 2.2)
        b.flap('head', x, 31.4, -4.5, rnd.uniform(0.4, 0.7), L, rnd.choice(J), 'f', (-14, 0, rnd.uniform(-20, 20)))
    for _ in range(50):                                       # верх капюшона
        x = rnd.uniform(-4.0, 4.0); z = rnd.uniform(-3.6, 4.0)
        b.flap('head', x, 32.3, z, rnd.uniform(0.4, 0.8), rnd.uniform(1.0, 2.4), rnd.choice(J), rnd.choice('fl'),
               (180 + rnd.uniform(-55, 55), rnd.uniform(0, 180), rnd.uniform(-40, 40)))
    # плечи и накидка
    strips('body', 190, -4.4, 4.4, 17.0, 24.2, -2.5, 2.5, 3.4)
    strips('body', 110, -4.4, 4.4, 11.0, 17.0, -2.5, 2.5, 2.8, front=False)
    strips('body', 50, -4.4, 4.4, 11.0, 17.0, -2.5, 2.5, 2.4, back=False, sides=False)
    strips('right_arm', 90, -8.2, -3.8, 15.0, 24.0, -2.2, 2.2, 3.0)
    strips('left_arm', 90, 3.8, 8.2, 15.0, 24.0, -2.2, 2.2, 3.0)
    strips('right_leg', 80, -4.2, 0.2, 4.0, 12.0, -2.3, 2.3, 2.8)
    strips('left_leg', 80, -0.2, 4.2, 4.0, 12.0, -2.3, 2.3, 2.8)
    return b

# ===================================================================== бронежилеты (только жилет — под ним скин игрока)
def _molle(b, bone, x0, x1, y0, y1, z, rows=3, mat='strap', front=True):
    """ряды стропы MOLLE"""
    import numpy as np
    for y in np.linspace(y0, y1, rows):
        b.box(bone, (x0, y - 0.22, z - (0.12 if front else -0.02)), (x1, y + 0.22, z + (0.02 if front else 0.12)), 0.05, mat)

def _pouch(b, bone, x0, y0, w, h, z, mat, d=1.2, flap='strap', front=True):
    s = -1 if front else 1
    za, zb = sorted((z, z + s * d))
    b.box(bone, (x0, y0, za), (x0 + w, y0 + h, zb), 0.3, mat)
    zf = (za - 0.12, za + 0.25) if front else (zb - 0.25, zb + 0.12)
    b.box(bone, (x0 - 0.05, y0 + h - 0.9, zf[0]), (x0 + w + 0.05, y0 + h + 0.12, zf[1]), 0.12, flap)
    b.box(bone, (x0 + w / 2 - 0.25, y0 + h - 1.3, zf[0] - (0.06 if front else -0.06)), (x0 + w / 2 + 0.25, y0 + h - 0.7, zf[1]), 0.05, 'steel')

def _carrier(b, mat, plate_h=(14.2, 23.2), front_z=-2.6, back_z=2.6, cum=True, straps=True):
    """основа: передняя и задняя панели, камербанд, плечевые лямки"""
    y0, y1 = plate_h
    b.box('body', (-4.5, y0, front_z - 1.1), (4.5, y1, front_z + 0.2), 0.9, mat, soft=True)      # перед
    b.box('body', (-4.5, y0, back_z - 0.2), (4.5, y1, back_z + 1.0), 0.9, mat, soft=True)        # спина
    if cum:
        b.box('body', (-4.75, y0 - 0.4, front_z - 0.6), (-4.15, y0 + 4.2, back_z + 0.5), 0.3, mat, mirror=True)
    if straps:
        b.box('body', (-3.9, y1 - 0.6, front_z - 0.5), (-1.9, 24.6, back_z + 0.4), 0.45, mat, mirror=True)
        b.box('body', (-3.6, 23.4, front_z - 0.75), (-2.2, 24.0, front_z - 0.4), 0.1, 'steel', mirror=True)

PAL_6B2 = dict(fabric='#5e6142', strap='#4a4d34', dark='#25261f', steel='#7a7869', metal='#4a4d45', metal2='#3b3e37',
               rubber='#1b1b19', camo=['#5e6142', '#4a4d34', '#6f6f50', '#3a3c2a'], glow='#ffa52a', mask='#30322b')
def vest_6b2():
    """6Б2: советский жилет — стёганый тканевый чехол с пластинами, без подсумков, молнии и шнуровка."""
    b = Builder(dict(PAL_6B2))
    _carrier(b, 'fabric', (12.6, 23.4), cum=False)
    import numpy as np
    for y in np.linspace(13.6, 22.6, 6):                     # стёжка-секции (пластины внутри)
        b.box('body', (-4.55, y - 0.12, -3.78), (4.55, y + 0.12, -3.6), 0.05, 'strap')
        b.box('body', (-4.55, y - 0.12, 3.5), (4.55, y + 0.12, 3.68), 0.05, 'strap')
    b.box('body', (-0.16, 12.6, -3.85), (0.16, 23.4, -3.65), 0.05, 'steel')                       # молния
    b.box('body', (-4.8, 12.6, -2.0), (-4.3, 20.0, 2.0), 0.3, 'fabric', mirror=True)             # боковые клапаны
    for y in (14.0, 16.0, 18.0): b.box('body', (-5.0, y - 0.15, -1.6), (-4.7, y + 0.15, 1.6), 0.05, 'strap', mirror=True)   # шнуровка
    b.tube('body', __import__('lp').arc((0, 23.7, 0.3), 3.6, 3.6, 5.8, 'y', 8), 0.5, 'fabric', seg=6)   # мягкий воротник
    return b

PAL_6B23 = dict(camo=['#556b3a', '#3f4f2b', '#8a8a5c', '#2b3121'], fabric='#4b5a34', strap='#3a4428', dark='#22251c', steel='#7a7869',
                rubber='#1b1b19', metal='#4a4d45', metal2='#3b3e37', glow='#ffa52a', mask='#30322b')
def vest_6b23(heavy=False):
    """6Б23: камуфляжный «флора», воротник, паховая защита, подсумки на 4 магазина, гранатный подсумок."""
    b = Builder(dict(PAL_6B23))
    _carrier(b, 'camo', (12.4, 23.4))
    b.tube('body', __import__('lp').arc((0, 23.9, 0.4), 3.8, 3.4, 6.05, 'y', 10), 0.65, 'camo', seg=6)     # воротник
    b.box('body', (-2.2, 9.6, -3.65), (2.2, 12.6, -2.6), 0.6, 'camo', soft=True)                           # паховая защита
    for i, x0 in enumerate((-4.2, -2.1, 0.1, 2.2)):
        _pouch(b, 'body', x0, 14.4, 1.9, 3.6, -3.65, 'camo')
    _pouch(b, 'body', -4.0, 18.9, 2.0, 2.2, -3.65, 'camo')            # граната
    _pouch(b, 'body', 2.2, 18.9, 1.8, 2.6, -3.65, 'strap')            # рация
    b.cyl('body', (2.6, 21.4, -4.4), (2.6, 25.0, -4.4), 0.12, 'rubber', seg=6)
    _molle(b, 'body', -3.6, 3.6, 15.0, 21.5, 3.7, rows=4, front=False)
    if heavy:   # плечевые и боковые элементы
        b.box('right_arm', (-8.5, 20.0, -2.5), (-3.8, 24.6, 2.5), 1.2, 'camo', mirror=True, soft=True)
        b.box('body', (-5.0, 12.4, -2.4), (-4.4, 19.4, 2.4), 0.4, 'camo', mirror=True)
    return b

PAL_JPC = dict(fabric='#77684a', strap='#5e5239', dark='#24231f', steel='#7a7869', rubber='#1b1b19', patch='#3d4f6b',
               metal='#4a4d45', metal2='#3b3e37', camo=['#77684a', '#5e5239', '#8c7b58', '#45402f'], glow='#ffa52a', mask='#30322b')
def vest_jpc():
    """лёгкий плитник: тонкие панели, эластичный камербанд, тройной подсумок, админ-панель, гидратор."""
    b = Builder(dict(PAL_JPC))
    _carrier(b, 'fabric', (15.0, 23.0))
    b.box('body', (-4.6, 14.6, -2.6), (-4.2, 18.4, 2.6), 0.25, 'strap', mirror=True)        # камербанд
    for x0 in (-3.9, -1.25, 1.4):                                                          # тройной магазинный
        b.box('body', (x0, 14.4, -5.0), (x0 + 2.4, 17.9, -3.6), 0.35, 'fabric')
        b.box('body', (x0 + 0.3, 17.7, -5.05), (x0 + 2.1, 18.5, -3.9), 0.2, 'rubber')          # магазины торчат
    b.box('body', (-3.0, 18.4, -4.6), (3.0, 20.8, -3.6), 0.3, 'fabric')                     # админ-панель
    b.box('body', (-1.4, 21.1, -3.95), (1.4, 22.5, -3.7), 0.1, 'patch')                     # шеврон
    _molle(b, 'body', -3.6, 3.6, 15.6, 21.8, 3.7, rows=4, front=False)
    b.box('body', (-2.6, 15.6, 3.65), (2.6, 22.2, 4.9), 0.8, 'fabric', soft=True)          # гидратор
    b.tube('body', __import__('lp').bez((2.0, 22.0, 4.4), (4.4, 24.6, 2.0), (4.4, 23.0, -2.4), (3.4, 21.0, -3.8)), 0.2, 'rubber', seg=6)
    b.box('body', (-4.4, 19.0, -4.0), (-3.4, 21.0, -3.6), 0.15, 'dark')                      # турникет
    return b

PAL_DEF = dict(fabric='#4c5240', strap='#3a3f30', dark='#1f211c', steel='#7a7869', rubber='#1b1b19', metal='#555a4c',
               metal2='#454a3e', camo=['#4c5240', '#3a3f30', '#5f6450', '#2b2e24'], glow='#ffa52a', mask='#30322b', hazard='#b8862c')
def vest_defender():
    """тяжёлый: толстые панели, высокий воротник, наплечники, паховая и боковая защита, подсумки по бокам."""
    b = Builder(dict(PAL_DEF))
    _carrier(b, 'fabric', (12.0, 23.6))
    b.box('body', (-4.6, 12.0, -4.25), (4.6, 23.0, -3.6), 0.7, 'fabric', soft=True)          # толстая передняя плита
    b.tube('body', __import__('lp').arc((0, 24.2, 0.3), 3.9, 3.2, 6.2, 'y', 12), 0.85, 'fabric', seg=7)   # высокий воротник
    b.box('body', (-2.6, 8.8, -3.8), (2.6, 12.2, -2.6), 0.7, 'fabric', soft=True)            # пах
    b.box('body', (-5.2, 12.2, -2.6), (-4.4, 20.2, 2.6), 0.5, 'fabric', mirror=True)          # бока
    for side in (1,):
        b.box('right_arm', (-8.7, 19.6, -2.6), (-3.7, 24.8, 2.6), 1.4, 'fabric', mirror=True, soft=True)   # наплечник
        b.box('right_arm', (-8.8, 19.4, -2.2), (-8.4, 23.6, 2.2), 0.2, 'strap', mirror=True)
    for x0 in (-4.0, -1.8, 0.4):
        _pouch(b, 'body', x0, 14.0, 2.0, 3.4, -4.25, 'fabric')
    _pouch(b, 'body', 2.6, 14.0, 1.6, 2.4, -4.25, 'strap')
    _pouch(b, 'body', -5.9, 13.0, 1.0, 3.0, -1.0, 'fabric', d=1.0)                          # боковой (правый)
    b.box('body', (-3.0, 19.4, -4.5), (3.0, 20.0, -4.2), 0.1, 'hazard')                       # светоотражающая полоса
    _molle(b, 'body', -3.8, 3.8, 14.5, 22.4, 3.7, rows=5, front=False)
    return b

PAL_STK = dict(fabric='#5a4e3a', strap='#3f3628', dark='#211d17', steel='#8a8574', rubber='#1b1b19', metal='#646359', metal2='#4f4e46',
               camo=['#5a4e3a', '#44392a', '#6e6248', '#2f281e'], glow='#ffa52a', mask='#30322b', patch='#8c2f22')
def vest_stalker():
    """самодельный сталкерский: брезентовая разгрузка поверх стальных пластин на ремнях, заплатки, болты."""
    b = Builder(dict(PAL_STK))
    _carrier(b, 'fabric', (13.2, 23.0))
    b.box('body', (-3.6, 16.6, -4.6), (3.6, 22.6, -3.75), 0.3, 'metal')                       # стальная пластина
    b.box('body', (-3.2, 13.4, -4.4), (3.2, 16.4, -3.75), 0.25, 'metal2')
    for (x, y) in ((-3.2, 22.2), (3.2, 22.2), (-3.2, 17.0), (3.2, 17.0)):
        b.cyl('body', (x, y, -4.7), (x, y, -4.85), 0.22, 'steel', seg=6)
    b.box('body', (-4.7, 15.2, -2.8), (4.7, 15.9, 2.8), 0.12, 'strap')                         # ремни крепления
    b.box('body', (-4.7, 20.4, -2.8), (4.7, 21.1, 2.8), 0.12, 'strap')
    b.box('body', (-0.4, 15.0, -4.95), (0.4, 16.1, -4.6), 0.08, 'steel')
    _pouch(b, 'body', -4.3, 12.6, 1.8, 2.6, -3.7, 'fabric')
    _pouch(b, 'body', 2.5, 12.6, 1.8, 2.6, -3.7, 'fabric')
    b.box('body', (1.6, 21.2, -4.75), (3.0, 22.4, -4.6), 0.08, 'patch')                       # заплатка
    b.box('body', (-3.4, 15.4, 3.6), (3.4, 22.2, 4.4), 0.4, 'metal2')                          # задняя пластина
    b.box('body', (-2.6, 12.8, 3.6), (2.6, 15.6, 5.0), 0.6, 'fabric', soft=True)              # сумка на пояснице
    return b

PAL_GRN = dict(fabric='#3e4236', strap='#2e3129', dark='#1b1c18', steel='#888577', rubber='#1a1a17', metal='#5d6156', metal2='#4a4e44',
               camo=['#3e4236', '#2e3129', '#50544a', '#242620'], glow='#ffa52a', mask='#30322b', hazard='#9a7b2a')
def vest_granit():
    """штурмовой «Гранит»: сегментные плиты, наплечники в два слоя, воротник-горжет, пах, набедренные щитки."""
    b = Builder(dict(PAL_GRN))
    _carrier(b, 'fabric', (11.8, 23.8))
    import numpy as np
    for i, y in enumerate(np.linspace(12.2, 21.2, 4)):                                          # сегменты
        b.box('body', (-4.5 + i * 0.1, y, -4.5), (4.5 - i * 0.1, y + 2.5, -3.6), 0.5, 'metal', soft=True)
    b.tube('body', __import__('lp').arc((0, 24.3, 0.2), 4.0, 3.1, 6.3, 'y', 12), 0.95, 'metal2', seg=7)
    b.box('body', (-2.8, 8.6, -3.9), (2.8, 12.0, -2.6), 0.6, 'metal', soft=True)
    for k, (y0, y1, ex) in enumerate(((21.6, 24.9, 0.0), (19.2, 22.2, 0.3))):
        b.box('right_arm', (-8.8 - ex, y0, -2.7 - ex), (-3.6, y1, 2.7 + ex), 1.4, 'metal' if k == 0 else 'metal2', mirror=True, soft=True)
    b.box('right_leg', (-4.3, 6.6, -2.8), (-0.2, 11.6, -2.0), 0.5, 'metal2', mirror=True, soft=True)   # набедренные щитки
    b.box('right_leg', (-4.4, 10.8, -2.4), (0.1, 11.4, 2.4), 0.15, 'strap', mirror=True)
    _pouch(b, 'body', -4.8, 12.2, 1.4, 3.0, -2.0, 'fabric', d=1.0)
    b.box('body', (-3.0, 20.6, -4.75), (3.0, 21.0, -4.5), 0.08, 'hazard')
    _molle(b, 'body', -3.8, 3.8, 13.0, 22.6, 5, front=False)
    return b
