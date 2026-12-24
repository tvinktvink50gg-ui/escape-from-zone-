"""Игра рук → игра: python3 export.py <выходной пак|-> [ид …]
hands.bin (stalarms): кисть относительно конца руки TACZ и пальцы, покой и каждая анимация; пак: дорожки root и bolt (показ пушки, плавный затвор) в копии PACK."""
from perform import *; import shutil
q16=lambda v,k:np.clip(np.round(np.asarray(v)*k),-32767,32767).astype('>i2').tobytes()
def key(M,q): r=Rt.from_matrix(ortho(M)[:3,:3]).as_quat(); return q16(M[:3,3],20000)+q16(r,32767)+np.clip(np.round(np.asarray(q)/2.2*127),-127,127).astype(np.int8).tobytes()
u=lambda s:struct.pack('>H',len(s.encode()))+s.encode()
if __name__=='__main__':
    out=sys.argv[1]; ids=sys.argv[2:] or sorted(os.path.basename(p)[:-5] for p in __import__('glob').glob('/tmp/perf/*.play')); gr=Grips(); arm=Arm('telnik'); B=b''; stat=[]
    if out!='-' and not os.path.exists(out): shutil.copytree(PACK,out)
    for g in ids:
        s=Perf(g,grips=gr,arm=arm); _,R,show,wrp,U=pickle.load(open(f'/tmp/perf/{g}.play','rb')); s.show,s.wrp=show,wrp; G=s.G; [s.raw(a,0) for a in U]
        def anchors(pose): return [G.anchor('right',pose),MIR@G.anchor('left',pose)@MIR]
        A0=anchors(s.pose); H0=[s.Mb@s.RR[0],MIR@s.Mb@MIR@s.RR[1]]; X0=[np.linalg.inv(a)@h for a,h in zip(A0,H0)]; b=u(g)+key(X0[0],s.RQ[0])+key(X0[1],s.RQ[1]); n=0; bb=b''; fr=0
        for an,names in U.items():
            H,Q,W=R[an]; L=G.an[an]['animation_length']; K_=[]; mv=0
            for f in range(len(H)):
                A=anchors(G.pose(an,min(L,f/FPS))); X=[np.linalg.inv(a)@ortho(H[f,i]) for i,a in enumerate(A)]; mv=max(mv,*(np.abs(X[i]-X0[i])[:3].max()+np.abs(Q[f,i]-s.RQ[i]).max()*.05 for i in (0,1))); K_.append(key(X[0],Q[f,0])+key(X[1],Q[f,1]))
            if mv<.0015: continue
            bb+=struct.pack('>i',len(names))+b''.join(map(u,names))+struct.pack('>fi',FPS,len(H))+b''.join(K_); n+=1; fr+=len(H)
        B+=b+struct.pack('>i',n)+bb; stat.append((g,n,fr))
        if out!='-':
            p=f'{out}/assets/zone/animations/{g}.animation.json'; J=json.load(open(p)); c=0
            for an,names in U.items():
                if an not in show and an not in wrp: continue
                L=G.an[an]['animation_length']; T=list(np.arange(0,L,1/FPS))+[L]; new={}
                for bone in (['root'] if an in show else [])+(['bolt'] if an in wrp else []):
                    P=[G.pose(an,t)[bone] for t in T]; ps={}; rs={}; e0=None
                    for t,(o,r,sc) in zip(T,P):
                        e=Rt.from_matrix(r).as_euler('xyz',degrees=True); e=e if e0 is None else e0+((e-e0+180)%360-180); e0=e; k=f'{t:.4f}'; ps[k]=[round(float(v),4) for v in o]; rs[k]=[round(float(v),3) for v in e]
                    new[bone]={'position':ps,'rotation':rs}; sc=G.an[an]['bones'].get(bone,{}).get('scale'); new[bone].update({'scale':sc} if sc is not None else {})
                for nm in names: J['animations'][nm]['bones'].update(new); c+=1
            json.dump(J,open(p,'w'),separators=(',',':')); 
        print(g,n,'анимаций',fr,'кадров',flush=True)
    open(D+'/arms/pkg/assets/stalarms/hands.bin','wb').write(struct.pack('>ii',0x53544732,len(ids))+B); print(len(ids),'пушек',len(B)>>10,'КБ')
