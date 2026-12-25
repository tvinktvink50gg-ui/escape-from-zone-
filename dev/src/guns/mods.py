"""Свой обвес Зоны, кроме прицелов: python3 mods.py <пак> [ид,ид]   (формы — scopekit.py, посадка на пушки — modfit.py)
Рукоятки висят под планкой (y < 0), ЛЦУ и фонари стоят на планке (y > 0, под ней зажим), дульные — от среза ствола вперёд (z < 0, y = 0 — ось)."""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from scopekit import *
import scopekit as K
K.U.MAT.update(beech=K.U.M((36, 66, 106), big=.26, mid=.2, gr=.06, st=.30, ec=(78, 112, 152), es=.5, et=.46, dust=.12, det=.2))
def new(gid): return Scope(gid, 0, 1, 0)
def up(T): T = np.array(T, float); T[..., 1] *= -1; return fix(T)
def m(**k): return {a: (dict(multiplier=b) if not isinstance(b, dict) else b) for a, b in k.items()}
def rec(p, y): return dict(recoil=dict(pitch=dict(multiplier=p), yaw=dict(multiplier=y)))

# ---------- рукоятки ----------
def hang(s, z0, z1, y1=9, mat='dark', bolts=None):
    """зажим вверх: губки держат нижнюю планку"""
    s(up(ex([(-15.5, y1), (15.5, y1), (17, y1 - 1.5), (17, -4.2), (13.2, -7.2), (9.6, -5.4), (11.8, -2.9), (8.6, 0), (-8.6, 0), (-11.8, -2.9), (-9.6, -5.4), (-13.2, -7.2), (-17, -4.2), (-17, y1 - 1.5)], z0, z1, .9)), mat, bone='body')
    for z in (bolts or [(z0 + z1) / 2]): s(nut(4.6, 3.4), 'steel', (17, .6, z), 'x', 'body'); s(socket(4.2, 2.6), 'steel', (-17, .6, z), '-x', 'body')
def vert():
    s = new('grip_vert'); hang(s, -20, 20, bolts=[-11, 11]); R = [(-7, 31, 41, 0, 3.4), (-9, 33, 42, 0, 3.2), (-15, 32, 37, 0, 2.8), (-20, 30, 33.5, .5, 2.6)]
    for i in range(9): y = -22 - i * 6.6; w = 30.5 + i * .16; d = 33 + i * .2; R += [(y, w, d, .5), (y - 3.9, w, d, .5), (y - 4.5, w - 1.8, d - 1.8, .5), (y - 6.0, w - 1.8, d - 1.8, .5)]
    R += [(-83, 32.4, 35.4, .5), (-88, 33.4, 36.6, .5), (-90, 31, 34, .5)]; s(loft(R, 2.5, 40), 'poly', bone='body'); s(loft([(-89.5, 27, 30, .5), (-94, 27, 30, .5), (-95.4, 24, 27, .5)], 2.5, 36), 'rubber', bone='body'); s(screw(5, 1.4), 'steel', (0, -95.2, .5), '-y', 'body')
    return s, 'Вертикальная рукоятка', 'Удобный хват: ствол меньше уводит вверх и в стороны.', 'grip', dict(weight=.2, **rec(.8, .82), aim_inaccuracy=dict(multiplier=.92), ads=dict(addend=.02)), dict(sort=1)
def stub():
    s = new('grip_stub'); hang(s, -16, 16, 8, bolts=[0]); s(loft([(-6, 30, 33, 0, 3.4), (-8, 32, 35, 0, 3.2), (-13, 30, 31, 0, 2.7), (-19, 28, 28.5, 0, 2.4), (-38, 28.6, 29, 0, 2.4), (-44, 31.5, 32, 0, 2.4), (-48, 33, 33.5, 0, 2.4), (-51, 32, 32.6, 0, 2.4), (-52.4, 28.5, 29, 0, 2.4)], n=40), 'dark', bone='body')
    for i in range(18): a = i * 20; s(spin(box(-1.0, 1.0, 13.2, 15.1, -9.5, 9.5, .4, .5), a) @ AX['y'].T, 'rubber', (0, -28.5, 0), bone='body')
    s(cyl(9, 0, 1.6, .5, 32), 'steel', (0, -52.0, 0), '-y', 'body'); s(socket(4, 2.6), 'steel', (0, -52.4, 0), '-y', 'body'); return s, 'Короткая рукоятка', 'Лёгкая, не цепляется за снаряжение. Держит чуть хуже длинной.', 'grip', dict(weight=.12, **rec(.86, .88), ads=dict(addend=-.01)), dict(sort=2)
def angle():
    s = new('grip_angle'); hang(s, -50, 42, 7, 'poly', bolts=[-38, 28]); P = [(-54, -5), (-50, -9), (-30, -12), (0, -21), (22, -34), (30, -36), (38, -31), (44, -18), (46, -6)]
    s(side(P, -14, 14, 3.2), 'poly', bone='body'); s(side([(-44, -8), (-28, -11), (2, -20), (22, -31.5), (30, -33), (36, -28), (41, -16), (42, -8)], -15.6, 15.6, 1.6), 'poly', bone='body')
    for i in range(7): t = i / 6; z, y = -26 + 44 * t, -13.8 - 17.0 * t ** 1.25; s(side([(z - 1.7, y + 2), (z + 1.3, y + 1.4), (z + 1.2, y - 1.6), (z - 1.4, y - .9)], -10.5, 10.5, .5), 'rubber', bone='body')
    for x in (-1, 1): s(side([(4, -11), (30, -11), (30, -24), (24, -25)], x * 15.9 - .7, x * 15.9 + .7, .5), 'rubber', bone='body')
    return s, 'Наклонная рукоятка', 'Рука ложится вдоль цевья. Быстро вскидывать, меньше бросает вбок.', 'grip', dict(weight=.14, **rec(.88, .74), ads=dict(addend=-.02)), dict(sort=3)
def rk():
    s = new('grip_rk'); hang(s, -19, 19, 9, 'steel', bolts=[-10, 10]); R = [(-7, 30, 40, 0, 3.2), (-10, 32, 41, 0, 3), (-16, 30, 34, 1, 2.6)]
    for i in range(3): y = -22 - i * 19; R += [(y, 28, 30, 2.4), (y - 4, 27.4, 27.6, 3.4), (y - 10, 27.6, 27.8, 3.4), (y - 15, 29, 32, 1.6), (y - 17, 29.4, 33, 1.2)]
    R += [(-82, 30.5, 36, 1.5), (-90, 33, 40, 2), (-96, 33.6, 41, 2.2), (-98, 31, 38, 2.2)]; s(loft(R, 2.3, 44), 'plum', bone='body')
    for x in (-1, 1):
        for k in range(5): s(box(-.7, .7, -9, 9, 0, 1.5, .4, .3), 'plum', (x * 13.0, -47 + 0, 4 + (k - 2) * 3.1), 'x' if x > 0 else '-x', 'body')
    s(cyl(8, 0, 2, .6, 32), 'steel', (0, -97.4, 2.2), '-y', 'body'); s(screw(5, 1.4), 'steel', (0, -99.2, 2.2), '-y', 'body'); return s, 'Анатомическая рукоятка', 'Выемки под пальцы, сливовый пластик. Тяжелее, зато держит лучше всех.', 'grip', dict(weight=.28, **rec(.74, .8), aim_inaccuracy=dict(multiplier=.9), ads=dict(addend=.04)), dict(sort=4)
def wood():
    s = new('grip_wood'); hang(s, -17, 17, 10, 'steel', bolts=[0]); s(loft([(-9, 32, 36, 0, 3), (-12, 33, 37, 0, 2.6), (-20, 30, 32, 0, 2.2), (-34, 28, 29, -.6, 2.1), (-52, 30, 31.5, -1.4, 2.1), (-68, 33, 35, -1.8, 2.1), (-78, 33.6, 35.6, -1.8, 2.1), (-84, 31.5, 33.4, -1.8, 2.1), (-87, 26, 28, -1.8, 2.1)], n=44), 'beech', bone='body')
    s(cyl(9, 0, 1.6, .5, 32), 'steel', (0, -86.6, -1.8), '-y', 'body'); s(screw(6, 1.6), 'steel', (0, -88, -1.8), '-y', 'body'); return s, 'Деревянная рукоятка', 'Выточена вручную из бука. Простая и крепкая.', 'grip', dict(weight=.24, **rec(.82, .84), ads=dict(addend=.02)), dict(sort=5)
def stop():
    s = new('grip_stop'); hang(s, -26, 22, 6, bolts=[-14, 10]); s(side([(-28, -4), (-27, -14), (-20, -25), (-13, -27), (-9, -22), (-4, -12), (6, -8.4), (22, -7), (24, -4)], -11, 11, 2.2), 'dark', bone='body')
    for z in (6, 12, 18): s(box(-8, 8, -9.6, -7.2, z - 1.2, z + 1.2, .5, .4), 'dark', bone='body')
    for x in (-1, 1): s(cyl(4.2, 0, 1.2, .4, 24), 'steel', (x * 10.6, -14, -18.4), 'x' if x > 0 else '-x', 'body')
    return s, 'Упор для руки', 'Маленький упор под цевьём. Почти ничего не весит.', 'grip', dict(weight=.06, **rec(.95, .86), ads=dict(addend=-.03)), dict(sort=6)
def bipod():
    s = new('bipod'); hang(s, -18, 18, 9, 'dark', bolts=[-10, 10]); s(box(-13, 13, -20, -8, -14, 14, 1.4, 2.4), 'dark', bone='body'); s(cyl(7.4, -19, 19, .9, 32), 'steel', (0, -15, -6), 'x', 'body')
    def leg(x, bone):
        M = lambda T: T
        s(cyl(6.2, -9, 10, .9, 28), 'dark', (x, -15, -6), 'z', bone); s(lathe([(-118, 0), (-118, 5.4), (-117, 6.0), (-10, 6.0), (-9, 5.4), (-9, 0)], 28), 'dark', (x, -15, 0), bone=bone); s(ring(7.4, 5.4, -122, -110, .8, 30, 15, .5), 'steel', (x, -15, 0), bone=bone); s(cyl(4.2, -168, -118, .5, 24), 'bright', (x, -15, 0), bone=bone)
        for i in range(5): s(ring(4.9, 3.9, -160 + i * 9, -158 + i * 9, .3, 24), 'steel', (x, -15, 0), bone=bone)
        s(lathe([(-184, 0), (-184, 5), (-182, 7), (-174, 7.4), (-169, 6), (-167, 4.6), (-167, 0)], 28), 'rubber', (x, -15, 0), bone=bone)
    for x in (-1, 1): leg(x * 11.5, 'folded')
    Q = {k: s.P[k] for k in list(s.P) if k[0] == 'folded'}                 # те же ноги, поставленные: вниз и в стороны
    for (b, mt), t in Q.items():
        for T in t:
            c = T.reshape(-1, 3); sx = 1 if c[:, 0].mean() > 0 else -1; V = (T - [sx * 11.5, -15, -6]) * [1, 1, .68]; V = np.stack([V[..., 0], V[..., 2], -V[..., 1]], -1); a = np.radians(24) * sx; V = np.stack([V[..., 0] * np.cos(a) - V[..., 1] * np.sin(a), V[..., 0] * np.sin(a) + V[..., 1] * np.cos(a), V[..., 2]], -1); s.P.setdefault(('open', mt), []).append(V + [sx * 11.5, -15, -6])
    return s, 'Сошки', 'Лёжа ноги откидываются сами: пушка почти не прыгает. Стоя мешают целиться.', 'grip', dict(weight=.45, lie_inaccuracy=dict(multiplier=.45), **rec(.93, .93), ads=dict(addend=.05)), dict(sort=7)

# ---------- ЛЦУ ----------
RED = dict(laser=dict(default_color='0xff2018', can_edit=False, length=40, width=.006, third_person_length=6, third_person_width=.004)); GRN = dict(laser=dict(default_color='0x28ff40', can_edit=False, length=60, width=.006, third_person_length=6, third_person_width=.004)); L_ = lambda a, b, w, t=0: dict(weight=w, inaccuracy=dict(multiplier=a), sneak_inaccuracy=dict(multiplier=a), aim_inaccuracy=dict(multiplier=b), ads=dict(addend=t))
def eye(s, x, y, z, r=4.2, red=True): s(ring(r + 1.8, r - .9, z - 3.4, z + 1, .5, 32), 'steel', (x, y, 0), bone='body'); s(cyl(r - .7, z - 1, z + .5, .2, 24), 'red' if red else 'green', (x, y, 0), bone='body')
def caution(s, x, y, z, ax): s(box(-7, 7, -4, 4, 0, .5, .15, .4), 'white', (x, y, z), ax, 'body')
def lred():
    s = new('laser_red'); s.P = {}; r = lambda *a, **k: s.rail(*a, **k); r(-20, 20, 7, bolts=[4]); s(box(-14, 14, 6, 27, -30, 28, 1.6, 3), 'dark', bone='body'); s(box(-11, 11, 26.4, 29, -18, 18, .8, 1), 'dark', bone='body')
    eye(s, -5.5, 17, -30); s(cyl(5.4, 0, 2.4, .7, 28), 'rubber', (5.6, 16.5, 28), 'z', 'body'); s(cyl(7.4, -3.6, 0, .8, 32), 'dark', (6.0, 17, -30), bone='body'); s(screw(4.4, 1.2), 'steel', (6, 17, -33.4), '-z', 'body')
    for x in (-1, 1): s(socket(2.4, 1.4), 'steel', (x * 13.8, 12, -20), 'x' if x > 0 else '-x', 'body'); s(socket(2.4, 1.4), 'steel', (x * 13.8, 12, 20), 'x' if x > 0 else '-x', 'body')
    for i in range(5): s(box(-9, 9, 28.4, 29.8, -12 + i * 5, -9.6 + i * 5, .4, .3), 'dark', bone='body')
    caution(s, 13.9, 19.5, 2, 'x'); return s, 'ЛЦУ красный', 'Компактный целеуказатель: от бедра кучнее.', 'laser', L_(.72, .9, .12), dict(disp=RED, beam=(-5.5, 17, -33), sort=1)
def lgreen():
    s = new('laser_green'); s.rail(-26, 26, 7, bolts=[-14, 14]); s(box(-15, 15, 6, 22, -34, 34, 1.6, 3), 'dark', bone='body'); s(lathe([(-40, 0), (-40, 8.6), (-39, 10), (-14, 10), (-12.6, 9), (30, 9), (31.4, 10), (41, 10), (42, 8.8), (42, 0)], 44), 'dark', (0, 25, 0), bone='body')
    for i in range(6): s(ring(10.6, 9.4, -36 + i * 3.6, -34.2 + i * 3.6, .3, 40), 'dark', (0, 25, 0), bone='body')
    s(lathe([(41, 0), (41, 6), (42, 6.8, .7), (47, 6.8, .7), (48, 5.8), (48, 0)], teeth=20), 'rubber', (0, 25, 0), bone='body'); eye(s, 0, 25, -40, 5.2, False)
    s(cyl(5.4, 0, 3.4, .8, 28), 'dark', (0, 34, 2), 'y', 'body'); s(screw(3.4, 1), 'steel', (0, 37.2, 2), 'y', 'body'); s(cyl(5.4, 0, 3.4, .8, 28), 'dark', (9, 25, 2), 'x', 'body'); s(screw(3.4, 1), 'steel', (12.2, 25, 2), 'x', 'body'); caution(s, -14.9, 14, -8, '-x')
    return s, 'ЛЦУ зелёный', 'Мощный луч: виден и днём, бьёт дальше красного.', 'laser', L_(.68, .82, .2, .01), dict(disp=GRN, beam=(0, 25, -44), sort=2)
def lbox():
    s = new('laser_box'); s.rail(-34, 30, 7, bolts=[-22, 18]); s(box(-34, 34, 6, 28, -40, 36, 2, 3.4), 'tan', bone='body'); s(box(-30, 30, 27.2, 31, -28, 26, 1, 1.4), 'tan', bone='body')
    for x, r in ((-20, 6.4), (0, 4.4), (19, 8.4)): s(cyl(r + 3, -46, -38, 1, 36), 'dark', (x, 17, 0), bone='body')
    eye(s, -20, 17, -46, 4.6); eye(s, 0, 17, -46, 3.2, False); s(ring(10.4, 7, -49.6, -45, .7, 40), 'steel', (19, 17, 0), bone='body'); s(cyl(7.2, -47.4, -45.5, .3, 32), 'rubber', (19, 17, 0), bone='body')
    s(cyl(8.4, 0, 6, 1, 36), 'dark', (-16, 30.6, 6), 'y', 'body'); s(box(-1.6, 1.6, 0, 1.6, -7.6, 7.6, .5, .4), 'dark', (-16, 36.2, 6), bone='body'); s(cyl(6.6, 0, 3, .9, 32), 'rubber', (10, 30.6, 8), 'y', 'body'); s(cyl(6.6, 0, 3, .9, 32), 'rubber', (10, 30.6, -12), 'y', 'body')
    for x in (-1, 1): s(cyl(5, 0, 3.6, .8, 28), 'dark', (x * 33.8, 19, -24), 'x' if x > 0 else '-x', 'body'); s(screw(3.2, .9), 'steel', (x * 37.2, 19, -24), 'x' if x > 0 else '-x', 'body')
    s(lathe([(0, 0), (0, 8.4), (1, 9.2, .8), (7, 9.2, .8), (8, 8), (8, 0)], teeth=24), 'dark', (22, 17, 36), bone='body'); s(screw(5, 1), 'steel', (22, 17, 43.8), bone='body'); s(box(-24, 2, 11, 23, 35.6, 36.6, .2, .4), 'dark', bone='body'); s(box(-22, 0, 16.4, 17.4, 36.4, 36.9, .1, .1), 'white', bone='body')
    for x, z in ((-28, -34), (28, -34), (-28, 30), (28, 30)): s(socket(2.2, 1.2), 'steel', (x, 27.8, z), 'y', 'body')
    return s, 'Лазерный блок', 'Армейский блок с точным лучом. Лучший по кучности, но тяжёлый.', 'laser', L_(.6, .74, .3, .03), dict(disp=RED, beam=(-20, 17, -50), sort=3)
def head(s, x, y, z, R, L, mat='dark', teeth=0, bone='body', fins=4):
    """голова фонаря: раструб с рёбрами охлаждения, кольцо с зубцами, стекло утоплено"""
    s(lathe([(z, R - 2.2), (z, R - .8), (z + 1, R), (z + 6, R), (z + 7.4, R - .8), (z + L * .45, R - 1.4), (z + L * .8, R * .74), (z + L, R * .66), (z + L, R - 6), (z + 4, R - 2.2)], 56), mat, (x, y, 0), bone=bone)
    for i in range(fins): q = z + L * .42 + i * 3.4; s(ring(R - .5 - i * .9, R * .55, q, q + 1.7, .4, 52), mat, (x, y, 0), bone=bone)
    for i in range(6): s(sector(R - 2.6, R - .6, i * 60 - 12, i * 60 + 12, z - 1.6, z + 1, .4, 5), mat, (x, y, 0), bone=bone)
    s(ring(R - 2.0, R - 5.5, z + 2.2, z + 6, .5, 48), 'alu', (x, y, 0), bone=bone); return (x, y, z + 2.6, R - 2.6)
def combo():
    s = new('laser_combo'); s.rail(-28, 28, 7, bolts=[-14, 16]); s(box(-17, 17, 6, 24, -32, 34, 1.8, 3), 'dark', bone='body'); s(box(-14, 14, 23, 30, -26, 30, 1.6, 3), 'dark', bone='body'); lm = head(s, 0, 25, -58, 15.4, 27)
    s(cyl(10.8, -40, -28, .6, 40), 'dark', (0, 25, 0), bone='body'); s(box(13, 25, 9, 22, -36, 18, 1.4, 2.4), 'dark', bone='body'); eye(s, 19, 15.5, -36, 3.8, False)
    s(cyl(4, 0, 2.6, .7, 26), 'dark', (25, 15.5, -22), 'x', 'body'); s(screw(2.6, .9), 'steel', (27.4, 15.5, -22), 'x', 'body'); s(ex(rrect(20, 12, 3), 0, 3, .9), 'rubber', (0, 20, 34), 'z', 'body'); s(box(-.6, .6, 16, 24, 36.8, 37.4, .1, .1), 'white', bone='body')
    for z in range(-18, 26, 6): s(box(-11, 11, 29.4, 31, z, z + 3, .5, .4), 'dark', bone='body')
    return s, 'Тактический блок', 'Фонарь и зелёный ЛЦУ в одном корпусе.', 'laser', L_(.72, .86, .28, .03), dict(disp=GRN, lamp=lm + (0,), beam=(19, 15.5, -39), sort=4)
def pistol(gid, light, laser):
    s = new(gid); s.rail(-16, 14, 7, bolts=[]); s(cyl(4.4, -18.4, 18.4, .8, 28), 'steel', (0, -.4, 6), 'x', 'body'); s(ex([(-14, 6), (14, 6), (16, 9), (16, 26), (12, 31), (-12, 31), (-16, 26), (-16, 9)], -24, 16, 1.6), 'dark', bone='body'); lm = None; b = None
    if light: lm = head(s, 0, 19, -44, 14.2, 22, fins=3); s(cyl(10, -30, -22, .5, 36), 'dark', (0, 19, 0), bone='body')
    else: s(ex(rrect(26, 20, 5, (0, 19)), -31, -22, 1.4), 'dark', bone='body')
    if laser: q = 30 if light else 19; (s(ex(rrect(14, 10, 3, (0, 31)), -30, 8, 1.2), 'dark', bone='body') if light else None); eye(s, 0, 32 if light else q, -30 if light else -31, 3.4 if light else 4.4, not light); b = (0, 32 if light else q, -34)
    for x in (-1, 1): s(ex([(-6, -5), (6, -5), (7.4, 0), (6, 5), (-6, 5)], 0, 3, .8), 'rubber', (x * 15.6, 18, 13), 'x' if x > 0 else '-x', 'body'); s(socket(2, 1.2), 'steel', (x * 15.8, 24, -16), 'x' if x > 0 else '-x', 'body')
    s(box(-12, 12, 11, 25, 15.4, 17.4, .6, 1.2), 'dark', bone='body'); return s, lm, b
def plaser(): s, _, b = pistol('laser_pistol', False, True); return s, 'ЛЦУ пистолетный', 'Ставится под ствол пистолета с планкой.', 'laser', L_(.7, .9, .07), dict(disp=RED, beam=b, sort=5)
def plight(): s, lm, _ = pistol('light_pistol', True, False); return s, 'Фонарь пистолетный', 'Яркий подствольный фонарь для пистолета.', 'laser', dict(weight=.1), dict(lamp=lm + (0,), sort=6)
def pcombo(): s, lm, b = pistol('combo_pistol', True, True); return s, 'Пистолетный блок', 'Фонарь и ЛЦУ для пистолета в одном корпусе.', 'laser', L_(.74, .92, .14, .02), dict(disp=GRN, lamp=lm + (0,), beam=b, sort=7)

# ---------- фонари (место «магазин» TACZ: у пушек пака оно свободно) ----------
def ltube():
    s = new('light_tube'); s.rail(-12, 22, 8, bolts=[5]); y = 25; s(ex([(-10, 7), (10, 7), (13, 11), (13, 18), (-13, 18), (-13, 11)], -10, 20, 1), 'dark', bone='body'); lm = head(s, 0, y, -72, 17.4, 32, fins=5)
    s(lathe([(-46, 0), (-46, 11.6), (-20, 11.6), (-18.6, 12.6), (46, 12.6), (47, 11.8), (50, 11.8), (51, 13), (66, 13), (67.6, 11.6), (67.6, 0)], 52), 'dark', (0, y, 0), bone='body')
    for i in range(9): s(ring(13.3, 12, 24 + i * 2.6 - 1, 24 + i * 2.6 + .5, .3, 48), 'dark', (0, y, 0), bone='body')
    for z in (-6, 16): s(ring(16, 12.2, z - 4, z + 4, .8, 52), 'dark', (0, y, 0), bone='body'); s(box(-4, 4, 38.6, 43.6, z - 4, z + 4, .7, .8), 'dark', bone='body'); s(socket(2.4, 1.6), 'steel', (4, 41, z), 'x', 'body')
    s(cyl(8.8, 0, 5, 1.2, 36), 'rubber', (0, y, 67), bone='body'); s(ring(12.6, 8.8, 66.6, 70, .5, 48, 24, .7), 'dark', (0, y, 0), bone='body')
    return s, 'Фонарь тактический', 'Мощный подствольный фонарь: бьёт далеко, белый свет.', 'extended_mag', dict(weight=.2), dict(lamp=lm + (0,), sort=20)
def lmini():
    s = new('light_mini'); s.rail(-14, 16, 7, bolts=[1]); s(box(-12, 12, 6, 26, -22, 20, 1.8, 3.4), 'dark', bone='body'); lm = head(s, 0, 20, -44, 13.4, 23, fins=3); s(cyl(9.6, -30, -20, .5, 36), 'dark', (0, 20, 0), bone='body')
    s(cyl(6.4, 0, 3, .9, 30), 'rubber', (0, 25.6, 6), 'y', 'body'); s(ring(7.8, 6.2, 0, 1.4, .3, 32), 'steel', (0, 25.6, 6), 'y', 'body')
    for i in range(4): s(box(-13, 13, 10, 22, -16 + i * 4, -14.2 + i * 4, .4, 2), 'dark', bone='body')
    s(screw(5.4, 1.2), 'steel', (0, 16, 20), 'z', 'body'); return s, 'Фонарь малый', 'Лёгкий короткий фонарь. Светит ближе большого.', 'extended_mag', dict(weight=.1), dict(lamp=lm + (0,), sort=21)
def lold():
    s = new('light_old'); y = 27; s.rail(-20, 24, 8, 'steel', bolts=[-10, 14]); s(ex([(-12, 7), (12, 7), (10, 16), (-10, 16)], -18, 22, 1), 'steel', bone='body')
    s(lathe([(-88, 18), (-88, 21.6), (-86.6, 23), (-78, 23), (-76.8, 21.8), (-72, 21), (-58, 15.6), (-54, 15.2), (-54, 10), (-84, 18)], 56), 'bright', (0, y, 0), bone='body'); s(ring(22.4, 18.2, -90, -86, .8, 56, 32, .9), 'steel', (0, y, 0), bone='body')
    s(lathe([(-56, 0), (-56, 14.4), (-54, 15.6), (62, 15.6), (63, 16.6), (76, 16.6), (78, 15), (78, 0)], 52), 'olive', (0, y, 0), bone='body')
    for i in range(12): s(spin(box(-1.1, 1.1, 14.9, 16.5, -44, -24, .4, .5), i * 30), 'olive', (0, y, 0), bone='body'); s(spin(box(-1.1, 1.1, 14.9, 16.5, 30, 58, .4, .5), i * 30 + 15), 'olive', (0, y, 0), bone='body')
    s(box(-4.4, 4.4, y + 14.6, y + 18, -20, 4, .8, 1), 'steel', bone='body'); s(box(-3, 3, y + 17.4, y + 21, -15, -7, .9, .9), 'red', bone='body')
    for z in (-12, 17): s(ring(17.0, 15.0, z - 4.5, z + 4.5, .3, 52), 'bright', (0, y, 0), bone='body'); s(box(-5, 5, y + 15.6, y + 21, z - 5, z + 5, .8, 1) if z > 0 else box(12, 20, y - 5, y + 5, z - 5, z + 5, .8, 1), 'steel', bone='body'); s(screw(4, 3.4), 'steel', (5, y + 18.4, z) if z > 0 else (16, y + 5, z), 'x' if z > 0 else 'y', 'body')
    s(ring(16.6, 15.2, 40, 52, .2, 40), 'rubber', (0, y, 0), bone='body'); return s, 'Фонарик на хомутах', 'Обычный ручной фонарь, притянутый к стволу хомутами. Тёплый широкий свет, недалеко.', 'extended_mag', dict(weight=.35, ads=dict(addend=.02)), dict(lamp=(0, y, -84.6, 18, 1), sort=22)

# ---------- дульные ----------
def bore(s, r, z, L): s(ring(r + 2.2, r, z, z + L, .4, 40), 'steel', bone='body'); s(cyl(r + .6, z + L * .7, z + L * .75, .1, 24), 'rubber', bone='body')
def seat(s, r, L=8, n=48): s(ring(r, 5, -L, 1.5, .7, n), 'dark', bone='body')
def flats(s, r, z0, z1):
    """шейка с лысками под ключ: круг, срезанный с четырёх сторон"""
    P = disc(r - .15, n=48); s(ex(np.clip(P, -r * .87, r * .87), z0 - .3, z1 + .3, .3), 'steel', bone='body')
FX = lambda off, plane=(), sp=15: dict(disp=dict(muzzle_flash_offset=off), dirs=[dict(plane_angle=a, out_angle=o) for a, o in plane], spread=sp)
def fbird():
    s = new('fh_bird'); s(lathe([(1.5, 5), (1.5, 11.4), (.6, 12.2), (-1, 12.2), (-1, 9), (-8.4, 9), (-8.4, 12.2), (-9, 12.2), (-10, 11.4), (-12, 11.4), (-13, 12.2), (-16, 12.2), (-17, 11.6), (-17, 5)], 48), 'dark', bone='body'); flats(s, 12.2, -8.4, -1); s(bars(7.6, 12, 6, 36, -46, -15.5, 90), 'dark', bone='body'); s(lathe([(-54, 7.4), (-54, 11.2), (-53, 12.3), (-45, 12.3), (-44, 11.4), (-44, 7.4)], 48), 'dark', bone='body'); s(cyl(5.4, -18, -14, .3, 24), 'rubber', bone='body')
    return s, 'Щелевой пламегаситель', 'Гасит вспышку: в темноте стрелка труднее заметить.', 'muzzle', dict(weight=.07, flash_hider=.12, **rec(.96, .94)), FX(2.4, [(a, 70) for a in (30, 90, 150, 210, 330)]) | dict(sort=1)
def fprong():
    s = new('fh_prong'); s(lathe([(1.5, 5), (1.5, 11.6), (.4, 12.6), (-2, 12.6), (-2, 9), (-11, 9), (-11, 12.6), (-12, 12.6), (-13, 11.8), (-16, 11.8), (-17.4, 12.8), (-24, 12.8), (-25, 12), (-25, 5)], 48), 'dark', bone='body'); flats(s, 12.6, -11, -2)
    for i in range(3):
        a = 90 + i * 120; s(sector(7.2, 12.4, a - 38, a + 38, -62, -23, .7, 7), 'dark', bone='body'); s(sector(7.2, 13.2, a - 30, a + 30, -64, -52, .8, 6), 'dark', bone='body'); s(sector(11.4, 13.0, a - 20, a + 20, -48, -28, .4, 5), 'steel', bone='body')
    s(cyl(5.4, -26, -22, .3, 24), 'rubber', bone='body'); return s, 'Трёхзубый пламегаситель', 'Почти убирает вспышку. На отдачу не влияет.', 'muzzle', dict(weight=.08, flash_hider=.2), FX(3, [(90, 60), (210, 60), (330, 60)]) | dict(sort=2)
def comp():
    s = new('comp_mil'); s(lathe([(1.5, 5), (1.5, 12), (.5, 13), (-2, 13), (-2, 9), (-11, 9), (-11, 13), (-12, 13), (-13, 12.2), (-13, 5)], 48), 'dark', bone='body'); flats(s, 13, -11, -2)
    for k in range(3): z = -15 - k * 13; s(ring(13.4, 5.6, z - 3.4, z + 2.4, .7, 52), 'dark', bone='body'); s(sector(6.4, 13, 205, 335, z - 12, z - 2, .3, 10), 'dark', bone='body'); [s(sector(6.4, 13, a - 13, a + 13, z - 12, z - 2, .3, 5), 'dark', bone='body') for a in (58, 122)]
    s(lathe([(-60, 6), (-60, 11.8), (-58.6, 13.4), (-53, 13.4), (-52, 12.6), (-52, 6)], 52), 'dark', bone='body'); s(cyl(5.4, -14, -12, .3, 24), 'rubber', bone='body'); return s, 'Компенсатор', 'Газы уходят вверх и держат ствол на линии. Вспышка больше.', 'muzzle', dict(weight=.1, **rec(.8, .9), ads=dict(addend=.01)), FX(2.8, [(58, 0), (122, 0), (90, 0)]) | dict(sort=3)
def dtk():
    s = new('dtk_ak'); s(lathe([(1.5, 6), (1.5, 13), (0, 14.2), (-6, 14.2, .7), (-10, 14.2, .7), (-10.4, 13.6), (-34, 13.6), (-36, 13), (-46, 13), (-47, 13.6), (-50, 13.6), (-50, 6)], teeth=30), 'dark', bone='body')
    for a in (90, 270): s(sector(6.4, 13.6, a - 48, a + 48, -73, -49, .5, 9), 'dark', bone='body')
    s(lathe([(-78, 5.6), (-78, 12.6), (-77, 13.8), (-73, 13.8), (-72, 12.8), (-72, 5.6)], 52), 'dark', bone='body'); s(lathe([(-90, 5.4), (-90, 9.4), (-89, 10.4), (-77, 10.4), (-77, 5.4)], 44), 'dark', bone='body'); s(cyl(5.6, -52, -48, .3, 24), 'rubber', bone='body')
    for x in (-1, 1): s(cyl(2.2, 0, .8, .3, 16), 'rubber', (x * 9.6, 9.0, -40), 'y', 'body') if 0 else None
    s(cyl(1.6, 0, 1, .2, 12), 'steel', (0, 13.9, -14), 'y', 'body'); return s, 'ДТК автоматный', 'Дульный тормоз-компенсатор калашниковского типа: заметно меньше отдача.', 'muzzle', dict(weight=.14, **rec(.76, .8), ads=dict(addend=.02)), FX(4, [(0, 0), (180, 0), (60, 30), (120, 30)]) | dict(sort=4)
def dtkt():
    s = new('dtk_tac'); s(lathe([(1.5, 6), (1.5, 13.4), (.3, 14.6), (-2, 14.6), (-2, 10), (-12, 10), (-12, 14.6), (-13, 14.6), (-14.2, 13.6), (-16, 13.6), (-16, 6)], 52), 'dark', bone='body'); flats(s, 14.6, -12, -2)
    for k in range(4):
        z = -18 - k * 14.4; T = side([(z + 2, -15), (z + 2, 15), (z - 2.2, 15), (z - 5.2, 4), (z - 5.2, -4), (z - 2.2, -15)], -15, 15, .6); s(fix(np.where(np.linalg.norm(T[..., :2], axis=-1, keepdims=True) > 15.2, T * np.array([1, 1, 0]) * (15.2 / np.maximum(np.linalg.norm(T[..., :2], axis=-1, keepdims=True), 1e-6)) + T * [0, 0, 1], T)), 'dark', bone='body')
        for a in (90, 270): s(sector(7, 14.6, a - 26, a + 26, z - 14, z, .3, 6), 'dark', bone='body')
    s(lathe([(-88, 5.6), (-88, 13), (-86.4, 15), (-77, 15), (-76, 14), (-76, 5.6)], 52), 'dark', bone='body')
    for i in range(8): s(sector(8.6, 14, i * 45 - 12, i * 45 + 12, -92, -87, .5, 4), 'dark', bone='body')
    s(cyl(5.8, -19, -16, .3, 24), 'rubber', bone='body'); return s, 'ДТК четырёхкамерный', 'Лучший против отдачи, но громкий и тяжёлый.', 'muzzle', dict(weight=.2, **rec(.68, .74), ads=dict(addend=.04), inaccuracy=dict(multiplier=1.05)), FX(4.2, [(0, 0), (180, 0)], 20) | dict(sort=5)
def brake():
    s = new('brake_762'); s(lathe([(1.5, 7), (1.5, 15), (.2, 16.4), (-2, 16.4), (-2, 11), (-13, 11), (-13, 16.4), (-14, 16.4), (-15.4, 15.2), (-18, 15.2), (-18, 7)], 52), 'dark', bone='body'); flats(s, 16.4, -13, -2); O = rrect(37, 27, 7)
    for k in range(3): z = -20 - k * 21; s(ex(O, z - 4.5, z + 3, 1.2), 'dark', bone='body'); s(box(-10, 10, 7.4, 13, z - 20, z - 3, .5, 1.6), 'dark', bone='body'); s(box(-10, 10, -13, -7.4, z - 20, z - 3, .5, 1.6), 'dark', bone='body'); s(ring(8.6, 6.0, z - 19, z - 13, .5, 36), 'steel', bone='body')
    s(frame(O, disc(6, n=len(O)), -92, -82, 1.6), 'dark', bone='body'); s(cyl(6.2, -22, -19, .3, 24), 'rubber', bone='body'); [s(cyl(2, 0, 1, .3, 14), 'steel', (x, 13.2, -87), 'y', 'body') for x in (-9, 9)]
    return s, 'ДТК винтовочный', 'Для мощных винтовок: гасит удар в плечо.', 'muzzle', dict(weight=.32, **rec(.66, .72), ads=dict(addend=.05)), FX(4.4, [(0, 10), (180, 10)], 25) | dict(sort=6)
SIL = lambda w, d, r, e=1.06, q=1.0: dict(weight=w, silence=dict(distance_addend=-d, use_silence_sound=True), flash_hider=.3, smoke_directions=dict(plane_angle=0, out_angle=90), smoke_spread_angle=40, **rec(r, .92), ads=dict(addend=.04 * q + .02), effective_range=dict(multiplier=e))
def spbs():
    s = new('sup_ak'); R = 20.5; s(lathe([(1.5, 6), (1.5, 15), (0, 16.6), (-4, 16.6, .9), (-22, 16.6, .9), (-23.4, 15.6), (-26, 15.6), (-30, R - .6), (-31, R), (-120, R), (-121, R - .8), (-124, R - .8), (-125, R), (-196, R), (-199, R - 1.4), (-201, R - 4.6), (-201, 5.6), (-190, 5.6), (-190, 0), (1.5, 0)], teeth=36), 'dark', bone='body')
    for z in (-36, -114, -131, -188): s(ring(R + .7, R - 1, z - 3.4, z, .5, 64), 'dark', bone='body')
    for i in range(8): s(spin(box(-1.7, 1.7, R - .5, R + .9, -180, -140, .5, .8), i * 45), 'dark', bone='body')
    s(cyl(2, 0, 1.4, .3, 16), 'steel', (0, 16, -13), 'y', 'body'); return s, 'ПБС для автомата', 'Прибор бесшумной стрельбы под 5,45 и 7,62×39. Длинный и тихий.', 'muzzle', SIL(.5, 26, .86), FX(9.4, sp=0) | dict(sort=10)
def stac():
    s = new('sup_tac'); R = 19; s(lathe([(1.5, 6), (1.5, 14.4), (0, 16), (-3, 17.4, 1), (-19, 17.4, 1), (-20.4, 16), (-23, 16), (-25, R), (-150, R), (-152, R - 1), (-154, R - 1), (-156, R - .4), (-166, R - .4), (-168.4, R - 3), (-168.4, 6), (-158, 6), (-158, 0), (1.5, 0)], teeth=26), 'dark', bone='body')
    for i in range(6): s(spin(ex([(-4.4, -1), (4.4, -1), (3.2, 1.1), (-3.2, 1.1)], -140, -40, .7), i * 60) + 0, 'dark', (0, 0, 0), bone='body') if 0 else s(spin(put(ex([(-4.4, -1), (4.4, -1), (3.2, 1.0), (-3.2, 1.0)], -142, -34, .7), at=(0, R - .4, 0)), i * 60), 'dark', bone='body')
    for i in range(6): s(sector(8, R - 1.6, i * 60 + 8, i * 60 + 52, -171, -167.6, .6, 7), 'steel', bone='body')
    s(ring(R + .8, R - 1, -31, -26, .6, 64), 'steel', bone='body'); return s, 'Тактический глушитель', 'Короче и легче, под 5,45, 5,56 и 7,62×39. Рёбра отводят жар.', 'muzzle', SIL(.38, 22, .88, 1.04, .7), FX(8, sp=0) | dict(sort=11)
def s308():
    s = new('sup_308'); R = 23; s(lathe([(1.5, 7), (1.5, 17), (0, 18.6), (-3, 19.6, 1.1), (-24, 19.6, 1.1), (-26, 18), (-29, 18), (-33, R), (-44, R), (-45, R - .8), (-215, R - .8), (-216, R), (-228, R), (-231, R - 2), (-232, R - 6), (-232, 6.6), (-222, 6.6), (-222, 0), (1.5, 0)], teeth=32), 'dark', bone='body')
    s(lathe([(-52, R - 1), (-52, R + 1.4), (-53.4, R + 2.4), (-204, R + 2.4), (-205.4, R + 1.4), (-205.4, R - 1)], 60), 'tan', bone='body')                                            # чехол от марева
    for z in (-66, -128, -190): s(ring(R + 3.3, R + 1.6, z - 9, z + 9, .5, 60), 'olive', bone='body'); s(box(-7, 7, R + 2, R + 6, z - 10.5, z + 10.5, .9, 1.2), 'steel', bone='body'); s(box(-5, 5, R + 5, R + 6.8, z - 2, z + 2, .4, .5), 'dark', bone='body')
    return s, 'Глушитель винтовочный', 'Для снайперских винтовок. Тяжёлый, в чехле от теплового марева.', 'muzzle', SIL(.75, 30, .78, 1.1, 1.4), FX(11, sp=0) | dict(sort=12)
def ssmg():
    s = new('sup_smg'); R = 19.5; a = np.arange(8) * pi2 / 8 + np.pi / 8; Q = np.c_[np.cos(a), np.sin(a)] * R / np.cos(np.pi / 8); s(lathe([(1.5, 6), (1.5, 13), (0, 14.4), (-3, 15.4, .9), (-20, 15.4, .9), (-21.4, 14), (-24, 14), (-24, 6)], teeth=24), 'dark', bone='body'); s(ex(Q, -178, -23, 2.2), 'dark', bone='body')
    for z in (-40, -160): s(ex(Q * 1.035, z - 5, z + 5, 1), 'dark', bone='body')
    for i in range(8):
        for z in (-66, -100, -134): s(spin(ex([(-4.6, 0), (4.6, 0), (4.6, .9), (-4.6, .9)], z - 13, z + 13, .4) + np.array([0, R - .2, 0]), i * 45), 'poly', bone='body')
    s(ring(11, 5.6, -181, -176, .9, 44), 'steel', bone='body'); s(cyl(6, -177.5, -176, .2, 24), 'rubber', bone='body'); return s, 'Глушитель для ПП', 'Гранёный, под 9×19, 4,6 и 5,7: очередь почти не слышно.', 'muzzle', SIL(.34, 28, .88, 1.02, .8), FX(8.4, sp=0) | dict(sort=13)
def spis():
    s = new('sup_pistol'); R = 15; s(lathe([(1.5, 5), (1.5, 11), (.2, 12.4), (-3, 13.2, .8), (-16, 13.2, .8), (-17.4, 12.4), (-20, 12.4), (-22, R), (-118, R), (-119, R - .8), (-121, R - .8), (-122, R), (-150, R), (-152.4, R - 2), (-152.4, 5.2), (-144, 5.2), (-144, 0), (1.5, 0)], teeth=28), 'dark', bone='body')
    for i in range(7): s(ring(R + .5, R - 1, -30 - i * 3.6, -28 - i * 3.6, .4, 56), 'dark', bone='body')
    return s, 'Глушитель пистолетный', 'Тонкий и лёгкий. Прицельные видны поверх него.', 'muzzle', SIL(.22, 28, .9, 1.02, .5), FX(7, sp=0) | dict(sort=14)
def s12():
    s = new('sup_12'); O = rrect(46, 62, 10, (0, 6)); s(lathe([(1.5, 9), (1.5, 17), (0, 18.4), (-16, 18.4), (-18, 17), (-18, 9)], 48), 'dark', bone='body'); s(ex(O, -236, -14, 2.6), 'dark', bone='body')
    for z in (-24, -222): s(ex(rrect(48.4, 64.4, 11, (0, 6)), z - 7, z + 7, 1.2), 'dark', bone='body')
    for x in (-1, 1):
        for i in range(5): s(ex(rrect(20, 40, 3), 0, 1.4, .6), 'dark', (x * 22.6, 6, -50 - i * 35), 'x' if x > 0 else '-x', 'body')
    for x, y in ((-15, -17), (15, -17), (-15, 29), (15, 29)): s(socket(3.4, 1.6), 'steel', (x, y, -236), '-z', 'body')
    s(ring(14.4, 10, -238.6, -234, .9, 48), 'steel', bone='body'); s(cyl(10.6, -235.4, -234, .2, 32), 'rubber', bone='body'); s(box(-1, 1, 36.8, 39.4, -236, -30, .5, .4), 'dark', bone='body'); return s, 'Глушитель для ружья', 'Огромная коробка на 12-й калибр. Дробь звучит как хлопок.', 'muzzle', SIL(.95, 26, .76, 1.04, 2), FX(11.2, sp=0) | dict(sort=15)
def choke():
    s = new('choke_12'); s(lathe([(3, 9.6), (3, 14), (2, 15), (-8, 15, .8), (-14, 15, .8), (-15, 14.2), (-52, 13.2), (-53, 13.8), (-60, 13.8), (-61, 12.8), (-61, 8.8), (-20, 9.6)], teeth=30), 'dark', bone='body')
    for i in range(6): s(spin(box(-1.8, 1.8, 13.0, 14.4, -46, -22, .4, .8), i * 60), 'steel', bone='body')
    s(cyl(9.9, -8, -6, .2, 32), 'rubber', bone='body'); return s, 'Дульное сужение', 'Дробь летит кучнее — ружьё достаёт дальше.', 'muzzle', dict(weight=.1, inaccuracy=dict(multiplier=.7), aim_inaccuracy=dict(multiplier=.7), effective_range=dict(multiplier=1.2)), FX(2.6) | dict(sort=16)
def breach():
    s = new('brake_12'); s(lathe([(3, 9.6), (3, 15), (2, 16.4), (-2, 16.4), (-2, 12), (-13, 12), (-13, 16.4), (-14, 16.4), (-15.4, 15.4), (-20, 15.4), (-20, 9.6)], 52), 'dark', bone='body'); flats(s, 16.4, -13, -2)
    for a in (90, 270, 0, 180): s(sector(9.8, 15.6, a - 24, a + 24, -76, -19, .6, 6), 'dark', bone='body')
    for z in (-40, -58): s(ring(16, 9.8, z - 3, z + 3, .8, 52), 'dark', bone='body')
    s(lathe([(-84, 9.8), (-84, 15.6), (-82.6, 16.8), (-74, 16.8), (-73, 15.8), (-73, 9.8)], 52), 'dark', bone='body')
    for i in range(10): s(sector(11, 16.2, i * 36 - 10, i * 36 + 10, -91, -83, .9, 4), 'steel', bone='body')
    s(cyl(9.9, -22, -20, .2, 32), 'rubber', bone='body'); return s, 'ДТК для ружья', 'Зубчатый тормоз: меньше отдача, можно упереть в замок двери.', 'muzzle', dict(weight=.24, **rec(.72, .78), ads=dict(addend=.03)), FX(4, [(45, 20), (135, 20)], 25) | dict(sort=17)

ALL = dict(grip_vert=vert, grip_stub=stub, grip_angle=angle, grip_rk=rk, grip_wood=wood, grip_stop=stop, bipod=bipod, laser_red=lred, laser_green=lgreen, laser_box=lbox, laser_combo=combo, laser_pistol=plaser, light_pistol=plight, combo_pistol=pcombo,
           light_tube=ltube, light_mini=lmini, light_old=lold, fh_bird=fbird, fh_prong=fprong, comp_mil=comp, dtk_ak=dtk, dtk_tac=dtkt, brake_762=brake, sup_ak=spbs, sup_tac=stac, sup_308=s308, sup_smg=ssmg, sup_pistol=spis, sup_12=s12, choke_12=choke, brake_12=breach)
ADAPT = dict(grip='grip_adapter', laser='laser_adapter', extended_mag='light_adapter'); SND = dict(muzzle='muzzle_general', grip='attachment_general_b', laser='attachment_general_b', extended_mag='attachment_general_b')
if __name__ == '__main__':
    P = sys.argv[1]
    for g in (sys.argv[2].split(',') if len(sys.argv) > 2 else ALL):
        s, n, d, t, data, k = ALL[g](); dirs, sp = k.pop('dirs', None), k.pop('spread', 0); disp = dict(k.pop('disp', {}))
        if any(b == 'scope_body' for b, _ in s.P): s.P = (lambda Q: [Q.setdefault(('body' if b == 'scope_body' else b, mt), []).extend(v) for (b, mt), v in s.P.items()] and Q)({})
        if dirs: data = dict(data, smoke_directions=dirs, smoke_spread_angle=sp)
        if t in ADAPT: disp['adapter'] = ADAPT[t]
        make(P, s, n, d, t, data, disp, sound=SND[t], **k)
