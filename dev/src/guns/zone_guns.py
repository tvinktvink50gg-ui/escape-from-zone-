"""Оружие Зоны: АС «Вал» и ВСС «Винторез».  python3 zone_guns.py <папка пака>"""
import sys
from gunkit import *

def val():
    G = Gun(); skeleton(G, 'ak74m'); receiver(G, 'poly'); suppressor(G, 'poly', 6.8); mag(G, 20)
    rp = G.rprism
    # складной скелетный приклад: верхняя трубка, наклонная нижняя, затыльник
    rp('stock_default', 'z', -0.85, 0.85, 6.3, 9.3, 5.7, 6.9, 'steel', 0.4)          # узел складывания
    G.cyl('stock_default', 'x', (7.0, 6.3), 0.32, -0.95, 0.95, 'steel', 8)           # ось шарнира
    G.cyl('stock_default', 'z', (0, 8.6), 0.3, 6.9, 15.95, 'tube', 8)
    n = 16
    for i in range(n):
        z0 = 6.9 + i * (9.05 / n); y = 6.4 - i * (2.1 / n)
        G.cyl('stock_default', 'z', (0, y), 0.3, z0, z0 + 9.05 / n + 0.05, 'tube', 8)
    rp('stock_default', 'y', -0.72, 0.72, 15.8, 16.8, 3.8, 9.25, 'steel', 0.35)      # затыльник
    rp('stock_default', 'y', -0.78, 0.78, 16.75, 17.25, 3.7, 9.35, 'rubber', 0.3)
    return G

def vss():
    G = Gun(); skeleton(G, 'ak74m'); receiver(G, 'wood'); suppressor(G, 'wood', 8.2, True); mag(G, 20)
    rp = G.rprism
    # деревянный скелетный приклад: гребень с щекой, нижняя планка от рукояти к носку, затыльник
    rp('stock_default', 'z', -0.82, 0.82, 7.55, 9.35, 5.7, 15.0, 'wood2', 0.7)
    rp('stock_default', 'z', -0.86, 0.86, 8.6, 9.55, 7.8, 13.6, 'wood', 0.45)       # щека
    n = 14
    for i in range(n):
        z0 = 5.0 + i * (10.0 / n); y = 2.0 + i * (1.0 / n)
        rp('stock_default', 'z', -0.7, 0.7, y, y + 1.15, z0, z0 + 10.0 / n + 0.05, 'wood2', 0.45)
    rp('stock_default', 'y', -0.84, 0.84, 6.6, 7.9, 1.8, 7.8, 'wood2', 0.5)          # перемычка у рукояти
    rp('stock_default', 'y', -0.82, 0.82, 14.4, 16.9, 2.6, 9.35, 'wood2', 0.6)      # затыльная часть
    rp('stock_default', 'y', -0.86, 0.86, 16.85, 17.3, 2.5, 9.45, 'rubber', 0.35)
    return G

# ================= иконки =================
GUNS = {
    'as_val': Spec(val(), 'АС «Вал»', 'Бесшумный автомат под 9×39. Тяжёлая пуля, тихий выстрел, 20 патронов.', 20, ['auto', 'semi'], 900, 8.5, 0.10,
                   en='AS Val', aim_time=0.22),
    'vss': Spec(vss(), 'ВСС «Винторез»', 'Бесшумная снайперская винтовка под 9×39. Точная и тихая, магазин на 20 патронов.', 20, ['semi'], 600, 10.5, 0.02,
                kind='sniper', iron_zoom=1.6, aim_time=0.3, en='VSS Vintorez', recipe_iron=30, recipe_logs=4),
}
if __name__ == '__main__':
    write_pack(sys.argv[1], GUNS); print('ok')
