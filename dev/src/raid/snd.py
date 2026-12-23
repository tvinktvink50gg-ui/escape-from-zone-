"""Звуки рейда: сирена гражданской обороны, вертолёт, гул выброса — синтез.  python3 snd.py"""
import numpy as np, os, subprocess, scipy.signal as ss
D = os.path.dirname(os.path.abspath(__file__)); O = D + '/res/assets/stalraid/sounds'; os.makedirs(O, exist_ok=True); SR = 44100; R = np.random.default_rng(7)
f = lambda x, c, k, o=2: ss.sosfilt(ss.butter(o, c, k, fs=SR, output='sos'), x)
def save(n, x, q=4):
    x = x / np.abs(x).max() * .89; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libvorbis', '-q:a', str(q), f'{O}/{n}.ogg'], input=x.astype('<f4').tobytes(), check=True)
def ir(sec, rt, cut):
    t = np.arange(int(sec * SR)) / SR; n = f(R.standard_normal(len(t)) * np.exp(-t / rt), cut, 'low')
    for i in range(9): k = int(R.uniform(.09, 1.4) * SR); n[k:k + 500] += f(R.standard_normal(500), 1500, 'low') * 3 * np.exp(-k / SR)
    return n / np.sqrt((n ** 2).sum())
# сирена: роторная, раскрутка и спад, две близкие сирены вдали не в такт
def siren(T, base, up, det, ph):
    t = np.arange(int(T * SR)) / SR; e = np.clip(np.minimum(t / up, (T - .3 - t) / (T - up - 1.5)), 0, 1); hz = base * det * (.22 + .78 * (1 - (1 - e) ** 2.2)); p = 2 * np.pi * np.cumsum(hz) / SR + ph
    s = sum(np.sin(p * k + k) / k ** 1.15 * (1 if k % 2 else .55) for k in range(1, 9)) + .35 * np.sin(p * 1.2) ; s *= 1 + .12 * np.sin(p / 8); s = np.tanh(s * .9); return s * np.clip(e * 3, 0, 1) ** 1.3
T = 9.6; a = siren(T, 430, 3.2, 1, 0); b = np.zeros_like(a); q = siren(T - 1.1, 398, 3.4, 1, 1); b[int(1.0 * SR):int(1.0 * SR) + len(q)] = q[:len(b) - int(1.0 * SR)]
x = f(a, 2600, 'low') + .45 * f(b, 1200, 'low'); x = np.concatenate([x, np.zeros(int(1.6 * SR))]); w = ss.fftconvolve(x, ir(2.8, .7, 1800))[:len(x)]; save('siren', f(x * .5 + w * .9, 180, 'high'))
# вертолёт: петля ровно на 24 хлопка лопастей; хлопок = низкий импульс + шорох
n = 24; hz = 15.6; L = int(SR * n / hz); t = np.arange(L) / SR; out = np.zeros(L * 3)
for i in range(n * 3):
    k = int(i / hz * SR); m = int(.075 * SR); u = np.arange(m) / SR; g = np.exp(-u / .014) * np.sin(2 * np.pi * (62 + 190 * np.exp(-u / .006)) * u) * 1.5 + f(R.standard_normal(m), [180, 1500], 'band') * np.exp(-u / .018) * .75; g *= 1 + .16 * (i % 5 == 0) - .1 * (i % 5 == 3); e = min(len(out), k + m); out[k:e] += g[:e - k]
N = R.standard_normal(L); N = np.tile(N, 3); t3 = np.arange(L * 3) / SR; q = lambda h: round(h * L / SR) * SR / L
wh = .07 * np.sin(2 * np.pi * q(1180) * t3 + 1.5 * np.sin(2 * np.pi * q(5) * t3)) + .035 * np.sin(2 * np.pi * q(2365) * t3) + .02 * np.sin(2 * np.pi * q(3560) * t3); am = .6 + .4 * np.sin(2 * np.pi * hz * t3)
out = out + wh * am + f(N, [350, 3800], 'band') * .16 * am + f(N, 140, 'low') * .5; out += np.sin(2 * np.pi * q(31.2) * t3) * .25; save('heli', np.tanh(out[L:2 * L] * .9), 5)
# гул выброса: раскат и низкий рёв
T = 11; t = np.arange(T * SR) / SR; e = np.clip(t / .5, 0, 1) * np.exp(-np.maximum(t - 2.5, 0) / 3); z = f(R.standard_normal(len(t)), 95, 'low', 3); z = z / z.std() * (1 + .7 * f(R.standard_normal(len(t)), 3, 'low') / f(R.standard_normal(len(t)), 3, 'low').std())
c = np.zeros(len(t))
for k in range(26): i = int(min(T - 1, R.exponential(1.6) % 7) * SR); m = int(.6 * SR); c[i:i + m] += f(R.standard_normal(m), [70, R.uniform(300, 900)], 'band')[:len(c[i:i + m])] * np.exp(-np.arange(len(c[i:i + m])) / SR / R.uniform(.05, .2)) * R.uniform(.5, 1.5) * 4
y = (z * .5 + c + .3 * np.sin(2 * np.pi * (38 + 6 * np.sin(t * .9)) * t)) * e; y = y + ss.fftconvolve(y, ir(3, .9, 700))[:len(y)] * .8; save('rumble', np.tanh(y / y.std() * .5) * np.clip((T - t) / .6, 0, 1))
import json; json.dump({k: dict(category='ambient', sounds=[dict(name=f'stalraid:{k}', stream=k != 'heli', attenuation_distance=s)]) for k, s in (('siren', 64), ('heli', 220), ('rumble', 64))}, open(D + '/res/assets/stalraid/sounds.json', 'w'), indent=1)
