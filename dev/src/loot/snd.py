"""Звуки замков и шлюзов — синтез: python3 snd.py → assets/stalloot/sounds, sounds.json"""
import numpy as np, os, subprocess, json, scipy.signal as ss
D = os.path.dirname(os.path.abspath(__file__)) + '/res/assets/stalloot'; O = D + '/sounds'; os.makedirs(O, exist_ok=True); SR = 44100; R = np.random.default_rng(11)
t = lambda s: np.arange(int(s * SR)) / SR; f = lambda x, c, k, o=2: ss.sosfilt(ss.butter(o, c, k, fs=SR, output='sos'), x); nz = lambda s: R.standard_normal(int(s * SR)); env = lambda n, a, d: np.clip(n / max(a, 1e-4), 0, 1) * np.exp(-np.maximum(n - a, 0) / d)
def modes(sec, fr, dc, am=None, spread=0): n = t(sec); return sum((1 if am is None else am[i]) * np.sin(2 * np.pi * q * n + R.uniform(0, 6)) * np.exp(-n / d) for i, (q, d) in enumerate(zip(fr, dc)))
def mix(sec, *p):
    b = np.zeros(int(sec * SR))
    for at, x in p: i = int(at * SR); j = min(len(b), i + len(x)); b[i:j] += x[:j - i]
    return b
def ir(rt, dark, sec): n = f(nz(sec) * np.exp(-t(sec) / (rt / 6.9)), dark, 'low'); [n.__setitem__(slice(k, k + 40), n[k:k + 40] + f(nz(40 / SR), 4000, 'low') * 2) for k in (R.uniform(.007, .09, 9) * SR).astype(int)]; return n / np.sqrt((n ** 2).sum())
HALL = ir(2.6, 2600, 3); ROOM = ir(.5, 5000, .7)
def verb(x, wet, I=HALL, tail=1.6): x = np.concatenate([x, np.zeros(int(tail * SR))]); return x * (1 - wet) + ss.fftconvolve(x, I)[:len(x)] * wet * 2.2
def save(n, x, q=4): x = np.tanh(x / np.abs(x).max() * 1.15); x = x / np.abs(x).max() * .89; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libvorbis', '-q:a', str(q), f'{O}/{n}.ogg'], input=x.astype('<f4').tobytes(), check=True)
def tick(fr, d=.012, a=1): return a * (modes(.12, [fr, fr * 1.73, fr * 2.6, fr * 3.9], [d, d * .7, d * .5, d * .3], [1, .7, .5, .3]) + f(nz(.12), 3000, 'high') * env(t(.12), .0003, .003) * .8)
# ---- ключ: вошёл (штифты), повернулся, дужка отскочила
save('key_in', verb(mix(.5, *[(.02 + i * .035 + R.uniform(0, .008), tick(R.uniform(2600, 4200), .008, R.uniform(.3, .7))) for i in range(6)], (.0, f(nz(.26), [2500, 9000], 'band') * np.hanning(int(.26 * SR)) * .16), (.27, tick(1500, .02, 1.1))), .12, ROOM, .3))
save('key_turn', verb(mix(.4, (0, f(nz(.16), [900, 5000], 'band') * np.hanning(int(.16 * SR)) * .22), (.13, tick(1150, .024, 1.3)), (.165, tick(1900, .014, .8))), .14, ROOM, .3))
save('lock_open', verb(mix(.7, (0, tick(820, .04, 1.5)), (.012, modes(.6, [1240, 2110, 3370, 4900], [.12, .09, .06, .04], [.5, .35, .2, .12])), (.16, tick(1500, .02, .5)), (.23, tick(1320, .02, .35))), .16, ROOM, .4))
bp = lambda q, s: np.sign(np.sin(2 * np.pi * q * t(s))) * .4 * env(t(s), .002, 9) * np.clip((s - t(s)) / .004, 0, 1)
save('card_swipe', verb(f(nz(.34), [1200, 7000], 'band') * np.hanning(int(.34 * SR)), .1, ROOM, .2)); save('card_ok', f(mix(.36, (0, bp(1760, .07)), (.1, bp(2350, .16))), 6000, 'low')); save('gate_deny', f(mix(.5, (0, bp(330, .14)), (.2, bp(330, .2))), 3000, 'low'))
save('gate_press', verb(mix(.4, (0, tick(520, .02, 1.2)), (.01, f(nz(.05), 900, 'low') * env(t(.05), .001, .012) * 3), (.14, tick(760, .014, .7))), .12, ROOM, .3))
# ---- ревун: два тона, хрип динамика
def buzz(s): n = t(s); p = 2 * np.pi * np.cumsum(np.full(len(n), 392.) * (1 + .006 * np.sin(2 * np.pi * 27 * n))) / SR; x = ss.sawtooth(p) + .8 * ss.sawtooth(p * 1.26) + .4 * ss.sawtooth(p * .5); return np.tanh(f(x, [320, 2600], 'band') * 1.6) * np.clip(np.minimum(n / .015, (s - n) / .05), 0, 1)
save('gate_buzz', verb(buzz(.62), .34, HALL, 1.5))
def clunk(b, a=1): return a * (modes(1.2, [b, b * 1.9, b * 3.1, b * 4.7, b * 7.3], [.16, .11, .08, .05, .03], [1.4, .8, .6, .4, .25]) + f(nz(1.2), [60, 700], 'band') * env(t(1.2), .001, .035) * 2.6 + f(nz(1.2), 2200, 'high') * env(t(1.2), .0005, .008) * .5)
save('gate_bolt', verb(mix(1.6, (0, f(nz(.34), [300, 2600], 'band') * np.hanning(int(.34 * SR)) * .35), (.3, clunk(118, 1)), (.36, clunk(164, .5)), (.62, tick(900, .02, .4))), .3, HALL, 1.8))
n = t(1.9); save('gate_steam', verb(f(nz(1.9), [900, 9000], 'band') * np.clip(n / .02, 0, 1) * np.exp(-n / .55) + f(nz(1.9), [200, 900], 'band') * np.exp(-n / .2) * .8, .2, HALL, 1))
# ---- ход: гул привода, дребезг роликов, скрежет; медленный разгон и торможение
def move(s, base, groan):
    n = t(s); v = np.clip(np.minimum(n / .9, (s - n) / .8), 0, 1); v = v * v * (3 - 2 * v); ph = 2 * np.pi * np.cumsum(base * (.55 + .45 * v)) / SR; hum = f(sum(np.sin(ph * k + k) / k for k in range(1, 9)), 900, 'low'); r = f(nz(s), 160, 'low', 3); r = r / r.std(); rat = np.zeros(len(n)); k = 0.
    while k < s - .1: i = int(k * SR); q = tick(R.uniform(260, 420), .03, R.uniform(.2, .6)); e = min(len(rat), i + len(q)); rat[i:e] += q[:e - i] * v[i]; k += .11 / (.35 + .65 * v[i]) * R.uniform(.85, 1.15)
    g = np.zeros(len(n))
    for q in range(groan): a = R.uniform(.2, .7) * s; d = R.uniform(.7, 1.5); m = t(d); fr = R.uniform(150, 260) * (1 + R.uniform(-.25, .35) * np.sin(np.pi * m / d)) ; x = ss.sawtooth(2 * np.pi * np.cumsum(fr * (1 + .012 * f(nz(d), 30, 'low') * 9)) / SR); i = int(a * SR); x = f(x, [260, 1900], 'band') * np.hanning(len(m)); e = min(len(g), i + len(x)); g[i:e] += x[:e - i] * .5
    return (hum * .55 + r * .5 + rat * .9 + g * .55 + f(nz(s), [500, 2500], 'band') * .1) * (.12 + .88 * v)
save('gate_move', verb(move(4.6, 58, 2), .24, HALL, 1.2)); save('gate_move_small', verb(move(3.6, 66, 1), .24, HALL, 1.2)); save('gate_swing', verb(move(4.2, 41, 4), .3, HALL, 1.4))
save('gate_stop', verb(mix(2.2, (0, clunk(62, 1.7)), (.02, clunk(96, .8)), (.1, f(nz(.7), [120, 900], 'band') * env(t(.7), .002, .12) * .8), (.24, clunk(140, .22))), .38, HALL, 2.4))
# ---- дверь: ручка с язычком, тяжёлое полотно (срыв, петли, упор), упавший замок
save('door_handle', verb(mix(.6, (0, f(nz(.12), [700, 4200], 'band') * np.hanning(int(.12 * SR)) * .3), (.08, tick(640, .03, 1.1)), (.1, tick(1480, .02, .6)), (.13, clunk(210, .35))), .16, ROOM, .4))
def creak(s, lo, hi, rough, band):
    n = t(s); k = np.interp(n / s, [0, .12, .3, .55, .8, 1], [lo, hi * .8, lo * 1.15, hi, lo * 1.4, lo * .8]) * (1 + .05 * f(nz(s), 9, 'low') * 20); ph = np.cumsum(k) / SR; g = np.zeros(len(n)); i = np.nonzero(np.diff(np.floor(ph + rough * f(nz(s), 60, 'low') * 3)) > 0)[0]; g[i] = R.uniform(.4, 1, len(i)); x = sum(a * f(g, [q * .93, q * 1.07], 'band', 1) for q, a in band); return x / np.abs(x).max() * np.clip(np.minimum(n / .05, (s - n) / .2), 0, 1) * (.55 + .45 * np.abs(f(nz(s), 5, 'low')) * 12).clip(0, 1.2)
save('door_metal', verb(mix(2.2, (0, clunk(92, 1.0)), (.02, clunk(151, .5)), (.14, creak(1.15, 38, 96, .3, [(310, 1), (740, .9), (1330, .7), (2250, .35)]) * .55), (.1, f(nz(1.2), 240, 'low') * np.hanning(int(1.2 * SR)) * .5), (1.3, clunk(74, 1.35)), (1.36, clunk(128, .4)), (1.56, tick(700, .03, .3))), .26, HALL, 1.5))
save('door_wood', verb(mix(2.0, (0, clunk(140, .6)), (.12, creak(1.2, 26, 74, .5, [(240, 1), (520, 1), (980, .6), (1700, .2)]) * .7), (.1, f(nz(1.1), 300, 'low') * np.hanning(int(1.1 * SR)) * .25), (1.3, f(clunk(120, 1.1), 1500, 'low')), (1.48, tick(420, .02, .2))), .18, ROOM, .5))
save('lock_drop', verb(mix(1.1, (0, clunk(420, .8)), (.0, modes(.5, [1720, 2660, 4100], [.07, .05, .03], [.6, .4, .25])), (.17, clunk(470, .35)), (.18, tick(2300, .02, .5)), (.27, tick(1900, .015, .3)), (.33, tick(2100, .01, .15))), .2, ROOM, .5))
J = {k: ('blocks', d, v) for k, d, v in [('door_handle', 14, 1), ('door_metal', 32, 1), ('door_wood', 24, 1), ('lock_drop', 16, .9), ('key_in', 12, 1), ('key_turn', 12, 1), ('lock_open', 16, 1), ('card_swipe', 12, 1), ('card_ok', 14, .6), ('gate_deny', 14, .6), ('gate_press', 16, 1), ('gate_buzz', 40, .8), ('gate_bolt', 40, 1), ('gate_steam', 32, .8), ('gate_move', 48, 1), ('gate_move_small', 40, 1), ('gate_swing', 48, 1), ('gate_stop', 64, 1)]}
json.dump({k: dict(category=c, sounds=[dict(name='stalloot:' + k, attenuation_distance=d, volume=v)]) for k, (c, d, v) in J.items()}, open(D + '/sounds.json', 'w'), indent=1); print(len(J))
