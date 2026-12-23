"""Проверка звуков пака: python3 sndcheck.py <пак> — все ли файлы на месте, тишина/перегруз, сдвиг щелчка от кадра, похожие выстрелы"""
import sys, os, json, glob, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from sndmet import ld, SR
P = sys.argv[1] + '/assets/zone'; bad = 0; V = {}
def path(n): ns, q = n.split(':', 1); return f'{P}/tacz_sounds/{q}.ogg' if ns == 'zone' else None
for f in sorted(glob.glob(P + '/display/guns/*_display.json')):
    g = os.path.basename(f)[:-13]; S = json.load(open(f))['sounds']; J = json.load(open(f'{P}/animations/{g}.animation.json'))['animations']
    use = set(S.values()) | {e['effect'] for a in J.values() for e in a.get('sound_effects', {}).values()}
    for n in use:
        q = path(n)
        if q and not os.path.exists(q): print(g, 'НЕТ ФАЙЛА', n); bad += 1
    for k in ('reload_tactical', 'reload_empty', 'reload_loop'):
        if k in J and not J[k].get('sound_effects'): print(g, k, 'БЕЗ ЗВУКА'); bad += 1
    for k, a in J.items():
        T = [float(t) for t in a.get('sound_effects', {})]
        if T != sorted(T) or any(t < 0 or t > a['animation_length'] for t in T): print(g, k, 'ВРЕМЯ', T); bad += 1
    for q in glob.glob(f'{P}/tacz_sounds/{g}/*.ogg'):
        x = ld(q); n = os.path.basename(q)[:-4]; pk = np.abs(x).max()
        if pk < .02 or pk > 1.25 or (np.abs(x[-200:]).max() > .02 and not n.startswith('gauss')) or abs(x.mean()) > .01: print(g, n, f'пик {pk:.2f} конец {np.abs(x[-200:]).max():.3f}'); bad += 1
        if n in ('shoot', 'silence'):
            a = np.abs(x).max(1); i = int(np.argmax(a > a.max() * .2)) / SR
            if i > .012: print(g, n, f'начинается поздно {i * 1000:.0f} мс'); bad += 1
        if n == 'shoot':
            m = x.mean(1); r = []
            for s, e in ((0, .06), (.06, .25), (.25, .8)):
                X = np.abs(np.fft.rfft(m[int(s * SR):int(e * SR)], 32768)) ** 2; fr = np.fft.rfftfreq(32768, 1 / SR); b = 50 * 2 ** (np.arange(0, 25) / 3)
                r += [10 * np.log10(X[(fr >= l) & (fr < u)].sum() + 1e-9) for l, u in zip(b, b[1:])]
            V[g] = np.array(r)
D = sorted((float(np.sqrt(((V[a] - V[b]) ** 2).mean())), a, b) for a in V for b in V if a < b); print('самые похожие:', ' '.join(f'{a}={b} {d:.1f}дБ' for d, a, b in D[:14])); print('ошибок:', bad)
