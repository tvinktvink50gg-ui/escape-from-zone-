import sys,glob,os,subprocess,numpy as np
SR=44100
def ld(p):
    b=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout
    return np.frombuffer(b,np.float32).reshape(-1,2).copy()
def met(x):
    m=x.mean(1); a=np.abs(x).max(1); i=int(np.argmax(a>a.max()*.1)); r=lambda s,e:20*np.log10(np.sqrt((x[i+int(s*SR):i+int(e*SR)]**2).mean())+1e-9)
    s=m[i:i+int(.3*SR)]; X=abs(np.fft.rfft(s,16384 if len(s)<16384 else None))**2; f=np.fft.rfftfreq(16384 if len(s)<16384 else len(s),1/SR); T=X.sum()
    b=[100*X[(f>=l)&(f<h)].sum()/T for l,h in((0,120),(120,400),(400,1500),(1500,5000),(5000,2e4))]
    w=np.corrcoef(x[i:i+13000,0],x[i:i+13000,1])[0,1] if x.std()>0 else 1
    return f'{len(x)/SR:4.1f}с пик {a.max():.2f} rms80 {r(0,.08):5.1f} rms300 {r(0,.3):5.1f} хвост.3-.6 {r(.3,.6):5.1f} .6-1.2 {r(.6,1.2):5.1f} | '+' '.join(f'{q:3.0f}' for q in b)+f' | стерео {w:.2f}'
if __name__=='__main__':
    for p in sys.argv[1:]: print(os.path.basename(p)[:-4].ljust(22),met(ld(p)))
