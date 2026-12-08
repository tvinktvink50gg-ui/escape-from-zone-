"""Сборка военных костюмов: python3 build_mil.py <папка> [имена…] → <папка>/<id>.glb и <id>.png"""
import sys, os, export_glb, suits_mil
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
names = sys.argv[2:] or list(suits_mil.SUITS)
for n in names:
    export_glb.export_glb(n, suits_mil.SUITS[n](), f'{out}/{n}.glb', f'{out}/{n}.png')
    print('ok', n)
