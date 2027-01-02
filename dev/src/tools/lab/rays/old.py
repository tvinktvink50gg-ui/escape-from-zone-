import nbtlib,glob,os,json
from nbtlib import *
f='/home/claude/srv/world_demo/playerdata/f9fcfa71-3f2e-37b5-8bf5-da1b78f5d37c.dat'; n=nbtlib.load(f); r=n if 'ForgeData' in n else n['']; fd=r['ForgeData']['PlayerPersisted']; print({k:type(v).__name__ for k,v in fd.items()})
# старая раскладка: 27 + 61 ячеек, 8×11, ряд за рядом по клетке
r['Inventory']=List[Compound]([i for i in r['Inventory'] if not 9<=int(i['Slot'])<36]); L=[]; grid=[]
ids=['minecraft:iron_ingot','minecraft:gold_ingot','minecraft:diamond','minecraft:emerald','minecraft:coal','minecraft:redstone']
for k in range(88):
    it=dict(id=String(ids[k%6]),Count=Byte(64)); grid.append(k+1)
    if k<27: r['Inventory'].append(Compound(Slot=Byte(9+k),**it))
    else: L.append(Compound(Slot=Int(5+k-27),**it))
fd['stalinv_extra']=List[Compound](L); fd['stalinv_extra_ver']=Int(2); fd['stalinv_grid']=IntArray(grid); n.save(f); print('ok')
