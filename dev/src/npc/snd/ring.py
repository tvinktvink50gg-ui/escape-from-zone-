"""Писк в ушах после светошумовой: тон ~3,9 кГц с лёгким дрожанием и вторым тоном, нарастает за 0,1 с и тает 5 с.
python3 ring.py <выход.ogg>   (нужен ffmpeg с libvorbis)"""
import numpy as np, subprocess, sys, wave, tempfile, os
sr = 44100; T = 5.5
t = np.arange(int(sr * T)) / sr
f = 3900 + 25 * np.sin(2 * np.pi * 0.7 * t)                # чуть «плывёт», как настоящий звон
ph = 2 * np.pi * np.cumsum(f) / sr
s = np.sin(ph) + 0.25 * np.sin(ph * 1.0127) + 0.08 * np.sin(ph * 2.003)
s += 0.015 * np.random.default_rng(1).standard_normal(len(t))  # шипение
env = np.minimum(1, t / 0.1) * np.exp(-t / 1.9)
s = s * env / np.abs(s).max() * 0.8
pcm = (s * 32767).astype(np.int16)
tmp = tempfile.mktemp(suffix='.wav')
with wave.open(tmp, 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-c:a', 'libvorbis', '-q:a', '4', sys.argv[1]], check=True)
os.remove(tmp)
