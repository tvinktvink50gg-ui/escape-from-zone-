from grasp import *; import time
g=sys.argv[1]; F=Film('/tmp/zg65',g); G=F.G; t=time.time(); fields(G); print('поля',time.time()-t,{k:s.d.shape for k,s in G.sdf.items()}); A=F.A; hp_=HandPts(A); print('точек',hp_.n,'ладонь',hp_.palm.sum(),'сведение',np.round(hp_.SP,2)); pose=G.idle; C=G.cam()
# левая: текущий хват
hd=F.hands(None,0,pose); setfield(G,pose,True); Gl=Grasp(hp_,C@np.eye(4) if 0 else MIR@C@MIR,S0,AW_L); H=np.linalg.inv(MIR@C@MIR)@hd[1][0]; q0=hp_.open()
c,q=Gl.ev(H,q0); np.set_printoptions(precision=2,suppress=True); print('левая сейчас',c,Gl.det[:16])
at=(H@np.r_[Gl.c,1])[:3]; print('точка',at)
S=G.sdf['body']; 
def lh(at,ga,ro,A=A):
    hh=np.array([-np.cos(ga)*np.cos(ro),np.cos(ga)*np.sin(ro),-np.sin(ga)]); pn=np.array([-np.sin(ro),np.cos(ro),0]); return frame(A,hh,pn,at,A.J[3]+A.H0*.075+A.PN0*.030)
best=None; t=time.time()
for ga in (.5,.85,1.15):
    for ro in (.0,.5,1.0):
        H0=lh(at,ga,ro); Hx,q,b,d=Gl.run(H0,q0,prior=(.02,.03,.04)); print('ga',ga,'ro',ro,'→',round(b,2),d[:16])
        if best is None or b<best[0]: best=(b,Hx,q)
print('время',time.time()-t)
b,HL,qL=best; HL_=MIR@C@MIR@HL
qL=f32(qL); G_.thumb(pp(f32(HL[:3])),pp(qL),.0012,None,0.,.6); print('пальцы',qL.reshape(5,4))
# правая: рукоять
setfield(G,pose,False); Gr=Grasp(hp_,C,S0,AW_R,wrap=(2.1,.8,0)); H=np.linalg.inv(C)@hd[0][0]; c,q=Gr.ev(H,q0); print('правая сейчас',c,Gr.det[:16]); import re
V=np.concatenate([P for n,(P,U,N) in G.parts.items() if n=='grip']).reshape(-1,3); c=V.mean(0); w,v=np.linalg.eigh(np.cov((V-c).T)); ax=v[:,2]*np.sign(v[1,2]); print('рукоять ось',ax,'низ/верх',((V-c)@ax).min(),((V-c)@ax).max()); top=c+ax*np.quantile((V-c)@ax,.97); up=nrm(ax*[0,1,1]); fw=np.array([0,up[2],-up[1]]); print(top,up,fw)
best=None
for be in (.1,.5,.9):
    hh=fw*np.cos(be)+np.array([1.,0,0])*np.sin(be); pn=-np.array([1.,0,0])*np.cos(be)+fw*np.sin(be); H0=frame(A,hh,pn,top-up*.048+np.array([.004,0,0]),A.J[3]+A.H0*.082+A.PN0*.030); Hx,q,b,d=Gr.run(H0,q0,prior=(.012,.010,.015),it=60); print('be',be,round(b,2),d[:16],q[8:20].round(1)); best=(b,Hx,q) if best is None or b<best[0] else best
b,HR,qR=best; qR=f32(qR); G_.thumb(pp(f32(HR[:3])),pp(qR),.0012,None,0.,.6); print(qR.reshape(5,4))
def hands(anim,t,pose): return [(C@HR,qR),(HL_,qL)]
def solve(hd,info=None):
    o=[]
    for k,(h,f) in enumerate(hd):
        W=f32((h@np.r_[A.J[3],1])[:3]); inf=np.zeros(12,np.float32); G_.arm(pp(W),pp(f32(h[:3,:3])),pp(f32(S0)),pp(AW_L if k else AW_R),pp(inf)); o.append(bones2(A,h,f,S0,inf[:3])); info.append(dict(W=W,R=np.eye(3),tw=0,over=inf[6]))
    return o
def bones2(A,hand,f,S,E):
    """локоть задан; плечо подаётся на недостающее"""
    W=(hand@np.r_[A.J[3],1])[:3]; u=nrm(S-E); S2=E+u*A.LU; pole=E-(S2+W)/2; return A.bones(hand,f,S2,pole)
if '-old' not in sys.argv: F.hands=hands; F.solve=solve
c0=[0,0,0]; W=[(C@HR@np.r_[A.J[3],1])[:3],(HL_@np.r_[A.J[3],1])[:3]*[-1,1,1]]; c=(W[0]+W[1])/2; R=[]
views=[(None,None),(c+[-.55,.12,.12],c),(c+[-.12,-.5,.15],c),(c+[.5,.10,.15],c),(c+[-.3,.4,-.2],c)]
R=[F.shot(None,0,800,500,eye=e,look=l,fov=60 if e is None else 45) for e,l in views]; R.append(F.shot(None,0,800,500,fov=34,eye=np.array([0,0,0.]),look=c))
cv2.imwrite('/tmp/t2.jpg',np.vstack([np.hstack(R[:3]),np.hstack(R[3:])]),[cv2.IMWRITE_JPEG_QUALITY,88])
