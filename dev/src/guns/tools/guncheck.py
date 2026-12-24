"""Проверка пушек из готового пака — то, что раньше ловили только в игре.
python3 guncheck.py <пак> [ид,ид…]  → отчёт в консоль + /tmp/gc_<ид>.jpg (прицел, бока) и /tmp/gc_all.jpg
Проверки:
  прицел  — камера в iron_view (как TACZ): под крестом должна быть мушка, над крестом — свободно;
  отрыв   — висящие в воздухе куски (силуэт сбоку распадается на части);
  текстура— доля треугольников со сплошной заливкой, UV вне 0…1;
  магазин — кость магазина не должна быть длиннее 40 % пушки (иначе при перезарядке уходит часть коробки)."""
import sys, os, json, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packview as pv

def bones_tris(pack, gid):
    geo = json.load(open(os.path.join(pack, 'assets/zone/geo_models/gun', f'{gid}_geo.json')))['minecraft:geometry'][0]
    out = {}
    for b in geo['bones']:
        pm = b.get('poly_mesh')
        if not pm or pv.extra(b) or b['name'].endswith('_illuminated') or b['name'].startswith(('lefthand', 'righthand')): continue
        P = np.array(pm['positions'], float); U = np.array(pm['uvs'], float)
        Q = np.array([[q[i][0] for i in range(4)] for q in pm['polys']]); QU = np.array([[q[i][2] for i in range(4)] for q in pm['polys']])
        out[b['name']] = (P, U, Q, QU)
    return out

def silhouette(B, res=900, skip=()):
    P = np.vstack([v[0] for k, v in B.items() if k not in skip]); lo, hi = P.min(0), P.max(0); s = (res - 20) / (hi[2] - lo[2])
    H = int((hi[1] - lo[1]) * s) + 20; m = np.zeros((H, res), np.uint8)
    for k, (P_, U, Q, QU) in B.items():
        if k in skip: continue
        X = ((P_[:, 2] - lo[2]) * s + 10).astype(np.int32); Y = ((hi[1] - P_[:, 1]) * s + 10).astype(np.int32)
        pts = np.stack([X, Y], 1)[Q]
        for q in pts: cv2.fillConvexPoly(m, q, 255)
    return m

def check(pack, gid):
    msg = []; B = bones_tris(pack, gid); T, tex, V = pv.load(pack, gid)
    # прицел
    iv = V.get('iron_view'); ads = None
    if iv is not None:
        W, H = 640, 360; ads = pv.render(T, tex, iv, iv + [0, 0, -100], 40, W, H)
        gun = (ads.astype(int).sum(2) < 740).astype(np.uint8); cx, cy = W // 2, H // 2
        above = gun[int(cy - 0.06 * H):cy - 4, int(cx - 0.008 * W):int(cx + 0.008 * W) + 1].mean()
        below = gun[cy + 1:int(cy + 0.05 * H), cx - 3:cx + 4].mean()
        if above > 0.9: msg.append('прицел: вид закрыт (целик/крышка перед глазом)')
        if below < 0.3: msg.append('прицел: под крестом нет мушки (норма только для пушек под оптику без открытого прицела)')
        cv2.drawMarker(ads, (cx, cy), (0, 0, 255), cv2.MARKER_CROSS, 16, 1)
    # отрыв
    m = silhouette(B); md = cv2.dilate(m, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(md); big = st[1:, cv2.CC_STAT_AREA].max() if n > 1 else 0
    flo = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 40 and st[i, cv2.CC_STAT_AREA] < big]
    if flo: msg.append(f'отрыв: {len(flo)} кусок(а) отдельно от пушки (сбоку)')
    sil = cv2.cvtColor(255 - m // 2, cv2.COLOR_GRAY2BGR)
    for i in flo:
        x, y, w, h = st[i, :4]; cv2.rectangle(sil, (x - 4, y - 4), (x + w + 4, y + h + 4), (0, 0, 255), 2)
    # текстура
    g = cv2.cvtColor(tex[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    sd = np.sqrt(np.maximum(cv2.blur(g * g, (31, 31)) - cv2.blur(g, (31, 31)) ** 2, 0))
    U = np.vstack([v[1][v[3]].mean(1) for v in B.values()]); out_uv = ((U < -0.01) | (U > 1.01)).any(1).mean()
    px = np.clip((U[:, 0] * tex.shape[1]).astype(int), 0, tex.shape[1] - 1); py = np.clip(((1 - U[:, 1]) * tex.shape[0]).astype(int), 0, tex.shape[0] - 1)
    flat = (sd[py, px] < 0.8).mean()
    if flat > 0.35: msg.append(f'текстура: {flat:.0%} граней сплошной заливкой (нужен перекрас recolor)')
    if out_uv > 0.01: msg.append(f'текстура: {out_uv:.0%} граней с UV вне 0…1 (полосы)')
    lum = g[py, px].mean()
    if lum > 150: msg.append(f'текстура: слишком светлая (яркость {lum:.0f})')
    # магазин
    allz = np.vstack([v[0] for v in B.values()])[:, 2]; L = np.ptp(allz)
    for mb in ('mag_standard', 'magazine', 'mag_and_bullet'):
        if mb in B:
            ml = np.ptp(B[mb][0][:, 2]) / L
            allp = np.vstack([v[0] for v in B.values()]); top_mag = B[mb][0][:, 1].mean() > (allp[:, 1].min() + allp[:, 1].max()) / 2   # магазин сверху (P90) — длинный по делу
            if ml > 0.40 and not top_mag: msg.append(f'магазин: кость {mb} длиной {ml:.0%} пушки — при перезарядке уйдёт лишнее')
            break
    side = pv.render(T, tex, (T[:, :3].min(0) + T[:, :3].max(0)) / 2 + [np.ptp(T[:, :3], 0).max() * 1.3, 0, 0], (T[:, :3].min(0) + T[:, :3].max(0)) / 2, 40, 640, 360)
    sil = cv2.resize(sil, (640, int(640 * sil.shape[0] / sil.shape[1])))
    sheet = np.vstack([np.hstack([ads if ads is not None else np.full((360, 640, 3), 255, np.uint8), side]),
                       np.hstack([cv2.copyMakeBorder(sil, 0, max(0, 200 - sil.shape[0]), 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))[:200], np.full((200, 640, 3), 255, np.uint8)])])
    for k, t in enumerate(msg or ['ок']):
        cv2.putText(sheet, t.encode('ascii', 'replace').decode()[:70], (650, 390 + 22 * k), 0, 0.5, (0, 0, 200), 1)
    cv2.imwrite(f'/tmp/gc_{gid}.jpg', sheet, [cv2.IMWRITE_JPEG_QUALITY, 80])
    return msg, ads

if __name__ == '__main__':
    pack = sys.argv[1]
    ids = sys.argv[2].split(',') if len(sys.argv) > 2 else sorted(f[:-9] for f in os.listdir(os.path.join(pack, 'assets/zone/geo_models/gun')) if f.endswith('_geo.json'))
    tiles = []
    for g in ids:
        try: msg, ads = check(pack, g)
        except Exception as e: msg, ads = [f'ошибка проверки: {e}'], None
        print(f'{g:10s}', '; '.join(msg) if msg else 'ок')
        t = cv2.resize(ads, (320, 180)) if ads is not None else np.full((180, 320, 3), 200, np.uint8)
        cv2.putText(t, g, (4, 16), 0, 0.5, (0, 0, 255) if msg else (0, 150, 0), 2); tiles.append(t)
    while len(tiles) % 6: tiles.append(np.full((180, 320, 3), 255, np.uint8))
    cv2.imwrite('/tmp/gc_all.jpg', np.vstack([np.hstack(tiles[i:i + 6]) for i in range(0, len(tiles), 6)]), [cv2.IMWRITE_JPEG_QUALITY, 80])
