"""Пушки как в руках в игре: камера idle_view, свет и сглаживание — как в stalrefit (GunGpu). PACK=<пак> COL=3 python3 fpsheet.py <лист.jpg> [ид …]"""
import os, sys, glob, numpy as np, cv2; os.environ['RLIGHT']='1'; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import packview as pv
PK = os.environ.get('PACK', '/tmp/zg')
def shot(g, pk=PK, w=560, h=330, ss=3, fov=52):
    T, tex, V = pv.load(pk, g); e = np.array(V['idle_view'], float); t = cv2.resize(tex, None, fx=.999, fy=.999) if 0 else tex
    im = pv.render(T, t, e, e + [-4.2, -4.6, -20.], fov, w * ss, h * ss, -1); im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)[:, ::-1].copy(); cv2.putText(im, g, (6, 18), 0, .6, (0, 0, 230), 1); return im
if __name__ == '__main__':
    ids = sys.argv[2:] or sorted(os.path.basename(p)[:-9] for p in glob.glob(PK + '/assets/zone/geo_models/gun/*_geo.json')); n = int(os.environ.get('COL', '3')); L = [shot(g) for g in ids]
    while len(L) % n: L.append(L[0] * 0 + 255)
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(L[i:i + n]) for i in range(0, len(L), n)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
