import json,re,sys,math,os,struct
R='/tmp/mc/game/tacz/tacz_default_gun/assets/tacz'
hide=('lefthand','righthand','scope','muzzle_flash','sight','grip_','laser','stock_','mag_ext','bullet','shell','view','additional','_pos','mag_and_left','bipod_deployed')
def load(p): return json.loads(re.sub(r'^\s*//.*|(?<=[,{\[\s])//[^"\n]*$','',open(p,encoding='utf8').read(),flags=re.M))
def rot(p,pv,r):
    x,y,z=[p[i]-pv[i] for i in range(3)]
    a=math.radians(r[0]); y,z=y*math.cos(a)-z*math.sin(a),y*math.sin(a)+z*math.cos(a)
    a=math.radians(r[1]); x,z=x*math.cos(a)+z*math.sin(a),-x*math.sin(a)+z*math.cos(a)
    a=math.radians(r[2]); x,y=x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)
    return [x+pv[0],y+pv[1],z+pv[2]]
out=[]
for f in sorted(os.listdir(R+'/display/guns')):
    i=f[:-13]
    try:
        d=load(f'{R}/display/guns/{f}'); g=load(f'{R}/geo_models/{d["model"].split(":")[1]}.json')['minecraft:geometry'][0]
    except Exception as e: print(i,'ERR',e); continue
    S=d.get('transform',{}).get('scale',{}).get('thirdperson',[.6]*3)[0]
    B={b['name']:b for b in g['bones']}
    if 'thirdperson_hand' not in B: print(i,'нет руки'); continue
    h=B['thirdperson_hand']['pivot']; sl={}
    for b in g['bones']:
        c=b; ch=[]
        while c: ch.append(c['name'].lower()); c=B.get(c.get('parent'))
        if any(re.match(r'(left|right)hand(_pos)?$|mag_extended|extdmb|scope|muzzle_(?!default)|sight_folded|bullet|shell|round|laser|grip_(?!default)|oem_stock|stock_(?!default)|.*stock_adapter|attachment_adapter|handguard_tactical|kit_(?!default)|mount$|bipod_ext|muzzle_flash|additional|drum_mag|extend_magazine|mag_and_left|bolt_handle_left',n) for n in ch): continue
        for c in b.get('cubes',[]):
            o,s=c['origin'],c['size']; q=c.get('inflate',0)
            N=[max(1,int(abs(v)*S/.5)) for v in s]
            for a in range(N[0]+1):
              for e in range(N[1]+1):
                for w in range(N[2]+1):
                  if min(a,N[0]-a,e,N[1]-e,w,N[2]-w)>0: continue
                  p=[o[0]-q+(s[0]+2*q)*a/N[0],o[1]-q+(s[1]+2*q)*e/N[1],o[2]-q+(s[2]+2*q)*w/N[2]]
                  if 'rotation' in c: p=rot(p,c['pivot'],[-c['rotation'][0],-c['rotation'][1],c['rotation'][2]])
                  x,y,z=(p[0]-h[0])*S,-(p[1]-h[1])*S,(p[2]-h[2])*S; k=round(z)
                  t=sl.setdefault(k,[9e9,-9e9,9e9,-9e9]); t[0]=min(t[0],x);t[1]=max(t[1],x);t[2]=min(t[2],y);t[3]=max(t[3],y)
    if not sl: print(i,"пусто",[ (b["name"],b.get("parent"),len(b.get("cubes",[]))) for b in g["bones"] if b.get("cubes")][:4]); continue
    zs=sorted(sl); out.append((i,sl)); print(f'{i:16s} S={S} дуло {zs[0]:4d} приклад {zs[-1]:3d} верх {min(v[2] for v in sl.values()):.1f} низ {max(v[3] for v in sl.values()):.1f} шир {min(v[0] for v in sl.values()):.1f}…{max(v[1] for v in sl.values()):.1f}')
with open('/tmp/clip/shapes.txt','w') as f:
    for i,sl in out:
        f.write(i+' '+str(min(sl))+' '+str(max(sl)-min(sl)+1)); last=None
        for k in range(min(sl),max(sl)+1):
            last=sl.get(k,last); f.write(' '+','.join('%.1f'%v for v in last))
        f.write('\n')
