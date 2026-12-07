"""Сборка «Военного разведчика» v2: python3 build_milscout.py <папка вывода> → meshes/milscout.bin, textures/suit/milscout.png"""
import sys, export2, suits_scout2
export2.export('milscout', suits_scout2.scout2(), sys.argv[1])
