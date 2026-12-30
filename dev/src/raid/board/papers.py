"""Бумаги доски: карты, задания, объявления, снимки → два листа 1024×1024 (pa — карты и фото, pb — бумаги) и таблица SHEETS для board.py.
Шрифты: npm @fontsource/{caveat,bad-script,neucha,pt-mono,pt-serif,russo-one,marck-script} → ttf в /tmp/fnt (см. fonts())."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import numpy as np, os, sys, math
D = os.path.dirname(os.path.abspath(__file__)); G = D + '/../res/assets/stalraid/textures/gui/'; OUT = D + '/../res/assets/stalraid/textures/block/'; F = '/tmp/fnt/'
rng = np.random.default_rng(11); S = 2
def font(n, h, w=400): return ImageFont.truetype(f'{F}{n}-cyrillic-{w}-normal.ttf', h), ImageFont.truetype(f'{F}{n}-latin-{w}-normal.ttf', h)
def cyr(c): return 'а' <= c.lower() <= 'я' or c in 'ёЁ№'
def width(t, f): return sum(f[0 if cyr(c) else 1].getlength(c) for c in t)
def put(d, x, y, t, f, fill, mid=False):
    """кириллица и латиница лежат в разных файлах — рисуем по букве"""
    if mid: x -= width(t, f) / 2
    for c in t: q = f[0 if cyr(c) else 1]; d.text((x, y), c, font=q, fill=fill, anchor='ls'); x += q.getlength(c)
    return x
def wrap(t, f, w):
    o, l = [], ''
    for k in t.split(' '):
        if l and width(l + ' ' + k, f) > w: o.append(l); l = k
        else: l = (l + ' ' + k).strip()
    return o + [l]
def noise(w, h, s, o=3):
    a = np.zeros((h, w), np.float32); t = 0
    for i in range(o): n = max(2, int(max(w, h) / s * 2 ** i)); q = Image.fromarray((rng.random((n, n)) * 255).astype(np.uint8)).resize((max(w, h),) * 2, Image.BICUBIC).crop((0, 0, w, h)); a += np.asarray(q, np.float32) / 255 * .5 ** i; t += .5 ** i
    return a / t
def paper(w, h, c=(214, 203, 174), fold=(), stain=1., edge=.5):
    w *= S; h *= S; a = np.ones((h, w, 3), np.float32) * np.array(c, np.float32); n = noise(w, h, 120 * S); g = noise(w, h, 6 * S, 2); a *= (.86 + .2 * n + .1 * (g - .5))[..., None]
    y, x = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y)) / (12. * S); k = np.clip(1 - e + (n - .5) * 1.4, 0, 1) * edge; a = a * (1 - .45 * k[..., None]) + np.array((92, 66, 38)) * .45 * k[..., None]
    for _ in range(int(3 * stain)):
        cx, cy, r = rng.random() * w, rng.random() * h, (.1 + .18 * rng.random()) * w; d = np.hypot(x - cx, y - cy) / r + (n - .5) * .7; k = np.clip(1.2 - d, 0, .25) + .35 * np.exp(-((d - 1) / .06) ** 2); a = a * (1 - .3 * k[..., None]) + np.array((110, 78, 44)) * .3 * k[..., None]
    for ax, p in fold:
        q = (x / w if ax == 'x' else y / h) - p; s = (w if ax == 'x' else h) * q / S; a *= (1 - .16 * np.exp(-(s / 1.2) ** 2) + .07 * np.exp(-((s - 2.5) / 2) ** 2))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
def ink(im, fn, op=.88):
    """печать: краска ложится неровно"""
    l = Image.new('RGBA', im.size, (0, 0, 0, 0)); fn(ImageDraw.Draw(l)); a = np.asarray(l, np.float32).copy(); a[..., 3] *= op * np.clip(.55 + .75 * noise(im.size[0], im.size[1], 8 * S, 2), 0, 1); l = Image.fromarray(a.astype(np.uint8)); im.paste(l, (0, 0), l); return im
def stamp(im, t, x, y, ang, col=(150, 34, 26), h=17, round_=False):
    f = font('russo-one', h * S); w = int(width(t, f)) + 16 * S; H = int(h * S * 1.7); l = Image.new('RGBA', (w, H)); d = ImageDraw.Draw(l); d.rounded_rectangle((2, 2, w - 3, H - 3), 5 * S, outline=col + (255,), width=2 * S); put(d, w / 2, H * .72, t, f, col + (255,), True)
    if round_: w = H = int(h * S * 4.6); l = Image.new('RGBA', (w, H)); d = ImageDraw.Draw(l); [d.ellipse((q, q, w - q, H - q), outline=col + (255,), width=int(1.6 * S)) for q in (3, 9 * S)]; f = font('russo-one', int(h * S * .62)); [put(d, w / 2, H * (.47 + .16 * i), s, f, col + (255,), True) for i, s in enumerate(t.split('|'))]
    a = np.asarray(l, np.float32).copy(); a[..., 3] *= np.clip(noise(w, H, 10 * S, 2) * 1.9 - .12, .12, .9); l = Image.fromarray(a.astype(np.uint8)).rotate(ang, Image.BICUBIC, True); im.paste(l, (int(x * S - l.width / 2), int(y * S - l.height / 2)), l)
def task(n, place, body, pay, st=None, done=False, w=240, h=320):
    im = paper(w, h, (217, 206, 178), (('y', .5),)); K = (38, 33, 30, 255)
    def f(d):
        a = font('russo-one', 21 * S); put(d, 16 * S, 38 * S, f'ЗАДАНИЕ № {n}', a, K); d.line((16 * S, 46 * S, (w - 16) * S, 46 * S), fill=K, width=2 * S); b = font('pt-serif', 20 * S, 700); y = 72 * S
        for l in wrap(place, b, (w - 32) * S): put(d, 16 * S, y, l, b, (110, 30, 22, 255)); y += 24 * S
        c = font('pt-mono', 15 * S); y += 6 * S
        for l in wrap(body, c, (w - 30) * S): put(d, 16 * S, y, l, c, K); y += 20 * S
        d.line((16 * S, (h - 52) * S, (w - 16) * S, (h - 52) * S), fill=K, width=S); put(d, 16 * S, (h - 28) * S, pay, font('pt-serif', 19 * S, 700), K)
    ink(im, f)
    if done: ink(im, lambda d: [d.line((14 * S, (70 + k * 6) * S, (w - 14) * S, (h - 70 + k * 7) * S), fill=(140, 28, 22, 255), width=4 * S) for k in (0, 1)], .7)
    if st: stamp(im, st, w * .62, h - 84, 12, h=20)
    return im
def note(w, h, lines, c=(222, 214, 188), fnt='caveat', sz=30, col=(34, 48, 92, 255), rule=None, wt=700, lh=1.0):
    im = paper(w, h, c, stain=.7); d = ImageDraw.Draw(im, 'RGBA')
    if rule == 'cell': [d.line((x * S, 0, x * S, h * S), fill=(90, 120, 160, 60), width=1) for x in range(0, w, 12)]; [d.line((0, y * S, w * S, y * S), fill=(90, 120, 160, 60), width=1) for y in range(0, h, 12)]
    if rule == 'line': [d.line((0, y * S, w * S, y * S), fill=(90, 120, 160, 90), width=S) for y in range(30, h, 26)]
    f = font(fnt, sz * S, wt); y = (sz * 1.15) * S
    def g(d, y=y):
        for t in lines:
            for l in wrap(t, f, (w - 26) * S): put(d, (13 + rng.random() * 3) * S, y, l, f, col); y += sz * lh * S
    return ink(im, g, .92)
def wanted(w=240, h=320):
    im = paper(w, h, (206, 190, 152), (('x', .5), ('y', .5)), 1.4); K = (40, 32, 26, 255)
    def f(d):
        put(d, w * S / 2, 36 * S, 'РАЗЫСКИВАЕТСЯ', font('russo-one', 25 * S), (128, 28, 20, 255), True); x0, y0, x1, y1 = 48 * S, 50 * S, 192 * S, 206 * S; d.rectangle((x0, y0, x1, y1), fill=(176, 162, 132, 255), outline=K, width=2 * S); c = 120 * S
        d.polygon([(c - 66 * S, y1), (c - 60 * S, y1 - 30 * S), (c - 34 * S, y1 - 46 * S), (c + 34 * S, y1 - 46 * S), (c + 60 * S, y1 - 30 * S), (c + 66 * S, y1)], fill=(58, 56, 44, 255)); d.ellipse((c - 43 * S, 58 * S, c + 43 * S, 172 * S), fill=(48, 46, 36, 255)); d.ellipse((c - 31 * S, 74 * S, c + 31 * S, 160 * S), fill=(26, 24, 21, 255)); d.ellipse((c - 27 * S, 82 * S, c + 27 * S, 158 * S), fill=(150, 124, 98, 255)); d.pieslice((c - 30 * S, 70 * S, c + 30 * S, 118 * S), 180, 360, fill=(36, 32, 27, 255))
        for s in (-1, 1): d.ellipse((c + (s * 12 - 7) * S, 103 * S, c + (s * 12 + 7) * S, 111 * S), fill=(30, 24, 20, 255)); d.line((c + s * 5 * S, 99 * S, c + s * 21 * S, 96 * S), fill=(34, 27, 22, 255), width=3 * S)
        d.polygon([(c - 25 * S, 122 * S), (c, 114 * S), (c + 25 * S, 122 * S), (c + 22 * S, 146 * S), (c, 160 * S), (c - 22 * S, 146 * S)], fill=(52, 58, 48, 255)); d.ellipse((c - 9 * S, 130 * S, c + 9 * S, 148 * S), fill=(24, 26, 22, 255)); d.ellipse((c - 6 * S, 133 * S, c + 6 * S, 145 * S), fill=(78, 80, 68, 255)); [d.line((x, y0 + 2, x - 40 * S, y1 - 2), fill=(40, 34, 26, 26), width=S) for x in range(x0 + 44 * S, x1, 5 * S)]
        put(d, w * S / 2, 234 * S, 'кличка «Сыч»', font('pt-serif', 21 * S, 700), K, True); y = 256; [put(d, w * S / 2, (y + 18 * i) * S, t, font('pt-serif', 15 * S), K, True) for i, t in enumerate(('Обирает своих у карьера.', 'Вооружён, ходит один.'))]; put(d, w * S / 2, 306 * S, 'ПЛАТИМ 50 000  руб.', font('russo-one', 19 * S), (128, 28, 20, 255), True)
    return ink(im, f)
def flyer(w=240, h=240):
    im = paper(w, h, (226, 220, 200), stain=.6); K = (28, 28, 30, 255); f = lambda d: [put(d, w * S / 2, 40 * S, 'МЕНЯЮ', font('russo-one', 31 * S), K, True), put(d, w * S / 2, 74 * S, 'тушёнку на фильтры', font('pt-serif', 19 * S, 700), K, True), put(d, w * S / 2, 102 * S, '2 банки = 1 фильтр', font('pt-serif', 19 * S), K, True), put(d, w * S / 2, 132 * S, 'спросить Лёху у костра', font('pt-serif', 19 * S), K, True)]
    ink(im, f); a = Image.new('L', im.size, 255); d = ImageDraw.Draw(im); m = ImageDraw.Draw(a); n = 8; q = w * S / n
    for i in range(n):
        x = i * q; d.line((x, 154 * S, x, h * S), fill=(70, 62, 50), width=S); t = Image.new('RGBA', (80 * S, int(q))); put(ImageDraw.Draw(t), 6 * S, q * .7, 'Лёха, костёр', font('pt-serif', 13 * S), K); t = t.rotate(90, expand=True); im.paste(t, (int(x), 157 * S), t)
        if i in (1, 2, 5, 7): m.polygon([(x + 1, (158 + 3 * (i % 3)) * S), (x + q, (156 + 5 * (i % 2)) * S), (x + q, h * S), (x + 1, h * S)], fill=0)
    im.putalpha(a); return im
def order(w=240, h=320):
    im = paper(w, h, (224, 216, 194), (('y', .33), ('y', .66)), .7); K = (34, 32, 32, 255)
    def f(d):
        put(d, w * S / 2, 34 * S, 'ВНИМАНИЕ', font('russo-one', 27 * S), (128, 28, 20, 255), True); y = 62 * S; g = font('pt-mono', 15 * S)
        for t in ('1. Оружие на базе — на предохранителе.', '2. В рейд — только через дежурного.', '3. Выброс — все в подвал, вещи не собирать.', '4. Раненых несём, не бросаем.', '5. Чужое не брать.'):
            for l in wrap(t, g, (w - 30) * S): put(d, 15 * S, y, l, g, K); y += 18.5 * S
        put(d, 15 * S, 300 * S, 'Комендант', font('pt-serif', 17 * S), K)
    ink(im, f); stamp(im, 'БАЗА|СКЛАД № 2|ДЕЖУРНЫЙ', 182, 278, -14, (40, 52, 118), 16, True); ink(im, lambda d: d.line([((100 + 9 * i) * S, (296 - 9 * math.sin(i * 1.9) * (1 - i / 12)) * S) for i in range(10)], fill=(30, 40, 100, 255), width=2 * S)); return im
def news(w=240, h=320):
    im = paper(w, h, (200, 188, 156), (('y', .5),), 1.2); K = (40, 36, 32, 255); p = Image.open(G + 'map_quarry.png')
    def f(d):
        put(d, w * S / 2, 28 * S, 'ЗАРЯ ШАХТЁРА', font('pt-serif', 25 * S, 700), K, True); d.line((10 * S, 35 * S, (w - 10) * S, 35 * S), fill=K, width=2 * S); put(d, w * S / 2, 64 * S, 'КАРЬЕР ДАСТ ПЛАН', font('russo-one', 21 * S), K, True); put(d, w * S / 2, 86 * S, 'ДОСРОЧНО!', font('russo-one', 21 * S), K, True)
        for c in range(3):
            for i in range(27 if c != 1 else 9): y = (98 + i * 7.6 + (0 if c != 1 else 146)) * S; x = (12 + c * 73) * S; d.line((x, y, x + (66 - (i % 7 == 6) * 28 - rng.random() * 5) * S, y), fill=(60, 54, 46, 190), width=int(2.2 * S))
    ink(im, f); q = photo_of('exc', 68, 132).convert('L'); a = np.asarray(q, np.float32) / 255; a = np.clip((a - a.mean()) * 1.7 + .5, 0, 1); y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]]; t = .5 + .5 * np.sin((x + y) * 1.2) * np.sin((x - y) * 1.2); b = np.where(a > t * .9, 1, 0)[..., None] * np.array((196, 184, 152)) + np.where(a > t * .9, 0, 1)[..., None] * np.array((52, 46, 40)); im.paste(Image.fromarray(b.astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8)), (84 * S, 98 * S)); return im
def drawing(w=240, h=180):
    im = paper(w, h, (230, 226, 212), stain=.6)
    def f(d):
        def z(p, c, t=5): d.line([((x + rng.normal() * 1.2) * S, (y + rng.normal() * 1.2) * S) for x, y in p], fill=c + (255,), width=t * S, joint='curve')
        [z([(6 + i * 12, 160 + (i % 2) * 8), (16 + i * 12, 168)], (70, 120, 50), 6) for i in range(19)]; z([(40, 160), (40, 96), (110, 96), (110, 160), (40, 160)], (120, 70, 40)); z([(32, 98), (75, 56), (118, 98)], (170, 50, 40), 7); z([(62, 118), (62, 136), (82, 136), (82, 118), (62, 118)], (50, 90, 160), 4); z([(196 + 18 * math.cos(a / 3), 36 + 18 * math.sin(a / 3)) for a in range(20)], (220, 160, 30), 7); [z([(196 + 26 * math.cos(a), 36 + 26 * math.sin(a)), (196 + 38 * math.cos(a), 36 + 38 * math.sin(a))], (220, 160, 30), 4) for a in np.arange(8) * math.pi / 4]
        for x, k, c in ((140, 1., (50, 60, 120)), (166, .9, (160, 60, 90)), (188, .6, (70, 130, 70))): z([(x + 8 * k * math.cos(a / 2), 162 - 58 * k + 8 * k * math.sin(a / 2)) for a in range(14)], (60, 50, 45), 3); z([(x, 162 - 50 * k), (x, 162 - 22 * k), (x - 8 * k, 162), (x, 162 - 22 * k), (x + 8 * k, 162)], c, 4); z([(x - 13 * k, 162 - 34 * k), (x, 162 - 42 * k), (x + 13 * k, 162 - 34 * k)], c, 4)
        put(d, 18 * S, 34 * S, 'мы и дом', font('neucha', 27 * S), (150, 50, 60, 255))
    return ink(im, f, .95)
def photo_of(n, w, h):
    p = D + f'/shots/{n}.jpg'; im = Image.open(p).convert('RGB'); k = max(w * S / im.width, h * S / im.height); im = im.resize((math.ceil(im.width * k), math.ceil(im.height * k)), Image.LANCZOS); x, y = (im.width - w * S) // 2, (im.height - h * S) // 2; return im.crop((x, y, x + w * S, y + h * S))
def polaroid(n, cap, w=190, h=220):
    im = paper(w, h, (222, 218, 204), stain=.5, edge=.3); a = np.asarray(photo_of(n, w - 24, h - 62), np.float32); g = a.mean(2, keepdims=True); a = (g * .45 + a * .55 - 118) * 1.18 + 122; a = a * np.array((1.06, .98, .82)) + np.array((14, 8, 0)); y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]]; v = 1 - .4 * ((x / a.shape[1] - .5) ** 2 + (y / a.shape[0] - .5) ** 2) * 2; im.paste(Image.fromarray(np.clip(a * v[..., None], 0, 255).astype(np.uint8)), (12 * S, 12 * S)); return ink(im, lambda d: put(d, w * S / 2, (h - 17) * S, cap, font('caveat', 27 * S, 700), (30, 34, 60, 255), True), .95)
def topo(n, sz, marks, title, crop=None):
    """карта рейда → бумажная топографическая карта с пометками карандашом"""
    im = Image.open(G + n + '.png').convert('RGB'); im = im.crop(crop) if crop else im; a = np.asarray(im.resize((sz * S,) * 2, Image.LANCZOS), np.float32); r, g, b = a[..., 0], a[..., 1], a[..., 2]; L = a.mean(2); o = np.ones_like(a) * np.array((216, 205, 170)); wood = np.clip((g - r) / 14, 0, 1)[..., None]; o = o * (1 - wood) + np.array((172, 184, 134)) * wood; wat = np.clip((b - r - 18) / 26, 0, 1)[..., None]; o = o * (1 - wat) + np.array((124, 158, 172)) * wat
    q = Image.fromarray(np.clip(L, 0, 255).astype(np.uint8)); loc = np.asarray(q.filter(ImageFilter.GaussianBlur(5 * S)), np.float32); ct = (np.clip((L - loc) / 9, 0, 1) * (L < 90))[..., None] * .5; o = o * (1 - ct) + np.array((150, 100, 60)) * ct; br = np.clip((L - 118) / 40, 0, 1)[..., None]; warm = ((r > b + 28) & (L > 95) & (L < 178))[..., None] * .9; o = o * (1 - warm) + np.array((186, 112, 58)) * warm; bld = np.clip((L - 172) / 25, 0, 1)[..., None]; o = o * (1 - bld) + np.array((58, 48, 42)) * bld
    pp = np.asarray(paper(sz, sz, (255, 255, 255), (('x', .333), ('x', .667), ('y', .5)), 1.3), np.float32) / 255; im = Image.fromarray(np.clip(o * pp * 1.04, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im, 'RGBA'); [(d.line((i * sz * S / 8, 0, i * sz * S / 8, sz * S), fill=(60, 60, 70, 70), width=S), d.line((0, i * sz * S / 8, sz * S, i * sz * S / 8), fill=(60, 60, 70, 70), width=S)) for i in range(1, 8)]
    def f(d):
        for x, y, r, t, dx, dy in marks:
            c = (168, 26, 20, 255); d.line([((x * sz + (r + rng.normal() * 1.2 + k * .06) * math.cos(k * .3)) * S, (y * sz + (r + rng.normal() * 1.2) * math.sin(k * .3)) * S) for k in range(24)], fill=c, width=int(2.6 * S), joint='curve')
            if t: put(d, (x * sz + dx) * S, (y * sz + dy) * S, t, font('caveat', 29 * S, 700), c, True)
    ink(im, f, .95); w = width(title, font('pt-serif', 17 * S, 700)); d.rectangle((8 * S, 8 * S, 20 * S + w, 32 * S), fill=(222, 213, 184, 255), outline=(60, 52, 44, 255), width=S); put(d, 14 * S, 26 * S, title, font('pt-serif', 17 * S, 700), (48, 40, 34, 255)); b = 5 * S; d.rectangle((0, 0, sz * S - 1, sz * S - 1), outline=(222, 214, 190, 255), width=b); return im

def plate(t, w, h, base, c, sz, wood=False):
    """крашеная доска или жестяная табличка с надписью по трафарету"""
    W, H = w * S, h * S; n, g = noise(W, H, 90 * S), noise(W, H, 7 * S, 2); y, x = np.mgrid[0:H, 0:W]; a = np.ones((H, W, 3), np.float32) * np.array(base) * (.82 + .3 * n + .14 * (g - .5))[..., None]
    f = font('russo-one', sz * S); l = Image.new('L', (W, H)); put(ImageDraw.Draw(l), W / 2, H / 2 + sz * S * .36, t, f, 255, True); m = np.asarray(l, np.float32) / 255 * np.clip(2.35 - 2.1 * np.clip(noise(W, H, 16 * S, 3) - .38, 0, 1) * 2.2, .25, .95); a = a * (1 - m[..., None]) + np.array(c) * (.88 + .2 * n)[..., None] * m[..., None]
    e = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y)) / (7. * S); chip = np.clip((noise(W, H, 14 * S, 3) + .32 * np.clip(1 - e, 0, 1) - .72) * 14, 0, 1)
    if wood: gr = noise(W, max(8, H // 10), 60 * S, 2); gr = np.asarray(Image.fromarray((gr * 255).astype(np.uint8)).resize((W, H)), np.float32) / 255; und = np.array((118, 98, 70)) * (.7 + .5 * gr + .25 * np.sin(y / S * 1.7 + 6 * n) * .3)[..., None]
    else: und = np.array((98, 54, 34)) * (.7 + .6 * g)[..., None]
    a = a * (1 - chip[..., None]) + und * chip[..., None]; a *= (1 - .3 * np.clip(1 - e, 0, 1))[..., None]; return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def build():
    A = [('zona', topo('map_zona', 512, [(.30, .25, 58, 'НИИ', 0, -66), (.755, .35, 50, 'часть', 78, 40), (.76, .73, 74, 'завод', 0, -80), (.245, .67, 40, '?', -54, 10)], 'ОКРЕСТНОСТИ ЗОНЫ  1:10 000')), ('quarry', topo('map_quarry', 360, [(.48, .35, 44, 'техника', 74, -44), (.30, .89, 34, 'Горняк', 88, 6)], 'КАРЬЕР «ГЛИНИЩЕ»')), ('lager', topo('map_lager', 256, [(.46, .45, 26, 'дым?', 0, 58)], 'ЛАГЕРЬ «ЧАЙКА»', (128, 0, 640, 512))), ('ph1', polaroid('truck', 'техника цела')), ('ph2', polaroid('men', 'наши, осень')), ('ph3', polaroid('house', 'тут живут?')), ('news', news()), ('draw', drawing())]
    B = [('t1', task(14, 'Карьер «Глинище»', 'Найти в конторе журнал последней смены и вернуть на базу.', 'Оплата: 12 000  руб.', 'СРОЧНО')), ('t2', task(17, 'НИИ «Горизонт»', 'Снять показания с установки. Без защиты вниз не соваться.', 'Оплата: 30 000  руб.')), ('t3', task(9, 'В/ч 12-07', 'Вынести со склада три ящика патронов 5,45.', 'Оплата: по весу', 'ВЫПОЛНЕНО', True)), ('t4', task(21, 'Завод «Красный молот»', 'Заглушить рацию в литейном цехе. Одному не ходить.', 'Оплата: 25 000  руб.')), ('wanted', wanted()), ('order', order()), ('flyer', flyer()), ('n1', note(240, 240, ['Серый, мы ушли на Горняк.', 'Ждём до утра.', 'Через карьер', 'НЕ ХОДИ!'], rule='cell', sz=37, lh=.92)), ('n2', note(240, 240, ['Пропал брат. Рост 180, зелёная куртка, хромает.', 'Кто видел — скажите Лене на кухне.'], (216, 200, 150), 'marck-script', 27, (40, 34, 40, 255), wt=400, lh=1.12)), ('n3', note(240, 160, ['Продам ботинки, 43-й.', 'Почти новые,', 'дырка одна'], (196, 208, 178), sz=36, lh=.95, col=(60, 30, 30, 255))), ('n4', note(240, 160, ['Кто взял мой чайник —', 'верни. Я знаю,', 'что это ты'], (224, 206, 206), 'neucha', 30, (40, 40, 60, 255), wt=400, lh=1.1))]
    B += [('sign', plate('ДОСКА ОБЪЯВЛЕНИЙ', 760, 112, (72, 84, 68), (214, 204, 168), 62, True)), ('pl1', plate('ЗАДАНИЯ', 250, 56, (128, 42, 32), (222, 212, 184), 34)), ('pl2', plate('ОБЪЯВЛЕНИЯ', 310, 56, (48, 74, 98), (222, 212, 184), 34))]
    T = {}
    for nm, L in (('pa', A), ('pb', B)):
        sh = Image.new('RGBA', (1024 * S,) * 2, (150, 138, 112, 255)); L.sort(key=lambda q: -q[1].height); R = []; W = 1024 * S
        for n, im in L:                                                    # самое верхнее, потом левое место, где влезает
            w, h = im.size; x, y = min((y, x) for x in {0} | {a + c + 6 for a, b, c, d in R} for y in {0} | {b + d + 6 for a, b, c, d in R} if x + w <= W and y + h <= W and all(x >= a + c + 6 or a >= x + w + 6 or y >= b + d + 6 or b >= y + h + 6 for a, b, c, d in R))[::-1]
            R.append((x, y, w, h)); sh.paste(im, (x, y)); T[n] = (nm, x / W, y / W, w / W, h / W)
        sh = sh.resize((1024, 1024), Image.LANCZOS); sh.save(OUT + 'board_' + nm + '.png', optimize=True); print(nm, max(b + d for a, b, c, d in R) / S)
    return T
if __name__ == '__main__': import json; json.dump(build(), open(D + '/sheets.json', 'w'))
