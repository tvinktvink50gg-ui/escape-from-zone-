import os,sys,math,re
root=sys.argv[1]; offf=sys.argv[2]
OFF={}
for l in open(offf):
    n,v=l.strip().split(':'); a=[int(x) for x in v.strip(',').split(',')]
    OFF[n]=[a[i:i+3] for i in range(0,len(a),3)]
def enc(k): return min(1.0,(k+0.3)/255.0)
TREES=['birch_1','birch_2','birch_3','pine_1','pine_2','spruce_1','spruce_2','dead_1','dead_2','dead_3','bush_1','bush_2','bush_3']
for t in TREES:
    d=os.path.join(root,t); cells={}
    for f in os.listdir(d):
        m=re.match(r'c(\d+)\.obj$',f)
        if m: cells[int(m.group(1))]=open(os.path.join(d,f)).read().split('\n')
    # global pass
    pts=[]
    for ci,lines in cells.items():
        o=OFF[t][ci]; vs=[]; mat=None; vm={}
        for l in lines:
            if l.startswith('v '): vs.append([float(x) for x in l.split()[1:4]])
            elif l.startswith('usemtl'): mat=l.split()[1]
            elif l.startswith('f '):
                for p in l.split()[1:]: vm[int(p.split('/')[0])-1]=mat
        for i,v in enumerate(vs): pts.append((v[0]+o[0],v[1]+o[1],v[2]+o[2],vm.get(i)))
    base=[p for p in pts if p[3]=='bark' and p[1]<1.0] or pts
    ax=sum(p[0] for p in base)/len(base); az=sum(p[2] for p in base)/len(base)
    H=max(p[1] for p in pts)
    leaves=[p for p in pts if p[3]=='leaves']
    R=max([math.hypot(p[0]-ax,p[2]-az) for p in leaves] or [1.0]); R=max(R,0.5)
    print(t,'H=%.1f R=%.1f axis=(%.2f,%.2f) cells=%d leaves=%d'%(H,R,ax,az,len(cells),len(leaves)))
    for ci,lines in cells.items():
        o=OFF[t][ci]; vs=[]; mat=None; vm={}
        for l in lines:
            if l.startswith('v '): vs.append([float(x) for x in l.split()[1:4]])
            elif l.startswith('usemtl'): mat=l.split()[1]
            elif l.startswith('f '):
                for p in l.split()[1:]: vm[int(p.split('/')[0])-1]=mat
        vc=[]
        for i,v in enumerate(vs):
            y=v[1]+o[1]; r=math.hypot(v[0]+o[0]-ax,v[2]+o[2]-az)
            bend=min(1.0,max(0.0,(y-0.3)/24.0))**1.25
            fl=0.0
            if vm.get(i)=='leaves': fl=0.35+0.65*min(1.0,r/R)
            bq=min(14,round(bend*14)); fq=min(5,round(fl*5))
            vc.append('vc 1.0 1.0 1.0 %.5f'%enc(160+bq*6+fq))
        out=[]; done=False
        for l in lines:
            if l.startswith('vc '): continue
            if l.startswith('f '):
                if not done: out+=vc; done=True
                ps=[]
                for p in l.split()[1:]:
                    q=p.split('/')[:3]; ps.append('/'.join(q+[q[0]]))
                l='f '+' '.join(ps)
            out.append(l)
        if not done: out+=vc
        open(os.path.join(d,'c%d.obj'%ci),'w').write('\n'.join(out))
