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
            tape='#a8661e', wool='#4e5238', skin='#b08a6c', hazard='#b8902c',
            shag='#6b6a47', shag2='#5c5d3e', shag3='#4c4f35', cloak='#626243')

CAMO_EMR = ['#4b5139', '#39402d', '#5b5c44', '#2c3127']        # «цифра» тёмно-зелёная, приглушённая
CAMO_DARK = ['#3a4032', '#2c3127', '#474b3b', '#22251e']
CAMO_TAN = ['#6c664f', '#55513f', '#7d765c', '#433f31']
CAMO_SNOW = ['#b4b6b0', '#979b95', '#cbccc6', '#7c807a']
CAMO_BLACK = ['#262a2f', '#1e2126', '#30343a', '#17191d']


def pal(**kw):
    p = dict(BASE); p.update(kw); return p


# ---------------------------------------------------------------- общие части
def body(b, sleeves='camo', pants='camo', gloves='rubber', boots=True, knee=True, elbow=False):
    b.box('body', (-4.2, 12.0, -2.3), (4.2, 24.0, 2.3), 1.2, 'camo', soft=True)                       # куртка
    b.box('body', (-4.6, 11.4, -2.8), (4.6, 12.8, 2.8), 0.4, 'leather')                                # ремень
    b.box('body', (-0.8, 11.6, -2.98), (0.8, 12.6, -2.75), 0.1, 'steel')
    b.box('right_arm', (-8.0, 13.6, -2.0), (-4.0, 24.0, 2.0), 1.0, sleeves, mirror=True, soft=True)
    b.box('right_arm', (-8.0, 10.9, -2.05), (-4.0, 13.0, 2.05), 0.8, gloves, mirror=True, soft=True)   # перчатка
    b.box('right_arm', (-8.12, 12.5, -2.15), (-3.88, 13.15, 2.15), 0.25, 'strap', mirror=True)
    if elbow:
        b.box('right_arm', (-8.4, 16.4, -1.6), (-7.6, 18.6, 1.6), 0.4, 'plate', mirror=True, soft=True)
    b.box('right_leg', (-4.1, 3.4, -2.15), (0.1, 12.2, 2.15), 1.0, pants, mirror=True, soft=True)
    b.box('right_leg', (-4.55, 7.6, -1.6), (-3.9, 10.6, 1.6), 0.3, 'strap', mirror=True, soft=True)   # набедренный карман
    if knee:
        b.box('right_leg', (-3.85, 5.0, -2.95), (-0.15, 7.7, -1.9), 0.6, 'plate', mirror=True, soft=True)
        b.box('right_leg', (-3.4, 5.6, -3.05), (-0.6, 7.1, -2.85), 0.15, 'metal2', mirror=True)
    if boots:
        b.box('right_leg', (-4.35, 0.0, -3.1), (0.35, 4.3, 2.45), 0.9, 'boot', mirror=True, soft=True)
        b.box('right_leg', (-4.45, 0.0, -3.2), (0.45, 0.65, 2.55), 0.22, 'rubber', mirror=True)
        for y in (1.4, 2.6, 3.7):
            b.box('right_leg', (-4.42, y, -3.18), (0.42, y + 0.42, 2.52), 0.1, 'leather', mirror=True)
            b.box('right_leg', (-2.8, y, -3.26), (-2.2, y + 0.42, -3.14), 0.04, 'steel', mirror=True)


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


def finish(b):
    return b


# ---------------------------------------------------------------- костюмы
def army():
    b = Builder(pal(camo=CAMO_EMR)); balaclava(b); helmet(b); body(b); carrier(b); return b

def armygas():
    b = Builder(pal(camo=CAMO_EMR)); balaclava(b, eyes=False); gasmask(b); helmet(b, low=28.6); body(b); carrier(b); return b

def milpatrol():
    b = Builder(pal(camo=CAMO_EMR)); balaclava(b); helmet(b); headset(b); body(b, elbow=True); carrier(b); radio(b); return b

def milnight():
    b = Builder(pal(camo=CAMO_DARK, helmet='#495043', glow='#6fd46a')); balaclava(b); helmet(b); nvg(b); body(b, elbow=True)
    carrier(b, mat='strap', light=False); return b

def milsignal():
    b = Builder(pal(camo=CAMO_EMR)); balaclava(b); helmet(b); headset(b)
    b.tube('head', bez((-4.3, 26.8, -0.6), (-4.4, 25.6, -2.4), (-3.4, 25.0, -4.0), (-1.6, 25.1, -4.25)), 0.1, 'dark', seg=5)  # микрофон
    body(b); carrier(b, pouches=3); radio(b, back=True, antenna=8.0); return b

def milstorm():
    b = Builder(pal(camo=CAMO_DARK, helmet='#4a5042', plate='#454b3d')); balaclava(b, eyes=False); helmet(b, low=27.4); visor(b)
    body(b, elbow=True); carrier(b, heavy=True); return b

def spetsnaz():
    b = Builder(pal(camo=CAMO_BLACK, helmet='#2c3036', fabric='#25282d', strap='#1f2226', plate='#2a2e33', leather='#2b2a28',
                    metal='#33373c', metal2='#282b30', knit='#1c1e22'))
    balaclava(b); helmet(b); goggles(b); headset(b); body(b, elbow=True); carrier(b, mat='fabric'); return b

def berill():
    b = Builder(pal(camo=CAMO_EMR, helmet='#55604a')); balaclava(b); helmet(b, low=27.8); visor(b, up=True)
    body(b, elbow=True); carrier(b, heavy=True); return b

def hvymil():
    b = Builder(pal(camo=CAMO_EMR, plate='#46503c', helmet='#46503c')); balaclava(b, eyes=False)
    helmet(b, low=26.4, brow=30.2); visor(b)
    body(b, elbow=True); carrier(b, heavy=True, mat='plate')
    for bone, x0, x1 in (('right_arm', -8.5, -3.5),):
        b.box(bone, (x0, 13.2, -2.45), (x1, 16.6, 2.45), 0.6, 'plate', mirror=True, soft=True)      # наручи
    b.box('right_leg', (-4.4, 8.4, -2.55), (0.4, 11.8, 2.55), 0.6, 'plate', mirror=True, soft=True)  # набедренники
    return b

def milsapper():
    b = Builder(pal(camo=CAMO_TAN, helmet='#5e5a46', plate='#5b5843', fabric='#5a5642', strap='#4a4637'))
    balaclava(b, eyes=False); helmet(b, low=26.8); visor(b, frame='plate')
    body(b, elbow=True); carrier(b, heavy=True, mat='plate', pouches=2)
    b.box('body', (-3.8, 22.4, -3.5), (3.8, 25.2, 3.5), 1.0, 'plate', soft=True)                       # высокий ворот
    for sx in (-1, 1):                                                                                  # сигнальная лента
        b.box('right_arm' if sx < 0 else 'left_arm', (-8.75 if sx < 0 else 3.75, 22.4, -2.6), (-3.75 if sx < 0 else 8.75, 23.1, 2.6), 0.1, 'tape')
    b.box('body', (-4.8, 13.1, -2.95), (4.8, 13.8, 2.95), 0.1, 'tape')
    return b

def milchem():
    b = Builder(pal(camo=CAMO_TAN, rubber='#3e3d32', fabric='#5a5642', shag='#5f5d47', shag2='#55533f', shag3='#4a4937'))
    gasmask(b, side_filter=False)
    # прорезиненный капюшон химзащиты
    shell(b, 'head', 0, 0.2, 4.2, 4.2, [(33.9, 0.02, 0.0), (33.8, 0.45, 0.1), (33.3, 0.85, 0.22), (32.2, 1.0, 0.3), (24.2, 1.03, 0.4)],
          -PI * 0.80, PI * 0.80, 'rubber', nt=40, ridge=(0.06, 2.0), noise=0.06, seed=31, n=3.0, edge_wave=0.0)
    shell(b, 'head', 0, 0.2, 4.2, 4.2, [(33.9, 0.02, 0.0), (33.8, 0.45, 0.1), (33.3, 0.85, 0.22), (32.2, 1.0, 0.3), (31.0, 1.0, 0.32)],
          PI * 0.79, PI * 1.21, 'rubber', nt=12, ridge=(0.06, 2.0), noise=0.06, seed=32, n=3.0, edge_wave=0.0)
    b.box('head', (-0.62, 25.25, -5.6), (0.62, 26.55, -4.9), 0.25, 'steel')
    b.tube('head', bez((0.0, 25.4, -5.2), (0.4, 23.6, -5.4), (1.8, 22.6, -4.4), (2.6, 22.2, -3.6)), 0.26, 'hose', seg=6)
    body(b, gloves='rubber', knee=False)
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
    shell(b, 'head', 0, 0.2, 4.0, 4.1, [(32.9, 0.02, 0.0), (32.8, 0.6, 0.15), (32.5, 0.95, 0.3), (31.6, 1.0, 0.35), (30.8, 1.0, 0.38)],
          -PI, PI, 'camo', nt=36, ridge=(0.0, 1.0), noise=0.04, seed=41, n=3.2, closed=True, edge_wave=0.0)
    b.box('head', (-3.6, 30.75, -6.6), (3.6, 31.05, -3.8), 0.15, 'camo', soft=True)                   # козырёк
    body(b, knee=False)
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
    shell(b, 'head', 0, 0.1, 4.0, 4.1, [(31.5, 1.0, 0.1), (30.3, 1.0, 0.1)], -PI, PI, 'red', nt=36, ridge=(0.0, 1.0), noise=0.0,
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
    body(b, gloves='knit'); carrier(b, mat='fabric', pouches=3, light=False)
    return b

def sxmil():
    from suits_lp import servo, strut
    b = Builder(pal(camo=CAMO_EMR, plate='#4a5440', helmet='#4a5440', glow='#d7841f'))
    balaclava(b, eyes=False); helmet(b, low=26.2, brow=30.4)
    b.box('head', (-3.4, 27.8, -4.95), (3.4, 29.0, -4.2), 0.3, 'dark', soft=True)                      # смотровая щель
    b.box('head', (-3.0, 28.1, -5.0), (3.0, 28.7, -4.9), 0.1, 'glow', emit=True)
    body(b, elbow=True); carrier(b, heavy=True, mat='plate', light=False)
    b.box('body', (-3.6, 13.4, 3.1), (3.6, 22.8, 5.0), 0.6, 'metal2', soft=True)                       # силовой блок
    for y in (16.0, 17.4, 18.8):
        b.box('body', (-0.5, y, 4.95), (0.5, y + 0.8, 5.1), 0.05, 'glow', emit=True)
    for x in (-2.4, 2.4):
        b.tube('body', [(x, 22.7, 4.2), (x, 28.5, 4.3)], 0.1, 'dark', seg=5)                          # антенны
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
