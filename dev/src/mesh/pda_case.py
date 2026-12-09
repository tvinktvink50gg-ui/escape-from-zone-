"""3D-корпус КПК для мода stalpda: прорезиненный защищённый корпус с бамперами на углах, ручками по бокам,
антенной и ремешком. Координаты устройства: x вправо, y вниз (как у карты), лицевая плоскость z=0, корпус уходит в +z.
Вывод: pda.bin (int n; n×[x y z u v nx ny nz], треугольники) + pda_case.png. Ширина корпуса 2 (x∈[-1,1])."""
import sys, struct, numpy as np
from PIL import Image
from lp import Builder
import bake

PAL = dict(case='#4b5040', case2='#3e4335', rubber='#26282a', metal2='#7d7f78', dark='#1c1e1c', screen='#14261a',
           strap='#2f2c26', led='#c0352a', glow='#6fd38f', camo=['#4b5040', '#444935', '#53583f', '#3c4033'])
S = 16.0   # px на единицу: корпус 32 px шириной


def build(aspect=0.6):
    b = Builder(PAL)
    hw, hh, d = 16.0, 16.0 * aspect, 3.2
    B = 'body'
    # основной корпус (Builder: y вверх — переворачиваем при экспорте)
    b.box(B, (-hw * 0.93, -hh * 0.9, 0.15), (hw * 0.93, hh * 0.9, d), 1.4, 'case', soft=True)
    b.box(B, (-hw * 0.86, -hh * 0.8, d - 0.2), (hw * 0.86, hh * 0.8, d + 0.7), 1.0, 'case2', soft=True)       # задняя крышка
    for sx in (-1, 1):
        for sy in (-1, 1):                                                                                     # угловые бамперы
            cx, cy = sx * hw * 0.9, sy * hh * 0.86
            b.box(B, (cx - 2.6, cy - 2.6, -0.1), (cx + 2.6, cy + 2.6, d + 0.5), 1.1, 'rubber', soft=True)
        b.box(B, (sx * hw * 0.93 - 1.2, -hh * 0.45, 0.6), (sx * hw * 0.93 + 1.2, hh * 0.45, d - 0.4), 0.8, 'rubber', soft=True)  # боковые накладки
        b.box(B, (sx * (hw + 1.2) - 0.9, -hh * 0.38, 1.0), (sx * (hw + 1.2) + 0.9, hh * 0.38, d - 0.9), 0.6, 'case2', soft=True)  # ручки
        for yy in (-0.28, 0.28):
            b.box(B, (sx * hw * 0.93, hh * yy - 0.5, 1.2), (sx * (hw + 0.9), hh * yy + 0.5, d - 1.1), 0.3, 'case2', soft=True)
    for sx in (-1, 1):
        for sy in (-1, 1):                                                                                     # винты на крышке
            b.cyl(B, (sx * hw * 0.7, sy * hh * 0.62, d + 0.6), (sx * hw * 0.7, sy * hh * 0.62, d + 0.9), 0.55, 'metal2', seg=8)
    b.box(B, (-hw * 0.5, -hh * 0.25, d + 0.6), (hw * 0.5, hh * 0.25, d + 0.95), 0.3, 'strap', soft=True)    # ремешок на ладонь
    # антенна сверху справа
    ax = hw * 0.62
    b.cyl(B, (ax, hh * 0.9 - 0.2, d * 0.5), (ax, hh * 0.9 + 1.6, d * 0.5), 0.9, 'rubber', seg=10, bevel=0.2)
    b.cyl(B, (ax, hh * 0.9 + 1.6, d * 0.5), (ax, hh * 0.9 + 5.6, d * 0.5), 0.35, 'dark', seg=8)
    b.box(B, (-hw * 0.3, hh * 0.86, 0.8), (-hw * 0.1, hh * 0.98, 1.6), 0.15, 'led', emit=True)
    # экран — виден со стороны (у себя его закрывает интерфейс КПК)
    b.box(B, (-hw * 0.78, -hh * 0.62, 0.05), (hw * 0.78, hh * 0.7, 0.3), 0.2, 'screen')
    return b


def export(out_bin, out_png, aspect=0.6):
    bake.ATLAS = 512
    b = build(aspect); prims = b.finish(); tex, _ = bake.bake(prims, b.pal)
    Image.fromarray(tex).save(out_png)
    buf = bytearray(); n = 0
    for p in prims:
        V = p.V / S; N = p.N
        for q in p.Q:
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                for i in tri:
                    i = int(i)
                    buf += struct.pack('>8f', V[i, 0], -V[i, 1], V[i, 2], p.atlas_uv[i, 0], p.atlas_uv[i, 1], N[i, 0], -N[i, 1], N[i, 2]); n += 1
    open(out_bin, 'wb').write(struct.pack('>i', n) + buf)
    return n


if __name__ == '__main__':
    print(export(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.6))
