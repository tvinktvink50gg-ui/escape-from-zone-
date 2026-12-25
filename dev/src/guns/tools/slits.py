# slits.py <пак> [ид…] — сквозные щели сбоку: тонкие (< 0,06) и длинные (> 0,5) просветы между деталями; в игре через них видно небо
import sys, os, glob; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import packview as pv, numpy as np, cv2
def run(pack, g, k=100):
    T, tex, V = pv.load(pack, g); q = T[:, :3].reshape(-1, 3, 3).astype(float)[:, :, [2, 1]]; o = q.reshape(-1, 2).min(0) - .2; e = q.reshape(-1, 2).max(0) + .2; W, H = np.ceil((e - o) * k).astype(int); m = np.zeros((H, W), np.uint8)
    for t in np.round((q - o) * k * 16).astype(np.int32): cv2.fillConvexPoly(m, t, 255, cv2.LINE_8, 4)
    r = []
    for ax in ((1, 7), (7, 1)):                                           # щель вдоль и поперёк ствола
        s = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones(ax[::-1], np.uint8)) & ~m; n, lb, st, _ = cv2.connectedComponentsWithStats(s, connectivity=8)
        for i in range(1, n):
            x, y, w, h, a = st[i]; L, D = (w, h) if ax[0] == 1 else (h, w)
            if L > .5 * k and D < .12 * k and a > L * .6: r.append((round(x / k + o[0], 2), round((x + w) / k + o[0], 2), round(y / k + o[1], 2), round((y + h) / k + o[1], 2)))
    return r
if __name__ == '__main__':
    p = sys.argv[1]
    for g in sys.argv[2:] or sorted(os.path.basename(f)[:-9] for f in glob.glob(p + '/assets/zone/geo_models/gun/*_geo.json')):
        try: r = run(p, g); print(f'{g:10s}', 'z0 z1 y0 y1: ' + '  '.join(map(str, r)) if r else 'ок')
        except Exception as x: print(g, 'ошибка', x)
