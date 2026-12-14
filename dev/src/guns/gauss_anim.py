"""Анимации «Изделия № 62». Выстрел в TACZ смешивается с базой сложением (blending), поэтому дуги прячем не масштабом,
а сдвигом: static_semi держит кости дуг и сгустка на 400 единиц ниже (вне кадра), выстрел добавляет +400 —
дуги вспыхивают по очереди от казны к дулу и мерцают, потом сгусток вылетает из ствола."""
from val_anim import ch
OFF = 400.0

def animations():
    hide = {('arc%d' % k): {'position': [0, -OFF, 0]} for k in range(7)}
    hide['bolt_fx'] = {'position': [0, -OFF, 0]}; hide['rail_fx'] = {'position': [0, -OFF, 0]}
    static = {'loop': True, 'animation_length': 0.0417, 'bones': dict(hide, selector={'rotation': [10, 0, 0]})}
    L = 1.1; B = {}; on = [0, OFF, 0]; off = [0, 0, 0]
    for k in range(7):
        t0 = 0.02 + (6 - k) * 0.03                     # arc6 — у казны, arc0 — у дула
        ks = [(0, off), (t0 - 0.001, off), (t0, on), (t0 + 0.035, on), (t0 + 0.036, off), (t0 + 0.05, off), (t0 + 0.051, on),
              (t0 + 0.11, on), (t0 + 0.111, off), (L, off)]
        B['arc%d' % k] = {'position': ch(ks, False)}
    tb = 0.02 + 7 * 0.03
    B['bolt_fx'] = {'position': ch([(0, off), (tb - 0.001, off), (tb, on), (tb + 0.04, [0, OFF, -3]), (tb + 0.2, [0, OFF, -60]), (tb + 0.201, off), (L, off)], False)}
    B['rail_fx'] = {'position': ch([(0, off), (tb - 0.051, off), (tb - 0.05, on), (tb - 0.02, on), (tb - 0.019, off), (tb, off), (tb + 0.001, on),
                                    (tb + 0.04, on), (tb + 0.041, off), (L, off)], False)}
    B['root'] = {'position': ch([(0, [0, 0, 0]), (tb, [0, 0, 0]), (tb + 0.03, [0, 0.25, 1.4]), (tb + 0.25, [0, 0.05, 0.2]), (L, [0, 0, 0])]),
                 'rotation': ch([(0, [0, 0, 0]), (0.15, [0.3, 0, 0.2]), (tb, [0, 0, 0]), (tb + 0.04, [4.5, 0.5, -1.5]), (tb + 0.3, [0.5, 0, 0]), (L, [0, 0, 0])])}
    B['bolt'] = {'position': ch([(0, [0, 0, 0]), (tb + 0.35, [0, 0, 0]), (tb + 0.45, [0, 0, 1.2]), (tb + 0.6, [0, 0, 0]), (L, [0, 0, 0])])}
    B['camera'] = {'rotation': ch([(0, [0, 0, 0]), (tb + 0.03, [1.2, 0, -0.4]), (tb + 0.3, [0, 0, 0]), (L, [0, 0, 0])])}
    return {'static_semi': static, 'static_auto': static, 'shoot': {'loop': False, 'animation_length': L, 'bones': B}}
