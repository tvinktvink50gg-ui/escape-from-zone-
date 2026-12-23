"""Вертолёт с грузом: модель Meshy (heli.glb) → assets/stalraid/heli.bin (позиции в блоках, нос +z) + текстура + размытый винт.  python3 heli.py <heli.glb>"""
import sys, os, numpy as np, cv2
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D + '/../mut'); import view
A = D + '/res/assets/stalraid/'; os.makedirs(A + 'textures/entity', exist_ok=True)
P, T, N, I, im = view.glb(sys.argv[1]); K = 10.0
c = P[I].mean(1); keep = ~((c[:, 0] > .755) & (np.abs(c[:, 2]) < .05) & ((c[:, 1] > .185) | (c[:, 0] < .84) & (c[:, 1] > .062))); I = I[keep]           # неподвижные лопасти хвостового винта — долой
R = lambda v: np.c_[v[:, 2], v[:, 1], -v[:, 0]]                                   # нос был на -x
P, N = R(P) * K, R(N); u = np.unique(I); m = np.zeros(len(P), int); m[u] = np.arange(len(u)); P, T, N, I = P[u], T[u], N[u], m[I]
P[:, 1] -= P[:, 1].min(); print('вершин', len(P), 'граней', len(I), 'размер', np.ptp(P, 0).round(1), 'втулка', [0, round((.285 + .3093) * K, 2), 2.4], 'хвост', [0, round((.175 + .3093) * K, 2), -8.0])
with open(A + 'heli.bin', 'wb') as f:
    f.write(np.array([len(P), len(I)], '>i4').tobytes()); f.write(np.c_[P, T, N].astype('>f4').tobytes()); f.write(I.astype('>i2').tobytes())
t = cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32); cv2.imwrite(A + 'textures/entity/heli.png', np.clip(t * 1.06, 0, 255).astype(np.uint8))
# винт: лопасти с «хвостом» размытия, картинка крутится целиком
def rotor(name, n, S, smear, chord):
    y, x = np.mgrid[0:S, 0:S].astype(np.float32); x = (x + .5) / S * 2 - 1; y = (y + .5) / S * 2 - 1; r = np.hypot(x, y); a = np.arctan2(y, x); al = np.zeros_like(r)
    for i in range(n):
        d = (a - i * 2 * np.pi / n) % (2 * np.pi); w = chord / np.maximum(r, .05); s = np.where(d < w, 1, np.where(d < smear, (1 - (d - w) / smear) ** 2 * .42, 0)); al = np.maximum(al, s)
    al *= np.clip((r - .06) / .02, 0, 1) * np.clip((.985 - r) / .012, 0, 1); al = np.maximum(al, .07 * (r < .97) * (r > .06)); g = 46 + 18 * (np.sin(r * 70) > .97) + 90 * (r > .93) * (r < .955)
    cv2.imwrite(A + f'textures/entity/{name}.png', np.dstack([g * .92, g, g * 1.02, al * 235]).clip(0, 255).astype(np.uint8))
rotor('rotor', 5, 1024, .75, .026); rotor('rotor_tail', 3, 256, 1.3, .07)
