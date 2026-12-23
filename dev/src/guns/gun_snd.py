"""Свои звуки всех пушек (кроме выстрела гаусса — он в gauss_snd.py).
  python3 gun_snd.py <пак> [ид,ид]
Источники — настоящие записи, CC0: The Free Firearm Sound Library (Ben Jaszczak, Brian Nelson, Kevin Heras,
Matthew Nanney). Где лежат: SRC/ff — git-зеркало buddingmonkey/FreeFirearmsSFXLibrary («Master Tracks», щелчки и
глушители), SRC/ss — blkpanfa/sidekick-sounds (выстрелы вблизи near и издали mid). Скачивание — README, «Звуки».
1) ВЫСТРЕЛ: слои записей near (калибр) + низкий удар + треск пули + ход затвора своего семейства + эхо из mid.
   Громкость и доля низов — как у стандартных пушек TACZ (tools/sndmet.py).
2) ПЕРЕЗАРЯДКА: моменты берутся из самой анимации (кость магазина ушла/встала, затвор назад/вперёд, крышка, патрон),
   пик щелчка ставится ровно на этот кадр: sound_effects в .animation.json."""
import sys, os, json, glob, subprocess, functools
import numpy as np
from scipy.signal import butter, sosfilt, lfilter
SR = 44100
SRC = os.environ.get('GUN_SND', '/tmp/gh')
MT = SRC + '/ff/Master Tracks/'
DIR = dict(A='1911', C='AK-47', D='AR-15', F='Bersa', G='Carl Gustav M45_Swedish K', J='Marvel Suppressed .22 Handgun', K='Model 12',
           M='Mosin Nagant', N='Mossberg', O='Nova', P='PPSh', Q='Ruger 10.22', S='Ruger Single Six', T='Savage 10 .300 Blackout',
           U='SKS', V='Smith & Wesson 642', W='Tikka', X='Walther PPQ')


# ---------------------------------------------------------------- основа
@functools.lru_cache(None)
def _ld(p):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    assert b, p
    return np.frombuffer(b, np.float32).reshape(-1, 2).astype(float)


def flt(x, lo=None, hi=None, o=2):
    if lo: x = sosfilt(butter(o, lo, 'hp', fs=SR, output='sos'), x, axis=0)
    if hi: x = sosfilt(butter(o, hi, 'lp', fs=SR, output='sos'), x, axis=0)
    return x


def pitch(x, p):                                   # как быстрее/медленнее проиграть: меняет и высоту, и длину
    if abs(p - 1) < 1e-3: return x
    q = np.arange(0, len(x) - 1, p)
    if p > 1: x = flt(x, hi=min(20000, 21000 / p))
    return np.stack([np.interp(q, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)


def fade(x, a=.0008, b=.02):
    x = x.copy(); n, m = max(1, int(a * SR)), max(1, min(len(x) // 2, int(b * SR)))
    x[:n] *= np.linspace(0, 1, n)[:, None]; x[-m:] *= (np.linspace(1, 0, m) ** 2)[:, None]; return x


def add(y, x, at=0., g=1.):
    i = int(at * SR); n = min(len(x), len(y) - i)
    if n > 0: y[i:i + n] += x[:n] * g


def mono(x): m = x.mean(1); return np.stack([m, m], 1)


# ---------------------------------------------------------------- щелчки (дубли внутри файла)
def takes(x, gap=.35):
    h = 220; m = x.mean(1); n = len(m) // h; e = np.sqrt((m[:n * h].reshape(n, h) ** 2).mean(1) + 1e-12)
    th = max(np.percentile(e, 20) * 6, e.max() * .06); out = []; s = last = None
    for i, o in enumerate(e > th):
        if o: s = i if s is None else s; last = i
        elif s is not None and (i - last) * h / SR > gap: out.append((s * h, last * h + h)); s = None
    if s is not None: out.append((s * h, last * h + h))
    return out


def clip(ref, p=1., lead=.03, tail=.16):
    """'C_10' или 'D_2.3' (третий дубль) → звук с пиком 1 и время пика"""
    k, _, t = ref.partition('.'); x = _ld(f'{MT}{DIR[k[0]]}/{k}.wav'); T = takes(x); s, e = T[int(t or 0) % len(T)]
    x = x[max(0, s - int(lead * SR)):e + int(tail * SR)]; x = flt(x, 70)
    x = fade(pitch(x, p), .004, .08); x = x / np.abs(x).max()
    return x, int(np.abs(x).max(1).argmax()) / SR


def stack(*L, dur=None):
    """несколько щелчков: (ref, сдвиг, громкость, высота)"""
    C = [(clip(r, p), at, g) for r, at, g, p in L]; n = max(int(at * SR) + len(c[0]) for c, at, g in C)
    y = np.zeros((n, 2))
    for (x, _), at, g in C: add(y, x, at, g)
    y /= np.abs(y).max(); return y, int(np.abs(y).max(1).argmax()) / SR


def cloth(d, seed, g=1.):                          # шорох одежды и ремня: шум, который «дышит»
    r = np.random.default_rng(seed); n = int(d * SR); x = flt(r.normal(0, 1, (n, 2)), 350, 5200)
    e = np.interp(np.arange(n), np.linspace(0, n, max(4, int(d * 22))), r.uniform(.05, 1, max(4, int(d * 22))) ** 2)
    x *= (e * np.sin(np.linspace(0, np.pi, n)) ** .7)[:, None]; return x / np.abs(x).max() * g


# семейства: из каких записей какая деталь. (список слоёв) — ref, сдвиг, громкость, высота
F = dict(
    ak=dict(out=[('C_11', 0, 1, 1)], ins=[('C_10', 0, 1, 1)], back=[('C_12', 0, 1, 1)], fwd=[('C_13', 0, 1, 1)], cyc=('C_14', 1.),
            sel=[('C_5', 0, 1, 1)], dry=[('C_7', 0, 1, 1)]),
    ar=dict(out=[('D_3.1', 0, 1, 1)], ins=[('D_4', 0, 1, 1)], back=[('D_9', 0, 1, 1)], fwd=[('D_13', 0, 1, 1)], cyc=('D_14', 1.),
            sel=[('D_19', 0, 1, 1)], dry=[('D_16', 0, 1, 1)]),
    poly=dict(out=[('D_3.2', 0, 1, .95)], ins=[('D_2', 0, .8, .95), ('X_4', .06, .6, .85)], back=[('U_3', 0, 1, 1.05)], fwd=[('U_4', 0, 1, 1.05)],
              cyc=('U_5', 1.05), sel=[('D_20', 0, 1, .95)], dry=[('U_6', 0, 1, 1)]),
    br=dict(out=[('N_11', 0, .8, .95), ('D_3.1', .05, .5, .85)], ins=[('N_10', 0, 1, .95), ('D_4', .02, .5, .85)], back=[('U_3', 0, 1, .9)],
            fwd=[('U_2', 0, 1, .9)], cyc=('U_5', .9), sel=[('D_19.1', 0, 1, .9)], dry=[('U_6', 0, 1, .92)]),
    smg=dict(out=[('G_9.1', 0, 1, 1)], ins=[('G_8', 0, 1, 1)], back=[('G_10', 0, 1, 1.05)], fwd=[('U_4', 0, 1, 1.18)], cyc=('D_14', 1.2),
             sel=[('D_20', 0, 1, 1.1)], dry=[('X_18', 0, 1, .9)]),
    ppsh=dict(out=[('P_7', 0, 1, .95)], ins=[('P_6', 0, 1, .95)], back=[('P_0', 0, 1, 1)], fwd=[('P_1', 0, 1, 1)], cyc=('G_3', 1.), sel=[('P_9', 0, 1, 1)],
              dry=[('P_1.1', 0, 1, 1)]),
    p45=dict(out=[('A_5', 0, 1, 1)], ins=[('A_4', 0, 1, 1)], back=[('A_7', 0, 1, 1)], fwd=[('A_17', 0, 1, 1)], cyc=('A_26', 1.), sel=[('A_30', 0, 1, 1)],
             dry=[('A_19', 0, 1, 1)]),
    p9=dict(out=[('X_5', 0, 1, 1)], ins=[('X_4', 0, 1, 1)], back=[('X_8', 0, 1, 1)], fwd=[('X_11', 0, 1, 1)], cyc=('X_23', 1.1), sel=[('F_22', 0, 1, 1)],
            dry=[('X_18', 0, 1, 1)]),
    pm=dict(out=[('A_3', 0, .7, 1.1), ('F_5', 0, 1, 1)], ins=[('F_4', 0, 1, 1)], back=[('F_8', 0, 1, 1)], fwd=[('F_17', 0, 1, 1)], cyc=('F_33', 1.1),
            sel=[('F_22', 0, 1, 1.08)], dry=[('F_23', 0, 1, 1)]),
    bolt=dict(out=[('N_11.1', 0, .8, 1), ('W_5', .06, .8, .9)], ins=[('N_10.1', 0, 1, 1), ('W_4', .02, .5, .9)], up=[('M_2', 0, 1, 1)], back=[('M_4', 0, 1, 1)],
              fwd=[('M_6', 0, 1, 1)], down=[('M_7', 0, 1, 1)], cyc=None, sel=[('M_11', 0, 1, 1)], dry=[('M_10', 0, 1, 1)]),
    awm=dict(out=[('W_5', 0, 1, .92)], ins=[('W_4', 0, .7, .92), ('D_4', .02, .8, .9)], up=[('W_6', 0, 1, .95)], back=[('W_9', 0, 1, .95)],
             fwd=[('W_12', 0, 1, .95)], down=[('W_6.1', 0, 1, .85)], cyc=None, sel=[('W_17', 0, 1, 1)], dry=[('W_13', 0, 1, 1)]),
    pump=dict(back=[('O_4', 0, 1, 1)], fwd=[('O_5', 0, 1, 1)], shell=['O_3.2', 'O_3.3', 'K_3.1', 'K_3.2'], cyc=None, sel=[('O_11', 0, 1, 1)], dry=[('O_8', 0, 1, 1)]),
    pump2=dict(back=[('K_0', 0, 1, 1)], fwd=[('K_1', 0, 1, 1)], shell=['K_3.1', 'K_3.2', 'O_3.2', 'O_3.3'], cyc=None, sel=[('K_12', 0, 1, 1)], dry=[('K_7', 0, 1, 1)]),
    mg=dict(out=[('P_7', 0, .8, .72), ('D_3.1', .05, .5, .7)], ins=[('P_6', 0, 1, .74), ('C_10', .04, .5, .8)], back=[('C_12', 0, 1, .8)], fwd=[('C_13', 0, 1, .8)],
            cyc=('C_14', .85), open=[('M_8', 0, 1, .85), ('C_4', .02, .5, .7)], close=[('M_9', 0, 1, .82), ('C_1', .015, .8, .75)],
            belt=['C_15.0', 'C_15.1', 'C_15.3'], sel=[('C_3', 0, 1, .9)], dry=[('C_7', 0, 1, .85)]),
    rev=dict(gate=[('S_0', 0, 1, 1)], gate2=[('S_1', 0, 1, 1)], shell=['S_2.%d' % i for i in range(1, 9)], turn='S_3', back=[('S_6', 0, 1, 1)], fwd=None, cyc=None,
             sel=[('S_5', 0, 1, 1)], dry=[('S_8', 0, 1, 1)]),
)
# ид: семейство, высота щелчков, рецепт выстрела
N = lambda s, k: f'{s}-near-shot{k}'
M_ = lambda s, k: f'{s}-mid-shot{k}'
AK, AR, SKS = 'automatic/ak-47', 'rifle/ar-15', 'rifle/sks'
MOS, BLK, AR6, SPR, TIK, L30, W32 = 'rifle/mosin-nagant', 'rifle/savage-10-300blk', 'rifle/arisaka', 'rifle/springfield-1917-3006', 'rifle/tikka', 'rifle/marlin-336', 'rifle/model-1894'
CG, PP = 'automatic/carl-gustav-m45', 'automatic/ppsh'
P45, P9, P38, SW = 'pistol/1911-45', 'pistol/walther-ppq', 'pistol/bersa', 'revolver/smith-wesson-642'
NV, M12, MSB, CD = 'shotgun/nova', 'shotgun/model-12', 'shotgun/mossberg', 'shotgun/charles-daly-12ga'
# near: [(запись, громкость, высота)], mid: (запись, громкость, высота), sub: (Гц, громкость, спад с), crack — треск пули, T — длина, lv — сдвиг громкости дБ


def R(near, mid, sub=(62, .8, .05), crack=.35, mech=.12, T=1.6, lv=0., sil='rifle', drive=1.6, lo=None):
    return dict(near=near, mid=mid, sub=sub, crack=crack, mech=mech, T=T, lv=lv, sil=sil, drive=drive, lo=lo)


G = dict(
    # 5,45: резкий и сухой, выше чем 7,62
    ak74m=('ak', 1.04, R([(N(AR, 1), .8, 1.04), (N(AK, 2), .6, 1.12)], (M_(AR, 1), .30, 1.04), (70, .7, .045), .45)),
    aks74u=('ak', 1.08, R([(N(AR, 2), .8, .94), (N(AK, 4), .8, 1.04)], (M_(AK, 1), .42, 1.06), (60, .95, .055), .55, lv=1.)),
    an94=('ak', 1.0, R([(N(AR, 1), .8, 1.10), (N(SKS, 5), .5, 1.12)], (M_(AR, 2), .28, 1.08), (74, .65, .04), .5, .16)),
    rpk16=('ak', .95, R([(N(AR, 2), .8, .98), (N(AK, 3), .6, 1.05)], (M_(AR, 1), .36, .97), (62, .85, .055), .4)),
    # 7,62×39: глуше и тяжелее
    akm=('ak', .97, R([(N(AK, 1), 1, 1.), (N(SKS, 1), .4, .95)], (M_(AK, 1), .32, 1.), (56, 1.0, .06), .3)),
    rpk=('ak', .92, R([(N(AK, 3), 1, .95), (N(SKS, 2), .4, .92)], (M_(AK, 1), .40, .95), (52, 1.05, .065), .28)),
    rpd=('mg', 1.05, R([(N(AK, 4), 1, .97), (N(SKS, 3), .5, 1.)], (M_(AK, 2), .36, .98), (54, 1.05, .06), .3, .2)),
    # 5,56
    m4a1=('ar', 1.0, R([(N(AR, 1), 1, 1.)], (M_(AR, 1), .30, 1.), (66, .8, .05), .4)),
    hk416=('ar', .95, R([(N(AR, 2), 1, .96), (N(AK, 2), .25, 1.1)], (M_(AR, 2), .32, .97), (62, .9, .05), .42, .16)),
    lr300=('ar', 1.05, R([(N(AR, 1), 1, 1.03), (N(SKS, 5), .8, 1.08)], (M_(AR, 2), .28, 1.02), (68, .75, .045), .38)),
    scarl=('poly', 1.0, R([(N(AR, 2), 1, .92), (N(SKS, 4), .35, 1.05)], (M_(AR, 1), .30, .94), (58, .95, .055), .34)),
    g36=('poly', 1.05, R([(N(AR, 1), 1, .98), (N(W32, 1), .8, .95)], (M_(AR, 1), .34, 1.), (64, .8, .05), .36)),
    aug=('poly', .97, R([(N(AR, 2), 1, 1.05), (N(W32, 2), .7, 1.22)], (M_(AR, 2), .30, 1.05), (70, .75, .045), .44)),
    l85a1=('poly', .92, R([(N(AR, 1), 1, .95), (N(BLK, 2), .8, 1.05)], (M_(AR, 1), .30, .96), (60, .85, .05), .32, .18)),
    sg550=('ar', .9, R([(N(AR, 2), 1, 1.0), (N(AR6, 2), .25, 1.15)], (M_(AR, 1), .38, 1.), (62, .85, .055), .46)),
    m249=('mg', 1.15, R([(N(AR, 1), 1, .94), (N(SKS, 3), .4, 1.05)], (M_(AR, 1), .36, .95), (56, 1., .055), .36, .22)),
    # 7,62×51 / ×54R / 7,92 / .338
    scarh=('br', 1.0, R([(N(SPR, 2), .7, 1.12), (N(SKS, 4), .8, .92)], (M_(SPR, 2), .32, 1.05), (50, 1.1, .065), .42, T=1.9)),
    g28=('br', 1.04, R([(N(MOS, 4), .9, 1.05), (N(SPR, 2), .6, 1.1)], (M_(MOS, 1), .34, 1.05), (52, 1.05, .07), .46, T=2.2)),
    sr25=('ar', .88, R([(N(MOS, 2), .9, 1.), (N(AR, 2), .5, .88)], (M_(SPR, 1), .34, 1.02), (52, 1.05, .065), .44, T=2.2)),
    svd=('br', .95, R([(N(MOS, 1), 1, 1.), (N(AR6, 2), .5, 1.05)], (M_(MOS, 2), .42, 1.), (48, 1.15, .075), .6, .16, T=2.6, lv=1.)),
    sv98=('bolt', 1.0, R([(N(MOS, 3), 1, .94), (N(TIK, 2), .5, 1.)], (M_(MOS, 1), .46, .96), (44, 1.25, .085), .6, 0, T=3., lv=1.5)),
    l96a1=('awm', 1.0, R([(N(SPR, 2), 1, .88), (N(TIK, 1), .7, .9), (N(MOS, 2), .5, .86)], (M_(TIK, 1), .50, .9), (38, 1.45, .10), .62, 0, T=3.2, lv=2.)),
    pkp=('mg', 1.0, R([(N(MOS, 1), 1, 1.04), (N(AK, 1), .5, .92)], (M_(MOS, 3), .32, 1.), (50, 1.15, .06), .42, .2, T=1.7)),
    mg42=('mg', .94, R([(N(AR6, 2), .9, 1.12), (N(MOS, 4), .7, 1.12)], (M_(AR6, 2), .26, 1.1), (56, 1.05, .045), .5, .2, T=1.4)),
    # 9×39: дозвуковая, выстрел через глушитель — только «пух», лязг и воздух
    as_val=('ak', 1.1, R([], None, (64, .5, .04), 0, .34, T=1.3, sil='val')),
    vss=('ak', 1.06, R([], None, (58, .55, .045), 0, .30, T=1.4, sil='vss')),
    groza=('ak', .98, R([(N(BLK, 2), 1, .96), (N(AK, 2), .35, .95)], (M_(BLK, 2), .34, .95), (52, 1., .06), .1, .18, sil='val')),
    # пистолетный патрон, автоматы
    vityaz=('ak', 1.14, R([(N(CG, 1), 1, 1.), (N(P9, 2), .4, .92)], (M_(CG, 1), .28, 1.), (72, .75, .04), .15, .16, sil='smg')),
    bizon=('ak', 1.10, R([(N(CG, 2), 1, .95), (N(P38, 2), .3, .95)], (M_(CG, 2), .28, .95), (68, .8, .042), .14, .18, sil='smg')),
    evo3=('smg', 1.08, R([(N(CG, 3), 1, 1.08), (N(P9, 3), .5, 1.05)], (M_(CG, 3), .22, 1.06), (78, .7, .035), .18, .14, T=1.2, sil='smg')),
    ppsh=('ppsh', 1.0, R([(N(PP, 1), 1, 1.), (N(PP, 5), .4, .94)], (M_(PP, 4), .26, 1.), (74, .8, .04), .3, .2, T=1.3, sil='smg')),
    mp7=('poly', 1.16, R([(N(PP, 2), .8, 1.12), (N(AR, 2), .45, 1.18)], (M_(PP, 1), .20, 1.1), (82, .65, .034), .4, .12, T=1.2, sil='smg')),
    p90=('poly', 1.10, R([(N(PP, 3), .8, 1.04), (N(AR, 1), .5, 1.12)], (M_(PP, 3), .20, 1.05), (78, .7, .036), .36, .14, T=1.2, sil='smg')),
    vector=('smg', .96, R([(N(P45, 2), 1, 1.02), (N(CG, 1), .4, .95)], (M_(P45, 1), .22, 1.), (62, .95, .045), .08, .16, T=1.3, sil='smg')),
    # пистолеты
    beretta=('p9', 1.0, R([(N(P9, 1), 1, 1.), (N(P38, 1), .3, 1.)], (M_(P9, 2), .30, 1.), (70, .85, .045), .16, .10, sil='pistol')),
    pm=('pm', 1.0, R([(N(P38, 2), 1, 1.03)], (M_(P38, 2), .26, 1.02), (76, .8, .04), .1, .12, T=1.4, sil='pistol')),
    usp=('p45', 1.04, R([(N(P45, 1), 1, 1.), (N(P9, 2), .25, .92)], (M_(P45, 1), .30, 1.), (58, 1., .05), .06, .10, sil='pistol')),
    tt33=('p45', 1.12, R([(N(PP, 4), 1, .96), (N(P9, 3), .5, 1.08)], (M_(PP, 2), .24, .98), (72, .85, .042), .36, .12, sil='pistol')),
    nagant=('rev', 1.0, R([(N(SW, 2), 1, 1.02), (N(PP, 5), .3, .92)], (M_(SW, 2), .26, 1.02), (66, .85, .045), .06, 0, sil='pistol')),
    deagle=('p45', .88, R([(N(P45, 1), .9, .86), (N(W32, 1), .7, .92), (N(SW, 1), .4, .85)], (M_(W32, 2), .36, .92), (46, 1.3, .07), .34, .12, T=2., lv=1.5, sil='pistol')),
    # 12 калибр
    mossberg=('pump', 1.0, R([(N(MSB, 2), 1, .98), (N(NV, 2), .4, .95)], (M_(MSB, 2), .38, 1.), (46, 1.35, .085), .1, 0, T=2.2, lv=1., sil='shot')),
    r870=('pump2', 1.0, R([(N(M12, 2), 1, 1.), (N(CD, 2), .5, .95)], (M_(M12, 2), .34, 1.), (44, 1.4, .09), .1, 0, T=2.2, lv=1., sil='shot')),
    spas=('pump', .92, R([(N(CD, 1), 1, .94), (N(MSB, 1), .5, .92)], (M_(CD, 1), .34, .95), (42, 1.45, .09), .1, .14, T=2.1, lv=1., sil='shot')),
    saiga=('ak', .9, R([(N(NV, 1), 1, 1.03), (N(AK, 1), .25, .9)], (M_(NV, 2), .32, 1.02), (48, 1.35, .075), .12, .18, T=1.8, lv=1., sil='shot')),
    usas=('br', .86, R([(N(NV, 2), 1, .92), (N(M12, 1), .4, .92)], (M_(MSB, 1), .32, .95), (42, 1.45, .08), .08, .2, T=1.7, lv=1., sil='shot')),
    gauss=('br', 1.02, None), sgauss=('br', .97, None),
)


# ---------------------------------------------------------------- выстрелы
RPM = {}                                            # темп — из data пушки


def rec(name, p, T):
    f = glob.glob(f'{SRC}/ss/gun/{name}.flac')[0]; x = _ld(f); a = np.abs(x).max(1); i = int(np.argmax(a > a.max() * .06))
    x = x[max(0, i - 40):]; x = pitch(x, p)[:int(T * SR)]; x = fade(x, .0005, .25)
    return x / np.sqrt((x[:int(.08 * SR)] ** 2).mean() + 1e-12) * .25          # одинаковая громкость первых 80 мс


def thump(f, d, T):                                # низкий удар в грудь: тон падает
    t = np.arange(int(T * SR)) / SR; fr = f * (1 + 1.5 * np.exp(-t / .012)); s = np.sin(2 * np.pi * np.cumsum(fr) / SR)
    s = np.tanh(1.8 * s * np.exp(-t / d)) * np.clip(t / .0015, 0, 1); return np.stack([s, s], 1) * .5


def crack_(T, seed):                               # треск пули: короткий шум высоких + N-волна
    r = np.random.default_rng(seed); n = int(T * SR); t = np.arange(n) / SR; x = flt(r.normal(0, 1, (n, 2)), 2500, 15000)
    x *= (np.exp(-t / .006) + .18 * np.exp(-t / .045))[:, None]; m = int(.0006 * SR); x[:m] += np.linspace(1.5, -1.5, m)[:, None]; return x * .5


def rms(x, a, b): return np.sqrt((x[int(a * SR):int(b * SR)] ** 2).mean() + 1e-12)


BANDS = (30, 120, 400, 1500, 5000, 16000)
# доли частот первых 0,3 с, % — под класс оружия (сняты мерки у пушек TACZ, sndmet.py)
TONE = dict(rifle=(37, 25, 16, 13, 9), heavy=(41, 27, 15, 10, 7), smg=(28, 29, 20, 14, 9), pistol=(27, 31, 21, 13, 8), shot=(43, 32, 11, 9, 5),
            sil=(20, 26, 24, 19, 11), far=(30, 30, 26, 11, 3))


def eq(y, want, amt=.85, lim=11.):
    """плавно подгоняет частоты к долям want; фильтр минимальной фазы — без «предэха» перед щелчком"""
    for _ in range(2):
        n = 1 << 17; X = np.abs(np.fft.rfft(y[:int(.3 * SR)].mean(1), n)) ** 2; f = np.fft.rfftfreq(n, 1 / SR); T = X.sum(); h = []
        for l, u, w in zip(BANDS, BANDS[1:], want): h.append(np.clip(10 * np.log10(w / 100 / max(X[(f >= l) & (f < u)].sum() / T, 1e-6)) * amt, -lim, lim))
        c = np.log(np.sqrt(np.array(BANDS[:-1]) * np.array(BANDS[1:]))); g = np.interp(np.log(np.maximum(f, 1)), c, np.array(h) - max(h)) / 20 * np.log(10)
        cep = np.fft.irfft(g, n); w_ = np.zeros(n); w_[0] = 1; w_[1:n // 2] = 2; w_[n // 2] = 1; H = np.exp(np.fft.rfft(cep * w_))   # минимальная фаза
        m = len(y); N = 1 << int(np.ceil(np.log2(m + 8192))); hh = np.fft.irfft(H, n)[:8192]; hh[4096:] *= np.linspace(1, 0, 4096)
        Hn = np.fft.rfft(hh, N); y = np.stack([np.fft.irfft(np.fft.rfft(y[:, k], N) * Hn, N)[:m] for k in (0, 1)], 1)
    return y


def master(y, target, drive=1.6, tone=None, g=None):
    """перегруз → частоты под класс → громкость первых 80 мс → мягкий ограничитель"""
    y = flt(y, 28); y = np.tanh(y / np.abs(y).max() * drive * 1.6)
    if tone is not None: y = eq(y, TONE[tone] if isinstance(tone, str) else tone, .75)
    if g: y = voice(y, g)
    m_, d_ = y.mean(1), flt((y[:, :1] - y[:, 1:]) / 2, 220)[:, 0] * .55; y = np.stack([m_ + d_, m_ - d_], 1)      # низы и удар — по центру
    y = y * 10 ** (target / 20) / rms(y, 0, .08)
    y = np.where(np.abs(y) > .75, np.sign(y) * (.72 + .20 * np.tanh((np.abs(y) - .72) / .20)), y)
    return fade(y, .0003, min(.5, len(y) / SR * .35))


def body(y, amt=.42):
    """компрессор: выстрел держится плотным первые 0,15 с, а не проваливается сразу после щелчка"""
    n = int(.018 * SR); e = np.sqrt(np.convolve((y ** 2).mean(1), np.hanning(n) / np.hanning(n).sum(), 'same') + 1e-12); e = np.maximum.accumulate(e[::-1])[::-1] * .5 + e * .5
    t = np.arange(len(y)) / SR; k = np.interp(t, [0, .008, .03, .10, .22], [0, 0, amt, amt, .1]); return y * (np.clip(e / e.max(), .03, 1) ** -k)[:, None]


def mech(fam, p, T, rpm=600):
    """автоматика за один выстрел: затвор назад и вперёд — быстро, внутри темпа стрельбы (рукой он ходит втрое дольше)"""
    f = F[fam]; y = np.zeros((int(T * SR), 2)); c = min(.075, 60 / rpm * .8)
    if not f.get('cyc'): return y
    for n, at, g in (('back', c * .38, .8), ('fwd', c, 1.)):
        ref, _, _, h = f[n][-1]; x, a = clip(ref, h * p * 1.25); k = int(max(0, a - .012) * SR); x = fade(x[k:k + int(.11 * SR)], .004, .06); add(y, x, max(0, at - min(a, .012)), g)
    return y


# свой голос пушки: на какой частоте «поёт» корпус и ствол (Гц) — чтобы пушки одного калибра различались на слух
RES = dict(ak74m=900, aks74u=520, an94=1300, rpk16=680, akm=430, rpk=320, rpd=560, m4a1=780, hk416=600, lr300=1100, scarl=440, g36=900, aug=1500, l85a1=520, sg550=1250,
           m249=370, scarh=360, g28=640, sr25=850, svd=1000, sv98=520, l96a1=290, pkp=430, mg42=700, groza=290, vityaz=950, bizon=700, evo3=1500, ppsh=1150, mp7=1800,
           p90=1350, vector=480, beretta=1000, pm=1300, usp=540, tt33=1500, nagant=700, deagle=360, mossberg=330, r870=460, spas=250, saiga=600, usas=210)


def voice(y, g):
    r = G[g][2]; f0 = RES.get(g)
    if not f0: return y
    w = 2 * np.pi * f0 / SR; al = np.sin(w) / 2.2; A_ = 10 ** (4.5 / 40); b = np.array([1 + al * A_, -2 * np.cos(w), 1 - al * A_]); a = np.array([1 + al / A_, -2 * np.cos(w), 1 - al / A_])
    return lfilter(b / a[0], a / a[0], y, axis=0)


def want(g):
    r = G[g][2]; f = r['sub'][0]; c = max(r['crack'], .08) / .35; q = np.array(TONE[tone_of(g)], float)
    q *= [(60 / f) ** 1.3, (62 / f) ** .6, 1, c ** .35, c ** .55]; return q / q.sum() * 100


def tone_of(g):
    r = G[g][2]; return {'rifle': 'heavy' if r['T'] >= 1.9 else 'rifle', 'val': 'rifle'}.get(r['sil'], r['sil'])


def shot(g):
    fam, p, r = G[g]; T = r['T']; y = np.zeros((int(T * SR), 2)); s = sum(map(ord, g))
    if not r['near']: return silenced(g)
    for n, a, q in r['near']: add(y, rec(n, q, T), 0, a)
    f, k, d = r['sub']; add(y, thump(f, d, T), .001, k); add(y, crack_(T, s), 0, r['crack']); add(y, mech(fam, p, T, RPM.get(g, 600)), 0, r['mech'])
    n, a, q = r['mid']; m = flt(rec(n, q, T), 110, 7000); m *= np.interp(np.arange(len(m)) / SR, [0, .08, .13, .19, .32, .9], [1, .7, .36, .36, .8, 2.])[:, None]; m[:int(.02 * SR)] *= np.linspace(0, 1, int(.02 * SR))[:, None]
    w = m.copy(); w[:, 0] = np.roll(m[:, 1], 331); w[:, 1] = np.roll(m[:, 0], 463); w[:470] *= np.linspace(0, 1, 470)[:, None]
    add(y, m * .7 + w * .5, .014, a)
    return master(body(y), -5.5 + r['lv'], r['drive'], want(g), g)


# глушители: настоящие записи .300 BLK / 9 мм + лязг затвора вплотную
SIL = dict(rifle=('T_16', 1., 12000, .30, .9), val=('T_16', .94, 9000, 0, .8), vss=('T_16', .88, 8000, 0, .9), smg=('X_29.2', 1.05, 9000, 0, .8),
           pistol=('X_29.4', 1., 9500, 0, .8), shot=('T_16.1', .7, 6500, 0, 1.1))


def silenced(g):
    fam, p, r = G[g]; ref, q, hi, ck, T = SIL[r['sil']]; T = min(T, r['T']); y = np.zeros((int(T * SR), 2))
    x, a = clip(ref, q, lead=.01, tail=.6); T = min(r['T'], 1.4); x = flt(x, hi=hi); i = max(0, int((a - .004) * SR)); x = fade(x[i:], .0005, .2); add(y, x, 0, .9)
    rng = np.random.default_rng(sum(map(ord, g))); n = len(y); t = np.arange(n) / SR
    puff = flt(rng.normal(0, 1, (n, 2)), 180, 2600) * (np.clip(t / .003, 0, 1) * np.exp(-t / .032))[:, None]; add(y, puff / np.abs(puff).max(), 0, .55)   # газ
    add(y, thump(r['sub'][0] * 1.1, r['sub'][2] * .8, T), .001, r['sub'][1] * .5); add(y, mech(fam, p, T, RPM.get(g, 600)), 0, max(r['mech'], .10) * 1.5)
    if ck: add(y, crack_(T, 5), .002, ck * .5)
    n, a, q = (r['mid'] or (M_(BLK, 1), 0, .95)); m = flt(rec(n, q, T), 200, 2200); m[:900] *= np.linspace(0, 1, 900)[:, None]; add(y, m, .03, .16)      # слабое эхо
    return master(y, -13. if r['near'] else -11., 1.1, 'sil')


def far(y, g):
    """третье лицо: моно, издалека — меньше верхов, больше эха из записи mid"""
    r = G[g][2]
    if r['near']:
        n, a, q = r['mid']; z = np.zeros((int(max(2., r['T']) * SR), 2)); add(z, rec(n, q, len(z) / SR), 0, 1.); add(z, thump(r['sub'][0], r['sub'][2], .5), 0, r['sub'][1] * .8)
        add(z, y, 0, .35); y = z
    return mono(master(flt(y, 40, 8500), -7.5, 1.4, 'far', g))


def far_sil(y): return mono(flt(y, 60, 6500)) * .8


# ---------------------------------------------------------------- анимации
def chan(b, name):
    c = b.get(name)
    if c is None: return None
    if not isinstance(c, dict): return np.array([0.]), np.array([c if isinstance(c, list) else [c] * 3], float)
    T, V = [], []
    for t, v in sorted(c.items(), key=lambda q: float(q[0])):
        if isinstance(v, dict): v = v.get('post', v.get('pre', v.get('vector')))
        if isinstance(v, dict): v = v['vector']
        T.append(float(t)); V.append([float(q) for q in v])
    return np.array(T), np.array(V)


def curve(a, bone, ts):
    b = a['bones'].get(bone)
    if not b: return None
    out = np.zeros((len(ts), 6))
    for k, n in enumerate(('position', 'rotation')):
        c = chan(b, n)
        if c is not None:
            for i in range(3): out[:, k * 3 + i] = np.interp(ts, c[0], c[1][:, i])
    return out


def off(c, rest): d = c - rest; return np.abs(d[:, :3]).max(1) + np.abs(d[:, 3:]).max(1) * .05


def segs(d, ts, th):
    o = np.r_[False, d > th, False]; e = np.flatnonzero(o[1:] != o[:-1]); return [(ts[a], ts[min(b, len(ts) - 1)], ts[a + int(d[a:b].argmax())]) for a, b in zip(e[::2], e[1::2])]


def slap(a, ts, t0):
    """затвор не двигается: удар по кнопке/рукоятке — самый резкий толчок пушки после магазина"""
    c = curve(a, 'root', ts); v = np.abs(np.gradient(np.gradient(c[:, 3:], axis=0), axis=0)).sum(1) + 2 * np.abs(np.gradient(np.gradient(c[:, :3], axis=0), axis=0)).sum(1)
    m = (ts > t0 + .22) & (ts < ts[-1] - .25); return float(ts[m][v[m].argmax()]) if m.any() else None


def events(g, k, a):
    """[(время, деталь)] — деталь = имя файла звука"""
    fam = G[g][0]; L = a['animation_length']; ts = np.arange(0, L + 1e-6, 1 / 240); E = []; f = F[fam]
    base = k.replace('_xmag', ''); empty = 'empty' in base
    c = {b: curve(a, b, ts) for b in ('mag_and_bullet', 'additional_magazine', 'bolt', 'cover', 'bullet', 'root')}
    tin = None
    if base in ('reload_tactical', 'reload_empty'):
        E.append((.0, 'cloth1')); E.append((max(.05, L - .42), 'cloth2'))
        m = c['mag_and_bullet']; add_ = c['additional_magazine']
        dm = off(m, m[-1]) if m is not None else np.zeros(len(ts)); da = off(add_, add_[-1]) if add_ is not None else np.zeros(len(ts))
        if dm.max() < 1: dm = da                                      # гаусс: меняется вторая обойма
        if g in ('gauss', 'sgauss'):                                  # магазин едет вместе с рукой, старый падает
            h = segs(off(curve(a, 'mag_and_lefthand', ts), curve(a, 'mag_and_lefthand', ts)[-1]), ts, .6); tin = h[-1][1]; E += [(.42, 'out'), (tin, 'ins')]; dm = dm * 0
        S = segs(dm, ts, .95)
        if S:
            tin = S[-1][1]; i = int(np.searchsorted(ts, S[-1][0])); rest = c['mag_and_bullet'][0] if c['mag_and_bullet'] is not None else 0
            d0 = off(m, m[0]) if m is not None and off(m, m[0]).max() > 1 else da; s0 = segs(d0, ts, .5); tout = max(.12, s0[0][0] if s0 else S[0][0])
            if tout > tin - .25: tout = max(.12, S[0][0])
            E += [(tout, 'out'), (tin, 'ins')]
        if c['cover'] is not None:
            for s, e, p in segs(off(c['cover'], c['cover'][-1]), ts, .15): E += [(s + .04, 'open'), (e, 'close')]
            b = c['bullet']; s = segs(off(b, b[-1]), ts, .4) if b is not None else []
            if s: E += [(s[-1][1] - .32, 'belt0'), (s[-1][1] - .16, 'belt1'), (s[-1][1], 'belt2')]
    if base in ('reload_empty', 'reload_intro_empty', 'bolt') and c['bolt'] is not None:
        d = off(c['bolt'], c['bolt'][-1])
        for s, e, p in segs(d, ts, .15):
            if e - s < .03: continue
            q = float(ts[np.flatnonzero((ts >= s) & (d > .7 * d.max()))[0]])          # дошёл назад
            if 'up' in f: E += [(s - .03, 'up'), (q, 'back'), (e - .02, 'fwd'), (e + .07, 'down')]; continue
            if s > .02: E.append((q, 'back'))
            x = np.flatnonzero((ts > p) & (ts <= e) & (d < d.max() * .35)); E.append((float(ts[x[0]]) if len(x) else e, 'fwd'))
    elif base == 'reload_empty' and tin and fam not in ('rev',):
        t = slap(a, ts, tin)
        if t: E.append((t, 'fwd'))
    if base in ('reload_intro_empty', 'reload_loop', 'reload_loop_2') and 'shell' in f:
        d = off(c['mag_and_bullet'], c['mag_and_bullet'][0]) if c['mag_and_bullet'] is not None else None
        n = 2 if base == 'reload_loop_2' else 1
        for i in range(n): E.append((L / n * i + SHELL.get(g, .32) if base != 'reload_intro_empty' else SHELL0.get(g, .8), f'shell{i}'))
    if g == 'spas' and base == 'reload_intro_empty': E.append((.95, 'fwd'))
    if base in ('reload_intro', 'reload_intro_empty'): E.append((0., 'cloth1'))
    if base == 'reload_end': E.append((0., 'cloth2'))
    if base in ('inspect', 'inspect_empty', 'inspect_01'):
        r = c['root']; v = np.abs(np.gradient(r[:, 3:], axis=0)).sum(1); v = np.convolve(v, np.ones(48) / 48, 'same'); t = 0
        pk = [i for i in range(24, len(v) - 24) if v[i] == v[max(0, i - 60):i + 60].max() and v[i] > v.max() * .3]
        for i in pk:
            if ts[i] - t > .5 or t == 0: E.append((max(0, ts[i] - .22), 'cloth%d' % (1 + len(E) % 2))); E.append((ts[i], 'rattle')); t = ts[i]
    return E


SHELL, SHELL0 = dict(mossberg=.29, r870=.34, spas=.29), dict(mossberg=.76, r870=.79, spas=.74)                                # момент входа патрона — ставится ниже по анимации


LV = dict(out=-6, ins=-3, back=-5, fwd=-2.5, up=-7, down=-5, open=-6, close=-3, belt0=-13, belt1=-12, belt2=-9, gate=-11, gate2=-9, turn=-16, shell=-5, cloth1=-18, cloth2=-18, rattle=-17)


def fat(x, d=2.6):                                 # щелчок плотнее: короткий пик прижат, корпус слышнее
    return np.tanh(x / np.abs(x).max() * d) / np.tanh(d)


def build(P, ids):
    A = f'{P}/assets/zone'; rep = {}
    for g in ids:
        RPM[g] = float(json.loads(''.join(l for l in open(f'{P}/data/zone/data/guns/{g}_data.json') if not l.strip().startswith('//'))).get('rpm', 600))
        fam, p, r = G[g]; f = F[fam]; O = f'{A}/tacz_sounds/{g}'; os.makedirs(O, exist_ok=True); [os.remove(q) for q in glob.glob(O + '/*.ogg') if not os.path.basename(q).startswith('gauss_')]
        anch = {}

        def put(name, y, a=0., ch=1, q=5):
            y = fade(y, .0003, .03); y = y[:, :1] if ch == 1 else y
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', str(ch), '-i', '-', '-c:a', 'libvorbis', '-q:a', str(q), f'{O}/{name}.ogg'],
                           input=np.clip(y, -1, 1).astype(np.float32).tobytes(), check=True); anch[name] = a
        # 1) щелчки
        sd = sum(map(ord, g))
        for n in ('out', 'ins', 'back', 'fwd', 'up', 'down', 'open', 'close', 'gate', 'gate2'):
            if f.get(n): x, a = stack(*[(rf, at, v, h * p) for rf, at, v, h in f[n]]); put(n, mono(fat(x)) * 10 ** (LV[n] / 20), a)
        for n in ('belt', 'shell'):
            for i, rf in enumerate(f.get(n, [])): x, a = clip(rf, p); put(f'{n}{i}', mono(fat(x)) * 10 ** (LV.get(f'{n}{i}', LV.get(n, -9)) / 20), a)
        if 'turn' in f: x, a = clip(f['turn'] + '.2', p, tail=.05); put('turn', mono(x) * 10 ** (LV['turn'] / 20), a)
        for i in (1, 2): x = cloth(.45, sd + i); put(f'cloth{i}', x * 10 ** (LV['cloth1'] / 20), 0)
        x, a = clip(('C_15.2', 'D_1.1', 'U_9', 'C_9')[sd % 4], p, tail=.1); put('rattle', mono(x) * 10 ** (LV['rattle'] / 20), a)
        for n in ('sel', 'dry'): x, a = stack(*[(rf, at, v, h * p) for rf, at, v, h in f[n]]); put(n, mono(fat(x[max(0, int((a - .01) * SR)):])) * 10 ** (-4 / 20))
        for n, d, s, rv in (('draw', .55, 3, 0), ('put_away', .42, 4, 1)):
            y = cloth(d, sd + s, .24); x, a = clip(('C_9', 'D_21', 'U_9', 'A_21')[(sd + rv) % 4], p); add(y, x, .30 if not rv else .06, .30); put(n, y)
        # 2) выстрелы
        D = f'{A}/display/guns/{g}_display.json'; dj = json.load(open(D)); S = dj['sounds']; z = lambda n: f'zone:{g}/{n}'
        if r:
            y = shot(g); s = silenced(g)
            put('shoot', y, ch=2, q=6); put('shoot_3p', far(y, g), q=4); put('silence', s, ch=2, q=6); put('silence_3p', far_sil(s), q=4)
            S.update({n: z(n) for n in ('shoot', 'shoot_3p', 'silence', 'silence_3p')})
        S.update(draw=z('draw'), put_away=z('put_away'), dry_fire=z('dry'), fire_select=z('sel'))
        json.dump(dj, open(D, 'w'), ensure_ascii=False, indent=1)
        # 3) анимации
        an = f'{A}/animations/{g}.animation.json'; J = json.load(open(an)); R_ = {}
        for k, a in J['animations'].items():
            a.pop('sound_effects', None)
            if not (k.startswith(('reload', 'inspect')) or k == 'bolt'): continue
            if fam == 'rev' and k.startswith('reload'): E = rev_events(a)
            else: E = events(g, k, a)
            se = {}
            for t, n in sorted(E):
                if n.startswith('shell') and n not in anch: n = 'shell%d' % (int(n[5:]) % len(f['shell']))
                if n not in anch: continue
                t = min(max(0., t - anch[n]), a['animation_length'] - .02); t = round(t, 4)
                while f'{t:.4f}' in se: t += .0011
                se[f'{t:.4f}'] = {'effect': z(n)}
            if se: a['sound_effects'] = dict(sorted(se.items(), key=lambda q: float(q[0])))      # TACZ ищет двоичным поиском — строго по времени
            R_[k] = [(round(float(t), 2), n) for t, n in sorted(E)]
        json.dump(J, open(an, 'w'), ensure_ascii=False, separators=(',', ':')); rep[g] = R_
    return rep


def rev_events(a):
    """наган (port_new.nagant): дверца, 7 патронов, после каждого щёлкает барабан, дверца"""
    T0, ST, n = .62, .46, 7; TE = T0 + n * ST; E = [(0., 'cloth1'), (.36, 'gate'), (TE + .15, 'gate2'), (a['animation_length'] - .4, 'cloth2')]
    for i in range(n): E += [(T0 + (i + .55) * ST, f'shell{i}'), (T0 + (i + .88) * ST, 'turn')]
    return E


if __name__ == '__main__':
    P = sys.argv[1]; ids = sys.argv[2].split(',') if len(sys.argv) > 2 else list(G)
    for g, R_ in build(P, ids).items():
        print(g, {k: v for k, v in R_.items() if '_xmag' not in k and (k.startswith('reload') or k == 'bolt')})
