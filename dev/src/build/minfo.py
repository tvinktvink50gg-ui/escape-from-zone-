import json,sys,os
os.chdir(os.path.expanduser('~/w/build/x/assets'))
def load(ref):
    ns,p=ref.split(':') if ':' in ref else ('minecraft',p)
    f=f'{ns}/models/{p}.json'
    return json.load(open(f)) if os.path.exists(f) else None
def bounds(ref,depth=0):
    md=load(ref)
    if not md: return None
    el=md.get('elements')
    if el:
        lo=[min(e['from'][i] for e in el) for i in range(3)]; hi=[max(e['to'][i] for e in el) for i in range(3)]
        return [round(v,1) for v in lo+hi],len(el)
    if md.get('loader')=='forge:obj' or 'model' in md: return ('obj',md.get('model'))
    p=md.get('parent')
    if p and depth<5: return bounds(p if ':' in p else 'minecraft:'+p,depth+1)
    return None
for b in sys.argv[1:]:
    ns,n=b.split(':')
    try: d=json.load(open(f'{ns}/blockstates/{n}.json'))
    except Exception as e: print(b,'NO'); continue
    if 'variants' in d:
        k=list(d['variants'].keys()); v=d['variants'][k[0]]; v=v[0] if isinstance(v,list) else v
        print(b,'|',k[:4],len(k),'|',bounds(v['model']))
    else: print(b,'multipart')
