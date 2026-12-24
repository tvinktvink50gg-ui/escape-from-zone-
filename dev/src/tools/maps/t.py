import sys,os; X0={'quarry':6144,'zona':9216,'lager':11264}[os.environ.get('KARTA','quarry')]
# x y z yaw pitch name wait
for l in open(sys.argv[1]):
    a=l.split()
    if len(a)<6: continue
    x,y,z,yw,p,n=a[:6]; w=a[6] if len(a)>6 else '90'
    print(f'cmd execute in minecraft:overworld run tp @s {X0+float(x)} {y} {z} {yw} {p}\nwait {w}\nshot {n}')
