import sys;sys.path[:0]=['/home/claude/escape-from-zone-/dev/src/guns','/home/claude/escape-from-zone-/dev/src/guns/tools']
import pistol_anim as pa, handpose, animview as av, numpy as np
for g in sys.argv[1].split(','):
    G=pa.Gun(__import__('os').environ.get('PACK', '/tmp/zgw'),g); A=G.anim['animations']; fk=handpose.FK(G.bones); bad=[]
    for a in A:
        if a.startswith('static') or a.endswith('xmag') or not isinstance(A[a].get('bones'),dict): continue
        L=A[a].get('animation_length',0); ts=np.arange(0,L+1/120,1/60); last=None
        for t in ts:
            p=av.pose_at(A[a],A['static_idle'],min(t,L)); cur={}
            for s in ('left','right'): h,sh,pl=fk.arm(s,p); cur[s]=(h,(h-sh)/np.linalg.norm(h-sh))
            M=fk.world('mag_and_bullet',p); q=M@np.r_[0,0,0,1]; vis=abs(np.linalg.det(M[:3,:3]))>.3; cur['mag']=(np.array([q[0],24-q[1],q[2]]),np.array([1,0,0]))
            if last:
                for k,(h,d) in cur.items():
                    st=np.linalg.norm(h-last[k][0]); an=np.degrees(np.arccos(np.clip(d@last[k][1],-1,1)))
                    if (st>3.5 or an>16) and (k!='mag' or vis): bad.append((a,k,round(t,2),round(st,1),round(an),h.round(0).tolist()))
            last=cur
        if a.startswith(('reload_tac','reload_emp','bolt','inspect')):
            p=av.pose_at(A[a],A['static_idle'],L); q=A['static_idle']['bones']
            for s in ('lefthand','righthand'):
                e=np.abs((np.array(p[s]['position'])-q[s]['position'])).max() if s in p else 0
                if e>.05: bad.append((a,s,'конец',round(float(e),2)))
    print(g,len(bad),bad[:7])
