import json
R=lambda t:{"cmd":"run","text":t}; W=lambda n:{"cmd":"wait","ticks":n}
F=lambda n,dist=4,yaw=125,up=.4,rel=True:{"cmd":"follow","name":n,"dist":dist,"yaw":yaw,"up":up,"rel":rel}
SUIT={'А':'stalmil:loner_5','Б':'stalmil:merc_1'}
def save(n,j): json.dump(j,open('/home/claude/sim/jobs/'+n+'.json','w'))
BASE=[R("gamemode spectator"),R("time set 6000"),R("gamerule doDaylightCycle false"),R("gamerule doMobSpawning false"),R("gamerule sendCommandFeedback false"),R("weather clear"),{"cmd":"gui","hide":True},{"cmd":"fov","v":50},{"cmd":"follow"},R("stalnpc test stop"),R("kill @e[type=stalnpc:npc]"),R("kill @e[type=corpse:corpse]"),R("tp @s 3000 121 3000"),W(40),R("stalnpc test stop"),R("kill @e[type=stalnpc:npc]"),R("kill @e[type=corpse:corpse]"),W(5)]
SU=[R("gamemode spectator"),R("item replace entity @e[tag=stal_test] armor.chest with stalmil:loner_5"),R("effect give @e[tag=stal_test] resistance 200 2 true")]
def follow_all(names,ticks,**k): return [x for n in names for x in (F(n,**k),W(ticks))]
END=[{"cmd":"follow"},R("stalnpc test report"),W(6),R("stalnpc test stop")]
save('duel',BASE+[R("stalnpc test duel ak47 4 hk_mp5a5 4 60"),R("stalnpc test labels on"),W(3)]+SU+follow_all(['А1','Б1','А2','Б2','А3','Б3'],190)+END)
save('sniper',BASE+[R("stalnpc test duel ai_awp 2 ak47 3 60"),R("stalnpc test labels on"),W(3)]+SU+follow_all(['А1','А2','А1','А2'],280)+END)
save('breach',BASE+[R("stalnpc test breach ak47 4"),R("stalnpc test labels on"),W(3)]+SU+follow_all(['А1','А2','А3','А1'],280)+END)
save('patrol',BASE+[R("stalnpc test patrol 60"),R("stalnpc test labels on"),W(3)]+SU+follow_all(['П1','П2','П3'],200,dist=4,yaw=150)+follow_all(['П1','П2'],250,dist=4.5,yaw=35)+END)
save('lmg',BASE+[R("stalnpc test duel rpk 3 spas_12 3 60"),R("stalnpc test labels on"),W(3)]+SU+follow_all(['А1','Б1','А2','Б2','А3','Б3'],190)+END)
save('poses',BASE+[R("stalnpc test poses"),W(20),R("execute as @e[type=stalnpc:npc] run data merge entity @s {NoAI:1b,Rotation:[180f,0f]}"),W(40),{"cmd":"fov","v":40}]+[x for i in range(13) for x in (R(f"tp @s {2988.5+2*i} 120.6 3004.6 180 4"),W(24))]+[x for i in range(13) for x in (R(f"tp @s {2990.8+2*i-1} 120.6 3002.2 105 4"),W(24))]+[R("stalnpc test stop")])

save('camp',BASE+[R("stalnpc test patrol 20"),R("stalnpc test labels on"),W(3)]+SU+follow_all(['П1','П2'],100,dist=4,yaw=150)+[F('П1',dist=6,yaw=20,up=1.5,rel=False),W(560),F('П2',dist=3,yaw=150),W(150),F('П3',dist=3,yaw=150),W(150)]+END)
save('smg',BASE+[R("stalnpc test duel hk_mp5a5 4 spas_12 4 60"),W(3)]+SU+follow_all(['А1','Б1','А2','Б2','А3','Б3'],190)+END)

PT=BASE+[R("stalnpc test patrol 58"),R("stalnpc test labels on"),W(3)]+SU
save('mut',PT+[F('П1',dist=6,yaw=160,up=1.2),W(60)]+[R(f"summon stalmut:blind_dog 3{x} 121 3{z}") for x,z in (("020","010"),("021","005"),("020","-00"))][:2]+[W(160),R("summon stalmut:snork 3018 121 2990"),F('П2',dist=5,yaw=160,up=1),W(200),R("summon stalmut:boar 2982 121 2990"),F('П3',dist=5,yaw=160,up=1),W(200),F('П1',dist=5,yaw=150,up=1),W(400)]+END)
save('death',BASE+[R("stalnpc test poses"),W(20)]+[x for px in (2988.5,2990.5,2992.5,2998.5,3000.5) for x in (R(f"tp @s {px+2.2} 121.2 3003.6 125 22"),W(15),R(f"execute positioned {px} 121 3000 as @e[type=stalnpc:npc,sort=nearest,limit=1] run data merge entity @s {{Invulnerable:0b}}"),R(f"execute positioned {px} 121 3000 run kill @e[type=stalnpc:npc,sort=nearest,limit=1]"),W(45))]+[R("stalnpc test stop")])

save('player',BASE+[R("stalnpc test labels on"),R("stalnpc test arena open"),W(5),R("fill 2999 121 2987 3001 122 2987 minecraft:stone_bricks"),{"cmd":"gui","hide":False},R("gamemode survival"),R("tp @s 3003.2 121 2985.5 0 0"),W(5),R("stalnpc test player ak47 4 28 55"),R("effect give @s resistance 200 3 true"),R("effect give @s regeneration 200 5 true"),SU[1],{"cmd":"watch","name":"А"},{"cmd":"fov","v":55},W(120)]+[x for i in range(6) for x in (R("tp @s 3000.5 121 2985.5"),W(80 if i%2 else 130),R("tp @s 3003.2 121 2985.5"),W(60))]+[{"cmd":"watch"},R("effect clear @s")]+END)

save('camp2',BASE+[R("stalnpc test patrol 16"),W(3)]+[F('П1',dist=3,yaw=-35,up=.3),W(150),F('П2',dist=3,yaw=-35,up=.3),W(150)]+[F('П1',dist=2.6,yaw=-30,up=.5),W(420),F('П2',dist=2.6,yaw=-30,up=.5),W(200),F('П3',dist=2.6,yaw=-30,up=.5),W(250)]+END)

# стены: выставка поз у стены в 0,55 блока спереди и сбоку, потом гибель у стены за спиной
ROW=lambda dz,h:f"fill 2986 121 {dz} 3014 {121+h} {dz} minecraft:stone_bricks"
FZ=R("execute as @e[type=stalnpc:npc] run data merge entity @s {NoAI:1b,Rotation:[180f,0f]}")
save('wall',BASE+[R("stalnpc test poses"),W(20),FZ,R("fill 2986 121 2997 3014 123 2998 minecraft:stone_bricks"),W(30),{"cmd":"fov","v":45}]+[x for i in range(13) for x in (R(f"tp @s {2988+2*i+2.3} 121.2 3000.6 95 12"),W(24))]+[R("fill 2986 121 2999 3014 123 2999 minecraft:stone_bricks replace air")]+[x for i in range(13) for x in (R(f"tp @s {2988+2*i+2.3} 121.2 3001.2 105 12"),W(16))]+[R("fill 2986 121 2997 3014 123 2999 air"),R(ROW(3001,2)),W(20)]+[x for px in (2988.5,2990.5,2992.5,2998.5,3000.5) for x in (R(f"tp @s {px+1.4} 121.8 2996.6 30 24"),W(10),R(f"execute positioned {px} 121 3000 as @e[type=stalnpc:npc,sort=nearest,limit=1] run data merge entity @s {{Invulnerable:0b,NoAI:0b}}"),R(f"execute positioned {px} 121 3000 run kill @e[type=stalnpc:npc,sort=nearest,limit=1]"),W(40))]+[R("stalnpc test stop"),R("fill 2986 121 3001 3014 123 3001 air")])
# игрок стоит на открытом месте 30 с (подходят понемногу), потом прячется за стену (должны пойти на него)
save('open',BASE+[R("stalnpc test labels on"),R("stalnpc test arena open"),W(5),R("fill 2996 121 2983 2998 123 2983 minecraft:stone_bricks"),R("gamemode survival"),R("tp @s 3000.5 121 2981.5 0 0"),W(5),R("stalnpc test player ak47 4 30 62"),R("effect give @s resistance 200 4 true"),R("effect give @s regeneration 200 9 true"),SU[1],{"cmd":"watch","name":"А"},W(620),R("tp @s 2997.5 121 2981.5"),W(420),{"cmd":"watch"},R("effect clear @s")]+END)

save('wdeath',BASE+[R("stalnpc test poses"),W(20),FZ,R("fill 2986 121 3002 3014 123 3002 minecraft:stone_bricks"),R("fill 2991 121 2997 2996 123 2997 minecraft:stone_bricks"),W(20),{"cmd":"fov","v":50}]+[x for px in (2988.5,2990.5,2992.5,2994.5,2998.5,3000.5) for x in (R(f"tp @s {px+.8} 123.2 2996.4 12 38"),W(14),R(f"execute positioned {px} 121 3000 as @e[type=stalnpc:npc,sort=nearest,limit=1] run data merge entity @s {{Invulnerable:0b,NoAI:0b}}"),R(f"execute positioned {px} 121 3000 run kill @e[type=stalnpc:npc,sort=nearest,limit=1]"),W(45))]+[R("stalnpc test stop"),R("fill 2986 121 2997 3014 123 3002 air")])

# игрок 12 с стоит, потом убегает по открытому (5 блоков/с) 9 с и снова стоит
save('flee',BASE+[R("stalnpc test labels on"),R("stalnpc test arena open"),W(5),R("fill 2976 121 2966 3024 123 3034 air"),R("gamemode survival"),R("tp @s 3003.2 121 2995.5 0 0"),W(5),R("stalnpc test player ak47 4 20 62"),R("effect give @s resistance 200 4 true"),R("effect give @s regeneration 200 9 true"),SU[1],{"cmd":"watch","name":"А"},W(280)]+[x for i in range(44) for x in (R("tp @s ~ ~ ~-0.5"),W(1))]+[W(300),{"cmd":"watch"},R("effect clear @s")]+END)

save('look',BASE+[R("stalnpc test poses"),W(20),FZ,W(20),{"cmd":"fov","v":42}]+[x for i in (0,1,2,3,5,6,8,9,11,12) for x in (R(f"tp @s {2988.5+2*i-1.7} 120.9 2997.9 -35 6"),W(34),R(f"tp @s {2988.5+2*i-2.6} 120.9 2999.6 -82 6"),W(34))]+[R("stalnpc test stop")])
