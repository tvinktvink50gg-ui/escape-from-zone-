"""Размер вещей: SCALE — во сколько раз вещь больше исходной модели. Меняет сетку, поэтому столкновения (Geo) растут вместе с ней.
python3 rescale.py [папка assets/staldecor] — привести готовые ресурсы к SCALE (сделанный размер хранится в decor.json, поле k — можно запускать повторно)."""
import json, os, sys, numpy as np
SCALE = dict(board_nii=2.2, board_zavod=1.5, board_vch=1.35, excavator=1.4, belaz=1.5, dozer=1.35, emitter=2.2, radar=1.7, missile=1.3, heli_wreck=1.1, combine=1.15, science_pod=1.2, cupola=1.3, **{k: 1.5 for k in 'b_produkty b_apteka b_poshta b_bank b_militia b_rada b_shkola b_ambul b_inet b_kafe b_peruk b_bud b_sto b_avto b_mob b_sadok'.split()}, **{k: 1.2 for k in ('zil131 zil131_tent zil131_kung zil131_wreck vaz_red vaz_blue vaz_beige vaz_burnt vaz_wagon volga_black volga_white volga_militia mosk_green mosk_orange '
             'lanos_silver lanos_cherry lanos_taxi marshrutka scooter bukhanka bukhanka_med bukhanka_wreck uaz469 uaz469_wreck paz672 btr80 btr80_wreck t72 t72_wreck mtz80 mtz80_wreck').split()})
def scale(b, k): r = np.frombuffer(b, dtype=[('p', '>f4', 3), ('n', 'V8')], offset=8).copy(); r['p'] *= k; return b[:8] + r.tobytes()
if __name__ == '__main__':
    G = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/w/decor/res/assets/staldecor'; cat = json.load(open(G + '/decor.json'))
    for e in cat:
        k, h = SCALE.get(e['id'], 1.), e.get('k', 1.)
        if abs(k - h) > 1e-6: f = f"{G}/mesh/{e['id']}.dm"; b = open(f, 'rb').read(); open(f, 'wb').write(scale(b, k / h)); print(e['id'], h, '→', k)
        e.pop('k', None); e.update(k=k) if k != 1 else 0
    json.dump(cat, open(G + '/decor.json', 'w'), ensure_ascii=False, indent=0)
