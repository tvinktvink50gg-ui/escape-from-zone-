"""TACZ без стандартных пушек: python3 strip_tacz.py <tacz.jar> <наш Zone-Guns распакованный> <выход.jar>
Из встроенного пака tacz_default_gun убираются пушки (index/data/recipes/display/модели/текстуры/лут), анимации и звуки,
на которые не ссылается наш пак. Патроны, обвесы, гильзы, скрипты, анимации игрока остаются. TACZ при запуске видит,
что встроенный пак изменился, и сам перераспаковывает tacz/tacz_default_gun (DefaultPackDebug = false)."""
import os, re, sys, glob, zipfile
src, ours_dir, out = sys.argv[1:4]
P = 'assets/tacz/custom/tacz_default_gun/'; A = P + 'assets/tacz/'; D = P + 'data/tacz/'
ours = set()
for root, _, fs in os.walk(ours_dir):
    for f in fs:
        if f.endswith('.json'): ours |= set(re.findall(r'"tacz:([a-z0-9_/.\-]+)"', open(os.path.join(root, f), encoding='utf-8', errors='ignore').read()))
snd = {x for x in ours if '/' in x}; names = {x for x in ours if '/' not in x}
drop_dirs = [D + d + '/' for d in ('index/guns', 'data/guns', 'recipes/gun', 'recipe/gun', 'tacz_loot_injectors')] + \
            [A + d + '/' for d in ('display/guns', 'geo_models/gun', 'textures/gun')]
def keep(n):
    if any(n.startswith(d) for d in drop_dirs): return False
    if n.startswith(A + 'animations/') and n.endswith('.animation.json'): return n.split('/')[-1].split('.')[0] in names
    m = re.match(re.escape(A) + r'tacz_sounds/([^/]+)/([^/]+)\.ogg$', n)
    if m: return m.group(1) + '/' + m.group(2) in snd
    return True
zi = zipfile.ZipFile(src); zo = zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9)
names_ = sorted(zi.namelist(), key=lambda n: 0 if n == 'META-INF/MANIFEST.MF' else 1)
for n in names_:
    if not n.endswith('/') and keep(n): zo.writestr(zi.getinfo(n), zi.read(n), compress_type=zipfile.ZIP_DEFLATED)
zo.close(); print(out, round(os.path.getsize(out) / 1e6, 1), 'МБ')
