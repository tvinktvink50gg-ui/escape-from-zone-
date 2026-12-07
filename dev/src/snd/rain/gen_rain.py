"""Синтез дождя: бесшовные петли (круговая FFT-фильтрация и капли по модулю длины) + капли с листвы."""
import numpy as np, subprocess
from scipy.signal import butter, sosfilt
SR = 44100; rng = np.random.default_rng(7)

def shaped(n, lo, hi, tilt=0.0):
    """бесшовный шум: спектр в полосе lo..hi с наклоном tilt (дБ/октаву)"""
    X = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR); f[0] = 1
    m = 1 / (1 + (lo / f) ** 4) / (1 + (f / hi) ** 4) * (f / 1000.0) ** (tilt / 6.02)
    return np.fft.irfft(X * m, n)

def drops(n, rate, f_lo, f_hi, dec_lo, dec_hi, amp_sigma=0.9, thud=False):
    """капли: короткий затухающий тон с «чирпом» вверх (пузырёк) + шумовой щелчок, разброс громкости лог-нормальный"""
    out = np.zeros(n + SR); k = rng.poisson(rate * n / SR)
    for _ in range(k):
        t0 = rng.integers(0, n); f0 = np.exp(rng.uniform(np.log(f_lo), np.log(f_hi)))
        dec = rng.uniform(dec_lo, dec_hi); L = int(dec * 6 * SR); tt = np.arange(L) / SR
        a = np.exp(rng.normal(0, amp_sigma)) * 0.1
        env = np.exp(-tt / dec)
        if thud: sig = np.sin(2 * np.pi * f0 * tt) * env
        else: sig = np.sin(2 * np.pi * (f0 * tt + f0 * 0.8 * tt * tt / (2 * dec * 6))) * env * 0.7
        click = rng.standard_normal(min(L, int(0.0015 * SR))) * np.exp(-np.arange(min(L, int(0.0015 * SR))) / (0.0004 * SR))
        sig[:len(click)] += click * 0.6
        out[t0:t0 + L] += sig * a
    out[:SR] += out[n:n + SR]   # петля: хвосты переходят в начало
    return out[:n]

def lp(x, f): return sosfilt(butter(2, f, 'lowpass', fs=SR, output='sos'), np.concatenate([x[-SR:], x]))[SR:]
def hp(x, f): return sosfilt(butter(2, f, 'highpass', fs=SR, output='sos'), np.concatenate([x[-SR:], x]))[SR:]

def swell(n, rate, depth):
    k = int(n / SR * rate) + 2; pts = rng.random(k); pts[-1] = pts[0]
    t = np.linspace(0, k - 1, n, endpoint=False); i = t.astype(int); f = t - i; f = f * f * (3 - 2 * f)
    return 1 - depth + depth * (pts[i] * (1 - f) + pts[(i + 1) % k] * f)

def save(name, y, gain):
    y = y / np.max(np.abs(y)) * gain
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', str(y.shape[1]), '-i', '-', '-c:a', 'libvorbis', '-q:a', '4', name + '.ogg'],
                   input=y.astype(np.float32).tobytes(), check=True)
    print(name, y.shape[0] / SR, 's')

def stereo(fn, n):
    return np.stack([fn(n), fn(n)], 1)

N = SR * 24
# мелкий дождь: тихое шипение + редкий отчётливый стук капель по листьям и земле
def light(n):
    bed = shaped(n, 900, 9000, -1.5); bed /= np.std(bed)
    d = drops(n, 70, 1800, 6000, 0.0015, 0.006); d /= np.std(d) + 1e-9
    return bed * 0.35 * swell(n, 0.15, 0.25) + d * 0.9
save('rain_light', stereo(light, N), 0.55)

# ливень: плотная широкая «стена» шума + густая дробь + низкий гул от массы воды
def heavy(n):
    bed = shaped(n, 300, 12000, -1.0); bed /= np.std(bed)
    rumble = shaped(n, 60, 400, -3); rumble /= np.std(rumble)
    d = drops(n, 900, 1200, 7000, 0.001, 0.004, 0.7); d /= np.std(d) + 1e-9
    sw = swell(n, 0.12, 0.35)
    return (bed * 1.0 + rumble * 0.35 + d * 0.55) * sw
save('rain_heavy', stereo(heavy, N), 0.8)

# под крышей / в помещении: глухая барабанная дробь по крыше + приглушённый шум снаружи
def roof(n):
    th = drops(n, 160, 180, 900, 0.008, 0.03, 0.8, thud=True); th /= np.std(th) + 1e-9
    bed = lp(shaped(n, 100, 3000, -3), 1200); bed /= np.std(bed)
    return lp(th * 0.8 + bed * 0.5, 2500) * swell(n, 0.12, 0.3)
save('rain_roof', stereo(roof, N), 0.7)

# одиночные крупные капли с листвы (после и во время дождя)
for i in range(4):
    n = int(SR * 0.6)
    d = np.zeros(n); f0 = rng.uniform(900, 2200); dec = rng.uniform(0.012, 0.03); L = int(dec * 8 * SR); tt = np.arange(L) / SR
    d[:L] = np.sin(2 * np.pi * (f0 * tt + f0 * 1.5 * tt * tt / (dec * 8))) * np.exp(-tt / dec)
    d[:60] += rng.standard_normal(60) * np.exp(-np.arange(60) / 15) * 0.5
    save(f'drip_{i}', d[:, None], 0.6)
