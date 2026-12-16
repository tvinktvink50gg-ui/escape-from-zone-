"""Анимации «Изделия № 62». Выстрел в TACZ смешивается с базой сложением (blending), поэтому дуги прячем не масштабом,
а сдвигом: static_semi держит кости дуг и сгустка на 400 единиц ниже (вне кадра), выстрел добавляет +400 —
дуги вспыхивают по очереди от казны к дулу и мерцают, потом сгусток вылетает из ствола."""
from val_anim import ch
OFF = 400.0

def animations():
    static = {'loop': True, 'animation_length': 0.0417, 'bones': {'selector': {'rotation': [10, 0, 0]}}}   # вспышки уже опущены в самой модели
    L = 1.1; B = {}; on = [0, OFF, 0]; off = [0, 0, 0]
    for k in range(7):
        t0 = 0.02 + (6 - k) * 0.03                     # arc6 — у казны, arc0 — у дула
        ks = [(0, off), (t0 - 0.001, off), (t0, on), (t0 + 0.125, on), (t0 + 0.126, off), (L, off)]
        B['arc%d' % k] = {'position': ch(ks, False)}
        dn = [0, -OFF, 0]                                # варианты a/b сменяют друг друга каждые ~2 кадра — разряд «живёт»
        for v, ph in (('a', 0), ('b', 1)):
            kv = [(0, off)]
            for i in range(5):
                ts = t0 + i * 0.025
                kv += [(ts, off if (i + ph) % 2 == 0 else dn), (ts + 0.024, off if (i + ph) % 2 == 0 else dn)]
            kv += [(t0 + 0.126, off), (L, off)]
            B['arc%d%s_illuminated' % (k, v)] = {'position': ch(kv, False)}
    tb = 0.02 + 7 * 0.03
    B['bolt_fx'] = {'position': ch([(0, off), (tb - 0.001, off), (tb, on), (tb + 0.04, [0, OFF, -3]), (tb + 0.2, [0, OFF, -60]), (tb + 0.201, off), (L, off)], False)}
    B['rail_fx'] = {'position': ch([(0, off), (tb - 0.051, off), (tb - 0.05, on), (tb - 0.02, on), (tb - 0.019, off), (tb, off), (tb + 0.001, on),
                                    (tb + 0.04, on), (tb + 0.041, off), (L, off)], False)}
    B['root'] = {'position': ch([(0, [0, 0, 0]), (tb, [0, 0, 0]), (tb + 0.03, [0, 0.25, 1.4]), (tb + 0.25, [0, 0.05, 0.2]), (L, [0, 0, 0])]),
                 'rotation': ch([(0, [0, 0, 0]), (0.15, [0.3, 0, 0.2]), (tb, [0, 0, 0]), (tb + 0.04, [4.5, 0.5, -1.5]), (tb + 0.3, [0.5, 0, 0]), (L, [0, 0, 0])])}
    B['bolt'] = {'position': ch([(0, [0, 0, 0]), (tb + 0.35, [0, 0, 0]), (tb + 0.45, [0, 0, 1.2]), (tb + 0.6, [0, 0, 0]), (L, [0, 0, 0])])}
    B['camera'] = {'rotation': ch([(0, [0, 0, 0]), (tb + 0.03, [1.2, 0, -0.4]), (tb + 0.3, [0, 0, 0]), (L, [0, 0, 0])])}
    return {'static_semi': static, 'static_auto': static, 'shoot': {'loop': False, 'animation_length': L, 'bones': B}}
