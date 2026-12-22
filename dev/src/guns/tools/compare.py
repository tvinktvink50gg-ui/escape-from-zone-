"""Было/стало для мелких деталей: одна деталь крупно с нескольких сторон, как в игре (задние грани не видны, свет односторонний),
столбцы «было | стало | разница», внизу сечения поперёк (было серым, стало красным).
python3 compare.py <пак> <ид> <было geo.json> cx cy cz [размер] [z сечений через запятую] → /tmp/cmp_<ид>.jpg"""
import sys, os, json, shutil, tempfile, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import packview as pv
def load_geo(pack, gid, geo_path):
    d = tempfile.mkdtemp(); g = os.path.join(d, 'assets/zone/geo_models/gun'); t = os.path.join(d, 'assets/zone/textures/gun/uv')
    os.makedirs(g); os.makedirs(t); shutil.copy(geo_path, os.path.join(g, gid + '_geo.json'))
    shutil.copy(os.path.join(pack, 'assets/zone/textures/gun/uv', gid + '.png'), t); return pv.load(d, gid)
def sections(geo_paths, zs, c, size, S=90):
    out = []
    for z in zs:
        im = np.full((int(size * 2 * S), int(size * 2 * S), 3), 255, np.uint8)
        for gp, col in zip(geo_paths, ((150, 150, 150), (0, 0, 230))):
            g = json.load(open(gp))['minecraft:geometry'][0]
            for b in g['bones']:
                pm = b.get('poly_mesh')
                if not pm or b['name'].startswith(('lefthand', 'righthand')): continue
                P = np.array(pm['positions'])
                for q in pm['polys']:
                    k = [cc[0] for cc in q]; V = P[k]
                    for tri in ((0, 1, 2), (0, 2, 3)):
                        T = V[list(tri)]; d = T[:, 2] - z
                        if d.min() >= 0 or d.max() <= 0: continue
                        pts = []
                        for i, j in ((0, 1), (1, 2), (2, 0)):
                            if (d[i] < 0) != (d[j] < 0): a = d[i] / (d[i] - d[j]); pts.append(T[i] + a * (T[j] - T[i]))
                        if len(pts) == 2:
                            p = [(int((q_[0] - c[0] + size) * S), int((c[1] + size - q_[1]) * S)) for q_ in pts]
                            cv2.line(im, p[0], p[1], col, 1, cv2.LINE_AA)
        cv2.putText(im, f'z={z}', (4, 14), 0, 0.45, (0, 0, 0), 1); out.append(im)
    return np.hstack(out)
if __name__ == '__main__':
    pack, gid, before = sys.argv[1:4]; c = np.array([float(v) for v in sys.argv[4:7]]); size = float(sys.argv[7]) if len(sys.argv) > 7 else 2.0
    zs = [float(v) for v in sys.argv[8].split(',')] if len(sys.argv) > 8 else [c[2]]
    A = load_geo(pack, gid, before); B = pv.load(pack, gid); W, H = 380, 300; dist = size * 4
    rows = []
    for e in ([1, 0.25, -0.5], [-1, 0.25, -0.5], [0.6, -0.8, -0.3], [-0.6, -0.8, -0.3], [0.01, 1, -0.2]):
        e = np.array(e, float); e = e / np.linalg.norm(e) * dist
        a = pv.render(A[0], A[1], c + e, c, 30, W, H, cull=-1); b = pv.render(B[0], B[1], c + e, c, 30, W, H, cull=-1)
        dif = cv2.absdiff(a, b).max(2); dm = cv2.applyColorMap(cv2.convertScaleAbs(dif, alpha=4), cv2.COLORMAP_JET); dm[dif < 4] = (255, 255, 255)
        rows.append(np.hstack([a, b, dm]))
    top = np.vstack(rows); cv2.putText(top, 'было', (5, 18), 0, 0.6, (0, 0, 255), 2)
    sec = sections([before, os.path.join(pack, 'assets/zone/geo_models/gun', gid + '_geo.json')], zs, c, size)
    sec = cv2.resize(sec, (top.shape[1], int(sec.shape[0] * top.shape[1] / sec.shape[1])))
    cv2.imwrite(f'/tmp/cmp_{gid}.jpg', np.vstack([top, sec]), [cv2.IMWRITE_JPEG_QUALITY, 82]); print(f'/tmp/cmp_{gid}.jpg')
