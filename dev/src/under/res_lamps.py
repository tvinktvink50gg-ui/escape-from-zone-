"""Лампы со сбоями для stalunder: мигающая, неисправная, аварийная (пульсирует), красная, разбитая.  Запускать после res_gen.py."""
import json, os, numpy as np, cv2
A = os.path.expanduser('~/w/under/res/assets/stalunder'); T = f'{A}/textures/block'
base = cv2.imread(f'{T}/lamp.png').astype(np.float32); glass = np.all(base > 150, axis=2)
def tex(name, f):
    img = base.copy(); img[glass] = f(img[glass]); cv2.imwrite(f'{T}/{name}.png', np.clip(img, 0, 255).astype(np.uint8))
tex('lamp_off', lambda g: g * .28 + np.array([8, 10, 12]))
tex('lamp_red', lambda g: np.array([40, 50, 235], np.float32) * (g.mean(1, keepdims=True) / 230))          # BGR
tex('lamp_red_off', lambda g: np.array([20, 24, 80], np.float32) * (g.mean(1, keepdims=True) / 230))
img = base.copy(); r = np.random.default_rng(5); ys, xs = np.where(glass)
img[glass] = img[glass] * .2 + 12                                                    # стекло выбито — тёмный патрон
for _ in range(7):                                                                   # осколки по краю
    i = r.integers(len(xs)); cx, cy = int(xs[i]), int(ys[i])
    pts = np.int32([[cx, cy], [cx + r.integers(-14, 14), cy + r.integers(-14, 14)], [cx + r.integers(-14, 14), cy + r.integers(-14, 14)]])
    m = np.zeros(glass.shape, np.uint8); cv2.fillConvexPoly(m, pts, 1); m = (m > 0) & glass; img[m] = (190, 195, 185)
cv2.circle(img, (64, 64), 6, (40, 70, 110), -1); cv2.imwrite(f'{T}/lamp_broken.png', np.clip(img, 0, 255).astype(np.uint8))
lamp = json.load(open(f'{A}/models/block/lamp.json'))
def model(name, t):
    m = json.loads(json.dumps(lamp)); m['textures']['t'] = f'stalunder:block/{t}'; m['textures']['particle'] = f'stalunder:block/{t}'
    json.dump(m, open(f'{A}/models/block/{name}.json', 'w'))
    json.dump({'parent': f'stalunder:block/{name}'}, open(f'{A}/models/item/{name}.json', 'w'))
for n in ('lamp_off', 'lamp_red', 'lamp_red_off', 'lamp_broken'): model(n, n)
ROT = (('north', 0), ('east', 90), ('south', 180), ('west', 270)); ON = '|'.join(map(str, range(8, 16))); OFF = '|'.join(map(str, range(0, 8)))
def flick(id, m_on, m_off):
    mp = []
    for f, y in ROT:
        for lv, m in ((ON, m_on), (OFF, m_off)): mp.append({'when': {'facing': f, 'level': lv}, 'apply': {'model': f'stalunder:block/{m}', **({'y': y} if y else {})}})
    json.dump({'multipart': mp}, open(f'{A}/blockstates/{id}.json', 'w'))
    json.dump({'parent': f'stalunder:block/{m_on}'}, open(f'{A}/models/item/{id}.json', 'w'))
flick('lamp_flicker', 'lamp', 'lamp_off'); flick('lamp_faulty', 'lamp', 'lamp_off'); flick('lamp_alarm', 'lamp_red', 'lamp_red_off')
for id, m in (('lamp_red', 'lamp_red'), ('lamp_broken', 'lamp_broken')):
    json.dump({'variants': {f'facing={f}': {'model': f'stalunder:block/{m}', **({'y': y} if y else {})} for f, y in ROT}}, open(f'{A}/blockstates/{id}.json', 'w'))
    json.dump({'parent': f'stalunder:block/{m}'}, open(f'{A}/models/item/{id}.json', 'w'))
names = {'lamp_flicker': 'Лампа мигающая', 'lamp_faulty': 'Лампа неисправная (вспышки)', 'lamp_alarm': 'Лампа аварийная (пульсирует)',
         'lamp_red': 'Лампа аварийная красная', 'lamp_broken': 'Лампа разбитая'}
for f in ('ru_ru', 'en_us'):
    L = json.load(open(f'{A}/lang/{f}.json')); L.update({f'block.stalunder.{k}': v for k, v in names.items()}); json.dump(L, open(f'{A}/lang/{f}.json', 'w'), ensure_ascii=False, indent=1)
print('lamps ok')
