import sys,os,json,zipfile,shutil; GD='/home/claude/tvinktvink50gg-ui/escape-from-zone-/dev/src/guns'; sys.path[:0]=[GD,'/home/claude/work/kit/gauss62']
import numpy as np,cv2
s=open(GD+'/zone_guns.py',encoding='utf-8').read(); s=s[:s.index('\nGUNS = {')]; ns={'__file__':GD+'/zone_guns.py','__name__':'zg'}; exec(compile(s,'zg','exec'),ns)
import gunkit,gltf_gun,gauss62_gun
VER='0.09'
def mesh(name,chunks):
    """только лицевые стороны: tacz-mesh-loader рисует без отсечения, изнаночные копии мигали и удваивали вес"""
    m=gltf_gun.poly_mesh(chunks); Q=m['polys'][:len(m['polys'])//2]
    for k,key in enumerate(('positions','normals','uvs')):
        use=sorted({v[k] for q in Q for v in q}); r={o:n for n,o in enumerate(use)}; m[key]=[m[key][o] for o in use]
        Q=[[[r[x] if t==k else x for t,x in enumerate(v)] for v in q] for q in Q]
    m['polys']=Q; return m
G=gauss62_gun.make(ns); geo=G.geo(); mb=set()
for b in geo['minecraft:geometry'][0]['bones']:
    if b['name'] in G.ext: b.pop('cubes',None); b['poly_mesh']=mesh(b['name'],G.ext[b['name']]); mb.add(b['name'])
    for c in b.get('cubes',[]): c.pop('_prim',None)
assert mb==set(G.ext),set(G.ext)-mb
D='/home/claude/zg/new'; os.makedirs(D,exist_ok=True); J=lambda o:json.dumps(o,ensure_ascii=False,separators=(',',':')).encode()
def png(i): return cv2.imencode('.png',i)[1].tobytes()
A='assets/zone/'; new={A+'geo_models/gun/gauss_geo.json':J(geo),A+'animations/gauss.animation.json':J({'format_version':'1.8.0','animations':G.anims}),A+'textures/gun/uv/gauss.png':png(G.ext_tex),
  A+'textures/gun/slot/gauss.png':png(gunkit.slot_icon(G)),A+'textures/gun/hud/gauss.png':png(gunkit.render(G,2.9,128,64,True))}
gd='data/zone/data/guns/gauss_data.json'
src='/mnt/user-data/uploads/tacz/Zone-Guns.zip'
with zipfile.ZipFile(src) as a: q=json.loads(a.read(gd)); q['bullet']['tracer_count_interval']=-1; new[gd]=json.dumps(q,ensure_ascii=False,indent=1).encode()
os.makedirs('/mnt/user-data/outputs',exist_ok=True); dst='/mnt/user-data/outputs/Zone-Guns.zip'
with zipfile.ZipFile(src) as a, zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as b:
    names=set(a.namelist()); assert set(new)<=names
    b.writestr('assets/zone/test_version.txt',VER)
    for i in a.infolist():
        if i.filename=='assets/zone/test_version.txt': continue
        b.writestr(i,new.get(i.filename,a.read(i)) ,compress_type=i.compress_type)
with zipfile.ZipFile(src) as a, zipfile.ZipFile(dst) as b:
    assert b.testzip() is None; A1={i.filename:i.CRC for i in a.infolist()}; B1={i.filename:i.CRC for i in b.infolist()}; print('изменено:',[k for k in A1 if A1[k]!=B1.get(k)],'файлов',len(A1),len(B1))
    og=json.loads(a.read('assets/zone/geo_models/gun/gauss_geo.json')); oa=json.loads(a.read('assets/zone/animations/gauss.animation.json'))['animations']; ob={x['name'] for x in og['minecraft:geometry'][0]['bones']}; nb={x['name']:x for x in geo['minecraft:geometry'][0]['bones']}
    print('пропали кости',ob-set(nb)); print('анимации было/стало',set(oa)^set(G.anims)); print('нет костей для анимаций',{k for an in G.anims.values() for k in an['bones'] if k not in nb})
    print('полигонов было',sum(len(x.get('poly_mesh',{}).get('polys',[])) for x in og['minecraft:geometry'][0]['bones']),'стало',sum(len(x.get('poly_mesh',{}).get('polys',[])) for x in nb.values()))
    for an in ('static_idle','draw','inspect'):
        for q in ('righthand','lefthand'): print(an,q,str(oa[an]['bones'].get(q))[:150],'|',str(G.anims[an]['bones'].get(q))[:150])
print({k:len(v)//1024 for k,v in new.items()},os.path.getsize(dst)); import pickle; pickle.dump((G.ext,G.ext_tex,G.hand if hasattr(G,'hand') else None),open('/home/claude/work/G.pkl','wb'))
