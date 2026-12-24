from grasp import *
g=sys.argv[1]; F=Film('/tmp/zg65',g); G=F.G; fields(G); A=F.A; hp_=HandPts(A); c=A.J[3]+A.H0*.075+A.PN0*.025; Ci=np.linalg.inv(G.cam())
def track(an,fps=30):
    L=G.an[an]['animation_length']; n=int(np.ceil(L*fps))+1; o=[]
    for f in range(n):
        pose=G.pose(an,min(L,f/fps)); hd=F.hands(an,f/fps,pose); pt=[(Ci@h@np.r_[c,1])[:3] if k==0 else (Ci@MIR@h@np.r_[c,1])[:3] for k,(h,_) in enumerate(hd)]; M={k:G.M(G.bone[k],pose) for k in G.sdf}; r={}
        for k in G.sdf:
            if abs(np.linalg.det(M[k][:3,:3]))<.2: r[k]=None; continue
            setfield(G,pose,False,only=[k]); d=np.zeros(2,np.float32); G_.sample(pp(f32(pt)),2,pp(d)); iv=np.linalg.inv(M[k]); r[k]=[(d[i],(iv@np.r_[pt[i],1])[:3]) for i in (0,1)]
        o.append((r,pt,M))
    return o
for an in sys.argv[2].split(','):
    T=track(an); print(g,an,len(T)); ks=list(G.sdf)
    for f in range(0,len(T)):
        s=f'{f/30:.2f}'
        for i in (1,0):
            s+=' | '+'LR'[1-i]
            for k in ks:
                a=T[f][0][k]; b=T[max(0,f-1)][0][k]; e=T[min(len(T)-1,f+1)][0][k]
                if a is None or b is None or e is None: s+=f' {k}:---------'; continue
                v=np.linalg.norm(e[i][1]-b[i][1])*15*100; s+=f' {k}:{a[i][0]*100:4.1f}см {v:4.0f}'
        m=T[f][2]; mb=np.linalg.inv(m['body']); s+=' || '+' '.join(f"{k} {np.linalg.norm((mb@m[k])[:3,3]+(mb@m[k])[:3,:3]@[0,.1,-.05]-[0,.1,-.05])*100:.1f}" for k in ks if k!='body'); print(s)
