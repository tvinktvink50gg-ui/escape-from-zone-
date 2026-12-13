"""Припять: 8 узнаваемых зданий брошенного города для «Планшета строителя».
16-этажка «Фудзияма» с гербом на крыше, 9-этажка с лозунгом «Хай буде атом робітником, а не солдатом»,
кирпичная 5-этажка первых микрорайонов, гостиница «Полесье», ДК «Энергетик», средняя школа № 3,
детсад «Золотой ключик», кафе «Припять» с витражами. Всё заброшено: выбитые окна, плющ, берёзки на крышах, мусор.
Блоки: панели, плитка, кирпич, окна, балконы, парты, горки — из мода SBM; тонкие стены и мусор — stalhouse."""
import math, random
from gen_village import G, SH, OUT_DIR, OPP, tree

FH = 3   # высота этажа жилых домов

# ---------------------------------------------------------------- облицовка со швами
FAM = {   # (низ/середина: левый, средний, правый), (верхний ряд этажа со швом: левый, средний, правый)
    'gray':  (('sbm:serayapanelvertikallevo', 'sbm:serayapanel', 'sbm:serayapanelvertikalpravo'),
              ('sbm:serayapanelkrestlevo', 'sbm:serayapanelgorizontal', 'sbm:serayapanelkrestpravo')),
    'light': (('sbm:svetloserayapanelvertikall', 'sbm:svetloserayapanel', 'sbm:svetloserayapanelvertikalr'),
              ('sbm:svetloserayapanelkrestl', 'sbm:svetloserayapanel', 'sbm:svetloserayapanelkrestr')),
    'tile':  (('sbm:belayaplitka',) * 3, ('sbm:belayaplitkagorizontal',) * 3),
    'brick': (('sbm:kirpichbely_1',) * 3, ('sbm:kirpichbely_1',) * 3),
}
def clad(fam, u, row, fh=FH):
    low, hi = FAM[fam]; return (hi if row == fh - 1 else low)[u % 3]

def ring(x0, z0, L, D):
    """клетки периметра: (x, z, u — позиция вдоль стены, наружу)"""
    w = []
    for x in range(L): w += [(x0 + x, z0, x, 'north'), (x0 + x, z0 + D - 1, L - 1 - x, 'south')]
    for z in range(1, D - 1): w += [(x0, z0 + z, D - 1 - z, 'west'), (x0 + L - 1, z0 + z, z, 'east')]
    return w

def pane(g, x, y, z, out, blk='glass_pane'):
    ax = {'north': ('east', 'west'), 'south': ('east', 'west'), 'west': ('north', 'south'), 'east': ('north', 'south')}[out]
    g.set(x, y, z, blk, **{ax[0]: 'true', ax[1]: 'true'})

def slab_floors(g, x0, z0, L, D, ys, mat='sbm:beton'):
    for y in ys:
        for x in range(x0 + 1, x0 + L - 1):
            for z in range(z0 + 1, z0 + D - 1): g.set(x, y, z, mat)

def hollow(g, x0, z0, L, D, y0, y1):
    for x in range(x0 + 1, x0 + L - 1):
        for z in range(z0 + 1, z0 + D - 1):
            for y in range(y0, y1 + 1): g.air(x, y, z)

def sbm_win(g, r, x, y, z, out, win, ruin):
    """окно SBM 1×2 (модель заходит в клетку выше), иногда выбито"""
    if r.random() < ruin * .3: g.set(x, y, z, 'air'); g.set(x, y + 1, z, 'air'); return
    g.set(x, y, z, win, facing=out); g.set(x, y + 1, z, 'air')

def stair_core(g, sx, sz, floors, fh, wall='white_concrete'):
    """лестничная клетка 3×(fh+1) у фасада: зигзаг из каменных ступеней через все этажи"""
    n = fh
    for f in range(floors):
        b = f * fh
        for x in range(sx, sx + 3):
            for z in range(sz, sz + n + 1):
                for y in range(b + 1, b + fh): g.air(x, y, z)
        for z in range(sz, sz + n):
            for y in range(b + 1, b + fh):
                for x in (sx - 1, sx + 3): g.set(x, y, z, wall)
        lane = sx if f % 2 == 0 else sx + 2
        zs = [sz + i for i in range(n)] if f % 2 == 0 else [sz + n - 1 - i for i in range(n)]
        fc = 'south' if f % 2 == 0 else 'north'
        for i, z in enumerate(zs):
            g.set(lane, b + 1 + i, z, 'stone_brick_stairs', facing=fc)
            for y in range(b + 2 + i, b + fh + 1):
                if y == b + fh and i < n - 1: g.set(lane, y, z, 'air')
                elif y < b + fh: g.set(lane, y, z, 'air')

def flats(g, r, x0, z0, L, D, floors, fh, skip, ruin, furn=True):
    """квартиры: перегородки из белого бетона с проёмами, немного мебели, мусор по полу"""
    for f in range(floors):
        b = f * fh
        for x in range(x0 + 3, x0 + L - 1, 4):
            if any(abs(x - s) <= 2 for s in skip): continue
            for z in range(z0 + 1, z0 + D - 1):
                if z in (z0 + D // 2, z0 + D // 2 + 1): continue
                for y in range(b + 1, b + fh): g.set(x, y, z, 'white_concrete')
        for x in range(x0 + 1, x0 + L - 1):
            if any(abs(x - s) <= 2 for s in skip) or x % 4 == 1: continue
            for y in range(b + 1, b + fh): g.set(x, y, z0 + D // 2 - 1, 'white_concrete')
        for x in range(x0 + 1, x0 + L - 1):
            for z in range(z0 + 1, z0 + D - 1):
                if g.get(x, b + 1, z) not in (None, 'minecraft:air') or any(abs(x - s) <= 2 for s in skip) and z <= z0 + 4: continue
                k = r.random()
                if furn and k < .035:
                    g.set(x, b + 1, z, r.choice(['sbm:krovat', 'sbm:shkaf', 'sbm:stol', 'sbm:divan', 'sbm:holodilnik', 'sbm:televizor', 'sbm:stul']), facing=r.choice(list(OUT_DIR)))
                elif k < .035 + .1 + ruin * .3: g.set(x, b + 1, z, SH + r.choice(['debris_plaster', 'debris_paper']))

def parapet(g, walls, y, mat='sbm:beton'):
    for (x, z, u, out) in walls: g.set(x, y, z, mat)

def roof_box(g, x0, z0, w, d, y, h=3, door_face='south'):
    """будка выхода на крышу / машинное отделение лифта"""
    for x in range(x0, x0 + w):
        for z in range(z0, z0 + d):
            for yy in range(y, y + h):
                if x in (x0, x0 + w - 1) or z in (z0, z0 + d - 1): g.set(x, yy, z, 'sbm:beton')
            g.set(x, y + h, z, 'smooth_stone_slab', type='bottom')
    cx = x0 + w // 2; cz = z0 + d - 1 if door_face == 'south' else z0
    g.set(cx, y, cz, 'spruce_door', facing=door_face, half='lower', hinge='left', open='false')
    g.set(cx, y + 1, cz, 'spruce_door', facing=door_face, half='upper', hinge='left', open='false')

def overgrow(g, r, walls, top, x0, z0, L, D, amount=1.0):
    """плющ по стенам, берёзки и мох на крыше, кусты у фундамента"""
    for (x, z, u, out) in walls:
        if r.random() < .07 * amount:
            dx, dz = OUT_DIR[out]; h = r.randint(3, max(4, int(top * .7)))
            for y in range(1, h):
                if g.get(x + dx, y, z + dz) in (None, 'minecraft:air'): g.set(x + dx, y, z + dz, 'vine', **{OPP[out]: 'true'})
        if r.random() < .05 * amount:
            dx, dz = OUT_DIR[out]; g.set(x + dx * 2, 1, z + dz * 2, r.choice(['sweet_berry_bush', 'fern', 'dead_bush']), **({'half': 'lower'} if False else {}))
    for _ in range(int(3 * amount) + 1):                                     # берёзки на крыше — символ Припяти
        x = r.randint(x0 + 2, x0 + L - 3); z = r.randint(z0 + 2, z0 + D - 3)
        if g.get(x, top + 1, z) in (None, 'minecraft:air'):
            g.set(x, top + 1, z, 'birch_log', axis='y'); g.set(x, top + 2, z, 'birch_log', axis='y')
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for dy in (2, 3):
                        if (dx or dz or dy == 3) and r.random() < .8 and g.get(x + dx, top + dy, z + dz) in (None, 'minecraft:air'):
                            g.set(x + dx, top + dy, z + dz, 'birch_leaves', persistent='true', distance=1)
    for _ in range(int(14 * amount)):
        x = r.randint(x0 + 1, x0 + L - 2); z = r.randint(z0 + 1, z0 + D - 2)
        if g.get(x, top + 1, z) in (None, 'minecraft:air'): g.set(x, top + 1, z, 'moss_carpet')

# ---------------------------------------------------------------- буквы на крышах (шрифт 3×5)
FONT = {
    'А': ['010', '101', '111', '101', '101'], 'Б': ['111', '100', '111', '101', '111'], 'В': ['110', '101', '110', '101', '110'],
    'Г': ['111', '100', '100', '100', '100'], 'Д': ['011', '101', '101', '111', '101'], 'Е': ['111', '100', '110', '100', '111'],
    'Ж': ['101', '101', '010', '101', '101'], 'И': ['101', '101', '111', '111', '101'], 'І': ['010', '010', '010', '010', '010'],
    'Й': ['010', '101', '111', '111', '101'], 'К': ['101', '110', '100', '110', '101'], 'Л': ['011', '101', '101', '101', '101'],
    'М': ['101', '111', '111', '101', '101'], 'Н': ['101', '101', '111', '101', '101'], 'О': ['111', '101', '101', '101', '111'],
    'П': ['111', '101', '101', '101', '101'], 'Р': ['111', '101', '111', '100', '100'], 'С': ['111', '100', '100', '100', '111'],
    'Т': ['111', '010', '010', '010', '010'], 'У': ['101', '101', '111', '001', '111'], 'Ф': ['111', '111', '111', '010', '010'],
    'Х': ['101', '101', '010', '101', '101'], 'Ь': ['100', '100', '111', '101', '111'], 'Э': ['111', '001', '011', '001', '111'],
    'Я': ['111', '101', '111', '011', '101'], ' ': ['0', '0', '0', '0', '0'], ',': ['0', '0', '0', '1', '1'],
}
def text_width(s): return sum(len(FONT[c][0]) + 1 for c in s) - 1
def letters(g, s, x0, y0, z, block='red_concrete', frame=True, scale=1):
    """надпись на крыше на каркасе: x0 — левый край, y0 — низ, z — плоскость надписи (лицом на север)"""
    W = text_width(s) * scale; H = 5 * scale
    if frame:                                                                # металлический каркас позади букв
        for x in range(x0 - 1, x0 + W + 1, 3):
            for y in range(y0 - 1, y0 + H + 1): g.set(x, y, z + 1, 'iron_bars')
        for x in range(x0 - 1, x0 + W + 1):
            g.set(x, y0 - 1, z + 1, 'iron_bars'); g.set(x, y0 + H, z + 1, 'iron_bars')
    cx = x0
    for c in s:
        rows = FONT[c]
        for j, row in enumerate(rows):
            for i, bit in enumerate(row):
                if bit == '1':
                    for a in range(scale):
                        for b in range(scale): g.set(x0 + W - 1 - (cx - x0 + i * scale + a), y0 + (4 - j) * scale + b, z, block)
        cx += (len(rows[0]) + 1) * scale

def emblem(g, cx, y0, z):
    """герб на каркасе (как на крыше «Фудзиямы»): красный круг, золотой венок, серп и молот"""
    R = 5
    for x in range(-R - 1, R + 2):
        for y in range(-R - 1, R + 2):
            d = math.hypot(x, y)
            if d <= R - .5: g.set(cx + x, y0 + R + 1 + y, z, 'red_concrete')
            elif d <= R + .7 and y < 3: g.set(cx + x, y0 + R + 1 + y, z, 'yellow_concrete')
    for (x, y) in [(-2, 2), (-1, 1), (0, 0), (1, -1), (2, -2), (-2, -2), (-1, -1), (1, 1), (2, 2), (3, 1), (3, 0), (2, -1)]:
        g.set(cx + x, y0 + R + 1 + y, z, 'yellow_concrete')
    g.set(cx, y0 + 2 * R + 3, z, 'yellow_concrete'); g.set(cx, y0 + 2 * R + 4, z, 'red_concrete')    # звезда сверху
    for x in range(-R - 2, R + 3, 2):
        for y in range(y0, y0 + 2 * R + 5): g.set(cx + x, y, z + 1, 'iron_bars')

def entrance(g, x, z, out='north', door='spruce_door', ruin=0.0):
    dx, dz = OUT_DIR[out]
    g.set(x, 1, z, door, facing=OPP[out], half='lower', hinge='left', open='false')
    g.set(x, 2, z, door, facing=OPP[out], half='upper', hinge='left', open='false')
    if ruin > .5: g.set(x, 1, z, 'air'); g.set(x, 2, z, 'air')
    side = (1, 0) if out in ('north', 'south') else (0, 1)
    for k in (-1, 0, 1):
        g.set(x + side[0] * k + dx, 3, z + side[1] * k + dz, 'smooth_stone_slab', type='bottom')
        g.set(x + side[0] * k + dx, 0, z + side[1] * k + dz, 'sbm:beton')

def ground(g, x0, z0, L, D, pad=2):
    """асфальт и бордюр вокруг здания"""
    for x in range(x0 - pad, x0 + L + pad):
        for z in range(z0 - pad, z0 + D + pad):
            if (x, 0, z) not in g.b: g.set(x, 0, z, 'gray_concrete_powder' if (x + z) % 7 else 'gravel')

# ---------------------------------------------------------------- жилые дома
def tower16(seed, floors=16, ruin=.25):
    """16-этажка «Фудзияма» (Леси Украинки, 52): одна секция, белая плитка, колонны лоджий, на крыше — каркас с гербом"""
    r = random.Random(seed); g = G(); L, D = 20, 14; top = floors * FH; W = ring(0, 0, L, D)
    ground(g, 0, 0, L, D)
    for (x, z, u, out) in W:
        for y in range(1, top + 1):
            row = (y - 1) % FH
            g.set(x, y, z, 'sbm:beton' if y <= 1 else clad('tile', u, row))
    slab_floors(g, 0, 0, L, D, [f * FH for f in range(floors + 1)]); hollow(g, 0, 0, L, D, 1, top - 1)
    for f in range(floors + 1): slab_floors(g, 0, 0, L, D, [f * FH])
    for x in range(L):
        for z in range(D): g.set(x, 0, z, 'sbm:beton')
    for (x, z, u, out) in W:                                                 # окна: парами, кроме углов
        if x in (0, L - 1) and z in (0, D - 1): continue
        if u % 4 in (1, 2):
            for f in range(1 if out == 'north' and abs(x - L // 2) <= 1 else 0, floors):
                sbm_win(g, r, x, f * FH + 2, z, out, 'sbm:okno_2', ruin)
    for cx in (3, L - 4):                                                    # лоджии на южном фасаде — вертикальные колонны
        for f in range(1, floors):
            y = f * FH
            for x in (cx - 1, cx, cx + 1):
                g.set(x, y, D, 'smooth_stone_slab', type='top'); g.set(x, y + 1, D, 'orange_concrete' if f % 2 else 'white_concrete')
            g.set(cx, y + 1, D - 1, 'air'); g.set(cx, y + 2, D - 1, 'air')
    entrance(g, L // 2, 0, 'north', ruin=ruin)
    stair_core(g, L // 2 - 1, 1, floors, FH)
    flats(g, r, 0, 0, L, D, floors, FH, [L // 2], ruin)
    parapet(g, W, top + 1)
    roof_box(g, L // 2 - 2, 1, 5, 5, top + 1, 3)
    emblem(g, L // 2, top + 5, D // 2 + 1)                                   # каркас с гербом над крышей
    overgrow(g, r, W, top, 0, 0, L, D, .8)
    return g

def nine(seed, ruin=.3):
    """9-этажка, 3 подъезда, светло-серые панели, лоджии с цветными экранами; на крыше лозунг на каркасе"""
    r = random.Random(seed); g = G(); L, D, floors = 54, 12, 9; top = floors * FH; W = ring(0, 0, L, D); ent = (9, 27, 45)
    ground(g, 0, 0, L, D)
    for (x, z, u, out) in W:
        for y in range(1, top + 1): g.set(x, y, z, 'sbm:beton' if y == 1 else clad('light', u, (y - 1) % FH))
    for f in range(floors + 1): slab_floors(g, 0, 0, L, D, [f * FH])
    hollow(g, 0, 0, L, D, 1, top - 1)
    for f in range(floors + 1): slab_floors(g, 0, 0, L, D, [f * FH])
    for x in range(L):
        for z in range(D): g.set(x, 0, z, 'sbm:beton')
    for (x, z, u, out) in W:
        if u % 3 != 1 or x in (0, L - 1) and z in (0, D - 1): continue
        for f in range(floors):
            if out == 'north' and x in ent:
                if f < floors - 1: sbm_win(g, r, x, f * FH + 3, z, out, 'sbm:oknotemnoe', ruin)
                continue
            if out in ('west', 'east') and u % 6 != 1: continue
            sbm_win(g, r, x, f * FH + 2, z, out, 'sbm:oknotemnoe', ruin)
    colors = ['yellow_concrete', 'orange_concrete', 'light_blue_concrete']
    for i, px in enumerate(range(4, L - 3, 6)):                              # лоджии на заднем фасаде
        c = colors[i % 3]
        for f in range(1, floors):
            y = f * FH
            for x in (px - 1, px, px + 1):
                g.set(x, y, D, 'smooth_stone_slab', type='top'); g.set(x, y + 1, D, c)
                if r.random() < .3: g.set(x, y + 2, D, 'glass_pane', east='true', west='true')
            g.set(px, y + 1, D - 1, 'air'); g.set(px, y + 2, D - 1, 'air')
    for e in ent:
        entrance(g, e, 0, 'north', ruin=ruin); stair_core(g, e - 1, 1, floors, FH)
    flats(g, r, 0, 0, L, D, floors, FH, ent, ruin)
    parapet(g, W, top + 1)
    for e in ent: roof_box(g, e - 2, 1, 5, 5, top + 1, 3)
    lines = ['ХАЙ БУДЕ АТОМ', 'РОБІТНИКОМ,', 'А НЕ СОЛДАТОМ']                  # лозунг на крыше, три строки на общем каркасе
    wmax = text_width(lines[0]); x0 = (L - wmax) // 2; yb = top + 5
    for x in range(x0 - 1, x0 + wmax + 1):
        for y in range(yb - 1, yb + 19):
            if x % 3 == 0 or y in (yb - 1, yb + 18): g.set(x, y, 7, 'iron_bars')
        if x % 4 == 0:
            for y in range(top + 2, yb - 1): g.set(x, y, 7, 'iron_bars')
    for k, s in enumerate(lines):
        w = text_width(s); letters(g, s, x0 + (wmax - w) // 2, yb + (2 - k) * 6, 6, 'red_concrete', False)
    overgrow(g, r, W, top, 0, 0, L, D, 1.2)
    return g

def five(seed, ruin=.4):
    """кирпичная 5-этажка первых микрорайонов: белый силикатный кирпич, балконы, 3 подъезда"""
    r = random.Random(seed); g = G(); L, D, floors = 36, 12, 5; top = floors * FH; W = ring(0, 0, L, D); ent = (6, 18, 30)
    ground(g, 0, 0, L, D)
    for (x, z, u, out) in W:
        for y in range(1, top + 1): g.set(x, y, z, 'sbm:beton' if y == 1 else 'sbm:kirpichbely_1')
    hollow(g, 0, 0, L, D, 1, top - 1)
    for f in range(floors + 1): slab_floors(g, 0, 0, L, D, [f * FH])
    for x in range(L):
        for z in range(D): g.set(x, 0, z, 'sbm:beton')
    for (x, z, u, out) in W:
        if u % 3 != 1 or x in (0, L - 1) and z in (0, D - 1): continue
        for f in range(floors):
            if out == 'north' and x in ent:
                if f < floors - 1: sbm_win(g, r, x, f * FH + 3, z, out, 'sbm:oknotemnoe', ruin)
                continue
            if out in ('west', 'east'): continue
            sbm_win(g, r, x, f * FH + 2, z, out, 'sbm:oknotemnoe', ruin)
    for px in range(4, L - 3, 6):                                            # балконы на обоих фасадах
        for zz, face in ((D, 'north'), (-1, 'south')):
            if zz == -1 and any(abs(px - e) <= 2 for e in ent): continue
            for f in range(1, floors):
                y = f * FH
                for x in (px - 1, px, px + 1):
                    g.set(x, y, zz, 'smooth_stone_slab', type='top'); g.set(x, y + 1, zz, 'sbm:balkon_1m', facing=face)
                wz = zz - 1 if zz == D else 0
                g.set(px, y + 1, wz, 'air'); g.set(px, y + 2, wz, 'air')
    for e in ent: entrance(g, e, 0, 'north', 'spruce_door', ruin); stair_core(g, e - 1, 1, floors, FH)
    flats(g, r, 0, 0, L, D, floors, FH, ent, ruin)
    parapet(g, W, top + 1, 'sbm:kirpichbely_1')
    for i in range(4):                                                       # антенны
        ax = r.randint(2, L - 3); az = r.randint(2, D - 3)
        for y in range(top + 1, top + 5): g.set(ax, y, az, 'iron_bars')
    overgrow(g, r, W, top, 0, 0, L, D, 1.5)
    return g

# ---------------------------------------------------------------- общественные здания
def ribbon(g, r, W, y0, y1, ruin, skip_corners=True):
    """ленточное остекление: сплошные стёкла между этажами (гостиница, школа, ДК)"""
    for (x, z, u, out) in W:
        if skip_corners and (u == 0): continue
        for y in range(y0, y1 + 1):
            if r.random() < ruin * .35: g.set(x, y, z, 'air')
            else: pane(g, x, y, z, out, 'glass_pane' if r.random() > .15 else 'gray_stained_glass_pane')

def hotel(seed, ruin=.4):
    """гостиница «Полесье»: 9 этажей, ленточные окна, остеклённый вестибюль с козырьком, на крыше вывеска «ПОЛЕСЬЕ»"""
    r = random.Random(seed); g = G(); L, D, floors = 30, 14, 9; top = floors * FH; W = ring(0, 0, L, D)
    ground(g, -2, -6, L + 4, D + 8)
    for (x, z, u, out) in W:
        for y in range(1, top + 1): g.set(x, y, z, 'sbm:beton' if y == 1 else ('sbm:belayaplitka' if (y - 1) % FH != 1 else 'sbm:belayaplitkagorizontal'))
    hollow(g, 0, 0, L, D, 1, top - 1)
    for f in range(floors + 1): slab_floors(g, 0, 0, L, D, [f * FH])
    for x in range(L):
        for z in range(D): g.set(x, 0, z, 'sbm:plitka')
    for f in range(1, floors):                                               # окна номеров — лентой на 2-м ряду этажа
        ribbon(g, r, [w for w in W if w[3] in ('north', 'south') and 0 < w[0] < L - 1], f * FH + 2, f * FH + 2, ruin)
    ribbon(g, r, [w for w in W if w[3] == 'north' and 0 < w[0] < L - 1], 1, 2, ruin * .5)      # вестибюль
    entrance(g, L // 2, 0, 'north', 'dark_oak_door', ruin)
    for x in range(L // 2 - 6, L // 2 + 7):                                  # козырёк на колоннах
        for z in (-1, -2, -3, -4): g.set(x, 3, z, 'smooth_stone_slab', type='top')
    for x in (L // 2 - 6, L // 2 + 6):
        for y in (1, 2): g.set(x, y, -4, 'sbm:beton')
    stair_core(g, 1, 1, floors, FH)
    for f in range(1, floors):                                               # коридор и номера
        b = f * FH
        for x in range(2, L - 1, 3):
            for z in list(range(1, D // 2 - 1)) + list(range(D // 2 + 1, D - 1)):
                if x < 5: continue
                for y in (b + 1, b + 2): g.set(x, y, z, 'white_concrete')
        for x in range(5, L - 1):
            for z in range(1, D - 1):
                if g.get(x, b + 1, z) in (None, 'minecraft:air') and z not in (D // 2 - 1, D // 2):
                    k = r.random()
                    if k < .06: g.set(x, b + 1, z, r.choice(['sbm:krovat', 'sbm:tumba', 'sbm:stul', 'sbm:shkaf']), facing=r.choice(list(OUT_DIR)))
                    elif k < .25 + ruin * .2: g.set(x, b + 1, z, SH + r.choice(['debris_plaster', 'debris_paper']))
    for x in range(3, L - 3):                                                # вестибюль: стойка, кресла
        g.set(x, 1, D - 3, 'sbm:tumba', facing='north') if x % 5 == 0 else None
    for x in range(4, L - 4, 4): g.set(x, 1, 3, r.choice(['sbm:kreslo', 'sbm:kreslozelen', 'sbm:divan']), facing='south')
    parapet(g, W, top + 1)
    s = 'ПОЛЕСЬЕ'; w = text_width(s); letters(g, s, (L - w) // 2, top + 4, 2, 'red_concrete', True)
    for x in range((L - w) // 2, (L + w) // 2, 3):
        for y in range(top + 2, top + 4): g.set(x, y, 3, 'iron_bars')
    overgrow(g, r, W, top, 0, 0, L, D, 1.0)
    return g

def palace(seed, ruin=.45):
    """ДК «Энергетик»: витражное остекление двух нижних этажей, глухой белый пояс, колоннада по фасаду, зал со зрительскими рядами,
    на крыше «ЭНЕРГЕТИК»"""
    r = random.Random(seed); g = G(); L, D, FHp, floors = 40, 24, 4, 3; top = floors * FHp; W = ring(0, 0, L, D)
    ground(g, -2, -8, L + 4, D + 10)
    for (x, z, u, out) in W:
        for y in range(1, top + 1): g.set(x, y, z, 'sbm:beton' if y == 1 else 'sbm:belayaplitka')
    hollow(g, 0, 0, L, D, 1, top - 1)
    slab_floors(g, 0, 0, L, D, [0, top], 'sbm:beton'); slab_floors(g, 0, 0, 16, D, [FHp, 2 * FHp])
    for x in range(L):
        for z in range(D): g.set(x, 0, z, 'sbm:plitka')
    front = [w for w in W if w[3] == 'north' and 0 < w[0] < L - 1]
    for (x, z, u, out) in front:                                             # витражи на два этажа: тёмные рамы через 3
        for y in range(2, 2 * FHp + 1):
            if x % 3 == 0 or y == FHp + 1: g.set(x, y, z, 'black_concrete')
            elif r.random() < ruin * .3: g.set(x, y, z, 'air')
            else: pane(g, x, y, z, out, 'glass_pane')
    ribbon(g, r, [w for w in W if w[3] in ('east', 'west') and 0 < w[1] < D - 1 and w[1] % 4 != 0], 3, 3, ruin)
    for x in range(-1, L + 1):                                               # колоннада и навес
        for z in range(-6, 0): g.set(x, 2 * FHp + 1, z, 'smooth_stone_slab', type='bottom')
        if x % 4 == 0:
            for y in range(1, 2 * FHp + 1): g.set(x, y, -6, 'sbm:beton')
    for x in range(-2, L + 2):
        for z in range(-8, 0): g.set(x, 0, z, 'sbm:plitka')
    for e in (L // 2 - 4, L // 2 + 4): entrance(g, e, 0, 'north', 'dark_oak_door', ruin)
    for row in range(8):                                                     # зрительный зал в глубине: ряды кресел и сцена
        z = 6 + row
        for x in range(19, L - 2):
            if x in (28, 29): continue
            g.set(x, 1 + row // 3, z, 'red_wool' if r.random() > ruin * .3 else 'air') if False else g.set(x, row // 3 + 1, z, 'dark_oak_stairs', facing='north')
            if row // 3 > 0: g.set(x, row // 3, z, 'sbm:beton')
    for x in range(18, L - 1):
        for z in (D - 5, D - 4, D - 3, D - 2): g.set(x, 1, z, 'dark_oak_planks')
        for y in range(2, 2 * FHp): g.set(x, y, D - 2, 'red_wool' if x % 2 else 'red_concrete')     # занавес
    for z in range(1, D - 1):                                                # перегородка зала
        for y in range(1, top):
            if z not in (4, 5) or y > 2: g.set(17, y, z, 'white_concrete')
    for x in range(2, 16):                                                   # фойе: мусор, кресла
        for z in range(2, D - 2):
            if r.random() < .15 + ruin * .2: g.set(x, 1, z, SH + r.choice(['debris_plaster', 'debris_paper']))
    stair_core(g, 1, 1, 2, FHp)
    parapet(g, W, top + 1)
    s = 'ЭНЕРГЕТИК'; w = text_width(s); letters(g, s, (L - w) // 2, top + 4, 1, 'red_concrete', True)
    for x in range((L - w) // 2, (L + w) // 2, 3):
        for y in range(top + 2, top + 4): g.set(x, y, 2, 'iron_bars')
    overgrow(g, r, W, top, 0, 0, L, D, 1.2)
    return g

def school(seed, ruin=.45):
    """средняя школа № 3: 4 этажа, большие окна классов, коридор вдоль двора, спортзал в пристройке; парты и доски"""
    r = random.Random(seed); g = G(); L, D, floors = 42, 13, 4; top = floors * FH; W = ring(0, 0, L, D)
    ground(g, -2, -3, L + 4, D + 22)
    for (x, z, u, out) in W:
        for y in range(1, top + 1): g.set(x, y, z, 'sbm:beton' if y == 1 else ('sbm:serayapanelgorizontal' if (y - 1) % FH == 2 else 'sbm:serayapanel'))
    hollow(g, 0, 0, L, D, 1, top - 1)
    for f in range(floors + 1): slab_floors(g, 0, 0, L, D, [f * FH])
    for x in range(L):
        for z in range(D): g.set(x, 0, z, 'sbm:plitka')
    for f in range(floors):                                                  # классы на улицу — широкие окна, коридор во двор — узкие
        ribbon(g, r, [w for w in W if w[3] == 'north' and 0 < w[0] < L - 1 and w[0] % 6 != 0], f * FH + 2, f * FH + 3 if f < floors - 1 else f * FH + 2, ruin)
        for (x, z, u, out) in W:
            if out == 'south' and 0 < x < L - 1 and x % 3 == 1: sbm_win(g, r, x, f * FH + 2, z, out, 'sbm:okno_2', ruin)
    entrance(g, 0, D // 2, 'west', 'dark_oak_door', ruin)
    stair_core(g, 1, D - 5, floors, FH)
    for f in range(floors):                                                  # классы: стены, парты рядами, доска
        b = f * FH
        for x in range(6, L - 1, 6):
            for z in range(1, D - 4):
                for y in (b + 1, b + 2): g.set(x, y, z, 'white_concrete')
            for y in (b + 1, b + 2): g.set(x - 3, y, D - 5, 'white_concrete')
        for x in range(4, L - 1):
            for y in (b + 1, b + 2):
                if x % 6 not in (3,): g.set(x, y, D - 5, 'white_concrete')
        for cx in range(6, L - 1, 6):
            g.set(cx - 5, b + 2, 4, 'sbm:doskashkol_1', facing='east') if cx - 5 > 0 else None
            for x in range(cx - 4, cx - 1, 2):
                for z in range(2, D - 6, 2):
                    if r.random() > ruin * .4: g.set(x, b + 1, z, 'sbm:parta_2derevzelen', facing='west')
                    else: g.set(x, b + 1, z, SH + 'debris_paper')
        for x in range(1, L - 1):
            for z in range(D - 4, D - 1):
                if g.get(x, b + 1, z) in (None, 'minecraft:air') and r.random() < .2 + ruin * .2: g.set(x, b + 1, z, SH + r.choice(['debris_plaster', 'debris_paper']))
    sx0, sz0, SL, SD = 26, D, 14, 14                                         # спортзал: пристройка во двор, высокий зал
    WS = ring(sx0, sz0, SL, SD)
    for (x, z, u, out) in WS:
        if z == sz0: continue
        for y in range(1, 8): g.set(x, y, z, 'sbm:beton' if y == 1 else 'sbm:kirpichbely_1')
        if out != 'north' and 3 <= 5 and u % 3 == 1:
            for y in (5, 6): pane(g, x, y, z, out) if r.random() > ruin * .4 else g.set(x, y, z, 'air')
    hollow(g, sx0, sz0 - 1, SL, SD + 1, 1, 7)
    for x in range(sx0 + 1, sx0 + SL - 1):
        for z in range(sz0, sz0 + SD - 1): g.set(x, 0, z, 'spruce_planks'); g.set(x, 8, z, 'sbm:beton')
    for z in (sz0 + 1, sz0 + SD - 2):                                         # баскетбольные щиты
        g.set(sx0 + SL // 2, 4, z, 'white_concrete'); g.set(sx0 + SL // 2, 3, z + (1 if z == sz0 + 1 else -1), 'chain', axis='y')
    for y in (1, 2): g.set(sx0 + 2, y, sz0, 'air')                            # проход в спортзал
    parapet(g, W, top + 1)
    for x in range(1, 10):                                                   # двор: спортплощадка
        for z in range(D + 2, D + 18): g.set(x, 0, z, 'red_concrete_powder' if (x + z) % 9 else 'gravel')
    overgrow(g, r, W, top, 0, 0, L, D, 1.3)
    return g

def kindergarten(seed, ruin=.5):
    """детсад «Золотой ключик»: два двухэтажных корпуса с переходом, кроватки, горки и качели во дворе, забор"""
    r = random.Random(seed); g = G(); FHk, floors = 3, 2; top = floors * FHk
    blocks = [(0, 0, 14, 10), (20, 0, 14, 10)]
    ground(g, -4, -4, 42, 30)
    for (x0, z0, L, D) in blocks:
        W = ring(x0, z0, L, D)
        for (x, z, u, out) in W:
            for y in range(1, top + 1): g.set(x, y, z, 'sbm:beton' if y == 1 else 'sbm:kirpichbely_1')
        hollow(g, x0, z0, L, D, 1, top - 1)
        for f in range(floors + 1): slab_floors(g, x0, z0, L, D, [f * FHk])
        for x in range(x0, x0 + L):
            for z in range(z0, z0 + D): g.set(x, 0, z, 'sbm:plitka')
        for (x, z, u, out) in W:
            if u % 3 == 1 and not (x in (x0, x0 + L - 1) and z in (z0, z0 + D - 1)):
                for f in range(floors): sbm_win(g, r, x, f * FHk + 2, z, out, 'sbm:okno_2', ruin)
        stair_core(g, x0 + 1, z0 + 1, floors, FHk)
        for f in range(floors):                                              # спальни: ряды кроваток, игровые: столики
            b = f * FHk
            for x in range(x0 + 5, x0 + L - 1, 2):
                for z in range(z0 + 2, z0 + D - 1, 2):
                    if r.random() > ruin * .4: g.set(x, b + 1, z, 'sbm:krovat1' if f == 1 else r.choice(['sbm:stol', 'sbm:stul']), facing='north')
                    else: g.set(x, b + 1, z, SH + 'debris_paper')
        parapet(g, W, top + 1)
        overgrow(g, r, W, top, x0, z0, L, D, 1.5)
    for x in range(14, 20):                                                  # переход между корпусами
        for z in (3, 4, 5, 6):
            g.set(x, 0, z, 'sbm:plitka'); g.set(x, FHk, z, 'sbm:beton')
            for y in (1, 2):
                if z in (3, 6): pane(g, x, y, z, 'north') if r.random() > ruin * .4 else g.set(x, y, z, 'air')
                else: g.air(x, y, z)
    for (x, y) in ((13, 1), (13, 2), (20, 1), (20, 2)):
        for z in (4, 5): g.set(x, y, z, 'air')
    entrance(g, 7, 0, 'north', 'dark_oak_door', ruin)
    for (px, pz) in ((4, 15), (12, 17), (22, 15), (28, 19)):                 # площадки: горки, качели, песочницы, теневые навесы
        g.set(px, 1, pz, 'sbm:gorka', facing='east'); g.set(px + 3, 1, pz + 2, 'sbm:kachel', facing='north')
        g.set(px + 1, 1, pz + 4, 'sbm:pesochnitsabortik', facing='north'); g.set(px + 2, 1, pz + 4, 'sbm:pesochnitsabortik', facing='north')
        for x in range(px + 1, px + 3): g.set(x, 0, pz + 5, 'sand')
    for x in range(-3, 38):                                                  # забор
        for z in (-3, 26):
            if x % 9: g.set(x, 1, z, 'iron_bars')
    for z in range(-3, 27):
        for x in (-3, 38):
            if z % 9: g.set(x, 1, z, 'iron_bars')
    for _ in range(6):                                                       # деревья во дворе
        tree(g, r, r.randint(0, 34), r.randint(12, 24), 1, 'birch')
    return g

def cafe(seed, ruin=.4):
    """кафе «Припять» на набережной: одноэтажный павильон, фасад из цветных витражей, бетонный козырёк, терраса, вывеска"""
    r = random.Random(seed); g = G(); L, D, Hc = 28, 12, 4; W = ring(0, 0, L, D)
    ground(g, -2, -6, L + 4, D + 8)
    for (x, z, u, out) in W:
        for y in range(1, Hc + 1): g.set(x, y, z, 'sbm:beton' if y == 1 else 'sbm:belayaplitka')
    hollow(g, 0, 0, L, D, 1, Hc)
    for x in range(-2, L + 2):
        for z in range(-5, D + 1): g.set(x, Hc + 1, z, 'smooth_stone_slab', type='bottom') if (x < 0 or x >= L or z < 0 or z >= D) else g.set(x, Hc + 1, z, 'sbm:beton')
    for x in range(L):
        for z in range(D): g.set(x, 0, z, 'sbm:plitka')
    cols = ['orange', 'yellow', 'red', 'light_blue', 'lime', 'blue', 'purple']
    for (x, z, u, out) in W:                                                 # витражи: цветной узор по всему фасаду и торцам
        if out == 'south' or x in (0, L - 1) and z in (0, D - 1): continue
        for y in range(2, Hc + 1):
            if x % 4 == 0 and out == 'north': g.set(x, y, z, 'black_concrete'); continue
            if r.random() < ruin * .35: g.set(x, y, z, 'air'); continue
            c = cols[(x // 2 + y + (x * y) % 3) % len(cols)]
            pane(g, x, y, z, out, f'{c}_stained_glass_pane')
    entrance(g, L // 2, 0, 'north', 'dark_oak_door', ruin)
    for x in range(2, L - 2, 3):                                             # столики со стульями
        for z in range(3, D - 3, 3):
            if r.random() > ruin * .3:
                g.set(x, 1, z, 'sbm:stol', facing='north'); g.set(x + 1, 1, z, 'sbm:stul', facing='west')
            else: g.set(x, 1, z, SH + 'debris_plaster')
    for x in range(1, 8): g.set(x, 1, D - 2, 'sbm:tumba', facing='north')     # барная стойка
    for x in range(-2, L + 2):                                               # терраса к реке
        for z in range(-5, 0): g.set(x, 0, z, 'spruce_planks')
        if x % 3 == 0: g.set(x, 1, -5, 'spruce_fence')
    s = 'ПРИПЯТЬ'; w = text_width(s); letters(g, s, (L - w) // 2, Hc + 3, 1, 'red_concrete', True)
    overgrow(g, r, W, Hc + 1, 0, 0, L, D, 1.0)
    return g

BUILDINGS = {   # id: (функция, название)
    'pr_tower16': (lambda: tower16(161), 'Припять: 16-этажка «Фудзияма» с гербом на крыше'),
    'pr_nine': (lambda: nine(91), 'Припять: 9-этажка с лозунгом «Хай буде атом робітником…»'),
    'pr_five': (lambda: five(51), 'Припять: кирпичная 5-этажка'),
    'pr_hotel': (lambda: hotel(71), 'Припять: гостиница «Полесье»'),
    'pr_palace': (lambda: palace(81), 'Припять: ДК «Энергетик»'),
    'pr_school': (lambda: school(31), 'Припять: средняя школа № 3'),
    'pr_kinder': (lambda: kindergarten(21), 'Припять: детсад «Золотой ключик»'),
    'pr_cafe': (lambda: cafe(11), 'Припять: кафе «Припять» с витражами'),
}
