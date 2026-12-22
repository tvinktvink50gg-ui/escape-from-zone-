import sys;sys.path[:0]=['/home/claude/escape-from-zone-/dev/src/guns','/home/claude/escape-from-zone-/dev/src/guns/tools']
import pistol_anim as pa,handpose,animview as av,numpy as np,glob,os
ids=sys.argv[1].split(',') if len(sys.argv)>1 else sorted(os.path.basename(f)[:-15] for f in glob.glob('/tmp/zgw/assets/zone/animations/*.animation.json'))
f=1/np.tan(np.radians(35))
for g in ids:
    G=pa.Gun(__import__('os').environ.get('PACK', '/tmp/zgw'),g); A=G.anim['animations']; fk=handpose.FK(G.bones); eye=np.array(G.bones['idle_view']['pivot'],float); r={}
    for a in A:
        if a.startswith('static') or a.endswith('xmag') or not isinstance(A[a].get('bones'),dict) or not a.startswith(('reload','bolt','inspect','draw')): continue
        for t in np.arange(0,A[a].get('animation_length',0),1/30):
            p=av.pose_at(A[a],A['static_idle'],t)
            for s in ('left','right'):
                h,sh,_=fk.arm(s,p); q=sh+(h-sh)*np.linspace(0,1.05,25)[:,None]-eye; q=q[q[:,2]<-.7]
                if not len(q): continue
                d=-q[:,2]; x=q[:,0]/d*f; y=(q[:,1]+1.9)/d*f; w=2/d*f
                b=(y>-.05)&(np.abs(x)<1.1)&(w>.45)
                if b.any(): r.setdefault((a,s),[]).append((round(float(t),2),round(float((y*b).max()),2)))
    if r: print(g,{k:(v[0][0],v[-1][0],max(z[1] for z in v)) for k,v in r.items()})
