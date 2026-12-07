import numpy as np, subprocess
from scipy.signal import butter, sosfilt
SR = 44100; rng = np.random.default_rng(57)
def f(x, k, fr): return sosfilt(butter(2, fr, k, fs=SR, output='sos'), x)
for i in range(6):
    n = int(SR * 0.3); t = np.arange(n) / SR; y = np.zeros(n)
    # капля на сухую землю: мягкий пыльный «пф» + 2–4 крошечных удара песчинок, без звона
    for k in range(rng.integers(2, 5)):
        t0 = int(rng.uniform(0, 0.012) * SR); dec = rng.uniform(0.003, 0.008)
        a = (1.0 if k == 0 else rng.uniform(0.15, 0.4))
        burst = rng.standard_normal(n - t0) * np.exp(-np.arange(n - t0) / SR / dec) * a
        y[t0:] += burst
    y = f(f(y, 'lowpass', rng.uniform(600, 1100)), 'highpass', 90)
    grit = f(rng.standard_normal(n), 'bandpass', [2500, 6000]) * np.exp(-t / 0.004) * 0.05
    y = y + grit
    fade = np.minimum(1, np.arange(n) / (0.0015 * SR))      # мягкая атака
    y *= fade
    y = y / np.max(np.abs(y)) * 0.4
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libvorbis', '-q:a', '4', f'drip_{i}.ogg'],
                   input=y.astype(np.float32).tobytes(), check=True)
print('ok')
