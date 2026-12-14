"""Звуки «Изделия № 62»: выстрел (щелчок разряда + треск + свист снаряда + гул), выстрел издалека, зарядка."""
import numpy as np, subprocess, os
SR = 44100
def env(t, a, d): return np.clip(t / max(a, 1e-4), 0, 1) * np.exp(-np.maximum(t - a, 0) / d)
def shot(far=False):
    rng = np.random.default_rng(62); T = 1.6; t = np.arange(int(SR * T)) / SR
    crack = rng.normal(0, 1, len(t)) * env(t, 0.001, 0.025)                                   # разряд
    buzz = np.sign(np.sin(2 * np.pi * 110 * t)) * 0.35 * env(t, 0.002, 0.12)                   # гул катушек
    zap = np.sin(2 * np.pi * (2400 * t + 9000 * t * t)) * env(t, 0.003, 0.09) * 0.5             # свист снаряда (вверх)
    whine = np.sin(2 * np.pi * (5200 - 2600 * np.clip(t / 1.2, 0, 1)) * t) * 0.12 * np.exp(-t / 0.5)  # затухающий писк конденсаторов
    boom = np.sin(2 * np.pi * 52 * t) * env(t, 0.004, 0.18) * 0.9
    s = crack * 0.9 + buzz + zap + whine + boom
    if far:                                                                                      # издалека: без высоких, тише, длиннее
        k = np.exp(-np.arange(400) / 60.0); k /= k.sum(); s = np.convolve(s, k)[:len(s)] * 0.6
    return s / np.max(np.abs(s)) * 0.95
def charge():
    T = 0.9; t = np.arange(int(SR * T)) / SR
    s = np.sin(2 * np.pi * (300 * t + 2600 * t * t)) * np.clip(t / 0.85, 0, 1) * 0.5 + np.sin(2 * np.pi * 50 * t) * 0.15
    return s / np.max(np.abs(s)) * 0.8
def write(path, s):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = (np.clip(s, -1, 1) * 32767).astype('<i2').tobytes()
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libvorbis', '-q:a', '5', path], input=raw, check=True)
def make(dirpath):
    write(os.path.join(dirpath, 'gauss_shoot.ogg'), shot()); write(os.path.join(dirpath, 'gauss_shoot_3p.ogg'), shot(True))
    write(os.path.join(dirpath, 'gauss_charge.ogg'), charge())
