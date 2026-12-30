"""Кисть — скруглённый брусок без пальцев: python3 paw.py → правит body/*.bin (для дали и шейдер-паков) и рисует human/paw_*.jpg. Вблизи её ставит Arm.third."""
import struct,glob,numpy as np,cv2,os; R=os.path.dirname(os.path.abspath(__file__))+'/pkg/assets/stalface/'
def block(c,h,r,n):
    """скруглённый параллелепипед: центр, полуразмеры, радиус → вершины четвёрками: место, нормаль"""
    c,h=np.array(c,float),np.array(h,float); g=np.linspace(-1,1,n+1); g=np.sign(g)*np.abs(g)**.7; o=[]
    for a in range(3):
        for s in (-1,1):
            for i in range(n):
                for j in range(n):
                    q=[]
                    for u,v in ((i,j),(i+1,j),(i+1,j+1),(i,j+1)): p=np.zeros(3); p[a]=s; p[(a+1)%3]=g[u]; p[(a+2)%3]=g[v]; p*=h; k=np.clip(p,-(h-r),h-r); d=p-k; d/=np.linalg.norm(d)+1e-9; q.append(np.r_[c+k+d*r,d])
                    o+=q if s>0 else q[::-1]
    return np.array(o,np.float32)
def put(A,hand,rows):
    q=A.reshape(-1,4,14); m=((q[:,:,8]>=2)&(q[:,:,8]<=3)&(q[:,:,1]*16>=10.7)).all(1); uv=np.median(q[m].reshape(-1,14)[:,3:5],0) if m.any() else np.array([.5,.5]); out=[q[~m].reshape(-1,14)]
    if hand:
        for b in (2,3):
            for c,h,r,n in rows:
                k=block((c[0]*(1 if b==2 else -1),c[1],c[2]),h,r,n); Z=np.zeros((len(k),14),np.float32); Z[:,:3]=k[:,:3]/16; Z[:,3:5]=uv+(k[:,[2,1]]-[c[2],c[1]])*.004; Z[:,5:8]=k[:,3:]; Z[:,8]=b; Z[:,9]=b; Z[:,10]=1; out.append(Z)
    return np.vstack(out)
if __name__=='__main__':
    for f in sorted(glob.glob(R+'body/*.bin')):
        b=open(f,'rb').read(); g=os.path.basename(f)[:-4]; o=8; w=b[:8]
        for l in range(3):
            n=struct.unpack('>3i',b[o:o+12]); o+=12; P=[]
            for c in n: P.append(np.frombuffer(b,'>f4',c*14,o).reshape(-1,14).astype(np.float32)); o+=c*56
            k=(5,3,2)[l]; full=g=='chem'; skin=[((-4.62,12.45,0),(.52,1.55,.80),.42,k)]; gl=[((-4.62,12.45,0),(.58,1.60,.86),.44,k)] if full else [((-4.62,11.85,0),(.60,1.02,.88),.40,k)]
            P[1]=put(P[1],not full,skin); P[2]=put(P[2],len(P[2])>0,gl) if len(P[2]) else P[2]; w+=struct.pack('>3i',*[len(x) for x in P])+b''.join(x.astype('>f4').tobytes() for x in P)
        open(f,'wb').write(w); print(g,len(b),len(w))
    r=np.random.RandomState(1); y,x=np.mgrid[0:128,0:128]/127.
    f=lambda s: cv2.GaussianBlur(r.rand(128,128).astype(np.float32),(0,0),s); nn=lambda a:(a-a.mean())/a.std()
    a=200+nn(f(9))*7+nn(f(2.5))*4-26*np.clip((y-.62)/.38,0,1)**1.5; c=np.dstack([a*.97,a*.985,a]); [cv2.line(c,(int(128*k),84),(int(128*k)+r.randint(-2,3),124),(158,162,168),2,cv2.LINE_AA) for k in (.27,.5,.73)]; cv2.imwrite(R+'human/paw_skin.jpg',np.clip(cv2.GaussianBlur(c,(0,0),.9),0,255),[1,90])
    a=196+nn(f(6))*9+nn(f(1.2))*7; c=np.dstack([a,a,a]).copy(); cv2.rectangle(c,(18,40),(110,92),(172,172,172),2,cv2.LINE_AA); [cv2.line(c,(x_,43),(x_,89),(178,178,178),1) for x_ in range(30,110,16)]; [cv2.line(c,(x_,12),(x_+4,12),(235,235,235),1) for x_ in range(4,124,8)]; c[:7]*=.75; cv2.imwrite(R+'human/paw_glove.jpg',np.clip(c,0,255),[1,90])
