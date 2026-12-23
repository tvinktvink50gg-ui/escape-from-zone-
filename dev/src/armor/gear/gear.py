"""python3 gear.py [ид …] — маски, шлемы и встроенные шлемы: pkg/assets/stalarmor/{gear/<форма>.bin, textures/gear/<ид>.jpg, textures/item/<ид>.png}, stalarmor_gear.json"""
from items import *
OUT=R0+'armor/pkg/assets/stalarmor/'
# ид, форма, вид (mask/helmet/own), название, класс (шлем) / защита от заражения % (маска), вес, ресурс, цвета, камуфляж
L_=[
 ('gp5','gp5','mask','Противогаз ГП-5',45,.9,900,{},None),
 ('gp5_black','gp5','mask','Противогаз ГП-5 чёрный',45,.9,900,dict(greyrub='#2f302f',can='#5a5c57'),None),
 ('pmk','pmk','mask','Противогаз ПМК',60,1.0,1400,{},None),
 ('pmk_green','pmk','mask','Противогаз ПМК армейский',60,1.0,1400,dict(rubber='#3d4634',black='#23261f'),None),
 ('pano','pano','mask','Противогаз «Сова»',75,1.1,2000,{},None),
 ('pano_tan','pano','mask','Противогаз «Сова» наёмника',75,1.1,2000,dict(rubber='#5d5340',black='#2a2824',can='#6b6152',strap='#6b6048'),None),
 ('resp','resp','mask','Респиратор «Пыльник»',25,.3,500,{},None),
 ('resp_grey','resp','mask','Респиратор «Пыльник» серый',25,.3,500,dict(rubber='#4a4e50',pink='#8d8f8a'),None),
 ('baff','baff','mask','Балаклава',4,.1,0,{},None),
 ('baff_olive','baff','mask','Балаклава олива',4,.1,0,dict(wool='#45472f'),None),
 ('steel','steel','helmet','Стальная каска',3,1.3,90,{},None),
 ('steel_black','steel','helmet','Стальная каска чёрная',3,1.3,90,dict(paint='#2a2b2c'),None),
 ('ratnik','ratnik','helmet','Шлем «Ратай»',4,1.1,130,{},('cloth','digital')),
 ('ratnik_black','ratnik','helmet','Шлем «Ратай» чёрный',4,1.1,130,dict(cloth='#2c2d2f',strap='#1d1e20'),None),
 ('ratnik_snow','ratnik','helmet','Шлем «Ратай» зимний',4,1.1,130,{},('cloth','snow')),
 ('ratnik_blue','ratnik','helmet','Шлем «Ратай» охраны',4,1.1,130,dict(cloth='#3f4c5a',strap='#2c343d'),None),
 ('fast','fast','helmet','Шлем «Спарта» с наушниками',4,1.4,120,{},None),
 ('fast_black','fast','helmet','Шлем «Спарта» чёрный',4,1.4,120,dict(tan='#2b2c2e',can='#262729'),None),
 ('fast_multi','fast','helmet','Шлем «Спарта» лес',4,1.4,120,{},('tan','multi')),
 ('heavy','heavy','helmet','Штурмовой шлем «Забрало»',5,3.4,220,{},None),
 ('heavy_black','heavy','helmet','Штурмовой шлем «Забрало» чёрный',5,3.4,220,dict(paint='#26282a'),None),
 ('heavy_grey','heavy','helmet','Штурмовой шлем «Забрало» серый',5,3.4,220,dict(paint='#6e726f'),None),
 ('sphere_orange','sphere','own','',0,0,0,{},None),('sphere_green','sphere','own','',0,0,0,dict(orange='#5f6d35'),None),('sphere_blue','sphere','own','',0,0,0,dict(orange='#46728c'),None),('sphere_grey','sphere','own','',0,0,0,dict(orange='#64685b'),None),
 ('seva_tan','seva','own','',0,0,0,dict(rubber='#8b7c58',can='#5a5c57'),None),('seva_green','seva','own','',0,0,0,dict(rubber='#3a4430'),None),('seva_grey','seva','own','',0,0,0,dict(rubber='#55595a',can='#3b3d3c'),None),
 ('exo_green','exo','own','',0,0,0,{},None),('exo_black','exo','own','',0,0,0,dict(paint='#26282b',can='#33363a'),None),('exo_grey','exo','own','',0,0,0,dict(paint='#4d5862',can='#4a4f55'),None),('exo_rust','exo','own','',0,0,0,dict(paint='#6b4a34',can='#4b4a40'),None)]
def lodq(X,n,err):
    from meshoptimizer.simplifier import lib; z,v_=ctypes.c_size_t,ctypes.c_void_p; f=lib.meshopt_simplifyWithAttributes; f.restype=z; f.argtypes=[v_,v_,z,v_,z,z,v_,z,v_,z,v_,z,ctypes.c_float,ctypes.c_uint,v_]
    u,ix=np.unique(np.round(X,4),axis=0,return_inverse=True); ix=ix.ravel().astype(np.uint32); u=np.ascontiguousarray(u,np.float32); P=np.ascontiguousarray(u[:,:3]*16); A=np.ascontiguousarray(u[:,3:]); w=np.array([1.2,1.2,.08,.08,.08],np.float32); d=np.zeros_like(ix); k=f(d.ctypes.data,ix.ctypes.data,len(ix),P.ctypes.data,len(P),12,A.ctypes.data,20,w.ctypes.data,5,None,min(n*3,len(ix)),err,0,None); return u[d[:k]]
def write(name,parts):
    """parts: [(кость, точки)] — точки уже в блоках"""
    f=open(OUT+f'gear/{name}.bin','wb'); f.write(struct.pack('>ii',0x53544156,3)); tot=sum(len(x) for _,x in parts)//3; r=[]
    for n,e in ((10**9,.0),(1500,.05),(420,.3)):
        q=[(b,x if n>tot else lodq(x,max(12,int(n*len(x)/3/tot)),e)) for b,x in parts]; f.write(struct.pack('>i',len(q))); r.append(sum(len(x)//3 for _,x in q))
        for b,x in q: f.write(struct.pack('>ii',b,len(x))); f.write(x.astype('>f4').tobytes())
    f.close(); return r
def icon(X,im,S=144,e=(.62,.16,1.),fill=.93,W_=None):
    """значок: один ракурс, один свет, тёмный контур и мягкая тень — общий стиль всех вещей; W_ — ширина, если не квадрат"""
    W_=W_ or S; A=X.copy(); A[:,[1,2,6,7]]*=-1; e=nrm(e); u=np.cross([0,1,0],e); u/=np.linalg.norm(u); v=np.cross(e,u); p=A[:,:3]; c=u*((p@u).max()+(p@u).min())/2+v*((p@v).max()+(p@v).min())/2+e*(p@e).mean(); p=p-c; R=max(np.abs(p@v).max(),np.abs(p@u).max()*S/W_)*2/fill*1.03; q=pv.render(A,np.clip(im.astype(np.float32)*1.18+4,0,254).astype(np.uint8),c+e*30,c,2*np.degrees(np.arctan(R/2/30)),W_*4,S*4); return style(q,S,W_)
def style(q,S,W_=None,a=None):
    W_=W_ or S; a=(~(q>252).all(2)).astype(np.float32) if a is None else a; al=cv2.resize(a,(W_,S),interpolation=cv2.INTER_AREA); o=cv2.resize(q.astype(np.float32)*a[...,None],(W_,S),interpolation=cv2.INTER_AREA)/np.maximum(al,.02)[...,None]
    g=o.mean(2,keepdims=True); o=g+(o-g)*.92; o=255*np.clip(o/255,0,1)**.86; o=o+(o-cv2.GaussianBlur(o,(0,0),1.6))*.55                                             # чуть светлее тени, чётче мелочи
    n=cv2.GaussianBlur(al,(0,0),2.2); rim=np.clip(al-np.roll(np.roll(n,2,0),2,1),0,1)*(al>.6); o=o+rim[...,None]*np.array([150,165,175])*.55                          # тёплый блик сверху слева
    k=max(1,S//72); out=cv2.dilate(al,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*k+1,2*k+1))); sh=np.roll(np.roll(cv2.GaussianBlur(al,(0,0),S/36),S//36,0),S//60,1)*.55; base=np.maximum(out*.9,sh); A_=al+(1-al)*base; C=(np.clip(o,0,255)*al[...,None]+np.array([13,15,15])*((1-al)*base)[...,None])/np.maximum(A_,.01)[...,None]; return np.dstack([np.clip(C,0,255),A_*255]).astype(np.uint8)
def finish(x):
    """тот же стиль для готовой картинки с прозрачностью (пушки)"""
    al=x[...,3].astype(np.float32)/255; o=x[...,:3].astype(np.float32); o=255*np.clip(o/255,0,1)**.88; m=al[...,None]; bl=cv2.GaussianBlur(o*m,(0,0),1.4)/np.maximum(cv2.GaussianBlur(al,(0,0),1.4)[...,None],.02); o=o+(o-bl)*.45; n=cv2.GaussianBlur(al,(0,0),2.); rim=np.clip(al-np.roll(np.roll(n,2,0),2,1),0,1)*(al>.6); o=o+rim[...,None]*np.array([150,165,175])*.40
    out=cv2.dilate(al,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3))); sh=np.roll(np.roll(cv2.GaussianBlur(al,(0,0),2.5),2,0),1,1)*.5; base=np.maximum(out*.9,sh); A_=al+(1-al)*base; C=(np.clip(o,0,255)*m+np.array([13,15,15])*((1-al)*base)[...,None])/np.maximum(A_,.01)[...,None]; return np.dstack([np.clip(C,0,255),A_*255]).astype(np.uint8)
def item_json(id): open(OUT+f'models/item/{id}.json','w').write(json.dumps(dict(parent='item/generated',textures=dict(layer0=f'stalarmor:item/{id}'))))
if __name__=='__main__':
    for d in ('gear','textures/gear'): os.makedirs(OUT+d,exist_ok=True)
    ids=sys.argv[1:]; C={}; rows=[]
    for id,geo,kind,name,v,kg,hp,col,cm in L_:
        if ids and id not in ids and geo not in ids: continue
        if geo not in C: it=globals()[geo](); F=it.field(); C={geo:(it,F)+mesh(F,6000)}; first=True
        it,F,V,T=C[geo]; n=dict(sphere=768,seva=768).get(geo,768); vm,ix,uv,im=bake(it,F,V,T,n,col,cm,seed=len(id)); X=soup_(F,V,ix,uv,vm); X[:,:3]=tomc(X[:,:3]); X[:,5:]*=[1,-1,-1]
        if first: print(geo,write(geo,[(0,X)])); first=False
        cv2.imwrite(OUT+f'textures/gear/{id}.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,87]); 
        if kind!='own': cv2.imwrite(OUT+f'textures/item/{id}.png',icon(X,im)); item_json(id)
        X[:,5:]=[0,-1,0]; q=show(X,im,len(rows)%15,W_=190,H_=230)[:,:570]; cv2.putText(q,id,(4,16),0,.5,(0,0,200),1); rows.append(q)
    while len(rows)%4: rows.append(rows[0]*0+255)
    cv2.imwrite('/tmp/gears.jpg',np.vstack([np.hstack(rows[i:i+4]) for i in range(0,len(rows),4)]))
    json.dump([dict(id=a,geo=b,kind=k,name=n,v=v,kg=kg,hp=hp) for a,b,k,n,v,kg,hp,_,_ in L_],open(R0+'armor/pkg/stalarmor_gear.json','w'),ensure_ascii=False,indent=0)
