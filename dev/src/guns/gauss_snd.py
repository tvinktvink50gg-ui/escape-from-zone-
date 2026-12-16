"""Звуки «Изделия № 62» (свой синтез). Характер: жёсткий электрический удар без басового «бума» и без мультяшного «пиу».
Выстрел по слоям:
  1) взвод конденсаторов — короткий нарастающий писк с биением (0–90 мс);
  2) разряд — широкополосный треск с высоких частот, короткий;
  3) семь катушек срабатывают по очереди через 30 мс (как вспышки в анимации): металлические щелчки с призвуком;
  4) сверхзвуковой хлопок сердечника — острый N-образный щелчок;
  5) хвост: звон лонжеронов (негармонические призвуки), шипение и потрескивание остывающих разрядников, жужжание 600–900 Гц.
Издалека: только хлопок, разряд и звон, без высоких, длиннее эхо."""
import numpy as np, subprocess, os
SR = 44100
T_COIL = 0.03                                   # как в gauss_anim: катушки через 30 мс


def env(t, a, d): return np.clip(t / max(a, 1e-4), 0, 1) * np.exp(-np.maximum(t - a, 0) / d)


def hp(x, fc):                                  # срез низов (1-й порядок, дважды)
    from scipy.signal import lfilter
    a = 1 / (1 + 2 * np.pi * fc / SR)
    for _ in range(2): x = lfilter([a, -a], [1, -a], x)
    return x


def lp(x, fc):
    from scipy.signal import lfilter
    a = np.exp(-2 * np.pi * fc / SR)
    for _ in range(2): x = lfilter([1 - a], [1, -a], x)
    return x


def bp_noise(n, f0, f1, rng):                   # полосовой шум через спектр
    X = np.fft.rfft(rng.normal(0, 1, n)); f = np.fft.rfftfreq(n, 1 / SR)
    X[(f < f0) | (f > f1)] = 0
    x = np.fft.irfft(X, n); return x / (np.abs(x).max() + 1e-9)


def ring(t, freqs, dec, rng, amp=1.0):          # металлический звон: негармонические моды
    s = np.zeros_like(t)
    for k, f in enumerate(freqs):
        s += np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / (dec * (1 - 0.1 * k))) / (1 + 0.35 * k)
    return s * amp


def reverb(x, T60=0.9, wet=0.25, rng=None):    # хвост помещения/улицы — свёртка с затухающим шумом
    rng = rng or np.random.default_rng(5); n = int(SR * T60)
    ir = rng.normal(0, 1, n) * np.exp(-np.arange(n) / SR * 6.9 / T60); ir = lp(hp(ir, 300), 6000); ir /= np.sqrt((ir ** 2).sum())
    m = len(x) + n; F = np.fft.rfft(np.r_[x, np.zeros(n)]) * np.fft.rfft(np.r_[ir, np.zeros(len(x))])
    y = np.fft.irfft(F, m)[:len(x)]
    return x * (1 - wet) + y * wet * 3


def shot(far=False, seed=62):
    rng = np.random.default_rng(seed); T = 1.5; n = int(SR * T); t = np.arange(n) / SR
    s = np.zeros(n)
    # 1) взвод: писк 2,6 → 7 кГц с биением, обрывается на разряде
    tc = 0.09; m = t < tc
    f = 2600 + 4400 * (t / tc) ** 1.6
    ph = 2 * np.pi * np.cumsum(f) / SR
    charge = (np.sin(ph) + 0.6 * np.sin(ph * 1.013 + 1.0)) * np.clip(t / tc, 0, 1) ** 2 * m
    s += charge * 0.18
    t0 = tc                                     # момент разряда
    tt = np.maximum(t - t0, 0); on = t >= t0
    # 2) разряд: треск выше 1,5 кГц
    crack = bp_noise(n, 1500, 16000, rng) * env(tt, 0.0008, 0.018) * on
    s += crack * 1.0
    # потрескивание: редкие острые импульсы, гуще в начале
    imp = np.zeros(n)
    for _ in range(140):
        k = int((t0 + rng.exponential(0.12)) * SR)
        if k < n: imp[k] += rng.choice([-1, 1]) * rng.uniform(0.3, 1.0) * np.exp(-(k / SR - t0) / 0.25)
    s += hp(np.convolve(imp, np.exp(-np.arange(60) / 8.0), 'same'), 2500) * 0.45
    # 3) семь катушек: щелчок + короткий звон, каждая чуть выше тоном
    for k in range(7):
        tk = t0 + 0.02 + k * T_COIL; kk = int(tk * SR); L = int(0.09 * SR)
        if kk + L > n: continue
        tl = np.arange(L) / SR
        click = bp_noise(L, 2500, 14000, rng) * env(tl, 0.0003, 0.004)
        tone = ring(tl, [3100 + 180 * k, 4900 + 260 * k, 7300 + 300 * k], 0.022, rng)
        s[kk:kk + L] += (click * 0.55 + tone * 0.22) * (0.7 + 0.05 * k)
    # 4) хлопок сердечника на вылете
    tb = t0 + 0.02 + 7 * T_COIL; kb = int(tb * SR); L = int(0.012 * SR); tl = np.arange(L) / SR
    nwave = np.where(tl < 0.0012, 1 - 2 * tl / 0.0012, 0) * np.exp(-tl / 0.004)
    s[kb:kb + L] += hp(nwave, 900) * 1.1
    # 5) хвост
    tt2 = np.maximum(t - tb, 0); on2 = t >= tb
    s += ring(tt2, [1180, 2730, 4410, 6650, 9100], 0.35, rng, 0.16) * on2                 # звон лонжеронов
    buzz = np.sign(np.sin(2 * np.pi * 740 * t + 2 * np.sin(2 * np.pi * 31 * t)))           # жужжание остывающей батареи
    s += lp(hp(buzz, 400), 3500) * 0.07 * env(tt, 0.01, 0.35) * on
    s += bp_noise(n, 5000, 15000, rng) * 0.08 * env(tt, 0.005, 0.5) * on                 # шипение
    s = hp(s, 180)                                                                       # ничего низкого
    if far:
        s = lp(s, 2800) * 0.7
        s = reverb(s, 1.6, 0.45, rng)
    else:
        s = reverb(s, 0.7, 0.18, rng)
    return s / np.max(np.abs(s)) * 0.95


def charge():
    T = 0.6; t = np.arange(int(SR * T)) / SR
    f = 900 + 6000 * (t / T) ** 1.5; ph = 2 * np.pi * np.cumsum(f) / SR
    s = (np.sin(ph) + 0.5 * np.sin(ph * 1.01)) * np.clip(t / T, 0, 1) * 0.5
    return s / np.max(np.abs(s)) * 0.7


def write(path, s):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = (np.clip(s, -1, 1) * 32767).astype('<i2').tobytes()
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libvorbis', '-q:a', '6', path], input=raw, check=True)


def make(dirpath):
    write(os.path.join(dirpath, 'gauss_shoot.ogg'), shot()); write(os.path.join(dirpath, 'gauss_shoot_3p.ogg'), shot(True))
    write(os.path.join(dirpath, 'gauss_charge.ogg'), charge())


if __name__ == '__main__':
    import sys; make(sys.argv[1] if len(sys.argv) > 1 else '/tmp/gsnd')
