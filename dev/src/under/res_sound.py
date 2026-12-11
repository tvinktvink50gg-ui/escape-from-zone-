"""Звуки подземки для stalunder: синтез ogg, sounds.json, блок-источник (модель, значок), язык.  Запускать после res_gen.py."""
import json, os, subprocess, sys, numpy as np, cv2
A = os.path.expanduser('~/w/under/res/assets/stalunder'); H = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, f'{H}/snd/synth.py', f'{A}/sounds/amb'], check=True)
subprocess.run([sys.executable, f'{H}/snd/rec.py', f'{H}/rec_src', f'{A}/sounds/amb'], check=True)
open(f'{A}/sounds/CREDITS.txt', 'w').write('Вороны, собаки, выстрелы: записи BigSoundBank.com (бесплатно, без отчислений), обработаны под «издалека».\n')
SND = {'drip': ('Капли', 3), 'plop': ('Капли в лужу', 3), 'flow': ('Журчание воды', 1), 'rats': ('Писк крыс', 3), 'scurry': ('Крысы бегают', 2),
       'creak': ('Скрип металла', 3), 'knock': ('Стук в трубах', 3), 'steam': ('Шипение пара', 2), 'hum': ('Гул трансформатора', 1), 'wind': ('Сквозняк', 1),
       'rumble': ('Далёкий обвал', 2), 'pebbles': ('Осыпаются камешки', 3), 'steps': ('Шаги вдали', 2), 'spark': ('Искрит проводка', 2), 'howl': ('Вой вдали', 2),
       'crow': ('Каркают вороны', 5), 'dog': ('Лают собаки вдали', 6), 'shots': ('Выстрелы вдали', 6)}
sj = {}; lang = json.load(open(f'{A}/lang/ru_ru.json'))
for k, (nm, n) in SND.items():
    files = [f'stalunder:amb/{k}'] if n == 1 else [f'stalunder:amb/{k}{i + 1}' for i in range(n)]
    sj[f'amb.{k}'] = {'sounds': [{'name': f, 'stream': False} for f in files], 'subtitle': f'subtitles.stalunder.{k}'}
    lang[f'subtitles.stalunder.{k}'] = nm
json.dump(sj, open(f'{A}/sounds.json', 'w'), ensure_ascii=False, indent=1)
# блок-источник: невидим, значок-динамик для предмета
os.makedirs(f'{A}/textures/item', exist_ok=True)
ic = np.zeros((16, 16, 4), np.uint8)
cv2.rectangle(ic, (2, 6), (4, 9), (70, 70, 70, 255), -1); cv2.fillConvexPoly(ic, np.int32([[4, 6], [8, 2], [8, 13], [4, 9]]), (95, 95, 95, 255))
for r_, c in ((4, (80, 200, 240, 255)), (7, (60, 160, 220, 255))): cv2.ellipse(ic, (8, 8), (r_, r_ + 1), 0, -55, 55, c, 1)
cv2.imwrite(f'{A}/textures/item/sound.png', ic)
json.dump({'parent': 'minecraft:block/block', 'textures': {'particle': 'stalunder:item/sound'}, 'elements': []}, open(f'{A}/models/block/sound.json', 'w'))
json.dump({'variants': {'': {'model': 'stalunder:block/sound'}}}, open(f'{A}/blockstates/sound.json', 'w'))
json.dump({'parent': 'minecraft:item/generated', 'textures': {'layer0': 'stalunder:item/sound'}}, open(f'{A}/models/item/sound.json', 'w'))
lang['block.stalunder.sound'] = 'Источник звука (подземка)'
for f in ('ru_ru', 'en_us'): json.dump(lang, open(f'{A}/lang/{f}.json', 'w'), ensure_ascii=False, indent=1)
print('sound res ok')
