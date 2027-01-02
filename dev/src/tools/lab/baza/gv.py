# gv.py <файл>: «карта x z yaw pitch имя ждать [y|+dy]» или «! команда» → команды лаборатории
import sys,pickle; sys.path.insert(0,'/home/claude/gz/dev/src/map18'); H={}; X0={'quarry':6144,'zona':9216,'lager':11264,'baza':12800}
for l in open(sys.argv[1]):
    a=l.split()
    if not a: continue
    if a[0]=='!': print(l[1:].strip()); continue
    K,x,z,yw,p,n,w=a[:7]; dy=a[7] if len(a)>7 else '+0'
    if K not in H: H[K]=pickle.load(open(f'/home/claude/w/{K}/S.pkl','rb'))[3]
    y=float(H[K][int(float(z)),int(float(x))])+1+float(dy) if dy[0] in '+-' else float(dy)
    print(f'cmd execute in minecraft:overworld run tp @s {X0[K]+float(x)} {y} {z} {yw} {p}\nwait {w}\nshot {n}')
