"""Руки и ноги «как принято в сталкерских сборках»: квадратные, со скруглёнными рёбрами, кисть — той же ширины, продолжение рукава.
python3 block.py → правит body/*.bin, броню и навесное на руках и ногах (vest/*.bin, gear/*.bin), рисует human/paw_*.jpg. Кисть вблизи ставит Arm.third.
Исходные (круглые) сетки — git 2f2627d, распаковать в SRC; после body.py / vests.py / bodygear.py класть туда новые и запускать заново."""
import struct,glob,numpy as np,cv2,os,sys
D=os.path.dirname(os.path.abspath(__file__)); S0=os.environ.get('SRC','/home/claude/w/round/dev/src/'); FB='face/pkg/assets/stalface/body/'; AV='armor/pkg/assets/stalarmor/'; OUT=D+'/../'
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
ARM=1.34; SKIN=1.11                                                     # полуширина рукава и голой руки (точки)
def axis(k,y): return (np.where(y<4,-4.5,-4.5-.045*(y-4)),0*y+.06) if k=='arm' else (-1.95-.01*(y-12),0*y-.25*ss(20,12,y))
def radius(V,k,ys):
    """средний радиус поверхности на каждой высоте"""
    cx,cz=axis(k,V[:,1]); r=np.hypot(V[:,0]-cx,V[:,2]-cz); o=[]
    for y in ys: m=np.abs(V[:,1]-y)<.7; o.append(np.percentile(r[m],62) if m.sum()>6 else np.nan)
    o=np.array(o); g=~np.isnan(o); return np.interp(ys,ys[g],o[g]) if g.any() else None
YS={'arm':np.arange(2,12.6,.5),'leg':np.arange(11.5,21.1,.5)}
def warp(P,k,R,H,rel=.8):
    """P — точки правой руки/ноги в покое; круглое сечение → квадрат со скруглёнными углами"""
    x,y,z=P.T; cx,cz=axis(k,y); dx,dz=x-cx,z-cz; r=np.hypot(dx,dz)+1e-6; c,s=np.abs(dx)/r,np.abs(dz)/r; p=5.5 if k=='arm' else 4.2
    q=(c**p+s**p)**(-1/p); R_=np.interp(y,YS[k],R); h=H if k=='arm' else R_*.97; n=np.maximum(h*q+(r-R_)*rel,np.minimum(r,.25)); t=ss(1.6,3.8,y) if k=='arm' else ss(12.0,14.5,y)*ss(21.0,19.2,y)*.85
    n=r+(n-r)*t; return np.stack([cx+dx/r*n,y,cz+dz/r*n],1)
def bend(V,N,k,left,w,R,H,rel=.8):
    m=w>.02
    if not m.any(): return V,N
    f=np.array([-1.,1,1]) if left else np.ones(3); A=V[m]*f; n=N[m]*f; W=warp(A,k,R,H,rel); e=.03; J=np.stack([(warp(A+d,k,R,H,rel)-warp(A-d,k,R,H,rel))/(2*e) for d in np.eye(3)*e],2)
    J=J*w[m][:,None,None]+np.eye(3)*(1-w[m])[:,None,None]; q=np.einsum('nji,nj->ni',np.linalg.pinv(J),n); q/=np.linalg.norm(q,axis=1,keepdims=True)+1e-9; V=V.copy(); N=N.copy(); V[m]=(A+(W-A)*w[m][:,None])*f; N[m]=q*f; return V,N
def block(c,h,r,n):
    """скруглённый брусок: центр, полуразмеры, радиус → четвёрки вершин: место, нормаль, развёртка"""
    c,h=np.array(c,float),np.array(h,float); g=np.linspace(-1,1,n+1); g=np.sign(g)*np.abs(g)**.7; o=[]
    for a in range(3):
        for s in (-1,1):
            for i in range(n):
                for j in range(n):
                    q=[]
                    for u,v in ((i,j),(i+1,j),(i+1,j+1),(i,j+1)): p=np.zeros(3); p[a]=s; p[(a+1)%3]=g[u]; p[(a+2)%3]=g[v]; p*=h; k=np.clip(p,-(h-r),h-r); d=p-k; d/=np.linalg.norm(d)+1e-9; q.append(np.r_[c+k+d*r,d])
                    o+=q if s>0 else q[::-1]
    return np.array(o,np.float32)
def hand(A,rows):
    q=A.reshape(-1,4,14); m=((q[:,:,8]>=2)&(q[:,:,8]<=3)&(q[:,:,1]*16>=10.7)).all(1); uv=np.median(q[m].reshape(-1,14)[:,3:5],0) if m.any() else np.array([.5,.5]); out=[q[~m].reshape(-1,14)]
    for b in (2,3):
        for c,h,r,n in rows: k=block((c[0]*(1 if b==2 else -1),c[1],c[2]),h,r,n); Z=np.zeros((len(k),14),np.float32); Z[:,:3]=k[:,:3]/16; Z[:,3:5]=uv+(k[:,[2,1]]-[c[2],c[1]])*.003; Z[:,5:8]=k[:,3:]; Z[:,8]=Z[:,9]=b; Z[:,10]=1; out.append(Z)
    return np.vstack(out)
def limb_w(A,b): return np.where(A[:,8]==b,A[:,10],0)+np.where(A[:,9]==b,1-A[:,10],0)
def body(f):
    b=open(f,'rb').read(); g=os.path.basename(f)[:-4]; o=8; w=b[:8]; RR={}
    for l in range(3):
        n=struct.unpack('>3i',b[o:o+12]); o+=12; P=[]
        for c in n: P.append(np.frombuffer(b,'>f4',c*14,o).reshape(-1,14).astype(np.float32).copy()); o+=c*56
        k=(5,3,2)[l]; full=g=='chem'; cy=12.62; sk=[((-4.86,cy,.06),(1.13,1.60,1.17),.50,k)]; gl=[((-4.86,cy,.06),(1.20,1.66,1.26),.52,k)] if full else [((-4.86,11.95,.06),(1.19,1.0,1.25),.46,k)]
        P[1]=hand(P[1],[] if full else sk); P[2]=hand(P[2],gl) if len(P[2]) else P[2]; nb=(len(sk)*2*6*k*k*4,len(gl)*2*6*k*k*4)
        for i in (0,1):
            A=P[i]; e=len(A)-(nb[0] if i==1 and not full else 0)
            if e<=0: continue
            for kd,bs in (('arm',(2,3)),('leg',(4,5))):
                for bn in bs:
                    B=A[:e]; wt=ss(.35,.95,limb_w(B,bn)); V=B[:,:3]*16
                    if l==0 and bn in(2,4): q=wt>.6; RR[i,kd]=radius(V[q],kd,YS[kd]) if q.sum()>40 else None
                    R=RR.get((i,kd))
                    if R is None: continue
                    v,nn=bend(V,B[:,5:8],kd,bn in(3,5),wt,R,ARM if i==0 else SKIN,.7); A[:e,:3]=v/16; A[:e,5:8]=nn
        w+=struct.pack('>3i',*[len(x) for x in P])+b''.join(x.astype('>f4').tobytes() for x in P)
    open(OUT+FB+g+'.bin','wb').write(w); return RR
REST={2:(-4.2,1.7,0),3:(4.2,1.7,0),4:(-1.95,11.2,0),5:(1.95,11.2,0)}
def gear(f,R):
    b=open(f,'rb').read(); o=8; w=b[:8]; ch=False
    for _ in range(struct.unpack('>i',b[4:8])[0]):
        n=struct.unpack('>i',b[o:o+4])[0]; o+=4; w+=struct.pack('>i',n)
        for _ in range(n):
            bn,c=struct.unpack('>2i',b[o:o+8]); o+=8; A=np.frombuffer(b,'>f4',c*8,o).reshape(-1,8).astype(np.float32).copy(); o+=c*32
            if bn in REST: ch=True; V=A[:,:3]*16+REST[bn]; k='arm' if bn<4 else 'leg'; v,nn=bend(V,A[:,5:8],k,bn in(3,5),np.ones(len(V)),R[0,k],ARM,1.); A[:,:3]=(v-REST[bn])/16; A[:,5:8]=nn
            w+=struct.pack('>2i',bn,c)+A.astype('>f4').tobytes()
    if ch: open(OUT+os.path.relpath(f,S0),'wb').write(w); print('+',os.path.basename(f))
def paint():
    r=np.random.RandomState(1); y,x=np.mgrid[0:128,0:128]/127.; f=lambda s:cv2.GaussianBlur(r.rand(128,128).astype(np.float32),(0,0),s); nn=lambda a:(a-a.mean())/a.std()
    a=202+nn(f(9))*6+nn(f(2.5))*3-20*np.clip((y-.7)/.3,0,1)**1.5; c=np.dstack([a*.97,a*.985,a]); [cv2.line(c,(int(128*k),66),(int(128*k),127),(150,156,166),3,cv2.LINE_AA) for k in (.25,.5,.75)]; cv2.imwrite(OUT+'face/pkg/assets/stalface/human/paw_skin.jpg',np.clip(cv2.GaussianBlur(c,(0,0),1.2),0,255).astype(np.uint8),[1,90])
    a=196+nn(f(6))*9+nn(f(1.2))*7; c=np.dstack([a,a,a]).copy(); cv2.rectangle(c,(16,44),(112,94),(168,168,168),2,cv2.LINE_AA); [cv2.line(c,(k,47),(k,91),(176,176,176),2) for k in (40,64,88)]; [cv2.line(c,(k,12),(k+4,12),(235,235,235),1) for k in range(4,124,8)]; c[:7]*=.75; cv2.imwrite(OUT+'face/pkg/assets/stalface/human/paw_glove.jpg',np.clip(c,0,255).astype(np.uint8),[1,90])
if __name__=='__main__':
    RR={}
    for f in sorted(glob.glob(S0+FB+'*.bin')): RR[os.path.basename(f)[:-4]]=body(f)
    R=RR['camo']; print({k:v.round(2).tolist() for k,v in R.items() if v is not None})
    for f in sorted(glob.glob(S0+AV+'vest/*.bin')+glob.glob(S0+AV+'gear/*.bin')): gear(f,R)
    paint()
