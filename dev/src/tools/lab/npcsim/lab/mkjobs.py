import json
R=lambda t:{"cmd":"run","text":t}; W=lambda n:{"cmd":"wait","ticks":n}
F=lambda n,dist=4,yaw=125,up=.4,rel=True:{"cmd":"follow","name":n,"dist":dist,"yaw":yaw,"up":up,"rel":rel}
SUIT={'А':'stalmil:loner_5','Б':'stalmil:merc_1'}
def save(n,j): json.dump(j,open('/home/claude/w/sim/jobs/'+n+'.json','w'))
BASE=[R("gamemode spectator"),R("time set 6000"),R("gamerule doDaylightCycle false"),R("gamerule doMobSpawning false"),R("gamerule sendCommandFeedback false"),R("weather clear"),{"cmd":"gui","hide":True},{"cmd":"fov","v":50},{"cmd":"follow"},R("stalnpc test stop"),R("kill @e[type=stalnpc:npc]"),R("kill @e[type=corpse:corpse]"),R("tp @s 3000 121 3000"),W(40),R("stalnpc test arena open"),W(10),R("stalnpc test stop"),R("kill @e[type=stalnpc:npc]"),R("kill @e[type=corpse:corpse]"),W(5)]
SU=[R("gamemode spectator"),R("item replace entity @e[tag=stal_test] armor.chest with stalmil:loner_5"),R("effect give @e[tag=stal_test] resistance 200 2 true")]
def follow_all(names,ticks,**k): return [x for n in names for x in (F(n,**k),W(ticks))]
END=[{"cmd":"follow"},R("stalnpc test report"),W(6),R("stalnpc test stop")]
save('duel',BASE+[R("stalnpc test duel ak74m 4 vityaz 4 60"),R("stalnpc test labels on"),W(3)]+SU+follow_all(['А1','Б1','А2','Б2','А3','Б3'],190)+END)
save('sniper',BASE+[R("stalnpc test duel sv98 2 ak74m 3 60"),R("stalnpc test labels on"),W(3)]+SU+follow_all(['А1','А2','А1','А2'],280)+END)
save('breach',BASE+[R("stalnpc test breach ak74m 4"),R("stalnpc test labels on"),W(3)]+SU+follow_all(['А1','А2','А3','А1'],280)+END)
save('patrol',BASE+[R("stalnpc test patrol 60"),R("stalnpc test labels on"),W(3)]+SU+follow_all(['П1','П2','П3'],200,dist=4,yaw=150)+follow_all(['П1','П2'],250,dist=4.5,yaw=35)+END)
save('lmg',BASE+[R("stalnpc test duel pkp 3 r870 3 60"),R("stalnpc test labels on"),W(3)]+SU+follow_all(['А1','Б1','А2','Б2','А3','Б3'],190)+END)
save('poses',BASE+[R("stalnpc test poses"),W(60),{"cmd":"fov","v":40}]+[x for i in range(13) for x in (R(f"tp @s {2988.5+2*i} 120.6 3004.6 180 4"),W(24))]+[x for i in range(13) for x in (R(f"tp @s {2990.8+2*i-1} 120.6 3002.2 105 4"),W(24))]+[R("stalnpc test stop")])

save('camp',BASE+[R("stalnpc test patrol 20"),R("stalnpc test labels on"),W(3)]+SU+follow_all(['П1','П2'],100,dist=4,yaw=150)+[F('П1',dist=6,yaw=20,up=1.5,rel=False),W(560),F('П2',dist=3,yaw=150),W(150),F('П3',dist=3,yaw=150),W(150)]+END)
save('smg',BASE+[R("stalnpc test duel vityaz 4 r870 4 60"),W(3)]+SU+follow_all(['А1','Б1','А2','Б2','А3','Б3'],190)+END)

PT=BASE+[R("stalnpc test patrol 58"),R("stalnpc test labels on"),W(3)]+SU
save('mut',PT+[F('П1',dist=6,yaw=160,up=1.2),W(60)]+[R(f"summon stalmut:blind_dog 3{x} 121 3{z}") for x,z in (("020","010"),("021","005"),("020","-00"))][:2]+[W(160),R("summon stalmut:snork 3018 121 2990"),F('П2',dist=5,yaw=160,up=1),W(200),R("summon stalmut:boar 2982 121 2990"),F('П3',dist=5,yaw=160,up=1),W(200),F('П1',dist=5,yaw=150,up=1),W(400)]+END)
save('death',BASE+[R("stalnpc test poses"),W(20)]+[x for px in (2988.5,2990.5,2992.5,2998.5,3000.5) for x in (R(f"tp @s {px+2.2} 121.2 3003.6 125 22"),W(15),R(f"execute positioned {px} 121 3000 as @e[type=stalnpc:npc,sort=nearest,limit=1] run data merge entity @s {{Invulnerable:0b}}"),R(f"execute positioned {px} 121 3000 run kill @e[type=stalnpc:npc,sort=nearest,limit=1]"),W(45))]+[R("stalnpc test stop")])

save('player',BASE+[R("stalnpc test labels on"),R("stalnpc test arena open"),W(5),R("fill 2999 121 2987 3001 122 2987 minecraft:stone_bricks"),{"cmd":"gui","hide":False},R("gamemode survival"),R("tp @s 3003.2 121 2985.5 0 0"),W(5),R("stalnpc test player ak74m 4 28 55"),R("effect give @s resistance 200 3 true"),R("effect give @s regeneration 200 5 true"),SU[1],{"cmd":"watch","name":"А"},{"cmd":"fov","v":55},W(120)]+[x for i in range(6) for x in (R("tp @s 3000.5 121 2985.5"),W(80 if i%2 else 130),R("tp @s 3003.2 121 2985.5"),W(60))]+[{"cmd":"watch"},R("effect clear @s")]+END)

save('camp2',BASE+[R("stalnpc test patrol 16"),W(3)]+[F('П1',dist=3,yaw=-35,up=.3),W(150),F('П2',dist=3,yaw=-35,up=.3),W(150)]+[F('П1',dist=2.6,yaw=-30,up=.5),W(420),F('П2',dist=2.6,yaw=-30,up=.5),W(200),F('П3',dist=2.6,yaw=-30,up=.5),W(250)]+END)
