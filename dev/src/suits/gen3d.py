# Костюмы Зоны: 3D-детали + нарисованные текстуры под модель игрока.
# Текстура 128x128 единиц (x2 = 256px). База (0..64) — обычная развёртка скина.
import numpy as np, json, os, sys
from PIL import Image
S = 4; N = 128 * S
OUT = os.path.expanduser('~/w/suits/out3d'); os.makedirs(OUT + '/suit', exist_ok=True); os.makedirs(OUT + '/npc', exist_ok=True); os.makedirs(OUT + '/item', exist_ok=True)

# ---------- геометрия: (имя, родитель, u, v, x, y, z, w, h, d, раздув) — дублируется в Java
PARTS = [
 ('hood','head',64,0,-4,-8,-4,8,8,8,0.75),
 ('helmet','head',96,0,-4,-9,-4,8,4,8,0.7),
 ('sphere','head',64,16,-4,-8,-4,8,8,8,1.3),
 ('snout','head',96,12,-2.5,-4.5,-5.6,5,4,2,0.0),
 ('filter','head',110,12,-1.5,-3.5,-7.4,3,3,2,0.0),
 ('lens_r','head',72,52,-3.6,-5.2,-4.9,2,2,1,0.0),
 ('lens_l','head',78,52,1.6,-5.2,-4.9,2,2,1,0.0),
 ('vest','body',96,18,-4,0,-2,8,12,4,0.6),
 ('pouch','body',64,32,-3.5,7,-3.6,7,3,1,0.0),
 ('pack','body',64,36,-3.5,0.5,2.7,7,9,3,0.0),
 ('tank','body',84,36,-3,-1.5,2.6,6,11,4,0.0),
 ('pad_r','right_arm',104,36,-4,-3,-2.5,5,3,5,0.12),
 ('pad_l','left_arm',104,44,-1,-3,-2.5,5,3,5,0.12),
 ('knee_r','right_leg',64,48,-2,4,-2.9,4,3,1,0.0),
 ('knee_l','left_leg',74,48,-2,4,-2.9,4,3,1,0.0),
 ('thigh','right_leg',64,52,-3.3,1,-1.5,1,3,3,0.0),
 ('coat_r','right_leg',64,64,-2,0,-2,4,9,4,0.55),
 ('coat_l','left_leg',80,64,-2,0,-2,4,9,4,0.55),
]
BASE = [('head','head',0,0,-4,-8,-4,8,8,8,0.27),('body','body',16,16,-4,0,-2,8,12,4,0.27),
 ('right_arm','right_arm',40,16,-3,-2,-2,4,12,4,0.27),('left_arm','left_arm',32,48,-1,-2,-2,4,12,4,0.27),
 ('right_leg','right_leg',0,16,-2,0,-2,4,12,4,0.27),('left_leg','left_leg',16,48,-2,0,-2,4,12,4,0.27)]
OVL = [('hat','head',32,0,-4,-8,-4,8,8,8,0.5),('jacket','body',16,32,-4,0,-2,8,12,4,0.25),('rp','right_leg',0,32,-2,0,-2,4,12,4,0.25),('lp','left_leg',0,48,-2,0,-2,4,12,4,0.25)]
PIV = {'head':(0,0,0),'body':(0,0,0),'right_arm':(-5,2,0),'left_arm':(5,2,0),'right_leg':(-1.9,12,0),'left_leg':(1.9,12,0)}

def faces(u, v, w, h, d):
    return dict(top=(u+d,v,w,d), bottom=(u+d+w,v,w,d), right=(u,v+d,d,h), front=(u+d,v+d,w,h), left=(u+d+w,v+d,d,h), back=(u+2*d+w,v+d,w,h))
PD = {p[0]: p for p in PARTS + BASE}
def F(part): p = PD[part]; return faces(p[2], p[3], p[7], p[8], p[9])

def C(h): return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], float)
def mix(a, b, t): return a * (1 - t) + b * t
def dk(c, k): return c * k

# ---------- холст
class Tex:
    def __init__(s, seed):
        s.a = np.zeros((N, N, 4)); s.r = np.random.default_rng(seed); s.faces = []
        s.noise = np.kron(s.r.normal(0, 1, (N // 2, N // 2)), np.ones((2, 2))) * 0.7 + s.r.normal(0, 0.45, (N, N))
    def px(s, R, x0, y0, x1, y1):
        u, v, w, h = R
        X0 = int(round((u + max(0, x0)) * S)); X1 = int(round((u + min(w, x1)) * S))
        Y0 = int(round((v + max(0, y0)) * S)); Y1 = int(round((v + min(h, y1)) * S))
        return X0, Y0, X1, Y1
    def rect(s, R, x0, y0, x1, y1, col, pat=None, nz=5, a=1):
        X0, Y0, X1, Y1 = s.px(R, x0, y0, x1, y1)
        if X1 <= X0 or Y1 <= Y0: return
        if a == 0: s.a[Y0:Y1, X0:X1] = 0; return
        if pat is not None: c = pat[Y0:Y1, X0:X1].copy()
        else: c = np.broadcast_to(np.array(col, float), (Y1-Y0, X1-X0, 3)).copy()
        c += s.noise[Y0:Y1, X0:X1, None] * nz
        s.a[Y0:Y1, X0:X1, :3] = c; s.a[Y0:Y1, X0:X1, 3] = 255
    def face(s, R, col, pat=None, nz=5):
        s.rect(R, 0, 0, R[2], R[3], col, pat, nz); s.faces.append(R)
    def mul(s, R, x0, y0, x1, y1, k):
        X0, Y0, X1, Y1 = s.px(R, x0, y0, x1, y1); s.a[Y0:Y1, X0:X1, :3] *= k
    def dot(s, R, x, y, col):  # одиночный пиксель (в px внутри грани)
        u, v, w, h = R; X = int(u*S + x); Y = int(v*S + y)
        s.a[Y, X, :3] = col; s.a[Y, X, 3] = 255
    def clear(s, R, x0=0, y0=0, x1=99, y1=99): s.rect(R, x0, y0, x1, y1, None, a=0)
    def finish(s):
        # контур граней — «объёмный» пиксель-арт
        for R in s.faces:
            X0, Y0, X1, Y1 = s.px(R, 0, 0, R[2], R[3])
            for (sl) in [(slice(Y0, Y0+1), slice(X0, X1)), (slice(Y1-1, Y1), slice(X0, X1)), (slice(Y0, Y1), slice(X0, X0+1)), (slice(Y0, Y1), slice(X1-1, X1))]:
                s.a[sl][..., :3] *= 0.86
        s.a[..., :3] = np.clip(s.a[..., :3], 0, 255)
        return Image.fromarray(s.a.astype(np.uint8), 'RGBA')

# ---------- камуфляж (глобальные поля по всей текстуре)
def field(r, cell):
    cell = cell * S // 2
    g = r.random((N // cell + 2, N // cell + 2))
    im = Image.fromarray((g * 255).astype(np.uint8)).resize(((N // cell + 2) * cell, (N // cell + 2) * cell), Image.BILINEAR)
    return np.asarray(im)[:N, :N] / 255.0
def camo(r, kind, cols):
    cols = [np.array(c, float) for c in cols]
    out = np.zeros((N, N, 3)); out[:] = cols[0]
    if kind == 'wood':
        f1, f2 = field(r, 7), field(r, 5)
        out[f1 > 0.58] = cols[1]; out[f2 > 0.66] = cols[2]
        if len(cols) > 3: out[(f1 < 0.28) & (f2 < 0.4)] = cols[3]
    elif kind == 'digi':
        for i, c in enumerate(cols[1:]):
            g = r.random((N // 2, N // 2)) ; f = field(r, 6)
            g = r.random((N // S, N // S))
            m = (np.kron(g, np.ones((S, S))) * 0.35 + f * 0.65) > 0.6 + i * 0.03
            out[m] = c
    elif kind == 'flora':
        f1, f2 = field(r, 4), field(r, 9)
        out[(f1 > 0.6) & (f2 > 0.35)] = cols[1]; out[(f1 < 0.33)] = cols[2]
        if len(cols) > 3: out[(f2 > 0.72) & (f1 < 0.5)] = cols[3]
    return out

# ---------- спецификации
P = dict(olive=C('4b5534'), olive2=C('5f6a3c'), green=C('3f4f2c'), dgreen=C('2c3820'), brown=C('5a4030'), leather=C('4a3426'),
         dleather=C('2e231c'), black=C('2a2b2d'), black2=C('37393c'), navy=C('283655'), navy2=C('34466c'), blue=C('2f4f9a'),
         grey=C('6c6f70'), lgrey=C('a3a7a6'), white=C('d4d6d2'), red=C('8e2224'), orange=C('d8722a'), lime=C('63b234'),
         sky=C('9ccbe0'), khaki=C('8a7d5a'), tan=C('6f6044'), jeans=C('2d3446'), rubber=C('2c2e2c'), steel=C('7d8487'))

def S_(**k): return k
SPEC = {
 'loner_1': S_(main=P['olive'], camo=('wood', [P['olive'], P['brown'], P['dgreen']]), pants=None, head='hood', hoodc=P['tan'], mask=True, straps=True, gear='pouch knee'),
 'loner_2': S_(main=P['lgrey'], camo=('wood', [P['lgrey'], P['white'], P['grey'], C('3c3f42')]), head='hood', hoodc=P['lgrey'], mask=True, armor=P['grey'], gear='vest pouch pad knee thigh'),
 'loner_3': S_(main=P['green'], camo=None, head='hood', hoodc=P['olive2'], mask=True, armor=P['olive'], gear='vest pouch knee'),
 'loner_4': S_(main=P['olive2'], camo=('wood', [P['olive2'], P['olive'], P['dgreen']]), head='hood', hoodc=P['olive'], mask=True, straps=True, gear='pack knee'),
 'loner_5': S_(main=P['green'], camo=('wood', [P['green'], P['olive2'], P['dgreen'], P['brown']]), head='hood', hoodc=P['green'], mask=True, armor=P['dgreen'], gear='vest pouch knee thigh'),
 'loner_6': S_(main=P['brown'], camo=('wood', [P['brown'], P['olive'], P['dgreen']]), head='hood', hoodc=P['brown'], mask=True, lens=C('b03a2e'), armor=P['leather'], gear='vest pack knee'),
 'loner_7': S_(main=P['olive'], camo=('flora', [P['olive'], P['olive2'], P['dgreen']]), head='hood', hoodc=P['dgreen'], mask=True, straps=True, armor=P['dgreen'], gear='pouch pack knee'),
 'bandit_1': S_(main=P['leather'], pants=P['jeans'], head='hood', hoodc=P['leather'], mask=True, coat=True, gear='coat'),
 'bandit_2': S_(main=P['dleather'], pants=P['jeans'], head='hood', hoodc=P['dleather'], mask=True, collar=True, gear=''),
 'bandit_3': S_(main=P['blue'], pants=P['blue'], head='hood', hoodc=P['blue'], mask=True, stripes=True, zipw=True, gear=''),
 'bandit_4': S_(main=P['black'], pants=P['black2'], head='hood', hoodc=P['black'], mask=True, lens=C('b0302a'), armor=P['black2'], gear='vest pouch pad knee'),
 'bandit_5': S_(main=P['brown'], pants=P['jeans'], head='hood', hoodc=P['brown'], mask=True, coat=True, gear='coat'),
 'bandit_6': S_(main=P['black'], pants=P['black'], head='hood', hoodc=P['black'], mask=True, coat=True, stripes=True, gear='coat'),
 'duty_1': S_(main=P['olive'], camo=('wood', [P['olive'], P['brown'], P['dgreen'], C('8b8458')]), head='helmet', helmc=P['olive2'], mask=True, armor=P['olive'], patch='ua', gear='vest pouch pad knee'),
 'duty_2': S_(main=P['black'], head='helmet', helmc=P['black2'], mask=True, armor=P['black2'], patch='ua', gear='vest pouch pad knee thigh'),
 'duty_3': S_(main=P['black2'], head='helmet', helmc=P['black'], mask=True, armor=P['black'], patch='ua', gear='vest pouch pack knee'),
 'duty_4': S_(main=P['olive2'], camo=('digi', [C('8f9473'), C('5e6644'), C('3c4430'), C('b5b394')]), head='helmet', helmc=C('6d7150'), mask=True, armor=C('5e6644'), patch='ua', gear='vest pouch knee'),
 'heavy_1': S_(main=P['grey'], camo=('digi', [P['grey'], P['black2'], C('4a4d50')]), head='helmet', helmc=P['black2'], mask=True, armor=P['black2'], heavy=True, gear='vest pouch pad knee thigh'),
 'merc_1': S_(main=P['navy'], head='hood', hoodc=P['navy'], mask=True, armor=P['navy2'], gear='vest pouch knee'),
 'merc_2': S_(main=P['navy'], head='helmet', helmc=P['navy'], mask=True, armor=P['navy2'], heavy=True, gear='vest pouch pad knee'),
 'merc_3': S_(main=P['black'], sleeves=P['red'], head='hood', hoodc=P['black'], mask=True, lens=C('c8302a'), armor=P['black2'], gear='vest knee'),
 'merc_4': S_(main=P['olive2'], camo=('flora', [P['olive2'], C('7d8a3e'), P['dgreen'], C('9a8a4e')]), head='helmet', helmc=P['olive'], mask=True, armor=P['olive'], patch='ua', gear='vest pouch thigh'),
 'military_1': S_(main=P['navy'], head='helmet', helmc=P['navy'], mask=True, armor=P['navy2'], label=True, patch='ua', gear='vest pouch knee'),
 'military_2': S_(main=P['navy'], camo=('digi', [P['navy'], P['navy2'], C('1e2742')]), head='helmet', helmc=P['navy'], mask=True, armor=P['navy2'], heavy=True, gear='vest pad knee'),
 'military_3': S_(main=P['olive'], camo=('digi', [P['olive'], P['dgreen'], C('6c7a46')]), head='helmet', helmc=P['olive2'], mask=True, armor=P['dgreen'], heavy=True, gear='vest pouch pad knee'),
 'military_4': S_(main=P['olive2'], camo=('digi', [P['olive2'], C('3c5a2a'), C('8a9450'), P['dgreen']]), head='helmet', helmc=P['olive2'], mask=True, armor=C('4a5a30'), patch='ua', gear='vest pouch pack knee'),
 'monolith_1': S_(main=P['lgrey'], camo=('wood', [P['lgrey'], P['white'], C('4c5258'), P['grey']]), head='helmet', helmc=P['grey'], mask=True, lens=C('7fb8d8'), armor=P['grey'], heavy=True, gear='vest pouch pad knee'),
 'sci_guard_1': S_(main=P['olive'], camo=('flora', [P['olive'], P['olive2'], P['dgreen'], C('7f7a46')]), head='helmet', helmc=P['olive2'], mask=True, armor=P['olive'], gear='vest pouch knee thigh'),
 'sci_guard_2': S_(main=P['olive2'], camo=('flora', [P['olive2'], C('7d8a3e'), P['dgreen']]), head='helmet', helmc=P['olive'], mask=True, armor=P['olive'], gear='vest pouch pack knee'),
 'sci_guard_3': S_(main=P['olive'], camo=('flora', [P['olive'], P['olive2'], P['dgreen']]), head='helmet', helmc=P['olive2'], mask=True, armor=P['steel'], heavy=True, exo=True, gear='vest pouch pad knee'),
 'sci_guard_4': S_(main=P['olive'], camo=('flora', [P['olive'], C('6f7c38'), P['dgreen'], C('8f8650')]), head='helmet', helmc=P['olive2'], mask=True, armor=P['olive'], heavy=True, gear='vest pouch pad knee'),
 'ssp_orange': S_(main=P['orange'], head='sphere', helmc=P['orange'], hazmat=True, tankc=P['grey'], gear='tank'),
 'ssp_green': S_(main=P['lime'], head='sphere', helmc=P['lime'], hazmat=True, tankc=C('d0a63a'), gear='tank'),
 'ssp_blue': S_(main=P['sky'], head='sphere', helmc=P['sky'], hazmat=True, tankc=P['lgrey'], gear='tank'),
 'ssp_grey': S_(main=P['grey'], camo=('digi', [P['grey'], C('4e5356'), P['lgrey']]), head='sphere', helmc=P['grey'], hazmat=True, tankc=P['black2'], gear='tank'),
}
# NPC-скины с лицами (без 3D-деталей, детали в слоях скина)
FACES = {
 'duty_officer': S_(main=P['leather'], pants=None, pcamo=('wood', [P['olive'], P['brown'], P['dgreen']]), skin=C('c89474'), hair=C('3a2a20'), beard=C('4a3626'), beret=P['red'], patch='ua', boots=P['black']),
 'civ_1': S_(main=C('b8ad8c'), pants=C('a99f80'), skin=C('d0a080'), hair=C('5a5a54'), shirt=C('ddd6c0'), boots=C('4a3a2c')),
 'civ_2': S_(main=P['sky'], pants=C('3d4f6c'), skin=C('d0a080'), hood=P['sky'], respir=True, hair=C('3a2a20'), boots=C('4a3a2c')),
 'monolith_priest': S_(main=P['leather'], pants=P['jeans'], skin=C('c08a6a'), hood=C('9a8a6a'), beard=C('3a2c22'), hair=C('3a2c22'), shirt=C('6a7a5a'), boots=P['black']),
 'monolith_officer': S_(main=P['black2'], pcamo=('wood', [P['brown'], P['olive'], P['dgreen']]), skin=C('c08a6a'), hair=C('2a201a'), beard=C('2a201a'), beret=P['red'], patch='ua', collarc=C('a0522d'), boots=P['black']),
 'scientist_1': S_(main=C('e6e8e4'), coat=True, pants=C('2a2c2e'), skin=C('d0a080'), hair=C('4a3020'), glasses=C('3aa0a0'), shirt=C('5c6b4a'), boots=P['black']),
 'scientist_2': S_(main=C('e6e8e4'), coat=True, pants=C('2a2c2e'), skin=C('d4a888'), hair=C('dcdcd8'), beard=C('c8c8c4'), glasses=C('3aa0a0'), shirt=C('5a6e8a'), boots=P['black'], pack=True),
}

# ---------- рисование частей
def lens_col(sp): return sp.get('lens', C('6fa8c8'))

def paint_mask_face(t, R, sp):
    t.face(R, P['rubber'], nz=3)
    for yy in (1.2, 2.0, 6.8, 7.4): t.rect(R, 0.5, yy, 7.5, yy + 0.2, C('222322'), nz=1)
    for x0 in (0.6, 4.6):  # глазницы под 3D-линзами
        t.rect(R, x0, 2.8, x0 + 2.8, 5.8, C('141514'), nz=1)

LENS = (96, 64, 8, 8); FCAP = (104, 64, 8, 8); LRIM = (112, 64, 12, 2); FSIDE = (96, 72, 30, 3)

def _grid(R):
    u, v, w, h = R
    X0, Y0 = int(u * S), int(v * S); X1, Y1 = int((u + w) * S), int((v + h) * S)
    yy, xx = np.mgrid[Y0:Y1, X0:X1]
    return (slice(Y0, Y1), slice(X0, X1)), (xx - X0 + .5) / S, (yy - Y0 + .5) / S

def paint_round(t, sp):
    lc = lens_col(sp)
    # стекло линзы: круг 8x8 ед. — оправа, уплотнитель, стекло с отражением неба и бликом
    sl, x, y = _grid(LENS)
    dx, dy = x - 4, y - 4; r = np.hypot(dx, dy)
    a = t.a[sl]; a[...] = 0
    rim = r < 4.0; a[rim, 3] = 255
    metal = np.array([62, 64, 60.]) + (-dy / 4)[..., None] * 28
    a[rim, :3] = metal[rim]
    seal = (r < 3.45); a[seal, :3] = [24, 25, 24]
    gl = r < 3.15
    ky = (y / 8)[..., None]
    sky = np.array([150, 175, 185.]); glass = mix(mix(lc, sky, 0.35), dk(lc, .35), ky)
    glass = glass * (1 - 0.45 * (r / 3.15)[..., None] ** 2)
    a[gl, :3] = glass[gl]
    # отражение горизонта — светлая полоса по верхней трети
    band = gl & (np.abs(dy + 1.2 + 0.08 * dx ** 2) < 0.35); a[band, :3] = mix(a[band, :3], sky, .35)
    hl = gl & (((dx + 1.25) / 1.05) ** 2 + ((dy + 1.35) / 0.55) ** 2 < 1); a[hl, :3] = mix(a[hl, :3], np.array([235, 245, 248.]), .85)
    hl2 = gl & (np.hypot(dx - 1.5, dy - 1.6) < 0.38); a[hl2, :3] = mix(a[hl2, :3], np.array([220, 235, 240.]), .6)
    # боковина оправы
    t.rect(LRIM, 0, 0, 12, 2, C('3c3e3a'), nz=3); t.rect(LRIM, 0, 0, 12, 0.5, C('5a5c56'), nz=2)
    # крышка фильтра: металл с кольцами и отверстиями
    sl, x, y = _grid(FCAP); dx, dy = x - 4, y - 4; r = np.hypot(dx, dy)
    a = t.a[sl]; a[...] = 0; fc = sp.get('filterc', C('4f5539'))
    cap = r < 4.0; a[cap, 3] = 255
    a[cap, :3] = (fc + (-dy / 4)[..., None] * 18)[cap]
    a[(r > 3.3) & (r < 3.6), :3] *= 0.6
    a[(r > 2.3) & (r < 2.55), :3] *= 0.65
    holes = (r < 2.2) & ((np.floor(x * 2.2) + np.floor(y * 2.2)) % 2 == 0) & (((x * 2.2) % 1 > .3) & ((y * 2.2) % 1 > .3))
    a[r < 2.3, :3] = dk(fc, .75); a[holes, :3] = [18, 18, 16]
    # боковина фильтра — рифлёная
    t.rect(FSIDE, 0, 0, 30, 3, fc, nz=4)
    for i in range(30): t.rect(FSIDE, i + 0.75, 0.3, i + 1, 2.7, dk(fc, .6), nz=0)
    t.rect(FSIDE, 0, 0, 30, 0.35, dk(fc, 1.25), nz=0); t.rect(FSIDE, 0, 2.65, 30, 3, dk(fc, .5), nz=0)

def paint_lens(t, part, sp):
    f = F(part); lc = lens_col(sp)
    for k in ('top', 'bottom', 'left', 'right', 'back'): t.face(f[k], C('202120'), nz=2)
    t.face(f['front'], lc, nz=6); t.rect(f['front'], 0, 0, 1, 1, mix(lc, C('ffffff'), .7), nz=0)

def paint_cloth(t, R, sp, col=None, region='main'):
    pat = sp.get('_pat') if (col is None and sp.get('_pat') is not None) else None
    t.face(R, col if col is not None else sp['main'], pat)

def paint_suit(t, sp, npc=False):
    g = set(sp.get('gear', '').split())
    main = sp['main']; pants = sp.get('pants'); sleeves = sp.get('sleeves')
    boots = sp.get('boots', C('1e1d1c')); glove = C('232323') if not sp.get('hazmat') else dk(main, 0.55)
    if sp.get('hazmat'): boots = C('2a2a2a')
    # тело
    fb = F('body')
    for k, R in fb.items(): paint_cloth(t, R, sp)
    fr = fb['front']
    t.rect(fr, 0, 0, 8, 0.6, dk(main, .7), nz=2)                      # ворот
    if sp.get('coat'):
        t.rect(fr, 3.6, 0, 4.4, 12, dk(main, .6), nz=2)               # разрез плаща
        t.rect(fr, 2.6, 0, 3.6, 3, dk(main, .8)); t.rect(fr, 4.4, 0, 5.4, 3, dk(main, .8))
        t.rect(fr, 0, 7.5, 8, 8.5, dk(main, .55), nz=2); t.rect(fr, 3.5, 7.5, 4.5, 8.5, C('9a8a5a'), nz=2)
        for k in ('back', 'left', 'right'): t.rect(fb[k], 0, 7.5, 9, 8.5, dk(main, .55), nz=2)
    else:
        zc = C('d8d8d8') if sp.get('zipw') else dk(main, .55)
        t.rect(fr, 3.75, 0.5, 4.25, 10, zc, nz=1)                       # молния
        if not sp.get('hazmat'):
            t.rect(fr, 0.8, 2, 3, 4, dk(main, .82)); t.rect(fr, 5, 2, 7.2, 4, dk(main, .82))  # нагрудные карманы
            t.rect(fr, 0.8, 2, 3, 2.5, dk(main, .65)); t.rect(fr, 5, 2, 7.2, 2.5, dk(main, .65))
        t.rect(fr, 0, 10, 8, 11, C('2b231c') if not sp.get('hazmat') else dk(main, .6), nz=2)  # ремень
        t.rect(fr, 3.4, 10, 4.6, 11, C('8a8a7a'), nz=1)
        for k in ('back', 'left', 'right'): t.rect(fb[k], 0, 10, 9, 11, C('2b231c') if not sp.get('hazmat') else dk(main, .6), nz=2)
    if sp.get('collar'): t.rect(fr, 0, 0, 8, 1.4, C('5a4636'), nz=4)
    if sp.get('collarc') is not None: t.rect(fr, 1.5, 0, 6.5, 1.5, sp['collarc'], nz=3)
    if sp.get('shirt') is not None and not sp.get('respir'):
        t.rect(fr, 3, 0, 5, 5 if sp.get('coat') else 3, sp['shirt'], nz=3)
        if sp.get('coat'): t.rect(fr, 3.8, 0.4, 4.2, 4.5, C('2a2a2a'), nz=1)
    if sp.get('straps'):
        for i in range(10):
            y = 0.6 + i * 0.95
            t.rect(fr, 0.4 + i * 0.72, y, 1.6 + i * 0.72, y + 0.95, C('3a3020'), nz=3)
            t.rect(fr, 6.4 - i * 0.72, y, 7.6 - i * 0.72, y + 0.95, C('3a3020'), nz=3)
        t.rect(fb['back'], 1, 0, 2, 10, C('3a3020')); t.rect(fb['back'], 6, 0, 7, 10, C('3a3020'))
    if sp.get('label'):
        t.rect(fb['back'], 1, 2, 7, 3.5, C('c8c8c0'), nz=2)
        for i in range(6): t.rect(fb['back'], 1.4 + i * 0.95, 2.4, 1.9 + i * 0.95, 3.1, P['navy'], nz=0)
    if sp.get('pack'):  # рюкзак у профессора — нарисован на спине
        t.rect(fb['back'], 1, 1, 7, 10, C('6a6c6a'), nz=4); t.rect(fb['back'], 1, 1, 7, 3, C('555755'))
    # руки
    for arm, outer in (('right_arm', 'right'), ('left_arm', 'left')):
        fa = F(arm)
        for k, R in fa.items():
            paint_cloth(t, R, sp, sleeves)
            if k not in ('top', 'bottom'):
                t.rect(R, 0, 10, 4, 12, glove, nz=3); t.rect(R, 0, 9.5, 4, 10, dk(sleeves if sleeves is not None else main, .6), nz=2)
                if sp.get('stripes') and k == outer: t.rect(R, 1.5, 0, 2.5, 9.5, C('e0e0e0'), nz=2)
                if sp.get('exo') and arm == 'right_arm':
                    t.rect(R, 0, 0, 4, 9.5, P['steel'], nz=6); t.rect(R, 0, 4.5, 4, 5.2, C('3a3d40'))
        t.rect(fa['bottom'], 0, 0, 4, 4, glove, nz=2)
        if sp.get('patch') == 'ua':
            t.rect(fa[outer], 0.8, 1.2, 3.2, 2.2, C('2a5cc0'), nz=1); t.rect(fa[outer], 0.8, 2.2, 3.2, 3.2, C('e8c020'), nz=1)
    # ноги
    pc = pants
    for leg, outer in (('right_leg', 'right'), ('left_leg', 'left')):
        fl = F(leg)
        for k, R in fl.items():
            if sp.get('pcamo'):
                t.face(R, None, sp['_ppat'])
            else: paint_cloth(t, R, sp, pc)
            if k not in ('top', 'bottom'):
                t.rect(R, 0, 9, 4, 12, boots, nz=3); t.rect(R, 0, 11.4, 4, 12, dk(boots, .6) if not sp.get('stripes') else C('d0d0d0'), nz=1)
                t.rect(R, 0, 9, 4, 9.4, dk(boots, 1.4), nz=1)
                if sp.get('stripes') and k == outer: t.rect(R, 1.5, 0, 2.5, 9, C('e0e0e0'), nz=2)
            if k == 'front' and not sp.get('hazmat') and not sp.get('coat') and pc is None:
                t.rect(R, 0.3, 4, 3.7, 6.5, dk(sp['main'] if pc is None else pc, .85))  # карман-колено
        t.face(fl['bottom'], dk(boots, .5), nz=1)
    # голова (база)
    fh = F('head')
    if npc and sp.get('skin') is not None:
        paint_face(t, fh, sp)
    elif sp.get('head') == 'sphere':
        for k, R in fh.items(): t.face(R, C('1c1c1c'), nz=2)
    else:
        for k, R in fh.items(): t.face(R, P['rubber'], nz=3)
        paint_mask_face(t, fh['front'], sp)
    # ---- 3D-детали
    if npc: return
    h = sp.get('head')
    if h == 'hood':
        hc = sp.get('hoodc', main); f = F('hood')
        for k, R in f.items(): t.face(R, hc, sp.get('_pat') if hc is main else None)
        t.clear(f['bottom'])
        t.clear(f['front'], 1.2, 1.6, 6.8, 8)
        t.rect(f['front'], 1.2, 1.6, 6.8, 2.1, dk(hc, .55))
        t.rect(f['back'], 3.7, 0, 4.3, 8, dk(hc, .75))  # шов
    if h == 'helmet':
        hc = sp['helmc']; f = F('helmet')
        for k, R in f.items(): t.face(R, hc, nz=4)
        t.clear(f['bottom'])
        for k in ('front', 'left', 'right', 'back'): t.rect(f[k], 0, 3.2, 9, 4, dk(hc, .6), nz=2)
        t.rect(f['front'], 2.5, 0.8, 5.5, 2.2, dk(hc, .75))  # крепление ПНВ
        t.rect(f['left'], 1, 1.2, 7, 2.2, dk(hc, .8)); t.rect(f['right'], 1, 1.2, 7, 2.2, dk(hc, .8))
    if h == 'sphere':
        hc = sp['helmc']; f = F('sphere')
        for k, R in f.items(): t.face(R, hc, sp.get('_pat'))
        t.clear(f['bottom'])
        gl = C('a8d4e6')
        t.rect(f['front'], 0.8, 0.8, 7.2, 7.2, dk(gl, .8), nz=2); t.rect(f['front'], 1.2, 1.2, 6.8, 6.8, gl, nz=4)
        t.rect(f['front'], 1.6, 1.6, 3.2, 2.4, C('eaf6fb'), nz=0); t.rect(f['front'], 1.6, 2.4, 2.2, 3.6, C('eaf6fb'), nz=0)
        for k in ('left', 'right'): t.rect(f[k], 2, 2, 6, 6, dk(gl, .8)); t.rect(f[k], 2.4, 2.4, 5.6, 5.6, gl)
        t.rect(f['back'], 0, 6.8, 8, 8, dk(hc, .6))
    if sp.get('mask'):
        f = F('snout')
        for k, R in f.items(): t.face(R, C('262826'), nz=2)
        for i in range(3): t.rect(f['front'], 0.6 + i * 1.4, 2.6, 1.4 + i * 1.4, 3.4, C('121312'), nz=0)
        f = F('filter'); fc = C('4c5038') if 'ua' not in str(sp.get('patch')) else C('3c3e36')
        for k, R in f.items(): t.face(R, fc, nz=4)
        t.rect(f['front'], 0.5, 0.5, 2.5, 2.5, dk(fc, .5)); t.rect(f['front'], 1, 1, 2, 2, C('151515'), nz=0)
        paint_round(t, sp)
    ac = sp.get('armor', dk(main, .8))
    if 'vest' in g:
        f = F('vest')
        for k, R in f.items(): t.face(R, ac, nz=5)
        t.clear(f['bottom']); t.clear(f['top'], 2.5, 0, 5.5, 4)
        top = 0.5 if sp.get('heavy') else 1.5
        t.clear(f['front'], 0, 0, 1.2, top); t.clear(f['front'], 2.8, 0, 5.2, top); t.clear(f['front'], 6.8, 0, 8, top)
        t.clear(f['back'], 0, 0, 1.2, top); t.clear(f['back'], 2.8, 0, 5.2, top); t.clear(f['back'], 6.8, 0, 8, top)
        t.clear(f['front'], 0, 10, 8, 12); t.clear(f['back'], 0, 10, 8, 12)
        for k in ('left', 'right'): t.clear(f[k], 0, 0, 4, 5); t.clear(f[k], 0, 10, 4, 12)
        for y in (4.5, 6, 7.5, 9): t.rect(f['front'], 0.5, y, 7.5, y + 0.4, dk(ac, .6), nz=1)   # MOLLE
        for y in (4.5, 6, 7.5): t.rect(f['back'], 0.5, y, 7.5, y + 0.4, dk(ac, .6), nz=1)
        t.rect(f['front'], 1.5, top + 0.6, 6.5, 3.6, dk(ac, 1.15))   # бирка/панель
        if sp.get('label'):
            t.rect(f['front'], 1.6, 2.2, 6.4, 3.4, C('c8c8c0'), nz=1)
            for i in range(5): t.rect(f['front'], 1.9 + i * 0.95, 2.5, 2.4 + i * 0.95, 3.1, P['navy'], nz=0)
        if sp.get('heavy'):
            t.rect(f['front'], 0, top, 8, top + 0.5, dk(ac, .7)); t.rect(f['front'], 3, 3.8, 5, 4.4, C('9a9a90'))
    if 'pouch' in g:
        f = F('pouch'); pc2 = sp.get('armor', C('5a5238'))
        for k, R in f.items(): t.face(R, dk(pc2, 1.08), nz=4)
        for x in (2.33, 4.66): t.rect(f['front'], x - 0.2, 0, x + 0.2, 3, dk(pc2, .55), nz=0)
        t.rect(f['front'], 0, 0, 7, 1, dk(pc2, .8)); t.rect(f['top'], 0, 0, 7, 1, dk(pc2, .9))
        for x in (1.1, 3.4, 5.7): t.rect(f['front'], x, 0.6, x + 0.5, 1.2, C('b0a888'), nz=0)
    if 'pack' in g:
        f = F('pack'); bc = sp.get('packc', C('5a5a3a') if sp['main'][2] < 90 else C('4a4c4e'))
        for k, R in f.items(): t.face(R, bc, nz=5)
        t.rect(f['back'], 0, 0, 7, 3, dk(bc, .8)); t.rect(f['back'], 0, 3, 7, 3.4, dk(bc, .55))
        t.rect(f['back'], 1, 5, 6, 8, dk(bc, .88)); t.rect(f['back'], 1, 5, 6, 5.5, dk(bc, .6))
        t.rect(f['back'], 3.2, 2.6, 3.8, 3.4, C('a09a80'), nz=0)
        t.rect(f['top'], 0, 0, 7, 3, dk(bc, .85)); t.rect(f['top'], 0.3, 1, 6.7, 2, C('6a5a40'))  # скатка
    if 'tank' in g:
        f = F('tank'); tc = sp['tankc']
        for k, R in f.items(): t.face(R, tc, nz=4)
        for k in ('back', 'left', 'right', 'front'):
            t.rect(f[k], 0, 1.5, 9, 2.1, dk(tc, .55)); t.rect(f[k], 0, 8.5, 9, 9.1, dk(tc, .55))
        t.rect(f['back'], 1, 0, 1.8, 11, mix(tc, C('ffffff'), .3), nz=0); t.rect(f['back'], 4.2, 3, 5, 8, dk(tc, .75))
        t.rect(f['top'], 2, 1, 4, 3, C('303030'))
    if 'pad' in g:
        for part in ('pad_r', 'pad_l'):
            f = F(part)
            for k, R in f.items(): t.face(R, ac, nz=5)
            t.clear(f['bottom'])
            for k in ('front', 'back', 'left', 'right'): t.rect(f[k], 0, 2.3, 5, 3, dk(ac, .6))
            t.rect(f['top'], 1, 1, 1.6, 1.6, C('a8a8a0'), nz=0); t.rect(f['top'], 3.4, 3.4, 4, 4, C('a8a8a0'), nz=0)
            if sp.get('patch') == 'ua':
                k = 'right' if part == 'pad_r' else 'left'
                t.rect(f[k], 1.3, 0.6, 3.7, 1.3, C('2a5cc0'), nz=0); t.rect(f[k], 1.3, 1.3, 3.7, 2, C('e8c020'), nz=0)
    if 'knee' in g:
        for part in ('knee_r', 'knee_l'):
            f = F(part)
            for k, R in f.items(): t.face(R, C('2c2c2a'), nz=3)
            t.rect(f['front'], 0.5, 0.5, 3.5, 2.5, C('3a3a37'))
    if 'thigh' in g:
        f = F('thigh'); tc2 = sp.get('armor', C('4a4430'))
        for k, R in f.items(): t.face(R, tc2, nz=4)
        t.rect(f['right'], 0, 0, 3, 1, dk(tc2, .7))
    if 'coat' in g:
        for part in ('coat_r', 'coat_l'):
            f = F(part)
            for k, R in f.items(): t.face(R, main, sp.get('_pat'))
            t.clear(f['top']); t.clear(f['bottom'])
            for k in ('front', 'back', 'left', 'right'): t.rect(f[k], 0, 8.3, 5, 9, dk(main, .6))
            inner = 'left' if part == 'coat_r' else 'right'
            t.rect(f['front'], 0 if part == 'coat_l' else 3.5, 0, 0.5 if part == 'coat_l' else 4, 9, dk(main, .55))
            if sp.get('stripes'): pass

def paint_face(t, fh, sp):
    sk = sp['skin']; hr = sp['hair']
    for k, R in fh.items(): t.face(R, hr, nz=5)
    fr = fh['front']
    t.rect(fr, 0, 1.6 if sp.get('beret') is None else 2, 8, 8, sk, nz=3)
    t.rect(fh['right'], 3, 3, 8, 8, sk, nz=3); t.rect(fh['right'], 4.5, 1.5, 8, 4, hr)
    t.rect(fh['left'], 0, 3, 5, 8, sk, nz=3); t.rect(fh['left'], 0, 1.5, 3.5, 4, hr)
    t.rect(fh['bottom'], 0, 0, 8, 8, dk(sk, .85))
    # глаза, брови, нос, рот
    t.rect(fr, 1, 3.4, 3, 4.6, C('f0f0ea'), nz=0); t.rect(fr, 5, 3.4, 7, 4.6, C('f0f0ea'), nz=0)
    t.rect(fr, 2, 3.4, 3, 4.6, C('3a3020'), nz=0); t.rect(fr, 5, 3.4, 6, 4.6, C('3a3020'), nz=0)
    t.rect(fr, 1, 2.6, 3, 3.1, dk(hr, .8), nz=0); t.rect(fr, 5, 2.6, 7, 3.1, dk(hr, .8), nz=0)
    t.rect(fr, 3.5, 4.5, 4.5, 5.6, dk(sk, .85), nz=0)
    t.rect(fr, 3, 6.3, 5, 6.8, C('7a4a3a'), nz=0)
    if sp.get('beard') is not None:
        b = sp['beard']; t.rect(fr, 0.6, 5.4, 7.4, 8, b, nz=6); t.rect(fr, 3, 6.2, 5, 6.7, C('5a3028'), nz=0)
        t.rect(fr, 2.5, 5.2, 5.5, 5.7, b)
        t.rect(fh['left'], 0, 5.5, 4, 8, b, nz=6); t.rect(fh['right'], 4, 5.5, 8, 8, b, nz=6)
    if sp.get('glasses') is not None:
        gc = sp['glasses']
        t.rect(fr, 0.6, 3.1, 3.3, 4.9, gc, nz=0); t.rect(fr, 4.7, 3.1, 7.4, 4.9, gc, nz=0); t.rect(fr, 3.3, 3.4, 4.7, 3.8, C('222222'), nz=0)
        t.rect(fr, 1, 3.4, 1.6, 3.9, C('d8f0f0'), nz=0); t.rect(fr, 5.1, 3.4, 5.7, 3.9, C('d8f0f0'), nz=0)
    if sp.get('respir'):
        t.rect(fr, 1.4, 4.9, 6.6, 7.6, C('4a6a9a'), nz=2); t.rect(fr, 3, 5.6, 5, 6.8, C('2a3a5a'))

def paint_npc_extras(t, sp):
    # детали в слоях скина (шапка = 32,0; куртка = 16,32)
    hat = faces(32, 0, 8, 8, 8)
    if sp.get('beret') is not None:
        b = sp['beret']
        for k in ('left', 'right', 'back', 'front'): t.face(hat[k], b, nz=5); t.clear(hat[k], 0, 2.2, 8, 8)
        t.face(hat['top'], b, nz=5); t.rect(hat['front'], 0, 1.6, 8, 2.2, dk(b, .5))
        t.rect(hat['front'], 5, 0.6, 6.4, 1.6, C('d0b040'), nz=0)
    if sp.get('hood') is not None:
        hc = sp['hood']
        for k in ('left', 'right', 'back', 'front', 'top'): t.face(hat[k], hc, nz=5)
        t.clear(hat['front'], 1.2, 1.4, 6.8, 8); t.rect(hat['front'], 1.2, 1.4, 6.8, 1.9, dk(hc, .55))
        t.clear(hat['left'], 0, 7, 3, 8); t.clear(hat['right'], 5, 7, 8, 8)
    if sp.get('coat'):  # полы халата на штанах
        for u, v in ((0, 32), (0, 48)):
            f = faces(u, v, 4, 12, 4)
            for k in ('front', 'back', 'left', 'right'): t.face(f[k], sp['main'], nz=4); t.clear(f[k], 0, 6, 4, 12)
            t.rect(f['front'], 0, 5.4, 4, 6, dk(sp['main'], .8))
        t.rect(faces(0, 32, 4, 12, 4)['front'], 3.5, 0, 4, 6, dk(sp['main'], .7))
        t.rect(faces(0, 48, 4, 12, 4)['front'], 0, 0, 0.5, 6, dk(sp['main'], .7))

def bake_npc_suit(img):
    """3D-детали костюма → слои скина 128x128 для NPC."""
    a = np.asarray(img).copy()
    def cp(src, dst):  # src,dst: (u,v,w,h) в единицах
        su, sv, w, h = src; du, dv = dst
        blk = a[int(sv*S):int((sv+h)*S), int(su*S):int((su+w)*S)].copy()
        a[int(dv*S):int((dv+h)*S), int(du*S):int((du+w)*S)] = blk
    for nm in ('hood', 'sphere'):
        f = F(nm); hat = faces(32, 0, 8, 8, 8)
        if a[int(f['top'][1]*S)+3, int(f['top'][0]*S)+3, 3] > 0:
            for k in f: cp(f[k], hat[k][:2])
    f = F('helmet'); hat = faces(32, 0, 8, 8, 8)
    if a[int(f['top'][1]*S)+3, int(f['top'][0]*S)+3, 3] > 0:
        cp(f['top'], hat['top'][:2])
        for k in ('front', 'left', 'right', 'back'): cp(f[k], hat[k][:2])
    lens = Image.fromarray(a).crop((LENS[0]*S, LENS[1]*S, (LENS[0]+8)*S, (LENS[1]+8)*S)).resize((int(2.8*S), int(2.8*S)), Image.LANCZOS)
    if np.asarray(lens)[..., 3].max() > 0:
        im2 = Image.fromarray(a); fr = F('head')['front']
        for x0 in (0.6, 4.6): im2.alpha_composite(lens, (int((fr[0]+x0)*S), int((fr[1]+2.9)*S)))
        a = np.asarray(im2).copy()
    f = F('vest'); j = faces(16, 32, 8, 12, 4)
    if a[int(f['front'][1]*S)+12, int(f['front'][0]*S)+6, 3] > 0:
        for k in f: cp(f[k], j[k][:2])
    return Image.fromarray(a[:128, :128] if False else a[:64*S, :64*S], 'RGBA')

# ---------- превью: ортографический рендер боксов
import math
def mats(yaw, pitch):
    cy, sy, cp, sp_ = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rx = np.array([[1, 0, 0], [0, cp, -sp_], [0, sp_, cp]])
    return Rx @ Ry
def render(img, parts, yaw, sc=6, W=150, H=260, pitch=-0.25):
    tex = np.asarray(img).astype(float); M = mats(yaw, pitch)
    buf = np.zeros((H, W, 4)); zb = np.full((H, W), 1e9)
    L = np.array([0.4, -0.8, -0.6]); L /= np.linalg.norm(L)
    for (nm, par, u, v, x, y, z, w, h, d, inf) in parts:
        px_, py_, pz_ = PIV[par]
        x0, y0, z0 = x - inf + px_, y - inf + py_, z - inf + pz_; x1, y1, z1 = x + w + inf + px_, y + h + inf + py_, z + d + inf + pz_
        fs = faces(u, v, w, h, d)
        # грань: (имя, угол-origin, ось U (по текстуре вправо), ось V (вниз), нормаль)
        G = {'front': ((x0, y0, z0), (x1-x0, 0, 0), (0, y1-y0, 0), (0, 0, -1)),
             'back': ((x1, y0, z1), (x0-x1, 0, 0), (0, y1-y0, 0), (0, 0, 1)),
             'right': ((x0, y0, z1), (0, 0, z0-z1), (0, y1-y0, 0), (-1, 0, 0)),
             'left': ((x1, y0, z0), (0, 0, z1-z0), (0, y1-y0, 0), (1, 0, 0)),
             'top': ((x0, y0, z1), (x1-x0, 0, 0), (0, 0, z0-z1), (0, -1, 0)),
             'bottom': ((x0, y1, z0), (x1-x0, 0, 0), (0, 0, z1-z0), (0, 1, 0))}
        for k, (o, eu, ev, n) in G.items():
            n = M @ np.array(n, float)
            o = M @ np.array(o, float); eu = M @ np.array(eu, float); ev = M @ np.array(ev, float)
            R = fs[k]
            # проекция: экран x = X, y = Y (y вниз), глубина = Z (больше — дальше)
            cx, cy = W / 2, H * 0.3
            A = np.array([[eu[0], ev[0]], [eu[1], ev[1]]]) * sc
            if abs(np.linalg.det(A)) < 1e-6: continue
            Ai = np.linalg.inv(A)
            corners = [o, o + eu, o + ev, o + eu + ev]
            xs = [c[0] * sc + cx for c in corners]; ys = [c[1] * sc + cy for c in corners]
            X0, X1 = max(0, int(min(xs))), min(W, int(max(xs)) + 1); Y0, Y1 = max(0, int(min(ys))), min(H, int(max(ys)) + 1)
            if X1 <= X0 or Y1 <= Y0: continue
            gx, gy = np.meshgrid(np.arange(X0, X1) + .5, np.arange(Y0, Y1) + .5)
            rx, ry = gx - (o[0] * sc + cx), gy - (o[1] * sc + cy)
            a_ = Ai[0, 0] * rx + Ai[0, 1] * ry; b_ = Ai[1, 0] * rx + Ai[1, 1] * ry
            m = (a_ >= 0) & (a_ < 1) & (b_ >= 0) & (b_ < 1)
            tu = ((R[0] + a_ * R[2]) * S).astype(int).clip(0, N - 1); tv = ((R[1] + b_ * R[3]) * S).astype(int).clip(0, N - 1)
            col = tex[tv, tu]; m &= col[..., 3] > 0
            dep = o[2] + a_ * eu[2] + b_ * ev[2]
            zz = zb[Y0:Y1, X0:X1]; m &= dep < zz
            sh = 0.55 + 0.45 * max(0, -float(n @ L)) + 0.15 * max(0, -n[1])
            zz[m] = dep[m]; bb = buf[Y0:Y1, X0:X1]; bb[m, :3] = col[m, :3] * min(1.1, sh); bb[m, 3] = 255
    return Image.fromarray(buf.clip(0, 255).astype(np.uint8), 'RGBA')

def gen(i, id_, sp, npc=False):
    t = Tex(1000 + i); r = np.random.default_rng(i)
    sp = dict(sp)
    if sp.get('camo'): sp['_pat'] = camo(r, *sp['camo'])
    if sp.get('pcamo'): sp['_ppat'] = camo(r, *sp['pcamo'])
    if sp.get('pants') is None and not npc: sp['pants'] = None
    paint_suit(t, sp, npc)
    if npc: paint_npc_extras(t, sp)
    return t.finish(), sp

if __name__ == '__main__':
    meta = json.load(open(os.path.expanduser('~/w/suits/out/meta.json')))
    names = {m['id']: m for m in meta}
    tiles = []
    for i, (id_, sp) in enumerate(list(SPEC.items()) + list(FACES.items())):
        npc = id_ in FACES
        img, spx = gen(i, id_, sp, npc)
        g = set(spx.get('gear', '').split()); h = spx.get('head')
        vis = [p for p in BASE] + ([] if not npc else OVL)
        if not npc:
            img.save(f'{OUT}/suit/{id_}.png')
            on = {'hood': h == 'hood', 'helmet': h == 'helmet', 'sphere': h == 'sphere', 'snout': spx.get('mask'), 'filter': spx.get('mask'),
                  'lens_r': spx.get('mask'), 'lens_l': spx.get('mask'), 'vest': 'vest' in g, 'pouch': 'pouch' in g, 'pack': 'pack' in g,
                  'tank': 'tank' in g, 'pad_r': 'pad' in g, 'pad_l': 'pad' in g, 'knee_r': 'knee' in g, 'knee_l': 'knee' in g,
                  'thigh': 'thigh' in g, 'coat_r': 'coat' in g, 'coat_l': 'coat' in g}
            vis += [p for p in PARTS if on[p[0]]]
            spx['_flags'] = [k for k, v in on.items() if v]
            bake_npc_suit(img).save(f'{OUT}/npc/{id_}.png')
            ic = render(img, vis, 0.6, sc=1.55, W=34, H=58, pitch=-0.2)
            bb = ic.getbbox(); ic = ic.crop(bb); s_ = 32 / max(ic.size); ic = ic.resize((max(1, int(ic.size[0] * s_)), max(1, int(ic.size[1] * s_))), Image.NEAREST)
            icon = Image.new('RGBA', (32, 32)); icon.paste(ic, ((32 - ic.size[0]) // 2, (32 - ic.size[1]) // 2)); icon.save(f'{OUT}/item/{id_}.png')
            with open(f'{OUT}/flags.txt', 'a') as fo: fo.write(f"{id_} {names[id_]['cls']} {','.join(spx['_flags'])}\n")
        else:
            img.crop((0, 0, 64 * S, 64 * S)).save(f'{OUT}/npc/{id_}.png')
        a = render(img, vis, 0.6); b = render(img, vis, math.pi + 0.6)
        tl = Image.new('RGBA', (300, 260)); tl.paste(a, (0, 0)); tl.paste(b, (150, 0)); tiles.append((id_, tl))
    cols = 6; rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 300, rows * 280), (40, 40, 36))
    from PIL import ImageDraw
    dr = ImageDraw.Draw(sheet)
    for k, (id_, tl) in enumerate(tiles):
        x, y = (k % cols) * 300, (k // cols) * 280
        sheet.paste(tl, (x, y + 18), tl); dr.text((x + 6, y + 4), id_, fill=(220, 220, 200))
    sheet.save(f'{OUT}/preview.png')
