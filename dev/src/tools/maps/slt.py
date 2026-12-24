import sys; sys.path.insert(0,'/home/claude/gz/dev/src/quarry'); from walk import *
x0,z0,x1,z1,*ys=map(int,sys.argv[1:]); S=reach((lambda p: (p[0],int(hi[p[1],p[0]])+1,p[1]))((json.load(open(WD+'/points.json')) if os.path.exists(WD+'/points.json') else dict(start=[256,440]))['start'])); leg={}
for y in ys:
    print('y',y)
    for z in range(z0,z1+1):
        r=''
        for x in range(x0,x1+1):
            n,p=st[A[y,z,x]]; k=n.split(':')[1]; c='.' if (x,y,z) in S else ' ' if n=='minecraft:air' else 'W' if k.startswith('wall') else 'w' if k.startswith('window') else 'p' if k.startswith('part') else 'D' if 'door' in k else '_' if 'slab' in k else 'c' if k=='ceiling' else '#' if n.startswith('staldecor') and k!='decor' else leg.setdefault(k if k!='decor' else 'decor','abdefghijklmnoqrstuvxyzABCEFGHIJKLMNOPQRSTUVXYZ'[len(leg)%47]); r+=c
        print(z,r)
print({v:k for k,v in leg.items()})
