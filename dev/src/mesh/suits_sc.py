"""Пять своих «топовых» костюмов в плотной, броневой стилистике: многослойные плиты, сегментные наплечники,
щитки на предплечьях и голенях, противогазы с двумя фильтрами. Модели — для stalmil (сборка suits_mil4.py --zone)."""
import numpy as np
from lp import Builder
from suits_scout2 import shell
from suits_mil import pal, body, balaclava, helmet, visor, headset, backpack, carrier, radio, CAMO_DARK, CAMO_BLACK, CAMO_TAN
from suits_zone import wrist, hood, exo

PI = np.pi


# ---------------------------------------------------------------- детали
def twin_mask(b, lens='lens', mat='rubber'):
    """Панорамный противогаз: широкая маска, два круглых окуляра в обоймах, два боковых фильтра, клапанная коробка."""
    b.box('head', (-3.9, 24.2, -4.45), (3.9, 30.8, -3.2), 1.3, mat, soft=True)
    b.box('head', (-2.1, 23.6, -4.9), (2.1, 25.8, -3.6), 0.8, mat, soft=True)                      # нижняя часть
    for sx in (-1, 1):
        cx = sx * 1.75
        b.cyl('head', (cx, 28.4, -4.35), (cx, 28.4, -4.95), 1.35, 'metal2', seg=14, bevel=0.15)
        b.cyl('head', (cx, 28.4, -4.9), (cx, 28.4, -5.02), 1.05, lens, seg=14)
        f0 = np.array((sx * 2.4, 25.0, -4.3)); f1 = np.array((sx * 3.7, 24.6, -5.0))
        b.cyl('head', f0, f1, 1.05, 'filter', seg=14, bevel=0.2)
        b.cyl('head', f1, f1 + (f1 - f0) * 0.08, 0.5, 'dark', seg=10)
    b.box('head', (-0.9, 24.4, -5.25), (0.9, 25.8, -4.7), 0.35, 'metal2', soft=True)                  # клапанная коробка
    for y0 in (29.6, 26.0):
        b.box('head', (-4.08, y0, -3.3), (-3.78, y0 + 0.55, 1.8), 0.1, 'strap', mirror=True)


def pauldron(b, mat='plate', layers=3, big=False):
    """Сегментный наплечник: несколько пластин внахлёст."""
    for i in range(layers):
        y1 = 24.9 - i * 1.55; y0 = y1 - (2.4 if i == 0 else 1.9)
        w = 0.4 * i
        b.box('right_arm', (-9.0 - (0.35 if big else 0) + w * 0.3, y0, -2.9 - (0.3 if big else 0)), (-3.4, y1, 2.9 + (0.3 if big else 0)),
              0.9, mat, mirror=True, soft=True)
    b.box('right_arm', (-9.1, 22.4, -0.5), (-8.8, 24.2, 0.5), 0.1, 'metal2', mirror=True)             # петля


def bracer(b, mat='plate'):
    b.box('right_arm', (-8.45, 13.6, -2.45), (-3.55, 17.6, 2.45), 0.8, mat, mirror=True, soft=True)
    b.box('right_arm', (-8.55, 15.2, -2.55), (-3.45, 15.8, 2.55), 0.1, 'strap', mirror=True)


def greaves(b, mat='plate', knee=True):
    b.box('right_leg', (-3.9, 3.0, -2.75), (-0.1, 6.6, -2.05), 0.5, mat, mirror=True, soft=True)      # голень спереди
    if knee:
        b.box('right_leg', (-3.8, 6.9, -2.95), (-0.2, 8.9, -2.05), 0.6, mat, mirror=True, soft=True)    # колено
    b.box('right_leg', (-4.3, 4.4, -2.3), (0.3, 4.9, 2.3), 0.1, 'strap', mirror=True)


def cuirass(b, mat='plate', heavy=False):
    """Кираса: выпуклая грудная плита, второй слой, брюшные сегменты, спинная плита."""
    b.box('body', (-4.6, 16.2, -3.6), (4.6, 23.4, -2.1), 1.2, mat, soft=True)
    b.box('body', (-3.6, 18.4, -3.95), (3.6, 22.8, -3.3), 0.9, mat, soft=True)
    for i, y in enumerate((14.6, 12.9)):
        b.box('body', (-3.9 + i * 0.3, y, -3.25), (3.9 - i * 0.3, y + 1.6, -2.2), 0.6, mat, soft=True)
    b.box('body', (-4.6, 14.0, 2.1), (4.6, 23.4, 3.5), 1.2, mat, soft=True)
    b.box('body', (-4.85, 12.4, -3.0), (4.85, 13.4, 3.0), 0.4, 'strap', soft=True)                    # пояс
    if heavy:
        b.box('body', (-4.2, 22.6, -3.8), (4.2, 25.4, 3.8), 1.1, mat, soft=True)                      # горжет
        b.box('body', (-2.4, 9.2, -3.3), (2.4, 12.6, -2.5), 0.6, mat, soft=True)                       # пах
    for x in (-3.3, -1.1, 1.1):                                                                        # подсумки на поясе
        b.box('body', (x, 10.8, -3.5), (x + 2.0, 12.8, -2.6), 0.4, 'leather', soft=True)


def closed_helmet(b, mat='helmet', slit='glass'):
    """Закрытый шлем с узким смотровым щитком и рёбрами жёсткости."""
    shell(b, 'head', 0, 0.0, 4.7, 4.8, [(34.4, 0.02, 0.0), (34.25, 0.5, 0.0), (33.6, 0.85, 0.0), (32.2, 1.0, 0.0), (29.0, 1.02, 0.0),
                                        (26.0, 0.98, 0.0), (24.0, 0.9, 0.0)], -PI, PI, mat, nt=44, ridge=(0.0, 1.0),
          noise=0.02, seed=31, n=2.6, closed=True, edge_wave=0.0)
    b.box('head', (-3.6, 28.0, -5.05), (3.6, 29.6, -4.4), 0.5, 'dark', soft=True)                     # щиток
    b.box('head', (-3.3, 28.3, -5.12), (3.3, 29.3, -5.0), 0.1, slit, emit='glass')
    b.box('head', (-0.5, 30.2, -5.1), (0.5, 34.0, -4.3), 0.3, mat, soft=True)                         # гребень
    for sx in (-1, 1):
        b.box('head', (sx * 4.75 - 0.3, 25.0, -2.6), (sx * 4.75 + 0.3, 30.5, 1.8), 0.25, 'metal2', soft=True)
        b.cyl('head', (sx * 3.2, 25.6, -4.4), (sx * 3.9, 25.2, -5.1), 0.8, 'filter', seg=12, bevel=0.15)
    for x in (-1.6, 0.0, 1.6):
        b.box('head', (x - 0.5, 24.8, -5.05), (x + 0.5, 26.6, -4.5), 0.2, 'metal2', soft=True)        # решётка дыхания


def bubble_helmet(b, mat='plate', glass='visorglass'):
    """Шлем учёного: прозрачная полусфера спереди, жёсткий затылок, ворот с разъёмами."""
    shell(b, 'head', 0, 0.3, 4.75, 4.8, [(34.4, 0.02, 0.0), (34.2, 0.5, 0.0), (33.4, 0.86, 0.0), (31.8, 1.0, 0.0), (28.5, 1.02, 0.0),
                                         (25.6, 0.97, 0.0), (24.3, 0.9, 0.0)], PI * 0.62, PI * 1.38, mat, nt=22, ridge=(0.0, 1.0),
          noise=0.0, seed=41, n=2.4, edge_wave=0.0)
    shell(b, 'head', 0, 0.3, 4.65, 4.7, [(34.3, 0.02, 0.0), (34.1, 0.5, 0.0), (33.3, 0.86, 0.0), (31.7, 1.0, 0.0), (28.5, 1.02, 0.0),
                                         (25.6, 0.97, 0.0), (24.4, 0.9, 0.0)], -PI * 0.63, PI * 0.63, glass, nt=40, ridge=(0.0, 1.0),
          noise=0.0, seed=42, n=2.4, edge_wave=0.0)
    b.box('head', (-4.9, 23.5, -4.9), (4.9, 25.0, 4.9), 1.2, 'metal2', soft=True)                     # ворот
    for sx in (-1, 1):
        b.cyl('head', (sx * 4.8, 29.4, 0.6), (sx * 5.35, 29.4, 0.6), 0.9, 'metal2', seg=12)
        b.cyl('head', (sx * 2.4, 33.0, -3.2), (sx * 2.4, 33.3, -3.9), 0.5, 'glow', seg=10, emit=True)


def scout_cowl(b, mat='hood'):
    hood(b, mat)
    b.box('body', (-4.7, 21.8, -3.2), (4.7, 25.0, 3.2), 1.2, mat, soft=True)                          # шарф-накидка


def sensor_pack(b):
    """Ранец с датчиками и антенной для «Полыни»."""
    b.box('body', (-3.4, 13.0, 3.0), (3.4, 22.6, 5.4), 0.9, 'plate', soft=True)
    b.cyl('body', (-2.0, 14.0, 5.0), (-2.0, 21.6, 5.0), 0.9, 'tank', seg=14, bevel=0.3)
    b.cyl('body', (2.0, 14.0, 5.0), (2.0, 21.6, 5.0), 0.9, 'tank', seg=14, bevel=0.3)
    b.tube('body', [(2.6, 22.4, 4.2), (2.8, 30.0, 4.4)], 0.09, 'dark', seg=5)
    b.box('body', (-1.0, 20.4, 5.35), (1.0, 21.4, 5.5), 0.05, 'glow', emit=True)


# ---------------------------------------------------------------- костюмы
def skvoznyak():
    """«Сквозняк» — лёгкий разведчик: облегающий комбинезон, капюшон с накидкой, панорамный противогаз, лёгкие щитки."""
    b = Builder(pal(camo=['#4e5442', '#3d4234', '#5d6250', '#30342a'], hood='#44493a', plate='#4f5547', fabric='#40453a', strap='#33372f'))
    balaclava(b, eyes=False); twin_mask(b); scout_cowl(b)
    body(b, elbow=False); wrist(b)
    b.box('body', (-4.4, 15.4, -3.1), (4.4, 21.6, -2.2), 0.6, 'fabric', soft=True)                   # лёгкий нагрудник
    for x in (-3.6, -1.2, 1.2):
        b.box('body', (x, 15.8, -3.7), (x + 2.0, 18.6, -3.0), 0.35, 'strap', soft=True)
    bracer(b, 'plate'); greaves(b, 'plate', knee=True)
    return b


def taran():
    """«Таран» — средний штурмовой: кираса с брюшными сегментами, наплечники в два слоя, шлем с забралом."""
    b = Builder(pal(camo=CAMO_DARK, helmet='#3e4438', plate='#434a3c', fabric='#373c31'))
    balaclava(b, eyes=False); twin_mask(b); helmet(b, low=27.6); visor(b, up=True)
    body(b, elbow=True); wrist(b)
    cuirass(b, 'plate'); pauldron(b, 'plate', layers=2); bracer(b); greaves(b)
    radio(b)
    return b


def bastion():
    """«Бастион» — тяжёлый штурмовой: закрытый шлем, кираса с горжетом, трёхслойные наплечники, щитки везде."""
    b = Builder(pal(camo=CAMO_BLACK, helmet='#2f3337', plate='#363b40', fabric='#2a2e33', strap='#202326', glass='#c0352a'))
    balaclava(b, eyes=False); closed_helmet(b, slit='glass')
    body(b, elbow=True); wrist(b)
    cuirass(b, 'plate', heavy=True); pauldron(b, 'plate', layers=3, big=True); bracer(b); greaves(b)
    b.box('right_leg', (-4.6, 8.4, -2.8), (0.6, 11.8, 2.8), 0.7, 'plate', mirror=True, soft=True)   # набедренники
    return b


def karkas():
    """«Каркас» — лёгкий экзоскелет: рама на ногах и спине, силовой блок, открытая разгрузка, шлем с забралом."""
    b = Builder(pal(camo=CAMO_TAN, helmet='#5a5442', plate='#5d5845', fabric='#4f4b3b', servo='#3a3a36'))
    balaclava(b, eyes=False); twin_mask(b); helmet(b, low=27.8); visor(b, up=True)
    body(b, elbow=True); wrist(b)
    carrier(b, pouches=4, light=False); exo(b); greaves(b, knee=True)
    pauldron(b, 'plate', layers=2)
    return b


def polyn():
    """«Полынь» — исследовательский: герметичный костюм, прозрачный шлем, ранец с баллонами и датчиками."""
    from suits_zone import solid
    b = Builder(pal(camo=solid('#a39c78', 0.05), plate='#7a7a6c', fabric='#8d8768', visorglass='#1f2a2c',
                    tank='#b8b9aa', strap='#55574b'))
    balaclava(b, eyes=False); bubble_helmet(b)
    body(b, elbow=False); wrist(b)
    b.box('body', (-4.5, 13.0, -3.0), (4.5, 22.8, 3.0), 1.2, 'camo', soft=True)                       # гермооболочка
    b.box('body', (-2.8, 16.2, -3.45), (2.8, 20.6, -2.9), 0.5, 'plate', soft=True)                     # приборная панель
    b.box('body', (-2.2, 18.8, -3.52), (-0.2, 19.8, -3.42), 0.05, 'glow', emit=True)
    sensor_pack(b); greaves(b, 'plate', knee=True)
    b.box('body', (-4.8, 12.2, -3.1), (4.8, 13.2, 3.1), 0.4, 'strap')
    return b


SUITS = dict(skvoznyak=skvoznyak, taran=taran, bastion=bastion, karkas=karkas, polyn=polyn)
NAMES = {'skvoznyak': ('«Сквозняк»', 'light'), 'taran': ('«Таран»', 'medium'), 'bastion': ('«Бастион»', 'heavy'),
         'karkas': ('«Каркас»', 'heavy'), 'polyn': ('«Полынь»', 'hazmat')}
