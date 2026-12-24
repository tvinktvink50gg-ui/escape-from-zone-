"""Размер вещей: SCALE — во сколько раз вещь больше исходной модели. Меняет сетку, поэтому столкновения (Geo) растут вместе с ней.
python3 rescale.py [папка assets/staldecor] — привести готовые ресурсы к SCALE (сделанный размер хранится в decor.json, поле k — можно запускать повторно)."""
import json, os, sys, numpy as np
SCALE = dict(excavator=1.4, belaz=1.5, dozer=1.35, **{k: 1.2 for k in ('zil131 zil131_tent zil131_kung zil131_wreck vaz_red vaz_blue vaz_beige vaz_burnt vaz_wagon volga_black volga_white volga_militia mosk_green mosk_orange '
             'bukhanka bukhanka_med bukhanka_wreck uaz469 uaz469_wreck paz672 btr80 btr80_wreck t72 t72_wreck mtz80 mtz80_wreck').split()})
def scale(b, k): r = np.frombuffer(b, dtype=[('p', '>f4', 3), ('n', 'V8')], offset=8).copy(); r['p'] *= k; return b[:8] + r.tobytes()
if __name__ == '__main__':
    G = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/w/decor/res/assets/staldecor'; cat = json.load(open(G + '/decor.json'))
    for e in cat:
        k, h = SCALE.get(e['id'], 1.), e.get('k', 1.)
        if abs(k - h) > 1e-6: f = f"{G}/mesh/{e['id']}.dm"; b = open(f, 'rb').read(); open(f, 'wb').write(scale(b, k / h)); print(e['id'], h, '→', k)
        e.pop('k', None); e.update(k=k) if k != 1 else 0
    json.dump(cat, open(G + '/decor.json', 'w'), ensure_ascii=False, indent=0)
