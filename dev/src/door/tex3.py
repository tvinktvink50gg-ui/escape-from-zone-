import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw
exec(open(os.path.join(os.path.dirname(__file__), 'tex2.py')).read().split("D={}")[0])
O = os.path.join(os.path.dirname(__file__), 'out3')
def sheet(): s = np.zeros((176, 128, 4)); return s
def put(s, x, y, rgb, a=None):
    h, w = rgb.shape[:2]; s[y:y+h, x:x+w, :3] = rgb; s[y:y+h, x:x+w, 3] = 255 if a is None else a
def chrome(w, h): g = np.linspace(1.25, 0.55, h)[:, None, None]; return np.ones((h, w, 3)) * np.array([170, 172, 175.]) * g
def lines(img, x0, y0, x1, y1, col=(70, 70, 70), r=None):
    r = r or np.random.default_rng(x0 * 7 + y0)
    for y in range(y0 + 3, y1 - 2, 3):
        L = int(r.uniform(0.4, 1.0) * (x1 - x0 - 4)); img[y, x0 + 2:x0 + 2 + L] = col
def icon(face, alpha, name, extra=None):
    fi = np.dstack([face.clip(0, 255), alpha * 255]).astype(np.uint8)
    ic = Image.fromarray(fi, 'RGBA').resize((12, 29), Image.LANCZOS); c = Image.new('RGBA', (32, 32)); c.paste(ic, (10, 1))
    if extra is not None: c.paste(extra, (0, 0), extra)
    c.save(f'{O}/item/door_{name}.png')

# --- 1. металлическая подъездная (коричневая, двустворчатая) ---
s = sheet(); base = [74, 46, 36]
f = paint(base, 81, 0.1); f *= (1 + 0.06 * noise(82, H, W, 2.5))[..., None]
r = np.random.default_rng(83)
for _ in range(40): x = int(r.uniform(0, W)); y = int(r.uniform(0, H)); f[y:y+1, x:x+int(r.uniform(1, 4))] *= 1.25   # царапины
f[150:160] *= 0.85; f[:, 0:2] *= 1.15; f[:, -2:] *= 0.75; f[0:2] *= 1.15
dot(f, 52, 70, (40, 40, 40), 1)   # личинка замка
put(s, 0, 0, f)
put(s, 60, 0, paint([80, 46, 34], 84, 0.1, H, 4))
n = paint(base, 85, 0.1, H, 20); n[:, 0:2] *= 1.15; n[:, -2:] *= 0.75; n[150:160] *= 0.85
put(s, 64, 0, n)                       # узкая створка
put(s, 0, 164, chrome(8, 8)); put(s, 8, 164, np.ones((8, 8, 3)) * [55, 55, 57.])
ic = np.ones((12, 8, 3)) * [38, 38, 40.]; ic[1:4, 1:7] = [120, 150, 160]; ic[5:11, 1:7] = [70, 70, 72]
for yy in range(6, 11, 2):
    for xx in range(2, 7, 2): ic[yy, xx] = [200, 200, 190]
put(s, 16, 164, ic)                    # домофон
Image.fromarray(s.clip(0, 255).astype(np.uint8), 'RGBA').save(f'{O}/entity/door_podezd_metal.png')
fi = np.concatenate([n[:, :12] * 0 + n[:, :12], f[:, :48]], 1)
icon(fi, np.ones((H, 60)), 'podezd_metal')

# --- 2. старая деревянная подъездная ---
s = sheet(); f = np.zeros((H, W, 3))
pw = 10; r = np.random.default_rng(91)
for i in range(6):
    x0 = i * pw
    if i == 5: pl = wood([176, 134, 92], 92 + i, 0.25, H, pw)          # новая некрашеная доска
    else:
        pl = wood([70, 52, 40], 92 + i, 0.18, H, pw) * (0.9 + 0.2 * r.random())
        for _ in range(30):                                            # облупленная краска
            x = int(r.uniform(0, pw - 2)); y = int(r.uniform(0, H - 3)); pl[y:y+int(r.uniform(1, 4)), x:x+2] = [120, 100, 80]
    pl[:, 0] *= 0.5; f[:, x0:x0+pw] = pl
f[80:84] *= 0.7
for (x0, y0, x1, y1) in [(14, 26, 28, 44), (30, 30, 44, 52), (12, 54, 26, 68), (30, 6, 44, 14), (4, 18, 12, 24)]:
    pap = np.ones((y1 - y0, x1 - x0, 3)) * [214, 210, 196] * (0.85 + 0.15 * r.random())
    lines(pap, 0, 0, x1 - x0, y1 - y0, (90, 90, 95), r)
    if y1 - y0 > 14: pap[3:7, 3:x1 - x0 - 3] = [170, 60, 50]
    f[y0:y1, x0:x1] = pap
dot(f, 44, 76, (150, 150, 140), 2); dot(f, 44, 76, (20, 20, 20), 1)   # замок
f[6:12, 6:12] = [60, 60, 64]                                              # звонок/кнопка кодового
border(f, 0.6)
put(s, 0, 0, f); put(s, 60, 0, wood([70, 52, 40], 99, 0.15, H, 4))
put(s, 0, 164, np.ones((8, 8, 3)) * [72, 72, 70.] * np.linspace(1.2, 0.7, 8)[:, None, None]); put(s, 8, 164, np.ones((8, 8, 3)) * [50, 48, 46.])
Image.fromarray(s.clip(0, 255).astype(np.uint8), 'RGBA').save(f'{O}/entity/door_podezd_wood.png')
icon(f, np.ones((H, W)), 'podezd_wood')

# --- 3. кухонная белая с рифлёным бирюзовым стеклом ---
s = sheet(); f = paint([222, 220, 206], 101, 0.05); a = np.ones((H, W))
r = np.random.default_rng(102)
for _ in range(80): x = int(r.uniform(0, W)); y = int(r.uniform(0, H)); f[y:y+1, x:x+2] *= 0.9
gx0, gy0, gx1, gy1 = 9, 10, 51, 118
f[gy0-2:gy1+2, gx0-2:gx1+2] *= 0.85; a[gy0:gy1, gx0:gx1] = 0
panel(f, 9, 126, 51, 152); border(f)
put(s, 0, 0, f, a * 255); put(s, 60, 0, paint([210, 208, 196], 103, 0.05, H, 4))
yy, xx = np.mgrid[0:H, 0:W].astype(float)
wav = np.sin(xx * 0.55 + 3 * np.sin(yy * 0.05) + 2 * np.sin(yy * 0.13 + xx * 0.1))
g = np.stack([40 + 30 * wav, 150 + 40 * wav, 140 + 35 * wav], -1)
g += 40 * (np.abs(np.sin(xx * 0.3 + yy * 0.08)) > 0.97)[..., None]
put(s, 64, 0, g, np.full((H, W), 190.))
put(s, 0, 164, chrome(8, 8)); put(s, 8, 164, np.ones((8, 8, 3)) * [150, 150, 152.])
Image.fromarray(s.clip(0, 255).astype(np.uint8), 'RGBA').save(f'{O}/entity/door_kitchen_glass.png')
fi = f.copy(); fi[a == 0] = g[a == 0] * 0.9
icon(fi, np.ones((H, W)), 'kitchen_glass')

# --- окна: рама, стекло, решётка (текстуры 16x16 для блоков) ---
fr = paint([222, 222, 214], 111, 0.06, 16, 16)
for _ in range(8): x = int(r.uniform(0, 15)); y = int(r.uniform(0, 15)); fr[y, x:x+2] = [150, 120, 90]
Image.fromarray(fr.clip(0, 255).astype(np.uint8)).save(f'{O}/block/window_frame.png')
gl = np.zeros((16, 16, 4)); gl[..., :3] = [180, 205, 210]; gl[..., 3] = 70
for k in range(16): gl[k, (k * 3) % 16, 3] = 110
gl[12:, :, :3] = [150, 150, 130]; gl[12:, :, 3] = 110        # грязь снизу
Image.fromarray(gl.clip(0, 255).astype(np.uint8), 'RGBA').save(f'{O}/block/window_glass.png')
br = paint([48, 44, 42], 112, 0.2, 16, 16)
for _ in range(20): x = int(r.uniform(0, 16)); y = int(r.uniform(0, 16)); br[y, x] = [110, 60, 35]
Image.fromarray(br.clip(0, 255).astype(np.uint8)).save(f'{O}/block/window_bars.png')
print('ok')
