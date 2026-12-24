from lib import *
import lib
import json,re,os
O=os.path.dirname(os.path.abspath(__file__))+'/../res/stylemaps/'
def gm(s,floor):
    g=.72*norm(fft(s,2.5,1,40))+.28*norm(fft(s+1,1.2,8,256)); R=.70+.30*sm(.12,.62,g)          # 0.8 = нейтрально (см. Grade: *1.25)
    if not floor: R=R-.16*streak(s+2,1.6,90)*norm(fft(s+3,1.5,3,60))
    st=(streak(s+4,.55,120)*.8 if not floor else 0)+.5*sm(1.1,2.8,fft(s+5,2.8,1,60)); mo=.62*sm(1.1,2.7,fft(s+6,2.6,1,24)+.28*fft(s+7,1.0,16,200))
    c=cracks(4,s+8,1.0,11,.55); c2=cracks(7,s+9,.8,9,.15)*.6; A=1-.72*np.clip(np.maximum(c,c2)*1.4,0,1); pass
    x=np.stack([mo,st,np.clip(R,0,1),np.clip(A,0,1)],-1); cv2.imwrite(O+('grime_floor' if floor else 'grime_wall')+('_v%d'%lib.VAR if lib.VAR else '')+'.png',np.clip(x*255,0,255).astype(np.uint8))
os.makedirs(O,exist_ok=True); 
for lib.VAR in (0,1,2): gm(100,False)
lib.VAR=0; gm(400,True)
X=os.environ.get('DECO','/home/claude/deco/x')+'/'      # распакованные jar: sbm, zc (Zcraft), dd (Doomsday), mc (клиент); D={'sbm':X+'sbm/assets/sbm/','zcraft_decorations':X+'zc/assets/zcraft_decorations/','doomsday_decoration':X+'dd/assets/doomsday_decoration/'}
def cube(ns,m,d=0):
    if d>6 or not m: return None
    if m.replace('minecraft:','') in('block/cube','block/cube_all','block/cube_column','block/cube_bottom_top'): return {}
    n,p=(m.split(':')+[None])[:2] if ':' in m else ('minecraft',m)
    f=D.get(n,'')+'models/'+(p or '')+'.json'
    if not os.path.exists(f): return None
    j=json.load(open(f)); 
    if j.get('elements'): return None
    r=cube(n,j.get('parent'),d+1); 
    return None if r is None else {**r,**{k:v for k,v in (j.get('textures') or {}).items() if not k.startswith('#')}}
S={}
used=[l.strip() for l in open('/tmp/used.txt')]
extra=['doomsday_decoration:cement','doomsday_decoration:cement_2','doomsday_decoration:brickwall','doomsday_decoration:whitewall','doomsday_decoration:road','zcraft_decorations:brick']
for b in used+extra:
    n,i=b.split(':'); f=D.get(n,'')+f'blockstates/{i}.json'
    if not os.path.exists(f): continue
    for m in set(re.findall(r'"model": ?"([^"]+)"',open(f).read())):
        t=cube(n,m)
        if t:
            for k,v in t.items():
                if ':' in v and v.split(':')[0]==n and k!='particle': S[v]='floor' if k=='up' and v not in S else 'wall'
FL=('stupenka','rs7ah8xzi1','asfalt','pol_','plitka')
with open(O+'spans.txt','w') as f:
    f.write('# текстура  wall|floor  сила износа\n')
    for v,k in sorted(S.items()): f.write(f"{v} {'floor' if any(q in v for q in FL) else 'wall'} {'.8' if 'plitka' in v else '1'}{' many' if v.split('/')[-1] in ('belaya_shtukaturka','kirpich_1','zelyonaya_khruscha_1','seraya_panel_1','svetlo-seraya_panel_1') else ''}\n")
with open(O+'spans.txt','a') as f:
    for k,c in (('concrete','blue green brown orange light_blue cyan pink'),('terracotta','brown gray black light_gray yellow orange red')):
        for x in c.split(): f.write(f'minecraft:block/{x}_{k} wall 1\n')
    f.write('minecraft:block/terracotta wall 1\n')

R=[]
for mod in ('custom/okno2','custom/oknohomhome','custom/okno','custom/oknopodezd','custom/okno1'):
    pass
import glob
from PIL import Image
G={}; WANT=('textureokno_2','oknopodezd','textureokno','grid_1')
def load(m,d=0):
    n=m.split(':')[-1]; f=D['sbm']+'models/'+n+'.json'
    if d>5 or not os.path.exists(f): return {},[]
    j=json.load(open(f)); t,e=load(j['parent'],d+1) if j.get('parent','').startswith('sbm:') else ({},[]); return {**t,**(j.get('textures') or {})},j.get('elements') or e
for f in glob.glob(D['sbm']+'models/block/*.json'):
    t=open(f).read()
    if not any(w in t for w in WANT): continue
    tx,el=load('sbm:block/'+os.path.basename(f)[:-5])
    for e in el:
        for fc in e.get('faces',{}).values():
            v=tx.get(fc.get('texture','#').lstrip('#'),''); n=v.split(':')[-1]
            if n.split('/')[-1] in WANT: G.setdefault(n,set()).add(tuple(fc.get('uv',[0,0,16,16])))
with open(O+'glass.txt','w') as f:
    for n,S_ in sorted(G.items()):
        im=np.asarray(Image.open(D['sbm']+'textures/'+n+'.png').convert('RGBA')); h,w=im.shape[:2]; seen=set()
        for uv in S_:
            x0,x1=sorted((uv[0]*w/16,uv[2]*w/16)); y0,y1=sorted((uv[1]*h/16,uv[3]*h/16)); q=(round(x0),round(y0),round(x1),round(y1))
            if q in seen or q[2]-q[0]<6 or q[3]-q[1]<6: continue
            tr=(im[q[1]:q[3],q[0]:q[2],3]<128).mean()
            if .25<tr<.995: seen.add(q); f.write(f"sbm:{n} {q[0]} {q[1]} {q[2]} {q[3]}\n")
        print(n,im.shape,sorted(seen),len(S_))
