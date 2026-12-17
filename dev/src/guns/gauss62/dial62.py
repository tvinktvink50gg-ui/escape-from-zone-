import numpy as np, cv2, math
from PIL import Image, ImageDraw, ImageFont
def dial(S=800):
    """мёртвый прибор: пожелтевшая шкала, трещины, прожжённая дыра, копоть (BGR)"""
    rng=np.random.default_rng(3); no=lambda k,a:cv2.resize(rng.normal(0,1,(k,k)).astype(np.float32),(S,S),interpolation=cv2.INTER_CUBIC)*a
    im=Image.new('RGB',(S,S),(176,166,134)); d=ImageDraw.Draw(im); c=(S*.5,S*.74); F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf',s); ink=(38,34,30)
    P=lambda r,a:(c[0]+S*r*math.cos(a)*.92,c[1]-S*r*math.sin(a))
    d.line([P(.5,math.radians(q)) for q in range(22,159,2)],fill=ink,width=5); d.line([P(.525,math.radians(q)) for q in range(22,56,2)],fill=(150,40,28),width=14)
    for i in range(31):
        a=math.radians(158-i*136/30); b=i%5==0; d.line([P(.5,a),P(.57 if b else .535,a)],fill=ink,width=7 if b else 3)
        if b: d.text(P(.625,a),str(i),fill=ink,font=F(44),anchor='mm')
    d.text((S*.5,S*.46),'кВ',fill=ink,font=F(62),anchor='mm')
    t=np.array(im)[...,::-1].astype(np.float32); t+=(no(6,12)+no(40,7)+no(300,5))[...,None]
    y,x=np.mgrid[0:S,0:S].astype(np.float32); hx,hy=S*.75,S*.5                                    # дыра справа (правее = к прикладу)
    r=np.hypot(x-hx,y-hy)/S; th=np.arctan2(y-hy,x-hx); jag=.115+.03*np.sin(th*5+1)+.018*np.sin(th*11)+.012*np.sin(th*23)
    rr=r-jag; t*=np.clip(.12+rr*3.4+no(12,.12),.1,1)[...,None]; w=np.clip(1-np.abs(rr-.07)/.07,0,1)*.4; t=t*(1-w[...,None])+np.array([22,40,72])*w[...,None]
    t[rr<0]=np.array([9,10,11])+no(60,3)[rr<0][:,None]
    for k in range(7): cv2.circle(t,(int(hx+rng.normal(0,S*.05)),int(hy+rng.normal(0,S*.05))),int(rng.uniform(5,14)),(30,60,90),-1) if k<3 else None
    dr=np.clip(no(9,.5)+(y/S-.55)*1.4,0,.75); t=t*(1-dr[...,None])+np.array([28,34,40])*dr[...,None]           # грязь снизу
    for i in range(13):                                                                           # трещины от удара
        a=i*2*math.pi/13+rng.uniform(-.2,.2); p=np.array([hx+S*.12*math.cos(a),hy+S*.12*math.sin(a)]); pts=[p]
        for _ in range(9): a+=rng.normal(0,.22); p=p+S*.085*np.array([math.cos(a),math.sin(a)]); pts.append(p)
        q=np.round(np.array(pts)).astype(np.int32); cv2.polylines(t,[q+[2,3]],False,(30,32,34),4,cv2.LINE_AA); cv2.polylines(t,[q],False,(215,222,218),2,cv2.LINE_AA)
    e=np.hypot(x/S-.5,y/S-.5); t*=np.clip((.52-e)*9,.15,1)[...,None]; return np.clip(t*.82,0,255).astype(np.uint8)
def glass(H=400,W=180):
    y,x=np.mgrid[0:H,0:W].astype(np.float32); g=118+46*np.sin(x*.05+y*.03)+26*np.sin(x*.13-y*.05); t=g[...,None]*np.array([1.0,1.02,.93]); t=t*.8; t[:8]=(205,215,205); t[:, :8]=(205,215,205); return np.clip(t,0,255).astype(np.uint8)
if __name__=='__main__': cv2.imwrite('dial.png',dial())
