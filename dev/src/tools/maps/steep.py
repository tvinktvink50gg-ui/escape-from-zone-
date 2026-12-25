import pickle,sys,os
k=os.environ.get('KARTA','quarry'); sys.path[:0]=['/home/claude/gz/dev/src/map18']
st,be,loot,hi=pickle.load(open(f'/home/claude/w/{k}/S.pkl','rb')); W={'quarry':(6144,0),'zona':(9216,0),'lager':(11264,0)}[k]; L=[]
for e in be.values():
    for (x,y,z),v in e.items():
        if v.get('b') and 'c' not in v: b=int(v['b']); r=(b>>8)&255; r=r-256 if r>127 else r; L.append((abs(r)/64,v['i'],x,y,z,int(getattr(v['a'],'v',v['a']))*5))
L.sort(reverse=True)
import collections
for i in ('picket','picket_bad','fence_po2','guard_rail'): l=[e for e in L if e[1]==i]; print(i,len(l),[(round(e[0],2),*e[2:]) for e in l[::max(1,len(l)//14)][:9]])
