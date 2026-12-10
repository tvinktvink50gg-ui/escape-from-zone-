import json,struct,io,sys
from PIL import Image
def install(glbpath,pngpath,img):
    d=open(glbpath,'rb').read();l=struct.unpack('<I',d[12:16])[0];j=json.loads(d[20:20+l]);bo=20+l;B=d[bo+8:bo+8+struct.unpack('<I',d[bo:bo+4])[0]]
    b=io.BytesIO();img.save(b,'PNG',optimize=True);newimg=b.getvalue()
    ti=j['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index'];bvi=j['images'][j['textures'][ti]['source']]['bufferView']
    nb=bytearray()
    for i,v in enumerate(j['bufferViews']):
        o=v.get('byteOffset',0);data=B[o:o+v['byteLength']]
        if i==bvi: data=newimg
        while len(nb)%4: nb.append(0)
        v['byteOffset']=len(nb);v['byteLength']=len(data);nb.extend(data)
    while len(nb)%4: nb.append(0)
    j['buffers'][0]['byteLength']=len(nb)
    js=json.dumps(j).encode();js+=b' '*((4-len(js)%4)%4)
    open(glbpath,'wb').write(struct.pack('<III',0x46546C67,2,28+len(js)+len(nb))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(nb),0x004E4942)+bytes(nb))
    img.save(pngpath,optimize=True)
if __name__=='__main__':
    install(sys.argv[1],sys.argv[2],Image.open(sys.argv[3]))
