"""Костюмы группировок для мода stalmil (бывшие stalsuits) в стиле обновлённого «Военного разведчика».
Каждый костюм — запись в SPEC: палитра + список деталей. Сборка: python3 suits_mil4.py <папка> (берёт и SUITS отсюда)."""
import numpy as np
from lp import Builder
from suits_scout2 import shell
from suits_mil import (pal, body, carrier, balaclava, helmet, visor, headset, radio, gp5, m40, backpack, goggles,
                       CAMO_EMR, CAMO_DARK, CAMO_TAN, CAMO_BLACK)

PI = np.pi


def solid(c, d=0.07):
    """«Камуфляж» из близких оттенков одного цвета — ткань без рисунка, но не пластик."""
    c = np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float)
    def h(k): return '#%02x%02x%02x' % tuple(np.clip(c * k, 0, 255).astype(int))
    return [h(1.0), h(1 - d), h(1 + d * 0.8), h(1 - d * 1.8)]


# ---------------------------------------------------------------- детали
def hood(b, mat='hood', mask=True):
    """Капюшон комбинезона: плотно по голове, открыт спереди под противогаз."""
    shell(b, 'head', 0, 0.2, 4.22, 4.25, [(33.15, 0.02, 0.0), (33.05, 0.5, 0.08), (32.65, 0.86, 0.16), (31.8, 1.0, 0.22), (24.4, 1.02, 0.3)],
          -PI * 0.78, PI * 0.78, mat, nt=40, ridge=(0.1, 2.0), noise=0.08, seed=71, n=3.0, edge_wave=0.0)
    shell(b, 'head', 0, 0.2, 4.22, 4.25, [(33.15, 0.02, 0.0), (33.05, 0.5, 0.08), (32.65, 0.86, 0.16), (31.8, 1.0, 0.22), (30.8, 1.0, 0.24)],
          PI * 0.77, PI * 1.23, mat, nt=12, ridge=(0.1, 2.0), noise=0.08, seed=72, n=3.0, edge_wave=0.0)
    b.box('body', (-4.3, 23.2, -2.9), (4.3, 24.8, 2.9), 0.9, mat, soft=True)                            # ворот под капюшоном


def coat(b, mat='coat', collar=True, belt=True, hoodie=False):
    """Длинный плащ/куртка: полы на ногах (двигаются с ногами), ворот, пояс."""
    b.box('body', (-4.45, 10.6, -2.55), (4.45, 24.0, 2.55), 1.2, mat, soft=True)
    b.box('right_arm', (-8.1, 13.4, -2.1), (-3.9, 24.0, 2.1), 1.0, mat, mirror=True, soft=True)
    b.box('right_arm', (-8.2, 13.2, -2.2), (-3.8, 14.4, 2.2), 0.3, mat, mirror=True, soft=True)      # обшлаг
    b.box('right_leg', (-4.45, 3.6, -2.55), (0.45, 12.2, 2.55), 1.0, mat, mirror=True, soft=True)    # полы
    if collar and not hoodie:
        b.box('body', (-4.6, 22.4, -2.95), (4.6, 24.9, 2.95), 0.9, mat, soft=True)
    if belt:
        b.box('body', (-4.7, 11.8, -2.95), (4.7, 12.9, 2.95), 0.35, 'leather')
        b.box('body', (-0.8, 11.9, -3.1), (0.8, 12.8, -2.9), 0.1, 'steel')
    for y in (14.2, 16.6, 19.0, 21.4):                                                                # пуговицы
        b.cyl('body', (0.0, y, -2.55), (0.0, y, -2.8), 0.3, 'dark', seg=8)


def wrist(b, cuff=True, sleeve='camo', glove='rubber'):
    """Стык рукава и перчатки без щели: подкладка внутри, перчатка-краги заходит под рукав, сверху манжета на липучке."""
    b.box('right_arm', (-7.8, 12.2, -1.8), (-4.2, 14.6, 1.8), 0.3, glove, mirror=True)                 # подкладка — сквозь стык не видно пустоты
    b.box('right_arm', (-8.06, 12.4, -2.08), (-3.94, 13.9, 2.08), 0.55, glove, mirror=True, soft=True)  # краги перчатки
    if cuff:
        b.box('right_arm', (-8.2, 13.0, -2.2), (-3.8, 14.5, 2.2), 0.5, sleeve, mirror=True, soft=True)   # манжета
        b.box('right_arm', (-8.26, 13.35, -0.7), (-7.95, 14.15, 0.7), 0.12, 'strap', mirror=True)       # липучка снаружи


def stripes(b, mat='white'):
    """Лампасы спортивного костюма."""
    for bone, x0, x1, y0, y1 in (('right_arm', -8.15, -7.85, 13.6, 24.0), ('right_leg', -4.25, -3.95, 3.6, 12.0)):
        b.box(bone, (x0, y0, -0.9), (x1, y1, -0.3), 0.05, mat, mirror=True)
        b.box(bone, (x0, y0, 0.3), (x1, y1, 0.9), 0.05, mat, mirror=True)


def pads(b, mat='plate', shoulder=True, thigh=False):
    if shoulder:
        b.box('right_arm', (-8.65, 20.2, -2.65), (-3.55, 24.5, 2.65), 0.8, mat, mirror=True, soft=True)
        b.box('right_arm', (-8.75, 19.6, -2.5), (-3.9, 20.3, 2.5), 0.3, 'strap', mirror=True, soft=True)
    if thigh:
        b.box('right_leg', (-4.45, 8.2, -2.6), (0.45, 11.8, 2.6), 0.6, mat, mirror=True, soft=True)


def pouches(b):
    """Пояс с подсумками и аптечкой — для лёгких комбинезонов без жилета."""
    for x in (-3.8, -1.2, 1.4):
        b.box('body', (x, 10.6, -3.2), (x + 2.2, 12.8, -2.4), 0.35, 'strap', soft=True)
    b.box('body', (3.0, 10.4, -2.4), (4.8, 13.0, 1.2), 0.4, 'leather', soft=True)


def chestrig(b):
    """Нагрудник-«лифчик» сталкера: подсумки на ремнях поверх комбинезона."""
    b.box('body', (-3.9, 15.2, -2.95), (3.9, 20.2, -2.3), 0.45, 'strap', soft=True)
    for x in (-3.5, -1.2, 1.1):
        b.box('body', (x, 15.6, -3.65), (x + 2.1, 18.8, -2.85), 0.3, 'leather', soft=True)
        b.box('body', (x - 0.05, 18.3, -3.75), (x + 2.15, 19.1, -2.85), 0.15, 'strap')
    for sx in (-1, 1):
        b.box('body', (sx * 3.1 - 0.7, 20.0, -2.85), (sx * 3.1 + 0.7, 24.1, 2.85), 0.2, 'strap')


def dosimeter(b):
    b.box('body', (-3.6, 20.6, -3.25), (-1.8, 22.6, -2.75), 0.2, 'hazard', soft=True)
    b.box('body', (-3.3, 21.8, -3.32), (-2.1, 22.3, -3.24), 0.03, 'dark')


def armband(b, mat='armband'):
    b.box('left_arm', (3.85, 19.8, -2.15), (8.15, 21.6, 2.15), 0.2, mat, soft=True)


def exo(b):
    from suits_lp import servo
    backpack(b, 'power')
    for bone, c in (('right_leg', (-4.1, 6.4, 0.0)), ('right_arm', (-8.05, 17.4, 0.0))):
        b.cyl(bone, c, (c[0] - 0.4, c[1], c[2]), 0.85, 'servo', seg=14, mirror=True)
        b.cyl(bone, (c[0] - 0.38, c[1], c[2]), (c[0] - 0.5, c[1], c[2]), 0.38, 'steel', seg=10, mirror=True)
    b.box('right_leg', (-4.45, 0.8, -0.45), (-4.1, 5.6, 0.45), 0.1, 'metal2', mirror=True)
    b.box('right_leg', (-4.45, 7.2, -0.45), (-4.1, 11.6, 0.45), 0.1, 'metal2', mirror=True)
    b.box('right_arm', (-8.5, 13.2, -2.45), (-3.5, 16.6, 2.45), 0.6, 'plate', mirror=True, soft=True)


def hazmat(b, bubble='glass2'):
    """Костюм ССП: цельный прорезиненный комбинезон, сферический шлем с забралом, баллон на спине."""
    b.box('body', (-4.4, 11.0, -2.5), (4.4, 24.2, 2.5), 1.3, 'suit', soft=True)
    b.box('right_arm', (-8.2, 13.4, -2.2), (-3.8, 24.2, 2.2), 1.1, 'suit', mirror=True, soft=True)
    b.box('right_arm', (-8.25, 10.9, -2.25), (-3.75, 13.6, 2.25), 0.9, 'rubber', mirror=True, soft=True)
    b.box('right_arm', (-7.8, 12.6, -1.8), (-4.2, 14.4, 1.8), 0.3, 'rubber', mirror=True)
    b.box('right_arm', (-8.3, 13.0, -2.3), (-3.7, 14.2, 2.3), 0.45, 'rubber', mirror=True, soft=True)   # гермоманжета
    b.box('right_leg', (-4.25, 3.4, -2.3), (0.25, 12.2, 2.3), 1.1, 'suit', mirror=True, soft=True)
    b.box('right_leg', (-4.35, 0.0, -3.0), (0.35, 4.6, 2.4), 0.9, 'rubber', mirror=True, soft=True)
    b.box('body', (-4.7, 11.8, -2.95), (4.7, 12.8, 2.95), 0.35, 'strap')
    # шлем: купол, лицевое забрало, ворот-кольцо
    shell(b, 'head', 0, 0.0, 4.9, 4.9, [(34.6, 0.02, 0.0), (34.4, 0.5, 0.0), (33.6, 0.82, 0.0), (32.0, 0.98, 0.0), (29.0, 1.0, 0.0),
                                       (26.0, 0.97, 0.0), (24.2, 0.9, 0.0)], -PI * 0.72, PI * 0.72, 'suit', nt=44, ridge=(0.0, 1.0),
          noise=0.0, seed=81, n=2.2, edge_wave=0.0)
    shell(b, 'head', 0, 0.0, 4.9, 4.9, [(34.6, 0.02, 0.0), (34.4, 0.5, 0.0), (33.6, 0.82, 0.0), (32.0, 0.98, 0.0), (31.2, 1.0, 0.0)],
          PI * 0.71, PI * 1.29, 'suit', nt=16, ridge=(0.0, 1.0), noise=0.0, seed=82, n=2.2, edge_wave=0.0)
    shell(b, 'head', 0, 0.0, 4.75, 4.75, [(31.3, 1.0, 0.0), (29.0, 1.03, 0.0), (26.4, 0.99, 0.0), (25.0, 0.93, 0.0)],
          PI * 0.71, PI * 1.29, bubble, nt=16, ridge=(0.0, 1.0), noise=0.0, seed=83, n=2.2, edge_wave=0.0)
    b.box('head', (-4.6, 23.6, -4.6), (4.6, 24.8, 4.6), 1.0, 'metal2', soft=True)                      # ворот-кольцо
    b.box('head', (-4.1, 31.2, -4.95), (4.1, 31.9, -3.5), 0.3, 'metal2', soft=True)                    # рамка забрала
    for sx in (-1, 1):
        b.cyl('head', (sx * 4.7, 29.0, 0.0), (sx * 5.2, 29.0, 0.0), 0.8, 'metal2', seg=12)            # шарниры
        b.cyl('head', (sx * 2.6, 32.3, -3.9), (sx * 2.6, 32.9, -4.3), 0.45, 'glow', seg=10, emit=True)  # фонари
    # баллон и шланг
    b.cyl('body', (0.0, 13.2, 4.4), (0.0, 22.6, 4.4), 1.9, 'tank', seg=18, bevel=0.6)
    b.cyl('body', (0.0, 22.6, 4.4), (0.0, 23.6, 4.4), 0.7, 'metal2', seg=12)
    b.box('body', (-2.4, 15.0, 2.4), (2.4, 16.0, 3.2), 0.2, 'strap'); b.box('body', (-2.4, 20.0, 2.4), (2.4, 21.0, 3.2), 0.2, 'strap')
    b.tube('body', [(0.0, 23.6, 4.4), (-2.6, 24.6, 3.0), (-4.2, 24.4, 0.0), (-3.4, 24.2, -2.6)], 0.32, 'hose', seg=7)
    b.box('body', (0.8, 16.0, -3.2), (3.6, 19.4, -2.5), 0.3, 'metal2', soft=True)                      # прибор на груди
    b.box('body', (1.2, 18.2, -3.3), (3.2, 19.0, -3.18), 0.05, 'glow', emit=True)


# ---------------------------------------------------------------- маски
def mask(b, kind):
    if kind == 'gp5': gp5(b)
    elif kind == 'm40': m40(b)
    elif kind == 'resp':                                                                                # респиратор + очки
        b.box('head', (-2.4, 24.6, -4.6), (2.4, 27.4, -3.6), 0.8, 'rubber', soft=True)
        b.cyl('head', (-1.7, 25.6, -4.4), (-2.7, 25.4, -5.0), 0.85, 'filter', seg=12, bevel=0.1)
        b.cyl('head', (1.7, 25.6, -4.4), (2.7, 25.4, -5.0), 0.85, 'filter', seg=12, bevel=0.1)
        goggles(b, y=29.0)


# ---------------------------------------------------------------- сборка по описанию
def make(p, parts):
    b = Builder(pal(**p))
    balaclava(b, eyes=False)
    coated = any(x.startswith('coat') for x in parts)
    for x in parts:
        k, *a = x.split(':')
        if k == 'gp5' or k == 'm40' or k == 'resp': mask(b, k)
        elif k == 'hood': hood(b)
        elif k == 'helmet': helmet(b, low=float(a[0]) if a else 28.4)
        elif k == 'visor': visor(b, up=bool(a))
        elif k == 'headset': headset(b)
        elif k == 'body':
            body(b, elbow='elbow' in a, knee='noknee' not in a); wrist(b, cuff=not coated)
        elif k == 'coat': coat(b, hoodie='hoodie' in a, belt='nobelt' not in a)
        elif k == 'legs': body(b, knee=False); wrist(b, cuff=False)                                     # штаны/рукава под плащом
        elif k == 'carrier': carrier(b, heavy='heavy' in a, mat='plate' if 'plate' in a else 'fabric', pouches=3 if 'p3' in a else 4, light=False)
        elif k == 'rig': chestrig(b)
        elif k == 'pouches': pouches(b)
        elif k == 'pads': pads(b, thigh='thigh' in a, shoulder='noshoulder' not in a)
        elif k == 'pack': backpack(b, 'pack')
        elif k == 'radio': radio(b)
        elif k == 'dosim': dosimeter(b)
        elif k == 'band': armband(b)
        elif k == 'stripes': stripes(b)
        elif k == 'exo': exo(b)
        elif k == 'hazmat': hazmat(b)
        else: raise ValueError(x)
    return b


LONER = dict(hood='#4b4a3a', strap='#3e382c', leather='#4f4134')
SPEC = {
    # ------------------------------------------------ одиночки
    'loner_1': (dict(camo=solid('#5a5440'), **LONER), ['body', 'hood', 'gp5', 'pouches', 'dosim']),
    'loner_2': (dict(camo=['#a9aca6', '#8f938d', '#c0c2bc', '#767a74'], hood='#9fa29c', fabric='#8c908a', plate='#80847e', strap='#6b6f6a',
                     helmet='#9a9d97'), ['body:elbow', 'hood', 'gp5', 'carrier:heavy', 'pads:thigh']),
    'loner_3': (dict(camo=solid('#4d5238'), **LONER), ['body', 'hood', 'gp5', 'rig', 'dosim']),
    'loner_4': (dict(camo=solid('#5c5a45'), **LONER), ['body', 'hood', 'resp', 'pack']),
    'loner_5': (dict(camo=['#5e6447', '#4b5138', '#6f7454', '#3c412d'], hood='#565b40', fabric='#4e5339'),
                ['body', 'hood', 'm40', 'carrier:p3', 'pads:noshoulder:thigh']),
    'loner_6': (dict(camo=['#4a4d36', '#5a5a40', '#3c3f2c', '#6b6a4c'], hood='#4a4d36', fabric='#45482f'),
                ['body', 'hood', 'gp5', 'rig', 'pack', 'dosim']),
    'loner_7': (dict(camo=solid('#3f4535'), hood='#3f4535', fabric='#3a3f30'), ['body', 'hood', 'm40', 'pouches', 'pack', 'radio']),
    # ------------------------------------------------ бандиты
    'bandit_1': (dict(camo=solid('#3d3a34'), coat='#4a3f32', hood='#3a352e'), ['legs', 'coat', 'hood', 'gp5']),
    'bandit_2': (dict(camo=solid('#2d2e33'), coat='#2a2522', leather='#2a2522'), ['legs', 'coat:nobelt', 'resp']),
    'bandit_3': (dict(camo=solid('#2e3a52', 0.05), white='#c9c9c4'), ['body:noknee', 'stripes', 'gp5']),
    'bandit_4': (dict(camo=solid('#2e2c2a'), coat='#3a2c24', fabric='#38352f', plate='#3e3b35'), ['legs', 'coat:nobelt', 'gp5', 'carrier:p3', 'pads']),
    'bandit_5': (dict(camo=solid('#3b3c33'), coat='#4b4c3f', hood='#4b4c3f'), ['legs', 'coat:hoodie', 'hood', 'm40']),
    'bandit_6': (dict(camo=solid('#24252a'), coat='#1f2024', hood='#1f2024'), ['legs', 'coat:hoodie', 'hood', 'gp5']),
    # ------------------------------------------------ «Долг»
    'duty_1': (dict(camo=['#4f4a3a', '#3b372b', '#5e5846', '#2e2b22'], helmet='#3a3a36', plate='#3c3a36', fabric='#3a3730', armband='#8c2a22'),
               ['body:elbow', 'helmet', 'gp5', 'carrier', 'pads', 'band']),
    'duty_2': (dict(camo=CAMO_BLACK, helmet='#25272b', plate='#2a2c30', fabric='#222428', strap='#1d1f22', armband='#8c2a22'),
               ['body:elbow', 'helmet:27.8', 'gp5', 'carrier:heavy:plate', 'pads:thigh', 'band']),
    'duty_3': (dict(camo=['#3a3833', '#2b2a26', '#4a4740', '#22211e'], helmet='#2f2f2b', plate='#34332e', armband='#8c2a22'),
               ['body:elbow', 'helmet:27.4', 'visor', 'carrier:heavy', 'pack', 'band']),
    'duty_4': (dict(camo=CAMO_DARK, helmet='#3a4032', plate='#3c4234', armband='#8c2a22'), ['body', 'helmet', 'm40', 'carrier', 'band']),
    'heavy_1': (dict(camo=CAMO_DARK, helmet='#3e443a', plate='#454b3f'), ['body:elbow', 'helmet:26.8', 'visor', 'carrier:heavy:plate', 'pads:thigh']),
    # ------------------------------------------------ наёмники
    'merc_1': (dict(camo=['#4d5560', '#3c434c', '#5d6570', '#30363d'], hood='#434a54', fabric='#3a4049'), ['body', 'hood', 'm40', 'carrier:p3']),
    'merc_2': (dict(camo=['#4d5560', '#3c434c', '#5d6570', '#30363d'], helmet='#3a414a', plate='#3d444d', fabric='#363c45'),
               ['body:elbow', 'helmet:27.8', 'm40', 'carrier:heavy', 'pads']),
    'merc_3': (dict(camo=solid('#5a2a26'), hood='#4e2622', fabric='#3a3533'), ['body', 'hood', 'gp5', 'carrier:p3']),
    'merc_4': (dict(camo=CAMO_TAN, helmet='#5a5644', fabric='#545040'), ['body:noknee', 'helmet', 'm40', 'carrier', 'pads:noshoulder:thigh']),
    # ------------------------------------------------ «Монолит»
    'monolith_1': (dict(camo=['#8d8f8a', '#6f726d', '#a3a5a0', '#5a5d58'], helmet='#7a7d78', plate='#7e817c', fabric='#6a6d68', glow='#7ec4e0'),
                   ['body:elbow', 'helmet:27.4', 'visor', 'carrier:heavy:plate', 'pads']),
    # ------------------------------------------------ охрана учёных
    'sci_guard_1': (dict(camo=['#5b6772', '#47525c', '#6c7883', '#3a434c'], helmet='#4e5963', plate='#525d67'),
                    ['body:elbow', 'helmet', 'gp5', 'carrier:heavy', 'pads:noshoulder:thigh']),
    'sci_guard_2': (dict(camo=['#5b6772', '#47525c', '#6c7883', '#3a434c'], helmet='#4e5963', plate='#525d67'),
                    ['body', 'helmet', 'm40', 'carrier', 'pack', 'radio']),
    'sci_guard_3': (dict(camo=['#5b6772', '#47525c', '#6c7883', '#3a434c'], helmet='#4e5963', plate='#566270', glow='#79c4e0'),
                    ['body:elbow', 'helmet:26.4', 'visor', 'carrier:heavy:plate', 'exo']),
    'sci_guard_4': (dict(camo=['#646a58', '#50564a', '#757b67', '#42473b'], helmet='#575d4d', plate='#5a6050'),
                    ['body:elbow', 'helmet:27.8', 'gp5', 'carrier:heavy', 'pads']),
    # ------------------------------------------------ ССП
    'ssp_orange': (dict(camo=solid('#b8642a'), suit='#b8642a', tank='#8a8d86', glass2='#2c3a3c', hose='#2e2f2b'), ['hazmat']),
    'ssp_green': (dict(camo=solid('#6b7a3a'), suit='#6b7a3a', tank='#8a8d86', glass2='#2c3a3c', hose='#2e2f2b'), ['hazmat']),
    'ssp_blue': (dict(camo=solid('#4f7f9a'), suit='#4f7f9a', tank='#8a8d86', glass2='#2c3a3c', hose='#2e2f2b'), ['hazmat']),
    'ssp_grey': (dict(camo=['#6c6f63', '#565a4e', '#7f8275', '#45493e'], suit='#666a5d', tank='#7a7d76', glass2='#2c3a3c', hose='#2e2f2b'), ['hazmat']),
}
CLS = {'loner_1': 'light', 'loner_2': 'heavy', 'loner_3': 'light', 'loner_4': 'light', 'loner_5': 'medium', 'loner_6': 'medium', 'loner_7': 'medium',
       'bandit_1': 'light', 'bandit_2': 'light', 'bandit_3': 'light', 'bandit_4': 'medium', 'bandit_5': 'light', 'bandit_6': 'light',
       'duty_1': 'medium', 'duty_2': 'heavy', 'duty_3': 'heavy', 'duty_4': 'medium', 'heavy_1': 'heavy',
       'merc_1': 'medium', 'merc_2': 'heavy', 'merc_3': 'medium', 'merc_4': 'medium', 'monolith_1': 'heavy',
       'sci_guard_1': 'heavy', 'sci_guard_2': 'heavy', 'sci_guard_3': 'heavy', 'sci_guard_4': 'heavy',
       'ssp_orange': 'hazmat', 'ssp_green': 'hazmat', 'ssp_blue': 'hazmat', 'ssp_grey': 'hazmat'}

SUITS = {k: (lambda k=k: make(*SPEC[k])) for k in SPEC}
