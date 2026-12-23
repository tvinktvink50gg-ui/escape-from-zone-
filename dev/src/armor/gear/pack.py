"""набор значков поверх других модов → armor/pkg/packs/icons (stalarmor включает его сам)"""
import json,os,glob,shutil,zipfile,cv2; R0='/home/claude/escape-from-zone-/dev/src/'; P=R0+'armor/pkg/packs/icons/'; M='/mnt/user-data/uploads/1.20.1-neoforge/minecraft/mods/'
shutil.rmtree(P,ignore_errors=True); os.makedirs(P); json.dump(dict(pack=dict(pack_format=15,description='Значки Зоны')),open(P+'pack.mcmeta','w'),ensure_ascii=False)
def put(p,src): os.makedirs(os.path.dirname(P+p),exist_ok=True); shutil.copy(src,P+p)
for m in ('stalmil','stalarts'):
    z=zipfile.ZipFile(glob.glob(M+m+'-*.jar')[0]); n=set(z.namelist()); k=0
    for f in glob.glob('/home/claude/w/gear/icons/*.png'):
        i=os.path.basename(f)
        if f'assets/{m}/textures/item/{i}' in n: put(f'assets/{m}/textures/item/{i}',f); k+=1
    print(m,k)
z=zipfile.ZipFile(glob.glob(M+'stalarts-*.jar')[0])
for f in glob.glob('/home/claude/w/gear/icons_med/*.png'):
    i=os.path.basename(f)[:-4]; o=json.loads(z.read(f'assets/stalarts/models/item/{i}.json')); put(f'assets/stalarts/textures/item/icon_{i}.png',f)
    t=dict(parent='minecraft:item/generated',textures=dict(layer0=f'stalarts:item/icon_{i}')); json.dump(dict(loader='forge:separate_transforms',gui_light='front',base=o,perspectives=dict(gui=t)),open((os.makedirs(P+'assets/stalarts/models/item',exist_ok=True) or P)+f'assets/stalarts/models/item/{i}.json','w'))
