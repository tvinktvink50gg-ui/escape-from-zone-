"""Звуки «Изделия № 62» (свой синтез). Характер: жёсткий электрический удар без басового «бума» и без мультяшного «пиу».
Без звона и чистых тонов (звучали «звоночком»). Выстрел по слоям:
  1) разгон 0,23 с: электрическая дуга гудит всё выше и громче (пила с дрожью + шум, рваная), семь «вжиков» катушек
     через 30 мс (как вспышки в анимации), потрескивание;
  2) выстрел как у СВД: N-волна пули, хлёсткий щелчок, тугой дульный удар, электрический дребезг разряда,
     перегруз (tanh) только на выстреле, эхо открытого места (5 отражений) и длинный хвост;
  3) хвост: шипение и треск остывающего разряда, дуга сползает вниз.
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


def arc_buzz(t, f, rng):
    """звук электрической дуги: пила с дрожащей частотой + шум, рваный по амплитуде (без чистых тонов)"""
    jit = 1 + 0.04 * np.convolve(rng.normal(0, 1, len(t)), np.ones(200) / 200, 'same') * 10
    ph = 2 * np.pi * np.cumsum(f * jit) / SR
    saw = 2 * ((ph / (2 * np.pi)) % 1) - 1
    flick = np.clip(np.convolve(rng.normal(0.6, 0.6, len(t)), np.ones(90) / 90, 'same'), 0, None)   # дуга «рвётся»
    return (saw * 0.6 + bp_noise(len(t), 800, 9000, rng) * 0.8) * flick


def crackle(n, t0, dens, dur, rng, fmin=2000):
    """потрескивание: острые импульсы, гуще в начале"""
    imp = np.zeros(n)
    for _ in range(int(dens * dur)):
        k = int((t0 + rng.exponential(dur / 3)) * SR)
        if 0 <= k < n: imp[k] += rng.choice([-1, 1]) * rng.uniform(0.3, 1.0)
    return hp(np.convolve(imp, np.exp(-np.arange(50) / 6.0), 'same'), fmin)


def shot(far=False, seed=62):
    rng = np.random.default_rng(seed); T = 2.0; n = int(SR * T); t = np.arange(n) / SR
    s = np.zeros(n)
    tb = 0.02 + 7 * T_COIL                       # вылет сердечника — как в анимации (после 7-й катушки)
    # 1) разгон: дуга гудит всё выше и громче, по катушкам — «вжик» за «вжиком»
    m = t < tb
    k = np.clip(t / tb, 0, 1)
    f = 140 + 1500 * k ** 1.7
    s += arc_buzz(t, f, rng) * (0.15 + 0.6 * k ** 1.5) * m * 0.85
    for c in range(7):
        tk = 0.02 + c * T_COIL; kk = int(tk * SR); L = int(0.022 * SR); tl = np.arange(L) / SR
        zap = bp_noise(L, 1200 + 350 * c, 9000, rng) * env(tl, 0.0015, 0.006)
        s[kk:kk + L] += zap * (0.75 + 0.15 * c)
    s += crackle(n, 0.0, 900, tb, rng) * 0.32 * m
    # 2) выстрел: резкий разряд + плотный «удар» средних частот (без баса)
    tt = np.maximum(t - tb, 0); on = t >= tb
    s += bp_noise(n, 1500, 16000, rng) * env(tt, 0.0002, 0.014) * on * 2.2                  # хлёсткий треск разряда (короткий, резкий)
    s += bp_noise(n, 600, 5000, rng) * env(tt, 0.0005, 0.035) * on * 0.9                    # тело треска
    s += bp_noise(n, 180, 700, rng) * env(tt, 0.001, 0.025) * on * 0.6                      # удар (короче)
    wl = int(0.035 * SR); tw = np.arange(wl) / SR; kw = int(tb * SR)                         # «хлыст»: свист с 7 до 1 кГц за 35 мс
    fw = 7000 * np.exp(-tw / 0.012) + 900; phw = 2 * np.pi * np.cumsum(fw) / SR
    s[kw:kw + wl] += (np.sin(phw) * 0.5 + bp_noise(wl, 2000, 12000, rng) * 0.5) * env(tw, 0.0003, 0.01) * 0.9
    L = int(0.01 * SR); tl = np.arange(L) / SR; kb = int(tb * SR)
    s[kb:kb + L] += hp(np.where(tl < 0.0008, 1 - 2 * tl / 0.0008, 0) * np.exp(-tl / 0.002), 900) * 2.0   # хлопок сердечника
    # 3) хвост: шипение и потрескивание остывающего разряда, дуга затухает и сползает вниз
    s += bp_noise(n, 3000, 14000, rng) * env(tt, 0.004, 0.28) * on * 0.18
    s += crackle(n, tb, 500, 0.5, rng) * 0.4 * on * np.exp(-tt / 0.35)
    s += arc_buzz(t, 1600 * np.exp(-tt / 0.08) + 200, rng) * env(tt, 0.002, 0.09) * on * 0.25
    # 4) как у СВД: хлёсткий сверхзвуковой щелчок + тугой дульный удар, разряд пробивает «электрическим» дребезгом
    kb = int(tb * SR); L = int(0.006 * SR); tl = np.arange(L) / SR
    nw = np.where(tl < 0.0012, 1 - 2 * tl / 0.0012, 0)                                      # N-волна пули
    s[kb:kb + L] += hp(nw, 1200)[:L] * 4.0
    s += bp_noise(n, 2500, 18000, rng) * env(tt, 0.0001, 0.006) * on * 3.0                  # щелчок
    s += bp_noise(n, 250, 2500, rng) * env(tt, 0.0008, 0.06) * on * 1.6                     # дульный удар
    s += bp_noise(n, 120, 400, rng) * env(tt, 0.002, 0.09) * on * 0.8                       # тело (не бас)
    zz = np.sign(np.sin(2 * np.pi * 95 * tt)) * bp_noise(n, 1500, 9000, rng)               # электрический дребезг разряда 95 Гц
    s += zz * env(tt, 0.001, 0.05) * on * 0.9
    s = hp(s, 110)
    sh = np.clip((t - tb + 0.002) / 0.004, 0, 1) * np.exp(-np.maximum(t - tb - 0.15, 0) / 0.1)   # «перегруз» только на выстреле
    s = s * (1 - sh) + np.tanh(s * 2.5) / np.tanh(2.5) * sh
    # эхо открытого места: отражения всё глуше и тише, потом длинный хвост
    dry = s.copy()
    for d, g_, f_ in ((0.085, 0.35, 5000), (0.21, 0.26, 3500), (0.38, 0.2, 2500), (0.62, 0.14, 1800), (0.95, 0.09, 1300)):
        k_ = int(d * SR); e_ = lp(dry, f_) * g_
        s[k_:] += e_[:n - k_]
    if far:
        s = lp(s, 2500) * 0.7; s = reverb(s, 2.2, 0.5, rng)
    else:
        s = reverb(s, 1.6, 0.2, rng)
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
