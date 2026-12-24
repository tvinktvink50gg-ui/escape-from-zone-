"""Предпросмотр пушки из готового пака так, как её покажет TACZ, — до выкладки в игру.
python3 packview.py <распакованный пак> <ид пушки> [выход.jpg]
Кадры: прицеливание (камера в кости iron_view, как ставит её TACZ), бока, сверху, три четверти.
Рисует tools/rast.c (собирается сам в /tmp/rastz). Геометрия и текстура — из пака, без исходников."""
import json, sys, os, subprocess, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); RAST = '/tmp/rastz'
if not os.path.exists(RAST) or os.path.getmtime(RAST) < os.path.getmtime(os.path.join(HERE, 'rast.c')): subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-o', RAST, os.path.join(HERE, 'rast.c'), '-lm'], check=True)

def extra(b):
    """съёмные детали (планка АКМ) и сложенные прицельные: без обвеса их не видно. RAIL=1 — показать планку"""
    if b['name'] == 'sight_folded': return True
    return (b['name'] == 'mount' or b.get('parent') == 'attachment_adapter') and not os.environ.get('RAIL')

def load(pack, gid):
    A = os.path.join(pack, 'assets', 'zone')
    geo = json.load(open(os.path.join(A, 'geo_models', 'gun', f'{gid}_geo.json')))['minecraft:geometry'][0]
    tex = cv2.imread(os.path.join(A, 'textures', 'gun', 'uv', f'{gid}.png'), cv2.IMREAD_UNCHANGED)
    T, views = [], {}
    for b in geo['bones']:
        if 'views' == b.get('parent') or b['name'] == 'camera': views[b['name']] = np.array(b['pivot'], float)
        pm = b.get('poly_mesh')
        if not pm or extra(b) or b['name'].endswith('_illuminated') or b['name'].startswith(('lefthand', 'righthand')): continue
        P = np.array(pm['positions'], float); N = np.array(pm['normals'], float); U = np.array(pm['uvs'], float)
        if not pm.get('normalized_uvs', True): U = U / [geo['description']['texture_width'], geo['description']['texture_height']]
        for q in pm['polys']:
            q = np.array(q)
            for tri in ((0, 1, 2), (0, 2, 3)):
                T.append([np.r_[P[q[i, 0]], U[q[i, 2]], N[q[i, 1]]] for i in tri])
    T = np.array(T, np.float32).reshape(-1, 8); T[:, 4] = 1 - T[:, 4]
    return T, tex, views

def render(T, tex, eye, target, fov, W, H, cull=0):
    """cull=±1 — как в игре: задние грани не рисуются, свет односторонний (видно вывернутые грани и тёмные треугольники)"""
    with open('/tmp/pv.bin', 'wb') as f: f.write(np.int32(len(T) // 3).tobytes()); f.write(T.tobytes()); f.write(np.zeros(len(T) // 3, np.uint8).tobytes())
    t4 = tex if tex.ndim == 3 and tex.shape[2] == 4 else np.dstack([tex[..., :3], np.full(tex.shape[:2], 255, np.uint8)])
    open('/tmp/pv.rgb', 'wb').write(np.ascontiguousarray(t4[..., [2, 1, 0, 3]]).tobytes())
    subprocess.run([RAST, '/tmp/pv.bin', '/tmp/pv.ppm', str(W), str(H), '/tmp/pv.rgb', str(tex.shape[1]), str(tex.shape[0]), *map(str, eye), *map(str, target), str(fov), str(cull)], check=True)
    return cv2.imread('/tmp/pv.ppm')

def sheet(pack, gid, out):
    T, tex, V = load(pack, gid)
    lo, hi = T[:, :3].min(0), T[:, :3].max(0); c = (lo + hi) / 2; L = (hi - lo).max()
    iv = V.get('iron_view'); ads = None
    if iv is not None:
        ads = render(T, tex, iv, iv + [0, 0, -100], 40, 960, 540)
        cv2.drawMarker(ads, (480, 270), (0, 0, 255), cv2.MARKER_CROSS, 18, 1)
        cv2.putText(ads, f'{gid}: прицел (iron_view)'.encode('ascii', 'replace').decode(), (8, 22), 0, 0.6, (0, 0, 255), 2)
    sv = [render(T, tex, c + [s * L * 1.3, 0, 0], c, 40, 480, 270) for s in (1, -1)]
    top = render(T, tex, c + [0.01, L * 1.3, 0], c, 40, 480, 270)
    hip = render(T, tex, c + [L * 0.6, L * 0.35, L * 0.9], c, 40, 480, 270)          # три четверти сзади-сверху
    small = np.vstack([np.hstack(sv), np.hstack([top, hip])])
    img = np.vstack([ads, small]) if ads is not None else small
    cv2.imwrite(out, img, [cv2.IMWRITE_JPEG_QUALITY, 85]); return out

if __name__ == '__main__':
    print(sheet(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else f'/tmp/pv_{sys.argv[2]}.jpg'))
