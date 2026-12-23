import nbtlib,glob,sys
from nbtlib import *
W='/home/claude/srv/world_demo/'
def c(**k): return Compound(k)
def lng(x,y,z): v=((x&0x3ffffff)<<38)|((z&0x3ffffff)<<12)|(y&0xfff); return Long(v-(1<<64) if v>>63 else v)
r=nbtlib.load(W+'data/stalraid.dat'); d=r['data']; d['hasBase']=Byte(1); d['locked']=Byte(0); d['base']=lng(-40,68,75); d['baseYaw']=Float(180); d['ba']=IntArray([-62,50,-18,100]); r.save()
l=nbtlib.load(W+'level.dat'); D=l['Data']; D['LevelName']=String('Рейды — проба'); D['allowCommands']=Byte(1); D['confirmedExperimentalSettings']=Byte(1); D['GameType']=Int(0); D['Difficulty']=Byte(2); D['SpawnX'],D['SpawnY'],D['SpawnZ']=Int(-40),Int(68),Int(75); D['DayTime']=Long(4000); D['rainTime']=Int(400000); D['thunderTime']=Int(400000); D['GameRules']['doMobSpawning']=String('false'); D['LastPlayed']=Long(1798041600000)
p=nbtlib.load(glob.glob('/home/claude/srv/world/playerdata/*.dat')[0]); P=Compound({k:v for k,v in p.items() if k in('Attributes','abilities','recipeBook','DataVersion','foodLevel','foodSaturationLevel','foodExhaustionLevel','foodTickTimer','Health')})
P['Pos']=List[Double]([Double(-39.5),Double(68),Double(75.5)]); P['Rotation']=List[Float]([Float(180),Float(5)]); P['Dimension']=String('minecraft:overworld'); P['playerGameType']=Int(0); P['Health']=Float(20); P['foodLevel']=Int(20); P['foodSaturationLevel']=Float(5); P['SelectedItemSlot']=Int(0)
def gun(s,g,n,m='AUTO'): return Compound({'Slot':Byte(s),'id':String('tacz:modern_kinetic_gun'),'Count':Byte(1),'tag':Compound({'GunId':String('zone:'+g),'GunCurrentAmmoCount':Int(n),'GunFireMode':String(m),'HasBulletInBarrel':Byte(1)})})
def am(s,a,n): return Compound({'Slot':Byte(s),'id':String('tacz:ammo'),'Count':Byte(n),'tag':Compound({'AmmoId':String(a)})})
def it(s,i,n=1): return Compound({'Slot':Byte(s),'id':String(i),'Count':Byte(n)})
P['Inventory']=List[Compound]([gun(0,'ak74m',30),gun(1,'vss',20),gun(2,'deagle',7,'SEMI'),it(4,'stalarts:army_medkit',2),it(5,'stalarts:bandage',4),it(6,'stalkercubedr:bread',2),gun(9,'pkp',100),am(10,'tacz:545x39',60),am(11,'tacz:545x39',60),am(12,'zone:9x39',40),am(13,'tacz:50ae',14),it(14,'stalkercubedr:beer',2),it(15,'stalkercubedr:money_1000',5),it(16,'stalraid:tablet'),it(18,'stalloot:placer'),it(19,'stalloot:cigarettes'),it(20,'stalloot:cigarettes'),it(21,'stalloot:boar_hoof'),it(22,'stalloot:boar_hoof'),it(23,'stalloot:dog_tail'),it(24,'stalloot:dog_tail'),it(25,'stalloot:kettle'),it(17,'stalkercubedr:money_5000',4),it(102,sys.argv[1])])
D['Player']=P; l.save(); print('ok')
