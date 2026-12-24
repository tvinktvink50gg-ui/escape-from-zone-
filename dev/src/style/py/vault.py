"""Круглая гермодверь без дыр: python3 vault.py → style/res/stylepack/assets/stalloot/{gate/vault.bin, textures/gate/vault.png} поверх модели из stalloot.
Почему: loot/gates.py выкидывает грани, которых не видно у ЗАКРЫТОЙ двери (build(..., hide)), — у открытой на их месте дыры. Здесь дверь на время запекания отодвинута от рамы: видно и обод, и гнездо; ни одна грань не выброшена.
Саму модель берём из loot/gates.py как есть. Если её там поправят так же — эту накладку удалить."""
import sys, os, struct
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../../loot'); from PIL import Image; from gates import vault, build, np, cv2, shot
OUT = H + '/../res/stylepack/assets/stalloot/'; D = 430.; MOVE = ('door', 'bolts', 'disc')
m = vault(); mv_ = [m.parts[p].replace('.d', '') in MOVE for p in m.p]; m.t = [t + (0, 0, D) if s else t for t, s in zip(m.t, mv_)]; dz = np.array([0, 0, D]); m.dec = [(ax, sd, a + dz, b + dz, im, pi) if m.parts[pi].replace('.d', '') in MOVE else (ax, sd, a, b, im, pi) for ax, sd, a, b, im, pi in m.dec]
P, img = build(m, 2048, 40); os.makedirs(OUT + 'gate', exist_ok=True); os.makedirs(OUT + 'textures/gate', exist_ok=True); Image.fromarray(img[..., :3]).quantize(256, Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG).save(OUT + 'textures/gate/vault.png', optimize=True); tot = 0
with open(OUT + 'gate/vault.bin', 'wb') as o:                                   # формат — как в loot/gates.py
    o.write(struct.pack('>i', len(P)))
    for k, (T, N, UV) in P.items():
        T = T - (dz if k.replace('.d', '') in MOVE else 0); A = np.concatenate([T / 100, UV, N], 2).astype(np.float32); G = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); G /= np.linalg.norm(G, axis=1)[:, None] + 1e-9; Q = []; i = 0
        while i < len(A):                                                       # соседние треугольники одной грани — в четырёхугольник
            j = i + 1; ok = False
            if j < len(A) and G[i] @ G[j] > .9995:
                same = [(x, y) for x in range(3) for y in range(3) if np.abs(A[i, x] - A[j, y]).max() < 2e-4]
                if len(same) == 2: v0 = 3 - same[0][0] - same[1][0]; r = 3 - same[0][1] - same[1][1]; Q.append([A[i, v0], A[i, (v0 + 1) % 3], A[j, r], A[i, (v0 + 2) % 3]]); ok = True
            if not ok: Q.append([A[i, 0], A[i, 1], A[i, 2], A[i, 2]])
            i += 2 if ok else 1
        Q = np.array(Q); Q = np.concatenate([np.round(Q[..., :3] * 4096) / 4096, np.round(Q[..., 3:5] * 16384) / 16384, np.round(Q[..., 5:] * 128) / 128], 2).astype(np.float32); o.write(struct.pack('>B', len(k)) + k.encode() + struct.pack('>i', len(Q)) + Q.astype('>f4').tobytes()); tot += len(Q)
print('четырёхугольников', tot, list(P))
