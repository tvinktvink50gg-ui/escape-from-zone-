"""Пальцы по кадрам: python3 gripanim.py <распакованный Zone-Guns> [ид …] — берёт /tmp/grips/<ид>.pkl, пишет /tmp/grips/<ид>.anim; без ид и с --pack — собрать grips.bin"""
import sys, pickle; from grips import *
from scipy.spatial.transform import Slerp
FPS=20
def keys(v):
    if isinstance(v,(list,int,float)): return [0.],[v if isinstance(v,list) else [v]*3]
    t=sorted(v,key=float); g=lambda x:x if isinstance(x,list) else x.get('post',x.get('pre')) if isinstance(x,dict) else [x]*3; g2=lambda x:g(x) if isinstance(g(x),list) else g(x)['vector']; return [float(k) for k in t],[g2(v[k]) for k in t]
class Track:
    """кость анимации → матрица (поворот кватернионами, как в TACZ)"""
    def __init__(s,tr):
        s.p=s.r=s.s=None
        if 'position' in tr: t,v=keys(tr['position']); s.p=(t,np.array(v,float))
        if 'scale' in tr: t,v=keys(tr['scale']); s.s=(t,np.array(v,float))
        if 'rotation' in tr: t,v=keys(tr['rotation']); s.r=(t,Rt.from_matrix(np.array([hp._R(*np.radians(a)) for a in v]))); s.sl=Slerp(t,s.r[1]) if len(t)>1 else None
    def at(s,t):
        f=lambda q,d:d if q is None else np.array([np.interp(t,q[0],q[1][:,k]) for k in range(3)]); R_=np.eye(3) if s.r is None else (s.r[1][0] if s.sl is None else s.sl(np.clip(t,s.r[0][0],s.r[0][-1]))).as_matrix(); return f(s.p,np.zeros(3)),R_,f(s.s,np.ones(3))
class FKR(hp.FK):
    def part(s,n,pose):
        b=s.b[n]; p=np.array(b['pivot'],float)
        if b.get('parent'): pp=np.array(s.b[b['parent']]['pivot'],float); pos=np.array([p[0]-pp[0],pp[1]-p[1],p[2]-pp[2]])
        else: pos=np.array([p[0],24-p[1],p[2]])
        M=np.eye(4); M[:3,3]=pos
        if n in pose: o,R_,S=pose[n]; M[:3,3]+=[o[0],-o[1],o[2]]; M[:3,:3]=R_@np.diag(S)
        return M
def run(G,out):
    G.fk=FKR(G.b); idle={b:Track(t) for b,t in G.idle.items()}; pose0={b:t.at(0) for b,t in idle.items()}; res={}; same={}; SD=('right','left'); q0={s:np.array(out[s][1]) for s in SD}; sh=np.asarray(out.get('shift',np.zeros(3))); gen={'right':out['right'],'left':(np.block([[out['left'][0][:3,:3],(out['left'][0][:3,3]-sh)[:,None]],[np.zeros((1,3)),1]]),)}
    ref={s:{k:np.linalg.inv(place(G,out,pose0,s) if s=='right' else mir(place(G,out,pose0,s)))@G.rel(k,pose0) for k in G.sdf} for s in SD}
    for nm,a in G.an.items():
        if nm.startswith('static') or not a.get('bones') or not any(b in a['bones'] for b in ('lefthand','righthand','mag_and_lefthand','gun_and_righthand')): continue
        key=json.dumps(a['bones'],sort_keys=True)
        if key in same: res[nm]=res[same[key]]; continue
        same[key]=nm; tr={b:Track(t) for b,t in a['bones'].items()}; n=max(2,int(np.ceil(a.get('animation_length',0)*FPS))+1); Q=np.zeros((n,2,20)); P=np.zeros((n,2,2)); hold=np.zeros((n,2),bool)
        for f in range(n):
            pose={**pose0,**{b:t.at(f/FPS) for b,t in tr.items()}}
            for si,s in enumerate(('right','left')):
                H=place(G,out,pose,s); Hw=H if s=='right' else mir(H); mv=min(np.abs((np.linalg.inv(Hw)@G.rel(k,pose))-ref[s][k])[:3].max() for k in (['bolt'] if s=='left' and G.id in LZ else ['body']))
                if mv<.012: Q[f,si]=fpose(q0[s]); hold[f,si]=True; continue
                H=place(G,gen,pose,s); P[f,si,1]=1; F=Field(G,pose,s=='left'); pv=HP[PALM]; best=0; ds=[]
                for x in np.linspace(-.045,.035,17): T_=np.eye(4); T_[:3,3]=PN0*x; h=(H@T_); d=F((np.c_[pv,np.ones(len(pv))]@h.T)[:,:3]); ds.append(np.quantile(d,.04))
                ds=np.array(ds); xs=np.linspace(-.045,.035,17); ok=ds>-.0015                               # сдвиг вдоль ладони: не в детали, но прижато к ней
                if ok.any():
                    c=xs[ok]; i=np.argmin(np.abs(c)); x=c[i]
                    if ds[np.argmin(np.abs(xs))]>.003:                               # в воздухе: подтянуть, если деталь рядом
                        near=[u for u,d,o in zip(xs,ds,ok) if u>=0 and o and d<.004]; x=near[0] if near else 0.
                    best=x
                T_=np.eye(4); T_[:3,3]=PN0*best; q=np.zeros(10); q=close(F,H@T_,q,tol=.0028,steps=7,free=.28); Q[f,si]=fpose(q); P[f,si,0]=best
        for si in (0,1):                                                         # плавно по времени
            for A_ in (Q[:,si],P[:,si]):
                w=np.array([.12,.23,.3,.23,.12]); B=np.pad(A_,((2,2),(0,0)),'edge'); A_[:]=sum(w[k]*B[k:len(A_)+k] for k in range(5))
        res[nm]=(Q,P)
    return res
def pack(out):
    fs=sorted(glob.glob('/tmp/grips/*.anim')); f=open(out,'wb'); f.write(struct.pack('>ii',0x53544731,len(fs))); u=lambda s:struct.pack('>H',len(s))+s.encode()
    for p in fs:
        g=os.path.basename(p)[:-5]; o,a=pickle.load(open(p,'rb')); f.write(u(g))
        for s in ('right','left'): f.write(o[s][0][:3].astype('>f4').tobytes()); f.write(fpose(o[s][1]).astype('>f4').tobytes()); f.write(np.asarray(o.get('shift',np.zeros(3)) if s=='left' else np.zeros(3)).astype('>f4').tobytes())
        f.write(struct.pack('>i',len(a)))
        for nm,(Q,P) in a.items():
            f.write(u(nm)+struct.pack('>fi',FPS,len(Q))); b=np.concatenate([np.clip(np.round(Q/2.2*127),-127,127),np.clip(np.round(P*[127/.06,127]),-127,127)],2).astype(np.int8); f.write(b.tobytes())
    f.close(); print(len(fs),'пушек',os.path.getsize(out)>>10,'КБ')
if __name__=='__main__':
    a=[x for x in sys.argv[1:] if x[0]!='-']; ids=a[1:] or [os.path.basename(p)[:-4] for p in sorted(glob.glob('/tmp/grips/*.pkl'))]
    if '--pack' in sys.argv: pack(R+'arms/pkg/assets/stalarms/grips.bin'); sys.exit()
    import time
    for g in ids: t=time.time(); G=Gun(a[0],g); o=pickle.load(open(f'/tmp/grips/{g}.pkl','rb')); r=run(G,o); pickle.dump((o,r),open(f'/tmp/grips/{g}.anim','wb')); print(g,len(r),'анимаций',sum(len(q) for q,_ in r.values()),'кадров',round(time.time()-t,1),'с',flush=True)
