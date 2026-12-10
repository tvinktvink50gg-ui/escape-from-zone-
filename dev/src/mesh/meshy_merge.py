import json,struct,numpy as np,sys
src,dst=sys.argv[1],sys.argv[2]
d=open(src,'rb').read()
l=struct.unpack('<I',d[12:16])[0];j=json.loads(d[20:20+l]);bo=20+l
bl=struct.unpack('<I',d[bo:bo+4])[0];B=d[bo+8:bo+8+bl]
def acc(i):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']]
    n={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']];dt={5126:np.float32,5125:np.uint32,5123:np.uint16}[a['componentType']]
    o=v.get('byteOffset',0)+a.get('byteOffset',0)
    return np.frombuffer(B,dt,a['count']*n,o).reshape(-1,n) if n>1 else np.frombuffer(B,dt,a['count'],o)
PIV=[(0,0,0),(0,0,0),(-5,2,0),(5,2,0),(-1.9,12,0),(1.9,12,0)]
P=[];N=[];U=[];I=[];base=0
for k,m in enumerate(j['meshes']):
    pr=m['primitives'][0];a=pr['attributes']
    p=acc(a['POSITION']).astype(np.float64).copy();n=acc(a['NORMAL']).astype(np.float64).copy();u=acc(a['TEXCOORD_0']).copy()
    px,py,pz=PIV[k]
    w=np.stack([p[:,0]+px/16, 1.5-(p[:,1]+py/16), -(p[:,2]+pz/16)],1)
    nn=np.stack([n[:,0],-n[:,1],-n[:,2]],1)
    P.append(w);N.append(nn);U.append(u);I.append(acc(pr['indices']).astype(np.uint32)+base);base+=len(p)
P=np.concatenate(P).astype(np.float32);N=np.concatenate(N).astype(np.float32);U=np.concatenate(U).astype(np.float32);I=np.concatenate(I).astype(np.uint32)
# images
imgs=[]
for im in j['images']:
    v=j['bufferViews'][im['bufferView']];o=v.get('byteOffset',0);imgs.append(B[o:o+v['byteLength']])
nb=bytearray();views=[]
def add(data,target=None):
    while len(nb)%4: nb.append(0)
    v={'buffer':0,'byteOffset':len(nb),'byteLength':len(data)}
    if target: v['target']=target
    nb.extend(data);views.append(v);return len(views)-1
iv=[add(x) for x in imgs]
vp=add(P.tobytes(),34962);vn=add(N.tobytes(),34962);vu=add(U.tobytes(),34962);vi=add(I.tobytes(),34963)
accs=[{'bufferView':vp,'componentType':5126,'count':len(P),'type':'VEC3','min':P.min(0).tolist(),'max':P.max(0).tolist()},
{'bufferView':vn,'componentType':5126,'count':len(P),'type':'VEC3'},{'bufferView':vu,'componentType':5126,'count':len(P),'type':'VEC2'},
{'bufferView':vi,'componentType':5125,'count':len(I),'type':'SCALAR'}]
mat=dict(j['materials'][0]);mat['name']='character'
out={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':'stalker','mesh':0}],
'meshes':[{'primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2},'indices':3,'material':0}]}],
'materials':[mat],'textures':j['textures'],'samplers':j.get('samplers',[{}]),
'images':[{'bufferView':v,'mimeType':'image/png'} for v in iv],'accessors':accs,'bufferViews':views,'buffers':[{'byteLength':len(nb)}]}
while len(nb)%4: nb.append(0)
out['buffers'][0]['byteLength']=len(nb)
js=json.dumps(out).encode();js+=b' '*((4-len(js)%4)%4)
f=struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(nb))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(nb),0x004E4942)+bytes(nb)
open(dst,'wb').write(f);print(len(P),len(I)//3,P.min(0),P.max(0),len(f))
