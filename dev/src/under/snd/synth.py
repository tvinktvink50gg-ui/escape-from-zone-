"""Звуки подземки: синтез (numpy/scipy) → моно ogg.  python3 synth.py <папка sounds>
Всё своё, без сэмплов: капли, бульки, журчание, крысы, скрип металла, стук в трубах, пар, гул трансформатора,
сквозняк, далёкий обвал, осыпь камешков, шаги вдали, искрение, вой вдали."""
import numpy as np, os, sys, subprocess, scipy.signal as ss
SR = 44100; OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); R = np.random.default_rng(7)
def t(sec): return np.arange(int(sec * SR)) / SR
def bp(x, lo, hi, o=2): return ss.sosfilt(ss.butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return ss.sosfilt(ss.butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return ss.sosfilt(ss.butter(o, f, 'high', fs=SR, output='sos'), x)
def noise(sec): return R.standard_normal(int(sec * SR))
def brown(sec): b = np.cumsum(noise(sec)); return hp(b - b.mean(), 20)
def env(n, a, d): e = np.ones(n); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na); return e * np.exp(-np.arange(n) / SR / max(d, 1e-4))
def place(buf, x, at):
    i = int(at * SR); j = min(len(buf), i + len(x)); buf[i:j] += x[:j - i]; return buf
def ir(rt=1.4, dark=3000, sec=2.5):
    n = noise(sec) * np.exp(-t(sec) / (rt / 6.9)); n = lp(n, dark)
    for k in range(6): n[int(R.uniform(.008, .06) * SR)] += R.uniform(.3, .8) * (1 if k % 2 else -1)   # ранние отражения бетона
    return n / np.sqrt(np.sum(n ** 2))
IR = ir(); IR_FAR = ir(2.2, 1600, 3.5)
def verb(x, wet=.35, far=False, tail=1.6):
    x = np.concatenate([x, np.zeros(int(tail * SR))]); w = ss.fftconvolve(x, IR_FAR if far else IR)[:len(x)]
    return x * (1 - wet) + w * wet * 3
def save(name, x, loop=False):
    if loop:                                                                    # бесшовная петля: кроссфейд хвоста с началом
        f = int(.5 * SR); x = x.copy(); x[:f] = x[:f] * np.linspace(0, 1, f) + x[-f:] * np.linspace(1, 0, f); x = x[:-f]
    x = x / (np.max(np.abs(x)) + 1e-9) * .89
    p = f'{OUT}/{name}.wav'; (x * 32767).astype(np.int16).tofile(p + '.raw')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', p + '.raw',
                    '-c:a', 'libvorbis', '-q:a', '3', f'{OUT}/{name}.ogg'], check=True); os.remove(p + '.raw')
# ---- капля о камень
def drip(f0):
    n = t(.09); ph = 2 * np.pi * np.cumsum(f0 * (1 - .45 * (1 - np.exp(-n / .012)))) / SR
    x = np.sin(ph) * env(len(n), .001, .022) + hp(noise(.09), 3000) * env(len(n), .0005, .004) * .4
    return verb(x, .45)
for i, f in enumerate((1700, 2100, 1450)): save(f'drip{i + 1}', drip(f))
# ---- капля в лужу: «бульк» с растущим тоном
def plop(f0):
    n = t(.14); ph = 2 * np.pi * np.cumsum(f0 * (1 + 1.4 * (1 - np.exp(-n / .03)))) / SR
    x = np.sin(ph) * env(len(n), .002, .035) + bp(noise(.14), 1500, 6000) * env(len(n), .001, .01) * .5
    return verb(x, .4)
for i, f in enumerate((520, 680, 430)): save(f'plop{i + 1}', plop(f))
# ---- журчание (петля 6 с)
sec = 6.5; x = bp(noise(sec), 300, 2200) * (0.6 + 0.4 * lp(np.abs(noise(sec)), 3) * 6)
for _ in range(90):                                                             # бульки
    place(x, np.sin(2 * np.pi * np.cumsum(R.uniform(300, 900) * (1 + t(.05) * 12)) / SR) * env(int(.05 * SR), .002, .012) * R.uniform(.5, 2), R.uniform(0, sec - .1))
save('flow', verb(x, .3, tail=0)[:int(sec * SR)], loop=True)
# ---- крысы: писк
def squeak(dur, f0):
    n = t(dur); f = f0 * (1 + .12 * np.sin(2 * np.pi * R.uniform(25, 45) * n) + R.uniform(-.2, .2) * n / dur)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * n / dur) ** 1.5
def rats(k):
    x = np.zeros(int(1.6 * SR)); tt = .05
    for _ in range(k):
        place(x, squeak(R.uniform(.04, .13), R.uniform(3200, 5600)) * R.uniform(.5, 1), tt); tt += R.uniform(.06, .25)
    for _ in range(25): place(x, hp(noise(.01), 2500) * env(int(.01 * SR), .0005, .002) * .25, R.uniform(0, 1.4))   # коготки
    return verb(x, .3)
for i, k in enumerate((3, 5, 2)): save(f'rats{i + 1}', rats(k))
# ---- крысы бегут
def scurry():
    x = np.zeros(int(1.3 * SR)); tt = .02
    while tt < 1.0:
        place(x, bp(noise(.012), 1800, 7000) * env(int(.012 * SR), .0005, .003) * (0.4 + .6 * np.sin(np.pi * tt)), tt); tt += R.uniform(.03, .07)
    place(x, squeak(.08, 4400) * .5, R.uniform(.2, .9)); return verb(x, .3)
for i in range(2): save(f'scurry{i + 1}', scurry())
# ---- скрип металла (stick-slip через резонансы)
def creak(dur):
    n = t(dur); f = 35 + 90 * (np.sin(np.pi * n / dur) ** .7) * R.uniform(.7, 1.2) + 10 * lp(noise(dur), 4) * 30
    ph = np.cumsum(f) / SR; pulse = (np.mod(ph, 1) < .08).astype(float) * (0.7 + .3 * noise(dur))
    x = sum(bp(pulse, fc * .92, fc * 1.08) * g for fc, g in ((R.uniform(450, 650), 1), (R.uniform(1100, 1500), .7), (R.uniform(2300, 2900), .4)))
    return verb(x * np.sin(np.pi * n / dur) ** .5, .45, tail=2)
for i, d in enumerate((1.4, 2.2, 1.0)): save(f'creak{i + 1}', creak(d))
# ---- стук в трубах
def clang(f0, d=.9):
    n = t(d); return sum(np.sin(2 * np.pi * f0 * m * n + R.uniform(0, 6)) * np.exp(-n / (d * .3 / m ** .5)) * g
                         for m, g in ((1, 1), (2.71, .6), (5.2, .4), (8.9, .25))) * env(len(n), .0005, 9)
def knock(k):
    x = np.zeros(int(2.4 * SR)); tt = .05; f0 = R.uniform(160, 320)
    for _ in range(k): place(x, clang(f0 * R.uniform(.97, 1.03)) * R.uniform(.6, 1), tt); tt += R.uniform(.12, .45)
    return verb(lp(x, 4000), .5, far=True, tail=2.5)
for i, k in enumerate((2, 4, 3)): save(f'knock{i + 1}', knock(k))
# ---- пар/шипение
def steam(d):
    n = t(d); x = hp(noise(d), 2200) * env(len(n), .08, d * .45) * (1 + .5 * lp(noise(d), 12) * 8)
    return verb(x, .25)
for i, d in enumerate((1.8, 3.0)): save(f'steam{i + 1}', steam(d))
# ---- гул трансформатора 50 Гц (петля 4 с, целое число периодов)
n = t(4.0); x = sum(np.sin(2 * np.pi * f * n) * g for f, g in ((50, .5), (100, 1), (150, .6), (200, .45), (300, .3), (400, .15)))
x = np.tanh(x * 1.6) * (1 + .08 * np.sin(2 * np.pi * .5 * n)); x = x + hp(noise(4.0), 5000) * .02
save('hum', np.concatenate([x, x[:int(.5 * SR)]]), loop=True)
# ---- сквозняк (петля 8 с)
sec = 8.5; base = lp(noise(sec), 900) * (0.6 + .4 * np.sin(2 * np.pi * t(sec) / sec * 2) ** 2)
fc = 500 + 250 * np.sin(2 * np.pi * t(sec) / sec * 3); wh = np.zeros_like(base)
for i in range(0, len(base), 2048):                                             # свист с плывущей частотой
    seg = noise(2048 / SR + .1)[:min(2048, len(base) - i)]; c = fc[i]; wh[i:i + len(seg)] = bp(seg, c * .96, c * 1.04, 1)
save('wind', base + wh * .5, loop=True)
# ---- далёкий обвал/гул
def rumble():
    d = 4.0; x = lp(brown(d), 160) * env(int(d * SR), .3, 1.4)
    for _ in range(6): place(x, lp(noise(.2), 400) * env(int(.2 * SR), .005, .05) * R.uniform(.5, 1.5) * 30, R.uniform(.2, 2))
    return verb(x, .5, far=True)
for i in range(2): save(f'rumble{i + 1}', rumble())
# ---- осыпь камешков
def pebbles(k):
    x = np.zeros(int(1.6 * SR)); tt = .02; gap = .12
    for _ in range(k):
        place(x, bp(noise(.015), 1500, 8000) * env(int(.015 * SR), .0003, .003) * R.uniform(.3, 1), tt); tt += gap * R.uniform(.5, 1.2); gap *= .88
    return verb(x, .45)
for i, k in enumerate((9, 14, 6)): save(f'pebbles{i + 1}', pebbles(k))
# ---- шаги вдали по бетону
def steps(k):
    x = np.zeros(int((k * .58 + .6) * SR))
    for i in range(k):
        th = bp(noise(.12), 1200, 4000) * env(int(.12 * SR), .01, .04) * .5; th[:int(.08 * SR)] += lp(noise(.08), 300) * env(int(.08 * SR), .003, .02) * 4
        place(x, th * R.uniform(.7, 1), .05 + i * .58 * R.uniform(.95, 1.05))
    return verb(lp(x, 2500), .6, far=True, tail=2.5)
for i, k in enumerate((5, 7)): save(f'steps{i + 1}', steps(k))
# ---- искрение проводки
def spark():
    d = .8; x = np.zeros(int(d * SR))
    for _ in range(40): place(x, hp(noise(.004), 3000) * R.uniform(.2, 1), R.uniform(0, .6))
    n = t(d); x += np.sign(np.sin(2 * np.pi * 100 * n)) * .15 * env(len(n), .01, .25)
    return verb(x, .25)
for i in range(2): save(f'spark{i + 1}', spark())
# ---- вой вдали (что-то живое в темноте)
def howl(f0, d=3.2):
    n = t(d); f = f0 * (1 + .35 * np.sin(np.pi * n / d) - .25 * n / d) * (1 + .01 * np.sin(2 * np.pi * 5 * n))
    saw = 2 * np.mod(np.cumsum(f) / SR, 1) - 1
    x = sum(bp(saw, fm * .9, fm * 1.1) * g for fm, g in ((600, 1), (1100, .6), (2500, .25))) * np.sin(np.pi * n / d) ** 1.2
    return verb(lp(x, 2000), .6, far=True, tail=3)
for i, f in enumerate((170, 135)): save(f'howl{i + 1}', howl(f))
# ================= поверхность: вороны, собаки вдали, далёкие выстрелы =================
def ir_out(sec=3.0):
    n = noise(sec) * np.exp(-t(sec) / .35) * .25; n = lp(n, 2500)
    for k in range(9):                                                          # эхо от леса и домов
        i = int(R.uniform(.12, 1.6) * SR); n[i:i + 400] += lp(noise(400 / SR), 1800) * np.exp(-i / SR / .7) * R.uniform(.6, 1.2)
    n[0] = 1; return n / np.sqrt(np.sum(n ** 2))
IR_OUT = ir_out()
def outdoor(x, wet=.35, cut=6000, tail=2.0):
    x = lp(np.concatenate([x, np.zeros(int(tail * SR))]), cut); w = ss.fftconvolve(x, IR_OUT)[:len(x)]
    return x * (1 - wet) + w * wet * 2.5
def formants(src, fs):
    return sum(bp(src, f * .85, f * 1.15) * g for f, g in fs)
def caw(d, f0):
    n = t(d); f = f0 * (1.08 - .2 * n / d) * (1 + .03 * noise(d) * 0)
    ph = np.cumsum(f) / SR; src = (np.mod(ph, 1) < .3).astype(float) - .3 + .35 * noise(d)
    src *= 1 + .5 * np.sin(2 * np.pi * 70 * n)                                   # хрип
    x = formants(src, ((1150, 1), (1900, .8), (3000, .45)))
    e = np.minimum(1, n / .015) * np.exp(-np.maximum(0, n - d * .55) / (d * .18)); return x * e
def crows(k, f0):
    x = np.zeros(int((k * .5 + .6) * SR)); tt = .05
    for _ in range(k): place(x, caw(R.uniform(.22, .36), f0 * R.uniform(.95, 1.05)), tt); tt += R.uniform(.36, .52)
    return outdoor(x, .3, 5500)
for i, (k, f) in enumerate(((3, 600), (2, 520), (4, 660))): save(f'crow{i + 1}', crows(k, f))
def bark(f0):
    d = .17; n = t(d); f = f0 * (1 + .35 * np.sin(np.pi * n / d)); ph = np.cumsum(f) / SR
    src = 2 * np.mod(ph, 1) - 1 + .6 * noise(d); x = formants(src, ((750, 1), (1400, .7), (2600, .35)))
    return x * np.minimum(1, n / .008) * np.exp(-n / .07)
def dogs(k, f0, answer):
    x = np.zeros(int(5.0 * SR)); tt = .05
    for _ in range(k): place(x, bark(f0 * R.uniform(.93, 1.07)), tt); tt += R.uniform(.28, .5)
    if answer:                                                                  # отвечает другая собака, ещё дальше
        tt += R.uniform(.4, .9)
        for _ in range(R.integers(2, 4)): place(x, lp(bark(f0 * 1.3), 1200) * .45, tt); tt += R.uniform(.3, .45)
    return outdoor(x[:int((tt + .3) * SR)], .55, 1700, 2.5)
for i, (k, f, a) in enumerate(((3, 420, False), (5, 380, True), (2, 470, False))): save(f'dog{i + 1}', dogs(k, f, a))
def shot(cut=1100, power=1.0):
    d = .5; n = t(d)
    crack = hp(noise(.006), 1500) * np.exp(-t(.006) / .0015)
    boom = lp(noise(d), 280) * np.exp(-n / .11) * 6 + np.sin(2 * np.pi * 55 * n) * np.exp(-n / .09) * 1.2
    x = boom.copy(); x[:len(crack)] += crack * .4
    return lp(x, cut) * power
def shots(pattern):
    x = np.zeros(int(6.0 * SR))
    if pattern == 'single': place(x, shot(), .05); end = .6
    elif pattern == 'double': place(x, shot(), .05); place(x, shot(), .05 + R.uniform(.5, .9)); end = 1.2
    elif pattern == 'burst':
        tt = .05
        for _ in range(R.integers(4, 8)): place(x, shot(1300, R.uniform(.8, 1)), tt); tt += .095
        end = tt + .2
    else:                                                                       # перестрелка: два ствола на разном удалении
        tt = .05
        for _ in range(14):
            far = R.random() < .5; place(x, shot(800 if far else 1300, .55 if far else 1.0), tt); tt += R.uniform(.08, .5)
        end = tt + .2
    return outdoor(x[:int(end * SR)], .6, 1600, 3.0)
for i, ptn in enumerate(('single', 'double', 'burst', 'fight')): save(f'shots{i + 1}', shots(ptn))
print('sounds ok', len([f for f in os.listdir(OUT) if f.endswith('.ogg')]))
