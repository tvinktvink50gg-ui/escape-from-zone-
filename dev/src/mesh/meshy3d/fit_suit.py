import sys,io,json,struct,numpy as np;sys.path.insert(0,'/tmp')
from cluster import decimate,load,acc
from PIL import Image
PIV=[(0,0,0),(0,0,0),(-5,2,0),(5,2,0),(-1.9,12,0),(1.9,12,0)]
def fit(src,cell,uvcell,ymap,sxz,arm_x=0.24,arm_ymin=-0.33,head_y=0.62,crotch=-0.27):
    j,B=load(src);pr=j['meshes'][0]['primitives'][0]
    P=acc(j,B,pr['attributes']['POSITION']).astype(float);UV=acc(j,B,pr['attributes']['TEXCOORD_0']).astype(float);I=acc(j,B,pr['indices'])
    NP,NU,T=decimate(P,UV,I,cell,uvcell)
    C=NP[T].mean(1)
    part=np.full(len(T),1)
    part[C[:,1]>head_y]=0
    arm=(np.abs(C[:,0])>arm_x)&(C[:,1]>arm_ymin)&(C[:,1]<=head_y)
    part[arm&(C[:,0]<0)]=2;part[arm&(C[:,0]>0)]=3
    leg=(C[:,1]<crotch)&~arm
    part[leg&(C[:,0]<0)]=4;part[leg&(C[:,0]>=0)]=5
    # world transform
    ys,yw=ymap
    W=np.empty_like(NP)
    W[:,1]=np.interp(NP[:,1],ys,yw)
    s=np.interp(NP[:,1],sxz[0],sxz[1])
    W[:,0]=NP[:,0]*s;W[:,2]=NP[:,2]*s
    return W,NU,T,part,j,B
def vnormals(P,T):
    N=np.zeros_like(P);fn=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]])
    for k in range(3): np.add.at(N,T[:,k],fn)
    return N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-9)
def write_glb(path,W,NU,T,part,images):
    nb=bytearray();views=[];accs=[];meshes=[]
    def add(data,target=None):
        while len(nb)%4: nb.append(0)
        v={'buffer':0,'byteOffset':len(nb),'byteLength':len(data)}
        if target: v['target']=target
        nb.extend(data);views.append(v);return len(views)-1
    for p in range(6):
        t=T[part==p]
        if len(t)==0: t=np.zeros((0,3),int)
        used=np.unique(t);rm=-np.ones(len(W),int);rm[used]=np.arange(len(used));tt=rm[t]
        px,py,pz=PIV[p]
        wp=W[used]
        L=np.stack([wp[:,0]-px/16, 1.5-wp[:,1]-py/16, -wp[:,2]],1).astype(np.float32)
        N=vnormals(L.astype(float),tt)  # Y-down,Z-flipped frame: rotation(180 about x) keeps handedness
        uv=NU[used].astype(np.float32)
        # winding: transform is rotation about X by 180 (y->-y,z->-z) => preserves winding
        a0=len(accs)
        accs.append({'bufferView':add(L.tobytes(),34962),'componentType':5126,'count':len(L),'type':'VEC3','min':L.min(0).tolist() if len(L) else [0,0,0],'max':L.max(0).tolist() if len(L) else [0,0,0]})
        accs.append({'bufferView':add(N.astype(np.float32).tobytes(),34962),'componentType':5126,'count':len(L),'type':'VEC3'})
        accs.append({'bufferView':add(uv.tobytes(),34962),'componentType':5126,'count':len(L),'type':'VEC2'})
        accs.append({'bufferView':add(tt.astype(np.uint32).ravel().tobytes(),34963),'componentType':5125,'count':tt.size,'type':'SCALAR'})
        meshes.append({'name':f'b{p}','primitives':[{'attributes':{'POSITION':a0,'NORMAL':a0+1,'TEXCOORD_0':a0+2},'indices':a0+3,'material':0}]})
    imgs=[]
    for im in images:
        b=io.BytesIO();im.save(b,'PNG',optimize=True);imgs.append({'bufferView':add(b.getvalue()),'mimeType':'image/png'})
    mat={'name':'cloth','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0.0,'roughnessFactor':1.0},'alphaMode':'MASK','alphaCutoff':0.1,'doubleSided':True}
    if len(images)>1: mat['normalTexture']={'index':1,'scale':1.0}
    while len(nb)%4: nb.append(0)
    g={'asset':{'version':'2.0','generator':'stalker fit_suit'},'scene':0,
       'scenes':[{'name':f'b{p}','nodes':[p]} for p in range(6)],'nodes':[{'name':f'b{p}','mesh':p} for p in range(6)],
       'meshes':meshes,'materials':[mat],'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}],
       'textures':[{'source':k,'sampler':0} for k in range(len(images))],'images':imgs,'accessors':accs,'bufferViews':views,'buffers':[{'byteLength':len(nb)}]}
    js=json.dumps(g).encode();js+=b' '*((4-len(js)%4)%4)
    open(path,'wb').write(struct.pack('<III',0x46546C67,2,28+len(js)+len(nb))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(nb),0x004E4942)+bytes(nb))
def imgs_from(j,B):
    out=[]
    for k in range(len(j['images'])):
        v=j['bufferViews'][j['images'][k]['bufferView']];o=v.get('byteOffset',0);out.append(Image.open(io.BytesIO(B[o:o+v['byteLength']])))
    m=j['materials'][0];bc=m['pbrMetallicRoughness']['baseColorTexture']['index'];nt=m.get('normalTexture',{}).get('index')
    src=lambda t:j['textures'][t]['source']
    base=out[src(bc)].convert('RGBA');nrm=out[src(nt)].convert('RGB') if nt is not None else None
    return base,nrm
