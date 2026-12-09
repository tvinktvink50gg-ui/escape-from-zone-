"""Военные костюмы Зоны в стиле обновлённого «Военного разведчика»: приглушённая гамма, детальное снаряжение
вровень с моделью, противогаз нового образца. Маскхалат — только там, где позволяет название (зимний патруль).
Каждый костюм — функция в SUITS; сборка: python3 build_mil.py <папка>."""
import numpy as np
from lp import Builder, bez
from suits_scout2 import shell, closer, sband, _se

PI = np.pi

BASE = dict(fabric='#3d4033', strap='#443d31', leather='#4f4134', dark='#222420', rubber='#2c2d29', metal='#46493f',
            metal2='#393c34', servo='#33352f', steel='#77766c', boot='#3f352b', hose='#56543f', brass='#6a5c34',
            filter='#55573a', glow='#c43a2c', glass='#2f3a37', lens='#262c2a', mask='#35362f', bolt='#6e6c64',
            knit='#33352f', helmet='#58604a', plate='#43473a', white='#b8b9b2', red='#6e2a24', armband='#b9b8b0',
            tape='#a8661e', scarf='#7a7158', gp5='#6c6a61', wool='#4e5238', skin='#b08a6c', hazard='#b8902c',
            shag='#6b6a47', shag2='#5c5d3e', shag3='#4c4f35', cloak='#626243')

CAMO_EMR = ['#4b5139', '#39402d', '#5b5c44', '#2c3127']        # «цифра» тёмно-зелёная, приглушённая
CAMO_DARK = ['#3a4032', '#2c3127', '#474b3b', '#22251e']
CAMO_TAN = ['#6c664f', '#55513f', '#7d765c', '#433f31']
CAMO_SNOW = ['#b4b6b0', '#979b95', '#cbccc6', '#7c807a']
CAMO_BLACK = ['#262a2f', '#1e2126', '#30343a', '#17191d']
CAMO_FLORA = ['#545a3f', '#3f4630', '#6a684c', '#2f3426']       # советская «Флора»: вертикальные полосы
CAMO_BERE = ['#6b7052', '#555b40', '#82826a', '#3d432f']        # «Берёзка»: светлая, мелкие пятна
CAMO_DIGI = ['#525a44', '#3b4233', '#676b55', '#2b3026']        # пиксельная «цифра»


def pal(**kw):
    p = dict(BASE); p.update(kw); return p


# ---------------------------------------------------------------- общие части
def shoulder(b, mat='camo', r=2.45):
    """Плечевой шарнир: шар с центром в оси вращения руки (±5, 22). При любом повороте руки он выглядит одинаково
    и закрывает щель между рукавом и туловищем."""
    k = np.linspace(0.0, PI, 9)
    prof = [(22.0 + r * np.cos(p), max(np.sin(p), 0.02), 0.0) for p in k]
    for mx in (1, -1):
        shell(b, 'right_arm' if mx > 0 else 'left_arm', -5.0 * mx, 0.0, r, r, prof, -PI, PI, mat, nt=24,
              ridge=(0.0, 1.0), noise=0.02, seed=90 + mx, n=2.0, closed=True, edge_wave=0.0)


def body(b, sleeves='camo', pants='camo', gloves='rubber', boots=True, knee=True, elbow=False, joint=True):
    if joint: shoulder(b, sleeves)
    b.box('body', (-4.2, 12.0, -2.3), (4.2, 24.0, 2.3), 1.2, 'camo', soft=True)                       # куртка
    b.box('body', (-4.6, 11.4, -2.8), (4.6, 12.8, 2.8), 0.4, 'leather')                                # ремень
    b.box('body', (-0.8, 11.6, -2.98), (0.8, 12.6, -2.75), 0.1, 'steel')
    b.box('right_arm', (-8.0, 13.6, -2.0), (-4.0, 24.0, 2.0), 1.0, sleeves, mirror=True, soft=True)
    b.box('right_arm', (-8.0, 10.9, -2.05), (-4.0, 13.0, 2.05), 0.8, gloves, mirror=True, soft=True)   # перчатка
    b.box('right_arm', (-8.12, 12.5, -2.15), (-3.88, 13.15, 2.15), 0.25, 'strap', mirror=True)
    if elbow:
        b.box('right_arm', (-8.4, 16.4, -1.6), (-7.6, 18.6, 1.6), 0.4, 'plate', mirror=True, soft=True)
    b.box('right_leg', (-4.1, 2.4 if boots else 3.4, -2.15), (0.1, 12.2, 2.15), 1.0, pants, mirror=True, soft=True)
    b.box('right_leg', (-4.55, 7.6, -1.6), (-3.9, 10.6, 1.6), 0.3, 'strap', mirror=True, soft=True)   # набедренный карман
    if knee:
        b.box('right_leg', (-3.85, 5.0, -2.95), (-0.15, 7.7, -1.9), 0.6, 'plate', mirror=True, soft=True)
        b.box('right_leg', (-3.4, 5.6, -3.05), (-0.6, 7.1, -2.85), 0.15, 'metal2', mirror=True)
    if boots:
        lowboots(b, pants)

def lowboots(b, pants='camo'):
    """Берцы по щиколотку: невысокое голенище, носок вперёд, подошва с каблуком, шнуровка спереди,
    штанины с напуском поверх голенища (без колец-«браслетов»)."""
    b.box('right_leg', (-4.25, 2.3, -2.3), (0.25, 3.4, 2.3), 0.5, pants, mirror=True, soft=True)          # напуск штанин
    b.box('right_leg', (-4.15, 0.45, -2.3), (0.15, 2.8, 2.25), 0.6, 'boot', mirror=True, soft=True)       # голенище
    b.box('right_leg', (-3.95, 0.45, -3.35), (-0.05, 1.75, -1.4), 0.6, 'boot', mirror=True, soft=True)    # носок
    b.box('right_leg', (-3.75, 0.55, -3.42), (-0.25, 1.25, -2.7), 0.35, 'leather', mirror=True, soft=True)  # усиленный мысок
    b.box('right_leg', (-4.25, 0.0, -3.5), (0.25, 0.5, 2.4), 0.18, 'rubber', mirror=True)                 # подошва
    b.box('right_leg', (-4.2, 0.0, 1.0), (0.2, 0.75, 2.45), 0.15, 'rubber', mirror=True)                  # каблук
    b.box('right_leg', (-2.65, 1.0, -2.42), (-1.35, 2.85, -2.28), 0.1, 'leather', mirror=True)            # язычок
    for y in (1.25, 1.75, 2.25, 2.7):                                                                     # шнуровка
        b.box('right_leg', (-2.9, y - 0.07, -2.47), (-1.1, y + 0.07, -2.4), 0.02, 'dark', mirror=True)
        for x in (-2.95, -1.05):
            b.box('right_leg', (x - 0.1, y - 0.1, -2.46), (x + 0.1, y + 0.1, -2.38), 0.02, 'steel', mirror=True)


def carrier(b, mat='fabric', pouches=4, admin=True, heavy=False, light=True):
    """Плитник: передняя и задняя плиты, камербанд, лямки, подсумки под магазины."""
    b.box('body', (-4.4, 14.4, -3.25), (4.4, 22.4, -2.1), 0.7, mat, soft=True)
    b.box('body', (-4.4, 14.4, 2.1), (4.4, 22.4, 3.25), 0.7, mat, soft=True)
    b.box('body', (-4.65, 12.8, -2.85), (4.65, 16.2, 2.85), 0.6, mat, soft=True)
    b.box('body', (-4.0, 22.0, -2.85), (-2.4, 24.2, 2.85), 0.3, 'strap', mirror=True)
    w = 8.0 / max(pouches, 1)
    for i in range(pouches):
        x0 = -4.0 + i * w
        b.box('body', (x0 + 0.12, 15.0, -4.2), (x0 + w - 0.12, 19.0, -3.15), 0.35, 'leather' if i % 3 else 'strap', soft=True)
        b.box('body', (x0 + 0.08, 18.5, -4.32), (x0 + w - 0.08, 19.4, -3.1), 0.2, 'strap')
        b.box('body', (x0 + w / 2 - 0.25, 17.7, -4.38), (x0 + w / 2 + 0.25, 18.6, -4.22), 0.05, 'steel')
    if admin:
        b.box('body', (-3.6, 19.7, -3.85), (3.6, 21.5, -3.1), 0.3, 'strap')
        b.box('body', (-3.0, 20.1, -3.95), (-1.2, 21.1, -3.8), 0.1, 'metal2')
        if light: b.box('body', (2.6, 20.4, -3.95), (3.0, 20.8, -3.82), 0.05, 'glow', emit=True)
    b.box('body', (-4.85, 14.0, -1.6), (-4.4, 17.0, 1.6), 0.2, 'strap', mirror=True)
    if heavy:                                                                                           # наплечники, воротник, пах
        b.box('right_arm', (-8.6, 20.4, -2.5), (-3.9, 24.6, 2.5), 0.9, 'plate', mirror=True, soft=True)
        b.box('right_arm', (-8.7, 21.0, -1.2), (-8.45, 23.6, 1.2), 0.1, 'metal2', mirror=True)
        b.box('body', (-3.6, 22.6, -3.3), (3.6, 24.9, 3.3), 0.9, 'plate', soft=True)
        b.box('body', (-2.2, 9.0, -3.25), (2.2, 12.6, -2.6), 0.5, 'plate', soft=True)


def balaclava(b, eyes=True):
    b.box('head', (-3.95, 24.0, -3.95), (3.95, 31.9, 3.95), 1.4, 'knit', soft=True)
    if eyes:
        b.box('head', (-3.0, 27.6, -4.05), (3.0, 29.1, -3.9), 0.4, 'dark', soft=True)                  # прорезь
        for x in (-1.6, 1.6):
            b.box('head', (x - 0.9, 28.0, -4.1), (x + 0.9, 28.7, -4.0), 0.2, 'skin', soft=True)


def gasmask(b, Z=0.5, side_filter=True):
    """Противогаз как у «Разведчика»: окуляры в латунных обоймах, клапанная коробка, фильтр на щеке."""
    b.box('head', (-3.7, 24.3, -4.3 + Z), (3.7, 30.6, -3.3), 1.1, 'rubber', soft=True)
    b.box('head', (-3.2, 24.7, -4.5 + Z), (3.2, 30.0, -3.6), 0.9, 'rubber', soft=True)
    b.box('head', (-1.9, 23.7, -4.45 + Z), (1.9, 25.0, -3.4), 0.5, 'rubber', soft=True)
    b.box('head', (-0.4, 27.0, -4.72 + Z), (0.4, 28.9, -4.35 + Z), 0.3, 'rubber', soft=True)
    for sx in (-1, 1):
        cx, cy = sx * 1.75, 28.55
        rot = (0, sx * 10, sx * -9); pv = (cx, cy, -4.6 + Z)
        b.box('head', (cx - 1.3, cy - 1.0, -4.95 + Z), (cx + 1.3, cy + 1.0, -4.3 + Z), 0.3, 'brass', rot=rot, pivot=pv)
        b.box('head', (cx - 0.98, cy - 0.7, -5.0 + Z), (cx + 0.98, cy + 0.7, -4.85 + Z), 0.08, 'lens', rot=rot, pivot=pv)
        b.box('head', (cx - 0.95, cy - 0.67, -5.04 + Z), (cx + 0.95, cy + 0.67, -4.98 + Z), 0.05, 'glass', emit='glass', rot=rot, pivot=pv)
    pv = (0, 25.9, -4.6 + Z)
    b.box('head', (-1.0, 24.9, -5.0 + Z), (1.0, 26.9, -4.3 + Z), 0.35, 'metal2', rot=(12, 0, 0), pivot=pv)
    b.box('head', (-0.62, 25.25, -5.35 + Z), (0.62, 26.55, -4.9 + Z), 0.25, 'steel', rot=(12, 0, 0), pivot=pv)
    if side_filter:
        f0, f1 = np.array((-2.7, 25.72, -4.25 + Z)), np.array((-3.35, 25.42, -4.95 + Z))
        b.cyl('head', (-2.3, 25.9, -4.0 + Z), (-2.75, 25.7, -4.35 + Z), 0.7, 'metal2', seg=12)
        b.cyl('head', f0, f1, 1.0, 'filter', seg=16, bevel=0.15)
        for t in (0.3, 0.65):
            b.cyl('head', f0 + (f1 - f0) * t, f0 + (f1 - f0) * (t + 0.07), 1.05, 'metal2', seg=16)
        b.cyl('head', f1 - (f1 - f0) * 0.03, f1 + (f1 - f0) * 0.08, 0.42, 'dark', seg=10)
        pv = (2.35, 25.8, -4.45 + Z)
        b.box('head', (1.7, 25.1, -4.85 + Z), (3.0, 26.5, -4.1 + Z), 0.3, 'dark', rot=(0, -25, 0), pivot=pv)
    for y0 in (29.4, 25.8):
        b.box('head', (-4.05, y0, -3.4), (-3.75, y0 + 0.5, 1.6), 0.08, 'rubber', mirror=True)


def helmet(b, mat='helmet', low=28.0, brow=29.6, cover=False):
    """Каска: скруглённый купол, ниже сзади и по бокам, козырёк над бровями."""
    shell(b, 'head', 0, 0.15, 4.1, 4.25, [(33.7, 0.02, 0.0), (33.55, 0.45, 0.1), (33.05, 0.8, 0.25), (32.1, 0.98, 0.38),
                                         (30.6, 1.02, 0.45), (low, 1.04, 0.5)],
          -PI * 0.70, PI * 0.70, mat, nt=40, ridge=(0.0, 1.0), noise=0.03, seed=3, n=2.8, edge_wave=0.0)
    shell(b, 'head', 0, 0.15, 4.1, 4.25, [(33.7, 0.02, 0.0), (33.55, 0.45, 0.1), (33.05, 0.8, 0.25), (32.1, 0.98, 0.38),
                                         (30.6, 1.02, 0.45), (brow, 1.03, 0.48)],
          PI * 0.69, PI * 1.31, mat, nt=20, ridge=(0.0, 1.0), noise=0.03, seed=4, n=2.8, edge_wave=0.0)
    b.box('head', (-3.6, brow - 0.15, -4.85), (3.6, brow + 0.3, -3.9), 0.15, 'metal2', soft=True)    # кант над бровями
    for sx in (-1, 1):                                                                                  # подбородочный ремень
        b.box('head', (sx * 4.05 - 0.15, 24.6, -1.2), (sx * 4.05 + 0.15, low + 0.2, -0.4), 0.05, 'strap')
    b.box('head', (-0.9, 31.6, -4.55), (0.9, 32.6, -4.05), 0.15, 'metal2', soft=True)                  # площадка крепления
    if cover:
        for i, y in enumerate([32.4, 31.2, 30.0]):
            sband(b, 'head', 0, 0.15, 4.1, 4.25, y, 0.9, 0.42, 0.15, -PI * 0.66, PI * 0.66, 'white', nt=32, seed=7 + i, n=2.8, wav=0.05)


def visor(b, up=False, mat='glass', frame='plate'):
    """Бронестекло/забрало спереди каски (поднятое — над бровями)."""
    if up:
        b.box('head', (-3.7, 30.3, -5.0), (3.7, 31.6, -4.3), 0.3, frame, soft=True)
        b.box('head', (-3.5, 30.5, -5.05), (3.5, 31.4, -4.95), 0.1, 'lens')
    else:
        shell(b, 'head', 0, 0.15, 4.1, 4.25, [(29.7, 1.06, 0.55), (27.0, 1.06, 0.6), (25.4, 1.0, 0.55)],
              PI * 0.70, PI * 1.30, 'lens', nt=18, ridge=(0.0, 1.0), noise=0.0, seed=5, n=2.8, edge_wave=0.0)
        b.box('head', (-3.7, 29.4, -4.95), (3.7, 30.0, -4.2), 0.2, frame, soft=True)


def headset(b):
    for sx in (-1, 1):
        b.cyl('head', (sx * 3.9, 27.6, -0.4), (sx * 4.65, 27.6, -0.4), 1.25, 'dark', seg=14, bevel=0.2)
        b.cyl('head', (sx * 4.6, 27.6, -0.4), (sx * 4.75, 27.6, -0.4), 0.6, 'metal2', seg=10)
    b.tube('head', [(-3.9, 28.6, -0.4), (-3.9, 31.0, -0.4)], 0.18, 'dark', seg=6)


def nvg(b):
    b.box('head', (-0.8, 30.9, -5.0), (0.8, 32.3, -4.2), 0.2, 'metal2', soft=True)
    for x in (-0.95, 0.95):
        b.cyl('head', (x, 30.2, -4.7), (x, 30.2, -6.2), 0.62, 'dark', seg=12, bevel=0.1)
        b.cyl('head', (x, 30.2, -6.15), (x, 30.2, -6.3), 0.48, 'glow', seg=10, emit=True)


def goggles(b, y=30.6):
    b.box('head', (-4.15, y - 0.35, -3.9), (4.15, y + 0.35, 2.0), 0.15, 'strap', soft=True)
    for x in (-1.6, 1.6):
        b.box('head', (x - 1.2, y - 0.7, -4.95), (x + 1.2, y + 0.7, -4.2), 0.35, 'rubber', soft=True)
        b.box('head', (x - 0.95, y - 0.5, -5.0), (x + 0.95, y + 0.5, -4.9), 0.1, 'glass', emit='glass')


def radio(b, back=False, antenna=6.0):
    z = 3.25 if back else -4.0
    if back:
        b.box('body', (-3.4, 13.0, 3.2), (3.4, 22.6, 5.4), 0.5, 'metal2', soft=True)
        b.box('body', (-2.8, 19.4, 5.35), (2.8, 21.8, 5.5), 0.1, 'dark')
        for i, x in enumerate((-2.0, -0.8, 0.4)):
            b.cyl('body', (x, 20.6, 5.45), (x, 20.6, 5.75), 0.32, 'steel', seg=8)
        b.box('body', (1.4, 20.3, 5.45), (1.8, 20.7, 5.6), 0.05, 'glow', emit=True)
        b.tube('body', [(2.6, 22.5, 4.6), (2.75, 22.5 + antenna, 4.75)], 0.1, 'dark', seg=5)
        b.box('body', (-3.2, 13.6, 5.35), (3.2, 15.4, 5.55), 0.1, 'strap')
    else:
        b.box('body', (2.2, 18.8, -4.45), (3.7, 21.9, -3.4), 0.25, 'metal2', soft=True)
        b.tube('body', [(3.3, 21.9, -3.9), (3.45, 21.9 + antenna, -3.9)], 0.09, 'dark', seg=5)


def gp5(b):
    """ГП-5: серый резиновый шлем-маска на всю голову, круглые очковые узлы в обоймах, клапанная коробка,
    оливковая фильтрующая коробка навинчена спереди внизу и смотрит вниз-вперёд."""
    shell(b, 'head', 0, 0.0, 4.15, 4.2, [(33.2, 0.02, 0.0), (33.1, 0.5, 0.1), (32.6, 0.85, 0.2), (31.6, 1.0, 0.25), (25.0, 1.0, 0.25),
                                        (24.0, 0.96, 0.2)], -PI, PI, 'gp5', nt=44, ridge=(0.05, 1.3), noise=0.05, seed=71, n=3.2,
          closed=True, edge_wave=0.0)
    b.box('head', (-3.6, 24.3, -4.65), (3.6, 30.0, -3.9), 0.9, 'gp5', soft=True)                      # лицевая часть
    for sx in (-1, 1):                                                                                 # очковые узлы
        x = sx * 1.75
        b.cyl('head', (x, 28.3, -4.4), (x, 28.3, -5.0), 1.3, 'gp5', seg=16, bevel=0.2)
        b.cyl('head', (x, 28.3, -4.95), (x, 28.3, -5.2), 1.12, 'metal2', seg=16)
        b.cyl('head', (x, 28.3, -5.15), (x, 28.3, -5.22), 0.9, 'lens', seg=16)
        b.cyl('head', (x, 28.3, -5.2), (x, 28.3, -5.25), 0.88, 'glass', seg=16, emit='glass')
    b.cyl('head', (0, 25.7, -4.5), (0, 25.6, -5.4), 1.05, 'metal2', seg=16, bevel=0.15)              # клапанная коробка
    for t in (0.35, 0.7):
        b.cyl('head', (0, 25.7 - 0.1 * t, -4.5 - 0.9 * t), (0, 25.7 - 0.1 * t, -4.55 - 0.9 * t), 1.1, 'dark', seg=16)
    f0, f1 = np.array((0, 25.1, -5.3)), np.array((0, 22.9, -6.4))                                       # фильтр вниз-вперёд
    b.cyl('head', f0, f1, 1.55, 'filter', seg=18, bevel=0.2)
    for t in (0.25, 0.55, 0.8):
        b.cyl('head', f0 + (f1 - f0) * t, f0 + (f1 - f0) * (t + 0.05), 1.6, 'metal2', seg=18)
    b.cyl('head', f1 - (f1 - f0) * 0.02, f1 + (f1 - f0) * 0.06, 0.6, 'dark', seg=12)
    for sx in (-1, 1):                                                                                 # швы-рёбра шлем-маски
        b.box('head', (sx * 4.3 - 0.12, 24.4, -1.5), (sx * 4.3 + 0.12, 32.0, -0.9), 0.06, 'gp5')


def m40(b):
    """М40: чёрная лицевая маска с крупными наклонными стёклами, переговорное устройство спереди,
    фильтр сбоку на левой щеке, трубка для питья, оголовье из трёх ремней."""
    b.box('head', (-3.75, 24.2, -3.8), (3.75, 30.8, -2.9), 1.0, 'rubber', soft=True)
    b.box('head', (-3.2, 24.6, -4.05), (3.2, 30.2, -3.5), 1.0, 'rubber', soft=True)
    for sx in (-1, 1):                                                                                 # стёкла-«капли»
        cx, cy = sx * 1.7, 28.2
        rot = (0, sx * 16, sx * 14); pv = (cx, cy, -4)
        b.box('head', (cx - 1.35, cy - 1.25, -4.4), (cx + 1.35, cy + 1.25, -3.8), 0.6, 'rubber', rot=rot, pivot=pv, soft=True)
        b.box('head', (cx - 1.1, cy - 1.0, -4.45), (cx + 1.1, cy + 1.0, -4.35), 0.45, 'lens', rot=rot, pivot=pv, soft=True)
        b.box('head', (cx - 1.05, cy - 0.95, -4.49), (cx + 1.05, cy + 0.95, -4.44), 0.42, 'glass', emit='glass', rot=rot, pivot=pv, soft=True)
    b.cyl('head', (0, 25.6, -3.95), (0, 25.6, -4.75), 0.95, 'rubber', seg=16, bevel=0.15)            # переговорное устройство
    b.cyl('head', (0, 25.6, -4.7), (0, 25.6, -4.95), 0.72, 'steel', seg=14)
    for yy in (25.35, 25.6, 25.85):
        b.box('head', (-0.5, yy - 0.05, -5), (0.5, yy + 0.05, -4.9), 0.02, 'dark')
    f0, f1 = np.array((2.7, 25.8, -3.4)), np.array((3.9, 25.3, -4.4))                                  # фильтр на левой щеке
    b.cyl('head', (2.3, 25.9, -3.3), f0, 0.75, 'rubber', seg=12)
    b.cyl('head', f0, f1, 1.35, 'filter', seg=18, bevel=0.2)
    for t in (0.3, 0.65):
        b.cyl('head', f0 + (f1 - f0) * t, f0 + (f1 - f0) * (t + 0.06), 1.4, 'dark', seg=18)
    b.cyl('head', f1, f1 + (f1 - f0) * 0.06, 0.55, 'steel', seg=12)
    b.tube('head', bez((-1.2, 24.9, -4.1), (-2.4, 24.4, -4.1), (-3.4, 24.6, -3.2), (-3.8, 25.4, -2.6)), 0.12, 'rubber', seg=5)  # трубка
    for y0 in (30.2, 27.8, 25.4):                                                                       # оголовье
        b.box('head', (-4.05, y0, -2.9), (-3.8, y0 + 0.45, 2.6), 0.08, 'rubber', mirror=True)
        b.box('head', (-4.1, y0 - 0.05, -2.9), (-3.85, y0 + 0.5, -2.3), 0.05, 'steel', mirror=True)


def heavy_mask(b):
    """Тяжёлая бронемаска на шлем: стальной щиток с узкой смотровой прорезью, за ней — очки,
    решётка дыхания и болты крепления (вместо светящегося визора)."""
    b.box('head', (-3.9, 24.4, -5.05), (3.9, 30.0, -4.2), 0.9, 'plate', soft=True)
    b.box('head', (-3.2, 27.7, -5.12), (3.2, 28.9, -4.9), 0.35, 'dark', soft=True)                     # прорезь
    for x in (-1.55, 1.55):                                                                             # очки за прорезью
        b.box('head', (x - 1.25, 27.8, -5.14), (x + 1.25, 28.8, -5.06), 0.2, 'glass', emit='glass')
    for i in range(4):                                                                                  # решётка дыхания
        b.box('head', (-1.5, 25.0 + i * 0.5, -5.15), (1.5, 25.25 + i * 0.5, -5.0), 0.04, 'dark')
    for sx in (-1, 1):
        for y in (25.0, 29.4):
            b.cyl('head', (sx * 3.35, y, -5.0), (sx * 3.35, y, -5.18), 0.22, 'steel', seg=8)
        b.box('head', (sx * 4.0 - 0.2, 28.8, -4.4), (sx * 4.0 + 0.2, 30.4, -2.8), 0.1, 'metal2')          # петли крепления


def backpack(b, kind='pack'):
    """Ранец на спине. kind='pack' — вещмешок с клапаном и подсумками; 'radio' — рация в чехле; 'power' — силовой блок экзоскелета."""
    if kind in ('pack', 'radio'):
        b.box('body', (-3.6, 12.6, 3.2), (3.6, 22.4, 5.6), 0.8, 'fabric', soft=True)                  # корпус
        b.box('body', (-3.7, 19.4, 3.1), (3.7, 22.8, 5.9), 0.7, 'fabric', soft=True)                  # клапан
        for x in (-2.3, 2.3):
            b.box('body', (x - 0.3, 17.0, 5.75), (x + 0.3, 21.0, 5.95), 0.05, 'strap')              # стяжки клапана
            b.box('body', (x - 0.4, 17.4, 5.85), (x + 0.4, 18.0, 6.0), 0.05, 'steel')
        for sx in (-1, 1):                                                                              # боковые подсумки
            b.box('body', (sx * 3.6 - (0.0 if sx > 0 else 1.2), 13.2, 3.6), (sx * 3.6 + (1.2 if sx > 0 else 0.0), 17.6, 5.2), 0.4, 'strap', soft=True)
        for y in (13.6, 15.0, 16.4):                                                                     # стропы MOLLE
            b.box('body', (-3.0, y, 5.55), (3.0, y + 0.35, 5.7), 0.03, 'strap')
        b.box('body', (-3.4, 22.6, 3.6), (3.4, 23.8, 5.0), 0.6, 'cloak' if False else 'strap', soft=True)  # скатка
        b.cyl('body', (-3.6, 23.2, 4.3), (3.6, 23.2, 4.3), 0.75, 'leather', seg=12)
        if kind == 'radio':
            b.box('body', (-2.9, 22.4, 3.8), (2.9, 24.0, 5.2), 0.3, 'metal2', soft=True)               # блок рации над клапаном
            for i, x in enumerate((-2.0, -0.9, 0.2)):
                b.cyl('body', (x, 24.0, 4.5), (x, 24.35, 4.5), 0.32, 'steel', seg=8)
            b.box('body', (1.0, 23.4, 5.15), (2.4, 23.8, 5.25), 0.05, 'glow', emit=True)
            b.cyl('body', (2.4, 24.0, 4.2), (2.4, 24.6, 4.2), 0.3, 'dark', seg=8)                      # основание антенны
            b.tube('body', [(2.4, 24.5, 4.2), (2.55, 32.0, 4.4)], 0.08, 'dark', seg=5)
            b.tube('body', bez((-2.6, 23.0, 3.6), (-3.8, 24.4, 1.0), (-3.6, 23.6, -2.0), (-3.0, 20.6, -3.4)), 0.1, 'rubber', seg=5)
            b.box('body', (-3.6, 19.0, -3.9), (-2.4, 21.4, -3.2), 0.3, 'dark', soft=True)               # тангента на лямке
    else:
        b.box('body', (-3.5, 13.2, 3.1), (3.5, 22.8, 5.0), 0.6, 'metal2', soft=True)                   # корпус силового блока
        b.box('body', (-3.7, 21.6, 3.0), (3.7, 23.2, 5.3), 0.5, 'plate', soft=True)
        for i in range(7):                                                                              # радиатор
            x = -2.7 + i * 0.9
            b.box('body', (x - 0.12, 14.2, 4.95), (x + 0.12, 20.8, 5.55), 0.03, 'metal')
        for sx in (-1, 1):                                                                              # аккумуляторы
            b.cyl('body', (sx * 3.9, 13.6, 4.0), (sx * 3.9, 20.6, 4.0), 0.75, 'dark', seg=12, bevel=0.15)
            for y in (15.0, 18.6):
                b.cyl('body', (sx * 3.9, y, 4.0), (sx * 3.9, y + 0.3, 4.0), 0.82, 'strap', seg=12)
        b.box('body', (-2.2, 21.9, 5.25), (2.2, 22.9, 5.4), 0.05, 'dark')                               # панель состояния
        for x, c in ((-1.4, 'glow'), (-0.6, 'glow'), (0.2, 'metal2')):
            b.box('body', (x - 0.2, 22.2, 5.38), (x + 0.2, 22.6, 5.45), 0.03, c, emit=(c == 'glow'))
        b.tube('body', [(-2.0, 23.2, 4.2), (-2.0, 24.0, 4.2), (2.0, 24.0, 4.2), (2.0, 23.2, 4.2)], 0.18, 'steel', seg=6)  # ручка
        for sx in (-1, 1):                                                                              # кабели к поясу
            b.tube('body', bez((sx * 2.8, 13.3, 3.8), (sx * 3.6, 12.2, 3.4), (sx * 4.4, 12.4, 2.2), (sx * 4.6, 13.2, 1.0)), 0.2, 'hose', seg=6)


# ---------------------------------------------------------------- снаряжение для разнообразия
def boonie(b, mat='camo'):
    """Панама: мягкая тулья, лента, широкие поля чуть вниз."""
    shell(b, 'head', 0, 0.1, 4.15, 4.2, [(33.5, 0.02, 0.0), (33.4, 0.6, 0.12), (33.05, 0.95, 0.28), (32.3, 1.0, 0.38), (30.7, 1.0, 0.45)],
          -PI, PI, mat, nt=40, ridge=(0.05, 1.1), noise=0.06, seed=81, n=2.6, closed=True, edge_wave=0.0)
    shell(b, 'head', 0, 0.1, 4.15, 4.2, [(31.6, 1.0, 0.48), (30.95, 1.0, 0.48)], -PI, PI, 'strap', nt=40, ridge=(0.0, 1.0),
          noise=0.0, seed=82, n=2.6, closed=True, edge_wave=0.0)
    shell(b, 'head', 0, 0.1, 4.15, 4.2, [(30.9, 1.0, 0.45), (30.55, 1.2, 0.45), (30.0, 1.42, 0.45)], -PI, PI, mat, nt=44,
          ridge=(0.0, 1.0), noise=0.08, seed=83, n=2.6, closed=True, edge_wave=0.12)


def beanie(b, mat='knit'):
    """Вязаная шапка с отворотом поверх балаклавы."""
    shell(b, 'head', 0, 0.1, 4.05, 4.1, [(33.4, 0.02, 0.0), (33.3, 0.6, 0.1), (32.9, 0.95, 0.24), (31.8, 1.0, 0.3), (29.9, 1.0, 0.32)],
          -PI, PI, mat, nt=36, ridge=(0.06, 0.45), noise=0.04, seed=84, n=2.8, closed=True, edge_wave=0.0)
    shell(b, 'head', 0, 0.1, 4.05, 4.1, [(31.2, 1.0, 0.45), (29.7, 1.0, 0.45)], -PI, PI, mat, nt=36, ridge=(0.08, 0.4),
          noise=0.03, seed=85, n=2.8, closed=True, edge_wave=0.0)


def shlemofon(b, mat='fabric'):
    """Шлемофон: мягкий шлем с тремя продольными валиками, наушники в клапанах, ларингофон на шее."""
    shell(b, 'head', 0, 0.1, 4.05, 4.15, [(33.3, 0.02, 0.0), (33.2, 0.55, 0.1), (32.8, 0.92, 0.24), (31.6, 1.0, 0.32), (29.4, 1.0, 0.34)],
          -PI * 0.72, PI * 0.72, mat, nt=36, ridge=(0.04, 1.0), noise=0.04, seed=86, n=2.8, edge_wave=0.0)
    shell(b, 'head', 0, 0.1, 4.05, 4.15, [(33.3, 0.02, 0.0), (33.2, 0.55, 0.1), (32.8, 0.92, 0.24), (31.6, 1.0, 0.32), (24.6, 1.0, 0.34)],
          PI * 0.71, PI * 1.29, mat, nt=16, ridge=(0.04, 1.0), noise=0.04, seed=87, n=2.8, edge_wave=0.0)
    for x in (-1.7, 0.0, 1.7):                                                                          # валики
        b.tube('head', bez((x, 30.6, -4.55), (x * 1.05, 33.9, -3.4), (x * 1.05, 34.2, 1.6), (x, 31.6, 4.6)), 0.48, mat, seg=8)
    b.tube('head', bez((-3.3, 30.4, -4.3), (-1.2, 30.9, -4.75), (1.2, 30.9, -4.75), (3.3, 30.4, -4.3)), 0.42, 'leather', seg=8)
    for sx in (-1, 1):                                                                                  # клапаны с наушниками
        b.box('head', (sx * 4.2 - 0.45, 24.4, -2.6), (sx * 4.2 + 0.45, 30.0, 1.6), 0.4, mat, soft=True)
        b.cyl('head', (sx * 4.4, 27.4, -0.5), (sx * 4.95, 27.4, -0.5), 1.25, 'leather', seg=14, bevel=0.2)
        b.cyl('head', (sx * 4.9, 27.4, -0.5), (sx * 5.05, 27.4, -0.5), 0.55, 'metal2', seg=10)
    b.box('head', (-1.8, 24.2, -4.15), (1.8, 24.8, -3.9), 0.2, 'strap')                                # подбородочный ремень
    b.tube('head', [(-4.6, 26.4, -0.5), (-4.4, 24.6, -1.4)], 0.14, 'dark', seg=5)                       # провод к фишке
    b.box('head', (-4.8, 23.6, -1.9), (-3.9, 24.7, -0.9), 0.2, 'dark', soft=True)


def respirator(b, mat='rubber'):
    """Полумаска-респиратор: нос и рот, два сменных фильтра по бокам, оголовье."""
    b.box('head', (-2.4, 24.3, -4.75), (2.4, 27.7, -3.85), 0.9, mat, soft=True)
    b.box('head', (-0.75, 24.7, -5.05), (0.75, 25.9, -4.6), 0.3, 'metal2', soft=True)                  # клапан выдоха
    for sx in (-1, 1):
        f0, f1 = np.array((sx * 2.1, 25.6, -4.45)), np.array((sx * 3.0, 25.3, -5.2))
        b.cyl('head', f0, f1, 0.95, 'filter', seg=16, bevel=0.15)
        b.cyl('head', f1, f1 + (f1 - f0) * 0.12, 0.55, 'dark', seg=10)
        b.box('head', (sx * 4.02 - 0.12, 25.4, -3.8), (sx * 4.02 + 0.12, 26.0, 1.8), 0.05, 'strap')


def scarf(b, mat='scarf'):
    """Шемаг: замотан на нижнюю часть лица и шею, складками, узел сзади."""
    shell(b, 'head', 0, 0.0, 4.0, 4.0, [(27.5, 1.0, 0.3), (26.4, 1.03, 0.42), (25.2, 1.04, 0.45), (24.2, 1.06, 0.48)],
          -PI, PI, mat, nt=40, ridge=(0.16, 0.7), noise=0.08, seed=88, n=3.0, closed=True, edge_wave=0.15)
    shell(b, 'body', 0, 0.0, 4.25, 2.6, [(24.9, 0.92, 0.25), (24.0, 1.0, 0.35), (23.2, 1.0, 0.4)], -PI, PI, mat, nt=40,
          ridge=(0.12, 0.6), noise=0.06, seed=89, n=3.0, closed=True, edge_wave=0.25)
    b.box('head', (-0.7, 25.2, 4.3), (0.7, 26.4, 4.9), 0.4, mat, soft=True)                            # узел
    b.tube('head', bez((-0.3, 25.4, 4.7), (-0.6, 24.0, 5.0), (-0.4, 22.6, 4.6), (-0.8, 21.8, 4.2)), 0.32, mat, seg=6)


def glasses(b, y=28.35):
    """Баллистические очки: тонкая оправа, тёмные стёкла, дужки."""
    b.box('head', (-3.5, y - 0.6, -4.45), (3.5, y + 0.6, -4.05), 0.3, 'dark', soft=True)
    for x in (-1.6, 1.6):
        b.box('head', (x - 1.35, y - 0.48, -4.55), (x + 1.35, y + 0.48, -4.45), 0.2, 'lens', soft=True)
    b.box('head', (-4.15, y + 0.1, -4.1), (-3.95, y + 0.4, 0.6), 0.05, 'dark', mirror=True)


def chest_rig(b, mat='fabric', mags=4, grenades=2):
    """«Лифчик»: нагрудник с высокими магазинными подсумками, гранатные подсумки, лямки крест-накрест на спине."""
    b.box('body', (-4.3, 13.6, -3.05), (4.3, 20.6, -2.2), 0.6, mat, soft=True)
    w = 5.6 / mags
    for i in range(mags):
        x0 = -2.8 + i * w
        b.box('body', (x0 + 0.1, 14.4, -3.95), (x0 + w - 0.1, 19.6, -2.95), 0.3, mat, soft=True)
        b.box('body', (x0 + 0.06, 18.9, -4.05), (x0 + w - 0.06, 19.8, -2.9), 0.15, 'strap')
        b.cyl('body', (x0 + w / 2, 19.3, -4.04), (x0 + w / 2, 19.3, -4.14), 0.18, 'steel', seg=8)
    for sx in (-1, 1)[:grenades]:
        b.box('body', (sx * 3.9 - 0.75, 14.2, -3.6), (sx * 3.9 + 0.75, 17.2, -2.6), 0.35, mat, soft=True)
        b.box('body', (sx * 3.9 - 0.8, 16.6, -3.7), (sx * 3.9 + 0.8, 17.4, -2.55), 0.12, 'strap')
    for sx in (-1, 1):                                                                                  # лямки
        b.box('body', (sx * 3.1 - 0.7, 20.4, -2.75), (sx * 3.1 + 0.7, 24.2, -2.25), 0.15, 'strap')
        b.tube('body', [(sx * 3.1, 24.1, -1.5), (sx * 3.1, 24.2, 1.8), (sx * -2.6, 14.6, 2.6)], 0.32, 'strap', seg=6)
    b.box('body', (-4.5, 13.2, 1.8), (4.5, 14.2, 2.7), 0.15, 'strap')


def holster(b):
    """Набедренная кобура на правой ноге."""
    b.box('right_leg', (-4.75, 6.6, -1.6), (-3.95, 10.8, 1.2), 0.35, 'dark', soft=True)
    b.box('right_leg', (-4.82, 9.6, -1.4), (-4.6, 10.6, 0.9), 0.08, 'metal2')
    for y in (7.6, 10.2):
        b.box('right_leg', (-4.25, y, -2.3), (0.25, y + 0.45, 2.3), 0.12, 'strap')


def nvg_pack(b):
    """Батарейный блок-противовес на затылке каски."""
    b.box('head', (-1.6, 29.6, 4.15), (1.6, 31.6, 5.0), 0.35, 'dark', soft=True)
    b.tube('head', bez((1.4, 31.2, 4.5), (3.6, 32.6, 3.0), (3.4, 32.8, -2.8), (0.6, 32.1, -4.5)), 0.1, 'dark', seg=6)


def finish(b):
    return b


# ---------------------------------------------------------------- костюмы
def _wr(b, **kw):
    from suits_zone import wrist                                                                        # стык рукава и перчатки
    wrist(b, **kw)

def army():
    """Срочник: «Флора», каска без чехла, шемаг на лице, «лифчик» вместо плитника."""
    b = Builder(pal(camo=CAMO_FLORA, camo_kind='flora', helmet='#545b45'))
    balaclava(b); scarf(b); helmet(b, low=28.4); body(b, knee=False); _wr(b); chest_rig(b); return b

def armygas():
    b = Builder(pal(camo=CAMO_FLORA, camo_kind='flora', helmet='#545b45'))
    gp5(b); helmet(b, low=28.8); body(b); _wr(b); chest_rig(b, mags=3); return b

def milpatrol():
    """Патруль: «Берёзка», панама, респиратор, лёгкий плитник, рация на груди."""
    b = Builder(pal(camo=CAMO_BERE, camo_kind='berezka', knit='#3b3e33'))
    balaclava(b); boonie(b); respirator(b); body(b, elbow=True); _wr(b); carrier(b, pouches=3, light=False); radio(b); return b

def milnight():
    """Ночной патруль: тёмная форма, каска с ПНВ и батарейным блоком, нагрудник."""
    b = Builder(pal(camo=CAMO_DARK, helmet='#495043', glow='#6fd46a', fabric='#30342b'))
    balaclava(b); helmet(b); nvg(b); nvg_pack(b); body(b, elbow=True); _wr(b)
    chest_rig(b, mat='fabric', mags=3, grenades=1); holster(b); return b

def milsignal():
    """Связист: шлемофон вместо каски, рация в вещмешке."""
    b = Builder(pal(camo=CAMO_EMR, fabric='#3a3d31'))
    balaclava(b); shlemofon(b)
    b.tube('head', bez((-4.6, 27.0, -0.9), (-4.6, 25.6, -2.6), (-3.4, 25.0, -4.1), (-1.6, 25.1, -4.3)), 0.1, 'dark', seg=5)  # микрофон
    body(b); _wr(b); chest_rig(b, mags=2, grenades=0); backpack(b, 'radio'); return b

def milstorm():
    """Штурмовик: каска в чехле, очки и респиратор, тяжёлый плитник, пиксельная «цифра»."""
    b = Builder(pal(camo=CAMO_DIGI, camo_kind='digital', helmet='#4a5042', plate='#454b3d', white='#5a5c48'))
    balaclava(b); helmet(b, low=27.8, cover=True); glasses(b); respirator(b)
    body(b, elbow=True); _wr(b); carrier(b, heavy=True, pouches=3); holster(b); return b

def spetsnaz():
    """Спецназ: всё чёрное, вязаная шапка с очками на лбу, гарнитура, кобура на бедре."""
    b = Builder(pal(camo=CAMO_BLACK, helmet='#2c3036', fabric='#25282d', strap='#1f2226', plate='#2a2e33', leather='#2b2a28',
                    metal='#33373c', metal2='#282b30', knit='#1c1e22', rubber='#202226'))
    balaclava(b); beanie(b); goggles(b, y=31.2); headset(b); body(b, elbow=True); _wr(b); carrier(b, mat='fabric', light=False)
    holster(b); return b

def berill():
    b = Builder(pal(camo=CAMO_DIGI, camo_kind='digital', helmet='#55604a')); balaclava(b); helmet(b, low=27.8); visor(b, up=True)
    body(b, elbow=True); _wr(b); carrier(b, heavy=True); return b

def hvymil():
    b = Builder(pal(camo=CAMO_EMR, plate='#46503c', helmet='#46503c')); balaclava(b, eyes=False)
    helmet(b, low=26.4, brow=30.2); visor(b)
    body(b, elbow=True); _wr(b); carrier(b, heavy=True, mat='plate')
    for bone, x0, x1 in (('right_arm', -8.5, -3.5),):
        b.box(bone, (x0, 13.2, -2.45), (x1, 16.6, 2.45), 0.6, 'plate', mirror=True, soft=True)      # наручи
    b.box('right_leg', (-4.4, 8.4, -2.55), (0.4, 11.8, 2.55), 0.6, 'plate', mirror=True, soft=True)  # набедренники
    return b

def milsapper():
    b = Builder(pal(camo=CAMO_TAN, helmet='#5e5a46', plate='#5b5843', fabric='#5a5642', strap='#4a4637'))
    balaclava(b, eyes=False); helmet(b, low=26.8); visor(b, frame='plate')
    body(b, elbow=True); _wr(b); carrier(b, heavy=True, mat='plate', pouches=2)
    b.box('body', (-3.8, 22.4, -3.5), (3.8, 25.2, 3.5), 1.0, 'plate', soft=True)                       # высокий ворот
    for sx in (-1, 1):                                                                                  # сигнальная лента
        b.box('right_arm' if sx < 0 else 'left_arm', (-8.75 if sx < 0 else 3.75, 22.4, -2.6), (-3.75 if sx < 0 else 8.75, 23.1, 2.6), 0.1, 'tape')
    b.box('body', (-4.8, 13.1, -2.95), (4.8, 13.8, 2.95), 0.1, 'tape')
    return b

def milchem():
    b = Builder(pal(camo=CAMO_TAN, rubber='#3e3d32', fabric='#5a5642', shag='#5f5d47', shag2='#55533f', shag3='#4a4937'))
    m40(b)
    # прорезиненный капюшон химзащиты
    shell(b, 'head', 0, 0.2, 4.2, 4.2, [(33.9, 0.02, 0.0), (33.8, 0.45, 0.1), (33.3, 0.85, 0.22), (32.2, 1.0, 0.3), (24.2, 1.03, 0.4)],
          -PI * 0.80, PI * 0.80, 'rubber', nt=40, ridge=(0.06, 2.0), noise=0.06, seed=31, n=3.0, edge_wave=0.0)
    shell(b, 'head', 0, 0.2, 4.2, 4.2, [(33.9, 0.02, 0.0), (33.8, 0.45, 0.1), (33.3, 0.85, 0.22), (32.2, 1.0, 0.3), (31.0, 1.0, 0.32)],
          PI * 0.79, PI * 1.21, 'rubber', nt=12, ridge=(0.06, 2.0), noise=0.06, seed=32, n=3.0, edge_wave=0.0)
    body(b, gloves='rubber', knee=False); _wr(b, glove='rubber')
    b.box('body', (-4.4, 14.6, -3.0), (4.4, 22.4, -2.1), 0.7, 'fabric', soft=True)                     # нагрудник
    b.box('body', (0.8, 16.0, -3.6), (3.6, 19.4, -2.9), 0.35, 'hazard', soft=True)                     # дозиметр-прибор
    b.box('body', (1.3, 18.2, -3.7), (3.1, 19.0, -3.55), 0.05, 'dark')
    b.box('body', (-3.6, 15.6, -3.5), (-0.6, 19.6, -2.9), 0.35, 'strap', soft=True)
    b.box('body', (2.4, 9.6, -2.9), (4.6, 12.8, 0.6), 0.45, 'strap', soft=True)                        # сумка противогаза
    b.box('right_leg', (-4.45, 0.0, -3.2), (0.45, 6.0, 2.55), 0.9, 'rubber', mirror=True, soft=True)  # бахилы
    return b

def milmedic():
    b = Builder(pal(camo=CAMO_EMR))
    # кепи (лицо — со скина)
    shell(b, 'head', 0, 0.2, 4.3, 4.35, [(33.1, 0.02, 0.0), (33.0, 0.6, 0.15), (32.7, 0.95, 0.3), (31.6, 1.0, 0.35), (30.6, 1.0, 0.38)],
          -PI, PI, 'camo', nt=36, ridge=(0.0, 1.0), noise=0.04, seed=41, n=3.2, closed=True, edge_wave=0.0)
    b.box('head', (-3.6, 30.75, -6.6), (3.6, 31.05, -3.8), 0.15, 'camo', soft=True)                   # козырёк
    body(b, knee=False); _wr(b)
    for sx, bone in ((-1, 'right_arm'), (1, 'left_arm')):                                             # повязки с красным крестом
        x0, x1 = (-8.15, -3.85) if sx < 0 else (3.85, 8.15)
        b.box(bone, (x0, 19.8, -2.15), (x1, 22.0, 2.15), 0.2, 'armband', soft=True)
    b.tube('body', [(3.9, 24.0, -2.5), (0.0, 19.0, -2.55), (-3.6, 13.0, -2.55)], 0.22, 'strap', seg=6)  # ремень сумки
    b.tube('body', [(3.9, 24.0, 2.5), (0.0, 19.0, 2.55), (-3.6, 13.0, 2.55)], 0.22, 'strap', seg=6)
    b.box('body', (-5.0, 9.4, -2.6), (-3.6, 13.0, 1.6), 0.45, 'fabric', soft=True)                    # санитарная сумка
    b.box('body', (-5.08, 10.4, -1.3), (-4.95, 12.0, 0.3), 0.05, 'armband')
    b.box('body', (-3.6, 14.8, -2.85), (3.6, 21.5, -2.3), 0.4, 'fabric', soft=True)                   # разгрузка
    for x0 in (-3.2, -0.9, 1.4):
        b.box('body', (x0, 15.4, -3.35), (x0 + 1.9, 18.2, -2.75), 0.3, 'strap', soft=True)
    return b

def milofficer():
    b = Builder(pal(camo=['#4f5338', '#4a4e35', '#55593d', '#43472f'], wool='#4f5338'))
    # фуражка: тулья, околыш, козырёк, кокарда (лицо — со скина)
    shell(b, 'head', 0, 0.1, 4.6, 4.7, [(33.6, 0.02, 0.0), (33.55, 0.7, 0.0), (33.3, 1.0, 0.1), (32.6, 0.95, 0.0), (31.3, 0.88, 0.0)],
          -PI, PI, 'wool', nt=40, ridge=(0.0, 1.0), noise=0.03, seed=51, n=2.4, closed=True, edge_wave=0.0)
    shell(b, 'head', 0, 0.1, 4.45, 4.5, [(31.5, 1.0, 0.1), (30.3, 1.0, 0.1)], -PI, PI, 'red', nt=36, ridge=(0.0, 1.0), noise=0.0,
          seed=52, n=2.6, closed=True, edge_wave=0.0)
    b.box('head', (-3.5, 30.1, -6.4), (3.5, 30.45, -3.9), 0.15, 'rubber', soft=True)                  # козырёк
    b.cyl('head', (0, 31.0, -4.0), (0, 31.0, -4.35), 0.45, 'brass', seg=10)                            # кокарда
    # шинель: длинная куртка, двубортная застёжка, ремень с пряжкой, погоны
    b.box('body', (-4.35, 11.0, -2.45), (4.35, 24.0, 2.45), 1.2, 'wool', soft=True)
    b.box('body', (-4.6, 22.3, -2.9), (4.6, 24.7, 2.9), 0.9, 'wool', soft=True)                       # воротник
    for x in (-1.6, 1.6):
        for y in (14.0, 16.6, 19.2, 21.6):
            b.cyl('body', (x, y, -2.45), (x, y, -2.7), 0.32, 'brass', seg=8)
    b.box('body', (-4.6, 11.6, -2.85), (4.6, 12.9, 2.85), 0.35, 'leather')
    b.box('body', (-0.9, 11.7, -3.0), (0.9, 12.8, -2.8), 0.1, 'brass')
    b.box('body', (2.6, 9.2, -2.7), (4.2, 12.0, -1.4), 0.4, 'leather', soft=True)                     # кобура
    shoulder(b, 'wool')
    b.box('right_arm', (-8.0, 13.6, -2.0), (-4.0, 24.0, 2.0), 1.0, 'wool', mirror=True, soft=True)
    b.box('right_arm', (-8.1, 13.4, -2.1), (-3.9, 14.6, 2.1), 0.3, 'wool', mirror=True, soft=True)    # обшлаг
    b.box('right_arm', (-7.6, 23.9, -1.4), (-4.4, 24.35, 1.4), 0.15, 'leather', mirror=True)          # погон
    b.box('right_arm', (-8.0, 10.9, -2.05), (-4.0, 13.4, 2.05), 0.8, 'leather', mirror=True, soft=True)
    # полы шинели на ногах (движутся с ногами), сапоги
    b.box('right_leg', (-4.35, 4.6, -2.45), (0.35, 12.2, 2.45), 1.0, 'wool', mirror=True, soft=True)
    b.box('right_leg', (-4.1, 0.0, -2.9), (0.1, 5.0, 2.2), 0.9, 'rubber', mirror=True, soft=True)
    b.box('right_leg', (-4.2, 0.0, -3.0), (0.2, 0.6, 2.3), 0.2, 'dark', mirror=True)
    return b

def milwinter():
    snow = dict(shag='#c4c6c0', shag2='#b0b3ad', shag3='#9da19b', cloak='#babdb7')
    b = Builder(pal(camo=CAMO_SNOW, helmet='#b9bbb5', fabric='#a9aca6', strap='#8f938c', knit='#d4d5d0', boot='#4a4339', **snow))
    balaclava(b); goggles(b, y=30.9)
    # зимний маскхалат: цельный капюшон и накидка на плечи (без листвы)
    shell(b, 'head', 0, 0.2, 4.35, 4.3, [(34.0, 0.02, 0.0), (33.9, 0.45, 0.1), (33.5, 0.75, 0.2), (32.8, 0.92, 0.28), (31.9, 1.0, 0.32), (30.6, 1.0, 0.35)],
          -PI, PI, 'cloak', nt=44, ridge=(0.12, 1.8), seed=61, closed=True, edge_wave=0.0, n=3.0)
    shell(b, 'head', 0, 0.2, 4.35, 4.3, [(31.2, 1.0, 0.35), (28.0, 1.0, 0.38), (25.9, 0.99, 0.4), (24.6, 0.98, 0.42)],
          -PI * 0.80, PI * 0.80, 'cloak', nt=40, ridge=(0.14, 1.8), seed=62, edge_wave=0.15, n=3.0)
    closer(b, 'head', 0, 0.2, 4.35 * 0.98, 4.3 * 0.98, 0.85, 3.95, 3.95, 24.75, -PI * 0.8, PI * 0.8, cz_in=0.0, n=3.0)
    shell(b, 'body', 0, 0.2, 4.55, 2.75, [(25.0, 0.55, 0.15), (24.75, 0.85, 0.25), (24.3, 1.0, 0.3), (23.2, 1.0, 0.38), (20.8, 1.02, 0.45)],
          -PI, PI, 'cloak', nt=48, ridge=(0.12, 1.8), seed=63, closed=True, edge_wave=0.3)
    closer(b, 'body', 0, 0.2, 4.55 * 1.02, 2.75 * 1.02, 0.85, 4.25, 2.35, 20.9, -PI, PI, nt=48, cz_in=0.0)
    for mx in (1, -1):
        bone = 'right_arm' if mx > 0 else 'left_arm'
        shell(b, bone, -6.0 * mx, 0, 2.05, 2.05, [(24.45, 0.3, 0.1), (24.25, 0.75, 0.2), (23.8, 1.0, 0.26), (20.6, 1.03, 0.36)],
              -PI, PI, 'cloak', nt=28, ridge=(0.1, 1.8), seed=64 + mx, closed=True, edge_wave=0.25)
        closer(b, bone, -6.0 * mx, 0, 2.05 * 1.03, 2.05 * 1.03, 0.75, 2.0, 2.0, 20.7, -PI, PI, nt=28)
    body(b, gloves='knit', joint=False); _wr(b, glove='knit'); shoulder(b, 'cloak'); carrier(b, mat='fabric', pouches=3, light=False)
    return b

def sxmil():
    from suits_lp import servo, strut
    b = Builder(pal(camo=CAMO_EMR, plate='#4a5440', helmet='#4a5440', glow='#79c46b'))
    balaclava(b, eyes=False); helmet(b, low=26.2, brow=30.4); heavy_mask(b)
    body(b, elbow=True); _wr(b); carrier(b, heavy=True, mat='plate', light=False)
    backpack(b, 'power')
    b.box('right_arm', (-8.5, 13.2, -2.45), (-3.5, 16.6, 2.45), 0.6, 'plate', mirror=True, soft=True)
    b.box('right_leg', (-4.4, 8.4, -2.55), (0.4, 11.8, 2.55), 0.6, 'plate', mirror=True, soft=True)
    for bone, c in (('right_leg', (-4.1, 6.4, 0.0)), ('right_arm', (-8.05, 17.4, 0.0))):
        b.cyl(bone, c, (c[0] - 0.4, c[1], c[2]), 0.85, 'servo', seg=14, mirror=True)
        b.cyl(bone, (c[0] - 0.38, c[1], c[2]), (c[0] - 0.5, c[1], c[2]), 0.38, 'steel', seg=10, mirror=True)
    b.box('right_leg', (-4.45, 0.8, -0.45), (-4.1, 5.6, 0.45), 0.1, 'metal2', mirror=True)
    b.box('right_leg', (-4.45, 7.2, -0.45), (-4.1, 11.6, 0.45), 0.1, 'metal2', mirror=True)
    return b


SUITS = dict(army=army, armygas=armygas, milpatrol=milpatrol, milnight=milnight, milsignal=milsignal, milstorm=milstorm,
             spetsnaz=spetsnaz, berill=berill, hvymil=hvymil, milsapper=milsapper, milchem=milchem, milmedic=milmedic,
             milofficer=milofficer, milwinter=milwinter, sxmil=sxmil)
