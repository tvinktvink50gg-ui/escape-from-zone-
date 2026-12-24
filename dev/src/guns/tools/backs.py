"""Изнанки пушек: у многих моделей каждая грань есть дважды — лицо и изнанка с тёмной картинкой, но разрезаны они по-разному. Игра рисует обе на
одной глубине: чёрные чёрточки и треугольники в окне модификации и в руках. python3 backs.py <пак> [ид,ид] [write] — посчитать или убрать
изнанку, которую целиком накрывает более открытая встречная грань (вторую сторону stalrefit дорисует сам)."""
import sys, os, json, subprocess; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
import numpy as np, uplift as U, packpatch as pp
def tri(p):
    """треугольник записывать только как [a, b, c, c]: у [a, b, b, c] загрузчик считает нормаль по первым трём точкам — выходит ноль, грань чёрная (цевьё «Вала», 0.67)"""
    u = [p[0]]; [u.append(v) for v in p[1:] if v[0] != u[-1][0]]
    if len(u) > 1 and u[0][0] == u[-1][0]: u.pop()
    return u + [u[-1]] if len(u) == 3 else p
def run(pack, g, write):
    if not os.path.exists('/tmp/backs') or os.path.getmtime('/tmp/backs') < os.path.getmtime(HERE + '/backs.c'): subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-o', '/tmp/backs', HERE + '/backs.c', '-lm'], check=True)
    geo = pp.load(pack, g); L = []
    for b in geo['minecraft:geometry'][0]['bones']:
        pm = b.get('poly_mesh')
        if not pm or not pm['polys'] or b['name'].endswith('_illuminated') or b['name'].startswith(('lefthand', 'righthand', 'muzzle_flash')): continue
        P = np.array(pm['positions'], float); q = np.array([(k + [k[-1]])[:4] for k in pm['polys']]); i = q[:, :, 0]; t = np.concatenate([P[i[:, [0, 1, 2]]], P[i[:, [0, 2, 3]]]]); own = np.r_[np.arange(len(q)), np.arange(len(q))]
        k = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-9; L.append((pm, t[k], own[k], len(q), b['name']))
    if not L: return
    T = np.concatenate([l[1] for l in L]); bone = np.concatenate([np.full(len(l[1]), i) for i, l in enumerate(L)]); n = len(T); f = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); f /= np.linalg.norm(f, axis=1)[:, None]
    vis = U.openness(T.reshape(-1, 3), np.repeat(f, 3, 0), np.zeros((n * 3, 2)), np.zeros(n), n); drop = np.zeros(n, bool)
    def cover(s, live):
        with open('/tmp/bk_t.bin', 'wb') as h: h.write(np.int32(len(s)).tobytes()); h.write(T[s].astype(np.float32).tobytes()); h.write(live.astype(np.int32).tobytes())
        subprocess.run(['/tmp/backs', '/tmp/bk_t.bin', '/tmp/bk_o.bin'], check=True); return np.fromfile('/tmp/bk_o.bin', np.int32)
    m = np.abs(f).argmax(1); face = np.sign(f[np.arange(n), m]) > 0                 # при равной открытости остаётся одна и та же сторона
    for i in range(len(L)):                                                        # только внутри одной кости: детали ходят отдельно
        s = np.flatnonzero(bone == i); w = cover(s, np.ones(len(s))); a = np.flatnonzero(w >= 0); v, u = vis[s[a]], vis[s[w[a]]]; d = np.zeros(len(s), bool); d[a[(v < u - .02) | ((np.abs(v - u) <= .02) & ~face[s[a]])]] = True
        for _ in range(4):                                                         # убранная обязана быть накрыта оставшейся, иначе дыра
            bad = d & (cover(s, ~d) < 0)
            if not bad.any(): break
            d &= ~bad
        drop[s] = d
    cut = 0; at = 0
    for pm, t, own, m, name in L:
        d = drop[at:at + len(t)]; at += len(t); alive = np.zeros(m, bool); np.logical_or.at(alive, own, ~d); cut += m - alive.sum()
        if write: pm['polys'] = [tri(p) for p, k in zip(pm['polys'], alive) if k]
    if write: pp.save(pack, g, geo)
    print(f'{g:9s} граней {sum(l[3] for l in L):6d}, изнанок убрано {cut}', flush=True)
if __name__ == '__main__':
    pack = sys.argv[1]; ids = sys.argv[2].split(',') if len(sys.argv) > 2 and sys.argv[2] != 'all' else sorted(f[:-9] for f in os.listdir(pack + '/assets/zone/geo_models/gun') if f.endswith('_geo.json'))
    for g in ids: run(pack, g, 'write' in sys.argv)
