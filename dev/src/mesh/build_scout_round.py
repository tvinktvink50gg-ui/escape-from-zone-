"""Прошлый «Разведчик» (suits_scout2), надетый на нового персонажа: голова скруглена как у bb_base
(углы противогаза и капюшона подтянуты к суперэллипсу, челюсть сужается к шее).
python3 build_scout_round.py <папка> -> milscout.glb, milscout.png"""
import sys, os, math
import numpy as np
import suits_scout2, export_glb

N = 4.5
JAW = [(23.5, 0.62), (24.15, 0.68), (24.45, 0.77), (24.9, 0.87), (25.5, 0.94), (26.3, 0.98), (27.0, 1.0)]


def warp_head(V, cz=0.3):
    V = V.copy()
    dx, dz = V[:, 0], V[:, 2] - cz
    L = np.hypot(dx, dz) + 1e-9
    c, s = np.abs(dx) / L, np.abs(dz) / L
    k = np.maximum(c, s) / (c ** N + s ** N) ** (1 / N)                  # квадрат -> скруглённый квадрат
    jy = np.interp(V[:, 1], [p[0] for p in JAW], [p[1] for p in JAW])     # сужение челюсти книзу
    front = np.clip(-dz / 2.0, 0, 1)
    V[:, 0] = dx * k * jy
    V[:, 2] = cz + dz * k * (jy + (1 - jy) * front * 0.85)               # перед лица почти не уходит назад
    return V


class Fake:
    def __init__(self, b):
        self.b, self.pal = b, b.pal

    def finish(self):
        prims = self.b.finish()
        for p in prims:
            if p.bone == 'head':
                p.V = warp_head(np.asarray(p.V, float))
        return prims


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    b = suits_scout2.scout2()
    export_glb.export_glb('milscout', Fake(b), os.path.join(out, 'milscout.glb'), os.path.join(out, 'milscout.png'))
    print('ok')
