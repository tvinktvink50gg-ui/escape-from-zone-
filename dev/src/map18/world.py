import random
from nbt import L,save
OPP={'north':'south','south':'north','east':'west','west':'east'}
class W:
    def __init__(s,seed=1): s.b={}; s.r=random.Random(seed)
    def set(s,x,y,z,name,**p):
        if ':' not in name: name='minecraft:'+name
        s.b[(x,y,z)]=(name,tuple(sorted((k,str(v).lower()) for k,v in p.items())))
    def get(s,x,y,z): return s.b.get((x,y,z),(None,))[0]
    def box(s,x0,y0,z0,x1,y1,z1,name,**p):
        for x in range(x0,x1+1):
            for y in range(y0,y1+1):
                for z in range(z0,z1+1): s.set(x,y,z,name,**p)
    def clear(s,x0,y0,z0,x1,y1,z1): s.box(x0,y0,z0,x1,y1,z1,'air')
    def ch(s,p): return s.r.random()<p
    def pick(s,*a): return s.r.choice(a)
    def save(s,path):
        xs=[k[0] for k in s.b]; ys=[k[1] for k in s.b]; zs=[k[2] for k in s.b]
        mx,my,mz=min(xs),min(ys),min(zs)
        pal={};blocks=[]
        for (x,y,z),st in sorted(s.b.items(),key=lambda i:(i[0][1],i[0][2],i[0][0])):
            if st not in pal: pal[st]=len(pal)
            blocks.append({'pos':L(3,[x-mx,y-my,z-mz]),'state':pal[st]})
        palette=[]
        for (n,p),i in sorted(pal.items(),key=lambda i:i[1]):
            e={'Name':n}
            if p: e['Properties']={k:v for k,v in p}
            palette.append(e)
        size=[max(xs)-mx+1,max(ys)-my+1,max(zs)-mz+1]
        save(path,{'DataVersion':3465,'size':L(3,size),'palette':L(10,palette),'blocks':L(10,blocks),'entities':L(10,[])})
        return size
