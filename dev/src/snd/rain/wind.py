import numpy as np, subprocess
from scipy.signal import butter, sosfilt
SR=44100; rng=np.random.default_rng(5); n=SR*24
def shaped(lo,hi,tilt):
    X=np.fft.rfft(rng.standard_normal(n)); f=np.fft.rfftfreq(n,1/SR); f[0]=1
    return np.fft.irfft(X/(1+(lo/f)**4)/(1+(f/hi)**4)*(f/1000)**(tilt/6.02),n)
def swell(rate,depth):
    k=int(n/SR*rate)+2; p=rng.random(k); p[-1]=p[0]; t=np.linspace(0,k-1,n,endpoint=False); i=t.astype(int); fr=t-i; fr=fr*fr*(3-2*fr)
    return 1-depth+depth*(p[i]*(1-fr)+p[(i+1)%k]*fr)
ch=[]
for c in range(2):
    base=shaped(80,1400,-4); base/=np.std(base)
    hi=shaped(700,4000,-2); hi/=np.std(hi)
    # «завывание»: узкие полосы, медленно плавающие по частоте
    howl=np.zeros(n)
    for _ in range(3):
        f0=rng.uniform(250,650); fm=f0*(1+0.25*(swell(0.2,1)-0.5)); ph=np.cumsum(2*np.pi*fm/SR)
        nb=shaped(10,60,0); nb/=np.std(nb)
        howl+=np.sin(ph)*(0.4+0.6*nb)*0.25
    g=swell(0.25,0.6)
    y=(base*0.9+hi*0.25*g+howl*g)*g
    ch.append(y)
y=np.stack(ch,1); y=y/np.max(np.abs(y))*0.8
subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-c:a','libvorbis','-q:a','4','wind_rain.ogg'],input=y.astype(np.float32).tobytes(),check=True)
print('ok')
