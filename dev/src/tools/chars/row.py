# ch.py <имя> <свет 0|1> "костюм id поворот [маска] [шлем] [броник] [разгрузка]" … — ряд людей; id — номер лица
import sys,zlib
name=sys.argv[1]; dist=float(sys.argv[2]); Q=sys.argv[3:]; n=len(Q); g=.95
print('cmd tp @e[type=stalnpc:npc] 0 -300 0\ncmd kill @e[type=item]\ncmd kill @e[type=corpse:corpse]\ncmd time set 5000\ncmd weather clear\ncmd fill 40 179 40 80 179 80 minecraft:smooth_stone\ncmd fill 40 180 72 80 190 72 minecraft:light_gray_concrete\ncmd effect clear @s')
import random
for i,q in enumerate(Q):
    s=q.split(); face=int(s[1]); hi=random.randrange(1<<20); lo=0
    # seed: UUID.hashCode()&0x7fffffff % 15 — подобрать младшее слово
    a=0x10+i; b=random.randrange(1<<30); c=33
    d=0
    while (((a^b^c^d)&0xffffffff)&0x7fffffff)%15!=face: d+=1
    arm='' if s[0]=='none' else f'{{id:"stalmil:{s[0]}",Count:1b}}'
    F=','.join(f'{k}:{{id:"stalarmor:{v}",Count:1b}}' for k,v in zip(('stalarmor_mask','stalarmor_helmet','stalarmor','stalarmor_rig'),s[3:]) if v!='-')
    x=60.5+(i-(n-1)/2)*g
    print(f'cmd summon stalnpc:npc {x} 180 60 {{NoAI:1b,PersistenceRequired:1b,Rotation:[{180+float(s[2])}f,0f],UUID:[I;{a},{b},{c},{d}],ForgeData:{{{F}}},ArmorItems:[{{}},{{}},{arm or "{}"},{{}}]}}')
print(f'cmd tp @s 60.5 {180.15 if dist<3 else 180} {60-dist} 0 {2 if dist<3 else 6}\nwait 50\nhud 0\nshot {name}')
