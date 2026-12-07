import re, pickle, os
L='/mnt/user-data/uploads/libraries/'
PG=L+'net/minecraft/client/1.20.1-20230612.114412/client-1.20.1-20230612.114412-mappings.txt'
TS=L+'de/oceanlabs/mcp/mcp_config/1.20.1-20230612.114412/mcp_config-1.20.1-20230612.114412-mappings.txt'
def load():
    pk='/root/w/tools/maps.pkl'
    if os.path.exists(pk): return pickle.load(open(pk,'rb'))
    # obf->srg
    o2s={}; cur=None
    for line in open(TS):
        if line.startswith('tsrg2'): continue
        if not line.startswith('\t'):
            p=line.split(); cur={'m':{},'f':{}}; o2s[p[0]]=cur
        elif not line.startswith('\t\t'):
            p=line.strip().split()
            if len(p)>=3 and p[1].startswith('('): cur['m'][(p[0],p[1])]=p[2]
            elif len(p)>=2: cur['f'][p[0]]=p[1]
    # mojang
    cls={}; c=None
    for line in open(PG,encoding='utf-8'):
        if line.startswith('#'): continue
        if not line.startswith(' '):
            m=re.match(r'(\S+) -> (\S+):',line); c={'obf':m.group(2),'m':[],'f':[]}; cls[m.group(1)]=c
        else:
            s=line.strip()
            m=re.match(r'(?:\d+:\d+:)?(\S+) (\S+)\((.*)\)(?::\d+:\d+)? -> (\S+)',s)
            if m: c['m'].append((m.group(2),m.group(3),m.group(1),m.group(4))); continue
            m=re.match(r'(\S+) (\S+) -> (\S+)',s)
            if m: c['f'].append((m.group(2),m.group(3)))
    out=(o2s,cls); pickle.dump(out,open(pk,'wb')); return out
o2s,cls=load()
def find(cname,name):
    """cname simple or full mojang name; returns list of (sig,srg)"""
    res=[]
    for full,c in cls.items():
        if full==cname or full.endswith('.'+cname) or full.endswith('$'+cname):
            os_=o2s.get(c['obf'].replace('.','/'),{'m':{},'f':{}})
            for n,args,ret,ob in c['m']:
                if n==name:
                    srg=[v for (k,d),v in os_['m'].items() if k==ob]
                    res.append((full,f'{ret} {n}({args})',srg))
            for n,ob in c['f']:
                if n==name: res.append((full,'field '+n,[os_['f'].get(ob)]))
    return res
if __name__=='__main__':
    import sys
    for a in sys.argv[1:]:
        c,n=a.rsplit('.',1)
        for r in find(c,n): print(r)
