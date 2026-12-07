import re
from maps import o2s, cls
prim={'int':'I','long':'J','float':'F','double':'D','boolean':'Z','byte':'B','char':'C','short':'S','void':'V'}
m2o={k:v['obf'] for k,v in cls.items()}
def d(t):
    a=0
    while t.endswith('[]'): t=t[:-2]; a+=1
    s=prim.get(t) or 'L'+m2o.get(t,t).replace('.','/')+';'
    return '['*a+s
out={}; conf=0
for full,c in cls.items():
    os_=o2s.get(c['obf'].replace('.','/'))
    if not os_: continue
    for n,args,ret,ob in c['m']:
        if n in('<init>','<clinit>'): continue
        desc='('+''.join(d(x) for x in args.split(',') if x)+')'+d(ret)
        s=os_['m'].get((ob,desc))
        if s and (s.startswith('m_')):
            if s in out and out[s]!=n: conf+=1
            out[s]=n
    for n,ob in c['f']:
        s=os_['f'].get(ob)
        if s and s.startswith('f_'): out[s]=n
open('srg2moj.txt','w').write(''.join(f'{k} {v}\n' for k,v in out.items()))
print(len(out),'conflicts',conf, out.get('m_8055_'), out.get('m_6924_'), out.get('f_50069_'))
