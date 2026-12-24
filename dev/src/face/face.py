"""Лица Зоны: голова MakeHuman (CC0) → своя развёртка, кожа с порами, щетиной и запечённым светом, глаза, брови, ресницы, волосы."""
import sys, os, ctypes, numpy as np, cv2; from mh import *
from numpy.ctypeslib import ndpointer as nd
L=ctypes.CDLL('/tmp/fb.so'); fp=nd(np.float32,flags='C'); ip=nd(np.int32,flags='C'); c_=ctypes.c_float; I=ctypes.c_int
L.uvr.argtypes=[fp,I,I,I,ip,fp]; L.sky.argtypes=[fp,I,fp,fp,I,fp,I,I,c_,c_,fp,fp]; L.vn.argtypes=[fp,I,c_,I,I,fp]; L.cell.argtypes=[fp,I,c_,I,fp]
f32=lambda a:np.ascontiguousarray(a,np.float32)
def uvr(t,W,H): i=np.empty(W*H,np.int32); b=np.zeros((W*H,2),np.float32); L.uvr(f32(t),len(t),W,H,i,b); return i,b
def sky(T,P,N,D,R=512,half=3.,bias=.02): o=np.empty(len(P),np.float32); t=o.copy(); L.sky(f32(T),len(T),f32(P),f32(N),len(P),f32(D),len(D),R,half,bias,o,t); return o,t
def vn(P,fr,s=0,o=4): r=np.empty(len(P),np.float32); L.vn(f32(P),len(P),fr,s,o,r); return r
def cell(P,fr,s=0): r=np.empty(len(P),np.float32); L.cell(f32(P),len(P),fr,s,r); return r
def bil(im,u,v):
    h,w=im.shape[:2]; n=len(u); k=-(-n//4096)*4096; p=lambda q:f32(np.pad(q,(0,k-n)).reshape(-1,4096)); r=cv2.remap(im,p(u*w-.5),p(v*h-.5),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); return r.reshape(k,-1)[:n].squeeze()
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
TX='/home/claude/w/face/ara/package/assets/textures/'
def tex(n): return cv2.imread(TX+n,-1)
W=H=2048; KX=W//1024
def warp(s,k): return s*(1+k)/(1+k*np.abs(s))
def dome(n=160,up=.75,front=.35):
    i=np.arange(n)+.5; y=1-2*i/n; a=np.pi*(1+5**.5)*i; r=np.sqrt(1-y*y); D=np.stack([r*np.cos(a),y,r*np.sin(a)],1); w=np.clip(.35+up*D[:,1]+front*D[:,2],.03,None); return np.hstack([D,w[:,None]]).astype(np.float32)
def faces(V):
    NC=far('chin/chin-prominent-incr',V)[1]-.86
    """голова (остров развёртки головы) и шея спереди (остров туловища)"""
    u=BT[BF[:,:,1]]; c=u.mean(1); y=1-c[:,1]; X=V[BF[:,:,0]].mean(1); a=(c[:,0]>.63)&(y>.16)&(y<.86)&(np.abs(X[:,0])<1.35)&(X[:,1]>NC); n=(c[:,0]<.62)&(y<.25)&(np.abs(X[:,0])<.95)&(X[:,1]>NC); return np.where(a)[0],np.where(n)[0]
NC=6.15
class Head: pass
def geom(S):
    h=Head(); h.V=V=body(S['body']); fi,ni=faces(V); h.N=normals(V,BF); uv=BT.copy(); uv[:,1]=1-uv[:,1]
    q=uv[BF[fi][:,:,1]].reshape(-1,2); u0,u1=q[:,0].min(),q[:,0].max(); v0,v1=q[:,1].min(),q[:,1].max(); vc=(v0+v1)/2
    x=1-(warp((uv[:,1]-vc)/(v1-v0)*2,.9)*.5+.5); t=(uv[:,0]-u0)/(u1-u0); y=warp((t-.62)/.62,.5)*.62; nu=np.stack([x,y],1)
    def fit(ix,box):
        w=nu[BF[ix][:,:,1]].reshape(-1,2); lo,hi=w.min(0),w.max(0); b=np.array(box); k=np.unique(BF[ix][:,:,1]); return k,(nu[k]-lo)/(hi-lo)*(b[2:]-b[:2])+b[:2]
    k,z=fit(fi,(.006,.006,.994,.845)); o=nu.copy(); o[k]=z
    w=uv[BF[ni][:,:,1]].reshape(-1,2); lo,hi=w.min(0),w.max(0); k=np.unique(BF[ni][:,:,1]); o[k]=(uv[k]-lo)/(hi-lo)*np.array([.62,.13])+np.array([.36,.862])
    h.uv0=uv; h.uv=o; h.F=BF[np.r_[fi,ni]]; h.nh=len(fi); return h
def tri(F): return np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]])
def texels(h):
    T=tri(h.F); i,b=uvr(h.uv[T[:,:,1]].reshape(-1,6),W,H); m=i>=0; k=i[m]; w=np.hstack([1-b[m].sum(1,keepdims=True),b[m]])[:,:,None]; h.m=m.reshape(H,W)
    h.P=(h.V[T[k][:,:,0]]*w).sum(1); n=(h.N[T[k][:,:,0]]*w).sum(1); h.Nt=n/np.linalg.norm(n,axis=1,keepdims=True); h.U0=(h.uv0[T[k][:,:,1]]*w).sum(1); h.T=T; h.neck=(k%len(h.F))>=h.nh; return h
def full(h,a,fill=0):
    """значения точек → картинка, поля дотянуты от краёв"""
    a=np.asarray(a,np.float32); o=np.full((H*W,)+a.shape[1:],fill,np.float32); o[h.m.ravel()]=a; return o.reshape((H,W)+a.shape[1:])
def spread(im,m):
    _,l=cv2.distanceTransformWithLabels((~m).astype(np.uint8),cv2.DIST_L2,3,labelType=cv2.DIST_LABEL_PIXEL); idx=np.zeros(l.max()+1,np.int64); yy=np.where(m.ravel())[0]; idx[l.ravel()[yy]]=yy; return im.reshape(m.size,-1)[idx[l.ravel()]].reshape(im.shape)
def far(t,V,n=30):
    """середина точек, которые цель двигает сильнее всего"""
    i,d=target(t); k=np.argsort(-np.linalg.norm(d,axis=1))[:n]; return V[i[k]].mean(0)
def marks(h,V):
    m=V[BF[:h.nh and None][:,:,0]].reshape(-1,3) if 0 else V[h.F[:h.nh][:,:,0]].reshape(-1,3); c=m[(np.abs(m[:,0])<.04)&(m[:,2]>.8)]; K={}
    K['nose']=c[np.argmax(c[:,2])]; e,_,_=cloth(M+'eyes/low-poly/low-poly.mhclo',V); K['el']=e[e[:,0]>0].mean(0); K['er']=e[e[:,0]<0].mean(0); K['chin']=far('chin/chin-prominent-incr',V)
    i,d=target('mouth/mouth-scale-horiz-incr'); p=V[i]; K['mr'],K['ml']=p[np.argmax(d[:,0]*(p[:,0]>0))],p[np.argmin(d[:,0]*(p[:,0]<0))]; K['mouth']=(K['mr']+K['ml'])/2; K['mouth'][2]=K['chin'][2]
    p=V[target('ears/l-ear-scale-incr')[0]]; K['earl']=p.mean(0); K['ear']=K['earl']*[-1,1,1]; return K
def g1y(x,w): return np.exp(-(x/w)**2)
def g3(P,c,s): d=(P-np.asarray(c))/np.asarray(s); return np.exp(-(d*d).sum(1))
def strokes(h,dens,n,ln,wd,rs,dr=(0,1),jit=.45,S=2):
    n,ln=int(n*1.7),ln*KX
    """волоски по плотности → непрозрачность (S — запас размера)"""
    c=np.cumsum(np.maximum(dens,0)); r=rs.random(n)*c[-1]; yx=np.argwhere(h.m); q=yx[np.searchsorted(c,r)]+rs.random((n,2)); a=np.arctan2(dr[1],dr[0])+rs.normal(0,jit,n); l=ln*rs.uniform(.5,1.4,n); im=np.zeros((H*S,W*S),np.uint8); x0=q[:,1]*S;y0=q[:,0]*S; x1=x0+np.cos(a)*l*S; y1=y0+np.sin(a)*l*S; Z=16; al=rs.uniform(.45,1,n)*255
    o=np.argsort(al)
    for k in o: cv2.line(im,(int(x0[k]*Z),int(y0[k]*Z)),(int(x1[k]*Z),int(y1[k]*Z)),float(al[k]),wd,cv2.LINE_AA,4)
    return cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255
def over(a,c,al): al=al[...,None]; return a*(1-al)+np.asarray(c,np.float32)*al
def paint(h,S):
    rs=np.random.RandomState(S.get('seed',1)); P,N=h.P,h.Nt; K=h.K=marks(h,h.V); ax=np.abs(P[:,0]); sy=np.array([1,1,1.])
    # --- кожа: смесь снимков MakeHuman, мелкие детали усилены
    A=sum(w*bil(tex('skin_'+n+'.jpg')[...,:3].astype(np.float32),h.U0[:,0],h.U0[:,1]) for n,w in S['skin']); I_=spread(full(h,A),h.m); lo=cv2.GaussianBlur(I_,(0,0),5*KX); I_=lo+(I_-lo)*min(S.get('sharp',1.5),1.5)*.72; C=I_[h.m]
    g=C.mean(1,keepdims=True); C=g+(C-g)*S.get('sat',.82); C*=np.array(S.get('tone',(1,1,1)),np.float32)
    n1,n2,n3=vn(P,3,1),vn(P,11,2),vn(P,34,3,3); C*=(1+(n1-.5)*.14+(n2-.5)*.10+(n3-.5)*.05)[:,None]; mot=(vn(P,17,31,4)-.5)[:,None]; C*=1+mot*np.array([-.10,-.12,.05])
    # --- румянец: нос, щёки, уши; тени под глазами; неровный тон
    nose,mo,ch=K['nose'],K['mouth'],K['chin']; el,er=K['el'],K['er']; red=np.array([.80,.86,1.1])
    r=.75*g3(P,nose,(.17,.2,.3))+.5*(g3(P,[.45,nose[1]+.02,nose[2]-.35],(.25,.2,.5))+g3(P,[-.45,nose[1]+.02,nose[2]-.35],(.25,.2,.5)))+.5*(g3(P,K['ear'],(.25,.4,.3))+g3(P,K['earl'],(.25,.4,.3)))+.25*g3(P,[0,el[1]+.45,nose[2]-.2],(.5,.15,.5)); r=np.clip(r*S.get('red',1)*(.55+n2*.9),0,1); C*=1+(red-1)*r[:,None]*.75
    bag=sum(g3(P,e+[0,-.17,.05],(.2,.085,.25)) for e in (el,er))*S.get('bags',.6); lid=sum(g3(P,e+[0,.05,.05],(.2,.13,.25)) for e in (el,er))*.35; C*=1-(np.array([.10,.20,.13])*(bag+lid)[:,None])
    # --- поры и точки
    face=ss(.25,.8,N[:,2])*(P[:,1]<el[1]+.75); oily=g3(P,nose,(.35,.45,.6))+.6*g3(P,[0,el[1]+.5,nose[2]-.2],(.6,.3,.6)); oily=np.clip(oily,0,1)
    # рельеф кожи (дм): поры, сетка тонких линий, морщины; ниже он превращается в свет и тень
    HT=np.zeros(len(P)); fr_=np.clip(ss(-.1,.5,N[:,2])+.25,0,1); c1,c2=cell(P,88,5),cell(P+.37,140,6); HT-=fr_*(.35+.9*oily)*ss(.34,.08,c1)*(.5+n2)*.0046; HT-=fr_*(.5+.4*n1)*ss(.36,.10,c2)*.0023
    q=P*[1,1.35,1]; HT-=(ss(.045,0,np.abs(vn(q,46,41,3)-.5))*.0017+ss(.05,0,np.abs(vn(q,92,42,2)-.5))*.0012)*(.55+.6*n2); HT+=(vn(P,150,43,2)-.5)*.0016
    old=S.get('age',.4); fh=(P[:,2]>.5)*(~h.neck); xw=ax/.62
    for k,yy_ in enumerate((.36,.47,.58,.70)): HT-=old*fh*np.exp(-((P[:,1]-el[1]-yy_-.035*np.cos(P[:,0]*3)-(vn(P,4,50+k,2)-.5)*.05)/.015)**2)*ss(1.05,.4,xw)*np.clip(1.9*vn(P,5,60+k,2)-.35,0,1.2)*.0058
    for e_ in (el,er):
        sg=np.sign(e_[0]); vx=(P[:,0]-e_[0])*sg-.17; vy=P[:,1]-e_[1]-.01; rr_=np.hypot(vx,vy); an=np.arctan2(vy,vx)
        for a0 in (-.75,-.35,.05,.42): HT-=old*fh*(vx>0)*np.exp(-((an-a0-.35*rr_)*rr_/.0085)**2)*ss(.02,.08,rr_)*ss(.24,.08,rr_)*np.clip(1.8*vn(P,16,90,2)-.3,0,1)*.0040
        for k in range(3): HT-=(.35+.6*old)*fh*np.exp(-((P[:,1]-e_[1]+.125+.045*k-.9*(P[:,0]-e_[0])**2+(vn(P,14,70+k,2)-.5)*.02)/.0085)**2)*ss(.24,.08,np.abs(P[:,0]-e_[0]))*np.clip(1.8*vn(P,13,91,2)-.3,0,1)*.0030
    for x_ in (-.045,.05): HT-=old*fh*np.exp(-((P[:,0]-x_-(vn(P,9,75,2)-.5)*.03)/.010)**2)*g1y(P[:,1]-el[1]-.20,.09)*.0040      # между бровями
    lipm=np.exp(-((ax/(abs(K['ml'][0])*.95))**4))*np.exp(-(((P[:,1]-mo[1])/.075)**4))*(P[:,2]>mo[2]-.45); HT-=lipm*ss(.07,0,np.abs(vn(P*[1,.12,.2],36,44,2)-.5))*.0026
    hm=spread(full(h,HT)[...,None],h.m)[...,0]; cv_=(cv2.GaussianBlur(hm,(0,0),.7*KX)-cv2.GaussianBlur(hm,(0,0),4.5*KX))[h.m]; kk=np.clip(cv_/.0021,-1.7,1.2)*.155; C*=np.power(np.clip(1+kk,.5,1.3)[:,None],np.array([1.2,1.08,.78]))
    fr=cell(P,9,9); fm=ss(.62,.8,vn(P,2.3,7,2)); C*=(1-(ss(.16,.05,fr)*fm*S.get('freckles',.35))[:,None]*np.array([.75,.6,.45]))
    for k in range(S.get('moles',4)):
        j=rs.randint(len(P)); d=np.linalg.norm(P-P[j],axis=1); C=C*(1-ss(.015*rs.uniform(.6,1.2),.005,d)[:,None]*np.array([.8,.72,.62]))
    # --- губы: сухие, не красные
    lip=np.zeros(len(P))
    # --- борода/щетина
    B=S.get('beard'); hc=np.array(S.get('hair_bgr',(30,36,46)),np.float32); im=spread(full(h,C),h.m)
    if B:
        y=P[:,1]; mw=abs(K['ml'][0]); jaw=ch[1]-.28; line=mo[1]+(K['earl'][1]-.15-mo[1])*ss(mw*.9,.72,ax)**1.4-.02
        low=ss(line+.12,line-.14,y)*ss(jaw-.2,jaw+.12,y)*(~h.neck)*(.6+.4*ss(.75,.3,ax)); mus=.85*ss(mo[1]+.03,mo[1]+.08,y)*ss(nose[1]-.06,nose[1]-.19,y)*ss(mw*1.35,mw*.55,ax+.10*(mo[1]+.05-y))*(P[:,2]>mo[2]-.5); lipz=np.exp(-((ax/(mw*.92))**4))*np.exp(-(((y-mo[1]-.0)/.085)**4))*(P[:,2]>mo[2]-.45); d=np.clip(low+mus,0,1)*(1-lipz)*(1-.75*np.exp(-((ax-.17)/.05)**2)*ss(mo[1]-.03,mo[1]-.12,y)*ss(ch[1],ch[1]+.1,y)); d=d*(.35+.65*ss(.35,.6,vn(P,4,21,3))) if not B.get('vol') else np.clip(ss(line+.10,line-.10,y)*ss(jaw-.3,jaw+.02,y)*(~h.neck)*(1-ss(mw*1.15,mw*.95,ax)*ss(mo[1]-.10,mo[1]-.02,y)*(P[:,2]>.6))+np.clip(mus+ss(.10,.03,np.abs(ax-mw*1.08))*ss(nose[1]-.12,nose[1]-.2,y)*ss(mo[1]-.3,mo[1]-.2,y)*(P[:,2]>.6),0,1),0,1)*(1-lipz)*(.72+.28*ss(.35,.6,vn(P,4,21,3))); d*=np.clip(N[:,2]*.6+.8,0,1); er=np.minimum(np.linalg.norm((P-K['ear'])/[1,1.5,1],axis=1),np.linalg.norm((P-K['earl'])/[1,1.5,1],axis=1)); d*=ss(.20,.27,er); h.beard=d
        im*=1-(cv2.GaussianBlur(full(h,d),(0,0),3*KX)*B['shade']*.62)[...,None]*np.array([.30,.40,.47])   # подтон
        if B.get('vol'):
            from scipy.spatial import cKDTree
            im=over(im,hc*(.75+.5*full(h,vn(P*[1,.5,1],24,61,3)))[...,None],np.clip(cv2.GaussianBlur(full(h,d),(0,0),2.5*KX)*1.15-.12,0,.88)); q=cKDTree(P).query(h.V[np.unique(h.F[:h.nh][:,:,0])],12)[1]; k=np.unique(h.F[:h.nh][:,:,0]); g=d[q].mean(1); lo_=1+1.1*ss(K['mouth'][1]-.1,K['chin'][1]-.1,h.V[k][:,1]); h.dV=np.zeros_like(h.V); nn=h.N[k]*[1,.7,1]+[0,-.45,0]; h.dV[k]=nn*(ss(.25,.9,g)*lo_*B['vol'])[:,None]
        if S.get('mustache'):
            mus=ss(mo[1]-.02,mo[1]+.05,y+.10*(ax/mw)**3)*ss(nose[1]-.11,nose[1]-.19,y+.13*(ax/mw)**2)*ss(mw*1.22,mw*.75,ax)*(P[:,2]>mo[2]-.5)*(1-.35*np.exp(-(ax/.03)**2)); lipz=0; a=strokes(h,mus,9000,6.5,1,rs,(0,1),.35); im=over(im,hc*1.1,np.clip(cv2.GaussianBlur(full(h,mus*(1-lipz)),(0,0),1.5*KX)*.55+a,0,.95))
        a=strokes(h,d,B['n'],B['len'],1,rs,(0,1),.5); im=over(im,hc*1.0,np.clip(a*B.get('a',.8),0,1)); a=strokes(h,d,B['n']//12,B['len'],1,rs,(0,1),.5); im=over(im,hc*2.6+30,a*.35)
    for x0,y0,x1,y1 in S.get('scar',[]):
        t=np.clip(((P[:,0]-x0)*(x1-x0)+(P[:,1]-y0)*(y1-y0))/((x1-x0)**2+(y1-y0)**2),0,1); wob=(vn(P,9,77,2)-.5)*.05; d=np.hypot(P[:,0]-x0-t*(x1-x0)+wob,P[:,1]-y0-t*(y1-y0))*1.; on=(P[:,2]>.2)*(.6+.4*np.sin(t*np.pi)); a=full(h,ss(.03,.008,d)*on); b_=full(h,ss(.05,.02,d)*on); im=over(im,im*np.array([.86,.84,1.02]),b_*.8); im=over(im,im*.35+np.array([172,178,214])*.62,a*.85)
    if S.get('dirt'):
        d=ss(.5,.72,vn(P,3.1,55,4))*S['dirt']; im=over(im,im*np.array([.52,.60,.66]),full(h,d))
    # --- брови: карточка спереди на кожу
    if S.get('brow'):
        b=S['brow']; X,T,F=cloth(A_+f'eyebrows/{b}/{b}.mhclo',h.V); t=tri(F); q=X[t[:,:,0]]; bx=q.reshape(-1,3); l0,h0=bx.min(0)-.05,bx.max(0)+.05; sc=(h0-l0)[:2]; uvb=((q[:,:,:2]-l0[:2])/sc); i,bb=uvr(uvb.reshape(-1,6),1024,256); m=i>=0; ww=np.hstack([1-bb[m].sum(1,keepdims=True),bb[m]])[:,:,None]; U=(T[t[i[m]][:,:,1]]*ww).sum(1); al=np.zeros(1024*256,np.float32); al[m]=bil(tex(f'eyebrows_{b}.png')[...,3].astype(np.float32),U[:,0],1-U[:,1])/255; al=al.reshape(256,1024)
        uu,vv=(P[:,0]-l0[0])/sc[0],(P[:,1]-l0[1])/sc[1]; ok=(uu>0)&(uu<1)&(vv>0)&(vv<1)&(P[:,2]>l0[2]-.25); a=np.zeros(len(P),np.float32); a[ok]=np.clip(bil(al,uu[ok],vv[ok]),0,1); im=over(im,hc*.9,np.clip(full(h,a)*S.get('brow_a',1.1),0,.93))
    # --- голова: щетина волос
    if S.get('scalp'):
        z=S['scalp']; bare=bil(tex('skin_middleage_caucasian_male.jpg').astype(np.float32),h.U0[:,0],h.U0[:,1]).mean(1); lum=bil(tex('skin_middleage_caucasian_male_bare.jpg').astype(np.float32),h.U0[:,0],h.U0[:,1]).mean(1); s=(1-h.neck)*ss(K['earl'][1]-.75,K['earl'][1]-.45,P[:,1])*ss(4,38,cv2.GaussianBlur(full(h,lum-bare),(0,0),4*KX)[h.m]); h.scalp=s; im*=1-(full(h,s)*z['shade'])[...,None]*np.array([.62,.66,.68]); a=strokes(h,s,z['n'],z['len'],1,rs,(0,1),.6); im=over(im,hc,np.clip(a*z.get('a',.85),0,1)); a=strokes(h,s,z['n']//8,z['len'],1,rs,(0,1),.6); im=over(im,hc*2.2+25,a*.4)
    if S.get('hair'):
        from scipy.spatial import cKDTree
        n=S['hair']; X,T,F=cloth(A_+f'hair/{n}/{n}.mhclo',h.V); X=shorter(h,X,S.get('hs',1)); t=tex(f'hair_{n}.png')[...,3].astype(np.float32); q=F.reshape(-1,2); al=bil(t,np.clip(T[q[:,1],0],0,1),np.clip(1-T[q[:,1],1],0,1)); cen=X[F[:,:,0]].mean(1); ca=al.reshape(-1,4).mean(1); d,_=cKDTree(np.vstack([X[q[al>190][:,0]],cen[ca>190]])).query(P,distance_upper_bound=.4); d=np.where(np.isfinite(d),d,9); ed_=np.minimum(np.linalg.norm((P-K['ear'])/[1,1.5,1],axis=1),np.linalg.norm((P-K['earl'])/[1,1.5,1],axis=1)); den=ss(.085,.03,d)*(~h.neck)*(P[:,1]>K['ear'][1]-.1)*ss(.24,.30,ed_); im*=1-(cv2.GaussianBlur(full(h,ss(.075,.03,d)*(~h.neck)*ss(.24,.30,ed_)),(0,0),3*KX)*.45)[...,None]*np.array([.55,.62,.68]); a=strokes(h,den*(.25+.75*ss(.08,.03,d)),15000,8,1,rs,(.12,1),.5); im=over(im,hc*1.05,np.clip(a*.95,0,1))
    return im
def shade(h,im,S):
    """свет купола (мягкое небо сверху), впадины теплее, блеск кожи"""
    P,N=h.P,h.Nt; T=h.V[tri(BF)[:,:,0]]; T=T[T[:,:,1].max(1)>3.8]; ex=[T.reshape(-1,9)]+h.extra; c=np.array([0,7.3,.4]); T=np.concatenate(ex)-np.tile(c,3)
    n=N
    o,_=sky(T,P-c,n,dome(220),640,3.4,.02); h.o97=np.percentile(o,97); o=o/h.o97; o=cv2.bilateralFilter(spread(full(h,o),h.m),0,.12,1.2)[h.m] if 0 else o
    L_=spread(full(h,np.clip(o,0,1.15))[...,None],h.m)[...,0]; s=np.stack([cv2.GaussianBlur(L_,(0,0),q*KX)[h.m] for q in (1.2,2.4,5.5)],1); k=S.get('light',.72)*.86; s=(1-k)+k*s; col=np.power(s,np.array([1.16,1.06,.80])); C=im[h.m]*col
    hv=np.array([0,.55,.83]); sp=np.clip(n@hv,0,1)**26*(.35+.65*np.clip(g3(P,h.K['nose'],(.4,.5,.6))+g3(P,[0,h.K['el'][1]+.5,1.2],(.6,.35,.6)),0,1))*o; C+=sp[:,None]*np.array([12,11.5,11])*S.get('gloss',1); C*=S.get('gain',1); return spread(full(h,np.clip(C,0,255)),h.m)
A_=A

IRIS=dict(grey=(112,110,98),blue=(122,98,72),bluegreen=(104,104,78),brown=(36,60,84),brownlight=(48,82,110),darkbrown=(24,40,56),green=(66,92,80),ice=(142,132,114),lightblue=(136,118,94))
def iris(rr,an,kind,seed):
    """радужка: волокна от зрачка, янтарное кольцо, тёмный край; зрачок мягкий"""
    R0,RP=.115,.043; t=np.clip((rr-RP)/(R0-RP),0,1); b=np.array(IRIS[kind],np.float32); q=np.stack([np.cos(an)*3.2,np.sin(an)*3.2,t*.55],-1).reshape(-1,3); f1=vn(q,4.2,seed,3).reshape(rr.shape); f2=vn(q*[1,1,2.2],11,seed+1,2).reshape(rr.shape); amb=np.array([52,92,120],np.float32)*(.55+.45*b.mean()/100); k=(.42*ss(.55,.05,t+.25*(f1-.5)))[...,None]*(b.mean()>70)
    c=(b*(1-k)+amb*k)*(.80+.62*f1+.34*(f2-.5)*2*ss(0,.3,t))[...,None]; c*=(1-.72*ss(.74,1.0,t))[...,None]*(1-.35*ss(.14,0,t))[...,None]; p=ss(RP+.006,RP-.004,rr)[...,None]; return c*(1-p)+np.array([7,7,8])*p
def eyes(h,im,S):
    """глазные яблоки: радужка, тень от век, блик → в угол картинки; → сетка"""
    X,T,F=cloth(M+'eyes/high-poly/high-poly.mhclo',h.V); N=normals(X,F); t=tri(F); et=tex(S['eye']+'.png')[...,:3].astype(np.float32); R=[]; ap=T[t[:,:,1]].mean(1); t=t[~((ap[:,0]>.85)&(ap[:,1]<.15))]; head=h.V[h.T[:,:,0]].reshape(-1,9)
    for side,x0 in ((1,8*KX),(-1,(8+150)*KX)):
        m=X[t[:,0,0]][:,0]*side>0; q=t[m]; p=X[q[:,:,0]].reshape(-1,3); uv=T[q[:,:,1]].reshape(-1,2).copy(); uv[:,1]=1-uv[:,1]; c=uv[np.argmax(p[:,2])]; cs=np.array([[.7055,.2962],[.2945,.7021]]); c=cs[np.argmin(np.linalg.norm(cs-c,axis=1))]; r=.235; l=(uv-c)/(2*r)+.5; ok=(np.abs(l.reshape(-1,3,2)-.5)<.52).all((1,2)); q=q[ok]; l=l.reshape(-1,3,2)[ok]; sz=140*KX; y0=H-sz-2*KX
        i,b=uvr(l.reshape(-1,6),sz,sz); k=i>=0; w=np.hstack([1-b[k].sum(1,keepdims=True),b[k]])[:,:,None]; P=(X[q[i[k]][:,:,0]]*w).sum(1); n=(N[q[i[k]][:,:,0]]*w).sum(1); n/=np.linalg.norm(n,axis=1,keepdims=True)
        cc=np.array([0,7.3,.4]); o,_=sky(head-np.tile(cc,3),P-cc,n,dome(220),640,3.4,.012); o=np.clip(o/h.o97,0,1.1); yy,xx=np.mgrid[0:sz,0:sz]; u=((np.stack([xx,yy],-1)+.5)/sz-.5)*2*r+c; e=bil(et,u[...,0].ravel(),u[...,1].ravel()).reshape(sz,sz,3);  rr=np.hypot(xx-sz/2+.5,yy-sz/2+.5)/sz*2*r; scl=ss(.112,.122,rr)[...,None]; an=np.arctan2(yy-sz/2+.5,xx-sz/2+.5); e=iris(rr,an,S['eye'][5:],S.get('seed',1))*(1-scl)+((e*.45+e.mean(2,keepdims=True)*.55)*np.array([.76,.79,.84])*S.get('white',.86))*scl
        e=cv2.GaussianBlur(e.astype(np.float32),(0,0),.7*KX); e=e*(1-.22*ss(.018,.0,np.abs(rr-.119))[...,None]); e=e*(1-.34*ss(-.02,-.10,(yy-sz/2+.5)/sz*2*r))[...,None]; g=np.ones((sz,sz),np.float32); g[k.reshape(sz,sz)]=np.maximum(.22+.95*o**.8,.25); g=cv2.GaussianBlur(spread(g,k.reshape(sz,sz)),(0,0),1.6*KX)[...,None]; e=e*np.power(g,np.array([1.05,1.0,.9])); hx,hy=sz*(.5+.055),sz*(.5-.085); d=np.hypot(xx-hx,(yy-hy)*1.2); e+=(ss(3.6*KX,1.5*KX,d)*205)[...,None]+(ss(5*KX,1*KX,np.hypot(xx-sz*.43,yy-sz*.60))*20)[...,None]
        im[y0:y0+sz,x0:x0+sz]=np.clip(e,0,255); L_=(l*sz+[x0,y0])/[W,H]; R.append((np.hstack([X[q[:,:,0]].reshape(-1,3),L_.reshape(-1,2),N[q[:,:,0]].reshape(-1,3)]).astype(np.float32),X[q[:,:,0]].reshape(-1,3).mean(0)))
    return R
def gap(h):
    """тёмная заслонка за губами"""
    m=h.K['mouth']; w=abs(h.K['ml'][0])*1.05; z=h.K['chin'][2]-.10; q=[(-w,.05),(w,.05),(w,-.07),(-w,-.07)]; v=[[x,m[1]+y,z-abs(x)*.35,2/W,(H-150*KX)/H,0,0,1] for x,y in q]; return np.array([v[0],v[2],v[1],v[0],v[3],v[2]],np.float32)
def shorter(h,X,k):
    if k>=1: return X
    from scipy.spatial import cKDTree
    hv=h.V[np.unique(h.F[:h.nh][:,:,0])]; hn=h.N[np.unique(h.F[:h.nh][:,:,0])]; d,i=cKDTree(hv).query(X,4); w=1/(d+1e-3)**2; w/=w.sum(1,keepdims=True); b=(hv[i]*w[...,None]).sum(1); n=(hn[i]*w[...,None]).sum(1); n/=np.linalg.norm(n,axis=1,keepdims=True); o=((X-b)*n).sum(1); return X-n*(o-np.clip(o*k,.012,None))[:,None]
def hairs(h,S):
    """волосы и ресницы карточками: своя картинка 1024×512 (с прозрачностью)"""
    im=np.zeros((512,1024,4),np.float32); R=[]
    def put(kind,name,file,box,col,var,cr=(0,0,1,1)):
        X,T,F=cloth(A_+f'{kind}/{name}/{name}.mhclo',h.V); X=shorter(h,X,S.get('hs',1)) if kind=='hair' else X; t=tex(file).astype(np.float32); g=t[...,:3].mean(2)/255; a=t[...,3]/255; m=a>.4; g=g/max(g[m].mean(),1e-3); hh,ww=a.shape; uv=T.copy(); uv[:,1]=1-uv[:,1]; q=uv[F[:,:,1]].reshape(-1,2); lo=np.maximum(q.min(0),0); hi=np.minimum(q.max(0),1)
        x0,y0,x1,y1=box; c=np.dstack([np.clip(g[...,None]**var*np.array(col),0,255),a*255]); c[...,:3]=np.where(a[...,None]>.05,c[...,:3],np.array(col)*.6); p=c[int(lo[1]*hh):int(np.ceil(hi[1]*hh)),int(lo[0]*ww):int(np.ceil(hi[0]*ww))]; im[y0:y1,x0:x1]=cv2.resize(p,(x1-x0,y1-y0),interpolation=cv2.INTER_AREA)
        nu=(uv-lo)/(hi-lo)*np.array([x1-x0,y1-y0])+[x0,y0]; nu/=np.array([1024,512]); return X,nu,F
    if S.get('hair'):
        n=S['hair']; X,U,F=put('hair',n,f'hair_{n}.png',(4,4,700,508),S['hair_bgr'],S.get('hvar',.9)); R.append(('hair',X,U,F))
    X,U,F=put('eyelashes','eyelashes02','eyelashes_eyelashes02.png',(710,4,1020,300),(16,18,22),.3); R.append(('lash',X,U,F)); return im,R
def light_cards(h,R,S,D=None):
    """вершинный свет для карточек"""
    out=[]
    for k,X,U,F in R:
        N=normals(X,F); c=np.array([0,7.3,.4]); d=X-c; s=np.sign((N*d).sum(1,keepdims=True)); N=N*np.where(s==0,1,s); t=tri(F); out.append((k,np.hstack([X[t[:,:,0].ravel()],U[t[:,:,1].ravel()],N[t[:,:,0].ravel()]]).astype(np.float32)))
    return out
# ------------------------------------------------------------------ выгрузка
SC=7.9/2.0/16; WX=1.07
def mc(p,K): c=np.array([0,K['chin'][1]-.08,K['ear'][2]+.02]); q=(p-c)*SC*np.array([WX,1,1]); return q*np.array([1,-1,-1])+np.array([0,-S0/16,-.2/16])
S0=.35
def quads(V,U,F,N): v=F[:,:,0].ravel(); return np.hstack([V[v],U[F[:,:,1].ravel()],N[v]]).astype(np.float32)
def lod(Q,frac,err=.02):
    """[n*4,8] → упрощённая сетка треугольниками (по 4 вершины)"""
    import meshoptimizer as mo
    t=Q.reshape(-1,4,8)[:,[0,1,2,0,2,3]].reshape(-1,8); u,ix=np.unique(np.round(t,5),axis=0,return_inverse=True); ix=ix.ravel().astype(np.uint32); u=np.ascontiguousarray(u,np.float32); d=np.zeros_like(ix); P=np.ascontiguousarray(u[:,:3]); A=np.ascontiguousarray(u[:,3:]); w=np.array([.6,.6,.12,.12,.12],np.float32)
    from meshoptimizer.simplifier import lib; z=ctypes.c_size_t; v_=ctypes.c_void_p; f=lib.meshopt_simplifyWithAttributes; f.restype=z; f.argtypes=[v_,v_,z,v_,z,z,v_,z,v_,z,v_,z,ctypes.c_float,ctypes.c_uint,v_]; A=np.ascontiguousarray(A); n=f(d.ctypes.data,ix.ctypes.data,len(ix),P.ctypes.data,len(P),12,A.ctypes.data,20,w.ctypes.data,5,None,int(len(ix)*frac)//3*3,err,0,None); d=d[:n].reshape(-1,3); return u[d[:,[0,1,2,2]].ravel()]
def export(h,S,im,EY,HR,hi,out,tex_out):
    """части: 0 кожа, 1/2 глаза, 3 ресницы, 4 волосы; уровни 0..2"""
    import struct
    K=h.K; sv=lambda Q,s,o:np.hstack([Q[:,:3],Q[:,3:4],Q[:,4:5]*s+o,Q[:,5:]])
    n3=np.array([1,-1,-1])
    def conv(Q): Q=Q.copy(); Q[:,:3]=mc(Q[:,:3],K); n=Q[:,5:]/[WX,1,1]; Q[:,5:]=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-6)*n3; return Q
    def neck(Q):
        y=Q[:,1]; k=1-.42*ss(-.045,.05,y); Q[:,0]*=k; Q[:,2]=(Q[:,2]-.012)*k+.012; return Q
    keep=lambda Q:np.repeat(Q[:,1].reshape(-1,4).min(1)<.075,4)
    tq=lambda X:X.reshape(-1,3,8)[:,[0,1,2,2]].reshape(-1,8); a,b=1024/1536,0
    skin=quads(h.V,h.uv,h.F,h.N); cl={k:.93 for k in ('expression/units/caucasian/eye-left-closure','expression/units/caucasian/eye-right-closure')}; Vb=body({**S['body'],**cl})+getattr(h,'dV',0); sb=quads(Vb,h.uv,h.F,h.N)
    P=[(0,conv(sv(np.vstack([skin,tq(gap(h))]),a,0)),None)]; dl=(mc(sb[:,:3],K)-mc(skin[:,:3],K)); dl=np.vstack([dl,np.zeros((8,3))]); q0=neck(P[0][1]); kk=keep(q0); P[0]=(0,q0[kk],dl[kk])
    for k,(X,c) in enumerate(EY): P.append((1+k,conv(sv(tq(X),a,0)),None))
    for k,X,U,F in HR:
        N=normals(X,F); d=X-np.array([0,7.3,.4]); s=np.sign((N*d).sum(1,keepdims=True)); N=N*np.where(s==0,1,s); Q=quads(X,U,F,N); dd=None
        if k=='lash': Xb,_,_=cloth(A_+'eyelashes/eyelashes02/eyelashes02.mhclo',Vb); dd=mc(quads(Xb,U,F,N)[:,:3],K)-mc(Q[:,:3],K)
        P.append((3 if k=='lash' else 4,conv(sv(Q,512/1536,a)),dd))
    ey=[mc(e[None],K)[0] for e in (K['el']+[0,0,-.12],K['er']+[0,0,-.12])]
    f=open(out,'wb'); f.write(struct.pack('>i6f',0x53544631,*ey[0],*ey[1])); L_=[[],[],[]]; L_[0]=P
    for q,D,_ in P:
        if q==3: continue
        for l,fr in ((1,.22),(2,.07)): L_[l].append((q,lod(D,fr if q in(0,4) else (.3 if l==1 else .1),.05 if l==1 else .9),None))
    f.write(struct.pack('>i',3))
    for l in L_:
        f.write(struct.pack('>i',len(l)))
        for q,D,m in l:
            f.write(struct.pack('>ii',q,len(D))); f.write(D.astype('>f4').tobytes()); k=np.where(np.abs(m).max(1)>1e-5)[0] if m is not None else []; f.write(struct.pack('>i',len(k)))
            for i in k: f.write(struct.pack('>i3f',i,*m[i]))
    f.close(); print([[(q,len(D)//4) for q,D,_ in l] for l in L_],os.path.getsize(out)>>10,'КБ')
    hh=hi.copy(); al=hh[...,3]; hh[...,3]=np.where(np.arange(1024)<705,np.where(al>62,np.clip((al-52)*1.55,0,255),0),np.clip(al*.8,0,255)); cv2.imwrite(tex_out+'.jpg',np.clip(im,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,88]); cv2.imwrite(tex_out+'_h.png',hh.astype(np.uint8)); print(os.path.getsize(tex_out+'.jpg')>>10,os.path.getsize(tex_out+'_h.png')>>10,'КБ')
