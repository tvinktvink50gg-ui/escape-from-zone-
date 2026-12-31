"""Заборы и отбойники по земле. Линия делится на секции от столба до столба: крайние столбы стоят точно в углах и у проёмов,
длина секций чуть подгоняется, верх идёт наклонно вслед за землёй, соседние секции сходятся на одном столбе на одной высоте.
Чего нет — то нет целиком: пропавшая секция оставляет столбы, ломаная держится на своих. Модели — decor/fences.py."""
import math, numpy as np
from qw import R
S_ = 1.12; W_ = dict(picket=2.23 * S_, picketb=2.23 * S_, fence_po2=2.5 * S_, guard_rail=4. * S_); LEG = .8 * S_; LINES = []; STAT = {}
def _cut(a, b, gaps):
    """куски отрезка вне проёмов"""
    L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(2, int(L / .05)); t = np.linspace(0, 1, n + 1); x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t; ok = np.ones(n + 1, bool)
    for x0, z0, x1, z1 in gaps: ok &= ~((x >= x0) & (x <= x1) & (z >= z0) & (z <= z1))
    out = []; i = 0
    while i <= n:
        if ok[i]:
            j = i
            while j < n and ok[j + 1]: j += 1
            j > i and out.append((t[i], t[j])); i = j
        i += 1
    return out, L
def _near(p, l): (ax, az, bx, bz) = l; dx, dz = bx - ax, bz - az; q = dx * dx + dz * dz; t = max(0, min(1, ((p[0] - ax) * dx + (p[1] - az) * dz) / q)); return math.hypot(p[0] - ax - dx * t, p[1] - az - dz * t)
def ground(s, x, z): return s.y(x, z) + 1 - s.drop(x, z)
def heights(P, g, kind):
    """высота столбов: ломаная по земле — щель снизу хуже, чем утопленный низ"""
    n = len(P); rows, w, rhs = [], [], []
    for i in range(n - 1):
        L = math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]); m = max(4, int(L / .2))
        for k in range(m + 1): t = k / m; r = np.zeros(n); r[i] = 1 - t; r[i + 1] = t; rows.append(r); rhs.append(g(P[i][0] + (P[i + 1][0] - P[i][0]) * t, P[i][1] + (P[i + 1][1] - P[i][1]) * t))
    A_, b = np.array(rows), np.array(rhs); S = np.zeros((max(0, n - 2), n)); [S.__setitem__((i, slice(i, i + 3)), (1, -2, 1)) for i in range(n - 2)]; h = np.linalg.lstsq(A_, b, rcond=None)[0]; up = 8. if kind == 'fence_po2' else 2.2
    for _ in range(12): e = A_ @ h - b; q = np.sqrt(np.where(e > .04, up, 1.)); h = np.linalg.lstsq(np.concatenate([A_ * q[:, None], S * 1.3]), np.concatenate([b * q, np.zeros(len(S))]), rcond=None)[0]
    return h
def _place(s, i, a, b, ha, hb, w, prev=False, nxt=False, post=False, solo=False):
    """секция от (a, ha) до (b, hb); post — один столб в точке a, повёрнутый вдоль линии; solo — занять одну клетку, остальное рисует она (провода)"""
    q = s.q; dx, dz = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dz); yw = math.degrees(math.atan2(-dz, dx)); ya = round(yw / 5) * 5; d = math.radians(yw - ya); X, Z, Y = (a[0], a[1], ha) if post else ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (ha + hb) / 2); lx = L * math.cos(d)
    c8 = lambda v: max(-127, min(127, round(v))); bend = 0 if post else c8((lx / w - 1) * 128) & 255 | (c8((hb - ha) / lx * 64) & 255) << 8 | (c8(-math.tan(d) * 256) & 255) << 16
    x, y, z = math.floor(X), math.floor(Y + 1e-6), math.floor(Z); o = (round((X - x) * 16) - 8, round((Y - y) * 16), round((Z - z) * 16) - 8); C = q.form(i, ya % 360, o, bend); ux, uz = dx / L, dz / L
    own = lambda c: post or not (prev and (x + c[0] + .5 - a[0]) * ux + (z + c[2] + .5 - a[1]) * uz < 0 or nxt and (x + c[0] + .5 - b[0]) * ux + (z + c[2] + .5 - b[1]) * uz >= 0)
    cand = [c for c in C if own(c) and q.get(x + c[0], y + c[1], z + c[2]) in q.soft and y + c[1] >= s.y(x + c[0], z + c[2]) + 1]
    if not cand: return False
    m = min(cand, key=lambda c: (c[0] ** 2 + c[2] ** 2) * 4 + (c[1] - 1) ** 2); o = (o[0] - m[0] * 16, o[1] - m[1] * 16, o[2] - m[2] * 16)
    if max(map(abs, o)) > 127: return False
    return q.put(i, x + m[0], y + m[1], z + m[2], ya, o, bend=bend, own=(lambda c: False) if solo else lambda c: own((c[0] + m[0], c[1] + m[1], c[2] + m[2])))
def _blocked(s, a, b, h0, h1):
    """стена, ящик, дерево на пути"""
    n = max(3, int(math.hypot(b[0] - a[0], b[1] - a[1]) / .3)); bad = 0
    for k in range(1, n):
        t = k / n; x, z = math.floor(a[0] + (b[0] - a[0]) * t), math.floor(a[1] + (b[1] - a[1]) * t); y = max(s.y(x, z) + 1, math.floor(h0 + (h1 - h0) * t + .3))
        if any(s.q.get(x, y + j, z) not in s.q.soft and '_layer' not in R.states[s.q.get(x, y + j, z)][0] for j in (0, 1)): return True
    return False
def run(s, pts, gaps=(), miss=.05, i='fence_po2', bad=None, h=None, out=None, dup=1.6):
    """pts — ломаная (x, z); gaps — проёмы (коробки); h — готовая высота от точки (дорога), иначе по земле; out — точка внутри: лицом от неё"""
    r = s.r; w = W_[i]; bad = miss * .7 if bad is None else bad; pts = [tuple(map(float, p[:2])) for p in pts]; closed = len(pts) > 3 and pts[0] == pts[-1]
    if out is None and closed: out = (sum(p[0] for p in pts[:-1]) / (len(pts) - 1), sum(p[1] for p in pts[:-1]) / (len(pts) - 1))
    if out:                                                                            # лицо — справа по ходу
        a, b = pts[0], pts[1]; f = (-(b[1] - a[1]), b[0] - a[0]); pts = pts[::-1] if f[0] * (out[0] - a[0]) + f[1] * (out[1] - a[1]) > 0 else pts
    ch = []; cur = None                                                                # цепочки столбов без разрывов
    for a, b in zip(pts, pts[1:]):
        I, L = _cut(a, b, gaps); P = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        for t0, t1 in I:
            l = (t1 - t0) * L; n = max(1, round(l / w)); t0, t1 = (0. if t0 < 1e-3 else t0), (1. if t1 > 1 - 1e-3 else t1)
            if l < .42 * w: cur = None; continue
            if cur is None or t0 > 0: cur = [P(t0)]; ch.append(cur)
            cur += [P(t0 + (t1 - t0) * k / n) for k in range(1, n + 1)]; cur = cur if t1 == 1. else None
    done = 0
    for P in ch:
        H = [h(*p) for p in P] if h else list(heights(P, lambda x, z: ground(s, x, z), i)); n = len(P) - 1; st = []
        for k in range(n):
            mid = ((P[k][0] + P[k + 1][0]) / 2 + s.ox, (P[k][1] + P[k + 1][1]) / 2 + s.oz); d_ = math.atan2(P[k + 1][1] - P[k][1], P[k + 1][0] - P[k][0]); same = any(_near(mid, l) < dup and abs(math.sin(d_ - math.atan2(l[3] - l[1], l[2] - l[0]))) < .3 for l in LINES)
            st.append('dup' if same else 'wall' if _blocked(s, P[k], P[k + 1], H[k], H[k + 1]) else 'none' if r.random() < miss and not (i == 'guard_rail' and k in (0, n - 1)) else 'bad' if r.random() < bad else 'ok')
        if i == 'guard_rail':                                                          # упёрлись в стену — крайняя секция тоже уходит в землю
            for k, j in ((0, 1), (n, n - 1)): H[k] = max(H[j] - 2.4, min(H[k], ground(s, *P[k]) - .85))      # конец прячется в землю, даже если она ниже дороги
            for k in range(1, n):
                if st[k - 1] == 'wall' and st[k] != 'wall': H[k] -= .95
                elif st[k] == 'wall' and st[k - 1] != 'wall': H[k] -= .95
        i == 'guard_rail' and s.__dict__.setdefault('rail_log', []).append((st, [round(p, 1) for p in P[0]], [round(p, 1) for p in P[-1]]))
        loop = P[0] == P[-1]; has = lambda k: 0 <= k < n and st[k] in ('ok', 'bad') or loop and st[k % n] in ('ok', 'bad')
        for k in range(n + 1):
            if k < n and st[k] in ('ok', 'bad'):
                end = i != 'guard_rail' and not has(k + 1); nm = i + ('_end' if end else '_bad' if st[k] == 'bad' else ''); ang = lambda j: 0 <= j < n and abs((P[j + 1][0] - P[j][0]) * (P[k + 1][1] - P[k][1]) - (P[j + 1][1] - P[j][1]) * (P[k + 1][0] - P[k][0])) < .35 * math.dist(P[j], P[j + 1]) * math.dist(P[k], P[k + 1])
                ok = _place(s, nm, P[k], P[k + 1], H[k], H[k + 1], w, has(k - 1) and ang(k - 1), has(k + 1) and ang(k + 1)); done += bool(ok); STAT[nm if ok else 'не встало'] = STAT.get(nm if ok else 'не встало', 0) + 1; LINES.append((P[k][0] + s.ox, P[k][1] + s.oz, P[k + 1][0] + s.ox, P[k + 1][1] + s.oz))
                for t in np.linspace(0, 1, 6): x, z = int(P[k][0] + (P[k + 1][0] - P[k][0]) * t), int(P[k][1] + (P[k + 1][1] - P[k][1]) * t); s.mark(x, z, x, z)
            elif i != 'guard_rail' and not has(k - 1) and not (loop and k == n) and 'none' in (st[k] if k < n else '', st[k - 1] if k else '') and not {'wall', 'dup'} & {st[k] if k < n else '', st[k - 1] if k else ''} and r.random() < .8:       # одинокий столб пропавшей секции
                a, b = (P[k], P[k + 1]) if k < n else (P[k], (2 * P[k][0] - P[k - 1][0], 2 * P[k][1] - P[k - 1][1])); y = ground(s, *P[k]); _place(s, i + '_post', a, b, y, y, w, post=True) and STAT.__setitem__(i + '_post', STAT.get(i + '_post', 0) + 1)
    return done
def along(L_, side, off, i0, i1, ok):
    """отбойник вдоль дороги: L_ — ось (x, z, высота), side — ±1, off — отступ; ok(k) — где он нужен; концы уходят в землю. → список линий [(x, z, h)…]"""
    d = np.gradient(L_[:, :2], axis=0); d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]; E = np.stack([L_[:, 0] - d[:, 1] * side * off, L_[:, 1] + d[:, 0] * side * off, L_[:, 2]], 1); need = np.array([i0 <= k < i1 and bool(ok(k)) for k in range(len(L_))])
    for k in np.nonzero(need)[0]:                                                      # короткие разрывы закрываем
        g = np.nonzero(need[k + 1:k + 14])[0]
        if len(g) and g[0] > 0: need[k + 1:k + 1 + g[0]] = True
    out = []; k = 0; w = W_['guard_rail']
    while k < len(need):
        if not need[k]: k += 1; continue
        j = k
        while j + 1 < len(need) and need[j + 1]: j += 1
        if j - k >= 8:
            P = [E[k]]
            for q in range(k + 1, j + 1):
                if math.hypot(*(E[q, :2] - P[-1][:2])) >= w * .985: P.append(E[q])
            if len(P) > 2:
                P = [np.append(P[0][:2] - (P[1][:2] - P[0][:2]), P[0][2] - .95)] + P + [np.append(P[-1][:2] + (P[-1][:2] - P[-2][:2]), P[-1][2] - .95)]; out.append(P if side < 0 else P[::-1])
        k = j + 1
    return out
def rails(s, L_, off, i0, i1, ok, miss=0, bad=.1):
    """отбойник с обеих сторон, где обрыв: лицом к дороге, без разрывов"""
    for side in (-1, 1):
        for P in along(L_, side, off, i0, i1, lambda k: ok(k, side)): run(s, P, (), miss, 'guard_rail', bad, h=lambda x, z, P=P: float(min(P, key=lambda p: (p[0] - x) ** 2 + (p[1] - z) ** 2)[2]) + 1)
def picture(s, box, f, k=6):
    """проверка: вид сверху — секции (зелёные целые, жёлтые ломаные), клетки вещей и стен"""
    import cv2; x0, z0, x1, z1 = box; im = np.full(((z1 - z0) * k, (x1 - x0) * k, 3), 60, np.uint8)
    for z in range(z0, z1):
        for x in range(x0, x1): y = s.y(x, z); v = R.states[s.q.get(x, y + 1, z)][0]; c = 40 + (y * 23) % 90; im[(z - z0) * k:(z - z0 + 1) * k, (x - x0) * k:(x - x0 + 1) * k] = (c, c, c) if s.q.get(x, y + 1, z) in s.q.soft else (150, 90, 40) if v == 'staldecor:decor' else (60, 60, 160) if 'stal' in v else (90, 120, 90)
    for a, b, c, d in LINES: cv2.line(im, (int((a - s.ox - x0) * k), int((b - s.oz - z0) * k)), (int((c - s.ox - x0) * k), int((d - s.oz - z0) * k)), (60, 230, 60), 2, cv2.LINE_AA); cv2.circle(im, (int((a - s.ox - x0) * k), int((b - s.oz - z0) * k)), 3, (0, 220, 255), -1)
    cv2.imwrite(f, im)
