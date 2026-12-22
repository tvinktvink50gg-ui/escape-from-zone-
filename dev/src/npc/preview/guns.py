"""Геометрия пушки TACZ (geo.json) → простой список четырёхугольников относительно рукоятки (thirdperson_hand), пиксели модели НПС."""
import json,re,sys,math
src,out=sys.argv[1:3]
j=json.loads(re.sub(r'//.*','',open(src,encoding='utf8').read()))['minecraft:geometry'][0]
B={b['name']:b for b in j['bones']}
h=B['thirdperson_hand']['pivot']; S=0.6
hide=('hand','lefthand','righthand','scope','muzzle_flash','sight','grip_','laser','stock_','mag_ext','bullet','shell','view','additional')
def chain(b):
    r=[]
    while b: r.append(b); b=B.get(b.get('parent'))
    return r
def rot(p,pv,r):
    x,y,z=[p[i]-pv[i] for i in range(3)]
    a=math.radians(r[0]); y,z=y*math.cos(a)-z*math.sin(a),y*math.sin(a)+z*math.cos(a)
    a=math.radians(r[1]); x,z=x*math.cos(a)+z*math.sin(a),-x*math.sin(a)+z*math.cos(a)
    a=math.radians(r[2]); x,y=x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)
    return [x+pv[0],y+pv[1],z+pv[2]]
F=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
n=0
with open(out,'w') as f:
    for b in j['bones']:
        ch=chain(b)
        if any(any(k in c['name'].lower() for k in hide) for c in ch): continue
        for c in b.get('cubes',[]):
            o,s=c['origin'],c['size']; i=c.get('inflate',0)
            P=[[o[0]-i+(s[0]+2*i)*(k&1),o[1]-i+(s[1]+2*i)*(k>>1&1),o[2]-i+(s[2]+2*i)*(k>>2&1)] for k in range(8)]
            if 'rotation' in c: P=[rot(p,c['pivot'],[-c['rotation'][0],-c['rotation'][1],c['rotation'][2]]) for p in P]
            for q in F:
                f.write(' '.join('%.3f'%v for k in q for v in ((P[k][0]-h[0])*S,-(P[k][1]-h[1])*S,(P[k][2]-h[2])*S))+'\n'); n+=1
print(out,n)
