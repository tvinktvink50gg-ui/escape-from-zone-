C=[]; a=C.append
a('gamemode spectator tvink'); a('execute in minecraft:overworld run tp tvink -40 90 100 180 60'); a('SLEEP 5')
a('fill -112 79 -122 -76 89 -96 air'); a('fill -54 68 91 -26 82 120 air'); a('fill -54 67 91 -26 67 120 gravel'); a('fill -43 67 81 -37 67 90 gravel')
a('fill -52 66 100 -28 66 118 stone'); a('fill -52 67 100 -28 75 118 light_gray_concrete'); a('fill -51 68 101 -29 74 108 air'); a('fill -51 68 110 -29 74 117 air'); a('fill -51 67 101 -29 67 117 polished_andesite'); a('fill -52 75 100 -28 75 118 stone_bricks'); a('fill -52 68 100 -52 74 118 stone_bricks'); a('fill -28 68 100 -28 74 118 stone_bricks'); a('fill -52 68 100 -28 74 100 stone_bricks'); a('fill -51 68 109 -29 74 109 stone_bricks')
for x in (-48,-40,-32):
    for z in (104,114): a(f'setblock {x} 74 {z} lantern[hanging=true]')
def gate(kind,w,h,cx,cy,cz,face,extra):
    s={'north':(-1,0),'south':(1,0)}[face]
    for dx in range(-w//2+0 if w%2==0 else -(w//2)-1,w//2+2):
        for dy in range(h+1): a(f'setblock {cx+s[0]*dx} {cy+dy} {cz} stalloot:gate[facing={face}]{{gx:{dx},gy:{dy}'+(f',kind:"{kind}",{extra}' if dx==0 and dy==0 else '')+'}')
gate('big',7,5,-40,68,100,'north','name:"Шлюз бункера",auto:0,siren:1b'); gate('vault',5,5,-40,68,109,'north','name:"Хранилище",key:"k9",siren:1b')
for x,z,f,cz in ((-46,99,'north',100),(-34,101,'south',100),(-45,108,'north',109),(-35,110,'south',109)): a(f'setblock {x} 69 {z} stalloot:gate_panel[facing={f}]{{gate:[I;{-40-x},-1,{cz-z}]}}')
a('setblock -50 68 116 stalloot:gun_crate[facing=north]'); a('setblock -46 68 116 stalloot:safe[facing=north]'); a('setblock -36 68 116 stalloot:locker[facing=north]'); a('setblock -33 68 116 stalloot:cabinet[facing=north]'); a('setblock -30 68 116 stalloot:toolbox[facing=north]')
import time,sys
for c in C:
    if c.startswith('SLEEP'): time.sleep(int(c.split()[1])); continue
    open('/tmp/srvin','w').write(c+'\n'); time.sleep(.012)
print(len(C))
