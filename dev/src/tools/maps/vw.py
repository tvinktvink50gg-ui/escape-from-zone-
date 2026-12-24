# виды: x z yaw pitch имя ожидание [y|+dy] → строки для t.py
import sys,os,pickle; sys.path.insert(0,'/home/claude/gz/dev/src/map18')
st,be,loot,hi=pickle.load(open('/home/claude/w/'+os.environ.get('KARTA','quarry')+'/S.pkl','rb'))
for l in open(sys.argv[1]):
    a=l.split()
    if len(a)<6: continue
    x,z,yw,p,n,w=a[:6]; dy=a[6] if len(a)>6 else '+0'; y=float(hi[int(float(z)),int(float(x))])+1+float(dy) if dy[0] in '+-' else float(dy); print(x,round(y,2),z,yw,p,n,w)
