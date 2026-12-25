"""Мастерская прицелов: формы в миллиметрах (y = 0 — верх планки, z вперёд отрицательный), стекло, марки, запись детали TACZ.
Краска и тени — те же, что у пушек (addparts.add → uplift.paint). Сами прицелы — scopes.py"""
import sys, os, json, shutil; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import numpy as np, cv2, uplift as U, addparts as ap
from addparts import extr
S = 1 / 20.5; pi2 = 2 * np.pi
U.MAT.update(white=U.M((196, 200, 202), big=.08, mid=.08, gr=.05, ec=(210, 214, 216), es=.1, dust=.05), red=U.M((38, 40, 168), big=.1, mid=.1, gr=.05, ec=(60, 64, 190), es=.2, dust=.05))
AX = {'z': np.eye(3), '-z': np.diag([-1., 1, -1]), 'x': np.array([[0, 0, 1.], [0, 1, 0], [-1, 0, 0]]), '-x': np.array([[0, 0, -1.], [0, 1, 0], [1, 0, 0]]), 'y': np.array([[1., 0, 0], [0, 0, 1], [0, -1, 0]]), '-y': np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]])}

def fix(T):
    """нормали наружу: у замкнутой детали объём положительный"""
    T = np.asarray(T, float); T = T[np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-7]; c = T.reshape(-1, 3).mean(0); v = np.einsum('ij,ij->i', T[:, 0] - c, np.cross(T[:, 1] - c, T[:, 2] - c)).sum(); return T if v > 0 else T[:, ::-1]
def put(T, axis='z', at=(0, 0, 0)): return np.asarray(T) @ AX[axis].T + np.array(at, float)
def rings(R):
    T = []; n = len(R[0])
    for a, b in zip(R, R[1:] + R[:1]):
        for i in range(n): j = (i + 1) % n; T += [(a[i], a[j], b[j]), (a[i], b[j], b[i])]
    return fix(T)
def lathe(prof, n=48, teeth=0):
    """замкнутый контур (z, r[, глубина насечки]) вокруг оси z"""
    n = teeth * 2 if teeth else n; a = np.arange(n) * pi2 / n; m = np.arange(n) % 2; R = []
    for p in prof: r = p[1] - (p[2] if len(p) > 2 else 0) * m; R.append(np.c_[r * np.cos(a), r * np.sin(a), np.full(n, p[0], float)])
    return rings(R)
def cyl(r, a, b, bev=.6, n=36, teeth=0, k=0): return lathe([(a, 0), (a, r - bev), (a + bev, r, k), (b - bev, r, k), (b, r - bev), (b, 0)], n, teeth)
def ring(ro, ri, a, b, bev=.6, n=48, teeth=0, k=0): return lathe([(a, ri), (a, ro - bev), (a + bev, ro, k), (b - bev, ro, k), (b, ro - bev), (b, ri)], n, teeth)
def rrect(w, h, r, c=(0, 0), k=5):
    P = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for a in np.radians(np.linspace(a0, a0 + 90, k)): P.append((c[0] + sx * (w / 2 - r) + r * np.cos(a), c[1] + sy * (h / 2 - r) + r * np.sin(a)))
    return np.array(P)
def disc(r, c=(0, 0), n=20): a = np.arange(n) * pi2 / n + np.pi / n; return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]
def ins(P, d): return ap.inset(P, d) if d else np.array(P, float)
def frame(O, I, z0, z1, b=.6):
    """рамка: наружный и внутренний контур с одинаковым числом точек"""
    O, I = np.array(O, float), np.array(I, float); z = lambda P, t: np.c_[P, np.full(len(P), t)]; Oi, Io = ins(O, b), ins(I, -b * .8); return rings([z(Oi, z0), z(O, z0 + b), z(O, z1 - b), z(Oi, z1), z(Io, z1), z(I, z1 - b * .8), z(I, z0 + b * .8), z(Io, z0)])
def ex(P, a, b, bev=.6, axis='z'): return put(fix(extr(P, a, b, bev)), axis)
def side(P, x0, x1, bev=.6):
    """контур (z, y) вытянуть поперёк"""
    T = extr([(z, y) for z, y in P], x0, x1, bev); return fix(np.stack([T[..., 2], T[..., 1], T[..., 0]], -1))
def box(x0, x1, y0, y1, z0, z1, b=.8, c=1.5): return ex([(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)], z0, z1, b)
def screw(r, h, w=.28):
    """винт со шлицем вдоль +z"""
    a = np.linspace(0, pi2, 40, endpoint=False); C = np.c_[np.cos(a), np.sin(a)] * r; w *= r; out = [cyl(r, 0, h * .55, .2, 24)]
    for s in (1, -1): out.append(ex(C[C[:, 1] * s > w / 2 + .01], h * .4, h, .25))
    return out
def socket(r, h, hexr=.55):
    """винт с шестигранным гнездом"""
    a = np.arange(24) * pi2 / 24; k = np.cos(np.pi / 6) / np.cos((a % (np.pi / 3)) - np.pi / 6); return [frame(np.c_[np.cos(a), np.sin(a)] * r, np.c_[np.cos(a), np.sin(a)] * (r * hexr * k)[:, None], 0, h, .35), cyl(r * .8, 0, h * .4, .1, 12)]
def nut(r, h): a = np.arange(6) * pi2 / 6; return [ex(np.c_[np.cos(a), np.sin(a)] * r, 0, h, .5), cyl(r * .52, 0, h + 1.4, .4, 14)]

class Scope:
    def __init__(s, gid, eye, r_eye, z_eye): s.gid = gid; s.eye = eye; s.r, s.ze = r_eye, z_eye; s.P = {}; s.cub = {'lens': []}; s.window = None
    def __call__(s, T, mat='dark', at=(0, 0, 0), axis='z', bone='scope_body'):
        for t in (T if isinstance(T, list) else [T]): s.P.setdefault((bone, mat), []).append(put(t, axis, at))
    def rail(s, z0, z1, y1, mat='dark', bolts=None, lever=False):
        """зажим на планку Пикатинни: губки обхватывают ласточкин хвост"""
        s(ex([(-15.5, y1), (15.5, y1), (17, y1 - 1.5), (17, -4.2), (13.2, -7.2), (9.6, -5.4), (11.8, -2.9), (8.6, 0), (-8.6, 0), (-11.8, -2.9), (-9.6, -5.4), (-13.2, -7.2), (-17, -4.2), (-17, y1 - 1.5)], z0, z1, .9), mat)
        for z in (bolts or [(z0 + z1) / 2]):
            s(nut(5.4, 4.2), 'steel', (17, -.6, z), 'x'); s(screw(4.6, 3.2), 'steel', (-17, -.6, z), '-x')
    def turret(s, at, axis, r, h, teeth=30, mark=True, mat='dark'):
        """барабанчик поправок: юбка, накатка, крышка со шлицем, риски"""
        s(cyl(r + 1.6, 0, h * .22, .7, 40), mat, at, axis); s(lathe([(h * .18, 0), (h * .18, r - .9), (h * .24, r), (h * .40, r), (h * .44, r, .8), (h * .92, r, .8), (h, r - 1.2), (h, 0)], teeth=teeth), mat, at, axis)
        A = AX[axis]; top = np.array(at, float) + A @ [0, 0, h - .2]; s(screw(r * .52, 1.6), 'steel', top, axis)
        if mark:
            for i in range(20): a = i * pi2 / 20; l = 2.6 if i % 5 == 0 else 1.6; q = box(-.22, .22, 0, l, r - .25, r + .18, .02, .05); M = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); q = np.stack([q[..., 0], -q[..., 2], q[..., 1]], -1) @ M.T; q[..., 2] += h * .25; s(fix(q), 'white', at, axis)
    def glass(s, r, z, y=None, front=True, x=0, tint=0): s.cub['lens'].append((r, z, s.eye if y is None else y, front, x, tint))

def coat(kind, n=256):
    """просветление: тёмная глубина, цветной край, блик; по кругу одинаково — стекло собрано из повёрнутых полос"""
    y, x = np.mgrid[0:n, 0:n]; r = np.hypot(x - n / 2 + .5, y - n / 2 + .5) / (n / 2); C = np.float32([(96, 40, 58), (40, 74, 132), (70, 84, 38), (26, 24, 24)][kind]); a = np.clip(1 - r, 0, 1)[..., None]
    c = np.float32([10, 9, 9]) + C * (np.exp(-((r - .62) / .22) ** 2) * .55 + np.exp(-((r - .25) / .16) ** 2) * .25)[..., None] + 8 * a; return np.clip(c * (np.clip((1.02 - r) * 14, .35, 1))[..., None], 0, 255).astype(np.uint8)

def cubes(r, y, z, x, cell, W, face='south', n=8):
    """круг из повёрнутых полос: одна картинка, симметричная по кругу"""
    u, v, d = cell; w, h = 2 * r * np.sin(np.pi / (2 * n)), 2 * r * np.cos(np.pi / (2 * n)); k = d / (2 * r); out = []
    for i in range(n): out.append(dict(origin=[round(x - w / 2, 5), round(y - h / 2, 5), z], size=[round(w, 5), round(h, 5), 0], pivot=[x, y, z], rotation=[0, 0, i * 180 / n], uv={face: dict(uv=[u + d / 2 - w * k / 2, v + d / 2 - h * k / 2], uv_size=[w * k, h * k])}))
    return out
def quad(w, h, y, z, cell, x=0, face='south'): u, v, a, b = cell; return dict(origin=[x - w / 2, y - h / 2, z], size=[w, h, 0], uv={face: dict(uv=[u, v], uv_size=[a, b])})

def strokes(L, y, z, dist, H):
    """марка коллиматора из полосок (мрад): ('l', x0, y0, x1, y1, w), ('o', r, w), ('.', r), ('g', r) — ореол; чёткая при любом размере экрана"""
    k = dist / 1000; out = []; uv = lambda c: {'south': dict(uv=[c[0], c[1]], uv_size=[c[2], c[2]])}; red, glow = (1538, H + 2, 8), (1600, H, 64)
    def bar(cx, cy, w, h, a, c=red): out.append(dict(origin=[round(cx - w / 2, 5), round(y + cy - h / 2, 5), z], size=[round(w, 5), round(h, 5), 0], pivot=[round(cx, 5), round(y + cy, 5), z], rotation=[0, 0, round(a, 3)], uv=uv(c)))
    for q in L:
        if q[0] == 'l': _, a, b, c, d, w = q; bar((a + c) / 2 * k, (b + d) / 2 * k, (np.hypot(c - a, d - b) + w * .3) * k, w * k, -np.degrees(np.arctan2(d - b, c - a)))
        if q[0] == 'o':
            n = 36
            for i in range(n): a = i * pi2 / n; bar(q[1] * np.cos(a) * k, q[1] * np.sin(a) * k, 2 * q[1] * np.tan(np.pi / n) * 1.06 * k, q[2] * k, -np.degrees(a) - 90)
        if q[0] == '.':
            for i in range(6): bar(0, 0, 2 * q[1] * np.sin(np.pi / 12) * k, 2 * q[1] * np.cos(np.pi / 12) * k, i * 30)
        if q[0] == 'g': bar(0, 0, 2 * q[1] * k, 2 * q[1] * k, 0, glow)
    return out

def build(pack, s, name, desc, zoom, sight, reticle, fov=None, far=120, weight=.5, ads=.01, tint=0, lens=None, dens=125, sort=1, eye_dist=4.6, sounds='scope_general_c'):
    """запечь, раскрасить и записать деталь zone:<ид>; reticle(рисунок чёрным, рисунок светящимся) — картинки 512×512 с прозрачностью и сколько единиц в кадре"""
    gid = s.gid; tmp = f'/tmp/scp/{gid}'; A = f'{tmp}/assets/zone'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(f'{A}/geo_models/gun'); os.makedirs(f'{A}/textures/gun/uv')
    G = [([b], np.concatenate(t) * S, m, 34) for (b, m), t in s.P.items()]; area = sum(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2 for _, t, _, _ in G); W = 2048; H = int(np.clip(np.ceil(area * dens ** 2 * 1.75 / W / 256) * 256, 512, 2048))
    bones = [dict(name=n, pivot=[0, 0, 0]) for n in sorted({b for b, _ in s.P})]; json.dump({'format_version': '1.12.0', 'minecraft:geometry': [dict(description=dict(identifier='geometry.unknown', texture_width=W, texture_height=H + 512, visible_bounds_width=4, visible_bounds_height=3, visible_bounds_offset=[0, .5, 0]), bones=bones)]}, open(f'{A}/geo_models/gun/{gid}_geo.json', 'w')); cv2.imwrite(f'{A}/textures/gun/uv/{gid}.png', np.zeros((H, W, 3), np.uint8))
    ap.add(tmp, gid, G, dens=dens); geo = json.load(open(f'{A}/geo_models/gun/{gid}_geo.json')); g = geo['minecraft:geometry'][0]; tex = cv2.imread(f'{A}/textures/gun/uv/{gid}.png'); T = np.zeros((H + 512, W, 4), np.uint8); T[:H, :, :3] = tex; T[:H, :, 3] = 255
    for b in g['bones']:
        if b.get('poly_mesh'): b['poly_mesh']['uvs'] = [[u, round(1 - (1 - v) * H / (H + 512), 6)] for u, v in b['poly_mesh']['uvs']]
    y_, x_ = np.mgrid[0:64, 0:64]; T[H:H + 16, 1536:1552] = (70, 74, 255, 255); T[H:H + 64, 1600:1664, :3] = (40, 44, 255); T[H:H + 64, 1600:1664, 3] = np.clip(150 * np.exp(-((x_ - 31.5) ** 2 + (y_ - 31.5) ** 2) / 170.) - 12, 0, 255)
    if not sight: blk, lit, half = reticle; T[H:, :512] = blk; T[H:, 512:1024] = lit
    T[H:H + 256, 1024:1280, :3] = coat(tint); T[H:H + 256, 1024:1280, 3] = 255; T[H:H + 256, 1280:1536, :3] = coat(3); T[H:H + 256, 1280:1536, 3] = 255; T[H + 256:, 1024:1280] = (92, 74, 60, 46)        # стекло окна: лёгкий тон
    y, ze, r = s.eye * S, s.ze * S, s.r * S; B = g['bones']
    for r_, z_, y_, fr, x_, tn in s.cub['lens']:
        L = next((b for b in B if b['name'] == 'lens'), None)
        if not L: L = dict(name='lens', parent='scope_body', pivot=[0, 0, 0], cubes=[]); B.append(L)
        L['cubes'] += cubes(r_ * S, y_ * S, z_ * S, x_ * S, (1024, H, 256), W, 'north' if fr else 'south')
    if sight: w = s.window; B.append(dict(name='ocular', pivot=[0, y, ze], cubes=[quad(a * S, b * S, cy * S, z * S, (1400, H + 120, 4, 4)) for a, b, cy, z in w] if isinstance(w, list) else cubes(w[0] * S, y, w[1] * S, 0, (1280, H, 256), W, n=16)))
    else: B.append(dict(name='ocular', pivot=[0, y, ze], cubes=cubes(r, y, ze, 0, (1280, H, 256), W, n=16)))
    view = ze + eye_dist; B.append(dict(name='division', pivot=[0, y, -far], cubes=[] if sight else [quad(half * 2, half * 2, y, -far, (0, H, 512, 512))])); B.append(dict(name='division_illuminated', parent='division', pivot=[0, y, -far], cubes=strokes(reticle, y, -far, far + view, H) if sight else [quad(half * 2, half * 2, y, -far - .5, (512, H, 512, 512))])); B.append(dict(name='scope_view', pivot=[0, y, round(view, 3)]))
    P, D = f'{pack}/assets/zone', f'{pack}/data/zone'
    def J(p, o): os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, 'w'), ensure_ascii=False, indent=1 if 'geo' not in p else None, separators=None if 'geo' not in p else (',', ':'))
    J(f'{P}/geo_models/attachment/{gid}_geo.json', geo); os.makedirs(f'{P}/textures/attachment/uv', exist_ok=True); cv2.imwrite(f'{P}/textures/attachment/uv/{gid}.png', T, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    J(f'{D}/index/attachments/{gid}.json', dict(name=f'zone.attachment.{gid}.name', tooltip=f'zone.attachment.{gid}.desc', display=f'zone:{gid}_display', data=f'zone:{gid}_data', type='scope', sort=sort)); J(f'{D}/data/attachments/{gid}_data.json', dict(weight=weight, ads_addend=ads))
    J(f'{D}/recipes/attachments/{gid}.json', dict(type='tacz:gun_smith_table_crafting', result=dict(type='attachment', id=f'zone:{gid}'), materials=[dict(item=dict(tag='forge:ingots/iron'), count=6), dict(item=dict(tag='forge:glass'), count=2)]))
    d = dict(slot=f'zone:attachment/slot/{gid}', model=f'zone:attachment/{gid}_geo', texture=f'zone:attachment/uv/{gid}', zoom=zoom, scope=not sight, sight=sight, fov=float(fov or (40 if sight else 30)), sounds=dict(install=f'tacz:attachments/{sounds}', uninstall=f'tacz:attachments/{sounds}'))
    if lens: d['scope_lens'] = lens
    J(f'{P}/display/attachments/{gid}_display.json', d)
    for l in ('ru_ru', 'en_us'): p = f'{P}/lang/{l}.json'; o = json.load(open(p)); o[f'zone.attachment.{gid}.name'] = name; o[f'zone.attachment.{gid}.desc'] = desc; J(p, o)
    icon(pack, gid); print(gid, 'граней', sum(len(t) for _, t, _, _ in G), 'картинка', W, H + 512, 'глаз', round(y, 2))

def soup(pack, gid):
    """треугольники детали для просмотра: положение, развёртка, нормаль"""
    A = f'{pack}/assets/zone'; g = json.load(open(f'{A}/geo_models/attachment/{gid}_geo.json'))['minecraft:geometry'][0]; out = []
    for b in g['bones']:
        m = b.get('poly_mesh')
        if not m or not m['polys']: continue
        X, N, V = (np.array(m[k], float) for k in ('positions', 'normals', 'uvs')); q = np.array(m['polys'])[:, :3]; out.append(np.concatenate([X[q[..., 0]], np.stack([V[q[..., 2]][..., 0], 1 - V[q[..., 2]][..., 1]], -1), N[q[..., 1]]], 2).reshape(-1, 8))
    return np.concatenate(out).astype(np.float32), cv2.imread(f'{A}/textures/attachment/uv/{gid}.png')

def icon(pack, gid):
    import packview as pv; T, tex = soup(pack, gid); c = (T[:, :3].min(0) + T[:, :3].max(0)) / 2; d = np.array([1, .42, .62]); d /= np.linalg.norm(d); im = pv.render(T, tex, c + d * 60, c, 16, 1024, 1024, cull=-1); a = (~(im >= 250).all(2)).astype(np.float32); ys, xs = np.nonzero(a); im, a = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1], a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    k = 60 / max(a.shape); w = (max(1, round(a.shape[1] * k)), max(1, round(a.shape[0] * k))); m = cv2.resize(a, w, interpolation=cv2.INTER_AREA); rgb = cv2.resize(im * a[..., None], w, interpolation=cv2.INTER_AREA) / np.maximum(m, 1e-3)[..., None]; o = np.zeros((64, 64, 4), np.float32); y, x = (64 - w[1]) // 2, (64 - w[0]) // 2
    o[y:y + w[1], x:x + w[0], :3] = np.clip((rgb - 26) * 2.0 + 62, 0, 255); o[y:y + w[1], x:x + w[0], 3] = m * 255; al = o[..., 3]; ed = (cv2.dilate((al > 60).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (al <= 60); o[ed] = (16, 16, 18, 220); p = f'{pack}/assets/zone/textures/attachment/slot'; os.makedirs(p, exist_ok=True); cv2.imwrite(f'{p}/{gid}.png', o.astype(np.uint8))

class Ret:
    """марка 512×512, рисуется вчетверо крупнее; координаты в тысячных (мрад) от центра, half — сколько мрад до края"""
    def __init__(s, half): s.k = 1024 / half; s.im = [np.zeros((2048, 2048), np.uint8) for _ in range(2)]
    def p(s, x, y): return int(round(1024 + x * s.k)), int(round(1024 - y * s.k))
    def line(s, x0, y0, x1, y1, w=1., lit=0): cv2.line(s.im[lit], s.p(x0, y0), s.p(x1, y1), 255, max(1, int(round(w * s.k))), cv2.LINE_AA)
    def circ(s, x, y, r, w=0, lit=0): cv2.circle(s.im[lit], s.p(x, y), int(round(r * s.k)), 255, -1 if not w else max(1, int(round(w * s.k))), cv2.LINE_AA)
    def poly(s, P, lit=0): cv2.fillPoly(s.im[lit], [np.int32([s.p(*q) for q in P])], 255, cv2.LINE_AA)
    def text(s, x, y, t, h=6, lit=0): f = h * s.k / 22; cv2.putText(s.im[lit], t, s.p(x, y), cv2.FONT_HERSHEY_SIMPLEX, f, 255, max(2, int(f * 2.6)), cv2.LINE_AA)
    def done(s, far=120, col=(40, 40, 255), glow=0, blk=(8, 8, 10)):
        out = []
        for i, im in enumerate(s.im):
            a = cv2.resize(im, (512, 512), interpolation=cv2.INTER_AREA).astype(np.float32)
            if i and glow: a = np.maximum(a, cv2.GaussianBlur(a, (0, 0), glow) * .55)
            o = np.zeros((512, 512, 4), np.uint8); o[..., :3] = blk if not i else col; o[..., 3] = np.clip(a, 0, 255); out.append(o)
        return out

# ---------- прочий обвес (mods.py): рукоятки, ЛЦУ, фонари, дульные устройства ----------
def loft(S, p=2.6, n=32, ax=(0, 0)):
    """тело по сечениям вдоль y: (y, ширина x, глубина z, сдвиг z[, степень]); 2 — эллипс, больше — квадратнее"""
    a = np.arange(n) * pi2 / n; c, q = np.cos(a), np.sin(a); R = []
    for i, s in enumerate(S):
        e = 2 / (s[4] if len(s) > 4 else p); r = np.c_[np.sign(c) * abs(c) ** e * s[1] / 2, np.full(n, s[0], float), np.sign(q) * abs(q) ** e * s[2] / 2 + s[3]]
        if i == 0: R.append(np.tile([[0, s[0], s[3]]], (n, 1)))
        R.append(r)
    R.append(np.tile([[0, S[-1][0], S[-1][3]]], (n, 1))); return rings(R)
def sector(ri, ro, a0, a1, z0, z1, b=.4, k=6, c=(0, 0)):
    """кусок кольца от угла a0 до a1 (градусы, 0 — вправо, 90 — вверх)"""
    a = np.radians(np.linspace(a0, a1, k)); u = np.c_[np.cos(a), np.sin(a)]; return ex(np.r_[u * ro, u[::-1] * ri] + np.array(c), z0, z1, b)
def bars(ri, ro, n, w, z0, z1, off=0, b=.4): return [sector(ri, ro, off + i * 360 / n - w / 2, off + i * 360 / n + w / 2, z0, z1, b, 4) for i in range(n)]
def spin(T, deg, c=(0, 0)):
    a = np.radians(deg); M = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); o = np.array([c[0], c[1], 0]); return (np.asarray(T) - o) @ M.T + o

def make(pack, s, name, desc, typ, data, disp=None, extra=(), lamp=None, beam=None, dens=125, sort=1, sound='attachment_general_b', craft=6):
    """деталь без оптики: запечь, раскрасить, записать. lamp=(x, y, z, r, тёплый) — стекло фонаря (кость lamp) и его свечение (lamp_illuminated); beam=(x, y, z) — выход луча ЛЦУ"""
    gid = s.gid; tmp = f'/tmp/scp/{gid}'; A = f'{tmp}/assets/zone'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(f'{A}/geo_models/gun'); os.makedirs(f'{A}/textures/gun/uv')
    G = [([b], np.concatenate(t) * S, m, 34) for (b, m), t in s.P.items()]; area = sum(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2 for _, t, _, _ in G); W = 1024 if area * dens ** 2 * 2.3 < 1024 * 1200 else 2048; H = int(np.clip(np.ceil(area * dens ** 2 * 2.3 / W / 128) * 128, 512, 2048)); X = 256 if lamp else 0
    bones = [dict(name=n, pivot=[0, 0, 0]) for n in sorted({b for b, _ in s.P})]; json.dump({'format_version': '1.12.0', 'minecraft:geometry': [dict(description=dict(identifier='geometry.unknown', texture_width=W, texture_height=H + X, visible_bounds_width=4, visible_bounds_height=3, visible_bounds_offset=[0, .5, 0]), bones=bones)]}, open(f'{A}/geo_models/gun/{gid}_geo.json', 'w')); cv2.imwrite(f'{A}/textures/gun/uv/{gid}.png', np.zeros((H, W, 3), np.uint8))
    ap.add(tmp, gid, G, dens=dens); geo = json.load(open(f'{A}/geo_models/gun/{gid}_geo.json')); B = geo['minecraft:geometry'][0]['bones']; T = np.zeros((H + X, W, 3), np.uint8); T[:H] = cv2.imread(f'{A}/textures/gun/uv/{gid}.png')
    if X:
        for b in B:
            if b.get('poly_mesh'): b['poly_mesh']['uvs'] = [[u, round(1 - (1 - v) * H / (H + X), 6)] for u, v in b['poly_mesh']['uvs']]
        y_, x_ = np.mgrid[0:256, 0:256]; r = np.hypot(x_ - 127.5, y_ - 127.5) / 128; x, y, z, R, warm = lamp; T[H:, :256] = coat(1); c = np.float32((150, 214, 255) if warm else (255, 246, 236)); g = np.clip(1.25 - r * .55, 0, 1)[..., None] * c; core = np.exp(-(r / .28) ** 2)[..., None]; T[H:, 256:512] = np.clip(g + core * 60 - ((r > .62) & (r < .7))[..., None] * 26, 0, 255)
        B.append(dict(name='lamp', pivot=[x * S, y * S, z * S], cubes=cubes(R * S, y * S, z * S, x * S, (0, H, 256), W, 'north', 12))); B.append(dict(name='lamp_illuminated', pivot=[x * S, y * S, z * S], cubes=cubes(R * S, y * S, z * S - .01, x * S, (256, H, 256), W, 'north', 12)))
    if beam: B.append(dict(name='laser_beam', pivot=[round(v * S, 4) for v in beam]))
    P, D = f'{pack}/assets/zone', f'{pack}/data/zone'
    def J(p, o): os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, 'w'), ensure_ascii=False, indent=1 if 'geo' not in p else None, separators=None if 'geo' not in p else (',', ':'))
    J(f'{P}/geo_models/attachment/{gid}_geo.json', geo); os.makedirs(f'{P}/textures/attachment/uv', exist_ok=True); cv2.imwrite(f'{P}/textures/attachment/uv/{gid}.png', T, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    J(f'{D}/index/attachments/{gid}.json', dict(name=f'zone.attachment.{gid}.name', tooltip=f'zone.attachment.{gid}.desc', display=f'zone:{gid}_display', data=f'zone:{gid}_data', type=typ, sort=sort)); J(f'{D}/data/attachments/{gid}_data.json', data)
    J(f'{D}/recipes/attachments/{gid}.json', dict(type='tacz:gun_smith_table_crafting', result=dict(type='attachment', id=f'zone:{gid}'), materials=[dict(item=dict(tag='forge:ingots/iron'), count=craft)] + ([dict(item=dict(tag='forge:dusts/redstone'), count=4)] if lamp or beam else [])))
    J(f'{P}/display/attachments/{gid}_display.json', dict(dict(slot=f'zone:attachment/slot/{gid}', model=f'zone:attachment/{gid}_geo', texture=f'zone:attachment/uv/{gid}', sounds=dict(install=f'tacz:attachments/{sound}', uninstall='tacz:attachments/attachment_general_uninstall')), **(disp or {})))
    for l in ('ru_ru', 'en_us'): p = f'{P}/lang/{l}.json'; o = json.load(open(p)); o[f'zone.attachment.{gid}.name'] = name; o[f'zone.attachment.{gid}.desc'] = desc; J(p, o)
    icon(pack, gid); print(gid, 'граней', sum(len(t) for _, t, _, _ in G), 'картинка', W, H + X)
