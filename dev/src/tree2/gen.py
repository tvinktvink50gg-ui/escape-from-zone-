import math, random, os, json, sys
OUT=sys.argv[1]

def norm(v):
    l=math.sqrt(sum(c*c for c in v)) or 1; return [c/l for c in v]
def add(a,b): return [a[i]+b[i] for i in range(3)]
def sub(a,b): return [a[i]-b[i] for i in range(3)]
def mul(a,k): return [c*k for c in a]
def cross(a,b): return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]

class Mesh:
    def __init__(s): s.f=[]   # (mat, [(p,uv,n)]x3, isleaf)
    def tri(s,mat,a,b,c,leaf=False): s.f.append((mat,[a,b,c],leaf))

def tube(m, path, radii, sides=8, vscale=1.0):
    # path: list of points, radii per point
    rings=[]
    for i,p in enumerate(path):
        t = norm(sub(path[min(i+1,len(path)-1)], path[max(i-1,0)]))
        up=[0,1,0] if abs(t[1])<0.9 else [1,0,0]
        a=norm(cross(t,up)); b=cross(t,a)
        ring=[]
        for k in range(sides+1):
            ang=2*math.pi*k/sides
            d=add(mul(a,math.cos(ang)),mul(b,math.sin(ang)))
            ring.append((add(p,mul(d,radii[i])), d))
        rings.append(ring)
    L=0; vs=[0]
    for i in range(1,len(path)): L+=math.dist(path[i],path[i-1]); vs.append(L)
    for i in range(len(path)-1):
        if vs[i+1]-vs[i]<1e-6: continue
        dv=min(1.0,(vs[i+1]-vs[i])*vscale)
        v0=(vs[i]*vscale)%1.0
        if v0+dv>1.0: v0=1.0-dv
        for k in range(sides):
            def V(ii,kk): p,n=rings[ii][kk]; return (p,(kk/sides, v0+(dv if ii>i else 0.0)), n)
            a,b,c,d=V(i,k),V(i,k+1),V(i+1,k+1),V(i+1,k)
            m.tri('bark',a,b,c); m.tri('bark',a,c,d)

def quad(m,c,u,v,tile,flip,nrm):
    tx,ty=(tile%2)*0.5,(tile//2)*0.5
    us=[tx,tx+0.5] if not flip else [tx+0.5,tx]
    def P(su,sv): return add(c,add(mul(u,su),mul(v,sv)))
    # vt: OBJ-стиль (v вверх), flip_v в модели переворачивает
    A=(P(-1,-1),(us[0],1-(ty+0.5)),nrm); B=(P(1,-1),(us[1],1-(ty+0.5)),nrm)
    C=(P(1,1),(us[1],1-ty),nrm); D=(P(-1,1),(us[0],1-ty),nrm)
    m.tri('leaves',A,B,C,True); m.tri('leaves',A,C,D,True)
    m.tri('leaves',A,C,B,True); m.tri('leaves',A,D,C,True)   # обратная сторона

def curve(p0,d0,L,n,droop,rng,wob=0.15):
    pts=[p0]; p=p0; d=norm(d0)
    for i in range(1,n+1):
        t=i/n
        d=norm(add(d,[rng.uniform(-wob,wob),-droop*t*1.6/n*4,rng.uniform(-wob,wob)]))
        p=add(p,mul(d,L/n)); pts.append(p)
    return pts

def linden(seed, H, R, hb):
    rng=random.Random(seed); m=Mesh()
    base=[0.5,0,0.5]
    # ствол
    n=int(H*2); path=[]; rad=[]
    lean=[rng.uniform(-.25,.25),0,rng.uniform(-.25,.25)]
    r0=rng.uniform(0.30,0.38)
    for i in range(n+1):
        t=i/n; y=t*H*0.92
        off=mul(lean,t*t)
        w=[0.06*math.sin(y*1.3+seed),0,0.06*math.cos(y*1.1+seed)]
        path.append(add(add(base,[0,y,0]),add(off,w)))
        r=r0*(1-t)**0.75+0.04
        r*=1+0.7*math.exp(-y*4)   # корневой наплыв
        rad.append(r)
    tube(m,path,rad,10,0.5)
    def trunk_at(y):
        i=min(n,max(0,int(y/(H*0.92)*n))); return path[i],rad[i]
    leaves=[]
    ctr=add(base,[0,hb+(H-hb)*0.5,0])
    Ry0=(H-hb)*0.55+0.6
    def ell0(p): return math.sqrt(((p[0]-ctr[0])/R)**2+((p[1]-ctr[1])/Ry0)**2+((p[2]-ctr[2])/R)**2)
    def trim(ps,lim=0.9):
        out=[ps[0]]
        for q in ps[1:]:
            if ell0(q)>lim: break
            out.append(q)
        return out if len(out)>=2 else ps[:2]
    # сучья
    k=rng.randint(8,10); ga=rng.uniform(0,6.28)
    for j in range(k):
        f=j/(k-1)
        y=hb+(H*0.85-hb)*f+rng.uniform(-.3,.3)
        p0,tr=trunk_at(y)
        ga+=2.39996+rng.uniform(-.3,.3)
        elev=math.radians(rng.uniform(28,42)+f*25)
        d0=[math.cos(ga)*math.cos(elev), math.sin(elev), math.sin(ga)*math.cos(elev)]
        L=(R*1.05-0.2)*(1-0.55*f)+rng.uniform(-.4,.4)
        L=max(1.6,L)
        pts=curve(p0,d0,L,8,0.35*(1-f),rng)
        rads=[tr*0.55*(1-i/8)**0.9+0.025 for i in range(9)]
        pts=trim(pts); rads=rads[:len(pts)]
        while len(pts)<9: pts.append(pts[-1]); rads.append(rads[-1])
        tube(m,pts,rads,6,0.5)
        for _ in range(rng.randint(6,9)):
            leaves.append(add(pts[-1],[rng.gauss(0,0.8),rng.gauss(0,0.55)+0.3,rng.gauss(0,0.8)]))
        for i in range(3,9,1):
            if rng.random()<0.6: leaves.append(pts[i])
        # ветви второго порядка
        for b in range(rng.randint(3,5)):
            t=rng.uniform(0.3,0.9); i=int(t*8)
            q=pts[i]; dl=norm(sub(pts[min(8,i+1)],pts[i]))
            side=norm(cross(dl,[0,1,0])) if rng.random()<0.5 else mul(norm(cross(dl,[0,1,0])),-1)
            d1=norm(add(add(dl,mul(side,rng.uniform(0.6,1.1))),[0,rng.uniform(-0.1,0.5),0]))
            L2=rng.uniform(1.2,2.2)*(1-0.3*f)
            p2=curve(q,d1,L2,4,0.5,rng,0.25)
            p2=trim(p2,0.93)
            while len(p2)<5: p2.append(p2[-1])
            tube(m,p2,[rads[i]*0.6*(1-u/4)+0.02 for u in range(5)],5,0.5)
            for u in range(2,5): leaves.append(p2[u])
            for _ in range(rng.randint(5,8)):
                leaves.append(add(p2[-1],[rng.gauss(0,0.7),rng.gauss(0,0.5)+0.2,rng.gauss(0,0.7)]))
    # верхушка-лидер
    for u in range(3): leaves.append(add(path[-1],[rng.uniform(-.5,.5),u*0.4,rng.uniform(-.5,.5)]))
    # заполнение кроны по оболочке эллипсоида
    Ry=(H-hb)*0.55+0.6
    for _ in range(int(R*R*1.5)):
        th=rng.uniform(0,6.28); ph=math.acos(rng.uniform(-0.55,1)); rr=rng.uniform(0.55,1.0)
        p=add(ctr,[R*rr*math.sin(ph)*math.cos(th), Ry*rr*math.cos(ph), R*rr*math.sin(ph)*math.sin(th)])
        leaves.append(p)
    rng.shuffle(leaves); leaves=leaves[:int(len(leaves)*0.85)]
    Ry2=(H-hb)*0.55+0.6
    def ell(p): return math.sqrt(((p[0]-ctr[0])/R)**2+((p[1]-ctr[1])/Ry2)**2+((p[2]-ctr[2])/R)**2)
    # всё, что торчит за пределы кроны, — подтянуть внутрь или убрать
    kept=[]
    for c in leaves:
        e=ell(c)
        if e>1.15: continue
        if e>0.85: c=add(ctr,mul(sub(c,ctr),0.85/e))
        kept.append(c)
    leaves=kept
    for c in leaves:
        out=norm(add(sub(c,ctr),[0,1.2,0]))
        for q in range(4):
            s=rng.uniform(0.42,0.56)
            # случайная ориентация веточки, с наклоном наружу и чуть вниз (листья свисают)
            nrm=norm([rng.gauss(0,1)+out[0]*0.8,rng.gauss(0,1)+0.6,rng.gauss(0,1)+out[2]*0.8])
            up=norm(add([rng.gauss(0,0.5),-1.0,rng.gauss(0,0.5)],mul(out,-0.6)))  # вершина веточки смотрит вниз-наружу
            v=norm(sub(up,mul(nrm,sum(up[i]*nrm[i] for i in range(3)))))
            u=cross(nrm,v)
            cc=add(c,[rng.gauss(0,0.35),rng.gauss(0,0.3),rng.gauss(0,0.35)])
            if max(ell(add(cc,add(mul(u,s*a),mul(v,s*b)))) for a in (-1,1) for b in (-1,1))>1.0: continue
            quad(m,cc,mul(u,s),mul(v,-s),rng.randint(0,3),rng.random()<0.5,norm(add(out,mul(nrm,0.3))))
    return m, ctr, R, H

def enc(k): return min(1.0,(k+0.3)/255.0)

def write(name, m, ctr, R, H, texname):
    d=os.path.join(OUT,'models',name); os.makedirs(d,exist_ok=True)
    cells={}
    for mat,vs,leaf in m.f:
        cx=sum(v[0][0] for v in vs)/3; cy=sum(v[0][1] for v in vs)/3; cz=sum(v[0][2] for v in vs)/3
        key=(math.floor(cx),max(0,math.floor(cy)),math.floor(cz))

        cells.setdefault(key,[]).append((mat,vs,leaf))
    keys=sorted(cells, key=lambda k:(k!=(0,0,0),k[1],k[0],k[2]))
    off=[]; box=[]; col=[]
    for ci,k in enumerate(keys):
        off+=list(k)
        L=['mtllib tree.mtl']; V=[];T=[];N=[];C=[];F=[]; last=None
        bmin=[9e9]*3; bmax=[-9e9]*3; tmin=[9e9]*3; tmax=[-9e9]*3; has_trunk=False
        for mat,vs,leaf in cells[k]:
            idx=[]
            for p,uv,nn in vs:
                lp=[p[0]-k[0],p[1]-k[1],p[2]-k[2]]
                V.append('v %.4f %.4f %.4f'%tuple(lp)); T.append('vt %.5f %.5f'%uv); N.append('vn %.4f %.4f %.4f'%tuple(nn))
                y=p[1]; r=math.hypot(p[0]-ctr[0],p[2]-ctr[2])
                bend=min(1.0,max(0.0,(y-0.3)/24.0))**1.25
                fl=0.7+0.3*min(1.0,r/R) if leaf else 0.0
                bq=min(14,round(bend*14)); fq=min(5,round(fl*5))
                sh=1.0
                if leaf:
                    dd=math.sqrt(((p[0]-ctr[0])/R)**2+((p[1]-ctr[1])/(H*0.4))**2+((p[2]-ctr[2])/R)**2)
                    sh=max(0.68,min(1.0,0.6+0.5*dd+0.12*(p[1]-ctr[1])/(H*0.4)))
                    sh*=0.88+0.12*((hash((round(vs[0][0][0],2),round(vs[0][0][2],2)))%100)/100)
                C.append('vc %.3f %.3f %.3f %.5f'%(sh,sh,sh,enc(160+bq*6+fq)))
                idx.append(len(V))
                for a in range(3):
                    bmin[a]=min(bmin[a],lp[a]); bmax[a]=max(bmax[a],lp[a])
            F.append((mat,idx))
            if mat=='bark' and not leaf:
                pass
        # коллизия только у толстого ствола в нижних клетках
        tb=[p for mat,vs,leaf in cells[k] if mat=='bark' for p,uv,nn in vs]
        trunk=[p for p in tb if math.hypot(p[0]-0.5,p[2]-0.5)<0.7 and p[1]<H*0.8]
        out=L+V+T+N+C
        for mat,idx in F:
            if mat!=last: out.append('usemtl '+mat); last=mat
            out.append('f '+' '.join('%d/%d/%d/%d'%(i,i,i,i) for i in idx))
        open(os.path.join(d,'c%d.obj'%ci),'w').write('\n'.join(out)+'\n')
        json.dump({"loader":"forge:obj","model":"stalflora:models/block/tree/%s/c%d.obj"%(name,ci),"flip_v":True,"automatic_culling":False,
                   "shade_quads":True,"emissive_ambient":True,"render_type":"minecraft:cutout_mipped","ambientocclusion":False,
                   "textures":{"particle":"stalflora:block/%s_bark"%texname}},open(os.path.join(d,'c%d.json'%ci),'w'))
        cl=lambda a:max(0.0,min(16.0,round(a*16,2)))
        box.append([cl(bmin[0]),cl(bmin[1]),cl(bmin[2]),cl(bmax[0]),cl(bmax[1]),cl(bmax[2])])
        if trunk and k[0]==0 and k[2]==0:
            xs=[p[0]-k[0] for p in trunk]; zs=[p[2]-k[2] for p in trunk]
            col.append([cl(min(xs)),0.0,cl(min(zs)),cl(max(xs)),16.0,cl(max(zs))])
        else: col.append(None)
    open(os.path.join(d,'tree.mtl'),'w').write('newmtl bark\nmap_Kd stalflora:block/%s_bark\nnewmtl leaves\nmap_Kd stalflora:block/%s_leaves\n'%(texname,texname))
    # blockstate
    var={}
    for ci in range(len(keys)):
        for r in range(4):
            e={"model":"stalflora:block/tree/%s/c%d"%(name,ci)}
            if r: e["y"]=90*r
            var["cell=%d,rot=%d"%(ci,r)]=e
    os.makedirs(os.path.join(OUT,'blockstates'),exist_ok=True)
    json.dump({"variants":var},open(os.path.join(OUT,'blockstates','tree_%s.json'%name),'w'))
    tris=len(m.f); print(name,'cells',len(keys),'tris',tris)
    return {"off":off,"box":box,"col":col}

if __name__=='__main__':
    data={}
    for name,seed,H,R,hb in [('linden_1',1,13.0,4.6,5.5),('linden_2',2,11.5,4.0,4.8),('linden_3',3,14.5,5.0,6.5)]:
        m,ctr,R_,H_=linden(seed,H,R,hb)
        data[name]=write(name,m,ctr,R_,H_,'linden')
    json.dump(data,open(os.path.join(OUT,'newtrees.json'),'w'))
