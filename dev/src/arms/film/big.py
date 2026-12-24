"""крупно: python3 big.py <ид> <анимация> t,t,… — из глаз (640×360) и сбоку слева; берёт готовую /tmp/perf/<ид>.play"""
from perform import *
def load(g,wear='telnik'):
    s=Perf(g,arm=Arm(wear)); s.gr_,R=pickle.load(open(f'/tmp/perf/{g}.play','rb'))[:2]
    for an in R: s.direct(an)
    s.bind(R); return s
if __name__=='__main__':
    s=load(sys.argv[1]); an=sys.argv[2]; o=[]
    for t in sys.argv[3].split(','):
        t=float(t); a=s.F.shot(an,t,640,360); hd=s.F.info; c=hd[1]['W']*[-1,1,1]*.6+hd[0]['W']*.4; b=s.F.shot(an,t,640,360,eye=c+[-.5,.15,.05],look=c,fov=42); i=hd[1]; cv2.putText(a,f"{an} {t:.2f} L ex {np.degrees(i['ex']):.0f} dv {np.degrees(i['dv']):.0f} th {np.degrees(i['th']):.0f} ds {i['ds']*100:.0f}cm c {i['c']:.1f} | R ex {np.degrees(hd[0]['ex']):.0f} dv {np.degrees(hd[0]['dv']):.0f} ds {hd[0]['ds']*100:.0f} c {hd[0]['c']:.1f}",(6,16),0,.42,(255,255,255),1,cv2.LINE_AA); o.append(np.hstack([a,b]))
    if len(o)%2: o.append(o[-1]*0)
    cv2.imwrite('/tmp/big.jpg',np.vstack([np.hstack(o[j:j+2]) for j in range(0,len(o),2)]) if len(o)>3 else np.vstack(o),[cv2.IMWRITE_JPEG_QUALITY,86])
