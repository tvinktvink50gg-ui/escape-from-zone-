"""Новая пушка из скачанного zip (Sketchfab, glTF): python3 newgun.py <архив.zip> <ид>
1) распаковывает в ~/w/ref/<ид> (вне git) и ссылкой в ref/<ид>;
2) читает license.txt — берём только CC BY / CC0, иначе стоп;
3) угадывает оси (длина, верх, где дуло), рисует вид сбоку с номерами кусков /tmp/sv_<ид>.png;
4) печатает заготовку READY и строку для ref/CREDITS.md.
Дальше: роли по номерам (px/mag/grip/front/rear/drop) → tools/roles.py <ид> → tools/gunlab.sh <ид> → tools/guncheck.py /tmp/zgp <ид>."""
import sys, os, re, zipfile, json, subprocess, numpy as np
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, D)
import gltfload, gltf_gun
zp, gid = sys.argv[1], sys.argv[2]
dst = os.path.expanduser(f'~/w/ref/{gid}'); os.makedirs(dst, exist_ok=True)
with zipfile.ZipFile(zp) as z:
    for n in z.namelist():
        if n.endswith('/') or '..' in n or n.startswith('/'): continue
        out = os.path.join(dst, n); os.makedirs(os.path.dirname(out), exist_ok=True); open(out, 'wb').write(z.read(n))
link = os.path.join(D, 'ref', gid)
if not os.path.exists(link): os.symlink(dst, link)
lic = open(os.path.join(dst, 'license.txt'), encoding='utf-8', errors='replace').read() if os.path.exists(os.path.join(dst, 'license.txt')) else ''
get = lambda k: (re.search(rf'\*\s*{k}:\s*(.+)', lic) or [None, '?'])[1].strip()
title, src, author, ltype = get('title'), get('source'), get('author'), get('license type')
print('модель:', title, '|', author, '|', ltype, '|', src)
if not re.search(r'CC-BY-4\.0|CC0|CC-BY-3\.0', ltype):
    sys.exit('лицензия не CC BY / CC0 — не берём')
path = os.path.join(link, 'scene.gltf'); g, parts = gltfload.load(path)
A = np.vstack([p['P'] for p in parts]); ext = A.max(0) - A.min(0); order = np.argsort(-ext)
ia, iu = order[0], order[1]                                     # длина — самая большая ось, высота — вторая (пушка выше, чем толще)
P = A[:, ia]; lo, hi = P.min(), P.max(); L = hi - lo
end = lambda a, b: A[(P >= a) & (P <= b)]
thin = lambda S: np.ptp(S[:, iu]) if len(S) else 9e9
fwd_sign = '+' if thin(end(hi - 0.08 * L, hi)) < thin(end(lo, lo + 0.08 * L)) else '-'   # дуло — тонкий конец
axn = 'xyz'
sv = f'/tmp/sv_{gid}.png'
subprocess.run([sys.executable, os.path.join(D, 'tools', 'sideview.py'), path, axn[ia], axn[iu], sv], check=True)
mats = sorted({p['mat'] for p in parts})
tex = [m for m in mats if (gltf_gun.load_texmap(path) or True) and gltf_gun.find_tex(os.path.join(link, 'textures'), m)]
print(f'вид сбоку: {sv}   (дуло, похоже, по {fwd_sign}{axn[ia]}; проверь, что верх — вверх)')
print(f'материалы: {len(mats)}, с картинкой: {len(tex)}' + ('  → без картинок: recolor=True' if len(tex) < len(mats) else ''))
print(f"""
READY['{gid}'] = dict(dir='{gid}', fwd='{fwd_sign}{axn[ia]}', up='+{axn[iu]}', mm=???, anim='tacz:ak74m', center=True, auto_sy=True,
    mats={mats!r},{' recolor=True,' if len(tex) < len(mats) else ''}
    px=[('drop', ...), ('mag', ...), ('grip', ...), ('stock', ...), ('front', ...), ('rear', ...), ('barrel', ...)],
    credit='«{title}» — {author.split(' (')[0]}, {ltype.split(' ')[0]} ({src.replace('https://', '')})')
CREDITS.md: - **???** — "{title}" by {author.split(' (')[0]}, {ltype.split(' ')[0]}, {src} (ref/{gid}/)""")
