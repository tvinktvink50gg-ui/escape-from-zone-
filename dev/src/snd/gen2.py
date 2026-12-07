import numpy as np, subprocess
from scipy.signal import butter, sosfilt
SR=44100; rng=np.random.default_rng(11)
def flt(x,kind,f,o=2): return sosfilt(butter(o,f,kind,fs=SR,output='sos'),x)
def pink(n):
    X=np.fft.rfft(rng.standard_normal(n)); f=np.fft.rfftfreq(n,1/SR); f[0]=1
    return np.fft.irfft(X/np.sqrt(f),n)
def curve(n,rate,lo=0,hi=1):
    k=max(3,int(n/SR*rate)+3); pts=rng.random(k)
    t=np.linspace(0,k-3,n); i=t.astype(int); f=t-i; f=f*f*(3-2*f)
    return lo+(hi-lo)*(pts[i]*(1-f)+pts[i+1]*f)
def ticks(n,dens,glen,lo,hi):
    src=flt(rng.standard_normal(n),'bandpass',[lo,hi]); out=np.zeros(n); t=0
    while True:
        t+=int(SR/(1+dens[min(t,n-1)]*120)*rng.exponential())+1
        L=int(SR*rng.uniform(*glen))
        if t+L>=n: break
        out[t:t+L]+=src[t:t+L]*np.hanning(L)*rng.uniform(0.1,1)**2
    return out
def make(name,secs,bed_band,tick_band,glen,tick_mix,bedlp,gain):
    n=int(SR*secs); xf=int(SR*2); N=n+xf; ch=[]
    act=curve(N,0.35,0.25,1.0)            # медленные волны шелеста
    for c in range(2):
        a=act*curve(N,1.5,0.75,1.0)       # мелкая неравномерность
        bed=flt(flt(pink(N),'bandpass',bed_band),'lowpass',bedlp)
        bed/=np.std(bed)
        tk=ticks(N,a,glen,*tick_band); tk/=np.std(tk)+1e-9
        y=(bed*a**1.5 + tk*tick_mix*a**2)
        fade=np.linspace(0,1,xf); y[:xf]=y[:xf]*fade+y[n:N]*(1-fade); ch.append(y[:n])
    y=np.stack(ch,1); y=y/np.max(np.abs(y))*gain
    subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-c:a','libvorbis','-q:a','4',name+'.ogg'],input=y.astype(np.float32).tobytes())
    S=np.abs(np.fft.rfft(y[:,0]))**2; fr=np.fft.rfftfreq(n,1/SR); b=[0,250,500,1000,2000,4000,8000,22050]
    print(name,' '.join('%d-%d:%.0f%%'%(b[i],b[i+1],100*S[(fr>=b[i])&(fr<b[i+1])].sum()/S.sum()) for i in range(7)))
# листва: розовый шум (шум кроны) + редкие мягкие «щелчки» листьев
make('leaves_gust',24,[300,5000],[1500,5500],(0.004,0.018),0.35,3500,0.7)
# трава: мягкое «ш-ш» пониже, почти без щелчков
make('grass_gust',20,[150,3000],[800,3000],(0.02,0.08),0.2,1800,0.7)
