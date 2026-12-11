"""Вороны, собаки вдали, далёкие выстрелы — из настоящих записей BigSoundBank (бесплатно, без отчислений; bigsoundbank.com).
Исходники: https://bigsoundbank.com/UPLOAD/ogg/<id>.ogg — положить как rec_src/bsb_<id>.ogg.
Делает «издалека»: обрезка, срез верхов по расстоянию, эхо леса и домов.  python3 rec.py <папка rec_src> <папка sounds/amb>"""
import numpy as np, os, sys, subprocess, scipy.signal as ss
SRC, OUT = sys.argv[1], sys.argv[2]; SR = 44100; R = np.random.default_rng(3); os.makedirs(OUT, exist_ok=True)
def load(i, a=0, b=None):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{SRC}/bsb_{i}.ogg', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32).astype(np.float64); x = x[int(a * SR):int(b * SR) if b else None]
    f = int(.03 * SR); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f); return x
def lp(x, f, o=4): return ss.sosfilt(ss.butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return ss.sosfilt(ss.butter(o, f, 'high', fs=SR, output='sos'), x)
def ir_out(sec=3.2, rt=.45):
    t = np.arange(int(sec * SR)) / SR; n = R.standard_normal(len(t)) * np.exp(-t / rt) * .2; n = lp(n, 2200, 2)
    for _ in range(10):                                                         # отражения от леса и домов
        i = int(R.uniform(.12, 1.8) * SR); L = 600; n[i:i + L] += lp(R.standard_normal(L), 1600, 2) * np.exp(-i / SR / .8) * R.uniform(.5, 1.1)
    n[0] = 1; return n / np.sqrt(np.sum(n ** 2))
IR = ir_out()
def far(x, cut, wet, tail=2.5):
    x = hp(lp(np.concatenate([x, np.zeros(int(tail * SR))]), cut), 60); w = ss.fftconvolve(x, IR)[:len(x)]
    y = x * (1 - wet) + w * wet * 2.2
    k = np.nonzero(np.abs(y) > np.abs(y).max() * .003)[0]; return y[:k[-1] + int(.05 * SR)] if len(k) else y
def place(buf, x, at): i = int(at * SR); j = min(len(buf), i + len(x)); buf[i:j] += x[:j - i]; return buf
def save(name, x):
    x = x / (np.abs(x).max() + 1e-9) * .89; p = f'{OUT}/{name}.raw'; (x * 32767).astype(np.int16).tofile(p)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', p, '-c:a', 'libvorbis', '-q:a', '3', f'{OUT}/{name}.ogg'], check=True); os.remove(p)
# вороны (20–45 м): немного срезать верх, лёгкое эхо
for n, (i, a, b) in enumerate((('0754', 2.7, 6.0), ('0754', 8.0, 13.2), ('0754', 21.9, 24.6), ('3463', 0, None), ('0956', 0, None)), 1):
    save(f'crow{n}', far(load(i, a, b), 5000 if i == '0754' else 3800, .22, 1.2))
# собаки вдали (60–160 м): сильно срезать верх, много эха
for n, (i, a, b) in enumerate((('0288', .2, 4.6), ('0288', 3.3, 6.4), ('1546', 6.4, 9.4), ('1546', 14.0, 19.2), ('0916', 47.7, 51.5), ('0916', 67.3, 74.0)), 1):
    save(f'dog{n}', far(load(i, a, b), 1900, .5))
# далёкие выстрелы (150–400 м): только низ, долгое раскатистое эхо
s1, s2, smg, win, sg = load('2853'), load('2854'), load('0437', 0, 1.2), load('0397', .9, 2.2), load('0532', 1.2, 4.1)
save('shots1', far(s1, 1100, .65, 3.2))
d = np.zeros(int(1.6 * SR)); place(d, s2, 0); place(d, s1 * .9, R.uniform(.55, .9)); save('shots2', far(d, 1100, .65, 3.2))
save('shots3', far(smg, 1300, .6, 3.2))
save('shots4', far(win, 900, .7, 3.5))
save('shots5', far(sg, 1000, .65, 3.2))
ff = np.zeros(int(5.0 * SR)); tt = 0                                            # перестрелка: два ствола на разном удалении
for _ in range(9):
    pick = R.integers(3); src = (s1, s2, smg[:int(.5 * SR)])[pick]; dist = R.random() < .5
    place(ff, lp(src, 900 if dist else 1500) * (.5 if dist else 1), tt); tt += R.uniform(.25, .6)
save('shots6', far(ff[:int((tt + .6) * SR)], 1300, .6, 3.2))
print('rec ok')
