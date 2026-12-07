import numpy as np, subprocess
from scipy.signal import butter, sosfilt
SR=44100; rng=np.random.default_rng(7)
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,hi],'bandpass',fs=SR,output='sos'),x)
def lp(x,f,o=2): return sosfilt(butter(o,f,'lowpass',fs=SR,output='sos'),x)
def smooth_noise(n,rate):
    # медленная случайная кривая 0..1
    k=max(2,int(n/SR*rate)+3); pts=rng.random(k)
    t=np.linspace(0,k-3,n); i=t.astype(int); f=t-i; f=f*f*(3-2*f)
    return pts[i]*(1-f)+pts[i+1]*f
def grains(n,dens_curve,glen,lo,hi,tilt):
    out=np.zeros(n)
    base=bp(rng.standard_normal(n+SR),lo,hi,2)[SR:]
    if tilt: base=base*0.6+lp(base,tilt)*0.8
    t=0
    while t<n:
        d=dens_curve[min(int(t),n-1)]
        t+=int(SR/(5+d*220)*rng.exponential(1.0))+1
        L=int(SR*rng.uniform(*glen))
        if t+L>=n: break
        w=np.hanning(L)**1.5*rng.uniform(0.2,1.0)
        out[t:t+L]+=base[t:t+L]*w
    return out
def make(name,secs,lo,hi,tilt,glen,dens_lo,dens_hi,swell,gain,bed):
    n=int(SR*secs); xf=int(SR*1.5)
    ch=[]
    for c in range(2):
        dens=dens_lo+(dens_hi-dens_lo)*smooth_noise(n+xf,0.6)
        g=grains(n+xf,dens,glen,lo,hi,tilt)
        b=bp(rng.standard_normal(n+xf+SR),lo*0.8,hi*0.7,1)[SR:]*bed*(0.5+0.5*dens/dens_hi)
        y=(g+b)*(1-swell+swell*smooth_noise(n+xf,0.25))
        # бесшовная петля: конец переходит в начало
        fade=np.linspace(0,1,xf); y[:xf]=y[:xf]*fade+y[n:n+xf]*(1-fade); y=y[:n]
        ch.append(y)
    y=np.stack(ch,1); y=y/np.max(np.abs(y))*gain
    subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-c:a','libvorbis','-q:a','4',name+'.ogg'],input=y.astype(np.float32).tobytes())
    S=np.abs(np.fft.rfft(y[:,0]))**2; fr=np.fft.rfftfreq(n,1/SR); bands=[0,500,1000,2000,4000,8000,22050]
    print(name,' '.join('%d-%d:%.0f%%'%(bands[i],bands[i+1],100*S[(fr>=bands[i])&(fr<bands[i+1])].sum()/S.sum()) for i in range(len(bands)-1)))
# мягкий фон листвы вместо шипящего forest_loop
make('forest_loop',28,600,3800,1800,(0.008,0.05),0.05,0.5,0.5,0.45,0.25)
# порыв: листва
make('leaves_gust',20,500,4200,2200,(0.006,0.04),0.3,1.0,0.35,0.8,0.3)
# порыв: трава (ниже, мягче, «шуршащие» длинные зёрна)
make('grass_gust',18,250,2400,1100,(0.03,0.14),0.2,0.8,0.4,0.75,0.45)
